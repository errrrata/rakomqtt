# Rako MQTT Bridge - Home Assistant Add-on

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Compatible-green.svg)](https://www.home-assistant.io/)

A comprehensive Home Assistant Add-on that seamlessly integrates Rako lighting systems with Home Assistant through MQTT, providing automatic device discovery and native HA integration.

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

### **Advanced Features**
- 📡 **Multiple Protocols**: UDP (primary), Telnet (fallback), HTTP (config)
- 🔄 **State Synchronization**: Real-time bidirectional state sync
- 🎛️ **Fade Control**: 6 fade rates from instant to extra slow
- 📊 **Comprehensive Monitoring**: Built-in diagnostics and health checks
- 🔧 **Easy Configuration**: Minimal setup with automatic service detection

## 📋 Prerequisites

- **Home Assistant**: OS, Supervised, Container, or Core installation
- **MQTT Integration**: Home Assistant MQTT integration configured ([Mosquitto Add-on](https://github.com/home-assistant/addons/tree/master/mosquitto) recommended)
- **Rako Bridge**: Operational Rako lighting bridge (RA-BRIDGE) on same network
- **Network**: Home Assistant must reach Rako bridge via UDP (port 9761)

## 🚀 Quick Start (5 Minutes)

### 1. Add Repository
1. Go to **Settings** → **Add-ons** → **Add-on Store**
2. Click **⋮** (three dots) → **Repositories**
3. Add: `https://github.com/errrrata/rakomqtt`

### 2. Install Add-on
1. Find **"Rako MQTT Bridge"** in the Add-on Store
2. Click **Install** (coffee time ☕)
3. Wait for installation to complete

### 3. Configure (Minimal)
```yaml
rako_bridge_host: ""          # Leave empty for auto-discovery
debug: false                  # Set to true for troubleshooting
default_fade_rate: "medium"   # Fade speed preference
```

### 4. Start & Enjoy
1. Click **Start** (enable "Start on boot")
2. Check **Logs** tab for successful startup
3. Go to **Settings** → **Devices & Services** → **MQTT**
4. Your Rako devices should appear automatically! 🎉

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