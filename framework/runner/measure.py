"""The stats stage: a Run's statistics, measured from the pages its plot document defines (doc:plots-statistics).

The engine reads the pages (plot.engine: numbers, no images) into each set's statistics/<set>/: its
table, bar graphs and summary, stamped so that a set whose inputs are unchanged is kept; then the metric figures, drawn from those numbers. The
plot stage draws the pages and measures nothing: this module imports `plot`, and `plot` never imports it (rank 4).
"""

from __future__ import annotations

import os
import time
from dataclasses import replace
from pathlib import Path

from . import fileio, plot, plot_checks, plot_data, plot_figures, plot_pages, plot_style, progress, statstable


def measures_nothing(errand) -> bool:
    """`presets = false` and no [stats]: nothing to measure, so nothing is (and statistics/ is left as it is)."""
    from .config_imports import presets_read
    return not presets_read(errand) and not getattr(errand, "stats", None)


#: What a drawing says when it measures nothing for that reason.
NOTHING_MEASURED = "stats: nothing measured: presets = false and no [stats]"


def _tables(errand, groups: dict, outcomes: dict, say, force: bool = False) -> int:
    """Each set's statistics (V160, V164): statistics/<set>/statistics.csv, cleared first, its bar graphs and
    summary, then its stamp (statstable.stamp_of); a set whose stamp is what its inputs give now is kept as it is,
    and says so, unless `force` (--restat). A set whose summary pdflatex fails is said, unstamped, and
    failed, what it wrote kept. (the rows written or kept, the sets failed)."""
    say = progress.of(say)
    bars = statstable.bars()                                    # V162
    drawing = statstable.bars_wanted(errand)                    # [stats] bars, --no-stat-bars (V468)
    landscaped = statstable.landscape_wanted(errand)            # [stats] landscape (round 34)
    counted, images, tables, failed = 0, 0, [], 0
    measured_ = [(set_, pages_) for (_, set_), pages_ in groups.items() if pages_[0].numbers is not None]
    total = sum(len([p for p in pages_ if outcomes[str(p.config)][0]]) for _, pages_ in measured_)
    if measured_:
        say.step("stats", total, "page")
    done, kept = 0, []
    for set_, pages_ in measured_:
        numbers = pages_[0].numbers
        read = [p for p in pages_ if outcomes[str(p.config)][0]]
        stamp = statstable.stamp_of(pages_, errand, set_, plot_style.stats_formats(errand),
                                    measured=lambda page: outcomes[str(page.config)][0], bars=drawing,
                                    landscape=landscaped)
        stamped = numbers / statstable.STAMP
        if (not force and stamped.is_file() and (numbers / "statistics.csv").is_file()
                and stamped.read_text(encoding="utf-8").strip() == stamp):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stamped.stat().st_mtime))
            say(f"stats: {set_ or numbers.name}: unchanged since {when}: kept")
            kept.append(len(statstable.read(numbers / "statistics.csv")))
            done += len(read)
            say.count("stats", done)
            continue
        stamped.unlink(missing_ok=True)                         # out first, in last: a torn pair is measured again (V444)
        plot._clear(numbers)
        own = statstable.own_ranking(errand, set_)

        latest = [done]                                          # the count the summary's phase is shown at

        def counting(n: int, before: int = done) -> None:
            latest[0] = before + n
            say.count("stats", latest[0])

        def phasing(word: str) -> None:
            say.count("stats", latest[0], phase=word)

        try:
            count, drawn = statstable.write_set(read, numbers, plot_style.stats_formats(errand), bars,
                                                statstable.metric_names(errand.stats, statstable.ranking_of(errand, set_)),
                                                ranking=errand.ranking, over=own, set_name=set_, counted=counting, phase=phasing,
                                                work=_summary_work(pages_), say=say,
                                                density=((errand.stats or {}).get("summary") or {}).get("density", "normal"),
                                                preset=plot._preset_given(errand, "ranking"), bars=drawing,
                                                workers=int((errand.plot or {}).get("workers", 4)),
                                                best_n=int((errand.stats or {}).get("best_n", 5)), landscape=landscaped,
                                                landscape_map=statstable.landscape_map(errand))
        except bars.Typesetting as error:                       # its numbers, bar graphs and web page are kept
            say(f"stats: {set_ or numbers.name}: summary.pdf failed: {error.line} (log: {error.log})")
            failed += 1
            done += len(read)
            say.count("stats", done)
            continue
        if count:                                               # last: a measurement stopped half way has none
            fileio.write_atomic(numbers / statstable.STAMP, stamp + "\n")
        done += len(read)
        if count:
            counted += count
            tables.append(numbers)
            images += drawn
            say.count("stats", done, note=f"{counted} curve(s), {len(tables)} set(s) · {_imaged(images, drawing)}")
        else:                                                   # a set with no rows: its pages read, none drawn
            say.count("stats", done)
    also = f", {len(kept)} set(s) kept" if kept else ""
    if counted:
        shown = tables[0] if len(tables) == 1 else tables[0].parent
        say.end("stats", f"stats: statistics of {counted} curve(s), {len(tables)} set(s), {_imaged(images, drawing)}{also} → {shown}")
    elif kept:
        say.end("stats", f"stats: {len(kept)} set(s) kept, their inputs unchanged (--restat measures them again)")
    elif measured_:
        say.end("stats")
    return counted + sum(kept), failed


def _imaged(images: int, drawing: bool) -> str:
    """The images a measuring made, as its lines say them: the bar graphs and summary, or the summary alone."""
    return f"{images} bar graph(s)" if drawing else f"{images} summary image(s), bar graphs off"


def bars_line(errand) -> str | None:
    """--plan's line when the bar graphs are off, naming what turned them off; None when they are drawn."""
    if statstable.bars_wanted(errand):
        return None
    return "bar graphs: off (--no-stat-bars)" if statstable.BARS.get() is False else "bar graphs: off ([stats] bars = false)"


def _summary_work(pages_: list) -> Path:
    """Where a set's summary is typeset: summary/ in the folder its page configs share under .cache/ (results/ holds
    outputs only)."""
    return Path(os.path.commonpath([str(p.config.parent) for p in pages_])) / "summary"

#: The page keys [stats] may set for its numbers (V168), each with its place in [plot]'s tree.
STATS_PAGE_KEYS = {"normalise": "curves.normalise", "void_empty": "curves.void_empty", "min_entries": "curves.min_entries",
                   "auto_range": "axes.auto_range", "range_pad": "axes.range_pad"}


def measured(errand, picked=None):
    """The run as its statistics read it (V168): [stats]'s page keys over [plot]'s, its objects the implicit
    figure's, the sets it measures (`picked`, else [stats].sets, else [plot].draw, else every set) as `draw`;
    its reference "curves" (or a filter, given to every set of axes) drawing no data."""
    from .sweep_sets import named_sets
    recipe = dict(getattr(errand, "stats", None) or {})
    over: dict = {}
    for key, at in STATS_PAGE_KEYS.items():
        if key in recipe:
            plot_pages.set_path(over, at, recipe[key])
    settings = plot_pages.layered(dict(errand.plot or {}), over)
    if "objects" in recipe:                             # a short name (d01-*) as a figure's objects take it
        settings["objects"] = [g if "/" in g else f"*/{g}" for g in recipe["objects"]]
    chosen_sets = picked or recipe.get("sets")
    if chosen_sets:
        settings["draw"] = list(chosen_sets)
    reference = recipe.get("reference", "data")
    if reference != "data":
        settings = plot_pages.layered(settings, {"data": {"use": False}})
    if isinstance(reference, dict):
        settings["sets"] = {name: {**table, "reference": reference}
                            if isinstance(table, dict) and ("pages" in table or "curves" in table) and "reference" not in table
                            else table for name, table in named_sets(settings.get("sets")).items()}
    return replace(errand, plot=settings)


def measure(errand, configuration, plans, say, picked=None, force=False) -> int:
    """The stats stage, `heimdall u-res stats`'s pass (V168), its failures logged as a drawing's (V204): see _measure."""
    say = progress.of(say)
    plot_data.say_left(errand, say)
    token = plot_data._LOGS.set(plot_data.logs_of(plans) or plot_data._LOGS.get())
    try:
        return _measure(errand, configuration, plans, say, picked, force)
    finally:
        plot_data._LOGS.reset(token)


def _measure(errand, configuration, plans, say, picked=None, force=False) -> int:
    """The statistics alone (V168): the pages [plot] defines (as `measured` reads them), their documents in the
    working folder's stats/, read by the engine (numbers, no images: their stats.json); each set's
    statistics/<set>/, its bar graphs, and the metric figures' pages. The pages the engine could not read."""
    if not errand.plot:
        return 0
    if measures_nothing(errand):
        say(NOTHING_MEASURED)
        return 0
    numbers = measured(errand, picked)
    notes: list[str] = []
    todo = plot_pages.pages(numbers, configuration, plans, notes, documents="stats")
    wanted = (getattr(errand, "stats", None) or {}).get("objects")
    if wanted:                                          # a figure's own pages too: [stats].objects alone
        todo = [p for p in todo if p.overlay == "" and any(plot_figures._matches(p.object, g) for g in wanted)]
    for note in dict.fromkeys(notes):
        say(f"stats: {note}")
    if not todo:
        say("stats: no complete point has a YODA product to measure")
        return 0
    refused = plot._computed(todo)                     # round 23: the engine, in this process
    outcomes = {str(p.config): (p.name not in refused, refused.get(p.name, "")) for p in todo}
    failed = 0
    for page in todo:
        ok, why = outcomes[str(page.config)]
        if not ok:
            failed += 1
            say(f"stats: {page.name} could not be read: {why}")
    groups: dict[tuple, list[plot_figures.Page]] = {}
    for page in todo:
        groups.setdefault((page.root, page.set), []).append(page)
    rows, broken = _tables(numbers, groups, outcomes, say, force)
    failed += broken
    if not rows and not broken:
        say("stats: no page has numbers (heat maps and unread pages have none)")
    read = [p for p in todo if outcomes[str(p.config)][0]]
    failed += _metric_figures(numbers, configuration, read, plans, say)
    title = f"{plot._run_name(errand, configuration)} · {configuration.folder}"
    for plots in {root.parent for root, set_ in groups if set_ and root is not None}:
        if (plots / "index.html").is_file():           # drawn before it was measured: its sets now link their numbers
            plot.write_sets_index(plots, title)
    return failed


def _metric_figures(errand, configuration, todo: list, plans: list, say) -> int:
    """The metric figures' pages (V160): from the numbers of these pages, drawn into statistics/<set>/figures/. The cache
    folder keeps the name `statistic`, as the pages' object `/statistic/<name>` does."""
    failed = 0
    for figure in plot_figures.by_class(errand)["metric"] if todo else ():
        drawn = plot.metric_pages(errand, figure, todo, plans[0].folders.pages / "statistic" / figure.name)
        if drawn:
            say(f"plot: metric {figure.name}, {len(drawn)} page(s)")
            failed += plot._draw(errand, drawn, f"{plot_checks._errand_shown(errand)} · {figure.name}", say)
        else:
            say(f"plot: metric {figure.name}: no drawn page of {', '.join(figure.objects)} has its numbers")
    return failed


def plan_lines(errand, configuration, plans, picked=None, force=False, document: Path | None = None) -> list[str]:
    """`heimdall u-res stats … --plan`: each set the stats stage would measure, and whether it is kept or measured. A set is
    kept when its stamp is newer than every input this can see without reading a page (the plot document, the complete points'
    YODA files) and --restat is not given; the measuring itself compares the full stamp (statstable.stamp_of), which
    also holds the pages' numbers and the statistics code. Nothing is read by the engine, and nothing written."""
    from .sweep_sets import TOTALITY, named_sets
    if not errand.plot:
        return ["stats: no [plot]: no pages to measure"]
    if measures_nothing(errand):
        return [NOTHING_MEASURED]
    settings = measured(errand, picked).plot or {}
    complete = plot_data.drawable(plans)[0]
    names = list(named_sets(settings.get("sets"))) or [TOTALITY]
    if isinstance(settings.get("draw"), list):
        names = [n for n in names if n in settings["draw"]]
    inputs = [y for y in (plot_data.yoda_of(m) for m in complete) if y is not None and y.is_file()]
    if document is not None and document.is_file():
        inputs.append(document)
    newest = max((p.stat().st_mtime for p in inputs), default=0.0)
    lines = [f"{plot._run_name(errand, configuration)} · {configuration.folder}: {len(complete)} of {len(plans)} "
             f"point(s) complete"]
    if (off := bars_line(errand)) is not None:
        lines.append(off)
    for name in names:
        stamp = complete[0].folders.statistics / name / statstable.STAMP if complete else None
        if stamp is None:
            lines.append(f"set {name}: nothing to measure (no complete point)")
        elif force:
            lines.append(f"set {name}: measured (--restat)")
        elif not stamp.is_file():
            lines.append(f"set {name}: measured (never measured)")
        elif stamp.stat().st_mtime < newest:
            lines.append(f"set {name}: measured (an input is newer than its numbers)")
        else:
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stamp.stat().st_mtime))
            lines.append(f"set {name}: kept (measured {when}, no input newer)")
    return lines
