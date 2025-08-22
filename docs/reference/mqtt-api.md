# Rako MQTT Bridge - MQTT API Reference

## Overview

This document provides a comprehensive reference for the MQTT API used by the Rako MQTT Bridge, including topic structures, message formats, payload schemas, and integration patterns with Home Assistant.

## API Architecture

### Topic Hierarchy
```
rako/                           # Base namespace
├── bridge/                     # Bridge management topics
│   ├── status                  # Bridge availability status
│   ├── version                 # Bridge version information
│   ├── health                  # Bridge health status
│   └── config/                 # Bridge configuration topics
├── room/                       # Room-based device topics
│   └── {room_id}/              # Individual room namespace (1-1023)
│       ├── status              # Room-wide status
│       ├── config              # Room configuration
│       └── channel/            # Channel-based topics
│           └── {channel_id}/   # Individual channel (0-255)
│               ├── set         # Command topic
│               ├── state       # State topic
│               ├── command     # Cover command topic
│               ├── config      # Channel configuration
│               └── attributes  # Channel attributes
└── system/                     # System-wide topics
    ├── discovery               # Discovery control
    ├── logs                    # System logs
    └── metrics                 # Performance metrics
```

### Channel Mapping Behavior

**Channel 0 (Room Master)**:
- Physical Rako controls often operate on Channel 0 (room master)
- Channel 0 commands affect all channels in the room
- Home Assistant entities are typically mapped to specific channels (1-4)
- Results in physical control → Channel 0 → HA entities don't update

**Channel-Specific Entities**:
- Home Assistant creates entities for channels 1-255 based on bridge configuration
- Each channel represents a specific device or control group
- Commands to specific channels update only that channel's entity

**Integration Considerations**:
```
Physical Switch → Channel 0 Topic → rako/room/73/channel/0/state
Home Assistant Entity → Channel 4 → rako/room/73/channel/4/state
Result: Physical control doesn't update HA entity state
```

### Home Assistant Discovery Topics
```
homeassistant/                  # HA discovery namespace
├── light/                      # Light entities
│   └── rako_{room}_{channel}/  # Individual light
│       ├── config              # Entity configuration
│       └── attributes          # Entity attributes
├── switch/                     # Switch entities
│   └── rako_{room}_{channel}/
│       └── config
├── cover/                      # Cover entities
│   └── rako_{room}_{channel}/
│       └── config
└── sensor/                     # Sensor entities (future)
    └── rako_{room}_{channel}/
        └── config
```

## Bridge Management API

### Bridge Status Topics

#### Bridge Availability
```
Topic: rako/bridge/status
QoS: 1
Retain: true
```

**Payload Values:**
- `online` - Bridge is operational and connected
- `offline` - Bridge is not operational (Last Will Testament)

**Example:**
```json
{
  "status": "online",
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime_seconds": 3600,
  "connected_since": "2024-01-15T09:30:00Z"
}
```

#### Bridge Version Information
```
Topic: rako/bridge/version
QoS: 1
Retain: true
```

**Payload Schema:**
```json
{
  "bridge_version": "0.2.0",
  "protocol_version": "1.0",
  "build_date": "2024-01-15",
  "git_commit": "abc123",
  "supported_features": [
    "udp_protocol",
    "telnet_fallback", 
    "auto_discovery",
    "scene_support",
    "fade_rates"
  ]
}
```

#### Bridge Health Status
```
Topic: rako/bridge/health
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "status": "healthy",
  "last_check": "2024-01-15T10:30:00Z",
  "rako_bridge_connected": true,
  "mqtt_connected": true,
  "udp_port_open": true,
  "telnet_available": true,
  "active_devices": 15,
  "pending_commands": 2,
  "failed_commands_last_hour": 1,
  "memory_usage_mb": 45,
  "cpu_usage_percent": 12
}
```

### Bridge Configuration Topics

#### Bridge Configuration Update
```
Topic: rako/bridge/config/set
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "log_level": "INFO",
  "discovery_interval": 300,
  "health_check_interval": 30,
  "command_timeout": 5,
  "max_retries": 3,
  "default_fade_rate": "medium"
}
```

#### Bridge Configuration Status
```
Topic: rako/bridge/config/state
QoS: 1
Retain: true
```

**Payload Schema:**
```json
{
  "current_config": {
    "log_level": "INFO",
    "discovery_interval": 300,
    "health_check_interval": 30,
    "command_timeout": 5,
    "max_retries": 3,
    "default_fade_rate": "medium"
  },
  "config_source": "file",
  "last_updated": "2024-01-15T10:30:00Z"
}
```

## Device Control API

### Light Control

#### Light Command Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/set
QoS: 1
Retain: false
```

**Basic Light Control Payload:**
```json
{
  "state": "ON",
  "brightness": 255,
  "transition": 2
}
```

**Scene Control Payload:**
```json
{
  "scene": 1,
  "transition": 3
}
```

**Advanced Light Control Payload:**
```json
{
  "state": "ON",
  "brightness": 180,
  "transition": 5,
  "fade_rate": "slow",
  "color_temp": 3000,
  "rgb_color": [255, 255, 255],
  "effect": "none"
}
```

#### Light State Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/state  
QoS: 1
Retain: true
```

**State Payload Schema:**
```json
{
  "state": "ON",
  "brightness": 180,
  "scene": 2,
  "transition_remaining": 1.5,
  "fade_rate": "medium",
  "last_updated": "2024-01-15T10:30:00Z",
  "source": "physical_button",
  "response_time_ms": 85
}
```

**Enhanced State Payloads (v0.3.1+):**

*FADE Commands (Physical Controls):*
```json
{
  "state": "ON",
  "brightness": 128,
  "action": "fade",
  "source": "physical_control"
}
```

*STOP Commands (Physical Controls):*
```json
{
  "action": "stopped",
  "source": "physical_control"
}
```

*SET_SCENE Commands:*
```json
{
  "state": "ON",
  "brightness": 255,
  "scene": 1,
  "source": "physical_button"
}
```

*STATUS_UPDATE Commands:*
```json
{
  "state": "ON",
  "brightness": 192,
  "update_type": "status",
  "source": "bridge_broadcast"
}
```

### Switch Control

#### Switch Command Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/set
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "state": "ON"
}
```

#### Switch State Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/state
QoS: 1
Retain: true
```

**State Payload Schema:**
```json
{
  "state": "ON",
  "last_updated": "2024-01-15T10:30:00Z",
  "source": "mqtt_command",
  "response_time_ms": 120
}
```

### Cover Control

#### Cover Command Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/command
QoS: 1
Retain: false
```

**Basic Cover Commands:**
```json
"OPEN"
```
```json
"CLOSE"
```
```json
"STOP"
```

#### Cover Position Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/set
QoS: 1
Retain: false
```

**Position Control Payload:**
```json
{
  "position": 50,
  "tilt_position": 25
}
```

#### Cover State Topic
```
Topic: rako/room/{room_id}/channel/{channel_id}/state
QoS: 1
Retain: true
```

**State Payload Schema:**
```json
{
  "state": "open",
  "position": 75,
  "tilt_position": 0,
  "action": "opening",
  "last_updated": "2024-01-15T10:30:00Z",
  "source": "mqtt_command"
}
```

## Home Assistant Discovery API

### Light Discovery Configuration

#### Discovery Topic
```
Topic: homeassistant/light/rako_{room_id}_{channel_id}/config
QoS: 2
Retain: true
```

**Light Discovery Payload:**
```json
{
  "name": "Living Room Main Lights",
  "unique_id": "rako_room_1_channel_1",
  "schema": "json",
  "brightness": true,
  "brightness_scale": 255,
  "supported_color_modes": ["brightness"],
  "state_topic": "rako/room/1/channel/1/state",
  "command_topic": "rako/room/1/channel/1/set",
  "brightness_command_topic": "rako/room/1/channel/1/set",
  "state_value_template": "{{ value_json.state }}",
  "brightness_value_template": "{{ value_json.brightness }}",
  "command_template": "{\"state\": \"{{ value }}\"}",
  "brightness_command_template": "{\"state\": \"ON\", \"brightness\": {{ value }}}",
  "availability_topic": "rako/bridge/status",
  "payload_available": "online",
  "payload_not_available": "offline",
  "device": {
    "identifiers": ["rako_room_1"],
    "name": "Living Room",
    "model": "Rako Lights",
    "manufacturer": "Rako",
    "sw_version": "rakomqtt",
    "via_device": "rako_bridge_192.168.1.100"
  },
  "qos": 1,
  "optimistic": false
}
```

### Switch Discovery Configuration

#### Discovery Topic
```
Topic: homeassistant/switch/rako_{room_id}_{channel_id}/config
QoS: 2
Retain: true
```

**Switch Discovery Payload:**
```json
{
  "name": "Kitchen Outlets",
  "unique_id": "rako_room_2_channel_1",
  "schema": "json",
  "state_topic": "rako/room/2/channel/1/state",
  "command_topic": "rako/room/2/channel/1/set",
  "state_value_template": "{{ value_json.state }}",
  "value_template": "{{ value_json.state }}",
  "state_on": "ON",
  "state_off": "OFF",
  "payload_on": "{\"state\": \"ON\"}",
  "payload_off": "{\"state\": \"OFF\"}",
  "availability_topic": "rako/bridge/status",
  "payload_available": "online", 
  "payload_not_available": "offline",
  "device": {
    "identifiers": ["rako_room_2"],
    "name": "Kitchen",
    "model": "Rako Switch",
    "manufacturer": "Rako",
    "sw_version": "rakomqtt",
    "via_device": "rako_bridge_192.168.1.100"
  },
  "qos": 1,
  "optimistic": false
}
```

### Cover Discovery Configuration

#### Discovery Topic
```
Topic: homeassistant/cover/rako_{room_id}_{channel_id}/config
QoS: 2
Retain: true
```

**Cover Discovery Payload:**
```json
{
  "name": "Master Bedroom Blinds",
  "unique_id": "rako_room_3_channel_1",
  "schema": "json",
  "device_class": "blind",
  "position_template": "{{ value_json.position }}",
  "tilt_command_template": "{{ tilt }}",
  "set_position_template": "{{ position }}",
  "command_topic": "rako/room/3/channel/1/command",
  "position_topic": "rako/room/3/channel/1/state",
  "set_position_topic": "rako/room/3/channel/1/set",
  "tilt_command_topic": "rako/room/3/channel/1/set",
  "tilt_status_topic": "rako/room/3/channel/1/state",
  "payload_open": "OPEN",
  "payload_close": "CLOSE", 
  "payload_stop": "STOP",
  "position_open": 100,
  "position_closed": 0,
  "state_open": "open",
  "state_closed": "closed",
  "availability_topic": "rako/bridge/status",
  "payload_available": "online",
  "payload_not_available": "offline",
  "device": {
    "identifiers": ["rako_room_3"],
    "name": "Master Bedroom",
    "model": "Rako Blinds",
    "manufacturer": "Rako", 
    "sw_version": "rakomqtt",
    "via_device": "rako_bridge_192.168.1.100"
  },
  "qos": 1,
  "optimistic": false
}
```

## System API

### Discovery Control

#### Trigger Device Discovery
```
Topic: rako/system/discovery/trigger
QoS: 1
Retain: false
```

**Payload:**
```json
{
  "action": "discover",
  "force_refresh": true,
  "room_filter": [1, 2, 3],
  "device_types": ["lights", "switches", "covers"]
}
```

#### Discovery Status
```
Topic: rako/system/discovery/status
QoS: 1
Retain: true
```

**Payload Schema:**
```json
{
  "status": "completed",
  "last_discovery": "2024-01-15T10:30:00Z",
  "devices_found": 15,
  "rooms_processed": 5,
  "discovery_duration_ms": 2500,
  "errors": []
}
```

### System Metrics

#### Performance Metrics
```
Topic: rako/system/metrics
QoS: 0
Retain: false
```

**Payload Schema:**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime_seconds": 86400,
  "commands_processed": 1250,
  "commands_failed": 5,
  "avg_response_time_ms": 95,
  "udp_packets_sent": 1200,
  "udp_packets_received": 1195,
  "telnet_commands": 50,
  "telnet_fallback_rate": 4,
  "memory_usage_mb": 48,
  "cpu_usage_percent": 15,
  "active_connections": 3
}
```

### System Logs

#### Log Stream
```
Topic: rako/system/logs/{level}
QoS: 0
Retain: false
```

**Log Levels:**
- `debug`
- `info` 
- `warning`
- `error`
- `critical`

**Payload Schema:**
```json
{
  "timestamp": "2024-01-15T10:30:15.123Z",
  "level": "INFO",
  "component": "rako_bridge", 
  "message": "Device state updated",
  "context": {
    "room_id": 1,
    "channel_id": 1,
    "old_state": "OFF",
    "new_state": "ON",
    "source": "physical_button"
  }
}
```

## Event API

### Device Events

#### Button Press Events
```
Topic: rako/room/{room_id}/channel/{channel_id}/events
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "event_type": "button_press",
  "timestamp": "2024-01-15T10:30:00Z",
  "button_id": 1,
  "press_type": "single",
  "scene_activated": 2,
  "room_id": 1,
  "channel_id": 1,
  "device_type": "keypad"
}
```

#### Device State Change Events
```
Topic: rako/room/{room_id}/channel/{channel_id}/events
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "event_type": "state_change",
  "timestamp": "2024-01-15T10:30:00Z",
  "room_id": 1,
  "channel_id": 1,
  "old_state": {
    "state": "OFF",
    "brightness": 0
  },
  "new_state": {
    "state": "ON", 
    "brightness": 180
  },
  "source": "mqtt_command",
  "response_time_ms": 85
}
```

## Error and Status API

### Error Reporting

#### Error Messages
```
Topic: rako/system/errors
QoS: 1
Retain: false
```

**Payload Schema:**
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "error_code": "E001",
  "severity": "warning",
  "category": "network", 
  "message": "UDP timeout, falling back to telnet",
  "context": {
    "room_id": 1,
    "channel_id": 1,
    "command": "SET_LEVEL",
    "retry_count": 2
  },
  "resolution": "Command completed via telnet"
}
```

### Connection Status

#### Rako Bridge Connection
```
Topic: rako/system/connection/bridge
QoS: 1
Retain: true
```

**Payload Schema:**
```json
{
  "status": "connected",
  "method": "udp",
  "last_seen": "2024-01-15T10:30:00Z",
  "bridge_ip": "192.168.1.100",
  "response_time_ms": 45,
  "connection_quality": "excellent",
  "fallback_available": true
}
```

#### MQTT Connection Status
```
Topic: rako/system/connection/mqtt
QoS: 1
Retain: true
```

**Payload Schema:**
```json
{
  "status": "connected",
  "broker": "192.168.1.15:1883",
  "client_id": "rako_bridge_001",
  "session_present": true,
  "last_ping": "2024-01-15T10:29:50Z",
  "messages_sent": 1250,
  "messages_received": 450
}
```

## Message Schemas and Validation

### JSON Schema Definitions

#### Command Message Schema
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "state": {
      "type": "string",
      "enum": ["ON", "OFF"]
    },
    "brightness": {
      "type": "integer",
      "minimum": 0,
      "maximum": 255
    },
    "scene": {
      "type": "integer",
      "minimum": 0,
      "maximum": 16
    },
    "transition": {
      "type": "number",
      "minimum": 0,
      "maximum": 60
    },
    "fade_rate": {
      "type": "string",
      "enum": ["instant", "fast", "medium", "slow", "very_slow", "extra_slow"]
    }
  },
  "anyOf": [
    {"required": ["state"]},
    {"required": ["scene"]},
    {"required": ["brightness"]}
  ]
}
```

#### State Message Schema
```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["state", "last_updated"],
  "properties": {
    "state": {
      "type": "string",
      "enum": ["ON", "OFF", "open", "closed", "opening", "closing", "stopped"]
    },
    "brightness": {
      "type": "integer",
      "minimum": 0,
      "maximum": 255
    },
    "position": {
      "type": "integer", 
      "minimum": 0,
      "maximum": 100
    },
    "scene": {
      "type": "integer",
      "minimum": 0,
      "maximum": 16
    },
    "last_updated": {
      "type": "string",
      "format": "date-time"
    },
    "source": {
      "type": "string",
      "enum": ["mqtt_command", "physical_button", "scene_activation", "system"]
    },
    "response_time_ms": {
      "type": "number",
      "minimum": 0
    }
  }
}
```

## Rate Limiting and QoS Guidelines

### Topic QoS Recommendations

| Topic Pattern | QoS | Retain | Reason |
|---------------|-----|---------|---------|
| `*/set` | 1 | false | Commands need delivery guarantee |
| `*/state` | 1 | true | States should be retained |
| `*/command` | 1 | false | Cover commands need guarantee |
| `*/config` | 2 | true | Discovery configs must be delivered |
| `*/status` | 1 | true | Status should be retained |
| `*/events` | 1 | false | Events are time-sensitive |
| `*/metrics` | 0 | false | Metrics are high-frequency |
| `*/logs/*` | 0 | false | Logs are high-volume |

### Rate Limiting Guidelines

#### Command Rate Limits
- **Per Device**: Maximum 10 commands/second
- **Per Room**: Maximum 50 commands/second  
- **System Wide**: Maximum 100 commands/second
- **Burst Limit**: 20 commands in 1 second window

#### Message Size Limits
- **Command Messages**: 1KB maximum
- **State Messages**: 2KB maximum
- **Discovery Messages**: 8KB maximum
- **Log Messages**: 4KB maximum

## Integration Examples

### Home Assistant Automation Example
```yaml
automation:
  - alias: "Movie Night Scene"
    trigger:
      platform: state
      entity_id: input_boolean.movie_mode
      to: 'on'
    action:
      - service: mqtt.publish
        data:
          topic: "rako/room/1/channel/0/set"
          payload: |
            {
              "scene": 3,
              "transition": 5
            }
      - service: mqtt.publish
        data:
          topic: "rako/room/1/channel/2/command"
          payload: "CLOSE"
```

### Node-RED Flow Example
```json
[
  {
    "id": "mqtt-in",
    "type": "mqtt in",
    "topic": "rako/room/+/channel/+/state",
    "qos": "1",
    "broker": "mqtt-broker"
  },
  {
    "id": "process-state", 
    "type": "function",
    "func": "const topic = msg.topic;\nconst payload = JSON.parse(msg.payload);\nconst parts = topic.split('/');\nconst room = parts[2];\nconst channel = parts[4];\n\nif (payload.state === 'ON' && payload.brightness > 200) {\n  msg.topic = `alerts/bright-light`;\n  msg.payload = `Bright light detected in room ${room}`;\n  return msg;\n}\nreturn null;"
  }
]
```

### Python Client Example
```python
import paho.mqtt.client as mqtt
import json
import time

class RakoMQTTClient:
    def __init__(self, broker_host, broker_port=1883):
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.connect(broker_host, broker_port, 60)
        
    def on_connect(self, client, userdata, flags, rc):
        print(f"Connected to MQTT broker with result code {rc}")
        client.subscribe("rako/room/+/channel/+/state")
        
    def on_message(self, client, userdata, msg):
        topic = msg.topic
        payload = json.loads(msg.payload.decode())
        print(f"Received: {topic} -> {payload}")
        
    def set_light(self, room, channel, brightness, transition=2):
        topic = f"rako/room/{room}/channel/{channel}/set"
        payload = {
            "state": "ON" if brightness > 0 else "OFF",
            "brightness": brightness,
            "transition": transition
        }
        self.client.publish(topic, json.dumps(payload))
        
    def activate_scene(self, room, scene, transition=3):
        topic = f"rako/room/{room}/channel/0/set"
        payload = {
            "scene": scene,
            "transition": transition
        }
        self.client.publish(topic, json.dumps(payload))

# Usage
client = RakoMQTTClient("192.168.1.15")
client.set_light(1, 1, 180, 2)
client.activate_scene(1, 2, 3)
client.client.loop_forever()
```

## Troubleshooting API Issues

### Common MQTT Issues

#### Message Not Received
1. **Check QoS levels** - Ensure sender and receiver QoS match
2. **Verify topic subscriptions** - Check wildcard patterns
3. **Check retain flags** - State messages should be retained
4. **Monitor broker logs** - Check for authentication issues

#### Discovery Not Working
1. **Check discovery topic format** - Must match HA expectations
2. **Verify payload schema** - Use JSON schema validation
3. **Check retain flag** - Discovery messages must be retained
4. **Monitor HA logs** - Check for entity creation errors

#### High Latency
1. **Check network connectivity** - Test ping times to broker
2. **Monitor message queue depth** - Check for backlog
3. **Verify QoS settings** - Higher QoS increases latency
4. **Check broker performance** - Monitor broker metrics

### Diagnostic Commands

#### Test MQTT Connectivity
```bash
# Test basic connectivity
mosquitto_pub -h localhost -t test -m "hello"

# Subscribe to all Rako topics
mosquitto_sub -h localhost -t "rako/+/+/+" -v

# Test discovery messages
mosquitto_sub -h localhost -t "homeassistant/+/+/config" -v

# Monitor bridge status
mosquitto_sub -h localhost -t "rako/bridge/+" -v
```

#### Validate Message Format
```bash
# Test command message
mosquitto_pub -h localhost -t "rako/room/1/channel/1/set" \
  -m '{"state": "ON", "brightness": 255, "transition": 2}'

# Test scene command
mosquitto_pub -h localhost -t "rako/room/1/channel/0/set" \
  -m '{"scene": 2, "transition": 3}'

# Test cover command
mosquitto_pub -h localhost -t "rako/room/3/channel/1/command" -m "OPEN"
```

## API Versioning and Compatibility

### Current API Version: 1.0
- **Stability**: Stable
- **Compatibility**: Backward compatible
- **Support**: Fully supported

### Version History
- **v1.0**: Initial stable API release
- **v0.9**: Beta API with discovery support
- **v0.8**: Alpha API with basic functionality

### Future API Changes
- **v1.1**: Enhanced color support for RGB/CCT devices
- **v1.2**: Sensor device support
- **v2.0**: Major revision with new features (backward compatible)

---

**API Version**: 1.1  
**Last Updated**: August 2024  
**Bridge Version**: 0.3.1+  
**Protocol Support**: UDP, Telnet, HTTP, MQTT  
**New Features**: FADE/STOP command support, Level cache monitoring, Enhanced physical control integration