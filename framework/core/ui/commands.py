"""The commands as the app sees them (round 68; design 34 · 01 § The command pages): each read from the CLI's own
parser, so a form cannot fall behind it, and a command's line read (`parse`) and written (`compose`). `core.cli.app`
gives the parser and what each argument's kind is; this module knows neither. Nothing here draws or runs."""

from __future__ import annotations

import argparse
import shlex
from dataclasses import dataclass, field

#: The rail, in order: what one works on, then what it stands on (U1 a).
RAIL = ("run", "runs", "watch", "jobs", "results", "records", "library", "sites", "work dir", "machine")
#: The lower pages' commands, in their chips' order. A new command is on one page or in LEFT_OUT (test_commands).
PAGES: dict[str, tuple[str, ...]] = {
    "results": ("draw", "rank", "report", "overlay"),
    "records": ("show", "log", "diff", "mark", "reproduce", "clean"),
    "library": ("list", "verify", "adopt", "prune", "archive", "reinstate"),
    "sites": ("site", "retrieve", "unify"),
    "work dir": ("check", "explain", "tools", "build", "hepdata", "setup", "recognise", "context"),
    "machine": ("where", "stack", "image", "bifrost", "docs"),
}
#: The commands with no form, and why.
LEFT_OUT = {"cd": "it moves the shell itself", "refresh": "it reloads the shell itself", "quit": "it leaves the shell",
            "help": "its words are the form's", "plan": "run's form has Plan",
            **dict.fromkeys(("stop", "pause", "resume", "cancel"), "a Run's buttons ask it"), "watch": "the Watch page"}
#: What a kind of argument is called on its tag.
TAGS = {"errand": "ERRAND", "errand_file": "ERRAND", "configuration": "CONFIGURATION", "record": "RUN",
        "record_or_run": "RUN", "deep": "RUN", "shown": "RUN", "result": "RUN", "drawing": "RUN", "scope": "RUN", "recipe": "RECIPE",
        "assignment": "ASSIGNMENT", "file": "FILE", "data_file": "FILE", "provenance": "FILE", "dir": "FOLDER",
        "schema_key": "KEY", "tool": "TOOL"}
#: The kinds a Run answers.
RUN_KINDS = ("record", "record_or_run", "deep", "shown", "result", "drawing", "scope")
ERRAND_KINDS = ("errand", "errand_file")
#: What deletes, changes or fetches much: the words of the command that only says it, and those that do it.
TWO_STEPS = {"clean": (("--plan",), ("--yes",)), "prune": ((), ("--yes",)), "adopt": ((), ("--yes",)),
             "archive": (("--plan",), ("--yes",)), "reinstate": (("--plan",), ("--yes",)), "build": (("--plan",), ()),
             "retrieve": (("--plan",), ())}


@dataclass(frozen=True)
class Fixed:
    """The set words of an argument, in their order."""
    words: tuple[str, ...]
    several: bool = False                              # more than one, joined by commas
    numbered: bool = False                             # a word may be given as its number


@dataclass(frozen=True)
class Arg:
    dest: str
    flag: str                                          # '' for a positional; else as it is written (-D, --points)
    names: tuple[str, ...]                             # every spelling
    help: str
    word: str                                          # what it takes, in the help's word
    takes: bool                                        # a value
    many: bool                                         # several, or repeated
    required: bool
    choices: tuple[str, ...] = ()
    kind: str | None = None
    default: str = ""
    bare: bool = False                                 # a flag that may stand without its value
    whole: bool = False                                # another command's own words, all in one field
    several: bool = False                              # more than one of `choices`, in one value joined by commas
    numbered: bool = False                             # a choice may be given as its number

    @property
    def tag(self) -> str:
        return TAGS.get(self.kind or "", self.dest.rstrip("_").replace("_", " ").upper())

    def chosen(self, value: str) -> tuple[str, ...]:
        """The words `value` stands for: those of a joined value, a level's name for its number."""
        words = [w.strip() for w in value.split(",") if w.strip()] if self.several else [value] if value else []
        if self.numbered:
            words = [self.choices[int(w)] if w.isdigit() and int(w) < len(self.choices) else w for w in words]
        return tuple(words)

    def pressed(self, value: str, word: str) -> str:
        """The value once the choice `word` is pressed: chosen or taken back, others kept where several may be."""
        now = self.chosen(value)
        if not self.several:
            return "" if word in now else word
        now = [w for w in now if w != word] if word in now else [*now, word]
        return ",".join([w for w in self.choices if w in now] + [w for w in now if w not in self.choices])


@dataclass(frozen=True)
class Command:
    name: str
    words: tuple[str, ...]                             # as typed after `heimdall`: ("rank")
    help: str
    positionals: tuple[Arg, ...]
    options: tuple[Arg, ...]

    def option(self, name: str) -> Arg | None:
        return next((a for a in self.options if name in a.names), None)


def _arg(action: argparse.Action, kind: str | None, fixed: Fixed | None = None) -> Arg:
    names = tuple(action.option_strings)
    flag = "-D" if "-D" in names else next((n for n in names if n.startswith("--")), names[0] if names else "")
    default = action.default
    given = fixed or Fixed(tuple(str(c) for c in action.choices or ()))
    if given.numbered and isinstance(default, int):
        default = given.words[default]
    return Arg(dest=action.dest, flag=flag, names=names, help=(action.help or "").replace("%%", "%"),
               word=str(action.metavar or action.dest).strip("[]"), takes=not names or action.nargs != 0,
               many=not given.several and (action.nargs in ("+", "*") or isinstance(action, argparse._AppendAction)),
               required=not names and action.nargs not in ("?", "*"),
               choices=given.words, kind=None if fixed else kind,
               default="" if default in (None, False, [], "", 0) else str(default), bare=bool(names) and action.nargs == "?",
               whole=action.dest == "rest", several=given.several, numbered=given.numbered)


def tree(parser: argparse.ArgumentParser, *, kinds: dict, group_of: dict[str, str],
         rest: dict[str, tuple[str, ...]], fixed: dict[tuple[str, str], Fixed] | None = None) -> dict[str, Command]:
    """Every command of `parser` by its name. `rest`: a command whose parser takes only "the rest", and its words.
    `fixed`: the arguments with set words that the parser itself does not say."""
    (sub,) = (a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    helps = getattr(sub, "helps", {}) or {a.dest: a.help for a in sub._choices_actions}
    out = {}
    for name, own in sub.choices.items():
        if name in group_of.values():
            continue
        found = [(a, _arg(a, kinds.get((name, a.dest)), (fixed or {}).get((name, a.dest)))) for a in own._actions
                 if not isinstance(a, argparse._HelpAction) and a.help != argparse.SUPPRESS]
        positionals = [arg for a, arg in found if not a.option_strings]
        if name in rest:
            positionals = [Arg("action", "", (), "what to do", "action", True, False, True, rest[name]),
                           Arg("rest", "", (), "its own words", "words", True, True, False, whole=True)]
        out[name] = Command(name, (group_of[name], name) if name in group_of else (name,), helps.get(name) or "",
                            tuple(positionals), tuple(arg for a, arg in found if a.option_strings))
    return out


@dataclass
class Line:
    """One command as given: its positional words, its options in their order, and what is no option of it."""
    command: Command
    words: list[str] = field(default_factory=list)
    options: list[tuple[str, list[str]]] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)

    def copy(self) -> "Line":
        return Line(self.command, list(self.words), [(f, list(v)) for f, v in self.options], list(self.unknown))

    def has(self, flag: str) -> bool:
        return any(f == flag for f, _ in self.options)

    def values(self, flag: str) -> list[str]:
        return [v for f, given in self.options if f == flag for v in given]

    def without(self, *flags: str) -> "Line":
        out = self.copy()
        out.options = [(f, v) for f, v in out.options if f not in flags]
        return out

    def toggled(self, flag: str) -> "Line":
        if self.has(flag):
            return self.without(flag)
        out = self.copy()
        out.options.append((flag, []))
        return out

    def with_values(self, flag: str, given: list[str]) -> "Line":
        """The option's values (its place kept): several options where it is repeated. None takes it away."""
        out = self.copy()
        at = next((i for i, (f, _) in enumerate(out.options) if f == flag), len(out.options))
        out.options = [(f, v) for f, v in out.options if f != flag]
        arg = self.command.option(flag)
        put = [(flag, [one]) for one in given] if arg is not None and arg.dest in REPEATED else [(flag, given)] if given else []
        out.options[at:at] = put
        return out

    def with_word(self, at: int, value: str) -> "Line":
        """The positional at `at`: a word replaced or added; '' takes it and those after it away."""
        out = self.copy()
        if not value:
            out.words = out.words[:at]
        elif at < len(out.words):
            out.words[at] = value
        else:
            out.words.append(value)
        return out

    def argv(self) -> list[str]:
        at = self.words.index("--") if "--" in self.words else len(self.words)
        out = [*self.command.words, *self.words[:at]]
        for flag, given in self.options:
            if len(given) == 1 and given[0].startswith("-") and flag.startswith("--"):
                out.append(f"{flag}={given[0]}")
            else:
                out += [flag, *given]
        return out + self.unknown + self.words[at:]    # after `--` all is another command's


#: Options given again for each value, never one option with several.
REPEATED = ("overrides", "keep", "package")


def compose(line: Line) -> str:
    return shlex.join(["heimdall", *line.argv()])


def parse(command: Command, text: str) -> Line:
    """`text` as `command`'s line; ValueError says why it is not one (a quote left open, another command)."""
    try:
        words = shlex.split(text)
    except ValueError as error:
        raise ValueError("a quote is left open" if "quotation" in str(error) else str(error)) from None
    if words[:1] == ["heimdall"]:
        words = words[1:]
    if tuple(words[:len(command.words)]) != command.words:
        raise ValueError(f"this form is heimdall {' '.join(command.words)}")
    line = Line(command)
    rest = words[len(command.words):]
    while rest:
        word = rest.pop(0)
        after = command.positionals[len(line.words):][:1]
        if word == "--" or (after and after[0].whole and command.name != "site"):
            line.words += [word, *rest]
            break
        if not word.startswith("-") or word == "-":
            line.words.append(word)
            continue
        name, equals, value = word.partition("=")
        arg = command.option(name)
        if arg is None and word[1] != "-" and (short := command.option(word[:2])) is not None and short.takes:
            line.options.append((short.flag, [word[2:]]))              # -Dkey=value, as argparse reads it
        elif arg is None or equals and not arg.takes:                  # --rerun=false is no --rerun
            line.unknown.append(word)
        elif equals:
            line.options.append((arg.flag, [value]))
        elif not arg.takes:
            line.options.append((arg.flag, []))
        elif arg.many and arg.dest not in REPEATED:
            given = []
            while rest and not rest[0].startswith("-"):
                given.append(rest.pop(0))
            line.options.append((arg.flag, given))
        else:
            line.options.append((arg.flag, [rest.pop(0)] if rest and not rest[0].startswith("--") else []))
    return line


def in_terminal(line: Line) -> bool:
    """A command that asks as it goes, or runs for long: it takes the terminal, and the app waits."""
    name, first = line.command.name, line.words[:1]
    return name == "bifrost" or (name in ("stack", "image") and first == ["build"]) or (name == "site" and first == ["do"]) \
        or (name == "clean" and line.has("--records") and not line.has("--plan"))


def first_step(line: Line) -> tuple[Line, Line | None]:
    """What a press runs, and what `Do it` runs after it (None: the press was all). A command of TWO_STEPS only says
    what it would do first, `--yes` typed or not; `--plan` typed asks for that alone."""
    steps = TWO_STEPS.get(line.command.name)
    if line.command.name == "setup" and line.has("--refresh"):
        steps = ((), ("--yes",))
    if steps is None or line.has("--plan"):
        return line, None
    bare = line.without("--yes")
    say, do = bare.copy(), bare.copy()
    say.options += [(flag, []) for flag in steps[0]]
    do.options += [(flag, []) for flag in steps[1]]
    return say, do


#: The answers a refusal names, offered as buttons: the flag it names → the button. What replaces a Run comes last.
ANSWERS = {"--with-needs": "Run them first", "--new-serial": "New serial", "--rerun": "Run them again", "--yes": "Do it", "--anyway": "Run anyway", "--overwrite": "Overwrite"}


@dataclass(frozen=True)
class Deed:
    """What cannot be taken back, as its popup asks about it: the question, what it does, the button."""
    question: str
    about: str
    yes: str


def deed(line: Line) -> Deed | None:
    """The deed `line` does; None for one that loses nothing, or only says what it would do."""
    name, about = line.command.name, " ".join(line.words)
    if line.has("--plan"):
        return None
    if name == "archive" and line.has("--yes") and not line.has("--keep"):
        return Deed(f"Archive {about}, and clear it?", "Its records, results and reports are packed into archives/, checked, then deleted here."
                    + (" The logs are left out of the archive: they are lost." if line.has("--no-logs") else ""), "Archive and clear")
    if name == "prune" and line.has("--yes"):
        return Deed(f"Delete the unused points{f' of {about}' if about else ''}?", "The points no Run links are deleted, records and products. They do not come back.",
                    "Delete them")
    if name == "clean" and line.has("--yes"):
        return Deed(f"Delete what clean named{f' of {about}' if about else ''}?", "It does not come back.", "Delete it")
    if name == "build" and line.has("--clean"):
        return Deed("Empty the build first?", "Every program and plugin in it is deleted, and compiled again.", "Empty and build")
    if line.has("--overwrite"):
        return Deed("Overwrite what is there?", "The twin's files that changed there are replaced." if name == "site" else
                    "That Run becomes this errand's: its points that the errand has no more are deleted, the new ones added.", "Overwrite")
    return None


def nothing(said: str) -> bool:
    """Whether a command that said what it would do found nothing to do."""
    return any(l.lower().startswith(("nothing to ", "make: nothing to be done")) for l in said.splitlines())


#: What a command that said what it would do may be asked to say again with, beside `Do it`: the button, the flag.
VARIANTS = {"archive": (("Leave the logs out", "--no-logs"), ("Clear nothing", "--keep")), "prune": (("Adopt's duplicates too", "--duplicates"),)}


def variants(line: Line) -> list[tuple[str, Line]]:
    return [(label, line.without("--plan").toggled(flag)) for label, flag in VARIANTS.get(line.command.name, ()) if not line.has(flag)]


def answers(line: Line, said: str) -> list[tuple[str, str]]:
    """(button, flag) for each flag of the command that its refusal (`said`) names as an answer."""
    hint = "\n".join(l for l in said.splitlines()[-12:])
    return [(label, flag) for flag, label in ANSWERS.items()
            if flag in hint and line.command.option(flag) is not None and not line.has(flag)]
