# Rako MQTT Bridge

Connects a Rako lighting bridge to Home Assistant over MQTT. Rooms and channels appear in Home Assistant automatically, and changes made at wall panels or in the Rako app are reported back.

It runs as a single Docker container next to your MQTT broker.

## What works

| Feature | Status |
|---|---|
| Lights: on, off, brightness | Works |
| Switches: on, off | Works |
| Updates from wall panels and the Rako app | Works for on/off, levels and scenes 1-4 |
| Blinds: open, close | Commands work |
| Blinds: state and position in Home Assistant | **Does not work**: the state stays unknown |
| Blinds: stop | Sends a reverse command, see [Blinds](docs/blinds.md) |
| Rako scenes over MQTT | Not supported |
| Reconnecting after an MQTT broker restart | **Incomplete**: restart this container too |
| Home Assistant add-on | Not working as packaged, use Docker |

Read [Known issues](docs/known-issues.md) before relying on it.

## Requirements

- A Rako bridge with its configuration uploaded from Rasoft. Tested with a WA-Bridge on firmware 2.5.0.
- An MQTT broker, and the Home Assistant MQTT integration connected to it.
- Docker with Compose, on the same network as the Rako bridge.

## Quick start

```bash
git clone https://github.com/errrrata/rakomqtt.git
cd rakomqtt
cp .env.example .env      # then edit it
docker compose up -d --build
docker compose logs -f
```

To add it to a compose file you already have, copy the snippet in [Installation](docs/installation.md#add-it-to-an-existing-compose-file).

## Documentation

- [Installation and configuration](docs/installation.md)
- [Using it with Home Assistant](docs/home-assistant.md)
- [Blinds and curtains](docs/blinds.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Known issues](docs/known-issues.md)
- [MQTT topics and payloads](docs/mqtt.md)
- [Rako protocol](docs/protocol.md)
- [Architecture and development](docs/development.md)
- [Official Rako documents](docs/vendor/README.md)

## Credits

Derived from [marengaz/rakomqtt](https://github.com/marengaz/rakomqtt). Not affiliated with Rako Controls.
