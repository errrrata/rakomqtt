# Rako protocol

Based on Rako's "Accessing the Rako Bridge" v2.2.2 ([download](vendor/README.md)). Items marked *observed* were checked on a WA-Bridge with firmware 2.5.0 in December 2026.

The bridge uses port 9761 for UDP and telnet, and port 80 for HTTP. The newer Hub protocol on port 9762 is not available on RA, WA, RTC, WTC or WRA bridges.

## Commands (UDP, to the bridge)

| Byte | Content |
|---|---|
| 0 | `0x52` (`R`) |
| 1 | Number of bytes after this one, excluding the checksum: 5 + data length |
| 2-3 | Room, high byte first |
| 4 | Channel, 0 = all |
| 5 | Command |
| 6... | Data |
| last | Checksum |

The reply is `AOK` or `AERROR`.

## Status messages (UDP broadcast, from the bridge)

Same layout, starting with `0x53` (`S`).

## Checksum

`(256 - sum % 256) % 256`, where the sum covers:

- **Commands:** byte 1 up to the checksum.
- **Status messages:** byte 2 up to the checksum. **The length byte is left out.**

*Observed:* this matched all 147 status messages in a six-hour sample. Including the length byte matched none.

## Command numbers

| Number | Name | Data | Meaning |
|---|---|---|---|
| 0x00 | OFF | | |
| 0x01 / 0x02 | FADE_UP / FADE_DOWN | | Fade button pressed. Must be followed by STOP |
| 0x03-0x06 | SC1-SC4 | | Scenes 1-4, legacy |
| 0x08 | IDENT | | Flash the circuit |
| 0x0C | LEVEL_SET | level, level | Legacy |
| 0x0D | STORE | | A keypad saved a scene |
| 0x0F | STOP | | Fade button released |
| 0x2D | CUSTOM_232 | flags, string | |
| 0x2F | HOLIDAY | flags | |
| 0x31 | SET_SCENE | flags, scene | Scenes 0-16, 0 = off |
| 0x32 | FADE | **flags**, level | Flags bit 0: 0 = up, 1 = down. Bit 7: default rate |
| 0x34 | SET_LEVEL | flags, level | |

0x33 and 0xFF are not in Rako's document. *Observed:* 0xFF arrives without data just before some FADE messages, and is ignored.

*Observed* FADE messages for a blind: flags `0x80` for up and `0x81` for down, followed by STOP.

### Fade rates

For SET_SCENE and SET_LEVEL, flags bit 0 means "use the default fade rate". The other bits are reserved and should be 0. There is **no** way to choose a fade time per command; it is set in the dimmer.

The code always sends 1. *Observed:* with other values, a level is often reported a second time, up to 5 seconds later, which briefly showed outdated states.

### Wall panel messages

*Observed* on two panel types, and used to tell presses from echoes of commands:

| Press | Command | Length byte |
|---|---|---|
| Scene or off | 0x31 SET_SCENE | 10 (echo of a command: 7) |
| On or off, for buttons that toggle | 0x33 with flags, level, and 1 for on or 0 for off | 8 |
| Raise, lower | 0x32 FADE, then 0x0F STOP on release | 9, then 5 |

Every quick click arrives as its own message.

The reading of 0x33 and the following come from [Simon Leigh's notes](https://github.com/SimonLeigh/hacs_rako/blob/main/docs/BRIDGE_BEHAVIOUR.md) on a WTC-Bridge. The few 0x33 messages seen here agree with it.

- Scenes set by a Rako motion sensor have bit 3 of the flags set, and are repeated every few seconds. They are not counted as presses.

## Scene cache

Holds the last scene per room since the bridge powered up. Request it over UDP with `0x51 0x01`, or read `http://BRIDGE/scenes.htm`. Each entry is two bytes:

```
scene = (byte0 >> 2) & 0x0f
room  = ((byte0 & 0x03) << 8) + byte1
```

`0x04041006` is room 4 scene 1, and room 6 scene 4. *Observed:* 13 entries in 26 bytes, all of them real rooms, with no checksum.

It records scenes only. A level set afterwards does not change it, so it can disagree with the lights.

Rooms controlled with fade buttons are dropped from the cache.

## Level cache

The stored level of each channel in each scene, as set in Rasoft. **It does not contain current levels.** Request it with `0x51 0x20`, or `0x51 0x21` for both caches.

The reply is `0x58` once, then one 21-byte record per channel, then a checksum:

| Offset | Content |
|---|---|
| 0 | `0x04` |
| 1 | Bit 7 active, bit 6 deleted, bits 1-0 room high |
| 2 | Room low |
| 3 | Channel |
| 4-20 | Levels for scenes 1-17 |

*Observed:* 60 channels gave 1262 bytes, which is 1 + 60 x 21 + 1.

## End of a cache reply

*Observed December 2026, not in Rako's document:* after the caches, the bridge sends `58 FF`, the number of entries in two bytes, and a checksum. For example `58 FF 00 49 B8` after 60 channels and 13 rooms. `0x51 0x21` gives three messages: levels, scenes and this one. A program that stops listening before it arrives gets it as the answer to its next message, in place of `AOK`.

## HTTP

| Address | Purpose |
|---|---|
| `/rako.xml` | Rooms, channels and types, as uploaded from Rasoft |
| `/scenes.htm` | Scene cache |
| `/rako.cgi?room=5&ch=1&sc=3` | Set a scene |
| `/rako.cgi?room=5&ch=1&lev=128` | Set a level |
| `/rako.cgi?room=5&ch=1&com=15` | Send a command number |

There is no authentication on these.

## Telnet

Text commands on port 9761, described in the RS232 command summary. Rasoft uses the same port, so only one can be connected. Rako documents one command per line, for example `ROOM 5`, `CHANNEL 1`, `SCENE 3`. This project does not use telnet.
