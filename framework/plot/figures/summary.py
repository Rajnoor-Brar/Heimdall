"""A stat set's summary (V174, V196): statistics/<set>/summary.pdf and its pages, one per set. Drawing only: the
numbers are stats/ (metrics and means from the engine's measured bins), the losses are stats/ranking.py's, the
sentences are the registries' notes (stats/metrics.py). Round 50 ended the per-page bar graphs (V593): a set's spread
over its strata is its `strata` view, and the summary keeps its bars in TeX.

The summary is the documents engine's `summary` preset (round 43, V599, docs/live/documents.md): summary_model.py's
summary_inputs fills it from the set, summary_files renders it as one web page and a TeX project, and summary_jobs
typesets that by latexmk, then its pages: a PNG or SVG a page in statistics/<set>/summary/, in the PDF's order
(summary_01.png, …). `summary_model`, the summary as document.py's model, is the report's until round 57.

The work is in three siblings, each loaded by its path (round 26 A.2): summary_tables.py (the summary's tables and the
numbers' helpers), summary_model.py (the summary as a document) and summary_engine.py (the summary on the documents engine, and its files). This file lists a set's summary as
jobs (its typesetting and pages: round 41) and gives their public names to its callers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from runner import plugins

_here = Path(__file__).parent
summary_tables = plugins.load(_here / "summary_tables.py", "summary_tables")
summary = plugins.load(_here / "summary_model.py", "summary_model")
engine = plugins.load(_here / "summary_engine.py", "summary_engine")     # the documents engine's side (round 43 P5.5)
document, webpage, typeset, layout = summary.document, summary.webpage, summary.typeset, summary.layout
M = summary.M

shown_value, latex_label, default_names = (summary_tables.shown_value, summary_tables.latex_label,
                                          summary_tables.default_names)
COMPARED, rows_of, means_of, point_labels, distance = (summary_tables.COMPARED, summary_tables.rows_of,
                                                       summary_tables.means_of, summary_tables.point_labels,
                                                       summary_tables.distance)
summary_model, summary_of, Typesetting, NO_TEX = summary.summary_model, engine.summary_of, engine.Typesetting, engine.NO_TEX
FALLBACK = engine.FALLBACK
summary_files, summary_jobs, summary_typeset = engine.summary_files, engine.summary_jobs, engine.summary_typeset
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
