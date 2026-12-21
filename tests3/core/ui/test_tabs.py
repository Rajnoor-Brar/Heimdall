"""The Runs, Run and command tabs (round 63 P9c; design 31 · 06): snapshots at 120×40 from P9a's fixtures placed
under a records/ folder of the test's; Enter on a Run opens Watch on it; the command screen runs a command of the
new tree."""

from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

import pytest

from core.ui.app import HeimdallApp
from core.ui.screens.command import argv_of
from core.ui.screens.run import command
from core.watcher import runs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import FIXTURES  # noqa: E402
from snap import color_mode, compare, svg_of  # noqa: E402,F401  (pytest fixture)


@pytest.fixture
def records(scratch, monkeypatch):
    folder = scratch / "records"
    for case, aer in (("direct", "Demo/jets/single_direct"), ("finished", "Demo/seed_sweep/default")):
        shutil.copytree(FIXTURES / case, folder / aer)
    monkeypatch.setattr(runs, "records_folders", lambda: [folder.resolve()])
    return folder


@pytest.mark.parametrize("tab", ["runs", "run", "cmd"])
def test_each_tab_as_its_snapshot(tab, records):
    svg = asyncio.run(svg_of(HeimdallApp(tab=tab, live=False), (120, 40)))
    compare(f"tab-{tab}-120x40", svg.replace(str(records.parent), "<SCRATCH>"))


def test_enter_on_a_run_watches_it(records):
    async def go():
        app = HeimdallApp(tab="runs", live=False)
        async with app.run_test(size=(120, 40)) as pilot:
            table = app.query_one("#runs-table")
            table.focus()
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            return app.query_one("#page-switcher").current, app.watch_view.record
    current, record = asyncio.run(go())
    assert current == "view-watch" and record is not None and record.name in ("single_direct", "default")


def test_the_run_tab_composes_the_command():
    assert command("Demo/jets", "single", ["errand.events=2000"], "slurm", "") == [
        "run", "Demo/jets", "single", "-D", "errand.events=2000", "--with", "slurm", "--detach"]
    assert argv_of("heimdall runs")[-2:] == ["core.cli", "runs"]


def test_the_command_screen_runs_a_command(records):
    async def go():
        app = HeimdallApp(tab="cmd", live=False)
        async with app.run_test(size=(120, 40)) as pilot:
            code = await app.query_one("#view-cmd").run_command("runs")
            await pilot.pause()
            return code, "\n".join(app.query_one("#cmd-output").lines)
    code, text = asyncio.run(go())
    assert code == 0 and "(exit 0)" in text
