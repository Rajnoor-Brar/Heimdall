"""A stat set's summary (V174, V196): statistics/<set>/summary.pdf and its pages, one per set. Drawing only: the
numbers are stats/ (metrics and means from the engine's measured bins), the losses are stats/ranking.py's, the
sentences are the registries' notes (stats/metrics.py). Round 50 ended the per-page bar graphs (V593): a set's spread
over its strata is its `strata` view, and the summary keeps its bars in TeX.

The summary is a document (V196): `summary_model` builds it as document.py's model, and typeset.py sets it in LaTeX on A4
portrait pages (summary_of). Up front, the reading key and the whole record of how the numbers were made (stats/ranking.py's Method). Then the
leaderboard, a row a point in the engine's order (its rank, its quantities, its loss, its worst page, a column a category,
its n_eff, its gate when vetoed: unnumbered and last) and each point's metric values; the marginals; a section per category
that has a metric on (what it asks, a ranking by its cost), and with `[ranking].detail` after it a section for each of its
metrics (a ranking, its strata against its curves and a table, a row per point and a column per object); the baseline;
a head-to-head section only for the pages `[ranking].head_to_head` names. Under every table, its "Made by": the record's
sentences that shaped it; a presenter states no rule of its own. statistics/<set>/summary.pdf holds every page; a PNG or
SVG is a file a page in statistics/<set>/summary/, numbered in the PDF's order (summary_01.png, …). Each page ends with its
items' notes, each once.

The work is in two siblings, each loaded by its path (round 26 A.2): summary_tables.py (the summary's tables and the
numbers' helpers) and summary_model.py (the summary as a document, and its files). This file lists a set's summary as
jobs (its typesetting and pages: round 41) and gives their public names to its callers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from runner import plugins

_here = Path(__file__).parent
summary_tables = plugins.load(_here / "summary_tables.py", "summary_tables")
summary = plugins.load(_here / "summary_model.py", "summary_model")
document, webpage, typeset, layout = summary.document, summary.webpage, summary.typeset, summary.layout
M = summary.M

shown_value, latex_label, default_names = (summary_tables.shown_value, summary_tables.latex_label,
                                          summary_tables.default_names)
COMPARED, rows_of, means_of, point_labels, distance = (summary_tables.COMPARED, summary_tables.rows_of,
                                                       summary_tables.means_of, summary_tables.point_labels,
                                                       summary_tables.distance)
summary_model, summary_of, Typesetting, NO_TEX = summary.summary_model, summary.summary_of, summary.Typesetting, summary.NO_TEX
FALLBACK = summary.FALLBACK
summary_files, summary_jobs, summary_typeset = summary.summary_files, summary.summary_jobs, summary.summary_typeset
METHOD, POLARITY, facts_of, metrics_on = summary.METHOD, summary.POLARITY, summary.facts_of, summary.metrics_on


def jobs(rows: list[dict], folder: Path, formats: list[str], heading: str = "", ranking=None,
         work: Path | None = None, say=print, best_n: int = 5, views=(), labels=None, *, look: dict,
         group: str = "stats", stamped: dict | None = None, recipe: dict | None = None) -> tuple[list, Callable]:
    """The summary of a set's `rows` as one pass's jobs in `group` (round 41, V542), into `folder`: its web page and
    summary.tex written here, its typesetting and its pages `cmd` jobs (summary_jobs). `stamped`: what every stamp
    holds (the numbers' stamp, the drawing code; draw.stamps, V545); none without. `best_n`: its Best by value
    ([stats] best_n); `views`: the set's views' figures (statstable.view_jobs', round 44 P5.3); `labels`: {quantity:
    its label} (round 40, V539); `recipe`: the errand's [stats.summary] over the summary preset (round 43). (the jobs,
    `finish(outcome)`: 1 when the summary was made; its typesetting's failure raised as Typesetting.)"""
    formats = [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]
    made = summary_files(rows, folder, formats, heading, ranking, work, say, best_n, views, labels, look=look,
                         recipe=recipe, stamp=(stamped or {}).get("numbers", ""))
    listed = summary_jobs(made, group, say, stamped)

    def finish(outcome) -> int:
        return int(bool(summary_typeset(made, outcome, group)))
    return listed, finish


def draw(rows: list[dict], folder: Path, formats: list[str], heading: str = "", ranking=None,
         work: Path | None = None, say=print, workers: int = 1, best_n: int = 5, views=(), labels=None, *,
         look: dict) -> int:
    """The summary (`jobs`) drawn as one pass through the command's pool (draw.pool) at most `workers` at once: 1 when
    it was made."""
    from draw import pool
    from draw.graph import Graph
    listed, finish = jobs(rows, folder, formats, heading, ranking, work, say, best_n, views, labels, look=look)
    return finish(pool.run(Graph(listed), workers=workers))
