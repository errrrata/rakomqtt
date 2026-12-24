# Architecture and development

```
Home Assistant <-> MQTT broker <-> rakomqtt <-> Rako bridge <-> dimmers, blinds, panels
```

## Startup

1. Read settings (`config.py`).
2. Connect to MQTT and listen on UDP port 9761.
3. Fetch `/rako.xml` and publish Home Assistant discovery.
4. Run five tasks: receive Rako status, handle MQTT commands, publish state, report availability, and poll the level cache every 30 seconds. If one ends, the program exits and Docker restarts it.

## Code map

| File in `src/` | Purpose |
|---|---|
| `main.py` | Entry point, logging, signals |
| `rako_mqtt_bridge/bridge.py` | MQTT client, main tasks, blind stop handling |
| `rako_mqtt_bridge/RakoBridge.py` | Rako messages: decode, encode, send |
| `rako_mqtt_bridge/discovery.py` | Home Assistant discovery and type mapping |
| `rako_mqtt_bridge/channel_manager.py` | Skips unchanged states, keeps channel 0 in step |
| `rako_mqtt_bridge/model.py` | Validates command payloads |
| `rako_mqtt_bridge/config.py` | Environment and add-on settings |
| `rako_mqtt_bridge/http_client.py` | Fetches `/rako.xml` |
| `rako_mqtt_bridge/socket_utils.py` | UDP queries |
| `rako_mqtt_bridge/telnet_interface.py` | Telnet fallback, currently never reached |
| `rako_mqtt_bridge/result.py`, `logging_config.py` | Error and logging helpers |

## Tests

Without installing anything, using the built image:

```bash
docker run --rm --memory 256m --cpus 1 --network none \
  -v "$PWD:/repo:ro" -w /repo -e PYTHONDONTWRITEBYTECODE=1 \
  --entrypoint python rakomqtt -m pytest -p no:cacheprovider
```

Or with Python 3.12: `pip install -r requirements.txt && pytest`.

`test_known_issues.py` holds bugs we have not fixed yet as strict expected failures. When you fix one, the test reports an unexpected pass: remove its `xfail` marker.

### End-to-end test

Runs the image against a fake Rako bridge, a real broker and a real Home Assistant, on an isolated Docker network. It takes about a minute and removes everything afterwards.

```bash
docker build -t rakomqtt:candidate .
test/integration/run.sh rakomqtt:candidate [Home Assistant image]
```

It checks light and blind commands and states, wall panel messages, the Rako bridge device, and recovery from a broker restart. Run it before every release, with the Home Assistant version you use. `VERBOSE=1` adds logs.

Real Rako hardware is **not** covered. After deploying, turn a light on from Home Assistant and from the wall panel, and move a blind.
