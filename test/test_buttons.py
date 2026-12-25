"""Which Rako messages count as wall panel presses."""
import asyncio
import json

import pytest

from rako_mqtt_bridge import buttons
from rako_mqtt_bridge.buttons import ButtonWatcher


@pytest.mark.parametrize(("messages", "expected"), [
    ([[83, 10, 0, 73, 0, 49, 1, 3, 0, 0, 0, 130]] * 2, ["scene_3_double"]),
    ([[83, 10, 0, 73, 0, 49, 1, 3, 0, 0, 0, 130], [83, 10, 0, 73, 0, 49, 1, 0, 0, 0, 0, 133]],
     ["scene_3_single", "off_single"]),
    ([[83, 8, 0, 117, 0, 51, 128, 255, 1, 216]], ["scene_1_single"]),
    ([[83, 9, 0, 74, 2, 50, 129, 0, 0, 0, 1], [83, 5, 0, 74, 2, 15, 165]], ["lower_single"]),
    # A motion sensor
    ([[83, 10, 0, 73, 0, 49, 9, 1, 0, 0, 0, 124]], []),
    # Echoes of our own commands
    ([[83, 7, 0, 74, 1, 49, 1, 3, 128], [83, 6, 0, 74, 1, 1, 0, 180], [83, 6, 0, 74, 1, 15, 0, 166]], []),
])
def test_presses(messages: list[list[int]], expected: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(buttons, "CLICK_WINDOW", 0.02)
    seen: list[str] = []

    async def publish(_topic: str, payload: str) -> None:
        seen.append(json.loads(payload)["event_type"])

    async def run() -> None:
        watcher = ButtonWatcher(publish)
        for message in messages:
            await watcher.handle(message)
        await asyncio.sleep(0.1)

    asyncio.run(run())
    assert seen == expected
