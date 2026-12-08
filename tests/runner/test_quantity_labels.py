"""A quantity's label (round 40, V539, V540): `[quantities.<q>] label`, the vocabulary's, and what a reader sees."""

from __future__ import annotations

import pytest

from runner import config_model, identity, plotdoc, quantities, tools, tools_argv, sweep
from runner.errors import HeimdallError

from helpers import parse, parse_at, raw
from test_errand_file import V3, load

PTMIN = {"values": [5.0, 10.0], "tags": ["5", "10"], "key": {"pythia": "PhaseSpace:pTHatMin"}}


# ── the key and the model (P2.1) ────────────────────────────────────────────────────────────────

def test_model_an_errands_label_is_read(scratch):
    errand = parse_at(raw(quantities__ptmin={**PTMIN, "label": r"$p_T^{\mathrm{min}}$"}), scratch / "t.toml")
    assert errand.quantities["ptmin"].label == r"$p_T^{\mathrm{min}}$"
    assert errand.quantities["pdf"].label == ""


def test_model_a_tlatex_label_is_refused_with_its_latex(scratch):
    with pytest.raises(HeimdallError, match="is TLatex") as caught:
        parse_at(raw(quantities__ptmin={**PTMIN, "label": "#sqrt{s}"}), scratch / "t.toml")
    assert caught.value.where.endswith("[quantities.ptmin].label") and "\\sqrt" in caught.value.hint


def test_model_a_compounds_first_field_has_the_label_and_the_others_none(scratch):
    text = V3.replace('[cfgs.pdf]\npoints = "pdf"', '''[cfgs.nuclei]
points = "collision"

[quantities.collision]
label  = "collision"
fields = { energies = "energies", nucleus = { pythia = "PDF:nPDFBeamA" } }
points = [
  { tag = "p",  energies = [130, 9], nucleus = 2212 },
  { tag = "Au", energies = [100, 9], nucleus = 1000791970 },
]''').replace('''[quantities.energies]
fixed  = "18x275"
points = [{ tag = "18x275", value = [275, 18], label = "18x275 GeV" }]
''', "")
    errand = load(scratch, text)
    assert errand.quantities["energies"].label == "collision"
    assert errand.quantities["collision_nucleus"].label == ""


def test_model_the_plot_document_carries_a_label_only_when_set():
    """The plot stage draws from the Run's document: a label rides in its [quantities.<q>], written only when set."""
    labelled = config_model.Quantity("ptmin", [5.0], tags=["5"], label="$p_T$")
    assert plotdoc._quantity(labelled)["label"] == "$p_T$"
    assert "label" not in plotdoc._quantity(config_model.Quantity("ptmin", [5.0], tags=["5"]))
    assert plotdoc._quantity_of("ptmin", plotdoc._quantity(labelled)).label == "$p_T$"


# ── the vocabulary and the one reader (P2.2) ────────────────────────────────────────────────────

def _q(name, label=""):
    return config_model.Quantity(name, [1.0, 2.0], label=label)


def test_vocabulary_an_errands_label_over_the_vocabularys_over_the_name():
    assert quantities.quantity_label(_q("sqrts", r"$\sqrt{s_{ep}}$")) == r"$\sqrt{s_{ep}}$"
    assert quantities.quantity_label(_q("sqrts")) == r"$\sqrt{s}$"
    assert quantities.quantity_label(_q("energies")) == "$E$"
    assert quantities.quantity_label(_q("ptmin")) == "ptmin"
    assert quantities.quantity_label(_q("@run")) == "@run"


def test_vocabulary_an_axis_adds_the_unit_once():
    assert quantities.quantity_label(_q("sqrts"), axis=True) == r"$\sqrt{s}$ [GeV]"
    assert quantities.quantity_label(_q("sqrts", r"$\sqrt{s}$ [GeV]"), axis=True) == r"$\sqrt{s}$ [GeV]"
    assert quantities.quantity_label(_q("ptmin", "$p_T$"), axis=True) == "$p_T$"
    assert quantities.quantity_label(_q("pdf"), axis=True) == "PDF"


def test_vocabulary_every_word_has_a_label():
    assert all(isinstance(entry.get("label"), str) and entry["label"] for entry in quantities.shipped_vocabulary().values())
    assert "label" in quantities.DECLARING


# ── no identity moves (P2.3) ────────────────────────────────────────────────────────────────────

def test_identity_a_label_moves_no_point(scratch):
    """The same errand with and without a label on a swept quantity: each point's identity parts and hash the same."""
    def ids(data):
        errand = parse(data, scratch)                     # beside the fixture's cards
        configuration = errand.pick(None)
        master = quantities.load_master(errand.assignment, errand.master_toml)
        out = []
        for point in sweep.points(errand, configuration):
            plan = tools.plan_point(errand, configuration, point, master)
            tools_argv.finalise(plan, 12345)
            out.append((identity.identity_parts(plan), identity.identity(plan)))
        return out
    swept = {"errand__cfgs__one__sweeps": ["pdf", "ptmin"]}
    plain = ids(raw(quantities__ptmin=PTMIN, **swept))
    named = ids(raw(quantities__ptmin={**PTMIN, "label": "$p_T^{min}$"},
                    quantities__pdf={**raw()["quantities"]["pdf"], "label": "parton densities"}, **swept))
    assert len(plain) == 4 and plain == named


# ── the reader-facing sites (P4.3) ──────────────────────────────────────────────────────────────

def test_sites_the_summarys_best_by_value_names_a_quantity_by_its_label():
    from stats import ranking
    from runner import statstable
    base = {"stratum": "c", "page": "p1", "object": "run/pt/jet", "is_reference": False, "ndf": 10, "bins": 10, "reference": "data"}
    rows = [{**base, "point": p, "curve": p, "chi2_ndf": v} for p, v in (("py8_a", 1.0), ("py8_b", 2.0))]
    values = {"py8_a": {"pdf": "a"}, "py8_b": {"pdf": "b"}}
    ranked = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}), values=values)

    def table(**labels):
        model = statstable.summary().summary_model(rows, "h", ranked, best_n=1, **labels)
        marginals = next(s for s in model.sections if s.key == "marginals")    # Best by value in it (round 44 P5.3)
        return next(t for t in marginals.items if t.key.startswith("best-"))
    plain, named = table(), table(labels={"pdf": "PDF"})
    assert plain.key == named.key == "best-pdf"
    assert plain.title.startswith("Best by pdf") and named.title.startswith("Best by PDF")
    assert [r.label for r in named.rows][::2] == ["PDF = a", "PDF = b"]


def test_sites_the_stats_read_labels_from_the_runs_document(tmp_path):
    """statstable.quantity_labels: from the Run's plot document, its own label, else the vocabulary's, else the name."""
    from runner import statstable
    numbers = tmp_path / "statistics" / "numbers"
    numbers.mkdir(parents=True)
    (tmp_path / "plot.toml").write_text('[quantities.ptmin]\nlabel = "$p_T$"\npoints = []\n\n[quantities.sqrts]\npoints = []\n\n'
                                        '[quantities.lepton]\npoints = []\n', encoding="utf-8")
    assert statstable.quantity_labels(numbers) == {"ptmin": "$p_T$", "sqrts": r"$\sqrt{s}$", "lepton": "lepton"}
    assert statstable.quantity_labels(numbers, axis=True)["sqrts"] == r"$\sqrt{s}$ [GeV]"
    assert statstable.quantity_labels(tmp_path / "no" / "statistics" / "numbers") == {}
