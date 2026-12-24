"""Smart channel state management to avoid unnecessary MQTT message duplication."""

import logging
import json
import asyncio
from typing import Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime

_LOGGER = logging.getLogger(__name__)


@dataclass
class ChannelState:
    """Track individual channel state."""
    room_id: int
    channel_id: int
    last_payload: Dict[str, Any] = field(default_factory=dict)
    last_updated: datetime = field(default_factory=datetime.now)
    source: str = "unknown"
    
    def has_changed(self, new_payload: Dict[str, Any]) -> bool:
        """Check if payload represents a meaningful state change."""
        # Movement actions (opening/closing) are always commands, not states
        # Always allow them through to prevent blocking repeated movement commands
        if new_payload.get('action') in ['opening', 'closing']:
            return True

        # Compare key state fields (excluding 'action' to avoid blocking movement)
        key_fields = ['state', 'brightness', 'scene', 'cover']

        for field in key_fields:
            if self.last_payload.get(field) != new_payload.get(field):
                return True

        return False
        
    def update(self, payload: Dict[str, Any], source: str = "unknown"):
        """Update channel state with new payload."""
        self.last_payload = payload.copy()
        self.last_updated = datetime.now()
        self.source = source


def settled_payload(last_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Full state after a fade button is released.

    Rako's STOP message carries no state, but Home Assistant needs one.
    """
    payload = {**last_payload, 'action': 'stopped'}
    if payload.get('cover') == 'opening':
        payload['cover'] = 'open'
    elif payload.get('cover') == 'closing':
        payload['cover'] = 'closed'
    return payload


class ChannelStateManager:
    """Intelligent channel state management with smart Channel 0 synchronization."""
    
    def __init__(self, mqtt_client):
        self.mqtt_client = mqtt_client
        self._channel_states: Dict[str, ChannelState] = {}  # key: "room_id:channel_id"
        self._room_dominant_channels: Dict[int, int] = {}  # room_id -> dominant_channel_id
        self._pending_room_updates: Dict[int, asyncio.Task] = {}  # room_id -> update_task
        
    def _get_channel_key(self, room_id: int, channel_id: int) -> str:
        """Generate unique key for channel state tracking."""
        return f"{room_id}:{channel_id}"
        
    def _should_update_room_master(self, room_id: int, channel_id: int, 
                                  payload: Dict[str, Any]) -> bool:
        """Determine if this channel update should affect room master (Channel 0)."""
        # Don't update room master from Channel 0 updates (avoid loops)
        if channel_id == 0:
            return False
            
        # Update room master if this is a scene or significant brightness change
        if 'scene' in payload and payload.get('scene', 0) > 0:
            return True
            
        # Update if this channel becomes the dominant one (highest brightness)
        brightness = payload.get('brightness', 0)
        if brightness > 0:
            current_dominant = self._room_dominant_channels.get(room_id, channel_id)
            current_dominant_state = self._channel_states.get(f"{room_id}:{current_dominant}")
            
            if (current_dominant_state is None or 
                brightness >= current_dominant_state.last_payload.get('brightness', 0)):
                self._room_dominant_channels[room_id] = channel_id
                return True
                
        return False
        
    def _aggregate_room_state(self, room_id: int, triggering_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create aggregated room state from all active channels."""
        room_channels = {
            key: state for key, state in self._channel_states.items()
            if key.startswith(f"{room_id}:") and not key.endswith(":0")
        }
        
        if not room_channels:
            return triggering_payload
            
        # Find the most recently updated active channel
        most_recent = max(room_channels.values(), key=lambda s: s.last_updated)
        
        # Use the most recent active channel's state as room state
        room_payload = most_recent.last_payload.copy()
        # Don't add 'source' field - it causes Home Assistant to reject the payload
        
        # If multiple channels are on, show the highest brightness
        active_channels = [
            state for state in room_channels.values()
            if state.last_payload.get('state') == 'ON'
        ]
        
        if active_channels:
            max_brightness = max(
                state.last_payload.get('brightness', 0) 
                for state in active_channels
            )
            room_payload['brightness'] = max_brightness
            
        return room_payload
        
    async def _delayed_room_update(self, room_id: int, delay: float = 0.1):
        """Delayed room update to batch multiple channel changes."""
        await asyncio.sleep(delay)
        
        # Get the dominant channel state
        dominant_channel = self._room_dominant_channels.get(room_id)
        if dominant_channel:
            dominant_state = self._channel_states.get(f"{room_id}:{dominant_channel}")
            if dominant_state:
                room_payload = self._aggregate_room_state(room_id, dominant_state.last_payload)
                
                channel0_topic = f"rako/room/{room_id}/channel/0/state"
                await self.mqtt_client.publish(
                    channel0_topic,
                    json.dumps(room_payload),
                    qos=1,
                    retain=True
                )
                
                _LOGGER.debug(f"Updated room {room_id} master state from channel {dominant_channel}")
                
        # Clean up task
        self._pending_room_updates.pop(room_id, None)
        
    async def publish_channel_state(self, room_id: int, channel_id: int, 
                                  payload: Dict[str, Any], source: str = "unknown") -> None:
        """Publish channel state with intelligent room master synchronization."""
        channel_key = self._get_channel_key(room_id, channel_id)
        
        # Get or create channel state
        if channel_key not in self._channel_states:
            self._channel_states[channel_key] = ChannelState(room_id, channel_id)
            
        channel_state = self._channel_states[channel_key]

        if payload.get('action') == 'stopped':
            if not channel_state.last_payload:
                _LOGGER.debug(f"Ignoring stop with no known state for room {room_id}, channel {channel_id}")
                return
            payload = settled_payload(channel_state.last_payload)

        # Check if this is a meaningful change
        if not channel_state.has_changed(payload):
            _LOGGER.debug(f"Skipping unchanged state for room {room_id}, channel {channel_id}")
            return
            
        # Publish to specific channel topic
        channel_topic = f"rako/room/{room_id}/channel/{channel_id}/state"
        await self.mqtt_client.publish(
            channel_topic,
            json.dumps(payload),
            qos=1,
            retain=True
        )
        
        # Update channel state
        channel_state.update(payload, source)

        _LOGGER.debug(f"Published state for room {room_id}, channel {channel_id}: {payload}")

        # If this is Channel 0 (room master), propagate to all individual channels
        # This ensures individual channel entities in HA update when physical buttons control the room
        if channel_id == 0:
            # Propagate to channels 1-10 (standard range for most Rako rooms)
            # Publishing to non-existent channels is harmless
            _LOGGER.debug(f"Propagating Channel 0 update to individual channels in room {room_id}")

            for individual_channel_id in range(1, 11):
                individual_topic = f"rako/room/{room_id}/channel/{individual_channel_id}/state"

                # Publish same state to individual channel
                await self.mqtt_client.publish(
                    individual_topic,
                    json.dumps(payload),
                    qos=1,
                    retain=True
                )

                # Update individual channel state if it exists
                ch_key = f"{room_id}:{individual_channel_id}"
                if ch_key not in self._channel_states:
                    self._channel_states[ch_key] = ChannelState(room_id, individual_channel_id)

                self._channel_states[ch_key].update(payload, "channel_0_propagation")

            _LOGGER.debug(f"Propagated Channel 0 state to channels 1-10 in room {room_id}")

        # Handle room master update intelligently
        elif self._should_update_room_master(room_id, channel_id, payload):
            # Cancel any pending room update task
            if room_id in self._pending_room_updates:
                self._pending_room_updates[room_id].cancel()
                
            # Schedule delayed room update to batch multiple changes
            self._pending_room_updates[room_id] = asyncio.create_task(
                self._delayed_room_update(room_id)
            )
            
    async def get_channel_state(self, room_id: int, channel_id: int) -> Optional[Dict[str, Any]]:
        """Get current state for a specific channel."""
        channel_key = self._get_channel_key(room_id, channel_id)
        channel_state = self._channel_states.get(channel_key)
        
        return channel_state.last_payload.copy() if channel_state else None
        
    async def get_room_channels(self, room_id: int) -> Dict[int, Dict[str, Any]]:
        """Get all channel states for a room."""
        room_channels = {}
        
        for key, state in self._channel_states.items():
            if key.startswith(f"{room_id}:"):
                _, channel_str = key.split(":", 1)
                channel_id = int(channel_str)
                room_channels[channel_id] = state.last_payload.copy()
                
        return room_channels
        
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about channel state management."""
        total_channels = len(self._channel_states)
        active_channels = sum(
            1 for state in self._channel_states.values()
            if state.last_payload.get('state') == 'ON'
        )
        rooms_tracked = len(set(
            int(key.split(':')[0]) for key in self._channel_states.keys()
        ))
        
        return {
            'total_channels': total_channels,
            'active_channels': active_channels,
            'rooms_tracked': rooms_tracked,
            'pending_room_updates': len(self._pending_room_updates)
        }
        
    async def cleanup(self):
        """Cleanup resources and cancel pending tasks."""
        for task in self._pending_room_updates.values():
            task.cancel()
            
        try:
            await asyncio.gather(*self._pending_room_updates.values(), return_exceptions=True)
        except Exception:
            pass
            
        self._pending_room_updates.clear()
        _LOGGER.debug("Channel state manager cleanup completed")