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
| `rako_mqtt_bridge/bridge.py` | MQTT client and main tasks |
| `rako_mqtt_bridge/RakoBridge.py` | Rako messages: decode, encode, send |
| `rako_mqtt_bridge/discovery.py` | Home Assistant discovery and type mapping |
| `rako_mqtt_bridge/blinds.py` | Moves blinds and estimates their position |
| `rako_mqtt_bridge/buttons.py` | Wall panel presses as events |
| `rako_mqtt_bridge/channel_manager.py` | State of lights and switches, and of whole rooms |
| `rako_mqtt_bridge/model.py` | Validates command payloads |
| `rako_mqtt_bridge/report.py` | Log lines for a [report](report.md) |
| `rako_mqtt_bridge/config.py` | Environment and add-on settings |
| `rako_mqtt_bridge/http_client.py` | Fetches `/rako.xml` |
| `rako_mqtt_bridge/socket_utils.py` | UDP queries |
| `rako_mqtt_bridge/result.py`, `logging_config.py` | Error and logging helpers |

## Tests

Without installing anything:

```bash
docker build --target test -t rakomqtt:test .
docker run --rm --memory 256m --cpus 1 --network none \
  -v "$PWD:/repo:ro" -w /repo -e PYTHONDONTWRITEBYTECODE=1 \
  --entrypoint python rakomqtt:test -m pytest -p no:cacheprovider
```

Or with Python 3.12: `pip install -r requirements-dev.txt && pytest`.

### End-to-end test

Run it once more with `ADDON=1` in front to test the add-on settings.

Runs the image against a fake Rako bridge, a real broker and a real Home Assistant, on an isolated Docker network. It takes about a minute and removes everything afterwards.

```bash
docker build -t rakomqtt:candidate .
test/integration/run.sh rakomqtt:candidate [Home Assistant image]
```

It checks light and blind commands and states, wall panel messages, the position of a simulated blind, lost commands, and recovery from restarts and outages. Run it before every release, with the Home Assistant version you use. `VERBOSE=1` adds logs.

Real Rako hardware is **not** covered. After deploying, turn a light on from Home Assistant and from the wall panel, and move a blind.

### Release

The app downloads the image that matches `version` in `config.yaml`, and Home Assistant offers an update as soon as a new `version` is on `master`. So the image must exist first:

1. On a branch, set `version` in `config.yaml` and describe the changes in `CHANGELOG.md`. Push the branch.
2. Publish a GitHub release with the same number, such as `v0.4.1`, and that branch as its target. `.github/workflows/release.yml` builds the image and pushes it to `ghcr.io/errrrata/rakomqtt`.
3. When the build has finished, merge the branch into `master`.
