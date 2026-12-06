"""`heimdall` (rank 5): `HANDLERS` and `_main`, the order of events before a command's handler; `heimdall run` and
`run --with slurm`, handed to `session` or `cluster`; and the small commands (`help`, `setup`, `stack`, `tools`, `where`, …).

doc:everyday. The parser is `cli_parse`'s; the drawing commands are `cli_plot`'s, a job's `cli_runs`', and the house
commands' `cli_house`'s. `heimdall utils build` is handled by the shell dispatcher
(framework/bin/heimdall), which runs make.

Exit codes: 0 every point done (or skipped), 1 a point failed, 2 a config error before anything ran,
6 stopped or paused by the user. Under [errand].sweep_runs (V38), several runs one after another: 6 if one was
stopped or paused, else 1 if any failed (or could not be planned at its turn), else 0.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import os
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from . import (
    cluster as clustermod, config as configmod, configure as configuremod, doctor as doctormod, paths, runs,
    plot_figures, serials, setup as setupmod, statstable)
from . import cluster_probe, groups, house_render, house_status, record_snapshot, site, tools_packages
from .config_imports import run_name
from .errors import HeimdallError, did_you_mean
from .request import RunRequest
from . import session, session_plan
from .paths import find_work, records_root
from .cli_parse import KEEPS, PASSED_ON, _described, config_flags, parse, parser
from .cli_plot import cmd_check, cmd_diff, cmd_overlay, cmd_plot, cmd_rank, cmd_report, cmd_stats, kept_words
from .cli_runs import cmd_runs, cmd_stop, cmd_watch
from .cli_house import (
    cmd_archive, cmd_clean, cmd_explain, cmd_library, cmd_log, cmd_ls, cmd_mark, cmd_reinstate, cmd_reproduce,
    cmd_retrieve, cmd_show, cmd_site, cmd_sites, cmd_status, cmd_unify)


def _ask_keep(args) -> None:
    """The command's keep words (--keep, --logs, --journal), for this process (paths.keep; V149). A word its command
    does not take is refused, naming the commands that do; style is plot's alone, never a run's keep."""
    owned = KEEPS.get(args.command, ())                # a command that keeps nothing asks for nothing
    words = sorted(kept_words(args)) if owned else []
    if words:
        for word in words:
            if word not in KEEPS[args.command] and word in {w for ws in KEEPS.values() for w in ws}:
                owners = [c for c, ws in KEEPS.items() if word in ws]
                raise HeimdallError(f"--keep {word} is {' and '.join(owners)}'s", hint=f"--keep takes, on {args.command}: "
                                    + ", ".join(KEEPS[args.command]))
    run = args.command == "run"                        # --logs and --journal: run's shorthands
    paths.ask_keep([w for w in words if w != "style"] + ["logs"] * bool(run and args.logs) + ["journal"] * bool(run and args.journal))


def opened(args, *, as_configured: bool = False) -> Path | None:
    """A record named where a config goes (V158): `heimdall run|plot|status <A>/<E>/<R>`, or a path into
    records/ or results/. Its snapshot is read: its config, its configuration, its -D overrides (yours after
    them), with configs/ at records/<A>/<E>/<R>/config/ for the command, so its imports and cards are the ones it
    ran with; `--as-configured` (a cluster job's) plans into that Run as a worker does (`args.into`, build_plans).
    Returns the record, or None for a config."""
    found = record_snapshot.record_of(args.config)
    if found is None:
        if as_configured:
            raise HeimdallError("--as-configured runs a Run as configuration recorded it: name the Run, <A>/<E>/<R>")
        return None
    snap = record_snapshot.read_snapshot(found)
    if as_configured:                             # a cluster job: into this Run, each point as its point.toml says
        args.into = found
    rel = found.relative_to(records_root())
    if args.configuration and args.configuration != snap["configuration"]:
        raise HeimdallError(f"the record {rel} is configuration '{snap['configuration']}', not '{args.configuration}'",
                       hint=f"leave the configuration out: {groups.spelled(args.command)} {rel}")
    os.environ[paths.CONFIGS_VAR] = str(found / "config")
    args.config, args.configuration = snap["config"], snap["configuration"]
    args.overrides = [*snap.get("sets", []), *args.overrides]
    args.record = found
    print(f"record {rel}: {snap['config']} · {snap['configuration']} as it ran ({found / 'config'})", file=sys.stderr)
    return found


def _on_site(args) -> int:
    """`heimdall run … --on SITE`: the command line as typed, less --on, --via and --overwrite-twin, run in the twin
    (site.on_site); a config named by its path here is named from the work dir there."""
    s = site.site(args.on)
    argv, skip = [], False
    for item in getattr(args, "raw", [])[1:]:
        if skip:
            skip = False
        elif item in ("--on", "--via"):
            skip = True
        elif item != "--overwrite-twin" and not item.startswith(("--on=", "--via=")):
            here = Path(item)
            if item == args.config and here.exists() and (work := find_work()) is not None:
                item = str(here.resolve().relative_to(work.resolve()))
            argv.append(item)
    return site.on_site(s, argv, args.profile, args.overwrite_twin, args.via == "slurm" or (args.via is None and s.with_ == "slurm"))


def cmd_run(args) -> int:
    """One run; or, under [errand].sweep_runs, every swept configuration as a run of its own, one after
    another (V38). Each is exactly `heimdall run CONFIG <cfg>`, after a `run NN - <title> -` line. All are
    planned before the first starts, so a config error anywhere exits 2 with nothing run; one is
    planned again at its turn only if the TOML was edited meanwhile, so edits still count. A failed run leaves the next to
    start; a stop or a pause starts no more. On a terminal, and with --detach, the run is a worker of its own, which
    this process follows (or leaves) (V183)."""
    _ask_keep(args)
    if args.on:
        return _on_site(args)
    if args.profile or args.overwrite_twin:
        raise HeimdallError(f"--{'via' if args.profile else 'overwrite-twin'} goes with --on", hint="heimdall run CONFIG --on SITE")
    if _to_slurm(args):
        return cmd_cluster(args)
    for name in ("status", "cancel", "probe", "sync"):
        if getattr(args, name, False):
            raise HeimdallError(f"--{name} goes with slurm: it reads the Run's submissions", hint=f"heimdall run … --with slurm --{name}")
    if getattr(args, "force", False) and not (getattr(args, "here", False) and site.role() == "login"):
        raise HeimdallError("--force goes with --here on a login node, or with slurm: it runs or submits beside a live "
                            "submission", hint="leave --force out")
    if not args.config:
        raise HeimdallError("heimdall run needs an errand file", hint="heimdall run CONFIG [CONFIGURATION]")
    if getattr(args, "here", False) and site.role() == "login" and "points" in (getattr(args, "stages", None) or "points").replace(",", " ").split():
        print("note: this is a Slurm login node: --here runs the points on it, under its process limits; "
              "heimdall run --with slurm submits them (audit A5)", file=sys.stderr)
    request = RunRequest.of(args)
    resumes = os.environ.pop(runs.RESUMES_VAR, "") if request.worker else ""
    code = 2
    try:
        code = session.run_command(request)
        return code
    except HeimdallError:                    # it never ran: the pause it resumed stays live
        if resumes:
            runs.update(resumes, resumed_by=None, resumed=None)
        raise
    finally:
        clustermod.ended(code)               # a finish job: its submission's verdict (audit C4)


#: heimdall run's options a submission has no counterpart for: with slurm they are refused, or need --here.
RUN_ONLY = ("detach", "queued_to", "grand", "priority", "overwrite", "new_serial", "mark", "rerun_since", "restat", "redraw", "wait",
            "journal", "logs", "card")


def _via(args) -> tuple[str, str]:
    """How `heimdall run`'s points run, and what said so (design 19 D10): `--with`; else `--here` (direct); a job's own
    run (a worker, a cluster job, a sweep's member) direct; else `[run] with` (heimdall.toml over machine.toml); else
    slurm on a login node (doc:live-site-role); else direct."""
    if args.via:
        if args.here and args.via == "slurm":
            raise HeimdallError("--here and --with slurm say opposite things", hint="one of them")
        return args.via, "--with"
    if args.here or args.worker or args.as_configured or args.sweep_member:
        return "direct", ""
    if setting := paths.run_with():
        return setting, "[run] with"
    return ("slurm", "login") if site.role() == "login" else ("direct", "")


def _to_slurm(args) -> bool:
    """Whether `heimdall run` submits its points to Slurm (`_via`). Unless `--with slurm` was typed, what only reads
    (--plan, --why, --show-config) and a later stage alone stay here; --why and --show-config always do. A run-only
    option is refused, with --here as its hint on a login node."""
    via, said = _via(args)
    if via != "slurm" or args.why or args.show_config:
        return False
    if said != "--with" and (args.plan or (args.stages and "points" not in args.stages.replace(",", " ").split())):
        return False
    given = [name for name in RUN_ONLY if getattr(args, name, None)]
    if given or args.stages:
        option = f"--{(given or ['stages'])[0].replace('_', '-')}"
        where = {"login": "this is a Slurm login node ([slurm] in machine.toml): ", "[run] with": "[run] with is slurm: "}.get(said, "")
        raise HeimdallError(f"{where}heimdall run --with slurm submits its points, and takes no {option}",
                            hint=f"--here runs it on this {'login node' if said == 'login' else 'machine'}; or leave {option} out" if said != "--with"
                            else f"leave out --with slurm or {option}")
    if said == "login" and not (args.status or args.cancel or args.probe or args.sync):
        print("this is a Slurm login node ([slurm] in machine.toml): the points go to Slurm (heimdall run --with slurm); "
              "--here runs them on this node", file=sys.stderr)
    elif said == "[run] with" and not (args.status or args.cancel or args.probe or args.sync):
        print("[run] with is slurm: the points go to Slurm; --here runs them on this machine", file=sys.stderr)
    return True


CLUSTER_LIBRARY = ("library: points are pooled under a file lock (flock); on a cluster file system that does not share locks "
                   "between nodes, two tasks may fill one entry (see the guide's housekeeping page)")


def cmd_cluster(args) -> int:
    """`heimdall run --with slurm` (V114; once `heimdall cluster`): each configuration (every swept one under [errand].sweep_runs) configured as heimdall
    run configures it (every refusal first), then accepted (its config/ and its entry, configure.commit) and submitted,
    its jobs executing the Run as configured; or its latest submission's state shown, or cancelled (runner/cluster.py),
    found from the record without a plan."""
    if args.probe:
        if args.config:
            raise HeimdallError("--probe takes no errand: it reads [slurm] from machine.toml and this work dir's "
                                "heimdall.toml", hint="heimdall run --with slurm --probe")
        return cluster_probe.probe(paths.work_root(), wait=args.probe_wait)
    if not args.config:
        raise HeimdallError("heimdall run --with slurm needs an errand file",
                            hint="heimdall run CONFIG [CONFIGURATION] --with slurm, or --probe")
    if args.status or args.cancel or args.sync:
        return _cluster_record(args)
    errand = configmod.load(args.config, sets=args.overrides)
    keys = errand.runs(args.configuration)
    whole = replace(RunRequest.of(args), stages=None)     # planned as configured: every stage

    def plan(given, key: str, alone: bool):
        planned = session_plan.build_plans(whole, key, ask=not args.plan)
        clustermod.identity_refusals(planned)           # every refusal before anything is written or submitted
        session_plan.refuse_overwrites(planned, whole)
        clustermod.refusals(planned, args)
        return planned

    try:
        configured = configuremod.configure(whole, errand, keys, plan=plan, say=True)
    except serials.Cancelled as cancelled:              # q to its question: nothing is submitted
        print(cancelled.message)
        return 0
    planned = {each.key: each.planned for each in configured}
    code = 0
    if any(planned[key].configuration.library for key in keys):
        print(CLUSTER_LIBRARY)
    for number, each in enumerate(configured, 1):
        key = each.key
        if number > 1:
            print()
        for note in session_plan.notes_of(planned[key].plans):
            print(f"note: {note}")
        for warning in tools_packages.meta_notes(errand):
            print(f"warning: {warning}")
        if not args.plan:       # accepted: its config/ and its entry, before its jobs run
            configuremod.commit([each], [clustermod.entry_fields(planned[key])])
        try:
            code = max(code, clustermod.submit(planned[key], args, entry=each.id))
        except HeimdallError as error:
            if each.id:
                runs.finish(each.id, 2, f"not submitted: {error.message}")
            raise
    return code


def _cluster_record(args) -> int:
    """`heimdall run … --with slurm --status`, `--cancel` or `--sync`: the latest submission, found from the record (no plan,
    V510): a Run named `<A>/<E>/<R>` (or a path into it; `opened` has read its snapshot), its own; else each
    configuration's of the errand file, by its key."""
    act = clustermod.status if args.status else site.sync if args.sync else clustermod.cancel
    run = getattr(args, "record", None) or record_snapshot.record_of(args.config, need_snapshot=False)
    if run is not None:
        found = {str(run.relative_to(records_root())): clustermod.submissions_of(run)}
    else:
        try:
            errand = configmod.load(args.config, sets=args.overrides)
            found = {}
            for key in errand.runs(args.configuration):
                each, configuration = configmod.for_configuration(errand, key)
                found[f"{run_name(each, configuration)} · {key}"] = clustermod.submissions(each, configuration)
        except HeimdallError as error:
            raise HeimdallError(error.message, where=error.where,
                                hint=f"{error.hint + '; or ' if error.hint else ''}name the Run instead: heimdall run "
                                     f"<A>/<E>/<R> --with slurm --{'status' if args.status else 'sync' if args.sync else 'cancel'}") from error
    code = 0
    for number, (shown, folders) in enumerate(found.items(), 1):
        if number > 1:
            print()
        if not folders:
            print(f"{shown}: no submission" + (" to cancel" if args.cancel else ""))
            continue
        code = max(code, act(folders[-1]))
    return code


def cmd_help(args) -> int:
    """`heimdall help [command]`: that command's help, or every command's one line; `heimdall help GROUP [command]`: a
    group's commands, or one of them (V487). A command's own name needs no group."""
    top = parser()
    commands = _described(top)
    if not args.topic:
        top.print_help()
        return 0
    if len(args.topic) > 2 or (len(args.topic) == 2 and args.topic[0] not in groups.GROUPS):
        raise HeimdallError(f"heimdall help takes a command, or a group and one of its commands: not {' '.join(args.topic)}")
    if args.topic[0] in groups.GROUPS and len(args.topic) == 1:
        print(groups.listing(args.topic[0], commands.helps))
        return 0
    if len(args.topic) == 2 and args.topic[1] not in groups.GROUPS[args.topic[0]]:
        raise HeimdallError(f"no command '{args.topic[1]}' in {args.topic[0]}",
                            hint=did_you_mean(args.topic[1], groups.GROUPS[args.topic[0]]) or f"heimdall help {args.topic[0]}")
    args.topic = args.topic[-1]
    if args.topic not in commands.choices:
        raise HeimdallError(f"no command '{args.topic}'", hint=did_you_mean(args.topic, commands.choices) or "heimdall help lists them")
    if args.topic in PASSED_ON:
        print(f"{groups.spelled(args.topic)}: {commands.choices[args.topic].description}")
        if args.topic == "stack":
            print("  heimdall u-env stack build [packages=@kit] [key=value…] [--dry-run]   the stack's builder (recipes/build_stack.py),\n"
                  "                                                              on a conda base (base=system: apt, a venv)\n"
                  "  heimdall u-env stack build --base | --update-base                     the base only; its packages to their newest\n"
                  "  heimdall u-env stack build packages=@core-conda                       the core ready-made from conda-forge\n"
                  "  heimdall u-env stack list [@kit]                                       its recipes and what is installed\n"
                  "  heimdall u-env stack status                                            each package, its release and state\n"
                  "  heimdall u-env stack doctor [--quick] [--record] [--matrix]            what the stack can do, checked")
        return 0
    commands.choices[args.topic].print_help()
    return 0


def cmd_image(args) -> int:
    """`heimdall u-env image [list]` and `heimdall u-env image build [packages=@kit cores=N root_cores=N]` (image.py, V150)."""
    from . import image
    if args.action == "list":
        if args.settings:
            raise HeimdallError("heimdall u-env image lists; heimdall u-env image build packages=@kit builds")
        for line in image.listing():
            print(line)
        return 0
    given = dict(item.split("=", 1) for item in args.settings if "=" in item)
    if unknown := [s for s in args.settings if "=" not in s]:
        raise HeimdallError(f"heimdall u-env image build takes key=value words, not {', '.join(unknown)}")
    rest = [f"{k}={v}" for k, v in given.items() if k not in ("packages", "cores", "root_cores")]   # build_stack.py's
    return image.build(given.get("packages", "@primary"), given.get("cores", "0"), given.get("root_cores", "0"),
                       name=args.name, allow_dirty=args.dirty, settings=rest)


def cmd_recognise(args) -> int:
    """`heimdall utils recognise`: the work dirs this machine knows, by title (workdirs.py, V143)."""
    from . import workdirs
    if args.path_of:
        print(workdirs.path_of(args.path_of))
        return 0
    if args.forget:
        print(f"forgot {args.forget!r}: {workdirs.forget(args.forget)}")
        return 0
    if args.list:
        entries = workdirs.load()
        if not entries:
            print(f"no work dir recorded yet ({workdirs.registry_file()}): heimdall utils recognise <work dir>")
            return 0
        width = max(len(title) for title in entries)
        for title in sorted(entries, key=str.casefold):
            state = workdirs.state(entries[title])
            print(f"{title:{width}}  {entries[title]['path']}" + ("" if state == "work dir" else f"  ({state})"))
        return 0
    start = Path(args.path or ".").expanduser().resolve()
    if not start.is_dir():
        raise HeimdallError(f"{start} is not a folder", hint="heimdall utils recognise <work dir or a folder holding some>")
    inside = workdirs.enclosing(start)
    found = [inside] if inside else workdirs.scan(start)
    if args.title and len(found) != 1:
        raise HeimdallError(f"--as titles one work dir, and {len(found)} were found below {start}",
                       hint="name the work dir itself: heimdall utils recognise <work dir> --as <title>")
    if not found:
        print(f"no work dir in or below {start} ({workdirs.DEPTH} folders deep): heimdall utils setup <dir> makes one")
        return 0
    refused = 0
    for where in found:
        try:
            title, happened = workdirs.record(where, args.title)
        except HeimdallError as error:
            refused += 1
            print(error.render(), file=sys.stderr)
            continue
        print(f"{title}: {where} ({happened})")
    return 2 if refused else 0


def cmd_build(args) -> int:
    """`heimdall utils build`: make, in the work dir (or, --framework, Heimdall): the module programs and
    Rivet plugins, or Heimdall's apps and (--tests) its C++ tests."""
    from .paths import heimdall_root, work_root
    if args.tests and not args.framework:
        raise HeimdallError("--tests builds Heimdall's C++ tests", hint="heimdall utils build --framework --tests")
    where = heimdall_root() if args.framework else work_root()
    make = ["make", "-C", str(where), "--no-print-directory"]
    if shutil.which("make") is None:
        raise HeimdallError("make is not on PATH", hint="install it (build-essential; on macOS, Xcode's command line tools)")
    for step in (["clean"] if args.clean else []) + (["configure"] if args.configure else []):
        if subprocess.run(make + [step]).returncode:
            return 1
    goals = list(args.targets) or ["all"]
    goals += ["tests"] if args.tests and "tests" not in goals else []
    usable = paths.usable_cores()
    jobs = str(args.jobs or (min(usable, site.login_cores()) if site.role() == "login" else usable))
    if not args.framework and not args.plan and goals == ["all"]:
        print(_build_line(make, jobs), file=sys.stderr, flush=True)
    os.execvp("make", make + ["-j", jobs, *(["-n"] if args.plan else []), *goals])


def _build_line(make: list[str], jobs: str) -> str:
    """What a work dir's build makes, before make's own lines (a first build of Rivet plugins takes minutes, and make
    gives no total): `make counts`' two numbers, nothing compiled."""
    try:
        counted = subprocess.run(make + ["-s", "counts"], capture_output=True, text=True, timeout=60, encoding="utf-8")
    except (OSError, subprocess.SubprocessError):
        return f"build: make -j {jobs}"
    numbers = counted.stdout.split() if counted.returncode == 0 else []
    if len(numbers) != 2 or not all(n.isdigit() for n in numbers):
        return f"build: make -j {jobs}"
    programs, plugins = numbers
    return (f"build: {programs} module program(s) and {plugins} Rivet plugin(s), make -j {jobs}; "
            "what is up to date is not made again")


def cmd_docs(args) -> int:
    """`heimdall docs`: one self-contained page in the forge (nothing built in Heimdall); `--drift`: what may have gone stale."""
    from . import knowledge
    if args.drift:
        found = knowledge.drift()
        for page, files in found:
            print(f"{page}: {', '.join(files)}")
        if not found:
            print(f"no page's code changed since {knowledge.crystal_commit()[:10]} without a live doc")
        return 0
    target = knowledge.build_site()
    print(target)
    if not args.no_open:
        import webbrowser
        webbrowser.open(target.as_uri())
    return 0



def cmd_stack(args) -> int:
    """`heimdall u-env stack build|list|status|doctor`: the stack's builder (recipes/build_stack.py; on macOS
    recipes/platforms/mac/build.sh), and the stack's status and checks, under one noun."""
    import platform
    from .paths import heimdall_root
    rest = list(args.rest)
    action = rest.pop(0) if rest else "help"
    if action in ("help", "-h", "--help"):
        return cmd_help(argparse.Namespace(topic="stack"))
    if action == "status":
        from .doctor import stack_status, stack_toml
        if "--toml" in rest:
            print(stack_toml(), end="")
            return 0
        if "--json" in rest:
            from .doctor import STACK_COLUMNS, stack_rows
            print(house_render.render(stack_rows(), STACK_COLUMNS, as_json=True))
            return 0
        for line in stack_status():
            print(line)
        return 0
    if action == "doctor":
        return doctormod.main(quick="--quick" in rest, record_it="--record" in rest, show_matrix="--matrix" in rest)
    if action not in ("build", "list"):
        raise HeimdallError(f"no 'heimdall u-env stack {action}'", hint=did_you_mean(action, ("build", "list", "status", "doctor"))
                       or "heimdall u-env stack build|list|status|doctor")
    root = heimdall_root()
    here = "--here" in rest
    rest = [word for word in rest if word != "--here"]
    if action == "build" and site.on_login(here) and not any(word in site.READS for word in rest):
        site.submit_build(rest)                                 # doc:live-site-role: a login node builds in a job
        return 0
    if platform.system() == "Darwin" and action == "build":
        argv = ["bash", str(root / "recipes" / "platforms" / "mac" / "build.sh"), *rest]
    else:
        argv = [site.builder_python(), str(root / "recipes" / "build_stack.py"), *(["--list"] if action == "list" else []), *rest]
    os.execvp(argv[0], argv)


def cmd_shell_verb(args) -> int:
    """`heimdall refresh | quit | cd`: they change the shell they are typed in, which only gjallarhorn.sh's shell
    function can (env/heimdall_env.sh)."""
    from .paths import heimdall_root
    raise HeimdallError(f"heimdall {args.command} changes the shell it is typed in, so it is gjallarhorn.sh's shell function, "
                   "and this shell does not have it (a script, or a shell started from one)",
                   hint=f"source {heimdall_root() / 'gjallarhorn.sh'}")


def main(argv: list[str]) -> int:
    return _main(argv)


def cmd_setup(args) -> int:
    """`heimdall utils setup DIR` makes a work dir; `--refresh` brings one up to date (setup.py)."""
    if args.refresh:
        setupmod.refresh(Path(args.dir), yes=args.yes, ask=input if sys.stdin.isatty() else None)
        return 0
    added = setupmod.setup(Path(args.dir), assignment=args.assignment, git=args.git, adopt=args.adopt, name=args.name,
                           example=args.example)
    for line in setupmod.next_steps(Path(args.dir).expanduser().resolve(), added, args.assignment, args.git,
                                    example=args.example):
        print(line)
    return 0


def cmd_where(args) -> int:
    return setupmod.where(args.which)


def cmd_bifrost(args) -> int:
    from . import bifrost
    return bifrost.main(args)


def cmd_tools(args) -> int:
    """`heimdall utils tools [<name>]`: the tool folders, or one; `tools new <name> --from <tool>` makes one."""
    from . import tools_folders
    if args.what[:1] == ["new"]:
        if len(args.what) != 2 or not args.source:
            raise HeimdallError("heimdall utils tools new <name> --from <tool>", hint="--from a template folder (copied) or any tool (extended): heimdall utils tools lists them")
        print(f"made {tools_folders.new_folder(args.what[1], args.source, args.package, args.runs)}/tool.toml")
        return 0
    if len(args.what) > 1:
        raise HeimdallError("heimdall utils tools [<name>] | new <name> --from <tool>")
    if args.what:
        if args.json:
            raise HeimdallError("--json lists every folder", hint="heimdall utils tools --json")
        for line in tools_folders.folder_lines(args.what[0]):
            print(line)
        return 0
    print(house_render.render(tools_folders.folder_rows(), tools_folders.FOLDER_COLUMNS, as_json=args.json,
                       plain=not house_status.wants_colour(sys.stdout, args.plain)))
    return 0


def cmd_context(args) -> int:
    from . import knowledge
    print(knowledge.context_text(), end="")
    return 0


#: Each command's handler, by its name: _main calls `HANDLERS[args.command]`.
HANDLERS = {
    "run": cmd_run, "plot": cmd_plot, "stats": cmd_stats, "report": cmd_report, "rank": cmd_rank, "overlay": cmd_overlay,
    "diff": cmd_diff, "runs": cmd_runs, "status": cmd_status, "show": cmd_show, "log": cmd_log,
    "mark": cmd_mark, "clean": cmd_clean, "check": cmd_check, "ls": cmd_ls, "explain": cmd_explain,
    "help": cmd_help, "context": cmd_context, "docs": cmd_docs, "where": cmd_where, "setup": cmd_setup, "tools": cmd_tools,
    "build": cmd_build, "stack": cmd_stack, "image": cmd_image, "bifrost": cmd_bifrost, "recognise": cmd_recognise,
    "reproduce": cmd_reproduce, "watch": cmd_watch, "stop": cmd_stop, "site": cmd_site, "retrieve": cmd_retrieve,
    "unify": cmd_unify, "sites": cmd_sites,
    "refresh": cmd_shell_verb, "quit": cmd_shell_verb, "cd": cmd_shell_verb,
    **dict.fromkeys(groups.LIBRARY_ACTIONS, cmd_library), "archive": cmd_archive, "reinstate": cmd_reinstate,
}
#: The commands whose pages --head-to-head names, for the command's drawing (statstable.flagged); rank reads its own.
HEAD_TO_HEAD = ("plot", "stats", "report")


def _main(argv: list[str]) -> int:
    if argv[:1] == ["__complete"]:                              # TAB in a loaded shell (complete.py): before anything else
        from .complete import answer
        return answer(parser(), argv[1:])
    try:
        args = parse(argv)
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 2
    try:
        args.raw = argv
        site.read_in_place(args)                                   # <site>:A/E/R: a fetched snapshot (round 46 P11)
        _ask_keep(args)
        if args.command != "setup" and (work := find_work()) is not None:
            if warning := setupmod.expects_warning(work):          # once per command (doc:layout)
                print(warning, file=sys.stderr)
        if args.command in ("run", "status") and args.config:
            opened(args, as_configured=args.command == "run" and args.as_configured)   # a record: its snapshot (V158)
        if (given := config_flags(args)):                 # V188: the file's own flags, where the command line has none
            print(f"heimdall: from [heimdall]: {' '.join(given)}", file=sys.stderr)
            _ask_keep(args)
        pages = args.command in HEAD_TO_HEAD and args.head_to_head
        bars = statstable.bars_off() if getattr(args, "no_stat_bars", False) else contextlib.nullcontext()
        working = plot_figures.working_on() if getattr(args, "working", False) else contextlib.nullcontext()
        with statstable.flagged({"head_to_head": args.head_to_head} if pages else {}), bars, working:
            return HANDLERS[args.command](args)
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 2
    except KeyboardInterrupt:                                      # Ctrl-C before a run catches it (V181)
        print("heimdall: stopped", file=sys.stderr)
        return 6
    except OSError as error:                                       # a full disk is said, not traced (V442)
        if error.errno not in (errno.ENOSPC, errno.EDQUOT):
            raise
        print(full_disk(error).render(), file=sys.stderr)
        return 2


def full_disk(error: OSError) -> HeimdallError:
    """An ENOSPC or EDQUOT as one error: the file it could not write, its folder, and what that filesystem has free."""
    name = error.filename
    folder = Path(name).parent if name else None
    measured = folder
    while measured is not None and not measured.exists() and measured != measured.parent:
        measured = measured.parent
    try:
        free = f"{shutil.disk_usage(measured or Path.cwd()).free / 1e9:.2f} GB free there"
    except OSError:
        free = "its free space unknown"
    return HeimdallError("no space left on the device" + (f": could not write {name}" if name else ""),
                         where=str(folder) if folder else None, hint=f"{free}: clear space and run again")
