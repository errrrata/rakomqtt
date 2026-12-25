"""Replies from the Rako bridge."""
import asyncio
import socket
import threading
import time

from rako_mqtt_bridge.socket_utils import udp_query


def test_query_reads_up_to_the_end() -> None:
    """What is left unread would be taken for the answer to the next command."""
    sent: list[bytes] = []

    def bridge() -> None:
        _, sender = server.recvfrom(256)
        for reply in (b"X\x04levels", b"Cscenes", b"X\xff\x00\x49\xb8"):
            sent.append(reply)
            server.sendto(reply, sender)
            time.sleep(0.05)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(("127.0.0.1", 0))
        thread = threading.Thread(target=bridge)
        thread.start()
        reply = asyncio.run(udp_query("127.0.0.1", server.getsockname()[1], b"\x51\x21", timeout=2))
        assert reply == b"X\x04levels"
        assert len(sent) == 3
        thread.join()
