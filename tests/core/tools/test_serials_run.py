"""A Run's baseline (auto-serial): what a configuration gives every point before its own values. Two runs whose swept
values alone differ have one fingerprint; a base card, the events, a fixed value or a binary changed gives another;
what only draws or names a run changes nothing."""

from __future__ import annotations

from pathlib import Path

from core.errand import config
from core.tools import serials
from core.tools import planning as session_plan
from core.tools.request import RunRequest

from test_errand_file import V3, written


def fingerprint(folder: Path, text: str, key: str = "pdf", name: str = "run.toml") -> str:
    folder.mkdir(parents=True, exist_ok=True)
    errand = config.load(written(folder, text, name))
    return serials.baseline(errand, errand.pick(key))


# ── which Run a run goes into (serials.choose) ───────────────────────────────────────────────────────


from test_errand_file import _complete, _planned, _ran, trees_of_its_own  # noqa: F401  (the fixture)

THIRD = '  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },\n'


def numbered(scratch: Path, text: str = V3, name: str = "numbered.toml") -> str:
    return written(scratch, text.replace('name    = "pair"', 'name    = "numbered"'), name)


#: `single` with its serial in the suffix, before its fixed pdf's tag: `single_NN_MSTW08lo`.
SUFFIXED = V3.replace('[cfgs.single]\n', '[cfgs.single]\nprefix = []\nsuffix = ["serial", "pdf"]\n')


def test_a_configuration_no_serial_names_has_one_run_and_a_changed_baseline_is_refused_there(scratch, trees_of_its_own):  # noqa: F811  (imported pytest fixture)
    import pytest
    from plots import plotdoc
    path = numbered(scratch, V3.replace('[cfgs.single]\n', '[cfgs.single]\nprefix = []\n'))
    first = _planned(path, "single")
    assert not first.configuration.serial_auto and first.every[0].folders.record.name == "single"
    _ran(first)
    changed = _planned(path, "single", sets=["errand.events=20"])
    assert changed.every[0].folders.record.name == "single"                    # one Run: no new number
    with pytest.raises(HeimdallError, match="would overwrite them") as refused:
        session_plan.refuse_overwrites(changed, RunRequest(config=path))
    assert 'prefix = ["serial"]' in refused.value.hint and "--overwrite" in refused.value.hint
    session_plan.refuse_overwrites(changed, RunRequest(config=path, overwrite=True))       # replaces the points
    session_plan.refuse_overwrites(changed, RunRequest(config=path, rerun=True))           # reruns them
    with pytest.raises(HeimdallError, match="has one Run"):
        serials.approve(RunRequest(config=path, new_serial=True), changed.errand, changed.configuration)
    assert plotdoc.run_label("single") == "single"


def test_a_swept_value_changed_inside_the_run_reruns_its_point_in_place_and_is_counted(scratch, trees_of_its_own, capsys):  # noqa: F811  (imported pytest fixture)
    from core.cli import commands as cli
    path = numbered(scratch)
    _ran(_planned(path, "pdf"))
    changed = numbered(scratch, V3.replace("LHAPDF6:NNPDF23_lo_as_0130_qed", "LHAPDF6:NNPDF23_nlo_as_0119_qed"))
    again = _planned(changed, "pdf")
    assert again.configuration.serial == 1                                    # the baseline is the same
    assert again.configuration.serial_lines[-1] == "1 point(s) changed inside 01_pdf: run again in place (1 relinked, 0 overwritten)"
    mine = V3.replace('name    = "pair"', 'name    = "own"').replace('threads = 1', 'threads = 1\nlibrary = false', 1)
    own = numbered(scratch, mine, "own.toml")                               # another errand, its points its own
    _ran(_planned(own, "pdf"))
    edited = numbered(scratch, mine.replace("LHAPDF6:NNPDF23_lo_as_0130_qed", "LHAPDF6:NNPDF23_nlo_as_0119_qed"), "own.toml")
    assert _planned(edited, "pdf").configuration.serial_lines[-1].endswith("(0 relinked, 1 overwritten)")
    assert cli.main(["run", edited, "pdf", "--plan"]) == 0
    assert "1 point(s) changed inside 01_pdf" in capsys.readouterr().out


# ── the question a Run of this baseline with other points asks (serials.approve) ──────────────────────────

import io
import sys

import pytest

from core.cli import commands as cli
from core.primitives.errors import HeimdallError

NLO = '  { tag = "NNPDF23nlo", value = "LHAPDF6:NNPDF23_nlo_as_0119_qed", label = "NNPDF 2.3 NLO" },\n'


class Terminal(io.StringIO):
    """Typed answers, on a terminal."""
    def isatty(self):
        return True


def asked(path: str, key: str = "pdf", **flags):
    given = {"overwrite": False, "new_serial": False, **flags}
    return session_plan.build_plans(RunRequest(config=path, **given), key,
                           ask=True)


@pytest.fixture
def wider_ran(scratch, trees_of_its_own):  # noqa: F811  (imported pytest fixture)
    """01_pdf ran with three points; the config now has two of them: 0 more, 1 fewer."""
    _ran(_planned(numbered(scratch, V3.replace(THIRD, THIRD + NLO)), "pdf"))
    return numbered(scratch)


def test_o_overwrites_the_run_and_its_fewer_are_removed_at_acceptance(wider_ran, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", Terminal("o\n"))
    planned = asked(wider_ran)
    c = planned.configuration
    assert c.serial == 1 and c.serial_answer == "o" and len(c.serial_removal) == 1
    gone = c.serial_removal[0]
    out = capsys.readouterr().out
    assert "serial: 01_pdf has this baseline, with other points\n" in out
    assert f"   1 fewer:  {gone} (1: " in out and "o  overwrite 01_pdf: remove the 1" in out
    assert "n  a new serial: 02_pdf (append_last)" in out and "q  do not run" in out
    assert c.serial_lines[-1] == "serial: overwriting 01_pdf: 1 removed, 0 appended"
    folders = planned.plans[0].folders
    pooled = (folders.points / gone).is_symlink()
    entry = (folders.points / gone).resolve()
    from core.execution import initiator
    initiator.remove_points(folders, c.serial_removal)                # at the launch, before its configs/
    initiator.write_configs(planned, folders.record)
    assert not (folders.points / gone).exists() and not (folders.config / gone).exists()
    assert gone not in serials.held(folders.record)
    if pooled:                                             # a pooled point: its links, never its entry
        assert entry.is_dir()


# ── which Run a reader takes (serials.resolve), and --why's nearest (serials.nearest) ─────────────────────


def test_why_names_the_nearest_run_and_what_differs(scratch, trees_of_its_own, capsys):  # noqa: F811  (imported pytest fixture)
    path = numbered(scratch)
    _ran(_planned(path, "pdf"))
    _ran(_planned(path, "pdf", sets=["errand.events=20", "errand.threads=2"]))
    errand = config.load(path, sets=["errand.events=30"])
    assert serials.nearest(errand, errand.pick("pdf")) == "serial: no Run of pdf has this baseline; nearest 01_pdf: events"
    same = config.load(path)
    assert serials.nearest(same, same.pick("pdf")) == ""                    # one matches: nothing to say
    assert cli.main(["run", path, "pdf", "--why", "-D", "errand.events=30"]) == 0
    assert "serial: no Run of pdf has this baseline; nearest 01_pdf: events" in capsys.readouterr().out
    assert serials.differing({"tools": {"pythia": {"exe_sha256": "a", "table": 1}}, "events": 1},
                             {"tools": {"pythia": {"exe_sha256": "b", "table": 1}, "rivet": {}}, "events": 1}) == [
        "pythia's executable", "rivet"]
