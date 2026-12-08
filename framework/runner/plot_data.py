"""A plot's data (rank 4): the 1D objects of the points' YODA product (not /RAW, /TMP or the run counters) and their
/RAW twins (min_entries voids by their entries); reference data only through the explicit [plot].data map (L18); the
points recorded and drawable, and the failure logs."""

from __future__ import annotations

import contextvars
import functools
import os
import json
import re
import subprocess
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import formats, hepfiles, plugins, tools
from .errors import HeimdallError
from .plot_figures import by_class
from .paths import cache_root, heimdall_root, log_settings, resolve
from .record import check_format, manifest_path, recorded_identity
from .status import clean_text, digest
from .sweep import SHARDS, tag_of
from .tools_point import run_folders
from .values import label_of as value_label, tag_of as value_tag
from .tools_cards import sha256_file


# ── inputs ───────────────────────────────────────────────────────────────────────────────────

base_of = hepfiles.base_path


def objects_of(yoda: Path) -> list[str]:
    """The 1D objects of a YODA file that get pages (hepfiles.objects: .gz too)."""
    return hepfiles.objects(yoda)


def raws_of(yoda: Path) -> set[str]:
    """The /RAW Histo1D twins a YODA file has, whose entries void sparse bins (hepfiles.raw_twins)."""
    return hepfiles.raw_twins(yoda)


def _sha(path: Path) -> str:
    return sha256_file(path)


#: Where a drawing's failures are logged (V204): records/<A>/<E>/<R>/logs/plot/, set by draw() and measure() for the
#: drawing under way (a ContextVar: a pipelined sweep's runs draw on threads of their own).
_LOGS: contextvars.ContextVar = contextvars.ContextVar("plot_logs", default=None)


def logs_of(plans) -> Path | None:
    """A drawing's log folder: its configuration's records/<A>/<E>/<R>/logs/plot/ (None without one)."""
    first = next(iter(plans or []), None)
    folders = getattr(first, "folders", None)
    return folders.logs / "plot" if folders is not None else None


def failure_log(name: str, text: str, header: dict, append: bool = False) -> Path | None:
    """A failure's output (a page mpl could not draw: its traceback), cleaned and digested (V204), as `name`.log in
    the drawing's log folder; None when no drawing is under way (heimdall u-res overlay)."""
    folder = _LOGS.get()
    if folder is None:
        return None
    lines = clean_text(text).rstrip("\n").split("\n")
    numbered = list(enumerate(lines, 1))
    settings = log_settings()
    path = folder / (re.sub(r"[^A-Za-z0-9_.-]+", "_", name) + ".log")
    path.parent.mkdir(parents=True, exist_ok=True)
    said = digest(numbered[:settings["head"]], numbered[-settings["tail"]:] if settings["tail"] else [],
                  [(n, line) for n, line in numbered if re.search(r"\b(?:Error|ERROR|error)\b", line)][:500],
                  0, len(lines), 0, header)
    with open(path, "a" if append else "w", encoding="utf-8") as handle:
        handle.write(said)
    return path


def page_log(name: str, trace: str) -> Path | None:
    """A page mpl could not draw: its traceback as `failure_log` keeps it, the `log` mpl's draw() is handed (V204)."""
    return failure_log(name, trace, {"tag": "mpl", "page": name})


def _cached(target: Path, stamp: Path, digest: str, build) -> bool:
    """`build()` unless `target` and `stamp` exist and the stamp holds `digest` (what the target was made from: its
    sources' sha256 and the settings); then the stamp written. Whether it was built."""
    if target.exists() and stamp.exists() and stamp.read_text(encoding="utf-8").strip() == digest.strip():
        return False
    build()
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(digest, encoding="utf-8")
    return True


def rivet_reference(analysis: str, where: str = "") -> Path:
    """An analysis's reference file, as Rivet finds it: RIVET_DATA_PATH's places first, then build/Rivet (ours), then
    Rivet's own data directory (round 29: the same search for `overlay --ref` and a `rivet:` map value). Not found:
    refused, naming the analysis and every place searched."""
    places = [Path(p) for p in os.environ.get("RIVET_DATA_PATH", "").split(os.pathsep) if p] + list(hepfiles.rivet_dirs())
    for place in dict.fromkeys(places):
        for candidate in (place / f"{analysis}{end}" for end in formats.YODA_ENDINGS):
            if candidate.is_file():
                return candidate
    raise HeimdallError(f"Rivet has no reference data for {analysis}", where=where or None,
                        hint=f"looked for {analysis} as {', '.join(formats.YODA_ENDINGS)} in {', '.join(map(str, dict.fromkeys(places)))}")


@functools.lru_cache(maxsize=1)
def rivet_version() -> str:
    """The Rivet the stack has (`rivet-config --version`), "" when it cannot say: a resolved reference's provenance."""
    try:
        found = subprocess.run(["rivet-config", "--version"], capture_output=True, text=True, timeout=30, encoding="utf-8")
        return found.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


#: A reference named as Rivet's own data: "rivet:<Analysis>" ([plot.data].file, a map value; round 29).
RIVET_PREFIX = "rivet:"


def rivet_analysis(value) -> str | None:
    """The analysis a "rivet:<Analysis>" value names, else None."""
    return value[len(RIVET_PREFIX):] if isinstance(value, str) and value.startswith(RIVET_PREFIX) else None


#: A reference named as a HEPData record's table (round 51 P3.2): "hepdata:<record>/<object>", a map value.
HEPDATA_PREFIX = "hepdata:"


def hepdata_value(value) -> tuple[str, str] | None:
    """The (record, object) a "hepdata:<record>/<object>" value names, else None."""
    if not (isinstance(value, str) and value.startswith(HEPDATA_PREFIX)):
        return None
    record, _, obj = value[len(HEPDATA_PREFIX):].partition("/")
    return (record, obj) if record and obj else None


def hepdata_record(record: str, errand, where: str = "") -> Path:
    """A record's submission under datasets/hepdata/ (R4): <record>.zip (or another archive's ending), else the folder
    <record>/; a record named without its version (ins<N>), the latest version saved. Missing: refused, `heimdall
    utils hepdata <record>` the hint."""
    places = [resolve(f"hepdata/{record}{end}", "data", assignment=errand.assignment, where=where)
              for end in formats.HEPDATA_ENDINGS if end != ".yaml"]
    places.append(resolve(f"hepdata/{record}", "data", assignment=errand.assignment, where=where))
    found = next((p for p in places if p.is_file() or formats.is_hepdata(p) and p.is_dir()), None)
    named = formats.HEPDATA_RECORD.match(record)
    if found is None and named and not named.group(2):     # ins<N>: the latest version saved
        saved = sorted((p for p in places[-1].parent.glob(f"{record}v*") if formats.HEPDATA_RECORD.match(formats.record_of(p))),
                       key=lambda p: int(formats.HEPDATA_RECORD.match(formats.record_of(p)).group(2)))
        found = saved[-1] if saved else None
    if found is None:
        raise HeimdallError(f"no HEPData record {record} in datasets/hepdata/", where=where,
                            hint=f"heimdall utils hepdata {record} fetches it")
    return found


def data_source(name: str, errand, *, convert: bool = True) -> Path:
    """[plot.data].file: `rivet:<Analysis>` is Rivet's own reference file (`rivet_reference`), which every
    installation has; anything else is under datasets/, a foreign file (a table, a ROOT file; round 51 P2.3) read
    through its conversion in <work>/.cache/datasets/ (formats.as_yoda), or with `convert` off the file itself, as a
    plot document records it."""
    if rivet_analysis(name):
        return rivet_reference(rivet_analysis(name), f"{errand.path}: [plot.data].file")
    source = resolve(name, "data", assignment=errand.assignment, where=f"{errand.path}: [plot.data].file")
    if not source.is_file() and not (source.is_dir() and formats.is_hepdata(source)):
        from .paths import dataset_listed
        raise HeimdallError("the reference data file does not exist", where=str(source),
                       hint="datasets.toml lists it: `heimdall utils setup .` fetches it" if dataset_listed(source) else
                       "put it in datasets/ (tracked), or list it in datasets.toml (url, sha256) for heimdall utils setup to fetch; "
                       "`rivet:<Analysis>` names Rivet's own reference data")
    if not formats.readable(source):
        raise HeimdallError("plot does not read this reference data file", where=str(source), hint=f"plot reads {formats.said()}")
    return formats.as_yoda(source, cache_root() / "datasets") if convert else source


# ── what a page draws: points, as planned or as recorded (V158) ─────────────────────────────────

@dataclass
class Member:
    """A point (or combined group) the plot stage draws from its record, with no tool planned (V158): what
    a plan gives a page, read from the configuration's points.json and the point's records."""
    point: object                      # sweep.Point: its name and choice
    values: dict                       # each active quantity's value index, swept or fixed
    folders: object                    # tools_point.RunFolders
    yoda: Path | None                  # its YODA product
    texts: dict = field(default_factory=dict)       # what its tools' folders give page texts ({opt:…})
    context: dict = field(default_factory=dict)
    identity: str = ""                 # the identity points.json says it ran with …
    recorded: str | None = None        # … and the one its .complete holds (None: not complete)
    shards: list = field(default_factory=list)      # a merged point's shards (design 22), Members named <point>/shards/<tag>
    yodas: list = field(default_factory=list)       # its YODA products when several (round 49); `yoda` is then their assembly


def recorded(errand, configuration) -> list[Member]:
    """A configuration's points as its record has them: points.json's (every point the run planned), the run
    (the record's snapshot) giving their quantities; combined groups (`combine`) in their place. Each is
    complete when its .complete holds the identity points.json names."""
    from . import quantities as qmod
    from .sweep import points as sweep_points
    here = run_folders(errand, configuration)
    if not here.manifest.is_file():
        raise HeimdallError("this configuration has no record yet", where=str(here.manifest), hint="heimdall run it first")
    manifest = json.loads(here.manifest.read_text(encoding="utf-8"))
    check_format(manifest, here.manifest)
    entries = manifest.get("points", [])
    swept = sweep_points(errand, configuration)
    made = {p.name: p for p in swept}
    units = {u.point.name: u for u in tools.units(errand, configuration, swept)} if tools.sharded(configuration) else {}
    static = qmod.static_values(errand, configuration)

    def marker(name: str) -> str | None:
        path = here.points / name / ".complete"
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    out = []
    merged = False                             # a Run of merged points (design 22), not of V35's combined groups
    for entry in entries:
        unit = units.get(entry.get("name"))
        point = made.get(entry.get("name")) or (unit.point if unit else None)
        if point is None:                      # not a point this configuration makes (an edited snapshot)
            continue
        yodas = chosen([(n, manifest_path(here.results, p)) for n, p in entry.get("products", {}).items()],
                       configuration.plot_from)
        yoda = assembled(entry.get("name"), yodas, here.pages)
        texts = dict(entry.get("texts", {}))
        shards = []
        if unit is not None and entry.get("name") not in made:
            merged = True
            for shard in unit.shards:          # each complete by its own marker, its YODA under the point's shards/
                at = [here.products / shard.name / y.name for y in yodas]
                done = marker(shard.name)
                shards.append(Member(shard, {**static, **shard.choice}, here, assembled(shard.name, at, here.pages),
                                     texts, {}, done or "", done, yodas=at if len(at) > 1 else []))
        out.append(Member(point, {**static, **point.choice}, here, yoda, texts, {}, entry.get("identity", ""),
                          marker(point.name), shards, yodas=yodas if len(yodas) > 1 else []))
    if not configuration.combine or merged:
        return out
    combined = set(configuration.combine)                # post.plan_combined's groups, named as it names them
    kept = [n for entry in configuration.vary for n in (entry if isinstance(entry, list) else [entry]) if n not in combined]
    groups: dict[tuple, list] = {}
    for m in out:
        groups.setdefault(tuple(m.point.choice.get(n, -1) for n in kept), []).append(m)
    merged = []
    for number, (key, members) in enumerate(groups.items(), start=1):
        choice = {q: i for q, i in zip(kept, key) if i != -1}
        name = "_".join(tag_of(errand.quantities[q], choice[q]) for q in kept if q in choice and not errand.quantities[q].silent) or "combined"
        first = members[0]
        point = replace(first.point, index=number, name=name, choice=choice, stage="combined")
        group = here.products / name / first.yoda.name if first.yoda else None
        state = marker(name)
        merged.append(Member(point, {**static, **choice}, here, group, first.texts, {}, state or "", state))
    return merged


def say_left(errand, say) -> None:
    """The members a plot document leaves out of the drawing (plotdoc.load: a value its [quantities] no longer lists)."""
    left = getattr(errand, "left", None) or {}
    if left:
        names = sorted(left)
        say(f"plot: {len(names)} member(s) left out, a value not in the document's [quantities]: "
            + ", ".join(names[:6]) + (f", … ({len(names) - 6} more)" if len(names) > 6 else "")
            + f" ({left[names[0]]})")


def drawable(members: list) -> tuple[list, list]:
    """The members a page draws, and those of them that ran with other inputs than their plan has now (V158):
    a member is drawn when its record is complete (a .complete there) and its YODA is on disk, whatever the
    config says today (a changed card, a rebuilt stack, a value left out). A record's member is drawn when
    its .complete holds the identity its points.json names."""
    drawn, other = [], []
    for m in members:
        if isinstance(m, Member):
            if m.recorded is not None and m.recorded == m.identity and m.yoda is not None and m.yoda.is_file():
                drawn.append(m)
                if m.context.get("planned") not in (None, m.identity):    # a document's: its plan now differs (V165)
                    other.append(m)
            continue
        made, yoda = recorded_identity(m), yoda_of(m)
        if made is not None and yoda is not None and yoda.is_file():
            drawn.append(m)
            if made != m.identity:
                other.append(m)
    return drawn, other


#: What a point's pages read (round 49): the files YODA reads as they are (doc:live-formats).
YODA_SUFFIXES = formats.YODA_ENDINGS
_BLOCK = re.compile(r"^BEGIN (YODA_\w+) (\S+)\n.*?^END \1[^\n]*(?:\n|\Z)", re.M | re.S)


def is_yoda(path) -> bool:
    return formats.is_yoda(path)


def chosen(named: list[tuple[str, Path]], plot_from) -> list[Path]:
    """The YODA products of `named` ((output name, path), in the chain's order) a point's pages read: every one, or with
    `plot_from` those it names, in its order (a name a point does not write is left out: the plan refused a name no
    point writes, session_plan.check_plot_from)."""
    yodas = [(n, p) for n, p in named if is_yoda(p)]
    if not plot_from:
        return [p for _, p in yodas]
    by_name = dict(yodas)
    return [by_name[n] for n in plot_from if n in by_name]


def sources_of(plan) -> list[Path]:
    """A point's YODA products, the files its pages read (round 49): a Member's `yodas` (or its one `yoda`); a plan's
    products that are not copies, in its interfaces' order, narrowed by its `plot_from`."""
    if isinstance(plan, Member):
        return list(plan.yodas) or ([plan.yoda] if plan.yoda is not None else [])
    return chosen([(i.name, i.path) for i in plan.interfaces.values() if i.kind == "product" and not i.copy],
                  getattr(plan, "plot_from", None))


def _counter(path: str) -> bool:
    """Rivet's run counters, which every Rivet of a point writes alike: /_XSEC, /_EVTCOUNT, their /RAW twins and
    weight variations."""
    return path.removeprefix("/RAW").split("[")[0].startswith("/_")


def assembled(name: str, sources: list[Path], where: Path | None) -> Path | None:
    """The one file a point's pages read (round 49): its one source as it is; several, `where`/inputs/<name>.yoda,
    every source's objects in order (the counters from the first alone), built once its sources are all on disk and
    again when one changes (a stamp of their sizes and times); a foreign file (a document's member: a ROOT file, a
    table) is converted, alone too (formats.foreign_text). An object in two sources is refused, naming both."""
    if not sources:
        return None
    foreign = any(formats.kind(s) == "foreign" for s in sources)   # a document's ROOT or table member: converted
    if (len(sources) == 1 and not foreign) or where is None:
        return sources[0]
    target, stamp = where / "inputs" / f"{name}.yoda", where / "inputs" / f"{name}.stamp"
    if not all(s.is_file() for s in sources):
        return target
    digest = json.dumps([[str(s), s.stat().st_size, s.stat().st_mtime_ns] for s in sources])

    def build():
        seen: dict[str, Path] = {}
        out = []
        for source in sources:
            text = hepfiles.yoda_text(source) if formats.is_yoda(source) else formats.foreign_text(source)
            for block in _BLOCK.finditer(text):
                path = block.group(2)
                if path in seen:
                    if _counter(path):
                        continue
                    raise HeimdallError(f"point '{name}': '{path}' is in both {seen[path].name} and {source.name}",
                                        where=str(source), hint="name the one to draw in plot_from (doc:plots)")
                seen[path] = source
                out.append(block.group(0).rstrip("\n") + "\n\n")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(out), encoding="utf-8")
    _cached(target, stamp, digest, build)
    return target


def yoda_of(plan) -> Path | None:
    """The file a point's pages read: a Member's `yoda` (its sources' assembly, made on load); a plan's sources
    assembled under its pages' folder (round 49)."""
    if isinstance(plan, Member):
        return plan.yoda
    folders = getattr(plan, "folders", None)
    return assembled(plan.point.name, sources_of(plan), folders.pages if folders is not None else None)


def shard_said(errand, plan) -> str:
    """A shard's curve (design 22 P5) labelled as its point's and then its own: the combined values its tag names."""
    point, _, tag = plan.point.name.rpartition(f"/{SHARDS}/")
    if not point:
        return ""
    parts = tag.split("_")
    said = [value_label(errand.quantities[q], i) for q, i in plan.point.choice.items()
            if q in errand.quantities and value_tag(errand.quantities[q], i) in parts]
    return f" ({', '.join(said) or tag})"


def point_yodas(errand, complete: list) -> dict[str, Path]:
    """Each complete point's YODA, as the pages read it: its product, or with a derived figure (V84) a
    copy with the derived objects after its own (records/…/plots/derived/<point>.yoda), made by
    framework/plot/figures/derive.py and remade only when the product or the figures changed."""
    plain = {p.point.name: yoda_of(p) for p in complete}
    derived = by_class(errand)["derived"]
    if not derived:
        return plain
    module = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "derive.py", "derive")
    where = complete[0].folders.pages / "derived"
    where.mkdir(parents=True, exist_ok=True)
    specs = [(f.name, f.op, list(f.objects)) for f in derived]
    out = {}
    for name, source in plain.items():
        target, stamp = where / f"{name}.yoda", where / f"{name}.sha256"
        digest = f"{_sha(source)} {json.dumps(specs)}"
        def build(source=source, target=target, name=name):
            target.parent.mkdir(parents=True, exist_ok=True)            # a shard's: <point>/shards/<tag>.yoda
            text = [hepfiles.yoda_text(source).rstrip("\n") + "\n\n"]
            for figure, spec in zip(derived, specs):
                try:
                    text.append(module.derive(str(source), [spec]))
                except ValueError as error:
                    raise HeimdallError(f"figure '{figure.key}' at {name}: {error}", where=figure.where) from None
            target.write_text("".join(text), encoding="utf-8")
        _cached(target, stamp, digest, build)
        out[name] = target
    return out
