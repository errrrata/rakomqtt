"""Publishes the state of lights and switches, and keeps whole rooms in step."""
import json
import logging
from typing import Any, Optional

_LOGGER = logging.getLogger(__name__)

Payload = dict[str, Any]


class ChannelStateManager:
    """Turns Rako messages into one state per channel. Channel 0 is the whole room."""

    def __init__(self, mqtt_client: Any):
        self.mqtt_client = mqtt_client
        self.room_channels: dict[int, list[int]] = {}
        # Level of each scene as set in Rako, by (room, channel)
        self.scene_levels: dict[tuple[int, int], list[int]] = {}
        # Lights on a blind module: raise is on, lower is off
        self.relays: set[tuple[int, int]] = set()
        self._states: dict[tuple[int, int], Payload] = {}

    async def publish_channel_state(self, room_id: int, channel_id: int, payload: Payload) -> None:
        channels = self.room_channels.get(room_id, []) if channel_id == 0 else [channel_id]
        for channel in channels:
            await self._publish(room_id, channel, self._resolve(room_id, channel, payload))
        room = self._room_payload(room_id)
        if room is None and channel_id == 0 and "state" in payload:
            room = payload
        await self._publish(room_id, 0, room)

    def _resolve(self, room_id: int, channel_id: int, payload: Payload) -> Optional[Payload]:
        """What a message means for one channel."""
        last = self._states.get((room_id, channel_id))
        if (room_id, channel_id) in self.relays and "action" in payload:
            match payload.get("cover"):
                case "opening":
                    return {"state": "ON", "brightness": 255}
                case "closing":
                    return {"state": "OFF", "brightness": 0}
            return last
        if payload.get("action") == "stopped":
            # Rako's STOP carries no state, but Home Assistant needs one
            if last is None:
                return None
            settled = {**last, "action": "stopped"}
            if "cover" in last:
                settled["cover"] = {"opening": "open", "closing": "closed"}.get(last["cover"], last["cover"])
            return settled
        resolved = dict(payload)
        scene = payload.get("scene")
        levels = self.scene_levels.get((room_id, channel_id))
        if scene and levels and scene <= len(levels):
            level = levels[scene - 1]
            resolved.update(state="ON" if level else "OFF", brightness=level)
        if last and "cover" in last:
            resolved.setdefault("cover", last["cover"])
        return resolved

    def _room_payload(self, room_id: int) -> Optional[Payload]:
        """On if any channel is on. Off only if every channel is known to be off."""
        channels = self.room_channels.get(room_id, [])
        known = [self._states[room_id, c] for c in channels if (room_id, c) in self._states]
        lit = [state["brightness"] for state in known if state["state"] == "ON"]
        if lit:
            return {"state": "ON", "brightness": max(lit)}
        if channels and len(known) == len(channels):
            return {"state": "OFF", "brightness": 0}
        return None

    async def _publish(self, room_id: int, channel_id: int, payload: Optional[Payload]) -> None:
        if payload is None or payload == self._states.get((room_id, channel_id)):
            return
        self._states[room_id, channel_id] = payload
        topic = f"rako/room/{room_id}/channel/{channel_id}/state"
        await self.mqtt_client.publish(topic, json.dumps(payload), qos=1, retain=True)
        _LOGGER.debug(f"Published state for room {room_id}, channel {channel_id}: {payload}")
