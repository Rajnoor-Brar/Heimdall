"""The helpers tests/runner's modules share by importing each other (test_lifecycle, test_errand_file,
test_selectors; and house's config_names), gathered for tests3 (round 61 P2): each as it is there, but planning through the new tree's
`core.tools.planning.build_plans` (today's `session_plan.build_plans` without the plot checks) and `configure.given_stages`
as `planning.given_stages`. A copied test imports them from here; nothing else in it changes. Below them, tests/runner/helpers.py
whole (its name is this module's), its imports the new tree's."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

import copy

from core.errand import config, config_model, quantities, sweep
from core.primitives import fileio
from core.primitives.paths import configs_root
from core.tools import identity, library, planning, record, record_snapshot, tools, tools_argv, tools_folders
from core.tools.request import RunRequest


# ── test_lifecycle.py: trees
@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


# ── test_lifecycle.py: planned
def planned(name: str, key: str, sets=()):
    return planning.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)


# ── test_lifecycle.py: OWN
OWN = ["errand.library=false"]                   # the points in the Run's own folders, not pooled


# ── test_lifecycle.py: finished
def finished(plan) -> None:
    """A point as a completed run leaves it: a log, its cards, a product, its records."""
    (plan.out / "cards").mkdir(parents=True, exist_ok=True)
    (plan.out / "pythia.log").write_text("x\n", encoding="utf-8")
    plan.res.mkdir(parents=True, exist_ok=True)
    record.provenance_file(plan).parent.mkdir(parents=True, exist_ok=True)
    record.provenance_file(plan).write_text(json.dumps({"seed": 1}), encoding="utf-8")
    fileio.write_atomic(record.complete_marker(plan), plan.identity + "\n")


# ── test_errand_file.py: V3
V3 = """[errand]
assignment = "Demo"
name    = "pair"
configuration = "single"
events  = 10
threads = 1
chain   = [["pythia", "rivet"], "yd2rt"]

[tools.pythia]
card   = "ep.cmnd"
output = "events.hepmc"            # a FIFO: rivet reads it in the same group

[tools.rivet]
input    = "pythia"               # by its producer
analyses = ["photo_eic"]
output   = "jets.yoda"

[tools.yd2rt]
input  = "rivet"
output = "jets.root"

[quantities.energies]
fixed  = "18x275"
points = [{ tag = "18x275", value = [275, 18], label = "18x275 GeV" }]

[quantities.pdf]
fixed  = "MSTW08lo"
points = [
  { tag = "MSTW08lo",  value = "LHAPDF6:MSTW2008lo68cl",         label = "MSTW 2008 LO" },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },
]

[cfgs.single]
description = "One run at the fixed point"

[cfgs.pdf]
points = "pdf"
"""


# ── test_errand_file.py: written
def written(scratch: Path, text: str, name: str = "run.toml") -> str:
    """The errand file in scratch, with the fixture's cards beside it (a bare name is beside the file naming it)."""
    import shutil
    from core.primitives.paths import configs_root
    path = scratch / name
    path.write_text(text, encoding="utf-8")
    for card in (configs_root() / "Demo").iterdir():
        if card.suffix != ".toml" and card.is_file() and not (scratch / card.name).exists():
            shutil.copy(card, scratch / card.name)
    return str(path)


# ── test_errand_file.py: load
def load(scratch: Path, text: str, name: str = "run.toml") -> config_model.Errand:
    return config.load(written(scratch, text, name))


# ── test_errand_file.py: _planned
def _planned(path: str, key: str, sets=(), rerun: bool = False):
    return planning.build_plans(RunRequest(config=path, overrides=tuple(sets), rerun=rerun), key)


# ── test_errand_file.py: trees_of_its_own
@pytest.fixture
def trees_of_its_own(scratch, monkeypatch):
    """records/, logs/ and results/ of this test alone: a folder's number depends on what is on disk."""
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    return scratch


# ── test_errand_file.py: _complete
def _complete(planned) -> None:
    """Each point as a finished run leaves it: its .complete marker, holding its identity (a pooled point's, the library
    key, in its entry, which the Run links)."""
    for plan in planned.plans:
        plan.out.mkdir(parents=True, exist_ok=True)
        if plan.library:
            library.link(plan)
        fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")


# ── test_errand_file.py: _ran
def _ran(planned) -> None:
    """A run's records: its points complete, and its config/ with what it was given (its baseline)."""
    _complete(planned)
    record_snapshot.write_snapshot(planned.errand, planned.configuration, planned.every, planning.given_stages(planned))


# ── test_selectors.py: SWITCH
SWITCH = """[errand]
assignment = "Demo"
name    = "switch"
configuration = "all"
events  = 10
threads = 1
chain   = [["@gen", "rivet"]]

[tools.first]
uses   = "pythia"
card   = "ep.cmnd"
output = "events.hepmc"

[tools.other]
uses   = "pythia"
card   = "ep.cmnd"
output = "events.hepmc"

[tools.rivet]
input    = "events.hepmc"
analyses = ["photo_eic"]
output   = "jets.yoda"

[quantities.gen]
points = [{ tag = "p1", value = "first" }, { tag = "p2", value = "other" }]

[quantities.mpi]                      # one switch, each generator (each table) its own field
fields = { a = { first = "PartonLevel:MPI" }, b = { other = "PartonLevel:ISR" } }
points = [{ tag = "on", a = "on", b = "on" }, { tag = "off", a = "off", b = "off" }]

[cfgs.all]
points = { gen = "all", mpi = "all" }
"""


# ── house.py: config_names (core.offices, round 64)
def config_names(assignment: str | None = None) -> list[str]:
    """Every configs/<folder>/<E>.toml that has an [errand], as <folder>/<E>; one with [run] too (the names
    before the Assignment/Errand names), so that reading it says what rewrites it."""
    root = configs_root()
    names = []
    for path in sorted(root.glob(f"{assignment or '*'}/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            has_run = "errand" in data or "run" in data
        except (OSError, tomllib.TOMLDecodeError):
            has_run = True                                   # a broken file is listed, and says so
        if has_run:
            names.append(str(path.relative_to(root).with_suffix("")))
    return names


# ── tests/runner/helpers.py, whole: a dict in, a parsed Errand out (never written under configs/)
BASE = {
    "errand": {"name": "t", "assignment": "Demo", "configuration": "one", "event_count": 10, "threads": 1,
            "cfgs": {"one": {"tools": [["pythia", "rivet"]]}}},
    "prelim": {"fifo": ["events.hepmc"]},
    "tools": {
        "pythia": {"tool": "pythia", "baseconfig": "ep.cmnd", "output_file": "events.hepmc"},
        "rivet": {"tool": "rivet", "input": "events.hepmc", "analyses": ["photo_eic"], "output_file": "jets.yoda"},
    },
    "quantities": {
        "pdf": {"values": ["LHAPDF6:MSTW2008lo68cl", "LHAPDF6:NNPDF23_lo_as_0130_qed"], "tags": ["MSTW08lo", "NNPDF23lo"]},
    },
}


def raw(**changes) -> dict:
    data = copy.deepcopy(BASE)
    for dotted, value in changes.items():
        table = data
        *head, last = dotted.split("__")
        for part in head:
            table = table.setdefault(part, {})
        if value is None:
            table.pop(last, None)
        else:
            table[last] = value
    return data


#: The model's keys (what config.parse reads) → an errand file's, per table (runner/v3.py reads the file into the model).
_ERRAND = {"event_count": "events", "tools": "chain", "sweeps": "points"}
_CFG = {**_ERRAND, "label": "folder", "static": "fixed"}
_TOOL = {"baseconfig": "card", "output_file": "output"}


def _points(sweeps):
    """A model's sweeps (names, each an axis) as the `points` expression that makes the same grid: one name, or a
    product of every value of each; `[{ "points": rows }]`, its rows. Anything else is written as given."""
    if not isinstance(sweeps, list) or not all(isinstance(s, str) for s in sweeps):
        if isinstance(sweeps, list) and len(sweeps) == 1 and isinstance(sweeps[0], dict) and set(sweeps[0]) == {"points"}:
            return sweeps[0]["points"]
        return sweeps
    return [] if not sweeps else sweeps[0] if len(sweeps) == 1 else {name: "all" for name in sweeps}


def _table(table: dict, keys: dict) -> dict:
    return {keys.get(k, k): _points(v) if k == "sweeps" else v for k, v in _seed(table).items()}


def _seed(table: dict) -> dict:
    out = {k: v for k, v in table.items() if k not in ("seed_type", "manual_seed")}
    if table.get("seed_type") == "manual":
        out["seed"] = table.get("manual_seed", "manual")
    elif "seed_type" in table:
        out["seed"] = table["seed_type"]
    return out


def as_file(data: dict) -> dict:
    """A model dict (raw()) as the errand file that reads to it: what a test writes to disk, since only that form is
    read. [prelim]'s interfaces are left out (the chain infers them); its commands are [errand]'s."""
    data = copy.deepcopy(data)
    out: dict = {}
    if "config" in data:
        out["file"] = data.pop("config")
    static = data.pop("static", {})
    prelim = data.pop("prelim", {})
    if "errand" in data:
        errand = data.pop("errand")
        cfgs = errand.pop("cfgs", {})
        out["errand"] = _table(errand, _ERRAND)
        if prelim.get("commands"):
            out["errand"]["commands"] = prelim["commands"]
        if cfgs:
            out["cfgs"] = {name: _table(cfg, _CFG) for name, cfg in cfgs.items()}
    if "tools" in data:
        out["tools"] = {}
        for tag, table in data.pop("tools").items():
            table = {_TOOL.get(k, k): v for k, v in table.items()}
            if table.get("tool") == tag:
                table.pop("tool")
            elif "tool" in table:
                table["uses"] = table.pop("tool")
            out["tools"][tag] = table
    if "quantities" in data:
        out["quantities"] = {}
        for name, q in data.pop("quantities").items():
            q = dict(q)
            if "values" in q:
                values, tags = q.pop("values"), q.pop("tags", None)
                labels, styles = q.pop("labels", None), q.pop("styles", None)
                rows = []
                for i, value in enumerate(values):
                    row = {"tag": tags[i] if tags else str(value), "value": value}
                    if labels:
                        row["label"] = labels[i]
                    if styles and styles[i]:
                        row["style"] = styles[i]
                    rows.append(row)
                q["points"] = rows
            key, target = q.pop("key", None), q.pop("target", None)
            if target is not None:                      # to = { target = its key, or true }
                targets = [target] if isinstance(target, str) else target
                q["to"] = {t: key if isinstance(key, str) else (key or {}).get(t.split("/")[0], True) for t in targets}
            elif key is not None:
                q["to"] = key
            if name in static:
                q["fixed"] = static[name]
            out["quantities"][name] = q
    out.update(data)                                    # [plot], [stats], [ranking], [report], [cluster], [heimdall]
    if any(k in out for k in ("errand", "tools", "quantities")) and not ("file" in out or "cfgs" in out
                                                                       or "chain" in out.get("errand", {})):
        out["file"] = {}                                # an errand file, or a file of its tables, says it is one
    return out


def file_text(data: dict) -> str:
    """as_file(data) as TOML: what a test writes for an errand file (or a file one imports)."""
    import tomli_w
    return tomli_w.dumps(as_file(data))


from support import beside  # noqa: E402,F401,I001  (the fixture's cards beside an errand file)


def parse(data: dict, scratch: Path) -> config_model.Errand:
    """`data` as the errand file configs/Demo/t.toml of the scratch work dir, beside the fixture's cards (a bare
    name is beside the file naming it); nothing is written."""
    from core.primitives.paths import configs_root
    return parse_at(data, configs_root() / "Demo" / "t.toml")


def parse_at(data: dict, path: Path) -> config_model.Errand:
    """`data` (raw()'s model dict) read as the errand file at `path` reads: written in the file's own form."""
    return config.parse(as_file(data), path)


def plan(data: dict, scratch: Path, configuration: str | None = None, point: int = 0):
    errand = parse(data, scratch)
    conf = errand.pick(configuration)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, conf)
    result = tools.plan_point(errand, conf, points[point], master)
    tools_argv.finalise(result, 12345)
    return errand, conf, result


def plans_of(name: str, configuration: str | None = None, sets=()):
    """A config by name (it resolves under the scratch work's configs/): its run, configuration, points and the
    points' plans, with identities and seeds, before the seeds are written into the cards."""
    errand = config.load(name, sets=list(sets))
    conf = errand.pick(configuration)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, conf)
    out = [tools.plan_point(errand, conf, point, master) for point in points]
    for p in out:
        p.identity = identity.identity(p)
    record.assign_seeds(out)
    return errand, conf, points, out


def plans(name: str, configuration: str | None = None, sets=()):
    """The finalised plans of a config's points (seeds written), as `heimdall run --plan` makes them."""
    *_, out = plans_of(name, configuration, sets)
    for p in out:
        tools_argv.finalise(p, p.seed)
    return out


def render_context(folder: str, **context) -> dict:
    """The context the runner passes a folder's render.py (L26: the real type): its [card] owned and
    [render] data (V61), and the keys given."""
    spec = tools_folders.folders()[folder].spec
    return {"owned": list(spec.get("card", {}).get("owned", [])), "render": spec.get("render", {}), **context}

