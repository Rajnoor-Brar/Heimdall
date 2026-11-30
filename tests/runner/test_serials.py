"""A Run's baseline (auto-serial): what a configuration gives every point before its own values. Two runs whose swept
values alone differ have one fingerprint; a base card, the events, a fixed value or a binary changed gives another;
what only draws or names a run changes nothing."""

from __future__ import annotations

from pathlib import Path

from runner import config, fileio, serials, session_plan, session_queue
from runner.request import RunRequest

from test_errand_file import V3, written
from test_selectors import SWITCH


def fingerprint(folder: Path, text: str, key: str = "pdf", name: str = "run.toml") -> str:
    folder.mkdir(parents=True, exist_ok=True)
    errand = config.load(written(folder, text, name))
    return serials.baseline(errand, errand.pick(key))


def test_a_swept_value_is_not_in_the_baseline_and_a_base_card_is(scratch):
    first = fingerprint(scratch / "a", V3)
    assert fingerprint(scratch / "b", V3.replace("LHAPDF6:NNPDF23_lo_as_0130_qed", "LHAPDF6:NNPDF31_lo_as_0118")) == first
    card = scratch / "c" / "ep.cmnd"
    fingerprint(scratch / "c", V3)
    card.write_text(card.read_text(encoding="utf-8") + "PhaseSpace:pTHatMin = 7.\n", encoding="utf-8")
    assert fingerprint(scratch / "c", V3) != first


def test_the_events_a_fixed_value_and_a_binary_are_in_it(scratch, monkeypatch):
    first = fingerprint(scratch / "a", V3)
    assert fingerprint(scratch / "b", V3.replace("events  = 10", "events  = 20")) != first
    assert fingerprint(scratch / "c", V3.replace("value = [275, 18]", "value = [275, 10]")) != first
    monkeypatch.setattr(serials, "sha256_file", lambda path: "0" * 64)
    assert fingerprint(scratch / "d", V3) != first


def test_what_only_draws_or_names_a_run_is_not_in_it(scratch):
    first = fingerprint(scratch / "a", V3)
    drawn = V3.replace('[cfgs.pdf]\npoints = "pdf"', '[cfgs.pdf]\npoints = "pdf"\ntitle = "PDFs"\ndescription = "another"')
    assert fingerprint(scratch / "b", drawn + '\n[plot.output]\nformats = ["png"]\n') == first
    assert fingerprint(scratch / "c" / "deeper", V3, name="other.toml") == first          # the file's name and path
    assert fingerprint(scratch / "d", V3.replace('tag = "NNPDF23lo"', 'tag = "nnpdf"')) == first   # a tag


def test_a_chain_chosen_by_a_quantity_lists_every_tool_it_can_choose(scratch):
    (scratch / "a").mkdir()
    errand = config.load(written(scratch / "a", SWITCH))
    parts = serials.baseline_parts(errand, errand.pick("all"))
    assert list(parts["tools"]) == ["first", "other", "rivet"]
    assert parts["chain"] == [["@gen", "rivet"]] and parts["swept"] == ["gen", "mpi", "mpi_b"]    # a compound's fields
    assert all(t["base_cards"] for t in (parts["tools"]["first"], parts["tools"]["other"]))


# ── which Run a run goes into (serials.choose) ───────────────────────────────────────────────────────

import os
import shutil

from test_errand_file import _complete, _planned, _ran, trees_of_its_own  # noqa: F401  (the fixture)

THIRD = '  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },\n'


def numbered(scratch: Path, text: str = V3, name: str = "numbered.toml") -> str:
    return written(scratch, text.replace('name    = "pair"', 'name    = "numbered"'), name)


def test_several_runs_of_this_baseline_take_the_newest_and_none_takes_a_new_number_by_its_mode(scratch, trees_of_its_own):
    path = numbered(scratch)
    first = _planned(path, "pdf")
    _ran(first)
    record, results = first.every[0].folders.record, first.every[0].folders.results
    shutil.copytree(record, record.with_name("03_pdf"))                     # a copy: the same baseline, newer
    baseline = record.with_name("03_pdf") / "config" / "baseline.toml"
    os.utime(baseline, (baseline.stat().st_atime, baseline.stat().st_mtime + 10))
    assert _planned(path, "pdf").configuration.serial == 3
    other = _planned(path, "pdf", sets=["errand.events=20"])                 # no Run has this baseline
    assert other.configuration.serial == 4 and "new, by append_last" in other.configuration.serial_note
    first_free = numbered(scratch, V3.replace('threads = 1', 'threads = 1\nserial  = { auto_mode = "occupy_first" }', 1))
    assert _planned(first_free, "pdf", sets=["errand.events=20"]).configuration.serial == 2
    assert results.name == "01_pdf"


#: `single` with its serial in the suffix, before its fixed pdf's tag: `single_NN_MSTW08lo`.
SUFFIXED = V3.replace('[cfgs.single]\n', '[cfgs.single]\nprefix = []\nsuffix = ["serial", "pdf"]\n')


def test_a_serial_in_the_suffix_numbers_the_folder_at_its_place(scratch, trees_of_its_own):
    path = numbered(scratch, SUFFIXED)
    first = _planned(path, "single")
    assert first.every[0].folders.record.name == "single_01_MSTW08lo"
    _ran(first)
    assert _planned(path, "single").configuration.serial == 1                # the same baseline: the same folder
    other = _planned(path, "single", sets=["errand.events=20"])
    assert other.configuration.serial == 2 and other.every[0].folders.record.name == "single_02_MSTW08lo"


def test_a_configuration_no_serial_names_has_one_run_and_a_changed_baseline_is_refused_there(scratch, trees_of_its_own):
    import pytest
    from runner import plotdoc
    from runner.errors import HeimdallError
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


def test_a_run_of_this_baseline_with_other_points_gives_a_new_serial_and_a_run_without_one_is_named(scratch, trees_of_its_own):
    path = numbered(scratch)
    _ran(_planned(path, "pdf"))
    more = numbered(scratch, V3.replace(THIRD, THIRD + '  { tag = "NNPDF23nlo", value = "LHAPDF6:NNPDF23_nlo_as_0119_qed", label = "NNPDF 2.3 NLO" },\n'))
    wider = _planned(more, "pdf")
    assert wider.configuration.serial == 2
    assert wider.configuration.serial_lines == ["serial: 01_pdf has this baseline, with other points (1 more, 0 fewer): "
                                                "heimdall run asks; --overwrite or --new-serial answers it (planned here "
                                                "as a new serial, 02_pdf)"]
    _complete(_planned(path, "pdf", sets=["errand.events=30"]))            # a Run made before config/ was recorded
    bare = _planned(path, "pdf", sets=["errand.events=40"])
    assert bare.configuration.serial_lines == ["serial: 02_pdf has no recorded baseline: run it again"]


def test_a_swept_value_changed_inside_the_run_reruns_its_point_in_place_and_is_counted(scratch, trees_of_its_own, capsys):
    from runner import cli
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
import json
import sys

import pytest

from runner import cli, configure, record
from runner.errors import HeimdallError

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
def wider_ran(scratch, trees_of_its_own):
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
    configure.commit([configure.Configured("pdf", planned, folders.record)], [{}])
    assert not (folders.points / gone).exists() and not (folders.config / gone).exists()
    assert gone not in serials.held(folders.record)
    if pooled:                                             # a pooled point: its links, never its entry
        assert entry.is_dir()


def test_n_q_and_no_terminal(wider_ran, monkeypatch):
    monkeypatch.setattr(sys, "stdin", Terminal("x\nn\n"))               # an answer not one of three: asked again
    assert asked(wider_ran).configuration.serial == 2
    monkeypatch.setattr(sys, "stdin", Terminal("q\n"))
    with pytest.raises(serials.Cancelled, match="not run: cancelled"):
        asked(wider_ran)
    monkeypatch.setattr(sys, "stdin", Terminal(""))                        # the end of input (Ctrl-D): q
    with pytest.raises(serials.Cancelled):
        asked(wider_ran)
    monkeypatch.setattr(sys, "stdin", io.StringIO("o\n"))                 # no terminal: n, never read
    c = asked(wider_ran).configuration
    assert c.serial == 2 and c.serial_lines[-1] == ("serial: 01_pdf has this baseline, with other points (0 more, "
                                                     "1 fewer); no terminal to ask: a new serial, 02_pdf (--overwrite to overwrite)")


def test_the_flags_answer_it_and_both_are_refused(wider_ran, monkeypatch):
    monkeypatch.setattr(sys, "stdin", Terminal(""))                        # never read: q, were it asked
    assert asked(wider_ran, overwrite=True).configuration.serial == 1
    c = asked(wider_ran, new_serial=True).configuration
    assert c.serial == 2 and c.serial_lines[-1].endswith("a new serial, 02_pdf (--new-serial)")
    with pytest.raises(HeimdallError, match="answer one question two ways"):
        asked(wider_ran, overwrite=True, new_serial=True)
    fixed = numbered(Path(wider_ran).parent, V3.replace('threads = 1', 'threads = 1\nserial  = 1', 1), "fixed.toml")
    with pytest.raises(HeimdallError, match="answers the question a Run the runner numbers asks"):
        asked(fixed, overwrite=True)


def test_a_worker_carries_the_answer_and_refuses_a_run_changed_since(wider_ran, monkeypatch):
    from runner import paths
    monkeypatch.setenv(paths.CONFIGS_VAR, os.environ.get(paths.CONFIGS_VAR, ""))   # from_configured sets it: undone after
    if not os.environ[paths.CONFIGS_VAR]:
        monkeypatch.delenv(paths.CONFIGS_VAR)
    monkeypatch.setattr(sys, "stdin", Terminal("o\n"))
    planned = asked(wider_ran)
    each = configure.Configured("pdf", planned, planned.plans[0].folders.record, answer="o")
    argv = session_queue._answered(["run", wider_ran, "pdf", "--configured", "x"], each)
    assert "--overwrite" in argv and argv[argv.index("--serial-seen") + 1] == serials.seen(p.point.name for p in planned.every)
    assert session_queue._answered(["run"], configure.Configured("pdf", planned, each.run)) == ["run"]   # no question: as it was
    configure.commit([each], [{"config": wider_ran, "records": [str(each.run)]}])
    asked_for = RunRequest(config=wider_ran, configured=each.id, serial_seen=argv[argv.index("--serial-seen") + 1])
    executed = session_queue.from_configured(asked_for)
    assert executed.into == each.run and executed.configured_config == wider_ran and asked_for.into is None   # replaced, never changed
    fileio.write_atomic(each.run / "config" / "extra" / "point.toml", "identity = \"x\"\n")   # another command's point
    with pytest.raises(HeimdallError, match="serial: 01_pdf changed since it was configured: heimdall run .* asks again"):
        session_queue.from_configured(asked_for)


# ── which Run a reader takes (serials.resolve), and --why's nearest (serials.nearest) ─────────────────────

def test_a_reader_takes_the_run_of_its_baseline_else_where_this_file_last_ran_else_none(scratch, trees_of_its_own, monkeypatch):
    from runner import results
    path = numbered(scratch)
    errand = config.load(path)
    assert serials.resolve(errand, errand.pick("pdf")) == (None, "")        # no Run: the reader's refusal
    _ran(_planned(path, "pdf"))                                                      # 01: this baseline
    _ran(_planned(path, "pdf", sets=["errand.events=20"]))                           # 02: another, newer
    assert serials.resolve(errand, errand.pick("pdf")) == (1, "")
    assert results.manifest(path, "pdf") == trees_of_its_own / "records" / "Demo" / "numbered" / "01_pdf" / "points.json"
    other = config.load(path, sets=["errand.events=30"])                             # no Run has it: the file's last
    assert serials.resolve(other, other.pick("pdf"), "plot") == (
        2, "plot: no Run of pdf has this baseline; drawing 02_pdf, where this file last ran")
    stranger = config.load(numbered(scratch, name="other.toml"), sets=["errand.events=30"])
    assert serials.resolve(stranger, stranger.pick("pdf")) == (None, "")    # Runs, none this file's
    first = _planned(path, "pdf")                                                    # results.load of a no-serial config
    record.manifest_file(first.every).write_text(json.dumps(record.points_manifest(first.every, first.errand,
                                                                                   first.configuration), default=str))
    assert [q.name for q in results.load(path, "pdf")] == [q.point.name for q in first.every]
    monkeypatch.setattr(serials, "executable_of", lambda *a: (_ for _ in ()).throw(FileNotFoundError()))
    assert serials.resolve(errand, errand.pick("pdf"))[0] == 1             # no binary here: the Run's sha256


def test_why_names_the_nearest_run_and_what_differs(scratch, trees_of_its_own, capsys):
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


def test_a_baseline_keeps_the_names_stored_runs_hold(scratch):
    """A tool's part of a baseline is keyed as the Runs already on disk hold it: renaming the model's fields
    must not make every Run a stranger to its own file."""
    folder = scratch / "names"
    folder.mkdir()
    errand = config.load(written(folder, V3))
    part = serials.baseline_parts(errand, errand.pick(None))["tools"]["pythia"]
    assert set(part) == {"tool", "exe_sha256", "base_cards", "table"} and part["tool"] == "pythia"
    assert {"output_file", "input", "settings", "extra"} <= set(part["table"]) and not {"uses", "output", "card"} & set(part["table"])
