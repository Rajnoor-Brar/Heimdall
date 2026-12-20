"""framework/runner/stats_pages.py — a stat set's web pages beside its numbers (round 57 P7, V601): their links to each
other (pages ↔ summary ↔ explorer) and its explorer (documents/explorer.py), written once its views have settled."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from core.tools import record
from core.primitives.paths import heimdall_root


def set_links(numbers: Path, here: str) -> list[tuple[str, str]]:
    """A set's pages' links to each other, from its statistics/<set>/ (`here`, the page's own name, left out): its
    plot set's pages, its summary, its explorer, each where it is; the explorer linked ahead when its data is there."""
    from stats import folders
    folder, run = folders.summary_of(numbers), folders.run_of(numbers)
    found = [("pages", run / "plots" / folders.set_name(numbers) / "index.html"), ("summary", folder / "summary.html"),
             ("explorer", folder / "explorer.html")]
    out = []
    for name, path in found:
        there = path.is_file() or name == "explorer" and (numbers / "explorer.json").is_file()
        if there and not (path.parent == folder and path.name == here):
            out.append((name, os.path.relpath(path, folder).replace(os.sep, "/")))
    return out


def write_explorer(numbers: Path, heading: str, values: dict, labels: dict, shown: list, look: dict,
                   recipe: dict | None = None) -> Path | None:
    """statistics/<set>/explorer.html and explorer.data.json (D9): the set's explorer, live or recorded
    (documents/explorer.py), its views as drawn (`shown`, views.shown's); None when the set has no explorer.json.
    `recipe`: [stats.summary], whose [web] explorer_max_kb bounds the costs embedded."""
    from documents import explorer as dexplorer
    from stats import folders
    max_kb = int(((recipe or {}).get("web") or {}).get("explorer_max_kb", dexplorer.MAX_KB))
    data = dexplorer.payload(numbers, folders.set_name(numbers), heading, values, labels, shown, max_kb)
    if data is None:
        return None
    meta = {"crumbs": [(part, "") for part in heading.split(" · ")] if heading else [],
            "links": set_links(numbers, dexplorer.PAGE), "version": record.git_state(heimdall_root()).get("revision", "")[:12],
            "date": datetime.now().strftime("%Y-%m-%d"), "stamp": "", "colours": look.get("colours") or {}}
    return dexplorer.write(folders.summary_of(numbers), data, meta)
