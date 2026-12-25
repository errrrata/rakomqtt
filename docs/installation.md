# Installation and configuration

## Stand-alone

```bash
cp .env.example .env      # set MQTT_HOST, MQTT_USER, MQTT_PASSWORD, RAKO_BRIDGE_HOST
docker compose up -d
```

This downloads the published image, for 64-bit PCs and 64-bit ARM such as a Raspberry Pi. The ARM image is untested. To build it yourself, see [Development](development.md).

Compose refuses to start if `MQTT_HOST` or `RAKO_BRIDGE_HOST` is missing.

## Add it to an existing compose file

Put the variables in the `.env` file next to your compose file.

```yaml
services:
  rakomqtt:
    image: ghcr.io/errrrata/rakomqtt:latest
    container_name: rakomqtt
    restart: unless-stopped
    network_mode: host
    cpus: 1
    mem_limit: 256m
    environment:
      - CONF_debug=${DEBUG:-false}
      - CONF_mqtt=@json {"broker":"${MQTT_HOST:?set MQTT_HOST}","port":${MQTT_PORT:-1883},"username":"${MQTT_USER:-}","password":"${MQTT_PASSWORD:-}"}
      - CONF_rakoData=@json {"bridge_host":"${RAKO_BRIDGE_HOST:?set RAKO_BRIDGE_HOST}"}
      # Seconds from fully open to fully closed, by "room/channel"
      - CONF_blinds=@json {"default_travel_time":30,"travel_times":{}}
      - TZ=${TZ:-UTC}
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
```

Notes:

- **Host networking is needed** because the Rako bridge announces changes by UDP broadcast on port 9761. Only one program on the host should listen there.
- **The healthcheck is in the image.** It reports "unhealthy" after about five minutes without a connection to the MQTT broker. Remove any `healthcheck` block that uses `pgrep`, which the image does not have.
- **Quotes and backslashes** in the MQTT password break the JSON. Avoid them.
- `TZ` only affects log timestamps.

## Settings

| Variable | Required | Meaning |
|---|---|---|
| `CONF_mqtt` | yes | `@json` object with `broker`, `port`, `username`, `password` |
| `CONF_rakoData` | yes | `@json` object with `bridge_host`, the Rako bridge's IP address or name |
| `CONF_blinds` | no | `@json` object with `default_travel_time` (30 if absent) and `travel_times`. Starting values only, see [Travel time](blinds.md#travel-time) |
| `CONF_debug` | no | `true` logs every message, with room names. This is very noisy |
| `CONF_report` | no | `true` logs what is needed for a [report](report.md) |

If `CONF_mqtt` is absent, `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER` and `MQTT_PASSWORD` are used. If `CONF_rakoData` is absent, `RAKO_BRIDGE_HOST` is used.

These settings are accepted but **have no effect**: `CONF_defaultFadeRate`, `discover_timeout`, `status_update_interval`, `reconnect_interval`.

If `bridge_host` is empty, the program searches the local network until a Rako bridge answers. A fixed address is more reliable.

## Check that it works

```bash
docker logs rakomqtt 2>&1 | grep -E 'MQTT Connected|rooms in bridge|Discovery configuration'
```

Expect a connection line, the number of rooms found, and `Discovery configuration completed successfully`. These appear only at startup, so on a long-running container they may have rotated out of the log.

## Update and roll back

```bash
docker compose pull rakomqtt
docker compose up -d rakomqtt
```

To roll back, replace `latest` in the compose file with the version you want, such as `0.4.0`, and run `docker compose up -d rakomqtt`.

If you build the image yourself, rebuilding replaces the old one. Keep it first, with `docker image tag rakomqtt:latest rakomqtt:previous`.

After changing rooms or channels in Rasoft, upload to the Rako bridge and restart the container. Configuration is only read at startup.

## Home Assistant app

For Home Assistant OS or Supervised. Do not run it next to the Docker version: both would answer every command.

1. Add this repository under **Settings > Apps > App store > Repositories** (called *Add-ons* before 2026).
2. Install **Rako MQTT Bridge**.
3. Set the Rako bridge address, then start it.
4. If you have blinds, [measure their travel time](blinds.md#travel-time).

It uses Home Assistant's own MQTT broker unless `mqtt_host` is set.

New versions appear under **Settings > Updates**. To look for one right away, open the app store, then the three dots, then **Check for updates**. Your settings are kept.

