# Rako MQTT Bridge

This app shows your Rako lights and blinds in Home Assistant, so you can control them from your phone, by voice and in automations. Your wall switches and the Rako app keep working as before.

## Before you start

You need:

- **A Rako bridge**, connected to the same home network as Home Assistant. Your installer has normally set it up already. If the Rako app on your phone works at home, you have one.
- **The Mosquitto broker app** in Home Assistant. It passes messages between this app and Home Assistant. If you do not have it:
  1. Open **Settings**, then **Apps**, then **Install app**.
  2. Search for **Mosquitto broker** and open it.
  3. Select **Install**. When that is done, select **Start**.
  4. Open **Settings**, then **Devices & services**. Under **Discovered**, find **MQTT**, add it, and confirm.

## Set up

1. Open the **Configuration** tab of this app.
2. Leave **Rako bridge address** empty. The app then finds your bridge by itself.
3. Select **Save**, if you changed anything.
4. Open the **Info** tab and select **Start**.
5. Wait one minute.

## Check that it works

1. Open **Settings**, then **Devices & services**.
2. Select the **Devices** tab at the top.
3. Search for one of your rooms, using its name in the Rako app, and open it.
4. Turn a light on and off.

If the room is not there, see [No rooms or lights appear](#no-rooms-or-lights-appear).

## Set up your blinds

Skip this if you have no blinds. Open, close and stop work right away.

Rako does not say where a blind is. To stop it half way, the app needs to know how long the blind takes to close. You measure this once for each blind, with three presses. Go where you can see the blind, and take your phone.

1. Open **Settings**, then **Devices & services**, then the **Devices** tab.
2. Search for the room with the blind, and open it.
3. Find **Measure** with the name of your blind, and select **Press**. The blind opens.

   ![Room page with two blinds and their Measure buttons](https://raw.githubusercontent.com/errrrata/rakomqtt/master/docs/images/blinds-ready.png)

4. **Wait until the blind is fully open.** Select **Press** again. The blind starts to close.
5. **Wait until the blind is fully closed.** Select **Press** a third time.

The line **measurement** now says **Saved**, with the time in seconds. You are done with this blind.

![The measurement line shows Saved: 20.1 s](https://raw.githubusercontent.com/errrrata/rakomqtt/master/docs/images/blinds-saved.png)

- While you measure, the same line tells you what to do next:

  ![The measurement line shows Opening. Press when fully open](https://raw.githubusercontent.com/errrrata/rakomqtt/master/docs/images/blinds-opening.png)

- To cancel, stop the blind in the normal way. The old time is kept.
- A press in the first 5 seconds of closing is ignored. If your blind closes faster than that, type the seconds into **travel time**, under **Configuration** on the same page.
- The result was wrong? Measure again, or correct **travel time** yourself.

## If something is wrong

### No rooms or lights appear

1. Open **Settings**, then **Apps**, and check that both **Mosquitto broker** and **Rako MQTT Bridge** are running.
2. Open **Rako MQTT Bridge** and select the **Log** tab.
3. Look for one of these lines:

| The log says | What to do |
|---|---|
| `Cannot find a Rako bridge on network` | Check that the Rako bridge has power and a network cable. Then enter its address yourself, as described in [Find the address of your Rako bridge](#find-the-address-of-your-rako-bridge) |
| `Bridge connectivity test failed` | The address is wrong, or the bridge is off. Clear **Rako bridge address**, save, and restart the app |
| `Discovery configuration completed successfully` | This app works. Check that **MQTT** is listed under **Settings**, then **Devices & services** |

### A new room or light is missing

The app reads your Rako setup only when it starts. After your installer changes something, open **Settings**, then **Apps**, then **Rako MQTT Bridge**, and select **Restart**.

### An old room or light is still there

1. Open **Settings**, then **Devices & services**, then the **Devices** tab.
2. Search for the room and open it.
3. Open the menu with the three dots and select **Remove device**.
4. Restart this app. Everything that still exists in Rako comes back.

### A blind stops in the wrong place

Close the blind fully once. If it is still wrong afterwards, [measure it again](#set-up-your-blinds). The position is always an estimate, so it can be off by a little.

### A light shows 100%, but it is dimmer

Rako does not say how bright a light is after you hold a dimmer button. It is right again after you choose a scene or set the brightness in Home Assistant.

### Something else

Turn the setting **Report for the developer** on and [send us a report](https://github.com/errrrata/rakomqtt/blob/master/docs/report.md). It contains no names or passwords.

## Find the address of your Rako bridge

You need this only if the app does not find the bridge by itself.

1. Open the settings page of your internet router, and look for the list of connected devices.
2. Find the Rako bridge. Its address looks like `192.168.1.20`.
3. To check it, type `http://` and the address into your browser, followed by `/rako.xml`. For example: `http://192.168.1.20/rako.xml`. A page of text with your room names means it is right.
4. Enter only the address, such as `192.168.1.20`, under **Rako bridge address** in the **Configuration** tab. Select **Save** and restart the app.

If your router can reserve an address for a device, do that for the Rako bridge, so that the address does not change.

## Good to know

- **Blinds with Google Home:** see [Google Home](https://github.com/errrrata/rakomqtt/blob/master/docs/home-assistant.md#google-home).
- **Wall switches as triggers:** every room has a **Wall panel** entity, for automations such as "when I press Off twice". See [Wall panel buttons](https://github.com/errrrata/rakomqtt/blob/master/docs/home-assistant.md#wall-panel-buttons).
- **Updates** appear under **Settings**. Your settings and measured times are kept.
- **Tested with** the Rako WA-Bridge. If you have another one, [tell us how it goes](https://github.com/errrrata/rakomqtt/blob/master/docs/report.md).
