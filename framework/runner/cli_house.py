"""The house commands' handlers (rank 5): `heimdall status`, `show`, `log`, `mark`, `clean`, `library`, `reproduce`, `ls`
and `explain`, each printing what its house module reads."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import fileio, house, house_clean, house_explain, house_render, house_status, library, paths, progress, record, session_plan
from . import config as configmod
from .cli_runs import compact_line
from .errors import HeimdallError
from .paths import cache_root, records_root, results_root
from .request import RunRequest
from .watch import PlainView, show


def cmd_log(args) -> int:
    """`heimdall log RECORD[/POINT[/TOOL]] [--run N] [--full] [--attempt N]` (V202): a record's own account, its run.jsonl
    (its last run; --run N, the Nth before it, from log/), as the plain view prints it; a point's attempts and its tools' digests (--full: their whole
    logs; --attempt N: an earlier attempt's, from its history/); a tool's log."""
    record_dir, point, tag = house_status.log_target(args.target)
    if point is None:
        if args.full or args.attempt is not None:
            raise HeimdallError("--full and --attempt are a point's: name one", hint=f"heimdall log {args.target}/<point>")
        path = record_dir / "run.jsonl"
        if (back := getattr(args, "run", None)) is not None:       # log's --run; show has none
            from .events import kept_runs
            kept = kept_runs(path)
            if back < 1 or back > len(kept):
                raise HeimdallError(f"no run {back} before the last: {len(kept)} kept", where=str(record_dir / "log"),
                                    hint=f"[run] log.runs keeps {paths.log_settings()['runs']} runs, the last counted"
                                         + (f"; --run 1 to {len(kept)}" if kept else ""))
            path = kept[-back]
        if not path.is_file():
            raise HeimdallError("this record has no run.jsonl: it ran before Runs kept their own log", where=str(record_dir),
                           hint=f"heimdall log {args.target}/<point> shows a point's attempts and logs")
        events, unread = fileio.read_lines(path)
        shown = PlainView(stream=sys.stdout, every=float("inf"))
        if unread:
            shown.say(house_status.unread_note(unread, path.name))
        compacted = any(e.get("k") == "point" and "tools" in e for e in events)    # a clean run's (RunLog)
        told: list = []
        try:
            for event in events:
                if compacted and event.get("k") == "point":
                    shown.say(compact_line(event))
                elif compacted and event.get("k") == "run" and event.get("state") == "finished":
                    shown.say(f"{event.get('verdict', '')}")
                else:
                    show(shown, event, told)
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
    """`heimdall mark RECORD [NAME] [--clear]` (V223): a configuration folder's mark shown, set or removed, in its
    record (the source of truth) and its plot document's [source].mark."""
    target, path = args.target, Path(args.target).expanduser().resolve()
    if path.is_relative_to(results_root()) and len(rel := path.relative_to(results_root()).parts) > 3:
        target = str(results_root().joinpath(*rel[:3]))       # into the folder (its plot.toml, plots/): the folder
    folder, point, _ = house_status.log_target(target)
    if point is not None:
        raise HeimdallError(f"'{args.target}' names a point: a mark is a configuration folder's",
                            hint=f"heimdall mark {folder.relative_to(records_root())} [NAME]")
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
    is `heimdall stack status` (V78, V123)."""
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
    """`heimdall clean [CONFIG] [--plan] [--yes]` (V74): the output folders no plan uses, `.partial`
    leftovers and (with no config) unused run folders and prepare caches. It lists them first, and asks
    on a terminal (or needs --yes); results/ is never cleaned but for `.partial` leftovers."""
    if (going := house_status.runs_here(paths.work_root())):        # V182: this work dir's, this user's
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                       hint="clean when it has ended (heimdall runs lists it, heimdall watch shows it)")
    names = [args.config] if args.config else house.config_names()
    planned, failed = _planned_all(names, sets=args.overrides)
    if failed and not args.config:
        for line in failed:
            print(f"not planned: {line}")
        raise HeimdallError("every config must plan before a whole clean: one that does not might own what would go",
                       hint="fix it, or clean one config: heimdall clean CONFIG")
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
    """`heimdall library list | verify | prune | adopt` (points-library P5): `library.list_lines`, `verify`, `prune` and `adopt`. `prune`
    and `adopt` change nothing without `--yes`; `verify` and `list` read only. `adopt` and a real prune wait while a job of
    the work dir goes."""
    from .paths import work_root
    if args.yes and args.plan:
        raise HeimdallError("--yes and --plan: one or the other")
    if args.json and args.action != "list":
        raise HeimdallError("--json is list's", hint="heimdall library list --json")
    if args.action in ("list", "verify") and (args.yes or args.duplicates):
        raise HeimdallError(f"--yes and --duplicates are prune's and adopt's, not {args.action}'s")
    if args.action == "adopt":
        if not args.scope:
            raise HeimdallError("adopt names the Run: heimdall library adopt <A>/<E>/<R>", hint="heimdall runs lists them")
        if args.duplicates:
            raise HeimdallError("--duplicates is prune's")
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


def cmd_reproduce(args) -> int:
    """`heimdall reproduce records/…/<point>/provenance.json` (V77): the point again, exactly as it ran,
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
    the same physics: a sharded Rivet's merge order and ROOT's write times are in the files."""
    import hashlib
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return "identical"
    try:
        if a.name.endswith((".yoda", ".yoda.gz")):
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
