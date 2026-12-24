"""The Watch page (round 68; design 34 § Watch), under `run_test` over the watcher's recorded Runs
(`tests/core/watcher/recorded.py`), its refresh stopped (`live=False`): a test ticks it.

- each recorded Run as its snapshot, wide and at 80×24;
- the keys write asks, and what ends something asks first; with nothing in focus they work as well;
- the app opens no socket, and leaving it changes nothing of the Run;
- a foreman's numbers are those it wrote; a Run of 2,000 points draws only the lines in view."""

from __future__ import annotations

import asyncio
import hashlib
import socket
import sys
from pathlib import Path

import pytest
from textual.content import Content

from core.cli import app as cliapp
from core.cli import parse
from core.logging import state as statemod
from core.logging.progress import Fraction
from core.logging.rate import Rate
from core.ui import formatting as fmt
from core.ui import settings
from core.ui.app import HeimdallApp
from core.ui.chrome import AskScreen
from core.ui.screens.logs import TaskLogScreen
from core.ui.run_lines import tool_rows, word_of
from core.ui.screens.watch import ForemanCard
from core.ui.widgets.rows import Rows
from core.watcher.view import ToolView, point_view

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import CASES, copy, plant_task_logs  # noqa: E402
from snap import color_mode, compare, svg_of  # noqa: E402,F401  (pytest fixture)


@pytest.fixture(autouse=True)
def alone(monkeypatch):
    """No Run but the one given, no errand beside it, and times that do not depend on today or the machine's zone."""
    monkeypatch.setattr("core.ui.runs_facts.runs.scan", lambda *a, **k: [])
    monkeypatch.setattr("core.ui.runs_facts.runs.records_folders", lambda *a, **k: [])
    monkeypatch.setattr("core.ui.errand_facts.errands", lambda: [])
    monkeypatch.setattr(fmt, "when", lambda stamp, now=None: "then")
    monkeypatch.setattr(fmt, "clock", lambda ms: "12:00:00")


def app_on(record: Path) -> HeimdallApp:
    return HeimdallApp(cliapp.commands_of(parse.parser()), page="watch", record=record, given=settings.defaults(), live=False)


def on(record: Path, do, size=(150, 46)):
    async def go():
        app = app_on(record)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            await app.workers.wait_for_complete()
            await pilot.pause()
            return await do(app, pilot)
    return asyncio.run(go())


@pytest.mark.parametrize("size", [(150, 46), (80, 24)])
@pytest.mark.parametrize("case", CASES)
def test_a_run_as_its_snapshot(case, size, scratch, monkeypatch):
    monkeypatch.setattr("core.primitives.paths.find_work", lambda *a, **k: None)
    record = copy(case, scratch / "Demo" / "jets")

    async def settled(pilot):
        await pilot.app.workers.wait_for_complete()
        await pilot.pause()
    svg = asyncio.run(svg_of(app_on(record), size, before=settled))
    compare(f"watch-{case}-{size[0]}x{size[1]}", svg.replace(str(scratch), "<SCRATCH>"))


def asks_of(record: Path) -> list[str]:
    return [p.name.split("-", 1)[1] for p in sorted((record / "live" / "asks").glob("*.ask"))]


@pytest.mark.parametrize("focus", [True, False], ids=["focus", "no-focus"])
@pytest.mark.parametrize("key, verb, asked", [("s", "stop", True), ("p", "pause", False), ("r", "resume", False)])
def test_an_ask_key_writes_its_ask(key, verb, asked, focus, scratch, monkeypatch):
    record = copy("direct", scratch)
    opened = []
    monkeypatch.setattr(socket.socket, "connect", lambda self, *a: opened.append(a))

    async def do(app, pilot):
        if not focus:                                  # as right after a launch, before the foremen's cards are there
            app.set_focus(None)
        await pilot.press(key)
        await pilot.pause()
        assert isinstance(app.screen, AskScreen) == asked
        if asked:
            assert asks_of(record) == [] and "What runs now finishes" in app.screen.about
            await pilot.press("y")
            await pilot.pause()
    on(record, do)
    assert asks_of(record) == [f"{verb}.ask"] and opened == []


def test_a_question_left_with_escape_asks_nothing(scratch):
    record = copy("direct", scratch)

    async def do(app, pilot):
        await pilot.press("s", "escape")
        await pilot.pause()
        assert not isinstance(app.screen, AskScreen)
    on(record, do)
    assert asks_of(record) == []


def test_kill_only_after_stop(scratch):
    record = copy("direct", scratch)

    async def do(app, pilot):
        await pilot.press("k")
        await pilot.pause()
        return isinstance(app.screen, AskScreen)
    assert on(record, do) is False and asks_of(record) == []


def test_cancel_is_of_the_worker_under_the_cursor(scratch):
    record = copy("direct", scratch)

    async def do(app, pilot):
        await pilot.press("c")                         # on the foreman's head: no task there
        await pilot.pause()
        assert not isinstance(app.screen, AskScreen)
        await pilot.press("down", "c")
        await pilot.pause()
        assert "pa" in app.screen.question
        await pilot.press("y")
        await pilot.pause()
    on(record, do)
    (written,) = (record / "live" / "asks").glob("*-cancel.ask")
    assert 'task = "pa"' in written.read_text(encoding="utf-8")


def _tree(record: Path) -> dict[str, str]:
    return {str(p.relative_to(record)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(record.rglob("*")) if p.is_file()}


def test_looking_and_leaving_changes_nothing(scratch):
    record = copy("direct", scratch)
    before = _tree(record)

    async def do(app, pilot):
        await pilot.press("m", "o", "g", "f", "enter", "plus", "minus", "t", "q")
        await pilot.pause()
    on(record, do)
    assert _tree(record) == before


def test_methods_are_shown(scratch):
    async def do(app, pilot):
        await pilot.press("m")
        await pilot.pause()
        return str(app.query_one("#head").render())
    said = on(copy("direct", scratch), do)
    assert "progress:" in said and "rate:" in said


def test_a_workers_logs_open_and_escape_goes_back(scratch):
    record = copy("direct", scratch)
    plant_task_logs(record)

    async def do(app, pilot):
        await pilot.press("down", "l")
        await pilot.pause()
        assert isinstance(app.screen, TaskLogScreen)
        text = app.screen.text()
        await pilot.press("+")
        await pilot.pause()
        warned = app.screen.text()
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, TaskLogScreen)
        return text, warned
    text, warned = on(record, do)
    assert "PYTHIA Process Initialization" in text and "pythia warned (3x): PDF out of range" in text
    assert "Event 1000" not in warned and "PDF out of range" in warned


def test_logs_with_no_worker_chosen_are_the_staffs(scratch):
    async def do(app, pilot):
        await pilot.press("l")
        await pilot.pause()
        return app.watch_page.current
    assert on(copy("direct", scratch), do) == "log"


def test_an_ended_runs_foremen_are_not_said_to_be_gone(scratch):
    async def do(app, pilot):
        return "\n".join(card.text() for card in app.query(ForemanCard))
    said = on(copy("finished", scratch), do)
    assert said and "GONE" not in said and "busy" not in said and "finished" in said


def _points(n: int) -> tuple:
    return tuple(point_view(statemod.PointRow(point=f"p{i:04d}", state="open", holder="w", progress=Fraction(value=0.25, method="test"),
                                              events=statemod.Events(done=10, total=40), shards=statemod.Shards())) for i in range(n))


def test_two_thousand_points_draw_only_the_lines_in_view(scratch):
    from dataclasses import replace

    async def do(app, pilot):
        page = app.watch_page
        await pilot.press("o")
        page.now = replace(page.now, points=_points(2000))
        await page.draw_points()
        await pilot.pause()
        rows = page.query_one("#points", Rows)
        rows._made.clear()
        await pilot.press("end")
        await pilot.pause()
        assert rows.cursor == "p1999" and rows.parent.scroll_offset.y > 1500
        return len(rows._made)
    assert 0 < on(copy("direct", scratch), do) < 150


@pytest.mark.parametrize("waiting, said", [(2, "2 spares, waiting"), (1, "1 spare, waiting"), (0, "")])
def test_an_open_points_waiting_spares_are_said(waiting, said, scratch):
    row = point_view(statemod.PointRow(point="p", state="open", progress=Fraction(value=0.0, method="test"), events=statemod.Events(total=40),
                                       shards=statemod.Shards(quorum=3, total=5, waiting=waiting)))

    async def do(app, pilot):
        return app.watch_page.point(row, "waiting")
    line = on(copy("direct", scratch), do)
    assert said in line and ("spare" in line) == bool(waiting)


@pytest.mark.parametrize("value, whole, said", [(48, False, "48.0"), (812.34, False, "812.3"), (380, True, "380"), (999.96, False, "1.0k"),
                                                (12_652, False, "12.7k"), (123_400, True, "123.4k"), (999_960, True, "1.0M"),
                                                (10_000_000, True, "10.0M"), (2_500_000_000, True, "2.5B"), (None, True, "—")])
def test_a_number_takes_six_cells_whatever_its_size(value, whole, said):
    assert fmt.fixed(value, whole) == f"{said:>6}"


def test_a_tasks_tools_stand_in_columns_as_wide_as_their_own_states():
    def rows(*states):
        tools = tuple(ToolView(tag=tag, group=0, phase=state, state="running", count=n, total=10_000_000, rate=Rate(value=r, unit="ev/s", method=""),
                               eta_s=60.0, spinner=False) for tag, state, n, r in zip(("pythia", "rivet.10"), states, (380, 4_100_000), (48, 12_700)))
        return [Content.from_markup(line).plain for line in tool_rows(tools, True, False, 23, 100)]
    first, second = rows("generating", "analysing")
    assert first.index("ev/s") == second.index("ev/s") and first.index("10.0M") == second.index("10.0M")
    assert first.partition("│ ")[2].startswith("pythia    GENERATING    48.0 ev/s") and "ETA 01:00" in first.partition("│")[0]
    assert rows("running", "prep")[0].index("ev/s") == first.index("ev/s") - 3
    assert max(map(len, rows("generating", "analysing"))) <= 100


# ── what it shows is what is (round 67.2) ──

def test_an_ended_run_is_not_asked_to_stop(scratch):
    record = copy("finished", scratch)

    async def do(app, pilot):
        for key in "sprkc":
            await pilot.press(key)
            await pilot.pause()
            assert not isinstance(app.screen, AskScreen), key
        return [key for key, _ in app.watch_page.KEYS]
    keys = on(record, do)
    assert not {"s", "p", "r", "c"} & set(keys) and "l" in keys
    assert not (record / "live" / "asks").is_dir() or asks_of(record) == []


def test_a_run_whose_state_is_gone_says_since_when(scratch, monkeypatch):
    async def do(app, pilot):
        page = app.watch_page
        head = lambda: page.query_one("#head").said
        monkeypatch.setattr("core.ui.screens.watch.view.watch", lambda *a, **k: None)
        await page.tick()
        first = head()                                 # the moment between two launches: nothing is said
        page.missed -= 60
        await page.tick()
        return first, head()
    first, then = on(copy("direct", scratch), do)
    assert "not read since" not in first and "not read since 12:00:00" in then


def test_every_live_run_is_offered_however_many_came_after(scratch):
    from types import SimpleNamespace

    from core.watcher.runs import RunEntry

    async def do(app, pilot):
        old = RunEntry(record=scratch / "records/A/E/01_long", records=scratch / "records", aer="A/E/01_long", state="live", at="2026-01-01T00:00:00+00:00", attempt=1)
        new = [RunEntry(record=scratch / f"records/A/E/{n}_x", records=scratch / "records", aer=f"A/E/{n}_x", state="done", at="2026-01-02T00:00:00+00:00", attempt=1)
               for n in range(41)]
        app.found = SimpleNamespace(entries=[*new, old])
        shown = []
        app.watch_page.query_one("#pick-run").show = lambda title, choices, **k: shown.extend(c.value for c in choices)
        app.watch_page.offer()
        return shown
    shown = on(copy("direct", scratch), do)
    assert shown[0].endswith("01_long") and len(shown) == 30


def test_a_long_log_line_is_read_whole_and_reached_by_key(scratch):
    from core.watcher import logs as logsmod
    text = " ".join(f"word{n}" for n in range(60)) + " END"

    async def do(app, pilot):
        page = app.watch_page
        await pilot.press("g")
        await pilot.pause()
        page.staff_log.lines = [logsmod.Line(n, 2, "x", "overseer", None, text) for n in range(40)]
        await page.draw_log()
        await pilot.pause()
        rows, box = page.query_one("#log", Rows), page.query_one("#v-log")
        opened = box.scroll_offset.y, box.max_scroll_y
        page.staff_log.lines.append(logsmod.Line(40_000_000, 2, "x", "overseer", None, "the newest"))
        await page.draw_log()
        await pilot.pause()
        followed, last = box.is_vertical_scroll_end, "the newest" in rows.text().splitlines()[-1]
        await pilot.press("pageup")
        await pilot.pause(.5)
        up = box.scroll_offset.y
        page.staff_log.lines.append(logsmod.Line(41_000_000, 2, "x", "overseer", None, "newer still"))
        await page.draw_log()
        await pilot.pause()
        return rows.text().count("END"), opened, followed, last, up, box.scroll_offset.y, box.max_scroll_y
    ends, (at, most), followed, last, up, left, end = on(copy("direct", scratch), do, size=(80, 24))
    assert ends == 40 and at == most > 0               # it opens at its newest line, the last one (V767)
    assert followed and last and up < end and left == up          # follows from there; scrolled up, it stays


def test_a_tasks_log_follows_and_says_what_it_leaves_out(scratch, monkeypatch):
    monkeypatch.setattr("core.ui.screens.logs.SHOWN", 3)
    record = copy("direct", scratch)
    plant_task_logs(record)

    async def do(app, pilot):
        await pilot.press("down", "l")
        await pilot.pause()
        screen = app.screen
        title = str(screen.query_one("#task-logs-title").render())
        folder = next((record / "logs").glob("*/points/pa"))
        (folder / "late.1.log").write_text("a line of now\n", encoding="utf-8")
        screen.follow()
        await pilot.pause()
        return title, screen.text()
    title, text = on(record, do)
    assert "the newest 3 of 4 lines" in title and "a line of now" in text


def test_a_tool_that_counts_nothing_shows_its_last_line():
    """An integration has no total: what it last said, cut to the row, in place of "nothing counted yet"."""
    tool = ToolView(tag="sherpa:prepare", group=0, phase="integrating", state="running", count=None, total=None, rate=None,
                    eta_s=None, spinner=True, line="full optimization:  ( 2s elapsed / 47s left ) [14:20:53] " + "x" * 200)
    (row,) = [Content.from_markup(line).plain for line in tool_rows((tool,), True, False, 23, 100)]
    assert "INTEGRATING" in row and "47s left" in row and "nothing counted" not in row and len(row) <= 100
    assert word_of(tool) == "INTEGRATING"
