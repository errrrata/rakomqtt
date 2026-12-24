# Known issues

Checked in December 2026.

## Main limits

### Blind position is an estimate
See [Blinds](blinds.md#position-is-an-estimate).

## Wrong values

### Changes made while the bridge is stopped are missed
Home Assistant keeps the last state it was sent until the next change. The Rako bridge's scene cache cannot fill the gap safely: it holds the last scene, not levels set afterwards. When checked, it said "off" for two lights that were on.

### Light level after a fade is a guess
Holding a fade button reports only the direction, so a light shows 100% after fading up. Its real level is unknown until the next scene or level.

## Missing or without effect

- **Fade settings:** `CONF_defaultFadeRate` and `transition` do not choose a fade time. Rako's protocol has no such option.
- **Finding the Rako bridge automatically:** an empty `bridge_host` stops the program.
- **Checksums:** received messages are not checked. The rule is in [Protocol](protocol.md#checksum).

## Minor

- Versions before December 2026 published to channels that do not exist, and those retained topics stay on the broker. They are harmless.
- The Docker image includes test and lint tools.

## Add-on packaging

Found by reading the files, not by running the add-on:

- `run.sh` needs `bashio`, which the Python base image does not have, and the `Dockerfile` does not call it.
- `src/Dockerfile` copies a `src/` folder that does not exist at that level.
- `port: "auto_port"` does not match the `int?` schema in `config.yaml`.
- `translations/en.yaml` uses option names that do not match the schema.
- The default empty `rako_bridge_host` stops the program.
