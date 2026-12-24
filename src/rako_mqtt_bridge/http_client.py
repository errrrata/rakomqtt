"""HTTP client with connection pooling for Rako bridge communication."""

import asyncio
import logging
import xml.etree.ElementTree as ET
from typing import Optional, Tuple
from contextlib import asynccontextmanager
from dataclasses import dataclass
import aiohttp
from aiohttp.client_exceptions import ClientError

from .discovery import RakoBridgeInfo, RakoRoom

_LOGGER = logging.getLogger(__name__)


@dataclass  
class BridgeConfiguration:
    """Combined bridge info and rooms from single XML parse."""
    bridge_info: RakoBridgeInfo
    rooms: list[RakoRoom]
    xml_content: str  # Keep raw XML for debugging


class BridgeHTTPClient:
    """HTTP client for Rako bridge with connection pooling and caching."""
    
    def __init__(self, bridge_host: str, timeout: int = 10):
        self.bridge_host = bridge_host
        self.timeout = timeout
        self._session: Optional[aiohttp.ClientSession] = None
        self._config_cache: Optional[BridgeConfiguration] = None
        self._cache_timestamp: Optional[float] = None
        self.cache_ttl = 300  # Cache for 5 minutes
        
    async def __aenter__(self):
        await self._ensure_session()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        
    async def _ensure_session(self):
        """Create HTTP session with connection pooling if not exists."""
        if self._session is None or self._session.closed:
            connector = aiohttp.TCPConnector(
                limit=5,  # Total connection pool size  
                limit_per_host=3,  # Connections per host
                keepalive_timeout=30,
                enable_cleanup_closed=True
            )
            
            timeout = aiohttp.ClientTimeout(
                total=self.timeout,
                connect=5,
                sock_read=self.timeout
            )
            
            self._session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={'User-Agent': 'RakoMQTTBridge/0.3.1'}
            )
            
            _LOGGER.debug(f"Created HTTP session for bridge {self.bridge_host}")
            
    async def close(self):
        """Close HTTP session and cleanup resources."""
        if self._session and not self._session.closed:
            await self._session.close()
            _LOGGER.debug(f"Closed HTTP session for bridge {self.bridge_host}")
            
    async def test_connectivity(self) -> bool:
        """Test connectivity to the Rako bridge."""
        try:
            await self._ensure_session()
            url = f"http://{self.bridge_host}/rako.xml"
            
            _LOGGER.debug(f"Testing connectivity to {url}")
            async with self._session.get(url) as response:
                response.raise_for_status()
                _LOGGER.debug("Bridge connectivity test successful")
                return True
                
        except Exception as e:
            _LOGGER.error(f"Bridge connectivity test failed: {e}")
            return False
            
    async def get_xml_config(self, use_cache: bool = True) -> str:
        """Get XML configuration from bridge with optional caching."""
        if use_cache and self._is_cache_valid():
            _LOGGER.debug("Using cached XML configuration")
            return self._config_cache.xml_content
            
        try:
            await self._ensure_session()
            url = f"http://{self.bridge_host}/rako.xml"
            
            _LOGGER.debug(f"Fetching XML configuration from {url}")
            async with self._session.get(url) as response:
                response.raise_for_status()
                content = await response.text()
                
                _LOGGER.debug(f"Retrieved XML configuration ({len(content)} bytes)")
                return content
                
        except ClientError as e:
            _LOGGER.error(f"HTTP error fetching XML config: {e}")
            raise
        except Exception as e:
            _LOGGER.error(f"Unexpected error fetching XML config: {e}")
            raise
            
    def _is_cache_valid(self) -> bool:
        """Check if cached configuration is still valid."""
        if self._config_cache is None or self._cache_timestamp is None:
            return False
            
        age = asyncio.get_event_loop().time() - self._cache_timestamp
        return age < self.cache_ttl
        
    async def get_bridge_configuration(self, use_cache: bool = True) -> BridgeConfiguration:
        """Get complete bridge configuration (info + rooms) with single HTTP request."""
        if use_cache and self._is_cache_valid():
            _LOGGER.debug("Using cached bridge configuration")
            return self._config_cache
            
        _LOGGER.info(f"Fetching bridge configuration from {self.bridge_host}")
        xml_content = await self.get_xml_config(use_cache=False)
        
        try:
            config = self._parse_configuration(xml_content)
            
            # Cache the result
            self._config_cache = config
            self._cache_timestamp = asyncio.get_event_loop().time()
            
            _LOGGER.info(f"Successfully parsed bridge configuration: "
                        f"{config.bridge_info.host_name} v{config.bridge_info.version}, "
                        f"{len(config.rooms)} rooms")
            return config
            
        except Exception as e:
            _LOGGER.error(f"Failed to parse bridge configuration: {e}")
            raise
            
    def _parse_configuration(self, xml_content: str) -> BridgeConfiguration:
        """Parse XML content into bridge info and rooms."""
        root = ET.fromstring(xml_content)
        
        # Parse bridge info
        info_elem = root.find('info')
        if info_elem is None:
            raise ValueError("No bridge info found in XML")
            
        bridge_info = RakoBridgeInfo(
            version=info_elem.findtext('version', ''),
            build_date=info_elem.findtext('buildDate', ''),
            host_name=info_elem.findtext('hostName', '').strip(),
            host_ip=info_elem.findtext('hostIP', ''),
            host_mac=info_elem.findtext('hostMAC', ''),
            hw_status=info_elem.findtext('hwStatus', ''),
            db_version=info_elem.findtext('dbVersion', '')
        )
        
        # Parse rooms - import here to avoid circular imports
        from .discovery import RakoDiscovery
        discovery = RakoDiscovery(None, self.bridge_host)  # mqtt_client not needed for parsing
        
        rooms = []
        for room_elem in root.findall('.//Room'):
            try:
                room = discovery._parse_room_element(room_elem)
                if room:
                    rooms.append(room)
            except Exception as e:
                _LOGGER.error(f"Failed to parse room element: {e}")
                continue
                
        return BridgeConfiguration(
            bridge_info=bridge_info,
            rooms=sorted(rooms, key=lambda x: x.id),
            xml_content=xml_content
        )
        
    def invalidate_cache(self):
        """Invalidate cached configuration."""
        self._config_cache = None
        self._cache_timestamp = None
        _LOGGER.debug("Bridge configuration cache invalidated")


@asynccontextmanager
async def bridge_http_client(bridge_host: str, timeout: int = 10):
    """Context manager for BridgeHTTPClient with automatic cleanup."""
    client = BridgeHTTPClient(bridge_host, timeout)
    try:
        yield client
    finally:
        await client.close()