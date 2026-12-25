"""Device discovery and configuration for Rako integration."""
import json
import logging
from typing import List, Dict, Any, Optional, Final, Tuple
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from rako_mqtt_bridge import buttons, report
from rako_mqtt_bridge.blinds import measurement_topic, travel_time_topic
from rako_mqtt_bridge.const import __version__

_LOGGER = logging.getLogger(__name__)

@dataclass
class RakoBridgeInfo:
    """Rako bridge information from XML."""
    version: str
    build_date: str
    host_name: str
    host_ip: str
    host_mac: str
    hw_status: str
    db_version: str

@dataclass(frozen=True)
class RakoChannel:
    id: int
    name: str
    type: str
    levels: Optional[str] = None  # Hex string of levels for scenes

@dataclass(frozen=True)
class RakoScene:
    id: int
    name: str

@dataclass(frozen=True)
class RakoRoom:
    id: int
    name: str
    type: str
    mode: Optional[str] = None
    scenes: Dict[int, str] = field(default_factory=dict)  # scene_id -> scene_name
    channels: List[RakoChannel] = field(default_factory=list)


# Rooms of these types hold real motors. Rako setups also use the "Blinds"
# channel type for other relays, such as garden lights or valves
BLIND_ROOM_TYPES: Final[Tuple[str, ...]] = ("blinds", "curtain", "curtains")

BLIND_POSITION_CONFIG: Final[Dict[str, Any]] = {
    "position_topic": "~/state",
    "position_template": "{{ value_json.position | default('') }}",
    "set_position_topic": "~/position"
}


def is_blind(room: RakoRoom, channel: RakoChannel) -> bool:
    """Whether a channel is a motor that can be stopped and positioned."""
    channel_type = channel.type if channel.type != "default" else room.type
    return (room.type.lower() in BLIND_ROOM_TYPES
            and RakoDeviceType.get_mapping(channel_type)[0] == "cover")


def is_relay_light(room: RakoRoom, channel: RakoChannel) -> bool:
    """Whether a channel is a light on a blind module, which only knows on and off."""
    return room.type.lower() == "lights" and channel.type.lower() in BLIND_ROOM_TYPES


RELAY_LIGHT_CONFIG: Final[Dict[str, Any]] = {
    "command_topic": "~/command",
    "state_topic": "~/state",
    "payload_on": "OPEN",
    "payload_off": "CLOSE",
    "state_value_template":
        "{{ 'OPEN' if value_json.state == 'ON' and value_json.brightness | default(0) | int else 'CLOSE' }}"
}


class RakoDeviceType:
    """Mapping between Rako and Home Assistant device types."""
    
    MAPPINGS: Final[Dict[str, Tuple[str, Dict[str, Any]]]] = {
        "lights": ("light", {
            "schema": "json",
            "brightness": True,
            "color_mode": "brightness",
            "supported_color_modes": ["brightness"],
            "state_value_template": "{{ value_json.state }}",
            "brightness_value_template": "{{ value_json.brightness }}",
            "brightness_scale": 255,
            "state_topic": "~/state",
            "command_topic": "~/set",
            "brightness_command_topic": "~/set",
            "command_template": '{"state": "{{ value }}"}',
            "brightness_command_template": '{"state": "ON", "brightness": {{ value }}}'
        }),
        "switch": ("switch", {
            "schema": "json",
            "state_value_template": "{{ value_json.state }}",
            "command_topic": "~/set",
            "state_topic": "~/state",
            "payload_on": '{"state": "ON"}',
            "payload_off": '{"state": "OFF"}',
            # Add these values for better state handling
            "value_template": "{{ value_json.state }}",  # Add this
            "state_on": "ON",                           # Add this
            "state_off": "OFF",                         # Add this
            "optimistic": False
        }),
        "blinds": ("cover", {
            "device_class": "blind",
            "command_topic": "~/command",
            "payload_open": "OPEN",
            "payload_close": "CLOSE",
            "payload_stop": "STOP",
            # Only fades say which way a blind went. Other messages are ignored
            "value_template": "{{ value_json.cover | default('') }}",
            # The state is a best guess, so keep both direction buttons enabled
            "optimistic": True
        }),
        "curtain": ("cover", {
            "device_class": "curtain",
            "command_topic": "~/command",
            "payload_open": "OPEN",
            "payload_close": "CLOSE",
            "payload_stop": "STOP",
            # Only fades say which way a blind went. Other messages are ignored
            "value_template": "{{ value_json.cover | default('') }}",
            # The state is a best guess, so keep both direction buttons enabled
            "optimistic": True
        }),
        "slider": ("light", {
            "schema": "json",
            "brightness": True,
            "color_mode": "brightness",
            "supported_color_modes": ["brightness"],
            "state_value_template": "{{ value_json.state }}",
            "brightness_value_template": "{{ value_json.brightness }}",
            "brightness_scale": 255,
            "state_topic": "~/state",
            "command_topic": "~/set",
            "brightness_command_topic": "~/set",
            "command_template": '{"state": "{{ value }}"}',
            "brightness_command_template": '{"state": "ON", "brightness": {{ value }}}'
        }),
        "default": ("switch", {
            "schema": "json",
            "state_value_template": "{{ value_json.state }}",
            "command_topic": "~/set",
            "state_topic": "~/state",
            "payload_on": '{"state": "ON"}',
            "payload_off": '{"state": "OFF"}',
            # Add these values for better state handling
            "value_template": "{{ value_json.state }}",  # Add this
            "state_on": "ON",                           # Add this
            "state_off": "OFF",                         # Add this
            "optimistic": False
        })
    }

    @classmethod
    def get_mapping(cls, rako_type: str) -> Tuple[str, Dict[str, Any]]:
        """Get Home Assistant device type and config for Rako type."""
        rako_type = rako_type.lower()
        if rako_type in cls.MAPPINGS:
            return cls.MAPPINGS[rako_type]
        # Default to switch if type is unknown
        _LOGGER.warning(f"Unknown Rako device type: {rako_type}, defaulting to switch")
        return cls.MAPPINGS["default"]

class RakoDiscovery:
    """Handle device discovery for Rako integration."""

    TIMEOUT: Final[int] = 5
    BASE_SCHEMA: Final[Dict[str, Any]] = {
        "availability_topic": "rako/bridge/status",
        "payload_available": "online",
        "payload_not_available": "offline",
        "optimistic": False,
        "qos": 1
    }

    def __init__(self, mqtt_client: Any, rako_bridge_host: str):
        self.mqtt_client = mqtt_client
        self.rako_bridge_host = rako_bridge_host

    async def publish_config(self, discovery_topic: str, config: Dict[str, Any]) -> None:
        """Helper method to publish discovery config."""
        await self.mqtt_client.publish(
            discovery_topic,
            json.dumps(config),
            qos=1,
            retain=True
        )

    async def _get_bridge_configuration(self):
        """Get complete bridge configuration with single HTTP request."""
        from .http_client import bridge_http_client
        
        async with bridge_http_client(self.rako_bridge_host, timeout=self.TIMEOUT) as client:
            # Test connectivity first
            if not await client.test_connectivity():
                raise ConnectionError(f"Cannot connect to bridge at {self.rako_bridge_host}")
                
            # Get combined configuration
            return await client.get_bridge_configuration()

    def _parse_scene_element(self, scene_elem: ET.Element) -> Optional[RakoScene]:
        """Parse a scene element from the XML."""
        try:
            scene_id = int(scene_elem.get('id', '0'))
            scene_name = scene_elem.findtext('Name', f'Scene {scene_id}')
            return RakoScene(id=scene_id, name=scene_name)
        except Exception as e:
            _LOGGER.error(f"Failed to parse scene element: {e}")
            return None

    def _parse_channel_element(self, channel_elem: ET.Element) -> Optional[RakoChannel]:
        """Parse a channel element from the XML."""
        try:
            channel_id = int(channel_elem.get('id', '0'))
            channel_name = channel_elem.findtext('Name', f'Channel {channel_id}')
            channel_type = channel_elem.findtext('type', 'unknown').lower()
            levels = channel_elem.findtext('Levels')
            
            return RakoChannel(
                id=channel_id,
                name=channel_name,
                type=channel_type,
                levels=levels
            )
        except Exception as e:
            _LOGGER.error(f"Failed to parse channel element: {e}")
            return None

    def _parse_room_element(self, room_elem: ET.Element) -> Optional[RakoRoom]:
        """Parse a room element from the XML."""
        try:
            room_id = int(room_elem.get('id', '0'))
            room_type = room_elem.findtext('Type', 'Unknown')
            room_name = room_elem.findtext('Title', f'Room {room_id}')
            room_mode = room_elem.findtext('mode')
            
            # Parse scenes
            scenes = {}
            for scene_elem in room_elem.findall('Scene'):
                scene = self._parse_scene_element(scene_elem)
                if scene:
                    scenes[scene.id] = scene.name
            
            # Parse channels
            channels = []
            for channel_elem in room_elem.findall('Channel'):
                channel = self._parse_channel_element(channel_elem)
                if channel:
                    channels.append(channel)

            return RakoRoom(
                id=room_id,
                name=room_name,
                type=room_type,
                mode=room_mode,
                scenes=scenes,
                channels=sorted(channels, key=lambda x: x.id)
            )
        except Exception as e:
            _LOGGER.error(f"Failed to parse room element: {e}")
            return None

    async def _async_publish_room_config(self, room: RakoRoom) -> None:
        """Publish discovery configuration for a room."""
        _LOGGER.debug(f"Publishing room config for room {room.id} ({room.type})")
        # We really do skip room-level config now
        return

    def _room_device(self, room: RakoRoom) -> Dict[str, Any]:
        return {
            "identifiers": [f"rako_room_{room.id}"],
            "name": room.name,
            "model": f"Rako {room.type}",
            "manufacturer": "Rako",
            "sw_version": "rakomqtt",
            "via_device": f"rako_bridge_{self.rako_bridge_host}",  # Link to bridge as parent device
        }

    async def _publish_button_config(self, room: RakoRoom) -> None:
        """Publish an event entity for the wall panels of a room."""
        await self.publish_config(
            f"homeassistant/event/rako_room_{room.id}_button/config",
            {
                "name": "Wall panel",
                "unique_id": f"rako_room_{room.id}_button",
                "device_class": "button",
                "state_topic": buttons.topic(room.id),
                "event_types": buttons.event_types({1, 2, 3, 4, *room.scenes} - {0}),
                "availability_topic": "rako/bridge/status",
                "qos": 1,
                "device": self._room_device(room)
            }
        )

    async def _publish_travel_time_config(self, room: RakoRoom, channel: RakoChannel) -> None:
        """Publish the settings of a blind, shown on its device page."""
        unique_id = f"rako_room_{room.id}_channel_{channel.id}"
        common = {
            "availability_topic": "rako/bridge/status",
            "qos": 1,
            "device": self._room_device(room)
        }
        await self.publish_config(f"homeassistant/number/{unique_id}_travel_time/config", {
            "name": f"{channel.name} travel time",
            "unique_id": f"{unique_id}_travel_time",
            "state_topic": travel_time_topic(room.id, channel.id),
            "command_topic": f"{travel_time_topic(room.id, channel.id)}/set",
            "device_class": "duration",
            "unit_of_measurement": "s",
            "min": 1,
            "max": 600,
            "step": 0.1,
            "mode": "box",
            "entity_category": "config",
            **common
        })
        await self.publish_config(f"homeassistant/button/{unique_id}_measure/config", {
            # Not a config entity, because few people would find it there
            "name": f"Measure {channel.name}",
            "unique_id": f"{unique_id}_measure",
            "command_topic": f"rako/room/{room.id}/channel/{channel.id}/measure",
            "icon": "mdi:timer-outline",
            **common
        })
        await self.publish_config(f"homeassistant/sensor/{unique_id}_measurement/config", {
            "name": f"{channel.name} measurement",
            "unique_id": f"{unique_id}_measurement",
            "state_topic": measurement_topic(room.id, channel.id),
            "icon": "mdi:timer-outline",
            **common
        })

    async def _async_publish_channel_config(self, room: RakoRoom, channel: RakoChannel) -> None:
        """Publish discovery configuration for a specific channel."""
        try:
            # Determine device type based on channel and room
            if channel.id == 0:
                # For channel 0, use room type
                device_type = room.type
                display_name = f"{room.name} (All)"
            else:
                # For specific channels, use channel type if not Default, otherwise use room type
                device_type = channel.type if channel.type.lower() != "default" else room.type
                display_name = f"{channel.name}"

            ha_type, type_config = RakoDeviceType.get_mapping(device_type)
            if room.type.lower() in BLIND_ROOM_TYPES and ha_type == "cover":
                type_config = {**type_config, **BLIND_POSITION_CONFIG}
            unique_id = f"rako_room_{room.id}_channel_{channel.id}"
            if is_relay_light(room, channel):
                ha_type, type_config = "light", RELAY_LIGHT_CONFIG
                # Remove the cover that earlier versions made of it
                await self.mqtt_client.publish(f"homeassistant/cover/{unique_id}/config", "", qos=1, retain=True)

            base_topic = f"rako/room/{room.id}/channel/{channel.id}"

            # Replace ~ with actual base topic in type_config
            processed_config = {}
            for key, value in type_config.items():
                if isinstance(value, str) and "~" in value:
                    processed_config[key] = value.replace("~", base_topic)
                else:
                    processed_config[key] = value

            config = {
                "name": display_name,
                "unique_id": unique_id,
                "state_topic": f"{base_topic}/state",
                "command_topic": f"{base_topic}/set",
                "device": self._room_device(room),
                **self.BASE_SCHEMA,
                **processed_config
            }

            _LOGGER.debug(f"Publishing discovery config for {display_name}:")
            _LOGGER.debug(json.dumps(config, indent=2))

            discovery_topic = f"homeassistant/{ha_type}/{unique_id}/config"
            await self.publish_config(discovery_topic, config)
            _LOGGER.debug(f"Published {ha_type} device config for {display_name}")

        except Exception as e:
            _LOGGER.error(f"Failed to publish channel config: {e}")
            raise

    async def async_publish_discovery_configs(self) -> List[RakoRoom]:
        """Query Rako bridge, publish discovery info for all devices and return the rooms."""
        _LOGGER.info(f"Starting discovery for Rako bridge at {self.rako_bridge_host}")

        try:
            # Get complete bridge configuration with single HTTP request
            config = await self._get_bridge_configuration()
            bridge_info = config.bridge_info
            rooms = config.rooms

            # Publish bridge device info
            await self.publish_config(
                "homeassistant/device/rako_bridge/config",
                {
                    "device": {
                        "identifiers": [f"rako_bridge_{self.rako_bridge_host}"],
                        "name": bridge_info.host_name,
                        "manufacturer": "Rako",
                        "model": "Bridge",
                        "sw_version": bridge_info.version,
                        "hw_version": bridge_info.hw_status,
                        "configuration_url": f"http://{self.rako_bridge_host}"
                    },
                    "origin": {"name": "rakomqtt", "sw_version": __version__},
                    "components": {
                        "status": {
                            "platform": "binary_sensor",
                            "unique_id": "rako_bridge_status",
                            "name": "MQTT link",
                            "device_class": "connectivity",
                            "entity_category": "diagnostic",
                            "state_topic": "rako/bridge/status",
                            "payload_on": "online",
                            "payload_off": "offline"
                        }
                    }
                }
            )

            _LOGGER.info(f"Found {len(rooms)} rooms in bridge configuration")
            report.layout(bridge_info, rooms)

            for room in rooms:
                _LOGGER.debug(f"Processing room: {room}")
                try:
                    # Process all channels including channel 0
                    await self._async_publish_channel_config(
                        room,
                        RakoChannel(0, "All Channels", "master")
                    )
                    await self._publish_button_config(room)
                    for channel in room.channels:
                        await self._async_publish_channel_config(room, channel)
                        if is_blind(room, channel):
                            await self._publish_travel_time_config(room, channel)
                except Exception as e:
                    _LOGGER.error(f"Failed to process room {room.id}: {e}")
                    continue

            _LOGGER.info("Discovery configuration completed successfully")
            return rooms

        except Exception as e:
            _LOGGER.error(f"Failed to complete discovery: {e}", exc_info=True)
            raise
