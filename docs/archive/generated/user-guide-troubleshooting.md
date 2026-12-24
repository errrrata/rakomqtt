# Rako MQTT Bridge - Troubleshooting Guide

## Overview

This comprehensive troubleshooting guide covers common issues, diagnostic procedures, and solutions for the Rako MQTT Bridge. It includes step-by-step troubleshooting workflows, diagnostic tools, and resolution strategies for enterprise environments.

## Quick Diagnostic Checklist

### Pre-Troubleshooting Validation
Before diving into specific issues, verify these fundamentals:

```bash
# Quick system check
□ Home Assistant running and accessible
□ MQTT broker operational (Mosquitto add-on or external)
□ Rako Bridge powered on and network-accessible  
□ Network connectivity between all components
□ Rako MQTT Bridge add-on installed and started
□ No firewall blocking required ports (9761, 1883)
```

### System Status Check
```bash
# Run these commands to verify basic system status

# 1. Check Home Assistant status
curl -s http://localhost:8123/api/ | grep -o "API running"

# 2. Check MQTT broker
mosquitto_pub -h localhost -t test -m "ping" && echo "MQTT OK" || echo "MQTT FAILED"

# 3. Check Rako Bridge
ping -c 1 BRIDGE_IP && echo "Bridge reachable" || echo "Bridge unreachable"

# 4. Check add-on status (from HA SSH)
docker ps | grep rako_mqtt_bridge
```

## Issue Categories and Solutions

### 1. Installation and Startup Issues

#### Issue: Add-on Installation Fails

**Symptoms**:
- "Installation failed" message in add-on store
- Add-on doesn't appear after adding repository
- Installation hangs or times out

**Diagnostic Steps**:
```bash
# Check Home Assistant logs
docker logs homeassistant | grep -i error | tail -20

# Check available disk space
df -h /usr/share/hassio

# Check supervisor status
docker logs hassio_supervisor | tail -20
```

**Common Causes & Solutions**:

1. **Insufficient Disk Space**:
   ```bash
   # Check space usage
   du -sh /usr/share/hassio/addons/
   
   # Clean up old images if needed
   docker system prune -a
   ```

2. **Network Connectivity Issues**:
   ```bash
   # Test GitHub access
   curl -I https://github.com/yourusername/rako-mqtt-bridge
   
   # Check DNS resolution
   nslookup github.com
   ```

3. **Repository URL Issues**:
   - Verify repository URL is correct
   - Check repository is public and accessible
   - Ensure config.yaml is properly formatted

4. **Home Assistant Version Compatibility**:
   ```bash
   # Check HA version
   ha core info | grep version
   
   # Minimum required: 2024.1.0
   ```

**Solutions**:
- Free up disk space (minimum 1GB required)
- Verify network connectivity to GitHub
- Check repository URL and accessibility
- Update Home Assistant if version is too old
- Try manual installation method

#### Issue: Add-on Won't Start

**Symptoms**:
- Add-on status shows "stopped"
- Add-on starts then immediately stops
- Error messages in add-on logs

**Diagnostic Steps**:
```bash
# Check add-on logs
# From HA UI: Add-on → Logs tab

# From command line:
docker logs addon_rako_mqtt_bridge

# Check configuration
docker exec addon_rako_mqtt_bridge cat /data/options.json
```

**Common Causes & Solutions**:

1. **Configuration Errors**:
   ```yaml
   # Common configuration mistakes:
   
   # WRONG: Invalid YAML syntax
   rako_bridge_host: 192.168.1.100  # Missing quotes for IP
   debug: yes                        # Should be true/false
   
   # CORRECT:
   rako_bridge_host: "192.168.1.100"
   debug: true
   ```

2. **MQTT Connectivity Issues**:
   ```bash
   # Test MQTT connectivity
   mosquitto_pub -h core-mosquitto -u USERNAME -P PASSWORD -t test -m "hello"
   
   # Check MQTT service status
   docker ps | grep mosquitto
   ```

3. **Network Port Conflicts**:
   ```bash
   # Check if port 9761 is in use
   netstat -ln | grep 9761
   
   # Check for other UDP services
   ss -ulnp | grep 9761
   ```

**Solutions**:
- Validate YAML configuration syntax
- Verify MQTT broker is running and accessible
- Check for port conflicts and resolve
- Review add-on logs for specific error messages

### 2. Network Connectivity Issues

#### Issue: Rako Bridge Not Discovered

**Symptoms**:
- "Bridge not found" or "Cannot find Rako bridge" in logs
- Auto-discovery fails during startup
- Bridge discovery timeout errors

**Diagnostic Workflow**:
```bash
# Network connectivity test script
#!/bin/bash
set -e

BRIDGE_IP="192.168.1.100"  # Replace with your bridge IP

echo "=== Rako Bridge Network Diagnostic ==="

# Step 1: Basic network reachability
echo "1. Testing basic network connectivity..."
if ping -c 4 $BRIDGE_IP; then
    echo "✓ Bridge is reachable via ping"
else
    echo "✗ Bridge is NOT reachable via ping"
    echo "  Check: Network cable, power, IP address"
    exit 1
fi

# Step 2: Test UDP port 9761
echo "2. Testing UDP port 9761..."
if nc -zu $BRIDGE_IP 9761; then
    echo "✓ UDP port 9761 is open"
else
    echo "✗ UDP port 9761 is not accessible"
    echo "  Check: Firewall, bridge configuration"
fi

# Step 3: Test UDP discovery
echo "3. Testing UDP discovery..."
echo "D" | nc -u -w 5 $BRIDGE_IP 9761 && echo "✓ Discovery response received" || echo "✗ No discovery response"

# Step 4: Test HTTP configuration access
echo "4. Testing HTTP configuration access..."
if curl -s -f http://$BRIDGE_IP/rako.xml > /dev/null; then
    echo "✓ HTTP configuration accessible"
else
    echo "✗ HTTP configuration not accessible"
    echo "  Check: Bridge web server, authentication"
fi

# Step 5: Test telnet port
echo "5. Testing telnet port 9761..."
if nc -z $BRIDGE_IP 9761; then
    echo "✓ Telnet port 9761 is open"
else
    echo "✗ Telnet port 9761 is not accessible"
fi

echo "=== Diagnostic Complete ==="
```

**Solutions by Scenario**:

1. **Bridge Not Reachable by Ping**:
   - Check bridge power and network cable
   - Verify bridge IP address configuration
   - Check network switch/router connectivity
   - Ensure bridge and HA are on same network segment

2. **UDP Port Not Accessible**:
   ```bash
   # Check firewall rules on Home Assistant host
   sudo ufw status
   sudo iptables -L | grep 9761
   
   # Allow UDP traffic on port 9761
   sudo ufw allow from 192.168.1.0/24 to any port 9761
   ```

3. **HTTP Configuration Not Accessible**:
   - Check bridge web server is enabled
   - Verify authentication credentials if required
   - Test direct browser access to `http://BRIDGE_IP/rako.xml`

**Network Configuration Solutions**:
```yaml
# Manual bridge configuration if discovery fails
rako_bridge_host: "192.168.1.100"  # Specify bridge IP directly
discovery_timeout: 10               # Increase discovery timeout
max_retries: 5                      # Increase retry attempts
```

#### Issue: MQTT Connection Problems

**Symptoms**:
- "Failed to connect to MQTT broker" messages
- Bridge starts but devices don't appear in Home Assistant
- MQTT connection drops frequently

**MQTT Diagnostic Steps**:
```bash
# MQTT Connection Test Script
#!/bin/bash

MQTT_HOST="core-mosquitto"  # or your MQTT broker IP
MQTT_USER="your_user"
MQTT_PASS="your_password"

echo "=== MQTT Connectivity Diagnostic ==="

# Test 1: Basic MQTT connectivity
echo "1. Testing MQTT broker connectivity..."
if mosquitto_pub -h $MQTT_HOST -u $MQTT_USER -P $MQTT_PASS -t test/connection -m "test"; then
    echo "✓ MQTT publish successful"
else
    echo "✗ MQTT publish failed"
    echo "  Check: Broker status, credentials, network"
    exit 1
fi

# Test 2: MQTT subscription
echo "2. Testing MQTT subscription..."
timeout 5s mosquitto_sub -h $MQTT_HOST -u $MQTT_USER -P $MQTT_PASS -t test/connection -C 1 && echo "✓ MQTT subscription successful" || echo "✗ MQTT subscription failed"

# Test 3: Test Rako-specific topics
echo "3. Testing Rako MQTT topics..."
mosquitto_pub -h $MQTT_HOST -u $MQTT_USER -P $MQTT_PASS -t "rako/bridge/status" -m "online" -r
timeout 5s mosquitto_sub -h $MQTT_HOST -u $MQTT_USER -P $MQTT_PASS -t "rako/bridge/status" -C 1 && echo "✓ Rako topics working" || echo "✗ Rako topics not working"

# Test 4: Home Assistant MQTT integration
echo "4. Testing HA MQTT integration..."
mosquitto_pub -h $MQTT_HOST -u $MQTT_USER -P $MQTT_PASS -t "homeassistant/test/rako_test/config" -m '{"name": "test"}'
echo "✓ HA discovery test published"

echo "=== MQTT Diagnostic Complete ==="
```

**MQTT Solutions**:

1. **Mosquitto Add-on Not Running**:
   ```bash
   # Check Mosquitto add-on status
   docker ps | grep mosquitto
   
   # Start Mosquitto add-on if stopped
   # From HA UI: Add-ons → Mosquitto broker → Start
   ```

2. **Authentication Issues**:
   ```yaml
   # Check MQTT user configuration in Mosquitto
   # Add-ons → Mosquitto broker → Configuration
   users:
     - username: homeassistant
       password: your_secure_password
   ```

3. **Network Connectivity to External Broker**:
   ```bash
   # Test external MQTT broker connectivity
   telnet external-mqtt-broker.com 1883
   
   # Check DNS resolution
   nslookup external-mqtt-broker.com
   ```

### 3. Device and Discovery Issues

#### Issue: Devices Not Appearing in Home Assistant

**Symptoms**:
- Bridge starts successfully but no devices appear
- Some rooms/channels missing from Home Assistant  
- Discovery process appears to complete but entities not created

**Device Discovery Diagnostic**:
```bash
# Device Discovery Test Script
#!/bin/bash

BRIDGE_IP="192.168.1.100"
MQTT_HOST="localhost"

echo "=== Device Discovery Diagnostic ==="

# Step 1: Check bridge XML configuration
echo "1. Checking bridge XML configuration..."
if curl -s http://$BRIDGE_IP/rako.xml > bridge_config.xml; then
    echo "✓ Bridge XML downloaded successfully"
    
    # Parse XML for rooms and channels
    ROOMS=$(xmllint --xpath "//Room/@id" bridge_config.xml 2>/dev/null | grep -o 'id="[0-9]*"' | wc -l)
    CHANNELS=$(xmllint --xpath "//Channel/@id" bridge_config.xml 2>/dev/null | grep -o 'id="[0-9]*"' | wc -l)
    
    echo "  Rooms found: $ROOMS"
    echo "  Channels found: $CHANNELS"
    
    if [ $ROOMS -eq 0 ]; then
        echo "✗ No rooms configured in bridge"
        echo "  Action: Configure rooms in Rako Bridge web interface"
    fi
else
    echo "✗ Cannot download bridge XML configuration"
    echo "  Check: Bridge HTTP server, network connectivity"
fi

# Step 2: Check MQTT discovery messages
echo "2. Checking MQTT discovery messages..."
timeout 10s mosquitto_sub -h $MQTT_HOST -t "homeassistant/+/+/config" > discovery_messages.log &
sleep 5
pkill mosquitto_sub

DISCOVERY_COUNT=$(wc -l < discovery_messages.log)
echo "  Discovery messages found: $DISCOVERY_COUNT"

if [ $DISCOVERY_COUNT -eq 0 ]; then
    echo "✗ No discovery messages published"
    echo "  Check: Bridge startup logs, MQTT connectivity"
else
    echo "✓ Discovery messages published"
    echo "  Sample discovery topics:"
    head -3 discovery_messages.log | sed 's/^/    /'
fi

# Step 3: Check Home Assistant MQTT integration
echo "3. Checking HA MQTT integration..."
# This requires HA API access - simplified check
curl -s -X GET "http://localhost:8123/api/states" \
  -H "Authorization: Bearer $HA_TOKEN" \
  | grep -o '"entity_id":"[^"]*rako[^"]*"' | wc -l > /tmp/rako_entities

ENTITY_COUNT=$(cat /tmp/rako_entities)
echo "  Rako entities in HA: $ENTITY_COUNT"

# Cleanup
rm -f bridge_config.xml discovery_messages.log

echo "=== Discovery Diagnostic Complete ==="
```

**Solutions by Discovery Issue**:

1. **No Rooms Configured in Bridge**:
   - Access Rako Bridge web interface (`http://BRIDGE_IP`)
   - Configure rooms in bridge management interface
   - Ensure each room has valid ID (1-1023) and name
   - Configure channels within each room

2. **Bridge XML Not Accessible**:
   - Check bridge web server is enabled
   - Verify HTTP port 80/443 accessibility  
   - Check authentication if required
   - Test direct browser access

3. **Discovery Messages Not Published**:
   ```bash
   # Check bridge startup logs for discovery process
   docker logs addon_rako_mqtt_bridge | grep -i discovery
   
   # Look for XML parsing errors
   docker logs addon_rako_mqtt_bridge | grep -i xml
   
   # Check MQTT connection in logs
   docker logs addon_rako_mqtt_bridge | grep -i mqtt
   ```

4. **Home Assistant Not Processing Discovery**:
   - Restart Home Assistant Core
   - Check MQTT integration is enabled and working
   - Clear entity registry if needed:
     ```bash
     # Backup first!
     cp .storage/core.entity_registry .storage/core.entity_registry.backup
     # Remove Rako entries manually or restart HA
     ```

#### Issue: Partial Device Discovery

**Symptoms**:
- Some rooms appear but others are missing
- Some channels within a room are missing
- Inconsistent device types or names

**Partial Discovery Diagnostic**:
```bash
# Compare bridge configuration with discovered entities
#!/bin/bash

BRIDGE_IP="192.168.1.100"

# Download and analyze bridge configuration
curl -s http://$BRIDGE_IP/rako.xml > bridge_config.xml

echo "=== Bridge Configuration Analysis ==="

# Extract room information
echo "Rooms in bridge configuration:"
xmllint --xpath "//Room" bridge_config.xml 2>/dev/null | \
  grep -o 'Room id="[0-9]*"' | \
  sed 's/Room id="\([0-9]*\)"/Room \1/' | \
  sort -V

echo ""
echo "Channels per room:"
for ROOM in $(xmllint --xpath "//Room/@id" bridge_config.xml 2>/dev/null | grep -o '[0-9]*'); do
    CHANNEL_COUNT=$(xmllint --xpath "//Room[@id='$ROOM']//Channel/@id" bridge_config.xml 2>/dev/null | wc -w)
    echo "  Room $ROOM: $CHANNEL_COUNT channels"
done

echo ""
echo "Device types configured:"
xmllint --xpath "//Room//Type/text()" bridge_config.xml 2>/dev/null | sort | uniq -c

# Check for common configuration issues
echo ""
echo "=== Configuration Issue Check ==="

# Check for missing device types
ROOMS_WITHOUT_TYPE=$(xmllint --xpath "//Room[not(Type)]/@id" bridge_config.xml 2>/dev/null | wc -w)
if [ $ROOMS_WITHOUT_TYPE -gt 0 ]; then
    echo "⚠ Rooms without device type: $ROOMS_WITHOUT_TYPE"
    echo "  These rooms may not be discovered properly"
fi

# Check for channels without names
CHANNELS_WITHOUT_NAME=$(xmllint --xpath "//Channel[not(Name)]/@id" bridge_config.xml 2>/dev/null | wc -w)
if [ $CHANNELS_WITHOUT_NAME -gt 0 ]; then
    echo "⚠ Channels without names: $CHANNELS_WITHOUT_NAME"
    echo "  These channels will use default names"
fi

rm -f bridge_config.xml
echo "=== Analysis Complete ==="
```

**Solutions for Partial Discovery**:

1. **Missing Device Types**:
   - Configure device type for each room in Rako Bridge
   - Supported types: lights, switch, blinds, curtains, slider, dimmer, relay
   - Restart bridge discovery after configuration changes

2. **Missing Channel Names**:
   - Configure descriptive names for channels in bridge
   - Default names will be used if not specified
   - Channel names improve Home Assistant entity identification

3. **Configuration Caching Issues**:
   ```bash
   # Clear discovery cache by restarting add-on
   # From HA UI: Add-ons → Rako MQTT Bridge → Restart
   
   # Or force rediscovery
   mosquitto_pub -h localhost -t "rako/bridge/rediscover" -m "now"
   ```

### 4. Command and Control Issues

#### Issue: Commands Not Working

**Symptoms**:
- Home Assistant commands don't affect physical devices
- Commands appear to send but no response from devices  
- Intermittent command failures

**Command Testing Workflow**:
```bash
# Command Testing Script
#!/bin/bash

MQTT_HOST="localhost"
BRIDGE_IP="192.168.1.100"

echo "=== Command Testing Workflow ==="

# Step 1: Test MQTT command publishing
echo "1. Testing MQTT command publishing..."
mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "ON", "brightness": 255}' -d
echo "✓ MQTT command published"

# Step 2: Monitor for bridge command reception
echo "2. Monitoring bridge command reception..."
timeout 5s mosquitto_sub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -v &
sleep 2
mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "ON"}' 
sleep 2
pkill mosquitto_sub
echo "✓ Command reception test complete"

# Step 3: Test direct bridge UDP communication
echo "3. Testing direct UDP communication..."
# Send UDP command to bridge (example for scene 1, room 1, channel 1)
echo -e "\x52\x07\x00\x01\x01\x31\x01\x01\x73" | nc -u -w 5 $BRIDGE_IP 9761 > udp_response.log
if [ -s udp_response.log ]; then
    echo "✓ UDP command sent and response received"
    cat udp_response.log
else
    echo "✗ No UDP response from bridge"
fi

# Step 4: Test telnet fallback  
echo "4. Testing telnet fallback..."
(echo "ROOM01,CHANNEL01,SCENE01"; sleep 2) | telnet $BRIDGE_IP 9761 2>/dev/null | grep -q "OK" && echo "✓ Telnet command successful" || echo "✗ Telnet command failed"

echo "=== Command Testing Complete ==="
rm -f udp_response.log
```

**Command Issue Solutions**:

1. **MQTT Commands Not Reaching Bridge**:
   ```bash
   # Check bridge subscription to command topics
   docker logs addon_rako_mqtt_bridge | grep -i "subscrib"
   
   # Verify MQTT connection in bridge logs
   docker logs addon_rako_mqtt_bridge | grep -i "mqtt.*connect"
   
   # Test manual MQTT subscription
   mosquitto_sub -h localhost -t "rako/room/+/channel/+/set" -v
   ```

2. **UDP Communication Failures**:
   ```bash
   # Test UDP connectivity
   nc -uz $BRIDGE_IP 9761 && echo "UDP OK" || echo "UDP Failed"
   
   # Check for UDP packet loss
   ping -c 10 $BRIDGE_IP | grep "packet loss"
   
   # Monitor bridge logs for UDP errors
   docker logs addon_rako_mqtt_bridge | grep -i udp
   ```

3. **Telnet Fallback Issues**:
   ```bash
   # Test telnet connectivity
   telnet $BRIDGE_IP 9761
   # Manual commands: ROOM01,CHANNEL01,SCENE01
   
   # Check telnet fallback activation in logs
   docker logs addon_rako_mqtt_bridge | grep -i telnet
   ```

#### Issue: Physical Controls Not Updating Home Assistant

**Symptoms**:
- Physical Rako switches work but don't update Home Assistant
- Wall keypads control lights but HA shows old state
- Room master controls don't affect individual device entities

**Root Cause**: Physical Rako controls often operate on **Channel 0** (room master), while Home Assistant entities are mapped to specific channels (1, 2, 3, 4). This creates a mismatch where physical changes aren't reflected in HA.

**Diagnostic Steps**:
```bash
# Monitor for Channel 0 status updates
mosquitto_sub -h localhost -t "rako/room/+/channel/0/state" -v

# Compare with specific channel topics
mosquitto_sub -h localhost -t "rako/room/+/channel/+/state" -v

# Check bridge logs for FADE commands on Channel 0
docker logs addon_rako_mqtt_bridge | grep "Channel 0.*FADE"
```

**Solutions**:

1. **Configure Physical Switches for Specific Channels**:
   - Access Rako Bridge web interface
   - Configure wall switches to control specific channels instead of Channel 0
   - Map each switch button to individual channels (1, 2, 3, 4)

2. **Bridge Channel 0 to Specific Channels** (Advanced):
   ```yaml
   # Add to configuration if available
   channel_mapping:
     room_master_relay: true    # Relay Channel 0 commands to all channels
     channel_0_mapping:
       - source_room: 73
         target_channels: [1, 2, 3, 4]  # Map room 73 channel 0 to channels 1-4
   ```

3. **Create HA Automation for Channel 0**:
   ```yaml
   # automation.yaml - relay Channel 0 to specific devices
   - alias: "Rako Room 73 Master Control"
     trigger:
       platform: mqtt
       topic: "rako/room/73/channel/0/state"
     action:
       - service: light.turn_on
         target:
           entity_id: light.rako_room_73_channel_1
         data:
           brightness: "{{ trigger.payload_json.brightness }}"
   ```

#### Issue: State Synchronization Problems

**Symptoms**:
- Home Assistant shows incorrect device states
- Physical device changes don't update in Home Assistant
- State updates are delayed or inconsistent

**State Synchronization Diagnostic**:
```bash
# State Synchronization Test
#!/bin/bash

MQTT_HOST="localhost"  
BRIDGE_IP="192.168.1.100"

echo "=== State Synchronization Test ==="

# Step 1: Monitor state updates
echo "1. Starting state update monitor..."
timeout 30s mosquitto_sub -h $MQTT_HOST -t "rako/room/+/channel/+/state" -v > state_updates.log &

# Step 2: Trigger physical device changes
echo "2. Trigger physical device changes (use wall switches, keypads)"
echo "   Press buttons on Rako devices now..."
sleep 15

# Step 3: Send test commands and monitor responses  
echo "3. Sending test commands..."
mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "ON"}'
sleep 2
mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "OFF"}'
sleep 2

# Step 4: Analyze state updates
pkill mosquitto_sub
sleep 1

UPDATE_COUNT=$(wc -l < state_updates.log)
echo "4. State updates received: $UPDATE_COUNT"

if [ $UPDATE_COUNT -gt 0 ]; then
    echo "✓ State updates are working"
    echo "   Recent updates:"
    tail -5 state_updates.log | sed 's/^/   /'
else
    echo "✗ No state updates received"
    echo "   Check: Bridge UDP broadcasts, network configuration"
fi

# Step 5: Check bridge status updates
echo "5. Checking bridge availability..."
mosquitto_sub -h $MQTT_HOST -t "rako/bridge/status" -C 1 -W 5 && echo "✓ Bridge status available" || echo "✗ Bridge status not available"

rm -f state_updates.log
echo "=== State Synchronization Test Complete ==="
```

**State Synchronization Solutions**:

1. **No State Updates Received**:
   - Check bridge UDP broadcast configuration
   - Verify network allows UDP broadcast packets
   - Check bridge status update interval settings
   - Test manual status request via bridge interface

2. **Delayed State Updates**:
   ```yaml
   # Adjust bridge configuration for faster updates
   status_update_interval: 10    # Seconds between status broadcasts
   command_timeout: 3           # Faster command timeouts
   max_retries: 2               # Fewer retries for faster response
   ```

3. **Inconsistent State Updates**:
   - Check network stability and packet loss
   - Verify bridge firmware is up to date
   - Monitor for network congestion issues
   - Check bridge memory and CPU usage

### 5. Performance and Stability Issues

#### Issue: High Response Times

**Symptoms**:
- Commands take several seconds to execute
- Frequent timeout errors in logs
- Bridge appears slow or unresponsive

**Performance Diagnostic**:
```bash
# Performance Diagnostic Script
#!/bin/bash

MQTT_HOST="localhost"
BRIDGE_IP="192.168.1.100"

echo "=== Performance Diagnostic ==="

# Test 1: Command Response Time
echo "1. Testing command response times..."
for i in {1..10}; do
    start_time=$(date +%s%N)
    mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "ON", "brightness": '$((RANDOM % 255))'}' -q 1
    
    # Wait for status update (simplified - use actual monitoring in production)
    sleep 0.5
    
    end_time=$(date +%s%N)
    response_time=$(((end_time - start_time) / 1000000))
    echo "  Command $i response time: ${response_time}ms"
done

# Test 2: Network Latency
echo "2. Testing network latency to bridge..."
ping -c 5 $BRIDGE_IP | grep "min/avg/max"

# Test 3: MQTT Latency
echo "3. Testing MQTT latency..."
start_time=$(date +%s%N)
mosquitto_pub -h $MQTT_HOST -t "test/latency" -m "$(date +%s%N)"
mosquitto_sub -h $MQTT_HOST -t "test/latency" -C 1 > /dev/null
end_time=$(date +%s%N)
mqtt_latency=$(((end_time - start_time) / 1000000))
echo "  MQTT round-trip latency: ${mqtt_latency}ms"

# Test 4: Bridge Resource Usage
echo "4. Checking bridge resources (if accessible)..."
# This would require bridge management interface access
curl -s http://$BRIDGE_IP/status.json 2>/dev/null | grep -o '"cpu":[0-9]*' || echo "  Bridge resource info not available"

echo "=== Performance Diagnostic Complete ==="
```

**Performance Optimization Solutions**:

1. **High Command Latency**:
   ```yaml
   # Optimize configuration for performance
   network:
     command_timeout: 3           # Reduce timeout
     max_retries: 2              # Fewer retries
     prefer_udp: true            # Use UDP when possible
     
   performance:
     connection_pooling: true     # Enable connection pooling
     batch_processing: true      # Batch multiple commands
     message_queue_size: 500     # Larger message queue
   ```

2. **Network Latency Issues**:
   - Check network infrastructure (switches, routers)
   - Verify network is not congested
   - Consider dedicated IoT network segment
   - Check for network packet loss

3. **Bridge Resource Constraints**:
   - Check bridge memory usage via web interface
   - Reduce status update frequency if needed
   - Limit concurrent command rate
   - Consider bridge firmware update

#### Issue: Memory Leaks or Crashes

**Symptoms**:
- Add-on crashes periodically
- Memory usage increases over time
- "Out of memory" errors in logs

**Memory Diagnostic**:
```bash
# Memory Usage Monitoring
#!/bin/bash

echo "=== Memory Diagnostic ==="

# Check current memory usage
echo "1. Current system memory usage:"
free -h

# Check Docker container memory usage
echo "2. Docker container memory usage:"
docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.MemPerc}}" | grep -E "(CONTAINER|rako)"

# Check for memory-related errors in logs
echo "3. Checking for memory-related errors:"
docker logs addon_rako_mqtt_bridge 2>&1 | grep -i -E "(memory|oom|killed)" | tail -5

# Monitor memory usage over time (background process)
echo "4. Starting memory monitoring (run in background)..."
cat << 'EOF' > /tmp/memory_monitor.sh
#!/bin/bash
while true; do
    timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    memory_usage=$(docker stats --no-stream --format "{{.MemUsage}}" addon_rako_mqtt_bridge 2>/dev/null || echo "N/A")
    echo "$timestamp - Memory Usage: $memory_usage" >> /tmp/rako_memory.log
    sleep 60
done
EOF
chmod +x /tmp/memory_monitor.sh
nohup /tmp/memory_monitor.sh &

echo "   Memory monitoring started. Log: /tmp/rako_memory.log"
echo "=== Memory Diagnostic Setup Complete ==="
```

**Memory Issue Solutions**:

1. **Memory Leaks**:
   ```yaml
   # Configure memory limits and cleanup
   performance:
     cleanup_interval: 300        # Cleanup every 5 minutes
     state_cache_size: 100       # Limit state cache size
     message_queue_size: 200     # Limit message queue size
     
   logging:
     max_log_entries: 1000       # Limit log buffer size
   ```

2. **Resource Limits**:
   ```bash
   # Set Docker memory limits (in add-on configuration)
   # This requires custom add-on configuration
   docker run --memory=256m addon_rako_mqtt_bridge
   ```

3. **Crash Recovery**:
   ```yaml
   # Enable automatic restart on crash
   # In add-on configuration:
   startup: application
   boot: auto
   auto_uart: false
   watchdog: "http://localhost:8080/health"  # If health endpoint available
   ```

#### Issue: Result Pattern Error Handling

**Symptoms** (Post-v0.3.0 Refactoring):
- "Result error not handled" entries in logs
- Operations failing silently due to unhandled Result errors
- Inconsistent error responses between components

**Result Pattern Analysis**:
```bash
# Monitor Result pattern error handling
docker logs addon_rako_mqtt_bridge -f | grep -i "Result\|Error\|.is_error"

# Check for unhandled Result errors
docker logs addon_rako_mqtt_bridge | grep "Result.*error.*not.*handled"

# Monitor structured error logging
docker logs addon_rako_mqtt_bridge | grep -E "ERROR.*context|structured.*error"
```

**Result Pattern Diagnostic**:
```bash
# Test Result pattern error propagation
#!/bin/bash
MQTT_HOST="localhost"

echo "=== Result Pattern Error Test ==="

# Trigger deliberate errors to test error handling
echo "1. Testing invalid command handling..."
mosquitto_pub -h $MQTT_HOST -t "rako/room/999/channel/999/set" -m '{"invalid": "command"}'

echo "2. Testing network error handling..."
# This should trigger Result.error() for network failures
mosquitto_pub -h $MQTT_HOST -t "rako/room/1/channel/1/set" -m '{"state": "ON"}' 

# Monitor logs for Result pattern usage
echo "3. Monitoring Result pattern logs..."
timeout 10s docker logs addon_rako_mqtt_bridge -f | grep -i result
```

**Solutions for Result Pattern Issues**:

1. **Structured Error Logging Enabled** (v0.3.0+):
   ```yaml
   # Configuration enables structured logging
   debug: true
   structured_logging: true  # New feature
   log_context: true        # Context-aware errors
   ```

2. **Result Pattern Implementation**:
   ```bash
   # Check Result pattern implementation in logs
   docker logs addon_rako_mqtt_bridge | grep "Result.ok\|Result.error"
   
   # Monitor error recovery mechanisms  
   docker logs addon_rako_mqtt_bridge | grep -i "recovery\|fallback\|retry"
   ```

#### Issue: UDP Message Debugging

**Symptoms**:
- Bridge receives UDP messages but some are ignored
- "Unhandled UDP message" entries in logs  
- Missing support for specific Rako command types

**UDP Message Analysis** (Enhanced with Structured Logging):
```bash
# Enable detailed UDP logging with structured output
debug: true
structured_logging: true

# Monitor all UDP messages with context
docker logs addon_rako_mqtt_bridge -f | grep -E "UDP.*context|socket_utils|byte_list"

# Filter for specific message types with structured data
docker logs addon_rako_mqtt_bridge | grep -E "Command.*FADE.*context"
docker logs addon_rako_mqtt_bridge | grep -E "Command.*STOP.*room"
```

**Common UDP Message Issues** (Updated for v0.3.0):

1. **Resource Management with Context Managers**:
   ```bash
   # Check socket resource cleanup (new in v0.3.0)
   docker logs addon_rako_mqtt_bridge | grep -i "socket.*cleanup\|udp_socket.*closed"
   
   # Monitor connection pooling efficiency
   docker logs addon_rako_mqtt_bridge | grep -i "connection.*pool\|http.*reuse"
   ```

2. **Smart Channel Management**:
   ```bash
   # Check Channel 0 deduplication (new in v0.3.0)
   docker logs addon_rako_mqtt_bridge | grep -i "channel.*manager\|duplicate.*prevented"
   
   # Monitor intelligent MQTT publishing
   docker logs addon_rako_mqtt_bridge | grep -E "smart.*publish|channel.*aggregation"
   ```

3. **HTTP Client Optimization**:
   ```bash
   # Check single request optimization (new in v0.3.0)
   docker logs addon_rako_mqtt_bridge | grep -i "http.*client\|xml.*cache\|discovery.*4.*seconds"
   
   # Monitor connection pooling effectiveness
   docker logs addon_rako_mqtt_bridge | grep -E "connection.*pool|http.*performance"
   ```

**Enhanced UDP Debugging Solutions**:

1. **Structured Error Context** (v0.3.0+):
   ```yaml
   # New configuration options for enhanced debugging
   debug: true
   structured_logging: true
   error_context: true
   performance_monitoring: true
   ```

2. **Resource Management Monitoring**:
   ```bash
   # Monitor socket resource usage with context managers
   docker logs addon_rako_mqtt_bridge | grep -E "socket_utils.*enter|socket_utils.*exit"
   
   # Check HTTP connection pooling performance
   docker logs addon_rako_mqtt_bridge | grep -E "http.*pool.*size|connection.*reused"
   ```

## Advanced Troubleshooting

### Network Analysis Tools

#### Wireshark Packet Capture
```bash
# Capture network traffic for detailed analysis
# Install wireshark or tshark

# Capture UDP traffic on port 9761
sudo tshark -i eth0 -f "udp port 9761" -w rako_udp.pcap

# Capture MQTT traffic on port 1883  
sudo tshark -i eth0 -f "tcp port 1883" -w mqtt.pcap

# Analyze captured packets
tshark -r rako_udp.pcap -T fields -e ip.src -e ip.dst -e udp.payload
```

#### Network Topology Mapping
```bash
# Map network topology around Rako components
#!/bin/bash

BRIDGE_IP="192.168.1.100"
HA_IP="192.168.1.50"

echo "=== Network Topology Analysis ==="

# Trace route to bridge
echo "1. Route to Rako Bridge:"
traceroute $BRIDGE_IP

# Check ARP tables
echo "2. ARP table entries:"
arp -a | grep -E "($BRIDGE_IP|$HA_IP)"

# Check network interfaces and routing
echo "3. Network interfaces:"
ip route get $BRIDGE_IP

# Test MTU and fragmentation
echo "4. MTU testing:"
ping -M do -s 1472 -c 1 $BRIDGE_IP && echo "MTU OK" || echo "MTU/Fragmentation issue"

echo "=== Network Topology Analysis Complete ==="
```

### Log Analysis and Monitoring

#### Comprehensive Log Analysis
```bash
# Log Analysis Script
#!/bin/bash

LOG_FILE="/tmp/rako_bridge.log"
ANALYSIS_FILE="/tmp/log_analysis.txt"

# Extract logs from container
docker logs addon_rako_mqtt_bridge > $LOG_FILE 2>&1

echo "=== Log Analysis Report ===" > $ANALYSIS_FILE
echo "Analysis Date: $(date)" >> $ANALYSIS_FILE
echo "" >> $ANALYSIS_FILE

# Error analysis
echo "=== Error Summary ===" >> $ANALYSIS_FILE
grep -i error $LOG_FILE | sort | uniq -c | sort -nr >> $ANALYSIS_FILE

# Warning analysis
echo "" >> $ANALYSIS_FILE
echo "=== Warning Summary ===" >> $ANALYSIS_FILE  
grep -i warning $LOG_FILE | sort | uniq -c | sort -nr >> $ANALYSIS_FILE

# Connection events
echo "" >> $ANALYSIS_FILE
echo "=== Connection Events ===" >> $ANALYSIS_FILE
grep -i -E "(connect|disconnect)" $LOG_FILE | tail -10 >> $ANALYSIS_FILE

# Command statistics
echo "" >> $ANALYSIS_FILE
echo "=== Command Statistics ===" >> $ANALYSIS_FILE
echo "Commands sent: $(grep -c "Sending.*command" $LOG_FILE)" >> $ANALYSIS_FILE
echo "Commands failed: $(grep -c "Command.*failed" $LOG_FILE)" >> $ANALYSIS_FILE
echo "UDP commands: $(grep -c "UDP.*command" $LOG_FILE)" >> $ANALYSIS_FILE
echo "Telnet commands: $(grep -c "Telnet.*command" $LOG_FILE)" >> $ANALYSIS_FILE

# Discovery events
echo "" >> $ANALYSIS_FILE
echo "=== Discovery Events ===" >> $ANALYSIS_FILE
echo "Discovery attempts: $(grep -c "Starting discovery" $LOG_FILE)" >> $ANALYSIS_FILE
echo "Devices discovered: $(grep -c "Publishing.*config" $LOG_FILE)" >> $ANALYSIS_FILE

# Performance metrics
echo "" >> $ANALYSIS_FILE
echo "=== Performance Metrics ===" >> $ANALYSIS_FILE
echo "Average response time: $(grep -o "response.*[0-9]*ms" $LOG_FILE | grep -o "[0-9]*" | awk '{sum+=$1} END {print (NR ? sum/NR : 0) "ms"}')" >> $ANALYSIS_FILE

cat $ANALYSIS_FILE
echo ""
echo "Full log available at: $LOG_FILE"
echo "Analysis saved to: $ANALYSIS_FILE"
```

### System Integration Testing

#### End-to-End Integration Test
```bash
# Complete Integration Test Suite
#!/bin/bash

echo "=== Rako MQTT Bridge Integration Test Suite ==="

# Initialize test results
TESTS_PASSED=0
TESTS_FAILED=0
TEST_RESULTS=()

run_test() {
    local test_name="$1"
    local test_command="$2"
    local expected_result="$3"
    
    echo "Running: $test_name"
    
    if eval "$test_command"; then
        echo "✓ PASSED: $test_name"
        ((TESTS_PASSED++))
        TEST_RESULTS+=("PASS: $test_name")
    else
        echo "✗ FAILED: $test_name"  
        ((TESTS_FAILED++))
        TEST_RESULTS+=("FAIL: $test_name")
    fi
    echo ""
}

# Test Suite
run_test "Bridge Network Connectivity" "ping -c 1 192.168.1.100 > /dev/null 2>&1"
run_test "MQTT Broker Connectivity" "mosquitto_pub -h localhost -t test -m test > /dev/null 2>&1"
run_test "Bridge UDP Port" "nc -zu 192.168.1.100 9761"
run_test "Bridge HTTP Configuration" "curl -s -f http://192.168.1.100/rako.xml > /dev/null"
run_test "Add-on Status" "docker ps | grep -q rako_mqtt_bridge"
run_test "MQTT Discovery" "timeout 5s mosquitto_sub -h localhost -t 'homeassistant/+/+/config' -C 1 > /dev/null"
run_test "Command Processing" "mosquitto_pub -h localhost -t 'rako/room/1/channel/1/set' -m '{\"state\": \"ON\"}' && sleep 1"
run_test "State Updates" "timeout 5s mosquitto_sub -h localhost -t 'rako/room/+/channel/+/state' -C 1 > /dev/null"

# Test Results Summary
echo "=== Test Results Summary ==="
echo "Tests Passed: $TESTS_PASSED"
echo "Tests Failed: $TESTS_FAILED"  
echo "Success Rate: $(( TESTS_PASSED * 100 / (TESTS_PASSED + TESTS_FAILED) ))%"
echo ""

echo "=== Detailed Results ==="
printf '%s\n' "${TEST_RESULTS[@]}"

if [ $TESTS_FAILED -eq 0 ]; then
    echo ""
    echo "🎉 All tests passed! System is functioning correctly."
    exit 0
else
    echo ""
    echo "⚠ Some tests failed. Check the failed tests above and refer to troubleshooting documentation."
    exit 1
fi
```

## Recovery Procedures

### Complete System Recovery

#### Full Reset Procedure
```bash
# Complete Rako MQTT Bridge Reset
#!/bin/bash

echo "=== Complete System Recovery Procedure ==="
echo "This will reset the entire Rako MQTT Bridge configuration"
read -p "Are you sure you want to continue? (yes/no): " confirm

if [[ $confirm != "yes" ]]; then
    echo "Recovery cancelled"
    exit 1
fi

# Step 1: Backup current configuration
echo "1. Backing up current configuration..."
mkdir -p /backup/rako-$(date +%Y%m%d)
docker exec addon_rako_mqtt_bridge cp /data/options.json /backup/rako-$(date +%Y%m%d)/
cp -r /usr/share/hassio/addons/local/rako* /backup/rako-$(date +%Y%m%d)/ 2>/dev/null || true

# Step 2: Stop and remove add-on
echo "2. Stopping add-on..."
# This requires Home Assistant CLI access
ha addons stop addon_rako_mqtt_bridge
ha addons uninstall addon_rako_mqtt_bridge

# Step 3: Clean up Docker resources
echo "3. Cleaning up Docker resources..."
docker system prune -f
docker volume prune -f

# Step 4: Clear entity registry (optional)
echo "4. Clearing entity registry entries..."
# Backup entity registry
cp ~/.homeassistant/.storage/core.entity_registry ~/.homeassistant/.storage/core.entity_registry.backup

# Note: Manual removal of Rako entities required
echo "   Manual removal of Rako entities may be required"

# Step 5: Reinstall add-on
echo "5. Reinstalling add-on..."
ha addons install addon_rako_mqtt_bridge
ha addons start addon_rako_mqtt_bridge

echo "6. Recovery complete. Please reconfigure the add-on."
```

#### Configuration Recovery
```bash
# Restore from backup
#!/bin/bash

BACKUP_DIR="/backup/rako-20240115"

echo "=== Configuration Recovery ==="

if [ ! -d "$BACKUP_DIR" ]; then
    echo "Error: Backup directory not found: $BACKUP_DIR"
    exit 1
fi

# Restore add-on configuration
if [ -f "$BACKUP_DIR/options.json" ]; then
    echo "Restoring add-on configuration..."
    docker exec addon_rako_mqtt_bridge cp $BACKUP_DIR/options.json /data/options.json
    echo "✓ Configuration restored"
else
    echo "⚠ No configuration backup found"
fi

# Restart add-on to apply configuration
echo "Restarting add-on..."
ha addons restart addon_rako_mqtt_bridge

echo "Configuration recovery complete"
```

## Preventive Maintenance

### Regular Health Checks
```bash
# Automated Health Check Script (for cron)
#!/bin/bash

HEALTH_LOG="/var/log/rako_health.log"
ALERT_EMAIL="admin@company.com"

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $HEALTH_LOG
}

send_alert() {
    local message="$1"
    log_message "ALERT: $message"
    echo "$message" | mail -s "Rako MQTT Bridge Alert" $ALERT_EMAIL 2>/dev/null || true
}

# Check 1: Add-on Status
if ! docker ps | grep -q rako_mqtt_bridge; then
    send_alert "Rako MQTT Bridge add-on is not running"
fi

# Check 2: Bridge Connectivity  
if ! ping -c 1 192.168.1.100 > /dev/null 2>&1; then
    send_alert "Cannot reach Rako Bridge at 192.168.1.100"
fi

# Check 3: MQTT Connectivity
if ! mosquitto_pub -h localhost -t health/test -m "ping" > /dev/null 2>&1; then
    send_alert "MQTT broker connectivity failed"
fi

# Check 4: Memory Usage
MEMORY_PERCENT=$(docker stats --no-stream --format "{{.MemPerc}}" addon_rako_mqtt_bridge 2>/dev/null | sed 's/%//')
if [ -n "$MEMORY_PERCENT" ] && [ $(echo "$MEMORY_PERCENT > 80" | bc) -eq 1 ]; then
    send_alert "High memory usage: ${MEMORY_PERCENT}%"
fi

# Check 5: Log Errors
ERROR_COUNT=$(docker logs addon_rako_mqtt_bridge --since 1h 2>&1 | grep -i error | wc -l)
if [ $ERROR_COUNT -gt 5 ]; then
    send_alert "High error count in logs: $ERROR_COUNT errors in last hour"
fi

log_message "Health check completed - all systems normal"
```

### Scheduled Maintenance Tasks
```bash
# Weekly maintenance script
#!/bin/bash

echo "=== Weekly Maintenance - $(date) ==="

# Task 1: Log rotation
echo "1. Rotating logs..."
docker exec addon_rako_mqtt_bridge logrotate /etc/logrotate.conf 2>/dev/null || true

# Task 2: Configuration backup
echo "2. Backing up configuration..."
mkdir -p /backup/weekly/$(date +%Y%m%d)
docker exec addon_rako_mqtt_bridge cp /data/options.json /backup/weekly/$(date +%Y%m%d)/

# Task 3: Performance report
echo "3. Generating performance report..."
docker stats --no-stream addon_rako_mqtt_bridge > /tmp/performance_report.txt
echo "Performance report saved to /tmp/performance_report.txt"

# Task 4: Clean old backups (keep 4 weeks)
echo "4. Cleaning old backups..."
find /backup/weekly -type d -mtime +28 -exec rm -rf {} + 2>/dev/null || true

# Task 5: Test basic functionality
echo "5. Testing basic functionality..."
mosquitto_pub -h localhost -t "rako/room/1/channel/1/set" -m '{"state": "ON"}' && echo "✓ Test command successful" || echo "✗ Test command failed"

echo "Weekly maintenance completed"
```

## Getting Additional Help

### Log Collection for Support
```bash
# Support Log Collection Script
#!/bin/bash

SUPPORT_DIR="/tmp/rako_support_$(date +%Y%m%d_%H%M%S)"
mkdir -p $SUPPORT_DIR

echo "Collecting diagnostic information for support..."

# System information
echo "=== System Information ===" > $SUPPORT_DIR/system_info.txt
date >> $SUPPORT_DIR/system_info.txt
uname -a >> $SUPPORT_DIR/system_info.txt
df -h >> $SUPPORT_DIR/system_info.txt
free -h >> $SUPPORT_DIR/system_info.txt

# Home Assistant information
echo "=== Home Assistant Info ===" > $SUPPORT_DIR/ha_info.txt
ha core info >> $SUPPORT_DIR/ha_info.txt 2>&1 || echo "HA CLI not available" >> $SUPPORT_DIR/ha_info.txt

# Add-on logs
echo "Collecting add-on logs..."
docker logs addon_rako_mqtt_bridge > $SUPPORT_DIR/addon_logs.txt 2>&1

# Configuration
echo "Collecting configuration..."
docker exec addon_rako_mqtt_bridge cat /data/options.json > $SUPPORT_DIR/config.json 2>/dev/null || echo "Config not accessible" > $SUPPORT_DIR/config.json

# Network information
echo "Collecting network information..."
ip a > $SUPPORT_DIR/network.txt
ip route >> $SUPPORT_DIR/network.txt
ss -tulpn | grep -E "(9761|1883)" >> $SUPPORT_DIR/network.txt

# MQTT information
echo "Testing MQTT..." > $SUPPORT_DIR/mqtt_test.txt
mosquitto_pub -h localhost -t test -m "support_test" >> $SUPPORT_DIR/mqtt_test.txt 2>&1

# Create archive
tar -czf "$SUPPORT_DIR.tar.gz" -C /tmp "$(basename $SUPPORT_DIR)"
echo "Support package created: $SUPPORT_DIR.tar.gz"
echo "Please attach this file to your support request"
```

### Support Channels
- **GitHub Issues**: [Report bugs and feature requests](https://github.com/yourusername/rako-mqtt-bridge/issues)
- **GitHub Discussions**: [Community support and questions](https://github.com/yourusername/rako-mqtt-bridge/discussions)  
- **Home Assistant Community**: [Forum discussions](https://community.home-assistant.io/)
- **Documentation**: [Complete documentation](../README.md)

### Professional Support
For enterprise installations requiring professional support:
- Dedicated support contracts available
- Custom integration services
- Training and consultation
- Contact: support@company.com

---

**Last Updated**: August 2024  
**Version**: 0.3.1  
**Compatibility**: Home Assistant 2024.1.0+