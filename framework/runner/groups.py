"""The command groups (rank 5, cut from cli_parse; V487): which commands sit at the top level and which in a group,
`utils` and the `u-` groups, in one table. cli_parse reads it to parse and list, complete and docs to walk the commands.
A moved command's bare name is a hidden alias until the round that removes them (2027-01-01)."""

from __future__ import annotations

import argparse
import sys

from .errors import HeimdallError, did_you_mean, say_retired

#: Each group and its commands, in the order its section lists them. Every command's own name is unique across them
#: and the top level, so `heimdall help NAME` and `args.command` need no group.
GROUPS: dict[str, tuple[str, ...]] = {
    "utils": ("context", "tools", "explain", "check", "ls", "setup", "recognise", "build", "sites", "hepdata"),
    "u-res": ("stats", "rank", "report", "overlay"),
    "u-rec": ("diff", "mark", "reproduce", "clean"),
    "u-lib": ("list", "verify", "prune", "adopt", "archive", "reinstate"),
    "u-env": ("stack", "image", "where"),
}

#: What each group is: its line in the help.
ABOUT = {
    "utils": "the work dir and its errand files: setup, checks, tools, the schema, HEPData records",
    "u-res": "results: statistics, rankings, reports and overlays of what Runs drew",
    "u-rec": "records: compare, mark, reproduce and clean what runs recorded",
    "u-lib": "the points library, and an assignment's archives",
    "u-env": "this machine: the stack, images, which Heimdall and work dir",
}

#: The group each grouped command is in.
GROUP_OF: dict[str, str] = {name: group for group, names in GROUPS.items() for name in names}

#: The library's actions, once `heimdall library ACTION`, now u-lib's commands (V487), each with its help.
LIBRARY = (("list", "the points library's points, and who links them"),
           ("verify", "the library's points checked: complete for their keys, their links resolving (it reports only)"),
           ("prune", "the library's points no Run links, removed (it only says what it would do unless --yes)"),
           ("adopt", "a Run's complete points taken into the library (it only says what it would do unless --yes)"))
LIBRARY_ACTIONS = tuple(action for action, _ in LIBRARY)

#: Grouped commands that never stood at the top level: no bare alias.
NEW = (*LIBRARY_ACTIONS, "archive", "reinstate", "sites", "hepdata")

#: The moved commands: each bare name still parses, says its new spelling, and goes on 2027-01-01.
MOVED = tuple(name for name in GROUP_OF if name not in NEW)

#: Old commands folded into another's option: what each is now.
FOLDED = {"watch": ("runs", "-w"), "stop": ("runs", "-s")}

#: Old commands that are another's argv now (design 19 D10): `heimdall cluster …` is `heimdall run … --with slurm`,
#: read until 2027-01-01, said once.
SPELLED = {"cluster": ("run", "--with", "slurm")}


def respelled(argv: list[str], at: int) -> list[str]:
    """`cluster X …` (at argv[at]) as `run X … --with slurm`."""
    first, *added = SPELLED[argv[at]]
    return [*argv[:at], first, *argv[at + 1:], *added]


def spelled(name: str) -> str:
    """A command's full spelling: `heimdall u-res stats`, `heimdall run`."""
    group = GROUP_OF.get(name)
    return f"heimdall {group} {name}" if group else f"heimdall {name}"


def _first_word(argv: list[str]) -> int | None:
    """Where an argv's command word is: the first word not an option (`--plain` may come before it)."""
    return next((i for i, word in enumerate(argv) if not word.startswith("-")), None)


def canonical(argv: list[str]) -> list[str]:
    """An argv in the group form: a moved command's bare name (`stats …`) as `u-res stats …`, `library verify …` as
    `u-lib verify …`; any other argv as it is."""
    at = _first_word(argv)
    if at is None:
        return list(argv)
    word, rest = argv[at], argv[at + 1:]
    if word == "library" and rest[:1] and rest[0] in LIBRARY_ACTIONS:
        return [*argv[:at], "u-lib", *rest]
    if word in MOVED:
        return [*argv[:at], GROUP_OF[word], word, *rest]
    if word in SPELLED:
        return respelled(argv, at)
    return list(argv)


def command_of(argv: list[str]) -> str | None:
    """The command an argv runs, whatever its form: `stats` for `u-res stats …` and for `stats …`."""
    form = canonical(argv)
    at = _first_word(form)
    if at is None:
        return None
    if form[at] in GROUPS:
        return form[at + 1] if len(form) > at + 1 else None
    return form[at]


def grouped(top: argparse.ArgumentParser, commands: argparse._SubParsersAction) -> argparse.ArgumentParser:
    """The groups (V487): each command's description its help said in full; a grouped command's usage its full spelling
    (`heimdall u-res stats`); the moved and folded names out of the listing (hidden aliases, which still parse); each
    group a word of the listing, and a section of the help's end listing its commands."""
    helps = {a.dest: a.help for a in commands._choices_actions}
    commands.helps = helps                                          # each command's one line, hidden ones' too
    for name, sub_parser in commands.choices.items():
        if not sub_parser.description and helps.get(name):
            sub_parser.description = helps[name][:1].upper() + helps[name][1:] + "."
        if name in GROUP_OF:
            sub_parser.prog = spelled(name)
    hidden = {*GROUP_OF, *FOLDED}
    commands._choices_actions[:] = [a for a in commands._choices_actions if a.dest not in hidden]
    for group, about in ABOUT.items():
        commands.add_parser(group, help=about, description=about[:1].upper() + about[1:] + ".",
                            add_help=False)                     # its word: parse reads the command after it
    top.formatter_class = argparse.RawDescriptionHelpFormatter
    top.epilog = "\n\n".join(listing(group, helps) for group in GROUPS)
    return top


def listing(group: str, helps: dict) -> str:
    """A group's section: `heimdall GROUP`, its line, then each command's name and help (`helps`: each one's line)."""
    width = max(len(n) for n in GROUPS[group]) + 2
    lines = [f"heimdall {group}: {ABOUT[group]}"]
    for name in GROUPS[group]:
        lines.append(f"  {name:<{width}}{helps.get(name) or ''}")
    return "\n".join(lines)


def ungrouped(argv: list[str], worker: bool, helps: dict) -> tuple[list[str], str | None]:
    """The command's own argv and its group (V487): `u-res stats …` is `stats …` in u-res; a bare group lists its
    commands. A moved name typed bare (`stats …`, `library verify …`) still runs, and on a terminal says its new
    spelling once (never in a worker: its log is the job's); a folded one (`watch`) says the option it is now."""
    word = argv[0]
    if word in GROUPS:
        if len(argv) == 1 or argv[1] in ("-h", "--help"):
            print(listing(word, helps))
            raise SystemExit(0)
        if argv[1] not in GROUPS[word]:
            raise HeimdallError(f"no command '{argv[1]}' in {word}", hint=did_you_mean(argv[1], GROUPS[word])
                                or f"heimdall {word} lists them")
        return argv[1:], word
    if word == "library":
        if not argv[1:] or argv[1] not in LIBRARY_ACTIONS:
            raise HeimdallError("heimdall library is heimdall u-lib now: list, verify, prune, adopt, archive, reinstate",
                                hint="heimdall u-lib lists them")
        now(spelled(argv[1]), worker)
        return argv[1:], "u-lib"
    if word in NEW:
        raise HeimdallError(f"no command '{word}'", hint=f"did you mean '{spelled(word)}'?")
    if word in SPELLED:
        if not worker:
            say_retired(f"heimdall {word}", "heimdall " + " ".join(SPELLED[word]))
        return respelled(argv, 0), None
    if word in MOVED:
        now(spelled(word), worker)
    elif word in FOLDED:
        now("heimdall " + " ".join(FOLDED[word]), worker)
    return argv, GROUP_OF.get(word)


def now(spelling: str, worker: bool) -> None:
    """A hidden alias's one line (V487): on a terminal only, and never in a worker."""
    if not worker and sys.stderr.isatty():
        print(f"now {spelling} (the old name goes on 2027-01-01)", file=sys.stderr)


#: A flag a command no longer takes, by (command, flag): its refusal, naming what took its place (round 50 P2.1).
RETIRED = {("run", "--status"): "run --status is gone (round 47): heimdall runs JOB|<A>/<E>/<R> shows a submission",
           ("run", "--cancel"): "run --cancel is gone (round 47): heimdall runs -s JOB|<A>/<E>/<R> cancels a submission",
           ("run", "--sync"): "run --sync is gone (round 47): heimdall runs --sync JOB|<A>/<E>/<R> sends a Run to its clients",
           ("run", "--probe"): "run --probe is gone (round 47): heimdall utils sites --probe probes this login node's Slurm",
           ("run", "--probe-wait"): "run --probe-wait is gone (round 47): heimdall utils sites --probe --probe-wait MIN",
           **{(c, "--no-stat-bars"): "--no-stat-bars is gone (round 50): a set's spread over its strata is the strata "
              "view, statistics/<set>/views/strata/" for c in ("plot", "stats", "report")},
           ("rank", "--by-page"): "rank --by-page is gone (round 50): rank --by-observable OBS prints one observable's board"}


def refuse_retired(command: str, rest: list[str]) -> None:
    """A retired flag of `command` (RETIRED) in its argv `rest` refused with its own line, before argparse would say
    only "unrecognized arguments"."""
    for token in rest[:rest.index("--") if "--" in rest else None]:
        if (line := RETIRED.get((command, token.split("=", 1)[0]))):
            raise HeimdallError(line, hint=f"heimdall help {command}")
