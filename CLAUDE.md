# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Structure

This repository contains:

1. **Rako MQTT Bridge Home Assistant Add-on** (root level) - A complete HA add-on for integrating Rako lighting systems
2. **Full Home Assistant Development Environment** (`home-assistant/`) - Complete HA core, frontend, supervisor, and documentation repos for development/testing
3. **Comprehensive Documentation** (`docs/`) - Complete technical and user documentation

## Documentation Structure

- `README.md` - Main project overview and quick start
- `docs/QUICK_START.md` - 5-minute setup guide
- `docs/technical/` - Complete technical documentation
- `docs/user-guide/` - User-facing guides and tutorials
- `docs/development/` - Development environment and contributing
- `docs/operations/` - Production deployment and monitoring
- `docs/reference/` - Error codes, API reference, changelog

## Development Commands

### Dual-Mode Development
```bash
# Testing
pytest                    # Run bridge tests
pytest -v                # Verbose test output
pytest --cov            # Test coverage
python3 test_config.py   # Test dual-mode configuration (if exists)

# Code Quality  
black .                  # Format Python code
pylint rako_mqtt_bridge/ # Lint bridge code
mypy rako_mqtt_bridge/   # Type checking

# Local Development
python3 main.py          # Run directly (detects mode automatically)
docker-compose up -d     # Standalone Docker mode
docker build -t rakomqtt . # Build container image

# Configuration Testing
# Test Home Assistant addon mode:
mkdir -p /tmp/test_data && echo '{"debug":true}' > /tmp/test_data/options.json
ln -sf /tmp/test_data /data && python3 main.py

# Test standalone Docker mode:
export CONF_debug=true CONF_mqtt='@json {"broker":"localhost"}' && python3 main.py
```

### Home Assistant Development
```bash
# Core development (in home-assistant/core/)
python -m script.setup   # Set up HA core development
python -m pytest tests/  # Run HA core tests

# Frontend development (in home-assistant/frontend/)
script/setup             # Set up frontend development
script/develop           # Start frontend dev server

# Supervisor development (in home-assistant/supervisor/)
python -m pytest tests/ # Run supervisor tests
```

## Architecture Overview

### Dual-Mode Architecture

**Configuration Management** (`rako_mqtt_bridge/config.py`): Unified configuration system supporting both environment variables (standalone) and Home Assistant addon options (addon mode), with automatic deployment detection.

**Single Entry Point** (`main.py`): Unified application entry point that automatically detects deployment mode and configures accordingly, replacing separate run scripts.

**Environment Variable Support**: volvo2mqtt-style `CONF_` prefixed environment variables with `@json` syntax for complex configurations.

**MQTT Auto-Discovery**: Automatic detection and configuration of Home Assistant MQTT service via Supervisor API in addon mode.

**Docker Integration**: Built on official HA base images with multi-architecture support and health checks.

### Rako Bridge Components

**RakoBridge** (`RakoBridge.py`): Core Rako protocol implementation handling UDP/telnet communication, device discovery, and command processing for all Rako device types. Uses structured error handling with Result pattern for consistent error propagation.

**RakoMQTTBridge** (`bridge.py`): Python asyncio-based orchestration managing concurrent tasks for UDP monitoring, MQTT processing, status updates, and availability reporting. Integrates ChannelStateManager for intelligent MQTT message deduplication.

**Home Assistant Discovery** (`discovery.py`): Automatic device discovery and registration in HA using MQTT discovery protocol with proper device grouping, entity relationships, and area integration. Optimized with single HTTP request for complete bridge configuration.

**Resource Management** (`socket_utils.py`): Centralized UDP socket management with async context managers ensuring proper resource cleanup and connection pooling.

**HTTP Client** (`http_client.py`): Optimized HTTP client with connection pooling and XML configuration caching, reducing bridge discovery time from 8+ seconds to ~4 seconds via single request optimization.

**Channel State Manager** (`channel_manager.py`): Intelligent MQTT message management preventing Channel 0 duplication and implementing smart aggregation of room-level state updates.

**Error Handling** (`result.py`): Consistent Result pattern across all components providing structured error handling, logging, and recovery mechanisms.

**Structured Logging** (`logging_config.py`): Context-aware logging system with structured output for improved debugging and monitoring capabilities.

### Home Assistant Integration

**MQTT Auto-Discovery**: Publishes HA-compatible device configurations to `homeassistant/{domain}/{unique_id}/config` topics.

**Device Modeling**: Maps Rako device types (lights, switches, blinds, curtains, sliders) to appropriate HA entities with correct capabilities and controls.

**State Synchronization**: Real-time bidirectional state sync between Rako hardware and HA entities.

**Area Integration**: Supports HA Areas/Rooms mapping for better organization and automation.

### Development Environment

The included Home Assistant repositories enable:
- **Integration Development**: Test against full HA codebase
- **Frontend Customization**: Develop custom UI components
- **Supervisor Integration**: Test add-on lifecycle and APIs
- **Documentation**: Access to complete HA development docs

### Key Data Flows

1. **HA Command**: HA → MQTT → `RakoCommand.from_mqtt()` → Result Pattern → UDP/Telnet (via socket_utils) → Rako Bridge
2. **Status Update**: Rako Bridge → UDP → `RakoStatusMessage.from_byte_list()` → ChannelStateManager → Smart MQTT Publishing → HA
3. **Device Discovery**: HTTP Client (single request) → XML Parse → `RakoDiscovery` → MQTT Discovery → HA Device Registry
4. **Error Handling**: Component Error → Result.error() → Structured Logging → Graceful Recovery
5. **Dual-Mode Lifecycle**: 
   - **Addon**: HA Supervisor → Config Detection → MQTT Auto-Discovery → Bridge Startup
   - **Standalone**: Environment Variables → Config Parsing → Manual MQTT Config → Bridge Startup

### Configuration Management

**Dual-Mode Configuration**:
- **Addon Mode**: UI-based configuration through `config.yaml` schema with MQTT auto-discovery
- **Standalone Mode**: Environment variables with `CONF_` prefix and `@json` syntax
- **Auto-Detection**: Automatic deployment mode detection via `/data/options.json` presence
- **MQTT Discovery**: Supervisor API integration for automatic MQTT service configuration

**Configuration Options**:
- Bridge host discovery (optional - auto-detects via UDP)
- MQTT service integration (automatic in addon mode, manual in standalone)
- Fade rate preferences (6 levels from instant to extra slow)
- Debug logging control with detailed protocol traces
- Timing parameters (discovery timeout, update intervals, reconnection timing)

### Error Handling & Reliability

**Connection Resilience**: UDP-to-telnet fallback, automatic reconnection, circuit breaker patterns. Resource cleanup via async context managers in socket_utils.py.

**Result Pattern**: Consistent error handling across all components using Result<T> pattern with structured error propagation and logging.

**Add-on Lifecycle**: Proper signal handling, graceful shutdown, supervisor health checks, HTTP connection pooling cleanup.

**State Recovery**: Persistent device state, startup synchronization, intelligent Channel 0 management, error recovery mechanisms.

**Performance Optimizations**: 
- Single HTTP request for bridge configuration (4s vs 8+ seconds)
- HTTP connection pooling reduces overhead
- Smart MQTT message deduplication eliminates unnecessary traffic
- Context-aware structured logging improves debugging efficiency