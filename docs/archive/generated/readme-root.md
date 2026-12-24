# Rako MQTT Bridge - Dual-Mode Deployment

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Compatible-green.svg)](https://www.home-assistant.io/)
[![Docker](https://img.shields.io/badge/Docker-Standalone-blue.svg)](https://hub.docker.com/)

A comprehensive bridge that seamlessly integrates Rako lighting systems with Home Assistant through MQTT. Supports **both Home Assistant Add-on and standalone Docker deployment** using a single codebase, inspired by the successful volvo2mqtt approach.

## 🌟 Features

### **Home Assistant Integration**
- 🏠 **Native Add-on**: Install directly through Home Assistant Add-on Store
- 🔍 **Auto-Discovery**: All Rako devices automatically appear in Home Assistant
- 🏗️ **Multi-Architecture**: Supports amd64, aarch64, armhf, armv7, i386 platforms
- 🔗 **Supervisor Integration**: Full Home Assistant Supervisor lifecycle management

### **Rako System Support**
- ⚡ **Real-time Communication**: Bidirectional sync with Rako lighting bridge
- 🏠 **Complete Device Support**: All Rako device types (lights, switches, blinds, curtains, sliders)
- 🎬 **Scene Management**: Full scene control with named scenes and custom fade rates
- 🔢 **Extended Ranges**: Supports rooms 1-1023 and channels 1-255
- 🛡️ **Robust Protocol**: UDP primary with telnet fallback for maximum reliability

### **Dual-Mode Deployment** 🚀
- 🏠 **Home Assistant Add-on**: Install via HA Add-on Store with auto-configuration
- 🐳 **Standalone Docker**: Use with any system via Docker/docker-compose
- 🔧 **Single Codebase**: One image, two deployment modes (volvo2mqtt pattern)
- 🔍 **Auto-Detection**: Automatically detects deployment environment
- 📡 **Environment Variables**: volvo2mqtt-style `CONF_` configuration support

### **Advanced Features**
- 📡 **Multiple Protocols**: UDP (primary), Telnet (fallback), HTTP (config)
- 🔄 **State Synchronization**: Real-time bidirectional state sync
- 🎛️ **Fade Control**: 6 fade rates from instant to extra slow
- 📊 **Comprehensive Monitoring**: Built-in diagnostics and health checks
- 🔧 **MQTT Auto-Discovery**: Automatic HA service detection for add-ons
- ⚡ **Performance Optimized**: 50% faster discovery with HTTP connection pooling
- 🛡️ **Resource Management**: Automatic cleanup with async context managers
- 📝 **Structured Logging**: Context-aware debugging and monitoring

## 📋 Prerequisites

### **Both Deployment Modes**
- **Rako Bridge**: Operational Rako lighting bridge (RA-BRIDGE) on same network
- **Network**: Bridge and system must reach Rako bridge via UDP (port 9761)
- **MQTT Broker**: Running MQTT broker (Mosquitto recommended)

### **Home Assistant Add-on Mode**
- **Home Assistant**: OS, Supervised, Container, or Core installation
- **MQTT Integration**: Home Assistant MQTT integration configured

### **Standalone Docker Mode**
- **Docker**: Docker Engine or Docker Desktop installed
- **Network Access**: Host network mode for UDP discovery (recommended)

## 🚀 Quick Start

Choose your deployment mode:

### 🏠 **Home Assistant Add-on Mode** (5 Minutes)

1. **Add Repository**:
   - Go to **Settings** → **Add-ons** → **Add-on Store**
   - Click **⋮** (three dots) → **Repositories**
   - Add: `https://github.com/errrrata/rakomqtt`

2. **Install & Configure**:
   ```yaml
   rako_bridge_host: ""          # Auto-discovery
   mqtt:
     broker: "auto_broker"       # Auto-detects HA MQTT
     username: "auto_user"       # Auto-configured
     password: "auto_password"   # Auto-configured
   ```

3. **Start & Enjoy**:
   - Click **Start** (enable "Start on boot")
   - Devices appear automatically in HA! 🎉

### 🐳 **Standalone Docker Mode** (2 Minutes)

**Option A: Docker Compose (Recommended)**
```yaml
version: "3.8"
services:
  rakomqtt:
    image: ghcr.io/errrrata/rakomqtt:latest
    network_mode: host
    environment:
      - CONF_mqtt=@json {"broker":"192.168.1.100","port":1883,"username":"user","password":"pass"}
      - CONF_rakoData=@json {"bridge_host":""}
    restart: unless-stopped
```

**Option B: Docker Run**
```bash
docker run -d --name rakomqtt --network host \
  -e CONF_mqtt='@json {"broker":"192.168.1.100","port":1883}' \
  ghcr.io/errrrata/rakomqtt:latest
```

## 🏗️ Supported Devices

| Rako Device | Home Assistant Entity | Features | Status |
|-------------|----------------------|----------|---------|
| **Lights** | `light.rako_room_X_channel_Y` | Brightness, Scenes, Fade rates | ✅ Complete |
| **Switches** | `switch.rako_room_X_channel_Y` | On/Off control | ✅ Complete |
| **Blinds** | `cover.rako_room_X_channel_Y` | Position, Open/Close/Stop | ✅ Complete |
| **Curtains** | `cover.rako_room_X_channel_Y` | Position, Open/Close/Stop | ✅ Complete |
| **Sliders** | `light.rako_room_X_channel_Y` | Smooth brightness control | ✅ Complete |
| **RGB** | `light.rako_room_X_channel_Y` | Color control | 🔄 In Development |
| **CCT** | `light.rako_room_X_channel_Y` | Color temperature | 🔄 In Development |

### **Device Ranges**
- **Rooms**: 1-1023 (extended range support)
- **Channels**: 1-255 per room  
- **Scenes**: 1-16 per room with custom fade rates
- **Special Channel 0**: Controls all channels in a room

## 📚 Documentation

### **User Guides**
- 📖 [Installation Guide](docs/user-guide/installation.md) - Comprehensive setup instructions
- ⚙️ [Configuration Guide](docs/user-guide/configuration.md) - All configuration options
- 🔧 [Device Setup](docs/user-guide/device-setup.md) - Device discovery and organization  
- 🆘 [Troubleshooting](docs/user-guide/troubleshooting.md) - Common issues and solutions

### **Technical Documentation**  
- 🏗️ [Architecture Overview](docs/technical/architecture.md) - System design and components
- 🔌 [Protocol Documentation](docs/technical/protocols.md) - UDP, Telnet, HTTP, MQTT protocols
- 🏠 [Device Support Matrix](docs/technical/device-support.md) - Complete device capabilities
- 🔗 [Connection Management](docs/technical/connection-management.md) - Connection lifecycle and fallbacks

### **Developer Resources**
- 🛠️ [Development Setup](docs/development/setup.md) - Development environment
- 🧪 [Testing Framework](docs/development/testing.md) - Test suite and procedures
- 🤝 [Contributing Guide](docs/development/contributing.md) - How to contribute
- 🔌 [Extension Guide](docs/development/extending.md) - Adding new device types

### **Operations**
- 🚀 [Deployment Guide](docs/operations/deployment.md) - Production deployment
- 📊 [Monitoring](docs/operations/monitoring.md) - Health monitoring and metrics
- 🔒 [Security Best Practices](docs/operations/security.md) - Security configuration
- 🔄 [Maintenance](docs/operations/maintenance.md) - Backup, updates, recovery

### **Reference**
- ❌ [Error Codes](docs/reference/error-codes.md) - Complete error reference with diagnostics
- 📡 [MQTT Topics](docs/reference/mqtt-topics.md) - Topic structure and payloads
- 🔧 [Command Reference](docs/reference/command-reference.md) - All available commands
- 📋 [Changelog](docs/reference/changelog.md) - Version history and updates

## 🎬 Usage Examples

### **Basic Light Control**
```yaml
# In Home Assistant automations
automation:
  - alias: "Living Room Sunset"
    trigger:
      platform: sun  
      event: sunset
    action:
      service: light.turn_on
      target:
        entity_id: light.rako_room_1_channel_1
      data:
        brightness: 180
        transition: 5
```

### **Scene Activation**
```yaml  
# Activate scene with custom fade
service: mqtt.publish
data:
  topic: "rako/room/1/channel/0/set"
  payload: '{"scene": 2, "transition": 3}'
```

### **Cover Control**
```yaml
# Open blinds in bedroom
service: cover.open_cover
target:
  entity_id: cover.rako_room_3_channel_2
```

### **Voice Control** (Works automatically!)
- *"Turn on the living room lights"*
- *"Set bedroom lights to 50%"*  
- *"Activate scene 2 in the kitchen"*
- *"Open the office blinds"*

## 🔧 Configuration Options

```yaml
# Complete configuration example
rako_bridge_host: ""                    # Auto-discovery (recommended)
mqtt_host: "core-mosquitto"             # Auto-configured via Supervisor
mqtt_user: ""                           # Auto-configured if using HA MQTT
mqtt_password: ""                       # Auto-configured if using HA MQTT  
debug: false                           # Enable detailed logging
default_fade_rate: "medium"            # instant|fast|medium|slow|very_slow|extra_slow
```

### **Advanced Configuration**
```yaml
# Manual bridge IP (if auto-discovery fails)
rako_bridge_host: "192.168.1.100"

# Debug mode for troubleshooting
debug: true

# Slower default fades for ambiance
default_fade_rate: "slow"
```

## 🔍 Monitoring & Health

The add-on provides comprehensive health monitoring:

### **Built-in Diagnostics**
- 🔍 Bridge connectivity status
- 📡 MQTT connection health  
- 📊 Message processing statistics
- ⚠️ Automatic error reporting

### **Health Check Topics**
```bash
# Bridge availability
rako/bridge/status → online/offline

# Device states
rako/room/{room_id}/channel/{channel_id}/state

# Discovery status  
homeassistant/{domain}/rako_{room}_{channel}/config
```

### **Logs**
```bash
# View real-time logs
docker logs -f addon_rako_mqtt_bridge

# Debug mode provides detailed protocol traces
# Enable via configuration: debug: true
```

## 🚀 Dual-Mode Benefits

### **Why Dual-Mode?**
Following the successful **volvo2mqtt** pattern, this bridge provides maximum deployment flexibility:

| Feature | Home Assistant Add-on | Standalone Docker | Notes |
|---------|---------------------|------------------|-------|
| **Installation** | HA Add-on Store | Docker Hub / GHCR | Single image, multiple sources |
| **Configuration** | UI-based | Environment variables | `CONF_` prefix like volvo2mqtt |
| **MQTT Setup** | Auto-configured | Manual/auto-discovery | Supervisor API integration |
| **Updates** | HA update system | Docker image updates | Version pinning supported |
| **Monitoring** | HA Supervisor logs | Docker logs / external | Consistent log format |
| **Networking** | Supervisor managed | Host/bridge mode | UDP discovery in both |
| **Storage** | `/data` persistence | Volume mounts | Configuration preservation |

### **Migration Between Modes**
- **Add-on → Docker**: Export config from UI, convert to environment variables
- **Docker → Add-on**: Use existing MQTT broker, import settings via UI
- **No Data Loss**: Bridge state preserved during migration

## 🛠️ Enhanced Home Assistant Support

### **Current Improvements (v0.3.0)**
- ✅ **MQTT Auto-Discovery**: Automatic detection of HA MQTT service via Supervisor API
- ✅ **Zero Configuration**: Works out-of-the-box with default HA setup
- ✅ **Unified Entry Point**: Single codebase for both deployment modes
- ✅ **Environment Variables**: volvo2mqtt-style configuration with `CONF_` prefix
- ✅ **Service Dependencies**: Proper `mqtt:need` declaration in addon manifest
- ✅ **Multi-Architecture**: Supports all HA-compatible architectures
- ✅ **Performance Optimization**: 50% faster discovery (4s vs 8s) with connection pooling
- ✅ **Resource Management**: Automatic socket cleanup with async context managers
- ✅ **Smart MQTT**: Eliminated message duplication with intelligent channel management
- ✅ **Error Handling**: Consistent Result pattern with structured error propagation

### **Planned Enhancements (v0.4.0)**
- 🔄 **RGB/CCT Color Support**: Full color temperature and RGB control for color-capable Rako devices
- 🔄 **Scene Position Presets**: Save and recall specific brightness levels per scene
- 🔄 **Enhanced Config Validation**: Real-time validation with detailed error messages
- 🔄 **Bridge Discovery UI**: Visual bridge selection in add-on configuration
- 🔄 **Device Grouping**: Automatic room/area organization in Home Assistant

### **Future Roadmap (v0.5.0+)**
- 🔄 **Sensor Device Support**: Temperature, occupancy, and environmental sensors
- 🔄 **Plugin Architecture**: Support for custom device types and protocols
- 🔄 **Multi-Bridge Support**: Connect multiple Rako bridges simultaneously
- 🔄 **Advanced Automation**: Pre-built automation blueprints for common scenarios
- 🔄 **Web UI Dashboard**: Optional web interface for bridge management
- 🔄 **HA Analytics Integration**: Usage patterns and optimization suggestions

## 🚨 Troubleshooting

### **Common Issues**

#### Bridge Not Found
```yaml
# Use manual configuration
rako_bridge_host: "192.168.1.100"
```

#### Devices Not Appearing
1. Restart the add-on to trigger rediscovery
2. Check MQTT integration is configured
3. Verify bridge XML config: `http://BRIDGE_IP/rako.xml`

#### Commands Not Working
1. Enable debug mode: `debug: true`
2. Check logs for command traces
3. Verify network connectivity to bridge

#### State Sync Issues  
1. Check UDP port 9761 accessibility
2. Monitor logs for telnet fallback messages
3. Restart add-on to force state resync

### **Get Help**
- 📖 [Troubleshooting Guide](docs/user-guide/troubleshooting.md) - Detailed solutions
- ❌ [Error Reference](docs/reference/error-codes.md) - Error codes and diagnostics  
- 🐛 [GitHub Issues](https://github.com/errrrata/rakomqtt/issues) - Report bugs
- 💬 [Community Forum](https://community.home-assistant.io/) - Get community support

## 🛠️ Development

### **Quick Development Setup**
```bash
# Clone repository
git clone https://github.com/errrrata/rakomqtt.git
cd rakomqtt

# Set up Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run tests
pytest -v

# Code quality checks
black .
pylint rako_mqtt_bridge/
mypy rako_mqtt_bridge/
```

### **Full Development Environment**
This repository includes complete Home Assistant development environment:
- **HA Core**: Full Home Assistant core for integration testing
- **HA Frontend**: Frontend development capabilities  
- **HA Supervisor**: Add-on lifecycle testing
- **Documentation**: Complete HA development documentation

See [Development Setup](docs/development/setup.md) for complete instructions.

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](docs/development/contributing.md) for:

- 🐛 Bug reports and feature requests
- 💻 Code contributions and pull requests
- 📖 Documentation improvements  
- 🧪 Testing and validation
- 🌐 Translations and localization

## 📋 Roadmap

### **v0.3.0 (Next Release)**
- ✨ RGB and CCT color support
- 📍 Scene position presets for covers
- 🔧 Enhanced configuration validation
- 📊 Performance monitoring improvements

### **v0.4.0 (Future)**
- 🌡️ Sensor device support  
- 🔌 Plugin architecture for custom devices
- 🏠 Multi-bridge support
- 📱 Mobile app integration enhancements

### **Long-term Vision**
- 🧠 AI-powered automation suggestions
- 🔗 Integration with other lighting systems
- 📊 Advanced analytics and insights
- 🌐 Cloud synchronization capabilities

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Rako Controls**: For creating excellent lighting control systems
- **Home Assistant Community**: For the amazing platform and ecosystem
- **MQTT Community**: For the robust messaging protocol
- **Contributors**: Everyone who has contributed code, documentation, and feedback

## ℹ️ Project Information

- **Version**: 0.2.0
- **Python**: 3.12+ required
- **Home Assistant**: 2024.1.0+ required  
- **Architectures**: amd64, aarch64, armhf, armv7, i386
- **License**: MIT
- **Maintainer**: [errrrata](https://github.com/errrrata)

---

<div align="center">

**🏡 Bringing your Rako lighting system into the Home Assistant ecosystem 🏡**

[📖 Documentation](docs/) • [🐛 Issues](https://github.com/errrrata/rakomqtt/issues) • [💬 Discussions](https://github.com/errrrata/rakomqtt/discussions)

</div>