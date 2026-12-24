# Rako MQTT Bridge - Installation Guide

## Overview

This comprehensive guide covers **dual-mode installation** of the Rako MQTT Bridge across all supported deployment scenarios. Choose your preferred deployment mode:

- **🏠 Home Assistant Add-on Mode**: Install via HA Add-on Store with automatic configuration
- **🐳 Standalone Docker Mode**: Deploy independently using Docker/docker-compose

Both modes use the **same codebase and container image**, following the proven volvo2mqtt pattern.

## Prerequisites

### Common Requirements (Both Modes)

#### Rako System
- **Rako Bridge (RA-BRIDGE)**: Firmware version 2.0+ recommended
- **Network Connectivity**: Same network segment as deployment system
- **Port Access**: UDP port 9761 accessible for discovery and communication
- **Devices**: Rako lighting/control devices configured in bridge

#### MQTT Broker
- **Add-on Mode**: Mosquitto Broker Add-on (auto-configured) or external broker
- **Standalone Mode**: External MQTT broker (Eclipse Mosquitto, HiveMQ, etc.)
- **Requirements**: MQTT v3.1.1 or v5.0 support, authentication optional

### Home Assistant Add-on Mode Prerequisites

#### Home Assistant Installation
- **Home Assistant OS**: Version 2024.1.0 or later (recommended)
- **Home Assistant Supervised**: Docker 20.10+ on supported Linux distributions
- **Home Assistant Container**: Docker 20.10+ or Podman 3.0+
- **Home Assistant Core**: Python 3.12+ with manual dependency management

### Standalone Docker Mode Prerequisites

#### Docker Environment
- **Docker Engine**: Version 20.10+ or Docker Desktop
- **Docker Compose**: Version 2.0+ (for compose deployments)
- **Container Runtime**: Docker or Podman with network host support
- **Operating System**: Linux, Windows (Docker Desktop), macOS (Docker Desktop)

#### Rako System
- **Rako Bridge (RA-BRIDGE)**: Firmware version 2.0+ recommended
- **Network Connectivity**: Same network segment as Home Assistant
- **Port Access**: UDP port 9761 accessible for discovery and communication
- **Devices**: Rako lighting/control devices configured in bridge

#### Network Requirements
- **IPv4 Network**: Home Assistant and Rako Bridge on same subnet
- **UDP Broadcast**: Network must allow UDP broadcast packets
- **Firewall**: Port 9761 (UDP/TCP) accessible between HA and Rako Bridge
- **Bandwidth**: Minimum 1 Mbps available (typical usage <100 Kbps)

## Installation Methods

### Method 1: Home Assistant Add-on Store (Recommended)

#### Step 1: Add Repository
1. Navigate to **Settings** → **Add-ons** → **Add-on Store**
2. Click the **⋮** menu (three dots) → **Repositories**
3. Add repository URL:
   ```
   https://github.com/errrrata/rakomqtt
   ```
4. Click **Add** and wait for repository to load

#### Step 2: Install Add-on
1. Find **"Rako MQTT Bridge"** in the Add-on Store
2. Click on the add-on tile
3. Click **Install** (installation takes 5-10 minutes)
4. Wait for installation to complete successfully

#### Step 3: MQTT Integration Setup
If not already configured:

1. Navigate to **Settings** → **Devices & Services** → **Integrations**
2. Click **+ Add Integration** → Search for **MQTT**
3. For Mosquitto Add-on:
   - **Broker**: `core-mosquitto` (auto-detected)
   - **Port**: `1883`
   - **Username/Password**: As configured in Mosquitto
4. Test connection and click **Submit**

#### Step 4: Initial Configuration
1. In the Rako MQTT Bridge add-on page, click **Configuration**
2. Basic configuration:
   ```yaml
   rako_bridge_host: ""          # Leave empty for auto-discovery
   mqtt_host: "core-mosquitto"   # Auto-configured
   mqtt_user: ""                 # Auto-configured
   mqtt_password: ""             # Auto-configured
   debug: false                  # Enable for troubleshooting
   default_fade_rate: "medium"   # Default transition speed
   ```
3. Click **Save**

#### Step 5: Start Add-on
1. Navigate to **Info** tab
2. Enable **Start on boot** (recommended)
3. Click **Start**
4. Monitor **Logs** tab for successful startup

### Method 2: Manual Add-on Installation

#### For Advanced Users or Custom Repositories

1. **Download Add-on Files**:
   ```bash
   cd /usr/share/hassio/addons/local
   git clone https://github.com/errrrata/rakomqtt.git
   ```

2. **Restart Home Assistant Supervisor**:
   ```bash
   systemctl restart hassos-supervisor
   ```

3. **Follow Method 1 steps 2-5** for configuration and startup

### Method 3: Docker Container (Home Assistant Container)

#### Prerequisites
- Docker 20.10+ or Podman 3.0+
- Home Assistant Container already running
- External MQTT broker configured

#### Step 1: Create Configuration Directory
```bash
mkdir -p /opt/rako-mqtt-bridge/config
mkdir -p /opt/rako-mqtt-bridge/logs
```

#### Step 2: Create Configuration File
```yaml
# /opt/rako-mqtt-bridge/config/config.yaml
rako_bridge_host: "192.168.1.100"  # Your Rako Bridge IP
mqtt_host: "192.168.1.50"          # Your MQTT broker IP
mqtt_user: "homeassistant"
mqtt_password: "your_secure_password"
debug: false
default_fade_rate: "medium"
```

#### Step 3: Run Docker Container
```bash
docker run -d \
  --name rako-mqtt-bridge \
  --restart unless-stopped \
  --network host \
  -v /opt/rako-mqtt-bridge/config:/config \
  -v /opt/rako-mqtt-bridge/logs:/app/logs \
  -e CONFIG_FILE=/config/config.yaml \
  ghcr.io/errrrata/rakomqtt:latest
```

#### Step 4: Verify Container Status
```bash
docker logs rako-mqtt-bridge
docker ps | grep rako-mqtt-bridge
```

### Method 4: Python Virtual Environment (Development)

#### For Developers and Advanced Users

#### Step 1: System Dependencies
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.12 python3.12-venv python3.12-dev git

# RHEL/CentOS/Fedora
sudo dnf install python3.12 python3.12-venv python3.12-devel git

# macOS
brew install python@3.12 git
```

#### Step 2: Clone Repository
```bash
git clone https://github.com/errrrata/rakomqtt.git
cd rako-mqtt-bridge
```

#### Step 3: Create Virtual Environment
```bash
python3.12 -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows
```

#### Step 4: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

#### Step 5: Configure Environment
```bash
cp .env.example .env
# Edit .env with your configuration:
export RAKO_BRIDGE_HOST=192.168.1.100
export MQTT_HOST=192.168.1.50
export MQTT_USER=homeassistant
export MQTT_PASSWORD=your_secure_password
export DEBUG=false
export DEFAULT_FADE_RATE=medium
```

#### Step 6: Run Bridge
```bash
source .env
python -m rako_mqtt_bridge
```

## Post-Installation Setup

### Rako Bridge Configuration

#### Network Configuration
1. **Access Rako Bridge Web Interface**:
   - Open browser to `http://BRIDGE_IP` (e.g., `http://192.168.1.100`)
   - Default credentials: admin/admin (change immediately)

2. **Configure Network Settings**:
   - Set static IP address (recommended)
   - Enable UDP broadcast
   - Configure DNS servers
   - Set timezone for logging

3. **Device Configuration**:
   - Configure rooms (1-1023 supported)
   - Set up channels (1-255 per room)
   - Define scenes (1-16 per room)
   - Set device types (lights, switches, blinds, etc.)

4. **Advanced Settings**:
   - Enable telnet interface (port 9761)
   - Configure command timeout (default: 5s)
   - Set status update interval (default: 30s)
   - Enable diagnostic logging if needed

### Home Assistant Integration Verification

#### Automatic Device Discovery
1. Navigate to **Settings** → **Devices & Services** → **MQTT**
2. Devices should appear automatically within 30 seconds
3. Expected device naming: `light.rako_room_X_channel_Y`

#### Manual Device Check
If devices don't appear automatically:

1. **Check MQTT Topics**:
   - Navigate to **Developer Tools** → **MQTT**
   - Subscribe to: `homeassistant/+/+/config`
   - Should see Rako device configurations

2. **Check Bridge Status**:
   - Subscribe to: `rako/bridge/status`
   - Should show: `online`

3. **Check Device States**:
   - Subscribe to: `rako/room/+/channel/+/state`
   - Should see device states updating

#### Device Organization
1. **Group by Area**:
   - Navigate to **Settings** → **Areas & Zones** → **Areas**
   - Create areas matching your rooms
   - Assign Rako devices to appropriate areas

2. **Customize Entity Names**:
   - Go to **Settings** → **Devices & Services** → **Entities**
   - Filter by "rako"
   - Click entity → **Settings** → Change friendly name

## Validation and Testing

### Basic Functionality Test

#### Test 1: Bridge Discovery
```bash
# From command line or SSH
nmap -sU -p 9761 192.168.1.0/24
# Should show Rako Bridge responding
```

#### Test 2: MQTT Communication
1. **Send Test Command**:
   - Developer Tools → MQTT
   - Topic: `rako/room/1/channel/1/set`
   - Payload: `{"state": "ON", "brightness": 255}`

2. **Verify Response**:
   - Check device responds physically
   - Monitor topic: `rako/room/1/channel/1/state`
   - Should receive state confirmation

#### Test 3: Scene Activation
1. **Activate Scene**:
   - Topic: `rako/room/1/channel/0/set`
   - Payload: `{"scene": 1, "transition": 2}`

2. **Verify Scene Response**:
   - Multiple devices should respond
   - Check scene activation in Rako Bridge logs

#### Test 4: Home Assistant Integration
1. **Use HA Interface**:
   - Dashboard → Find Rako lights
   - Turn on/off, adjust brightness
   - Verify physical device responds

2. **Create Automation**:
   ```yaml
   automation:
     - alias: "Test Rako Light"
       trigger:
         platform: time
         at: "18:00:00"
       action:
         service: light.turn_on
         target:
           entity_id: light.rako_room_1_channel_1
         data:
           brightness: 180
   ```

### Performance Validation

#### Response Time Test
Expected response times:
- **UDP Commands**: <100ms typical
- **Telnet Fallback**: <500ms typical  
- **Status Updates**: <50ms typical

#### Stress Test
```bash
# Test multiple rapid commands
for i in {1..10}; do
  mosquitto_pub -h localhost -t "rako/room/1/channel/1/set" \
    -m '{"state": "ON", "brightness": '$((RANDOM % 255))'}' 
  sleep 0.1
done
```

## Troubleshooting Common Issues

### Installation Issues

#### Issue: Add-on Not Found in Store
**Solution**:
1. Verify repository URL is correct
2. Check Home Assistant version (≥2024.1.0)
3. Restart Home Assistant Core
4. Clear browser cache

#### Issue: Installation Fails
**Symptoms**: "Failed to install" error
**Solutions**:
1. Check available disk space (≥1GB free)
2. Verify internet connectivity
3. Check Home Assistant logs:
   ```bash
   docker logs homeassistant
   ```
4. Try manual installation method

#### Issue: Bridge Not Starting
**Symptoms**: Add-on shows "stopped" status
**Solutions**:
1. Check configuration syntax in YAML
2. Verify MQTT broker is running and accessible
3. Check add-on logs for specific errors
4. Ensure no port conflicts (9761)

### Network Issues

#### Issue: Rako Bridge Not Discovered
**Symptoms**: "Bridge not found" in logs
**Solutions**:
1. Verify bridge and HA on same network
2. Check UDP broadcast enabled on network
3. Test manual bridge IP configuration:
   ```yaml
   rako_bridge_host: "192.168.1.100"  # Replace with actual IP
   ```
4. Check firewall rules:
   ```bash
   # Test UDP connectivity
   nc -u 192.168.1.100 9761
   ```

#### Issue: MQTT Connection Failed
**Symptoms**: "Failed to connect to MQTT broker"
**Solutions**:
1. Verify MQTT broker running:
   ```bash
   docker ps | grep mosquitto
   ```
2. Test MQTT connectivity:
   ```bash
   mosquitto_pub -h core-mosquitto -t test -m "hello"
   ```
3. Check MQTT credentials in configuration
4. Verify MQTT integration in Home Assistant

### Device Issues

#### Issue: Devices Not Appearing
**Solutions**:
1. Restart Rako MQTT Bridge add-on
2. Check Rako Bridge XML configuration accessible:
   ```bash
   curl http://BRIDGE_IP/rako.xml
   ```
3. Verify device configuration in bridge
4. Clear Home Assistant entity registry if needed

#### Issue: Commands Not Working
**Solutions**:
1. Enable debug mode in configuration
2. Check command format in logs
3. Test direct MQTT commands
4. Verify bridge responds to telnet:
   ```bash
   telnet BRIDGE_IP 9761
   # Send: ROOM01,CHANNEL01,SCENE01
   ```

## Advanced Configuration

### Enterprise Network Integration

#### VLAN Configuration
For environments with network segmentation:

```yaml
# Additional network configuration
network_config:
  vlan_id: 100
  bridge_vlan: 200
  trunk_ports: [1, 2, 3]
  routing_protocol: "static"
```

#### Multiple Network Interfaces
```yaml
# Multi-homed configuration
network_interfaces:
  management: "192.168.1.0/24"
  iot_devices: "10.0.100.0/24"
  bridge_network: "10.0.100.0/24"
```

#### Firewall Rules
```bash
# UFW Rules for Ubuntu
sudo ufw allow from 10.0.100.0/24 to any port 9761
sudo ufw allow from 10.0.100.0/24 to any port 1883

# iptables rules
iptables -A INPUT -s 10.0.100.0/24 -p udp --dport 9761 -j ACCEPT
iptables -A INPUT -s 10.0.100.0/24 -p tcp --dport 1883 -j ACCEPT
```

### Security Hardening

#### MQTT Security
```yaml
# Secure MQTT configuration
mqtt_config:
  use_tls: true
  ca_cert: "/ssl/ca.crt"
  cert_file: "/ssl/client.crt"
  key_file: "/ssl/client.key"
  tls_version: "1.2"
  cipher_suite: "ECDHE-RSA-AES256-GCM-SHA384"
```

#### Network Security
```yaml
# Network security settings
security:
  allowed_subnets:
    - "192.168.1.0/24"
    - "10.0.100.0/24"
  blocked_subnets:
    - "0.0.0.0/0"  # Block internet by default
  rate_limiting:
    commands_per_minute: 60
    burst_limit: 10
```

## Next Steps

After successful installation:

1. **Read Configuration Guide**: [Configuration Documentation](configuration.md)
2. **Set Up Devices**: [Device Setup Guide](device-setup.md)  
3. **Create Automations**: [Integration Examples](../reference/integration-examples.md)
4. **Monitor System**: [Monitoring Guide](../operations/monitoring.md)
5. **Security Review**: [Security Best Practices](../operations/security.md)

## Support and Resources

- **Documentation**: [Complete Documentation Index](../README.md)
- **Troubleshooting**: [Troubleshooting Guide](troubleshooting.md)
- **Community Forum**: [Home Assistant Community](https://community.home-assistant.io/)
- **Issue Reporting**: [GitHub Issues](https://github.com/errrrata/rakomqtt/issues)
- **Feature Requests**: [GitHub Discussions](https://github.com/yourusername/rako-mqtt-bridge/discussions)