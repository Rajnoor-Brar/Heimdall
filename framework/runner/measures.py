"""The measurement store (round 42 S-4, S-5; V548, doc:live-stats-sets): every (point, observable, lens) measured once,
content-addressed, as one pool job a point.

`listed(run, lenses, observables)` gives a `draw.graph.Pass` of one `py` job a point (group `measure`): the job reads
the point's YODA once and measures every observable under every lens (`plot.engine.measure`), into
`.cache/<A>/plots/<E>/<R>/measures/<lens key>/<point>.json`, one file a lens, each observable's entry keyed by
sha256(the object's bins, the reference's identity and bins, the lens's key, the measure code). The pass's stamps
(`measures/stamps.json`) keep a point whose YODA, references, lenses, observables and code are unchanged: a rerun
measures nothing, a new point only itself, a changed measure code every point. A YODA's sha256 is cached by (path,
size, mtime) in `measures/yoda.json`.

An observable is an object of the Run (`photo_eic/d01-x01-y01`, its YODA path without the leading /), or a region,
`[stats.observables]`'s `"<name>@<region>" = { object = "<object>", window = [lo, hi] }`: an object cut to a window,
measured as an observable of its own, its window over the lens's. The references are resolved here, before any job
(stats.reference): a selector that matches no point or several is refused as the stage is listed.

Rank 4. numpy and the engine are imported inside functions: the runner core stays the standard library's.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

from .errors import HeimdallError, did_you_mean
from .paths import heimdall_root

FORMAT = 1
GROUP = "measure"
FOLDER = "measures"
#: What a measurement is made by: its hash is in every key.
CODE = ("plot/engine/measure.py", "plot/engine/stats.py", "plot/engine/load.py", "plot/engine/transform.py",
        "plot/engine/ratio.py", "plot/engine/ranges.py", "plot/engine/series.py", "plot/engine/cmath.py",
        "stats/lens.py", "stats/reference.py")
#: A measurement's numbers, in the order its entry holds them.
TOTALS = ("bins", "area", "area_err", "ref_area", "cmp_area", "abs_area", "chi2", "ratio_area", "ratio_sum",
          "ratio_width", "ndf", "compared", "left_out")


@dataclass(frozen=True)
class Observable:
    """An object of the Run, or a region of one: its name, its YODA path, a region's window."""
    name: str
    object: str
    window: tuple | None = None

    @property
    def short(self) -> str:
        """The object's own name (`d01-x01-y01`), as the data map keys it."""
        return self.object.rsplit("/", 1)[-1]


@dataclass
class Run:
    """What the store measures: each point's YODA (name → path), the Run's cache folder (.cache/<A>/plots/<E>/<R>),
    each point's tags ({quantity: tag}), `data(observable)` the data's (file, path) or None, and the set the ensemble
    is named by."""
    points: dict
    cache: Path
    tags: dict = field(default_factory=dict)
    data: Callable = lambda observable: None
    set_name: str = "all"


def code_hash() -> str:
    digest = hashlib.sha256()
    framework = heimdall_root() / "framework"
    for rel in CODE:
        digest.update(rel.encode())
        digest.update((framework / rel).read_bytes())
    return digest.hexdigest()


# ── observables ─────────────────────────────────────────────────────────────────────────────────

def observables(run: Run, stats: dict | None) -> list[Observable]:
    """The Run's observables: every 1D object of its points' YODAs (hepfiles.objects), `[stats] objects`' globs
    (a short name, `d01-*`, or a path) choosing among them, then `[stats.observables]`' regions. A region naming no
    object, or several, is refused."""
    from . import hepfiles
    stats = stats or {}
    found: dict[str, None] = {}
    for yoda in run.points.values():
        for full in hepfiles.objects(Path(yoda)):
            found[full] = None
    globs = [g if "/" in g else f"*/{g}" for g in stats.get("objects") or []]
    chosen = [o for o in sorted(found) if not globs or any(fnmatch.fnmatchcase(o, "/" + g.lstrip("/")) for g in globs)]
    out = [Observable(o.lstrip("/"), o) for o in chosen]
    for name, table in (stats.get("observables") or {}).items():
        where = f"[stats.observables] {name!r}"
        if "@" not in name:
            raise HeimdallError(f"{where}: a region's name holds an @, `<object>@<region>`", where=where)
        if not isinstance(table, dict) or set(table) - {"object", "window"} or "object" not in table:
            raise HeimdallError(f"{where} is {{ object = \"<object>\", window = [lo, hi] }}", where=where)
        window = table.get("window")
        if not (isinstance(window, list) and len(window) == 2 and all(isinstance(v, (int, float)) for v in window)
                and window[0] < window[1]):
            raise HeimdallError(f"{where}: its window is [lo, hi] with lo < hi", where=where)
        glob = table["object"] if "/" in table["object"] else f"*/{table['object']}"
        matched = [o for o in sorted(found) if fnmatch.fnmatchcase(o, "/" + glob.lstrip("/"))]
        if len(matched) != 1:
            raise HeimdallError(f"{where}: object {table['object']!r} names {len(matched)} object(s) of the Run"
                                + (f": {', '.join(matched[:4])}" if matched else ""), where=where,
                                hint="name it by its path, <analysis>/<object>" if matched else
                                did_you_mean(table["object"], [o.rsplit('/', 1)[-1] for o in found]))
        out.append(Observable(name, matched[0], (float(window[0]), float(window[1]))))
    return out


# ── references ──────────────────────────────────────────────────────────────────────────────────

def references(run: Run, lens, chosen: list[Observable]) -> dict:
    """Each observable's reference under `lens` (stats.reference.resolve), its series read here, once."""
    from plot.engine import load
    from stats import reference
    reader = load.Reader()
    point_series = lambda point, o: load.series(reader, run.points[point], o.object)
    out = {}
    for o in chosen:
        out[o.name] = reference.resolve(
            lens, o.short, data=lambda short: run.data(short), points=run.tags or dict.fromkeys(run.points, {}),
            read=lambda file, path: load.series(reader, file, path, data=True),
            curve=lambda point, short, o=o: point_series(point, o), set_name=run.set_name)
    return out


# ── the pass ────────────────────────────────────────────────────────────────────────────────────

def folder_of(run: Run) -> Path:
    return Path(run.cache) / FOLDER


def path_of(run: Run, lens, point: str) -> Path:
    return folder_of(run) / lens.key[:16] / f"{point}.json"


def listed(run: Run, lenses: list, chosen: list[Observable], redo: bool = False):
    """The store's pass: a job a point, kept when its stamp is stored and its files are there (`redo`: none kept)."""
    from draw.graph import Call, Job, Pass
    from draw.stamps import Stamps, stamp_of
    code = code_hash()
    refs = {lens.key: references(run, lens, chosen) for lens in lenses}
    shown = {key: {name: (r.kind, r.identity, r.sha256) for name, r in by.items()} for key, by in refs.items()}
    shas = yoda_shas(run)
    book = Stamps(folder_of(run), redraw=redo)
    jobs = []
    for point, yoda in run.points.items():
        writes = tuple(path_of(run, lens, point) for lens in lenses)
        args = (str(yoda), point, [(o.name, o.object, o.window) for o in chosen], list(lenses),
                {key: {name: r for name, r in by.items()} for key, by in refs.items()}, code)
        stamp = stamp_of(yoda=shas[point], code=code, lenses=[lens.key for lens in lenses], references=shown,
                         observables=[(o.name, o.object, o.window) for o in chosen], format=FORMAT)
        jobs.append(Job(f"{GROUP}:{point}", "py", Call("runner.measures", "measure_point", args), writes=writes,
                        group=GROUP, label="measure", cost=float(len(chosen) * len(lenses) or 1), stamp=stamp))

    def finish(outcome) -> int:
        if GROUP not in outcome.incomplete:                     # a point no longer in the Run: its files gone
            book.prune({job.id for job in jobs})
        return len([job for job in jobs if job.id in outcome.failed])
    return Pass(jobs, finish, {GROUP: book})


def yoda_shas(run: Run) -> dict:
    """Each point's YODA sha256, read again only when its size or mtime moved (`measures/yoda.json`)."""
    from . import fileio
    cache = folder_of(run) / "yoda.json"
    try:
        known = json.loads(cache.read_text(encoding="utf-8")) if cache.is_file() else {}
    except (OSError, ValueError):
        known = {}
    out, fresh = {}, {}
    for point, yoda in run.points.items():
        stat = Path(yoda).stat()
        seen = known.get(str(yoda))
        if seen and seen[0] == stat.st_size and seen[1] == stat.st_mtime_ns:
            sha = seen[2]
        else:
            sha = hashlib.sha256(Path(yoda).read_bytes()).hexdigest()
        out[point], fresh[str(yoda)] = sha, [stat.st_size, stat.st_mtime_ns, sha]
    if fresh != known:
        cache.parent.mkdir(parents=True, exist_ok=True)
        fileio.write_atomic(cache, json.dumps(fresh, sort_keys=True, indent=1) + "\n")
    return out


# ── the job ─────────────────────────────────────────────────────────────────────────────────────

def measure_point(yoda: str, point: str, chosen: list, lenses: list, refs: dict, code: str, *, writes) -> int:
    """A point's job: its YODA read once, every observable measured under every lens, a file a lens (`writes`, in
    the order of `lenses`). An object the point lacks is an entry `missing`, one the engine refuses `refused: <why>`.
    The observables measured."""
    from plot.engine import load
    from plot.engine.measure import measure
    from stats.reference import bins_sha
    from . import hepfiles
    reader = load.Reader()
    have = set(hepfiles.objects(Path(yoda)))
    raws = hepfiles.raw_twins(Path(yoda))
    series = {}
    for name, obj, _ in chosen:
        if obj in have and obj not in series:
            series[obj] = load.series(reader, yoda, obj, raw=("/RAW" + obj) if "/RAW" + obj in raws else None)
    for lens, target in zip(lenses, writes):
        entries = {}
        for name, obj, window in chosen:
            ref = refs[lens.key][name]
            if obj not in series:
                entries[name] = {"missing": True}
                continue
            curve = series[obj]
            own = replace(lens, window=window) if window else lens
            key = _key(bins_sha(curve) + _raw_sha(curve), ref.identity, ref.sha256, own.key, code)
            if ref.set_level:                               # the set's ensemble is its reference (P3.2): its bins
                try:
                    own_bins = measure(curve, curve, own)       # the curve as the lens shapes it: its own reference
                except HeimdallError as error:
                    entries[name] = {"key": key, "reference": ref.identity, "set_level": True, "refused": error.message}
                    continue
                entries[name] = {"key": key, "reference": ref.identity, "set_level": True,
                                 **{k: v for k, v in _numbers(measure(curve, None, own)).items() if k != "measured"},
                                 "curve": [list(row[:4]) for row in own_bins.measured]}
                continue
            try:
                numbers = measure(curve, ref.series, own)
            except HeimdallError as error:
                entries[name] = {"key": key, "reference": ref.identity, "refused": error.message}
                continue
            entries[name] = {"key": key, "reference": ref.identity, "reference_sha": ref.sha256, **_numbers(numbers)}
        _write(Path(target), {"format": FORMAT, "point": point, "lens": lens.described(), "lens_key": lens.key,
                              "code": code, "observables": entries})
    return len(chosen)


def _key(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def _raw_sha(curve) -> str:
    return hashlib.sha256(curve.raw.tobytes()).hexdigest() if len(curve.raw) else ""


def _numbers(s) -> dict:
    """A Statistics as an entry holds it: each total, and the compared bins (lo, hi, y, err, ref y, ref err)."""
    out = {name: getattr(s, name) for name in TOTALS}
    if not out["left_out"]:
        del out["left_out"]
    out["measured"] = [list(row) for row in s.measured]
    return out


def _exact(value) -> str:
    """A number as an entry holds it: 17 significant digits (V255), null for NaN."""
    if isinstance(value, bool) or isinstance(value, int):
        return json.dumps(value)
    if isinstance(value, float):
        return "%.17g" % value if math.isfinite(value) else "null"
    if isinstance(value, list):
        return "[" + ", ".join(_exact(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)}: {_exact(v)}" for k, v in value.items()) + "}"
    return json.dumps(value)


def _write(path: Path, body: dict) -> None:
    from stats.table import _whole
    path.parent.mkdir(parents=True, exist_ok=True)
    _whole(path, _exact(body) + "\n")


# ── reading back ────────────────────────────────────────────────────────────────────────────────

def read(run: Run, lens, point: str) -> dict:
    """A point's measurements under `lens`, by observable ({} when it has none)."""
    path = path_of(run, lens, point)
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("observables", {})


def entries(run: Run, lens) -> list[tuple[str, str, dict]]:
    """Every (point, observable, entry) the store holds under `lens`, the points in the Run's order."""
    return [(point, name, entry) for point in run.points for name, entry in read(run, lens, point).items()]


def table(run: Run, lens, names, target: Path) -> bool:
    """The Run table of `lens` (stats.table.write_run): statistics/table/<lens>.csv, rewritten only when a row's
    measurement or the metric list moved. Whether it was written."""
    from stats.table import write_run
    return write_run(entries(run, lens), Path(target), names, lens=lens.described(), logx=bool(lens.logx),
                     normalised=bool(lens.normalise), centres=lens.centres)


# ── stat sets (P3.1, V549): their points, their lens, checked as the stage is listed ────────────────────────────

def plot_sets(errand) -> dict:
    """[plot].sets by name ({} with none)."""
    from .sweep_sets import named_sets
    return named_sets((errand.plot or {}).get("sets"))


def stat_sets(errand, members: list, chosen: list[Observable]) -> tuple[dict, list[str]]:
    """The stat sets computed (stats.spec.sets_of), each checked against the Run (stats.spec.check: its quantities,
    tags, groups, lens, `within` and `like`), and the lines to say. `members`: the Run's points as plans or recorded
    members."""
    from stats import spec
    from .sweep_sets import resolve, values_of
    stats = dict(getattr(errand, "stats", None) or {})
    plots = plot_sets(errand)
    sets, lines = spec.sets_of(stats, list(plots))
    lines += ranking_bridges(errand, list(plots), [o.name for o in chosen])
    present: dict = {}
    for m in members:
        for q, i in values_of(m).items():
            present.setdefault(q, set()).add(i)
    lenses = ["drawn", *(stats.get("lenses") or {})]
    for one in sets.values():
        spec.check(one, resolve=lambda q, what, where: resolve(errand, q, what, where), present=present,
                   observables=[o.name for o in chosen], lenses=lenses, plot_sets=list(plots))
    return sets, lines


def ranking_bridges(errand, plot_sets: list, observables=()) -> list[str]:
    """X6's lines, each once for the errand's [ranking] and once a plot set's own: `over_pages` read as `over_objects`;
    a `weights` glob keyed by a plot set's page (`<cell>/d01*`) that matches no observable, read as keyed by its last
    part (stats.chain.bridged), where that matches one of `observables`."""
    import fnmatch
    from stats.chain import bridged
    from .statstable import own_ranking
    tables = [("[ranking]", dict(getattr(errand, "ranking", None) or {})),
              *((f"[plot.sets.{name}].ranking", own_ranking(errand, name)) for name in plot_sets)]
    out = [f"stats: {where} over_pages: read as over_objects, the chain's last step (round 44 refuses it; its script "
           f"rewrites it)" for where, table in tables if "over_pages" in table and "over_objects" not in table]
    for where, table in tables:
        for glob in table.get("weights") or {}:
            names = [(o, o.rsplit("/", 1)[-1]) for o in observables]
            if (tail := bridged(glob)) and not any(fnmatch.fnmatch(o, glob) or fnmatch.fnmatch(s, glob) for o, s in names) \
                    and any(fnmatch.fnmatch(s, tail) for _, s in names):
                out.append(f"stats: {where} weights '{glob}' is keyed by a page: read as keyed by observable '{tail}' "
                           f"(round 44 refuses it; its script rewrites it)")
    return out


def set_members(errand, one, members: list) -> list:
    """A stat set's points, in the Run's order: those its `where` keeps; with `like`, the plot set's own (its cells'
    members, read by sweep_sets' resolver, never copied: F8)."""
    from .sweep_sets import resolve, set_cells, set_entries, values_of
    picked = list(members)
    if one.plot_set:
        table = plot_sets(errand)[one.plot_set]
        entry = set_entries({one.plot_set: table}, "[plot].sets")[0]
        cells, _ = set_cells(errand, members, entry)
        held = {id(m) for cell in cells for m in cell.members}
        picked = [m for m in picked if id(m) in held]
    for q, what in one.where.items():
        wanted = set(resolve(errand, q, what, f"[stats.sets.{one.name}].where.{q}"))
        picked = [m for m in picked if values_of(m).get(q) in wanted]
    return picked


def set_lens(errand, one, first: dict | None = None):
    """A stat set's lens: its own name's, else [stats] lens; with `like`, where the plot set names a reference
    curve (`reference = { … }`), that filter is the lens's fallback where an observable has no data, as its page
    moves that curve first; `[stats] reference = { … }` too; `[stats] reference = "curves"`, a page's first curve
    before (V168), the set's first point (`first`, its tags)."""
    from dataclasses import replace as replaced
    from stats.lens import Lens
    lens = Lens.of(getattr(errand, "stats", None), errand.plot, name=one.lens or None)
    reference = plot_sets(errand).get(one.plot_set, {}).get("reference") if one.plot_set else None
    if reference is None:                                       # [stats] reference = { … }: that curve, where no data
        reference = (getattr(errand, "stats", None) or {}).get("reference")
    if reference == "curves" and first:                         # the set's first point, as a page's first curve was
        reference = dict(first)
    if isinstance(reference, dict) and lens.fallback is None:
        lens = replaced(lens, fallback=tuple(sorted(reference.items())))
    return lens


def run_of(errand, complete: list, yodas: dict) -> Run:
    """The Run the stats stage measures: each complete point's YODA (`yodas`, plot_pages.point_yodas: a derived
    figure's objects too), its tags, its cache folder, and the data map ([plot.data].map, its file found once; a
    `rivet:<Analysis>` value that analysis's /REF/<Analysis>/<object>). `[stats] reference` other than "data" turns
    the data off: the set's lens's fallback, else its ensemble, is then the reference."""
    from .plot_data import data_source, rivet_analysis, rivet_reference
    from .sweep_sets import values_of
    from .values import tag_of
    table = (errand.plot or {}).get("data") or {}
    reference = (getattr(errand, "stats", None) or {}).get("reference", "data")
    mapped = (table.get("map") or {}) if reference == "data" and table.get("use", True) is not False else {}
    found: dict = {}

    def data(short: str):
        value = mapped.get(short)
        if not value:
            return None
        if analysis := rivet_analysis(value):
            if analysis not in found:
                found[analysis] = rivet_reference(analysis, f"[plot.data].map.{short}")
            return str(found[analysis]), f"/REF/{analysis}/{short}"
        if "" not in found:
            found[""] = data_source(table["file"], errand)
        return str(found[""]), value

    tags = {m.point.name: {q: tag_of(errand.quantities[q], i) for q, i in values_of(m).items() if q in errand.quantities}
            for m in complete}
    return Run({m.point.name: Path(yodas[m.point.name]) for m in complete if yodas.get(m.point.name)},
               complete[0].folders.cache, tags, data)
