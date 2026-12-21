"""A quantity's label (round 40, V539, V540): `[quantities.<q>] label`, the vocabulary's, and what a reader sees."""

from __future__ import annotations


from core.errand import config_model
from plots import plotdoc


PTMIN = {"values": [5.0, 10.0], "tags": ["5", "10"], "key": {"pythia": "PhaseSpace:pTHatMin"}}


# ── the key and the model (P2.1) ────────────────────────────────────────────────────────────────


def test_model_the_plot_document_carries_a_label_only_when_set():
    """The plot stage draws from the Run's document: a label rides in its [quantities.<q>], written only when set."""
    labelled = config_model.Quantity("ptmin", [5.0], tags=["5"], label="$p_T$")
    assert plotdoc._quantity(labelled)["label"] == "$p_T$"
    assert "label" not in plotdoc._quantity(config_model.Quantity("ptmin", [5.0], tags=["5"]))
    assert plotdoc._quantity_of("ptmin", plotdoc._quantity(labelled)).label == "$p_T$"


# ── the vocabulary and the one reader (P2.2) ────────────────────────────────────────────────────

def _q(name, label=""):
    return config_model.Quantity(name, [1.0, 2.0], label=label)


# ── no identity moves (P2.3) ────────────────────────────────────────────────────────────────────


# ── the reader-facing sites (P4.3) ──────────────────────────────────────────────────────────────

def test_sites_the_summarys_best_by_value_names_a_quantity_by_its_label():
    from stats import ranking
    from plots import statstable
    base = {"stratum": "c", "page": "p1", "object": "run/pt/jet", "is_reference": False, "ndf": 10, "bins": 10, "reference": "data"}
    rows = [{**base, "point": p, "curve": p, "chi2_ndf": v} for p, v in (("py8_a", 1.0), ("py8_b", 2.0))]
    values = {"py8_a": {"pdf": "a"}, "py8_b": {"pdf": "b"}}
    ranked = ranking.rank(rows, ranking.settings_of({"metrics": ["chi2_ndf"]}), values=values)

    def table(**labels):
        tables = statstable.summary().engine.summary_inputs(rows, "h", ranked, best_n=1, **labels).tables
        return next(t for t in tables["best-by-value"] if t.key.startswith("best-"))
    plain, named = table(), table(labels={"pdf": "PDF"})
    assert plain.key == named.key == "best-pdf"
    assert plain.title.startswith("Best by pdf") and named.title.startswith("Best by PDF")
    assert [r.label for r in named.rows][::2] == ["PDF = a", "PDF = b"]


def test_sites_the_stats_read_labels_from_the_runs_document(tmp_path):
    """statstable.quantity_labels: from the Run's plot document, its own label, else the vocabulary's, else the name."""
    from plots import statstable
    numbers = tmp_path / "statistics" / "numbers"
    numbers.mkdir(parents=True)
    (tmp_path / "plot.toml").write_text('[quantities.ptmin]\nlabel = "$p_T$"\npoints = []\n\n[quantities.sqrts]\npoints = []\n\n'
                                        '[quantities.lepton]\npoints = []\n', encoding="utf-8")
    assert statstable.quantity_labels(numbers) == {"ptmin": "$p_T$", "sqrts": r"$\sqrt{s}$", "lepton": "lepton"}
    assert statstable.quantity_labels(numbers, axis=True)["sqrts"] == r"$\sqrt{s}$ [GeV]"
    assert statstable.quantity_labels(tmp_path / "no" / "statistics" / "numbers") == {}
