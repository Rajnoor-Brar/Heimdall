"""V35 as design 22 makes it, end to end (slow: real Pythia and Rivet): two PDFs × two seeds with
`combine = ["replica"]`. Each PDF is a point of two shards, a seed each; its YODA holds both seeds' events, and
the pages have one curve per PDF, labelled by the PDF, drawn from the merged points (round 46 P6.1)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

import support
from support import v3
from support import heimdall
yoda = pytest.importorskip("yoda")

pytestmark = pytest.mark.slow

RUN = """\
[errand]
name          = "seeds"
assignment    = "Demo"
configuration = "one"
event_count   = 1000
threads       = 2

[errand.cfgs.one]
sweeps  = ["pdf", "replica"]
combine = ["replica"]
tools   = [["pythia", "rivet"]]

[prelim]
fifo = ["events.hepmc"]

[tools.pythia]
tool        = "pythia"
baseconfig  = "ep.cmnd"
output_file = "events.hepmc"

[tools.rivet]
tool        = "rivet"
input       = "events.hepmc"
analyses    = ["photo_eic"]
output_file = "jets.yoda"

[quantities.pdf]
values = ["LHAPDF6:MSTW2008lo68cl", "LHAPDF6:NNPDF23_nlo_as_0119_qed"]
tags   = ["MSTW08lo", "NNPDF23nlo"]
labels = ["MSTW 2008 LO", "NNPDF 2.3 NLO"]

[quantities.replica]
target = "pythia/seed"
values = [1, 2]
tags   = ["s1", "s2"]

[plot]
objects = ["*d01-x01-y01"]

[plot.output]
formats = ["png"]
"""


def test_each_pdf_is_its_seeds_merged_and_drawn_as_one_curve(scratch):
    config = support.beside(scratch) / "seeds.toml"
    config.write_text(v3(RUN), encoding="utf-8")
    done = heimdall(scratch, config)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert "── combined" not in done.stdout                    # no view's shard blocks to read (design 31 · 06)
    results = scratch / "results" / "Demo" / "seeds" / "01_one" / "points"     # the points, their shards under them
    for pdf in ("MSTW08lo", "NNPDF23nlo"):
        seeds = [yoda.read(str(results / pdf / "shards" / s / "jets.yoda"))["/RAW/_EVTCOUNT"].numEntries()
                 for s in ("s1", "s2")]
        merged = yoda.read(str(results / pdf / "jets.yoda"))["/RAW/_EVTCOUNT"].numEntries()
        assert merged == sum(seeds) and min(seeds) > 450      # append: 500 events a shard
    page = tomllib.loads(next(support.pages(scratch, Path("Demo") / "seeds" / "01_one").glob("*d01*.toml"))
                         .read_text(encoding="utf-8"))
    assert [c["label"] for c in page["curve"]] == ["MSTW 2008 LO", "NNPDF 2.3 NLO"]
    assert [c["point"] for c in page["curve"]] == ["MSTW08lo", "NNPDF23nlo"]   # the points, not the shards


def test_a_set_draws_one_shard_as_its_own_curve(scratch):
    """design 22 P5: `<point>/<shard>` in a set draws that shard's YODA, a seed's scatter beside its merged point."""
    config = support.beside(scratch) / "seeds.toml"
    drawn = RUN.replace('objects = ["*d01-x01-y01"]\n', 'objects = ["*d01-x01-y01"]\ndraw    = ["seeds"]\n')  # totality alone else
    config.write_text(v3(drawn.replace('[plot.output]', '[[plot.sets]]\nname   = "seeds"\n'
                                       'points = ["MSTW08lo", "MSTW08lo/s1", "MSTW08lo/s2"]\n\n[plot.output]')), encoding="utf-8")
    done = heimdall(scratch, config)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    found = sorted(support.pages(scratch, Path("Demo") / "seeds" / "01_one", "seeds").rglob("*d01*.toml"))
    page = tomllib.loads(found[0].read_text(encoding="utf-8"))
    assert [c["point"] for c in page["curve"]] == ["MSTW08lo", "MSTW08lo/shards/s1", "MSTW08lo/shards/s2"]
    assert len({c["label"] for c in page["curve"]}) == 3                       # the seeds told apart
