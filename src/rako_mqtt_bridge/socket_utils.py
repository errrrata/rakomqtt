"""Socket utilities and context managers for reliable resource management."""

import socket
import asyncio
import logging
from typing import AsyncIterator, Tuple, Optional
from contextlib import asynccontextmanager

_LOGGER = logging.getLogger(__name__)

QUERY = b"Q"
QUERY_END = b"X\xff"


@asynccontextmanager  
async def broadcast_socket(timeout: float = 5.0) -> AsyncIterator[socket.socket]:
    """Context manager for UDP broadcast socket operations.
    
    Args:
        timeout: Socket timeout in seconds
        
    Yields:
        socket.socket: Configured UDP broadcast socket
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(timeout)
    
    try:
        _LOGGER.debug(f"Created UDP broadcast socket (timeout: {timeout}s)")
        yield sock
    except Exception as e:
        _LOGGER.debug(f"Exception in broadcast socket context: {e}")
        raise
    finally:
        sock.close()
        _LOGGER.debug("Closed UDP broadcast socket")


def _exchange(host: str, port: int, command: bytes, timeout: float) -> bytes:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.sendto(command, (host, port))
        reply = sock.recv(2048)
        if command[:1] == QUERY:
            # The bridge sends the rest to whoever asks next, who would take it for their own answer
            try:
                while not sock.recv(2048).startswith(QUERY_END):
                    pass
            except TimeoutError:
                _LOGGER.debug("The reply to a query had no end")
        return reply


async def udp_query(host: str, port: int, command: bytes, timeout: float = 5.0) -> Optional[bytes]:
    """Send a UDP message and return the reply, or None if there was none."""
    try:
        return await asyncio.to_thread(_exchange, host, port, command, timeout)
    except OSError as e:
        _LOGGER.debug(f"UDP query to {host}:{port} failed: {e!r}")
        return None


async def broadcast_discover(port: int, discovery_message: bytes = b'D', 
                           timeout: float = 5.0, max_responses: int = 5) -> list[Tuple[str, bytes]]:
    """Broadcast discovery and collect responses.
    
    Args:
        port: Target port for broadcast
        discovery_message: Discovery message to broadcast
        timeout: Total discovery timeout
        max_responses: Maximum responses to collect
        
    Returns:
        List of (host, response_data) tuples
    """
    responses = []
    
    try:
        async with broadcast_socket(timeout) as sock:
            _LOGGER.debug(f"Broadcasting discovery on port {port}")
            sock.sendto(discovery_message, ('255.255.255.255', port))
            
            # Collect responses within timeout period
            end_time = asyncio.get_event_loop().time() + timeout
            
            while len(responses) < max_responses and asyncio.get_event_loop().time() < end_time:
                try:
                    remaining_time = end_time - asyncio.get_event_loop().time()
                    if remaining_time <= 0:
                        break
                        
                    sock.settimeout(remaining_time)
                    response_data, addr = sock.recvfrom(256)
                    responses.append((addr[0], response_data))
                    _LOGGER.debug(f"Discovery response from {addr[0]}: {len(response_data)} bytes")
                    
                except socket.timeout:
                    break
                    
    except Exception as e:
        _LOGGER.error(f"Discovery broadcast failed: {e}")
        
    _LOGGER.info(f"Discovery completed: {len(responses)} responses")
    return responses