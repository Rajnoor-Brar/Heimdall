"""A run's results, read from Python (rank 3, V77): for notebooks and the statistics tools (category 9).

    import sys; sys.path.insert(0, "<Heimdall>/framework")      # Heimdall's venv has it (heimdall.pth)
    from core.tools import results

    for point in results.load("Demo/jets", "pdf"):
        print(point.name, point.values["pdf"].label, point.complete, point.yoda())

It reads what a run wrote, its `points.json` manifest (records/<A>/<E>/<R>/points.json, every point
even under --points), and plans nothing, so it is quick and needs no tool installed. `complete` is the
manifest's, as of the run that wrote it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from core.errand import config as configmod
from core.primitives import formats
from . import old_runs, serials
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, results_root
from .record import check_format, manifest_path
from .tools_point import run_dir


@dataclass(frozen=True)
class Value:
    tag: str
    label: str
    value: object
    swept: bool


@dataclass(frozen=True)
class Point:
    name: str
    index: int
    values: dict[str, Value]
    products: dict[str, Path]                       # product name → its path in results/
    results: Path
    output: Path
    complete: bool
    identity: str = ""
    seed: int | None = None
    page: tuple = field(default_factory=tuple)      # the plot_points part of its values

    def yoda(self) -> Path | None:
        """The point's YODA product (the first, if it has several)."""
        return next((p for name, p in self.products.items() if formats.is_yoda(name)), None)

    def root(self) -> Path | None:
        return next((p for name, p in self.products.items() if name.endswith(".root")), None)


def manifest(config: str, configuration: str | None = None) -> Path:
    """Where a configuration's points.json is."""
    errand = configmod.load(config)
    chosen = errand.pick(configuration)
    if chosen.serial_auto:                              # the Run of its baseline, else where this file last ran
        chosen.serial, _ = serials.resolve(errand, chosen, "results")
    return records_root() / run_dir(errand, chosen) / "points.json"


def load(config: str, configuration: str | None = None) -> list[Point]:
    """The points of one configuration, as its last run recorded them."""
    path = manifest(config, configuration)
    old_runs.refuse(path.parent)
    if not path.is_file():
        raise HeimdallError("this configuration has no results yet", where=str(path), hint="heimdall run it first")
    data = json.loads(path.read_text(encoding="utf-8"))
    check_format(data, path)
    records = path.parent                                  # the Run's folder in each tree
    results = results_root() / records.relative_to(records_root())
    out = []
    for entry in data.get("points", []):
        out.append(Point(
            name=entry["name"], index=entry.get("index", 0),
            values={q: Value(v.get("tag", ""), v.get("label", ""), v.get("value"), bool(v.get("swept")))
                    for q, v in entry.get("values", {}).items()},
            products={name: manifest_path(results, p) for name, p in entry.get("products", {}).items()},
            results=manifest_path(results, entry.get("results", "")), output=manifest_path(records, entry.get("output", "")),
            complete=bool(entry.get("complete")), identity=entry.get("identity", ""), seed=entry.get("seed"),
            page=tuple(entry.get("page", []))))
    return out


def runs(config: str) -> dict[str, list[Point]]:
    """Every configuration of a config that has run: its key → its points."""
    errand = configmod.load(config)
    found = {}
    for key in errand.configurations:
        try:
            found[key] = load(config, key)
        except HeimdallError:
            continue
    return found
