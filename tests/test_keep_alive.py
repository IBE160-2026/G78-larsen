"""Retro F8a: the backend keeps an idle connection open past uvicorn's default 5 s, so a client that reuses it (the
test clients, Caddy in production) never sends a request into a connection the server is closing."""

from __future__ import annotations

import socket
import time
from urllib.parse import urlsplit

from booking_platform import KEEP_ALIVE_SECONDS


def _get_health(sock: socket.socket, host: str) -> bytes:
    sock.sendall(f"GET /api/health HTTP/1.1\r\nHost: {host}\r\n\r\n".encode())
    data = b""
    while b"\r\n\r\n" not in data:
        data += _recv(sock)
    head, body = data.split(b"\r\n\r\n", 1)
    fields = dict(line.split(b":", 1) for line in head.split(b"\r\n")[1:])
    length = int(next(v for k, v in fields.items() if k.lower() == b"content-length"))
    while len(body) < length:  # read the whole body, so the next response starts clean
        body += _recv(sock)
    return head.split(b"\r\n", 1)[0]


def _recv(sock: socket.socket) -> bytes:
    chunk = sock.recv(4096)
    assert chunk, "the server closed the connection without a response"
    return chunk


def test_keep_alive_outlasts_the_proxys_idle_time():
    assert KEEP_ALIVE_SECONDS > 120  # Caddy's default idle time for upstream connections is 2 minutes


def test_an_idle_connection_still_answers_after_six_seconds(server):
    url = urlsplit(server)
    with socket.create_connection((url.hostname, url.port), timeout=10) as sock:
        assert _get_health(sock, url.netloc).endswith(b" 200 OK")
        time.sleep(6)  # past uvicorn's default of 5 s
        assert _get_health(sock, url.netloc).endswith(b" 200 OK")  # same socket, not a new connection
