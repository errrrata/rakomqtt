"""Blind control and estimated position.

Rako never reports where a blind is. The position is estimated from how long the
blind has been moving, and corrected each time it runs all the way to one end.
"""
import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Optional

from rako_mqtt_bridge.RakoBridge import RakoCommand, RakoCommandType

_LOGGER = logging.getLogger(__name__)

UP = 1
DOWN = -1
# Rako's default scenes for blind modules
SCENE_OPEN = 2
SCENE_STOP = 3
SCENE_CLOSE = 4
# Rako's default time before a module switches its motor off
MOTOR_TIMEOUT = 60.0
# Longest time after its answer that Rako reports our own command
REPORT_SECONDS = 1.0
# Longest wait for the press that ends a measurement
MEASURE_LIMIT = 180.0
# No blind closes faster, so an earlier press is a double tap
MEASURE_MINIMUM = 5.0

Publish = Callable[[str, str], Awaitable[None]]
Send = Callable[[RakoCommand], Awaitable[bool]]


def travel_time_topic(room_id: int, channel_id: int) -> str:
    return f"rako/room/{room_id}/channel/{channel_id}/travel_time"


def measurement_topic(room_id: int, channel_id: int) -> str:
    return f"rako/room/{room_id}/channel/{channel_id}/measurement"


@dataclass
class Blind:
    room_id: int
    channel_id: int
    travel_time: float
    position: Optional[float] = None  # 0 closed, 100 open, None unknown
    direction: int = 0
    moving_since: float = 0.0
    starting: int = 0  # Direction asked for, until Rako confirms it
    # Direction the motor is switched to, None if unknown. It stays on after the
    # blind reaches the end, until a stop or the module's own timeout
    powered: Optional[int] = None
    powered_since: float = 0.0
    own_stop_until: float = 0.0  # Until when to expect Rako's report of our own stop
    updates: Optional[asyncio.Task[None]] = None
    move: Optional[asyncio.Task[bool] | asyncio.Task[None]] = None
    move_direction: int = 0  # What the move above last asked for
    measure_press: Optional[asyncio.Event] = None  # Set by the measure button, None if not measuring

    def current(self) -> Optional[float]:
        if self.position is None:
            return None
        travelled = self.direction * (time.monotonic() - self.moving_since) / self.travel_time * 100
        return min(100.0, max(0.0, self.position + travelled))

    def only_switches_off(self, direction: int) -> bool:
        """Whether a fade this way stops the motor instead of reversing it."""
        on = self.direction != 0 or time.monotonic() - self.powered_since < MOTOR_TIMEOUT
        return self.powered == -direction and on

    def seconds_to_end(self) -> float:
        position = self.current()
        if position is None:
            return self.travel_time - (time.monotonic() - self.moving_since)
        return (100 - position if self.direction == UP else position) / 100 * self.travel_time

    def payload(self) -> dict[str, str | int]:
        position = self.current()
        if direction := self.starting or self.direction:
            state = "opening" if direction == UP else "closing"
        else:
            state = "closed" if position is not None and round(position) == 0 else "open"
        return {"cover": state} if position is None else {"cover": state, "position": round(position)}


class BlindController:
    """Follows and moves the blinds of rooms that are set up as blinds in Rako."""

    def __init__(self, publish: Publish, send: Send, travel_times: dict[str, float], default_travel_time: float):
        self._publish = publish
        self._send = send
        self._travel_times = travel_times
        self._default_travel_time = default_travel_time
        self._rooms: dict[int, dict[int, Blind]] = {}

    def add(self, room_id: int, channel_id: int) -> None:
        travel_time = self._travel_times.get(f"{room_id}/{channel_id}", self._default_travel_time)
        self._rooms.setdefault(room_id, {})[channel_id] = Blind(room_id, channel_id, travel_time)

    def has(self, room_id: int, channel_id: int) -> bool:
        return bool(self._targets(room_id, channel_id))

    def topics(self) -> list[str]:
        """Where the broker keeps what an earlier run saved."""
        channels = [(room_id, channel_id) for room_id, blinds in self._rooms.items() for channel_id in blinds]
        return [topic(*channel) for channel in channels for topic in (self._topic, travel_time_topic)]

    def _targets(self, room_id: int, channel_id: int) -> list[Blind]:
        """The blinds a message is about. Channel 0 is the whole room."""
        blinds = self._rooms.get(room_id, {})
        if channel_id == 0:
            return list(blinds.values())
        return [blinds[channel_id]] if channel_id in blinds else []

    @staticmethod
    def _topic(room_id: int, channel_id: int) -> str:
        return f"rako/room/{room_id}/channel/{channel_id}/state"

    async def restore(self, room_id: int, channel_id: int, payload: dict[str, object]) -> None:
        """Take over the position saved on the broker by an earlier run."""
        # A blind that was moving has kept going to the end
        ends = {"opening": 100, "closing": 0}
        position = ends.get(str(payload.get("cover")), payload.get("position"))
        for blind in self._targets(room_id, channel_id):
            if blind.position is None and not blind.direction and isinstance(position, int):
                blind.position = position
                await self._report(blind)

    async def publish_travel_times(self) -> None:
        for blinds in self._rooms.values():
            for blind in blinds.values():
                await self._publish_travel_time(blind)
                if not blind.measure_press:
                    await self._publish_measurement(blind, "Ready")

    async def set_travel_time(self, room_id: int, channel_id: int, seconds: float) -> None:
        for blind in self._targets(room_id, channel_id):
            if blind.direction:
                blind.position = blind.current()
                blind.moving_since = time.monotonic()
            blind.travel_time = seconds
            await self._publish_travel_time(blind)

    async def _publish_travel_time(self, blind: Blind) -> None:
        await self._publish(travel_time_topic(blind.room_id, blind.channel_id), str(blind.travel_time))

    async def measure(self, room_id: int, channel_id: int) -> None:
        """Start a measurement, or tell the running one that the blind has reached the end."""
        for blind in self._targets(room_id, channel_id):
            if blind.measure_press:
                blind.measure_press.set()
                continue
            self._cancel_move(blind)
            await self._show_starting(blind, UP)
            blind.measure_press = asyncio.Event()
            blind.move = asyncio.create_task(self._measure(blind, blind.measure_press))

    async def _measure(self, blind: Blind, press: asyncio.Event) -> None:
        result = "Cancelled"
        try:
            result = await self._time_full_run(blind, press)
        finally:
            await self._publish_measurement(blind, result)
            if blind.measure_press is press:
                blind.measure_press = None

    async def _time_full_run(self, blind: Blind, press: asyncio.Event) -> str:
        await self._publish_measurement(blind, "Opening. Press when fully open")
        if not await self._send_fade(blind.room_id, blind.channel_id, UP):
            return "Failed, no answer from Rako"
        press.clear()  # From a double tap
        # A blind stops by itself within the timeout, so a press only saves time
        await self._pressed(press, MOTOR_TIMEOUT)
        await self._set_direction(blind, 0)
        blind.position = 100.0
        await self._publish_measurement(blind, "Closing. Press when fully closed")
        if not await self._send_fade(blind.room_id, blind.channel_id, DOWN):
            return "Failed, no answer from Rako"
        since = blind.moving_since
        while await self._pressed(press, MEASURE_LIMIT):
            seconds = round(time.monotonic() - since, 1)
            if seconds >= MEASURE_MINIMUM:
                blind.travel_time = seconds
                await self._set_direction(blind, 0)
                await self._publish_travel_time(blind)
                _LOGGER.info(f"Blind {blind.room_id}/{blind.channel_id} takes {seconds} s")
                return f"Saved: {seconds} s"
        return "Cancelled"

    async def _publish_measurement(self, blind: Blind, text: str) -> None:
        await self._publish(measurement_topic(blind.room_id, blind.channel_id), text)

    @staticmethod
    async def _pressed(press: asyncio.Event, seconds: float) -> bool:
        try:
            await asyncio.wait_for(press.wait(), seconds)
        except asyncio.TimeoutError:
            return False
        press.clear()
        return True

    async def finish(self) -> None:
        """Stop blinds on their way to a position, as nothing else will after we exit."""
        for blinds in self._rooms.values():
            for blind in blinds.values():
                # Shutting down cancels the move first. A plain open or close is done
                if blind.move and (blind.move.cancelled() or not blind.move.done()):
                    self._cancel_move(blind)
                    await self._send_stop(blind.room_id, blind.channel_id)
                    await self._set_direction(blind, 0)

    async def handle_status(self, room_id: int, channel_id: int, payload: dict[str, object]) -> None:
        """Follow a message from Rako, whoever caused it."""
        cover, scene = payload.get("cover"), payload.get("scene")
        if cover == "opening" or scene == SCENE_OPEN:
            direction = UP
        elif cover == "closing" or scene == SCENE_CLOSE:
            direction = DOWN
        elif scene == SCENE_STOP:
            direction = 0
        else:
            return  # Releasing a fade button does not stop these motors
        for blind in self._targets(room_id, channel_id):
            if scene == SCENE_STOP and time.monotonic() < blind.own_stop_until:
                blind.own_stop_until = 0.0
                continue  # Already handled, and the next move may have started
            new = 0 if cover and blind.only_switches_off(direction) else direction
            if new != blind.move_direction:
                await self._abort(blind)
            blind.powered = new
            blind.powered_since = time.monotonic()
            await self._set_direction(blind, new)

    async def open(self, room_id: int, channel_id: int) -> None:
        await self._run(room_id, channel_id, UP)

    async def close(self, room_id: int, channel_id: int) -> None:
        await self._run(room_id, channel_id, DOWN)

    async def stop(self, room_id: int, channel_id: int) -> None:
        for blind in self._targets(room_id, channel_id):
            await self._abort(blind)
        await self._send_stop(room_id, channel_id)

    async def set_position(self, room_id: int, channel_id: int, position: int) -> None:
        if position in (0, 100):
            await self._run(room_id, channel_id, UP if position else DOWN)
            return
        for blind in self._targets(room_id, channel_id):
            self._cancel_move(blind)
            current = blind.current()
            up = position >= 50 if current is None else position > current
            await self._show_starting(blind, UP if up else DOWN)
            blind.move = asyncio.create_task(self._move_to(blind, position))

    async def _run(self, room_id: int, channel_id: int, direction: int) -> None:
        blinds = self._targets(room_id, channel_id)
        if all(blind.starting == direction for blind in blinds):
            return  # Pressed again before the blind started
        for blind in blinds:
            self._cancel_move(blind)
            await self._show_starting(blind, direction)
        # In the background, so that other blinds do not wait for the stop
        move = asyncio.create_task(self._send_fade(room_id, channel_id, direction))
        for blind in blinds:
            blind.move = move

    async def _send_stop(self, room_id: int, channel_id: int) -> None:
        blinds = self._targets(room_id, channel_id)
        for blind in blinds:
            blind.own_stop_until = float("inf")
        stopped = await self._send(RakoCommand(room_id, channel_id, scene=SCENE_STOP))
        for blind in blinds:
            if blind.own_stop_until:
                blind.own_stop_until = time.monotonic() + REPORT_SECONDS
            if stopped:
                blind.powered = 0
                await self._set_direction(blind, 0)

    async def _send_fade(self, room_id: int, channel_id: int, direction: int) -> bool:
        blinds = self._targets(room_id, channel_id)
        if any(blind.powered not in (0, direction) for blind in blinds):
            # Otherwise this would only switch off the other direction
            for blind in blinds:
                blind.move_direction = 0
            await self._send_stop(room_id, channel_id)
        for blind in blinds:
            blind.move_direction = direction
        return await asyncio.shield(self._press(room_id, channel_id, direction))

    async def _press(self, room_id: int, channel_id: int, direction: int) -> bool:
        command = RakoCommandType.FADE_UP if direction == UP else RakoCommandType.FADE_DOWN
        sent = await self._send(RakoCommand(room_id, channel_id, command=command))
        for blind in self._targets(room_id, channel_id):
            blind.starting = 0
            if sent:
                blind.powered = direction
                blind.powered_since = time.monotonic()
                await self._set_direction(blind, direction)
            else:
                await self._report(blind)
        # Rako ignores the next fade unless this one is released
        await self._send(RakoCommand(room_id, channel_id, command=RakoCommandType.STOP))
        return sent

    async def _move_to(self, blind: Blind, target: int) -> None:
        position = blind.current()
        if position is None:
            # Find out where it is by running to the nearest end first
            direction = UP if target >= 50 else DOWN
            if not await self._send_fade(blind.room_id, blind.channel_id, direction):
                return
            await asyncio.sleep(blind.travel_time + 1)
            position = 100.0 if direction == UP else 0.0
        if round(position) != target:
            direction = UP if target > position else DOWN
            if not await self._send_fade(blind.room_id, blind.channel_id, direction):
                return
            position = blind.current()
            if position is not None:
                await asyncio.sleep(max(0.0, (target - position) * direction / 100 * blind.travel_time))
        elif blind.starting:
            blind.starting = 0
            await self._report(blind)
        blind.move = None  # Rako's reply to our own stop must not cancel this
        await self._send_stop(blind.room_id, blind.channel_id)

    async def _show_starting(self, blind: Blind, direction: int) -> None:
        """Home Assistant shows the end position after a press unless told otherwise."""
        blind.starting = direction
        await self._report(blind)

    async def _abort(self, blind: Blind) -> None:
        starting = blind.starting
        self._cancel_move(blind)
        if starting:
            await self._report(blind)

    @staticmethod
    def _cancel_move(blind: Blind) -> None:
        blind.starting = 0
        blind.measure_press = None
        if blind.move:
            blind.move.cancel()
            blind.move = None

    async def _set_direction(self, blind: Blind, direction: int) -> None:
        if direction == blind.direction:
            return
        blind.position = blind.current()
        blind.direction = direction
        blind.moving_since = time.monotonic()
        if blind.updates:
            blind.updates.cancel()
            blind.updates = None
        if direction:
            blind.updates = asyncio.create_task(self._follow(blind))
        else:
            await self._report(blind)

    async def _follow(self, blind: Blind) -> None:
        """Report the position every second until the blind reaches the end."""
        while (left := blind.seconds_to_end()) > 0:
            await self._report(blind)
            await asyncio.sleep(min(1.0, left))
        blind.position = 100.0 if blind.direction == UP else 0.0
        blind.direction = 0
        blind.updates = None
        await self._report(blind)

    async def _report(self, blind: Blind) -> None:
        await self._publish(self._topic(blind.room_id, blind.channel_id), json.dumps(blind.payload()))
        room = self._room_payload(list(self._rooms[blind.room_id].values()))
        await self._publish(self._topic(blind.room_id, 0), json.dumps(room))

    @staticmethod
    def _room_payload(blinds: list[Blind]) -> dict[str, str | int]:
        """A room is closed only when every blind is, and its position is the average."""
        states = {blind.payload()["cover"] for blind in blinds}
        state = next(s for s in ("opening", "closing", "open", "closed") if s in states)
        positions = [p for blind in blinds if (p := blind.current()) is not None]
        if len(positions) < len(blinds):
            return {"cover": state}
        return {"cover": str(state), "position": round(sum(positions) / len(positions))}
