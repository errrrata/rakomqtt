# Blind Position Tracking Implementation Attempt - 2025-11-12

## Status: REVERTED - Returned to working baseline

**Backup of WIP:** `rakomqtt-ai-backup-position-tracking-wip-20251112.tar.gz`

## What We Tried to Implement

Unified position tracking system for Rako blinds with:
1. Single source of truth function for state calculation
2. Time-based position estimation (0-100 scale)
3. Auto-stop at limits after travel time elapsed
4. Clean state publishing (no "action" field when stopped)

## Why It Failed

### Root Cause: Home Assistant Cover Entity State Machine Incompatibility

The HA cover entity requires very specific state field values and payload formats that conflicted with our implementation:

#### Issue 1: State Field Values (ON/OFF vs open/closed)
- **Discovery template expected:** `state: "ON"` or `state: "OFF"` (like lights)
- **Our unified function initially published:** `state: "open"` or `state: "closed"`
- **Result:** Template always fell to `else` clause, HA thought blind was always "closed"
- **Fix attempted:** Changed to ON/OFF
- **Outcome:** Still didn't work, buttons remained disabled

#### Issue 2: Position Scale Confusion
- **HA Configuration:** `position_open: 100`, `position_closed: 0`
- **Our implementation:** `position: 0` = fully open, `position: 100` = fully closed
- **Mismatch:** We had it backwards from what HA expected
- **Result:** HA may have been confused about actual blind state

#### Issue 3: Commands Not Reaching rakomqtt
- **Symptom:** User pressed UP button in HA, nothing appeared in rakomqtt logs
- **Likely cause:** HA cover entity in invalid state, rejecting/not sending commands
- **Unable to diagnose:** Didn't get HA entity state details before reverting

## What Worked

✅ **Unified state calculation function** - Clean design, single source of truth
✅ **Position calculation** - Math was correct (time-based estimation)
✅ **Auto-stop detection** - Correctly detected when travel time exceeded
✅ **Deduplication fix** - Detecting "action" field removal was the right approach
✅ **Channel manager enhancement** - Logic to allow state changes when action cleared

## What Didn't Work

❌ **HA button availability** - Buttons stayed disabled or only OPEN+STOP available
❌ **Command flow** - HA wasn't sending commands to rakomqtt
❌ **State synchronization** - Mismatch between our state and what HA expected
❌ **Discovery configuration** - Template and position scales incompatible

## Key Lessons Learned

### 1. HA Cover Entity is Finicky
The MQTT cover entity has strict requirements:
- State field values must match what templates expect
- Position scale must align with `position_open`/`position_closed` config
- Invalid state can cause entity to stop sending commands
- Button availability is controlled by combination of state+position+action

### 2. Incremental Testing Is Critical
**What we should have done:**
1. Start with minimal changes to discovery config only
2. Test button availability with manual MQTT messages
3. Verify HA entity state in Developer Tools
4. Add position tracking only after discovery works
5. Add auto-stop only after position display works

**What we did instead:**
- Changed everything at once (discovery + position tracking + auto-stop + unified state)
- Didn't test intermediate states
- Couldn't isolate which change broke it

### 3. HA Entity State Must Be Monitored
We didn't check:
- What HA Developer Tools showed for entity state
- What `supported_features` the entity had
- Whether HA was seeing valid state transitions
- Error messages in HA logs about the cover entity

### 4. Retained MQTT State Causes Issues
After container restarts:
- Old retained messages persist on broker
- HA continues using stale state
- Position tracker loses state (not persistent)
- Mismatch between tracker state and published state causes problems

## What We Need for Next Attempt

### Required Preparation

1. **HA Cover Documentation Review**
   - Read HA MQTT cover documentation thoroughly
   - Understand exact state machine requirements
   - Map out all state transitions needed
   - Document button availability logic

2. **Test Environment Setup**
   - Create test script to publish MQTT messages
   - Monitor HA entity state in real-time
   - Set up HA logs filtering for cover entities
   - Clear retained messages between tests

3. **Incremental Implementation Plan**
   - Phase 1: Fix discovery config only (no position tracking)
   - Phase 2: Add position field (static value for testing)
   - Phase 3: Add time-based position calculation
   - Phase 4: Add auto-stop logic
   - Phase 5: Add state persistence

### Discovery Configuration To Research

```yaml
# Need to determine correct values for:
position_open: ???      # 0 or 100?
position_closed: ???    # 100 or 0?
value_template: ???     # How to handle state + action correctly?
state_topic vs position_topic: ??? # Same or different?
```

### State Machine To Document

```
Need to map out all valid transitions:
- position=0, state=?, action=? → buttons available: ?
- position=100, state=?, action=? → buttons available: ?
- position=50, state=?, action=? → buttons available: ?
- action="opening" → buttons available: ?
- action="closing" → buttons available: ?
- action absent → buttons available: ?
```

## Code That Worked (Save for Next Attempt)

### Unified State Function (Good Design)
Location: `blind_tracker.py:180-217`

The concept of a single source of truth for state calculation is correct. The function just needs to output the exact format HA expects.

### Deduplication Fix (Correct Logic)
Location: `channel_manager.py:29-32`

```python
# CRITICAL: If 'action' field is REMOVED (blind stopped), this is a state change
if self.last_payload.get('action') and 'action' not in new_payload:
    return True  # Action cleared - blind stopped
```

This logic is sound and should be kept for next attempt.

### Auto-STOP Workaround (Still Required)
Location: `bridge.py:358-379`

The auto-STOP after every FADE command is required per Rako hardware behavior. Don't remove this.

## Recommended Next Steps (When Ready)

1. **Research Phase** (before any coding)
   - Study HA MQTT cover integration source code
   - Test manually with mosquitto_pub
   - Document exact payload formats that work

2. **Minimal Test** (discovery only)
   - Modify discovery.py configuration
   - Don't touch position tracking
   - Verify buttons work with static state

3. **Incremental Addition**
   - Add one feature at a time
   - Test thoroughly after each addition
   - Document what works/breaks

4. **User Acceptance**
   - Get user to test after each phase
   - Don't proceed to next phase if current doesn't work
   - Easy rollback with git branches

## Files Changed in This Attempt

Modified:
- `src/rako_mqtt_bridge/blind_tracker.py` - Added unified state function
- `src/rako_mqtt_bridge/bridge.py` - Integrated position tracker
- `src/rako_mqtt_bridge/channel_manager.py` - Fixed deduplication

These changes are preserved in: `rakomqtt-ai-backup-position-tracking-wip-20251112.tar.gz`

## Current State (After Revert)

- ✅ Restored to: `rakomqtt-ai-backup-after-fixes.tar.gz` (from 2025-11-09)
- ✅ Container rebuilt and running
- ⏳ Buttons should work (needs user testing)
- ✅ All position tracking code backed up for future reference

## Conclusion

This was a valuable learning experience. The main takeaway: **HA cover entities are complex and require careful incremental testing**. We tried to do too much at once without understanding the exact requirements.

The good news: We have working code backed up, and we learned exactly what NOT to do next time. When we're ready to try again, we'll take a much more methodical approach.
