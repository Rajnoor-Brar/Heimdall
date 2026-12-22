"""`copies = K` on a table (V31; `shards` until round 46), at plan time: the table becomes K copies in its group, each reading
its share of the events from a FIFO the producer deals to, and the folder's merge tool writes the
table's own output in the next group. The events do not change: seeds follow the generator's cards,
not its argv."""

from __future__ import annotations

import pytest

from plots import plot_data
from core.tools import record
from core.tools import identity
from core.primitives.errors import HeimdallError

from helpers import plan, raw


def copied(k: int = 4, **changes):
    return raw(tools__rivet__copies=k, **changes)


def test_a_copied_rivet_is_k_copies_and_a_merge(scratch):
    _, _, p = plan(copied(4), scratch)
    assert [[s.tag for s in group] for group in p.groups] == [["pythia", "rivet.1", "rivet.2", "rivet.3", "rivet.4"],
                                                            ["rivet.merge"]]
    members = [p.out / f"events.s{i}.hepmc" for i in range(1, 5)]
    assert p.rendered["pythia"].argv[1] == "+".join(map(str, members))       # one deal group: App_Pythia's A+B+C
    assert p.prelim["fifo"] == [f"events.s{i}.hepmc" for i in range(1, 5)]    # the dealt FIFO is gone
    for i, member in enumerate(members, start=1):
        step = p.rendered[f"rivet.{i}"]
        assert step.argv[-1] == str(member)
        assert step.argv[1:3] == ["-o", str(p.out / "shards" / f"jets.s{i}.partial.yoda")]
        assert step.count_check[3] == str(member)                          # its own share of the sidecar
        assert step.count_check[1] == p.out / "events.s1.hepmc.json"        # App_Pythia's: its first output
    merge = p.rendered["rivet.merge"]
    assert merge.argv[1:4] == ["-e", "-o", str(p.res / "jets.partial.yoda")]
    assert merge.argv[4:] == [str(p.out / "shards" / f"jets.s{i}.yoda") for i in range(1, 5)]
    assert merge.env["RIVET_ANALYSIS_PATH"].endswith("build/Rivet")


def test_the_copies_are_technical_and_the_product_is_the_tables(scratch):
    errand, conf, p = plan(copied(3), scratch)
    assert plot_data.yoda_of(p) == p.res / "jets.yoda"
    manifest = record.points_manifest([p], errand, conf)
    products = manifest["points"][0]["products"]
    assert {k: record.manifest_path(p.folders.results, v) for k, v in products.items()} == {"jets.yoda": p.res / "jets.yoda"}


def test_copies_do_not_move_the_seeds(scratch):
    _, _, one = plan(raw(errand__threads=4), scratch)
    _, _, four = plan(copied(4, errand__threads=4), scratch)
    assert identity.seed_basis(one) == identity.seed_basis(four)                 # the same events, dealt differently
    assert identity.identity(one) != identity.identity(four)                     # but not the same point: it reruns


@pytest.mark.parametrize("radius", [{"target": "rivet/photo_eic", "key": "R"},        # jets's radius
                                    {"target": "rivet/photo_eic", "key": {"rivet": "R"}}])
def test_a_quantity_aimed_at_the_table_reaches_every_copy(scratch, radius):
    data = copied(3, errand__cfgs__one__sweeps=["radius"],
                   quantities__radius={**radius, "values": [0.4, 0.7], "tags": ["r04", "r07"]})
    _, _, p = plan(data, scratch, point=1)
    for i in range(1, 4):
        assert "photo_eic:R=0.7" in p.rendered[f"rivet.{i}"].argv
    assert not any("photo_eic:R" in a for a in p.rendered["rivet.merge"].argv)
    assert p.point.name == "r07"


def test_other_outputs_still_get_every_event(scratch):
    data = copied(2, prelim__fifo=["events.hepmc", "copy.hepmc"],
                   tools__pythia__output_file=["events.hepmc", "copy.hepmc"],
                   tools__probe={"tool": "exec", "executable": "/bin/cat", "arguments": ["{input}"],
                                 "input": "copy.hepmc", "streamable": True},
                   errand__cfgs__one__tools=[["pythia", "rivet", "probe"]])
    _, _, p = plan(data, scratch)
    groups = p.rendered["pythia"].argv[1].split(",")
    assert groups == [f"{p.out / 'events.s1.hepmc'}+{p.out / 'events.s2.hepmc'}", str(p.out / "copy.hepmc")]


def test_an_output_path_with_a_separator_is_refused(scratch):
    """`+` and `,` separate App_Pythia's outputs: a path holding one would be split into others."""
    with pytest.raises(HeimdallError, match="contains ',' or '\\+'"):
        plan(copied(2, errand__cfgs__one__sweeps=["q"], quantities__q={"key": {"pythia": "MultipartonInteractions:pT0Ref"},
                                                                 "values": [3.0, 3.2], "tags": ["a+b", "c"]}), scratch)


@pytest.mark.parametrize("changes, message", [
    ({"tools__rivet__copies": 0}, "at least 1"),
    ({"tools__yd2rt": {"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root", "copies": 2},
      "errand__cfgs__one__tools": [["pythia", "rivet"], "yd2rt"]}, "cannot run as copies"),
    ({"tools__rivet__copies": 2, "tools__pythia": {"tool": "exec", "executable": "/bin/true",
                                                   "output_file": "events.hepmc"}}, "cannot deal"),
    ({"tools__rivet__copies": 2, "prelim__fifo": [], "tools__rivet__input": "./tests/reference/legacy_run/x.hepmc"},
     "neither a FIFO nor a file of the point"),
])
def test_what_cannot_run_as_copies_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        plan(raw(**changes), scratch)


def test_the_old_shards_is_refused_naming_copies(scratch):
    """Design 30: `shards = K` is no longer read as `copies = K`; with `copies` beside it, it is refused all the same."""
    for changes in ({"tools__rivet__shards": 4}, {"tools__rivet__shards": 2, "tools__rivet__copies": 2}):
        with pytest.raises(HeimdallError, match=r"\[tools.<name>\] shards is now copies") as refused:
            plan(raw(**changes), scratch)
        assert "old_names.py" in refused.value.hint


def test_a_folders_old_shard_section_is_refused_naming_copies(scratch):
    from core.tools import tools_folders
    (scratch / "tool.toml").write_text('[tool]\nexecutable = "x"\n\n[shard]\nmerge = "merge"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"\[shard\] merge is now \[copies\]"):
        tools_folders._spec(scratch / "tool.toml")
