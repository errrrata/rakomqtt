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

UP, DOWN, STOP, SCENE, FADE, SET_LEVEL = 0x01, 0x02, 0x0F, 0x31, 0x32, 0x34
LEFT, RIGHT, BOTH, PATIO = "cover/bay_left", "cover/bay_right", "cover/bay_bay_all", "light/patio_spikes"
LEFT_TIME, RIGHT_TIME, MEASURE = "number/bay_left_travel_time", "number/bay_right_travel_time", "button/bay_measure_left"
MEASUREMENT = "sensor/bay_left_measurement"
LAMP, SPOTS, STUDY = "light/study_lamp", "light/study_spots", "light/study_study_all"
TRAVEL = 6.0  # Same as CONF_blinds in run.sh
# Levels of scenes 1-17 for the lamp and the spots
LEVELS = {1: [255, 200, 13] + [0] * 14, 2: [255, 0, 40] + [0] * 14}
XML = Path(__file__).with_name("rako.xml").read_bytes()

topics: dict[str, str] = {}
commands: "queue.Queue[tuple[int, int, int]]" = queue.Queue()
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.bind(("", 9761))
failures: list[str] = []
births: list[str] = []  # Live Home Assistant status messages


class Motor:
    """A blind that keeps going after the button is released, until scene 3 or the end.

    It stays powered at the end. The opposite direction then only switches it off.
    """

    def __init__(self) -> None:
        self.start, self.direction, self.since = 40.0, 0, 0.0

    def position(self) -> float:
        moved = self.direction * (time.monotonic() - self.since) / TRAVEL * 100
        return min(100.0, max(0.0, self.start + moved))

    def drive(self, direction: int) -> None:
        if direction == -self.direction:
            direction = 0
        self.start, self.direction, self.since = self.position(), direction, time.monotonic()


motors = {1: Motor(), 2: Motor()}
ignore_next = threading.Event()
scenes = {5: 0}  # Last scene of each room


class Web(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # Also stands in for the Home Assistant Supervisor
        service = self.path == "/services/mqtt"
        self.send_response(403 if service and self.headers["Authorization"] != "Bearer test" else 200)
        self.end_headers()
        if service:
            self.wfile.write(b'{"result": "ok", "data": {"host": "broker", "port": 1883}}')
        elif self.path == "/rako.xml":
            self.wfile.write(XML)

    def log_message(self, format: str, *args: object) -> None:
        pass


def status(room: int, channel: int, command: int, *data: int) -> None:
    """Send a status message the way the Rako bridge does."""
    body = [0, room, channel, command, *data]
    message = [0x53, len(body) + 1, *body]
    udp.sendto(bytes(message + [-sum(body) % 256]), ("rakomqtt", 9761))


def end_query(entries: int, sender: tuple[str, int]) -> None:
    body = [0xFF, 0, entries]
    udp.sendto(bytes([0x58, *body, -sum(body) % 256]), sender)


def serve_udp() -> None:
    while True:
        data, sender = udp.recvfrom(256)
        if data[:1] == b"D":
            udp.sendto(b"DRAKOBRIDGE", sender)
        elif data[:2] == b"Q\x01":
            records = b"".join(bytes([scene << 2, room]) for room, scene in scenes.items())
            udp.sendto(bytes([0x43, len(records) + 1]) + records + bytes([-sum(records) % 256]), sender)
            end_query(len(scenes), sender)
        elif data[:1] == b"Q":
            records = b"".join(bytes([4, 0x80, 5, c, *levels]) for c, levels in LEVELS.items())
            udp.sendto(b"\x58" + records + bytes([-sum(records) % 256]), sender)
            end_query(len(LEVELS), sender)
        elif data[:1] == b"R":
            if ignore_next.is_set():
                ignore_next.clear()
                continue
            room, channel, command = data[3:6]
            udp.sendto(b"AOK\r\n", sender)
            commands.put((room, channel, command))
            direction = {UP: 1, DOWN: -1, SCENE: 0}.get(command)
            if room == 7 and direction is not None and (command != SCENE or data[7] == 3):
                for number, motor in motors.items():
                    if channel in (0, number):
                        motor.drive(direction)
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


def action(name: str, entity: str, **data: float) -> None:
    client.publish("test/action", json.dumps({"action": name, "entity_id": entity.replace("/", "."), "data": data}), qos=1)


def shown(entity: str) -> float:
    return float(topics.get(f"ha/{entity}/current_position", "nan"))


def expect_position(name: str, entity: str, wanted: float, seconds: float = 6) -> None:
    check(name, wait(lambda: abs(shown(entity) - wanted) <= 6, seconds), shown(entity))


def forget_commands() -> None:
    while not commands.empty():
        commands.get()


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

action("light.turn_on", LAMP)
expect_commands("light on reaches Rako", [(5, 1, SET_LEVEL)])
expect_state("light shows on", LAMP, "on")
expect_state("room shows on when one light is on", STUDY, "on")
status(5, 1, FADE, 0x81, 0, 0, 0)
status(5, 1, STOP)
status(5, 1, SET_LEVEL, 1, 0)
expect_state("light still updates after a wall panel fade", LAMP, "off")
status(5, 0, SCENE, 1, 2)
expect_state("scene turns on the lights that are in it", LAMP, "on")
expect_state("scene leaves other lights off", SPOTS, "off")
check("scene uses the level set in Rako", wait(lambda: topics.get("ha/light/study_lamp/brightness") == "200", 3),
      topics.get("ha/light/study_lamp/brightness"))
status(5, 1, SET_LEVEL, 1, 0)
expect_state("room shows off when its last light goes off", STUDY, "off")
ignore_next.set()
action("light.turn_on", LAMP)
expect_commands("a lost command is sent again", [(5, 1, SET_LEVEL)])

action("cover.close_cover", BOTH)
# Nothing is known about the blinds yet, so they are stopped first
expect_commands("close sends stop, down, release", [(7, 0, SCENE), (7, 0, DOWN), (7, 0, STOP)])
expect_state("blind shows closing", LEFT, "closing")
time.sleep(TRAVEL)
expect_state("blind shows closed at the end", LEFT, "closed")
expect_state("room shows closed", BOTH, "closed")

action("cover.set_cover_position", LEFT, position=30)
expect_commands("position stops, moves up, then stops", [(7, 1, SCENE), (7, 1, UP), (7, 1, STOP), (7, 1, SCENE)])
time.sleep(1)
check("blind really is at 30", abs(motors[1].position() - 30) <= 8, motors[1].position())
expect_position("blind shows 30", LEFT, 30)
expect_position("room shows the average", BOTH, 15)
expect_state("room shows open when one blind is", BOTH, "open")

action("cover.open_cover", LEFT)
expect_commands("open sends up, release", [(7, 1, UP), (7, 1, STOP)])
time.sleep(1.5)
action("cover.stop_cover", LEFT)
expect_commands("stop sends the stop scene only", [(7, 1, SCENE)])
time.sleep(1)
check("blind really stopped part way", motors[1].direction == 0 and 35 < motors[1].position() < 90, motors[1].position())
expect_position("shown position matches the blind", LEFT, motors[1].position())

action("cover.open_cover", LEFT)
expect_commands("after a stop, open needs no extra stop", [(7, 1, UP), (7, 1, STOP)])
time.sleep(1)
action("cover.close_cover", LEFT)
check("the new direction shows at once", wait(lambda: state(LEFT) == "closing", 0.6), state(LEFT))
expect_commands("changing direction stops first", [(7, 1, SCENE), (7, 1, DOWN), (7, 1, STOP)])
check("blind really goes down", wait(lambda: motors[1].direction == -1, 2), motors[1].direction)
time.sleep(1)
action("cover.stop_cover", LEFT)
expect_commands("and stops again", [(7, 1, SCENE)])

def expect_event(name: str, entity: str, wanted: str) -> None:
    seen = f"ha/event/{entity}/event_type"
    check(name, wait(lambda: topics.get(seen) == json.dumps(wanted) or topics.get(seen) == wanted, 5), topics.get(seen))


# Captured from real wall panels
for number, clicks in enumerate(("single", "double", "triple"), 1):
    for _ in range(number):
        status(5, 0, SCENE, 1, 3, 0, 0, 0)
        time.sleep(0.3)
    expect_event(f"wall panel {clicks} click", "study_wall_panel", f"scene_3_{clicks}")
status(5, 0, 0x33, 128, 255, 0)
expect_event("wall panel off, other panel type", "study_wall_panel", "off_single")
status(5, 0, FADE, 0x80, 0, 0, 0)
time.sleep(1.2)
status(5, 0, STOP)
expect_event("wall panel hold", "study_wall_panel", "raise_hold")
status(5, 0, SCENE, 1, 2)  # Echo of a command, not a panel
time.sleep(1.5)
expect_event("commands are not taken for presses", "study_wall_panel", "raise_hold")

# Captured from a real wall panel: 0xFF, then FADE, then STOP on release
status(7, 2, SCENE, 1, 3)  # Switch the motor off first, it was closed a moment ago
status(7, 2, 0xFF)
status(7, 2, FADE, 0x80, 0, 0, 0)
status(7, 2, STOP)
expect_state("wall panel moves the shown state", RIGHT, "opening")
status(7, 2, SCENE, 1, 3)
expect_state("wall panel stop is shown", RIGHT, "open")
status(7, 2, FADE, 0x80, 0, 0, 0)
status(7, 2, STOP)
expect_state("wall panel moves it up again", RIGHT, "opening")
time.sleep(1)
status(7, 2, FADE, 0x81, 0, 0, 0)
status(7, 2, STOP)
expect_state("pressing the other way only stops it", RIGHT, "open")
halfway = shown(RIGHT)
time.sleep(1.5)
check("and it stays there", 0 < halfway < 100 and shown(RIGHT) == halfway, (halfway, shown(RIGHT)))
status(7, 2, FADE, 0x81, 0, 0, 0)
status(7, 2, STOP)
expect_state("pressing again moves it down", RIGHT, "closing")
check("both cover buttons stay enabled", topics.get("ha/cover/bay_left/assumed_state") == "true",
      topics.get("ha/cover/bay_left/assumed_state"))
bridge_links = [t for t in topics if t.startswith("ha/binary_sensor/") and t.endswith("/state")]
check("Rako bridge device is accepted", bool(bridge_links), len(topics))

forget_commands()
action("light.turn_on", PATIO)
expect_commands("a light on a blind module switches on", [(9, 1, UP), (9, 1, STOP)])
expect_state("and shows on", PATIO, "on")
action("light.turn_off", PATIO)
expect_commands("and switches off", [(9, 1, DOWN), (9, 1, STOP)])
expect_state("and shows off", PATIO, "off")
status(9, 0, 0x33, 128, 255, 1)
expect_state("a wall panel scene shows it on", PATIO, "on")

expect_state("configured travel time is shown", RIGHT_TIME, "6")
action("number.set_value", RIGHT_TIME, value=7.5)
expect_state("travel time can be set", RIGHT_TIME, "7.5")
action("number.set_value", LEFT_TIME, value=20)
expect_state("wrong travel time is accepted", LEFT_TIME, "20.0")
action("button.press", MEASURE)
expect_state("measuring says what to do", MEASUREMENT, "Opening. Press when fully open")
check("measuring opens the blind", wait(lambda: motors[1].position() == 100, TRAVEL + 3), motors[1].position())
action("button.press", MEASURE)
check("then closes it", wait(lambda: motors[1].position() == 0, TRAVEL + 3), motors[1].position())
action("button.press", MEASURE)
check("and saves the time", wait(lambda: abs(float(state(LEFT_TIME) or 0) - TRAVEL) <= 0.7, 3), state(LEFT_TIME))
expect_state("a measured blind shows closed", LEFT, "closed")
check("the result is shown", (state(MEASUREMENT) or "").startswith("Saved: "), state(MEASUREMENT))
measured = state(LEFT_TIME)
action("cover.set_cover_position", LEFT, position=95)
wait(lambda: 30 < motors[1].position() < 90, 8)
status(5, 0, SCENE, 1, 0)
expect_state("light is off before the restart", LAMP, "off")
print("RESTART_BRIDGE", flush=True)
wait(lambda: topics.get("rako/bridge/status") == "offline", 20)
scenes[5] = 1  # Someone turns the room on while the bridge is stopped
wait(lambda: topics.get("rako/bridge/status") == "online", 20)
expect_state("a scene set while the bridge was stopped is shown", LAMP, "on")
time.sleep(1)
before = motors[1].position()
check("a restart does not leave a blind running", motors[1].direction == 0 and 12 < before < 92, before)
expect_position("and its position is kept", LEFT, before)
time.sleep(3)
check("travel times survive a restart", (state(LEFT_TIME), state(RIGHT_TIME)) == (measured, "7.5"),
      (state(LEFT_TIME), state(RIGHT_TIME)))
forget_commands()
action("cover.set_cover_position", LEFT, position=10)
expect_commands("position survives a restart", [(7, 1, SCENE), (7, 1, DOWN), (7, 1, STOP), (7, 1, SCENE)])
time.sleep(1)
check("and is still right", abs(motors[1].position() - 10) <= 8, (before, motors[1].position()))

print("RESTART_BROKER", flush=True)
wait(lambda: not client.is_connected(), 20)
time.sleep(1)
status(5, 0, SCENE, 1, 0)  # Someone turns the room off while the broker is down
wait(client.is_connected, 20)
births.clear()
check("Home Assistant reconnects", wait(lambda: "online" in births, 40), births)
time.sleep(2)  # Let it subscribe again
expect_state("a change during the outage is not lost", LAMP, "off")
forget_commands()
action("light.turn_on", LAMP)
expect_commands("commands work after a broker restart", [(5, 1, SET_LEVEL)])

print(f"DONE {len(failures)} failed", flush=True)
sys.exit(bool(failures))
