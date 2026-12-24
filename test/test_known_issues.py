"""Confirmed bugs that are not fixed yet. See docs/known-issues.md.

Each test states the correct behaviour. When a bug is fixed its test passes
unexpectedly and fails the run: remove the xfail marker then.
"""
import pytest

from rako_mqtt_bridge.RakoBridge import (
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


@pytest.mark.xfail(strict=True, reason="Scenes cannot be sent over MQTT")
def test_scene_can_be_sent_over_mqtt() -> None:
    command = RakoCommand.from_mqtt("rako/room/74/channel/1/set", '{"scene": 3}')
    assert command is not None and command.scene == 3


@pytest.mark.xfail(strict=True, reason="Checksums of received messages are not checked")
def test_corrupt_status_message_is_rejected() -> None:
    valid = [83, 7, 0, 5, 1, 52, 1, 255, 198]
    with pytest.raises(RakoDeserialisationException):
        RakoStatusMessage.from_byte_list(valid[:-1] + [valid[-1] ^ 0xFF])
