"""Blind position after a restart."""
import asyncio
import json

import pytest

from rako_mqtt_bridge.blinds import BlindController
from rako_mqtt_bridge.RakoBridge import RakoCommand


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
