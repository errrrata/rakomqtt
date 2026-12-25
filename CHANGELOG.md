# Changelog

## 0.5.0

- The travel time of a blind is now set on its device page in Home Assistant, by name and without a restart. Times from the app settings are taken over.
- New **Measure** button for each blind, so no stopwatch is needed. See https://github.com/errrrata/rakomqtt/blob/master/docs/blinds.md#travel-time
- New step-by-step guide, in the **Documentation** tab of the app.
- Fixed: a command sent just after the regular level query could be taken for refused, although Rako carried it out.

## 0.4.1

- New setting "Report for the developer", to help us support more Rako bridges. See https://github.com/errrrata/rakomqtt/blob/master/docs/report.md
- Rako motion sensors are no longer taken for wall panel presses. Not tested with a real sensor.
- Buttons that switch a room on or off now show the brightness that Rako reports.
- The app is downloaded instead of built on your system.

## 0.4.0

First published release.

- Blinds can be opened, closed, stopped and moved to a position. The position is estimated from travel time.
- Wall panel presses are reported to Home Assistant as events, for use in automations.
- Lights on blind modules are shown as on/off lights.
- Scene changes made while the bridge was stopped are picked up after a restart.
- Runs as a Home Assistant app or with Docker.
