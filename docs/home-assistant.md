# Using it with Home Assistant

## Setup

1. Connect Home Assistant's **MQTT** integration to the same broker as this bridge, with discovery on (the default prefix is `homeassistant`).
2. Start the container. Devices appear under **Settings > Devices & services > MQTT**.
3. Assign areas yourself. The bridge does not suggest them.

No YAML is needed in Home Assistant.

## What you get

Each Rako room becomes a device. Each channel becomes an entity, plus one named "*Room* (All)" for channel 0, which controls the whole room.

| Type in Rasoft | Home Assistant entity |
|---|---|
| Lights, Slider | `light` with brightness |
| Switch | `switch` |
| Blinds | `cover` |
| Default (channel) | Same as its room |
| Anything else, including Curtain | `switch` |

The type comes from the Rako configuration, not from the hardware. A light set to "Blinds" in Rasoft appears as a cover. Correct it in Rasoft, upload to the bridge, restart the container, then remove the old entity as described below.

Unique IDs are `rako_room_<room>_channel_<channel>`. Entity IDs are chosen by Home Assistant from the names, so look them up rather than guessing.

## Automations

Use the normal actions:

```yaml
- alias: Hall light on at sunset
  triggers:
    - trigger: sun
      event: sunset
  actions:
    - action: light.turn_on
      target:
        entity_id: light.entrance_hall_ceiling_spots
      data:
        brightness: 180
```

- `transition` does not select a fade time. See [Protocol](protocol.md#fade-rates).
- `cover.stop_cover` normally sends the **opposite direction**, not a plain stop. Read [Blinds](blinds.md) before using it.
- Do not use a cover's state as a condition. It stays `unknown`.
- `cover.set_cover_position` does nothing.

## If the MQTT broker restarts

Restart `rakomqtt` afterwards. Until then Home Assistant shows entities as available, but commands are lost. See [Known issues](known-issues.md#commands-are-lost-after-a-broker-restart).

## Remove an old entity

Discovery messages are retained on the broker, so an entity that no longer exists comes back after a restart. Clear it with an empty retained message, using the old entity type:

```bash
mosquitto_pub -h BROKER -u USER -P PASSWORD -r -n \
  -t homeassistant/cover/rako_room_5_channel_1/config
```

## The other Rako integration

[hacs_rako](https://github.com/SimonLeigh/hacs_rako) is a separate custom integration that talks to Rako directly. If you used it before, its devices can remain in Home Assistant while disabled. Delete that integration to remove them. Running both gives you duplicate entities.
