# Rako MQTT Bridge - Configuration Guide

## Overview

This comprehensive guide covers all configuration aspects of the Rako MQTT Bridge, from basic setup to advanced enterprise scenarios with performance tuning, security hardening, and integration patterns.

## Configuration Architecture

### Configuration Hierarchy
The Rako MQTT Bridge uses a layered configuration approach:

```
1. Default Values (Built-in)
2. Configuration File (config.yaml)
3. Environment Variables
4. Home Assistant Add-on Options
5. Runtime Parameters (Highest Priority)
```

### Configuration Sources

#### Home Assistant Add-on
- **Primary**: Add-on configuration UI
- **Location**: Add-on → Configuration tab
- **Format**: YAML key-value pairs
- **Validation**: Real-time schema validation

#### Docker Container
- **Primary**: Environment variables
- **Secondary**: Mounted config file
- **Location**: `/config/config.yaml`
- **Format**: YAML or environment variables

#### Python/Development
- **Primary**: Environment variables
- **Secondary**: Command-line arguments
- **Location**: `.env` file or shell environment
- **Format**: KEY=value pairs

## Core Configuration Options

### Basic Configuration

#### Minimal Configuration (Auto-Discovery)
```yaml
# Home Assistant Add-on minimal config
rako_bridge_host: ""          # Auto-discovery enabled
mqtt_host: "core-mosquitto"   # Home Assistant MQTT service
mqtt_user: ""                 # Auto-configured from HA
mqtt_password: ""             # Auto-configured from HA
debug: false                  # Production mode
default_fade_rate: "medium"   # Default transition speed
```

#### Complete Basic Configuration
```yaml
# All basic options with defaults
rako_bridge_host: "192.168.1.100"    # Manual bridge IP
mqtt_host: "192.168.1.50"            # MQTT broker IP/hostname
mqtt_port: 1883                      # MQTT port (default: 1883)
mqtt_user: "homeassistant"           # MQTT username
mqtt_password: "secure_password"      # MQTT password
mqtt_client_id: "rako_bridge_001"    # Unique client identifier
debug: false                          # Enable debug logging
default_fade_rate: "medium"          # instant|fast|medium|slow|very_slow|extra_slow
```

### Network Configuration

#### Basic Network Settings
```yaml
network:
  # Rako Bridge Connection
  rako_bridge_host: "192.168.1.100"  # Bridge IP address
  rako_bridge_port: 9761              # Bridge port (default: 9761)
  discovery_timeout: 5                # Discovery timeout in seconds
  command_timeout: 5                  # Command response timeout
  max_retries: 3                      # Maximum command retries
  
  # MQTT Broker Connection
  mqtt_host: "192.168.1.50"          # MQTT broker address
  mqtt_port: 1883                     # MQTT broker port
  mqtt_keepalive: 60                  # Connection keepalive interval
  mqtt_qos: 1                         # Quality of Service level (0|1|2)
```

#### Advanced Network Settings
```yaml
network:
  # Connection Management
  connection_pool_size: 10            # Maximum concurrent connections
  socket_buffer_size: 8192            # Socket buffer size in bytes
  udp_broadcast_address: "255.255.255.255"  # Broadcast address for discovery
  bind_interface: ""                  # Bind to specific network interface
  
  # Protocol Selection
  prefer_udp: true                    # Prefer UDP over telnet
  telnet_fallback: true               # Enable telnet fallback
  http_config_enabled: true           # Enable HTTP configuration access
  
  # SSL/TLS Configuration (for secure MQTT)
  mqtt_use_tls: false                 # Enable MQTT over TLS
  mqtt_ca_cert: ""                    # CA certificate path
  mqtt_cert_file: ""                  # Client certificate path  
  mqtt_key_file: ""                   # Client private key path
  mqtt_tls_version: "1.2"             # TLS version (1.0|1.1|1.2|1.3)
  mqtt_verify_hostname: true          # Verify server hostname
```

### Device Configuration

#### Device Type Mapping
```yaml
devices:
  # Default device types by room
  room_defaults:
    1: "lights"      # Room 1 default: lights
    2: "lights"      # Room 2 default: lights  
    3: "blinds"      # Room 3 default: blinds
    4: "switch"      # Room 4 default: switch
  
  # Channel-specific overrides
  channel_overrides:
    "1:1": "lights"     # Room 1, Channel 1: lights
    "1:2": "slider"     # Room 1, Channel 2: slider  
    "3:1": "curtains"   # Room 3, Channel 1: curtains
    "3:2": "blinds"     # Room 3, Channel 2: blinds
  
  # Device naming patterns
  naming:
    pattern: "{room_name}_{channel_name}"  # Default pattern
    room_prefix: true                      # Include room in name
    channel_suffix: true                   # Include channel in name
    friendly_names: true                   # Use friendly names from XML
```

#### Scene Configuration  
```yaml
scenes:
  # Scene behavior
  default_fade_rate: "medium"         # Default scene fade rate
  scene_timeout: 30                   # Scene activation timeout (seconds)
  brightness_mapping:                 # Scene to brightness mapping
    0: 0      # Off
    1: 255    # Scene 1: Full brightness
    2: 192    # Scene 2: 75% brightness
    3: 128    # Scene 3: 50% brightness
    4: 64     # Scene 4: 25% brightness
  
  # Custom scene configurations
  custom_scenes:
    "room_1":
      1: { name: "Bright", brightness: 255, fade_rate: "fast" }
      2: { name: "Relaxing", brightness: 128, fade_rate: "slow" }
      3: { name: "Night", brightness: 32, fade_rate: "very_slow" }
      4: { name: "Off", brightness: 0, fade_rate: "instant" }
```

### MQTT Integration Configuration

#### Topic Configuration
```yaml
mqtt:
  # Topic structure
  base_topic: "rako"                          # Base topic prefix
  discovery_prefix: "homeassistant"          # HA discovery prefix
  availability_topic: "rako/bridge/status"   # Bridge availability topic
  
  # Topic patterns
  topics:
    command: "rako/room/{room_id}/channel/{channel_id}/set"
    state: "rako/room/{room_id}/channel/{channel_id}/state" 
    cover_command: "rako/room/{room_id}/channel/{channel_id}/command"
    discovery: "homeassistant/{domain}/{unique_id}/config"
  
  # Message configuration
  retain_states: true                # Retain state messages
  retain_discovery: true             # Retain discovery messages
  qos_commands: 1                    # QoS for command messages
  qos_states: 1                      # QoS for state messages
  qos_discovery: 2                   # QoS for discovery messages (ensure delivery)
```

#### Home Assistant Discovery Configuration
```yaml
homeassistant:
  # Discovery behavior
  discovery_enabled: true            # Enable automatic discovery
  discovery_delay: 5                 # Delay before publishing discovery (seconds)
  rediscover_on_restart: true        # Republish discovery on restart
  
  # Device information
  device_info:
    manufacturer: "Rako"
    model: "MQTT Bridge"
    sw_version: "0.2.0"
    identifiers_prefix: "rako_bridge"
  
  # Entity configuration
  entities:
    unique_id_pattern: "rako_{room_id}_{channel_id}"  # Unique ID pattern
    name_pattern: "{room_name} {channel_name}"        # Entity name pattern
    availability_timeout: 300                         # Availability timeout (seconds)
    optimistic: false                                 # Use optimistic updates
```

### Logging and Debugging

#### Logging Configuration
```yaml
logging:
  # Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
  level: "INFO"                      # Global log level
  
  # Component-specific levels
  component_levels:
    "rako_mqtt_bridge": "INFO"       # Bridge core
    "rako_mqtt_bridge.bridge": "INFO"        # Main bridge logic
    "rako_mqtt_bridge.discovery": "INFO"     # Device discovery
    "rako_mqtt_bridge.RakoBridge": "WARNING" # Rako protocol
    "paho.mqtt": "WARNING"           # MQTT client
    "aiohttp": "WARNING"             # HTTP client
    "asyncio": "WARNING"             # Async framework
  
  # Log output
  console_output: true               # Log to console
  file_output: false                 # Log to file
  log_file: "/config/rako_bridge.log"  # Log file path
  max_file_size: "10MB"              # Maximum log file size
  backup_count: 5                    # Number of backup log files
  
  # Debug features
  debug_mqtt_messages: false         # Log all MQTT messages
  debug_udp_packets: false           # Log UDP packet contents
  debug_protocol_timing: false       # Log protocol timing
  performance_monitoring: false      # Enable performance metrics
```

#### Debug Mode Configuration
```yaml
debug:
  enabled: false                     # Master debug switch
  
  # Debug categories
  categories:
    protocol: false                  # Rako protocol debugging
    mqtt: false                      # MQTT message debugging
    discovery: false                 # Device discovery debugging
    network: false                   # Network communication debugging
    state_management: false          # State synchronization debugging
  
  # Debug output options
  detailed_errors: true              # Include stack traces
  timing_information: true           # Include timing data
  memory_usage: false                # Monitor memory usage
  performance_profiling: false       # Enable performance profiling
```

## Advanced Configuration Patterns

### Multi-Bridge Configuration

#### Multiple Bridge Support
```yaml
bridges:
  - name: "main_bridge"
    host: "192.168.1.100"
    rooms: [1, 2, 3, 4, 5]           # Rooms handled by this bridge
    mqtt_prefix: "rako_main"         # MQTT topic prefix
    priority: 1                      # Bridge priority (1=highest)
    
  - name: "secondary_bridge"  
    host: "192.168.1.101"
    rooms: [6, 7, 8, 9, 10]          # Rooms handled by this bridge
    mqtt_prefix: "rako_secondary"    # MQTT topic prefix
    priority: 2                      # Bridge priority
    
  # Bridge failover
  failover:
    enabled: true                    # Enable automatic failover
    health_check_interval: 30        # Health check interval (seconds)
    failover_timeout: 60             # Failover timeout (seconds)
    recovery_check_interval: 120     # Recovery check interval
```

### Performance Optimization

#### High-Performance Configuration
```yaml
performance:
  # Connection optimization
  connection_pooling: true           # Enable connection pooling
  persistent_connections: true       # Maintain persistent connections
  connection_timeout: 10             # Connection timeout (seconds)
  
  # Message processing
  message_queue_size: 1000          # Maximum queued messages
  batch_processing: true            # Enable message batching
  batch_size: 10                    # Messages per batch
  batch_timeout: 100                # Batch timeout (milliseconds)
  
  # Threading and concurrency
  worker_threads: 4                 # Number of worker threads
  max_concurrent_commands: 20       # Maximum concurrent commands
  command_rate_limit: 50            # Commands per second limit
  
  # Memory optimization
  state_cache_size: 1000            # Maximum cached device states
  discovery_cache_ttl: 3600         # Discovery cache TTL (seconds)
  cleanup_interval: 300             # Cleanup interval (seconds)
  
  # Network optimization
  tcp_nodelay: true                 # Disable Nagle algorithm
  socket_keepalive: true            # Enable socket keepalive
  udp_socket_buffer: 65536          # UDP socket buffer size
```

### Security Configuration

#### Authentication and Authorization
```yaml
security:
  # MQTT Authentication
  mqtt:
    username: "rako_bridge_user"     # MQTT username
    password: "complex_secure_password_123!"  # Strong password
    client_certificate: "/ssl/client.crt"     # Client certificate
    client_key: "/ssl/client.key"             # Client private key
    ca_certificate: "/ssl/ca.crt"             # CA certificate
  
  # Network security
  network:
    allowed_subnets:                 # Allowed IP ranges
      - "192.168.1.0/24"            # Local network
      - "10.0.0.0/8"                # Private network
    blocked_ips:                     # Blocked IP addresses
      - "0.0.0.0/0"                 # Block all by default
    rate_limiting:
      enabled: true                  # Enable rate limiting
      max_commands_per_minute: 100   # Command rate limit
      max_connections_per_ip: 5      # Connection limit per IP
  
  # Access control
  access_control:
    require_authentication: true     # Require MQTT authentication  
    command_authorization: false     # Enable command-level authorization
    readonly_mode: false             # Enable read-only mode
    admin_topics:                    # Admin-only topics
      - "rako/bridge/config"
      - "rako/bridge/restart"
```

### Enterprise Integration Patterns

#### Multi-Tenant Configuration
```yaml
tenancy:
  enabled: false                     # Enable multi-tenant mode
  
  tenants:
    - name: "building_a"
      rooms: [1, 2, 3, 4, 5]         # Rooms for this tenant
      mqtt_prefix: "building_a"      # Tenant-specific MQTT prefix
      bridge_host: "192.168.1.100"   # Tenant-specific bridge
      access_control:                # Tenant access controls
        allowed_operations: ["read", "write"]
        forbidden_rooms: []
        
    - name: "building_b"  
      rooms: [6, 7, 8, 9, 10]
      mqtt_prefix: "building_b"
      bridge_host: "192.168.1.101"
      access_control:
        allowed_operations: ["read"]  # Read-only tenant
        forbidden_rooms: [10]         # Restricted rooms
```

#### Integration with External Systems
```yaml
integrations:
  # Webhook notifications
  webhooks:
    enabled: false                   # Enable webhook notifications
    endpoints:
      device_state_change: "https://api.example.com/rako/state"
      bridge_status_change: "https://api.example.com/rako/bridge"
    authentication:
      type: "bearer"                 # bearer|basic|api_key
      token: "your_api_token"
    retry_policy:
      max_retries: 3
      backoff_multiplier: 2
  
  # Database logging
  database:
    enabled: false                   # Enable database logging
    type: "postgresql"               # postgresql|mysql|sqlite
    connection_string: "postgresql://user:pass@localhost/rako"
    tables:
      device_states: "rako_device_states"
      command_log: "rako_commands"
      system_events: "rako_events"
```

## Configuration Validation

### Schema Validation

The configuration is validated against a JSON schema to ensure correctness:

```yaml
# Example of invalid configuration that will be rejected
rako_bridge_host: "invalid_ip_address"  # Must be valid IP or hostname
default_fade_rate: "invalid_rate"       # Must be one of: instant|fast|medium|slow|very_slow|extra_slow
mqtt_port: 99999                        # Must be 1-65535
debug: "yes"                            # Must be boolean true|false
```

### Configuration Testing

#### Validate Configuration
```bash
# Test configuration without starting bridge
python -m rako_mqtt_bridge --config-test --config-file /path/to/config.yaml

# Validate specific sections
python -m rako_mqtt_bridge --validate-network-config
python -m rako_mqtt_bridge --validate-mqtt-config  
python -m rako_mqtt_bridge --validate-device-config
```

#### Configuration Linting
```bash
# Lint YAML syntax and schema
yamllint /path/to/config.yaml

# Validate against Rako Bridge schema
rako-bridge-lint --config /path/to/config.yaml --strict
```

## Environment-Specific Configurations

### Development Environment
```yaml
# Development configuration
environment: "development"
debug: true
logging:
  level: "DEBUG"
  console_output: true
  debug_mqtt_messages: true
  debug_udp_packets: true
  
network:
  discovery_timeout: 10              # Longer timeout for debugging
  command_timeout: 15
  max_retries: 5
  
performance:
  message_queue_size: 100            # Smaller queues for development
  cleanup_interval: 60               # More frequent cleanup
```

### Production Environment  
```yaml
# Production configuration
environment: "production"
debug: false
logging:
  level: "INFO"
  console_output: true
  file_output: true
  log_file: "/var/log/rako_bridge.log"
  
network:
  discovery_timeout: 5               # Production timeouts
  command_timeout: 5
  max_retries: 3
  
performance:
  message_queue_size: 1000           # Larger queues for production
  batch_processing: true             # Enable batching
  connection_pooling: true           # Enable connection pooling
  
security:
  mqtt:
    username: "${MQTT_USERNAME}"     # Use environment variables
    password: "${MQTT_PASSWORD}"
  network:
    rate_limiting:
      enabled: true
      max_commands_per_minute: 100
```

### High Availability Configuration
```yaml
# High availability configuration  
high_availability:
  enabled: true
  
  # Health monitoring
  health_checks:
    enabled: true
    interval: 30                     # Health check interval (seconds)
    timeout: 10                      # Health check timeout
    failure_threshold: 3             # Failures before marking unhealthy
    recovery_threshold: 2            # Successes before marking healthy
  
  # Failover configuration
  failover:
    enabled: true
    backup_bridges:                  # Backup bridge configurations
      - host: "192.168.1.102"
        priority: 2
      - host: "192.168.1.103"  
        priority: 3
    failover_timeout: 60             # Failover timeout (seconds)
    automatic_recovery: true         # Automatic failback when primary recovers
  
  # Load balancing
  load_balancing:
    enabled: false                   # Enable load balancing
    strategy: "round_robin"          # round_robin|least_connections|hash
    health_check_before_request: true # Check health before routing
```

## Configuration Management

### Version Control
```yaml
# Configuration metadata for version control
metadata:
  version: "1.0.0"                   # Configuration version
  created_by: "admin@company.com"    # Configuration author
  created_date: "2024-01-15"         # Creation date  
  last_modified: "2024-01-20"        # Last modification
  environment: "production"          # Target environment
  notes: "Production configuration for Building A"
```

### Configuration Backup
```bash
# Backup current configuration
rako-bridge backup-config --output /backup/config-$(date +%Y%m%d).yaml

# Restore configuration from backup
rako-bridge restore-config --input /backup/config-20240115.yaml

# Compare configurations
rako-bridge diff-config --old config-old.yaml --new config-new.yaml
```

## Migration and Upgrades

### Configuration Migration
When upgrading between versions, configuration may need migration:

```bash
# Migrate configuration to new version
rako-bridge migrate-config --from 0.1.0 --to 0.2.0 --config config.yaml

# Preview migration changes
rako-bridge migrate-config --preview --from 0.1.0 --to 0.2.0 --config config.yaml
```

### Version Compatibility
```yaml
# Version compatibility information
compatibility:
  min_version: "0.2.0"               # Minimum supported version
  max_version: "0.3.0"               # Maximum supported version  
  breaking_changes:                  # Breaking changes in this config
    - "mqtt_topic_structure"         # Topic structure changed
    - "device_naming_pattern"        # Device naming changed
  deprecated_options:                # Deprecated options
    - "old_debug_flag"              # Use 'debug' instead
    - "legacy_mqtt_format"          # Use new format
```

## Best Practices

### Configuration Organization
1. **Use Comments**: Document complex configurations
2. **Environment Variables**: Use for sensitive data
3. **Version Control**: Track configuration changes
4. **Validation**: Always validate before deployment
5. **Backup**: Regular configuration backups

### Security Best Practices
1. **Strong Passwords**: Use complex, unique passwords
2. **Certificate Management**: Properly manage TLS certificates
3. **Network Segmentation**: Isolate on secure networks
4. **Regular Updates**: Keep configurations up to date
5. **Access Control**: Implement proper access controls

### Performance Optimization
1. **Resource Limits**: Set appropriate resource limits  
2. **Connection Pooling**: Enable for high-load scenarios
3. **Batch Processing**: Use for high-message-rate scenarios
4. **Monitoring**: Monitor performance metrics
5. **Tuning**: Regular performance tuning

## Next Steps

After configuration:

1. **Start Services**: [Installation Guide - Start Add-on](installation.md#step-5-start-add-on)
2. **Device Setup**: [Device Setup Guide](device-setup.md)
3. **Monitoring Setup**: [Monitoring Guide](../operations/monitoring.md)
4. **Security Review**: [Security Best Practices](../operations/security.md)
5. **Integration Examples**: [Integration Examples](../reference/integration-examples.md)

## Support

- **Configuration Issues**: [Troubleshooting Guide](troubleshooting.md)
- **Schema Reference**: [Configuration Schema](../reference/configuration-schema.md)  
- **Examples Repository**: [Configuration Examples](../reference/configuration-examples.md)
- **Community Support**: [Home Assistant Community](https://community.home-assistant.io/)