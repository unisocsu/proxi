#!/usr/bin/env python3
"""Restricted HTTP CONNECT proxy for explicitly approved HTTPS destinations.

This server does not implement SMTP transport, traffic obfuscation, or HTTP URL
forwarding. It only creates CONNECT tunnels to administrator-allowlisted hosts.
"""
from __future__ import annotations

import asyncio
import base64
import hmac
import ipaddress
import logging
import os
import re
import socket

LOG = logging.getLogger("proxi")
HEADER_LIMIT = 16 * 1024
CONNECT_TIMEOUT = 10
IDLE_TIMEOUT = 300
HOST_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)"
    r"(?:\.(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?))*$"
)


def load_config() -> tuple[str, int, str, str, set[str]]:
    bind = os.getenv("PROXI_BIND", "127.0.0.1")
    port = int(os.getenv("PROXI_PORT", "8080"))
    username = os.getenv("PROXI_USERNAME", "")
    password = os.getenv("PROXI_PASSWORD", "")
    raw_hosts = os.getenv("PROXI_ALLOWED_HOSTS", "")
    if not username or not password:
        raise RuntimeError("Set PROXI_USERNAME and PROXI_PASSWORD before starting")
    hosts = {h.strip().lower().rstrip(".") for h in raw_hosts.split(",") if h.strip()}
    if not hosts or any(not HOST_RE.fullmatch(h) for h in hosts):
        raise RuntimeError("PROXI_ALLOWED_HOSTS must contain valid comma-separated DNS names")
    if not 1 <= port <= 65535:
        raise RuntimeError("PROXI_PORT must be between 1 and 65535")
    return bind, port, username, password, hosts


def host_is_allowed(host: str, allowlist: set[str]) -> bool:
    host = host.lower().rstrip(".")
    return any(host == item or host.endswith("." + item) for item in allowlist)


def parse_authority(authority: str) -> tuple[str, int]:
    # DNS names only in this first version; IP literals are deliberately rejected.
    if authority.count(":") != 1:
        raise ValueError("Expected hostname:port")
    host, raw_port = authority.rsplit(":", 1)
    if not HOST_RE.fullmatch(host):
        raise ValueError("Invalid hostname")
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError("Invalid destination port") from exc
    if port != 443:
        raise ValueError("Only destination port 443 is permitted")
    return host.lower().rstrip("."), port


def authenticated(headers: dict[str, str], username: str, password: str) -> bool:
    value = headers.get("proxy-authorization", "")
    scheme, _, token = value.partition(" ")
    if scheme.lower() != "basic" or not token:
        return False
    try:
        decoded = base64.b64decode(token, validate=True).decode("utf-8")
    except Exception:
        return False
    return hmac.compare_digest(decoded, f"{username}:{password}")


async def resolve_public(host: str, port: int) -> tuple[str, int]:
    loop = asyncio.get_running_loop()
    infos = await asyncio.wait_for(
        loop.getaddrinfo(host, port, type=socket.SOCK_STREAM), timeout=CONNECT_TIMEOUT
    )
    addresses = {item[4][0] for item in infos}
    if not addresses:
        raise OSError("Destination did not resolve")
    parsed = [ipaddress.ip_address(addr) for addr in addresses]
    if any(not ip.is_global for ip in parsed):
        raise PermissionError("Non-public destination address is not permitted")
    # Connect to the vetted numeric address to avoid a second DNS lookup.
    return sorted(addresses)[0], port


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while True:
            data = await asyncio.wait_for(reader.read(65536), timeout=IDLE_TIMEOUT)
            if not data:
                break
            writer.write(data)
            await writer.drain()
        try:
            writer.write_eof()
        except (AttributeError, OSError, RuntimeError):
            pass
    except (asyncio.TimeoutError, ConnectionError):
        pass


async def handle_client(
    client_reader: asyncio.StreamReader,
    client_writer: asyncio.StreamWriter,
    username: str,
    password: str,
    allowlist: set[str],
) -> None:
    upstream_writer = None
    peer = client_writer.get_extra_info("peername")
    try:
        raw = await asyncio.wait_for(
            client_reader.readuntil(b"\r\n\r\n"), timeout=10
        )
        if len(raw) > HEADER_LIMIT:
            raise ValueError("Headers too large")
        lines = raw.decode("iso-8859-1").split("\r\n")
        parts = lines[0].split(" ")
        if (
            len(parts) != 3
            or parts[0].upper() != "CONNECT"
            or parts[2] not in ("HTTP/1.0", "HTTP/1.1")
        ):
            client_writer.write(
                b"HTTP/1.1 405 Method Not Allowed\r\nConnection: close\r\n\r\n"
            )
            await client_writer.drain()
            return

        headers: dict[str, str] = {}
        for line in lines[1:]:
            if not line:
                continue
            key, sep, value = line.partition(":")
            if not sep:
                raise ValueError("Malformed header")
            headers[key.strip().lower()] = value.strip()

        if not authenticated(headers, username, password):
            client_writer.write(
                b"HTTP/1.1 407 Proxy Authentication Required\r\n"
                b"Proxy-Authenticate: Basic realm=\"Proxi\"\r\n"
                b"Connection: close\r\n\r\n"
            )
            await client_writer.drain()
            return

        host, port = parse_authority(parts[1])
        if not host_is_allowed(host, allowlist):
            client_writer.write(
                b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n"
            )
            await client_writer.drain()
            LOG.warning("Blocked destination host=%s peer=%s", host, peer)
            return

        ip, port = await resolve_public(host, port)
        upstream_reader, upstream_writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port), timeout=CONNECT_TIMEOUT
        )
        client_writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await client_writer.drain()
        LOG.info("CONNECT allowed host=%s peer=%s", host, peer)

        await asyncio.gather(
            pipe(client_reader, upstream_writer),
            pipe(upstream_reader, client_writer),
        )
    except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError) as exc:
        LOG.info("Rejected malformed request peer=%s reason=%s", peer, exc)
        if not client_writer.is_closing():
            client_writer.write(
                b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n"
            )
            try:
                await client_writer.drain()
            except ConnectionError:
                pass
    except PermissionError as exc:
        LOG.warning("Blocked destination peer=%s reason=%s", peer, exc)
        if not client_writer.is_closing():
            client_writer.write(
                b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n"
            )
            try:
                await client_writer.drain()
            except ConnectionError:
                pass
    except (OSError, asyncio.TimeoutError) as exc:
        LOG.warning("Upstream connection failed peer=%s reason=%s", peer, exc)
        if not client_writer.is_closing():
            client_writer.write(
                b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n"
            )
            try:
                await client_writer.drain()
            except ConnectionError:
                pass
    finally:
        if upstream_writer is not None:
            upstream_writer.close()
            try:
                await upstream_writer.wait_closed()
            except OSError:
                pass
        client_writer.close()
        try:
            await client_writer.wait_closed()
        except OSError:
            pass


async def main() -> None:
    logging.basicConfig(
        level=os.getenv("PROXI_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    bind, port, username, password, allowlist = load_config()
    server = await asyncio.start_server(
        lambda r, w: handle_client(r, w, username, password, allowlist),
        bind,
        port,
        limit=HEADER_LIMIT,
    )
    LOG.info(
        "Restricted CONNECT proxy listening on %s:%s; allowlist=%s",
        bind,
        port,
        sorted(allowlist),
    )
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
