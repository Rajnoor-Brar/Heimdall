"""The console does what it shows (round 67.2): an act that ends, deletes or launches is asked about in a popup that is
whole and that a second enter does not answer; a command at work can be stopped from the moment it is asked for; `esc`
closes what is on top and at the end the console; the Run page marks what the line runs."""

from __future__ import annotations

import asyncio
import os
import shutil

import pytest
from test_pages import on, records, rest  # noqa: F401
from textual.widgets import Input

from conftest import REPO
from core.ui import child as childmod
from core.ui import commands
from core.ui.chrome import AskScreen, KeyBar, KeysScreen, PlanScreen
from core.ui.screens.run import Configurations, facts_of
from core.ui.widgets.chips import Chips
from core.ui.widgets.output import Output

LONG = "Generators/a_rather_long_errand_name_that_someone_chose/01_its_configuration.first"


class Fake(childmod.Child):
    """A command that is at work until it is asked to end."""
    async def run(self, on_line, columns=100, env=None):
        while not self.unwanted:
            await asyncio.sleep(.01)
        self.code = 130
        return 130


@pytest.fixture
def slow(monkeypatch):
    monkeypatch.setattr("core.ui.widgets.output.child", lambda argv, work: Fake(argv, work))


@pytest.fixture
def work(scratch, monkeypatch):
    """A work dir of the test's own, with an errand that sweeps two of its three configurations."""
    from core.primitives import paths
    root = scratch / "w"
    shutil.copytree(REPO / "tests" / "fixtures" / "work", root)
    text = (root / "configs/Demo/seed_sweep.toml").read_text(encoding="utf-8")
    text = text.replace('name          = "seed_sweep"', 'name          = "sweeps"').replace('configuration = "default"', 'sweep_runs = ["spread", "default"]')
    (root / "configs/Demo/sweeps.toml").write_text(text + '\n[cfgs.alone]\ndescription = "not in the sweep"\npoints = { pdf = "all" }\n', encoding="utf-8")
    for name in (paths.CONFIGS_VAR, paths.RESULTS_VAR, paths.CACHE_VAR, paths.REPORTS_VAR):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(paths.WORK_VAR, str(root))
    paths.forget_work()
    yield root
    paths.forget_work()


def words(widget) -> str:
    return widget.render().plain if hasattr(widget.render(), "plain") else str(widget.render())


# ── the popup ──

@pytest.mark.parametrize("size", [(150, 46), (80, 24), (60, 20)])
@pytest.mark.parametrize("danger", [True, False])
def test_a_popups_answers_are_in_view_at_every_size(records, size, danger):  # noqa: F811
    async def do(app, pilot):
        app.confirm(f"Stop {LONG}?", "Stop it", lambda: None, about="\n".join(f"line {n} of what it does, in words that wrap" for n in range(9)), danger=danger)
        await pilot.pause()
        chips = app.screen.query_one("#answers")
        inside = app.screen.region.contains_region(chips.region) and app.screen.query_one("#ask").region.contains_region(chips.region)
        return inside, chips.region.height, app.screen.query_one("#question").region.height
    inside, high, asked = on(do, page="runs", size=size)
    assert inside and high >= 1 and asked >= 1


def test_a_second_enter_answers_no_deed_and_y_does(records):  # noqa: F811
    done = []
    async def do(app, pilot):
        for keys in (["enter"], ["n"], ["escape"], ["q"], ["y"], ["tab", "enter"]):
            app.confirm("Delete it?", "Delete it", lambda keys=keys: done.append(keys))
            await pilot.pause()
            await pilot.press(*keys)
            await pilot.pause()
            assert not isinstance(app.screen, AskScreen)
    on(do, page="runs")
    assert done == [["y"], ["tab", "enter"]]


def test_what_deletes_is_a_deed_and_what_only_says_is_none():
    from core.cli import app as cliapp
    from core.cli import parse
    known = cliapp.commands_of(parse.parser())
    of = lambda name, *argv: commands.deed(commands.parse(known[name], " ".join([*known[name].words, *argv])))
    for argv in (["prune", "Demo", "--yes"], ["archive", "Demo", "--yes"], ["clean", "--yes"], ["build", "--clean"], ["run", "Demo/jets", "--overwrite"]):
        assert of(*argv) is not None, argv
    for argv in (["prune", "Demo"], ["archive", "Demo", "--yes", "--keep"], ["build"], ["build", "--clean", "--plan"], ["run", "Demo/jets"], ["run", "Demo/jets", "--overwrite", "--plan"]):
        assert of(*argv) is None, argv


# ── a command at work ──

def test_a_command_is_stopped_from_the_moment_it_is_asked_for(records, slow):  # noqa: F811
    async def do(app, pilot):
        app.open_command("show", ["Demo/jets/01_single"], run=True)
        await rest_of(app, pilot)
        output = app.base("#p-records").query_one(Output)
        shown = [chip.key for row in output.query(Chips) if row.display for _, chips in row.groups for chip in chips]
        going = output.going, len(app.working)
        output.said.child.end()
        await rest(app, pilot)
        return shown, going, output.going, app.working
    shown, going, after, left = on(do, page="records")
    assert going == (True, 1) and any("stop" in s.lower() for s in shown), shown
    assert not after and left == []


async def rest_of(app, pilot) -> None:
    """What `rest` does, with a command that stays at work."""
    for _ in range(12):
        await pilot.pause(.02)


def test_leaving_names_every_command_that_would_end(records, slow):  # noqa: F811
    async def do(app, pilot):
        for name in ("show", "rank"):                  # on two pages: neither is in view of the other
            app.open_command(name, ["Demo/jets/01_single"], run=True)
            await rest_of(app, pilot)
        going = len(app.working)
        await pilot.press("ctrl+c")
        await rest_of(app, pilot)
        asked = isinstance(app.screen, AskScreen), app.screen.about
        await pilot.press("escape")
        await pilot.pause()
        still = len(app.working)
        for child in list(app.working):
            child.end()
        await rest(app, pilot)
        return going, asked, still
    going, (asked, about), still = on(do, page="records")
    assert asked and going == still == 2 and all(f"heimdall {name} Demo/jets/01_single" in about for name in ("show", "rank"))


# ── esc, q, the key bar ──

def test_esc_closes_what_is_on_top_and_at_the_end_the_console(records):  # noqa: F811
    async def do(app, pilot):
        await pilot.press("question_mark")
        await pilot.pause()
        keys = isinstance(app.screen, KeysScreen)
        await pilot.press("escape")
        await pilot.pause()
        page = app.screen is app.screen_stack[0]
        await pilot.press("slash", *"jets")
        await pilot.pause()
        finding = isinstance(app.focused, Input)
        await pilot.press("escape")
        await pilot.pause()
        out = finding and not isinstance(app.focused, Input) and app.focused is not None and app._exit is False
        await pilot.press("e")
        await pilot.pause()
        line = isinstance(app.focused, Input)
        await pilot.press("escape")
        await pilot.pause()
        back = line and app.focused is not None and not isinstance(app.focused, Input) and app._exit is False
        await pilot.press("escape")
        await pilot.pause()
        return keys, page, out, back, app._exit
    assert on(do) == (True, True, True, True, True)


def test_d_closes_nothing_and_q_in_a_field_is_a_letter(records):  # noqa: F811
    async def do(app, pilot):
        await pilot.press("d")
        await pilot.pause()
        still = app._exit
        await pilot.press("slash", "q")
        await pilot.pause()
        return still, app.focused.value, app._exit
    assert on(do) == (False, "q", False)


def test_a_click_on_the_key_bar_does_what_it_says_and_types_nothing(records, monkeypatch):  # noqa: F811
    async def do(app, pilot):
        await pilot.press("e")
        await pilot.pause()
        field = app.focused
        before = field.value
        bar = app.query_one(KeyBar)
        start = next(a for a, b, key in bar.places if key == "p")
        await pilot.click(KeyBar, offset=(start + bar.content_offset.x, bar.content_offset.y))
        await rest(app, pilot)
        return field.value == before, isinstance(app.screen, PlanScreen), [k for _, _, k in bar.places]
    same, plan, keys = on(do)
    assert same and plan and "escape" in keys and "left_square_bracket" in keys and "right_square_bracket" in keys


# ── the Run page ──

def test_a_sweep_is_marked_and_one_chosen_runs_alone(records, work):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-run")
        page.choose("Demo/sweeps")
        await rest(app, pilot)
        swept = dict(page.facts.runs), page.query_one(Configurations).items, page.points_said(page.facts)
        rows = page.query_one(Configurations)
        rows.focus()
        rows.cursor = "alone"
        await pilot.press("enter")
        await rest(app, pilot)
        alone = page.form.text, list(page.facts.runs), page.facts.named
        rows.cursor = "alone"
        await pilot.press("enter")
        await rest(app, pilot)
        return swept, alone, (page.form.text, list(page.facts.runs))
    (runs, items, said), alone, again = on(do)
    assert list(runs) == ["spread", "default"] and all(runs.values()) and set(items) == {"default", "spread", "alone"}
    assert f"2 configurations · {sum(runs.values()):,} points" in said
    assert alone == ("heimdall run Demo/sweeps alone", ["alone"], True)
    assert again == ("heimdall run Demo/sweeps", ["spread", "default"])


def test_a_launch_is_asked_with_what_it_runs(records, work, monkeypatch):  # noqa: F811
    launched = []
    async def do(app, pilot):
        monkeypatch.setattr(app, "launch", lambda line: launched.append(commands.compose(line)))
        page = app.base("#p-run")
        page.choose("Demo/sweeps")
        await rest(app, pilot)
        await pilot.press("r")
        await rest(app, pilot)
        asked = isinstance(app.screen, AskScreen), app.screen.about, list(launched)
        await pilot.press("enter")                     # a launch's popup starts on its button
        await rest(app, pilot)
        return asked
    asked, about, before = on(do)
    assert asked and before == [] and "2 configurations" in about and "spread, default" in about and "w" in about
    assert launched == ["heimdall run Demo/sweeps"]


def test_an_errand_file_written_since_is_read_without_a_key(records, work):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-run")
        page.choose("Demo/sweeps")
        await rest(app, pilot)
        path = work / "configs/Demo/sweeps.toml"
        path.write_text(path.read_text(encoding="utf-8").replace('["spread", "default"]', '["default"]'), encoding="utf-8")
        os.utime(path, (1, 1))
        shutil.copyfile(path, work / "configs/Demo/another.toml")
        page.look()
        await rest(app, pilot)
        return list(page.facts.runs), [name for name, _, _ in page.names]
    runs, names = on(do)
    assert runs == ["default"] and "Demo/another" in names


def test_a_file_that_does_not_load_is_said_and_nothing_is_marked(work):
    (work / "configs/Demo/sweeps.toml").write_text("[errand\n", encoding="utf-8")
    facts = facts_of(commands.Line(None, ["Demo/sweeps"]))
    assert facts.said and not facts.runs


def test_a_preview_of_the_line_before_is_not_drawn(records, work):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-run")
        old = commands.Line(page.form.command, ["Demo/sweeps"], [("-D", ["errand.events=100"])])
        page.form.set_line(commands.Line(page.form.command, ["Demo/sweeps"], [("-D", ["errand.events=200"])]))
        await rest(app, pilot)
        now = page.facts
        page.have_read(old, facts_of(old))             # its answer comes last
        same = page.facts is now
        page.form.set_line(commands.Line(page.form.command))
        await rest(app, pilot)
        return same, page.facts
    assert on(do) == (True, None)


def test_a_scan_that_keeps_failing_is_told_once(records, monkeypatch):  # noqa: F811
    from core.ui import runs_facts
    told = []
    def fail(*a, **k):
        raise OSError("the mount is gone")
    async def do(app, pilot):
        monkeypatch.setattr(app, "notify", lambda text, **k: told.append(text))
        real = runs_facts.look
        monkeypatch.setattr(runs_facts, "look", fail)
        for _ in range(4):
            app.look()
            await rest(app, pilot)
        lasting = app.unread
        monkeypatch.setattr(runs_facts, "look", real)
        app.look()
        await rest(app, pilot)
        return lasting, app.unread
    assert on(do, page="runs") == ("the mount is gone", "") and told == ["the mount is gone"]
