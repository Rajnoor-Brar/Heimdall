"""The drawing commands (rank 5): `heimdall plot`, `stats`, `report`, `rank`, `diff`, `overlay` and `check`, drawn here
or by a worker, and the plot documents they name."""

from __future__ import annotations

import difflib
import os
import sys
import time
import tomllib
from pathlib import Path

from . import (
    groups, house, measure, overlay, paths, plot, plot_checks, plot_data, plot_figures, plotdoc, progress, record_snapshot,
    runs, runs_recorder, session_plan, session_queue, statstable, tools_packages, tools_point)
from . import config as configmod
from .formats import readable, said
from . import stages as stagesmod
from .cli_parse import heimdall_flags
from .errors import HeimdallError
from .events import Bus, Hub, Writer
from .paths import records_root, results_root
from .request import RunRequest
from .stages import drawing, on_document, shown_target, write_documents
from .watch import view


def narrowed_by(args) -> str | None:
    """What narrowed a drawing to less than its document: the first of --sets, --points given."""
    for dest, flag in (("draw_sets", "--sets"), ("points", "--points")):
        if getattr(args, dest, None):                 # plot's and stats' parsers: stats has no --points
            return flag
    return None


def cmd_overlay(args) -> int:
    """`heimdall u-res overlay FILE…` (V74, was `heimdall plot FILE…`): any YODA/ROOT files overlaid, drawn by matplotlib."""
    bad = [f for f in args.files if not overlay.is_plot_file(f)]
    if bad:
        raise HeimdallError(f"{bad[0]} is not a file plot reads", hint=f"heimdall u-res overlay takes files ending {said()}; "
                                                                       "a configuration's pages: heimdall plot CONFIG")
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    wrong = [f for f in formats if f not in plot_figures.FORMATS]
    if wrong:
        raise HeimdallError(f"format '{wrong[0]}' is not one of {', '.join(plot_figures.FORMATS)}")
    labels = [x.strip() for x in args.labels.split(",")] if args.labels else None
    return 1 if overlay.files(args.files, Path(args.output) if args.output else None, labels=labels,
                           objects=args.objects, formats=formats, ratio=args.ratio, style=args.style,
                           ref=args.ref, data=args.data) else 0


def cmd_report(args) -> int:
    """`heimdall u-res report [RECIPE.toml] [SOURCE…]` (V207, V209): a recipe and its sources, or sources alone (one
    folder's report.toml, else the default), resolved into sections of figures and statistics and built where
    results/ has them; --plan says them, --init writes a recipe once."""
    from . import report_plan, report_sources
    from . import report as reportmod
    from .paths import configs_root
    if args.init:
        if args.plan:                                       # --plan writes nothing (V434): --init's one write is its whole act
            raise HeimdallError("--init writes a recipe; --plan writes nothing: one or the other",
                                hint="heimdall u-res report <A>/<E>.toml --init SOURCE, then --plan with the recipe")
        name = args.names[0] if len(args.names) == 1 else ""
        if not name.endswith(".toml") or name.count("/") != 1 or name.startswith(("./", "/")):
            raise HeimdallError("--init writes a recipe under configs/: name it, <A>/<E>.toml",
                           hint=f"heimdall u-res report eic/weekly.toml --init {args.init}")
        target = configs_root() / name
        if target.exists():
            raise HeimdallError(f"{target} is there already", hint="--init writes a recipe once: edit it, or name another")
        (source, *_) = report_sources.sources([args.init], "--init")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(report_plan.starter(name, source), encoding="utf-8")
        print(f"report: wrote {target}")
        return 0
    first, rest = (args.names[0], args.names[1:]) if args.names else (None, [])
    names = document_stages(args) if args.stages else frozenset({"report"})
    if names - {"report"}:                                  # --stages: the sources' own stages first, in order
        if args.plan:
            raise HeimdallError("--plan builds nothing, and --stages runs stages", hint="leave one out")
        failed = 0
        for target in plot_documents([n for n in args.names if not n.endswith(".toml")]):
            doc, configuration, members = plotdoc.load(target)
            failed += on_document(doc, target, configuration, members, progress.Reporter(print), names - {"report"})
        if failed or "report" not in names:
            return 1 if failed else 0
    plan = report_plan.planned(first, rest, Path(args.output).resolve() if args.output else None)
    if args.plan:
        for line in report_plan.listing(plan):
            print(line)
        return 0
    reportmod.build(plan)
    return 0


def cmd_plot(args) -> int:
    """`heimdall plot AE|AER… [--with FILE] [--keep style] [--stages S]` (doc:plots): the plot stage of each plot
    document the targets name (plot_documents), from records alone (no tool planned, no program run).
    `--with FILE`: FILE's style for this drawing (plotdoc.restyled), written into the documents with `--keep style`;
    `--points`: the members every set draws; `--plan`: the sets' batches (with --keep style: what would change), nothing drawn. On a
    terminal, or with --detach, a job of its own."""
    if getattr(args, "out", None):                          # a one-off (round 49 P4): drawn as the folder -o names
        args.targets = [str(exported(args.targets, Path(args.out)))]
    keeping = "style" in kept_words(args)
    if keeping and not args.with_file:
        raise HeimdallError("--keep style keeps a --with file's style", hint="heimdall plot <A>/<E> --with <A>/<E> --keep style")
    worker = args.worker
    if args.detach and not worker and args.plan:
        raise HeimdallError("--detach starts a drawing in the background, and --plan draws nothing", hint="leave --detach out")
    if worker:
        return plot_worker(args, worker)
    if keeping and keep_styles(args):
        return 1
    if not args.plan:                                       # a drawing writes results/: refused under the floor (V443)
        paths.check_free([results_root()], "a drawing")
    if not args.plan and (args.detach or session_queue.live(args)):
        targets = plot_configured(args)                    # configuration: every refusal here, before a worker
        return plot_job(args, targets, attach=not args.detach)
    if document_stages(args) == {"stats"}:
        return stats_here(args, print, lambda target: progress.Reporter(print, stage="measuring"))
    return plot_here(args, print, lambda target: progress.Reporter(print))


def kept_words(args) -> set[str]:
    """`--keep`'s words, comma-separated or given again."""
    return {w.strip() for given in args.keep or [] for w in given.split(",") if w.strip()}


def keep_styles(args) -> int:
    """`--keep style`: each target's document given --with's style (plotdoc.keep_style), what each Run knows left as
    it is; a document FILE cannot style is left, and said. With --plan, what would change, written nowhere. The
    documents left (then nothing is drawn)."""
    left = 0
    for target in plot_documents(args.targets, plan=args.plan):
        new = plotdoc.restyled(target, args.with_file)
        shown = shown_target(target)
        if new.left:
            print(f"left    {shown}: {new.left}")
            left += 1
        elif not new.changed:
            print(f"same    {shown}")
        else:
            print(f"{'would keep' if args.plan else 'kept   '} {shown}: {', '.join(new.changed)}")
            if not args.plan:
                plotdoc.keep_style(target, new)
    if left:
        print(f"{left} left: nothing drawn")
    return left


#: The file `plot -o` leaves in its folder, naming the document it was drawn from (round 49 P4).
EXPORTED = ".exported"


def exported(targets: list[str], out: Path) -> Path:
    """`heimdall plot <target> -o DIR` (round 49 P4, design 23): the one target's document written into DIR, each
    member's and shard's products named by absolute path and its `complete` as its record says now, so DIR is drawn as
    a folder holding a plot.toml (plotdoc._folders: its working files under .cache/<A>/plots/elsewhere/) and nothing
    is written beside the target. DIR is new, empty, or one an earlier `-o` of the same document wrote (EXPORTED).
    The folder: DIR, to draw."""
    documents = plot_documents(targets)
    if len(documents) != 1:
        raise HeimdallError(f"-o draws one document, and {' '.join(targets)} names {len(documents)}",
                            hint="name one Run <A>/<E>/<R>, or one folder holding a plot.toml")
    source, out = documents[0].resolve(), out.expanduser().resolve()
    mark = out / EXPORTED
    if mark.is_file() and mark.read_text(encoding="utf-8").strip() != str(source):
        raise HeimdallError(f"{out} holds the drawing of {mark.read_text(encoding='utf-8').strip()}", hint="name another folder")
    if out.is_dir() and any(out.iterdir()) and not mark.is_file():
        raise HeimdallError(f"{out} is not empty, and no earlier `plot -o` wrote it", hint="name a new or empty folder")
    if out == source.parent:
        raise HeimdallError("-o names the document's own folder", hint="leave -o out to draw it there")
    data = tomllib.loads(source.read_text(encoding="utf-8"))
    _, _, members = plotdoc.load(source)
    drawn = {m.point.name: m for m in plot_data.drawable(members)[0]}
    drawn.update({s.point.name: s for m in members for s in plot_data.drawable(m.shards)[0]})

    def absolute(name: str, entry: dict) -> None:
        for key in ("yoda", "yodas"):
            if key in entry:
                named = entry[key] if isinstance(entry[key], list) else [entry[key]]
                said = [str(p if Path(p).is_absolute() else source.parent / p) for p in named]
                entry[key] = said if key == "yodas" else said[0]
        entry["complete"] = name in drawn
        if name in drawn:
            entry["identity"] = drawn[name].recorded or entry.get("identity", "")
    for name, entry in data.get("members", {}).items():
        absolute(name, entry)
        for tag, shard in (entry.get("shards") or {}).items():
            absolute(f"{name}/shards/{tag}", shard)
    out.mkdir(parents=True, exist_ok=True)
    (out / plotdoc.FILE).write_text(plotdoc.dumps(data), encoding="utf-8")
    mark.write_text(f"{source}\n", encoding="utf-8")
    return out


def plot_targets(args) -> list[Path]:
    """The plot documents a `heimdall plot` draws, or a `heimdall u-res stats` measures: those its targets name (with --plan,
    those there already: a missing one is said, not written)."""
    return plot_documents(args.targets, plan=bool(getattr(args, "plan", False)))


def plot_configured(args) -> list[Path]:
    """A plot job's configuration (doc:run-flow), in the command typed: each document loaded and checked as its drawing
    checks it (its [plot], its figures, its texts) and its lock tried and let go, so a refusal comes before any worker
    starts. The documents."""
    targets = plot_targets(args)
    for target in targets:
        doc, configuration, members = plotdoc.load(target)
        if document_stages(args) == {"stats"}:
            if doc.plot:
                plot_checks.validate(doc)
                plot_checks.check_figures(doc, configuration)
        else:
            doc = _narrowed(args, doc, target)
            if not doc.plot:
                raise HeimdallError(f"{target} has no [plot] table", hint=NO_PLOT)
            plot_checks.validate(doc)
            plot_checks.check_figures(doc, configuration)
            plot_checks.check_texts(doc, members)
        with drawing(target):                               # being drawn now: refused here, not in the worker
            pass
    return targets


#: A document with no [plot]: the way on.
NO_PLOT = "its config had none when it ran: add [plot] there and take it with --with <config> --keep style, or edit [plot] here"


def _narrowed(args, doc, target: Path):
    """A document as this drawing draws it: --with's style (unless --keep style wrote it), --sets' sets (`points=SEL`,
    last, a set of those points in SEL's order, V159)."""
    if getattr(args, "with_file", None) and "style" not in kept_words(args):    # plot's --with; stats has none
        new = plotdoc.restyled(target, args.with_file)
        if new.left:
            raise HeimdallError(f"--with {args.with_file}: {new.left}", where=str(target))
        doc.plot, doc.stats = dict(new.plot), dict(new.stats)
        if new.ranking is not None:
            doc.ranking = dict(new.ranking)
    if args.draw_sets and doc.plot:            # V167: these sets of the document's
        named, _, selection = args.draw_sets.partition("points=")
        drawn = [s.strip() for s in named.split(",") if s.strip()]
        if _ or selection:                                       # V159: a set of these points, from the command line
            picked = [int(x) if x.strip().isdigit() else x.strip() for x in selection.split(",") if x.strip()]
            if not picked:
                raise HeimdallError("--sets points=SEL names no point", hint="--sets points=3,1")
            doc.plot = {**doc.plot, "sets": {**(doc.plot.get("sets") or {}), "points": {"points": picked}}}
            drawn.append("points")
        doc.plot = {**doc.plot, "draw": drawn}
    return doc


def picked_members(args, doc, members: list) -> list:
    """`plot --points SEL`: the members every set draws, those SEL names (sweep_sets.chosen_points, in point order); all
    without it. A selector that names none is refused."""
    if not getattr(args, "points", None):             # plot's --points; stats has none
        return members
    from .sweep_sets import chosen_points
    picked: list = []
    for selector in (x.strip() for x in args.points.split(",") if x.strip()):
        for m in chosen_points(doc, members, int(selector) if selector.isdigit() else selector, "--points"):
            if m not in picked:
                picked.append(m)
    return [m for m in members if m in picked]


def plot_fields(args, targets: list[Path], *, log: str | None) -> dict:
    """A plot or stats job's entry (runs.begin): `kind` its command, at `stage` "plotting" or "measuring", named by what
    it draws."""
    shown = [shown_target(t) for t in targets]
    named = shown[0] if len(shown) == 1 else os.path.commonpath(shown) or ", ".join(shown)
    work = paths.find_work()
    measuring = document_stages(args) == {"stats"}
    return {"kind": args.command, "stage": "measuring" if measuring else "plotting", "config": named, "run": Path(named).name, "configurations": [],
            "argv": args.argv, "work": str(work) if work else None,
            "checkout": str(paths.heimdall_root()), "detached": True, "log": log}


def plot_job(args, targets: list[Path], *, attach: bool) -> int:
    """`heimdall plot` on a terminal, or with --detach: configured here, then a worker of its own (this command again
    with --worker <id>), its entry begun here, its output in the registry's <id>.log. `attach`: followed here as heimdall
    watch does (`d` or Ctrl-C leaves it drawing, `s` stops it); else left once its worker has taken its entry over."""
    run_id = runs.given_id()                                # heimdall runs --again's new run
    log = runs.log_file(run_id)
    fields = plot_fields(args, targets, log=str(log))
    runs.begin(run_id, fields)
    proc = runs.spawn(list(args.argv), run_id, log)
    what = f"plot {fields['config']}"
    if not attach:
        failed = session_queue.begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid, queued=False)
        if failed is not None:
            return failed
        print(f"drawing in the background: {fields['config']} (pid {proc.pid}, {run_id})")
        session_queue.say_left(proc, log, what)
        return 0
    outcome, code = session_queue.follow_worker(proc, run_id, log, what, args.plain, drawing_only=True)
    if outcome == "ended":
        session_queue.never_began(run_id, proc, code)
    return code


def plot_worker(args, worker: str) -> int:
    """A plot job's own process: its entry taken over, its drawing on a bus a watcher and the run log hear (a stage a
    section, its steps rows), its end in its entry. Stopped (Ctrl-C, heimdall runs -s, SIGTERM), it ends after the batch it
    is in and names the sets it cleared and did not finish, and the command that draws them."""
    session_queue.worker_signals()
    targets = plot_targets(args)
    opened = runs.log_of(worker)
    fields = plot_fields(args, targets, log=str(opened) if opened else None)
    entry = runs.take_over(worker, fields)
    bus = Bus()
    hub = Hub({"config": fields["config"], "run": fields["run"], "configurations": [], "id": entry, "log": fields["log"],
               "work": fields["work"], "detached": True, "kind": "plot"})
    recorder = runs_recorder.Recorder(entry)
    shown = view(True, every=paths.log_settings()["worker_every"])      # its log: plain, one block a stage
    bus.subscribe(shown)
    bus.subscribe(hub)
    hub.tell = bus.say
    recording = Writer(recorder, "recorder")              # K4: the registry's writes off the emitting thread
    bus.subscribe(recording)
    voices: dict[Path, progress.Reporter] = {}

    def voice(target: Path) -> progress.Reporter:
        voices[target] = progress.Reporter(bus=bus, of=shown_target(target))
        return voices[target]

    code, crashed = 2, None
    try:
        try:
            code = stats_here(args, bus.say, voice) if document_stages(args) == {"stats"} else plot_here(args, bus.say, voice)
        except HeimdallError as error:
            bus.say(error.render())
            raise
        except KeyboardInterrupt:
            code = 6
            half = sorted({f"{shown_target(t)}{'/' + s if s else ''}" for t, v in voices.items() for s in v.cleared})
            again = f"{groups.spelled(args.command)} {fields['config']}" + (f" --stages {args.stages}" if args.stages else "")
            bus.say("stopped: " + (f"half drawn, their folders cleared: {', '.join(half)}; " if half else "")
                    + f"{again} draws them again")
            raise
        except Exception as error:
            crashed = f"the runner failed: {type(error).__name__}: {error}"
            bus.say(crashed + (f" (its log: {fields['log']})" if fields["log"] else ""))
            raise
        return code
    finally:
        bus.unsubscribe(shown)
        shown.end()
        recording.close()                                   # every event drained first
        runs.finish(entry, code, crashed, stage=None, step=None)
        hub.close()


def plot_here(args, say, voice) -> int:
    """The drawing itself, of each document named, then the compare figures of them all, each once: `say` its lines,
    `voice(target)` a document's stages (a Reporter)."""
    failed = False
    drawn: list = []
    targets = plot_targets(args)
    for number, target in enumerate(targets, 1):
        doc, configuration, members = plotdoc.load(target)
        for shadowed, by in list(doc.source.get("shadowed", {}).items())[:1]:   # V169: a point two Runs have
            say(f"plot: {len(doc.source['shadowed'])} point(s) two Runs have are drawn from the later "
                f"({shadowed} as {by}, …): [from].prefer = \"all\" keeps both")
        if len(targets) > 1:
            say(("\n" if number > 1 else "") + f"run {number:02d} - {configuration.title or configuration.folder} -")
        doc = _narrowed(args, doc, target)
        members = picked_members(args, doc, members)
        if not doc.plot:
            raise HeimdallError(f"{target} has no [plot] table", hint=NO_PLOT)
        plot_checks.validate(doc)
        plot_checks.check_figures(doc, configuration)
        if args.plan:                    # V163: the sets' batches, nothing drawn
            say("\n".join(plot.plan_lines(doc, configuration, members)))
            continue
        plot_checks.check_texts(doc, members)
        names = document_stages(args)
        failed = on_document(doc, target, configuration, members, voice(target), names,
                             narrowed=narrowed_by(args), force=args.restat, redraw=getattr(args, "redraw", False)) or failed
        if "plot" in names:
            drawn.append((doc, target, configuration, members))
        if "stats" not in names:
            stats_age(target.parent, say)
    if drawn and stagesmod.draw_compares(drawn, voice(drawn[-1][1])):
        failed = True
    return 1 if failed else 0


def document_stages(args) -> frozenset[str]:
    """The stages of a plot document a `heimdall plot` or `stats` runs: `--stages`'s, else the command's own one. A
    stage a plot document has not, or --restat or --redraw with no stats among them, is refused."""
    given = args.stages
    names = session_plan.stage_list(given) if given is not None else frozenset([args.command])
    for stage in sorted(names - set(stagesmod.DOCUMENT_STAGES)):
        raise HeimdallError(f"--stages: {stage} is not a stage of a plot document: plot, stats and report are",
                            hint=f"heimdall run <A>/<E> --stages {stage} runs it")
    if getattr(args, "restat", False) and "stats" not in names:     # plot's and stats' --restat; report has none
        raise HeimdallError("--restat measures again, and this job's stages have no stats",
                            hint=f"{groups.spelled(args.command)} … --stages {','.join(s for s in stagesmod.STAGES if s in names | {'stats'})} --restat")
    if getattr(args, "redraw", False) and "stats" not in names:
        raise HeimdallError("--redraw draws stats' drawings again, and this job's stages have no stats",
                            hint=f"{groups.spelled(args.command)} … --stages {','.join(s for s in stagesmod.STAGES if s in names | {'stats'})} --redraw")
    return names


def stats_age(run: Path, say) -> None:
    """After a drawing without the stats stage: how old each set's numbers are, from its statistics.csv (one set: no
    name)."""
    from stats import folders as stat_folders

    from .rankcmd import older_line
    tables = []
    shown = run.relative_to(results_root()) if run.is_relative_to(results_root()) else run
    for set_, table in stat_folders.tables(run / "statistics"):
        if (found := statstable.format_of(table)) < statstable.FORMAT:   # V555: skipped until the stage removes it
            say(f"stats: {older_line(str(shown), table, found)}")
        elif stat_folders.before(table):                                 # round 53: moved by the next stats
            say(f"stats: {stat_folders.before_line(str(shown), set_)}")
        else:
            tables.append((set_, table))
    if not tables:
        say("stats: none measured yet")
    for set_, table in tables:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(table.stat().st_mtime))
        say(f"stats: {set_ + ': ' if len(tables) > 1 else ''}kept as measured {when} (heimdall u-res stats measures again)")


def cmd_stats(args) -> int:
    """`heimdall u-res stats AE|AER… [--sets S] [--restat] [--plan] [--detach]` (doc:plots-statistics): the stats stage of
    each plot document named (plot_documents), drawing no page. On a terminal, or with --detach, a job of its own."""
    worker = args.worker
    if args.detach and not worker and args.plan:
        raise HeimdallError("--detach starts a measuring in the background, and --plan measures nothing", hint="leave --detach out")
    if worker:
        return plot_worker(args, worker)
    if not args.plan:                                       # a measuring writes results/: refused under the floor (V443)
        paths.check_free([results_root()], "a measuring")
    if not args.plan and (args.detach or session_queue.live(args)):
        return plot_job(args, plot_configured(args), attach=not args.detach)
    return stats_here(args, print, lambda target: progress.Reporter(print, stage="measuring"))


def stats_here(args, say, voice, force: bool | None = None) -> int:
    """The measuring itself, of each document named: `say` its lines, `voice(target)` a document's stages (a Reporter).
    `force`: every set measured, unchanged or not (--restat by default)."""
    targets = plot_targets(args)
    picked = [s.strip() for s in args.draw_sets.split(",") if s.strip()] if args.draw_sets else None
    force = args.restat if force is None else force
    failed = 0
    for target in targets:
        doc, configuration, members = plotdoc.load(target)
        if len(targets) > 1:
            say(f"{shown_target(target)}:")
        if not doc.plot:
            say(f"stats: {target} has no [plot]: no pages to measure")
            continue
        plot_checks.validate(doc)
        plot_checks.check_figures(doc, configuration)
        if args.plan:
            say("\n".join(measure.plan_lines(doc, configuration, members, picked, force, document=target,
                                             redraw=getattr(args, "redraw", False))))
            continue
        failed += on_document(doc, target, configuration, members, voice(target), {"stats"}, picked=picked, force=force,
                              redraw=getattr(args, "redraw", False))
    return 1 if failed else 0


def cmd_diff(args) -> int:
    """`heimdall u-rec diff RUN RUN [--points SEL] [--full] [--json]`: see diffcmd."""
    from . import diffcmd
    return diffcmd.run(args)


def cmd_rank(args) -> int:
    """`heimdall u-res rank AE|AER [--sets S] [--by QUANTITIES] [--baseline q=tag] [--trim ALPHA] [--head-to-head PAGE|all]
    [--detail] [--method] [--json]`: the leaderboard, marginals and baselines read from the statistics already measured; see
    rankcmd."""
    from . import rankcmd
    return rankcmd.run(args)


#: What `plot`, `stats` and `report` take (G3): a Run, an errand's Runs, the errand's own document, or a folder.
TARGETS = "<A>/<E>/<R>, <A>/<E> or <A>/<E>/across"


def plot_documents(targets: list[str], *, plan: bool = False) -> list[Path]:
    """The plot documents the targets name, in order, each once. A target is an AER `<A>/<E>/<R>` (that Run's
    results/<A>/<E>/<R>/plot.toml, written from its snapshot when it has none), an AE `<A>/<E>` (each of its Runs', in
    serial order), `<A>/<E>/across` (the errand's own, results/<A>/<E>/plot.toml, written from its [plot.across] when
    there is none), or a folder holding a plot.toml (`./…`, `/…`), a path into records/ or results/ too. `plan`
    (--plan): a document not there is said as one it would write, and left out; nothing is written."""
    out: list[Path] = []
    for given in targets:
        out += [d for d in _documents_named(given, plan) if d is not None and d not in out]
    return out


def _documents_named(given: str, plan: bool = False) -> list[Path | None]:
    name = given.rstrip("/")
    if readable(name):
        raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}",
                            hint=f"heimdall u-res overlay {given} … draws files together")
    if Path(name).name == plotdoc.FILE and not Path(name).expanduser().is_file():
        name = _run_of_document(given, Path(name).expanduser().parent)   # a document not there: its Run, said as one
    elif name.startswith((".", "/", "~")) or Path(name).expanduser().is_absolute():
        found = plotdoc.find(name)
        if found is not None:
            return [found]
        record_ = record_snapshot.record_of(name)
        if record_ is None:
            raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}, or a folder holding a {plotdoc.FILE}")
        name = str(record_.relative_to(records_root()))
    parts = name.split("/")
    if len(parts) == 3 and parts[2] == plotdoc.ACROSS:
        return [_across_document("/".join(parts[:2]), plan)]
    if len(parts) == 3 and all(parts):
        return [_run_document(name, plan)]
    if len(parts) == 2 and all(parts):
        runs_ = _runs_of(name)
        if not runs_:
            raise HeimdallError(f"{name} has no Runs under results/", hint=f"heimdall run {name} makes one")
        return [_run_document(f"{name}/{r}", plan) for r in runs_]
    raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}")


def _runs_of(ae: str) -> list[str]:
    """The Runs of an errand <A>/<E>: its folders with a plot document or a snapshot, in serial order."""
    return sorted({p.parent.name for p in (results_root() / ae).glob(f"*/{plotdoc.FILE}")}
                  | {p.parent.parent.name for p in (records_root() / ae).glob(f"*/config/{record_snapshot.SNAPSHOT}")})


def _run_of_document(given: str, folder: Path) -> str:
    """The Run <A>/<E>/<R> a plot.toml path names that is not there, by its folder under results/ or records/."""
    resolved = folder.resolve()
    for root in (results_root().resolve(), records_root().resolve()):
        if resolved.is_relative_to(root) and len(resolved.relative_to(root).parts) == 3:
            return str(resolved.relative_to(root))
    raise HeimdallError(f"{given} is not there, and not a Run's: a Run's is results/<A>/<E>/<R>/{plotdoc.FILE}")


def _no_run(aer: str) -> HeimdallError:
    """A three-part name that is no Run: said so, with the Runs of its errand nearest it."""
    ae, run = aer.rsplit("/", 1)
    runs_ = _runs_of(ae)
    near = difflib.get_close_matches(run, runs_, n=3, cutoff=0.6)          # by the Run's own name: <A>/<E> is shared
    hint = ("did you mean " + " or ".join(f"'{ae}/{r}'" for r in near) + "?" if near else
            f"its Runs: {', '.join(f'{ae}/{r}' for r in runs_)}" if runs_ else f"heimdall utils ls {ae}")
    return HeimdallError(f"no Run {aer}", where=f"records/{aer}/", hint=hint)


def _run_document(aer: str, plan: bool = False) -> Path | None:
    """An AER's plot document, written from the Run's snapshot when it has none (`plan`: said, not written: None)."""
    target = results_root() / aer / plotdoc.FILE
    if target.is_file():
        return target
    folder = records_root() / aer
    if not folder.is_dir() and not target.parent.is_dir():
        raise _no_run(aer)
    record_snapshot.record_of(aer)                                   # a Run with no snapshot is refused, with the way on
    if plan:
        print(f"plot: would write {target} and its report.toml, from its snapshot and its points.json: "
              f"--plan plans its sets once it is written (heimdall plot {aer})", file=sys.stderr)
        return None
    errand, configuration = _record_config(folder)
    target, _ = write_documents(errand, configuration, plot_data.recorded(errand, configuration))
    print(f"plot: wrote {target}, from its snapshot and its points.json", file=sys.stderr)
    return target


def _across_document(ae: str, plan: bool = False) -> Path | None:
    """An errand's own document, results/<A>/<E>/plot.toml (V169), written from its errand file's [plot.across] when it
    has none (`plan`: said, not written: None)."""
    target = plotdoc.across_path(*ae.split("/"))
    if target.is_file():
        return target
    errand = configmod.load(ae)
    if plan and (errand.plot or {}).get(plotdoc.ACROSS):
        print(f"plot: would write {target}, from {ae}'s [plot.across]: --plan plans its sets once it is written "
              f"(heimdall plot {ae}/{plotdoc.ACROSS})", file=sys.stderr)
        return None
    target, written = (None, False) if plan else plotdoc.write_across(errand)
    if target is None:
        raise HeimdallError(f"{errand.path} has no [plot.across] sets: nothing to draw its Runs together",
                            hint="[plot.across.<set>] pages = { … }, curves = { \"@events\" = \"all\", … }: docs/stable/guide/plots-across.md")
    if written:
        print(f"plot: wrote {target}, from {ae}'s [plot.across]", file=sys.stderr)
    return target


def cmd_check(args) -> int:
    """`heimdall utils check [CONFIG…]` (V57): each config loaded, its [plot] validated and every configuration's
    points planned (the C-rules, paths, consumers, connections, cards), nothing run or written. 0 when
    all are well, 2 when any is not: for a pre-commit hook, or before a long sweep."""
    from .paths import configs_root
    names = list(args.configs) or house.config_names()     # a file with [run] too: it fails, saying what rewrites it
    importers = house.importers()                              # a shared file: checked through them
    failed = 0
    for name in names:
        try:
            sets = list(args.overrides)
            errand = configmod.load(name, sets=sets)
            heimdall_flags(configmod.heimdall_table(name, sets=sets), f"{errand.path}: [heimdall]")   # V188
            points = 0
            for key in errand.configurations:
                planned = session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)
                points += len(planned.every)
            print(f"ok    {name}: {len(errand.configurations)} configuration(s), {points} point(s)")
            for warning in [*tools_packages.meta_notes(errand), *house.unused_tools(errand), *tex_notes(errand)]:   # said, never failed
                print(f"      warning: {warning}")
        except HeimdallError as error:
            if importers.get(name) and not args.configs and not _has_configurations(name):
                print(f"ok    {name}: shared, imported by {', '.join(importers[name])} (checked through them)")
                continue
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
    from . import report_sources
    for name in (report_sources.recipes() if not args.configs else ()) or ():   # V207: a report's recipe, its keys
        try:
            recipe = report_sources.load_recipe(configs_root() / name)
            print(f"ok    {name}: a report, {len(recipe.get('section', []))} section(s)")
        except HeimdallError as error:
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
    return 2 if failed else 0


def tex_notes(errand) -> list[str]:
    """The summary's TeX (round 43 P4.5, V598): where the errand's summary is a PDF too ([stats] formats), what its
    engine ([stats.summary.layout] engine) lacks here, said and never failed: the summary is its web page alone."""
    from documents import build, typeset
    if "pdf" not in _formats(errand):
        return []
    engine = build.build("summary", (errand.stats or {}).get("summary")).layout["engine"]
    lacking = typeset.missing(engine)
    if not lacking:
        return []
    return [f"its summary.pdf is typeset by latexmk with {engine}, which lacks {', '.join(lacking[:4])}"
            f"{' …' if len(lacking) > 4 else ''} here: summary.html alone (heimdall u-env stack doctor says what is missing)"]


def _formats(errand) -> list[str]:
    from .plot_style import stats_formats
    return stats_formats(errand)


def _has_configurations(name: str) -> bool:
    """An errand file with configurations of its own is a study, checked on its own even when imported; one
    without (a shared file of tools and quantities) is checked through the files that import it."""
    try:
        data = tomllib.loads(configmod.config_file(name).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, HeimdallError):
        return True
    return bool(data.get("cfgs") or (data.get("errand") or data.get("run") or {}).get("cfgs"))   # an old file: its refusal said


def _record_config(folder: Path):
    """A record's errand and configuration, from its snapshot (read as configs/ is); its serial the folder's own."""
    snap = record_snapshot.read_snapshot(folder)
    key = snap["configuration"]
    with paths.configs_at(folder / "config"):                          # V179: read for its configuration
        errand = configmod.load(snap["config"], sets=list(snap.get("sets", [])), configuration=key)
    configuration = errand.pick(key)
    head = folder.name.split("_", 1)[0]
    if head.isdigit():                                      # a serial is location only: the folder's own
        configuration.serial = int(head)
    if tools_point.run_folders(errand, configuration).record.resolve() != folder.resolve():
        raise HeimdallError(f"{folder} is not where its config runs '{key}' ({tools_point.run_folders(errand, configuration).record})",
                       hint="the record's config has moved or been renamed: write its plot.toml by hand, or rerun it")
    return errand, configuration
