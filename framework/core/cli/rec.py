"""`heimdall diff|mark|reproduce|clean` (rank 9, round 64 P10b): what Runs recorded, compared, marked, run again
and cleaned. Today's `cli_house` `cmd_mark`, `cmd_clean` and `cmd_reproduce`, and `house.mark_lines`, copied (split)
over the new records: `diff` is `utilities.diff`, `reproduce` `utilities.reproduce`, `clean` `core.offices.clean`.
A job of the work dir is going when `runs` finds one of its Runs live."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.cli.strict import Parser
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, results_root, work_root

AER_HELP = "a Run, <A>/<E>/<R>"


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall", description="records: compare, mark, reproduce and clean what "
                                                                     "runs recorded")
    commands = out.add_subparsers(dest="command", required=True)
    compared = commands.add_parser("diff", help="what two Runs of one Errand did differently: the config each ran with, "
                                                "and each point's identity parts, tool by tool")
    compared.add_argument("first", metavar="AER", help=AER_HELP)
    compared.add_argument("second", metavar="AER", help="the other Run of it: <A>/<E>/<R2>, or its folder <R2> alone")
    compared.add_argument("--points", metavar="SEL", help="these points only (names or globs, comma-separated)")
    compared.add_argument("--full", action="store_true", help="every line of a file's or a point's difference")
    compared.add_argument("--json", action="store_true", help="the same as JSON")
    marked = commands.add_parser("mark", help="a Run's mark and labels: show them, set them (word, or key=value; key= "
                                              "removes), or --clear them")
    marked.add_argument("target", metavar="AER", help=f"{AER_HELP}, or a path under records/ or results/")
    marked.add_argument("words", nargs="*", metavar="WORD", help="a mark to give it (a letter or digit, then letters, "
                                                                 "digits, . _ + -, at most 40), or key=value: a label an "
                                                                 "across page can draw as @key (key= removes it)")
    marked.add_argument("--clear", action="store_true", help="remove its mark and labels")
    again = commands.add_parser("reproduce", help="run a finished point again, from its provenance, beside it")
    again.add_argument("provenance", help="records/…/<point>/provenance.json")
    again.add_argument("--anyway", action="store_true", help="run it even though the setup changed since")
    clean = commands.add_parser("clean", help="remove what the runner made and no plan uses: .partial leftovers and "
                                              ".cache/ (a point's records with --records)")
    clean.add_argument("config", nargs="?", help="one config (default: every config, and the unused caches)")
    clean.add_argument("--plan", action="store_true", help="say what it would do: what it would remove; remove nothing")
    clean.add_argument("-D", "--define", metavar="KEY=VALUE", action="append", default=[], dest="overrides",
                       help="a key set, as run takes it")
    clean.add_argument("--yes", action="store_true", help="delete without asking")
    clean.add_argument("--records", action="store_true",
                       help="also the records no plan has (provenance, identities, completion): asked for even with --yes")
    return out


def going_here(work: Path | None = None) -> list:
    """A work dir's Runs (this one's by default) that `runs` finds live."""
    from core.watcher import runs
    if work is None:
        roots = {(work_root() / "records").resolve(), records_root().resolve()}
    else:
        from utilities.archive import archive
        roots = {(Path(work) / "records").resolve(), archive.roots(Path(work))["records"].resolve()}
    return [entry for entry in runs.scan() if entry.live and entry.records.resolve() in roots]


def nothing_goes(what: str, work: Path | None = None) -> None:
    """Refused while a Run or another job of the work dir is at work: `what` would move files under it."""
    from core.offices import jobs
    if (going := going_here(work)):
        raise HeimdallError(f"a Run of this work dir is going ({going[0].aer})", hint=f"{what} when it has ended (heimdall runs lists it)")
    if (others := jobs.live(work)):
        raise HeimdallError(f"{others[0].name} is at work in this work dir ({others[0].line})",
                            hint=f"{what} when it has ended: heimdall watch {others[0].name}")


def mark_lines(record: Path, words: list[str] | None = None, clear: bool = False) -> list[str]:
    """`heimdall mark RECORD [WORD …] [--clear]` (V223): the folder's mark and labels, or them set or removed, in its record
    (records/<A>/<E>/<R>/mark, the source of truth) and, when the folder has one, its plot document's [source]. A word
    `key=value` sets that label, `key=` removes it, and a bare word is the mark (`mark=<word>`); `--clear` removes all, and a
    mark that stays cleared, so its configuration's `mark` key does not give it again."""
    from core.errand.config_model import check_mark
    from core.tools.record_snapshot import check_label_key, read_labels, write_labels
    from plots.plotdoc import path_of, write_mark
    rel = record.relative_to(records_root())
    words = list(words or [])
    if clear and words:
        raise HeimdallError("a mark to give and --clear: one or the other", hint=f"heimdall mark {rel} --clear")
    had = read_labels(record)
    shown = {k: v for k, v in (had or {}).items() if v}
    if not words and not clear:
        return [f"{rel}: " + ", ".join(f"{k}={v}" if k != "mark" else str(v) for k, v in shown.items()) if shown else f"{rel} has no mark"]
    labels = dict(had or {})
    said = []
    for word in words:
        key, equals, value = word.partition("=")
        if not equals:                                       # a bare word: the mark
            was = labels.get("mark")
            labels["mark"] = check_mark(word, "heimdall mark WORD")
            said.append(f"marked {word}" + (f" (was {was})" if was and was != word else ""))
            continue
        if key != "mark":
            check_label_key(key, f"heimdall mark {word}")
        if value:
            labels[key] = check_mark(value, f"heimdall mark {word}")
            said.append(f"{key} = {value}")
        else:
            labels.pop(key, None)
            said.append(f"{key} removed")
        if key == "mark" and not value:
            labels["mark"] = ""
    if clear:
        labels = {"mark": ""}
    write_labels(record, labels)
    document = path_of(results_root() / rel)
    if document.is_file():
        write_mark(document, labels.get("mark"), {k: v for k, v in labels.items() if k != "mark"})
    if clear:
        gone = [f"its mark {shown['mark']}" if k == "mark" else f"{k}={v}" for k, v in shown.items()]
        return [f"{rel}: " + ", ".join(gone) + " removed" if shown else f"{rel} has no mark"]
    return [f"{rel}: " + ", ".join(said)]


def cmd_diff(args) -> int:
    from utilities.diff import diff
    data = diff.diff(args.first, args.second, [p.strip() for p in args.points.split(",") if p.strip()] if args.points else None,
                     args.full)
    print(json.dumps(data, indent=2) if args.json else "\n".join(diff.lines_of(data)))
    return 0


def cmd_mark(args) -> int:
    """A configuration folder's mark shown, set or removed, in its record (the source of truth) and its plot
    document's [source].mark."""
    from core.tools.targets import log_target
    target, path = args.target, Path(args.target).expanduser().resolve()
    if path.is_relative_to(results_root()) and len(rel := path.relative_to(results_root()).parts) > 3:
        target = str(results_root().joinpath(*rel[:3]))       # into the folder (its plot.toml, plots/): the folder
    folder, point, _ = log_target(target)
    if point is not None:
        raise HeimdallError(f"'{args.target}' names a point: a mark is a configuration folder's",
                            hint=f"heimdall mark {folder.relative_to(records_root())} [NAME]")
    for line in mark_lines(folder, args.words, args.clear):
        print(line)
    return 0


def cmd_reproduce(args) -> int:
    from utilities.reproduce import reproduce
    return reproduce.reproduce(args.provenance, anyway=args.anyway, out=lambda line: print(line, flush=True))


def cmd_clean(args) -> int:
    """The records no plan has (`--records`), `.partial` leftovers and (with no config) the prepare caches no plan
    references. It lists them first, and asks on a terminal (or needs --yes); results/ is never cleaned but for
    `.partial` leftovers, and logs/ (a Run's account) never."""
    from core.cli.show import planned_all
    from core.errand import config as configmod
    from core.offices.configs import config_names
    from core.offices import clean
    from plots import progress
    nothing_goes("clean")
    names = [args.config] if args.config else config_names()
    planned, failed = [], []
    for name in names:
        try:
            keys = list(configmod.load(name, sets=list(args.overrides)).configurations)
        except HeimdallError as error:
            failed.append(f"{name}: {error.message}")
            continue
        done, bad = planned_all(name, keys, args.overrides)
        planned, failed = [*planned, *done], [*failed, *bad]
    if failed and not args.config:
        for line in failed:
            print(f"not planned: {line}")
        raise HeimdallError("every config must plan before a whole clean: one that does not might own what would go",
                            hint="fix it, or clean one config: heimdall clean CONFIG")
    if failed:
        raise HeimdallError(failed[0])
    targets, kept = clean.clean_targets(planned, everything=not args.config, records=args.records,
                                        report=progress.counted())
    for path in targets:
        print(f"remove  {path}")
    for path in kept:
        print(f"kept    {path}   (results are yours: remove by hand if you mean to)")
    for path in clean.older_drawings(planned):
        print(f"kept    {path}   (an older drawing's pages, read by nothing since round 24: remove by hand)")
    if not targets:
        print("nothing to clean")
        return 0
    if args.plan:
        print(f"{len(targets)} to remove (--plan)")
        return 0
    gone = [t for t in targets if (t.is_dir() or t.is_symlink()) and t.is_relative_to(records_root())
            and "points" in t.relative_to(records_root()).parts[3:4]]
    if gone:                                  # records are precious: always asked for, by name; a .partial is no record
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
    freed = clean.remove(targets)
    print(f"removed {len(targets)}, {freed / 1e6:.1f} MB freed")
    return 0


HANDLERS = {"diff": cmd_diff, "mark": cmd_mark, "reproduce": cmd_reproduce, "clean": cmd_clean}


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    return HANDLERS[args.command](args)
