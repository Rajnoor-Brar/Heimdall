"""CurveZMQ on a Slurm launch (round 63 P7b; design 31 · 01 § The wire, § Authorisation), over real sockets on
`tcp://127.0.0.1`: the overseer a CURVE server whose ZAP admits only the Run's client key, `live/endpoint` naming
the advertised address, a peer with any other key refused and logged by its address, and no key's text in any file
the Run writes. A direct launch binds no TCP port (RD5)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import zmq
import zmq.asyncio

from core.cli.staff import binds
from core.execution import initiator, keys, wire
from core.execution.overseer import Overseer
from core.primitives.errors import HeimdallError
from graphs import RUN, made, point, task


def secured(scratch: Path) -> Overseer:
    made(scratch, [task("pa")], [point("pa")]).close()
    initiator.write_keys(scratch / "run" / "keys")
    ov = Overseer(scratch, 1, desk="tcp://127.0.0.1:*", beats="tcp://127.0.0.1:*", context=zmq.asyncio.Context(),
                  settings={}, workdir=scratch / "work", complete=lambda spec: None, level=3, secure=True,
                  advertise="127.0.0.1")
    ov.start()
    return ov


def dealer(ov: Overseer, who: str, *, setup) -> zmq.asyncio.Socket:
    sock = ov.context.socket(zmq.DEALER)
    sock.setsockopt(zmq.IDENTITY, who.encode())
    sock.setsockopt(zmq.LINGER, 0)
    setup(sock)
    sock.connect(ov.desk_at)
    return sock


async def turns_until(ov: Overseer, done, seconds: float = 10.0):
    """Turns until `done()` (awaited when it is a coroutine function), within `seconds`: every pass yields to the loop,
    so the Gate's ZAP task runs."""
    loop = asyncio.get_running_loop()
    end = loop.time() + seconds
    while True:
        found = done()
        if asyncio.iscoroutine(found):
            found = await found
        if found:
            return
        assert loop.time() < end, "nothing came"
        await ov.desk.poll(50)
        ov.turn()
        ov.flush()
        await asyncio.sleep(0)


def key_texts(record: Path) -> list[bytes]:
    return [p.read_bytes().strip() for p in (record / "run" / "keys").iterdir()]


def test_the_runs_client_is_welcomed_and_another_key_is_refused_by_its_address(scratch):
    refused: list[dict] = []
    started: list[Overseer] = []

    async def go():
        ov = secured(scratch)                          # on the running loop, as staff starts it: the Gate's ZAP runs there
        started.append(ov)
        logged = ov.log.log

        def log(crit, code, **args):
            if code == "wire.refused":
                refused.append(args)
            return logged(crit, code, **args)
        ov.log.log = log
        assert ov.desk_at.startswith("tcp://127.0.0.1:") and not ov.desk_at.endswith(":*")
        endpoint = (scratch / "live" / "endpoint").read_text(encoding="utf-8")
        assert f'desk     = "{ov.desk_at}"' in endpoint
        ours = dealer(ov, "f01", setup=lambda s: keys.client(s, scratch))
        await ours.send(wire.Sender(RUN, "f01").wrap(wire.Hello(who="f01", host="h", pid=1, slots=1)))
        got: list = []

        async def heard():
            if await ours.poll(0):
                got.append(wire.decode(await ours.recv()).body)
            return bool(got)
        await turns_until(ov, heard)
        assert isinstance(got[0], wire.Welcome)

        public, secret = zmq.curve_keypair()                         # a peer that knows the server, not the client key

        def stranger(sock):
            sock.curve_secretkey, sock.curve_publickey = secret, public
            sock.curve_serverkey = (scratch / "run" / "keys" / "server.key").read_text(encoding="ascii").strip().encode()
        other = dealer(ov, "f02", setup=stranger)
        await other.send(wire.Sender(RUN, "f02").wrap(wire.Hello(who="f02", host="h", pid=2, slots=1)))
        await turns_until(ov, lambda: refused)
        assert refused[0]["peer"] == "127.0.0.1"
        assert not await other.poll(200)                              # it never reached the desk
        ours.close()
        other.close()

    try:
        asyncio.run(go())
    finally:
        for ov in started:
            ov.close()
            ov.context.term()
    texts = key_texts(scratch)
    for path in scratch.rglob("*"):
        if path.is_file() and (path.suffix in (".avro", ".state", ".std") or path.name == "endpoint"):
            data = path.read_bytes()
            assert not any(t in data for t in texts), f"a key's text in {path}"


def test_a_direct_launch_binds_no_tcp_port(scratch):
    desk, beats = binds(None, scratch)
    assert desk.startswith("ipc://") and beats.startswith("ipc://")
    assert binds({"port": 7400}, scratch) == ("tcp://*:7400", "tcp://*:7401")
    assert binds({}, scratch) == ("tcp://*:*", "tcp://*:*")


def test_advertise_takes_an_address_or_an_interface():
    assert keys.advertise("10.1.2.3") == "10.1.2.3"
    assert keys.advertise("lo") == "127.0.0.1"
    assert keys.advertise("")                                          # this host's name, resolved


def test_the_gate_refuses_to_start_outside_a_running_loop(scratch):
    made(scratch, [task("pa")], [point("pa")]).close()
    initiator.write_keys(scratch / "run" / "keys")
    context = zmq.asyncio.Context()
    try:
        with pytest.raises(HeimdallError, match="running event loop"):
            keys.gate(context, scratch, lambda address: None)
    finally:
        context.term()
