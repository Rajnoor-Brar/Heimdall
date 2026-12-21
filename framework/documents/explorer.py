"""framework/documents/explorer.py — a stat set's explorer (round 57 P7, R43 E-8, D9, D16; R42 A14): `explorer.html`
beside its summary, in the one shell (kind `explorer`), its data embedded (D16) and written beside it
(`explorer.data.json`, for scripts).

* **Its data** (`payload`): the set's `numbers/explorer.json` and `numbers/costs.csv` (stats/explorer.py), compacted
  (each cost row a list of indices and its cost), the points' values of each varied quantity, the quantities' labels,
  and the set's views as drawn (each its image, recorded).
* **Live or recorded** (U3): live when the chain can be followed (`explorer.json`'s `follows`) and the costs are no
  larger than `[web] explorer_max_kb`; else recorded, each reason said, no costs embedded.
* The page's behaviours are `web/heimdall.js`'s (`data-explorer`, `data-copy`): the sliders, the re-ranking, the views
  drawn as SVG, the snippet.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

PAGE = "explorer.html"
DATA = "explorer.data.json"
#: [web] explorer_max_kb's default (schema/documents.toml's).
MAX_KB = 2000
#: The live views, each a view of the catalogue the page draws again (P7.2).
LIVE = ("leaderboard", "parallel", "duet", "observables")


def _order(tags: list[str]) -> list[str]:
    """A quantity's values in order: by number when every one reads as one, else as text."""
    try:
        return sorted(tags, key=float)
    except ValueError:
        return sorted(tags)


def quantities(values: dict, points: list[str], labels: dict) -> list[dict]:
    """Each quantity whose points take more than one value: its name, label and values in order."""
    names = list(dict.fromkeys(q for p in points for q in values.get(p, {})))
    out = []
    for name in names:
        tags = list(dict.fromkeys(str(values[p][name]) for p in points if name in values.get(p, {})))
        if len(tags) > 1:
            out.append({"name": name, "label": labels.get(name, name), "values": _order(tags)})
    return out


def payload(numbers: Path, name: str, heading: str, values: dict, labels: dict, views: list[dict],
            max_kb: int = MAX_KB) -> dict | None:
    """The page's data for the set measured into `numbers` (statistics/<set>/numbers/); None without its explorer.json.
    `views`: the set's views as the summary shows them (views.shown's entries, paths under the summary's folder), those
    drawn kept, each recorded."""
    try:
        data = json.loads((numbers / "explorer.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    folder = numbers.parent
    points = list(dict.fromkeys(p["point"] for p in data["points"]))
    recorded = list(data.get("why", []))
    costs, strata, observables, categories = [], [], list(data["weights"]), list(data["category_weights"])
    if not recorded:
        index = {"stratum": {}, "point": {p: k for k, p in enumerate(points)},
                 "observable": {o: k for k, o in enumerate(observables)}, "category": {c: k for k, c in enumerate(categories)}}
        with (numbers / "costs.csv").open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["stratum"] not in index["stratum"]:
                    index["stratum"][row["stratum"]] = len(strata)
                    strata.append(row["stratum"])
                costs.append([index["stratum"][row["stratum"]], index["point"][row["point"]],
                              index["observable"][row["observable"]], index["category"][row["category"]], float(row["cost"])])
        size = len(json.dumps(costs, separators=(",", ":"))) / 1024
        if size > max_kb:
            recorded.append(f"its costs are {size:.0f} KB, past [web] explorer_max_kb ({max_kb})")
            costs, strata = [], []
    shown = []
    for entry in views:
        if (folder / entry["path"]).is_file():
            shown.append({"view": entry["view"], "title": entry["title"], "path": entry["path"],
                          "caption": entry.get("caption", ""), "csv": entry.get("csv", "")})
    return {"set": name, "heading": heading, "live": not recorded, "recorded": recorded, "chain": data,
            "points": points, "strata": strata, "observables": observables, "categories": categories, "costs": costs,
            "values": {p: {q: str(v) for q, v in values.get(p, {}).items()} for p in points},
            "quantities": quantities(values, points, labels), "views": shown}


def embedded(data: dict) -> str:
    """The page's data as the text of its <script type="application/json">: no `</` can close the script (D16)."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")


def write(folder: Path, data: dict, meta: dict) -> Path:
    """explorer.html and explorer.data.json in `folder` (statistics/<set>/), the page in the shell (html.explorer)."""
    from core.primitives import fileio

    from . import html
    page = folder / PAGE
    fileio.write_atomic(folder / DATA, json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    fileio.write_atomic(page, html.explorer(data, meta, folder))
    return page
