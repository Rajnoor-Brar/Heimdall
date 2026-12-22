"""What a form has been given (round 68): a field for each value of each argument, blank ones too, and the flags that are
lit. The line is made of the fields that are filled; a line typed or picked elsewhere fills them. Nothing here draws."""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field

from core.ui.commands import Arg, Command, Line

#: An argument that repeats starts with one field, but where one alone says little.
STARTS = {"overlay": 2}


@dataclass
class Given:
    command: Command
    fields: dict[str, list[str]] = field(default_factory=dict)     # an argument's name → its fields
    lit: list[str] = field(default_factory=list)                   # the flags chosen, a value given or not

    def __post_init__(self) -> None:
        for arg in self.command.positionals:
            self.fields.setdefault(name_of(arg), [""] * self.least(arg))

    def least(self, arg: Arg) -> int:
        """The fields an argument has while nothing is given."""
        if not arg.many or arg.whole:
            return 1
        return max(int(arg.required), STARTS.get(self.command.name, 0)) if not arg.flag else 1

    def of(self, arg: Arg) -> list[str]:
        """The values given for `arg`: its filled fields; one field's own words, after `--` where the command wants it."""
        if arg.whole:
            words = split(self.fields[name_of(arg)][0])
            return ["--", *words] if words and self.command.name == "site" else words
        return [v for v in self.fields.get(name_of(arg), []) if ready(arg, v)]

    def shown(self, arg: Arg) -> list[str]:
        """Its fields; none for a flag that is not lit."""
        return self.fields.get(name_of(arg), []) if not arg.flag or arg.flag in self.lit else []

    # ── the fields change ──

    def put(self, arg: Arg, at: int, value: str) -> None:
        self.fields[name_of(arg)][at] = value

    def press(self, arg: Arg) -> None:
        """A flag lit, or put out; its value waits for the next time."""
        if arg.flag in self.lit:
            self.lit.remove(arg.flag)
            return
        self.lit.append(arg.flag)
        if arg.takes and not self.fields.get(arg.flag):
            self.fields[arg.flag] = [""]

    def count(self, arg: Arg, by: int) -> None:
        """One field more or less: the last blank one goes first. A flag without any is put out."""
        fields = self.fields.setdefault(name_of(arg), [])
        if by > 0:
            fields.append("")
        elif len(fields) > (0 if arg.flag else int(arg.required)):
            blank = [n for n, v in enumerate(fields) if not v.strip()]
            fields.pop(blank[-1] if blank else -1)
        if arg.flag and not fields and arg.flag in self.lit:
            self.lit.remove(arg.flag)

    def pick(self, arg: Arg, at: int | None, value: str) -> int | None:
        """A value picked for the field `at`, else for a blank one, else for a new one; one that is given already is
        taken away. The field to go on with: the next blank one."""
        fields = self.fields.setdefault(name_of(arg), [""])
        if not arg.many:
            fields[:] = [value]
            return None
        if value in fields and (at is None or fields[at] in (value, "")):
            fields[fields.index(value)] = ""
            return None
        if at is None or at >= len(fields):
            at = fields.index("") if "" in fields else len(fields)
        fields[at:at + 1] = [value]
        return next((n for n in [*range(at + 1, len(fields)), *range(at)] if not fields[n].strip()), None)

    # ── the line ──

    def line(self, before: Line) -> Line:
        """The filled fields and the lit flags as a line, its options in the order they were in `before`."""
        out = Line(self.command, unknown=list(before.unknown))
        for arg in self.command.positionals:
            given = self.of(arg)
            if not given:
                break                                  # what follows it would be read in its place
            out.words += given
        places = [f for f, _ in before.options]
        for flag in sorted(self.lit, key=lambda f: places.index(f) if f in places else len(places)):
            arg = self.command.option(flag)
            if not arg.takes or (arg.bare and not self.of(arg)):
                out.options.append((flag, []))
            else:
                out = out.with_values(flag, self.of(arg))
        return out

    def read(self, line: Line) -> None:
        """A line that came from elsewhere: its values in the fields, the blank fields kept."""
        words = list(line.words)
        for arg in self.command.positionals:
            given = words[:] if arg.many else words[:1]
            del words[:len(given)]
            self._fill(arg, given)
        for arg in self.command.options:
            if line.has(arg.flag):
                if arg.flag not in self.lit:
                    self.lit.append(arg.flag)
                if arg.takes:
                    self._fill(arg, line.values(arg.flag))
            elif arg.flag in self.lit and (not arg.takes or self.of(arg)):
                self.lit.remove(arg.flag)              # the line has it no more; one still without a value stays
                self.fields.pop(arg.flag, None)

    def _fill(self, arg: Arg, given: list[str]) -> None:
        fields = self.fields.setdefault(name_of(arg), [])
        if arg.several and len(given) > 1:             # given again for each: one value
            given = [",".join(given)]
        if arg.whole:
            if self.of(arg) != given:
                fields[:] = [shlex.join(given[1:] if given[:1] == ["--"] else given)]
            return
        if self.of(arg) != given or not fields:
            fields[:] = given + [""] * (max(len(fields), self.least(arg)) - len(given))

    def wants(self) -> tuple[Arg, int] | None:
        """The first field that must be filled before the line runs: a required argument's, or a lit flag's."""
        for n, arg in enumerate(self.command.positionals):
            later = any(self.of(a) for a in self.command.positionals[n + 1:])
            if not self.of(arg) and (arg.required or later):
                return arg, 0
        for flag in self.lit:
            arg = self.command.option(flag)
            if arg.takes and not arg.bare and not self.of(arg):
                return arg, 0
        return None


def split(text: str) -> list[str]:
    """`text` as a shell's words; as spaces part it while a quote is open."""
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def name_of(arg: Arg) -> str:
    return arg.flag or arg.dest


def ready(arg: Arg, value: str) -> bool:
    """A field that counts as filled; a `-D` once it has a key and a value."""
    if arg.flag == "-D":
        key, _, given = value.partition("=")
        return bool(key.strip() and given.strip())
    return bool(value.strip())
