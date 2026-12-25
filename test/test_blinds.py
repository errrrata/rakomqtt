"""Blind position after a restart."""
import asyncio
import json

import pytest

from rako_mqtt_bridge import blinds as blinds_module
from rako_mqtt_bridge.blinds import BlindController
from rako_mqtt_bridge.RakoBridge import RakoCommand, RakoCommandType


@pytest.mark.parametrize(("saved", "position"), [
    ({"cover": "open", "position": 40}, 40),
    ({"cover": "closing", "position": 96}, 0),
    ({"cover": "opening"}, 100),
    ({"cover": "closed"}, None),
])
def test_restored_position(saved: dict[str, object], position: int | None) -> None:
    published: dict[str, dict[str, object]] = {}

    async def publish(topic: str, payload: str) -> None:
        published[topic] = json.loads(payload)

    async def send(command: RakoCommand) -> bool:
        return True

    blinds = BlindController(publish, send, {}, 30)
    blinds.add(7, 1)
    asyncio.run(blinds.restore(7, 1, saved))
    state = published.get("rako/room/7/channel/1/state", {})
    assert state.get("position") == position


def test_repeated_press_while_starting() -> None:
    """Rako takes a moment to answer. Presses in that time must not send more."""
    sent: list[RakoCommandType | int | None] = []
    states: list[str] = []

    async def publish(topic: str, payload: str) -> None:
        if topic.endswith("/channel/1/state"):
            states.append(json.loads(payload)["cover"])

    async def send(command: RakoCommand) -> bool:
        sent.append(command.command or command.scene)
        await asyncio.sleep(0.02)
        return True

    async def run() -> None:
        blinds = BlindController(publish, send, {}, 30)
        blinds.add(7, 1)
        for _ in range(3):
            await blinds.close(7, 1)
            assert states[0] == "closing"
            await asyncio.sleep(0.005)
        await asyncio.sleep(0.1)

    asyncio.run(run())
    assert sent == [3, RakoCommandType.FADE_DOWN, RakoCommandType.STOP]


def test_measure_travel_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(blinds_module, "MOTOR_TIMEOUT", 0.1)
    monkeypatch.setattr(blinds_module, "MEASURE_MINIMUM", 0.5)
    published: dict[str, str] = {}
    sent: list[RakoCommandType | int | None] = []

    async def publish(topic: str, payload: str) -> None:
        published[topic] = payload

    async def send(command: RakoCommand) -> bool:
        sent.append(command.command or command.scene)
        return True

    async def run() -> None:
        blinds = BlindController(publish, send, {}, 30)
        blinds.add(7, 1)
        await blinds.measure(7, 1)
        assert published["rako/room/7/channel/1/state"] == '{"cover": "opening"}'
        await asyncio.sleep(0.2)  # Opens for 0.1 s, then closes
        assert published["rako/room/7/channel/1/measurement"] == "Closing. Press when fully closed"
        await blinds.measure(7, 1)  # Too early to be real
        await asyncio.sleep(1.1)
        await blinds.measure(7, 1)
        await asyncio.sleep(0.05)
        assert published["rako/room/7/channel/1/travel_time"] == "1.2"
        assert published["rako/room/7/channel/1/measurement"] == "Saved: 1.2 s"
        assert json.loads(published["rako/room/7/channel/1/state"]) == {"cover": "closed", "position": 0}

        # Moving the blind in another way ends a measurement
        await blinds.measure(7, 1)
        await asyncio.sleep(0.02)
        await blinds.stop(7, 1)
        await asyncio.sleep(0.2)
        assert sent[-1] == 3
        assert published["rako/room/7/channel/1/measurement"] == "Cancelled"
        assert published["rako/room/7/channel/1/travel_time"] == "1.2"

    asyncio.run(run())
    assert sent[:6] == [3, RakoCommandType.FADE_UP, RakoCommandType.STOP, 3, RakoCommandType.FADE_DOWN,
                        RakoCommandType.STOP]
