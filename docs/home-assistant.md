# Using it with Home Assistant

## Setup

With the Home Assistant app, follow the [guide](../DOCS.md) instead. With Docker:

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

The Rako bridge is a device too, with an "MQTT link" sensor that shows whether this program is connected.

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
- A blind's position is an estimate. Read [Blinds](blinds.md#position-is-an-estimate) before building on it.

## Wall panel buttons

Each room has a **Wall panel** event entity, for use as an automation trigger:

| Button | Events |
|---|---|
| Scene 1-4, and others the room has | `scene_1_single`, `scene_1_double`, `scene_1_triple` |
| Off | `off_single`, `off_double`, `off_triple` |
| Raise, lower | `raise_single`, `raise_double`, `raise_triple`, `raise_hold`, and the same for `lower` |

- Rako still does its own action on every click, so a double press of "scene 3" also sets scene 3.
- Clicks are reported 0.7 seconds after the last one, to see whether another follows. Four or more count as triple, with the real number in `clicks`.
- Holding a scene button cannot be detected, and may store a new scene in Rako.
- Rako does not say which panel was used, only the room and channel.

## Google Home

With Home Assistant Cloud or your own Google Assistant setup:

1. Share the blinds: **Settings > Voice assistants > Expose**, and turn on Google Assistant for each blind.
2. Say "Hey Google, sync my devices". This is needed after new blinds are shared, and after updating from a version before December 2026, because blinds gained a position.
3. Try "close the lounge blinds" and "set the lounge blinds to 50 percent".

Share either the "(All)" entity or the single blinds of a room, not both, or Google may ask which one you mean. Do not share relays that only look like blinds, such as valves.

## Remove an old entity

Open the device in Home Assistant, select **Remove device** in the menu with the three dots, and restart this program. What still exists in Rako comes back.

By hand: discovery messages are retained on the broker, so an entity that no longer exists comes back after a restart. Clear it with an empty retained message, using the old entity type:

```bash
mosquitto_pub -h BROKER -u USER -P PASSWORD -r -n \
  -t homeassistant/cover/rako_room_5_channel_1/config
```

## The other Rako integration

[hacs_rako](https://github.com/SimonLeigh/hacs_rako) is a separate custom integration that talks to Rako directly. If you used it before, its devices can remain in Home Assistant while disabled. Delete that integration to remove them. Running both gives you duplicate entities.
