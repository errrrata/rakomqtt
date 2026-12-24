# TODO: Complete Blind Position Tracking Implementation

**Status:** Partially Working (60% complete)
**Priority:** Medium (Blinds work, but position/state display needs fixes)
**Complexity:** High (State machine interactions complex)

## What's Working ✅

1. **Position Calculation** - Accurately calculates position based on time
2. **Auto-STOP Workaround** - Direction changes work without manual STOP
3. **Travel Time Configuration** - Custom config per blind working
4. **Periodic Updates** - Position published every 1 second while moving
5. **Auto-Stop at Limits** - Correctly stops at 0 or 100 after travel time
6. **Basic Movement** - UP/DOWN buttons work in HA

## What's Broken ❌

### Critical Issues

**1. HA Button Availability**
- **Problem:** Buttons get disabled and stay disabled
- **Symptom:** Can't press UP or DOWN after blind reaches limit
- **Root Cause:** Final state still has `"action": "opening"` instead of clean state
- **Location:** `bridge.py` line 495-535 (periodic updater)
- **Fix Needed:** Ensure final state published WITHOUT action field

**2. Position→State Mapping Inconsistent**
- **Problem:** State shows "closed" when position is 0 (should be "open")
- **Locations:** Multiple code paths set state differently:
  - Status update handler (line 443-452)
  - Periodic updater (line 505-524)
  - STOP handler (different logic)
- **Fix Needed:** Single unified function for position→state conversion

**3. Conflicting State Updates**
- **Problem:** Multiple publishers send different states simultaneously
- **Evidence:** Logs show alternating "opening" → "stopped" every second
- **Causes:**
  - Periodic updater publishes every 1s
  - Status update handler publishes on UDP messages
  - STOP echoes sometimes not fully filtered
- **Fix Needed:** Coordinate between publishers, eliminate conflicts

## Implementation Plan

### Phase 1: Fix State Machine (HIGH PRIORITY)

**Task 1.1: Create Unified State Calculation Function**
```python
# New function in blind_tracker.py
def get_cover_state_for_ha(position: int, is_moving: bool, direction: str) -> dict:
    """Single source of truth for cover state."""
    if is_moving:
        return {
            "position": position,
            "action": direction,  # "opening" or "closing"
            "state": "open" if position < 100 else "closed"
        }
    else:
        # Stopped - NO action field
        return {
            "position": position,
            "state": "open" if position == 0 else ("closed" if position == 100 else "open")
        }
```

**Task 1.2: Use Unified Function Everywhere**
- [ ] Periodic updater (bridge.py:495-535)
- [ ] Status update handler (bridge.py:418-452)
- [ ] STOP handler (bridge.py:426-452)
- [ ] Remove all inline state calculation logic

**Task 1.3: Eliminate Redundant Publishers**
- [ ] Option A: Only periodic updater publishes position (simplest)
- [ ] Option B: Status handler only for initial state, periodic for updates
- [ ] Choose one authoritative publisher for position

### Phase 2: Fix Auto-Stop Echo Handling (MEDIUM PRIORITY)

**Task 2.1: Comprehensive Echo Tracking**
```python
# Track ALL auto-generated commands
class CommandTracker:
    def __init__(self):
        self.auto_commands = {}  # channel_key: [list of command timestamps]

    def mark_auto_command(self, room, channel, command):
        # Add to tracking with timestamp

    def is_auto_echo(self, room, channel, command):
        # Check if this matches a recent auto-command
        # Remove if matched (consume once)
```

**Task 2.2: Filter All Auto-Echoes**
- [ ] Auto-STOP after FADE
- [ ] Reverse direction from user STOP (if reimplemented)
- [ ] Any other generated commands

### Phase 3: STOP Button Support (LOW PRIORITY - OPTIONAL)

**Background:**
Rako blinds don't support STOP natively. Requires sending reverse direction.

**Options:**

**Option A: Keep Current (Simplest)**
- Document that STOP doesn't work
- Users press opposite direction to stop
- Avoids complexity of reverse direction loops

**Option B: Implement Smart STOP (Complex)**
```python
# When user presses STOP:
1. Calculate current position
2. Send brief reverse direction pulse (100ms?)
3. Track that this reverse is not real movement
4. Ignore reverse echo for position tracking
5. Publish stopped state with calculated position
```

**Challenges:**
- Reverse direction echo starts new movement tracking
- Creates loops if not handled perfectly
- Timing sensitive (how long to reverse?)
- Multiple failure modes

**Recommendation:** Defer to Phase 4, keep simple for now

### Phase 4: Advanced Features (FUTURE)

**Task 4.1: Position Persistence**
- Save blind positions to file
- Restore on rakomqtt restart
- Prevents reset to 0 after container restart

**Task 4.2: Calibration UI**
- HA service to start calibration
- Move blind full range, auto-measure time
- Update config automatically

**Task 4.3: Position Correction**
- HA service to set current position manually
- User can correct drift: "Blind is actually at 75%, not 50%"

**Task 4.4: SET_LEVEL Investigation**
- Test if SET_LEVEL (0x34) works for blinds
- Past attempts caused erratic behavior
- If fixable, would enable direct position setting

## Testing Protocol

### Before Making Changes

```bash
# 1. Create backup
cd /home/bad/docker/all/build
tar -czf rakomqtt-ai-backup-$(date +%Y%m%d-%H%M).tar.gz rakomqtt-ai/

# 2. Document current behavior
# Record video of HA showing button states
# Capture logs showing position values

# 3. Enable debug mode

# 4. Make ONE change at a time

# 5. Test thoroughly before next change
```

### Test Cases for Blind Position

**Test 1: Full Open → Full Close**
```
1. Ensure blind at position 0 (fully open)
2. Press CLOSE/DOWN
3. Wait full 23.15 seconds
4. Verify: position reaches 100, state shows "closed"
5. Verify: OPEN button available, CLOSE disabled
```

**Test 2: Partial Movement**
```
1. Start from position 0
2. Press CLOSE, wait ~7 seconds
3. Press OPEN (to stop via reverse)
4. Verify: position shows ~30%
5. Verify: Both OPEN and CLOSE buttons available
6. Press CLOSE again
7. Verify: Position continues from ~30% toward 100
```

**Test 3: Direction Change**
```
1. Start closing from 0
2. At position ~50, press OPEN
3. Verify: Starts opening from 50
4. Verify: Position decreases toward 0
5. Verify: No stuck states, buttons respond
```

**Test 4: Physical Button → HA Sync**
```
1. Press physical button to move blind
2. Verify: HA position updates in real-time
3. Verify: HA state matches blind state
4. Verify: All buttons available when stopped
```

## Debug Log Analysis

### What to Look For

**Good Position Tracking:**
```
Started blind tracking: Room 74 Ch 2 closing from pos 0
Calculating position: ... elapsed=5.23s, start_pos=0, direction=closing
Calculating position: ... elapsed=10.45s, ...
Blind reached limit after 23.4s, auto-stopped at 100
Publishing to topic: {"position": 100, "state": "closed"}  # NO action
```

**Bad Signs:**
```
# Position stuck at 0
Calculating position: ... position=0
Calculating position: ... position=0

# Wrong state for position
{"position": 0, "state": "closed"}  # WRONG! 0 = open

# Action never clears
{"position": 0, "action": "opening"}  # Blocks buttons

# Conflicting updates
{"action": "opening"}
{"action": "stopped"}
{"action": "opening"}  # Alternating every second
```

## Code Locations

**Key Files:**
- `src/rako_mqtt_bridge/bridge.py` - Main orchestration
  - Lines 333-410: MQTT command handling (STOP button logic)
  - Lines 418-452: Status update handling (position tracking integration)
  - Lines 487-539: Periodic blind position updater

- `src/rako_mqtt_bridge/blind_tracker.py` - Position tracking
  - Lines 46-92: Position calculation with auto-stop
  - Lines 95-120: Movement start/stop methods

- `src/rako_mqtt_bridge/discovery.py` - HA discovery config
  - Lines 76-96: Cover/blind discovery configuration

- `src/rako_mqtt_bridge/custom_config.py` - Config loader
  - Lines 60-74: Blind travel time lookup

**Config File:**
- `src/rako_custom_config.yaml` - Runtime configuration

## Next Steps

**Immediate (Fix Blocking Issues):**
1. Fix state calculation to use position consistently
2. Ensure final state published without action
3. Test with Room 74 blinds to verify buttons work

**Short Term (Improve Reliability):**
1. Unified state calculation function
2. Eliminate conflicting publishers
3. Comprehensive testing with multiple blinds

**Long Term (Full Solution):**
1. Position persistence
2. Calibration automation
3. Consider hardware position sensors

## Success Criteria

**Minimum Viable:**
- [ ] Blind moves up/down from HA
- [ ] Position updates during movement
- [ ] Position accurate within ±5%
- [ ] Buttons available when blind stopped
- [ ] No restart required to fix stuck states

**Ideal:**
- [ ] Position accurate within ±2%
- [ ] STOP button works (if solvable)
- [ ] Position persists across restarts
- [ ] Auto-calibration available
- [ ] Zero manual intervention needed

---

**Last Updated:** 2025-11-10
**Next Review:** After Phase 1 completion
