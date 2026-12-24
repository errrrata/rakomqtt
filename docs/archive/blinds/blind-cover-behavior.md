# Rako Blind and Cover Behavior - Complete Knowledge Base

**Last Updated:** 2025-11-10
**Based on:** Extensive testing with Rako Bridge v2.5.0 WA, Room 74 (Lounge Blinds)

## Executive Summary

Rako blind/cover/motor control has **significant limitations** not documented in official protocol specs. This document captures real-world behavior discovered through extensive testing and protocol analysis.

## Critical Limitations

### 1. **NO Position Feedback from Hardware**

**What We Discovered:**
- Rako bridge does NOT report blind position in real-time
- No status message when blind reaches physical limit
- No completion notification when movement finishes
- Level cache contains **scene presets**, NOT current positions

**Evidence:**
```
Timeline:
06:06:35: FADE_UP sent (blind starts raising)
06:06:35 → 06:06:39: Blind moving for 4 seconds
[NO MESSAGE WHEN BLIND REACHED TOP LIMIT]
```

**Protocol Limitation (from PDF page 8):**
> "There is no current way of recalling the dimmers level but using the level
> cache and scene cache together can produce a good approximation."

**Level Cache Reality:**
- Contains brightness values per scene (16 scenes per channel)
- Values are **static configuration** from Rasoft programming
- Does NOT update when blinds move
- All blinds show same levels regardless of physical position

**Test Results:**
- Room 74 Channel 1 (raised to top): `[255, 191, 127, 63]`
- Room 74 Channel 2 (partially lowered): `[255, 191, 127, 63]` **← IDENTICAL!**

### 2. **STOP Command Doesn't Work for Blinds**

**What We Discovered:**
- Command 0x0F (STOP) is designed for **light fading**, not motors
- Blinds **ignore** STOP command completely
- Only way to stop: Send **reverse direction** (FADE_UP if closing, FADE_DOWN if opening)

**Evidence from Testing:**
```
Physical Button Test:
- Pressed UP on official Rako app: Blind started raising
- Pressed STOP: Blind continued moving (no effect)
- Pressed DOWN: Blind stopped and reversed briefly
```

**Protocol Design (PDF page 3, 13):**
```
Command 15 = Stop
Example: /rako.cgi?room=50&ch=0&com=1 (Press Event)
         /rako.cgi?room=50&ch=0&com=15 (Release Event)
```
STOP is for **button press/release** (manual fade control), not motor control.

### 3. **Auto-STOP Required After Every FADE Command**

**What We Discovered:**
- Rako hardware blocks direction changes without explicit STOP
- Same direction command repeated → ignored by bridge
- **Workaround**: Send STOP immediately after every FADE_UP/FADE_DOWN

**Evidence:**
```
Test without auto-STOP:
11:02:18: FADE_UP sent
11:02:19: FADE_UP sent again → IGNORED (blind didn't respond)
11:03:03: STOP sent
11:03:04: FADE_UP sent → WORKED!
```

**Root Cause:**
Rako bridge internal state machine prevents:
- Direction changes (UP→DOWN or DOWN→UP) without STOP
- Repeated same-direction commands without STOP reset

**Solution Implemented:**
```python
# After every FADE command, immediately send STOP
if command in [FADE_UP, FADE_DOWN]:
    send_command(FADE_UP/DOWN)
    send_command(STOP)  # Reset Rako state machine
```

### 4. **Position Must Be Estimated (Time-Based Tracking)**

**What We Discovered:**
- Only solution: Track movement duration and calculate position
- Requires measuring full travel time per blind (varies 4-30+ seconds)
- Must handle:
  - Auto-stop at limits (0 or 100)
  - User-initiated stops (reverse direction)
  - Direction changes mid-movement

**Measured Travel Times:**
- Room 74, Channel 1 & 2 (Lounge Blinds): **23.15 seconds**
- Room 122 (Bedroom Blinds): ~30 seconds (estimate)

**Implementation:**
```python
# Config: rako_custom_config.yaml
blind_travel_times:
  "74_1": {up: 23.15, down: 23.15}
  "74_2": {up: 23.15, down: 23.15}
```

**Position Calculation:**
```python
position_change = (elapsed_time / travel_time) * 100
if opening:
    new_position = start_position - position_change  # 100 → 0
else:  # closing
    new_position = start_position + position_change  # 0 → 100
```

## Protocol Discoveries

### Commands Received from Rako Bridge

#### From Physical Buttons
**Modern Format (SET_SCENE 0x31):**
```
UDP: [83, 10, 0, 73, 0, 49, 1, 3, 0, 0, 0, 130]
Parsed: Room 73, Channel 0, SET_SCENE, Scene 3
```

**Legacy Format (SC1-SC4 0x03-0x06):**
```
UDP: [83, 5, 0, 73, 0, 5, 178]
Parsed: Room 73, Channel 0, SC3_LEGACY
Data: [] (NO brightness included!)
```

**Key Discovery:** Legacy scene commands **don't include brightness data** - must look up from scene configuration or use defaults.

#### From Rako Official App
```
UDP: [83, 10, 0, 73, 0, 49, 1, 3, 0, 0, 0, 130]
Parsed: Room 73, Channel 0, SET_SCENE, Scene 3, Brightness 128
```
Includes actual brightness value in data bytes.

### Blind Movement Commands

**Start Movement:**
```
FADE_UP (0x01): brightness=255 (target fully open)
FADE_DOWN (0x02): brightness=0 (target fully closed)
```

**Echoes Received:**
```
Sequence for user pressing DOWN button:
1. FADE_DOWN broadcast
2. STOP broadcast (our auto-STOP)
```

**NOT Received:**
- Completion when blind reaches limit
- Current position during movement
- Any indication movement has finished

### Level Cache Structure (Corrected)

**What Documentation Says:**
> "Page 10: 0x58 at start of EACH record"

**Reality:**
```
Byte 0: 0x58 (ONE TIME ONLY - start marker)
Byte 1-20: Record 1 (0x04 + 19 bytes data)
Byte 21-40: Record 2 (0x04 + 19 bytes data)
...
Last: 0xFF (EOF marker)
```

**Bug Found & Fixed:**
Original parser looked for 0x58 at start of every record → only parsed 1 of 60 rooms.
Fixed parser: 0x58 once, then loop through 0x04 records → now parses all 60 rooms.

## Home Assistant Integration Challenges

### Challenge 1: State Machine Conflicts

**Problem:**
HA covers have strict state machine: open/closed/opening/closing/stopped.
Publishing wrong state blocks buttons.

**What Blocks Buttons:**
```json
{"action": "opening"}  // Blocks UP and DOWN buttons (thinks still moving)
{"action": "stopped", "state": "closed"} // At position 0 - WRONG! Blocks DOWN
```

**Correct States:**
```
Position 0 (fully open/up):
  {"position": 0, "state": "open"}

Position 100 (fully closed/down):
  {"position": 100, "state": "closed"}

Partially open (e.g., 30%):
  {"position": 30, "state": "open", "action": "closing"}
```

### Challenge 2: Payload Format Requirements

**Initial Attempt (FAILED):**
```json
// Using schema: "json" - HA rejected all payloads
{"state": "ON", "brightness": 255, "action": "opening", "position": 7}
// WARNING: Payload is not supported
```

**Working Solution:**
```python
# Discovery config (NO schema: "json" for covers)
"value_template": "{% if value_json.action %}{{ value_json.action }}{% else %}open{% endif %}",
"position_template": "{{ value_json.position | default(0) }}",
"state_opening": "opening",
"state_open": "open",
...
```

### Challenge 3: Position Scale Mismatch

**Rako Protocol:**
- Brightness: 0-255
- Scenes: 1-16 with brightness 0-255

**Home Assistant Covers:**
- Position: 0-100 (percentage)
- 0 = fully open, 100 = fully closed

**Conversion:**
```python
# Rako → HA
ha_position = (255 - rako_brightness) / 2.55

# HA → Rako
rako_brightness = (100 - ha_position) * 2.55
```

## Physical Button Programming

### Custom Button Mappings

**Discovery:**
Physical buttons can be programmed to:
1. Control different rooms (cross-room control)
2. Use custom scene brightness (not standard 100%/75%/50%/25%)
3. Toggle devices in other locations

**Example:** Lounge Wall Panel
- Button 1: Scene 1 (100%)
- Button 2: Scene 2 (75%)
- Button 3: Scene 3 - **Programmed to 5%** (not default 50%!)
- Button 4: **Controls Terrace** (different room entirely!)

**Protocol Limitation:**
No API to discover custom programming. Must be manually configured.

**Solution:** Custom configuration file
```yaml
scene_brightness_overrides:
  "73_0_3": 13  # Room 73, Channel 0, Scene 3 = 5% (not default 50%)

button_mappings:
  "73_sc4":  # Button 4 on Room 73 panel
    target_room: 113  # Actually controls Terrace
    target_channel: 1
```

## Command Sequences and Timing

### Successful Blind Control Sequence

**Lowering (Closing) Blind:**
```
1. User presses DOWN in HA
2. rakomqtt sends: FADE_DOWN (0x02)
3. rakomqtt immediately sends: STOP (0x0F) [workaround]
4. Rako bridge broadcasts: FADE_DOWN status
5. rakomqtt receives echo, ignores auto-STOP echo
6. Position tracker: start_movement("closing", position=0)
7. Every 1s: Calculate position, publish update
8. After 23.15s: Auto-stop at position=100 (fully closed)
```

**Stopping Mid-Movement:**
```
1. Blind closing (position moving 0 → 50)
2. User presses UP (opposite direction)
3. rakomqtt sends: FADE_UP (reverse direction)
4. Blind physically stops
5. rakomqtt sends: STOP (auto-stop workaround)
6. Position tracker: calculate final position, mark stopped
```

### Timing Measurements

| Blind Location | Room | Channel | Full Travel Time |
|----------------|------|---------|------------------|
| Side Blinds Lounge | 74 | 1 | 23.15s |
| Centre Blinds Lounge | 74 | 2 | 23.15s |
| Bedroom 1 | 122 | 1 | ~30s (estimate) |
| Master Bedroom | 178 | 1,2 | ~30s (estimate) |

## State Propagation Rules

### Channel 0 (Room Master) Behavior

**Discovery:**
Physical buttons update **Channel 0 only**, not individual channels.

**Problem:**
If HA entities map to individual channels (Ch 1, 2, 3...), they don't update from physical buttons.

**Solution:**
Propagate Channel 0 updates to all individual channels (1-10).

```python
if channel_id == 0:
    for ch in range(1, 11):
        publish(f"rako/room/{room}/channel/{ch}/state", same_payload)
```

## Deduplication Logic

### Purpose
Prevent MQTT flooding when:
- Channel 0 aggregation creates duplicates
- Status updates repeat same state
- Multiple status broadcasts for same event

### Implementation
```python
def has_changed(new_payload):
    # Always allow movement actions through
    if new_payload.get('action') in ['opening', 'closing']:
        return True  # These are commands, not states

    # Deduplicate state fields
    for field in ['state', 'brightness', 'scene']:
        if last[field] != new[field]:
            return True
    return False
```

### Bug Fixed
Original: Compared 'action' field → blocked repeated movement commands.
Fixed: Exclude 'action' from comparison → all movement commands sent.

## Bugs Fixed During Development

### 1. Level Cache Parser (CRITICAL)
**Bug:** Only parsed 1 of 60 rooms
**Cause:** Expected 0x58 at start of EVERY record
**Reality:** 0x58 appears ONCE, then 20-byte records
**Fix:** Parse from position 1, loop through 0x04 records
**Result:** 1 → 60 rooms parsed

### 2. MQTT Light Color Modes (Breaking in HA 2025.3)
**Bug:** Lights missing `color_mode` and `supported_color_modes`
**Fix:** Added to discovery.py:
```python
"color_mode": "brightness",
"supported_color_modes": ["brightness"]
```
**Result:** 13 Rako lights now HA 2025.3 compatible

### 3. Legacy Scene Commands Unhandled
**Bug:** SC1_LEGACY through SC4_LEGACY dropped with "Unhandled command"
**Cause:** Not in `from_byte_list()` deserialization match statement
**Fix:** Added cases for all 4 legacy scene commands
**Result:** Physical buttons now update HA entities

### 4. Channel 0 → Individual Channel Propagation
**Bug:** Physical buttons only updated Channel 0, not individual lights
**Fix:** Propagate Channel 0 states to channels 1-10
**Result:** All individual light entities update from physical buttons

### 5. "source" Field in Payloads
**Bug:** `{"action": "stopped", "source": "room_aggregation"}` rejected by HA
**Cause:** Extra field in MQTT payload
**Fix:** Removed source field from published payloads
**Result:** No more "Payload is not supported" errors

### 6. Movement Command Deduplication
**Bug:** Repeated UP/DOWN commands filtered as "unchanged"
**Cause:** Deduplication logic compared 'action' field
**Fix:** Always allow 'opening'/'closing' actions through
**Result:** Direction changes and repeated commands work

## Position Tracking Implementation

### Architecture

**Components:**
1. **BlindPositionTracker** (`blind_tracker.py`) - Maintains position state
2. **Periodic Updater** (async task) - Publishes position every 1 second
3. **Custom Config** (`rako_custom_config.yaml`) - Travel time configuration

**Position Semantics:**
```
0 = Fully OPEN (blind raised/up)
50 = Half closed
100 = Fully CLOSED (blind lowered/down)
```

**State Mapping:**
```python
Position  | State    | Brightness | HA Display
----------|----------|------------|------------
0         | "open"   | 0          | Fully open
1-99      | "open"   | pos*2.55   | Partially open
100       | "closed" | 255        | Fully closed
```

### Movement Tracking Logic

**Start Movement:**
```python
1. FADE_UP/FADE_DOWN received
2. auto-STOP sent (Rako workaround)
3. auto-STOP echo ignored
4. tracker.start_movement(direction)
5. Record: start_time, start_position, direction
```

**During Movement:**
```python
Every 1 second:
1. elapsed = current_time - start_time
2. position_change = (elapsed / travel_time) * 100
3. new_position = start_pos ± position_change
4. Publish: {"position": X, "action": "opening/closing"}
```

**Auto-Stop at Limit:**
```python
if elapsed >= travel_time:
    position = 0 if opening else 100
    is_moving = False
    Publish: {"position": X, "state": "open/closed"}  # NO action field
```

### Current Issues (Work in Progress)

**Issue 1: Auto-Stop Final State Not Publishing**
- Blind reaches limit, auto-stops internally
- Periodic updater skips stopped blinds
- Final state with no "action" never published
- HA sees last "opening" state → buttons blocked

**Issue 2: State/Position Mapping Inconsistencies**
- Multiple code paths setting state differently
- Periodic updater vs status handler vs STOP handler
- Need unified state calculation function

**Issue 3: STOP Echo Handling**
- Auto-STOP echoes sometimes not filtered
- Creates conflicting state updates
- Needs comprehensive echo tracking

## Recommended Solutions

### Short Term (Working But Imperfect)
1. **Accept STOP button doesn't work** - Document that users must use opposite direction
2. **Restart HA to clear stuck states** - When buttons blocked
3. **Use Rako app for precise control** - Better than HA for now

### Medium Term (Needs Implementation)
1. **Unified state calculation function** - Single source of truth for position→state
2. **Comprehensive echo tracking** - Mark ALL auto-generated commands
3. **State reconciliation on startup** - Query bridge, set correct initial states

### Long Term (Ideal Solution)
1. **Persistent position storage** - Save across restarts
2. **Calibration mode** - Measure travel times automatically
3. **Position sensors** (hardware) - Add limit switches for real feedback
4. **Alternative control method** - Use SET_LEVEL if it works reliably

## Configuration Reference

### rako_custom_config.yaml

```yaml
# Scene brightness overrides (for custom-programmed buttons)
scene_brightness_overrides:
  "73_0_3": 13  # Room 73, Channel 0, Scene 3 = 5%
  "73_1_3": 13  # Repeat for all channels affected

# Button mappings (for cross-room control)
button_mappings:
  "73_sc4":  # Button 4 on Room 73 panel
    target_room: 113  # Redirects to Terrace
    target_channel: 1
    action: "toggle"

# Blind travel times (measured per blind)
blind_travel_times:
  "74_1": {up: 23.15, down: 23.15}  # Measured values
  "74_2": {up: 23.15, down: 23.15}
  "default": {up: 30.0, down: 30.0}  # Fallback
```

## Testing Procedures

### Measuring Blind Travel Time

```bash
# Method 1: Stopwatch
1. Ensure blind is at one limit (fully open OR fully closed)
2. Press opposite direction
3. Start stopwatch
4. Wait until blind reaches other limit and stops
5. Record time in seconds (to 2 decimal places)

# Method 2: Log Analysis
1. Enable debug mode
2. Press direction button, let blind reach limit
3. Check logs for "Blind reached limit after X.Xs"
4. Use that value in config
```

### Verifying Position Tracking

```bash
# Watch rakomqtt logs
docker logs rakomqtt --follow | grep "Calculating position"

# Expected output every second while moving:
# "Calculating position: Room 74 Ch 2, elapsed=5.23s, travel_time=23.15s, start_pos=0, direction=closing"
```

### Debugging State Issues

```bash
# Check current MQTT state
mosquitto_sub -h BROKER -t "rako/room/74/channel/2/state" -v

# Check HA entity state
# In HA Developer Tools → States → search for blind entity
# Check: state, attributes.position, attributes.current_position

# Common issues:
# - position=0, state="closed" → WRONG! Should be "open"
# - action="opening" at position=0 → Blocks buttons
# - state alternating → Multiple conflicting publishers
```

## Known Working Configurations

### Lights (Fully Working)
- ✅ Physical buttons update HA
- ✅ HA controls update physical lights
- ✅ Rako app updates HA
- ✅ Scene brightness customization works
- ✅ Cross-room button mappings work

### Blinds/Covers (Partially Working)
- ✅ UP/DOWN commands work
- ✅ Direction changes work
- ✅ Auto-STOP workaround works
- ✅ Position tracking calculates correctly
- ⚠️ Position display in HA needs fixes
- ❌ STOP button doesn't work (hardware limitation)
- ❌ State machine issues blocking buttons

## Future Improvements

### Protocol Extensions Needed
1. **Position query command** - Request current position from bridge
2. **Movement status command** - Check if blind currently moving
3. **Calibration support** - Auto-measure travel times

### rakomqtt Features Needed
1. **State reconciliation** - Fix stuck HA states automatically
2. **Position persistence** - Remember across restarts
3. **Smart STOP** - Detect when to use reverse vs ignore
4. **Unified state function** - Single source of truth

### Home Assistant Integration
1. **Cover template** - Layer on top for better control
2. **Calibration UI** - Button to measure travel times
3. **Position correction** - Manual adjustment if drift occurs

## References

- **Protocol PDF:** `/accessing-the-rako-bridge.pdf` (Official Rako documentation)
- **Code Files:**
  - `src/rako_mqtt_bridge/RakoBridge.py` - Protocol implementation
  - `src/rako_mqtt_bridge/bridge.py` - MQTT orchestration
  - `src/rako_mqtt_bridge/blind_tracker.py` - Position tracking
  - `src/rako_mqtt_bridge/discovery.py` - HA discovery config
  - `src/rako_mqtt_bridge/custom_config.py` - Configuration loader
- **Config:** `src/rako_custom_config.yaml` - Runtime configuration
- **Backups:**
  - `rakomqtt-ai-backup-20241109.tar.gz` - Before fixes (2.4GB)
  - `rakomqtt-ai-backup-after-fixes.tar.gz` - After all fixes (4.8GB)

## Version History

**v0.3.1 + Blind Fixes (2025-11-10):**
- Fixed level cache parser (1 → 60 rooms)
- Added MQTT color mode support (HA 2025.3)
- Implemented auto-STOP workaround
- Added legacy scene command support
- Channel 0 propagation to individual channels
- Scene brightness overrides
- Cross-room button mappings
- Time-based blind position tracking (WIP)

---

*This document will be updated as we discover more about Rako protocol behavior and implementation challenges.*
