import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any, Final
from collections.abc import AsyncIterator
import socket
from contextlib import AsyncExitStack, asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
import paho.mqtt.client as mqtt

from rako_mqtt_bridge import report
from rako_mqtt_bridge.blinds import BlindController
from rako_mqtt_bridge.buttons import ButtonWatcher
from rako_mqtt_bridge.config import BlindsConfig
from rako_mqtt_bridge.RakoBridge import RakoBridge, RakoCommand, RakoCommandType
from rako_mqtt_bridge.discovery import RakoDiscovery, RakoRoom, is_blind, is_relay_light
from rako_mqtt_bridge.channel_manager import ChannelStateManager
from rako_mqtt_bridge.logging_config import bridge_logger

_LOGGER = logging.getLogger(__name__)

class AsyncioMQTTClient:
    def __init__(self, host: str, port: int = 1883, user: Optional[str] = None, password: Optional[str] = None):
        self.client = mqtt.Client(protocol=mqtt.MQTTv5)
        if user and password:
            self.client.username_pw_set(user, password)
        self.client.enable_logger()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_subscribe = self._on_subscribe
        self.client.on_publish = self._on_publish
        self.host = host
        self.port = port
        self.connected = asyncio.Event()
        self._message_queue: asyncio.Queue[mqtt.MQTTMessage] = asyncio.Queue()
        self.is_connected = False
        self._thread_pool = ThreadPoolExecutor(max_workers=1)
        self._queue_task: Optional[asyncio.Task] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._subscriptions: Dict[str, int] = {}

    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Dict, 
                   rc: int, properties: Optional[Any] = None) -> None:
        """Handle connection established callback."""
        _LOGGER.info(f"MQTT Connected with result code {rc}")
        if properties:
            _LOGGER.debug(f"Connection properties: {properties}")
        self.is_connected = True
        if self._subscriptions:
            # Reconnected. A restarted broker has dropped our subscriptions
            # and published our "offline" will
            for topic, qos in list(self._subscriptions.items()):
                client.subscribe(topic, qos)
            client.publish("rako/bridge/status", "online", qos=1, retain=True)
        asyncio.run_coroutine_threadsafe(self._set_connected(), self._loop)

    async def _set_connected(self) -> None:
        """Set the connected event."""
        self.connected.set()

    def _on_message(self, client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
        """Handle incoming message callback."""
        _LOGGER.debug(f"Received MQTT message on topic {msg.topic}: {msg.payload}")
        try:
            asyncio.run_coroutine_threadsafe(self._message_queue.put(msg), self._loop)
        except Exception as e:
            _LOGGER.error(f"Error putting message in queue: {e}")

    def _on_subscribe(self, client: mqtt.Client, userdata: Any, mid: int, 
                     granted_qos: Optional[List[int]] = None, 
                     properties: Optional[Any] = None) -> None:
        """Handle subscription acknowledgment callback."""
        _LOGGER.debug(f"Subscribed successfully: {mid}, QoS: {granted_qos}")
        if properties:
            _LOGGER.debug(f"Subscription properties: {properties}")

    def _on_publish(self, client: mqtt.Client, userdata: Any, mid: int) -> None:
        """Handle message published callback."""
        _LOGGER.debug(f"Published message: {mid}")

    async def connect(self) -> None:
        """Connect to MQTT broker."""
        if self.is_connected:
            return

        self._loop = asyncio.get_running_loop()
        _LOGGER.debug(f"Connecting to MQTT broker at {self.host}")
        
        self.client.will_set(
            "rako/bridge/status",
            "offline",
            qos=1,
            retain=True
        )
        
        self.client.connect(self.host, self.port, 60)
        self.client.loop_start()

    async def disconnect(self) -> None:
        """Disconnect from MQTT broker."""
        _LOGGER.debug("Disconnecting from MQTT broker")
        if self.is_connected:
            self.is_connected = False
            self.connected.clear()
            
            if self._queue_task:
                self._queue_task.cancel()
                try:
                    await self._queue_task
                except asyncio.CancelledError:
                    pass
                self._queue_task = None
            
            self.client.loop_stop()
            self.client.disconnect()
            self._thread_pool.shutdown(wait=False)

    async def subscribe(self, topic: str, qos: int = 0) -> None:
        """Subscribe to an MQTT topic."""
        _LOGGER.debug(f"Subscribing to topic: {topic} with QoS {qos}")
        result, mid = self.client.subscribe(topic, qos)
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise Exception(f"Failed to subscribe to {topic}: {result}")
        self._subscriptions[topic] = qos
        _LOGGER.debug(f"Subscribe initiated with message ID: {mid}")

    async def publish(self, topic: str, payload: Optional[str] = None, 
                     qos: int = 0, retain: bool = False) -> None:
        """Publish an MQTT message."""
        _LOGGER.debug(f"Publishing to topic {topic}: {payload}")
        result, mid = self.client.publish(topic, payload, qos, retain)
        if result == mqtt.MQTT_ERR_NO_CONN and qos > 0:
            _LOGGER.debug(f"Not connected, {topic} will be sent on reconnect")
            return
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise Exception(f"Failed to publish to {topic}: {result}")
        _LOGGER.debug(f"Publish initiated with message ID: {mid}")

    async def get_message(self) -> mqtt.MQTTMessage:
        """Get the next message from the message queue."""
        return await self._message_queue.get()

    async def wait_for_connection(self, timeout: float = 10) -> None:
        """Wait for MQTT connection to be established."""
        try:
            await asyncio.wait_for(self.connected.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"Timeout waiting for MQTT connection to {self.host}")

# Touched every minute while connected, checked by the Docker healthcheck
ALIVE_FILE = Path("/tmp/rakomqtt-alive")
SCENES_TOPIC = "rako/bridge/scenes"


class RakoMQTTBridge:
    MQTT_TOPICS: Final[List[Tuple[str, int]]] = [
        ("rako/room/+/channel/+/set", 1),
        ("rako/room/+/channel/+/command", 1),
        ("rako/room/+/channel/+/position", 1),
        ("rako/room/+/channel/+/travel_time/set", 1),
        ("rako/room/+/channel/+/measure", 1),
    ]

    def __init__(
        self,
        rako_bridge_host: str,
        mqtt_host: str,
        mqtt_port: int = 1883,
        mqtt_user: Optional[str] = None,
        mqtt_password: Optional[str] = None,
        blinds: Optional[BlindsConfig] = None
    ):
        if not rako_bridge_host:
            raise ValueError("Rako bridge host is required")
        
        _LOGGER.info(f"Initializing bridge with Rako host: {rako_bridge_host}")
        self.rako_bridge = RakoBridge(host=rako_bridge_host)
        self.mqtt_client = AsyncioMQTTClient(mqtt_host, mqtt_port, mqtt_user, mqtt_password)
        self.udp_queue: asyncio.Queue[Tuple[str, Dict[str, Any]]] = asyncio.Queue()
        self.channel_manager = ChannelStateManager(self.mqtt_client)
        blinds = blinds or BlindsConfig()
        self.blinds = BlindController(
            publish=self._publish_state,
            send=self.rako_bridge.post_command,
            travel_times=blinds.travel_times,
            default_travel_time=blinds.default_travel_time
        )

        self.buttons = ButtonWatcher(self._publish_event)
        self._saved_scenes: asyncio.Queue[Dict[str, int]] = asyncio.Queue()

    async def _publish_event(self, topic: str, payload: str) -> None:
        await self.mqtt_client.publish(topic, payload, qos=1, retain=False)

    async def _catch_up(self, scenes: Dict[int, int]) -> None:
        """Show scenes that were set while this program was not running.

        Rako keeps the last scene of a room, not its level. So it is only used
        when it differs from the one saved before.
        """
        try:
            saved = await asyncio.wait_for(self._saved_scenes.get(), timeout=3)
        except asyncio.TimeoutError:
            return  # First run
        for room_id, scene in scenes.items():
            if saved.get(str(room_id)) not in (None, scene) and not self.blinds.has(room_id, 0):
                _LOGGER.info(f"Room {room_id} was set to scene {scene} while the bridge was stopped")
                await self.channel_manager.publish_channel_state(room_id, 0, {
                    "state": "ON" if scene else "OFF", "brightness": 255 if scene else 0, "scene": scene
                })

    async def _publish_state(self, topic: str, payload: str) -> None:
        await self.mqtt_client.publish(topic, payload, qos=1, retain=True)

    def _register_rooms(self, rooms: List[RakoRoom]) -> None:
        """Sort channels into blinds and everything else."""
        for room in rooms:
            for channel in room.channels:
                if is_blind(room, channel):
                    self.blinds.add(room.id, channel.id)
                else:
                    self.channel_manager.room_channels.setdefault(room.id, []).append(channel.id)
                if is_relay_light(room, channel):
                    self.channel_manager.relays.add((room.id, channel.id))

    async def _handle_blind_message(self, room_id: int, channel_id: int, kind: str, message: mqtt.MQTTMessage) -> None:
        text = message.payload.decode()
        if kind == "state":
            # Our own saved position, wanted once at startup
            if message.retain:
                await self.blinds.restore(room_id, channel_id, json.loads(text))
            self.mqtt_client.client.unsubscribe(message.topic)
        elif kind == "travel_time":
            # Saved by an earlier run, or set in Home Assistant since
            if message.retain:
                await self.blinds.set_travel_time(room_id, channel_id, float(text))
            self.mqtt_client.client.unsubscribe(message.topic)
        elif kind == "travel_time/set":
            await self.blinds.set_travel_time(room_id, channel_id, float(text))
        elif kind == "measure":
            await self.blinds.measure(room_id, channel_id)
        elif kind == "position":
            await self.blinds.set_position(room_id, channel_id, int(text))
        elif text == "OPEN":
            await self.blinds.open(room_id, channel_id)
        elif text == "CLOSE":
            await self.blinds.close(room_id, channel_id)
        elif text == "STOP":
            await self.blinds.stop(room_id, channel_id)
        else:
            _LOGGER.warning(f"Unknown blind command on {message.topic}: {text}")

    async def _publish_travel_times(self) -> None:
        """Show the configured travel times, after the saved ones have arrived."""
        await asyncio.sleep(3)
        await self.blinds.publish_travel_times()

    async def monitor_level_cache(self) -> None:
        """Publish the stored level of each scene when it changes."""
        _LOGGER.info("Starting level cache monitoring")
        last_cache_state = {}
        last_scenes: Optional[Dict[int, int]] = None
        
        while True:
            try:
                cache_entries = await self.rako_bridge.get_level_cache()
                current_cache_state = {}
                
                for entry in cache_entries:
                    if not entry.active or entry.deleted:
                        continue
                    self.channel_manager.scene_levels[entry.room_id, entry.channel_id] = entry.levels
                        
                    # Create a key for tracking changes
                    cache_key = f"{entry.room_id}:{entry.channel_id}"
                    current_cache_state[cache_key] = entry.levels
                    
                    # Check if this cache entry has changed
                    if cache_key not in last_cache_state or last_cache_state[cache_key] != entry.levels:
                        _LOGGER.debug(f"Level cache changed for room {entry.room_id}, channel {entry.channel_id}")
                        
                        # Publish stored level for each scene
                        for scene_idx, level in enumerate(entry.levels[:4]):  # Only first 4 scenes
                            if level > 0:  # Only publish active scenes
                                scene_num = scene_idx + 1
                                topic = f"rako/room/{entry.room_id}/channel/{entry.channel_id}/scene/{scene_num}/level"
                                payload = {
                                    "brightness": level,
                                    "scene": scene_num,
                                    "source": "level_cache"
                                }
                                await self.mqtt_client.publish(
                                    topic,
                                    json.dumps(payload),
                                    qos=1,
                                    retain=True
                                )
                        
                scenes = await self.rako_bridge.get_scene_cache()
                if scenes:
                    if last_scenes is None:
                        await self._catch_up(scenes)
                    if scenes != last_scenes:
                        await self._publish_state(SCENES_TOPIC, json.dumps(scenes))
                        last_scenes = scenes

                # Only update state if we had changes
                if current_cache_state != last_cache_state:
                    last_cache_state = current_cache_state
                
            except Exception as e:
                _LOGGER.error(f"Level cache monitoring error: {e}")
                
            # Poll every 30 seconds 
            await asyncio.sleep(30)

    @asynccontextmanager
    async def setup_udp_socket(self) -> AsyncIterator[socket.socket]:
        """Setup UDP socket for receiving Rako bridge messages"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        _LOGGER.info(f"Binding UDP socket to port {RakoBridge.port}")
        sock.bind(("", RakoBridge.port))
        sock.setblocking(False)
        try:
            yield sock
        finally:
            sock.close()

    async def watch_rako(self, sock: socket.socket) -> None:
        """Listen for Rako bridge UDP broadcasts"""
        _LOGGER.info("Starting Rako UDP watcher")
        loop = asyncio.get_running_loop()
        
        while True:
            try:
                data = await loop.sock_recv(sock, 256)
                if not data:
                    await asyncio.sleep(0.1)
                    continue
                    
                _LOGGER.debug(f"Received UDP data: {list(data)}")
                report.received(data)
                await self.buttons.handle(list(data))
                processed = RakoBridge.process_udp_bytes(list(data))
                
                if processed:
                    topic, payload = processed
                    _LOGGER.debug(f"Processed UDP data: topic={topic}, payload={payload}")
                    await self.udp_queue.put((topic, payload))
            except Exception as e:
                _LOGGER.error(f"Error in watch_rako: {e}", exc_info=True)
                await asyncio.sleep(1)

    async def process_mqtt_messages(self) -> None:
        """Process incoming MQTT messages"""
        _LOGGER.info("Starting MQTT message processor")

        # Log all subscriptions
        for topic, qos in self.MQTT_TOPICS:
            _LOGGER.info(f"Subscribing to topic: {topic}")
            await self.mqtt_client.subscribe(topic, qos)
        for topic in self.blinds.topics():
            self.mqtt_client.client.subscribe(topic, 1)
        self.mqtt_client.client.subscribe(SCENES_TOPIC, 1)
        travel_times = asyncio.create_task(self._publish_travel_times())  # Kept, or it could be collected

        while True:
            _LOGGER.debug("Waiting for MQTT message...")
            message = await self.mqtt_client.get_message()

            # Add detailed logging of incoming messages
            _LOGGER.debug(f"""MQTT Message received:
                Topic: {message.topic}
                Payload: {message.payload}
                QOS: {message.qos}
                Retain: {message.retain}
                """)

            try:
                if message.topic == SCENES_TOPIC:
                    # Saved by an earlier run, wanted once at startup
                    if message.retain:
                        self._saved_scenes.put_nowait(json.loads(message.payload))
                    self.mqtt_client.client.unsubscribe(SCENES_TOPIC)
                    continue

                match = re.fullmatch(r"rako/room/(\d+)/channel/(\d+)/(command|position|state|travel_time|travel_time/set|measure)",
                                     message.topic)
                if match and self.blinds.has(int(match[1]), int(match[2])):
                    await self._handle_blind_message(int(match[1]), int(match[2]), match[3], message)
                    continue

                if isinstance(message.payload, bytes):
                    payload_str = message.payload.decode('utf-8')
                else:
                    payload_str = str(message.payload)

                _LOGGER.debug(f"Decoded payload: {payload_str}")

                rako_command = RakoCommand.from_mqtt(
                    message.topic,
                    payload_str
                )

                if rako_command:
                    # Use structured logging for commands
                    bridge_logger.info(
                        "Sending command to Rako bridge",
                        extra={
                            'room_id': rako_command.room_id,
                            'channel_id': rako_command.channel_id,
                            'command_type': rako_command.command.name if rako_command.command else 'level_set',
                            'brightness': rako_command.brightness,
                            'scene': rako_command.scene,
                            'mqtt_topic': message.topic
                        }
                    )

                    # Await the post_command coroutine
                    await self.rako_bridge.post_command(rako_command)

                    # Auto-send STOP after FADE commands for blinds/covers
                    # This works around Rako hardware limitation where direction can't be changed
                    # or repeated commands don't work without an explicit STOP in between
                    if rako_command.command in [RakoCommandType.FADE_UP, RakoCommandType.FADE_DOWN]:
                        # Send STOP command immediately after fade starts
                        stop_command = RakoCommand(
                            room_id=rako_command.room_id,
                            channel_id=rako_command.channel_id,
                            command=RakoCommandType.STOP
                        )
                        await self.rako_bridge.post_command(stop_command)
                        _LOGGER.debug(f"Auto-sent STOP after fade command for room {rako_command.room_id}, channel {rako_command.channel_id}")
                else:
                    _LOGGER.warning(f"Could not create RakoCommand from message: {message.topic} {payload_str}")
            except Exception as e:
                _LOGGER.error(f"Error processing MQTT message: {e}", exc_info=True)


    async def publish_status_updates(self) -> None:
        """Publish Rako status updates to MQTT using smart channel management."""
        _LOGGER.info("Starting status update publisher")
        while True:
            try:
                topic, payload = await self.udp_queue.get()
                
                # Extract room and channel IDs from topic
                if '/channel/' in topic:
                    topic_parts = topic.split('/')
                    if len(topic_parts) >= 5:
                        room_id = int(topic_parts[2])
                        channel_id = int(topic_parts[4])
                        
                        # Use structured logging for status updates
                        bridge_logger.info(
                            "Processing channel status update",
                            extra={
                                'room_id': room_id,
                                'channel_id': channel_id,
                                'payload_size': len(json.dumps(payload)),
                                'source': payload.get('source', 'rako_bridge'),
                                'action': payload.get('action', 'state_change')
                            }
                        )
                        
                        if self.blinds.has(room_id, channel_id):
                            await self.blinds.handle_status(room_id, channel_id, payload)
                        else:
                            await self.channel_manager.publish_channel_state(room_id, channel_id, payload)
                    else:
                        _LOGGER.warning(f"Invalid topic format: {topic}")
                else:
                    # Non-channel topics (like bridge status) - publish directly
                    await self.mqtt_client.publish(
                        topic,
                        json.dumps(payload),
                        qos=1,
                        retain=True
                    )
                    
            except Exception as e:
                _LOGGER.error(f"Error publishing status: {e}")
                await asyncio.sleep(1)

    async def maintain_availability(self) -> None:
        """Maintain bridge availability status"""
        _LOGGER.info("Starting availability maintenance")
        availability_topic = "rako/bridge/status"
        while True:
            try:
                await self.mqtt_client.publish(
                    availability_topic,
                    "online",
                    qos=1,
                    retain=True
                )
                if self.mqtt_client.client.is_connected():
                    ALIVE_FILE.touch()
                await asyncio.sleep(60)
            except Exception as e:
                _LOGGER.error(f"Error in availability maintenance: {e}", exc_info=True)
                try:
                    await self.mqtt_client.publish(
                        availability_topic,
                        "offline",
                        qos=1,
                        retain=True
                    )
                except:
                    pass
                raise

    async def shutdown(self) -> None:
        """Perform graceful shutdown of the bridge."""
        _LOGGER.info("Starting graceful shutdown")
        await self.blinds.finish()

        # Set bridge status to offline
        try:
            await self.mqtt_client.publish(
                "rako/bridge/status",
                "offline",
                qos=1,
                retain=True
            )
        except Exception as e:
            _LOGGER.error(f"Error publishing offline status: {e}")

        # Close UDP socket
        if hasattr(self, '_socket'):
            try:
                self._socket.close()
            except Exception as e:
                _LOGGER.error(f"Error closing UDP socket: {e}")

        # Disconnect MQTT
        try:
            await self.mqtt_client.disconnect()
        except Exception as e:
            _LOGGER.error(f"Error disconnecting MQTT: {e}")

        _LOGGER.info("Shutdown completed")

    async def run(self) -> None:
        """Run the combined bridge"""
        _LOGGER.info("Starting RakoMQTT Bridge")
        tasks: List[asyncio.Task] = []

        try:
            async with AsyncExitStack() as stack:
                # Connect to MQTT
                _LOGGER.info("Connecting to MQTT broker...")
                await self.mqtt_client.connect()
                await self.mqtt_client.wait_for_connection(timeout=10)
                sock = await stack.enter_async_context(self.setup_udp_socket())
                _LOGGER.info("MQTT connection established")

                discovery = RakoDiscovery(self.mqtt_client, self.rako_bridge.host)
                self._register_rooms(await discovery.async_publish_discovery_configs())

                # Create tasks
                tasks = [
                    asyncio.create_task(self.watch_rako(sock), name="watch_rako"),
                    asyncio.create_task(self.process_mqtt_messages(), name="process_mqtt"),
                    asyncio.create_task(self.publish_status_updates(), name="publish_status"),
                    asyncio.create_task(self.maintain_availability(), name="maintain_availability"),
                    asyncio.create_task(self.monitor_level_cache(), name="monitor_level_cache"),
                ]

                # Wait for first task to complete or fail
                done, pending = await asyncio.wait(
                    tasks,
                    return_when=asyncio.FIRST_COMPLETED
                )

                # Check if any task failed
                for task in done:
                    if task.exception():
                        raise task.exception()

        except Exception as e:
            _LOGGER.error(f"Bridge crashed: {e}", exc_info=True)
            raise
        finally:
            _LOGGER.info("Starting cleanup")
            # Cancel all running tasks
            for task in tasks:
                if not task.done():
                    _LOGGER.debug(f"Cancelling task: {task.get_name()}")
                    task.cancel()

            if tasks:
                # Wait for tasks to complete with timeout
                try:
                    await asyncio.wait(tasks, timeout=5)
                except asyncio.TimeoutError:
                    _LOGGER.warning("Some tasks did not shut down cleanly")

            # Perform graceful shutdown
            await self.shutdown()
