"""Socket utilities and context managers for reliable resource management."""

import socket
import asyncio
import logging
from typing import AsyncIterator, Tuple, Any, Optional
from contextlib import asynccontextmanager

_LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def udp_socket(host: str, port: int, timeout: float = 5.0) -> AsyncIterator[socket.socket]:
    """Context manager for UDP socket operations with proper cleanup.
    
    Args:
        host: Target host for socket operations
        port: Target port for socket operations  
        timeout: Socket timeout in seconds
        
    Yields:
        socket.socket: Configured UDP socket
        
    Ensures proper socket cleanup even if exceptions occur.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    
    try:
        _LOGGER.debug(f"Created UDP socket for {host}:{port} (timeout: {timeout}s)")
        yield sock
    except Exception as e:
        _LOGGER.debug(f"Exception in UDP socket context: {e}")
        raise
    finally:
        sock.close()
        _LOGGER.debug(f"Closed UDP socket for {host}:{port}")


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


async def udp_query(host: str, port: int, command: bytes, 
                   response_size: int = 2048, timeout: float = 5.0) -> Optional[bytes]:
    """Send UDP query and receive response with proper resource management.
    
    Args:
        host: Target host
        port: Target port  
        command: Command bytes to send
        response_size: Maximum response size to receive
        timeout: Operation timeout
        
    Returns:
        bytes: Response data or None if timeout/error
    """
    try:
        async with udp_socket(host, port, timeout) as sock:
            _LOGGER.debug(f"Sending UDP query to {host}:{port}: {command.hex()}")
            sock.sendto(command, (host, port))
            
            response_data, addr = sock.recvfrom(response_size)
            _LOGGER.debug(f"Received UDP response from {addr}: {len(response_data)} bytes")
            return response_data
            
    except socket.timeout:
        _LOGGER.debug(f"UDP query to {host}:{port} timed out")
        return None
    except Exception as e:
        _LOGGER.error(f"UDP query to {host}:{port} failed: {e}")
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