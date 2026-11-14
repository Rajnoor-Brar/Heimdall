"""A Run's baseline (auto-serial): what a configuration gives every point before its own values. Two runs whose swept
values alone differ have one fingerprint; a base card, the events, a fixed value or a binary changed gives another;
what only draws or names a run changes nothing."""

from __future__ import annotations

from pathlib import Path

from runner import config, serials

from test_v3 import V3, written
from test_selectors import SWITCH


def fingerprint(folder: Path, text: str, key: str = "pdf", name: str = "run.toml") -> str:
    folder.mkdir(parents=True, exist_ok=True)
    errand = config.load(written(folder, text, name))
    return serials.baseline(errand, errand.configuration(key))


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
    drawn = V3.replace('[cfgs.pdf]\nvary = ["pdf"]', '[cfgs.pdf]\nvary = ["pdf"]\ntitle = "PDFs"\ndescription = "another"')
    assert fingerprint(scratch / "b", drawn + '\n[plot]\nformats = ["png"]\n') == first
    assert fingerprint(scratch / "c" / "deeper", V3, name="other.toml") == first          # the file's name and path
    assert fingerprint(scratch / "d", V3.replace('tag = "NNPDF23lo"', 'tag = "nnpdf"')) == first   # a tag


def test_a_chain_chosen_by_a_quantity_lists_every_tool_it_can_choose(scratch):
    (scratch / "a").mkdir()
    errand = config.load(written(scratch / "a", SWITCH))
    parts = serials.baseline_parts(errand, errand.configuration("all"))
    assert list(parts["tools"]) == ["first", "other", "rivet"]
    assert parts["chain"] == [["@gen", "rivet"]] and parts["swept"] == ["gen", "mpi", "mpi_b"]    # a compound's fields
    assert all(t["base_cards"] for t in (parts["tools"]["first"], parts["tools"]["other"]))


# ── which Run a run goes into (serials.choose) ───────────────────────────────────────────────────────

import os
import shutil

from test_v3 import _complete, _planned, _ran, trees_of_its_own  # noqa: F401  (the fixture)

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


def test_a_run_of_this_baseline_with_other_points_gives_a_new_serial_and_a_run_without_one_is_named(scratch, trees_of_its_own):
    path = numbered(scratch)
    _ran(_planned(path, "pdf"))
    more = numbered(scratch, V3.replace(THIRD, THIRD + '  { tag = "NNPDF23nlo", value = "LHAPDF6:NNPDF23_nlo_as_0119_qed", label = "NNPDF 2.3 NLO" },\n'))
    wider = _planned(more, "pdf")
    assert wider.configuration.serial == 2
    assert wider.configuration.serial_lines == ["serial: 01_pdf has this baseline, with other points (1 more, 0 fewer): "
                                                "a new serial, 02_pdf"]
    _complete(_planned(path, "pdf", sets=["errand.events=30"]))            # a Run made before config/ was recorded
    bare = _planned(path, "pdf", sets=["errand.events=40"])
    assert bare.configuration.serial_lines == ["serial: 02_pdf has no recorded baseline: heimdall records upgrade Demo records them"]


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
