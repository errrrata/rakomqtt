# Rako MQTT Bridge Add-on API Documentation

## Overview

The Rako MQTT Bridge Home Assistant Add-on provides integration APIs designed primarily for Home Assistant, but also supports direct access:

1. **MQTT API**: Primary interface for Home Assistant integration and device control
2. **Home Assistant Discovery**: Automatic device registration via MQTT discovery protocol  
3. **Rako Protocol Interface**: Direct bridge communication (UDP/Telnet)
4. **Add-on Management**: Home Assistant Supervisor integration APIs

## MQTT API (Primary Interface)

### Home Assistant Integration

The add-on integrates with Home Assistant through MQTT, providing automatic device discovery and state synchronization.

#### Discovery Topics
```
homeassistant/{domain}/{unique_id}/config
```

Where:
- `{domain}`: light, switch, cover, etc.
- `{unique_id}`: rako_room_{id}_channel_{id}

Example discovery payload:
```json
{
    "name": "Living Room Light",
    "unique_id": "rako_room_1_channel_1", 
    "device_class": "light",
    "schema": "json",
    "brightness": true,
    "command_topic": "rako/room/1/channel/1/set",
    "state_topic": "rako/room/1/channel/1/state",
    "availability_topic": "rako/bridge/status"
}
```

## HTTP API

### Metrics Endpoint

```
GET /metrics
```

Returns Prometheus-formatted metrics:
```
# HELP rako_devices_total Total number of Rako devices
# TYPE rako_devices_total gauge
rako_devices_total 12

# HELP rako_commands_total Total number of commands sent
# TYPE rako_commands_total counter
rako_commands_total 1234

# HELP rako_bridge_connected Bridge connection status
# TYPE rako_bridge_connected gauge
rako_bridge_connected 1
```

### Health Check Endpoint

```
GET /health
```

Returns:
```json
{
    "status": "healthy",
    "checks": {
        "rako_bridge": {
            "status": "healthy",
            "latency": 5
        },
        "mqtt_broker": {
            "status": "healthy",
            "latency": 2
        },
        "database": {
            "status": "healthy",
            "latency": 1
        }
    },
    "timestamp": 1234567890
}
```

## Error Handling

### Error Codes

| Code  | Description                     | Resolution                           |
|-------|---------------------------------|--------------------------------------|
| E1001 | Command validation failed       | Check command parameters             |
| E1002 | Device not found               | Verify device ID                     |
| E1003 | Bridge connection failed        | Check network connectivity          |
| E1004 | Rate limit exceeded            | Reduce request frequency             |
| E1005 | Authentication failed          | Check API token                      |

### Error Response Format

WebSocket:
```json
{
    "type": "error",
    "data": {
        "code": "E1001",
        "message": "Invalid command parameters",
        "details": {
            "parameter": "level",
            "error": "Must be between 0 and 255"
        }
    }
}
```

HTTP:
```json
{
    "error": {
        "code": "E1001",
        "message": "Invalid command parameters",
        "details": {
            "parameter": "level",
            "error": "Must be between 0 and 255"
        }
    }
}
```

## Rate Limiting

- WebSocket API: 60 messages per minute per connection
- HTTP API: 60 requests per minute per IP
- MQTT: No rate limiting

Rate limit responses:
```json
{
    "error": {
        "code": "E1004",
        "message": "Rate limit exceeded",
        "details": {
            "limit": 60,
            "remaining": 0,
            "reset": 1234567890
        }
    }
}
```

## Security

### Authentication

1. API Token:
```http
Authorization: Bearer your-token-here
```

2. MQTT Authentication:
```
Username: mqtt-username
Password: mqtt-password
```

### IP Restrictions

Configure allowed IPs in `.env`:
```
ALLOWED_IPS=192.168.1.0/24,10.0.0.0/8
```

## Examples

### 1. Turn on a light

WebSocket:
```javascript
// Send
{
    "type": "device_command",
    "deviceId": "1_1",
    "command": "set_level",
    "params": { "level": 255 }
}

// Receive
{
    "type": "device.state_changed",
    "data": {
        "deviceId": "1_1",
        "state": { "level": 255 }
    }
}
```

MQTT:
```
# Publish to
rako/1/1/set
{"state": "ON", "brightness": 255}

# Receive on
rako/1/1/state
{"state": "ON", "brightness": 255}
```

### 2. Set scene with fade

WebSocket:
```javascript
{
    "type": "scene_command",
    "roomId": 1,
    "sceneId": 2,
    "params": {
        "fade_time": 3
    }
}
```

MQTT:
```
rako/1/scene/set
{
    "scene": 2,
    "fade_time": 3
}
```

### 3. Set color temperature

WebSocket:
```javascript
{
    "type": "device_command",
    "deviceId": "1_1",
    "command": "set_color_temp",
    "params": {
        "temperature": 2700
    }
}
```

MQTT:
```
rako/1/1/set
{
    "color_temp": 2700
}
```type": "message_type",
    "data": {},
    "timestamp": 1234567890
}
```

### Available Commands

#### 1. Device Control

```json
// Get all devices
{
    "type": "get_devices"
}

// Get devices in a room
{
    "type": "get_devices",
    "roomId": 1
}

// Control device
{
    "type": "device_command",
    "deviceId": "1_1",
    "command": "set_level",
    "params": {
        "level": 255
    }
}

// Set color
{
    "type": "device_command",
    "deviceId": "1_1",
    "command": "set_color",
    "params": {
        "red": 255,
        "green": 128,
        "blue": 0
    }
}
```

#### 2. Scene Control

```json
// Get scenes
{
    "type": "get_scenes",
    "roomId": 1
}

// Activate scene
{
    "type": "scene_command",
    "roomId": 1,
    "sceneId": 1
}
```

#### 3. System Status

```json
// Get system status
{
    "type": "get_status"
}

// Subscribe to events
{
    "type": "subscribe",
    "events": ["device.state_changed", "bridge.status"]
}
```

### Event Types

1. Device Events
```json
// Device state changed
{
    "type": "device.state_changed",
    "data": {
        "deviceId": "1_1",
        "state": {
            "level": 255,
            "colorTemp": 2700
        }
    }
}

// Device discovered
{
    "type": "device.discovered",
    "data": {
        "device": {
            "id": "1_1",
            "type": "dimmer",
            "name": "Living Room Light"
        }
    }
}
```

2. System Events
```json
// Bridge status
{
    "type": "bridge.status",
    "data": {
        "rako": true,
        "mqtt": true
    }
}

// Error event
{
    "type": "error",
    "data": {
        "message": "Command failed",
        "code": "E1001"
    }
}
```

## MQTT API

### Topics

#### 1. Device Control

```
# Set device state
rako/{room_id}/{channel}/set
Payload: {"state": "ON", "brightness": 255}

# Get device state
rako/{room_id}/{channel}/state
Payload: {"state": "ON", "brightness": 255}

# Set color
rako/{room_id}/{channel}/set
Payload: {"color": {"r": 255, "g": 128, "b": 0}}
```

#### 2. Scene Control

```
# Activate scene
rako/{room_id}/scene/set
Payload: {"scene": 1}
```

#### 3. Home Assistant Discovery

```
homeassistant/light/rako_{room_id}_{channel}/config
Payload: {
    "name": "Living Room Light",
    "unique_id": "rako_1_1",
    "device_class": "light",
    "schema": "json",
    "brightness": true,
    "color_mode": true,
    "command_topic": "rako/1/1/set",
    "state_topic": "rako/1/1/state"
}
```

### Payload Formats

#### 1. Device State

```json
{
    "state": "ON",         // ON/OFF
    "brightness": 255,     // 0-255
    "color_temp": 2700,    // 2700-6500K
    "rgb_color": {
        "r": 255,
        "g": 128,
        "b": 0
    }
}
```

#### 2. Scene Control

```json
{
    "
