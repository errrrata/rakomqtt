#!/usr/bin/env python3
"""
Rako MQTT Bridge - Main Entry Point

This follows the volvo2mqtt pattern for dual-mode compatibility:
- Environment variables for standalone Docker mode
- Home Assistant addon configuration for addon mode
- Single entry point for both deployment modes
"""
import asyncio
import logging
import sys
import signal
from contextlib import suppress
from typing import NoReturn, Optional

from rako_mqtt_bridge import report
from rako_mqtt_bridge.config import config_manager, BridgeConfig
from rako_mqtt_bridge.bridge import RakoMQTTBridge
from rako_mqtt_bridge.RakoBridge import RakoBridge
from rako_mqtt_bridge.const import __version__, REQUIRED_PYTHON_VER

_LOGGER = logging.getLogger(__name__)

DISCOVERY_RETRY_SECONDS = 30


def validate_python() -> NoReturn | None:
    """Validate that the right Python version is running."""
    if sys.version_info[:3] < REQUIRED_PYTHON_VER:
        print(
            f"Rako MQTT Bridge requires at least Python {'.'.join(map(str, REQUIRED_PYTHON_VER))}"
        )
        return 1
    return None


def setup_logging(debug: bool = False) -> None:
    """Configure logging settings."""
    fmt = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    log_level = logging.DEBUG if debug else logging.INFO

    # Configure root logger
    logging.basicConfig(
        format=fmt,
        datefmt=datefmt,
        level=log_level,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Set specific loggers levels
    if debug:
        for logger_name in ["rako_mqtt_bridge", "rakomqtt", "paho.mqtt"]:
            logging.getLogger(logger_name).setLevel(logging.DEBUG)
    else:
        # When not in debug mode, keep these at INFO or higher
        logging_configs = {
            "requests": logging.WARNING,
            "urllib3": logging.WARNING,
            "asyncio": logging.INFO,
            "aiohttp": logging.INFO
        }
        for logger_name, level in logging_configs.items():
            logging.getLogger(logger_name).setLevel(level)


async def shutdown(signal_received: signal.Signals, loop: asyncio.AbstractEventLoop) -> None:
    """Handle shutdown gracefully."""
    _LOGGER.info(f"Received signal {signal_received.name}, initiating graceful shutdown...")
    
    # Set shutdown flag first
    setattr(loop, 'shutdown_flag', True)
    
    # Get all tasks except current task and shutdown tasks
    tasks = [
        t for t in asyncio.all_tasks() 
        if t is not asyncio.current_task() and not t.get_name().startswith("shutdown-")
    ]

    if tasks:
        # Cancel all tasks
        for task in tasks:
            if not task.done():
                task.cancel()
                _LOGGER.debug(f"Cancelling task: {task.get_name()}")

        _LOGGER.info(f"Cancelling {len(tasks)} outstanding tasks")

        # Wait for all tasks to complete with a timeout
        try:
            await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=5.0
            )
        except asyncio.TimeoutError:
            _LOGGER.warning("Some tasks did not complete within timeout")
        except Exception as e:
            _LOGGER.debug(f"Exception during task cleanup: {e}")
    else:
        _LOGGER.info("No outstanding tasks to cancel")

    _LOGGER.info("Shutdown complete")


async def run_bridge_with_config(config: BridgeConfig) -> None:
    """Run the RakoMQTT bridge with the given configuration."""
    host = config.rako_data.bridge_host
    while not host:
        host = await RakoBridge.find_bridge() or ""
        if not host:
            await asyncio.sleep(DISCOVERY_RETRY_SECONDS)

    # Create bridge instance with config
    bridge = RakoMQTTBridge(
        rako_bridge_host=host,
        mqtt_host=config.mqtt.broker,
        mqtt_port=config.mqtt.port,
        mqtt_user=config.mqtt.username,
        mqtt_password=config.mqtt.password,
        blinds=config.blinds
    )
    
    try:
        _LOGGER.info("Starting Rako MQTT Bridge...")
        await bridge.run()
    except Exception as e:
        _LOGGER.error(f"Bridge crashed: {e}", exc_info=True)
        raise
    finally:
        try:
            # Publish offline status and disconnect
            await bridge.mqtt_client.publish(
                "rako/bridge/status",
                "offline",
                qos=1,
                retain=True
            )
            await bridge.mqtt_client.disconnect()
        except Exception as e:
            _LOGGER.error(f"Error during bridge cleanup: {e}")


async def main_async() -> None:
    """Async main function."""
    validate_python()
    
    # Load configuration from appropriate source (addon or environment)
    config = config_manager.load_config()
    setup_logging(config.debug)
    
    deployment_mode = "Home Assistant Add-on" if config_manager.is_addon else "Standalone Docker"
    _LOGGER.info(f"Starting Rako MQTT Bridge v{__version__} in {deployment_mode} mode")
    _LOGGER.info(f"Configuration: MQTT={config.mqtt.broker}:{config.mqtt.port}, "
                f"Rako host={config.rako_data.bridge_host or 'auto-discover'}, "
                f"Debug={config.debug}")
    if config.report:
        report.enable()

    # Get the event loop
    loop = asyncio.get_running_loop()

    # Add shutdown flag attribute
    setattr(loop, 'shutdown_flag', False)

    # Setup signal handlers
    signals = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT)
    for sig in signals:
        loop.add_signal_handler(
            sig,
            lambda s=sig: asyncio.create_task(
                shutdown(s, loop),
                name=f"shutdown-{s.name}"
            )
        )

    try:
        await run_bridge_with_config(config)
    except KeyboardInterrupt:
        _LOGGER.info("Received keyboard interrupt, initiating shutdown...")
    except asyncio.CancelledError:
        _LOGGER.info("Application cancelled during shutdown")
    except Exception as e:
        _LOGGER.error(f"Application crashed: {e}", exc_info=True)
        return 1
    finally:
        # Ensure cleanup in case of any exit
        if not getattr(loop, 'shutdown_flag', False):
            await shutdown(signal.SIGTERM, loop)


def main() -> NoReturn | None:
    """Entry point for the application."""
    loop = None
    try:
        if sys.platform == "win32":
            # Use ProactorEventLoop on Windows for better signal handling
            loop = asyncio.ProactorEventLoop()
            asyncio.set_event_loop(loop)
        else:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(main_async())
    except KeyboardInterrupt:
        _LOGGER.info("Received keyboard interrupt during startup")
        return 0
    except (asyncio.CancelledError, Exception) as e:
        if isinstance(e, asyncio.CancelledError):
            _LOGGER.info("Application cancelled during shutdown")
            return 0
        else:
            _LOGGER.error(f"Fatal error: {e}", exc_info=True)
            return 1
    finally:
        if loop is not None:
            try:
                # Cancel any remaining tasks
                pending = asyncio.all_tasks(loop)
                if pending:
                    for task in pending:
                        task.cancel()
                    # Give tasks a chance to clean up
                    loop.run_until_complete(
                        asyncio.gather(*pending, return_exceptions=True)
                    )
            except Exception as e:
                _LOGGER.debug(f"Error during final cleanup: {e}")
            finally:
                try:
                    loop.close()
                except Exception as e:
                    _LOGGER.debug(f"Error closing event loop: {e}")


if __name__ == '__main__':
    exit_code = main() or 0
    sys.exit(exit_code)