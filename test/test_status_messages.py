"""Status messages from the Rako bridge, as published to MQTT."""
import asyncio
import json

import pytest

from rako_mqtt_bridge.channel_manager import ChannelStateManager
from rako_mqtt_bridge.RakoBridge import RakoBridge, RakoCommand

# Captured from a real bridge: a wall panel moving a blind
FADE_UP = [83, 9, 0, 74, 2, 50, 128, 0, 0, 0, 2]
FADE_DOWN = [83, 9, 0, 74, 2, 50, 129, 0, 0, 0, 1]
STOP = [83, 5, 0, 74, 2, 15, 165]
STATUS_WITHOUT_STATE = [83, 5, 0, 74, 2, 255, 181]
TOPIC = "rako/room/74/channel/2/state"


class FakeMqttClient:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict[str, object]]] = []

    async def publish(self, topic: str, payload: str, qos: int, retain: bool) -> None:
        self.published.append((topic, json.loads(payload)))


def publish(*messages: list[int]) -> list[dict[str, object]]:
    """Return what is published for this channel, set up as an ordinary channel."""
    client = FakeMqttClient()

    async def run() -> None:
        manager = ChannelStateManager(client)
        for message in messages:
            processed = RakoBridge.process_udp_bytes(message)
            if processed:
                await manager.publish_channel_state(74, 2, processed[1])

    asyncio.run(run())
    return [payload for topic, payload in client.published if topic == TOPIC]


@pytest.mark.parametrize(("fade", "moving", "settled", "brightness"), [
    (FADE_UP, "opening", "open", 255),
    (FADE_DOWN, "closing", "closed", 0),
])
def test_fade_then_stop(fade: list[int], moving: str, settled: str, brightness: int) -> None:
    assert publish(fade, STOP) == [
        {"state": "ON", "brightness": brightness, "action": moving, "cover": moving},
        {"state": "ON", "brightness": brightness, "action": "stopped", "cover": settled},
    ]


def test_stop_without_known_state_is_not_published() -> None:
    assert publish(STOP) == []


def test_status_without_state_is_ignored() -> None:
    assert RakoBridge.process_udp_bytes(STATUS_WITHOUT_STATE) is None


@pytest.mark.parametrize("payload", ['{"position": 50}', '{"percentage": 50}', "50"])
def test_position_is_rejected(payload: str) -> None:
    assert RakoCommand.from_mqtt("rako/room/74/channel/2/set", payload) is None


def test_room_number_above_255() -> None:
    processed = RakoBridge.process_udp_bytes([83, 7, 1, 5, 1, 52, 1, 255, 197])
    assert processed is not None and processed[0] == "rako/room/261/channel/1/state"


def test_scene_command() -> None:
    command = RakoCommand.from_mqtt("rako/room/74/channel/1/set", '{"scene": 3}')
    assert command is not None
    assert command.to_udp_command()[:8] == [0x52, 7, 0, 74, 1, 0x31, 0x01, 3]


def test_command_matches_rako_document_example() -> None:
    """Room 7, channel 0, fade up. Rako's example has no data byte, ours sends 0."""
    command = RakoCommand.from_mqtt("rako/room/7/channel/0/command", "OPEN")
    assert command is not None
    message = command.to_udp_command()
    assert message[:6] == [0x52, 0x06, 0x00, 0x07, 0x00, 0x01]
    assert sum(message[1:]) % 256 == 0


@pytest.mark.parametrize(("data", "state", "brightness"), [((128, 200, 1), "ON", 200), ((128, 255, 0), "OFF", 0)])
def test_toggle_button_carries_its_own_level(data: tuple[int, int, int], state: str, brightness: int) -> None:
    result = RakoBridge.process_udp_bytes([83, 8, 0, 158, 0, 51, *data, 0])
    assert result is not None
    assert result[1] == {"state": state, "brightness": brightness}
