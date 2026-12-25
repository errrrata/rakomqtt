"""Wall panel presses, published as Home Assistant events.

Messages from wall panels are longer than Rako's echo of our own commands, which
is how the two are told apart. They name a room and channel, not a panel.
"""
import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Final

_LOGGER = logging.getLogger(__name__)

SCENE: Final = 0x31
FADE: Final = 0x32
BUTTON_PRESS: Final = 0x33
STOP: Final = 0x0F
# Length byte of panel messages, seen on real panels
PANEL_LENGTHS: Final[dict[int, int]] = {SCENE: 10, FADE: 9, BUTTON_PRESS: 8, STOP: 5}

AUTOMATIC: Final = 0x08  # Flag of scenes set by a motion sensor, which repeats them

CLICK_WINDOW: Final = 0.7  # Longest pause between clicks that belong together
HOLD_SECONDS: Final = 0.6
CLICKS: Final[tuple[str, ...]] = ("single", "double", "triple")

Publish = Callable[[str, str], Awaitable[None]]


def topic(room_id: int) -> str:
    return f"rako/room/{room_id}/button"


def event_types(scenes: set[int]) -> list[str]:
    buttons = ["off", *(f"scene_{n}" for n in sorted(scenes)), "raise", "lower"]
    return [f"{button}_{clicks}" for button in buttons for clicks in CLICKS] + ["raise_hold", "lower_hold"]


@dataclass
class Clicks:
    button: str
    count: int
    timer: asyncio.Task[None]


class ButtonWatcher:
    """Counts clicks and measures how long raise and lower are held."""

    def __init__(self, publish: Publish):
        self._publish = publish
        self._clicks: dict[tuple[int, int], Clicks] = {}
        self._held: dict[tuple[int, int], tuple[str, float]] = {}

    async def handle(self, message: list[int]) -> None:
        if len(message) < 7 or message[0] != ord("S") or PANEL_LENGTHS.get(message[5]) != message[1]:
            return
        key = (message[2] << 8 | message[3], message[4])
        data = message[6:-1]
        match message[5]:
            case 0x31 if not data[0] & AUTOMATIC:
                await self._click(key, f"scene_{data[1]}" if data[1] else "off")
            case 0x33:
                await self._click(key, f"scene_{data[-1]}" if data[-1] else "off")
            case 0x32:
                self._held[key] = ("lower" if data[0] & 1 else "raise", time.monotonic())
            case 0x0F if key in self._held:
                button, since = self._held.pop(key)
                seconds = time.monotonic() - since
                if seconds < HOLD_SECONDS:
                    await self._click(key, button)
                else:
                    await self._flush(key)
                    await self._send(key, f"{button}_hold", {"seconds": round(seconds, 1)})

    async def _click(self, key: tuple[int, int], button: str) -> None:
        count = 1
        if last := self._clicks.get(key):
            if last.button == button:
                last.timer.cancel()
                count = last.count + 1
            else:
                await self._flush(key)
        self._clicks[key] = Clicks(button, count, asyncio.create_task(self._wait(key)))

    async def _wait(self, key: tuple[int, int]) -> None:
        await asyncio.sleep(CLICK_WINDOW)
        clicks = self._clicks.pop(key)
        await self._report(key, clicks)

    async def _flush(self, key: tuple[int, int]) -> None:
        if clicks := self._clicks.pop(key, None):
            clicks.timer.cancel()
            await self._report(key, clicks)

    async def _report(self, key: tuple[int, int], clicks: Clicks) -> None:
        name = CLICKS[min(clicks.count, len(CLICKS)) - 1]
        await self._send(key, f"{clicks.button}_{name}", {"clicks": clicks.count})

    async def _send(self, key: tuple[int, int], event_type: str, extra: dict[str, int | float]) -> None:
        room_id, channel_id = key
        _LOGGER.info(f"Wall panel: room {room_id}, channel {channel_id}, {event_type} {extra}")
        await self._publish(topic(room_id), json.dumps({"event_type": event_type, "channel": channel_id, **extra}))
