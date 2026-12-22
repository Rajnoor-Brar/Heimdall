"""The app's other pages (round 68; design 34): the Run page edits a line and launches it, the Runs page keeps the
Run chosen, a command page runs its command; the frame's keys; and nothing in the app for a name it does not have."""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
from pathlib import Path

import pytest

from core.cli import app as cliapp
from core.cli import parse
from core.ui import commands, errand_facts, settings
from core.ui.app import LAUNCHED, HeimdallApp
from core.ui.chrome import KeysScreen, PlanScreen
from core.ui.screens.run import Configurations, Options
from core.ui.screens.runs import Entry
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Picker
from core.watcher import runs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import FIXTURES  # noqa: E402


def attempts(record: Path, **end) -> None:
    lines = [{"format": 1, "kind": "begin", "attempt": 1, "at": "2026-01-01T10:00:00+00:00", "scheduler": "direct", "host": "h"}]
    if end:
        lines.append({"format": 1, "kind": "end", "attempt": 1, "at": "2026-01-01T11:00:00+00:00", "elapsed_s": 60.0, **end})
    (record / "logs").mkdir(parents=True, exist_ok=True)
    (record / "logs" / "attempts.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


@pytest.fixture
def records(scratch, monkeypatch):
    folder = scratch / "records"
    for case, aer in (("direct", "Demo/jets/02_pdf"), ("finished", "Demo/jets/01_single"), ("finished", "Demo/seed_sweep/01_default")):
        shutil.copytree(FIXTURES / case, folder / aer)
        attempts(folder / aer, **({} if case == "direct" else {"verdict": "done", "points": {"complete": 3, "failed": 0}}))
    monkeypatch.setattr(runs, "records_folders", lambda *a, **k: [folder.resolve()])
    return folder


def on(do, page="run", size=(150, 46), **given):
    async def go():
        app = HeimdallApp(cliapp.commands_of(parse.parser()), page=page, candidates=cliapp.candidates, given=settings.defaults(),
                          live=False, **given)
        async with app.run_test(size=size) as pilot:
            await rest(app, pilot)
            return await do(app, pilot)
    return asyncio.run(go())


async def rest(app, pilot) -> None:
    for _ in range(3):
        await pilot.pause()
        await app.workers.wait_for_complete()
    await pilot.pause()


# ── the frame ──

@pytest.mark.parametrize("size", [(150, 46), (110, 30), (80, 24)])
def test_every_page_opens_and_the_brackets_go_through_them(records, size):
    async def do(app, pilot):
        seen = []
        for _ in commands.RAIL:
            seen.append(app.page)
            front = app.base(f"#p-{app.page.replace(' ', '-')}")
            assert front.display and front.region.width > 0
            await pilot.press("right_square_bracket")
            await rest(app, pilot)
        return seen
    assert on(do, size=size) == list(commands.RAIL)


def test_the_keys_are_said_and_a_letter_typed_in_a_field_is_no_key(records):
    async def do(app, pilot):
        await pilot.press("question_mark")
        await pilot.pause()
        assert isinstance(app.screen, KeysScreen)
        await pilot.press("escape", "slash", *"seedq")         # d and q leave the app, not from here
        await rest(app, pilot)
        return app.is_running, app.query_one("#p-run Picker .find").value
    assert on(do) == (True, "seedq")


# ── Runs ──

def test_the_runs_are_current_and_past_and_the_chosen_one_is_open(records):
    async def do(app, pilot):
        entries = {e.facts.entry.aer: e for e in app.query(Entry)}
        opened = [aer for aer, e in entries.items() if e.is_open]
        here = {aer: e.query_ancestor("#current, #past").id for aer, e in entries.items()}
        return opened, here
    opened, here = on(do, page="runs")
    assert opened == ["Demo/jets/02_pdf"]
    assert here == {"Demo/jets/02_pdf": "current", "Demo/jets/01_single": "past", "Demo/seed_sweep/01_default": "past"}


def test_a_run_that_ends_stays_the_chosen_one(records):
    """Its entry goes from one card to the other: the focus, and with it the choice, once went to a neighbour."""
    async def do(app, pilot):
        chosen = app.selected.aer
        attempts(records / "Demo/jets/02_pdf", verdict="done", points={"complete": 3, "failed": 0})
        shutil.rmtree(records / "Demo/jets/02_pdf/live")
        app.look()
        await rest(app, pilot)
        entry = next(e for e in app.query(Entry) if e.is_open)
        return chosen, app.selected.aer, entry.facts.entry.aer, entry.query_ancestor("#current, #past").id, entry.has_focus
    aer = "Demo/jets/02_pdf"
    assert on(do, page="runs") == (aer, aer, aer, "past", True)


def test_a_runs_button_opens_its_command_with_the_run_given(records):
    async def do(app, pilot):
        entry = next(e.facts.entry for e in app.query(Entry) if e.facts.entry.aer == "Demo/seed_sweep/01_default")
        app.act(entry, "rank")
        await rest(app, pilot)
        page = app.base("#p-results")
        return app.page, page.form.text, page.query_one(Picker).rows.cursor
    assert on(do, page="runs") == ("results", "heimdall u-res rank Demo/seed_sweep/01_default", "Demo/seed_sweep/01_default")


def test_w_watches_the_chosen_run(records):
    async def do(app, pilot):
        await pilot.press("w")
        await rest(app, pilot)
        return app.page, app.watch_page.record
    assert on(do, page="runs") == ("watch", (records / "Demo/jets/02_pdf").resolve())


# ── a launch ──

def test_a_launch_watches_the_run_its_command_names(records):
    """Not whichever is new: another started meanwhile was once watched, and stopped, in its place."""
    async def do(app, pilot):
        class Child:
            code, lines = 0, ["Demo/jets/02_pdf: attempt 1 launched, 4 tasks"]
        other = records / "Demo/zz/99_other"
        shutil.copytree(FIXTURES / "direct", other)
        attempts(other)
        app.launched(Child)
        await rest(app, pilot)
        return app.page, app.watch_page.record, app.selected.aer
    import unittest.mock as mock
    with mock.patch("core.primitives.paths.records_root", lambda *a, **k: records):
        assert on(do) == ("watch", (records / "Demo/jets/02_pdf").resolve(), "Demo/jets/02_pdf")


def test_a_command_that_names_no_run_is_watched_by_nobody(records):
    async def do(app, pilot):
        class Child:
            code, lines = 0, ["nothing to do: every point is complete"]
        app.launched(Child)
        await rest(app, pilot)
        return app.page
    assert on(do) == "run"


def test_what_a_launch_says_is_what_the_initiator_writes(capsys):
    """`LAUNCHED` reads `initiator.follow`'s first line."""
    from types import SimpleNamespace
    from core.execution import initiator
    said = []
    made = SimpleNamespace(aer="Demo/jets/02_pdf", attempt=3, tasks=[1, 2], record=Path("/nowhere"), notes=[], skipped=0, found=0)
    try:
        initiator.follow(made, "17", wait=False, say=said.append)
    except AttributeError:                             # what else it says of the Run is not this test's
        pass
    assert LAUNCHED.match(said[0]).groups() == ("Demo/jets/02_pdf", "3")


# ── Run ──

def test_an_errand_chosen_is_on_the_line_and_its_settings_are_shown(records):
    async def do(app, pilot):
        await pilot.press("slash", *"jets", "enter", "enter")
        await rest(app, pilot)
        page = app.base("#p-run")
        first = page.form.text, app.query_one(Configurations).items
        await pilot.press("down", "enter")
        await rest(app, pilot)
        return *first, page.form.text, app.query_one(Options).text()
    line, items, second, said = on(do)
    assert line == "heimdall run Demo/jets" and len(items) > 3
    assert second == f"heimdall run Demo/jets {items[1]}"
    assert "events" in said and "threads" in said


def test_plan_shows_the_commands_words(records, monkeypatch):
    asked = []
    monkeypatch.setattr(Output, "carry_out", lambda self, line, work, **k: asked.append(line.text if hasattr(line, "text") else commands.compose(line)))

    async def do(app, pilot):
        await pilot.press("p")
        await rest(app, pilot)
        return isinstance(app.screen, PlanScreen)
    assert on(do) and asked and asked[0].endswith("--plan")


def test_a_set_that_another_table_is_over_is_not_said_to_hold():
    """`-D errand.events` under a configuration with its own `events` changes nothing, and the card says so."""
    loses = errand_facts.read("Demo/seed_sweep", "default", ["errand.events=5000"])
    wins = errand_facts.read("Demo/seed_sweep", "default", ["cfgs.default.events=5000"])
    events = lambda facts: next(s for s in facts.settings if s.name == "events")
    assert events(loses).value == "5000000" and events(loses).origin == "[cfgs.default], over -D errand.events"
    assert events(loses).key == "cfgs.default.events"
    assert (events(wins).value, events(wins).origin, events(wins).files) == ("5000", "-D", "5000000")


# ── a command ──

def test_a_command_page_runs_its_command_and_shows_what_it_says(records):
    async def do(app, pilot):
        app.open_command("where")
        await rest(app, pilot)
        page = app.base("#p-machine")
        await pilot.press("x")
        for _ in range(100):
            await pilot.pause(.1)
            if page.query_one(Output).said.child.code is not None:
                break
        return page.query_one(Output).said
    said = on(do)
    assert said.child.code == 0 and said.child.argv[:2] == ["u-env", "where"] and any(line.strip() for line in said.lines)


def test_f_gives_the_output_the_whole_page(records):
    async def do(app, pilot):
        app.set_focus(None)
        page = app.base("#p-machine")
        before = page.query_one(Output).region.width
        await pilot.press("f")
        await pilot.pause()
        return page.query_one(".left").display, page.query_one(Output).region.width > before
    assert on(do, page="machine") == (False, True)
