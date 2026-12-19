"""The Watch tab (round 63 P9b; design 31 · 06), under Textual's `run_test` over P9a's recorded fixtures
(`tests3/core/watcher/recorded.py`), its refresh stopped (`live=False`): a test ticks it.

- snapshots of each fixture at 120×40 and 80×24 (our own helper, Q1 a);
- a view of 2,000 points scrolls with no `DataTable`, and a change of one row redraws only that row;
- `s`, `p`, `r`, `k` and `c` write asks into `live/asks/`; the app opens no socket;
- `m` shows the methods; `d` leaves and nothing of the Run changes."""

from __future__ import annotations

import asyncio
import hashlib
import socket
import sys
from pathlib import Path

import pytest
from textual.widgets import DataTable

from core.logging.progress import Fraction
from core.logging import state as statemod
from core.ui.app import HeimdallApp
from core.ui.widgets.tables import PointTable
from core.watcher.view import point_view

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import CASES, copy  # noqa: E402
from snap import compare, svg_of  # noqa: E402


def app_on(record: Path) -> HeimdallApp:
    return HeimdallApp(tab="watch", record=record, live=False)


@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
@pytest.mark.parametrize("case", CASES)
def test_the_watch_tab_as_its_snapshot(case, size, scratch):
    record = copy(case, scratch)
    svg = asyncio.run(svg_of(app_on(record), size))
    compare(f"watch-{case}-{size[0]}x{size[1]}", svg.replace(str(scratch), "<SCRATCH>"))


def _points(n: int, moved: int | None = None) -> tuple:
    rows = []
    for i in range(n):
        value = 0.5 if i == moved else 0.25
        rows.append(point_view(statemod.PointRow(point=f"p{i:04d}", state="running",
                                                 progress=Fraction(value=value, method="test"),
                                                 events=statemod.Events(done=10, total=40),
                                                 shards=statemod.Shards())))
    return tuple(rows)


def test_two_thousand_points_scroll_and_one_change_redraws_one_line(scratch):
    record = copy("direct", scratch)

    async def go():
        app = app_on(record)
        async with app.run_test(size=(120, 40)) as pilot:
            table = app.query_one(PointTable)
            assert not app.query(DataTable)
            table.show(_points(2000))
            await pilot.pause()
            table.scroll_to(y=1500, animate=False)
            await pilot.pause()
            assert table.scroll_offset.y == 1500
            table.rendered = 0
            changed = table.show(_points(2000, moved=1502))
            await pilot.pause()
            assert changed == 1
            assert table.rendered == 1                          # that row's line alone
    asyncio.run(go())


def _tree(record: Path) -> dict[str, str]:
    return {str(p.relative_to(record)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(record.rglob("*")) if p.is_file() and "asks" not in p.parts}


@pytest.mark.parametrize("key, verb", [("s", "stop"), ("p", "pause"), ("r", "resume"), ("k", "kill")])
def test_an_ask_key_writes_its_ask(key, verb, scratch, monkeypatch):
    record = copy("direct", scratch)
    opened = []
    monkeypatch.setattr(socket.socket, "connect", lambda self, *a: opened.append(a))

    async def go():
        app = app_on(record)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.press(key)
            await pilot.pause()
    asyncio.run(go())
    written = sorted((record / "live" / "asks").glob("*.ask"))
    assert [p.name.split("-", 1)[1] for p in written] == [f"{verb}.ask"]
    assert opened == []


def test_cancel_asks_for_the_selected_workers_task(scratch):
    record = copy("direct", scratch)

    async def go():
        app = app_on(record)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.press("c")
            await pilot.pause()
    asyncio.run(go())
    (written,) = (record / "live" / "asks").glob("*-cancel.ask")
    assert 'task = "pa"' in written.read_text(encoding="utf-8")


def test_methods_show_and_detach_changes_nothing(scratch):
    record = copy("direct", scratch)
    before = _tree(record)

    async def go():
        app = app_on(record)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.press("m")
            await pilot.pause()
            text = str(app.query_one("#summary-methods").render())
            assert "progress:" in text and "rate:" in text
            await pilot.press("d")
            await pilot.pause()
        return app.return_code
    asyncio.run(go())
    assert _tree(record) == before
