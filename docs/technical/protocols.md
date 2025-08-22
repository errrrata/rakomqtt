# Rako Protocol Documentation

## Overview

The Rako MQTT Bridge supports multiple communication protocols to interface with Rako lighting systems. This document provides comprehensive protocol specifications, message formats, and implementation details.

## Protocol Stack

```
Application Layer    │ Home Assistant MQTT Commands
MQTT Layer          │ JSON Payloads over MQTT Topics  
Bridge Layer        │ Command Translation & State Management
Transport Layer     │ UDP (Primary) / Telnet (Fallback) / HTTP (Config)
Network Layer       │ IP (Local Network)
```

## 1. UDP Protocol (Primary Communication)

### Connection Details
- **Port**: 9761
- **Protocol**: UDP
- **Direction**: Bidirectional
- **Discovery**: UDP Broadcast
- **Timeout**: 5 seconds default

### Message Format

#### Command Messages (Bridge → Rako)
```
Byte 0    │ 'R' (0x52) - Request identifier
Byte 1    │ Length - Number of bytes to follow (5 + data length)
Byte 2    │ Room High Byte (bits 15-8 of room ID)
Byte 3    │ Room Low Byte (bits 7-0 of room ID)
Byte 4    │ Channel ID (0-255)
Byte 5    │ Command Type (see Command Types below)
Byte 6-N  │ Data bytes (command-specific)
Byte N+1  │ Checksum (256 - sum(bytes 1 to N) % 256) % 256
```

#### Status Messages (Rako → Bridge)
```
Byte 0    │ 'S' (0x53) - Status identifier
Byte 1    │ Length - Number of bytes to follow (5 + data length)
Byte 2    │ Reserved
Byte 3    │ Room ID (8-bit for compatibility)
Byte 4    │ Channel ID
Byte 5    │ Command Type
Byte 6-N  │ Data bytes (status-specific)
Byte N+1  │ Checksum
```

### Command Types

Based on the Rako RS232 Command Summary:

#### Basic Commands (0x00-0x0F)
```python
OFF = 0x00              # Turn off
FADE_UP = 0x01          # Fade up to maximum
FADE_DOWN = 0x02        # Fade down to minimum  
SC1_LEGACY = 0x03       # Scene 1 (legacy)
SC2_LEGACY = 0x04       # Scene 2 (legacy)
SC3_LEGACY = 0x05       # Scene 3 (legacy)
SC4_LEGACY = 0x06       # Scene 4 (legacy)
IDENT = 0x08           # Identify device
LEVEL_SET_LEGACY = 0x0C # Set level (legacy)
STORE = 0x0D           # Store scene
STOP = 0x0F            # Stop fade/movement
```

#### Extended Commands (0x2D-0x34)
```python
CUSTOM_232 = 0x2D       # Trigger custom RS232 string
HOLIDAY = 0x2F          # Holiday mode control
SET_SCENE = 0x31        # Set specific scene (extended)
FADE = 0x32            # Fade control with rate
BUTTON_PRESS = 0x33    # Button press event
SET_LEVEL = 0x34       # Set specific level (extended)
```

#### Special Commands
```python
STATUS_UPDATE = 0xFF    # Status update broadcast
```

### Command Examples

#### Turn On Light (Room 1, Channel 1, Full Brightness)
```
Request:  52 07 00 01 01 34 02 FF 1A
Response: AOK\r\n

Breakdown:
52    - 'R' Request
07    - 7 bytes follow
00 01 - Room 1 (high/low bytes)  
01    - Channel 1
34    - SET_LEVEL command
02    - Fade rate (medium)
FF    - Level 255 (full brightness)
1A    - Checksum
```

#### Set Scene 2 (Room 5, All Channels)
```
Request:  52 07 00 05 00 31 01 02 15
Response: AOK\r\n

Breakdown:
52    - 'R' Request
07    - 7 bytes follow
00 05 - Room 5
00    - Channel 0 (all channels)
31    - SET_SCENE command
01    - Use default fade rate flag
02    - Scene 2
15    - Checksum
```

#### Status Update Example
```
Status:   53 06 00 01 01 34 FF 19

Breakdown:
53    - 'S' Status
06    - 6 bytes follow
00    - Reserved
01    - Room 1
01    - Channel 1  
34    - SET_LEVEL status
FF    - Current level 255
19    - Checksum
```

### Discovery Protocol

#### Bridge Discovery Request
```
Broadcast: 44 (ASCII 'D') to 255.255.255.255:9761
Response:  Bridge identification data
```

#### Response Processing
```python
# From RakoBridge.py:523-549
def find_bridge():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(5)
    
    for attempt in range(3):
        sock.sendto(b'D', ('255.255.255.255', 9761))
        try:
            response, (host, port) = sock.recvfrom(256)
            return host
        except socket.timeout:
            continue
    return None
```

## 2. Telnet Protocol (Fallback Communication)

### Connection Details
- **Port**: 9761 (same as UDP)
- **Protocol**: TCP/Telnet
- **Usage**: Fallback when UDP fails
- **Format**: ASCII text commands

### Command Format
```
ROOM{room:02d},CHANNEL{channel:02d},{command}{parameters}\r\n
```

### Command Examples

#### Scene Commands
```bash
# Set scene 1 in room 5, channel 2
ROOM05,CHANNEL02,SCENE01\r\n

# Set scene 3 for all channels in room 1  
ROOM01,CHANNEL00,SCENE03\r\n
```

#### Level Commands
```bash
# Set channel 1 in room 2 to 50% brightness
ROOM02,CHANNEL01,LEVEL127\r\n

# Turn off channel 3 in room 10
ROOM10,CHANNEL03,LEVEL000\r\n
```

#### Utility Commands
```bash
# Identify channel 2 in room 1
ROOM01,CHANNEL02,IDENT\r\n

# Get status for all channels in room 3
ROOM03,STATUS\r\n
```

### Response Format
```bash
# Success response
OK\r\n

# Error responses (implementation specific)
ERROR\r\n
BUSY\r\n
INVALID\r\n
```

## 3. HTTP Protocol (Configuration Access)

### Base URL
```
http://{bridge_ip}/
```

### Endpoints

#### Bridge Configuration
```http
GET /rako.xml
Content-Type: application/xml

Returns: Complete bridge and room configuration
```

#### Scene Cache
```http
GET /scenes.htm  
Content-Type: text/plain

Returns: Current scene states in hex format
Example: 04041006 (Room 4 Scene 1, Room 6 Scene 4)
```

#### Level Cache (UDP Implementation)
```
UDP Command: 0x51 0x21 (Q + REQ_LEVEL + REQ_SCENECACHE)
Port: 9761
Response Format: X{record_type}{flags}{room}{channel}{16_level_values}

Note: HTTP endpoint /levels.htm may not be supported on all bridge firmware versions.
Bridge v0.3.1+ uses UDP-based level cache monitoring for better compatibility.
```

### XML Configuration Format
```xml
<?xml version="1.0"?>
<Rako>
    <info>
        <version>2.1.0</version>
        <buildDate>2024-01-01</buildDate>
        <hostName>RakoBridge</hostName>
        <hostIP>192.168.1.100</hostIP>
        <hostMAC>AA:BB:CC:DD:EE:FF</hostMAC>
        <hwStatus>OK</hwStatus>
        <dbVersion>1.0</dbVersion>
    </info>
    <Room id="1">
        <Title>Living Room</Title>
        <Type>lights</Type>
        <mode>normal</mode>
        <Scene id="1">
            <Name>Bright</Name>
        </Scene>
        <Scene id="2">
            <Name>Dim</Name>
        </Scene>
        <Channel id="1">
            <Name>Main Lights</Name>
            <type>lights</type>
            <Levels>FF80400000000000000000000000000000</Levels>
        </Channel>
    </Room>
</Rako>
```

## 4. MQTT Protocol (Home Assistant Integration)

### Topic Structure
```
homeassistant/{domain}/{unique_id}/config     # Discovery config
rako/room/{room_id}/channel/{channel_id}/set  # Command topic
rako/room/{room_id}/channel/{channel_id}/state # State topic  
rako/room/{room_id}/channel/{channel_id}/command # Cover commands
rako/bridge/status                            # Bridge availability
```

### Command Payloads

#### Light Control
```json
{
  "state": "ON",           // Required: ON/OFF
  "brightness": 255,       // Optional: 0-255
  "transition": 2          // Optional: fade time in seconds
}
```

#### Scene Control
```json
{
  "scene": 1,              // Required: scene number 0-16
  "transition": 3          // Optional: fade time
}
```

#### Cover Control
```json
{
  "command": "OPEN"        // Required: OPEN/CLOSE/STOP
}
```

### State Payloads

#### Light State
```json
{
  "state": "ON",           // Current on/off state
  "brightness": 192,       // Current brightness 0-255
  "scene": 2,              // Active scene (if applicable)
  "update_type": "status"  // Update source
}
```

#### FADE Commands (Physical Controls)
```json
{
  "state": "ON",           // State based on brightness
  "brightness": 128,       // Current brightness level 0-255
  "action": "fade"         // Indicates fade operation in progress
}
```

#### Button Press Events
```json
{
  "state": "ON",
  "brightness": 255,
  "scene": 1,
  "event": "button_press",
  "event_type": "scene",
  "event_data": {
    "scene": 1
  }
}
```

#### STOP Commands (Physical Controls)
```json
{
  "action": "stopped"      // Indicates fade/movement stopped
}
```

#### Cover State  
```json
{
  "state": "ON",           // Device powered state
  "brightness": 128,       // Position (0=closed, 255=open)
  "action": "opening"      // Current action: opening/closing/stopped
}
```

## 5. Protocol Translation

### MQTT to Rako Command Translation

#### Implementation (from RakoCommand.from_mqtt)
```python
def from_mqtt(cls, topic: str, payload_str: str) -> Optional['RakoCommand']:
    # Parse topic for room/channel
    match = re.match(r'^rako/room/([0-9]+)/channel/([0-9]+)/set$', topic)
    if match:
        room_id = int(match.group(1))
        channel_id = int(match.group(2))
        
    # Parse JSON payload
    payload = json.loads(payload_str)
    
    # Map to Rako command
    if 'brightness' in payload:
        return cls(
            room_id=room_id,
            channel_id=channel_id, 
            brightness=payload['brightness'],
            fade_rate=map_transition_to_fade_rate(payload.get('transition'))
        )
```

### Fade Rate Mapping
```python
# Transition seconds -> Rako fade rate
FADE_RATE_MAPPING = {
    0: RakoFadeRate.INSTANT,      # 0 seconds
    1-2: RakoFadeRate.FAST,       # ~2 seconds  
    3-4: RakoFadeRate.MEDIUM,     # ~4 seconds
    5-8: RakoFadeRate.SLOW,       # ~8 seconds
    9-16: RakoFadeRate.VERY_SLOW, # ~16 seconds
    17+: RakoFadeRate.EXTRA_SLOW  # ~32 seconds
}
```

## 6. Error Handling

### UDP Error Responses
```python
# No response within timeout -> try telnet fallback
# Invalid checksum -> resend command
# Unknown command type -> log warning, treat as BUTTON_PRESS
```

### Telnet Error Responses
```bash
ERROR\r\n    # Command format error
BUSY\r\n     # Bridge busy, retry later
TIMEOUT\r\n  # Command timeout
```

### HTTP Error Codes
```
200 OK       # Successful configuration retrieval
404 Not Found # Endpoint not available
500 Error    # Bridge internal error
Timeout      # Network connectivity issue
```

### Protocol Fallback Logic
```python
async def post_command(self, rako_command: RakoCommand):
    for attempt in range(3):
        try:
            if not self._use_telnet:
                # Try UDP first
                self.send_udp_command(command_bytes)
                return
        except Exception:
            self._use_telnet = True
            
        # Fallback to telnet
        if self._telnet:
            await self._telnet.send_scene_command(...)
            return
```

## 7. Implementation Notes

### Checksum Calculation
```python
def calculate_checksum(data: List[int]) -> int:
    """Calculate Rako protocol checksum."""
    total = sum(data) % 256
    return (256 - total) % 256
```

### Room ID Encoding
```python
# Rooms 1-255: Standard range
# Rooms 256-1023: Extended range (requires 10-bit encoding)
room_high = (room_id >> 8) & 0xFF
room_low = room_id & 0xFF
```

### Message Parsing
```python
def from_byte_list(cls, byte_list: List[int]) -> 'RakoStatusMessage':
    if chr(byte_list[0]) != 'S':
        raise RakoDeserialisationException('Not a status message')
        
    data_length = byte_list[1] - 5
    room_id = byte_list[3]
    channel_id = byte_list[4] 
    command_byte = byte_list[5]
    data = byte_list[6:6 + data_length] if data_length > 0 else []
    
    # Note: Checksum validation temporarily disabled in v0.3.1
    # TODO: Fix checksum calculation according to actual protocol specification
    # expected_checksum = calculate_checksum(byte_list[1:-1])
    # if byte_list[-1] != expected_checksum:
    #     raise RakoDeserialisationException('Checksum mismatch')
    
    # Handle FADE commands (0x32)
    if command_byte == 0x32:  # FADE
        brightness = data[0] if data else 0
        return cls(room_id, channel_id, RakoCommandType.FADE, brightness=brightness)
```

This comprehensive protocol documentation enables developers to understand, debug, and extend the Rako MQTT Bridge communication protocols.