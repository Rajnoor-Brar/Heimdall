"""The commands' names (rank 5): the sections the help lists them in, which are the console's pages; `library`, the one
command whose actions are commands of the tree; the aliases, each another command's words; and every old name, refused
naming what it is now. parse reads it to list and parse, complete and docs to walk the commands."""

from __future__ import annotations

import argparse
import shutil
import textwrap

from core.primitives.errors import HeimdallError, did_you_mean

#: The commands that hold others: each its actions, in their order. An action's own name is unique in the tree, so
#: `args.command` needs no group.
GROUPS: dict[str, tuple[str, ...]] = {
    "library": ("list", "verify", "adopt", "prune", "archive", "reinstate"),
}

#: What each group is: its line in the help.
ABOUT = {"library": "the points library, and an assignment's archives; alone, it lists the points"}

#: What a group does when no action is named.
ALONE = {"library": "list"}

#: The group each grouped command is in.
GROUP_OF: dict[str, str] = {name: group for group, names in GROUPS.items() for name in names}

#: The library's own actions, each with its help; `archive` and `reinstate` are an assignment's.
LIBRARY = (("list", "the points library's points, and who links them"),
           ("verify", "the library's points checked: complete for their keys, their links resolving (it reports only)"),
           ("prune", "the library's points no Run links, removed (it only says what it would do unless --yes)"),
           ("adopt", "a Run's complete points taken into the library (it only says what it would do unless --yes)"))
LIBRARY_ACTIONS = tuple(action for action, _ in LIBRARY)

#: The help's sections, by the console's pages (`core.ui.commands.RAIL`; test_groups holds the two together).
SECTIONS: dict[str, tuple[str, ...]] = {
    "run": ("run", "plan"),
    "runs": ("runs", "stop", "pause", "resume", "cancel"),
    "watch": ("watch",),
    "jobs": (),                                        # a page alone: its jobs are draw's, build's, the library's
    "results": ("draw", "rank", "report", "overlay"),
    "records": ("show", "log", "diff", "mark", "reproduce", "clean"),
    "library": ("library",),
    "sites": ("site", "retrieve", "unify"),
    "work dir": ("check", "explain", "tools", "build", "hepdata", "setup", "recognise", "context"),
    "machine": ("where", "stack", "image", "bifrost", "docs"),
    "this shell": ("cd", "refresh", "quit", "help"),
}

#: The aliases of `runs`' and `run`'s flags: each its help.
ALIASES = {
    "plan": "what `heimdall run` would do: its points, their identities and command lines; nothing runs",
    "stop": "stop a Run or a job: what runs finishes, nothing new starts; --force ends it at once",
    "pause": "no task of a Run starts until `resume`",
    "resume": "a paused Run goes on",
    "cancel": "one running task of a Run, ended",
    "watch": "a Run or a job, live, until it ends",
}

#: Old commands, and what each is now: refused naming it.
OLD = {"plot": "heimdall draw", "stats": "heimdall draw -s", "status": "heimdall show", "ls": "heimdall show",
       "sites": "heimdall site test", "cluster": "heimdall run … --with slurm",
       **{name: f"heimdall {group} {name}" for name, group in GROUP_OF.items()}}
#: The groups that were, whose commands now stand alone.
OLD_GROUPS = ("utils", "u-res", "u-rec", "u-lib", "u-env")

#: The view flags, which stand right after `heimdall`: each spelling and the view it asks for.
VIEWS = {spelling: view for view in ("plain", "dashboard", "console") for spelling in (f"-{view[0]}", f"--{view[0]}", f"--{view}")}


def spelled(name: str) -> str:
    """A command's full spelling: `heimdall library list`, `heimdall run`."""
    group = GROUP_OF.get(name)
    return f"heimdall {group} {name}" if group else f"heimdall {name}"


def view_of(argv: list[str]) -> tuple[str | None, list[str]]:
    """The view asked for right after `heimdall`, and the rest: the command and its own flags."""
    view = None
    while argv and argv[0] in VIEWS:
        if view not in (None, VIEWS[argv[0]]):
            raise HeimdallError(f"--{view} and --{VIEWS[argv[0]]}: one or the other")
        view, argv = VIEWS[argv[0]], argv[1:]
    for word in argv[1:argv.index("--") if "--" in argv else None]:
        if word in ("--plain", "--dashboard", "--console"):
            raise HeimdallError(f"{word} goes right after heimdall", hint=f"heimdall {word} {' '.join(argv[:1])} …")
    return view, argv


def grouped(top: argparse.ArgumentParser, commands: argparse._SubParsersAction) -> argparse.ArgumentParser:
    """The tree's listing: each command's description its help said in full, a library action's usage its full
    spelling, and the help one section a page of the console."""
    helps = {a.dest: a.help for a in commands._choices_actions}
    commands.helps = helps                                          # each command's one line
    for name, sub_parser in commands.choices.items():
        if not sub_parser.description and helps.get(name):
            sub_parser.description = helps[name][:1].upper() + helps[name][1:] + "."
        sub_parser.prog = spelled(name)
    for group, about in ABOUT.items():
        helps[group] = about
        commands.add_parser(group, description=about[:1].upper() + about[1:] + ".", add_help=False)
    commands._choices_actions[:] = []
    commands.help = argparse.SUPPRESS
    top.formatter_class = argparse.RawDescriptionHelpFormatter
    width = max(len(name) for names in SECTIONS.values() for name in names) + 4
    room = max(min(shutil.get_terminal_size((100, 24)).columns, 160), 60)
    top.epilog = "\n\n".join("\n".join([section, *(textwrap.fill(f"  {name:<{width - 2}}{helps.get(name) or ''}", room, subsequent_indent=" " * width,
                                                               break_on_hyphens=False) for name in names)])
                             for section, names in SECTIONS.items() if names)
    return top


def listing(group: str, helps: dict) -> str:
    """A group's section: `heimdall GROUP`, its line, then each action's name and help (`helps`: each one's line)."""
    width = max(len(n) for n in GROUPS[group]) + 2
    lines = [f"heimdall {group}: {ABOUT[group]}"]
    for name in GROUPS[group]:
        lines.append(f"  {name:<{width}}{helps.get(name) or ''}")
    return "\n".join(lines)


def ungrouped(argv: list[str], helps: dict) -> tuple[list[str], str | None]:
    """The command's own argv and its group: `library list …` is `list …` in library, and `library` alone its ALONE.
    An old name, bare or in its old group, is refused, naming what it is now."""
    word = argv[0]
    if word in GROUPS:
        if len(argv) > 1 and argv[1] in ("-h", "--help"):
            print(listing(word, helps))
            raise SystemExit(0)
        if len(argv) == 1 or argv[1].startswith("-"):
            return [ALONE[word], *argv[1:]], word
        if argv[1] not in GROUPS[word]:
            raise HeimdallError(f"no command '{argv[1]}' in {word}", hint=did_you_mean(argv[1], GROUPS[word])
                                or f"heimdall help {word} lists them")
        return argv[1:], word
    if word in OLD_GROUPS:
        inner = argv[1] if len(argv) > 1 else ""
        if not inner or inner.startswith("-"):
            raise HeimdallError(f"heimdall {word} is gone: its commands stand alone", hint="heimdall help lists them")
        now = OLD.get(inner) or (spelled(inner) if inner in helps else "heimdall help")
        raise HeimdallError(f"heimdall {word} {inner} is {now} now", hint=f"{now} --help" if inner in helps or inner in OLD else "it lists the commands")
    if word in OLD:
        raise HeimdallError(f"heimdall {word} is {OLD[word]} now", hint="heimdall help lists the commands")
    return argv, None


#: A flag a command no longer takes, by (command, flag): its refusal, naming what took its place (round 50 P2.1).
RETIRED = {("run", "--status"): "run --status is gone (round 47): heimdall runs JOB|<A>/<E>/<R> shows a submission",
           ("run", "--cancel"): "run --cancel is gone (round 47): heimdall runs -s JOB|<A>/<E>/<R> cancels a submission",
           ("run", "--sync"): "run --sync is gone (round 47): heimdall runs --sync JOB|<A>/<E>/<R> sends a Run to its clients",
           ("run", "--probe"): "run --probe is gone (round 47): heimdall site test --probe probes this login node's Slurm",
           ("run", "--probe-wait"): "run --probe-wait is gone (round 47): heimdall site test --probe --probe-wait MIN",
           **{(c, "--no-stat-bars"): "--no-stat-bars is gone (round 50): a set's spread over its strata is the strata "
              "view, statistics/<set>/views/strata/" for c in ("draw", "report")},
           ("rank", "--by-page"): "rank --by-page is gone (round 50): rank --by-observable OBS prints one observable's board"}


def refuse_retired(command: str, rest: list[str]) -> None:
    """A retired flag of `command` (RETIRED) in its argv `rest` refused with its own line, before argparse would say
    only "unrecognized arguments"."""
    for token in rest[:rest.index("--") if "--" in rest else None]:
        if (line := RETIRED.get((command, token.split("=", 1)[0]))):
            raise HeimdallError(line, hint=f"heimdall help {command}")
