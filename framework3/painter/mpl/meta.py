"""Rivet's metadata for an analysis (round 32 C3): what an analysis label block's text cites, read once a process."""

from __future__ import annotations

from functools import lru_cache

#: The names a label block's text may cite, each {name}.
FIELDS = ("analysis", "summary", "experiment", "year", "energy", "inspire", "run")


def _energy(values) -> str:
    """Rivet's allowed √s (GeV) as text: "√s = 7 TeV", several joined by ", "; "" when none."""
    shown = [f"{v / 1000:g} TeV" if v >= 1000 else f"{v:.4g} GeV" for v in values if v]
    return "√s = " + ", ".join(shown) if shown else ""


@lru_cache(maxsize=None)
def analysis(name: str) -> dict:
    """The analysis's metadata from Rivet's AnalysisLoader: its summary, experiment, year, √s and INSPIRE id; only its
    name where Rivet has no such analysis or is not importable."""
    out = dict.fromkeys(FIELDS, "")
    out["analysis"] = name
    try:
        import rivet
    except ImportError:
        return out
    found = rivet.AnalysisLoader.getAnalysis(name) if name else None
    if found is None:
        return out
    out.update(summary=found.summary().strip(), experiment=found.experiment(), year=str(found.year()),
               energy=_energy(found.allowedEnergies()), inspire=str(found.inspireId()))
    return out


def text_of(template: str, object_path: str, run: str = "") -> str:
    """A label block's text: `template` with each {field} filled for the analysis `object_path` belongs to (its
    first part, options cut) and the Run's name."""
    name = object_path.strip("/").split("/")[0].split(":")[0] if object_path else ""
    values = {**analysis(name), "run": run}
    return template.format_map(values)
