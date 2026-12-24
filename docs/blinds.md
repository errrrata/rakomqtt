# Blinds and curtains

## Current behaviour

| Action in Home Assistant | What the bridge sends |
|---|---|
| Open | `FADE_UP`, then `STOP` |
| Close | `FADE_DOWN`, then `STOP` |
| Stop, after an open or close from Home Assistant | The **opposite** `FADE`, then `STOP` |
| Stop, otherwise | `STOP` |

### State

The Rako bridge does not say where a blind is, only which way it was told to go:

| Last message | State in Home Assistant |
|---|---|
| Up, button held | `opening` |
| Up, then released | `open` |
| Down, button held | `closing` |
| Down, then released | `closed` |
| Scene or level | Not changed |

So the state is a best guess:

- A blind stopped part way down still shows `closed`.
- Stop sends the opposite direction, so stopping a blind on its way up shows `closed`.
- The state changes when the command is sent, not when the blind arrives.
- After an update from an older version it is `unknown` until the blind first moves.

Entities are marked as *assumed state*, which keeps both the open and close buttons enabled. There is no position slider.

The extra `STOP` after each move is deliberate. In testing in November 2025, repeated or reversed commands were ignored without it.

## Why STOP does not stop the motor

Earlier notes concluded that Rako blinds cannot be stopped. Rako's documents suggest another explanation:

- `STOP` (command 15) means "the fade button was released".
- The blind modules have a setting for fade buttons. With *latching* action, the motor keeps running after the button is released until its timeout. With *momentary* action it stops on release. With *no action*, fades are ignored.
- The documented way to stop a blind is **scene 3**. The defaults are:

| Scene | Blind |
|---|---|
| 2 | Open |
| 3 | Stop |
| 4 | Close |

Sources: Rako's hub guide (room type table), blind application sheet and older RACUB manual, linked in [vendor/](vendor/README.md). The hub guide says to use the scenes when press and release events are not available, which is the case here.

**This has not been tested on real blinds with this project.** An installer can change the scene settings. The bridge cannot send scenes yet.

### Test it

Watch the blind while doing this. Replace the address, room and channel:

```bash
B=http://RAKO_BRIDGE/rako.cgi
curl "$B?room=5&ch=1&sc=4"; sleep 5; curl "$B?room=5&ch=1&sc=3"
```

If the blind starts closing and then stops, scenes work and should replace the current method.

## Position

The Rako bridge does not report blind positions. The level cache holds scene presets, not live values. A position could only be estimated from travel time.

An attempt at that in November 2025 was reverted. Its code is not in this repository. Notes are in [archive/blinds/](archive/blinds/). One lesson worth keeping: get open, closed and stop right first, and test each step in Home Assistant before adding position.
