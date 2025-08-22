# Rako MQTT Bridge - Deployment Modes Guide

## Overview

The Rako MQTT Bridge now supports **dual-mode deployment**, inspired by the successful volvo2mqtt approach. This provides maximum flexibility while maintaining a single, well-tested codebase.

## Deployment Mode Comparison

| Feature | Home Assistant Add-on | Standalone Docker | Notes |
|---------|---------------------|------------------|-------|
| **Installation** | HA Add-on Store | Docker Hub/GHCR | Single image source |
| **Configuration** | Web UI | Environment Variables | Both support auto-discovery |
| **MQTT Setup** | Auto-configured | Manual/Discovery | Supervisor API integration |
| **Updates** | HA Update System | Docker image tags | Automatic vs manual |
| **Monitoring** | Supervisor logs | Container logs | Consistent format |
| **Networking** | Supervisor managed | Host mode required | UDP broadcast support |
| **Storage** | `/data` persistence | Volume mounts | State preservation |
| **Dependencies** | MQTT service detection | External MQTT broker | Service coordination |

## Mode Selection Guide

### Choose **Home Assistant Add-on Mode** if:
- ✅ You use Home Assistant OS, Supervised, or Container
- ✅ You want zero-configuration deployment
- ✅ You prefer GUI-based configuration
- ✅ You want automatic MQTT service integration
- ✅ You use the Home Assistant update system
- ✅ You want Supervisor lifecycle management

### Choose **Standalone Docker Mode** if:
- ✅ You use Home Assistant Core (no Supervisor)
- ✅ You run Home Assistant in Docker but prefer separate containers
- ✅ You want to deploy on non-Home Assistant systems
- ✅ You prefer infrastructure-as-code approaches
- ✅ You need custom networking configurations
- ✅ You want to integrate with existing Docker orchestration

## Home Assistant Add-on Mode

### Quick Installation
1. **Add Repository**: Settings → Add-ons → Add-on Store → ⋮ → Repositories
   ```
   https://github.com/errrrata/rakomqtt
   ```

2. **Install Add-on**: Find "Rako MQTT Bridge" → Install

3. **Configure** (minimal):
   ```yaml
   rako_bridge_host: ""          # Auto-discovery
   mqtt:
     broker: "auto_broker"       # Auto-detects HA MQTT
     username: "auto_user"       # Auto-configured
     password: "auto_password"   # Auto-configured
   ```

4. **Start**: Enable "Start on boot" → Start

### Advanced Configuration
```yaml
# Custom bridge IP (if auto-discovery fails)
rako_bridge_host: "192.168.1.100"

# Debug mode
debug: true

# Custom fade timing
default_fade_rate: "slow"

# Manual MQTT configuration (overrides auto-discovery)
mqtt:
  broker: "192.168.1.200" 
  port: 1883
  username: "mqtt_user"
  password: "mqtt_pass"

# Timing adjustments
rako_data:
  discover_timeout: 45
  status_update_interval: 30
  reconnect_interval: 180
```

### MQTT Auto-Discovery Process

The add-on automatically discovers MQTT configuration:

1. **Check Supervisor Services**: Queries `http://supervisor/services` for MQTT service
2. **Extract Credentials**: Gets broker, port, username, password from service info  
3. **Fallback to Defaults**: Uses `core-mosquitto:1883` if service not found
4. **Manual Override**: Respects manual configuration if provided

## Standalone Docker Mode

### Docker Compose (Recommended)
```yaml
version: "3.8"
services:
  rakomqtt:
    image: ghcr.io/errrrata/rakomqtt:latest
    container_name: rakomqtt
    restart: unless-stopped
    network_mode: host  # Required for UDP discovery
    environment:
      # volvo2mqtt-style configuration
      - CONF_debug=false
      - CONF_defaultFadeRate=medium
      - CONF_mqtt=@json {"broker":"192.168.1.100","port":1883,"username":"mqtt_user","password":"mqtt_pass"}
      - CONF_rakoData=@json {"bridge_host":"192.168.1.200","discover_timeout":30,"status_update_interval":60}
      - TZ=Europe/London
    volumes:
      - rakomqtt_data:/data  # Optional: persist state
    healthcheck:
      test: ["CMD", "pgrep", "python"]
      interval: 30s
      retries: 3
      
volumes:
  rakomqtt_data:
```

### Direct Docker Run
```bash
docker run -d \\
  --name rakomqtt \\
  --network host \\
  --restart unless-stopped \\
  -e CONF_debug=false \\
  -e CONF_defaultFadeRate=medium \\
  -e CONF_mqtt='@json {"broker":"192.168.1.100","port":1883,"username":"user","password":"pass"}' \\
  -e CONF_rakoData='@json {"bridge_host":"","discover_timeout":30}' \\
  -e TZ=Europe/London \\
  -v rakomqtt_data:/data \\
  ghcr.io/errrrata/rakomqtt:latest
```

### Environment Variable Configuration

#### Simple Variables
```bash
CONF_debug=true                    # Enable debug logging
CONF_defaultFadeRate=slow          # Default fade speed
TZ=America/New_York               # Timezone
```

#### JSON Configuration (volvo2mqtt style)
```bash
# MQTT Configuration
CONF_mqtt='@json {
  "broker": "192.168.1.100",
  "port": 1883,
  "username": "mqtt_user",
  "password": "mqtt_pass"
}'

# Rako Bridge Configuration  
CONF_rakoData='@json {
  "bridge_host": "192.168.1.200",
  "discover_timeout": 30,
  "status_update_interval": 60,
  "reconnect_interval": 300
}'
```

## Migration Between Modes

### From Add-on to Standalone Docker

1. **Export Configuration**: Note current add-on settings
2. **Convert to Environment Variables**:
   ```yaml
   # Add-on config
   rako_bridge_host: "192.168.1.100"
   mqtt:
     broker: "192.168.1.200"
     username: "user"
     password: "pass"
   
   # Becomes environment variables
   CONF_mqtt='@json {"broker":"192.168.1.200","username":"user","password":"pass"}'
   CONF_rakoData='@json {"bridge_host":"192.168.1.100"}'
   ```
3. **Deploy Standalone**: Use docker-compose with converted config
4. **Stop Add-on**: Disable add-on after verifying standalone works

### From Standalone Docker to Add-on

1. **Install Add-on**: Add repository and install
2. **Convert Configuration**: Convert environment variables to UI settings  
3. **Use Same MQTT Broker**: Configure add-on to use existing MQTT broker
4. **Start Add-on**: Verify device discovery works
5. **Stop Container**: Remove standalone container after verification

## Troubleshooting

### Configuration Issues
- **Environment Variables**: Validate JSON syntax in `@json` variables
- **MQTT Discovery**: Check Supervisor API access in add-on mode
- **Bridge Discovery**: Verify UDP port 9761 accessibility
- **Network Mode**: Ensure host networking for UDP broadcast

### Deployment Mode Detection
The bridge automatically detects mode by checking for `/data/options.json`:
- **Present**: Home Assistant add-on mode
- **Absent**: Standalone Docker mode  

### Logging and Debugging
Both modes support the same debug configuration:
```bash
# Add-on mode
debug: true

# Standalone mode  
CONF_debug=true
```

Debug logs show:
- Configuration source detection
- MQTT discovery process  
- Bridge communication details
- Device discovery progress

This dual-mode approach provides the flexibility of volvo2mqtt while maintaining the deep Home Assistant integration that makes the add-on experience seamless.