"""statistics.csv as bar graphs (V162, V164): results/…/statistics/<set>/bars/<cell>/<object>.<fmt>, one per drawn
page, and the summary (V174). Drawing only: the numbers are stats/ (metrics and means from the engine's measured bins), the
losses are stats/ranking.py's, the sentences are the registries' notes (stats/metrics.py).

The summary is a document (V196): `summary_model` builds it as document.py's model, and typeset.py sets it in LaTeX on A4
portrait pages (summary_of). Up front, the reading key and the whole record of how the numbers were made (stats/ranking.py's Method). Then the
leaderboard, a row a point in the engine's order (its rank, its quantities, its loss, its worst page, a column a category,
its n_eff, its gate when vetoed: unnumbered and last) and each point's metric values; the marginals; a section per category
that has a metric on (what it asks, a ranking by its cost), and with `[ranking].detail` after it a section for each of its
metrics (a ranking, its page cells against its curves and a table, a row per point and a column per object); the baseline;
a head-to-head section only for the pages
`[ranking].head_to_head` names. Under every table, its "Made by": the record's sentences that shaped it; a presenter states
no rule of its own. statistics/<set>/summary.pdf holds
every page; a PNG or SVG is a file a page in statistics/<set>/summary/, numbered in the PDF's order (summary_01.png, …).
Each page ends with its items' notes, each once. Matplotlib (the conda base's), Agg.

A page's image is the panels of the metrics on, in the grid that gives each bar the most height, one bar per curve in
the page's order, each metric on its own axis (no two scales on one): one series, one colour; the values at the bars'
tips, in text ink; the reference curve (a page without data) is named, not drawn. Rows are statstable.statistics_of's
(runner/statstable.py).

The work is in three siblings, each loaded by its path (round 26 A.2): bars_page.py (a page's graph), summary_tables.py
(the summary's tables) and summary_model.py (the summary as a document, and its files). This file lists a set's
drawing as jobs (its pages' graphs, its summary's typesetting and pages: round 41) and draws them as one pass; and it
gives their public names to its callers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from runner import plugins
from stats import ranking as S

_here = Path(__file__).parent
bars_page = plugins.load(_here / "bars_page.py", "bars_page")
summary_tables = plugins.load(_here / "summary_tables.py", "summary_tables")
summary = plugins.load(_here / "summary_model.py", "summary_model")
document, webpage, typeset, layout = summary.document, summary.webpage, summary.typeset, summary.layout
M = summary.M

page, panels, grid, default_names, page_figure, bar_panel = (bars_page.page, bars_page.panels, bars_page.grid,
                                                             bars_page.default_names, bars_page.page_figure,
                                                             bars_page.bar_panel)
LEAST_BAR, shown_value, latex_label = bars_page.LEAST_BAR, bars_page.shown_value, bars_page.latex_label
COMPARED, rows_of, means_of, point_labels, distance = (summary_tables.COMPARED, summary_tables.rows_of,
                                                       summary_tables.means_of, summary_tables.point_labels,
                                                       summary_tables.distance)
summary_model, summary_of, Typesetting, NO_TEX = summary.summary_model, summary.summary_of, summary.Typesetting, summary.NO_TEX
summary_files, summary_jobs, summary_typeset = summary.summary_files, summary.summary_jobs, summary.summary_typeset
METHOD, POLARITY, facts_of, metrics_on = summary.METHOD, summary.POLARITY, summary.facts_of, summary.metrics_on


def jobs(pages: list[tuple[str, list[dict]]], folder: Path, formats: list[str], summary: Path | None = None,
         heading: str = "", ranking=None, work: Path | None = None, say=print, bars: bool = True, best_n: int = 5,
         landscapes=(), labels=None, *, look: dict, group: str = "stats", stamped: dict | None = None) -> tuple[list, Callable]:
    """draw's work as one pass's jobs in `group` (round 41, V542): each page's bar graph a `py` job (label "bar", its
    curves its cost), given its slice of `look` alone (bars_page.USES); the summary's web page and summary.tex written
    here, its typesetting and its pages `cmd` jobs (summary_jobs). `stamped`: what every stamp holds (the numbers'
    stamp, the drawing code), each job's stamp it and what the job is drawn from (draw.stamps, V545); none without.
    (the jobs, `finish(outcome)`: the images made, a bar graph each and the summary; its typesetting's failure raised
    as Typesetting.)"""
    from draw.graph import Call, Job
    from draw.stamps import sliced, stamp_of
    st = ranking.settings if ranking is not None else S.settings_of()
    formats = [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]
    every = [r for _, rows in pages for r in rows]
    names = metrics_on(every, st) or default_names()
    given = sliced(look, bars_page.USES)
    listed = [Job(f"{group}:bar:{name}", "py", Call(_here / "bars_page.py", "page_job", (rows, folder / name, formats, name, names, given)),
                  writes=tuple(bars_page.files(rows, folder / name, formats, names, look=given)), group=group, label="bar",
                  cost=float(len(rows)), look=given,
                  stamp=stamp_of(**stamped, look=given, formats=formats, what=name) if stamped else "")
              for name, rows in pages if rows and bars]
    made = summary_files(every, summary or folder / "summary", formats, heading, ranking, work, say, best_n, landscapes,
                         labels, look=look)
    listed += summary_jobs(made, group, say, stamped)

    def finish(outcome) -> int:
        drawn = sum(1 for job in listed if job.label == "bar" and job.id in outcome.done)
        return drawn + bool(summary_typeset(made, outcome, group))
    return listed, finish


def draw(pages: list[tuple[str, list[dict]]], folder: Path, formats: list[str], summary: Path | None = None,
         heading: str = "", ranking=None, work: Path | None = None, say=print,
         counted=None, phase=None, bars: bool = True, workers: int = 1, best_n: int = 5, landscapes=(), labels=None, *,
         look: dict) -> int:
    """Every page's image into `folder` (a panel a metric on), then the summary (`summary`, else folder/summary, under
    `heading`, of `ranking`: the rows' stats.ranking.Ranking; typeset in `work`, its lines to `say`), all in `look`
    (stats', resolved: plot_style.stats_look), as one pass of `jobs` through the command's pool (draw.pool) at most
    `workers` at once; the number of images. `counted(n)`: called as the n-th page's bar graph settles;
    `phase("summary")`: once they all have. `bars` false ([stats] bars, --no-stat-bars): no page's image, the summary
    alone. `best_n`: the summary's Best by value ([stats] best_n); `landscapes`: its Landscapes, (path, caption)
    (round 34); `labels`: {quantity: its label} (round 40, V539)."""
    from draw import pool
    from draw.graph import Graph
    listed, finish = jobs(pages, folder, formats, summary, heading, ranking, work, say, bars, best_n, landscapes, labels,
                          look=look)
    return finish(pool.run(Graph(listed), workers=workers, say_done=settled(listed, counted, phase)))


def settled(listed: list, counted=None, phase=None):
    """A pass's `say_done` for a set's jobs, as draw counts them: `counted(n)` as the n-th bar graph settles,
    `phase("summary")` once they all have (at once when there is none)."""
    total, done = sum(1 for job in listed if job.label == "bar"), []
    if phase is not None and not total:
        phase("summary")

    def said(job, state) -> None:
        if job.label != "bar":
            return
        done.append(job.id)
        if counted is not None:
            counted(len(done))
        if phase is not None and len(done) == total:
            phase("summary")
    return said
