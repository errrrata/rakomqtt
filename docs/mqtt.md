# MQTT topics and payloads

`R` is the room number and `C` the channel. Channel 0 is the whole room.

## Commands (subscribed)

| Topic | Payload |
|---|---|
| `rako/room/R/channel/C/set` | JSON, below |
| `rako/room/R/channel/C/command` | `OPEN`, `CLOSE` or `STOP` |
| `rako/room/R/channel/C/position` | 0-100, blinds only |
| `rako/room/R/channel/C/travel_time/set` | Seconds from open to closed, blinds only. The current value is on `.../travel_time`, retained |
| `rako/room/R/channel/C/measure` | Anything. Starts or continues [measuring the travel time](blinds.md#travel-time), blinds only. Progress is on `.../measurement`, as text |

Fields for `/set`:

| Field | Values | Notes |
|---|---|---|
| `state` | `ON`, `OFF` | `ON` without `brightness` means 255 |
| `brightness` | 0-255 | |
| `scene` | 0-16 | 0 is off. Used instead of the other fields |
| `transition` | whole seconds | Accepted, but does not set a fade time |

```json
{"state": "ON", "brightness": 128}
```

Unknown fields, including `position`, cause the whole message to be rejected.

## State (published, retained)

| Topic | Content |
|---|---|
| `rako/bridge/status` | `online` every 60 seconds, or `offline` |
| `rako/room/R/channel/C/state` | JSON state |
| `rako/room/R/channel/C/scene/S/level` | Stored level for scenes 1-4, not the current level |
| `homeassistant/<type>/rako_room_R_channel_C/config` | Home Assistant discovery, sent at startup |
| `homeassistant/device/rako_bridge/config` | The Rako bridge device and its connection sensor |

Blinds publish `{"cover": "opening", "position": 40}`, where `cover` is `opening`, `closing`, `open` or `closed`. `position` is left out while unknown.

State examples for everything else:

| Event | Payload |
|---|---|
| Level | `{"state": "ON", "brightness": 192}` |
| Scene | `{"state": "ON", "brightness": 200, "scene": 2}`, with the level set in Rako for that channel |
| Off | `{"state": "OFF", "brightness": 0}` |
| Fade up | `{"state": "ON", "brightness": 255, "action": "opening", "cover": "opening"}` |
| Fade down | `{"state": "ON", "brightness": 0, "action": "closing", "cover": "closing"}` |
| Stop | The previous state with `"action": "stopped"`; `cover` becomes `open` or `closed`. Not sent if no state is known yet |

`cover` is used by channels set up as blinds in other rooms. Lights ignore it.

## Wall panels

`rako/room/R/button` gets a message for each press, not retained:

```json
{"event_type": "scene_3_double", "channel": 0, "clicks": 2}
{"event_type": "raise_hold", "channel": 0, "seconds": 2.1}
```

`rako/bridge/scenes` holds the last scene of each room, used after a restart.

## Channel 0

A message for channel 0 is applied to every channel in the room. Channel 0 itself is on if any channel is on, with the highest brightness, and off when every channel is known to be off.
