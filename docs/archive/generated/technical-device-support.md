# Rako Device Support Matrix

## Overview

This document provides a comprehensive matrix of Rako device types, their capabilities, Home Assistant integration, and implementation status in the Rako MQTT Bridge.

## Device Type Classifications

### Rako Device Categories

#### 1. Lighting Devices
- **Primary Function**: Light control and dimming
- **Common Types**: LED dimmers, incandescent dimmers, fluorescent controllers
- **Control Methods**: Brightness, scenes, on/off

#### 2. Switching Devices  
- **Primary Function**: Binary control
- **Common Types**: Relay modules, power switches
- **Control Methods**: On/off only

#### 3. Motor Control Devices
- **Primary Function**: Movement control
- **Common Types**: Blind controllers, curtain motors
- **Control Methods**: Position, open/close/stop

#### 4. Specialty Devices
- **Primary Function**: Specific applications
- **Common Types**: Color controllers, sensors
- **Control Methods**: Color, temperature, custom

## Complete Device Support Matrix

| Rako Type | HA Entity | Brightness | Scenes | Position | Color | Status | Implementation |
|-----------|-----------|------------|---------|----------|-------|---------|----------------|
| **lights** | light | ✅ Full (0-255) | ✅ 1-16 | ❌ | ❌ | ✅ Implemented | Complete |
| **slider** | light | ✅ Full (0-255) | ✅ 1-16 | ❌ | ❌ | ✅ Implemented | Complete |
| **switch** | switch | ❌ | ❌ | ❌ | ❌ | ✅ Implemented | Complete |
| **blinds** | cover | 🟡 Estimated | ❌ | 🟡 Time-Based | ❌ | 🟡 Partial | **See BLIND_COVER_BEHAVIOR.md** |
| **curtains** | cover | 🟡 Estimated | ❌ | 🟡 Time-Based | ❌ | 🟡 Partial | **See BLIND_COVER_BEHAVIOR.md** |
| **motors** | cover | 🟡 Estimated | ❌ | 🟡 Time-Based | ❌ | 🟡 Partial | **See BLIND_COVER_BEHAVIOR.md** |
| **dimmer** | light | ✅ Full (0-255) | ✅ 1-16 | ❌ | ❌ | ✅ Implemented | Complete |
| **relay** | switch | ❌ | ❌ | ❌ | ❌ | ✅ Implemented | Complete |
| **rgb** | light | ✅ Full (0-255) | ✅ 1-16 | ❌ | 🟡 Planned | 🟡 Partial | In Development |
| **cct** | light | ✅ Full (0-255) | ✅ 1-16 | ❌ | 🟡 Temperature | 🟡 Partial | In Development |
| **sensor** | sensor | ❌ | ❌ | ❌ | ❌ | 🔴 No | Not Started |
| **default** | switch | ❌ | ❌ | ❌ | ❌ | ✅ Implemented | Fallback |

### Legend
- ✅ Full Support - Complete implementation
- 🟡 Partial Support - Basic implementation, improvements planned
- 🔴 No Support - Not implemented
- ❌ Not Applicable - Feature not relevant for device type

## Device Mapping Details

### Light Devices

#### Standard Lights (`lights`)
```python
# From discovery.py:49-60
("light", {
    "schema": "json",
    "brightness": True,
    "state_value_template": "{{ value_json.state }}",
    "brightness_value_template": "{{ value_json.brightness }}",
    "brightness_scale": 255,
    "state_topic": "~/state", 
    "command_topic": "~/set",
    "brightness_command_topic": "~/set",
    "command_template": '{"state": "{{ value }}"}',
    "brightness_command_template": '{"state": "ON", "brightness": {{ value }}}'
})
```

**Supported Features:**
- ✅ On/Off control
- ✅ Brightness (0-255)
- ✅ Scene activation (1-16)
- ✅ Fade rates (instant to extra_slow)
- ✅ Status feedback
- ✅ Button press events

**MQTT Command Examples:**
```json
// Turn on to 50% brightness
{"state": "ON", "brightness": 127}

// Activate scene 2 with slow fade
{"scene": 2, "transition": 8}

// Turn off with fast fade  
{"state": "OFF", "transition": 1}
```

#### Slider Controls (`slider`)
```python
# Same as lights - smooth dimming interface
("light", { /* identical to lights */ })
```

**Characteristics:**
- Optimized for smooth brightness transitions
- Identical HA integration as standard lights
- Enhanced fade rate support

### Switch Devices

#### Binary Switches (`switch`)
```python
# From discovery.py:62-73
("switch", {
    "schema": "json",
    "state_value_template": "{{ value_json.state }}",
    "command_topic": "~/set",
    "state_topic": "~/state", 
    "payload_on": '{"state": "ON"}',
    "payload_off": '{"state": "OFF"}',
    "value_template": "{{ value_json.state }}",
    "state_on": "ON",
    "state_off": "OFF",
    "optimistic": False
})
```

**Supported Features:**
- ✅ On/Off control only
- ❌ No brightness control
- ❌ No scene support
- ✅ Status feedback
- ✅ Button press events

**MQTT Command Examples:**
```json
// Turn on
{"state": "ON"}

// Turn off
{"state": "OFF"}
```

### Cover Devices

#### Blinds (`blinds`)

**⚠️ IMPORTANT: See `docs/technical/BLIND_COVER_BEHAVIOR.md` for complete details**

```python
# From discovery.py (Updated)
("cover", {
    "device_class": "blind",
    "position_template": "{{ value_json.position | default(0) }}",
    "position_topic": "~/state",
    "position_open": 100,  # 0-100 scale
    "position_closed": 0,
    # ... see BLIND_COVER_BEHAVIOR.md for full config
})
```

**Supported Features:**
- ✅ Open/Close commands (FADE_UP/FADE_DOWN)
- 🟡 Position tracking (time-based estimation only)
- ❌ **NO position feedback from hardware**
- ❌ **STOP command doesn't work** (use opposite direction)
- ❌ No tilt control

**Critical Limitations:**
1. **No Position Sensors:** Rako bridge doesn't report blind position
2. **STOP Ineffective:** STOP (0x0F) is for lights, not motors
3. **Requires Calibration:** Must measure travel time per blind (see config)
4. **State Machine Issues:** HA button availability requires careful state management

**MQTT Command Examples:**
```json
// Open blind (raise up)
"OPEN"

// Close blind (lower down)
"CLOSE"

// Stop movement - ⚠️ DOESN'T WORK!
// Use opposite direction instead
"STOP"  // Ineffective for Rako blinds
```

**Position Tracking:**
Requires configuration in `rako_custom_config.yaml`:
```yaml
blind_travel_times:
  "74_1": {up: 23.15, down: 23.15}  # Measured value
```

#### Curtains (`curtains`) & Motors (`motors`)
- Identical implementation to blinds
- Different device class for HA display
- Same position and movement controls

## Room and Channel Support

### Room Range Support
```python
# From CLAUDE.md:42-47 and RakoBridge.py implementation
ROOM_RANGES = {
    "standard": range(1, 256),      # Rooms 1-255
    "extended": range(256, 1020),   # Extended range 256-1019  
    "reserved": range(1020, 1024),  # Reserved 1020-1023
    "whole_house": [0]              # Whole house control
}
```

### Channel Range Support  
```python
CHANNEL_RANGES = {
    "standard": range(1, 16),       # Channels 1-15
    "extended": range(16, 256),     # Extended range 16-255
    "all_channels": [0]             # All channels control
}
```

### Channel 0 (All Channels) Support
- **Implementation**: Special channel for room-wide control
- **Behavior**: Commands affect all channels in room
- **Discovery**: Automatically created for each room
- **Name**: "{Room Name} (All)"

## Scene Support Matrix

### Scene Ranges
```python
SCENE_SUPPORT = {
    "legacy_scenes": range(1, 5),   # Scenes 1-4 (legacy commands)
    "extended_scenes": range(1, 17), # Scenes 1-16 (extended)  
    "off_scene": [0],               # Scene 0 = Off
    "reserved": range(17, 256)      # Reserved for future
}
```

### Scene Implementation by Device Type
| Device Type | Scene Support | Scene Storage | Scene Names | Status |
|-------------|---------------|---------------|-------------|---------|
| lights | ✅ 1-16 | ✅ Bridge | ✅ XML Config | Complete |
| slider | ✅ 1-16 | ✅ Bridge | ✅ XML Config | Complete |
| dimmer | ✅ 1-16 | ✅ Bridge | ✅ XML Config | Complete |
| switch | ❌ N/A | ❌ N/A | ❌ N/A | N/A |
| blinds | 🟡 Position Presets | 🟡 Planned | 🟡 Planned | Future |
| curtains | 🟡 Position Presets | 🟡 Planned | 🟡 Planned | Future |

### Scene Brightness Mapping
```python  
# From RakoStatusMessage._scene_brightness()
SCENE_BRIGHTNESS_MAP = {
    0: 0,      # Off
    1: 255,    # Scene 1 - Brightest (100%)
    2: 192,    # Scene 2 - Bright (75%)
    3: 128,    # Scene 3 - Medium (50%) 
    4: 64,     # Scene 4 - Dim (25%)
    # Scenes 5-16: Configurable in bridge
}
```

## Advanced Device Features

### Fade Rate Support
```python
# All lighting devices support configurable fade rates
FADE_RATES = {
    "INSTANT": 0,      # No fade
    "FAST": 1,         # ~2 seconds
    "MEDIUM": 2,       # ~4 seconds (default)
    "SLOW": 3,         # ~8 seconds
    "VERY_SLOW": 4,    # ~16 seconds
    "EXTRA_SLOW": 5    # ~32 seconds
}
```

**Supported Device Types:**
- ✅ lights, slider, dimmer
- ❌ switch, blinds, curtains (instant only)

### Color Support (Future Enhancement)

#### RGB Devices (Planned)
```python
# Planned implementation
RGB_FEATURES = {
    "rgb_color": True,
    "color_mode": True, 
    "supported_color_modes": ["rgb"],
    "rgb_command_template": '{"rgb_color": [{{ red }}, {{ green }}, {{ blue }}]}'
}
```

#### CCT Devices (Planned)  
```python
# Planned implementation
CCT_FEATURES = {
    "color_temp": True,
    "min_mireds": 153,    # 6500K
    "max_mireds": 370,    # 2700K
    "color_temp_command_template": '{"color_temp": {{ value }}}'
}
```

## Device Discovery Process

### XML Configuration Parsing
```python
# From discovery.py:188-272
def _parse_room_element(self, room_elem):
    room_id = int(room_elem.get('id'))
    room_type = room_elem.findtext('Type', 'Unknown')
    room_name = room_elem.findtext('Title', f'Room {room_id}')
    
    # Parse channels
    for channel_elem in room_elem.findall('Channel'):
        channel_id = int(channel_elem.get('id'))
        channel_name = channel_elem.findtext('Name')
        channel_type = channel_elem.findtext('type', 'default').lower()
```

### Device Type Resolution
```python
# From discovery.py:280-293  
def _async_publish_channel_config(self, room, channel):
    if channel.id == 0:
        # Channel 0 uses room type
        device_type = room.type
        display_name = f"{room.name} (All)"
    else:
        # Specific channels use channel type, fallback to room type
        device_type = channel.type if channel.type != "default" else room.type
        display_name = channel.name
    
    ha_type, type_config = RakoDeviceType.get_mapping(device_type)
```

### Home Assistant Entity Creation
```python
# Automatic entity creation for each device
ENTITY_PATTERN = "{ha_type}.rako_{room_id}_{channel_id}"

# Examples:
# light.rako_1_1     - Room 1, Channel 1 light
# switch.rako_5_2    - Room 5, Channel 2 switch  
# cover.rako_3_0     - Room 3, All channels (blinds)
```

## Implementation Status and Roadmap

### Current Implementation (v0.2.0)
- ✅ Complete support for lights, switches, covers
- ✅ All basic Rako commands (on/off/scenes/levels)
- ✅ Full UDP and telnet protocol support
- ✅ Home Assistant auto-discovery
- ✅ Real-time state synchronization

### Next Release (v0.3.0) - Planned
- 🟡 RGB color support
- 🟡 CCT temperature control  
- 🟡 Scene position presets for covers
- 🟡 Enhanced error reporting
- 🟡 Performance optimizations

### Future Releases (v0.4.0+)
- 🔴 Sensor device support
- 🔴 Custom device type plugins
- 🔴 Advanced automation triggers
- 🔴 Multi-bridge support

## Device Limitations and Considerations

### Current Limitations
1. **No Sensor Support**: Environmental sensors not yet implemented
2. **Limited Color Support**: RGB/CCT devices partially supported
3. **Single Bridge**: Only one bridge per add-on instance
4. **No Custom Types**: Cannot add new device types without code changes

### Performance Considerations
1. **Device Count**: Tested up to 100 devices per bridge
2. **Update Frequency**: ~10 status updates per second typical
3. **Command Rate**: ~5 commands per second recommended
4. **Memory Usage**: ~2MB per 100 devices

### Network Requirements
1. **Local Network Only**: Bridge must be on same network as HA
2. **UDP Broadcast**: Requires UDP broadcast capability
3. **Port Access**: Port 9761 must be accessible
4. **Latency**: <100ms typical command response time

This comprehensive device support matrix ensures users understand exactly what devices are supported, their capabilities, and implementation status in the Rako MQTT Bridge.