# Rako MQTT Bridge

Connects a Rako lighting bridge to Home Assistant over MQTT. Rooms and channels appear in Home Assistant automatically, and changes made at wall panels or in the Rako app are reported back.

It runs as a single Docker container next to your MQTT broker.

## What works

| Feature | Status |
|---|---|
| Lights: on, off, brightness | Works |
| Switches: on, off | Works |
| Updates from wall panels and the Rako app | Works |
| Blinds: open, close, stop | Works |
| Blinds: position | Estimated from travel time, see [Blinds](docs/blinds.md) |
| Rako scenes over MQTT | Works |
| Reconnecting after an MQTT broker restart | Works |
| Home Assistant app (add-on) | Works, tested on a Supervised installation |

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
docker compose up -d
docker compose logs -f
```

To install it as a Home Assistant app instead, see [Installation](docs/installation.md#home-assistant-app).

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

## License and credits

[MIT](LICENSE). This project started as a fork of [marengaz/rakomqtt](https://github.com/marengaz/rakomqtt) by Ben Marengo and has since been rewritten. A small part of the original message decoding remains.

This is an unofficial project, not affiliated with or endorsed by Rako Controls.
