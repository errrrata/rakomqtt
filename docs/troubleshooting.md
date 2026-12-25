# Troubleshooting with logs and commands

For technical users. If you use the Home Assistant app, start with [If something is wrong](../DOCS.md#if-something-is-wrong) in the guide.

Start with the log. For the app it is in the **Log** tab, for Docker:

```bash
docker logs --since 10m rakomqtt
```

Timestamps use the container's `TZ`, which may differ from your local time.

| Symptom | Likely cause | What to do |
|---|---|---|
| Container is "unhealthy" but works | Old compose file with a `pgrep` healthcheck | Remove the `healthcheck` block, the image has its own |
| Container keeps restarting, `Rako bridge host is required` | `bridge_host` is empty | Set the bridge's address |
| `Bridge connectivity test failed` | Rako bridge is unreachable | Open `http://RAKO_BRIDGE/rako.xml` from the host |
| No entities appear | Discovery failed, or a different broker | Check the log for `Discovery configuration completed` and compare broker settings |
| New rooms are missing | Configuration is read only at startup | Upload from Rasoft, then restart the container |
| Wall panel changes do not show | UDP broadcasts are not arriving | Use `network_mode: host`, on the same network as the bridge |
| `Payload is not supported` in the Home Assistant log | Version from before December 2026 | Update |
| `Level cache UDP request failed or timed out` | The bridge missed one poll | Ignore if occasional |
| `Command lost, the Rako bridge did not answer` | Three attempts failed | Check that the Rako bridge is reachable |
| Blind position is wrong | It is an estimate | Run the blind fully open or closed. If it stays wrong, [measure its travel time](blinds.md#travel-time) |
| Google Home does not find or control a blind | Not shared, or not synced | See [Google Home](home-assistant.md#google-home) |
| Light shows 100% after holding a fade button | Rako reports only the direction | See [Known issues](known-issues.md#light-level-after-a-fade-is-a-guess) |

## Send us a report

If something does not work with your Rako bridge, [send a report](report.md). It shows what your bridge says, without names or passwords.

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
