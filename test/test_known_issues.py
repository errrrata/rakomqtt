"""Confirmed bugs that are not fixed yet. See docs/known-issues.md.

Each test states the correct behaviour. When a bug is fixed its test passes
unexpectedly and fails the run: remove the xfail marker then.
"""
import pytest

from rako_mqtt_bridge.RakoBridge import (
    RakoBridge,
    RakoCommand,
    RakoDeserialisationException,
    RakoStatusMessage,
)


def test_command_matches_rako_document_example() -> None:
    """Room 7, channel 0, fade up. Rako's example has no data byte, ours sends 0."""
    command = RakoCommand.from_mqtt("rako/room/7/channel/0/command", "OPEN")
    assert command is not None
    message = command.to_udp_command()
    assert message[:6] == [0x52, 0x06, 0x00, 0x07, 0x00, 0x01]
    assert sum(message[1:]) % 256 == 0


@pytest.mark.xfail(strict=True, reason="Scene is read from the wrong bits")
def test_scene_cache_matches_rako_document_example() -> None:
    entries = RakoBridge("127.0.0.1")._parse_scene_cache("04041006")
    assert [(e.room_id, e.scene_id) for e in entries] == [(4, 1), (6, 4)]


@pytest.mark.xfail(strict=True, reason="FADE flags byte is published as brightness")
@pytest.mark.parametrize("message", [
    [83, 9, 0, 74, 2, 50, 128, 0, 0, 0, 2],  # up, captured from a real bridge
    [83, 9, 0, 74, 2, 50, 129, 0, 0, 0, 1],  # down
])
def test_fade_flags_are_not_brightness(message: list[int]) -> None:
    assert RakoStatusMessage.from_byte_list(message).brightness not in (128, 129)


@pytest.mark.xfail(strict=True, reason="Scenes cannot be sent over MQTT")
def test_scene_can_be_sent_over_mqtt() -> None:
    command = RakoCommand.from_mqtt("rako/room/74/channel/1/set", '{"scene": 3}')
    assert command is not None and command.scene == 3


@pytest.mark.xfail(strict=True, reason="Checksums of received messages are not checked")
def test_corrupt_status_message_is_rejected() -> None:
    valid = [83, 7, 0, 5, 1, 52, 1, 255, 198]
    with pytest.raises(RakoDeserialisationException):
        RakoStatusMessage.from_byte_list(valid[:-1] + [valid[-1] ^ 0xFF])
