"""CurveZMQ on a Slurm launch (rank 5, round 63 P7b; design 31 · 01 § The wire, § Authorisation): the keys the
initiator wrote into `run/keys/` (step 6, 0600), the overseer as a CURVE server admitting only the Run's client key
(ZAP, `Gate`), a foreman as that client, and the address the overseer advertises.

A direct launch binds no TCP port and uses none of this (RD5). No key's text is ever logged, put in `.state`, or
written to `live/endpoint`: the endpoint names the address alone."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import socket
import subprocess
from pathlib import Path
from typing import Callable

import zmq
import zmq.asyncio
import zmq.auth.asyncio
from zmq.utils import z85

from core.primitives.errors import HeimdallError

KEYS = Path("run") / "keys"


def _read(record: Path, name: str) -> bytes:
    return (Path(record) / KEYS / name).read_text(encoding="ascii").strip().encode("ascii")


def server(sock: zmq.Socket, record: Path) -> None:
    """`sock` a CURVE server with the Run's server pair."""
    sock.curve_secretkey = _read(record, "server.key_secret")
    sock.curve_publickey = _read(record, "server.key")
    sock.curve_server = True


def client(sock: zmq.Socket, record: Path) -> None:
    """`sock` a CURVE client of the Run's overseer, with the Run's client pair (before it connects)."""
    sock.curve_secretkey = _read(record, "client.key_secret")
    sock.curve_publickey = _read(record, "client.key")
    sock.curve_serverkey = _read(record, "server.key")


class Gate(zmq.auth.asyncio.AsyncioAuthenticator):
    """ZAP for the overseer's context: only the Run's client key is admitted. A refusal calls `refused(address)`,
    which the overseer logs as a Warning `wire.refused` with the peer's address (never its key)."""

    def __init__(self, context: zmq.asyncio.Context, record: Path, refused: Callable[[str], None]):
        super().__init__(context)
        self.allowed_key = _read(record, "client.key")
        self.refused = refused
        self._address = ""

    async def handle_zap_message(self, msg: list[bytes]) -> None:
        if len(msg) >= 4:
            self._address = msg[3].decode("utf-8", "replace")
        await super().handle_zap_message(msg)

    async def _authenticate_curve(self, domain: str, client_key: bytes) -> tuple[bool, bytes]:
        if z85.encode(client_key) == self.allowed_key:
            return True, b"OK"
        self.refused(self._address)
        return False, b"Unknown key"


def gate(context, record: Path, refused: Callable[[str], None]) -> Gate:
    """The overseer's ZAP handler, started on its context and on the running loop: its task answers every handshake,
    so outside a loop none would ever finish."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        raise HeimdallError("the ZAP gate needs a running event loop", where="keys.gate",
                            hint="start the overseer inside the coroutine that serves it") from None
    found = Gate(context, record, refused)
    found.start()
    return found


def advertise(given: str = "") -> str:
    """The address `live/endpoint` names (01 § The wire): `[slurm] advertise` (an address, or an interface name read
    through `ip -j addr`), else the address this host's name resolves to."""
    given = str(given or "").strip()
    if given:
        try:
            ipaddress.ip_address(given)
            return given
        except ValueError:
            pass
        found = _interface(given)
        if found:
            return found
        return socket.gethostbyname(given)              # a host name
    return socket.gethostbyname(socket.gethostname())


def _interface(name: str) -> str:
    """The first IPv4 address of interface `name`, by `ip -j addr`; '' when there is none."""
    try:
        done = subprocess.run(["ip", "-j", "addr", "show", "dev", name], capture_output=True, text=True,
                              encoding="utf-8", timeout=10)
        listed = json.loads(done.stdout or "[]") if done.returncode == 0 else []
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return ""
    for link in listed:
        for info in link.get("addr_info", []):
            if info.get("family") == "inet":
                return info.get("local", "")
    return ""
