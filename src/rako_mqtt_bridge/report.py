"""Log lines that people can post in public, to help with bridges we do not have.

They hold no names, and none of the addresses or the password hash in rako.xml.
"""
import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from rako_mqtt_bridge.discovery import RakoBridgeInfo, RakoRoom

_LOGGER = logging.getLogger(__name__)
_LOGGER.disabled = True


def enable() -> None:
    _LOGGER.disabled = False
    _LOGGER.info("Report is on. How to send it: https://github.com/errrrata/rakomqtt/blob/master/docs/report.md")


def layout(info: "RakoBridgeInfo", rooms: "list[RakoRoom]") -> None:
    """What is configured on the bridge."""
    _LOGGER.info("Report bridge " + json.dumps({
        "version": info.version, "build": info.build_date, "hardware": info.hw_status, "database": info.db_version
    }))
    for room in rooms:
        _LOGGER.info("Report room " + json.dumps({
            "id": room.id, "type": room.type, "mode": room.mode, "scenes": sorted(room.scenes),
            "channels": [{"id": c.id, "type": c.type, "levels": c.levels} for c in room.channels]
        }))


def received(message: bytes) -> None:
    _LOGGER.info(f"Report received {message.hex(' ')}")


def sent(command: bytes, reply: bytes | None) -> None:
    _LOGGER.info(f"Report sent {command.hex(' ')}, reply {reply!r}")
