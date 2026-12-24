# Dual-Mode Deployment Guide

This Rako MQTT Bridge now supports dual-mode deployment, following the volvo2mqtt pattern:

## 🏠 Home Assistant Add-on Mode

### Installation
1. Add repository: `https://github.com/errrrata/rakomqtt`
2. Install "Rako MQTT Bridge" add-on
3. Configure through the add-on UI

### Configuration
```yaml
# Add-on Configuration UI
rako_bridge_host: ""          # Auto-discovery (leave empty)
debug: false
default_fade_rate: "medium"
mqtt:
  broker: "auto_broker"       # Auto-detects HA MQTT service
  port: "auto_port"           # Auto-detects port
  username: "auto_user"       # Auto-detects username
  password: "auto_password"   # Auto-detects password
rako_data:
  discover_timeout: 30
  status_update_interval: 60
  reconnect_interval: 300
```

## 🐳 Standalone Docker Mode

### Using Docker Compose (Recommended)
```yaml
version: "3.8"
services:
  rakomqtt_bridge:
    image: ghcr.io/errrrata/rakomqtt:latest
    container_name: rakomqtt
    restart: unless-stopped
    environment:
      # volvo2mqtt-style configuration with CONF_ prefix
      - CONF_debug=false
      - CONF_defaultFadeRate=medium
      - CONF_mqtt=@json {"broker":"192.168.1.100","port":1883,"username":"mqtt_user","password":"mqtt_pass"}
      - CONF_rakoData=@json {"bridge_host":"192.168.1.200","discover_timeout":30,"status_update_interval":60}
      - TZ=Europe/London
    network_mode: "host"  # Required for UDP discovery
```

### Using Docker Run
```bash
docker run -d --pull=always \\
  --name rakomqtt \\
  --network host \\
  -e CONF_debug=false \\
  -e CONF_defaultFadeRate=medium \\
  -e CONF_mqtt='@json {"broker":"192.168.1.100","port":1883,"username":"mqtt_user","password":"mqtt_pass"}' \\
  -e CONF_rakoData='@json {"bridge_host":"192.168.1.200","discover_timeout":30,"status_update_interval":60}' \\
  -e TZ=Europe/London \\
  ghcr.io/errrrata/rakomqtt:latest
```

## Configuration Parameters

### MQTT Configuration (`CONF_mqtt`)
```json
{
  "broker": "192.168.1.100",    // MQTT broker IP/hostname
  "port": 1883,                 // MQTT broker port
  "username": "mqtt_user",      // MQTT username (optional)
  "password": "mqtt_pass"       // MQTT password (optional)
}
```

### Rako Data Configuration (`CONF_rakoData`)
```json
{
  "bridge_host": "192.168.1.200",   // Rako bridge IP (empty for auto-discovery)
  "discover_timeout": 30,           // Discovery timeout in seconds
  "status_update_interval": 60,     // Status update frequency in seconds
  "reconnect_interval": 300         // Reconnection interval in seconds
}
```

### Simple Environment Variables
- `CONF_debug`: Enable debug logging (`true`/`false`)
- `CONF_defaultFadeRate`: Default fade rate (`instant`, `fast`, `medium`, `slow`, `very_slow`, `extra_slow`)
- `TZ`: Timezone (e.g., `Europe/London`, `America/New_York`)

## Auto-Configuration Features

### Home Assistant Add-on Mode
- **MQTT Auto-Discovery**: Automatically detects and configures Home Assistant's MQTT service
- **Service Integration**: Uses Home Assistant Supervisor API for service discovery
- **Zero Configuration**: Works out-of-the-box with default HA setup

### Standalone Docker Mode
- **Bridge Auto-Discovery**: Automatically finds Rako bridge on network (UDP broadcast)
- **Flexible Configuration**: Use environment variables or docker-compose
- **Multiple Deployment Options**: Docker run, docker-compose, Kubernetes, etc.

## Migration Guide

### From bashio-based to Environment Variables

**Old (bashio-based)**:
```bash
#!/usr/bin/with-contenv bashio
RAKO_HOST=$(bashio::config 'rako_bridge_host')
MQTT_HOST=$(bashio::config 'mqtt_host')
```

**New (Environment Variables)**:
```python
config = config_manager.load_config()
rako_host = config.rako_data.bridge_host
mqtt_host = config.mqtt.broker
```

### From Separate Scripts to Single Entry Point

**Old**:
- `run.sh` (Home Assistant)
- `start.sh` (Standalone)

**New**:
- `main.py` (Both modes)

## Testing Dual-Mode

Run the test script to verify configuration:
```bash
python3 test_config.py
```

Expected output:
```
Testing standalone Docker mode...
✅ Standalone mode test passed!

Testing Home Assistant addon mode...
✅ Addon mode test passed!

🎉 All configuration tests passed! Dual-mode compatibility verified.
```

## Troubleshooting

### Environment Variable Format Issues
- Ensure JSON in environment variables uses double quotes: `"key": "value"`
- Use `@json` prefix for complex configurations
- Validate JSON syntax before deployment

### Auto-Discovery Issues
- Ensure Home Assistant and Rako bridge are on same network
- Check UDP port 9761 is not blocked by firewall
- Verify `host_network: true` (add-on) or `--network host` (Docker)

### MQTT Connection Issues
- Verify MQTT broker accessibility
- Check credentials and permissions
- Test MQTT connectivity independently

This dual-mode approach provides maximum flexibility while maintaining the simplicity that made volvo2mqtt successful!