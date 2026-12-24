# MQTT topics and payloads

`R` is the room number and `C` the channel. Channel 0 is the whole room.

## Commands (subscribed)

| Topic | Payload |
|---|---|
| `rako/room/R/channel/C/set` | JSON, below |
| `rako/room/R/channel/C/command` | `OPEN`, `CLOSE` or `STOP` |

Fields for `/set`:

| Field | Values | Notes |
|---|---|---|
| `state` | `ON`, `OFF` | `ON` without `brightness` means 255 |
| `brightness` | 0-255 | |
| `transition` | whole seconds | Accepted, but does not set a fade time |

```json
{"state": "ON", "brightness": 128}
```

Unknown fields, including `scene`, cause the whole message to be rejected. **Do not send `position` or `percentage`**: they pass validation but turn the channel off.

## State (published, retained)

| Topic | Content |
|---|---|
| `rako/bridge/status` | `online` every 60 seconds, or `offline` |
| `rako/room/R/channel/C/state` | JSON state |
| `rako/room/R/channel/C/scene/S/level` | Stored level for scenes 1-4, not the current level |
| `homeassistant/<type>/rako_room_R_channel_C/config` | Home Assistant discovery, sent at startup |
| `homeassistant/device/rako_bridge/config` | Information about the Rako bridge |

State examples:

| Event | Payload |
|---|---|
| Level or scene | `{"state": "ON", "brightness": 192}` |
| Off | `{"state": "OFF", "brightness": 0}` |
| Fade up / down | `{"state": "ON", "brightness": 255, "action": "opening"}` / `{"state": "ON", "brightness": 0, "action": "closing"}` |
| Stop | `{"action": "stopped"}` |

These are sent for lights and blinds alike.

## Channel 0

A change on channel 0 is copied to channels 1-10 of that room, whether or not they exist. In the other direction, a change on one channel can update channel 0 with the brightest channel's level.
