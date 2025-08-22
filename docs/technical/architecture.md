# Rako MQTT Bridge Technical Architecture

## Overview

The Rako MQTT Bridge is built using a **dual-mode Python asyncio architecture** designed for maximum deployment flexibility, following the successful volvo2mqtt pattern:

1. **Dual-Mode Deployment**: Single codebase supporting both Home Assistant add-on and standalone Docker
2. **Unified Configuration System**: Environment variables and HA addon configuration with auto-detection
3. **Async Python Bridge Core**: asyncio-based bridge with concurrent task management  
4. **MQTT Integration Layer**: Auto-discovery and state synchronization for both deployment modes
5. **Rako Protocol Stack**: UDP/Telnet communication with Rako bridge
6. **Development Environment**: Complete HA development stack for testing and enhancement

## System Architecture

### Home Assistant Add-on Mode
```mermaid
graph TB
    subgraph "Home Assistant Environment"
        HA[Home Assistant Core]
        SUP[Supervisor]
        MQTT[MQTT Broker]
    end
    
    subgraph "Rako MQTT Bridge Container"
        MAIN[main.py]
        CONFIG[config.py]
        BRIDGE[RakoMQTTBridge]
        RAKO[RakoBridge]
        DISC[RakoDiscovery]
        MQTT_CLIENT[AsyncioMQTTClient]
    end
    
    subgraph "Rako Hardware"
        RAKO_BRIDGE[Rako Bridge]
        DEVICES[Rako Devices]
    end
    
    SUP --> |options.json| CONFIG
    SUP --> |MQTT service discovery| CONFIG
    CONFIG --> MAIN
    MAIN --> BRIDGE
    HA --> MQTT
    MQTT --> MQTT_CLIENT
    MQTT_CLIENT --> BRIDGE
    BRIDGE --> RAKO
    BRIDGE --> DISC
    RAKO --> |UDP/Telnet| RAKO_BRIDGE
    DISC --> MQTT_CLIENT
    RAKO_BRIDGE --> DEVICES
```

### Standalone Docker Mode
```mermaid
graph TB
    subgraph "Docker Environment"
        ENV[Environment Variables]
        DOCKER[Docker Container]
    end
    
    subgraph "External MQTT"
        EXT_MQTT[External MQTT Broker]
    end
    
    subgraph "Rako MQTT Bridge Container"
        MAIN[main.py]
        CONFIG[config.py]
        BRIDGE[RakoMQTTBridge]
        RAKO[RakoBridge]
        DISC[RakoDiscovery]
        MQTT_CLIENT[AsyncioMQTTClient]
    end
    
    subgraph "Rako Hardware"
        RAKO_BRIDGE[Rako Bridge]
        DEVICES[Rako Devices]
    end
    
    ENV --> |CONF_* vars| CONFIG
    CONFIG --> MAIN
    MAIN --> BRIDGE
    EXT_MQTT --> MQTT_CLIENT
    MQTT_CLIENT --> BRIDGE
    BRIDGE --> RAKO
    BRIDGE --> DISC
    RAKO --> |UDP/Telnet| RAKO_BRIDGE
    DISC --> MQTT_CLIENT
    RAKO_BRIDGE --> DEVICES
```

## Dual-Mode Configuration System

### Configuration Manager (`rako_mqtt_bridge/config.py`)

The configuration system automatically detects deployment mode and loads appropriate configuration:

```python
class ConfigManager:
    def __init__(self):
        self.is_addon = self._detect_addon_mode()  # Check for /data/options.json
        
    def _detect_addon_mode(self) -> bool:
        """Detect if running in Home Assistant addon mode."""
        return os.path.exists('/data/options.json')
        
    def load_config(self) -> BridgeConfig:
        if self.is_addon:
            # Load from Home Assistant addon options
            return self._load_addon_config()
        else:
            # Load from environment variables (volvo2mqtt style)
            return self._load_env_config()
```

### Configuration Sources

#### Home Assistant Add-on Mode
- **Source**: `/data/options.json` (provided by Supervisor)
- **MQTT Discovery**: Supervisor API (`http://supervisor/services`)  
- **Format**: Structured YAML configuration via add-on UI

#### Standalone Docker Mode  
- **Source**: Environment variables with `CONF_` prefix
- **MQTT Config**: Manual specification or auto-discovery
- **Format**: volvo2mqtt-style with `@json` syntax for complex objects

### Environment Variable Examples

```bash
# Simple configuration
CONF_debug=true
CONF_defaultFadeRate=medium

# Complex JSON configuration  
CONF_mqtt='@json {"broker":"192.168.1.100","port":1883,"username":"user","password":"pass"}'
CONF_rakoData='@json {"bridge_host":"192.168.1.200","discover_timeout":30}'
```

## Component Architecture

### 1. Entry Point (`main.py`)

Unified application entry point that:
- Detects deployment mode automatically
- Loads appropriate configuration 
- Initializes bridge with correct parameters
- Handles signals and graceful shutdown

### 2. Home Assistant Add-on Layer

#### Add-on Configuration (`config.yaml`)
- **Multi-architecture Support**: amd64, aarch64, armhf, armv7, i386
- **Service Dependencies**: MQTT service requirement (`mqtt:need`)
- **Network Configuration**: Host networking for UDP discovery
- **Configuration Schema**: Type validation and defaults
- **Lifecycle Management**: Startup sequence and health checks

#### Supervisor Integration (`run.sh`)
- **Bashio Integration**: Configuration management via bashio library
- **Service Discovery**: Automatic MQTT service detection
- **Environment Setup**: SSL certificates, host resolution
- **Process Management**: Signal handling, graceful shutdown
- **Logging Integration**: Structured log output for Supervisor

### 2. Python Async Bridge Core

#### Main Bridge Manager (`bridge.py`)
```python
class RakoMQTTBridge:
    ├── AsyncioMQTTClient     # Thread-safe MQTT integration
    ├── RakoBridge           # Rako protocol handler
    ├── UDP Socket Manager   # Network communication
    ├── Task Orchestration   # Concurrent async tasks
    └── State Management     # Device state tracking
```

#### Concurrent Task Architecture
The bridge runs multiple concurrent tasks using Python's asyncio:

```python
tasks = [
    watch_rako(sock),           # Monitor Rako bridge UDP broadcasts
    process_mqtt_messages(),    # Handle Home Assistant commands
    publish_status_updates(),   # Publish state changes to HA
    maintain_availability(),    # Bridge health status reporting
]
```

### 3. Protocol Implementation

#### Rako Protocol Stack (`RakoBridge.py`)
- **Command Types**: Comprehensive enum covering all Rako commands
- **Message Parsing**: UDP status message deserialization
- **Command Generation**: MQTT to Rako command translation
- **Checksum Validation**: Protocol integrity verification
- **Error Handling**: Robust error recovery and logging

#### Communication Methods

**Primary: UDP (Port 9761)**
- Bidirectional communication
- Status updates via UDP broadcast
- Command acknowledgment handling
- Automatic discovery protocol

**Fallback: Telnet (Port 9761)**
- Used when UDP communication fails
- Simple text-based protocol
- Automatic connection management
- Command retry logic

**HTTP Interface**
- Bridge configuration retrieval (`/rako.xml`)
- Scene cache monitoring (`/scenes.htm`)
- Level cache access (`/levels.htm`)

### 4. MQTT Integration Layer

#### Home Assistant Discovery (`discovery.py`)
- **Device Auto-Discovery**: Publishes HA-compatible device configurations
- **Entity Creation**: Maps Rako devices to appropriate HA entity types
- **Device Grouping**: Organizes devices by room with proper relationships
- **Configuration Validation**: Ensures proper HA integration

#### MQTT Client (`bridge.py:16-130`)
- **Async MQTT Wrapper**: Thread-safe paho-mqtt client wrapper
- **Connection Management**: Automatic reconnection and error handling
- **Message Queuing**: Async queue for message processing
- **Quality of Service**: Configurable QoS levels for reliability

### 5. Device Management

#### Device Types and Mapping
```python
# From discovery.py:48-116
DEVICE_MAPPINGS = {
    "lights": ("light", {...}),      # Dimmable lights with scenes
    "switch": ("switch", {...}),     # Binary on/off control
    "blinds": ("cover", {...}),      # Position control with open/close
    "slider": ("light", {...}),     # Smooth dimming control
    "default": ("switch", {...})    # Fallback device type
}
```

#### State Management
- **Current State Tracking**: Real-time device state cache
- **State Synchronization**: Bidirectional sync between Rako and HA
- **Conflict Resolution**: Handles multiple command sources
- **Persistence**: State recovery across restarts

## Data Flow Architecture

### 1. Command Flow (HA → Rako)
```mermaid
sequenceDiagram
    participant HA as Home Assistant
    participant MQTT as MQTT Broker
    participant Bridge as RakoMQTTBridge
    participant Rako as Rako Bridge
    
    HA->>MQTT: Command (rako/room/1/channel/1/set)
    MQTT->>Bridge: Message Received
    Bridge->>Bridge: Parse MQTT Payload
    Bridge->>Bridge: Create RakoCommand
    Bridge->>Rako: UDP Command Bytes
    Rako->>Bridge: AOK Response
    Rako->>Bridge: Status Update (UDP)
    Bridge->>MQTT: State Update
    MQTT->>HA: Entity State Change
```

### 2. Status Update Flow (Rako → HA)
```mermaid
sequenceDiagram
    participant Device as Rako Device
    participant Rako as Rako Bridge
    participant Bridge as RakoMQTTBridge
    participant MQTT as MQTT Broker
    participant HA as Home Assistant
    
    Device->>Rako: Physical Button Press
    Rako->>Bridge: UDP Status Message
    Bridge->>Bridge: Parse Status Bytes
    Bridge->>Bridge: Create MQTT Payload
    Bridge->>MQTT: State Update
    MQTT->>HA: Entity Update
```

## Performance Considerations

### 1. Connection Management
- **Heartbeat Mechanism**: Regular availability checks
- **Automatic Reconnection**: UDP and telnet connection recovery
- **Circuit Breaker Pattern**: Prevents cascade failures
- **Connection Pooling**: Efficient resource utilization

### 2. Message Processing
- **Async Message Queue**: Non-blocking message handling
- **Batch Processing**: Efficient state update batching
- **Rate Limiting**: Prevents command flooding
- **Error Recovery**: Robust error handling and retry logic

### 3. State Management
- **In-memory Cache**: Fast state access
- **Optimistic Updates**: Immediate UI feedback
- **Eventual Consistency**: Reliable state synchronization
- **Conflict Resolution**: Handles simultaneous updates

## Error Handling Strategy

### 1. Connection Errors
- **UDP Timeout**: Automatic telnet fallback
- **Network Disconnection**: Reconnection with exponential backoff
- **Bridge Offline**: Graceful degradation and status reporting

### 2. Protocol Errors
- **Invalid Commands**: Command validation and error responses
- **Checksum Failures**: Message integrity verification
- **Parsing Errors**: Robust deserialization with error recovery

### 3. System Errors
- **Resource Exhaustion**: Graceful resource management
- **Task Failures**: Individual task error isolation
- **Shutdown Handling**: Clean resource cleanup

## Security Architecture

### 1. Network Security
- **Local Network Only**: No external network exposure
- **MQTT Authentication**: Username/password authentication
- **TLS Support**: Encrypted MQTT communication (configurable)

### 2. Process Security
- **Container Isolation**: Docker container security
- **Supervisor Integration**: HA Supervisor security model
- **Minimal Privileges**: Least privilege principle

## Deployment Architecture

### 1. Home Assistant Add-on
- **Supervisor Managed**: Full HA Supervisor lifecycle
- **Automatic Updates**: HA add-on update system
- **Configuration UI**: HA add-on configuration interface
- **Log Integration**: HA logging system integration

### 2. Resource Requirements
- **CPU**: Low CPU usage (event-driven architecture)
- **Memory**: ~50MB typical usage
- **Network**: Local network only, UDP broadcast capability
- **Storage**: Minimal (logs and temporary state)

## Scalability Considerations

### 1. Device Limits
- **Rooms**: Supports 1-1023 (extended range)
- **Channels**: Supports 1-255 per room
- **Concurrent Connections**: Single bridge connection
- **Message Throughput**: ~100 commands/second typical

### 2. Performance Optimization
- **Async Processing**: Non-blocking I/O operations
- **Event-driven**: Efficient resource utilization
- **Connection Reuse**: Persistent connections
- **Caching Strategy**: Intelligent state caching

This architecture provides a robust, scalable, and maintainable integration between Rako lighting systems and Home Assistant, with comprehensive error handling and performance optimization.