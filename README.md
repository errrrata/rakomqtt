# Rako MQTT Bridge

Control your Rako lights and blinds from Home Assistant: on your phone, by voice and in automations. Your wall switches and the Rako app keep working.

## Features

**Sets itself up**
- Finds your Rako bridge by itself. No address needed
- Finds all your rooms, lights, switches and blinds, with their Rako names
- Gets the MQTT login from Home Assistant by itself

**Lights and rooms**
- Turn lights and switches on and off, and dim lights
- Every room is one device, with everything in it
- Control a whole room at once

**Blinds**
- Open, close, stop, and set a position such as 50%
- Measure each blind once, with a button. No stopwatch needed
- Works with Google Home, including positions

**Wall panels**
- Changes made at a wall panel or in the Rako app show in Home Assistant right away
- Use the buttons to start automations: single, double and triple presses, and holding raise or lower

**Reliable**
- Works inside your home network, without a Rako cloud account
- Sends a command again if the Rako bridge does not answer
- Reconnects by itself after a restart or a network problem

**For technical users**
- Set Rako scenes, or control Rako from other programs such as Node-RED, [over MQTT](https://github.com/errrrata/rakomqtt/blob/master/docs/mqtt.md)
- Also runs [with Docker](https://github.com/errrrata/rakomqtt/blob/master/docs/docker.md), without the app

### Good to know

- Blind positions are estimated, because Rako does not report them.
- Fans show as a simple on/off switch.
- Tested with one Rako bridge, a WA-Bridge on firmware 2.5.0, on a 64-bit PC. The version for Raspberry Pi is untested.
- See also the [known issues](https://github.com/errrrata/rakomqtt/blob/master/docs/known-issues.md).

## Install

You need a Rako bridge that is already set up, on the same network as Home Assistant.

[![Add this app repository to your Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Ferrrrata%2Frakomqtt)

1. Select the button above and add the repository.
2. In the app store, search for **Rako MQTT Bridge** and install it.
3. Follow the **[step-by-step guide](https://github.com/errrrata/rakomqtt/blob/master/DOCS.md)**. It is also in the **Documentation** tab of the app.

If the button does not work, or your Home Assistant has no **Apps** in its settings, see [Installation](https://github.com/errrrata/rakomqtt/blob/master/docs/installation.md).

## Other Rako bridges

If you have another bridge, or something Rako that does not work, please [send a report](https://github.com/errrrata/rakomqtt/blob/master/docs/report.md). It takes a few minutes.

## Documentation

- **[Step-by-step guide](https://github.com/errrrata/rakomqtt/blob/master/DOCS.md)**: set up, blinds, and what to do if something is wrong
- [Using it with Home Assistant](https://github.com/errrrata/rakomqtt/blob/master/docs/home-assistant.md): automations, wall panel buttons, Google Home
- [Send a report](https://github.com/errrrata/rakomqtt/blob/master/docs/report.md)

For technical users and developers:

- [Install with Docker](https://github.com/errrrata/rakomqtt/blob/master/docs/docker.md)
- [Blinds in detail](https://github.com/errrrata/rakomqtt/blob/master/docs/blinds.md)
- [Troubleshooting with logs and commands](https://github.com/errrrata/rakomqtt/blob/master/docs/troubleshooting.md)
- [Known issues](https://github.com/errrrata/rakomqtt/blob/master/docs/known-issues.md)
- [MQTT topics and payloads](https://github.com/errrrata/rakomqtt/blob/master/docs/mqtt.md)
- [Rako protocol](https://github.com/errrrata/rakomqtt/blob/master/docs/protocol.md)
- [Architecture and development](https://github.com/errrrata/rakomqtt/blob/master/docs/development.md)
- [Official Rako documents](https://github.com/errrrata/rakomqtt/blob/master/docs/vendor/README.md)

## License and credits

[MIT](https://github.com/errrrata/rakomqtt/blob/master/LICENSE). This project started as a fork of [marengaz/rakomqtt](https://github.com/marengaz/rakomqtt) by Ben Marengo and has since been rewritten. A small part of the original message decoding remains.

This is an unofficial project, not affiliated with or endorsed by Rako Controls.
