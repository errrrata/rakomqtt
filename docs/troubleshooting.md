# Troubleshooting

Start with the log:

```bash
docker logs --since 10m rakomqtt
```

Timestamps use the container's `TZ`, which may differ from your local time.

| Symptom | Likely cause | What to do |
|---|---|---|
| Entities are available but nothing responds | The MQTT broker restarted | `docker restart rakomqtt` |
| Container is "unhealthy" but works | Old compose file with a `pgrep` healthcheck | Remove the `healthcheck` block |
| Container keeps restarting, `Rako bridge host is required` | `bridge_host` is empty | Set the bridge's address |
| `Bridge connectivity test failed` | Rako bridge is unreachable | Open `http://RAKO_BRIDGE/rako.xml` from the host |
| No entities appear | Discovery failed, or a different broker | Check the log for `Discovery configuration completed` and compare broker settings |
| New rooms are missing | Configuration is read only at startup | Upload from Rasoft, then restart the container |
| Wall panel changes do not show | UDP broadcasts are not arriving | Use `network_mode: host`, on the same network as the bridge |
| `Payload is not supported` in the Home Assistant log | Known cover bug | Harmless; see [Blinds](blinds.md) |
| `Level cache UDP request failed or timed out` | The bridge missed one poll | Ignore if occasional |
| `Failed to send UDP command` | The command was lost; there is no retry | Send it again; check the network if frequent |
| Light brightness is wrong after a scene | Fixed brightness values are assumed for each scene | See [Known issues](known-issues.md#scene-brightness-is-assumed) |

## Watch the traffic

```bash
# What the bridge publishes and receives
mosquitto_sub -h BROKER -u USER -P PASSWORD -v -t 'rako/#'

# What is configured on the Rako bridge
curl http://RAKO_BRIDGE/rako.xml
```

`CONF_debug=true` also logs each raw Rako message. Turn it off afterwards: level polling fills the logs within hours.

## Send a command without this project

This tells you whether the fault is in Rako or in the MQTT side:

```bash
curl "http://RAKO_BRIDGE/rako.cgi?room=5&ch=1&lev=128"
```

"Success!" means the bridge accepted it, not that the light received it.
