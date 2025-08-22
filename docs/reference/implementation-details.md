# Rako MQTT Bridge - Implementation Details

*Version 0.3.1 Implementation Architecture and Design Decisions*

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Core Components](#core-components)
3. [Protocol Implementation](#protocol-implementation)
4. [Home Assistant Integration](#home-assistant-integration)
5. [Design Decisions](#design-decisions)
6. [Data Flow](#data-flow)
7. [Error Handling](#error-handling)
8. [Performance Optimizations](#performance-optimizations)

## Architecture Overview

### System Architecture
```
┌─────────────────────────────────────────────────────────────────┐
│                    Rako MQTT Bridge v0.3.1                     │
├─────────────────────────────────────────────────────────────────┤
│  Home Assistant Add-on / Standalone Docker Container           │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   RakoBridge    │  │ RakoMQTTBridge  │  │ RakoDiscovery   │ │
│  │  Protocol Layer │  │  Orchestration  │  │ HA Integration  │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ UDP Listener    │  │ MQTT Client     │  │ Telnet Client   │ │
│  │ Port 9761       │  │ Async Paho      │  │ Fallback Mode   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│              Configuration Management Layer                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ HA Supervisor   │  │ Environment     │  │ Config Files    │ │
│  │ API Integration │  │ Variables       │  │ /data/options   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Deployment Modes

**Dual-Mode Architecture** (inspired by volvo2mqtt):
1. **Home Assistant Add-on Mode**: 
   - Supervisor API integration for auto-configuration
   - UI-based configuration through HA interface
   - Automatic MQTT broker detection and setup

2. **Standalone Docker Mode**:
   - Environment variable configuration with `CONF_` prefix
   - Manual MQTT broker configuration
   - Host network mode for UDP discovery

## Core Components

### 1. RakoBridge (Protocol Layer)
**File**: `src/rako_mqtt_bridge/RakoBridge.py`

**Key Features**:
- UDP/Telnet dual-mode communication
- Protocol message parsing and generation
- Bridge discovery via UDP broadcast
- Level/scene cache monitoring

**Design Decisions**:
```python
class RakoBridge:
    port: int = 9761  # Official Rako UDP port
    timeout: int = 5   # UDP timeout before telnet fallback
    
    # Checksum validation temporarily disabled (line 142-143)
    # TODO: Fix checksum calculation according to actual protocol
    _LOGGER.debug(f"Checksum validation disabled - message data: {byte_list}")
```

**Command Type Handling**:
```python
class RakoCommandType(Enum):
    # Basic commands (0x00-0x0F) - Legacy protocol
    OFF = 0x00
    FADE_UP = 0x01
    FADE_DOWN = 0x02
    # ... basic commands
    
    # Extended commands (0x2D-0x34) - Modern protocol
    SET_SCENE = 0x31   # Preferred scene control
    FADE = 0x32        # Physical control integration (v0.3.1)
    BUTTON_PRESS = 0x33  # Physical button events
    SET_LEVEL = 0x34   # Preferred level control
    
    # Special handling
    STATUS_UPDATE = 0xFF  # Bridge status broadcasts
```

### 2. RakoMQTTBridge (Orchestration Layer)
**File**: `src/rako_mqtt_bridge/bridge.py`

**Async Task Architecture**:
```python
async def run(self) -> None:
    tasks = [
        asyncio.create_task(self.watch_rako(sock), name="watch_rako"),
        asyncio.create_task(self.process_mqtt_messages(), name="process_mqtt"), 
        asyncio.create_task(self.publish_status_updates(), name="publish_status"),
        asyncio.create_task(self.maintain_availability(), name="maintain_availability"),
        asyncio.create_task(self.monitor_level_cache(), name="monitor_level_cache"),
    ]
```

**Key Concurrent Tasks**:
1. **UDP Watcher** (`watch_rako`): Listens for Rako bridge status messages
2. **MQTT Processor** (`process_mqtt_messages`): Handles Home Assistant commands
3. **Status Publisher** (`publish_status_updates`): Publishes Rako states to MQTT
4. **Availability Maintenance** (`maintain_availability`): Bridge health reporting
5. **Level Cache Monitor** (`monitor_level_cache`): Synchronizes device states

### 3. RakoDiscovery (Home Assistant Integration)
**File**: `src/rako_mqtt_bridge/discovery.py`

**Auto-Discovery Implementation**:
- Parses Rako bridge XML configuration (`/rako.xml`)
- Creates Home Assistant MQTT discovery messages
- Maps Rako device types to HA entity types
- Handles device grouping and area assignment

**Device Type Mapping**:
```python
# Our implementation maps Rako types to HA domains
DEVICE_TYPE_MAPPING = {
    'lights': 'light',      # Brightness control
    'switch': 'switch',     # On/Off only
    'blind': 'cover',       # Position control
    'curtain': 'cover',     # Position control
    'slider': 'light',      # Brightness control
}
```

## Protocol Implementation

### 1. UDP Message Structure
**Our Implementation** (based on protocol documentation):
```python
def to_udp_command(self) -> List[int]:
    """Convert RakoCommand to UDP bytes"""
    room_high = (self.room_id >> 8) & 0xFF  # 16-bit room support
    room_low = self.room_id & 0xFF
    
    command = [
        0x52,  # 'R' for request
        5 + len(data),  # Dynamic length calculation
        room_high,      # Room ID high byte
        room_low,       # Room ID low byte
        self.channel_id,
        command_type.value,
        *data          # Variable data payload
    ]
    
    # Checksum calculation (currently working)
    checksum = (256 - sum(command[1:]) % 256) % 256
    command.append(checksum)
    return command
```

### 2. Status Message Parsing
**Enhanced Support in v0.3.1**:
```python
@classmethod
def from_byte_list(cls, byte_list: List[int]) -> 'RakoStatusMessage':
    # Key improvements:
    # 1. FADE command support (0x32) for physical controls
    # 2. Enhanced STATUS_UPDATE handling (0xFF)
    # 3. Robust error handling for unknown commands
    # 4. Checksum validation temporarily disabled (compatibility)
    
    match command:
        case RakoCommandType.FADE:
            # NEW in v0.3.1: Physical control integration
            brightness = data[0] if data else 0
            return cls(room_id, channel_id, command, brightness=brightness)
            
        case RakoCommandType.STATUS_UPDATE:
            # Enhanced: Broadcast message handling
            brightness = data[0] if data else 0
            return cls(room_id, channel_id, command, brightness=brightness)
```

### 3. MQTT to Rako Translation
**Command Translation Logic**:
```python
@classmethod
def from_mqtt(cls, topic: str, payload_str: str) -> Optional['RakoCommand']:
    # Topic patterns we support:
    # - rako/room/{room_id}/channel/{channel_id}/set      (light/switch control)
    # - rako/room/{room_id}/channel/{channel_id}/command  (cover control)
    
    # Payload handling:
    if 'state' in payload:
        # Home Assistant light/switch control
        brightness = payload.get('brightness', 255) if payload['state'] == 'ON' else 0
    elif 'brightness' in payload:
        # Direct brightness control
        brightness = payload['brightness']
    
    # Transition time mapping to Rako fade rates:
    if transition <= 2: fade_rate = RakoFadeRate.FAST
    elif transition <= 4: fade_rate = RakoFadeRate.MEDIUM
    # ... progressive mapping
```

## Home Assistant Integration

### 1. Discovery Configuration
**Entity Creation Pattern**:
```json
{
  "name": "Living Room Main Lights",
  "unique_id": "rako_room_1_channel_1", 
  "state_topic": "rako/room/1/channel/1/state",
  "command_topic": "rako/room/1/channel/1/set",
  "availability_topic": "rako/bridge/status",
  "device": {
    "identifiers": ["rako_room_1"],
    "name": "Living Room",
    "manufacturer": "Rako",
    "via_device": "rako_bridge_192.168.1.100"
  }
}
```

### 2. State Synchronization
**Bidirectional State Management**:
- **HA → Rako**: MQTT commands converted to UDP messages
- **Rako → HA**: UDP status messages published to MQTT state topics
- **Physical Controls**: FADE commands (0x32) now update HA entities (v0.3.1)

### 3. Channel 0 Handling
**Design Decision**: Channel 0 (room master) synchronization
```python
# When publishing individual channel states, also update channel 0
if '/channel/' in topic and not topic.endswith('/channel/0/state'):
    room_id = topic.split('/')[2]
    channel0_topic = f"rako/room/{room_id}/channel/0/state"
    await self.mqtt_client.publish(channel0_topic, json.dumps(payload))
```

**Issue**: Physical controls often operate on Channel 0, but HA entities are mapped to specific channels, causing sync issues.

## Design Decisions

### 1. Checksum Validation Disabled
**Decision**: Temporarily disable checksum validation (v0.3.1, line 142-143)
```python
# Temporarily disable checksum validation to restore basic functionality
# TODO: Fix checksum calculation according to actual protocol specification
_LOGGER.debug(f"Checksum validation disabled - message data: {byte_list}")
```

**Rationale**: 
- Protocol documentation checksum algorithm didn't match bridge implementation
- Validation failures were blocking all communications
- Basic functionality prioritized over strict protocol compliance

### 2. UDP-Based Level Cache
**Decision**: Replace HTTP `/levels.htm` with UDP-based level cache monitoring
```python
async def monitor_level_cache(self) -> None:
    """Monitor using UDP commands instead of HTTP endpoint"""
    cache_entries = await self.rako_bridge.get_level_cache()  # UDP 0x51 0x21
```

**Rationale**:
- HTTP endpoint `/levels.htm` not supported on all bridge firmware versions
- UDP method more consistent with official protocol documentation
- Better compatibility across different bridge models

### 3. Enhanced Physical Control Support
**Decision**: Implement comprehensive FADE command (0x32) support
```python
case RakoCommandType.FADE:
    # FADE command (0x32) - extract brightness from first data byte
    brightness = data[0] if data else 0
    return cls(room_id, channel_id, command, brightness=brightness)
```

**Rationale**:
- Physical Rako controls send FADE commands not handled in earlier versions
- Essential for bidirectional integration (physical controls update HA)
- Discovered through enhanced UDP message logging

### 4. Dual-Mode Deployment
**Decision**: Single codebase supporting both HA Add-on and standalone Docker
```python
# Configuration priority:
# 1. Home Assistant Supervisor API (if available)
# 2. Environment variables with CONF_ prefix  
# 3. Configuration files
```

**Rationale**:
- Reduces maintenance overhead (single image, multiple deployment modes)
- Follows successful volvo2mqtt pattern
- Maximum deployment flexibility for users

## Data Flow

### 1. Command Flow (HA → Rako)
```
Home Assistant Entity
    ↓ (MQTT publish)
rako/room/{room_id}/channel/{channel_id}/set
    ↓ (MQTT subscriber)
RakoMQTTBridge.process_mqtt_messages()
    ↓ (Parse and validate)
RakoCommand.from_mqtt()
    ↓ (Convert to UDP bytes)
RakoCommand.to_udp_command()
    ↓ (UDP send to port 9761)
Rako Bridge
```

### 2. Status Flow (Rako → HA)
```
Rako Bridge (physical control)
    ↓ (UDP broadcast port 9761)
RakoMQTTBridge.watch_rako()
    ↓ (Parse UDP bytes)
RakoStatusMessage.from_byte_list()
    ↓ (Process to MQTT payload)
RakoBridge.process_udp_bytes()
    ↓ (Publish to MQTT)
rako/room/{room_id}/channel/{channel_id}/state
    ↓ (MQTT subscriber)
Home Assistant Entity (state update)
```

### 3. Discovery Flow
```
Bridge Startup
    ↓ (HTTP GET)
http://{bridge_ip}/rako.xml
    ↓ (Parse XML configuration)
RakoDiscovery.parse_configuration()
    ↓ (Generate HA discovery configs)
RakoDiscovery.create_discovery_message()
    ↓ (Publish discovery)
homeassistant/{domain}/{unique_id}/config
    ↓ (HA processes discovery)
Home Assistant Entity Creation
```

## Error Handling

### 1. Protocol Fallback Strategy
```python
# UDP primary, Telnet fallback
for attempt in range(3):
    try:
        if not self._use_telnet:
            self.send_udp_command(command_bytes)  # Try UDP first
            return
    except Exception:
        self._use_telnet = True
        
    # Fallback to telnet
    if self._telnet:
        await self._telnet.send_scene_command(...)
```

### 2. Unknown Command Handling
```python
@classmethod
def from_byte(cls, byte_value: int) -> 'RakoCommandType':
    try:
        return cls(byte_value)
    except ValueError:
        if byte_value == 0xFF:
            return cls.STATUS_UPDATE
        else:
            _LOGGER.warning(f"Unknown command type: 0x{byte_value:02x}, treating as BUTTON_PRESS")
            return cls.BUTTON_PRESS  # Graceful degradation
```

### 3. Connection Resilience
```python
# Async task supervision with automatic restart
done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

# Check if any task failed and restart if needed
for task in done:
    if task.exception():
        raise task.exception()  # Trigger full restart
```

## Performance Optimizations

### 1. Async/Await Architecture
- All I/O operations are non-blocking
- Concurrent task execution for UDP, MQTT, and monitoring
- Efficient message queue management

### 2. Caching Strategies
```python
@staticmethod
@lru_cache(maxsize=None)
def _scene_brightness(rako_scene_number: int) -> int:
    """Cache scene brightness mappings"""
    return scene_brightness[rako_scene_number]
```

### 3. Message Batching
- Level cache updates batched to reduce MQTT traffic
- Availability heartbeat at 60-second intervals
- Scene cache polling at 5-second intervals vs level cache at 30-second intervals

### 4. Memory Management
- Bounded message queues to prevent memory leaks
- Proper resource cleanup in AsyncExitStack context
- ThreadPoolExecutor for blocking MQTT operations

---

**Implementation Version**: 0.3.1  
**Python Version**: 3.12+  
**Key Dependencies**: asyncio, aiohttp, paho-mqtt  
**Architecture Pattern**: Async/Await with concurrent task supervision