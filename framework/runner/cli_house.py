"""The house commands' handlers (rank 5): `heimdall status`, `show`, `log`, `mark`, `clean`, `library`, `reproduce`, `ls`
and `explain`, each printing what its house module reads."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import fileio, formats, house, house_clean, house_explain, house_render, house_status, library, paths, progress, record, session_plan, site
from . import config as configmod
from .cli_runs import compact_line
from .errors import HeimdallError
from .paths import cache_root, records_root, results_root
from .request import RunRequest
from .watch import PlainView, show


def cmd_log(args) -> int:
    """`heimdall log RECORD[/POINT[/TOOL]] [--run N] [--full] [--attempt N]` (V202): a record's own account, its latest
    launch's jobs' (design 29; --run N, the Nth launch before it, then an older Run's run.jsonl and its log/), as the plain view prints it; a point's attempts and its tools' digests (--full: their whole
    logs; --attempt N: an earlier attempt's, from its history/); a tool's log."""
    from .cluster import submission_log
    if (slurm := submission_log(args.target)) is not None:    # a Slurm job's log, or a submission's logs
        if slurm.is_dir():
            for path in sorted(slurm.glob("*.log")):
                print(path)
            return 0
        sys.stdout.write(slurm.read_text(encoding="utf-8", errors="replace"))
        return 0
    record_dir, point, tag = house_status.log_target(args.target)
    if point is None:
        if args.full or args.attempt is not None:
            raise HeimdallError("--full and --attempt are a point's: name one", hint=f"heimdall log {args.target}/<point>")
        from .launch import accounts, events_of
        path, back, launches = record_dir / "run.jsonl", getattr(args, "run", None), accounts(record_dir)
        if launches and (back or 0) < len(launches):               # its launches: a run each, its jobs' accounts
            return _play_all([(f.parent.name, f) for f in events_of(launches[-1 - (back or 0)])])
        if back is not None:                                       # log's --run; show has none
            from .events import kept_runs
            kept, rest = kept_runs(path), back - len(launches)     # then an older Run's run.jsonl, and its log/
            if back < 1 or rest > len(kept) or (rest == 0 and not path.is_file()):
                raise HeimdallError(f"no run {back} before the last: {len(launches) + len(kept)} kept",
                                    where=str(record_dir / "launches"),
                                    hint=f"[run] log.runs keeps {paths.log_settings()['runs']} runs, the last counted")
            path = kept[-rest] if rest else path
        workers = [] if back is not None else _workers_logs(record_dir)   # a Slurm submission's (round 47 P4)
        if not path.is_file() and not workers:
            raise HeimdallError("this record has no run.jsonl: it ran before Runs kept their own log", where=str(record_dir),
                           hint=f"heimdall log {args.target}/<point> shows a point's attempts and logs")
        shown = PlainView(stream=sys.stdout, every=float("inf"))
        try:
            for file in [*workers, *([path] if path.is_file() else [])]:
                if workers:
                    shown.say(f"── {file.stem if file in workers else file.name} ──")
                _play(shown, file, run=file.stem if file in workers else None)
            shown.screen.drain(timeout=60.0)
        finally:
            shown.end()
        return 0
    if getattr(args, "run", None) is not None:                     # log's --run; show has none
        raise HeimdallError("--run is a record's: a point's attempts are --attempt N", hint=f"heimdall log {args.target} --attempt N")
    full = args.full or args.target.endswith(".full.log")              # a whole log named by its path
    for line in house_status.point_log(record_dir, point, tag, full=full, attempt=args.attempt):
        print(line)
    return 0


def _play_all(files: list[tuple[str, Path]]) -> int:
    """Accounts printed as the plain view prints them, each under its job's name, its events kept apart by it."""
    shown = PlainView(stream=sys.stdout, every=float("inf"))
    try:
        for name, file in files:
            shown.say(f"── {name} ──")
            _play(shown, file, run=name)
        shown.screen.drain(timeout=60.0)
    finally:
        shown.end()
    return 0


def _workers_logs(record_dir: Path) -> list[Path]:
    """The event files of the workers of a Run's latest Slurm submission, `launches/<stamp>/events/*.jsonl` (an older Run's cluster/) (round 47 P1):
    a worker's account, which the Run's run.jsonl (the finish job's) does not hold."""
    from .cluster import submissions_of
    from .cluster_watch import EVENTS
    folders = submissions_of(record_dir)
    return sorted((folders[-1] / EVENTS).glob("*.jsonl")) if folders else []


def _play(shown, path: Path, run: str | None = None) -> None:
    """A run log printed as the plain view prints it (a compacted one a line a point); `run`: its events' run, so the
    view keeps a worker's apart."""
    events, unread = fileio.read_lines(path)
    if unread:
        shown.say(house_status.unread_note(unread, path.name))
    compacted = any(e.get("k") == "point" and "tools" in e for e in events)    # a clean run's (RunLog)
    told: list = []
    for event in events:
        if run is not None:
            event["run"] = run
        if compacted and event.get("k") == "point":
            shown.say(compact_line(event))
        elif compacted and event.get("k") == "run" and event.get("state") == "finished":
            shown.say(f"{event.get('verdict', '')}")
        else:
            show(shown, event, told)


def cmd_show(args) -> int:
    """`heimdall show RECORD[/POINT[/TOOL]]` (names P2): the views of house_status.show_data, read-only; `--log`, `--full` and
    `--attempt` are `heimdall log`'s output."""
    if args.log or args.full or args.attempt is not None:
        return cmd_log(args)
    record_dir, point, tag = house_status.log_target(args.target)
    data = house_status.show_data(record_dir, point, tag, parts=args.parts)
    if args.json:
        print(json.dumps(data, indent=1, sort_keys=True))
    else:
        for line in house_status.show_lines(data):
            print(line)
    return 0


def cmd_mark(args) -> int:
    """`heimdall u-rec mark RECORD [NAME] [--clear]` (V223): a configuration folder's mark shown, set or removed, in its
    record (the source of truth) and its plot document's [source].mark."""
    target, path = args.target, Path(args.target).expanduser().resolve()
    if path.is_relative_to(results_root()) and len(rel := path.relative_to(results_root()).parts) > 3:
        target = str(results_root().joinpath(*rel[:3]))       # into the folder (its plot.toml, plots/): the folder
    folder, point, _ = house_status.log_target(target)
    if point is not None:
        raise HeimdallError(f"'{args.target}' names a point: a mark is a configuration folder's",
                            hint=f"heimdall u-rec mark {folder.relative_to(records_root())} [NAME]")
    for line in house.mark_lines(folder, args.words, args.clear):
        print(line)
    return 0


def _planned_all(names: list[str], configuration: str | None = None, sets=()) -> tuple[list, list[str]]:
    """Every configuration of these configs, planned as for a run (with its --set's): the plans, and
    what did not plan."""
    planned, failed = [], []
    for name in names:
        try:
            errand = configmod.load(name, sets=list(sets))
            for key in ([configuration] if configuration else list(errand.configurations)):
                planned.append(session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key))
        except HeimdallError as error:
            failed.append(f"{name}: {error.message}")
    return planned, failed


def cmd_status(args) -> int:
    """`heimdall status [CONFIG [CONFIGURATION]]` (V74): each configuration's points and stages. The loaded stack's
    is `heimdall u-env stack status` (V78, V123)."""
    names = [args.config] if args.config else house.config_names()
    planned, failed = _planned_all(names, args.configuration, args.overrides)
    if args.json:                                       # what failed to plan: on stderr, the JSON alone on stdout
        print(house_render.render(house_status.status_rows(planned, house_status.running_configs()), house_status.STATUS_COLUMNS, as_json=True))
    else:
        for line in house_status.status(planned, house_status.running_configs()):
            print(line)
    for line in failed:
        print(f"not planned: {line}", file=sys.stderr if args.json else sys.stdout)
    return 2 if failed else 0


def cmd_clean(args) -> int:
    """`heimdall u-rec clean [CONFIG] [--plan] [--yes]` (V74): the output folders no plan uses, `.partial`
    leftovers and (with no config) unused run folders and prepare caches. It lists them first, and asks
    on a terminal (or needs --yes); results/ is never cleaned but for `.partial` leftovers."""
    if (going := house_status.runs_here(paths.work_root())):        # V182: this work dir's, this user's
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                       hint="clean when it has ended (heimdall runs lists it, heimdall runs -w shows it)")
    names = [args.config] if args.config else house.config_names()
    planned, failed = _planned_all(names, sets=args.overrides)
    if failed and not args.config:
        for line in failed:
            print(f"not planned: {line}")
        raise HeimdallError("every config must plan before a whole clean: one that does not might own what would go",
                       hint="fix it, or clean one config: heimdall u-rec clean CONFIG")
    if failed:
        raise HeimdallError(failed[0])
    records = args.records
    targets, kept = house_clean.clean_targets(planned, everything=not args.config, records=records,
                                              report=progress.counted())
    for path in targets:
        print(f"remove  {path}")
    for path in kept:
        print(f"kept    {path}   (results are yours: remove by hand if you mean to)")
    for path in house_clean.older_drawings(planned):
        print(f"kept    {path}   (an older drawing's pages, read by nothing since round 24: remove by hand)")
    if not args.config and (older := [f for f in house_clean.older_serials(planned) if (f / "logs").is_dir()]):
        print(f"kept    logs of {len(older)} older Run(s) of planned configurations")
    if not targets:
        print("nothing to clean")
        return 0
    if args.plan:
        print(f"{len(targets)} to remove (--plan)")
        return 0
    from .paths import records_root
    gone = [t for t in targets if t.is_relative_to(records_root()) and "points" in t.relative_to(records_root()).parts[3:4]]
    if gone:                                  # records are precious: always asked for, by name
        if not sys.stdin.isatty():
            raise HeimdallError(f"{len(gone)} record folders to remove: not deleted", hint="run it on a terminal, which asks")
        if input(f"remove {len(gone)} record folders (their points' provenance and completion)? type 'records': ").strip() != "records":
            print("nothing removed")
            return 0
    elif not args.yes:
        if not sys.stdin.isatty():
            raise HeimdallError(f"{len(targets)} to remove: not deleted", hint="--yes to delete, --plan to only list")
        if input(f"remove these {len(targets)}? [y/N] ").strip().lower() not in ("y", "yes"):
            print("nothing removed")
            return 0
    freed = house_clean.remove(targets)
    print(f"removed {len(targets)}, {freed / 1e6:.1f} MB freed")
    return 0


def cmd_library(args) -> int:
    """`heimdall u-lib list | verify | prune | adopt` (points-library P5; V487): `library.list_lines`, `verify`, `prune` and
    `adopt`. `prune` and `adopt` change nothing without `--yes`; `verify` and `list` read only. `adopt` and a real prune
    wait while a job of the work dir goes."""
    from .paths import work_root
    args.action = args.command
    if args.yes and args.plan:
        raise HeimdallError("--yes and --plan: one or the other")
    if args.action in ("prune", "adopt") and args.yes and (going := house_status.runs_here(work_root())):
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                            hint="change the library when it has ended (heimdall runs lists it)")
    if args.action == "list" and args.json:
        print(house_render.render(library.list_rows(args.scope), library.LIST_COLUMNS, as_json=True))
        return 0
    if args.action == "list":
        lines = library.list_lines(args.scope)
    elif args.action == "verify":
        lines, problems = library.verify(args.scope, report=progress.counted())
        for line in lines:
            print(line)
        return 1 if problems else 0
    elif args.action == "prune":
        lines = library.prune(args.scope, yes=args.yes, duplicates=args.duplicates)
    else:
        from .plotdoc import rekey
        lines = library.adopt(args.scope, apply=args.yes, documents=rekey, report=progress.counted())
    for line in lines:
        print(line)
    return 0


def _ask(word: str, text: str, yes: bool, line_reader=None) -> bool:
    """Whether to go on: --yes, else the word typed (on a terminal; refused off one)."""
    if yes:
        return True
    if line_reader is None and not sys.stdin.isatty():
        raise HeimdallError(f"{text}: not done", hint="--yes to do it, --plan to only list")
    return (line_reader or input)(f"{text}? type {word}: ").strip() == word


def cmd_archive(args, line_reader=None) -> int:
    """`heimdall u-lib archive A [--plan] [--with-logs] [--keep] [--yes]` (V488): the assignment's records, results and
    reports, and a copy of its configs and modules, packed into archives/<A>-<date>.tar.gz and read back; then, unless
    --keep, what it packed cleared but configs and modules, and A's .cache/. Refused while a job of the work dir goes."""
    from . import archive
    work = paths.work_root()
    if (going := house_status.runs_here(work)):
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                            hint="archive it when it has ended (heimdall runs lists it)")
    planned = archive.plan(work, args.assignment, with_logs=args.with_logs)
    print(f"archive of {args.assignment}: {planned.path}")
    for name, folder in planned.taken.items():
        print(f"  {name:<8} {folder} ({paths.human_size(paths.disk_size(folder))})"
              + (" · a copy, kept" if name in archive.KEPT else ""))
    print(f"  {planned.files} files, {paths.human_size(planned.size)} before compression"
          + (f"; {len(planned.skipped)} left out (records' logs/, .partial)" if planned.skipped else ""))
    print("  then cleared: " + (", ".join(str(f) for f in planned.cleared) if not args.keep else "nothing (--keep)"))
    if args.plan:
        return 0
    paths.check_free([planned.path.parent], f"the archive of {args.assignment}")
    if not _ask("archive", f"pack {args.assignment}" + ("" if args.keep else " and clear what it packed"), args.yes, line_reader):
        print("cancelled: nothing written")
        return 0
    manifest = archive.pack(planned, heimdall=record.git_state(paths.heimdall_root()).get("revision", ""))
    wrong = archive.check(planned.path, manifest)
    if wrong:
        raise HeimdallError(f"{planned.path} does not read back whole: nothing cleared ({len(wrong)} differences: "
                            + "; ".join(wrong[:3]) + ")", hint="the archive is kept for a look; delete it and try again")
    print(f"written and read back: {planned.path} ({paths.human_size(planned.path.stat().st_size)}, "
          f"{len(manifest['files'])} files)")
    if args.keep:
        return 0
    freed = archive.clear(planned)
    print(f"cleared {len(planned.cleared)} folder(s): {paths.human_size(freed)} freed; "
          f"heimdall u-lib reinstate {planned.path.name} brings it back")
    return 0


def cmd_reinstate(args, line_reader=None) -> int:
    """`heimdall u-lib reinstate FILE [--into WORKDIR] [--plan] [--yes]` (V488): an archive unpacked into a work dir (this
    one by default) whose records/<A>/, results/<A>/ and reports/<A>/ hold nothing (no merging); configs/<A>/ and modules/<A>/ written where absent
    (else put aside in archives/, said). Every member checked before a byte is written."""
    from . import archive
    work = Path(args.into).resolve() if args.into else paths.work_root()
    if not paths.is_work(work):
        raise HeimdallError(f"{work} is no work dir", hint="heimdall utils setup makes one")
    path = Path(args.file)
    if not path.is_file() and (work / archive.FOLDER / args.file).is_file():
        path = work / archive.FOLDER / args.file
    if not path.is_file():
        raise HeimdallError(f"no archive {args.file}", hint=f"its path, or a name in {work / archive.FOLDER}")
    manifest = archive.read_manifest(path)
    assignment = manifest["assignment"]
    where = archive.roots(work)
    full = [str(where[n] / assignment) for n in ("records", "results", "reports") if (where[n] / assignment).exists()
            and any((where[n] / assignment).iterdir())]
    if full:
        raise HeimdallError(f"{assignment} is not empty in {work}: {', '.join(full)}",
                            hint=f"heimdall u-lib archive {assignment} there first, or reinstate into another work dir (--into)")
    if (going := house_status.runs_here(work)):
        raise HeimdallError(f"a job of {work} is going (pid {going[0].get('pid')})", hint="reinstate when it has ended")
    checked = archive.members(path, manifest)
    print(f"reinstate {assignment} from {path} into {work}: {len(manifest['files'])} files, written "
          f"{manifest.get('written', '?')} by Heimdall {manifest.get('heimdall') or '?'}")
    if args.plan:
        return 0
    if not _ask("reinstate", f"unpack {assignment} into {work}", args.yes, line_reader):
        print("cancelled: nothing written")
        return 0
    written, aside = archive.unpack(path, work, manifest, checked)
    print(f"written: {', '.join(f'{n}/{assignment}' for n in written)}")
    for name in aside:
        print(f"  {name}/{assignment} is there and differs: the archive's copy is in "
              f"{work / archive.FOLDER / (path.name.removesuffix('.tar.gz') + '.configs') / name / assignment}")
    if "modules" in written:
        print("  its module sources are back: heimdall utils build compiles them, then heimdall status says what is complete")
    return 0


def cmd_reproduce(args) -> int:
    """`heimdall u-rec reproduce records/…/<point>/provenance.json` (V77): the point again, exactly as it ran,
    into .cache/<A>/reproduce/<identity>/ (its own records/ and results/), never over the original; then
    each product compared with the original's. The setup must still be the one that ran (the identity
    the provenance records), else it says what changed (--why) and stops, unless --anyway. A random
    seed is the recorded one; any other seed follows from the identity, as it did."""
    path = Path(args.provenance)
    if path.is_dir():
        path = path / "provenance.json"
    try:
        record_ = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HeimdallError(f"cannot read {path}: {error}", hint="give a finished point's provenance.json")
    record.check_format(record_, path)
    from .paths import unportable
    config_file, key, name = unportable(record_["config_file"]), record_["configuration"], record_["point"]
    for line in record.revision_changes(record_.get("git", {})):    # the code may differ, though the setup does not
        print(f"warning: {line}", file=sys.stderr)
    given = list(record_.get("sets", []))                     # the -D overrides it ran with
    planned = session_plan.build_plans(RunRequest(config=config_file, overrides=tuple(given)), key)
    plan = next((p for p in planned.every if p.point.name == name), None)
    if plan is None:
        raise HeimdallError(f"configuration '{key}' has no point '{name}' any more", where=config_file)
    if plan.identity != record_["identity"]:
        print(f"the setup of {name} changed since it ran ({record_['identity'][:12]} → {plan.identity[:12]}):")
        for line in record.why(plan):
            print(f"  {line}")
        if not args.anyway:
            raise HeimdallError("not reproduced: this would be a different point", hint="--anyway runs today's setup with its seed")
    where = cache_root() / record_["project"] / "reproduce" / record_["identity"][:12]
    sets = []
    if planned.configuration.seed == "random":                      # in the file's own names
        sets = ["-D", f"cfgs.{key}.seed={record_['seed']}"]
    argv = [sys.executable, str(Path(__file__).resolve().parents[1] / "bin" / "run"), "run", config_file, key,
            "--points", name, "--rerun", *[x for item in given for x in ("-D", item)], *sets,
            *(["--plain"] if args.plain else [])]
    env = dict(os.environ, HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_RESULTS=str(where / "results"))
    print(f"reproducing {record_['run']} · {key} · {name} (seed {record_['seed']}) in {where}", flush=True)
    code = subprocess.run(argv, env=env).returncode
    if code != 0:
        return code
    original, again_ = plan.res, where / "results" / plan.res.relative_to(results_root())

    same = True
    for made in sorted(f for f in again_.rglob("*") if f.is_file() and not f.name.endswith(".json")):
        rel = made.relative_to(again_)
        before = original / rel
        verdict = same_contents(before, made) if before.is_file() else "missing in the original"
        same = same and verdict in ("identical", "the same values")
        print(f"  {rel}: {verdict}")
    return 0 if same else 1


def same_contents(a: Path, b: Path) -> str:
    """Two products compared by what they hold (V77): a YODA file object by object (values and errors),
    a ROOT file histogram by histogram (uproot), anything else byte for byte. Bytes alone differ for
    the same physics: a copied Rivet's merge order and ROOT's write times are in the files."""
    import hashlib
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return "identical"
    try:
        if formats.is_yoda(a):
            import yoda

            def table(path):
                out = {}
                for key, obj in yoda.read(str(path)).items():
                    vals = [obj.vals()] if hasattr(obj, "vals") else []
                    errs = [obj.errs()] if hasattr(obj, "errs") else []
                    out[key] = (obj.type(), repr(vals), repr(errs))
                return out
            return "the same values" if table(a) == table(b) else "differs"
        if a.suffix == ".root":
            import numpy as np
            import uproot

            def histograms(path):
                with uproot.open(path) as file:
                    return {k: np.asarray(file[k].values()).tolist() for k in file.keys(cycle=False)
                            if hasattr(file[k], "values") and callable(getattr(file[k], "values"))}
            return "the same values" if histograms(a) == histograms(b) else "differs"
    except ImportError:
        return "differs in bytes (not read: no yoda/uproot)"
    return "differs"


def cmd_ls(args) -> int:
    if args.json:
        print(house_render.render(house.ls_rows(args.assignment), house.LS_COLUMNS, as_json=True))
        return 0
    for line in house.ls(args.assignment):
        print(line)
    return 0


def cmd_explain(args) -> int:
    for line in house_explain.explain(args.key):
        print(line)
    return 0


def cmd_site(args) -> int:
    """`heimdall site init|send|do <site>`: the twin made and sent to, sent to, or a command run in it."""
    s = site.site(args.site)
    if args.action == "do":
        return site.twin_command(s, args.rest[1:] if args.rest[:1] == ["--"] else args.rest, args.profile)
    if args.rest:
        raise HeimdallError(f"site {args.action} takes no command", hint=f"heimdall site do {args.site} -- <command>")
    if args.action == "init":
        site.init(s, args.profile)
    else:
        site.send(s, *site.connect(s, args.profile), overwrite=args.overwrite)
    return 0


def cmd_retrieve(args) -> int:
    return site.retrieve(site.site(args.site), args.target, args.profile, library=args.library, logs=args.logs,
                         plan=args.plan, yes=args.yes)


def cmd_unify(args) -> int:
    site.unify(args.site, args.run, args.as_)
    return 0


def cmd_sites(args) -> int:
    """`heimdall utils sites [<site>]`: each of a site's profiles tried, or every site's. With --probe (round 47 P0, once
    heimdall run --with slurm --probe): a node of this login node's Slurm probed, or of SITE's, in its twin over ssh."""
    if args.probe_wait is not None and not args.probe:
        raise HeimdallError("--probe-wait goes with --probe", hint="heimdall utils sites --probe --probe-wait MIN")
    if args.probe and args.site:
        wait = ["--probe-wait", f"{args.probe_wait:g}"] if args.probe_wait is not None else []
        return site.twin_command(site.site(args.site), ["utils", "sites", "--probe", *wait], args.profile)
    if args.probe:
        from . import cluster_probe
        from .paths import work_root
        return cluster_probe.probe(work_root(), wait=15 if args.probe_wait is None else args.probe_wait)
    names = [args.site] if args.site else list(site.sites_settings()[1])
    if not names:
        raise HeimdallError("this machine knows no site", hint='[sites.<name>] ssh = ["<Host>"] in machine.toml')
    return max(site.profiles(site.site(name, twin=False)) for name in names)
