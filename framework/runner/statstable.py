"""The statistics table (V160, V164): the rows and the csv are stats/table.py's (re-exported here); this module
keeps what needs the runner: the views and the summary (rank 4).

plot.py measures (the engine writes each page's <page>.toml.stats.json) and calls these; the report reads a source's
statistics.csv with `read` and lays out its summary's sections itself. A page is plot's `Page`: its config,
document, curves' plain labels, name, batch, object and set.
"""

from __future__ import annotations

import csv
import functools
import glob
import hashlib
import json
import math
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from stats.table import (COUNTS, FORMAT, REGISTRY_COLUMNS, SIDECAR, STATISTIC_COLUMNS, TEXT, columns_for, default_metrics, format_of,  # noqa: F401 (re-exported)
                         read, sidecar, statistics_of, write_statistics)

from . import plugins
from .errors import HeimdallError, did_you_mean
from .paths import heimdall_root, results_root


#: The code a set's numbers are made by (doc:plot-stage): a file that computes what goes into a table under
#: statistics/<set>/ (csv, json); a change to any of these measures every set again. Patterns under the checkout; each
#: names at least one file (a test holds it), so deleting one changes this. `**` reaches stats/analyses/ (round 44
#: P0.1); measure.py and measures.py choose a set's rows and weights; views.toml which views its record names (round 44
#: P5.1).
NUMBERS_CODE = ("framework/stats/**/*.py", "framework/plot/engine/*.py", "framework/runner/statstable.py",
                "framework/runner/measure.py", "framework/runner/measures.py", "framework/schema/views.toml")
#: The code a set's drawings are made by (round 41 P5.1): a file that only draws (the summary, its web page,
#: the views and their forms: round 44 P5.1); a change to it draws again and measures nothing (a drawing's stamp, P5.2).
DRAWING_CODE = ("framework/plot/figures/summary*.py",
                "framework/plot/figures/views.py", "framework/plot/figures/forms/*.py",
                "framework/plot/figures/scale.py", "framework/plot/figures/layout.py")
#: The documents engine's code (round 43 P5.3): its modules, presets, sections, templates, terms, web and TeX files, and
#: its schema; a change to it typesets a summary again and draws and measures nothing.
DOCUMENT_CODE = ("framework/documents/**/*.py", "framework/documents/**/*.toml", "framework/documents/**/*.j2",
                 "framework/documents/web/*.js", "framework/schema/documents.toml")
#: Every file of the three: each in exactly one (a test holds it).
CODE_FILES = NUMBERS_CODE + DRAWING_CODE + DOCUMENT_CODE
#: A measured set's stamp, statistics/<set>/inputs.sha256: what its numbers were made from, written last.
STAMP = "inputs.sha256"
#: The stamp's form, its first part (`<form>:<sha256>`): a stored stamp of another form (round 40's, a bare sha256, which
#: held the looks) is measured again once, and says so (W6).
FORM = 4
#: Why the form last moved, said once a set as it is measured again.
FORM_WHY = "round 57: the explorer's costs.csv and explorer.json"
#: [stats]'s keys that choose how a set is drawn, not what its numbers are: in no numbers' stamp.
DRAWING_KEYS = ("summary", "landscape_map", "landscape", "formats")


def code_files(patterns: tuple[str, ...] | None = None) -> list[Path]:
    """The files `patterns` name (the numbers' code, NUMBERS_CODE, by default), in path order."""
    root = heimdall_root()
    return sorted({Path(found) for pattern in patterns or NUMBERS_CODE
                   for found in glob.glob(str(root / pattern), recursive=True)})


@functools.cache
def code_hash(patterns: tuple[str, ...] | None = None) -> str:
    """One sha256 over the bytes of code_files(patterns), in path order: once a process."""
    digest = hashlib.sha256()
    for path in code_files(patterns):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def stamp_form(stored: str) -> bool:
    """Whether a stored stamp is of this round's form (FORM)."""
    return stored.partition(":")[0] == str(FORM) and ":" in stored


def stamp_of(pages: list, errand, set_: str, measured=None) -> str:
    """A set's numbers' stamp (round 41 P5.1, V545): `<FORM>:` and the sha256 of a canonical JSON of what its numbers
    are made from: each page's name and the sha256 of the `stats.json` the engine wrote for it (None when it wrote none,
    or `measured(page)` is false: a page the engine refused this time), in name order; the errand's [stats] without the
    keys that choose a drawing (DRAWING_KEYS), and its best_n (W6: it moves best_by_value.csv); [ranking]; the set's own
    ranking; the numbers' code (code_hash); each page's [[plot.fits]], where any page has them (fits.csv's). No look,
    format or drawing choice: those are a drawing's stamp's."""
    listed = []
    for page in sorted(pages, key=lambda p: p.name):
        path = page.config.with_name(page.config.name + ".stats.json")
        ok = path.is_file() and (measured is None or measured(page))
        listed.append([page.name, hashlib.sha256(path.read_bytes()).hexdigest() if ok else None])
    stats = dict(getattr(errand, "stats", None) or {})
    body = {"form": FORM, "pages": listed, "stats": {k: v for k, v in stats.items() if k not in (*DRAWING_KEYS, "best_n")},
            "best_n": int(stats.get("best_n", 5)), "ranking": dict(getattr(errand, "ranking", None) or {}),
            "own": own_ranking(errand, set_), "code": code_hash()}
    fits = [[p.name, p.document["page"].get("fits")] for p in sorted(pages, key=lambda p: p.name)
            if p.document.get("page", {}).get("fits")]
    if fits:                                       # round 31: fits.csv's inputs; a set without fits keeps its stamp
        body["fits"] = fits
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8"))
    return f"{FORM}:{digest.hexdigest()}"


def summary():
    """framework/plot/figures/summary.py, loaded (V174): the summary (its siblings summary_tables.py, summary_model.py,
    summary_engine.py and scale.py loaded by it)."""
    return plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "summary.py", "summary")


#: A set's landscapes before round 44, statistics/<set>/landscape/: removed, said; the duet view draws them.
LANDSCAPE = "landscape"
#: A set's per-page bar graphs before round 50, statistics/<set>/bars/: removed, said; the strata view draws a set's
#: spread over its strata (V593).
BARS = "bars"


def run_folder(numbers: Path) -> Path:
    """The Run a set's numbers folder is of (stats.folders, round 53)."""
    from stats import folders
    return folders.run_of(numbers)


def summary_folder(numbers: Path) -> Path:
    from stats import folders
    return folders.summary_of(numbers)


def set_named(numbers: Path) -> str:
    from stats import folders
    return folders.set_name(numbers)


def heading_of(numbers: Path) -> str:
    """A set's statistics' heading (V196): its run folder under results/ (else that folder's last two parts) and
    the set, "eic/zeus_validation/01_pythia_qed_lepton · qed_lepton_by_pdf"."""
    run = run_folder(numbers)
    try:
        where = run.resolve().relative_to(results_root().resolve()).as_posix()
    except ValueError:
        where = "/".join(run.parts[-2:])
    return f"{where} · {set_named(numbers)}"


def own_ranking(errand, set_: str) -> dict:
    """A set's own `ranking = {…}`, {} for a set without one (and for totality)."""
    from .sweep_sets import set_entries
    sets = (errand.plot or {}).get("sets")
    return next((s.ranking for s in set_entries(sets, "[plot].sets") if s.name == set_), {}) if sets else {}


def ranking_of(errand, set_: str) -> dict:
    """The [ranking] a set is ranked with: the errand's, a set's own `ranking` laid over it (a plain dict)."""
    from stats import ranking
    from .derived import refuse_in_by
    table = ranking.overlaid(errand.ranking, own_ranking(errand, set_))
    refuse_in_by(table.get("by"), getattr(errand, "plot", None), f"{getattr(errand, 'path', '')}: [ranking].by")
    return table


#: A command's flags over every ranking it writes or reads (`heimdall plot` and `heimdall u-res report`'s `--head-to-head`), each
#: the source "--<flag>" in the record.
FLAGS: ContextVar = ContextVar("ranking_flags", default={})


@contextmanager
def flagged(flags: dict):
    token = FLAGS.set(dict(flags))
    try:
        yield
    finally:
        FLAGS.reset(token)


def duet_wanted(errand) -> bool:
    """Whether a set's `duet` view is drawn (round 44 P5.2, the landscape retired into it): `[stats] landscape`,
    default true."""
    return bool((getattr(errand, "stats", None) or {}).get("landscape", True))


def views_given(errand, views):
    """A set's `views` with `[stats] landscape` false read as "-duet" (duet_wanted): a plain list without it, an edit
    list with it taken, the defaults edited; unchanged when the duet is wanted, or named in a plain list."""
    if duet_wanted(errand):
        return views
    if views is None:
        return ("-duet",)
    if any(v[:1] in "+-" for v in views):
        return tuple(v for v in views if v.lstrip("+-") != "duet") + ("-duet",)
    return views


def sources_of(table: dict | None, over: dict | None, set_name: str, preset=()) -> dict:
    """Where each key of a set's ranking came from: "set <name>" for its own `ranking = {…}`, "[ranking]" for the errand's,
    "default" for one a preset gave it (`preset`: those keys)."""
    return {**{k: "default" if k in preset else "[ranking]" for k in (table or {})}, **{k: f"set {set_name}" for k in (over or {})}}


def metric_names(errand_stats: dict | None, ranking_table: dict | None) -> list[str]:
    """The metric columns a table carries: `[stats].metrics` (the defaults when it names none), every metric `[ranking]`
    has on and every gate metric in use, so that whatever is ranked by is there to read."""
    from stats import ranking
    names = list((errand_stats or {}).get("metrics") or default_metrics())
    st = ranking.settings_of(ranking_table)
    return names + [n for n in dict.fromkeys([*st.metrics, *st.gate_ids()]) if n not in names]


def point_values(numbers: Path) -> dict:
    """What each point's sweep chose, {point: {quantity: tag}}, from the run's plot document (statistics/<set> is beside it);
    {} when it has none to read."""
    import tomllib
    path = run_folder(numbers) / "plot.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    quantities = data.get("quantities", {})
    out = {}
    for name, member in (data.get("members") or {}).items():
        chosen = {}
        for quantity, index in (member.get("choice") or {}).items():
            points = (quantities.get(quantity) or {}).get("points") or []
            if isinstance(index, str):                         # by tag (plotdoc.by_tag)
                chosen[quantity] = index
            elif isinstance(index, int) and 0 <= index < len(points) and "tag" in points[index]:
                chosen[quantity] = str(points[index]["tag"])
        if chosen:
            out[name] = chosen
    return out


def point_labels(errand, tags: dict) -> dict:
    """Each point's label (round 50 P1.4), as a legend names a curve: the labels of the quantities that vary
    over `tags` ({point: {quantity: tag}}), in the errand's quantity order, joined ", ", a compound quantity's later
    fields left out (silent: its first names it); a point none varies over by its name."""
    from .values import label_of, tags as tags_of
    quantities = getattr(errand, "quantities", None) or {}
    varied = [q for q in quantities if not quantities[q].silent and len({chosen.get(q) for chosen in tags.values()}) > 1]
    out = {}
    for point, chosen in tags.items():
        parts = []
        for q in varied:
            if q in chosen:
                named = tags_of(quantities[q])
                parts.append(label_of(quantities[q], named.index(chosen[q])) if chosen[q] in named else str(chosen[q]))
        out[point] = ", ".join(parts) or point
    return out


def quantity_numbers(numbers: Path) -> dict:
    """Each quantity's values as numbers where the run's plot document gives them, {quantity: {tag: value}} (round 34:
    a landscape's axes); a value that is not a number is left out. {} when there is no document to read."""
    import tomllib
    try:
        data = tomllib.loads((run_folder(numbers) / "plot.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    out: dict = {}
    for name, quantity in (data.get("quantities") or {}).items():
        for point in (quantity or {}).get("points") or []:
            value = point.get("value")
            if "tag" in point and isinstance(value, (int, float)) and not isinstance(value, bool):
                out.setdefault(name, {})[str(point["tag"])] = float(value)
    return out


def quantity_labels(numbers: Path, axis: bool = False) -> dict:
    """Each quantity's label as the run's plot document gives it (V539: its own, else the vocabulary's, else its name;
    `axis`: with the vocabulary's unit), {quantity: label}; {} when there is no document to read."""
    import tomllib
    from .config_model import Quantity
    from .quantities import quantity_label
    try:
        data = tomllib.loads((run_folder(numbers) / "plot.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    return {name: quantity_label(Quantity(name, [], label=str((table or {}).get("label", ""))), axis=axis)
            for name, table in (data.get("quantities") or {}).items()}


def value_labels(numbers: Path) -> dict:
    """Each quantity's values' labels as the run's plot document gives them, {quantity: {tag: label}}, a value with
    no label of its own by its tag; a compound quantity's later fields (silent) left out; {} when there is no
    document to read."""
    import tomllib
    try:
        data = tomllib.loads((run_folder(numbers) / "plot.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    return {name: {str(p.get("tag")): str(p.get("label") or p.get("tag")) for p in (table or {}).get("points") or ()}
            for name, table in (data.get("quantities") or {}).items() if not (table or {}).get("silent")}


#: A set's best points per quantity value (item 11), beside its statistics.csv.
BEST = "best_by_value.csv"


#: A set's leaderboard a page (item 12): statistics/<set>/pages/<page>.csv.
PAGES = "pages"


def _csv(path: Path, columns: tuple, rows: list[dict]) -> None:
    """`rows` as a csv of `columns` (a loss at 10 digits, an absent rank empty), written whole; no rows, no file."""
    import csv
    import io
    from . import fileio
    if not rows:
        Path(path).unlink(missing_ok=True)
        return
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    for r in rows:
        writer.writerow([("%.10g" % r[c]) if c == "loss" else "" if r[c] is None else r[c] for c in columns])
    fileio.write_atomic(path, out.getvalue())


#: A set's fits (round 31 P5e.2), beside its statistics.csv: one row a fitted parameter.
FITS = "fits.csv"
FIT_COLUMNS = ("page", "fit", "curve", "model", "lo", "hi", "chi2", "ndf", "valid", "parameter", "value", "error")


def fit_rows(pages: list) -> list[dict]:
    """Every fit of the set's pages (the engine's numbers, in this process), a row a parameter (FIT_COLUMNS): its page,
    label, curve, model and range, χ², ndf and validity, the parameter's value and error (empty where not finite)."""
    import math
    finite = lambda v: v if isinstance(v, float) and math.isfinite(v) else None
    rows = []
    for p in pages:
        computed = getattr(p, "computed", None)
        curves = p.document.get("curve", [])
        for one in getattr(computed, "fits", ()) or ():
            f = one.fit
            common = {"page": p.rel or p.name, "fit": one.label, "curve": curves[one.curve]["label"] if one.curve < len(curves) else "",
                      "model": f.model, "lo": f.range[0], "hi": f.range[1], "chi2": finite(f.chi2), "ndf": f.ndf, "valid": f.valid}
            rows += [{**common, "parameter": n, "value": finite(v), "error": finite(e)}
                     for n, v, e in zip(f.names, f.values, f.errors)]
    return rows


def write_fits(path: Path, pages: list) -> None:
    """A plot set's fits.csv (round 42 P3.3: fits are plot's, written as its pages are measured): fit_rows of `pages`;
    no fit, no file."""
    rows = fit_rows(pages)
    if rows:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    _csv(path, FIT_COLUMNS, rows)


def write_best(path: Path, rows: list[dict]) -> None:
    """best_by_value's rows as a csv (ranking.BEST_COLUMNS), written whole; no rows, no file."""
    from stats.ranking import BEST_COLUMNS
    _csv(path, BEST_COLUMNS, rows)


def write_pages(folder: Path, ranked) -> None:
    """Each page's leaderboard (stats.ranking.page_board) as folder/<page>.csv (ranking.PAGE_COLUMNS), the folder
    emptied first."""
    import shutil
    from stats.ranking import PAGE_COLUMNS, page_board, pages_of
    shutil.rmtree(folder, ignore_errors=True)
    for page in pages_of(ranked):
        _csv(folder / f"{page}.csv", PAGE_COLUMNS, page_board(ranked, page))


@dataclass
class Tables:
    """A set's numbers, written (round 41: compute, then draw): what its drawing is listed from. `drawn`: each page's
    name and rows; `count`: the rows written; `ranked`: the engine's ranking of them."""
    numbers: Path
    drawn: list
    count: int
    ranked: object
    values: dict
    best_n: int
    written: bool = True                      # false: computed alone, its numbers unchanged on disk (round 41 P5.2)
    views: tuple = ()                         # a stat set's views chosen: (View, why), "" for one drawn (stats/views)


def tables(pages: list, numbers: Path, names=None, ranking: dict | None = None, *, over: dict | None = None,
           set_name: str = "", preset=(), best_n: int = 5, write: bool = True) -> Tables | None:
    """A set's numbers, statistics/<set>/ (V160, V164): statistics.csv and statistics.json (the metrics `names`, ranked
    as the errand's `ranking` with the set's own `over` it says), fits.csv, best_by_value.csv and the pages' boards, in
    this process. The rows are made once and ranked once: the sidecar holds the ranking's sources, the figures' page
    weights and the method record, and the drawing (`jobs`) is listed from that same ranking. None when no page has
    numbers. `best_n` ([stats] best_n): the points a value of each quantity lists in best_by_value.csv and the summary
    (item 11). `write` false: nothing written, the rows and ranking computed alone to list a drawing (a set whose
    numbers' stamp is unchanged, round 41 P5.2); its count is statistics.csv's."""
    from stats import ranking as engine
    table = engine.overlaid(ranking, over)
    names = list(names) if names is not None else metric_names(None, table)
    values = point_values(numbers)
    merged = {name: members for page in pages for name, members in getattr(page, "merged", {}).items()}
    drawn = [(p.rel, statistics_of(p, names) or []) for p in pages]
    rows = [r for _, page_rows in drawn for r in page_rows]
    if write:
        _csv(numbers / FITS, FIT_COLUMNS, fit_rows(pages))     # no fits, no file
    if not rows:
        return None
    flags = FLAGS.get()
    sources = {**sources_of(ranking, over, set_name, preset), **{k: "--" + k.replace("_", "-") for k in flags}}
    page_weights = {(p.rel or p.name): float(p.weight) for p in pages if getattr(p, "weight", None) is not None}
    shown = [r for r in rows if not str(r.get("object", "")).startswith("/overlay/")]
    ranked = engine.rank(shown, engine.settings_of(table, flags, sources), page_weights or None, values)
    if not write:
        return Tables(numbers, drawn, len(read(numbers / "statistics.csv")), ranked, values, int(best_n), written=False)
    count = write_statistics(pages, numbers / "statistics.csv", names, ranking={**table, **flags}, values=values, merged=merged, rows=rows,
                             extra={"ranking_sources": sources, "page_weights": page_weights, "method": ranked.method.as_dict(),
                                    "best_n": int(best_n)})
    write_best(numbers / BEST, engine.best_by_value(ranked, values, best_n))
    write_pages(numbers / PAGES, ranked)
    return Tables(numbers, drawn, count, ranked, values, int(best_n))


#: A stat set's per-observable leaderboards (round 42 P3.3: `pages/` before).
OBSERVABLES = "observables"
#: A stat set's resolved spec, lens, references and counts.
SET_JSON = "set.json"


def set_tables(rows: list[dict], numbers: Path, names=None, ranking: dict | None = None, *, over: dict | None = None,
               set_name: str = "", preset=(), best_n: int = 5, write: bool = True, weights: dict | None = None,
               described: dict | None = None, values: dict | None = None, analyses=None, seed: int = 0, curves: dict | None = None,
               views=None) -> Tables | None:
    """A stat set's numbers, statistics/<set>/ (round 42 P3.3, V549): statistics.csv (format 4, a row per point and
    observable: stats.table.set_rows) and statistics.json, ranked as the errand's `ranking` with the set's own `over`
    says, each observable weighted by `weights` (stats.spec.group_weights); best_by_value.csv; observables/<o>.csv,
    each observable's leaderboard; set.json, `described`. `drawn`, what the drawing lists: each observable and its rows.
    `values` {point: {quantity: tag}}: the stage's own (it runs before plot writes the Run's plot document), else that
    document's. The analyses (stats/analyses, V552) each its tables, `analyses` (the set's) narrowing them, each named
    in the record. `seed`, the resampling's (robustness: its stamp's first 16 hex digits); `curves`, the points' bins
    ({observable: {point: [(lo, hi, y)]}}: ensemble); `views`, the set's (stats/views: None the defaults), chosen
    among what was computed and named in the record's Views stage. None when no row has numbers.
    `write` false: computed alone (its numbers unchanged on disk)."""
    from stats import ranking as engine
    table = engine.overlaid(ranking, over)
    names = list(names) if names is not None else metric_names(None, table)
    values = point_values(numbers) if values is None else values
    if not rows:
        return None
    drawn: dict = {}
    for row in rows:
        drawn.setdefault(row["page"], []).append(row)
    flags = FLAGS.get()
    sources = {**sources_of(ranking, over, set_name, preset), **{k: "--" + k.replace("_", "-") for k in flags}}
    page_weights = {o: float(w) for o, w in (weights or {}).items() if o in drawn}
    from stats import chain
    ranked = chain.rank(rows, engine.settings_of(table, flags, sources), page_weights or None, values)
    from stats import analyses as registry
    from stats.spec import matches
    groups = {g: [o for o in drawn if any(matches(o, x) for x in globs)]
              for g, globs in ((described or {}).get("set") or {}).get("groups", {}).items()}
    results, left = registry.run(registry.Inputs(rows, ranked, values, int(best_n), page_weights or None, seed, groups,
                                                 curves or {}),
                                 analyses)
    results = registry.labelled(results, (described or {}).get("labels") or {})       # round 50: a point's label beside it
    chosen = views_chosen(results, left, values, views)
    ranked.method = dataclasses.replace(ranked.method, analyses=analysis_choices(results, left),
                                        views=view_choices(chosen))
    if not write:
        return Tables(numbers, list(drawn.items()), len(read(numbers / "statistics.csv")), ranked, values, int(best_n),
                      written=False, views=tuple(chosen))
    count = write_statistics([], numbers / "statistics.csv", names, ranking={**table, **flags}, values=values, rows=rows,
                             extra={"ranking_sources": sources, "page_weights": page_weights, "method": ranked.method.as_dict(),
                                    "best_n": int(best_n)})
    registry.write(numbers, results)
    from stats import explorer
    explorer.write(numbers, ranked, groups)                     # round 57: the explorer's costs.csv and explorer.json
    if described is not None:
        _whole_text(numbers / SET_JSON, json.dumps(described, indent=1, sort_keys=True, default=str) + "\n")
    return Tables(numbers, list(drawn.items()), count, ranked, values, int(best_n), views=tuple(chosen))


def views_chosen(results: dict, left: dict, values: dict, given=None) -> list:
    """A set's views (stats/views.chosen): `given` (its `views`, None the defaults) among the analyses computed
    (`results`, one that wrote no row as left out) and left out (`left`), on its facts: the quantities varied, whether the ensemble flagged a point."""
    from stats import views
    from stats.analyses.marginals import varied
    ensemble = results.get("ensemble")
    categories = results.get("categories")
    facts = {"varied": len(varied(values)) if values else 0,
             "categories": len([c for c in (categories.tables[""].columns if categories else ()) if c.endswith(" share")
                                and any(r.get(c) is not None for r in categories.tables[""].rows)]),
             "flagged": bool(ensemble) and any(r.get("flagged") for r in ensemble.tables[""].rows)}
    wrote = {a: "" if any(t.rows for t in r.tables.values()) else "it wrote no row" for a, r in results.items()}
    return views.chosen(given, {**wrote, **left}, facts)


def view_choices(chosen: list) -> tuple:
    """The record's Views stage: each view drawn, its question; each left out with why."""
    from stats.method import Choice
    return tuple(Choice(v.id, "left out" if why else "drawn", "table", why or v.title) for v, why in chosen)


def analysis_choices(results: dict, left: dict) -> tuple:
    """The record's Analyses stage: each analysis computed, its tables and what it chose (its `choices`: a Choice, or a
    (name, line) pair, named "<id> <name>", or "<id>" when its name is the id's), and each left out with why (K1)."""
    from stats import analyses as registry
    from stats.method import Choice
    out = []
    for id_, r in results.items():
        out.append(Choice(id_, sorted(f"{id_}.csv" if n == "" else f"{id_}/{n}.csv" for n, t in r.tables.items() if t.rows)
                          or "no row", "table", registry.REGISTRY[id_].answers))
        out += [c if isinstance(c, Choice) else Choice(id_ if c[0] == id_ else f"{id_} {c[0]}", c[1], "table")
                for c in r.choices]
    return (*out, *(Choice(id_, "left out", "table", why) for id_, why in left.items()))


def seed_of(stamp: str) -> int:
    """A stat set's seed (I5) from its numbers stamp ("<form>:<hex>"): its first 16 hex digits as an integer."""
    digits = (stamp or "").rsplit(":", 1)[-1][:16]
    return int(digits, 16) if digits else 0


def set_stamp(errand, set_name: str, described: dict, lens_key: str, keys: dict, views=None, labels=None) -> str:
    """A stat set's numbers' stamp (V545's form, round 42 P3.3): its spec, its lens's key and each row's measurement
    key in place of the pages' stats.json (its own ranking is in its spec); the errand's [stats] but the drawing's keys,
    best_n, [ranking], and the numbers' code; its `views` when it names them (they are its record's Views stage); its
    points' `labels` when given (round 50 P1.4: a quantity's label changed labels its tables again)."""
    stats = dict(getattr(errand, "stats", None) or {})
    from stats.analyses import REGISTRY
    body = {"form": FORM, "set": described, "lens": lens_key, "keys": keys, "analyses": list(REGISTRY),
            "stats": {k: v for k, v in stats.items() if k not in (*DRAWING_KEYS, "best_n")},
            "best_n": int(stats.get("best_n", 5)), "ranking": dict(getattr(errand, "ranking", None) or {}),
            "code": code_hash()}
    if views is not None:                          # a set naming none keeps the stamp it had
        body["views"] = list(views)
    if labels:
        body["labels"] = dict(labels)
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8"))
    return f"{FORM}:{digest.hexdigest()}"


def _whole_text(path: Path, text: str) -> None:
    from stats.table import _whole
    path.parent.mkdir(parents=True, exist_ok=True)
    _whole(path, text)

def jobs(made: Tables, formats: list[str], module=None, *, look: dict, work: Path | None = None, say=print,
         group: str = "stats", stamp: str = "", recipe: dict | None = None) -> tuple[list, Callable]:
    """A set's drawing as one pass's jobs in `group` (round 41, V542), all in `look` (stats', resolved:
    plot_style.stats_look): each view the set chose (`made.views`) a job an item (view_jobs), shown in the summary by
    its questions (round 44 P5.3); then the summary (summary.jobs; `module`: summary, loaded once by the caller),
    typeset in `work`, the set's working folder under .cache/; `say`, its line when pdflatex is not on PATH, and each
    drawing that failed. `stamp`: the set's numbers' stamp, every view's and the summary's stamp holding it and the
    drawing code (draw.stamps, V545); none without. `recipe`: the errand's [stats.summary], laid over the summary preset. A set's landscape/ of before round 44 and bars/ of before round 50
    are removed, said. (the jobs, `finish(outcome)`: (rows written, images made), a TeX error in the summary raised as
    summary.Typesetting.)"""
    numbers = made.numbers
    stamped = {"numbers": stamp, "code": code_hash(DRAWING_CODE)} if stamp else None
    if (numbers / LANDSCAPE).is_dir():
        import shutil
        shutil.rmtree(numbers / LANDSCAPE)
        say(f"stats: {set_named(numbers)}: {LANDSCAPE}/ removed: the duet view draws each pair (round 44)")
    if (numbers / BARS).is_dir():
        import shutil
        shutil.rmtree(numbers / BARS)
        say(f"stats: {set_named(numbers)}: {BARS}/ removed: a set's spread over its strata is the strata view, "
            f"views/strata/ (round 50)")
    listed, shown = view_jobs(made, formats, look, group, bool(stamp))
    module = module or summary()
    drawing, finished = module.jobs([r for _, rows in made.drawn for r in rows], summary_folder(numbers) / "summary", formats,
                                    heading=heading_of(numbers), ranking=made.ranked, work=work, say=say,
                                    best_n=made.best_n, views=shown, labels=quantity_labels(numbers),
                                    look=look, group=group, stamped=stamped, recipe=recipe)

    def finish(outcome) -> tuple[int, int]:
        for job in listed + drawing:                           # a drawing that failed is said; the rest are kept
            if job.id in outcome.failed and job.label != "summary":
                say(f"stats: {set_named(numbers)}: {job.label} {job.id.rpartition(':')[2]} failed: {outcome.failed[job.id][0]}")
        write_explorer(made, shown, look, recipe)               # round 57 P7: its views settled
        return made.count, finished(outcome)
    return listed + drawing, finish


def set_links(numbers: Path, here: str) -> list[tuple[str, str]]:
    """A set's pages' links to each other (round 57, V601), from its statistics/<set>/ (`here`, the page's own name,
    left out): its plot set's pages, its summary, its explorer, each where it is."""
    import os
    folder, run = summary_folder(numbers), run_folder(numbers)
    found = [("pages", run / "plots" / set_named(numbers) / "index.html"), ("summary", folder / "summary.html"),
             ("explorer", folder / "explorer.html")]
    out = []
    for name, path in found:                       # the explorer is written once its set's views settle: linked ahead
        there = path.is_file() or name == "explorer" and (numbers / "explorer.json").is_file()
        if there and not (path.parent == folder and path.name == here):
            out.append((name, os.path.relpath(path, folder).replace(os.sep, "/")))
    return out


def write_explorer(made: Tables, shown: list, look: dict, recipe: dict | None = None) -> Path | None:
    """statistics/<set>/explorer.html and explorer.data.json (round 57 P7, D9): the set's explorer, live or recorded
    (documents/explorer.py), its views as drawn; None when the set has no explorer.json."""
    from documents import explorer as dexplorer

    from . import record
    numbers = made.numbers
    max_kb = int(((recipe or {}).get("web") or {}).get("explorer_max_kb", dexplorer.MAX_KB))
    data = dexplorer.payload(numbers, set_named(numbers), heading_of(numbers), made.values or point_values(numbers),
                             quantity_labels(numbers), shown, max_kb)
    if data is None:
        return None
    heading = heading_of(numbers)
    meta = {"crumbs": [(part, "") for part in heading.split(" · ")] if heading else [],
            "links": set_links(numbers, dexplorer.PAGE), "version": record.git_state(heimdall_root()).get("revision", "")[:12],
            "date": datetime.now().strftime("%Y-%m-%d"), "stamp": "", "colours": look.get("colours") or {}}
    return dexplorer.write(summary_folder(numbers), data, meta)


def view_jobs(made: Tables, formats: list[str], look: dict, group: str, stamped: bool = True) -> tuple[list, list]:
    """A set's views as drawing jobs (round 44 P5.1), a job a view (round 52: its pages a PNG each, one PDF, one CSV),
    drawn by plot/figures/views.draw_item into statistics/<set>/views/<view>/ from the set's tables. A job is given its view's
    slice of `look` (views.look_of) and stamped (`stamped`) by it, its colour maps' stops, the drawing code, its view's
    entry, the quantities' labels and its items' tables: a look key draws again only the views that read it, and a new
    point only the views whose tables moved. Its numbers' stamp is not in it. (the jobs, each figure as the summary
    shows it: views.shown's, with its job's id and stamp)"""
    from draw.graph import Call, Job
    from draw.stamps import stamp_of

    from plot.figures import views as drawer

    from . import colormaps
    numbers, out, shown, best_n = made.numbers, [], [], made.best_n
    labels, values = quantity_labels(numbers), value_labels(numbers)
    for view, why in made.views:
        if why:
            continue
        given = drawer.look_of(view, look)
        c = drawer.Context(numbers, made.best_n, labels, given, values)
        kinds = drawer.drawn_look(given)["scale"]["kind"]
        stops = {k: colormaps.stops(v.get("map") or kinds["value"]["map"], where=f"[stats.scale.kind.{k}] map")
                 for k, v in kinds.items()}
        pages = drawer.listing(view, c)
        if not pages:
            continue
        names = list(dict.fromkeys(item.name for item, _ in pages))
        held = {item.name: item for item, _ in pages}
        rows = sum(len(t) for item in held.values() for t in item.tables.values())
        what = {"view": view.id, "entry": view.composition, "title": view.title, "labels": labels, "values": values,
                "items": [{"item": n, "adding": held[n].adding, "composing": held[n].composing,
                           "tables": stamp_of(tables=held[n].tables)} for n in names]}
        job_id = f"{group}:view:{view.id}:{view.id}"
        out.append(Job(job_id, "py",
                       Call("plot.figures.views", "draw_item",
                            (view.id, numbers, list(formats), given, labels, best_n, values)),
                       writes=tuple(drawer.files_of(view, pages, numbers, formats)), group=group,
                       label="view", cost=float(max(rows, 1)), look=given,
                       stamp=stamp_of(code=code_hash(DRAWING_CODE), look=given, stops=stops, formats=formats,
                                      what=what) if stamped else ""))
        shown += [{**entry, "job": job_id, "stamp": out[-1].stamp}
                  for entry in drawer.shown(view, pages, formats, labels, numbers)]
    return out, shown


def write_set(pages: list, numbers: Path, formats: list[str], module=None, names=None, ranking: dict | None = None, *,
              over: dict | None = None, set_name: str = "", work: Path | None = None,
              say=print, preset=(), workers: int = 1, best_n: int = 5,
              stats: dict | None = None) -> tuple[int, int]:
    """A set's numbers and drawing as one pass of its own (`tables`, then `jobs` through the command's pool, draw.pool,
    at most `workers` at once): (rows written, images made). Everything drawn is in stats' look, resolved once here
    (plot_style.stats_look, V544): framework/stats/style.toml, the house's [stats], then `stats`' (the errand's [stats])
    landscape_map and summary.density. A TeX error in the summary is summary.Typesetting, raised once everything else
    is written."""
    from draw import pool
    from draw.graph import Graph

    from .plot_style import stats_look
    made = tables(pages, numbers, names, ranking, over=over, set_name=set_name, preset=preset, best_n=best_n)
    if made is None:
        return 0, 0
    listed, finish = jobs(made, formats, module or summary(), look=stats_look(stats), work=work, say=say,
                          recipe=(stats or {}).get("summary"))
    return finish(pool.run(Graph(listed), workers=workers))


# ── a plot set's numbers, read from a stat set (round 50 P1, R42 F1–F4, V592) ─────────────────────────────────────
# The dependency is one way, stats → plot: the stats stage runs first (A3) and writes statistics/<set>/; a page reads
# the row of each of its curves there, by (point, observable), and never measures. Which stat set a plot set reads
# (`stat_set_of`): the one its `stats` key names (`[plot.sets.<X>] stats = "<set>"`, checked at plan time against the
# declared stat sets), else the stat set of its own name, else `all`. `numbers_for` reads that set's tables:
# statistics.csv (each metric's value), observables.csv (each loss), observables/<o>.csv (each observable's board: a
# point's place) and ensemble.csv (the points the ensemble flags); a set not measured is `PlotNumbers` with its `why`.

#: The stat set every Run measures (stats.spec.ALL), read when a plot set has no namesake and names none.
STATS_ALL = "all"


def declared(errand) -> list[str]:
    """The stat sets the errand declares: `all`, then each `[stats.sets.<name>]`, in order."""
    tables = (getattr(errand, "stats", None) or {}).get("sets")
    return [STATS_ALL, *[n for n in (tables if isinstance(tables, dict) else {}) if n != STATS_ALL]]


def stat_set_named(errand, name: str, where: str) -> str:
    """`name` as a plot set's `stats` names it: one of the declared stat sets, else refused naming them."""
    known = declared(errand)
    if name not in known:
        raise HeimdallError(f"{where} names the stat set '{name}', which is not declared", where=where,
                            hint=did_you_mean(name, known) or f"stat sets: {', '.join(known)} ([stats.sets.<name>] declares one)")
    return name


def stat_set_of(errand, plot_set: str, named: str = "") -> str:
    """The stat set a plot set reads (F1): `named` (its `stats` key), else its namesake, else `all`."""
    if named:
        return stat_set_named(errand, named, f"[plot.sets.{plot_set}].stats")
    return plot_set if plot_set in declared(errand) else STATS_ALL


@dataclass
class PlotNumbers:
    """What a stat set holds for plot's pages, by (point, observable). `why`: why it holds nothing ("" when read)."""
    name: str
    folder: Path
    why: str = ""
    measured: str = ""                                  # statistics.csv's time, as a page's line says it
    lens: dict = field(default_factory=dict)            # set.json's lens: a page drawn otherwise names it
    values: dict = field(default_factory=dict)          # (point, observable) → {metric: value}
    loss: dict = field(default_factory=dict)            # (point, observable) → its loss there
    place: dict = field(default_factory=dict)           # (point, observable) → its place on that observable's board
    order: dict = field(default_factory=dict)           # observable → its points, best first
    flagged: set = field(default_factory=set)           # the points the ensemble flags

    def __bool__(self) -> bool:
        return not self.why

    def number(self, point: str, observable: str, what: str) -> float | None:
        """A curve's number: a metric's value, `loss`, or `rank` (its place on the observable's board); None when the
        set does not hold that point there."""
        key = (point, observable)
        if what == "rank":
            return self.place.get(key)
        if what == "loss":
            return self.loss.get(key)
        return self.values.get(key, {}).get(what)

    def holds(self, point: str, observable: str) -> bool:
        return (point, observable) in self.values or (point, observable) in self.loss


def _plot_rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


def _plot_number(text: str | None) -> float:
    try:
        return float(text) if text not in (None, "") else math.nan
    except ValueError:
        return math.nan


#: statistics.csv's columns that are not numbers a page may show.
_PLOT_TEXT = {"page", "stratum", "object", "curve", "point", "run", "reference", "is_reference"}


def numbers_for(errand, plot_set: str, statistics: Path, named: str = "") -> PlotNumbers:
    """The numbers of the stat set `plot_set` reads (stat_set_of), from `statistics` (the Run's statistics/)."""
    from stats import folders
    name = stat_set_of(errand, plot_set, named)
    folder = folders.numbers_of(Path(statistics), name, declared(errand))
    table = folder / "statistics.csv"
    if not table.is_file():
        return PlotNumbers(name, folder, why=f"stat set {name} is not measured ({folder} has no statistics.csv)")
    out = PlotNumbers(name, folder, measured=datetime.fromtimestamp(table.stat().st_mtime).strftime("%Y-%m-%d %H:%M"))
    for row in _plot_rows(table):
        observable = row.get("page") or (row.get("object") or "").lstrip("/")
        out.values[(row["point"], observable)] = {k: _plot_number(v) for k, v in row.items() if k not in _PLOT_TEXT}
    for row in _plot_rows(folder / "observables.csv"):
        out.loss[(row["point"], row["observable"])] = _plot_number(row.get("loss"))
    boards = folder / "observables"
    for path in sorted(boards.rglob("*.csv")) if boards.is_dir() else ():
        observable = path.relative_to(boards).with_suffix("").as_posix()
        rows = _plot_rows(path)
        out.order[observable] = [r["point"] for r in rows]
        for r in rows:
            out.place[(r["point"], observable)] = int(r["place"])
    out.flagged = {r["point"] for r in _plot_rows(folder / "ensemble.csv") if r.get("flagged") == "True"}
    described = folder / "set.json"
    if described.is_file():
        import json
        out.lens = json.loads(described.read_text(encoding="utf-8")).get("lens") or {}
    return out


def named_of(errand) -> dict:
    """{plot set: the stat set its `stats` key names} for the errand's [plot].sets that name one."""
    from .sweep_sets import set_entries
    sets = ((getattr(errand, "plot", None) or {}).get("sets")) if errand is not None else None
    if not sets:
        return {}
    return {spec.name: spec.stats for spec in set_entries(sets, "[plot].sets") if spec.stats}


def lens_note(numbers: PlotNumbers, page: dict) -> str:
    """What follows a number on a page drawn otherwise than its stat set's lens (R42: "the entry names the lens"):
    ` · <lens> lens` where the page's normalisation or window differs from the lens's, else ""."""
    lens = numbers.lens
    if not lens:
        return ""
    normalise = page.get("normalise", False) or False
    window = "reference" if page.get("auto_range", True) else "full"
    if (lens.get("normalise") or False) == normalise and lens.get("window", "reference") in (window, None):
        return ""
    return f" · {lens.get('name', 'its')} lens"
