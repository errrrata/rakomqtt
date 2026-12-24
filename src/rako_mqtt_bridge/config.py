"""Configuration management for Rako MQTT Bridge.

This module handles configuration from both:
1. Environment variables (standalone Docker mode)
2. Home Assistant addon configuration (addon mode)

Inspired by volvo2mqtt's approach.
"""
import os
import json
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass, field

_LOGGER = logging.getLogger(__name__)


@dataclass
class MQTTConfig:
    """MQTT broker configuration."""
    broker: str = "localhost"
    port: int = 1883
    username: Optional[str] = None
    password: Optional[str] = None


@dataclass
class RakoConfig:
    """Rako bridge configuration."""
    bridge_host: str = ""  # Empty for auto-discovery
    discover_timeout: int = 30
    status_update_interval: int = 60
    reconnect_interval: int = 300


@dataclass
class BlindsConfig:
    """Seconds a blind takes from fully open to fully closed."""
    default_travel_time: float = 30
    travel_times: Dict[str, float] = field(default_factory=dict)  # "room/channel": seconds


@dataclass
class BridgeConfig:
    """Main bridge configuration."""
    debug: bool = False
    default_fade_rate: str = "medium"
    mqtt: MQTTConfig = field(default_factory=MQTTConfig)
    rako_data: RakoConfig = field(default_factory=RakoConfig)
    blinds: BlindsConfig = field(default_factory=BlindsConfig)


class ConfigManager:
    """Configuration manager supporting both environment variables and HA addon options."""

    def __init__(self):
        self.is_addon = self._detect_addon_mode()
        self._config: Optional[BridgeConfig] = None
        
    def _detect_addon_mode(self) -> bool:
        """Detect if running in Home Assistant addon mode."""
        return os.path.exists('/data/options.json')
    
    def _load_addon_config(self) -> Dict[str, Any]:
        """Load configuration from Home Assistant addon options.json."""
        try:
            with open('/data/options.json', 'r') as f:
                return json.load(f)
        except Exception as e:
            _LOGGER.error(f"Failed to load addon configuration: {e}")
            return {}
    
    def _get_mqtt_auto_config(self) -> MQTTConfig:
        """Get MQTT configuration with auto-discovery for Home Assistant."""
        if self.is_addon:
            # Try to get MQTT service info from supervisor
            supervisor_token = os.getenv('SUPERVISOR_TOKEN')
            if supervisor_token:
                try:
                    import requests
                    headers = {
                        'Authorization': f'Bearer {supervisor_token}',
                        'Content-Type': 'application/json'
                    }
                    
                    # Get services info
                    response = requests.get('http://supervisor/services', headers=headers, timeout=10)
                    if response.status_code == 200:
                        services = response.json().get('data', {})
                        mqtt_service = services.get('mqtt', {})
                        
                        if mqtt_service:
                            return MQTTConfig(
                                broker=mqtt_service.get('host', 'core-mosquitto'),
                                port=mqtt_service.get('port', 1883),
                                username=mqtt_service.get('username'),
                                password=mqtt_service.get('password')
                            )
                except Exception as e:
                    _LOGGER.warning(f"Failed to auto-discover MQTT service: {e}")
        
        # Fallback to default/environment
        return MQTTConfig(
            broker=os.getenv('MQTT_HOST', 'core-mosquitto'),
            port=int(os.getenv('MQTT_PORT', '1883')),
            username=os.getenv('MQTT_USER'),
            password=os.getenv('MQTT_PASSWORD')
        )
    
    def load_config(self) -> BridgeConfig:
        """Load configuration from appropriate source."""
        if self._config is not None:
            return self._config
            
        _LOGGER.info(f"Loading configuration (addon mode: {self.is_addon})")
        
        if self.is_addon:
            # Home Assistant addon mode
            addon_config = self._load_addon_config()
            
            # Handle MQTT auto-configuration
            mqtt_config = addon_config.get('mqtt', {})
            if (mqtt_config.get('broker') in ['auto_broker', 'auto'] or 
                mqtt_config.get('username') in ['auto_user', 'auto'] or
                mqtt_config.get('password') in ['auto_password', 'auto']):
                mqtt_config = self._get_mqtt_auto_config()
            else:
                mqtt_config = MQTTConfig(
                    broker=mqtt_config.get('broker', 'core-mosquitto'),
                    port=mqtt_config.get('port', 1883),
                    username=mqtt_config.get('username'),
                    password=mqtt_config.get('password')
                )
            
            self._config = BridgeConfig(
                debug=addon_config.get('debug', False),
                default_fade_rate=addon_config.get('default_fade_rate', 'medium'),
                mqtt=mqtt_config,
                rako_data=RakoConfig(
                    bridge_host=addon_config.get('rako_bridge_host', ''),
                    discover_timeout=addon_config.get('rako_data', {}).get('discover_timeout', 30),
                    status_update_interval=addon_config.get('rako_data', {}).get('status_update_interval', 60),
                    reconnect_interval=addon_config.get('rako_data', {}).get('reconnect_interval', 300)
                )
            )
        else:
            # Standalone Docker mode - use environment variables
            # Following volvo2mqtt pattern with CONF_ prefix
            
            # Parse MQTT config from environment
            mqtt_env = os.getenv('CONF_mqtt')
            if mqtt_env:
                try:
                    mqtt_dict = json.loads(mqtt_env.replace('@json ', ''))
                    mqtt_config = MQTTConfig(
                        broker=mqtt_dict.get('broker', 'localhost'),
                        port=mqtt_dict.get('port', 1883),
                        username=mqtt_dict.get('username'),
                        password=mqtt_dict.get('password')
                    )
                except json.JSONDecodeError:
                    _LOGGER.warning("Failed to parse CONF_mqtt JSON, using fallback")
                    mqtt_config = self._get_mqtt_auto_config()
            else:
                mqtt_config = self._get_mqtt_auto_config()
            
            # Parse Rako data from environment  
            rako_env = os.getenv('CONF_rakoData')
            rako_data = RakoConfig()
            if rako_env:
                try:
                    rako_dict = json.loads(rako_env.replace('@json ', ''))
                    rako_data = RakoConfig(
                        bridge_host=rako_dict.get('bridge_host', ''),
                        discover_timeout=rako_dict.get('discover_timeout', 30),
                        status_update_interval=rako_dict.get('status_update_interval', 60),
                        reconnect_interval=rako_dict.get('reconnect_interval', 300)
                    )
                except json.JSONDecodeError:
                    _LOGGER.warning("Failed to parse CONF_rakoData JSON, using defaults")
            else:
                # Fallback to simple environment variables
                rako_data = RakoConfig(
                    bridge_host=os.getenv('RAKO_BRIDGE_HOST', ''),
                    discover_timeout=int(os.getenv('RAKO_DISCOVER_TIMEOUT', '30')),
                    status_update_interval=int(os.getenv('RAKO_STATUS_INTERVAL', '60')),
                    reconnect_interval=int(os.getenv('RAKO_RECONNECT_INTERVAL', '300'))
                )
            
            self._config = BridgeConfig(
                debug=os.getenv('CONF_debug', 'false').lower() in ('true', '1', 'yes'),
                default_fade_rate=os.getenv('CONF_defaultFadeRate', 'medium'),
                mqtt=mqtt_config,
                rako_data=rako_data,
                blinds=BlindsConfig(**json.loads(os.getenv('CONF_blinds', '{}').replace('@json ', '')))
            )
        
        _LOGGER.info(f"Configuration loaded: MQTT={self._config.mqtt.broker}:{self._config.mqtt.port}, "
                    f"Rako host={self._config.rako_data.bridge_host or 'auto-discover'}")
        
        return self._config

    def get_config(self) -> BridgeConfig:
        """Get the current configuration, loading if needed."""
        return self.load_config()


# Global config manager instance
config_manager = ConfigManager()