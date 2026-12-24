# Connection Management and Lifecycle

## Overview

The Rako MQTT Bridge manages multiple connection types and implements robust lifecycle management to ensure reliable operation. This document details connection management, discovery processes, fallback mechanisms, and lifecycle handling.

## Connection Architecture

```mermaid
graph TD
    A[Bridge Startup] --> B[Bridge Discovery]
    B --> C{Bridge Found?}
    C -->|Yes| D[UDP Connection]
    C -->|No| E[Manual Configuration]
    E --> D
    D --> F{UDP Success?}
    F -->|Yes| G[MQTT Connection]
    F -->|No| H[Telnet Fallback]
    H --> I{Telnet Success?}
    I -->|Yes| G
    I -->|No| J[Connection Failed]
    J --> K[Retry Logic]
    K --> B
    G --> L[Discovery Process]
    L --> M[Operational State]
```

## 1. Bridge Discovery Process

### Automatic Discovery (Default)

#### UDP Broadcast Discovery
```python
# From RakoBridge.py:523-549
def find_bridge() -> Optional[str]:
    """Discover Rako bridge via UDP broadcast."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(5)  # 5 second timeout
    
    for attempt in range(3):  # 3 discovery attempts
        logger.debug(f"Broadcasting attempt #{attempt + 1}")
        sock.sendto(b'D', ('255.255.255.255', 9761))
        
        try:
            response, (host, port) = sock.recvfrom(256)
            logger.info(f"Found Rako bridge at {host}")
            return host
        except socket.timeout:
            logger.debug(f"No response on attempt #{attempt + 1}")
            
    logger.error("Cannot find Rako bridge after 3 attempts")
    return None
```

#### Discovery Protocol Details
```
Request:  ASCII 'D' (0x44) broadcast to 255.255.255.255:9761
Response: Bridge identification data + source IP
Timeout:  5 seconds per attempt
Retries:  3 attempts total
```

### Manual Configuration
If automatic discovery fails, the bridge can be configured manually:

```yaml
# In Home Assistant Add-on configuration
rako_bridge_host: "192.168.1.100"  # Specific IP address
```

### Discovery Troubleshooting
| Issue | Cause | Solution |
|-------|-------|----------|
| No response | Bridge offline | Check bridge power and network |
| Permission denied | Broadcast disabled | Enable UDP broadcast in network |
| Timeout | Network congestion | Increase discovery timeout |
| Wrong IP | Multiple bridges | Use manual configuration |

## 2. UDP Connection Management

### Primary Communication Method

#### Connection Establishment
```python
# From bridge.py:180-190
@asynccontextmanager
async def setup_udp_socket(self) -> AsyncIterator[socket.socket]:
    """Setup UDP socket for Rako bridge communication."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("", 9761))  # Bind to port 9761
    sock.setblocking(False)  # Non-blocking for async operation
    
    try:
        yield sock
    finally:
        sock.close()
```

#### Message Processing Loop
```python  
# From bridge.py:192-214
async def watch_rako(self, sock: socket.socket) -> None:
    """Listen for Rako bridge UDP broadcasts."""
    loop = asyncio.get_running_loop()
    
    while True:
        try:
            data = await loop.sock_recv(sock, 256)
            if data:
                processed = RakoBridge.process_udp_bytes(list(data))
                if processed:
                    topic, payload = processed
                    await self.udp_queue.put((topic, payload))
        except Exception as e:
            logger.error(f"UDP error: {e}")
            await asyncio.sleep(1)  # Prevent tight error loop
```

### UDP Communication Characteristics
- **Protocol**: UDP (User Datagram Protocol)
- **Port**: 9761 (bidirectional)
- **Blocking**: Non-blocking async operation
- **Buffer Size**: 256 bytes
- **Reliability**: Fire-and-forget with acknowledgment

### UDP Error Handling
```python
# UDP-specific error handling
UDP_ERRORS = {
    socket.timeout: "UDP timeout - possible network issue",
    ConnectionResetError: "Bridge reset connection",  
    OSError: "Network interface error",
    PermissionError: "UDP port access denied"
}

# Automatic fallback to telnet on UDP failure
def handle_udp_error(self, error: Exception) -> None:
    logger.warning(f"UDP error: {error}, switching to telnet")
    self._use_telnet = True
```

## 3. Telnet Fallback Connection

### Fallback Mechanism

#### When Telnet is Used
1. UDP connection fails during startup
2. UDP command transmission fails
3. UDP socket errors occur
4. Manual fallback for testing

#### Connection Management
```python
# From telnet_interface.py:19-31
async def connect(self) -> None:
    """Establish telnet connection."""
    try:
        self.reader, self.writer = await asyncio.open_connection(
            self.host, 9761  # Same port as UDP
        )
        self._connected = True
        logger.info(f"Telnet connected to {self.host}:9761")
    except Exception as e:
        logger.error(f"Telnet connection failed: {e}")
        self._connected = False
        raise
```

### Telnet Protocol Implementation

#### Command Format
```python
# From telnet_interface.py:64-79
async def send_scene_command(self, room: int, channel: int, scene: int):
    """Send scene command via telnet."""
    command = f"ROOM{room:02d},CHANNEL{channel:02d},SCENE{scene:02d}".encode()
    
    response = await self.send_command(command)
    if response and b'OK' not in response:
        logger.warning(f"Unexpected telnet response: {response}")
```

#### Connection State Management
```python
class RakoTelnetInterface:
    def __init__(self, host: str, port: int = 9761):
        self.host = host
        self.port = port
        self._connected = False
        self._lock = asyncio.Lock()  # Serialize commands
        
    async def send_command(self, command: bytes) -> Optional[bytes]:
        async with self._lock:  # Prevent concurrent commands
            if not self._connected:
                await self.connect()
            # Send command and return response
```

### Telnet vs UDP Comparison
| Feature | UDP | Telnet |
|---------|-----|---------|
| Speed | Faster | Slower |
| Reliability | Less reliable | More reliable |
| Connection | Connectionless | Connection-based |
| Overhead | Lower | Higher |
| Error Detection | Basic | Built-in TCP |
| Use Case | Primary | Fallback |

## 4. MQTT Connection Management

### MQTT Client Implementation

#### Async MQTT Wrapper
```python
# From bridge.py:16-130
class AsyncioMQTTClient:
    """Thread-safe async wrapper for paho-mqtt."""
    
    def __init__(self, host: str, user: str, password: str):
        self.client = mqtt.Client(protocol=mqtt.MQTTv5)
        self.client.username_pw_set(user, password)
        self.connected = asyncio.Event()
        self._message_queue = asyncio.Queue()
        self._thread_pool = ThreadPoolExecutor(max_workers=1)
```

#### Connection Process
```python
async def connect(self) -> None:
    """Connect to MQTT broker."""
    # Set last will testament
    self.client.will_set(
        "rako/bridge/status",
        "offline", 
        qos=1,
        retain=True
    )
    
    # Connect and start background loop
    self.client.connect(self.host, 1883, 60)
    self.client.loop_start()
    
    # Wait for connection confirmation
    await self.wait_for_connection(timeout=10)
```

### MQTT Connection States
```python
MQTT_STATES = {
    "DISCONNECTED": 0,
    "CONNECTING": 1, 
    "CONNECTED": 2,
    "RECONNECTING": 3,
    "FAILED": 4
}
```

### MQTT Error Handling
- **Connection Loss**: Automatic reconnection via paho-mqtt
- **Message Failure**: QoS-based retry mechanism  
- **Authentication**: Username/password validation
- **Will Messages**: Automatic offline status on disconnect

## 5. HTTP Configuration Access

### HTTP Client for Bridge Configuration

#### Configuration Retrieval
```python
# From discovery.py:169-186
async def _async_get_bridge_info(self) -> RakoBridgeInfo:
    """Get bridge configuration via HTTP."""
    async with aiohttp.ClientSession() as session:
        url = f"http://{self.rako_bridge_host}/rako.xml"
        async with session.get(url, timeout=5) as response:
            response.raise_for_status()
            content = await response.text()
            return parse_bridge_xml(content)
```

#### Cache Access
```python
# Scene cache access
async def get_scene_cache(self) -> List[SceneCacheEntry]:
    """Get current scene states from bridge."""
    url = f"http://{self.host}/scenes.htm"
    # Returns hex-encoded scene data
    
# Level cache access  
async def get_level_cache(self) -> List[LevelCacheEntry]:
    """Get current level states from bridge."""
    url = f"http://{self.host}/levels.htm"
    # Returns hex-encoded level data
```

### HTTP Connection Characteristics
- **Protocol**: HTTP/1.1
- **Port**: 80 (standard HTTP)
- **Timeout**: 5 seconds
- **Usage**: Configuration only (not real-time)
- **Authentication**: None (local network trust)

## 6. Connection Lifecycle Management

### Startup Sequence

```mermaid
sequenceDiagram
    participant Add-on as HA Add-on
    participant Bridge as RakoMQTTBridge
    participant Rako as Rako Bridge
    participant MQTT as MQTT Broker
    
    Add-on->>Bridge: Start Bridge
    Bridge->>Bridge: Read Configuration
    Bridge->>Rako: Discover Bridge (UDP)
    Rako->>Bridge: Discovery Response
    Bridge->>MQTT: Connect to Broker
    MQTT->>Bridge: Connection Confirmed
    Bridge->>Bridge: Setup UDP Socket
    Bridge->>Rako: HTTP Config Request
    Rako->>Bridge: XML Configuration
    Bridge->>MQTT: Publish Discovery Configs
    Bridge->>Bridge: Start Task Manager
    Bridge->>Add-on: Ready Signal
```

### Task Management
```python
# From bridge.py:352-407
async def run(self) -> None:
    """Main bridge execution with concurrent tasks."""
    tasks = []
    
    try:
        async with AsyncExitStack() as stack:
            # Setup connections
            await self.mqtt_client.connect()
            sock = await stack.enter_async_context(self.setup_udp_socket())
            
            # Start discovery
            discovery = RakoDiscovery(self.mqtt_client, self.rako_bridge.host)
            await discovery.async_publish_discovery_configs()
            
            # Create concurrent tasks
            tasks = [
                asyncio.create_task(self.watch_rako(sock)),
                asyncio.create_task(self.process_mqtt_messages()),
                asyncio.create_task(self.publish_status_updates()),
                asyncio.create_task(self.maintain_availability())
            ]
            
            # Wait for first task completion (error or shutdown)
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            
    except Exception as e:
        logger.error(f"Bridge error: {e}")
        raise
    finally:
        await self.shutdown()
```

### Graceful Shutdown
```python
async def shutdown(self) -> None:
    """Perform graceful bridge shutdown."""
    logger.info("Starting graceful shutdown")
    
    # Set bridge offline status
    await self.mqtt_client.publish(
        "rako/bridge/status",
        "offline",
        qos=1,
        retain=True
    )
    
    # Close connections in order
    if hasattr(self, '_socket'):
        self._socket.close()
        
    await self.mqtt_client.disconnect()
    
    if self.rako_bridge._telnet:
        await self.rako_bridge._telnet.disconnect()
        
    logger.info("Shutdown completed")
```

## 7. Connection Monitoring and Health

### Availability Monitoring
```python
# From bridge.py:289-314
async def maintain_availability(self) -> None:
    """Maintain bridge availability status."""
    availability_topic = "rako/bridge/status"
    
    while True:
        try:
            await self.mqtt_client.publish(
                availability_topic,
                "online",
                qos=1,
                retain=True
            )
            await asyncio.sleep(60)  # Heartbeat every 60 seconds
        except Exception as e:
            logger.error(f"Availability error: {e}")
            # Set offline status on error
            await self.mqtt_client.publish(
                availability_topic,
                "offline", 
                qos=1,
                retain=True
            )
            raise
```

### Health Check Indicators
```python
HEALTH_CHECKS = {
    "rako_bridge": {
        "check": "UDP response time < 100ms",
        "critical": True
    },
    "mqtt_broker": {
        "check": "MQTT publish success",
        "critical": True
    },
    "discovery": {
        "check": "Device discovery complete",
        "critical": False
    },
    "telnet_fallback": {
        "check": "Telnet connection available",
        "critical": False
    }
}
```

## 8. Error Recovery and Resilience

### Circuit Breaker Pattern
```python
class ConnectionCircuitBreaker:
    """Circuit breaker for connection failures."""
    
    def __init__(self, failure_threshold=5, timeout=60):
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.last_failure_time = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        
    def call(self, func):
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
            else:
                raise CircuitBreakerOpenError()
                
        try:
            result = func()
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise
```

### Retry Logic
```python
# From RakoBridge.py:577-623
async def post_command(self, rako_command: RakoCommand) -> None:
    """Send command with automatic retry and fallback."""
    for attempt in range(self._command_retries):
        try:
            # Try UDP first
            if not self._use_telnet:
                self.send_udp_command(command_bytes)
                return
        except Exception as e:
            logger.warning(f"UDP failed (attempt {attempt + 1}): {e}")
            self._use_telnet = True
            
        # Fallback to telnet
        if self._telnet:
            try:
                await self._telnet.send_scene_command(...)
                return
            except Exception as e:
                logger.error(f"Telnet failed: {e}")
                self._telnet = None
                
        # Exponential backoff between retries
        if attempt < self._command_retries - 1:
            await asyncio.sleep(2 ** attempt)
            
    raise Exception("All connection methods failed")
```

### Connection Recovery Strategies
| Connection Type | Failure Detection | Recovery Action | Timeout |
|-----------------|-------------------|-----------------|---------|
| UDP | Send timeout | Switch to telnet | 5 seconds |
| Telnet | Connection loss | Reconnect | 10 seconds |
| MQTT | Publish failure | Auto-reconnect | 30 seconds |
| HTTP | Request timeout | Retry with backoff | 5 seconds |

## 9. Performance Optimization

### Connection Pool Management
- **UDP**: Single persistent socket
- **Telnet**: Connection reuse with keep-alive
- **MQTT**: Single persistent connection with QoS
- **HTTP**: Connection per request (stateless)

### Message Queuing
```python
# Async message queues prevent blocking
self.udp_queue: asyncio.Queue[Tuple[str, Dict]] = asyncio.Queue()
self._message_queue: asyncio.Queue[mqtt.MQTTMessage] = asyncio.Queue()
```

### Connection Metrics
```python
CONNECTION_METRICS = {
    "udp_commands_sent": 0,
    "udp_responses_received": 0,
    "telnet_commands_sent": 0,
    "mqtt_messages_published": 0,
    "http_requests_made": 0,
    "connection_failures": 0,
    "average_response_time": 0.0
}
```

This comprehensive connection management documentation provides the technical details needed to understand, troubleshoot, and optimize the bridge's connection handling.