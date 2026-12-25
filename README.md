# Rako MQTT Bridge

Connects a Rako lighting bridge to Home Assistant over MQTT. Rooms and channels appear in Home Assistant automatically, and changes made at wall panels or in the Rako app are reported back.

It runs as a Home Assistant app, or as a single Docker container next to your MQTT broker.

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
- Home Assistant OS or Supervised for the app, or Docker with Compose. Either must be on the same network as the Rako bridge.

## Install as a Home Assistant app

[![Add this app repository to your Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ferrrrata%2Frakomqtt)

1. Click the button and add the repository.
2. In the app store, install **Rako MQTT Bridge**.
3. Set the address of your Rako bridge under **Configuration**, then start the app.

Details are in [Installation](docs/installation.md#home-assistant-app).

## Install with Docker

```bash
git clone https://github.com/errrrata/rakomqtt.git
cd rakomqtt
cp .env.example .env      # then edit it
docker compose up -d
docker compose logs -f
```

To add it to a compose file you already have, copy the snippet in [Installation](docs/installation.md#add-it-to-an-existing-compose-file).

## Other Rako bridges

Tested only with a WA-Bridge. If you have another one, or something Rako that does not work, please [send a report](docs/report.md). It takes a few minutes.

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
