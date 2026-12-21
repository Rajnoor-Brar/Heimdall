"""recipes/engine/progress.py (round 58 P5.4): the build's progress drawn: bars, a board redrawn in place on a terminal, the
downloads' bytes, the base's phase. A board is given a StringIO and told whether it redraws, as a terminal would."""

from __future__ import annotations

import io
import os
from pathlib import Path

import pytest

from core.primitives import plugins

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def drawn():
    return plugins.load(REPO / "recipes" / "engine" / "progress.py", "progress")


def test_bars_clocks_and_sizes(drawn):
    assert drawn.bar(0, 8) == "░" * 8 and drawn.bar(1, 8) == "█" * 8 and drawn.bar(0.5, 8) == "████░░░░"
    assert len(drawn.bar(0.37)) == 24 and drawn.bar(2, 4) == "████"
    assert drawn.clock(65) == "1:05" and drawn.clock(3725) == "1:02:05"
    assert drawn.size(512) == "512 B" and drawn.size(3 * 2**20) == "3.0 MB" and drawn.size(190 * 2**20) == "190 MB"


def test_off_a_terminal_only_the_settled_lines_are_written(drawn):
    out = io.StringIO()
    board = drawn.Board(out, redraw=False)
    board.draw(["live line"])
    board.settle("  ✓ done")
    board.clear()
    assert out.getvalue() == "  ✓ done\n"


def test_on_a_terminal_lines_are_redrawn_in_place(drawn):
    out = io.StringIO()
    board = drawn.Board(out, redraw=True)
    board.draw(["a", "b"])
    board.draw(["c"])
    board.settle("kept")
    assert out.getvalue() == "a\nb\n\x1b[2F\x1b[Jc\n\x1b[1F\x1b[Jkept\n"


def test_downloads_show_each_file_and_the_whole_and_settle(drawn):
    clock = iter(range(0, 1000)).__next__
    out = io.StringIO()
    watch = drawn.Downloads(drawn.Board(out, redraw=True), 2, now=lambda: clock() * 1.0)
    watch.start("root-6.40.04.tar.gz", 4 * 2**20)
    watch.add("root-6.40.04.tar.gz", 2**20)
    watch.start("yoda-2.1.4.tar.gz", None)                          # no Content-Length: bytes and rate, no bar
    lines = watch.lines()
    assert lines[0].startswith("  root-6.40.04.tar.gz") and "1.0 MB of 4.0 MB" in lines[0] and "left" in lines[0]
    assert lines[1].startswith("  yoda-2.1.4.tar.gz") and "░" not in lines[1]
    assert "0 of 2 done" in lines[2]
    watch.add("root-6.40.04.tar.gz", 3 * 2**20)
    watch.done("root-6.40.04.tar.gz", "sha256 ok")
    assert "  ✓ root-6.40.04.tar.gz" in out.getvalue() and "4.0 MB  sha256 ok" in out.getvalue()
    assert "1 of 2 done" in watch.lines()[-1]
    watch.done("yoda-2.1.4.tar.gz", "✗ 2 sources failed")
    assert "  ✗ yoda-2.1.4.tar.gz" in out.getvalue() and "2 sources failed" in out.getvalue()


def test_a_resumed_file_counts_what_it_had(drawn):
    watch = drawn.Downloads(drawn.Board(io.StringIO(), redraw=False), 1, now=lambda: 10.0)
    watch.start("a.tgz", 100, have=60)
    assert watch.got == 60 and watch.live["a.tgz"]["from"] == 60
    watch.start("a.tgz", 100)                                       # a retry from nothing: its bytes not counted twice
    assert watch.got == 0


def test_the_base_phase_is_read_from_what_pixi_leaves(drawn, tmp_path):
    lock, meta = tmp_path / "pixi.lock", tmp_path / "env" / "conda-meta"
    assert drawn.base_phase(lock, meta, 0) == ("solving", None)
    lock.write_text("environments:\n  default:\n    packages:\n      linux-64:\n"
                    + "".join(f"      - conda: https://conda.anaconda.org/x/p{i}.conda\n" for i in range(4)), encoding="utf-8")
    meta.mkdir(parents=True)
    (meta / "p0-1-0.json").write_text("{}", encoding="utf-8")
    label, done = drawn.base_phase(lock, meta, os.path.getmtime(lock))
    assert label == "fetching and linking: 1 of 4 packages" and done == 0.25
    assert drawn.base_phase(lock, tmp_path / "none", os.path.getmtime(lock) + 100) == ("solving", None)


def test_the_compile_is_counted_from_its_log(drawn):
    assert drawn.compiled(["[ 12/400] Building CXX object a.o", "noise"]) == ("12 of 400 objects", 0.03)
    assert drawn.compiled(["[ 45%] Building CXX object b.o"]) == ("45%", 0.45)
    assert drawn.compiled(["checking for gcc"]) == ("", None)


def test_the_whole_is_weighted_by_each_packages_minutes(drawn):
    moment = [0.0]
    run = drawn.Run([("hepmc3", 5.0), ("root", 75.0)], now=lambda: moment[0])
    run.finish("hepmc3")
    moment[0] = 600.0
    line = run.line("root", 0.5, since=300.0, log=Path("/h/forge/logs/root.log"))
    # 5 + 37.5 of 80 minutes done: 37.5 left
    assert line.startswith("  [2/2] ") and "10:00" in line and "37:30 left" in line and line.endswith("/h/forge/logs/root.log")
    unknown = drawn.Run([("a", None), ("b", 10.0)], now=lambda: 0.0)
    assert "time left not known" in unknown.line("a", None, since=0.0, log=Path("x"))
