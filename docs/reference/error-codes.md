# Error Codes and Diagnostics Reference

## Overview

This document provides a comprehensive reference for error codes, diagnostic procedures, and troubleshooting guidance for the Rako MQTT Bridge Home Assistant Add-on.

## Error Code Categories

### 1. Connection Errors (E1xxx)

#### E1001 - Bridge Discovery Failed
```
Error: Cannot find Rako bridge after 3 attempts
Cause: UDP broadcast discovery unsuccessful
```

**Diagnostic Steps:**
```bash
# Test network connectivity
ping <bridge_ip>

# Check UDP port accessibility
nmap -sU -p 9761 <bridge_ip>

# Verify broadcast capability
sudo tcpdump -i any port 9761
```

**Solutions:**
1. Verify bridge is powered and online
2. Check network connectivity between HA and bridge
3. Ensure UDP broadcasts are not blocked by firewall
4. Use manual bridge IP configuration

#### E1002 - UDP Communication Failure
```
Error: UDP timeout - possible network issue
Cause: UDP socket timeout or network interruption
```

**Diagnostic Commands:**
```python
# Test UDP connectivity
import socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(5)
sock.sendto(b'D', ('192.168.1.100', 9761))
response = sock.recvfrom(256)
```

**Automatic Fallback:**
- System automatically switches to telnet fallback
- UDP recovery attempted every 60 seconds

#### E1003 - Telnet Connection Failed
```
Error: Failed to connect to telnet interface
Cause: TCP connection to port 9761 failed
```

**Resolution:**
1. Verify bridge telnet service is running
2. Check firewall blocking TCP port 9761
3. Test with manual telnet connection:
```bash
telnet <bridge_ip> 9761
```

#### E1004 - MQTT Connection Failed
```
Error: Timeout waiting for MQTT connection
Cause: MQTT broker unreachable or authentication failed
```

**Diagnostic Steps:**
```bash
# Test MQTT connectivity
mosquitto_pub -h <mqtt_host> -t test -m "hello"

# Check MQTT logs
docker logs homeassistant_mqtt_1

# Verify credentials
mosquitto_sub -h <mqtt_host> -u <user> -P <password> -t '#'
```

### 2. Protocol Errors (E2xxx)

#### E2001 - Invalid Command Format
```
Error: Command validation failed - invalid parameters
Cause: Malformed MQTT payload or unsupported command
```

**Example Invalid Payloads:**
```json
// Invalid brightness range
{"state": "ON", "brightness": 300}  // Max is 255

// Invalid scene number  
{"scene": 20}  // Max is 16

// Missing required fields
{"transition": 5}  // No state or brightness
```

**Valid Payload Examples:**
```json
// Correct light control
{"state": "ON", "brightness": 127, "transition": 3}

// Correct scene activation
{"scene": 2, "transition": 2}

// Correct cover control
{"command": "OPEN"}
```

#### E2002 - Checksum Validation Failed
```
Error: Checksum mismatch in UDP message
Cause: Data corruption or protocol version mismatch
```

**Diagnostic:**
```python
# Verify checksum calculation
def calculate_checksum(data: List[int]) -> int:
    total = sum(data) % 256
    return (256 - total) % 256

# Check message integrity
def verify_message(bytes_list: List[int]) -> bool:
    message_data = bytes_list[1:-1]
    expected = calculate_checksum(message_data)
    actual = bytes_list[-1]
    return expected == actual
```

#### E2003 - Unsupported Command Type
```
Error: Unknown command type: 0x{command:02x}
Cause: Bridge sent unrecognized command byte
```

**Resolution:**
- Commands are logged and treated as BUTTON_PRESS events
- Check bridge firmware version for compatibility
- Update bridge documentation if new command type

### 3. Device Errors (E3xxx)

#### E3001 - Device Not Found
```
Error: Device not found in bridge configuration
Cause: Room or channel ID not present in XML config
```

**Diagnostic Steps:**
1. Verify device exists in bridge configuration:
```bash
curl http://<bridge_ip>/rako.xml | grep -A5 -B5 "Room id=\"{room_id}\""
```

2. Check channel configuration:
```xml
<Channel id="{channel_id}">
    <Name>Device Name</Name>
    <type>lights</type>
</Channel>
```

3. Trigger device discovery:
```python
discovery = RakoDiscovery(mqtt_client, bridge_host)
await discovery.async_publish_discovery_configs()
```

#### E3002 - Device Type Mismatch
```
Error: Unsupported device type for operation
Cause: Command not supported by device type
```

**Device Capability Matrix:**
| Command | Lights | Switch | Cover |
|---------|--------|--------|--------|
| brightness | ✅ | ❌ | ❌ |
| scenes | ✅ | ❌ | ❌ |
| position | ❌ | ❌ | ✅ |
| open/close | ❌ | ❌ | ✅ |

#### E3003 - Scene Not Available  
```
Error: Scene {scene_id} not configured for room {room_id}
Cause: Requested scene not defined in bridge
```

**Resolution:**
1. Check available scenes in XML config
2. Configure scene on bridge if needed
3. Use scene numbers 1-16 only

### 4. Configuration Errors (E4xxx)

#### E4001 - Invalid Configuration
```
Error: Configuration validation failed
Cause: Add-on configuration contains invalid values
```

**Valid Configuration:**
```yaml
rako_bridge_host: ""                    # Optional IP or empty for auto-discovery
mqtt_host: "core-mosquitto"             # Required MQTT broker
mqtt_user: ""                           # Optional username
mqtt_password: ""                       # Optional password  
debug: false                           # Boolean only
default_fade_rate: "medium"            # Valid: instant|fast|medium|slow|very_slow|extra_slow
```

#### E4002 - Service Dependency Failed
```
Error: MQTT service not available
Cause: Home Assistant MQTT integration not configured
```

**Resolution:**
1. Install MQTT integration in Home Assistant
2. Configure MQTT broker (e.g., Mosquitto add-on)
3. Verify MQTT service is running:
```bash
docker ps | grep mqtt
```

#### E4003 - Network Configuration Error
```
Error: Host network access required
Cause: Add-on cannot access UDP broadcasts without host networking
```

**Technical Details:**
- Add-on requires `host_network: true` in config.yaml
- UDP broadcast discovery needs direct network access
- Container networking blocks broadcast packets

### 5. Runtime Errors (E5xxx)

#### E5001 - Task Execution Failed
```
Error: Critical task {task_name} crashed
Cause: Unhandled exception in async task
```

**Task Recovery:**
```python
# Tasks are monitored and restarted on failure
CRITICAL_TASKS = [
    "watch_rako",           # UDP message monitoring
    "process_mqtt_messages", # MQTT command processing
    "publish_status_updates", # Status publishing
    "maintain_availability"  # Heartbeat maintenance
]
```

#### E5002 - Memory/Resource Exhaustion
```
Error: Queue full or memory limit exceeded
Cause: Message processing backlog
```

**Monitoring Commands:**
```bash
# Check container memory usage
docker stats rako_mqtt_bridge

# Monitor queue sizes
echo "UDP Queue: $(cat /proc/{pid}/status | grep VmRSS)"

# Check log file sizes
du -sh /data/logs/
```

#### E5003 - State Synchronization Failed
```
Error: Device state inconsistency detected
Cause: Bridge state differs from Home Assistant state
```

**Recovery Actions:**
1. Automatic state resynchronization after 30 seconds
2. Manual resync via bridge restart
3. Clear retained MQTT messages if needed:
```bash
mosquitto_pub -h <broker> -t "rako/room/+/channel/+/state" -n -r -d
```

## Diagnostic Tools and Commands

### 1. Built-in Diagnostics

#### Log Analysis Commands
```bash
# View real-time logs
docker logs -f addon_rako_mqtt_bridge

# Search for specific errors
docker logs addon_rako_mqtt_bridge 2>&1 | grep "ERROR"

# Filter by component
docker logs addon_rako_mqtt_bridge 2>&1 | grep "RakoBridge"
```

#### Debug Mode
```yaml
# Enable in add-on configuration
debug: true
```

**Debug Output Includes:**
- Detailed protocol message logging
- MQTT payload inspection
- Connection state changes
- Command execution traces

### 2. Network Diagnostics

#### Connectivity Tests
```bash
# Test UDP connectivity
nc -u <bridge_ip> 9761

# Test TCP connectivity  
nc <bridge_ip> 9761

# Test HTTP config access
curl http://<bridge_ip>/rako.xml

# Test MQTT connectivity
mosquitto_sub -h <mqtt_host> -t rako/+/+/+/state
```

#### Network Analysis
```bash
# Monitor UDP traffic
tcpdump -i any -n port 9761

# Check routing
traceroute <bridge_ip>

# Verify multicast/broadcast
ip route show | grep broadcast
```

### 3. Bridge Configuration Analysis

#### Configuration Validation
```python
import xml.etree.ElementTree as ET
import aiohttp

async def validate_bridge_config(bridge_ip: str):
    """Validate bridge XML configuration."""
    async with aiohttp.ClientSession() as session:
        url = f"http://{bridge_ip}/rako.xml"
        try:
            async with session.get(url, timeout=5) as response:
                xml_content = await response.text()
                root = ET.fromstring(xml_content)
                
                # Validate structure
                info = root.find('info')
                if not info:
                    return "Missing bridge info section"
                    
                rooms = root.findall('.//Room')
                if not rooms:
                    return "No rooms configured"
                    
                return f"Valid config: {len(rooms)} rooms found"
        except Exception as e:
            return f"Config validation failed: {e}"
```

#### Device Discovery Status
```python
# Check device discovery completion
async def check_discovery_status():
    """Verify all devices were discovered."""
    discovery = RakoDiscovery(mqtt_client, bridge_host)
    
    # Get bridge config
    rooms = await discovery._async_get_rooms_from_bridge()
    
    # Count expected vs actual devices
    expected_devices = sum(len(room.channels) + 1 for room in rooms)  # +1 for channel 0
    
    # Check MQTT discovery topics
    discovered_topics = await get_ha_discovery_topics()
    
    return {
        "expected": expected_devices,
        "discovered": len(discovered_topics),
        "missing": expected_devices - len(discovered_topics)
    }
```

### 4. MQTT Diagnostics

#### Topic Monitoring
```bash
# Monitor all Rako topics
mosquitto_sub -h <broker> -t "rako/#" -v

# Monitor Home Assistant discovery
mosquitto_sub -h <broker> -t "homeassistant/+/rako_+/config" -v

# Monitor bridge status
mosquitto_sub -h <broker> -t "rako/bridge/status" -v
```

#### Message Validation
```python
import json
from marshmallow import ValidationError

def validate_mqtt_payload(topic: str, payload: str):
    """Validate MQTT message format."""
    try:
        data = json.loads(payload)
        
        # Validate based on topic type
        if "/set" in topic:
            # Command validation
            required_fields = ["state"] if "brightness" not in data else ["state", "brightness"]
            missing = [field for field in required_fields if field not in data]
            if missing:
                return f"Missing required fields: {missing}"
                
        elif "/state" in topic:
            # State validation  
            if "state" not in data:
                return "Missing state field"
                
        return "Valid payload"
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"
    except Exception as e:
        return f"Validation error: {e}"
```

## Common Issues and Solutions

### Issue: Bridge Not Discovered
**Symptoms:**
- "Cannot find Rako bridge" error
- Add-on fails to start

**Diagnostic:**
```bash
# Check bridge power and network
ping <bridge_ip>

# Test UDP broadcast capability
sudo nmap -sU --packet-trace -p 9761 255.255.255.255
```

**Solutions:**
1. **Use Manual Configuration:**
```yaml
rako_bridge_host: "192.168.1.100"
```

2. **Check Network Settings:**
- Ensure HA and bridge on same subnet
- Verify UDP broadcasts not blocked
- Check for network isolation/VLANs

### Issue: Devices Not Appearing in Home Assistant
**Symptoms:**
- Bridge connects but no devices in HA
- Discovery process fails

**Diagnostic:**
```bash
# Check discovery topics
mosquitto_sub -h <mqtt_broker> -t "homeassistant/+/rako_+/config"

# Verify bridge XML config
curl http://<bridge_ip>/rako.xml | xmllint --format -
```

**Solutions:**
1. **Restart Discovery:**
- Restart the add-on to trigger rediscovery
- Check bridge XML configuration is valid

2. **Clear Discovery Cache:**
```bash
# Clear retained discovery messages
mosquitto_pub -h <broker> -t "homeassistant/light/rako_1_1/config" -n -r
```

### Issue: Commands Not Working
**Symptoms:**
- HA shows devices but controls don't work
- Commands timeout

**Diagnostic:**
```bash
# Test manual command
mosquitto_pub -h <broker> -t "rako/room/1/channel/1/set" -m '{"state": "ON", "brightness": 255}'

# Check bridge response
docker logs addon_rako_mqtt_bridge | grep "Sending command"
```

**Solutions:**
1. **Verify Command Format:**
```json
// Correct format
{"state": "ON", "brightness": 127}

// Common mistakes
{"State": "ON"}  // Wrong case
{"brightness": "127"}  // String instead of number
```

2. **Check UDP/Telnet Connectivity:**
- UDP timeout triggers telnet fallback
- Verify both protocols work

### Issue: State Synchronization Problems
**Symptoms:**
- HA state doesn't match physical device
- Status updates delayed or missing

**Diagnostic:**
```bash
# Monitor status messages
docker logs -f addon_rako_mqtt_bridge | grep "Status update"

# Check UDP message flow
tcpdump -i any -n port 9761
```

**Solutions:**
1. **Force State Refresh:**
- Restart add-on to resync state
- Use bridge identify command for specific devices

2. **Check Message Filtering:**
- Ensure UDP socket properly bound to port 9761
- Verify no duplicate bridge instances

This comprehensive error reference enables effective troubleshooting and diagnostics of the Rako MQTT Bridge system.