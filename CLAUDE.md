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

## Blind/Cover Support - Critical Knowledge Base

**⚠️ IMPORTANT:** Blind/cover/motor control has significant undocumented limitations. When working on blind-related features or issues, **ALWAYS** consult these documents first:

### Required Reading for Blind Work

1. **`docs/technical/BLIND_COVER_BEHAVIOR.md`** - Complete knowledge base
   - Rako protocol limitations discovered through testing
   - Why STOP doesn't work for blinds
   - Position tracking implementation details
   - All bugs found and fixed
   - Evidence and test results

2. **`docs/BLIND_TROUBLESHOOTING_QUICK_REFERENCE.md`** - Quick diagnostic guide
   - Common issues and solutions
   - Diagnostic commands
   - State reference tables
   - Emergency reset procedures

3. **`docs/TODO_BLIND_POSITION_TRACKING.md`** - Remaining work
   - What's working vs broken
   - Implementation plan
   - Priority and complexity ratings
   - Success criteria

### When to Update Blind Documentation

**Update `BLIND_COVER_BEHAVIOR.md` when you:**
- Discover new Rako protocol behavior
- Find hardware limitations
- Identify HA integration issues
- Fix bugs related to blinds
- Understand why something doesn't work

**Update `BLIND_TROUBLESHOOTING_QUICK_REFERENCE.md` when you:**
- Solve a common problem
- Find workarounds for issues
- Create new diagnostic commands
- Identify symptom patterns

**Update `TODO_BLIND_POSITION_TRACKING.md` when you:**
- Complete a task from the plan
- Discover new issues to fix
- Change priorities
- Add new requirements

### Blind Implementation Status (as of 2025-11-10)

**Working:**
- ✅ Basic UP/DOWN movement
- ✅ Position calculation (time-based)
- ✅ Auto-stop at limits
- ✅ Custom travel time configuration
- ✅ Channel 0 propagation
- ✅ Physical button updates

**Not Working:**
- ❌ STOP button (Rako hardware limitation - STOP command is for lights, not motors)
- ❌ HA button availability (state machine conflicts)
- ❌ Clean state transitions (action field not clearing)
- ❌ Position persistence across restarts

**Partially Working:**
- 🟡 Position display (calculates correctly but display issues in HA)
- 🟡 State management (works but buttons sometimes disabled)

### Key Discoveries About Rako Blinds

1. **NO position feedback** - Hardware doesn't report where blind is
2. **Level cache is static** - Contains scene presets, not current position
3. **STOP command fails** - Only works for lights, motors ignore it
4. **Reverse direction stops** - Must send opposite FADE to stop motor
5. **Auto-STOP required** - After EVERY FADE command to reset Rako state machine
6. **Time-based only solution** - Must estimate position from elapsed time
7. **Travel time critical** - Requires accurate measurement per blind (e.g., 23.15s)

### Blind-Related Code Locations

- **Position Tracking:** `src/rako_mqtt_bridge/blind_tracker.py`
- **Periodic Updates:** `src/rako_mqtt_bridge/bridge.py` line 487-539
- **Movement Detection:** `src/rako_mqtt_bridge/bridge.py` line 418-452
- **Cover Discovery:** `src/rako_mqtt_bridge/discovery.py` line 76-96
- **Config Loader:** `src/rako_mqtt_bridge/custom_config.py`
- **Config File:** `src/rako_custom_config.yaml` (travel times, overrides)

### Testing Blind Changes

```bash
# Enable debug for detailed logs
docker-compose up -d rakomqtt  # With CONF_debug=true

# Monitor blind activity
docker logs rakomqtt --follow | grep "Room 74"

# Check position calculations
docker logs rakomqtt | grep "Calculating position"

# Verify HA isn't rejecting payloads
docker logs homeassistant | grep "Payload is not supported"

# Test position tracker directly
docker exec rakomqtt python3 -c "
from rako_mqtt_bridge.blind_tracker import *
from rako_mqtt_bridge.custom_config import *
tracker = BlindPositionTracker(get_custom_config())
print(tracker.get_blind_travel_time(74, 2, 'up'))
"
```

### Common Mistakes to Avoid

1. **Don't assume STOP works** - It doesn't for Rako blinds
2. **Don't use brightness for position** - Use dedicated position field (0-100)
3. **Don't forget position→state mapping** - 0=open, 100=closed (counter-intuitive!)
4. **Don't publish action when stopped** - Blocks HA buttons
5. **Don't skip documentation** - Blind behavior is complex and non-obvious
6. **Don't test without debug mode** - You'll miss critical details

### Backup Locations

- **Before fixes:** `rakomqtt-ai-backup-20241109.tar.gz` (2.4GB)
- **After fixes:** `rakomqtt-ai-backup-after-fixes.tar.gz` (4.8GB)

Both in: `/home/bad/docker/all/build/rakomqtt-ai/`