"""`heimdall library list|verify|prune|adopt|archive|reinstate` (rank 9, round 64 P10b; V487, V488): the points library
and an assignment's archives. Today's `cli_house` `cmd_library`, `cmd_archive`, `cmd_reinstate` and `_ask`, copied
(split): the library is `core.tools.library`, the archive `utilities.archive`. A job of a work dir is going when `runs`
finds one of its Runs live (`rec.going_here`)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from core.cli import view
from core.cli.strict import Parser
from core.primitives import paths
from core.primitives.errors import HeimdallError

#: The library's actions, each with its help (today's `groups.LIBRARY`).
LIBRARY = (("list", "the points library's points, and who links them"),
           ("verify", "the library's points checked: complete for their keys, their links resolving (it reports only)"),
           ("prune", "the library's points no Run links, removed (it only says what it would do unless --yes)"),
           ("adopt", "a Run's complete points taken into the library (it only says what it would do unless --yes)"))


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall library", description="the points library, and an assignment's archives")
    commands = out.add_subparsers(dest="command", required=True)
    for action, about in LIBRARY:
        pool = commands.add_parser(action, help=about)
        if action == "adopt":
            pool.add_argument("scope", metavar="AER", help="the Run <A>/<E>/<R> whose complete points it takes in")
        else:
            pool.add_argument("scope", nargs="?", default="", metavar="A", help="an Assignment (default: every one)")
        if action in ("prune", "adopt"):
            pool.add_argument("--yes", action="store_true", help="do it (without it, it only says what it would do)")
            pool.add_argument("--plan", action="store_true", help="say what it would do (the default); do nothing")
        if action == "prune":
            pool.add_argument("--duplicates", action="store_true", help="also the <name>.adopted-duplicate folders adopt kept")
        if action == "list":
            pool.add_argument("--json", action="store_true", help="the entries as JSON, one object per entry")
        pool.set_defaults(yes=False, plan=False, duplicates=False, json=False)
    packed = commands.add_parser("archive", help="an assignment packed into archives/<A>-<date>.tar.gz (records with its "
                                                 "library, results, reports, a copy of its configs and modules), read back, "
                                                 "then cleared but its configs and modules")
    packed.add_argument("assignment", metavar="A", help="the Assignment")
    packed.add_argument("--plan", action="store_true", help="say what it would pack and clear; write nothing")
    packed.add_argument("--no-logs", action="store_true", help="leave the Runs' logs/ out: cleared with the rest, they are lost")
    packed.add_argument("--keep", action="store_true", help="pack, and clear nothing")
    packed.add_argument("--yes", action="store_true", help="do it without asking for the word archive")
    unpacked = commands.add_parser("reinstate", help="an archive unpacked into a work dir whose assignment holds nothing "
                                                     "(this one, or --into): each member checked before a byte is written")
    unpacked.add_argument("file", metavar="FILE", help="the archive: its path, or its name in the work dir's archives/")
    unpacked.add_argument("--into", metavar="WORKDIR", help="the work dir to unpack it into (default: this one)")
    unpacked.add_argument("--plan", action="store_true", help="say what it would write; write nothing")
    unpacked.add_argument("--yes", action="store_true", help="do it without asking for the word reinstate")
    return out


def _finite(value):
    """A value as JSON holds it (today's `house_render._finite`): a non-finite number as None, inside lists and tables."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def cmd_library(args) -> int:
    """`list`, `verify`, `prune` and `adopt`: `prune` and `adopt` change nothing without `--yes`; `verify` and `list`
    read only. `adopt` and a real prune wait while a job of the work dir goes."""
    from core.cli.rec import nothing_goes
    from core.offices import libraries
    from core.tools import library
    from plots import progress
    if args.yes and args.plan:
        raise HeimdallError("--yes and --plan: one or the other")
    if args.command in ("prune", "adopt") and args.yes:
        nothing_goes("change the library")
    if args.command == "list" and args.json:
        keys = [key for key, _ in library.LIST_COLUMNS]
        print(json.dumps([{key: _finite(row.get(key)) for key in keys} for row in library.list_rows(args.scope)],
                         indent=2, allow_nan=False, ensure_ascii=False))
        return 0
    if args.command == "list" and view.view() == "dashboard" and not args.scope:
        from core.ui.printers import dash
        dash.library(libraries.shelves())
        return 0
    if args.command == "list":
        lines = library.list_lines(args.scope)
    elif args.command == "verify":
        lines, problems = library.verify(args.scope, report=progress.counted(), tally=(tally := {}))
        libraries.note(tally)
        for line in lines:
            print(line)
        return 1 if problems else 0
    elif args.command == "prune":
        lines = library.prune(args.scope, yes=args.yes, duplicates=args.duplicates)
    else:
        from plots.plotdoc import rekey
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


def as_job(args) -> int | None:
    """What was asked and answered here, watched, goes on as a job of its own (core.cli.jobs), told `--yes`; None: here."""
    from core.cli import jobs
    argv = ["library", *getattr(args, "argv", []), "--yes"]
    return jobs.launch(argv) if len(argv) > 2 and jobs.wanted(argv) else None


def cmd_archive(args, line_reader=None) -> int:
    """`heimdall library archive A [--plan] [--no-logs] [--keep] [--yes]` (V488): the assignment's records, results and
    reports, and a copy of its configs and modules, packed into archives/<A>-<date>.tar.gz and read back; then, unless
    --keep, what it packed cleared but configs and modules, and A's .cache/. Refused while a job of the work dir goes."""
    from core.cli.rec import nothing_goes
    from core.tools import record
    from utilities.archive import archive
    work = paths.work_root()
    nothing_goes("archive it", work)
    planned = archive.plan(work, args.assignment, with_logs=not args.no_logs)
    print(f"archive of {args.assignment}: {planned.path}")
    for name, folder in planned.taken.items():
        print(f"  {name:<8} {folder} ({paths.human_size(paths.disk_size(folder))})"
              + (" · a copy, kept" if name in archive.KEPT else ""))
    print(f"  {planned.files} files, {paths.human_size(planned.size)} before compression"
          + (f"; {len(planned.skipped)} left out (the Runs' {'logs, ' if args.no_logs else ''}keys and live state, .partial)" if planned.skipped else ""))
    print("  then cleared: " + (", ".join(str(f) for f in planned.cleared) + (", what was left out with them" if planned.skipped else "")
                               if not args.keep else "nothing (--keep)"))
    if args.plan:
        return 0
    paths.check_free([planned.path.parent], f"the archive of {args.assignment}")
    lost = f", and delete the {len(planned.skipped)} files left out" + (", the Runs' logs among them" if args.no_logs else "")
    if not _ask("archive", f"pack {args.assignment}" + ("" if args.keep else " and clear what it packed"
                                                        + (lost if planned.skipped else "")), args.yes, line_reader):
        print("cancelled: nothing written")
        return 0
    if (code := as_job(args)) is not None:
        return code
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
          f"heimdall library reinstate {planned.path.name} brings it back")
    return 0


def cmd_reinstate(args, line_reader=None) -> int:
    """`heimdall library reinstate FILE [--into WORKDIR] [--plan] [--yes]` (V488): an archive unpacked into a work dir (this
    one by default) whose records/<A>/, results/<A>/ and reports/<A>/ hold nothing (no merging); configs/<A>/ and modules/<A>/ written where absent
    (else put aside in archives/, said). Every member checked before a byte is written."""
    from core.cli.rec import nothing_goes
    from utilities.archive import archive
    work = Path(args.into).resolve() if args.into else paths.work_root()
    if not paths.is_work(work):
        raise HeimdallError(f"{work} is no work dir", hint="heimdall setup makes one")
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
                            hint=f"heimdall library archive {assignment} there first, or reinstate into another work dir (--into)")
    nothing_goes("reinstate", work)
    checked = archive.members(path, manifest)
    print(f"reinstate {assignment} from {path} into {work}: {len(manifest['files'])} files, written "
          f"{manifest.get('written', '?')} by Heimdall {manifest.get('heimdall') or '?'}")
    if args.plan:
        return 0
    if not _ask("reinstate", f"unpack {assignment} into {work}", args.yes, line_reader):
        print("cancelled: nothing written")
        return 0
    if (code := as_job(args)) is not None:
        return code
    written, aside = archive.unpack(path, work, manifest, checked)
    print(f"written: {', '.join(f'{n}/{assignment}' for n in written)}")
    for name in aside:
        print(f"  {name}/{assignment} is there and differs: the archive's copy is in "
              f"{work / archive.FOLDER / (path.name.removesuffix('.tar.gz') + '.configs') / name / assignment}")
    if "modules" in written:
        print("  its module sources are back: heimdall build compiles them, then heimdall show says what is complete")
    return 0


HANDLERS = {**dict.fromkeys([action for action, _ in LIBRARY], cmd_library), "archive": cmd_archive,
            "reinstate": cmd_reinstate}


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    args.argv = argv
    return HANDLERS[args.command](args)
