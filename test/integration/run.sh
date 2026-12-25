#!/bin/bash
# End-to-end test: fake Rako bridge, real broker, real Home Assistant, on an isolated network.
# Usage: test/integration/run.sh [rakomqtt image] [Home Assistant image]
# Set ADDON=1 to start the bridge the way the Home Assistant Supervisor does.
set -u
IMAGE=${1:-rakomqtt}
HA_IMAGE=${2:-ghcr.io/home-assistant/home-assistant:stable}
HERE=$(cd "$(dirname "$0")" && pwd)
ID=rakotest-$$
WORK=$(mktemp -d)
cp "$HERE/ha/configuration.yaml" "$WORK/"
mkdir "$WORK/.storage"
cp "$HERE/ha/.storage/core.config_entries" "$WORK/.storage/"

cleanup() {
  docker rm -f -v "$ID-ha" "$ID-bridge" "$ID-rako" "$ID-broker" >/dev/null 2>&1
  docker network rm "$ID" >/dev/null 2>&1
  # Home Assistant writes as root, so remove its files from a container
  docker run --rm --memory 64m --cpus 0.5 --network none -v "$WORK:/work" --entrypoint find "$IMAGE" /work -mindepth 1 -delete
  rmdir "$WORK"
}
trap cleanup EXIT
wait_for() { for _ in $(seq "$2"); do docker logs "$ID-rako" 2>&1 | grep -q "$1" && return 0; [ "$(docker inspect -f '{{.State.Running}}' "$ID-rako")" = true ] || return 1; sleep 0.5; done; return 1; }

docker network create --internal "$ID" >/dev/null
docker run -d --name "$ID-broker" --network "$ID" --network-alias broker --memory 64m --cpus 0.5 \
  --entrypoint sh eclipse-mosquitto:2 -c 'printf "listener 1883\nallow_anonymous true\npersistence true\npersistence_location /mosquitto/data/\n" > /tmp/m.conf; exec mosquitto -c /tmp/m.conf' >/dev/null
sleep 1
docker run -d --name "$ID-rako" --network "$ID" --network-alias rako --network-alias supervisor --memory 128m --cpus 0.5 \
  -v "$HERE:/t:ro" --entrypoint python "$IMAGE" -u /t/driver.py >/dev/null
docker run -d --name "$ID-ha" --network "$ID" --memory 1g --cpus 2 -v "$WORK:/config" \
  --entrypoint python3 "$HA_IMAGE" -m homeassistant -c /config >/dev/null
if [ "${ADDON:-}" ]; then  # As a Home Assistant add-on
  SETTINGS=(-v "$HERE/options.json:/data/options.json:ro" -e SUPERVISOR_TOKEN=test)
else
  SETTINGS=(-e 'CONF_mqtt=@json {"broker":"broker"}' -e 'CONF_rakoData=@json {"bridge_host":"rako"}'
    -e 'CONF_blinds=@json {"default_travel_time":6}' -e CONF_report=true)
fi
if wait_for HA_READY 200; then
  docker run -d --name "$ID-bridge" --network "$ID" --network-alias rakomqtt --memory 256m --cpus 1 \
    "${SETTINGS[@]}" "$IMAGE" >/dev/null
  wait_for RESTART_BRIDGE 200 && docker inspect -f 'bridge is {{.State.Health.Status}}' "$ID-bridge" && docker stop -t 5 "$ID-bridge" >/dev/null && sleep 3 && docker start "$ID-bridge" >/dev/null
  wait_for RESTART_BROKER 80 && docker stop -t 2 "$ID-broker" >/dev/null && sleep 4 && docker start "$ID-broker" >/dev/null
fi
RESULT=$(timeout 90 docker wait "$ID-rako")
docker logs "$ID-rako" 2>&1 | grep -v Deprecat
echo "--- Report"
LOG=$(docker logs "$ID-bridge" 2>&1)
for part in "Report bridge" "Report room" "Report received 53" "Report sent 52.*AOK"; do
  grep -q "$part" <<<"$LOG" && echo "PASS log has: $part" || { echo "FAIL log lacks: $part"; RESULT=1; }
done
# Names from rako.xml
if grep -E 'Study|Lamp|Spots|Bay|Left|Right|Patio|Spikes' <<<"$LOG"; then echo "FAIL the log shows names"; RESULT=1; else echo "PASS the log shows no names"; fi
echo "--- Home Assistant MQTT warnings"
docker logs "$ID-ha" 2>&1 | grep -E 'components\.mqtt|KeyError' | grep -viE 'connect|No ACK' | cut -c1-230 | sort -u | head -8
if [ "${VERBOSE:-}" ]; then docker logs "$ID-bridge" 2>&1 | grep -E 'ERROR|WARNING|Traceback' | sort | uniq -c | head; docker logs "$ID-ha" 2>&1 | tail -15; fi
exit "${RESULT:-1}"
