# 🚀 Quick Start Guide

Get your Rako lighting system integrated with Home Assistant in just **5 minutes**!

## Before You Begin

✅ **Home Assistant** running (any installation type)  
✅ **MQTT Integration** configured in HA ([Mosquitto Add-on](https://github.com/home-assistant/addons/tree/master/mosquitto) recommended)  
✅ **Rako Bridge** powered on and connected to your network  
✅ **Network connectivity** between HA and Rako bridge  

## Step 1: Add Repository (1 minute)

1. In Home Assistant, navigate to **Settings** → **Add-ons** → **Add-on Store**
2. Click the **⋮** menu (three dots in top right)
3. Select **Repositories**  
4. Add this repository URL:
   ```
   https://github.com/errrrata/rakomqtt
   ```
5. Click **Add** and wait for repository to load

## Step 2: Install Add-on (2 minutes)

1. Find **"Rako MQTT Bridge"** in the add-on list
2. Click on the add-on tile
3. Click **Install** button
4. Wait for installation to complete (grab a coffee ☕)
5. **Don't start yet** - configure first!

## Step 3: Basic Configuration (1 minute)

Switch to the **Configuration** tab and use this minimal config:

```yaml
rako_bridge_host: ""          # Leave empty - auto-discovery will find your bridge
mqtt_host: "core-mosquitto"   # Use your MQTT broker hostname
mqtt_user: ""                 # Leave empty if using HA MQTT integration
mqtt_password: ""             # Leave empty if using HA MQTT integration
debug: false                  # Set to true only if you need troubleshooting
default_fade_rate: "medium"   # Choose: instant|fast|medium|slow|very_slow|extra_slow
```

**Pro tip:** If auto-discovery doesn't work, find your bridge IP and set:
```yaml
rako_bridge_host: "192.168.1.100"  # Replace with your bridge IP
```

## Step 4: Start the Add-on (30 seconds)

1. Switch to the **Info** tab
2. ✅ Check **"Start on boot"** (recommended)
3. Click **Start**
4. Switch to **Log** tab to monitor startup

### ✅ **Success Signs in Logs:**
```
[INFO] Starting RakoMQTT Bridge
[INFO] Found Rako bridge at 192.168.1.100
[INFO] MQTT connection established
[INFO] Found 5 rooms in bridge configuration
[INFO] Discovery configuration completed successfully
```

### ❌ **If You See Errors:**
- `Cannot find Rako bridge` → Use manual IP configuration
- `MQTT connection failed` → Check MQTT integration is working
- `Permission denied` → Check network connectivity

## Step 5: Verify Integration (30 seconds)

1. Go to **Settings** → **Devices & Services**
2. Click on **MQTT** integration
3. You should see your Rako devices automatically discovered! 🎉

**Expected devices:**
- `light.rako_room_1_channel_0` (All channels in Room 1)
- `light.rako_room_1_channel_1` (Specific channel)  
- `switch.rako_room_2_channel_1` (Switches)
- `cover.rako_room_3_channel_1` (Blinds/Curtains)

## 🎉 You're Done!

Your Rako devices are now fully integrated with Home Assistant:

### **Try These Commands:**
- **Voice**: *"Turn on living room lights"*
- **Dashboard**: Add devices to your Lovelace dashboard
- **Automations**: Create sunrise/sunset automations
- **Scenes**: Use HA scenes to control multiple Rako scenes

### **Test Device Control:**
1. Go to **Developer Tools** → **Services**
2. Try this service call:
```yaml
service: light.turn_on
target:
  entity_id: light.rako_room_1_channel_1
data:
  brightness: 128
  transition: 3
```

## 🔧 Common Quick Fixes

### Bridge Not Found
```yaml
# Add specific IP to configuration
rako_bridge_host: "192.168.1.100"
```

### No Devices Appear
1. Wait 2-3 minutes for discovery to complete
2. Check **MQTT** integration is configured
3. Restart the add-on to retry discovery

### Controls Don't Work
1. Enable debug logging: `debug: true`  
2. Check add-on logs for error messages
3. Verify bridge is responding: `ping BRIDGE_IP`

## 📚 Next Steps

Now that you're up and running:

- 📖 **[User Guide](user-guide/installation.md)** - Complete installation guide
- 🏠 **[Device Setup](user-guide/device-setup.md)** - Organize devices by room/area
- 🤖 **[Automations](user-guide/automations.md)** - Create smart lighting automations
- 🆘 **[Troubleshooting](user-guide/troubleshooting.md)** - Solve any issues

## 🆘 Need Help?

- 📋 **Check logs** in the add-on Log tab
- ❌ **[Error Reference](reference/error-codes.md)** - Diagnostic information  
- 🐛 **[GitHub Issues](https://github.com/errrrata/rakomqtt/issues)** - Report problems
- 💬 **[Community](https://community.home-assistant.io/)** - Get help from other users

---

**🎊 Welcome to the world of integrated Rako lighting! 🎊**