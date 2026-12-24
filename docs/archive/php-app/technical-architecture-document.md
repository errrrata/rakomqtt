# Rako MQTT Bridge Add-on Technical Architecture

## Overview

The Rako MQTT Bridge Home Assistant Add-on is built using a modern async Python architecture designed for seamless Home Assistant integration:

1. **Home Assistant Add-on Framework**: Supervisor integration and lifecycle management
2. **Async Bridge Core**: Python asyncio-based bridge with concurrent task management  
3. **MQTT Integration Layer**: Home Assistant discovery and state synchronization
4. **Rako Protocol Stack**: UDP/Telnet communication with Rako bridge
5. **Development Environment**: Complete HA development stack for testing and enhancement

## Component Architecture

### 1. Home Assistant Add-on Layer

#### Add-on Configuration (`config.yaml`)
```yaml
Architecture:
├── Metadata (name, version, description)
├── Multi-arch Support (amd64, aarch64, armhf, armv7, i386) 
├── Service Dependencies (mqtt:need)
├── Network Configuration (host_network: true)
├── Configuration Schema (validation and defaults)
└── Lifecycle Management (startup, boot settings)
```

#### Supervisor Integration (`run.sh`)
```bash
Bashio Integration:
├── Configuration Management (bashio::config)
├── Service Discovery (bashio::services 'mqtt')  
├── Environment Setup (SSL, host resolution)
├── Process Management (signal handling, cleanup)
└── Logging Integration (structured output)
```

### 2. Python Async Bridge Core

#### Bridge Manager (`bridge.py`)
```python
RakoMQTTBridge:
├── AsyncioMQTTClient    # Thread-safe MQTT integration
├── RakoBridge          # Rako protocol handler
├── UDP Socket Manager  # Network communication
├── Task Orchestration  # Concurrent async tasks
└── State Management    # Device state tracking
```

#### Async Task Architecture
```python
Concurrent Tasks:
├── UDP Listener        # Monitor Rako bridge broadcasts
├── MQTT Processor      # Handle HA command messages  
├── Status Publisher    # Publish state updates to HA
├── Availability Monitor # Maintain bridge health status
└── Discovery Manager   # Device registration lifecycle
```

### 2. Device Management

#### Device Types
- Supports all Rako device types:
  - Dimmers
  - Switches
  - Color Temperature (CCT)
  - RGB
  - Motors

#### State Management
```php
DeviceStateManager
├── Current State
├── State History
├── Validation
└── Persistence
```

### 3. Frontend Architecture

#### React Components
```
Frontend/
├── components/
│   ├── Layout.tsx
│   ├── DeviceGrid.tsx
│   ├── StatusDashboard.tsx
│   └── ConfigurationPanel.tsx
├── hooks/
│   ├── useWebSocket.ts
│   ├── useDevices.ts
│   └── useSystemStatus.ts
└── types/
    └── index.ts
```

#### State Management
- WebSocket-based real-time updates
- React hooks for state management
- TypeScript for type safety

### 4. Security Architecture

#### Authentication
- Token-based authentication
- Configurable token lifetime
- IP-based access control

#### Rate Limiting
```php
SecurityManager
├── Token Validation
├── Rate Limiting
└── IP Filtering
```

### 5. Monitoring Architecture

#### Metrics Collection
```
Monitoring/
├── MetricsCollector
│   ├── System Metrics
│   ├── Bridge Metrics
│   └── Device Metrics
├── HealthCheck
└── PrometheusExporter
```

#### Visualization
- Grafana dashboards
- Real-time monitoring
- Historical data analysis

## Data Flow

1. Device State Changes
```mermaid
sequenceDiagram
    participant Rako
    participant Bridge
    participant MQTT
    participant Frontend

    Rako->>Bridge: State Change
    Bridge->>Bridge: Process State
    Bridge->>MQTT: Publish State
    Bridge->>Frontend: WebSocket Update
```

2. Command Flow
```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Bridge
    participant Rako

    User->>Frontend: Issue Command
    Frontend->>Bridge: WebSocket Command
    Bridge->>Rako: Rako Protocol Command
    Rako->>Bridge: Command Response
    Bridge->>Frontend: Status Update
```

## Protocol Implementations

### 1. Rako Protocol

```php
Protocol/
├── Command.php        // Command creation
├── Response.php       // Response parsing
└── RakoConstants.php  // Protocol constants
```

### 2. MQTT Protocol

```php
MQTT/
├── CommandMapper.php  // MQTT to internal commands
├── TopicHandler.php   // Topic management
└── MQTTManager.php    // Connection management
```

## Database Schema

### Core Tables
```sql
devices
├── id (string)
├── room_id (int)
├── channel (int)
├── type (string)
└── name (string)

device_states
├── device_id (string)
├── current_level (int)
├── color_temp (json)
└── rgb_color (json)

rooms
├── id (int)
├── name (string)
└── settings (json)

scenes
├── id (string)
├── room_id (int)
└── name (string)
```

## Performance Considerations

1. Connection Management
   - Heartbeat mechanism
   - Automatic reconnection
   - Connection pooling

2. State Management
   - In-memory state cache
   - Periodic state synchronization
   - Optimistic updates

3. Event Processing
   - Event queuing
   - Batch processing
   - Rate limiting

## Error Handling

1. Error Types
   - Connection errors
   - Protocol errors
   - State errors
   - Command errors

2. Recovery Mechanisms
   - Automatic reconnection
   - Command retry
   - State resynchronization

## Configuration Management

1. Environment Variables
   - Runtime configuration
   - Secrets management
   - Feature flags

2. Application Configuration
   - Service configuration
   - Protocol settings
   - Security settings

## Deployment Architecture

```mermaid
graph TD
    A[Load Balancer] --> B1[App Container 1]
    A --> B2[App Container 2]
    B1 --> C[MQTT Broker]
    B2 --> C
    B1 --> D[Prometheus]
    B2 --> D
    D --> E[Grafana]
```

## Scaling Considerations

1. Horizontal Scaling
   - Stateless application containers
   - Shared MQTT broker
   - Load balancing

2. Vertical Scaling
   - Resource allocation
   - Performance tuning
   - Optimization options

## Future Improvements

1. Technical Debt
   - Enhanced test coverage
   - Documentation updates
   - Code optimization

2. Feature Roadmap
   - Additional device support
   - Enhanced security features
   - Advanced monitoring
