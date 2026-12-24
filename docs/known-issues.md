# Known issues

Checked in December 2026.

## Main limits

### Blind position is an estimate
See [Blinds](blinds.md#position-is-an-estimate).

## Wrong values

### Some changes made while the bridge is stopped are missed
After a restart, a scene is shown if it differs from the room's last known scene. Single levels, wall fades, blinds and a repeat of the same scene cannot be detected, because Rako does not store them.

### Light level after a fade is a guess
Holding a fade button reports only the direction, so a light shows 100% after fading up. Its real level is unknown until the next scene or level.

## Missing or without effect

- **Fade settings:** `CONF_defaultFadeRate` and `transition` do not choose a fade time. Rako's protocol has no such option.
- **Checksums:** received messages are not checked. The rule is in [Protocol](protocol.md#checksum).

## Minor

- Versions before December 2026 published to channels that do not exist, and those retained topics stay on the broker. They are harmless.

## Add-on

Tested with a stand-in for the Supervisor, and checked against the Supervisor's own rules. Not yet installed on a real Home Assistant.
