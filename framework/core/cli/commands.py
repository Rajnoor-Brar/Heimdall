"""`heimdall` (rank 5): `HANDLERS` and `_main`, the order of events before a command's handler, and the small commands
(`help`, `setup`, `stack`, `tools`, `where`, …). Round 65 P10d3: today's `cli.py`, its `run` and `run --with slurm`
path gone (the new `run`, `core/cli/run.py`, launches the staff), with `cli_house`'s commands no reader took (`ls`,
`explain`, `site`, `retrieve`, `sites`); the commands rounds 62–64 wrote are handed their argv (`ADOPTED`).

doc:everyday. The parser is `core.cli.parse`'s; the drawing commands are `core.cli.drawing`'s.

Exit codes: 0 done, 1 a point failed, 2 a config error before anything ran, 6 stopped by the user.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from core.offices import doctor as doctormod
from core.offices import configs as house
from core.offices import jobs
from core.offices import setup as setupmod
from core.offices import site
from core.primitives import paths
from core.primitives import render as house_render
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import find_work, records_root
from core.tools import record_snapshot
from core.ui.printers import house as house_status
from plots import plot_figures
from plots import statstable
from core.cli import groups
from core.cli import jobs as cli_jobs
from core.cli import view
from core.cli.parse import KEEPS, PASSED_ON, _described, config_flags, parse, parser
from core.cli.check import cmd_check
from core.cli.drawing import cmd_draw, cmd_overlay, cmd_rank, cmd_report, kept_words


def _ask_keep(args) -> None:
    """The command's keep words (--keep), for this process (paths.keep; V149). A word its command
    does not take is refused, naming the commands that do; style is plot's alone, never a run's keep."""
    owned = KEEPS.get(args.command, ())                # a command that keeps nothing asks for nothing
    words = sorted(kept_words(args)) if owned else []
    if words:
        for word in words:
            if word not in KEEPS[args.command] and word in {w for ws in KEEPS.values() for w in ws}:
                owners = [c for c, ws in KEEPS.items() if word in ws]
                raise HeimdallError(f"--keep {word} is {' and '.join(owners)}'s", hint=f"--keep takes, on {args.command}: "
                                    + ", ".join(KEEPS[args.command]))
    paths.ask_keep([w for w in words if w != "style"])


def opened(args, *, as_configured: bool = False) -> Path | None:
    """A record named where a config goes (V158): `heimdall run <A>/<E>/<R>`, or a path into
    records/ or results/. Its snapshot is read: its config, its configuration, its -D overrides (yours after
    them), with configs/ at records/<A>/<E>/<R>/configs/ for the command, so its imports and cards are the ones it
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
    os.environ[paths.CONFIGS_VAR] = str(found / "configs")
    args.config, args.configuration = snap["config"], snap["configuration"]
    args.overrides = [*snap.get("sets", []), *args.overrides]
    args.record = found
    print(f"record {rel}: {snap['config']} · {snap['configuration']} as it ran ({found / 'configs'})", file=sys.stderr)
    return found


def cmd_help(args) -> int:
    """`heimdall help [command]`: that command's help, or every command's one line; `heimdall help library [action]`:
    its actions, or one of them. An old name says what it is now."""
    top = parser()
    commands = _described(top)
    if not args.topic:
        top.print_help()
        return 0
    if len(args.topic) == 1 and args.topic[0] in groups.GROUPS:
        print(groups.listing(args.topic[0], commands.helps))
        return 0
    if len(args.topic) == 1 and args.topic[0] in groups.GROUP_OF:
        args.topic = [groups.GROUP_OF[args.topic[0]], args.topic[0]]
    topic = groups.ungrouped(list(args.topic), commands.helps)[0]
    if len(topic) > 1:
        raise HeimdallError(f"heimdall help takes a command, or library and one of its actions: not {' '.join(args.topic)}")
    if topic[0] not in commands.choices:
        raise HeimdallError(f"no command '{topic[0]}'", hint=did_you_mean(topic[0], commands.choices) or "heimdall help lists them")
    if topic[0] in PASSED_ON:
        print(f"{groups.spelled(topic[0])}: {commands.choices[topic[0]].description}")
        if topic[0] == "stack":
            print("  heimdall stack build                                             the installer (./install.sh's): its questions,\n"
                  "                                                                   or the saved answers' summary\n"
                  "  heimdall stack build [packages=@kit] [key=value…] [--dry-run]    that set, nothing asked, the answers kept\n"
                  "  heimdall stack build --base | --update-base                      the base only; its packages to their newest\n"
                  "  heimdall stack list [@kit]                                       its recipes and what is installed\n"
                  "  heimdall stack status                                            each package, its release and state\n"
                  "  heimdall stack doctor [--quick] [--record] [--matrix]            what the stack can do, checked")
        return 0
    commands.choices[topic[0]].print_help()
    return 0


def cmd_image(args) -> int:
    """`heimdall image [list]` (image.py, V150), and `heimdall image build [packages=@kit cores=N …]`: the
    installer's image mode (recipes/engine/install.py --mode image --yes), on a login node as one Slurm job."""
    from core.primitives import image
    if args.action == "list":
        if args.settings:
            raise HeimdallError("heimdall image lists; heimdall image build packages=@kit builds")
        for line in image.listing():
            print(line)
        return 0
    if unknown := [s for s in args.settings if "=" not in s]:
        raise HeimdallError(f"heimdall image build takes key=value words, not {', '.join(unknown)}")
    words = ["--mode", "image", *(["--name", args.name] if args.name else []), *(["--dirty"] if args.dirty else []),
             *args.settings]                                       # the installer's, as ./install.sh's mode i
    if not any(w.startswith("packages=") for w in words):
        words.append("packages=@primary")
    if site.on_login(args.here):
        site.submit_build(words)                                   # doc:cluster: a login node builds in a job
        return 0
    from core.primitives.paths import heimdall_root
    argv = [site.builder_python(), str(heimdall_root() / "recipes" / "engine" / "install.py"), "--yes", *words]
    os.environ["HEIMDALL_INSTALL_SH"] = "1"
    os.execvp(argv[0], argv)


def cmd_recognise(args) -> int:
    """`heimdall recognise`: the work dirs this machine knows, by title (workdirs.py, V143)."""
    from core.offices import workdirs
    if args.path_of:
        print(workdirs.path_of(args.path_of))
        return 0
    if args.forget:
        print(f"forgot {args.forget!r}: {workdirs.forget(args.forget)}")
        return 0
    if args.list:
        entries = workdirs.load()
        if not entries:
            print(f"no work dir recorded yet ({workdirs.registry_file()}): heimdall recognise <work dir>")
            return 0
        width = max(len(title) for title in entries)
        for title in sorted(entries, key=str.casefold):
            state = workdirs.state(entries[title])
            print(f"{title:{width}}  {entries[title]['path']}" + ("" if state == "work dir" else f"  ({state})"))
        return 0
    start = Path(args.path or ".").expanduser().resolve()
    if not start.is_dir():
        raise HeimdallError(f"{start} is not a folder", hint="heimdall recognise <work dir or a folder holding some>")
    inside = workdirs.enclosing(start)
    found = [inside] if inside else workdirs.scan(start)
    if args.title and len(found) != 1:
        raise HeimdallError(f"--as titles one work dir, and {len(found)} were found below {start}",
                       hint="name the work dir itself: heimdall recognise <work dir> --as <title>")
    if not found:
        print(f"no work dir in or below {start} ({workdirs.DEPTH} folders deep): heimdall setup <dir> makes one")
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
    """`heimdall build`: make, in the work dir (or, --framework, Heimdall): the module programs and
    Rivet plugins, or Heimdall's apps and (--tests) its C++ tests."""
    from core.primitives.paths import heimdall_root, work_root
    if args.tests and not args.framework:
        raise HeimdallError("--tests builds Heimdall's C++ tests", hint="heimdall build --framework --tests")
    where = heimdall_root() if args.framework else work_root()
    make = ["make", "-C", str(where), "--no-print-directory"]
    if shutil.which("make") is None:
        raise HeimdallError("make is not on PATH", hint="install it (build-essential; on macOS, Xcode's command line tools)")
    goals = list(args.targets) or ["all"]
    goals += ["tests"] if args.tests and "tests" not in goals else []
    usable = paths.usable_cores()
    jobs = str(args.jobs or (min(usable, site.login_cores()) if site.role() == "login" else usable))
    first = [step for step, asked in (("clean", args.clean), ("configure", args.configure)) if asked]
    if args.plan:
        kept = Path(os.environ.get("HEIMDALL_FORGE", "")) / "make" if args.framework else where / "build"
        return _plan_build(make, first, ["-j", jobs, *goals], kept)
    for step in first:
        if _make(make + [step]):
            return 1
    if not args.framework and goals == ["all"]:
        print(_build_line(make, jobs), file=sys.stderr, flush=True)
    return _make(make + ["-j", jobs, *goals])


def _make(argv: list[str]) -> int:
    """make as a child of this process, which has a job's end to write once make is done (`jobs.finish`). Ctrl-C reaches
    make as well, and make tidies up what is half made: it is waited for."""
    sys.stdout.flush()
    process = subprocess.Popen(argv)
    try:
        return 1 if process.wait() else 0
    except KeyboardInterrupt:
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait()
        raise


def _plan_build(make: list[str], first: list[str], goals: list[str], kept: Path) -> int:
    """What make would do, and nothing written: a makefile probes the toolchain while it is read, `-n` or not, so it is
    given a folder of its own for that, with the flags probed before (their time kept: every output is compared with it).
    After `clean` everything would be made, which `-B` says of a build that is still there."""
    with tempfile.TemporaryDirectory(prefix="heimdall-plan-") as scratch:
        if "configure" not in first and (kept / "flags.mk").is_file():
            shutil.copy2(kept / "flags.mk", scratch)
        if (kept / "deps").is_dir():
            os.symlink((kept / "deps").resolve(), Path(scratch) / "deps")
        dry = [*make, f"MK={scratch}", "-n"]
        for argv in (*([*dry, step] for step in first), [*dry, *(["-B"] if first else []), *goals]):
            done = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            print(done.stdout.replace(scratch, str(kept)), end="", flush=True)
            if done.returncode:
                return 1
    return 0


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
    from utilities.knowledge import knowledge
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



#: build_stack.py's modes that are no build: `stack build` gives them to the engine, not the installer.
ENGINE_MODES = ("--base", "--verify", "--check-urls", "--sha256", "--toolkits", "--packages-sh", "--list")


def cmd_stack(args) -> int:
    """`heimdall stack build|list|status|doctor`: the installer (recipes/engine/install.py, as ./install.sh runs it)
    or the engine (recipes/engine/build_stack.py), and the stack's status and checks, under one noun."""
    from core.primitives.paths import heimdall_root
    rest = list(args.rest)
    action = rest.pop(0) if rest else "help"
    if action in ("help", "-h", "--help"):
        return cmd_help(argparse.Namespace(topic=["stack"]))
    if action == "status":
        from core.offices.doctor import stack_status, stack_toml
        if "--toml" in rest:
            print(stack_toml(), end="")
            return 0
        if "--json" in rest:
            from core.offices.doctor import STACK_COLUMNS, stack_rows
            print(house_render.render(stack_rows(), STACK_COLUMNS, as_json=True))
            return 0
        for line in stack_status():
            print(line)
        return 0
    if action == "doctor":
        return doctormod.main(quick="--quick" in rest, record_it="--record" in rest, show_matrix="--matrix" in rest)
    if action not in ("build", "list"):
        raise HeimdallError(f"no 'heimdall stack {action}'", hint=did_you_mean(action, ("build", "list", "status", "doctor"))
                       or "heimdall stack build|list|status|doctor")
    root = heimdall_root()
    here = "--here" in rest
    rest = [word for word in rest if word != "--here"]
    if action == "build" and site.on_login(here) and not any(word in site.READS for word in rest):
        site.submit_build(rest)                                 # doc:cluster: a login node builds in a job
        return 0
    if action == "build" and not any(word in ENGINE_MODES for word in rest):   # through the installer: its
        scripted = any("=" in word for word in rest)              # summary; scripted (words given): nothing asked
        argv = [site.builder_python(), str(root / "recipes" / "engine" / "install.py"), *(["--yes"] if scripted else []), *rest]
        os.environ["HEIMDALL_INSTALL_SH"] = "1"                   # build_stack.py's macOS preflight: the way in
    else:
        argv = [site.builder_python(), str(root / "recipes" / "engine" / "build_stack.py"), *(["--list"] if action == "list" else []), *rest]
    os.execvp(argv[0], argv)


def cmd_shell_verb(args) -> int:
    """`heimdall refresh | quit | cd`: they change the shell they are typed in, which only gjallarhorn.sh's shell
    function can (env/heimdall_env.sh)."""
    from core.primitives.paths import heimdall_root
    raise HeimdallError(f"heimdall {args.command} changes the shell it is typed in, so it is gjallarhorn.sh's shell function, "
                   "and this shell does not have it (a script, or a shell started from one)",
                   hint=f"source {heimdall_root() / 'gjallarhorn.sh'}")


def main(argv: list[str]) -> int:
    return _main(argv)


def cmd_setup(args) -> int:
    """`heimdall setup DIR` makes a work dir; `--refresh` brings one up to date (setup.py)."""
    if args.refresh:
        setupmod.refresh(Path(args.dir), yes=args.yes, ask=input if sys.stdin.isatty() else None)
        return 0
    added = setupmod.setup(Path(args.dir), assignment=args.assignment, git=args.git, adopt=args.adopt, name=args.name,
                           example=args.example)
    for line in setupmod.next_steps(Path(args.dir).expanduser().resolve(), added, args.assignment, args.git,
                                    example=args.example):
        print(line)
    return 0


def cmd_hepdata(args) -> int:
    """`heimdall hepdata RECORD`: a HEPData record's YAML archive into datasets/hepdata/, listed in datasets.toml
    (round 51 P3.3); `--list`: its objects, from the saved file."""
    from core.primitives import formats
    from core.primitives.paths import datasets_root, work_root
    from plots.plot_data import hepdata_record
    work = work_root()
    if args.list:
        found = hepdata_record(args.record, argparse.Namespace(assignment=""), "heimdall hepdata --list")
        objects, skipped = formats.hepdata_objects(found)
        print(f"{found.relative_to(work)}: {len(objects)} object(s)")
        for obj in objects:
            print(f"  {obj.path()}  {obj.numBins()} bins")
        for line in skipped:
            print(f"  skipped: {line}")
        return 0
    target, url, sha = formats.fetch_hepdata(args.record, datasets_root() / "hepdata", opener=setupmod.open_url)
    rel = target.relative_to(datasets_root()).as_posix()
    print(f"kept datasets/{rel}")
    print(setupmod.list_dataset(work, rel, url, sha))
    record = formats.record_of(target)
    print(f'draw a table: [plot.data].map "d01-x01-y01" = "hepdata:{record}/d01-x01-y01" '
          f"(heimdall hepdata {record} --list names them)")
    return 0


def cmd_where(args) -> int:
    return setupmod.where(args.which)


def cmd_bifrost(args) -> int:
    from core.cli import bifrost
    return bifrost.main(args)


def cmd_tools(args) -> int:
    """`heimdall tools [<name>]`: the tool folders, or one; `tools new <name> --from <tool>` makes one."""
    from core.tools import tools_folders
    if args.what[:1] == ["new"]:
        if len(args.what) != 2 or not args.source:
            raise HeimdallError("heimdall tools new <name> --from <tool>", hint="--from a template folder (copied) or any tool (extended): heimdall tools lists them")
        print(f"made {tools_folders.new_folder(args.what[1], args.source, args.package, args.runs)}/tool.toml")
        return 0
    if len(args.what) > 1:
        raise HeimdallError("heimdall tools [<name>] | new <name> --from <tool>")
    if args.what:
        if args.json:
            raise HeimdallError("--json lists every folder", hint="heimdall tools --json")
        for line in tools_folders.folder_lines(args.what[0]):
            print(line)
        return 0
    print(house_render.render(tools_folders.folder_rows(), tools_folders.FOLDER_COLUMNS, as_json=args.json,
                       plain=not house_status.wants_colour(sys.stdout, args.plain)))
    return 0


def cmd_context(args) -> int:
    from utilities.knowledge import knowledge
    print(knowledge.context_text(), end="")
    return 0


def cmd_explain(args) -> int:
    from utilities.knowledge import explain
    for line in explain.explain(args.key):
        print(line)
    return 0


def cmd_site(args) -> int:
    """`heimdall site [test [<site>]] | init|send|do <site>`: a site's profiles tried, its twin made and sent to, sent
    to, or a command run in it."""
    if args.action != "test" and (args.probe or args.probe_wait is not None):
        raise HeimdallError("--probe goes with test", hint=f"heimdall site test {args.site or ''} --probe")
    if args.action == "test":
        if args.overwrite or args.rest:
            raise HeimdallError("site test takes a site, --via and --probe", hint="heimdall help site")
        return cmd_site_test(args)
    if not args.site:
        raise HeimdallError(f"heimdall site {args.action} needs a site", hint="heimdall site lists them")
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


def cmd_site_test(args) -> int:
    """`heimdall site test [<site>]`: each of a site's profiles tried, or every site's. With --probe (round 47 P0, once
    heimdall run --with slurm --probe): a node of this login node's Slurm probed, or of SITE's, in its twin over ssh."""
    if args.probe_wait is not None and not args.probe:
        raise HeimdallError("--probe-wait goes with --probe", hint="heimdall site test --probe --probe-wait MIN")
    if args.probe and args.site:
        wait = ["--probe-wait", f"{args.probe_wait:g}"] if args.probe_wait is not None else []
        return site.twin_command(site.site(args.site), ["site", "test", "--probe", *wait], args.profile)
    if args.probe:
        from core.offices import probe as cluster_probe
        from core.primitives.paths import work_root
        return cluster_probe.probe(work_root(), wait=15 if args.probe_wait is None else args.probe_wait)
    names = [args.site] if args.site else list(site.sites_settings()[1])
    if not names:
        raise HeimdallError("this machine knows no site", hint='[sites.<name>] ssh = ["<Host>"] in machine.toml')
    return max(site.profiles(site.site(name, twin=False)) for name in names)


#: The commands rounds 62–64 wrote, each its module and the argv its `main` takes after the command's word: `rec` and
#: `lib` take their command's own name first.
ADOPTED = {"run": ("core.cli.run", False), "runs": ("core.cli.runs", False),
           "show": ("core.cli.show", False), "log": ("core.cli.log", False), "unify": ("core.cli.unify", False),
           **{name: ("core.cli.rec", True) for name in ("diff", "mark", "reproduce", "clean")},
           **{name: ("core.cli.lib", True) for name in groups.GROUPS["library"]}}


def adopted(args) -> int:
    """An adopted command: its module's `main` given the command line (`args.argv`), less its group's word;
    `run` given the record a config names (`opened`) and the [heimdall] flags it took, as typed words (V188)."""
    import importlib
    name, with_name = ADOPTED[args.command]
    rest = args.argv[args.argv.index(args.command) + 1:]
    if args.command == "run":
        rest = run_argv(args, rest)
    return importlib.import_module(name).main([args.command, *rest] if with_name else rest)


def run_argv(args, rest: list[str]) -> list[str]:
    """`heimdall run`'s argv for `core.cli.run`: a record named for its config read as its snapshot (V158), its
    config, configuration and -D overrides in place of the record's name; the errand file's [heimdall] flags after."""
    named = args.config
    if opened(args) is not None:
        i = rest.index(named)
        tail = rest[i + 1:]
        if tail[:1] and not tail[0].startswith("-") and tail[0] == args.configuration:
            tail = tail[1:]
        rest = [*rest[:i], args.config, args.configuration, *[w for s in args.overrides for w in ("-D", s)], *tail]
    for word in config_flags(args):
        rest += word.split(" ", 1) if " " in word else [word]
    return rest


#: Each command's handler, by its name: _main calls `HANDLERS[args.command]`.
HANDLERS = {
    "draw": cmd_draw, "report": cmd_report, "rank": cmd_rank, "overlay": cmd_overlay,
    "check": cmd_check, "explain": cmd_explain,
    "help": cmd_help, "context": cmd_context, "docs": cmd_docs, "where": cmd_where, "setup": cmd_setup, "tools": cmd_tools,
    "build": cmd_build, "stack": cmd_stack, "image": cmd_image, "bifrost": cmd_bifrost, "recognise": cmd_recognise,
    "site": cmd_site, "retrieve": cmd_retrieve, "hepdata": cmd_hepdata,
    "refresh": cmd_shell_verb, "quit": cmd_shell_verb, "cd": cmd_shell_verb,
    **dict.fromkeys(ADOPTED, adopted),
}
#: The commands whose pages --head-to-head names, for the command's drawing (statstable.flagged); rank reads its own.
HEAD_TO_HEAD = ("draw", "report")


#: The commands that only say something and draw no dashboard of their own: their lines go into a panel. The logs and the
#: documents (`log`, `docs`, `context`), which are read or copied as text, do not. Each with whether it takes a while.
PANELED = {"where": False, "tools": False, "explain": False, "diff": True, "rank": True, "check": True}


def paneled(args) -> int:
    """The command's own lines, kept until it ends and put in a panel; what it says on stderr goes there at once."""
    import io
    from core.ui.printers import dash
    out, kept = dash.console(), io.StringIO()
    title = "heimdall " + " ".join(getattr(args, "argv", None) or [args.command, *getattr(args, "rest", [])])
    try:
        with out.status(f"{title} …") if PANELED[args.command] else contextlib.nullcontext(), contextlib.redirect_stdout(kept):
            return HANDLERS[args.command](args)
    finally:
        if kept.getvalue().strip():
            dash.printed(title, kept.getvalue(), out)


def _main(argv: list[str]) -> int:
    if argv[:1] == ["__complete"]:                              # TAB in a loaded shell (completion.py): before anything else
        from core.cli.completion import answer
        return answer(parser(), argv[1:])
    if (bus := jobs.begin()) is not None:                       # this process is a job: its stages speak to its files
        from plots import progress
        progress.BUS = bus
        code = 1
        try:
            code = _command(argv)
        finally:
            jobs.finish(code)
        return code
    return _command(argv)


def _command(argv: list[str]) -> int:
    try:
        args = parse(argv)
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 2
    try:
        args.raw = argv
        if args.command != "run":                                  # <site>:A/E/R: a fetched snapshot (round 46 P11),
            from utilities.fetched import fetched                  # never a launch's (V693)
            fetched.read_in_place(args)
        _ask_keep(args)
        if args.command != "setup" and (work := find_work()) is not None:
            if warning := setupmod.expects_warning(work):          # once per command (doc:layout)
                print(warning, file=sys.stderr)
        if (given := args.command != "run" and config_flags(args)):    # V188: the file's own flags; run's: run_argv
            print(f"heimdall: from [heimdall]: {' '.join(given)}", file=sys.stderr)
            if args.plain and view.asked() is None:
                view.ask("plain")
            _ask_keep(args)
        if cli_jobs.wanted(getattr(args, "argv", [])):                           # a long action, watched: a job of its own (round 67.1)
            return cli_jobs.launch(args.argv)
        if view.view("plain") == "console":                        # asked for by name: the command's own page
            from core.cli import app as cli_app
            if (form := cli_app.form_of(args)) is not None:
                return cli_app.open_app(command=form)
        pages = args.command in HEAD_TO_HEAD and args.head_to_head
        working = plot_figures.working_on() if getattr(args, "working", False) else contextlib.nullcontext()
        with statstable.flagged({"head_to_head": args.head_to_head} if pages else {}), working:
            return paneled(args) if args.command in PANELED and view.view() == "dashboard" and not getattr(args, "json", False) \
                else HANDLERS[args.command](args)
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
