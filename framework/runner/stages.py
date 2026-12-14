"""A job's stages as units (doc:run-flow): seven in order, each an adapter around its stage's work that gives one
`Outcome`, walked by `run_stages`. `cli.run_one` builds the `Context`, listens, walks and says the verdict; nothing
here imports `cli`.

A plot document's own stages are here too: the Run's document written (`write_documents`), then its plot, stats and
report stages under its folder's drawing lock (`drawing`, `on_document`).
"""

from __future__ import annotations

import contextlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import (
    execute, fileio, library, plot, plot_data, plotdoc, post, progress, record, record_snapshot, runs, runs_recorder,
    stopping, tools_point)
from . import groups
from .errors import HeimdallError
from .paths import config_name, records_root, results_root

#: A job's stages, in order (G2). `--stages` names some of them; the default is all but `report`.
STAGES = ("pre", "points", "combine", "post", "stats", "plot", "report")
#: The finish phase's stages: after every points job of the launch (launch.PHASES).
FINISH_STAGES = ("combine", "post", "stats", "plot", "report")
DEFAULT = frozenset(STAGES) - {"report"}
#: The stages `--stages` takes, as its help names them once.
NAMED = ", ".join(STAGES)


@dataclass(frozen=True)
class Outcome:
    """What one stage did: `code` 0 done, 1 failed, 6 halted (a stop or a pause); its verdict line; the units that
    failed (points, groups, pages, sets); `ran`, false for a stage with nothing to do (a pre or post with no tools)."""
    stage: str
    code: int
    verdict: str
    failed: int = 0
    ran: bool = True


@dataclass
class Context:
    """One job's: what every stage reads, and the counts the verdict is made of as the stages go."""
    planned: object
    stopper: stopping.Stopper
    bus: object
    tally: runs_recorder.Tally
    logs: bool = False
    rerun: object = False
    force: bool = False
    redraw: bool = False                      # --redraw: every stats drawing drawn again (V546)
    narrowed: str | None = None
    wait_held: bool = False
    compares: bool = True                     # the plot stage draws the compare figures (False: the sweep's, once)
    sweep: tuple = ()                         # a queued sweep member's sweep, in order: a figure drawn by its last member
    names: frozenset = frozenset(STAGES)     # the stages this job runs (run_stages sets them)
    known: dict = field(default_factory=dict)  # what every point shares (record.constants)
    done: int = 0
    lost: int = 0                             # the points failed
    failed: int = 0                           # every unit failed, the later stages' too
    verdict: str = "stopped"
    finished: bool = False                    # the walk reached its end: the verdict is said
    document: tuple | None = None             # the Run's plot document, once written (run_document)
    launch: Path | None = None                # the launch's folder this job is of (launch.py)
    phases: object = None                     # its points.lock (launch.PhaseLock), once the job is of a launch
    whole: frozenset | None = None            # a phase's child: the run's every stage (run_phases), else its own
    carried: str = ""                         # … and the verdict the phase before it left

    @property
    def run(self) -> str:
        return getattr(self.bus, "run", "") or ""

    @property
    def voice(self) -> progress.Reporter:
        """The plot document's stages' voice: a Reporter on the job's bus, its sections named by the Run."""
        p = self.planned
        return progress.Reporter(bus=self.bus, of=str(tools_point.run_dir(p.errand, p.configuration)))

    @property
    def library_only(self) -> bool:
        return self.planned.configuration.library == "fill_only"


def halted(ctx: Context, stage: str) -> Outcome | None:
    """None, or the halt that ends the job before `stage`: a stop, or a pause, whose verdict says what it leaves
    ("paused: 12 done, 2 discarded, 42 left; not run: combine, post, plot"), said on the bus."""
    if not ctx.stopper.halted:
        return None
    if ctx.stopper.paused:
        planned = ctx.planned
        discarded = ctx.tally.stopped(ctx.run)
        left = max(0, sum(not record.is_complete(p) for p in planned.plans) - ctx.lost - discarded)
        later = [s for s in STAGES[STAGES.index(stage):] if s in (ctx.whole or ctx.names) and s in ADAPTERS
                 and (s != "combine" or _combines(planned)) and (s != "post" or planned.post is not None)]
        ctx.verdict = "paused: " + ", ".join([f"{ctx.done} done", *([f"{ctx.lost} failed"] if ctx.lost else []),
                                              *([f"{discarded} discarded"] if discarded else []), f"{left} left"]) \
            + (f"; not run: {', '.join(later)}" if later else "")
        ctx.bus.say(ctx.verdict)                 # the view and run.jsonl (heimdall log) say it
    return Outcome(stage, 6, ctx.verdict)


# ── the adapters ─────────────────────────────────────────────────────────────────────────────────

def run_pre(ctx: Context) -> Outcome:
    p = ctx.planned
    if p.pre is None:
        return Outcome("pre", 0, "no pre tools", ran=False)
    if post.run_pre(p.pre, p.errand, p.configuration, bus=ctx.bus, stopper=ctx.stopper, logs=ctx.logs,
                    rerun=ctx.rerun):
        if ctx.names == {"pre"}:
            ctx.verdict = "pre done"
        return Outcome("pre", 0, "pre done")
    ctx.verdict = "pre failed: no point ran"
    if ctx.stopper.requested:
        return halted(ctx, "pre") or Outcome("pre", 6, ctx.verdict)
    return Outcome("pre", 1, ctx.verdict, failed=1)


def run_points(ctx: Context) -> Outcome:
    p = ctx.planned
    ctx.done, failed, stopped = execute.run_points(p.plans, p.errand, p.configuration, bus=ctx.bus, stopper=ctx.stopper,
                                                   rerun=ctx.rerun, logs=ctx.logs, wait_held=ctx.wait_held)
    ctx.lost = failed
    ctx.failed += failed
    if stopped:
        return halted(ctx, "combine") or Outcome("points", 6, ctx.verdict)
    warned = ctx.tally.warned(ctx.run)
    said = (f"{ctx.done} done{f' ({warned} with warnings)' if warned else ''}, {failed} failed, "
            f"{len(p.plans) - ctx.done - failed} skipped")
    return Outcome("points", 1 if failed else 0, said, failed=failed)


def _combines(planned) -> bool:
    """Whether the combine stage has work: a merged point to merge if its workers left it (design 22 X4), or an old
    Run's combined groups."""
    return bool(planned.combined) or any(plan.shards for plan in planned.plans)


def run_combine(ctx: Context) -> Outcome:
    """What a worker left unmerged, merged (execute.merge_left: a point whose shards are complete and it is not), then
    an old Run's combined groups (post.run_combined)."""
    p = ctx.planned
    merged, unmerged = execute.merge_left(p.plans, p.errand, p.configuration, bus=ctx.bus, stopper=ctx.stopper,
                                          logs=ctx.logs)
    if merged:
        ctx.done += merged
    bad = unmerged + post.run_combined(p.combined, p.every, p.errand, p.configuration, bus=ctx.bus, stopper=ctx.stopper,
                            logs=ctx.logs, rerun=ctx.rerun, say=ctx.bus.say)
    if ctx.stopper.halted:                       # a pause cuts combine short too: it stays to run
        return halted(ctx, "combine") or Outcome("combine", 6, ctx.verdict)
    if bad:
        ctx.failed += bad
        ctx.verdict = f"{ctx.verdict}, {bad} combined group(s) failed"
    return Outcome("combine", 1 if bad else 0, f"{bad} combined group(s) failed" if bad else "combine done", failed=bad)


def run_post(ctx: Context) -> Outcome:
    p = ctx.planned
    if p.post is None:
        return Outcome("post", 0, "no post tools", ran=False)
    if not post.run(p.post, p.every, p.errand, p.configuration, bus=ctx.bus, stopper=ctx.stopper, logs=ctx.logs,
                    rerun=ctx.rerun, say=ctx.bus.say):
        if ctx.stopper.requested:
            return halted(ctx, "post") or Outcome("post", 6, ctx.verdict)
        ctx.failed += 1
        ctx.verdict = ", ".join(v for v in (ctx.verdict, "post failed") if v)
        return Outcome("post", 1, "post failed", failed=1)
    if p.post is not None and ctx.names == {"post"}:
        ctx.verdict = "post done"
    return Outcome("post", 0, "post done")


def _document(ctx: Context) -> tuple | None:
    """The Run's plot document, written by the first stage that reads it."""
    if ctx.document is None:
        p = ctx.planned
        ctx.document = run_document(p.errand, p.configuration, p.combined or p.every, ctx.voice) or ()
    return ctx.document or None


def run_plot(ctx: Context) -> Outcome:
    p = ctx.planned
    errand = p.errand
    found, voice = _document(ctx), ctx.voice
    pages = on_document(*found, voice, {"plot"}, narrowed=ctx.narrowed, should_stop=_stopping(ctx)) if found else 0
    if found and ctx.compares and not ctx.stopper.halted:
        pages += draw_compares([found], voice, should_stop=_stopping(ctx), sweep=ctx.sweep)
    if ctx.stopper.halted:
        return _cut(ctx, "plot", voice)
    ctx.failed += pages > 0
    across, written = plotdoc.write_across(errand) if errand.name is not None else (None, False)   # V169: the Runs together
    if across is not None:
        ctx.bus.say(f"plot: {'wrote ' + str(across) + ': ' if written else ''}heimdall plot "
                    f"{config_name(errand)}/across draws this Run with the others of {across.parent.name}")
    return Outcome("plot", 1 if pages else 0, f"plot: {pages} page(s) failed" if pages else "plot done", failed=pages)


def run_stats(ctx: Context) -> Outcome:
    found, voice = _document(ctx), ctx.voice
    bad = on_document(*found, voice, {"stats"}, force=ctx.force, redraw=ctx.redraw,
                      should_stop=_stopping(ctx)) if found else 0
    if ctx.stopper.halted:
        return _cut(ctx, "stats", voice)
    ctx.failed += bad > 0
    return Outcome("stats", 1 if bad else 0, f"stats: {bad} failed" if bad else "stats done", failed=bad)


def run_report(ctx: Context) -> Outcome:
    found = _document(ctx)
    bad = on_document(*found, ctx.voice, {"report"}, narrowed=ctx.narrowed, already=ctx.failed,
                      should_stop=_stopping(ctx)) if found else 0
    if ctx.stopper.halted:
        return halted(ctx, "report")
    ctx.failed += bad
    return Outcome("report", 1 if bad else 0, "report: failed" if bad else "report done", failed=bad)


def _stopping(ctx: Context):
    """A drawing stage's `should_stop` (round 42 P0.2): a run's stop or pause ends its drawing as it ends its points."""
    return lambda: ctx.stopper.halted


def _cut(ctx: Context, stage: str, voice) -> Outcome:
    """A drawing stage a stop or a pause ended: the sets it cleared and did not finish named, with the command that
    draws them, as a Ctrl-C of `heimdall plot` names them; then the halt's outcome (`halted`)."""
    half = sorted(f"{voice.of}{'/' + s if s else ''}" for s in voice.cleared)
    if half:
        line = (f"half drawn, their folders cleared: {', '.join(half)}; "
                f"{groups.spelled('stats' if stage == 'stats' else 'plot')} {voice.of} draws them again")
        if ctx.stopper.paused:
            ctx.bus.say(f"{stage}: {line}")
        else:
            ctx.verdict = f"stopped: {line}"
            ctx.bus.say(ctx.verdict)
    return halted(ctx, stage)


#: Each stage's adapter, found by name when the walk reaches it.
ADAPTERS = {stage: f"run_{stage}" for stage in STAGES}


def _applies(ctx: Context, stage: str) -> bool:
    return stage in ctx.names and stage in ADAPTERS and (stage != "combine" or _combines(ctx.planned))


def run_stages(ctx: Context, names: frozenset[str]) -> list[Outcome]:
    """Each stage of STAGES in `names`, in order; a halt stops the walk (its Outcome code 6, the pause's verdict);
    a failed stage does not stop the later ones but `pre` (no point runs after a failed pre). After the points'
    place the points' verdict is made and the manifest written, as post tools read it."""
    ctx.names = names
    outcomes: list[Outcome] = []
    for stage in STAGES:
        if stage == "combine":                   # the points are through
            if "points" in names:
                ctx.verdict = next((o.verdict for o in outcomes if o.stage == "points"), "")
            else:
                ctx.verdict = ctx.carried            # a finish child: the points' verdict its phase before left
            write_manifest(ctx)
        if not _applies(ctx, stage):
            continue
        if stage in FINISH_STAGES and ctx.phases is not None and ctx.phases.held != "exclusive":
            ctx.phases.finish(ctx.bus.say, ctx.stopper)      # every points job of the launch ended first (design 29 P4.1)
        if stage != "pre" and (stop := halted(ctx, stage)) is not None:
            outcomes.append(stop)
            return outcomes
        outcome = globals()[ADAPTERS[stage]](ctx)        # by name: a test may stand a fake in for one
        outcomes.append(outcome)
        if outcome.code == 6 or (stage == "pre" and (outcome.code or names == {"pre"})):
            return outcomes
    _undrawn(ctx, ctx.whole if ctx.whole is not None and "post" in names else names)    # said by post's phase
    ran = [o.stage for o in outcomes if o.ran]              # what ran, never what was asked
    ctx.verdict = ctx.verdict or (", ".join(ran) + " done" if ran else "nothing to run: " + ", ".join(
        s for s in STAGES if s in names and s in ADAPTERS) + " have no work here")
    ctx.finished = True
    return outcomes


def _undrawn(ctx: Context, names: frozenset[str]) -> None:
    """A Run whose points and post stage ran and whose stages hold none of its document's: its plot document written
    all the same, and how to draw it said. A job of the points alone (a cluster's array task) writes none."""
    p = ctx.planned
    if not {"points", "post"} <= names or set(names) & set(DOCUMENT_STAGES) or getattr(p.configuration, "library", False) == "fill_only":
        return
    if _document(ctx) is not None:
        ctx.bus.say(f"plot: not drawn (no plot stage): heimdall plot {tools_point.run_dir(p.errand, p.configuration)} draws it")


def code_of(ctx: Context, outcomes: list[Outcome]) -> int:
    """The job's exit: 6 halted, 1 when a pre failed or any unit did, else 0."""
    if any(o.code == 6 for o in outcomes):
        return 6
    if outcomes and outcomes[-1].stage == "pre" and outcomes[-1].code:
        return 1
    return 1 if ctx.failed else 0


# ── the run's records ────────────────────────────────────────────────────────────────────────────

def started(planned, stopper: stopping.Stopper, mark: str | None, title_line: str, title: str, known: dict) -> dict:
    """The `run started` event's fields."""
    errand, configuration, plans = planned.errand, planned.configuration, planned.plans
    shards = sum(len(p.shards) for p in plans)                  # design 22: counted within the points
    return {"k": "run", "state": "started", "points": len(plans), **({"shards": shards} if shards else {}), "title": title,
            "parallelism": stopper.cap(configuration.parallelism),
            "cores": max((tools_point.cores(p) for p in plans), default=1),
            "point_events": {p.point.name: p.events for p in plans if p.point.index > 0 and p.events},   # a watch's ETA
            "record": str(records_root() / tools_point.run_dir(errand, configuration)),    # the registry's (V182)
            "folder": tools_point.run_dir(errand, configuration).name,                       # the Run's folder, as named
            **({"library": [str(p.folders.library_entry(p.library)) for p in plans if p.library]}
               if configuration.library == "fill_only" else {}),
            **({"serial": configuration.serial} if configuration.serial is not None else {}),   # read, not parsed
            **({"tag": mark} if mark else {}),     # an event keeps its key: the Run's mark
            **({"header": title_line} if title_line else {}), **({"constants": known} if known else {})}


def _keeps_a_run(ctx: Context) -> bool:
    return bool(ctx.planned.every) and ctx.names != {"points"} and not ctx.library_only


def dropped_points(every: list) -> list[str]:
    """The complete points a configuration's last points.json listed that its plan no longer has (V158)."""
    path = record.manifest_file(every)
    try:
        before = json.loads(path.read_text(encoding="utf-8")).get("points", []) if path.is_file() else []
    except (OSError, ValueError):
        return []
    planned = {p.point.name for p in every}
    return [e["name"] for e in before if e.get("complete") and e.get("name") not in planned]


def record_run(ctx: Context, given) -> list[str]:
    """The config the Run ran with, and what it was given (V158), before any link; the points recorded there that the
    config no longer has, when the snapshot was written."""
    if not _keeps_a_run(ctx):
        return []
    p = ctx.planned
    dropped = dropped_points(p.every)                    # read before it is rewritten
    if p.written or record_snapshot.write_snapshot(p.errand, p.configuration, p.every, given) is not None:
        return dropped
    return []


def write_manifest(ctx: Context) -> None:
    """points.json: a points-only run (a cluster job) leaves it to the finish job."""
    if ctx.planned.plans and _keeps_a_run(ctx):
        p = ctx.planned
        fileio.write_atomic(record.manifest_file(p.every), json.dumps(
            record.points_manifest(p.every, p.errand, p.configuration, ctx.known), indent=1, default=str) + "\n")


@contextlib.contextmanager
def listening(ctx: Context, subscribers: list, following: Path | None = None):
    """The job's listeners subscribed (the view, the journal, the run log, the tally), and on the way out, in this
    order: the `run finished` event, the view ended, the manifest, a library-only run's links undone, the rest
    unsubscribed and closed."""
    bus = ctx.bus
    for each in subscribers:
        bus.subscribe(each)
    try:
        yield
    finally:
        onward = {"next": str(following)} if following and not ctx.stopper.halted else {}
        bus.emit("", "", {"k": "run", "state": "finished", "verdict": ctx.verdict, **onward})
        shown, rest = subscribers[0], subscribers[1:]
        bus.unsubscribe(shown)
        shown.end()
        write_manifest(ctx)
        if ctx.library_only:                     # points into the library, no Run kept: its links go, the entries stay
            library.unlink_run(ctx.planned.plans)
        for each in rest:
            bus.unsubscribe(each)
            if hasattr(each, "close"):
                each.close()
        if ctx.phases is not None:
            ctx.phases.release()


# ── the plot stage's drawing ─────────────────────────────────────────────────────────────────────

def write_documents(errand, configuration, members: list, say=print) -> tuple[Path | None, list[str]]:
    """A folder's plot document (plotdoc.write, V165) and beside it its report's recipe, report.toml (V209): the run
    TOML's [report], else the default report, written again each time. Its failure is said, never the run's."""
    target, notes = plotdoc.write(errand, configuration, members)
    if target is not None:
        _write_recipe(errand, target, say)
    return target, notes


def _write_recipe(errand, target: Path, say) -> None:
    from . import report_sources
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
    from . import house_status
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
            listed = house_status.live_entries(runs.entries(), house_status.live_runs())
            number = next((n for n, (e, _) in enumerate(listed, 1) if pid and e.pid == pid), None)
            raise HeimdallError(f"{shown} is being drawn by " + (f"[{number}] (pid {pid})" if number else f"pid {pid}"),
                                hint=f"heimdall runs -w {number} follows it" if number else f"heimdall runs -s pid:{pid}") from None
        handle.seek(0)
        handle.truncate()
        handle.write(json.dumps({"pid": os.getpid(), "run": os.environ.get(runs.ID_VAR) or None,
                                 "since": round(time.time(), 3)}) + "\n")
        handle.flush()
        _DRAWING.add(folder)
        try:
            yield
        finally:
            _DRAWING.discard(folder)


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
    from . import report_plan, report_sources
    from . import report as reportmod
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
    from . import measure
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
