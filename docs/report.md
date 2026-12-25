# Send a report

A report shows us how your Rako bridge is set up and what it says. That is how we can support equipment we do not have, such as other bridges, fans or motion sensors.

## What is in it

- The version of your bridge, and the number and type of each room and channel, with their stored levels
- Every message between the bridge and this program while the report is on, with the time

It does not contain room or channel names, passwords, or your bridge's hardware address. It does show local network addresses such as `192.168.1.20`, and the times show when lights and blinds were used. Read it before you post it, because GitHub issues are public.

**Do not post `rako.xml` or a debug log.** Those contain names, and `rako.xml` can contain your password in scrambled form.

## Home Assistant app

1. Open **Settings > Apps > Rako MQTT Bridge > Configuration**.
2. Turn on **Report for the developer**, click **Save**, and restart the app.
3. Wait one minute. Then use what does not work, one thing at a time, with about 10 seconds in between. Use the wall panel, the Rako app and Home Assistant if you can. Write down what you did and when.
4. Open the **Log** tab and copy or download the log.
5. [Open a report on GitHub](https://github.com/errrrata/rakomqtt/issues/new?template=bridge-report.yml) and add the log and your notes.
6. Turn the setting off again and restart the app.

## Docker

1. Add `- CONF_report=true` under `environment` in your compose file, and run `docker compose up -d rakomqtt`.
2. Do step 3 above.
3. Save the log with `docker logs rakomqtt > rako-report.txt 2>&1`.
4. Do step 5 above, then remove the line and run `docker compose up -d rakomqtt` again.
