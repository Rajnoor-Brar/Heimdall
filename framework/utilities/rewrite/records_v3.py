"""One job: a work dir of Heimdall 2's records rewritten once for this one (rank 6; design 02 § Old Runs, docs/rules/work.md
§ Rewriting a work dir), a dry run first:

    records_v3.py <work dir> --dry-run          what each old Run would become, its identities checked; nothing written there
    records_v3.py <work dir>                    each old Run rewritten, once its identities are checked
    records_v3.py <work dir> --accept AER       that Run too, though points of it are not what they plan to now
    records_v3.py <work dir> --verify all|AER   rewritten Runs planned again, against their identities
    records_v3.py <work dir> --configs [--dry-run]   the retired key in the work dir's own errand files

A Run: `config/` becomes `configs/`, last, so a Run is an old one until it is whole and an interrupted rewrite is
finished by the next. A point of its own takes in its working folder (`logs/<p>/` into `points/<p>/`); a point, or a
merged point's shard, that is a link into the library stays that link and is never followed: its working folder goes to
`logs/000-imported/work/`. `launches/`, `cluster/`, `run.jsonl` and `log/` go to `logs/000-imported/`; each
`attempts.jsonl` is read into the tries of a new `live/work.db`, as launch 0. Nothing is written over: a name both
folders have goes to `000-imported/work/`, and is said. `points.json` names the folders where they are now.

`parallelism` (`core.errand.schema.RETIRED`) becomes `[local] workers`, by lines, the rest of a file's text kept; each
file changed is kept as it was. It is in no identity.

A Run's identities are checked before anything of it is moved: each point's `identity.json` against the point planned
again from the Run's own files, and its `.complete` against `identity.json`. A difference leaves that Run as it is.
What was stale before is said, not refused: a point made with settings its tool folder now calls inert, with another
executable, or before its Run was last configured (`_check`). A Run whose files plan otherwise than the Heimdall that
ran it planned them is rewritten only when `--accept` names it, and `000-imported/accepted.json` keeps which points.

Each session writes its record, named by its time, to `<forge>/rewrites/records_v3/` ($HEIMDALL_REWRITES)."""

from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import shutil
import socket
import sys
import time
import tomllib
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):                              # run by its path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.errand import config as configmod  # noqa: E402
from core.errand import schema, sweep  # noqa: E402
from core.errand.quantities import load_master  # noqa: E402
from core.execution import workdb  # noqa: E402
from core.offices.configs import config_names  # noqa: E402
from core.primitives import fileio, paths, processes  # noqa: E402
from core.primitives.errors import HeimdallError  # noqa: E402
from core.primitives.spec import Outcome, TaskSpec, ToolOutcome, encode  # noqa: E402
from core.tools import cards, identity, planning, record_snapshot, tools, tools_folders  # noqa: E402
from core.tools.old_runs import IMPORTED, NEW, OLD, is_old  # noqa: E402
from core.tools.request import RunRequest  # noqa: E402

REPORTS_VAR = "HEIMDALL_REWRITES"
SHOWN = 4                                                  # points named of a Run that differs; its record has them all
KEY = "parallelism"
ATTEMPTS, ACCEPTED = "attempts.jsonl", "accepted.json"
#: What an old Run's folder may hold: what goes to 000-imported/, and what stays where it is.
ACCOUNT = ("launches", "cluster", "run.jsonl", "log")
KEPT = ("points", "points.json", "unified.toml", record_snapshot.MARK_FILE)
#: This Heimdall's own, there only when a rewrite was interrupted.
OURS = ("live",)
VERDICTS = {"ok": "done", "failed": "failed"}              # else: cancelled (stopped, paused)


# ── the retired key ─────────────────────────────────────────────────────────────────────────────────────────

def _read(text: str, where: str) -> dict:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"{where} is not TOML: {error}", where=where, hint="it is left as it is; mend it first") from None


def _holders(data: dict) -> dict[tuple, object]:
    """Each table the key was read in (`_retired`'s) that has it: its path and the key's value."""
    tables = {("errand",): data.get("errand"),
              **{("cfgs", name): table for name, table in (data.get("cfgs") or {}).items()}}
    return {at: table[KEY] for at, table in tables.items() if isinstance(table, dict) and KEY in table}


def _at(data: dict, path: tuple) -> dict:
    for part in path:
        data = data.setdefault(part, {})
    return data


def _moved(data: dict, at: tuple) -> dict:
    """`data` with the key of the table `at` where it is read now; a `workers` there already wins."""
    out = json.loads(json.dumps(data, default=str))
    value = _at(out, at).pop(KEY)
    _at(out, ("local",) if at == ("errand",) else (*at, "local")).setdefault("workers", value)
    return out


def _plain(data: dict) -> dict:
    return json.loads(json.dumps(data, default=str))


def retire(text: str, where: str) -> tuple[str, list[str]]:
    """An errand file's text with `parallelism` as `[local] workers`, and what to know of it. A line is taken for the
    key only when the file without it is the file without the key, so a string that says it is left; the result is read
    again and must be the file with the key moved, or the file is refused."""
    data, notes = _read(text, where), []
    holders = _holders(data)
    if not holders:
        return text, notes
    for at in holders:
        wanted = _moved(data, at)
        text = _one(text, data, at, wanted, where)
        data = _read(text, where)
        if at == ("errand",) and wanted["local"]["workers"] != holders[at]:
            notes.append(f"{where}: [local] workers was there already and is kept; [errand] {KEY} was {holders[at]}")
    if isinstance(data.get("slurm"), dict):
        notes.append(f"{where}: it has a [slurm] table, and {KEY} set a job's cores too: [slurm] sizes does now")
    return text, notes


def _one(text: str, data: dict, at: tuple, wanted: dict, where: str) -> str:
    lines = text.splitlines(keepends=True)
    without = _plain(data)
    _at(without, at).pop(KEY)
    for n, line in enumerate(lines):
        found = re.match(rf"\s*(?:[\w.\"'-]+\.)?{KEY}\s*=\s*(.*?)\s*$", line)
        if not found:
            continue
        rest = [*lines[:n], *lines[n + 1:]]
        try:
            if _plain(tomllib.loads("".join(rest))) != without:
                continue
        except tomllib.TOMLDecodeError:
            continue
        indent = line[: len(line) - len(line.lstrip())]
        end = "\r\n" if line.endswith("\r\n") else "\n"
        for new in _places(lines, rest, n, at, found[1], indent, end):
            with contextlib.suppress(tomllib.TOMLDecodeError):
                if _plain(tomllib.loads(new)) == wanted:
                    return new
    raise HeimdallError(f"{where}: [{'.'.join(at)}] {KEY} could not be moved by its line", where=where,
                        hint=f"write it by hand: {schema.RETIRED[KEY]}")


def _places(lines: list[str], rest: list[str], n: int, at: tuple, value: str, indent: str, end: str):
    """The text with the key at each place it may go, the best first."""
    if at != ("errand",):                                  # in its place, as a dotted key
        yield "".join([*lines[:n], f"{indent}local.workers = {value}{end}", *lines[n + 1:]])
    header = "local" if at == ("errand",) else f"cfgs.{at[1]}.local"
    for i, line in enumerate(rest):                        # under the table there already
        if re.match(rf"\s*\[\s*{re.escape(header)}\s*\]", line):
            yield "".join([*rest[: i + 1], f"workers = {value}{end}", *rest[i + 1:]])
    yield "".join(rest)                                    # a `workers` there already
    body = "".join(rest)
    yield body + ("" if body.endswith("\n") or not body else end) + f"{end}[{header}]{end}workers = {value}{end}"


def _sets(entries: list[str]) -> list[str]:
    """A Run's -D overrides, the key as it is said now."""
    out = []
    for entry in entries:
        name, eq, value = entry.partition("=")
        parts = name.strip().split(".")
        if parts in ([KEY], ["errand", KEY]):
            name = "local.workers"
        elif parts[-1] == KEY and parts[0] == "cfgs":
            name = ".".join([*parts[:-1], "local", "workers"])
        out.append(name + eq + value)
    return out


def new_files(config: Path, label: str) -> tuple[dict[str, str], list[str]]:
    """The TOMLs of a Run's config/ that change, each with its new text, by their path in it; and what to know."""
    out, notes = {}, []
    for path in sorted(config.rglob("*.toml")):
        rel = path.relative_to(config).as_posix()
        if rel in (record_snapshot.SNAPSHOT, record_snapshot.BASELINE) or path.name == record_snapshot.POINT:
            continue
        text = path.read_bytes().decode("utf-8")            # its line ends as they are
        new, said = retire(text, f"{label}/{OLD}/{rel}")
        notes += said
        if new != text:
            out[rel] = new
    snap = config / record_snapshot.SNAPSHOT
    if snap.is_file():
        text = new = snap.read_text(encoding="utf-8")
        data = _read(text, f"{label}/{OLD}/{record_snapshot.SNAPSHOT}")
        for rel, changed in out.items():                   # its files' sha256: of the files as they are now
            old = hashlib.sha256((config / rel).read_bytes()).hexdigest()
            if data.get("files", {}).get(rel) == old:
                new = new.replace(old, hashlib.sha256(changed.encode("utf-8")).hexdigest())
        sets = (data.get("snapshot") or {}).get("sets") or []
        for old, said in zip(sets, _sets(sets)):
            if said != old:
                new = new.replace(json.dumps(old), json.dumps(said))
        if [*_sets(sets)] != (_read(new, str(snap)).get("snapshot") or {}).get("sets", []):
            raise HeimdallError(f"{label}: its snapshot's -D {KEY} could not be moved", where=str(snap))
        if new != text:
            out[record_snapshot.SNAPSHOT] = new
    return out, notes


# ── an old Run's identities ─────────────────────────────────────────────────────────────────────────────────

@dataclass
class Checked:
    counts: Counter = field(default_factory=Counter)       # equal, stale, unfinished
    wrong: dict[str, str] = field(default_factory=dict)    # a point's name → what of it differs
    odd: dict[str, str] = field(default_factory=dict)      # its identity, of those `--accept` may take
    unplanned: str = ""

    def line(self) -> str:
        said = ", ".join(f"{self.counts[k]} {w}" for k, w in (("equal", "equal"), ("stale", "stale before"), ("accepted", "accepted"),
                         ("unfinished", "without an identity")) if self.counts[k])
        return f"cannot be planned again: {self.unplanned}" if self.unplanned else f"identities: {said or 'none to check'}"


def _sha(parts: dict) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _parts(plan, *, shown: bool = False, exes: dict | None = None) -> dict:
    """What a plan's identity hashes. `shown`: with the card settings its tool folders call inert, as Heimdall 2 hashed
    them once; `exes`: each tool's executable's sha256 as recorded, the machine's own apart."""
    out = json.loads(json.dumps(identity.identity_parts(plan), default=str))
    for tool in out["tools"]:
        step = plan.rendered[tool["tag"]]
        rules = step.folder.spec.get("card", {})
        if shown and step.card_sources and "card" in tool:
            tool["card"] = cards.write(cards.merge(step.card_sources, rules), rules)
        if exes and tool["tag"] in exes and "exe_sha256" in tool:
            tool["exe_sha256"] = exes[tool["tag"]]
    if plan.shards:
        out["shards"] = [_sha(_parts(s, shown=shown, exes=exes)) for s in plan.shards]
    return out


def check(record: Path, config: Path) -> Checked:
    """The Run's points planned again from `config` (its own, or the staged copy) against its records."""
    out = Checked()
    try:
        snap = record_snapshot.SNAPSHOT
        read = _read((config / snap).read_text(encoding="utf-8"), str(config / snap)).get("snapshot", {})
        with paths.configs_at(config):
            paths.forget_work()
            planned = planning.build_plans(RunRequest(config=read["config"], configuration=read["configuration"],
                                                      overrides=tuple(read.get("sets", [])), into=record, as_configured=True),
                                           read["configuration"])
    except HeimdallError as error:
        out.unplanned = _said(error).replace(str(config), str(record / NEW))
        return out
    except OSError as error:
        out.unplanned = str(error)
        return out
    accepted = _first(record / "logs" / IMPORTED / ACCEPTED)
    for plan in planned.every:
        _check(out, plan, plan.point.name, record / "points" / plan.point.name, config, accepted)
        for shard in plan.shards:
            tag = shard.point.name.rsplit("/", 1)[-1]
            _check(out, shard, f"{plan.point.name}/shards/{tag}", record / "points" / plan.point.name / "shards" / tag, config, accepted)
    return out


def _check(out: Checked, plan, name: str, at: Path, config: Path, accepted: dict) -> None:
    """One point's record against its plan. Equal; or stale before the rewrite, which its Run's own files say: its
    identity, or the one its Run was last configured with (`point.toml`), is this plan's as Heimdall 2 hashed it, or
    with the executables it ran; or a difference."""
    try:
        parts = json.loads((at / "identity.json").read_text(encoding="utf-8"))
    except OSError:
        out.counts["unfinished"] += 1
        return
    parts.pop("format", None)
    sha = _sha(parts)
    marker = (at / ".complete").read_text(encoding="utf-8").strip() if (at / ".complete").is_file() else None
    if marker is not None and marker != sha:
        out.wrong[name] = f"its .complete holds {marker[:12]}, its identity.json is {sha[:12]}"
        return
    if sha == plan.identity:
        out.counts["equal"] += 1
        return
    exes = {t.get("tag"): t.get("exe_sha256") for t in parts.get("tools", ())}
    planned = {_sha(_parts(plan, shown=shown, exes=ran)) for shown in (False, True) for ran in (None, exes)}
    given = _first_toml(config / name / record_snapshot.POINT).get("identity")
    if sha in planned or given in planned:
        out.counts["stale"] += 1
        return
    if accepted.get(name) == sha:
        out.counts["accepted"] += 1
        return
    differ = min((_differ(parts, _parts(plan, shown=shown)) for shown in (False, True)), key=len)     # the nearer form
    out.wrong[name] = f"its identity is {sha[:12]}, planned again {plan.identity[:12]} ({'; '.join(differ[:4])})"
    out.odd[name] = sha


def _differ(was: dict, now: dict) -> list[str]:
    """What differs between two identities' parts: a part by its name, a tool's card by its lines."""
    out = [k for k in sorted({*was, *now} - {"tools"}) if was.get(k) != now.get(k)]
    tools = [{t.get("tag"): t for t in parts.get("tools", ())} for parts in (was, now)]
    for tag in sorted({*tools[0], *tools[1]}, key=str):
        a, b = tools[0].get(tag, {}), tools[1].get(tag, {})
        for key in sorted({*a, *b}):
            if a.get(key) == b.get(key):
                continue
            if key == "card" and isinstance(a.get(key), list) and isinstance(b.get(key), list):
                out += [f"{tag}: now '{line}'" for line in b[key] if line not in a[key]]
                out += [f"{tag}: was '{line}'" for line in a[key] if line not in b[key]]
            else:
                out.append(f"{tag}'s {key}")
    return out


def _first_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


# ── one Run ─────────────────────────────────────────────────────────────────────────────────────────────────

@dataclass
class Plan:
    record: Path
    aer: str
    moves: list[tuple[Path, Path]] = field(default_factory=list)
    files: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    checked: Checked = field(default_factory=Checked)
    manifest: str | None = None                            # its points.json, where that names what moves

    def lines(self) -> list[str]:
        return [f"{self.aer}: {len(self.moves)} moved, {len(self.files)} file(s) changed; {self.checked.line()}",
                *(f"  {n}" for n in self.notes)]


def plan_run(record: Path, records: Path, scratch: Path) -> Plan:
    """What the Run's rewrite does, its identities checked over a copy of its config/; refused when its folder holds
    what no old Run has."""
    aer = record.relative_to(records).as_posix()
    out = Plan(record, aer)
    if (record / NEW).exists():
        raise HeimdallError(f"{aer} has a {OLD}/ and a {NEW}/", where=str(record), hint="one of the two is not this Run's")
    logs = record / "logs"
    unknown = [p.name for p in record.iterdir() if p.name not in (OLD, "logs", *ACCOUNT, *KEPT, *OURS)
               and not p.name.endswith(".tmp")]
    if unknown:
        raise HeimdallError(f"{aer} holds what no Heimdall 2 Run does: {', '.join(sorted(unknown))}", where=str(record))
    out.notes += [f"{p.name}: left where it is, from a write that did not end" for p in sorted(record.glob("*.tmp"))]
    imported = logs / IMPORTED
    for name in ACCOUNT:
        if (record / name).exists():
            out.moves.append((record / name, imported / name))
    for entry in sorted(logs.iterdir()) if logs.is_dir() else ():
        if entry.name in (IMPORTED, ATTEMPTS):
            continue
        own = record / "points" / entry.name
        if entry.is_dir() and own.is_dir() and not own.is_symlink():
            _merge(entry, own, imported / "work" / entry.name, out)
        else:
            out.moves.append((entry, imported / "work" / entry.name))
    out.manifest = _manifest(record, aer)
    out.files, notes = new_files(record / OLD, aer)
    out.notes += notes
    staged = scratch / "staged"
    shutil.rmtree(staged, ignore_errors=True)
    shutil.copytree(record / OLD, staged)
    for rel, text in out.files.items():
        (staged / rel).write_bytes(text.encode("utf-8"))
    out.checked = check(record, staged)
    return out


def _manifest(record: Path, aer: str) -> str | None:
    """points.json with its errand file in configs/ and each point's working folder (`output`) where the moves put it;
    None: nothing of it names either."""
    try:
        text = (record / "points.json").read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    new = json.loads(text)
    if isinstance(new.get("config_file"), str):
        new["config_file"] = new["config_file"].replace(f"/{aer}/{OLD}/", f"/{aer}/{NEW}/")
    for point in new.get("points") or []:
        top, found, name = str(point.get("output") or "").rpartition(f"/{aer}/logs/")
        if not found or "/" in name:
            continue
        own = record / "points" / name
        kept = own.is_dir() and not own.is_symlink()
        point["output"] = f"{top}/{aer}/" + (f"points/{name}" if kept else f"logs/{IMPORTED}/work/{name}")
    return json.dumps(new, indent=1 if "\n" in text.strip() else None) + "\n" if new != data else None


def _merge(source: Path, target: Path, aside: Path, out: Plan) -> None:
    """`source`'s inside into the folder `target`, no link followed and no name written over: such a one goes `aside`."""
    for entry in sorted(source.iterdir()):
        there = target / entry.name
        if not os.path.lexists(there):
            out.moves.append((entry, there))
        elif entry.is_dir() and not entry.is_symlink() and there.is_dir() and not there.is_symlink():
            _merge(entry, there, aside / entry.name, out)
        else:
            out.moves.append((entry, aside / entry.name))
            if not there.is_symlink():
                out.notes.append(f"{there.relative_to(out.record)} was there already: the working folder's is in "
                                 f"{(aside / entry.name).relative_to(out.record)}")


def move(source: Path, target: Path) -> None:
    if os.path.lexists(target):
        raise HeimdallError(f"{target} is there already", where=str(source))
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)


def rewrite_run(plan: Plan) -> None:
    """The Run rewritten: what changes kept first, then the moves, its work.db and account, and config/ renamed last."""
    record, imported = plan.record, plan.record / "logs" / IMPORTED
    imported.mkdir(parents=True, exist_ok=True)
    for rel, text in plan.files.items():
        kept = imported / OLD / rel
        if not kept.exists():
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(record / OLD / rel, kept)
        fileio.write_atomic(record / OLD / rel, text)
    if plan.manifest is not None:
        if not (imported / "points.json").exists():
            shutil.copy2(record / "points.json", imported / "points.json")
        fileio.write_atomic(record / "points.json", plan.manifest)
    emptied = {s.parent for s, _ in plan.moves if s.parent not in (record, record / "logs")}
    for source, target in plan.moves:
        fileio.append_line(imported / "moves.jsonl", {"from": str(source.relative_to(record)), "to": str(target.relative_to(record))})
        move(source, target)
    for folder in sorted(emptied, key=lambda p: -len(p.parts)):
        while folder != record / "logs" and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
            folder = folder.parent
    if plan.checked.odd:
        kept = {**_first(imported / ACCEPTED), **plan.checked.odd}
        fileio.write_atomic(imported / ACCEPTED, json.dumps(kept, indent=1, sort_keys=True))
    write_account(record, plan.aer)
    (record / OLD).rename(record / NEW)


# ── its tries ───────────────────────────────────────────────────────────────────────────────────────────────

def _lines(path: Path) -> list[dict]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        with contextlib.suppress(ValueError):
            out.append(json.loads(line))
    return [row for row in out if isinstance(row, dict)]


def _ms(stamp) -> int | None:
    try:
        return round(fileio.epoch(stamp) * 1000)
    except (TypeError, ValueError):
        return None


def _outcome(row: dict) -> Outcome:
    tools = {}
    for tag, tool in (row.get("tools") or {}).items():
        code = tool.get("exit") if isinstance(tool.get("exit"), int) else None
        tools[tag] = ToolOutcome(exit=None if code is not None and code < 0 else code, signal=-code if code is not None and code < 0 else None,
                                 seconds=float(tool.get("seconds") or 0))
    return Outcome(verdict=VERDICTS.get(row.get("verdict"), "cancelled"), cause=row.get("cause") or "",
                   blamed=row.get("blamed") or "", message=row.get("message") or "", tools=tools)


def write_account(record: Path, aer: str) -> None:
    """`live/work.db` and `logs/attempts.jsonl` of launch 0: its points, and each one's attempts as its task's tries."""
    given = {p.parent.name: _read(p.read_text(encoding="utf-8"), str(p)) for p in (record / OLD).glob(f"*/{record_snapshot.POINT}")}
    listed = []
    if (record / "points.json").is_file():
        listed = [p["name"] for p in json.loads((record / "points.json").read_text(encoding="utf-8")).get("points", [])]
    there = [p.name for p in sorted((record / "points").iterdir()) if p.is_dir()] if (record / "points").is_dir() else []
    stages = {name for name, point in given.items() if point.get("stage")} | ({"pre", "post"} & set(there))
    points = [n for n in dict.fromkeys([*listed, *sorted(given), *there]) if n not in stages]
    try:
        parts = tomllib.loads((record / OLD / record_snapshot.BASELINE).read_text(encoding="utf-8")).get("parts", {})
    except (OSError, tomllib.TOMLDecodeError):
        parts = {}
    events = parts.get("events") if isinstance(parts.get("events"), int) else 0
    launched = [_first(p) for p in (record / "logs" / IMPORTED / "launches").glob("*/launch.json")]
    slurm = (record / "logs" / IMPORTED / "cluster").is_dir() or any(l.get("scheduler") == "slurm" for l in launched)
    rows: list[tuple] = []                                 # (task, stage, point, shard, its attempts, complete)
    states = {}
    for name in points:
        at = record / "points" / name
        shards = sorted(p for p in (at / "shards").iterdir() if p.is_dir()) if (at / "shards").is_dir() else []
        attempts, done = _lines(at / ATTEMPTS), (at / ".complete").is_file()
        rows.append((f"{name}/merge" if shards else name, "combine" if shards else "points", name, None, attempts, done))
        rows += [(f"{name}/shards/{s.name}", "points", name, s.name, _lines(s / ATTEMPTS), (s / ".complete").is_file()) for s in shards]
        states[name] = ("complete" if done else "failed" if attempts and attempts[-1].get("verdict") == "failed" else "open", shards)
    rows += [(name, name, None, None, _lines(record / "points" / name / ATTEMPTS), (record / "points" / name / ".complete").is_file())
             for name in sorted(stages & {"pre", "post"})]
    times = [t for *_, attempts, _ in rows for a in attempts for t in (_ms(a.get("started")), _ms(a.get("finished"))) if t]
    folder = (record / OLD / record_snapshot.SNAPSHOT)
    fallback = round((folder if folder.is_file() else record / OLD).stat().st_mtime * 1000)
    began, ended = min(times, default=fallback), max(times, default=fallback)
    held = {state for state, _ in states.values()}
    verdict = "failed" if "failed" in held else "done" if held == {"complete"} else "stopped"

    live = record / "live"
    live.mkdir(exist_ok=True)
    new = live / "work.db.new"
    for stale in live.glob("work.db.new*"):
        stale.unlink()
    conn = workdb.open_db(new, create=True)
    try:
        with workdb.transaction(conn):
            workdb.set_meta(conn, run=str(uuid.uuid4()), aer=aer, created=fileio.iso(began / 1000), format="1",
                            heimdall="", id_widths={"foreman": 2, "worker": 3}, stage_weights={}, run_options={})
            conn.execute("INSERT INTO launches VALUES (0, ?, '[\"imported\"]', 2, 'normal', ?, ?, ?)",
                         ("slurm" if slurm else "direct", began, ended, verdict))
            for name, (state, shards) in states.items():
                at = record / "points" / name
                key = Path(os.readlink(at)).name if at.is_symlink() else None
                known = [(at / ".complete").read_text(encoding="utf-8").strip() if state == "complete" else "",
                         given.get(name, {}).get("identity", "")]
                count = max(len(shards), 1)
                conn.execute("INSERT INTO points VALUES (?,?,?,?,?,?,?,?,0)",
                             (name, next((k for k in known if k), ""), events, count, count,
                              sum((s / ".complete").is_file() for s in shards) if shards else int(state == "complete"), key, state))
            for name, stage, point, shard, attempts, done in rows:
                if not attempts:
                    continue
                last = _outcome(attempts[-1])
                task = conn.execute(
                    """INSERT INTO tasks(name, stage, kind, point, shard, launch, cores, events, cost, state, fence, tries,
                                         max_tries, max_requeues, spec, outcome)
                       VALUES (?,?,'chain',?,?,0,1,?,1.0,?,?,?,1,0,?,?) RETURNING task""",
                    (name, stage, point, shard, events, "done" if done else "failed" if last.verdict == "failed" else "cancelled",
                     len(attempts), sum(a.get("verdict") == "failed" for a in attempts),
                     encode(TaskSpec(kind="chain", name=name, stage=stage, point=point, shard=shard, events=events)), encode(last))
                ).fetchone()[0]
                for fence, row in enumerate(attempts, 1):
                    outcome = _outcome(row)
                    start, stop = _ms(row.get("started")), _ms(row.get("finished"))
                    conn.execute("INSERT INTO tries VALUES (?,?,0,'imported','',?,?,?,?,?,?)",
                                 (task, fence, start or stop or began, stop, outcome.verdict, outcome.cause or None,
                                  outcome.blamed or None, encode(outcome)))
        conn.execute("PRAGMA journal_mode=DELETE")         # one whole file: what a reader opens
    finally:
        conn.close()
    os.replace(new, live / "work.db")
    lines = [{"format": 1, "kind": "begin", "attempt": 0, "at": fileio.iso(began / 1000), "imported": True,
              "scheduler": "slurm" if slurm else "direct"},
             {"format": 1, "kind": "end", "attempt": 0, "at": fileio.iso(ended / 1000), "imported": True, "verdict": verdict}]
    fileio.write_atomic(record / "logs" / ATTEMPTS, "".join(json.dumps(line) + "\n" for line in lines))


def _first(path: Path) -> dict:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


# ── the work dir ────────────────────────────────────────────────────────────────────────────────────────────

@contextlib.contextmanager
def at_work(work: Path):
    """Every root this work dir's own while the block runs."""
    names = ("HEIMDALL_WORK", paths.RECORDS_VAR, paths.CONFIGS_VAR, paths.RESULTS_VAR, paths.CACHE_VAR, paths.REPORTS_VAR)
    before = {name: os.environ.pop(name, None) for name in names}
    os.environ["HEIMDALL_WORK"] = str(work)
    paths.reset()
    paths.forget_work()
    try:
        yield
    finally:
        os.environ.pop("HEIMDALL_WORK", None)
        os.environ.update({k: v for k, v in before.items() if v is not None})
        paths.reset()
        paths.forget_work()


def _live(record: Path) -> bool:
    """Whether a Run of this Heimdall goes: its last launch has no end, and its overseer is there, or the chain
    (`sweep_runs`) that will start it."""
    lines = _lines(record / "logs" / ATTEMPTS)
    begun = next((l for l in reversed(lines) if l.get("kind") == "begin"), None)
    if begun is None or any(l.get("kind") == "end" and l.get("attempt") == begun.get("attempt") for l in lines):
        return False
    return (any((record / "live" / name).exists() for name in ("endpoint", "overseer.state"))
            or bool(begun.get("chain_pid")) and begun.get("host") == socket.gethostname()
            and processes.alive(int(begun["chain_pid"]), str(begun.get("chain_started", ""))))


def refuse_live(work: Path) -> None:
    """Refuse a work dir a Run is live in: Heimdall 2's registry (an entry with no end whose process is there, or is on
    another host), and this one's Runs."""
    names = []
    for path in sorted(paths.runs_folder().glob("*.json")):
        data = _first(path)
        if data.get("finished") or data.get("verdict") or not data.get("pid") or not data.get("work"):
            continue
        if Path(data["work"]).resolve() != work:
            continue
        pid = int(data["pid"])
        since = f"{data['boot']}:{data['pstart']}" if data.get("boot") and data.get("pstart") else processes.started(pid)
        if data.get("host") != socket.gethostname() or processes.alive(pid, since):
            names.append(", ".join(data.get("records") or [data.get("id", path.stem)]) + f" ({data.get('host')}, pid {pid})")
    records = (work / "records").resolve()
    for path in records.rglob(f"logs/{ATTEMPTS}"):
        if _live(path.parent.parent):
            names.append(path.parent.parent.relative_to(records).as_posix())
    if names:
        raise HeimdallError(f"a Run is live in this work dir: {'; '.join(names)}", where=str(work),
                            hint="stop it or let it end (heimdall runs), then run this again")


def reports() -> Path:
    given = os.environ.get(REPORTS_VAR)
    return Path(given).expanduser() if given else paths.forge_dir() / "rewrites" / "records_v3"


def _stamp(name: str) -> Path:
    """A session's record's path, no other's: its time, to the microsecond."""
    folder = reports()
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time()
    return folder / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime(now))}-{int(now % 1 * 1e6):06d}-{name}.json"


def records_of(work: Path) -> list[Path]:
    return sorted(p for p in (work / "records").glob("*/*/*") if p.is_dir() and p.parent.name != "library")


def do_records(work: Path, dry: bool, accept: list[str]) -> int:
    report = _stamp("dry-run" if dry else "rewrite")
    records, bad = work / "records", 0
    kept: dict = {"work": str(work), "dry_run": dry, "runs": {}, "left": {}}
    old = [r for r in records_of(work) if (r / OLD).is_dir()]
    if unknown := sorted(set(accept) - {r.relative_to(records).as_posix() for r in old}):
        raise HeimdallError(f"--accept names no Heimdall 2 Run here: {', '.join(unknown)}", where=str(records))
    if not dry:
        refuse_live(work)
    scratch = report.with_suffix("")
    try:
        for record in old:
            aer, plan = record.relative_to(records).as_posix(), None
            try:
                plan = plan_run(record, records, scratch)
                wrong, odd = plan.checked.wrong, plan.checked.odd
                takeable = set(wrong) == set(odd)
                if wrong and not (aer in accept and takeable):
                    raise HeimdallError(f"{len(wrong)} point(s) are not what they plan to now\n"
                                        + "\n".join(f"  {n}: {w}" for n, w in list(wrong.items())[:SHOWN])
                                        + (f"\n  … and {len(wrong) - SHOWN} more" if len(wrong) > SHOWN else ""),
                                        hint=f"--accept {aer} rewrites it all the same" if takeable else None)
                plan.checked.counts["accepted"] += len(odd)
            except HeimdallError as error:
                bad += 1
                kept["left"][aer] = {"why": error.message, "points": dict(plan.checked.wrong) if plan is not None else {}}
                print(f"{aer}: left as it is: {error.message}" + (f"\n  {error.hint}" if error.hint else ""))
                continue
            kept["runs"][aer] = {"points": dict(plan.checked.counts), "unplanned": plan.checked.unplanned, "notes": plan.notes,
                                 "files": sorted(plan.files),
                                 "moves": [[str(s.relative_to(record)), str(t.relative_to(record))] for s, t in plan.moves]}
            if not dry:
                rewrite_run(plan)
            print("\n".join(plan.lines()))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        fileio.write_atomic(report, json.dumps(kept, indent=1))
    total = sum((Counter(r["points"]) for r in kept["runs"].values()), Counter())
    unplanned = sum(bool(r["unplanned"]) for r in kept["runs"].values())
    print(f"{len(old)} Heimdall 2 Run(s): {len(kept['runs'])} {'would be ' if dry else ''}rewritten ({unplanned} not planned again), "
          f"{bad} left; points: {total['equal']} equal, {total['stale']} stale before, {total['accepted']} accepted, {total['unfinished']} without an identity")
    print(f"record: {report}")
    return 1 if bad else 0


def do_verify(work: Path, which: str) -> int:
    records, bad = work / "records", 0
    named = [r for r in records_of(work) if (r / "logs" / IMPORTED).is_dir() and (r / NEW).is_dir()
             and which in ("all", r.relative_to(records).as_posix())]
    if not named:
        raise HeimdallError(f"no rewritten Run {'' if which == 'all' else which + ' '}here", where=str(records))
    for record in named:
        aer, found = record.relative_to(records).as_posix(), check(record, record / NEW)
        print(f"{aer}: {found.line()}")
        for name, why in list(found.wrong.items())[:SHOWN]:
            print(f"  {name}: {why}")
        bad += bool(found.wrong)
    print(f"{len(named)} Run(s) verified, {bad} with a difference")
    return 1 if bad else 0


def do_configs(work: Path, dry: bool) -> int:
    """The retired key in the work dir's own files, a diff of each; then each errand planned again."""
    top, report = work / "configs", _stamp("configs-dry-run" if dry else "configs")
    changed, notes, bad = {}, [], 0
    for path in sorted(top.rglob("*.toml")):
        rel = path.relative_to(top)
        if rel.parts[0] == "legacy":
            continue
        try:
            text = path.read_bytes().decode("utf-8")
            new, said = retire(text, f"configs/{rel}")
        except (HeimdallError, UnicodeDecodeError) as error:
            bad += 1
            print(f"configs/{rel}: left as it is: {getattr(error, 'message', error)}")
            continue
        notes += said
        if new != text:
            changed[rel.as_posix()] = (text, new)
            print("".join(difflib.unified_diff(text.splitlines(keepends=True), new.splitlines(keepends=True),
                                               f"a/configs/{rel}", f"b/configs/{rel}")))
    notes += _takers(top, changed)
    for note in notes:
        print(note)
    if not dry:
        refuse_live(work)
        for rel, (_, new) in changed.items():
            kept = report.with_suffix("") / rel
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(top / rel, kept)
            fileio.write_atomic(top / rel, new)
    staged = report.with_suffix(".staged")
    try:
        shutil.copytree(top, staged, symlinks=True)
        for rel, (_, new) in changed.items():
            (staged / rel).write_bytes(new.encode("utf-8"))
        with paths.configs_at(staged):
            paths.forget_work()
            failed = _plan_each()
    finally:
        shutil.rmtree(staged, ignore_errors=True)
    for line in failed:
        print(f"does not plan: {line}")
    fileio.write_atomic(report, json.dumps({"work": str(work), "dry_run": dry, "changed": sorted(changed), "notes": notes,
                                            "not_planned": failed}, indent=1))
    print(f"{len(changed)} file(s) {'would change' if dry else 'changed'}, {bad} left; {len(failed)} errand(s) do not plan\nrecord: {report}")
    return 1 if bad or failed else 0


def _takers(top: Path, changed: dict) -> list[str]:
    """The imports that take only named tables of a file whose [errand] held the key: [local] is not among them."""
    out = []
    moved = {rel for rel, (old, _) in changed.items() if KEY in (tomllib.loads(old).get("errand") or {})}
    for path in sorted(top.rglob("*.toml")):
        with contextlib.suppress(tomllib.TOMLDecodeError, UnicodeDecodeError, OSError):
            entries = (tomllib.loads(path.read_text(encoding="utf-8")).get("file") or {}).get("import", [])
            for entry in entries if isinstance(entries, list) else [entries]:
                if not isinstance(entry, dict) or "errand" not in (entry.get("only") or []) or "local" in entry["only"]:
                    continue
                name = str(entry.get("from", "")).removesuffix(".toml") + ".toml"
                rel = name if "/" in name else (path.parent.relative_to(top) / name).as_posix()
                if rel in moved:
                    out.append(f'configs/{path.relative_to(top)}: it takes only {entry["only"]} of {name}: add "local" to take its workers too')
    return out


def _plan_each() -> list[str]:
    """Each errand read, and one point of each configuration planned: the key's move can break an errand's reading, and
    changes no point and no card, so no more is planned and no generator is asked about its card."""
    failed = []
    for name in (n for n in config_names() if not n.startswith("legacy/")):
        try:
            for key in configmod.load(name).configurations:
                try:
                    errand, configuration = configmod.for_configuration(configmod.load(name), key)
                    _plan_one(errand, configuration)
                except HeimdallError as error:
                    failed.append(f"{name} {key}: {_said(error)}")
        except HeimdallError as error:
            failed.append(f"{name}: {_said(error)}")
    return failed


def _said(error: HeimdallError) -> str:
    return f"{error.message} ({error.where})" if error.where else error.message


def _plan_one(errand, configuration) -> None:
    master = load_master(errand.assignment, errand.master_toml, errand.folder)
    points = sweep.points(errand, configuration)
    pre = planning.plan_pre(errand, configuration, master, points)
    if points and tools.sharded(configuration):
        tools.plan_unit(errand, configuration, tools.units(errand, configuration, points)[0], master, pre=pre)
    elif points:
        tools.plan_point(errand, configuration, points[0], master, pre=pre)


def parser() -> argparse.ArgumentParser:
    out = argparse.ArgumentParser(prog="records_v3.py", description="a work dir of Heimdall 2's records, rewritten for this Heimdall")
    out.add_argument("work", metavar="WORK_DIR")
    out.add_argument("--dry-run", action="store_true", help="say what would be done, and check it; write nothing there")
    out.add_argument("--verify", metavar="all|AER", help="plan rewritten Runs again, against their identities")
    out.add_argument("--accept", metavar="AER", action="append", default=[],
                     help="rewrite this Run though points of it are not what its files plan to now; they stay stale")
    out.add_argument("--configs", action="store_true", help="the work dir's own errand files, not its records")
    return out


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    work = Path(given.work).expanduser().resolve()
    if not (work / "heimdall.toml").is_file() and not (work / "records").is_dir():
        raise HeimdallError("not a work dir: it has no heimdall.toml and no records/", where=str(work))
    if given.verify and (given.dry_run or given.configs or given.accept):
        raise HeimdallError("--verify goes alone", hint="records_v3.py WORK_DIR --verify all")
    with at_work(work):
        if given.verify:
            return do_verify(work, given.verify)
        return do_configs(work, given.dry_run) if given.configs else do_records(work, given.dry_run, given.accept)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        sys.exit(2)
