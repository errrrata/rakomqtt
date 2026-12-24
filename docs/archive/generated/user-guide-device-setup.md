# Rako MQTT Bridge - Device Setup Guide

## Overview

This guide provides comprehensive instructions for setting up, configuring, and organizing Rako devices in Home Assistant through the MQTT Bridge. It covers device discovery, entity customization, area organization, and advanced device management.

## Device Discovery Process

### Automatic Discovery Workflow

The Rako MQTT Bridge automatically discovers devices through the following process:

```mermaid
sequenceDiagram
    participant Bridge as Rako MQTT Bridge
    participant RakoBridge as Rako Bridge
    participant MQTT as MQTT Broker
    participant HA as Home Assistant
    
    Bridge->>RakoBridge: GET /rako.xml
    RakoBridge->>Bridge: XML Configuration
    Bridge->>Bridge: Parse Rooms & Channels
    Bridge->>MQTT: Publish Discovery Configs
    MQTT->>HA: Device Configurations
    HA->>HA: Create Entities
    HA->>MQTT: Subscribe to State Topics
```

### Discovery Timing
- **Initial Discovery**: 5-10 seconds after bridge startup
- **Device Refresh**: Automatic every 24 hours
- **Manual Refresh**: Restart the Rako MQTT Bridge add-on

### Discovery Requirements
1. **Rako Bridge Online**: Bridge must be accessible on network
2. **XML Configuration**: Bridge must serve configuration at `/rako.xml`
3. **MQTT Connected**: MQTT broker must be operational
4. **HA MQTT Integration**: Home Assistant MQTT integration active

## Device Types and Entities

### Supported Device Mappings

| Rako Type | Home Assistant Entity | Features | Control Methods |
|-----------|----------------------|----------|-----------------|
| **lights** | `light.rako_room_X_channel_Y` | Brightness, Scenes | On/Off, Dimming, Scene activation |
| **slider** | `light.rako_room_X_channel_Y` | Smooth dimming | Continuous brightness control |
| **switch** | `switch.rako_room_X_channel_Y` | Binary control | On/Off only |
| **blinds** | `cover.rako_room_X_channel_Y` | Position, Open/Close | Position control, Direction |
| **curtains** | `cover.rako_room_X_channel_Y` | Position, Open/Close | Position control, Direction |
| **motors** | `cover.rako_room_X_channel_Y` | Position, Open/Close | Position control, Direction |
| **dimmer** | `light.rako_room_X_channel_Y` | Professional dimming | Advanced brightness control |
| **relay** | `switch.rako_room_X_channel_Y` | Binary switching | High-current on/off |

### Special Entities

#### Channel 0 (All Channels)
Every room automatically gets a "Channel 0" entity that controls all channels in the room:
- **Entity ID**: `{type}.rako_room_X_channel_0`
- **Name**: "{Room Name} (All)"
- **Function**: Commands affect all channels in the room
- **Use Case**: Room-wide scene activation, all lights on/off

#### Master Controls
For rooms with multiple device types, the bridge creates appropriate master controls based on the room type configuration.

## Initial Device Setup

### Step 1: Verify Device Discovery

#### Check Auto-Discovered Devices
1. Navigate to **Settings** → **Devices & Services** → **MQTT**
2. Look for **Rako Bridge** device entry
3. Expand to see discovered room devices
4. Each room should show individual channel entities

#### Discovery Status Check
```yaml
# Check discovery topics in Developer Tools → MQTT
Subscribe to: homeassistant/+/+/config
# Should see messages like:
# homeassistant/light/rako_room_1_channel_1/config
# homeassistant/switch/rako_room_2_channel_1/config
```

#### Troubleshoot Missing Devices
If devices are missing:
1. **Check Rako Bridge XML**:
   - Open browser to `http://BRIDGE_IP/rako.xml`
   - Verify room and channel configuration
   - Ensure device types are specified

2. **Check Bridge Logs**:
   - Rako MQTT Bridge Add-on → Logs tab
   - Look for discovery-related messages
   - Check for XML parsing errors

3. **Manual Rediscovery**:
   - Restart Rako MQTT Bridge add-on
   - Monitor logs during startup
   - Discovery should complete within 30 seconds

### Step 2: Organize Devices by Area

#### Create Areas for Rooms
1. Navigate to **Settings** → **Areas & Zones** → **Areas**
2. Click **+ Add Area** for each Rako room
3. Recommended naming:
   ```
   Living Room     (matches Rako room name)
   Kitchen         (matches Rako room name)  
   Master Bedroom  (matches Rako room name)
   Office          (descriptive name)
   ```

#### Assign Devices to Areas
1. Go to **Settings** → **Devices & Services** → **MQTT**
2. Find **Rako Bridge** and expand device list
3. For each room device:
   - Click device name
   - Click **Settings** (gear icon)
   - Select appropriate **Area**
   - Click **Update**

#### Bulk Area Assignment
For multiple devices:
1. Go to **Settings** → **Devices & Services** → **Entities**
2. Filter by "rako" in search box  
3. Select multiple entities using checkboxes
4. Click **Actions** → **Change Area**
5. Select target area and confirm

### Step 3: Customize Entity Names

#### Entity Naming Strategy
Default entity IDs follow the pattern: `{type}.rako_room_{id}_channel_{id}`
- Example: `light.rako_room_1_channel_1`

Customize for better usability:
- **Descriptive**: `light.living_room_main_lights`
- **Functional**: `switch.kitchen_under_cabinet`  
- **Location-based**: `cover.bedroom_west_blinds`

#### Customize Entity Properties
For each entity:

1. **Change Friendly Name**:
   - Go to **Settings** → **Devices & Services** → **Entities**
   - Click entity → **Settings**
   - Update **Name** field
   - Example: "Living Room Main Lights"

2. **Set Entity ID** (if desired):
   - In entity settings, click **Advanced**
   - Update **Entity ID**
   - Example: `light.living_room_main`

3. **Configure Icon** (optional):
   - In entity settings, **Icon** field
   - Use Material Design Icons
   - Examples: `mdi:ceiling-light`, `mdi:blinds`, `mdi:light-switch`

4. **Set Device Class** (for covers):
   - Advanced settings → **Device Class**
   - Options: `blind`, `curtain`, `shade`, `shutter`

### Step 4: Configure Device-Specific Settings

#### Light Entities
```yaml
# Light-specific customizations
light.living_room_main:
  supported_features:
    - brightness          # 0-255 brightness control
    - transition         # Fade rate support
  attributes:
    min_mireds: 153      # Coolest temperature (6500K)  
    max_mireds: 370      # Warmest temperature (2700K)
    supported_color_modes:
      - brightness       # Dimming support
```

#### Cover Entities  
```yaml  
# Cover-specific customizations
cover.bedroom_blinds:
  device_class: "blind"  # blind|curtain|shade|shutter
  supported_features:
    - open              # Open command
    - close             # Close command
    - stop              # Stop movement
    - set_position      # Position control (0-100)
  attributes:
    current_position: 50 # Current position (0=closed, 100=open)
    tilt_position: null  # Tilt not supported yet
```

#### Switch Entities
```yaml
# Switch-specific customizations  
switch.kitchen_outlets:
  device_class: "outlet"  # outlet|switch|generic
  assumed_state: false    # Bridge provides actual state
  attributes:
    current_power_w: null # Power measurement not available
```

## Advanced Device Configuration

### Custom Scene Configuration

#### Room Scene Setup
1. **Access Rako Bridge Interface**:
   - Open `http://BRIDGE_IP` in browser
   - Navigate to room configuration
   - Configure scenes 1-16 for each room

2. **Scene Naming in Home Assistant**:
   - Scenes are controlled through brightness/scene commands
   - No separate scene entities created by default
   - Use automation to create scene shortcuts

#### Create Scene Shortcuts
```yaml
# Example automation for scene activation
automation:
  - alias: "Living Room Scene 1"
    trigger:
      platform: state
      entity_id: input_button.living_room_bright
    action:
      service: mqtt.publish
      data:
        topic: "rako/room/1/channel/0/set"
        payload: '{"scene": 1, "transition": 2}'

  - alias: "Living Room Scene 2" 
    trigger:
      platform: state
      entity_id: input_button.living_room_relax
    action:
      service: mqtt.publish  
      data:
        topic: "rako/room/1/channel/0/set"
        payload: '{"scene": 2, "transition": 4}'
```

### Custom Device Templates

#### Template Lights for Advanced Control
```yaml
# configuration.yaml
template:
  - light:
      - name: "Living Room Scene Controller"
        unique_id: "living_room_scene_controller"
        state_template: >
          {{ states('light.rako_room_1_channel_0') }}
        brightness_template: >
          {{ state_attr('light.rako_room_1_channel_0', 'brightness') }}
        turn_on:
          - service: mqtt.publish
            data:
              topic: "rako/room/1/channel/0/set"
              payload: >
                {
                  "state": "ON",
                  "brightness": {{ brightness | default(255) }},
                  "transition": {{ transition | default(2) }}
                }
        turn_off:
          - service: mqtt.publish
            data:
              topic: "rako/room/1/channel/0/set"
              payload: '{"state": "OFF", "transition": 1}'
        supports_brightness: true
        supports_transition: true
```

#### Template Covers with Tilt Support
```yaml
# Future template for covers with tilt (when supported)
template:
  - cover:
      - name: "Master Bedroom Blinds Advanced"  
        unique_id: "master_bedroom_blinds_advanced"
        device_class: "blind"
        position_template: >
          {{ state_attr('cover.rako_room_3_channel_1', 'current_position') }}
        tilt_template: >
          {{ state_attr('cover.rako_room_3_channel_1', 'current_tilt_position') | default(0) }}
        open_cover:
          - service: mqtt.publish
            data:
              topic: "rako/room/3/channel/1/command"
              payload: "OPEN"
        close_cover:
          - service: mqtt.publish
            data:
              topic: "rako/room/3/channel/1/command" 
              payload: "CLOSE"
        stop_cover:
          - service: mqtt.publish
            data:
              topic: "rako/room/3/channel/1/command"
              payload: "STOP"
        set_cover_position:
          - service: mqtt.publish
            data:
              topic: "rako/room/3/channel/1/set"
              payload: >
                {"brightness": {{ (position * 255 / 100) | round(0) }}}
```

## Room and Area Organization

### Best Practices for Room Organization

#### Naming Conventions
1. **Consistent Naming**: Use consistent naming across all rooms
   - Physical Locations: "Living Room", "Kitchen", "Master Bedroom"  
   - Functional Areas: "Home Office", "Media Room", "Utility Room"

2. **Area Hierarchy**: Organize areas logically
   ```
   Ground Floor
   ├── Living Room
   ├── Kitchen  
   ├── Dining Room
   └── Guest Bath
   
   Second Floor
   ├── Master Bedroom
   ├── Master Bath
   ├── Guest Bedroom
   └── Office
   ```

3. **Device Naming Within Areas**:
   - Main lighting: "{Room} Lights" 
   - Secondary: "{Room} Accent Lights"
   - Controls: "{Room} Fan", "{Room} Outlets"
   - Window treatments: "{Room} Blinds", "{Room} Curtains"

#### Area-Based Automation
```yaml
# Area-based automation examples
automation:
  - alias: "Living Room Evening Scene"
    trigger:
      platform: sun
      event: sunset
      offset: "-00:30:00"
    condition:
      condition: state
      entity_id: person.homeowner
      state: "home"
    action:
      - service: light.turn_on
        target:
          area_id: "living_room"
        data:
          brightness: 180
          transition: 5

  - alias: "Bedrooms Night Mode"
    trigger:
      platform: time
      at: "22:00:00" 
    action:
      - service: light.turn_on
        target:
          area_id: ["master_bedroom", "guest_bedroom"]
        data:
          brightness: 50
          transition: 10
```

### Multi-Floor Management

#### Floor Organization
For multi-floor installations:

1. **Create Floor Areas**:
   - **Ground Floor** (area)
   - **Second Floor** (area)  
   - **Basement** (area)

2. **Sub-Areas for Rooms**: Each room as sub-area of floor
3. **Floor-Wide Controls**: Template entities for floor control

```yaml
# Floor-wide control template
template:
  - switch:
      - name: "Ground Floor All Lights"
        unique_id: "ground_floor_all_lights"
        state_template: >
          {{ expand(area_entities('ground_floor')) 
             | selectattr('domain', 'eq', 'light')
             | selectattr('state', 'eq', 'on')
             | list | length > 0 }}
        turn_on:
          - service: light.turn_on
            target:
              area_id: "ground_floor"
        turn_off:
          - service: light.turn_off
            target:
              area_id: "ground_floor"
```

## Device Testing and Validation

### Basic Functionality Testing

#### Test Light Controls
```yaml
# Test sequence for lights
test_sequence:
  1. Turn On: 
     - Service: light.turn_on
     - Entity: light.rako_room_1_channel_1
     - Expected: Physical light turns on

  2. Set Brightness:
     - Service: light.turn_on  
     - Data: {"brightness": 127}
     - Expected: Light dims to 50%

  3. Scene Activation:
     - Service: mqtt.publish
     - Topic: rako/room/1/channel/0/set
     - Payload: {"scene": 2, "transition": 3}
     - Expected: Room activates scene 2 with fade

  4. Turn Off:
     - Service: light.turn_off
     - Expected: Light turns off smoothly
```

#### Test Cover Controls
```yaml
# Test sequence for covers
test_sequence:
  1. Open Cover:
     - Service: cover.open_cover
     - Entity: cover.rako_room_3_channel_1  
     - Expected: Blinds/curtains open

  2. Set Position:
     - Service: cover.set_cover_position
     - Data: {"position": 50}
     - Expected: Cover moves to 50% open

  3. Stop Movement:
     - Service: cover.stop_cover
     - Expected: Cover stops immediately

  4. Close Cover:
     - Service: cover.close_cover
     - Expected: Cover closes completely
```

### Performance Testing

#### Response Time Validation
```bash
# Test command response times
# Expected response times:
# - UDP Commands: < 100ms
# - Telnet Fallback: < 500ms  
# - Status Updates: < 50ms

# Test script example:
#!/bin/bash
start_time=$(date +%s%N)
mosquitto_pub -h localhost -t "rako/room/1/channel/1/set" -m '{"state": "ON"}'
# Wait for status update
end_time=$(date +%s%N)
response_time=$(((end_time - start_time) / 1000000))
echo "Response time: ${response_time}ms"
```

#### Load Testing
```python
# Python script for load testing
import asyncio
import aiohttp
import time

async def send_command(session, room, channel, command):
    """Send test command and measure response."""
    start_time = time.time()
    
    payload = {
        "topic": f"rako/room/{room}/channel/{channel}/set",
        "payload": command
    }
    
    async with session.post('http://localhost:1883/mqtt/publish', json=payload) as resp:
        end_time = time.time()
        return end_time - start_time

async def load_test():
    """Run load test with multiple concurrent commands."""
    async with aiohttp.ClientSession() as session:
        tasks = []
        
        # Create 50 concurrent commands
        for i in range(50):
            room = (i % 5) + 1
            channel = (i % 3) + 1
            command = '{"state": "ON", "brightness": ' + str((i % 255)) + '}'
            
            task = send_command(session, room, channel, command)
            tasks.append(task)
        
        # Execute all commands concurrently
        response_times = await asyncio.gather(*tasks)
        
        # Analyze results
        avg_time = sum(response_times) / len(response_times)
        max_time = max(response_times)
        min_time = min(response_times)
        
        print(f"Average response time: {avg_time:.3f}s")
        print(f"Max response time: {max_time:.3f}s") 
        print(f"Min response time: {min_time:.3f}s")

# Run load test
asyncio.run(load_test())
```

## Troubleshooting Device Issues

### Common Device Problems

#### Devices Not Discovered
**Symptoms**: Expected devices missing from Home Assistant

**Diagnostic Steps**:
1. **Check Rako Bridge XML**:
   ```bash
   curl http://BRIDGE_IP/rako.xml | xmllint --format -
   ```
   
2. **Verify Room/Channel Configuration**:
   - Rooms must have valid ID (1-1023)
   - Channels must have valid ID (1-255)
   - Device types must be specified

3. **Check Discovery Logs**:
   - Enable debug mode in bridge configuration
   - Restart bridge and monitor logs
   - Look for XML parsing errors

**Solutions**:
- Configure missing rooms/channels in Rako Bridge
- Verify device types in bridge configuration
- Restart discovery process

#### Commands Not Working
**Symptoms**: Home Assistant commands don't affect physical devices

**Diagnostic Steps**:
1. **Test MQTT Messages**:
   ```bash
   # Subscribe to command topics
   mosquitto_sub -h localhost -t "rako/room/+/channel/+/set"
   
   # Send test command
   mosquitto_pub -h localhost -t "rako/room/1/channel/1/set" \
     -m '{"state": "ON", "brightness": 255}'
   ```

2. **Check Bridge Connectivity**:
   ```bash
   # Test UDP connectivity  
   nc -u BRIDGE_IP 9761
   
   # Test telnet connectivity
   telnet BRIDGE_IP 9761
   ```

3. **Monitor Bridge Logs**:
   - Check for command acknowledgments
   - Look for protocol errors
   - Verify fallback to telnet if UDP fails

**Solutions**:
- Verify network connectivity to bridge
- Check bridge firmware version
- Test manual command via bridge interface

#### State Synchronization Issues  
**Symptoms**: Home Assistant state doesn't match physical device state

**Diagnostic Steps**:
1. **Check State Topics**:
   ```bash
   # Monitor state updates
   mosquitto_sub -h localhost -t "rako/room/+/channel/+/state" -v
   ```

2. **Verify Bridge Status Updates**:
   - Physical device changes should generate status messages
   - Check bridge UDP broadcast functionality
   - Test with bridge diagnostic interface

3. **Check Bridge Configuration**:
   - Verify status update interval settings
   - Check UDP broadcast address configuration
   - Ensure network allows UDP broadcast

**Solutions**:
- Configure bridge for regular status updates
- Check network broadcast permissions
- Restart bridge to reset UDP connection

### Advanced Diagnostics

#### Network Diagnostics
```bash
# Network connectivity test script
#!/bin/bash
BRIDGE_IP="192.168.1.100"

echo "Testing Rako Bridge connectivity..."

# Test ping
ping -c 4 $BRIDGE_IP
echo "Ping test complete"

# Test UDP port 9761
nc -zu $BRIDGE_IP 9761
echo "UDP port test: $?"

# Test TCP port 9761  
nc -z $BRIDGE_IP 9761
echo "TCP port test: $?"

# Test HTTP configuration
curl -s -o /dev/null -w "%{http_code}" http://$BRIDGE_IP/rako.xml
echo "HTTP test complete"

# Test UDP discovery
echo "D" | nc -u $BRIDGE_IP 9761
echo "UDP discovery test complete"
```

#### MQTT Diagnostics
```bash
# MQTT connectivity test script
#!/bin/bash
MQTT_HOST="localhost"

echo "Testing MQTT connectivity..."

# Test MQTT connection
mosquitto_pub -h $MQTT_HOST -t test/connection -m "test" -d
echo "MQTT publish test: $?"

# Test MQTT subscription
timeout 5s mosquitto_sub -h $MQTT_HOST -t test/connection -C 1
echo "MQTT subscribe test: $?"

# Test Rako-specific topics
mosquitto_pub -h $MQTT_HOST -t "rako/test" -m "test"
timeout 5s mosquitto_sub -h $MQTT_HOST -t "rako/test" -C 1
echo "Rako MQTT test complete"
```

## Next Steps

After device setup:

1. **Create Automations**: [Integration Examples](../reference/integration-examples.md)
2. **Dashboard Setup**: [Dashboard Configuration](../reference/dashboard-examples.md)
3. **Voice Control**: [Voice Assistant Integration](../reference/voice-integration.md)
4. **Monitoring Setup**: [Monitoring Guide](../operations/monitoring.md)
5. **Advanced Features**: [Advanced Configuration](../reference/advanced-features.md)

## Support Resources

- **Troubleshooting**: [Complete Troubleshooting Guide](troubleshooting.md)
- **Configuration Reference**: [Configuration Guide](configuration.md)
- **API Documentation**: [MQTT API Reference](../reference/mqtt-api.md)
- **Community Support**: [Home Assistant Community](https://community.home-assistant.io/)
- **Issue Reporting**: [GitHub Issues](https://github.com/errrrata/rakomqtt/issues)