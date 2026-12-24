# Rako Blind Troubleshooting - Quick Reference

## Common Issues and Solutions

### Issue: Buttons Disabled in Home Assistant

**Symptom:** UP and/or DOWN buttons grayed out, can't control blind

**Causes & Solutions:**

**1. Stuck in "opening" or "closing" state**
```bash
# Check rakomqtt logs
docker logs rakomqtt | grep "Publishing.*74.*state" | tail -5

# If you see: {"action": "opening"} or {"action": "closing"}
# But blind is actually stopped → HA thinks it's still moving

# Solution A: Send opposite direction to reset state
# Solution B: Restart Home Assistant
docker restart homeassistant

# Solution C: Clear MQTT retained message
mosquitto_pub -h BROKER -t "rako/room/74/channel/2/state" -r -n
```

**2. Wrong state for position**
```bash
# Position 0 should show state "open" (fully open/up)
# Position 100 should show state "closed" (fully closed/down)

# If backwards, check rakomqtt logs for state mapping bugs
docker logs rakomqtt | grep "Publishing.*position.*state"
```

### Issue: Position Stays at 0% or 100%

**Symptom:** Blind moves but position doesn't update in HA

**Diagnostic Steps:**
```bash
# 1. Check if position tracking is enabled
docker logs rakomqtt | grep "Starting blind position updater"
# Should see: "Starting blind position updater"

# 2. Check if movement is detected
docker logs rakomqtt | grep "Started.*blind.*tracking"
# Should see when blind moves

# 3. Check if position is being calculated
docker logs rakomqtt | grep "Calculating position"
# Should see updates every second while moving

# 4. Check what's published to MQTT
docker logs rakomqtt | grep "Publishing.*74.*state" | tail -10
# Should include "position": X field
```

**Common Causes:**
1. **Travel time not configured** → Uses default 30s, may be wrong
2. **Auto-STOP blocking tracker** → Position resets to 0/100 immediately
3. **State/position logic backwards** → Shows opposite values
4. **HA not reading position field** → Discovery config wrong

**Solutions:**
```bash
# A. Verify travel time in config
docker exec rakomqtt cat /rakomqtt/rako_custom_config.yaml | grep "74_"

# B. Measure actual travel time
# Use stopwatch: Time from fully open to fully closed
# Update in rako_custom_config.yaml

# C. Check if position field exists in MQTT
docker logs rakomqtt | grep "position" | tail -20
```

### Issue: Blind Continues Moving After STOP

**Symptom:** Press opposite direction to stop, blind keeps moving

**Cause:** Rako hardware limitation - STOP command (0x0F) doesn't work for motors

**Solutions:**
1. **Use opposite direction twice:**
   - Press DOWN while raising → Blind stops + reverses briefly
   - Immediately press DOWN again → Blind stops permanently

2. **Wait for limit:**
   - Let blind reach full open/close (auto-stops)

3. **Document limitation:**
   - STOP button is ineffective for Rako blinds
   - This is Rako hardware behavior, not rakomqtt bug

### Issue: Position Tracking Drifts Over Time

**Symptom:** HA shows 50% but blind is actually at 30%

**Causes:**
1. **Inaccurate travel time** - Measured wrong or changed over time
2. **Missed commands** - rakomqtt restarted, lost tracking state
3. **Manual control** - Physical buttons used, rakomqtt unaware

**Solutions:**
```bash
# A. Recalibrate travel time
# Measure multiple times, average the results

# B. Add position persistence (TODO)
# Store positions across restarts

# C. Manual correction
# Move blind to known position (fully open or closed)
# System will recalibrate from that point
```

### Issue: Physical Buttons Don't Update HA

**Symptom:** Press wall button, lights change, HA shows old state

**Diagnostic:**
```bash
# Check if UDP messages received
docker logs rakomqtt | grep "Processed UDP message.*Room 73"

# Check if published to MQTT
docker logs rakomqtt | grep "Publishing.*73.*state"

# Check which channels updated
docker logs rakomqtt | grep "Propagating Channel 0"
```

**Causes:**
1. **SC_LEGACY commands not handled** → Physical buttons dropped
2. **Channel 0 not propagating** → Individual channels not updated
3. **Deduplication blocking** → Same state filtered out

**Fixed In v0.3.1:**
- ✅ SC1-SC4 LEGACY commands now processed
- ✅ Channel 0 propagates to channels 1-10
- ✅ Movement actions never deduplicated

## Quick Diagnostic Commands

```bash
# Check rakomqtt container status
docker ps | grep rakomqtt

# Check for errors
docker logs rakomqtt | grep -E "ERROR|Exception" | tail -20

# Monitor blind activity in real-time
docker logs rakomqtt --follow | grep "Room 74"

# Check current blind position state
docker logs rakomqtt | grep "Publishing.*74.*2.*state" | tail -3

# Verify custom config loaded
docker exec rakomqtt cat /rakomqtt/rako_custom_config.yaml

# Test position tracker
docker exec rakomqtt python3 -c "from rako_mqtt_bridge.blind_tracker import *; from rako_mqtt_bridge.custom_config import *; c=get_custom_config(); print(c.get_blind_travel_time(74,2,'up'))"

# Restart rakomqtt
docker compose restart rakomqtt

# Restart Home Assistant (if state stuck)
docker restart homeassistant
```

## Configuration Checklist

**Before reporting blind issues, verify:**

- [ ] Custom config file exists: `/rakomqtt/rako_custom_config.yaml`
- [ ] Travel times configured for your blinds
- [ ] Travel times measured accurately (stopwatch test)
- [ ] Scene brightness overrides for custom buttons (if applicable)
- [ ] Debug mode enabled if investigating: `CONF_debug=true`
- [ ] HA entities are `cover` type, not `light` type
- [ ] No "Payload is not supported" errors in HA logs
- [ ] rakomqtt container healthy (not constantly restarting)

## State Reference

### Position Scale
```
Rako Protocol    rakomqtt Internal    Home Assistant
-------------    ------------------    ---------------
Brightness 255   Position 0            Position 0 (open)
Brightness 128   Position 50           Position 50 (half)
Brightness 0     Position 100          Position 100 (closed)
```

### State Values
```
HA State    | When                          | Buttons Enabled
------------|-------------------------------|------------------
"open"      | Position 0-99                 | CLOSE, STOP
"closed"    | Position 100                  | OPEN, STOP
"opening"   | Moving toward 0 (raising)     | STOP only
"closing"   | Moving toward 100 (lowering)  | STOP only
"stopped"   | Just stopped mid-movement     | OPEN, CLOSE, STOP
```

### Action Field Usage
```
NO action field     → Blind stopped, all buttons available
"action": "opening" → Blind moving up, OPEN/CLOSE blocked
"action": "closing" → Blind moving down, OPEN/CLOSE blocked
"action": "stopped" → Just stopped, all buttons available (brief transition)
```

## Known Working vs Broken

### ✅ Working
- Direction changes (UP ↔ DOWN)
- Repeated commands in same direction
- Position calculation during movement
- Auto-stop at limits (0 or 100)
- Physical button updates to HA
- Rako app updates to HA
- Custom scene brightness (button 3 = 5%)
- Cross-room button mappings (button 4 → Terrace)

### ❌ Not Working / Limitations
- STOP button (Rako hardware doesn't support for motors)
- Position feedback (must estimate with time)
- Stopping mid-movement cleanly (complex state interactions)
- HA button availability (state machine issues)
- Position persistence across restarts

### 🟡 Partially Working
- Blind position display (works but has edge case bugs)
- State management (works but buttons sometimes disabled)
- Stop functionality (can use opposite direction, but not clean)

## Emergency Reset Procedures

### If HA Blind Entity Completely Stuck

```bash
# 1. Delete entity in HA
# Settings → Devices & Services → MQTT → Find blind → Delete

# 2. Clear MQTT retained messages
mosquitto_pub -h 10.200.52.3 -u addons -p PASSWORD \
  -t "rako/room/74/channel/2/state" -r -n

# 3. Restart rakomqtt to republish discovery
docker compose restart rakomqtt

# 4. Wait 30 seconds for rediscovery

# 5. Test from Rako app first to set known state
```

### If Position Tracking Completely Wrong

```bash
# 1. Move blind to known position (fully open OR fully closed)

# 2. Restart rakomqtt (resets internal position tracking)
docker compose restart rakomqtt

# 3. First command after restart will start from correct limit

# 4. Remeasure travel time if still drifting
```

## Development/Debug Mode

```bash
# Enable debug logging
# Edit /home/bad/docker/docker-compose.yaml
- CONF_debug=true

# Restart container
docker compose up -d rakomqtt

# Verbose logs will show:
# - All UDP messages received
# - Position calculations each second
# - State transitions
# - Auto-STOP echo filtering

# Disable when done (generates huge logs)
- CONF_debug=${DEBUG:-false}
```

## Contact & Support

**For blind-specific issues:**
1. Read `docs/technical/BLIND_COVER_BEHAVIOR.md` (comprehensive guide)
2. Check this quick reference for common issues
3. Enable debug mode and capture logs
4. Document exact behavior vs expected behavior
5. Include travel time measurements

**Related Documentation:**
- `docs/technical/BLIND_COVER_BEHAVIOR.md` - Complete knowledge base
- `docs/reference/rako-protocol-specification.md` - Protocol details
- `docs/user-guide/configuration.md` - Config file format
- `accessing-the-rako-bridge.pdf` - Official Rako protocol PDF
