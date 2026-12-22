"""A Run's late stages, `stats`, `plot` and `report` (rank 9, round 64 P10s; design 31 · 01 § The worker, 3): today's
`runner/stages.py` document part, copied (COPIED.toml, split). `heimdall stage` runs one of them in its own subprocess
over a Run planned again from its configs/ (`worker.planned_run`); what each draws, and where, is today's.

The drawing lock names its holder by pid and Run, not by today's `[N]` of `runs`: the readers that number Runs are
P10a's. Today's `run_plot`, `run_stats` and `run_report` adapters are `stage.py`'s `STAGES`.
"""

from __future__ import annotations

import contextlib
import json
import os
import time
from pathlib import Path

from core.primitives.errors import HeimdallError
from core.primitives.paths import results_root
from plots import plot, plot_data, plotdoc, progress

#: The variable naming the Run that holds a drawing (today's runs.ID_VAR): `heimdall stage` sets it to the Run's AER.
RUN_VAR = "HEIMDALL_RUN_ID"


def write_documents(errand, configuration, members: list, say=print) -> tuple[Path | None, list[str]]:
    """A folder's plot document (plotdoc.write, V165) and beside it its report's recipe, report.toml (V209): the run
    TOML's [report], else the default report, written again each time. Its failure is said, never the run's."""
    target, notes = plotdoc.write(errand, configuration, members)
    if target is not None:
        _write_recipe(errand, target, say)
    return target, notes


def _write_recipe(errand, target: Path, say) -> None:
    from reports import report_sources
    try:
        report_sources.write_recipe(errand, target)
    except (HeimdallError, OSError) as error:
        say(f"report: {target.with_name(report_sources.RECIPE)} not written: {getattr(error, 'message', error)}")


#: The drawing locks this process holds: a drawing inside another of the same folder (a report after its pages) is the same one.
_DRAWING: set = set()


@contextlib.contextmanager
def drawing(target: Path):
    """One drawing of a Run at a time (its folder: `target`'s, a plot document's): a kernel lock (`flock`) on
    `.drawing.lock` there, taken at once or refused naming its holder, `[N]` when it is a live run's worker. The file holds
    one JSON line naming the last holder; the lock itself ends with its process, so a crash leaves nothing stale."""
    import fcntl
    folder = target.parent
    if folder in _DRAWING:
        yield
        return
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / ".drawing.lock", "a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.seek(0)
            try:
                held = json.loads(handle.read().strip() or "{}")
            except ValueError:
                held = {}
            pid = held.get("pid")
            shown = folder.relative_to(results_root().parent) if folder.is_relative_to(results_root().parent) else folder
            raise HeimdallError(f"{shown} is being drawn by pid {pid}" + (f" (Run {held['run']})" if held.get("run") else ""),
                                hint="heimdall runs lists the live Runs") from None
        handle.seek(0)
        handle.truncate()
        handle.write(json.dumps({"pid": os.getpid(), "run": os.environ.get(RUN_VAR) or None,
                                 "since": round(time.time(), 3)}) + "\n")
        handle.flush()
        _DRAWING.add(folder)
        try:
            yield
        finally:
            _DRAWING.discard(folder)


def unfinished(planned) -> tuple[list[str], int]:
    """The points of a Run with no completed record, whichever launch was to run them, and how many it has: a merged
    point by its merge. One left out by `library = "existing_only"` is not the Run's to finish."""
    from core.tools import record
    points = [p for p in planned.every if not p.absent]
    return [p.point.name for p in points if record.recorded_identity(p) is None], len(points)


def not_finished(names: list[str], total: int, shown: int = 6) -> str:
    """`2 of 8 points are not finished: a, b`, the first few named."""
    more = f" and {len(names) - shown} more" if len(names) > shown else ""
    said = "point is" if total == 1 else "points are"
    return f"{len(names)} of {total} {said} not finished: {', '.join(names[:shown])}{more}"


def report_after(doc, target: Path, say, *, narrowed: str | None, failed: int, should_stop=None) -> int:
    """The report stage (doc:plot-stage): the report of the drawn folder (a Run's, or an errand's own) built
    after its pages, inside the same drawing; skipped, with a line, when a page failed, `narrowed` names what narrowed
    the drawing, or it has no sections (presets = false and none of its own). A report that fails is said, and is 1."""
    if failed:
        say("report: skipped, a page failed")
        return 0
    if narrowed:
        say(f"report: skipped, the drawing was narrowed ({narrowed})")
        return 0
    from reports import report_plan, report_sources
    from reports import report as reportmod
    try:
        plan = report_plan.planned(str(target.parent), [])
    except report_sources.NoSections:
        say("report: no report recipe; [report] or a preset gives one")
        return 0
    except Exception as error:
        say(f"report: failed: {getattr(error, 'message', None) or error}")
        return 1
    try:
        reportmod.build(plan, say, should_stop=should_stop)
    except Exception as error:                              # the pages stay drawn; a run's verdicts stand
        say(f"report: failed: {getattr(error, 'message', None) or error}")
        return 1
    if should_stop is not None and should_stop():
        return 0
    say(f"report: {target.parent.name} → {plan.out / 'report.pdf'}")
    return 0


def shown_target(target: Path) -> str:
    """A plot document's folder as a plot job names it: <A>/<E>/<R> (or <A>/<E>/across for an errand's own), else its path."""
    folder = target.parent
    if not folder.is_relative_to(results_root()):
        return str(folder)
    rel = folder.relative_to(results_root())
    return f"{rel}/{plotdoc.ACROSS}" if len(rel.parts) == 2 else str(rel)


#: The stages a plot document has of its own, in order, and the section each is in a drawing's progress.
DOCUMENT_STAGES = ("stats", "plot", "report")
SECTIONS = {"plot": "plotting", "stats": "measuring", "report": "reporting"}
#: The section of the one drawing pass, stats' drawings and plot's pages (round 44 P0.4, Y4): after `measuring`,
#: before `reporting`.
DRAWING = "drawing"


def run_document(errand, configuration, members: list, say) -> tuple | None:
    """A Run's plot document written (V165), results/<A>/<E>/<R>/plot.toml: what the run knows rewritten, the user's
    [plot] and [stats] kept; then loaded. (doc, target, configuration, members), or None when it has no [plot]."""
    target, notes = write_documents(errand, configuration, members, say)
    for note in notes:
        say(f"plot: note: {note}")
    if target is None:
        return None
    doc, kept, drawn = plotdoc.load(target)
    return (doc, target, kept, drawn) if doc.plot else None


def draw_run(errand, configuration, members: list, say, narrowed: str | None = None) -> int:
    """A run's plot stage: its plot document written, then its pages drawn from that document alone, as `heimdall plot`
    draws them, then its compare figures. The pages that failed."""
    say = progress.of(say)
    found = run_document(errand, configuration, members, say)
    return on_document(*found, say, {"plot"}, narrowed=narrowed) + draw_compares([found], say) if found else 0


def draw_compares(found: list[tuple], say, should_stop=None, sweep: tuple = ()) -> int:
    """A job's compare figures (V83), each drawn once: from the last of its documents (doc, target, configuration,
    members) whose configuration the figure names, under that document's drawing lock; a queued sweep's member
    (`sweep`, its configurations in order) draws only the figures it is the sweep's last to name. The pages that failed."""
    done: set = set()
    failed = 0
    for doc, target, configuration, members in reversed(found):
        with drawing(target):
            failed += plot.draw_compares(doc, configuration, members, say, done, should_stop=should_stop, sweep=sweep)
    return failed


def on_document(doc, target: Path, configuration, members: list, say, names, *, picked: list | None = None,
                narrowed: str | None = None, force: bool = False, redraw: bool = False, already: int = 0,
                should_stop=None) -> int:
    """A plot document's own stages of `names`, in DOCUMENT_STAGES' order: `plot` draws its pages and `stats` measures
    them (measure.py; `picked`: these sets; `force`: every set, unchanged or not, --restat; `redraw`: every stats
    drawing, --redraw), both under its drawing lock
    (`drawing`) and drawn in one pass (_drawn); then `report` builds its report (`report_after`; `already`: what failed
    in this job's stages before these), the lock let go, since a report reads the pages and writes only reports/. Each
    is a section of the drawing's progress (SECTIONS). `should_stop`: a run's stop, which ends the drawing as a Ctrl-C
    does (a bare `heimdall plot` keeps none: Ctrl-C is its stop). The pages and sets that failed, and the report's 1
    when it failed."""
    say = progress.of(say)
    say.of = say.of or shown_target(target)
    failed = 0

    with drawing(target) if {"plot", "stats"} & set(names) else contextlib.nullcontext():
        failed += _drawn(doc, configuration, members, say, names, picked, force, redraw, should_stop)
    if "report" in names and not (should_stop and should_stop()):   # the lock let go: a report reads the pages
        failed += _sectioned(say, "report", lambda voice: report_after(doc, target, voice, narrowed=narrowed,
                                                                      failed=failed + already, should_stop=should_stop))
    return failed


def _drawn(doc, configuration, members: list, say, names, picked: list | None, force: bool, redraw: bool = False,
           should_stop=None) -> int:
    """stats' and plot's stages of `names` listed, each in its section (measure.listed: the store measured first; then
    plot.listed), then drawn as one pass through the command's pool (plot.run_stages, round 41 P4.2), its draw row in
    its own section, `drawing` (round 44 P0.4), closed after the stages' finishes; each finished in its order, stats' lines then plot's (A3), and its section closed. What failed."""
    from plots import measure
    order = [stage for stage in ("stats", "plot") if stage in names]   # A3: stats, then plot (round 42 P3.3)
    if not order:
        return 0
    voices = [say if say.stage == SECTIONS[stage] else say.stage_of(SECTIONS[stage]) for stage in order]
    drawn = say if say.stage == DRAWING else say.stage_of(DRAWING)   # the one pass's row, its own section (Y4)
    token, closed = plot_data._LOGS.set(plot_data.logs_of(members) or plot_data._LOGS.get()), []
    try:
        stages = []
        for stage, voice in zip(order, voices):
            plot_data.say_left(doc, voice)
            stages.append(plot.listed(doc, configuration, members, voice) if stage == "plot" else
                          measure.listed(doc, configuration, members, voice, picked=picked, force=force, redraw=redraw,
                                         should_stop=should_stop))
        failed = plot.run_stages(stages, doc, drawn, should_stop,
                                 each=lambda i, bad: closed.append(voices[i].close(
                                     "stopped" if should_stop and should_stop() else "FAILED" if bad else "ok")))
        drawn.close("stopped" if should_stop and should_stop() else "FAILED" if any(failed) else "ok")
    except BaseException as raised:
        for voice in [*voices[len(closed):], drawn]:           # each section closed once
            voice.close("stopped" if isinstance(raised, KeyboardInterrupt) else "FAILED")
        raise
    finally:
        plot_data._LOGS.reset(token)
    return sum(failed)


def _sectioned(say, stage: str, run) -> int:
    """One stage of a plot document as a section of the drawing's progress: what failed of it; a stage that raised
    ends its section first."""
    voice = say if say.stage == SECTIONS[stage] else say.stage_of(SECTIONS[stage])
    try:
        bad = run(voice)
    except BaseException as raised:
        voice.close("stopped" if isinstance(raised, KeyboardInterrupt) else "FAILED")
        raise
    voice.close("FAILED" if bad else "ok")
    return bad
