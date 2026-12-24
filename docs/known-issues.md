# Known issues

Checked in December 2026. Items marked **test** have an expected-failure test in `test/test_known_issues.py`, which will flag when the bug is fixed.

## Serious

### Stop reverses blinds
It also makes the state shown in Home Assistant wrong if you stop a blind part way up. See [Blinds](blinds.md). Scene 3 is the likely fix but needs a test on real hardware.

### Failed commands are dropped
`send_udp_command` catches every error, so the retry and telnet fallback in `post_command` never run. The send also blocks the whole program while waiting for a reply.

## Wrong values

### Changes made while the MQTT broker is down can be incomplete
Publishing raises an error while disconnected. `channel_manager.py` then stops part way, so a room-wide change may not reach every light in the room. Republishing the last known states on reconnect would fix it. Found by reading the code, not reproduced.

### Changes made while the bridge is stopped are missed
Home Assistant keeps the last state it was sent until the next change. The Rako bridge's scene cache cannot fill the gap safely: it holds the last scene, not levels set afterwards. When checked, it said "off" for two lights that were on.

### Scene brightness is assumed
Scenes 1-4 are always reported as 255, 192, 128 and 64. Levels changed in Rasoft are ignored, although the level cache has the real ones. Scenes 5-16 raise an error in the decoder.

### Rooms above 255
The high room byte of status messages is ignored, so these rooms update the wrong room.

## Missing or without effect

- **Scenes over MQTT (test):** `{"scene": 3}` is rejected.
- **Fade settings:** `CONF_defaultFadeRate` and `transition` do not choose a fade time. Rako's protocol has no such option.
- **Finding the Rako bridge automatically:** an empty `bridge_host` stops the program.
- **Curtain types:** become switches.
- **Checksums (test):** not verified on received messages. The correct rule is in [Protocol](protocol.md#checksum).

## Minor

- Level cache records are 21 bytes but the parser steps 20, then skips a byte. The result is right, but it logs a line per channel every 30 seconds in debug mode.
- Channel 0 changes are published to channels 1-10 even where they do not exist, leaving unused retained topics.
- The Docker image includes test and lint tools.

## Add-on packaging

Found by reading the files, not by running the add-on:

- `run.sh` needs `bashio`, which the Python base image does not have, and the `Dockerfile` does not call it.
- `src/Dockerfile` copies a `src/` folder that does not exist at that level.
- `port: "auto_port"` does not match the `int?` schema in `config.yaml`.
- `translations/en.yaml` uses option names that do not match the schema.
- The default empty `rako_bridge_host` stops the program.
