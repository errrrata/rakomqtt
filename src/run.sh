#!/command/with-contenv bashio

# Export Home Assistant addon flag
export IS_HA_ADDON="true"

# Export MQTT configuration from Home Assistant Supervisor
export MQTTHOST=$(bashio::services mqtt "host")
export MQTTPORT=$(bashio::services mqtt "port") 
export MQTTUSER=$(bashio::services mqtt "username")
export MQTTPASS=$(bashio::services mqtt "password")

# Export add-on configuration options as environment variables
export CONF_debug=$(bashio::config 'debug' 'false')
export CONF_defaultFadeRate=$(bashio::config 'default_fade_rate' 'medium')

# Build MQTT configuration JSON
export CONF_mqtt="{\"broker\":\"${MQTTHOST}\",\"port\":${MQTTPORT},\"username\":\"${MQTTUSER}\",\"password\":\"${MQTTPASS}\"}"

# Build Rako configuration JSON
rako_host=$(bashio::config 'rako_bridge_host' '')
rako_timeout=$(bashio::config 'rako_data.discover_timeout' '30')
rako_update=$(bashio::config 'rako_data.status_update_interval' '60') 
rako_reconnect=$(bashio::config 'rako_data.reconnect_interval' '300')
export CONF_rakoData="{\"bridge_host\":\"${rako_host}\",\"discover_timeout\":${rako_timeout},\"status_update_interval\":${rako_update},\"reconnect_interval\":${rako_reconnect}}"

# Start the application
python -u main.py