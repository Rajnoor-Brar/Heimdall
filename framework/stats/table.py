"""The statistics table: a page's numbers as rows, a set's statistics.csv and its statistics.json written and read back.

Format 2. The columns of `STATISTIC_COLUMNS` come first, in their old order: the engine's totals, and the five metrics among
them (`REGISTRY_COLUMNS`) computed as every metric is; the metrics asked for
(by default the five of `metrics.REGISTRY` that are `default`) follow, those not already among the old columns, computed from
the `measured` bins of the page's stats.json. `statistics.json` beside the csv holds `format = 2`, the columns, and for each
metric on its category, direction, thresholds and note. A csv with no sidecar is format 1: the old columns, read as before.

This module imports only the standard library at module level (the runner imports it); numpy is loaded when a metric is
computed. A page is plot's `Page`, used by duck type: its config, document, plain labels, name, rel, cell and object.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import threading
from pathlib import Path

FORMAT = 4
STATISTIC_COLUMNS = ("page", "cell", "object", "curve", "point", "reference", "is_reference", "bins", "area", "area_err",
                     "ref_area", "cmp_area", "abs_area", "yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio",
                     "mean_abs_ratio_dev", "chi2", "ndf",
                     "chi2_ndf")
#: The metrics among STATISTIC_COLUMNS: computed by the registry from the measured bins, as every metric is;
#: the other numbers are the engine's measurements, read from stats.json.
REGISTRY_COLUMNS = ("yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio", "mean_abs_ratio_dev", "chi2_ndf")
#: The numbers of STATISTIC_COLUMNS a curve's legend entry may carry ([plot] legend_metric), besides the registry's.
LEGEND_COLUMNS = ("area", "abs_area", "yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio", "mean_abs_ratio_dev",
                  "chi2", "chi2_ndf")
#: The columns that hold text, and the counts; every other one is a number ("" in the file: NaN).
TEXT = ("page", "cell", "object", "curve", "point", "run", "reference")
COUNTS = ("bins", "ndf")
SIDECAR = "statistics.json"


def default_metrics() -> tuple[str, ...]:
    """The metrics a table holds unless a setting names others: the default preset's [stats] metrics (those scored by
    default, those shown, and the gates)."""
    from . import presets
    return presets.stats_metrics()


def columns_for(names, run: bool = False) -> list[str]:
    """STATISTIC_COLUMNS, then each named metric that is not already one of them, once, in the order given; `run` (a table of
    Runs together: across) puts a `run` column after `point`."""
    out = list(STATISTIC_COLUMNS)
    if run:
        out.insert(out.index("point") + 1, "run")
    for name in names:
        if name not in out:
            out.append(name)
    return out


def statistics_of(page, names=None) -> list[dict] | None:
    """A page's statistics, one row per curve (STATISTIC_COLUMNS, then the extra metrics in `names`: the defaults when
    None), from the engine's numbers (`_made`: in memory, else <page>.toml.stats.json); None when it wrote none (a heat map, a page it could not read). The
    extra metrics are NaN where the page's stats.json has no `measured` bins (written before they were measured)."""
    made = _made(page)
    if made is None:
        return None
    curves = page.document.get("curve", [])
    data = page.document.get("data")
    reference = data["label"] if data and made.get("reference") == "data" else curves[0]["label"] if curves else ""
    rows = []
    for curve, numbers in zip(curves, made.get("curves", [])):
        number = {k: (float("nan") if numbers.get(k) is None else numbers[k])
                  for k in ("area", "area_err", "ref_area", "cmp_area", "abs_area", "chi2")}
        label = page.plain[len(rows)] if len(page.plain) > len(rows) else curve["label"]
        rows.append({"page": page.rel or page.name, "cell": page.cell, "object": page.object, "curve": label,
                     "point": curve.get("point", ""), "reference": reference,
                     "is_reference": bool(numbers.get("reference")), "bins": numbers.get("bins", 0), **number,
                     **dict.fromkeys(REGISTRY_COLUMNS[:4], float("nan")), "ndf": numbers.get("ndf", 0),
                     "chi2_ndf": float("nan")})                     # the five: the registry's, below
        if run := getattr(page, "runs", {}).get(rows[-1]["point"]):          # a table of Runs together: whose each is
            rows[-1]["run"] = run
    extra = [n for n in (default_metrics() if names is None else names) if n not in STATISTIC_COLUMNS]
    if rows:
        _add_metrics(rows, made, page, [*REGISTRY_COLUMNS, *extra])
    return rows


def _made(page) -> dict | None:
    """A page's stats.json as a dict: from the engine's numbers in this process (Page.computed: the same text the file
    holds, so the same numbers; round 26 A.3), else the file (`--stages stats`, an old Run); None for a heat map, or a
    page with neither."""
    computed = getattr(page, "computed", None)
    if computed is not None:
        return None if computed.heatmap else json.loads(computed.to_stats_json())
    path = page.config.with_name(page.config.name + ".stats.json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _add_metrics(rows: list[dict], made: dict, page, names: list[str]) -> None:
    """The extra metric columns of a page's rows, from its measured bins; NaN for a page without them."""
    from runner.errors import HeimdallError
    from . import bins, metrics
    try:
        settings = page.document.get("page", {})
        curves = bins.curves(made, bool(settings.get("logx")), bool(settings.get("normalise")))
    except HeimdallError:
        curves = None
    for i, row in enumerate(rows):
        for name in names:
            row[name] = metrics.evaluate(name, curves[i], pool=curves) if curves and i < len(curves) else float("nan")


def sidecar_of(names, ranking: dict | None = None, values: dict | None = None, merged: dict | None = None, run: bool = False,
               extra: dict | None = None) -> dict:
    """What statistics.json holds for a table with the metrics `names`, ranked as `ranking` (the merged [ranking] table, a
    plain dict) says: the summary and the report rank the rows the way the table was written."""
    from . import metrics, presets
    columns = columns_for(names, run)
    out = {"format": FORMAT, "columns": columns,
           "metrics": {n: {"category": m.category, "polarity": m.polarity, "phrase": metrics.phrase(m), "polarity_name": metrics.shown_name(m), "scale": m.scale,
                           "thresholds": list(m.thresholds) if m.thresholds else None, "default": n in presets.ranking_metrics(), "shown": m.shown,
                           "gate": m.gate, "note": m.note,
                           "why": m.why}
                       for n in columns if (m := metrics.REGISTRY.get(n))}}
    if ranking:
        out["ranking"] = ranking
    if values:
        out["values"] = values                              # {point: {quantity: tag}}: what each point's sweep chose
    if merged:
        out["merged"] = merged                              # {curve: [its points]}: a set's merge, a curve of its own
    out.update(extra or {})                                 # ranking_sources, page_weights, method: how the set was ranked
    return out


def write_statistics(todo: list, target: Path, names=None, *, ranking: dict | None = None, values: dict | None = None,
                     merged: dict | None = None, rows: list | None = None, extra: dict | None = None) -> int:
    """results/…/statistics.csv (V160) and its statistics.json: every drawn page's curves (`rows`, when the caller has made
    them already), the sidecar's `extra` keys beside; the number of rows."""
    names = list(default_metrics() if names is None else names)
    rows = rows if rows is not None else [row for page in todo for row in (statistics_of(page, names) or [])]
    if not rows:
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    run = any(row.get("run") for row in rows)
    columns = columns_for(names, run)
    handle = io.StringIO(newline="")
    out = csv.DictWriter(handle, fieldnames=columns)
    out.writeheader()
    for row in rows:
        out.writerow({k: ("" if isinstance(v, float) and v != v else v) for k, v in row.items()})
    _whole(target, handle.getvalue())
    _whole(target.with_name(SIDECAR), json.dumps(sidecar_of(names, ranking, values, merged, run, extra), indent=2) + "\n")
    return len(rows)




def set_rows(entries, names=None, *, logx: bool = False, normalised: bool = False, centres: str = "mid") -> list[dict]:
    """A stat set's rows (round 42 P3.3, V549), in STATISTIC_COLUMNS then the extra metrics of `names`: one per (point,
    observable) of `entries` [(point, observable, entry)] whose entry has measured bins; `page` and `object` the
    observable (`/<path>`), no cell, `curve` and `point` the point, `reference` its identity. Every metric from the
    measured bins; a pooled one (consensus_dev) pooled over the set's points on that observable, as a page's curves
    were."""
    import numpy as np
    from . import bins, metrics
    extra = [n for n in (default_metrics() if names is None else names) if n not in STATISTIC_COLUMNS]
    by_observable: dict = {}
    for point, observable, entry in entries:
        if "measured" in entry:
            by_observable.setdefault(observable, []).append((point, entry))
    rows = []
    for observable, held in by_observable.items():
        curves = [bins.Curve(*(np.array([[np.nan if v is None else v for v in r] for r in e["measured"]],
                                        dtype=float).reshape(-1, 6)[:, k] for k in range(6)),
                             logx=logx, normalised=normalised) for _, e in held]
        for (point, entry), curve in zip(held, curves):
            row = {"page": observable, "cell": "", "object": "/" + observable, "curve": point, "point": point,
                   "reference": entry.get("reference", ""), "is_reference": False, "bins": entry.get("bins", 0),
                   **{k: (math.nan if entry.get(k) is None else entry[k])
                      for k in ("area", "area_err", "ref_area", "cmp_area", "abs_area", "chi2")},
                   "ndf": entry.get("ndf", 0)}
            for name in (*REGISTRY_COLUMNS, *extra):
                row[name] = metrics.evaluate(name, curve, pool=curves, centres_mode=centres)
            rows.append(row)
    return rows

# ── the Run table (round 42 P2.3, V548): a row per (point, observable), from the measurement store ───────────────

RUN_FORMAT = 4
#: A Run table's columns before its metrics: no page, no cell (a number belongs to (point, observable, lens)).
RUN_COLUMNS = ("point", "observable", "reference", "reference_sha", "bins", "left_out", "area", "area_err", "ref_area",
               "cmp_area", "abs_area", "chi2", "ratio_area", "ratio_sum", "ratio_width", "ndf", "compared")
RUN_TEXT = ("point", "observable", "reference", "reference_sha")
RUN_COUNTS = ("bins", "left_out", "ndf", "compared")


def intrinsic(names) -> list[str]:
    """The metrics of `names` a Run table holds: a curve's own, never a pooled one (its value is who else is on a page)."""
    from . import metrics
    return [n for n in names if n not in RUN_COLUMNS and not (n in metrics.REGISTRY and metrics.REGISTRY[n].pool)]


def run_rows(measured, names, *, logx: bool = False, normalised: bool = False, centres: str = "mid") -> list[dict]:
    """A Run table's rows: one per (point, observable, entry) of `measured` that holds numbers (a store entry with
    `measured` bins; one `missing`, `refused` or set-level has none), RUN_COLUMNS then each intrinsic metric of `names`,
    computed from its measured bins."""
    import numpy as np
    from . import bins, metrics
    wanted = intrinsic(names)
    rows = []
    for point, observable, entry in measured:
        if "measured" not in entry:
            continue
        row = {"point": point, "observable": observable, "reference": entry.get("reference", ""),
               "reference_sha": entry.get("reference_sha", "")}
        for name in RUN_COLUMNS[4:]:
            value = entry.get(name, 0 if name in RUN_COUNTS else None)
            row[name] = math.nan if value is None else value
        table = np.array([[np.nan if v is None else v for v in r] for r in entry["measured"]], dtype=float).reshape(-1, 6)
        curve = bins.Curve(*(table[:, k] for k in range(6)), logx=logx, normalised=normalised)
        for name in wanted:
            row[name] = metrics.evaluate(name, curve, centres_mode=centres)
        rows.append(row)
    return rows


def run_keys(measured) -> dict:
    """Each measured row's measurement key, `<point>\t<observable>` → key: what a Run table is written from."""
    return {f"{point}\t{observable}": entry["key"] for point, observable, entry in measured if "measured" in entry}


#: The code a Run table's metrics are made by (round 44 P0.2): its sha256 is in the sidecar, so a change to a metric
#: rewrites the table though no key moved. Names under framework/stats/.
RUN_CODE = ("metrics.py", "bins.py", "presets.py", "table.py")


def run_code() -> str:
    """One sha256 over RUN_CODE's bytes, in its order."""
    import hashlib
    digest, here = hashlib.sha256(), Path(__file__).parent
    for name in RUN_CODE:
        digest.update(name.encode())
        digest.update((here / name).read_bytes())
    return digest.hexdigest()


def write_run(measured, target: Path, names, *, lens: dict, logx: bool = False, normalised: bool = False,
              centres: str = "mid") -> bool:
    """statistics/table/<lens>.csv and its <lens>.json: written only when a row's measurement key, the metric list or
    the metrics' code (run_code) moved (the sidecar holds all three), else left as it is, its mtime kept. Whether it
    was written."""
    measured = list(measured)
    keys, wanted, code = run_keys(measured), intrinsic(names), run_code()
    side = target.with_suffix(".json")
    try:
        stored = json.loads(side.read_text(encoding="utf-8")) if side.is_file() and target.is_file() else None
    except (OSError, ValueError):
        stored = None
    if stored and stored.get("format") == RUN_FORMAT and stored.get("keys") == keys and stored.get("metrics") == wanted \
            and stored.get("code") == code:
        return False
    rows = run_rows(measured, wanted, logx=logx, normalised=normalised, centres=centres)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = io.StringIO(newline="")
    out = csv.DictWriter(handle, fieldnames=[*RUN_COLUMNS, *wanted])
    out.writeheader()
    for row in rows:
        out.writerow({k: ("" if isinstance(v, float) and v != v else repr(v) if isinstance(v, float) else v)
                      for k, v in row.items()})
    _whole(target, handle.getvalue())
    _whole(side, json.dumps({"format": RUN_FORMAT, "lens": lens, "columns": [*RUN_COLUMNS, *wanted], "metrics": wanted,
                             "keys": keys, "code": code}, indent=1, sort_keys=True) + "\n")
    return True


def read_run(path: Path) -> list[dict]:
    """A Run table's rows, typed: text as str, counts as ints, every other number a float ("" is NaN). A table not of
    RUN_FORMAT is refused."""
    side = Path(path).with_suffix(".json")
    found = json.loads(side.read_text(encoding="utf-8")).get("format") if side.is_file() else None
    if found != RUN_FORMAT:
        from runner.errors import HeimdallError
        raise HeimdallError(f"{Path(path).name} is not a Run table of format {RUN_FORMAT} (its sidecar says {found})",
                            where=str(path), hint="heimdall u-res stats <AER> measures it again")
    with open(path, encoding="utf-8", newline="") as handle:
        return [{k: v if k in RUN_TEXT else (int(float(v)) if v else 0) if k in RUN_COUNTS else
                 (float(v) if v != "" else math.nan) for k, v in row.items()} for row in csv.DictReader(handle)]

def _whole(path: Path, text: str) -> None:
    """Written whole, then renamed (as runner.fileio.write_atomic): a reader never sees half a table."""
    partial = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with open(partial, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    partial.replace(path)


def _raw(path: Path) -> dict | None:
    side = Path(path).with_name(SIDECAR)
    return json.loads(side.read_text(encoding="utf-8")) if side.is_file() else None


def sidecar(path: Path) -> dict:
    """The statistics.json beside a csv, of FORMAT: one of another format, or a csv with none, is refused."""
    side = _raw(path)
    found = int(side.get("format", 1)) if side else 1
    if found != FORMAT:
        from runner.errors import HeimdallError
        raise HeimdallError(f"statistics.json is format {found}; this Heimdall reads format {FORMAT}",
                            where=str(Path(path).with_name(SIDECAR)), hint="heimdall u-res stats <AER> --restat measures it again")
    return side


def format_of(path: Path) -> int:
    """1 for a csv with no sidecar, else the format its sidecar was written in."""
    side = _raw(path)
    return int(side.get("format", 1)) if side else 1


def read(path: Path) -> list[dict]:
    """A statistics.csv's rows, typed as statistics_of gives them: text as str, is_reference a bool, bins and
    ndf ints, every other number (the metrics too) a float ("" is NaN). A table of another format is refused (sidecar)."""
    sidecar(path)
    def value(key: str, text: str):
        if key in TEXT:
            return text
        if key == "is_reference":
            return text == "True"
        if key in COUNTS:
            return int(float(text)) if text else 0
        try:
            return float(text) if text != "" else math.nan
        except ValueError:
            return math.nan

    with open(path, encoding="utf-8", newline="") as handle:
        return [{k: value(k, v) for k, v in row.items()} for row in csv.DictReader(handle)]
