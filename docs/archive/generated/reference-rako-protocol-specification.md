# Rako Protocol Specification

*Extracted from: "Accessing the Rako Bridge" PDF Documentation*

## Table of Contents

1. [Overview](#overview)
2. [UDP/IP Protocol](#udpip-protocol)
3. [HTTP Endpoints](#http-endpoints)
4. [Command Structure](#command-structure)
5. [Status Messages](#status-messages)
6. [Level Cache System](#level-cache-system)
7. [Scene Cache System](#scene-cache-system)
8. [Instruction Tables](#instruction-tables)
9. [Configuration XML](#configuration-xml)
10. [Error Handling](#error-handling)

## Overview

The Rako Bridge provides multiple communication interfaces for controlling lighting systems:

- **UDP/IP Protocol** (Port 9761) - Primary communication for commands and status
- **HTTP Interface** - Configuration access and cache retrieval
- **XML Configuration** - Complete system setup and device information

## UDP/IP Protocol

### Port Configuration
- **Primary Port**: 9761
- **Protocol**: UDP
- **Direction**: Bidirectional
- **Discovery**: UDP broadcast discovery available

### Message Structure

#### Command Messages (PC → Bridge)
```
Byte 0:    'R' (0x52) - Request identifier
Byte 1:    Length - Number of bytes to follow (minimum 5)
Byte 2:    Room High Byte (bits 15-8)
Byte 3:    Room Low Byte (bits 7-0)
Byte 4:    Channel ID (0-255)
Byte 5:    Command Type
Byte 6-N:  Data bytes (command specific)
Byte N+1:  Checksum
```

#### Status Messages (Bridge → PC)
```
Byte 0:    'S' (0x53) - Status identifier
Byte 1:    Length - Number of bytes to follow
Byte 2:    Reserved (0x00)
Byte 3:    Room ID (8-bit)
Byte 4:    Channel ID
Byte 5:    Command Type
Byte 6-N:  Data bytes (status specific)
Byte N+1:  Checksum
```

### Checksum Calculation
```
checksum = 256 - (sum(bytes 1 to N) % 256) % 256
```

### Discovery Protocol
Send ASCII 'D' (0x44) to broadcast address (255.255.255.255:9761) to discover bridges on the network.

## HTTP Endpoints

### Base URL
```
http://{bridge_ip}/
```

### Available Endpoints

#### Configuration Access
```
GET /rako.xml
Content-Type: application/xml
Returns: Complete bridge and room configuration
```

#### Scene Cache
```
GET /scenes.htm
Content-Type: text/plain
Returns: Current scene states in hex format
Format: {room_id:02X}{scene_id:02X} (repeated)
```

#### Level Cache  
```
GET /levels.htm
Content-Type: text/plain
Returns: Current level values for all channels
Note: Availability varies by firmware version
```

## Command Structure

### Basic Commands (0x00-0x0F)

| Command | Hex | Name | Description |
|---------|-----|------|-------------|
| OFF | 0x00 | Turn Off | Turn channel off |
| FADE_UP | 0x01 | Fade Up | Fade to maximum brightness |
| FADE_DOWN | 0x02 | Fade Down | Fade to minimum brightness |
| SC1 | 0x03 | Scene 1 | Activate scene 1 (legacy) |
| SC2 | 0x04 | Scene 2 | Activate scene 2 (legacy) |
| SC3 | 0x05 | Scene 3 | Activate scene 3 (legacy) |
| SC4 | 0x06 | Scene 4 | Activate scene 4 (legacy) |
| IDENT | 0x08 | Identify | Flash channel for identification |
| LEVEL_SET | 0x0C | Set Level | Set specific level (legacy) |
| STORE | 0x0D | Store Scene | Store current levels as scene |
| STOP | 0x0F | Stop | Stop current fade/movement |

### Extended Commands (0x2D-0x34)

| Command | Hex | Name | Data Format | Description |
|---------|-----|------|-------------|-------------|
| CUSTOM_232 | 0x2D | Custom RS232 | Variable | Trigger custom RS232 string |
| HOLIDAY | 0x2F | Holiday Mode | [mode] | Holiday mode control |
| SET_SCENE | 0x31 | Set Scene | [fade_flag, scene_id] | Set specific scene |
| FADE | 0x32 | Fade Control | [level] | Fade to specific level |
| BUTTON_PRESS | 0x33 | Button Event | [button_data] | Physical button press |
| SET_LEVEL | 0x34 | Set Level | [fade_rate, level] | Set specific level with fade |

### Command Examples

#### Turn On Light (Room 1, Channel 1)
```
Command: 52 07 00 01 01 34 02 FF 1A
Breakdown:
- 52: 'R' (Request)
- 07: 7 bytes follow
- 00 01: Room 1 (high/low bytes)
- 01: Channel 1
- 34: SET_LEVEL command
- 02: Medium fade rate
- FF: Level 255 (full brightness)
- 1A: Checksum
```

#### Set Scene 2 (Room 5, All Channels)
```
Command: 52 07 00 05 00 31 01 02 15
Breakdown:
- 52: 'R' (Request)
- 07: 7 bytes follow
- 00 05: Room 5
- 00: Channel 0 (all channels)
- 31: SET_SCENE command
- 01: Use default fade rate flag
- 02: Scene 2
- 15: Checksum
```

## Status Messages

### Status Response Format
Status messages use the same structure as commands but with 'S' (0x53) identifier.

#### Level Status Example
```
Status: 53 06 00 01 01 34 FF 19
Breakdown:
- 53: 'S' (Status)
- 06: 6 bytes follow
- 00: Reserved
- 01: Room 1
- 01: Channel 1
- 34: SET_LEVEL status
- FF: Current level 255
- 19: Checksum
```

## Level Cache System

### UDP-Based Level Cache Request
```
Command: 51 21
- 51: 'Q' (Query)
- 21: REQ_LEVEL + REQ_SCENECACHE flags
```

### Level Cache Response Format
```
Response: X{record_type}{flags}{room}{channel}{16_level_values}
- X: Response identifier
- record_type: Type of cache record
- flags: Status flags
- room: Room ID
- channel: Channel ID
- 16_level_values: Level values for scenes 1-16 (hex encoded)
```

### Level Cache Record Types

| Type | Description |
|------|-------------|
| 0x01 | Active channel record |
| 0x02 | Deleted channel record |
| 0x03 | Room master record |

### Level Cache Flags

| Flag | Bit | Description |
|------|-----|-------------|
| ACTIVE | 0 | Channel is active |
| DELETED | 1 | Channel is deleted |
| MASTER | 2 | Room master channel |

## Scene Cache System

### Scene Cache Format
Each scene cache entry represents the active scene for a room:
```
{room_id:02X}{scene_id:02X}
```

### Scene Cache Example
```
04041006
- Room 4, Scene 4 active
- Room 16, Scene 6 active
```

## Instruction Tables

### Fade Rate Values

| Rate ID | Name | Approximate Duration |
|---------|------|---------------------|
| 0x00 | Instant | 0 seconds |
| 0x01 | Fast | ~2 seconds |
| 0x02 | Medium | ~4 seconds |
| 0x03 | Slow | ~8 seconds |
| 0x04 | Very Slow | ~16 seconds |
| 0x05 | Extra Slow | ~32 seconds |

### Channel Addressing

| Channel | Description |
|---------|-------------|
| 0 | All channels (room master) |
| 1-255 | Individual channels |

### Room Addressing

| Range | Description |
|-------|-------------|
| 1-255 | Standard room range |
| 256-1023 | Extended room range (requires 16-bit encoding) |

## Configuration XML

### XML Structure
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
        <Channel id="1">
            <Name>Main Lights</Name>
            <type>lights</type>
            <Levels>FF80400000000000000000000000000000</Levels>
        </Channel>
    </Room>
</Rako>
```

### XML Elements

#### Bridge Information
- `version`: Firmware version
- `buildDate`: Firmware build date
- `hostName`: Bridge network name
- `hostIP`: Bridge IP address
- `hostMAC`: Bridge MAC address
- `hwStatus`: Hardware status
- `dbVersion`: Configuration database version

#### Room Configuration
- `id`: Room number (1-1023)
- `Title`: Human-readable room name
- `Type`: Room type (lights, blinds, etc.)
- `mode`: Operating mode

#### Channel Configuration
- `id`: Channel number (1-255)
- `Name`: Human-readable channel name
- `type`: Channel type (lights, switch, cover, etc.)
- `Levels`: Hex-encoded level values for scenes 1-16

## Error Handling

### UDP Error Responses
- **No Response**: Command timeout - retry or fallback to telnet
- **Invalid Checksum**: Corrupt data - recalculate and resend
- **Unknown Command**: Unsupported command type

### HTTP Error Codes
- **200 OK**: Successful request
- **404 Not Found**: Endpoint not available
- **500 Internal Error**: Bridge internal error
- **Timeout**: Network connectivity issue

### Common Issues

#### Discovery Failures
- Network firewall blocking UDP broadcast
- Bridge not responding on port 9761
- Multiple bridges on network (specific IP required)

#### Command Failures
- Incorrect checksum calculation
- Room/channel out of range
- Bridge busy or offline

#### Cache Issues
- Level cache endpoint not supported (use UDP method)
- Scene cache format changes between firmware versions
- Stale cache data during rapid changes

---

**Document Version**: 1.0  
**Source**: Rako Bridge Documentation PDF  
**Last Updated**: August 2024  
**Protocol Version**: Compatible with Rako Bridge firmware 2.x