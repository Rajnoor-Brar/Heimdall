"""The stats stage: a Run's statistics, measured once and read by its stat sets (round 42 P3.3, V548, V549; doc:plots-statistics).

Every (point, observable, lens) is measured once into the store (runner.measures: one pool job a point, a pass run
before anything else), and each lens's Run table written. Then each stat set (stats.spec: `all`, `[stats.sets.<name>]`,
`like` a plot set's points) reads the store: its points and observables, its cube and ensemble (stats.cube), its rows
ranked, into statistics/<set>/: statistics.csv (format 4), best_by_value.csv, observables/<o>.csv, set.json; stamped,
so a set whose inputs are unchanged is kept; then its drawing (views, summary) as one pass's jobs. No
page is read: the stats stage runs before plot (A3), and plot never imports this module (rank 4).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, replace
from pathlib import Path

from painter.draw.stamps import FILE as STAMPS, Stamps

from core.primitives import fileio
from plots import measures
from plots import plot
from plots import plot_data
from plots import plot_pages
from plots import plot_style
from plots import progress
from plots import statstable


def measures_nothing(errand) -> bool:
    """`presets = false` and no [stats]: nothing to measure, so nothing is (and statistics/ is left as it is)."""
    from core.errand.config_imports import presets_read
    return not presets_read(errand) and not getattr(errand, "stats", None)


#: What a drawing says when it measures nothing for that reason.
NOTHING_MEASURED = "stats: nothing measured: presets = false and no [stats]"


@dataclass
class SetNumbers:
    """A stat set's numbers, computed in this process, ready to be written and drawn: its name, folder
    (statistics/<set>/), rows, observable weights, metric names, ranking overlay, stamp, set.json and its summary's
    working folder."""
    name: str
    numbers: Path
    rows: list
    weights: dict
    names: list
    over: dict
    stamp: str
    described: dict
    work: Path
    values: dict | None = None
    curves: dict | None = None
    views: tuple | None = None                  # the set's `views` (stats/views), None the defaults


def _tables(errand, numbered: list, say, force: bool = False, prefix: str = "stats", redraw: bool = False):
    """Each stat set's statistics (V549), written a set after another, then drawn as one pass (round 41 P4.2):
    its numbers/ (stats.folders), cleared first with its views/ and summary, then its views and summary as jobs, a group a
    set (`<prefix>:<set>`), each job stamped in the set's stamps.json (draw.stamps, V545). A set whose numbers' stamp is
    its stamp now keeps its numbers and folder, unless `force` (--restat): its tables computed alone, its drawing
    listed, and only the jobs whose stamps moved drawn (`unchanged since …: kept` when none did; else what is drawn
    again, and why: _redrawn). The pass's finish stamps each set measured whose group is whole (V444: out first, in
    last), and drops from a whole set's stamps.json what it no longer draws, with its files; a set whose summary
    pdflatex fails is said, unstamped, and failed; a set a stop cut stays in `say.cleared`, unstamped. `redraw`
    (--redraw, V546): no drawing kept by its stamp. (the pass, `rows()`: (the rows written or kept, the sets failed).)"""
    from painter.draw.graph import Pass
    from stats import folders as stat_folders
    say = progress.of(say)
    summary = statstable.summary()                              # V174
    named = [k for k in ("landscape", "landscape_map") if k in (errand.stats or {})]
    if named and numbered:                                      # the bridge, said once a pass
        say(f"stats: [stats] {' and '.join(named)}: the landscapes are the duet view's now (round 44): landscape "
            "turns it on or off, landscape_map is the duet family's loss colour map")
    formats, look = plot_style.stats_formats(errand), plot_style.stats_look(errand.stats)
    if numbered:
        say.step("stats", len(numbered), "set")                # its sets; their drawing is the draw row's (W2)
    done, counted, kept, listed, sets, books = 0, 0, [], [], [], {}
    for one in numbered:
        numbers, stamp = one.numbers, one.stamp
        stamped = numbers / statstable.STAMP
        stored = stamped.read_text(encoding="utf-8").strip() if stamped.is_file() else None
        done += 1
        same = not force and stored == stamp and (numbers / "statistics.csv").is_file()
        if not same:
            if not force and stored is not None and not statstable.stamp_form(stored):    # W6: once, after a form change
                say(f"stats: {one.name}: numbers' stamp changed form ({statstable.FORM_WHY}): measured again")
            stamped.unlink(missing_ok=True)                     # out first, in last: a torn pair is measured again (V444)
            plot._clear(numbers)
            for drawn in (stat_folders.views_of(numbers), *(stat_folders.summary_of(numbers) / n for n in stat_folders.SUMMARY)):
                plot._clear(drawn) if drawn.is_dir() else drawn.unlink(missing_ok=True)    # its drawing, beside it
            numbers.mkdir(parents=True, exist_ok=True)
        made = statstable.set_tables(one.rows, numbers, one.names, errand.ranking, over=one.over, set_name=one.name,
                                     preset=plot._preset_given(errand, "ranking"),
                                     best_n=int((errand.stats or {}).get("best_n", 5)), write=not same,
                                     weights=one.weights, described=one.described, values=one.values,
                                     analyses=(one.described.get("set") or {}).get("analyses"),
                                     seed=statstable.seed_of(one.stamp), curves=one.curves,
                                     views=statstable.views_given(errand, one.views),
                                     said=lambda analysis, set_=one.name, before=done - 1: say.count(
                                         "stats", before, phase=f"{set_}: {analysis}"))
        if made is None:                                        # a set with no rows: nothing measured for it
            say(f"stats: {one.name}: no point of it has a number")
            say.count("stats", done)
            continue
        group = f"{prefix}:{one.name}"
        books[group] = book = Stamps(numbers.parent, formats, redraw=redraw, fresh=not same,     # its views and summary
                                     path=numbers / STAMPS)                                       # beside its numbers
        heard = say if not same else (lambda line: line in (summary.NO_TEX, summary.FALLBACK) or say(line))   # said when measured
        jobs, finished = statstable.jobs(made, formats, summary, look=look, work=one.work, say=heard,
                                         group=group, stamp=stamp, recipe=(errand.stats or {}).get("summary"))
        listed += jobs
        sets.append((one.name, numbers, stamp, group, finished, not same))
        if same:                                                # its numbers kept; its drawings whose stamps moved drawn
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stamped.stat().st_mtime))
            moved = [job for job in jobs if not book.kept(job)]
            say(f"stats: {one.name}: unchanged since {when}: kept" if not moved else
                f"stats: {one.name}: numbers unchanged since {when}; {_redrawn(moved, book)}")
            kept.append(made.count)
            say.count("stats", done)
            continue
        say.cleared.add(one.name)                               # half drawn until finished (a stop names it)
        counted += made.count
        say.count("stats", done, note=f"{counted} row(s), {sum(1 for *_, m in sets if m)} set(s)")
    got = [sum(kept), 0]

    def finish(outcome) -> int:
        counted, tables, images, failed = 0, [], 0, 0
        for set_, numbers, stamp, group, finished, measured in sets:
            if measured and not any(job.group == group and job.id in outcome.stopped for job in listed):
                say.cleared.discard(set_)
            try:
                count, drawn = finished(outcome)
            except summary.Typesetting as error:                # its numbers, views and web page are kept
                say(f"stats: {set_}: summary.pdf failed: {error.line} (log: {error.log})")
                failed += 1
                continue
            whole = group not in outcome.incomplete
            if whole:                                           # what is no longer drawn: its files and stamps gone
                books[group].prune({i for i in (*outcome.done, *outcome.failed, *outcome.skipped, *outcome.stopped)
                                    if i.startswith(f"{group}:")})
            if not measured:
                continue
            if whole:                                           # last: a set a stop cut has none
                fileio.write_atomic(numbers / statstable.STAMP, stamp + "\n")
            counted += count
            tables.append(numbers)
            images += drawn
        got[:] = [counted + sum(kept), failed]
        if outcome.stopped:                                     # a stop's lines are the command's
            return failed
        also = f", {len(kept)} set(s) kept" if kept else ""
        if counted:
            shown = tables[0] if len(tables) == 1 else tables[0].parent
            say.end("stats", f"stats: statistics of {counted} row(s), {len(tables)} set(s), {images} summary(ies){also} → {shown}")
        elif kept:
            say.end("stats", f"stats: {len(kept)} set(s) kept, their inputs unchanged (--restat measures them again)")
        elif numbered:
            say.end("stats")
        return failed
    return Pass(listed, finish, books), lambda: tuple(got)


def _redrawn(moved: list, book) -> str:
    """What a set whose numbers are unchanged draws again, and why (round 41 P5.2): `3 view(s) and the summary drawn
    again (look changed: colours.ink)`; the key the first look key that moved, sorted, else `formats`, else `drawing
    code`."""
    seen = sum(1 for job in moved if job.label == "view")
    parts = ([f"{seen} view(s)"] if seen else []) \
        + (["the summary"] if any(job.label == "summary" for job in moved) else [])
    what = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    if book.redraw:
        return f"{what} drawn again (--redraw)"
    whys = {book.why(job) for job in moved} - {""}
    keys = sorted(whys - {"formats", "drawing code"}) or [k for k in ("formats", "drawing code") if k in whys]
    return f"{what} drawn again (look changed: {keys[0]})" if keys else f"{what} drawn (not drawn before)"


def _wanted(errand, picked):
    """The errand as its sets are chosen: `picked` (--sets, a report's drawing) over `[stats] sets` (a list) or
    `[stats] compute` (when `[stats.sets]` declares them)."""
    if not picked:
        return errand
    stats = dict(getattr(errand, "stats", None) or {})
    if isinstance(stats.get("sets"), dict):
        stats["compute"] = list(picked)
    else:
        stats["sets"] = list(picked)
    return replace(errand, stats=stats)


#: The fewest points a pooled metric ranks a point among (consensus_dev's median, band_depth's pairs).
POOL_LEAST = 3


def pooled_short(name: str, names, points: int) -> str:
    """The line said of a set too small for the pooled metrics it names (round 50 P4.2): each is left empty, and why."""
    from stats import metrics
    pooled = [n for n in names if n in metrics.REGISTRY and metrics.REGISTRY[n].pool]
    if not pooled or points >= POOL_LEAST:
        return ""
    return (f"stats: {name}: {', '.join(pooled)} rank(s) a point among the set's others, which needs {POOL_LEAST} points; "
            f"it has {points}: left empty")


def numbers_of(errand, plans, say, picked=None, force: bool = False, should_stop=None):
    """Every (point, observable, lens) the Run's stat sets read, measured into the store (its pass run now, before
    anything is listed: the sets read what it wrote), each lens's Run table written, then each set's numbers computed
    (SetNumbers). (the sets' numbers, the store's failed jobs); ([], 0) when there is nothing to measure."""
    from stats import cube as cubes, folders as stat_folders, spec
    from stats.run_table import intrinsic
    from stats.table import set_rows
    errand = _wanted(errand, picked)
    complete = plot_data.drawable(plans)[0]
    if not complete:
        say("stats: no complete point has a YODA product to measure")
        return [], 0
    run = measures.run_of(errand, complete, plot_pages.point_yodas(errand, complete))
    if not run.points:
        say("stats: no complete point has a YODA product to measure")
        return [], 0
    stats = dict(getattr(errand, "stats", None) or {})
    chosen = measures.observables(run, stats)
    sets, lines = measures.stat_sets(errand, complete, chosen)
    for line in lines:
        say(line)
    members = {name: [m.point.name for m in measures.set_members(errand, one, complete) if m.point.name in run.points]
               for name, one in sets.items()}
    lenses = {name: measures.set_lens(errand, one, run.tags.get(members[name][0]) if members[name] else None)
              for name, one in sets.items()}
    distinct = list({lens.key: lens for lens in lenses.values()}.values())
    failed = plot.run_passes([measures.listed(run, distinct, chosen, redo=force)], errand, say, should_stop)
    statistics = complete[0].folders.statistics
    declared = statstable.declared(errand)
    for source, target in stat_folders.arrange(statistics, declared):     # round 53: numbers/ and views/
        say(f"stats: moved {source.relative_to(statistics.parent)} to {target.relative_to(statistics.parent)}")
    for lens in distinct:
        measures.table(run, lens, statstable.metric_names(stats, errand.ranking),
                       statistics / "table" / f"{lens.name}.csv")
    out = []
    for name, one in sets.items():
        lens = lenses[name]
        points = members[name]
        weights = spec.group_weights(one, [o.name for o in chosen])
        entries = [(p, o, e) for p in points for o, e in measures.read(run, lens, p).items() if o in weights]
        over = dict(one.ranking)
        names = statstable.metric_names(stats, spec_ranking(errand, over))
        rows = set_rows(entries, names, logx=bool(lens.logx), normalised=bool(lens.normalise), centres=lens.centres)
        labels = statstable.point_labels(errand, {p: run.tags.get(p, {}) for p in points})
        for row in rows:                                         # round 50: a row's curve is its point's label
            row["curve"] = labels.get(row["point"], row["point"])
        for row in rows if one.within else ():                   # a leaderboard a stratum (A9): the row's stratum
            row["stratum"] = spec.stratum(one, run.tags.get(row["point"], {}))
        cube = cubes.cube_of(entries, intrinsic(names), points=points, observables=list(weights),
                             point_values=run.tags, weights=weights, logx=bool(lens.logx),
                             normalised=bool(lens.normalise), centres=lens.centres)
        for warning in cube.warnings:
            say(f"stats: {name}: {warning}")
        if (short := pooled_short(name, names, len(points))):
            say(short)
        keys = {f"{p}\t{o}": e.get("key", "") for p, o, e in entries}
        described = {"set": one.described(), "lens": lens.described(), "lens_key": lens.key, "points": points,
                     "references": cube.references, "counts": cube.counts(), "warnings": cube.warnings,
                     "ensemble": {o: {p: dict(zip(cube.metrics, cube.ensemble_values[i, j].tolist()))
                                      for i, p in enumerate(points)
                                      if any(v == v for v in cube.ensemble_values[i, j].tolist())}
                                  for j, o in enumerate(cube.observables) if cube.references.get(o) == "ensemble"},
                     "ensemble_out": cube.ensemble_out, "labels": labels}
        views = statstable.views_given(errand, one.views)       # [stats] landscape false: "-duet" (round 44)
        stamp = statstable.set_stamp(errand, name, one.described(), lens.key, keys, views, labels)
        shown = weights if one.objects or one.groups else {}  # the set's objects, else [ranking] weights' globs (A7)
        out.append(SetNumbers(name, stat_folders.numbers_of(statistics, name, declared), rows, shown, names, over, stamp,
                              described,
                              run.cache / "stats" / name / "summary", {p: run.tags.get(p, {}) for p in points},
                              curves_of(entries), views))
    return out, failed


def curves_of(entries) -> dict:
    """{observable: {point: [(lo, hi, y) a bin]}}: each entry's measured bins, or a set-level entry's own curve."""
    out: dict = {}
    for point, observable, entry in entries:
        bins = entry.get("measured") or (entry.get("curve") if entry.get("set_level") else None)
        if bins:
            out.setdefault(observable, {})[point] = [(r[0], r[1], r[2]) for r in bins]
    return out


def spec_ranking(errand, over: dict) -> dict:
    """The [ranking] a stat set is ranked with: the errand's, its own `ranking` laid over it."""
    from stats import ranking
    return ranking.overlaid(errand.ranking, over)


def measure(errand, configuration, plans, say, picked=None, force=False, redraw=False) -> int:
    """The stats stage, `heimdall draw -s`'s pass (V168), its failures logged as a drawing's (V204): see listed."""
    say = progress.of(say)
    plot_data.say_left(errand, say)
    token = plot_data._LOGS.set(plot_data.logs_of(plans) or plot_data._LOGS.get())
    try:
        return plot.run_stages([listed(errand, configuration, plans, say, picked, force, redraw=redraw)], errand, say)[0]
    finally:
        plot_data._LOGS.reset(token)


def listed(errand, configuration, plans, say, picked=None, force=False, group: str = "stats",
           redraw: bool = False, should_stop=None) -> plot.Stage:
    """The statistics alone (V549), listed (round 41 P4.2): the store measured (numbers_of), each stat set's
    statistics/<set>/ (_tables), its drawing one pass, its jobs in `group`:<set>. Its `failed`: the store's jobs that
    failed."""
    if measures_nothing(errand):
        say(NOTHING_MEASURED)
        return plot.Stage()
    numbered, failed = numbers_of(errand, plans, say, picked, force, should_stop)
    if not numbered:
        return plot.Stage(failed=failed)
    sets, rows = _tables(errand, numbered, say, force, group, redraw)
    title = f"{plot._run_name(errand, configuration)} · {configuration.folder}"
    plots = plans[0].folders.plots if plans else None

    def then() -> int:
        if rows() == (0, 0):
            say("stats: no set has numbers")
        if plans:                                               # V555: after its sets are written
            remove_stale(plans[0].folders.statistics, errand, say)
        if plots is not None and (plots / "index.html").is_file():    # drawn before it was measured: its sets now link
            plot.write_sets_index(plots, title)
        return 0
    return plot.Stage([sets], then, failed)


def owned(errand) -> set[str]:
    """The names a statistics folder may have as a stat set's: `all`, each `[stats.sets.<name>]`, each name `[stats]
    sets` lists, chosen or not this time."""
    from stats.spec import ALL
    stats = dict(getattr(errand, "stats", None) or {})
    tables = stats.get("sets")
    return {ALL, *(tables if isinstance(tables, (dict, list)) else ())}


#: The table format round 42 wrote first: a folder older is a plot set's measuring from before it.
ROUND_42 = 4


def stale(statistics: Path, names: set[str]) -> list[tuple[Path, int]]:
    """Each statistics/<folder>/ of a format older than round 42's (ROUND_42) that no stat set of `names` owns, and is
    not the Run tables' `table/` (V555), with its format: a plot set's measuring from before round 42. A stat set's
    folder of a later format but older than stats.table.FORMAT is its set's, measured again as its stamp moves."""
    from stats import folders as stat_folders
    from stats.table import format_of
    out = []
    for folder in sorted(p for p in statistics.iterdir() if p.is_dir()) if statistics.is_dir() else ():
        if folder.name in names or folder.name in stat_folders.RESERVED:
            continue
        if (folder / "statistics.csv").is_file() or (folder / "statistics.json").is_file():
            found = format_of(folder / "statistics.csv")
            if found < ROUND_42:
                out.append((folder, found))
    return out


def stale_line(folder: Path, found: int, removed: bool = True) -> str:
    return (f"stats: {'removed' if removed else 'would remove'} statistics/{folder.name}/, a plot set's measuring "
            f"from before round 42 (format {found})")


def remove_stale(statistics: Path, errand, say) -> None:
    """V555: each folder `stale` names removed, a line each."""
    import shutil
    for folder, found in stale(statistics, owned(errand)):
        shutil.rmtree(folder)
        say(stale_line(folder, found))


def plan_lines(errand, configuration, plans, picked=None, force=False, document: Path | None = None,
               redraw: bool = False) -> list[str]:
    """`heimdall draw -s … --plan`: each stat set the stage would compute, its points, observables and lens, and
    whether it is kept or measured (V549). A set is kept when its stamp is newer than every input this can see without
    measuring (the plot document, the complete points' YODA files) and --restat is not given; the measuring compares
    the full stamp (statstable.set_stamp). Nothing is measured, and nothing written."""
    from stats import folders as stat_folders
    if measures_nothing(errand):
        return [NOTHING_MEASURED]
    errand = _wanted(errand, picked)
    complete = plot_data.drawable(plans)[0]
    lines = [f"{plot._run_name(errand, configuration)} · {configuration.folder}: {len(complete)} of {len(plans)} "
             f"point(s) complete"]
    if not complete:
        return lines + ["stats: nothing to measure (no complete point)"]
    run = measures.run_of(errand, complete, {m.point.name: plot_data.yoda_of(m) for m in complete})
    chosen = measures.observables(run, dict(getattr(errand, "stats", None) or {}))
    sets, said = measures.stat_sets(errand, complete, chosen)
    lines += said
    inputs = [Path(y) for y in run.points.values() if y is not None and Path(y).is_file()]
    if document is not None and document.is_file():
        inputs.append(document)
    newest = max((p.stat().st_mtime for p in inputs), default=0.0)
    lines += [stale_line(folder, found, removed=False) for folder, found in stale(complete[0].folders.statistics, owned(errand))]
    for name, one in sets.items():
        kept = measures.set_members(errand, one, complete)
        lens = measures.set_lens(errand, one, run.tags.get(kept[0].point.name) if kept else None)
        cached = sum(measures.path_of(run, lens, p).is_file() for p in run.points)
        head = f"set {name}: {len(kept)} point(s), lens {lens.name} ({cached} of {len(run.points)} point(s) measured)"
        statistics = complete[0].folders.statistics
        stamp = stat_folders.numbers_of(statistics, name, statstable.declared(errand)) / statstable.STAMP
        before = statistics / name / statstable.STAMP
        if not stamp.is_file() and before.is_file():           # round 53: the layout before, moved as it is measured
            lines.append(f"set {name}: its folder would be moved into {stat_folders.NUMBERS}/ and {stat_folders.VIEWS}/")
            stamp = before
        if (stamp.parent / statstable.BARS).is_dir():          # round 50: removed as it is measured
            lines.append(f"set {name}: its {statstable.BARS}/ would be removed: the strata view draws its spread")
        if force:
            lines.append(f"{head}: measured (--restat)")
        elif not stamp.is_file():
            lines.append(f"{head}: measured (never measured)")
        elif stamp.stat().st_mtime < newest:
            lines.append(f"{head}: measured (an input is newer than its numbers)")
        else:
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stamp.stat().st_mtime))
            lines.append(f"{head}: drawn again (--redraw)" if redraw else f"{head}: kept (measured {when}, no input newer)")
        values = {p.point.name: run.tags.get(p.point.name, {}) for p in kept}
        lines += [analyses_line(errand, one, values), views_line(errand, one, values)]
    return lines


def analyses_line(errand, one, values: dict) -> str:
    """`--plan`'s line of a set's analyses (K1): those computed, and each left out with why."""
    from stats import analyses, ranking
    settings = ranking.settings_of(spec_ranking(errand, dict(one.ranking)))
    ids, left = analyses.chosen(settings, values, one.analyses)
    return (f"  analyses: {', '.join(ids)}" + "".join(f"; {i} left out: {why}" for i, why in left.items()))


def views_line(errand, one, values: dict) -> str:
    """`--plan`'s line of a set's views (round 44 P5.1): those drawn, and each left out with why. Whether the ensemble
    flags a point is known once measured: a view drawn only then says so."""
    from stats import analyses, ranking, views
    from stats.analyses.marginals import varied
    settings = ranking.settings_of(spec_ranking(errand, dict(one.ranking)))
    ids, left = analyses.chosen(settings, values, one.analyses)
    chosen = views.chosen(statstable.views_given(errand, one.views), {**{a: "" for a in ids}, **left}, {"varied": len(varied(values)), "flagged": None})
    drawn = [v.id + (" (when the ensemble flags a point)" if v.on == "flagged" else "") for v, why in chosen if not why]
    return f"  views: {', '.join(drawn) or 'none'}" + "".join(f"; {v.id} left out: {why}" for v, why in chosen if why)
