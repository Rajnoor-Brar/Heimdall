"""The dashboards (core.ui.printers.dash): each fits its width, says what the console says, and leaves a command's own
lines whole."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
from rich.console import Console

from core.offices import libraries
from core.ui import run_lines, runs_facts
from core.ui.printers import dash
from core.watcher import find, view

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "watcher"))
from recorded import CASES, copy  # noqa: E402

WIDTHS = (80, 110, 160)


def drawn(width: int, *what) -> list[str]:
    out = Console(file=io.StringIO(), width=width, highlight=False)
    for one in what:
        out.print(one)
    return out.file.getvalue().splitlines()


@pytest.fixture
def out(monkeypatch):
    """What a dashboard prints, at a width set by `out.width`."""
    made = Console(file=io.StringIO(), width=110, highlight=False)
    monkeypatch.setattr(dash, "console", lambda **_: made)
    return made


@pytest.mark.parametrize("text", ["[a", "a[,b]", "x[1]", "[/]", "cut [sho…", "a\\", "[bold]x[/bold]", " [ ", "[$error]", ":smile:"])
def test_any_text_is_drawn_as_it_is(text):
    from core.ui import formatting as fmt
    assert dash.said(f"[bold]{fmt.esc(text)}[/] end").plain.replace("\u200b", "") == f"{text} end"


def test_the_apps_colours_are_the_terminals_own():
    line = dash.said("[bold $error]3 failed[/] [$muted]of 9[/] [$foreground]x[/]")
    assert line.plain == "3 failed of 9 x" and [str(s.style) for s in line.spans] == ["bold red", "dim", "default"]


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("case", CASES)
def test_a_run_fits_its_width_and_says_what_the_console_says(scratch, case, width):
    record = copy(case, scratch)
    run = view.watch(record, find.Reader(), lost_after=60.0)
    lines = drawn(width, *dash.run_panels(run, record, min(width, dash.WIDEST)))
    assert lines and max(map(len, lines)) <= width
    points = run.totals.points
    assert f"points {points.done}/{points.total}" in "\n".join(lines)
    state = dash.said(run_lines.head(run, record)[2]).plain.split("  ·  ")[0]
    assert state in "\n".join(lines)


def test_a_run_taller_than_the_terminal_has_a_line_a_task_and_then_is_cut(scratch):
    record = copy("direct", scratch)
    run = view.watch(record, find.Reader(), lost_after=60.0)
    whole, low, lowest = (drawn(110, *dash.run_panels(run, record, 110, height)) for height in (0, 16, 14))
    assert len(low) <= 16 < len(whole) and "point 02/04" in "\n".join(low)
    assert len(lowest) < 14 and any("more lines: heimdall -c watch" in line for line in lowest)


@pytest.mark.parametrize("width", WIDTHS)
def test_a_commands_own_lines_are_all_there(out, width):
    out.width = width
    said = ["a word", "x" * (width + 40), "", "  [not] markup"]
    dash.printed("heimdall where", "\n".join(said), out)
    lines = out.file.getvalue().splitlines()
    assert max(map(len, lines)) <= width and "heimdall where" in lines[0]
    inside = "".join(line[3:-1].rstrip() for line in lines[1:-1])
    assert "x" * (width + 40) in inside and "[not] markup" in inside


def test_the_library_says_what_is_unused_and_when_it_was_verified(out):
    dash.library([libraries.Shelf("Demo", 12, 11, 3, 2_500_000, None), libraries.Shelf("Other", 1, 1, 0, None, 1_700_000_000.0, 2)])
    said = out.file.getvalue()
    demo, other = (next(line for line in said.splitlines() if name in line) for name in ("Demo", "Other"))
    assert "12 (1 incomplete)" in demo and "2.5 MB" in demo and "never here" in demo and " 3 " in demo
    assert "none" in other and "2023-11-1" in other and "2 problems" in other


def test_the_errands_mark_what_run_runs(out):
    row = {"config": "Demo/jets", "assignment": "Demo", "configuration": "single", "runs": True, "about": "One run"}
    dash.errands([row, {**row, "configuration": "pdf", "runs": False}, {"config": "Demo/broken", "error": "no [errand] table"}])
    lines = out.file.getvalue().splitlines()
    assert any("jets │ ▸ single" in line for line in lines) and any("│   pdf" in line for line in lines)
    assert any("broken │ no [errand] table" in line for line in lines)


@pytest.mark.parametrize("width", WIDTHS)
def test_no_run_is_said_too(width):
    lines = drawn(width, *dash.runs_panels(runs_facts.Found([], [], 2), [], min(width, dash.WIDEST)))
    assert "no Run has ended" in lines[1] and "2 Heimdall 2 Runs not listed" in lines[2] and "nothing is running" in lines[-2]
    assert max(map(len, lines)) <= width


def test_the_runs_scroll_as_a_terminal_does(monkeypatch, tmp_path):
    """The newest is the last line: past, then current, each oldest first (V767)."""
    from core.watcher.runs import RunEntry
    entries = [RunEntry(aer=f"Demo/jets/{name}", record=tmp_path / name, records=tmp_path, attempt=1, state=state, at=at, cause="")
               for name, state, at in (("04_new", "live", "2026-12-24T12:00:00+00:00"), ("03_done", "done", "2026-12-24T11:00:00+00:00"),
                                       ("02_live", "live", "2026-12-24T10:00:00+00:00"), ("01_old", "failed", "2026-12-24T09:00:00+00:00"),
                                       ("00_older", "done", "2026-12-24T08:00:00+00:00"))]
    monkeypatch.setattr(runs_facts.runs, "scan", lambda: entries)
    monkeypatch.setattr(runs_facts.runs, "records_folders", lambda: [])
    found = runs_facts.look(None, limit=2)
    assert [f.entry.record.name for f in found.facts] == ["01_old", "03_done", "02_live", "04_new"]
    said = "\n".join(drawn(110, *dash.runs_panels(found, [], 110)))
    at = [said.index(word) for word in ("Past", "01_old", "03_done", "Current", "02_live", "04_new")]
    assert at == sorted(at) and "00_older" not in said and found.entries == entries
