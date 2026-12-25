"""A Run's baseline (rank 3): what a configuration gives every point before a point's own values, so that two
runs of one configuration whose swept values alone differ are one Run.

* **The parts** (`baseline_parts`): each tool the chain can name (its tool, its executable's sha256, its base cards' text,
  its table as written), the fixed quantities' values (a fixed card's text, `fixed_cards`), events, threads, the seed rule, the chain as written, `prelim`,
  `pre`, `post`, and the swept quantities' names. Not a swept value, nor what one writes; not `[plot]`, `[stats]`,
  `[report]`, a title, a tag, a description, the file's path or the work dir's.
* **The fingerprint** (`baseline`): the sha256 of the parts, as JSON with sorted keys.
* **The Run a run goes into** (`choose`), for a configuration the runner numbers: the newest of its Runs whose recorded
  `config/baseline.toml` is this baseline, with the same points; else a new number (`append_last`, `occupy_first`).
  That Run with other points asks a question in configuration (`approve`): `o` overwrites it (`configure.remove_points` at
  acceptance), `n` takes the new number, `q` runs nothing.
  `changed_line` counts the points of the Run taken whose inputs changed inside it.

Nothing here is a point's identity: `record.identity_parts` is apart, and no point reruns for a baseline.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sys
import tomllib
from pathlib import Path

from core.errand import quantities as qmod
from core.errand import sweep
from core.errand.config_chain import fragment_tags
from core.errand.config_model import seed_parts
from core.primitives.errors import HeimdallError
from core.primitives.paths import SNAPSHOT, config_name
from .tools import resolve as resolve_path, sharded, units
from .tools_point import dry_run, label_of, name_of, run_folders, serials_taken
from .tools_cards import executable_of, sha256_file
from .tools_folders import folder_of

# a tool table's keys that say how it runs, not what it is given, and a copy's table: never in a baseline
RUNTIME = ("mark", "timeout", "stall_after", "status", "cores", "core_weight", "copy_of", "merges")
#: A tool's fields under the names the Runs on disk hold them by: a baseline is compared with theirs.
STORED = {"uses": "tool", "output": "output_file"}


def _tags(errand, configuration) -> list[str]:
    """Every tool the configuration can run, in order: its chain (a `@quantity` entry by every tool any of its values
    can choose), its pre and post stages, and the tables it generates cards for."""
    tags: list[str] = []
    for group in (*configuration.chain, *configuration.pre, *configuration.post):
        for entry in group:
            if entry.startswith("@") and entry[1:] in errand.quantities:
                tags += [t for v in errand.quantities[entry[1:]].values for t in fragment_tags(v) if t in errand.tools]
            elif entry in errand.tools:
                tags.append(entry)
    tags += [entry.split(":")[0] for entry in configuration.generate_cards if entry.split(":")[0] in errand.tools]
    return list(dict.fromkeys(tags))


def _tool_part(errand, tag: str) -> dict:
    tool = errand.tools[tag]
    folder = folder_of(tool)
    try:
        exe = executable_of(tool, folder, errand.assignment)
        exe_sha = sha256_file(exe) if exe.is_file() else None
    except Exception:                        # not built yet: planning a point says so; a baseline has no binary
        exe_sha = None
    table = {STORED.get(k, k): v for k, v in dataclasses.asdict(tool).items() if k not in RUNTIME and k != "card"}
    return {"tool": tool.uses, "exe_sha256": exe_sha,
            "base_cards": _texts(errand, tool.card, f"[tools.{tag}].card"), "table": table}


def _texts(errand, cards: list, where: str) -> list[str | None]:
    """The cards' texts: a card is what it says, not its name."""
    paths = [resolve_path(card, "card", assignment=errand.assignment, folder=errand.folder, where=where) for card in cards]
    return [path.read_text(encoding="utf-8") if path.is_file() else None for path in paths]


def _swept(configuration) -> list[str]:
    return [name for entry in configuration.vary for name in (entry if isinstance(entry, list) else [entry])]


def baseline_parts(errand, configuration) -> dict:
    """What a Run's every point is given before its own values, as plain values."""
    swept = _swept(configuration)
    fixed = {name: errand.quantities[name].values[index]
             for name, index in qmod.static_values(errand, configuration).items() if name not in swept}
    given = {name: _texts(errand, value if isinstance(value, list) else [value], f"[quantities.{name}]")
             for name, value in fixed.items() if qmod.card_tool(errand.quantities[name])}
    return {"tools": {tag: _tool_part(errand, tag) for tag in _tags(errand, configuration)},
            "fixed": {name: value for name, value in fixed.items() if name not in given},
            **({"fixed_cards": given} if given else {}), "events": configuration.events, "threads": configuration.threads,
            **dict(zip(("seed_type", "manual_seed"), seed_parts(configuration.seed))),
            "chain": configuration.chain, "prelim": configuration.prelim, "pre": configuration.pre,
            "post": configuration.post, "swept": swept}


def digest(parts: dict) -> str:
    """The sha256 of baseline parts, as JSON with sorted keys."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def baseline(errand, configuration) -> str:
    """The sha256 of `baseline_parts`: equal for two runs a Run may hold."""
    return digest(baseline_parts(errand, configuration))


def check_names(errand, plans: list) -> None:
    """A point named as a file or folder of its Run's config/ (the Assignment's config files, snapshot, baseline, a
    tool's base card, the pre and post stages) is refused at plan time: its folder there would clash."""
    taken = {errand.assignment, "snapshot", "baseline", "pre", "post", *(f"{tag}.base" for tag in errand.tools)}
    for plan in plans:
        name = plan.point.name
        if name in taken:
            tags = [errand.quantities[q].tags[i] for q, i in plan.point.choice.items()
                    if q in errand.quantities and i < len(errand.quantities[q].tags)]
            raise HeimdallError(f"{name}: a point named {name} would clash with config/{name}: "
                                f"retag the quantity value {' or '.join(tags) or name}", where=str(errand.path))


def _recorded(folder: Path) -> tuple[str | None, set[str]]:
    """A Run's config/: its baseline's sha256 (None when it has none) and the names of its points (not its stages)."""
    try:
        sha = tomllib.loads((folder / "baseline.toml").read_text(encoding="utf-8")).get("sha256")
    except (OSError, tomllib.TOMLDecodeError):
        return None, set()
    names = set()
    for entry in folder.iterdir() if folder.is_dir() else ():
        try:
            given = tomllib.loads((entry / "point.toml").read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if not given.get("stage"):
            names.add(entry.name)
    return sha, names


def _point_names(errand, configuration) -> list[str]:
    """The configuration's points as its Run's config/ holds them, in order: a sharded configuration's merged points
    (design 22), its shards under them; else the sweep's."""
    points = sweep.points(errand, configuration)
    if sharded(configuration):
        return [u.point.name for u in units(errand, configuration, points)]
    return [p.name for p in points]


def choose(errand, configuration) -> None:
    """The serial of a configuration the runner numbers (doc:errand-file): the newest Run of its label (the latest
    written baseline.toml) whose recorded baseline is this one, when its points are the configuration's; else a new
    number by `serial_mode`. Sets `configuration.serial`, `serial_note` and `serial_lines` (what --plan and the run's
    start say)."""
    sha = baseline(errand, configuration)
    order = _point_names(errand, configuration)
    names = set(order)
    every = sorted(serials_taken(errand, configuration))
    dry = [n for n in every if dry_run(run_folders(errand, dataclasses.replace(configuration, serial=n)).record)]
    taken = [n for n in every if n not in dry]          # a dry run's Run is no Run (round 47 P5)
    matching, bare, lines = [], [], []
    for number in taken:
        folder = run_folders(errand, dataclasses.replace(configuration, serial=number)).config
        recorded, points = _recorded(folder)
        if recorded is None:
            bare.append(name_of(configuration, number))
        elif recorded == sha:
            matching.append(((folder / "baseline.toml").stat().st_mtime, number, points))
    if bare:
        lines.append(f"serial: {', '.join(bare)} {'has' if len(bare) == 1 else 'have'} no recorded baseline: "
                     "run it again")
    if matching:
        _, number, points = max(matching)
        if points == names:
            configuration.serial = number
            configuration.serial_note = f"folder {number:02d}: made with this baseline"
            configuration.serial_lines = [*lines, f"serial: {name_of(configuration, number)} has this baseline: its complete points are skipped"]
            return
        new = dry[0] if dry else _new_number(taken, configuration.serial_mode)
        configuration.serial_offer = Offer(number, configuration, new, configuration.serial_mode,
                                           [n for n in order if n not in points], sorted(points - names))
    else:
        new = dry[0] if dry else _new_number(taken, configuration.serial_mode)
    configuration.serial = new
    configuration.serial_note = (f"folder {new:02d}: a dry run's, taken back" if new in dry else
                                 f"folder {new:02d}: new, by {configuration.serial_mode}" if taken
                                 else f"folder {new:02d}: the first")
    configuration.serial_lines = lines



def _recorded_runs(errand, configuration) -> list[tuple[int, Path, dict | None]]:
    """The label's Runs on disk: (number, its config/, its baseline.toml read, None without one)."""
    out = []
    for number in sorted(serials_taken(errand, configuration)):
        folder = run_folders(errand, dataclasses.replace(configuration, serial=number)).config
        try:
            out.append((number, folder, tomllib.loads((folder / "baseline.toml").read_text(encoding="utf-8"))))
        except (OSError, tomllib.TOMLDecodeError):
            out.append((number, folder, None))
    return out


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def resolve(errand, configuration, reader: str = "plot") -> tuple[int | None, str]:
    """The Run a reader of a configuration takes (doc:errand-file), planning nothing: the newest whose recorded
    baseline is the config's now; else the newest this file last ran into (its snapshot's config, paths.config_name),
    with a line, `<reader>: no Run of <label> has this baseline; drawing <R>, where this file last ran`; else None
    (no Run: the reader's refusal). A tool whose executable is not here takes its sha256 from the newest Run's
    baseline.toml that has it, so a reader needs no tool installed. An integer serial is itself, with no line."""
    if not configuration.serial_auto:
        return configuration.serial, ""
    found = _recorded_runs(errand, configuration)
    if not found:
        return None, ""
    newest = sorted(((_mtime(f / "baseline.toml"), n, data) for n, f, data in found if data), reverse=True)
    parts = baseline_parts(errand, configuration)
    for tag, part in parts["tools"].items():
        if part["exe_sha256"] is None:
            part["exe_sha256"] = next((had for _, _, data in newest
                                       if (had := ((data.get("parts") or {}).get("tools") or {}).get(tag, {}).get("exe_sha256"))),
                                      None)
    sha = digest(parts)
    matching = [n for _, n, data in newest if data.get("sha256") == sha]
    if matching:
        return matching[0], ""
    name, mine = config_name(errand), []
    for number, folder, _ in found:
        try:
            snap = tomllib.loads((folder / SNAPSHOT).read_text(encoding="utf-8")).get("snapshot", {})
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if snap.get("config") == name:
            mine.append((_mtime(folder / SNAPSHOT), number))
    if not mine:
        return None, ""
    number = max(mine)[1]
    return number, (f"{reader}: no Run of {label_of(configuration)} has this baseline; drawing "
                    f"{name_of(configuration, number)}, where this file last ran")



#: How `--why` names a tool's part that differs.
TOOL_PARTS = {"exe_sha256": "executable", "base_cards": "base card", "table": "table", "tool": "tool"}


def differing(parts: dict, other: dict) -> list[str]:
    """What differs between two baselines' parts, in words: each top-level part by its name, a tool's by
    `<tag>'s <part>` (its executable, base card, table), a tool one has and the other not by its tag."""
    out = []
    for key in dict.fromkeys([*parts, *other]):
        if key != "tools":
            if parts.get(key) != other.get(key):
                out.append("fixed card" if key == "fixed_cards" else key)
            continue
        mine, theirs = parts.get("tools") or {}, other.get("tools") or {}
        for tag in dict.fromkeys([*mine, *theirs]):
            if tag not in mine or tag not in theirs:
                out.append(tag)
                continue
            out += [f"{tag}'s {TOOL_PARTS.get(k, k)}" for k in dict.fromkeys([*mine[tag], *theirs[tag]])
                    if mine[tag].get(k) != theirs[tag].get(k)]
    return out


def _held(value):
    """Parts as baseline.toml holds them (record_snapshot._plain writes it): None dropped from tables and lists."""
    if isinstance(value, dict):
        return {k: _held(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_held(v) for v in value if v is not None]
    return value


def nearest(errand, configuration) -> str:
    """`--why`'s line when no Run of the label has this baseline (doc:errand-file): the Run whose baseline differs in
    fewest parts (ties: the newest), and what differs; "" when one matches or none has a recorded baseline."""
    if not configuration.serial_auto:
        return ""
    parts = baseline_parts(errand, configuration)
    sha = digest(parts)
    parts = _held(json.loads(json.dumps(parts, default=str)))
    near = []
    for number, folder, data in _recorded_runs(errand, configuration):
        if not data:
            continue
        if data.get("sha256") == sha:
            return ""
        near.append((len(diff := differing(parts, data.get("parts") or {})), -_mtime(folder / "baseline.toml"), number, diff))
    if not near:
        return ""
    _, _, number, diff = min(near)
    return (f"serial: no Run of {label_of(configuration)} has this baseline; nearest {name_of(configuration, number)}: "
            f"{', '.join(diff) or 'parts the TOML cannot tell apart'}")


@dataclasses.dataclass
class Offer:
    """A Run of this baseline with other points (doc:errand-file): its number, its configuration, the new number an `n` gives,
    the points the config has that it has not (`more`, in the config's order) and those it has that the config has
    not (`fewer`)."""
    number: int
    configuration: object
    new: int
    mode: str
    more: list
    fewer: list

    @property
    def run(self) -> str:
        return name_of(self.configuration, self.number)

    @property
    def fresh(self) -> str:
        """The Run folder a new serial makes."""
        return name_of(self.configuration, self.new)

    @property
    def counts(self) -> str:
        return f"{len(self.more)} more, {len(self.fewer)} fewer"


class Cancelled(HeimdallError):
    """`q` to the question: nothing runs (exit 0, `not run: cancelled`)."""


#: The answers in a command line: what `o` and `n` are when no terminal asks.
ANSWERS = {"overwrite": "o", "new_serial": "n"}


def _names(names: list[str], cut: int = 4) -> str:
    return ", ".join(names) if len(names) <= cut else f"{', '.join(names[:cut])}, … ({len(names)})"


def prompt(offer: Offer, folders) -> list[str]:
    """The question's lines (doc:errand-file): the Run, the points more and fewer (fewer: how many pooled, the Run's own
    and complete), and what each answer does."""
    lines = [f"serial: {offer.run} has this baseline, with other points"]
    if offer.more:
        lines.append(f"{len(offer.more):>4} more:   {_names(offer.more)}")
    if offer.fewer:
        pooled = sum((folders.points / n).is_symlink() for n in offer.fewer)
        complete = sum((folders.points / n / ".complete").is_file() for n in offer.fewer)
        lines.append(f"{len(offer.fewer):>4} fewer:  {_names(offer.fewer)} ({len(offer.fewer)}: {pooled} pooled, "
                     f"{len(offer.fewer) - pooled} its own; {complete} complete)")
    acts = [*([f"remove the {len(offer.fewer)}"] if offer.fewer else []), *([f"append the {len(offer.more)}"] if offer.more else [])]
    return [*lines, f"o  overwrite {offer.run}: {', '.join(acts)}", f"n  a new serial: {offer.fresh} ({offer.mode})",
            "q  do not run"]


def approve(request, errand, configuration, *, ask: bool = True, stdin=None, out=print) -> str:
    """The question a Run of this baseline with other points asks (doc:errand-file), in configuration only, before
    anything runs, queues or detaches: answered by `--overwrite` or `--new-serial`, else asked on a terminal (`ask`),
    else `n` with a line. `o`: the configuration goes into that Run, the points it no longer has to be removed at
    acceptance (`serial_removal`, configure.remove_points); `n`: a new serial; `q` (Ctrl-C, end of input): Cancelled. Returns the answer, "" when
    there is no question."""
    given = [a for flag, a in ANSWERS.items() if getattr(request, flag)]   # a RunRequest: its answers
    if len(given) > 1:
        raise HeimdallError("--overwrite and --new-serial answer one question two ways", hint="give one")
    offer = configuration.serial_offer
    if given and not configuration.numbered and given[0] == "n":
        raise HeimdallError(f"--new-serial gives a Run a new serial, and configuration '{configuration.key}' has one Run: "
                            "no serial names its folder", hint='prefix = ["serial"] numbers its folders, one for each baseline')
    if given and configuration.numbered and not configuration.serial_auto:
        raise HeimdallError(f"--{'overwrite' if given[0] == 'o' else 'new-serial'} answers the question a Run the runner "
                            f"numbers asks, and configuration '{configuration.key}' sets its serial ({configuration.serial})",
                            hint="leave it out, or leave the serial out of the configuration")
    if offer is None:
        return ""
    stdin = stdin or sys.stdin
    folders = run_folders(errand, dataclasses.replace(configuration, serial=offer.number))
    if given:
        answer = given[0]
    elif not ask:                                      # --plan, --why: nothing asked, nothing written
        configuration.serial_lines.append(f"serial: {offer.run} has this baseline, with other points ({offer.counts}): "
                                          f"heimdall run asks; --overwrite or --new-serial answers it (planned here as a "
                                          f"new serial, {offer.fresh})")
        return "n"
    elif not _a_terminal(stdin):
        answer = "n"
        configuration.serial_lines.append(f"serial: {offer.run} has this baseline, with other points ({offer.counts}); no "
                                          f"terminal to ask: a new serial, {offer.fresh} (--overwrite to overwrite)")
    else:
        for line in prompt(offer, folders):
            out(line)
        answer = ""
        while answer not in ("o", "n", "q"):
            out("[o/n/q] ", end="", flush=True)
            try:
                line = stdin.readline()
            except KeyboardInterrupt:
                line = ""
            answer = line.strip().lower() if line else "q"          # Ctrl-C and the end of input: q
    if answer == "q":
        raise Cancelled("not run: cancelled", where=f"{offer.run} has this baseline, with other points ({offer.counts})")
    configuration.serial_answer = answer
    if answer == "o":
        configuration.serial = offer.number
        configuration.serial_note = f"folder {offer.number:02d}: overwritten ({offer.counts})"
        configuration.serial_removal = list(offer.fewer)
        configuration.serial_lines.append(f"serial: overwriting {offer.run}: {len(offer.fewer)} removed, "
                                          f"{len(offer.more)} appended")
    elif given:
        configuration.serial_lines.append(f"serial: {offer.run} has this baseline, with other points ({offer.counts}): "
                                          f"a new serial, {offer.fresh} (--new-serial)")
    return answer


def _a_terminal(stdin) -> bool:
    try:
        return bool(stdin.isatty())
    except (AttributeError, ValueError, OSError):
        return False


def seen(names) -> str:
    """The points a Run holds as configured, as one fingerprint (`--serial-seen`): the sha256 of their sorted names, 16."""
    return hashlib.sha256("\n".join(sorted(names)).encode("utf-8")).hexdigest()[:16]


def held(folder: Path) -> list[str]:
    """The points a Run's config/ records (its stages left out)."""
    return sorted(_recorded(folder / "configs")[1])


def _new_number(taken: list[int], mode: str) -> int:
    if mode == "occupy_first":
        return next(n for n in range(1, len(taken) + 2) if n not in taken)
    return max(taken, default=0) + 1


def changed_line(configuration, plans: list) -> str:
    """The points of the Run taken whose identity differs from what its config/ recorded: they run again in place, a
    pooled one relinked to its new entry (the old one kept), one of the Run's own overwritten. "" when none."""
    changed = []
    for plan in plans:
        try:
            given = tomllib.loads((plan.folders.config / plan.point.name / "point.toml").read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if given.get("identity") != plan.identity:
            changed.append(plan)
    if not changed:
        return ""
    pooled = sum(1 for p in changed if p.library)
    return (f"{len(changed)} point(s) changed inside {plans[0].folders.record.name}: run again in place "
            f"({pooled} relinked, {len(changed) - pooled} overwritten)")
