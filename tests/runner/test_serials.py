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
