"""Fake Rako bridge and test steps. Started by run.sh, not by pytest."""
import json
import queue
import socket
import sys
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import paho.mqtt.client as mqtt

UP, DOWN, STOP, FADE, SET_LEVEL = 0x01, 0x02, 0x0F, 0x32, 0x34
COVER, LIGHT = "cover/bay_left", "light/study_lamp"
XML = Path(__file__).with_name("rako.xml").read_bytes()

topics: dict[str, str] = {}
commands: "queue.Queue[tuple[int, int, int]]" = queue.Queue()
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.bind(("", 9761))
failures: list[str] = []
births: list[str] = []  # Live Home Assistant status messages


class Web(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.end_headers()
        self.wfile.write(XML if self.path == "/rako.xml" else b"")

    def log_message(self, format: str, *args: object) -> None:
        pass


def status(room: int, channel: int, command: int, *data: int) -> None:
    """Send a status message the way the Rako bridge does."""
    body = [0, room, channel, command, *data]
    message = [0x53, len(body) + 1, *body]
    udp.sendto(bytes(message + [-sum(body) % 256]), ("rakomqtt", 9761))


def serve_udp() -> None:
    while True:
        data, sender = udp.recvfrom(256)
        if data[:1] == b"Q":
            udp.sendto(b"\x58\x00", sender)
        elif data[:1] == b"R":
            udp.sendto(b"AOK\r\n", sender)
            commands.put((data[3], data[4], data[5]))
            status(data[3], data[4], data[5], *data[6:-1])


def wait(check: Callable[[], bool], seconds: float) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.1)
    return check()


def check(name: str, passed: bool, seen: object = "") -> None:
    print(f"{'PASS' if passed else 'FAIL'} {name}" + ("" if passed else f" (saw {seen!r})"), flush=True)
    if not passed:
        failures.append(name)


def state(entity: str) -> str | None:
    return topics.get(f"ha/{entity}/state")


def expect_state(name: str, entity: str, wanted: str) -> None:
    check(name, wait(lambda: state(entity) == wanted, 6), state(entity))


def expect_commands(name: str, wanted: list[tuple[int, int, int]]) -> None:
    seen: list[tuple[int, int, int]] = []
    try:
        while len(seen) < len(wanted):
            seen.append(commands.get(timeout=6))
    except queue.Empty:
        pass
    check(name, seen == wanted, seen)


def action(name: str, entity: str) -> None:
    client.publish("test/action", json.dumps({"action": name, "entity_id": entity.replace("/", ".")}), qos=1)


def on_message(_client: mqtt.Client, _userdata: object, message: mqtt.MQTTMessage) -> None:
    topics[message.topic] = message.payload.decode()
    if message.topic == "homeassistant/status" and not message.retain:
        births.append(topics[message.topic])


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = lambda c, *_: c.subscribe("#")
client.on_message = on_message
client.connect("broker")
client.loop_start()
threading.Thread(target=HTTPServer(("", 80), Web).serve_forever, daemon=True).start()
threading.Thread(target=serve_udp, daemon=True).start()

if not wait(lambda: topics.get("homeassistant/status") == "online", 90):
    sys.exit("Home Assistant did not start")
print("HA_READY", flush=True)
if not wait(lambda: topics.get("rako/bridge/status") == "online", 30):
    sys.exit("rakomqtt did not start")
time.sleep(3)  # Let Home Assistant create the entities

action("light.turn_on", LIGHT)
expect_commands("light on reaches Rako", [(5, 1, SET_LEVEL)])
expect_state("light shows on", LIGHT, "on")
status(5, 1, FADE, 0x81, 0, 0, 0)
status(5, 1, STOP)
status(5, 1, SET_LEVEL, 1, 0)
expect_state("light still updates after a wall panel fade", LIGHT, "off")

action("cover.close_cover", COVER)
expect_commands("close sends down, stop", [(7, 1, DOWN), (7, 1, STOP)])
expect_state("cover shows closed", COVER, "closed")
action("cover.open_cover", COVER)
expect_commands("open sends up, stop", [(7, 1, UP), (7, 1, STOP)])
expect_state("cover shows open", COVER, "open")
action("cover.stop_cover", COVER)
expect_commands("stop is unchanged: down, stop", [(7, 1, DOWN), (7, 1, STOP)])

# Captured from a real wall panel: 0xFF, then FADE, then STOP on release
status(7, 1, 0xFF)
status(7, 1, FADE, 0x80, 0, 0, 0)
expect_state("wall panel up shows opening", COVER, "opening")
status(7, 1, STOP)
expect_state("wall panel release shows open", COVER, "open")
status(7, 1, FADE, 0x81, 0, 0, 0)
status(7, 1, STOP)
expect_state("wall panel down shows closed", COVER, "closed")
check("both cover buttons stay enabled", topics.get("ha/cover/bay_left/assumed_state") == "true",
      topics.get("ha/cover/bay_left/assumed_state"))
bridge_links = [t for t in topics if t.startswith("ha/binary_sensor/") and t.endswith("/state")]
check("Rako bridge device is accepted", bool(bridge_links), sorted(t for t in topics if t.startswith("ha/")))

print("RESTART_BROKER", flush=True)
wait(lambda: not client.is_connected(), 20)
wait(client.is_connected, 20)
births.clear()
check("Home Assistant reconnects", wait(lambda: "online" in births, 40), births)
time.sleep(2)  # Let it subscribe again
while not commands.empty():
    commands.get()
action("light.turn_on", LIGHT)
expect_commands("commands work after a broker restart", [(5, 1, SET_LEVEL)])

print(f"DONE {len(failures)} failed", flush=True)
sys.exit(bool(failures))
