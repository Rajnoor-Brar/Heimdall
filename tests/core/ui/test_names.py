"""The dot beside a field that takes a Run or an errand (round 67.2), and the work dir a command about a Run runs in: a
Run's name is unique only within its work dir, and the page's command once ran in the wrong one of two."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from test_pages import on, rest

from core.cli import app as cliapp
from core.cli import parse
from core.primitives import paths
from core.ui import commands, names
from core.ui import formatting as fmt
from core.ui.widgets.output import Output

COMMANDS = cliapp.commands_of(parse.parser())
RED, GREEN, GROUND = "[$error]●[/]", "[$success]●[/]", "[$surface]●[/]"


@pytest.fixture
def dirs(scratch, monkeypatch):
    """Three work dirs, `a` in front: each with a Run of its own, `b` and `c` with one of the same name."""
    out = {}
    for title, runs in (("a", ("Demo/jets/01_here",)), ("b", ("Demo/jets/01_there", "Demo/jets/02_both")), ("c", ("Demo/jets/02_both",))):
        out[title] = (scratch / title).resolve()
        for run in runs:
            (out[title] / "records" / run / "points" / "p1").mkdir(parents=True)
        (out[title] / "configs" / "Demo").mkdir(parents=True)
        (out[title] / "heimdall.toml").write_text(f'[work]\nname = "{title}"\n', encoding="utf-8")
    Path(os.environ["HEIMDALL_WORKDIRS"]).write_text(
        "".join(f'[{t}]\npath = "{p}"\n' for t, p in out.items()), encoding="utf-8")
    for name in (paths.CONFIGS_VAR, paths.RESULTS_VAR, paths.RECORDS_VAR, paths.CACHE_VAR, paths.REPORTS_VAR):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(paths.WORK_VAR, str(out["a"]))
    paths.forget_work()
    return out


def look(command: str, name: str, only=None, n: int = 0) -> names.Place:
    return names.find(command, COMMANDS[command].positionals[n], name, [name], cliapp.candidates, only)


def test_a_run_is_looked_for_here_then_in_the_other_work_dirs(dirs):
    assert look("mark", "") == names.Place()
    assert look("mark", "Demo/jets/01_here") == names.Place(True)
    assert look("mark", "Demo/jets/01_there") == names.Place(True, dirs["b"])
    assert look("log", "Demo/jets/01_there/p1") == names.Place(True, dirs["b"])
    assert not look("log", "Demo/jets/01_there/p2").there
    assert not look("mark", "Demo/jets").there and not look("mark", "Demo/jets/01").there       # no Run's whole name


def test_a_name_two_other_work_dirs_have_is_nobodys_until_one_is_chosen(dirs):
    both = look("mark", "Demo/jets/02_both")
    assert not both.there and both.work is None and "2 other work dirs" in both.said
    assert look("mark", "Demo/jets/02_both", only=dirs["c"]) == names.Place(True, dirs["c"])
    assert not look("mark", "Demo/jets/01_here", only=dirs["c"]).there


def dots(form) -> tuple[str, list[str]]:
    return form.query_one(".lineRow .dot").said, [slot.query_one(".dot").said for slot in form.query("Slot") if slot.named]


def test_the_dot_is_always_there_and_takes_its_colour(dirs):
    async def do(app, pilot):
        app.open_command("mark", [])
        await rest(app, pilot)
        form, out = app.base("#p-records").form, []
        for name in ("", "Demo/jets/01_here", "Demo/jets/no_such", ""):
            form.set_line(commands.Line(form.command, [name] if name else []))
            await rest(app, pilot)
            out.append(dots(form))
        return out
    assert on(do, page="records") == [(GROUND, [GROUND]), (GREEN, [GREEN]), (RED, [RED]), (GROUND, [GROUND])]


def test_a_run_typed_after_another_is_run_where_it_is(dirs, monkeypatch):
    ran = []
    monkeypatch.setattr(Output, "carry_out", lambda self, line, work, *a, **k: ran.append((line.words[0], work)))
    async def do(app, pilot):
        page = app.base("#p-records")
        app.open_command("show", ["Demo/jets/02_both"], dirs["c"], run=True)       # a button of c's Run
        await rest(app, pilot)
        there = page.form.query_one(".said").said
        page.form.set_line(commands.Line(page.form.command, ["Demo/jets/01_here"]))
        page.form.run_it("run")
        await rest(app, pilot)
        here = page.form.query_one(".said").said
        page.form.set_line(commands.Line(page.form.command, ["Demo/jets/01_there"]))
        page.form.run_it("run")
        await rest(app, pilot)
        return there, here
    there, here = on(do, page="records")
    assert ran == [("Demo/jets/02_both", dirs["c"]), ("Demo/jets/01_here", dirs["a"]), ("Demo/jets/01_there", dirs["b"])]
    assert f"runs in {fmt.home(dirs['c'])}" in there and "runs in" not in here


def test_the_second_run_of_a_comparison_is_of_the_firsts_work_dir(dirs):
    async def do(app, pilot):
        app.open_command("diff", ["Demo/jets/01_there", "Demo/jets/01_here"])
        await rest(app, pilot)
        page = next(p for p, known in commands.PAGES.items() if "diff" in known)
        return dots(app.base(f"#p-{page.replace(' ', '-')}").form)
    assert on(do, page="records") == (RED, [GREEN, RED])
