# Known issues

Checked in December 2026 against version 0.3.1. Items marked **test** have an expected-failure test in `test/test_known_issues.py`, which will flag when the bug is fixed.

## Serious

### Commands are lost after a broker restart
The bridge subscribes to command topics once, at startup (`bridge.py`, `process_mqtt_messages`). When the broker restarts it reconnects but does not subscribe again. Entities stay available while commands go nowhere.
*Confirmed with a test broker.* **Workaround:** restart `rakomqtt`. **Fix:** subscribe in the connect callback.

### Blinds have no state in Home Assistant
The cover discovery settings (`discovery.py`) do not match what is published. See [Blinds](blinds.md).

### Stop reverses blinds
See [Blinds](blinds.md). Scene 3 is the likely fix but needs a test on real hardware.

### Failed commands are dropped
`send_udp_command` catches every error, so the retry and telnet fallback in `post_command` never run. The send also blocks the whole program while waiting for a reply.

## Wrong values

### Fade direction is read as brightness (test)
The first data byte of FADE (0x32) is flags, not a level. The bridge publishes brightness 128 for up and 129 for down.

### Scene cache is decoded wrongly (test)
Scenes 1-3 are read as 0 and scene 4 as 1. Lights therefore do not get their current state when the bridge starts.

### Status 0xFF turns entities off
This message carries no level, but is published as `OFF`. Seen just before blind movements.

### Scene brightness is assumed
Scenes 1-4 are always reported as 255, 192, 128 and 64. Levels changed in Rasoft are ignored, although the level cache has the real ones. Scenes 5-16 raise an error in the decoder.

### Rooms above 255
The high room byte of status messages is ignored, so these rooms update the wrong room.

## Missing or without effect

- **Scenes over MQTT (test):** `{"scene": 3}` is rejected.
- **`position` and `percentage` on `/set`:** turn the channel off.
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
