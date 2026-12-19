"""The Run table (round 42 P2.3, V548; split from table.py, round 44 P0.5): statistics/table/<lens>.csv, a row per
(point, observable) from the measurement store, its intrinsic metrics only, and its sidecar <lens>.json; written only
when a row's measurement key, the metric list or the metrics' code moved, and read back exactly.

This module imports only the standard library at module level (the runner imports it); numpy is loaded when a metric is
computed.
"""

from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path

from .table import _whole


RUN_FORMAT = 4
#: A Run table's columns before its metrics: no page, no stratum (a number belongs to (point, observable, lens)).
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
RUN_CODE = ("metrics.py", "bins.py", "presets.py", "run_table.py")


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
        from core.primitives.errors import HeimdallError
        raise HeimdallError(f"{Path(path).name} is not a Run table of format {RUN_FORMAT} (its sidecar says {found})",
                            where=str(path), hint="heimdall u-res stats <AER> measures it again")
    with open(path, encoding="utf-8", newline="") as handle:
        return [{k: v if k in RUN_TEXT else (int(float(v)) if v else 0) if k in RUN_COUNTS else
                 (float(v) if v != "" else math.nan) for k, v in row.items()} for row in csv.DictReader(handle)]
