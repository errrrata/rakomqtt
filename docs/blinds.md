# Blinds and curtains

This applies to rooms whose type in Rasoft is Blinds or Curtain. Channels set to "Blinds" in a room of type Lights are lights on a blind module: they appear as on/off lights. In other rooms, such as valves, they get plain open and close.

## What is sent

| Action in Home Assistant | Sent to Rako |
|---|---|
| Open | `FADE_UP`, then `STOP` |
| Close | `FADE_DOWN`, then `STOP` |
| Stop | Scene 3 |
| Set position | Open or close, then scene 3 at the right moment |

- `STOP` means "fade button released". It does not stop the motor, but without it Rako ignores the next open or close (observed November 2025).
- **Scene 3 is Rako's default stop scene for blind modules.** Tested in December 2026: it stopped a moving blind with a 23 second travel after 6 seconds. An installer can change this setting.
- A blind stays powered in one direction after it reaches the end, for about a minute by default. In that time the opposite command only switches it off, and the blind does not move. Rako calls this "Stop on Changeover"; seen on a real blind in December 2026. Wall switches behave the same way: up, then down, stops the blind, and a second press of down moves it. The estimate follows this, and assumes the default one minute for a blind that has reached the end. So when Home Assistant changes the direction, scene 3 is sent first. No pause is needed after it (tested December 2026 on a moving blind).
- For a timed move in Home Assistant, use `cover.set_cover_position` instead of open, delay, stop. The stop before a direction change would shorten the delay.
- Versions before December 2026 sent the opposite direction as Stop, which could make a blind move by itself.

## Position is an estimate

Rako never reports where a blind is. The position is calculated from how long the blind has been moving, so each blind needs its [travel time](#travel-time).

- 0 is closed and 100 is open.
- The position is unknown until the blind first runs all the way to one end. Setting a position before that makes it run to the nearest end first.
- The estimate assumes constant speed. On a real roller blind, 50% stopped slightly below half way (December 2026).
- Every full run corrects the estimate. Many short moves in a row make it drift.
- It is saved on the MQTT broker and survives a restart. If this program is restarted while moving a blind to a position, it stops the blind where it is. A blind moved while this program is stopped, or while it is restarting, is not noticed.
- Moves from wall panels and the Rako app are followed too, including scenes 2 (open), 3 (stop) and 4 (close). Scenes 2 and 4 come from Rako's documents and are not tested here.

### Travel time

This is the number of seconds from fully open to fully closed. The same time is used in both directions. Until you set it, 30 seconds is assumed.

To measure:

1. In Home Assistant, open **Settings**, then **Devices & services**, then the **Devices** tab.
2. Search for the name of the room as set in Rako, and open it.
3. Press **Measure**, followed by the name of the blind. The blind opens.
4. When it is fully open, press the button again. The blind starts to close. If you do not press, this happens by itself after a minute.
5. Press the button once more at the moment the blind is fully closed. The time is saved.

The **measurement** of the blind on the same page says what to do next, and shows the result. Presses in the first 5 seconds of closing are ignored.

Moving the blind in any other way cancels the measurement, and so does waiting more than three minutes. The old time is then kept. You can hide the button and the measurement in Home Assistant once you are done.

You can also type the seconds into the **travel time** of the blind, under **Configuration** on that page. Changes work at once, without a restart, and are saved on the MQTT broker.

With Docker you can set starting values in `CONF_blinds`, by `room/channel`. They are used only until a time has been saved on the broker, which happens at the first start:

```yaml
- CONF_blinds=@json {"default_travel_time":30,"travel_times":{"5/1":23.2,"5/2":21}}
```

A room is closed only when all its blinds are. Its position is their average.

Home Assistant shows the entities as *assumed state*, which keeps both the open and close buttons enabled even if the estimate is wrong. A press shows as opening or closing at once, although a blind that changes direction starts about half a second later. Pressing again in that time does nothing.

## History

An earlier estimator from November 2025 was reverted. It had open and closed reversed compared with Home Assistant, assumed every blind started open, and published conflicting states from several places. Notes are in [archive/blinds/](archive/blinds/).
