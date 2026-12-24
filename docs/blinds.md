# Blinds and curtains

This applies to rooms whose type in Rasoft is Blinds or Curtain. Channels set to "Blinds" in other rooms, such as garden lights or valves, only get plain open and close.

## What is sent

| Action in Home Assistant | Sent to Rako |
|---|---|
| Open | `FADE_UP`, then `STOP` |
| Close | `FADE_DOWN`, then `STOP` |
| Stop | Scene 3 |
| Set position | Open or close, then scene 3 at the right moment |

- `STOP` means "fade button released". It does not stop the motor, but without it Rako ignores the next open or close (observed November 2025).
- **Scene 3 is Rako's default stop scene for blind modules.** Tested in December 2026: it stopped a moving blind with a 23 second travel after 6 seconds. An installer can change this setting.
- A blind stays powered in one direction after it reaches the end, for about a minute by default. In that time the opposite command only switches it off, and the blind does not move. Rako calls this "Stop on Changeover"; seen on a real blind in December 2026. Wall switches behave the same way: up, then down, stops the blind, and a second press of down moves it. The estimate follows this, and assumes the default one minute for a blind that has reached the end. So when Home Assistant changes the direction, scene 3 is sent first, followed by a one second pause.
- A move sent straight after scene 3 works without a pause when the blind was already stopped (tested December 2026).
- For a timed move in Home Assistant, use `cover.set_cover_position` instead of open, delay, stop. The pause before a direction change would shorten the delay.
- Versions before December 2026 sent the opposite direction as Stop, which could make a blind move by itself.

## Position is an estimate

Rako never reports where a blind is. The position is calculated from how long the blind has been moving, so set the travel time of each blind:

```yaml
- CONF_blinds=@json {"default_travel_time":30,"travel_times":{"74/1":23.15,"74/2":23.15}}
```

The key is `room/channel`, the value is seconds from fully open to fully closed. To measure it, time a full run from one end to the other. The same time is used in both directions.

- 0 is closed and 100 is open.
- The position is unknown until the blind first runs all the way to one end. Setting a position before that makes it run to the nearest end first.
- The estimate assumes constant speed. On a real roller blind, 50% stopped slightly below half way (December 2026).
- Every full run corrects the estimate. Many short moves in a row make it drift.
- It is saved on the MQTT broker and survives a restart. If this program is restarted while moving a blind to a position, it stops the blind where it is. A blind moved while this program is stopped, or while it is restarting, is not noticed.
- Moves from wall panels and the Rako app are followed too, including scenes 2 (open), 3 (stop) and 4 (close). Scenes 2 and 4 come from Rako's documents and are not tested here.

A room is closed only when all its blinds are. Its position is their average.

Home Assistant shows the entities as *assumed state*, which keeps both the open and close buttons enabled even if the estimate is wrong. A press shows as opening or closing at once, although a blind that changes direction starts more than a second later. Pressing again in that time does nothing.

## History

An earlier estimator from November 2025 was reverted. It had open and closed reversed compared with Home Assistant, assumed every blind started open, and published conflicting states from several places. Notes are in [archive/blinds/](archive/blinds/).
