"""A point as a worker runs it (rank 5, round 62 P5b, Q1 a): today's point code, `execute.py` and `execute_prelim.py`,
copied and split at the commit. What makes a point's products is today's, line for line where it can be: its
`[prelim]` and its folder made ready (`prepare`), its prepare steps in their caches (`run_prepares`), each group's
checks and final names (`settle`), the empty analyses said (`empty_analyses`), a merged point's count check and
`merge.json` (`merge_record`), and its provenance. What changed is around them:

- a group runs through the supervisor (`core.execution.supervisor`), its output captured by round 61's `capture`,
  in place of `execute.run_group` and `status.Reader`;
- the point's lock is taken without waiting, and a held one is the worker's `Busy` (F5);
- nothing is written past the provenance until the overseer has said `CommitOk` (`commit`): then `identity.json`,
  then `.complete` last, each fsynced, and the folder too;
- the point's history line (`append_attempt`) is the `Outcome` the worker hands the overseer (02's `tries`), and its
  logs are the attempt's logstreams, so no `history/` is rotated and no `live.json` is written;
- the tidy at its end keeps the outcome's four files, since its {out} is now also its outcome's folder (G14 a)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import socket
import stat
import subprocess
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

from core.execution import supervisor
from core.logging.capture import clean
from core.primitives import formats, hepfiles
from core.primitives.errors import HeimdallError
from core.primitives.fileio import write_atomic
from core.primitives.paths import keeping, placeholders, portable, records_root
from core.tools import library, quorum
from core.tools.identity import identity_parts
from core.tools.record import (FORMAT, HOLDER_FILE, LOCK_FILE, PointLock, complete_marker, identity_record,
                               marker_text, now, provenance, provenance_file, stale)
from core.tools.tools_argv import CONTEXT_FILE
from core.tools.tools_cards import expand
from core.tools.tools_check import check_cards
from core.tools.tools_point import STAMP, PointPlan, Step

COMMANDS_FILE = "commands.sh"
MERGE_RECORD = "merge.json"     # a merged point's record, beside its provenance.json
MERGE_FORMAT = 1
PREPARE_LOG = "prepare.log"     # a prepare cache entry's copy of the log of the step that filled it (V201)
GIVEN = "given"                 # in an entry a task of its own filled: the cards its step read (V764)
#: What a point's folder keeps at its end: what it ran with, and its outcome (G14 a).
OUTCOME = (".complete", "identity.json", "provenance.json", MERGE_RECORD)


@dataclass
class ToolResult:
    """A tool's try, as the Outcome keeps it (today's ToolResult, less what the bus said)."""
    tag: str
    exit: int | None = None
    seconds: float = 0.0
    cause: str = ""                      # failed | stalled | timeout | oom | count | missing
    message: str = ""
    warnings: dict = field(default_factory=dict)    # text → [count, its first line's number] (today's)
    errors: dict = field(default_factory=dict)
    notices: dict = field(default_factory=dict)     # what the tool chose or mended in its own code (tool.notice)
    reported: dict = field(default_factory=dict)
    cache: str = ""
    oom: bool = False
    count: int | None = None


@dataclass
class Failure:
    """Why a point's try failed: the cause (02's `tries.cause`), the tool blamed, a message."""
    cause: str
    blamed: str = ""
    message: str = ""


# ── the unit a task names ───────────────────────────────────────────────────────────────────────────────────

def unit_of(planned, spec):
    """The plan a task runs: a point, a shard of one, a merged point's merges (its quorum's, `quorum.chosen`), or the
    pre or post stage. None when the Run's plan has no such unit."""
    if spec.stage == "pre":
        return planned.pre
    if spec.stage == "post":
        return planned.post
    point = next((p for p in planned.every if p.point.name == spec.point), None)
    if point is None:
        return None
    if spec.stage == "prepare":                       # the unit whose cards it reads
        return next((u for u in point.shards or [point] if u.identity == spec.identity), None)
    if spec.stage == "combine":
        return quorum.chosen(point) if point.shards else None
    if spec.shard:
        return next((s for s in point.shards if quorum.tag_of(s) == spec.shard), None)
    return point


def lock(plan: PointPlan) -> PointLock | None:
    """The point's lock (a pooled point's, its library entry's), taken without waiting; None when another holds it
    (F5: the worker's `Busy`)."""
    held = PointLock(plan)
    return held if held.acquire(wait=False) else None


def enter(plan: PointPlan) -> None:
    """Under its lock: a library point's Run folders made links into its entry (today's `run_point`; idempotent, a
    cluster job's too), so what its tools write goes into the entry. A merged point's shards' too: one this Run did not
    run, another having made it, has no link yet, and the merge reads through them."""
    if plan.library:
        library.link(plan)
    used = getattr(plan, "used", None)
    for shard in plan.shards:
        if shard.library and (not used or quorum.tag_of(shard) in used):
            library.link(shard)


def held_already(plan: PointPlan, rerun_since: float) -> bool:
    """Under its lock: whether a library point was made since its launch planned it, by another point of the Run or by
    another Run. It is then the point's as it is: made again, it would be written over while a merge may read it.
    `rerun_since`: a `--rerun`'s launch (0: none asked); what is older than it is made again."""
    return bool(plan.library) and not stale(plan, rerun_since or False)


def taken(plan: PointPlan, errand) -> None:
    """A library point taken as it is: this Run noted as one that uses it."""
    known = library.entries(plan.folders.assignment).get(plan.library)
    if known and str(plan.folders.record.relative_to(records_root())) not in known["runs"]:
        library.note(plan, errand, "used")


def checked(plan: PointPlan) -> Failure | None:
    """What refuses a point before it runs (today's `_run_point` head): inputs changed since its launch planned it,
    a card its tool rejects."""
    if plan.changed:
        return Failure("changed", message=plan.changed)
    if not plan.card_checked:
        try:
            check_cards(plan)
            plan.card_checked = True
        except HeimdallError as error:
            return Failure("card", message=error.render())
    return None


# ── the count check (today's execute_prelim) ────────────────────────────────────────────────────────────────

def read_count(path: Path, reader: str) -> float | None:
    """`yoda:/RAW/_EVTCOUNT` → the counter's numEntries, read from the YODA text;
    `json:events` → that key of the product's report, <product>.json (the module kit writes it);
    `root:Delphes` → that tree's entries (uproot, imported only here)."""
    kind, _, obj = reader.partition(":")
    if kind == "root":
        try:
            import uproot
            with uproot.open(path) as file:
                return float(file[obj].num_entries)
        except Exception:                        # no uproot, no file, no tree: no count
            return None
    if kind == "json":
        try:
            return float(json.loads(report_of(path).read_text(encoding="utf-8"))[obj])
        except (OSError, ValueError, KeyError, TypeError):
            return None
    if kind != "yoda":
        return None
    return hepfiles.entries(path, obj)


def report_of(product: Path) -> Path:
    return product.with_name(product.name + ".json")


# ── prep (today's execute_prelim.prepare, commands_text, make_dir) ─────────────────────────────────────────

def commands_text(plan: PointPlan) -> str:
    """The commands a point's tools are given (V187), as a shell script in the point's folder."""
    q = shlex.quote

    def command(step: Step, argv: list[str], cwd: Path | None) -> str:
        env = "".join(f"{key}={q(value)} " for key, value in step.env.items())
        line = env + " ".join(q(str(a)) for a in argv)
        return f"(cd {q(str(cwd))} && {line})" if cwd is not None and cwd != plan.out else line

    lines = ["#!/bin/bash",
             f"# {plan.point.name}: the commands heimdall gave its tools (V187). A group's tools run together,",
             "# joined by the FIFOs below; heimdall's status pipe (HEIMDALL_STATUS_FD) is left out.",
             "set -euo pipefail", f"cd {q(str(plan.out))}",
             f"export HEIMDALL_CONTEXT={q(str(plan.out / CONTEXT_FILE))}      # every tool's card and config"]
    fifos = [i.path for i in plan.interfaces.values() if i.kind == "fifo"]
    if fifos:
        lines += ["", "# the FIFOs", *(f"rm -f {q(str(path))} && mkfifo {q(str(path))}" for path in fifos)]
    for step in (s for group in plan.groups for s in group if s.prepare_argv):
        lines += ["", f"# {step.tag}: its prepare step (once per card: cached in {step.prepare_dir})",
                  command(step, step.prepare_argv, step.prepare_dir)]
    for number, group in enumerate(plan.groups, 1):
        lines += ["", f"# group {number}: {', '.join(s.tag for s in group)}"]
        lines += [command(s, s.argv, s.cwd) + (" &" if len(group) > 1 else "") for s in group]
        if len(group) > 1:
            lines.append("wait")
    return "\n".join(lines) + "\n"


def make_dir(path: Path) -> None:
    """`path` a folder, made with its parents; a link to nothing replaced by a folder; asked again a few times on a
    shared disk where `mkdir` and `is_dir` may disagree for a moment (today's)."""
    for wait in (0.0, 0.2, 0.5, 1.0, 2.0):
        time.sleep(wait)
        try:
            if path.is_symlink() and not path.exists():
                path.unlink(missing_ok=True)
            path.mkdir(parents=True, exist_ok=True)
            return
        except FileExistsError:
            if path.is_dir():
                return
    raise HeimdallError(f"{path} is a file, not a folder", hint="move it away; the point is run again")


def prepare(plan: PointPlan, logs: Path) -> None:
    """The point's folder made ready for a try: its folders, its files written (cards, configs), its commands, what
    an earlier try left of its products gone, fresh FIFOs, its `[prelim]` files and commands (their output into
    `logs/prelim.log`). `.complete` is removed first: a try is under way."""
    for directory in (plan.out, plan.res):
        make_dir(directory)
    marker = complete_marker(plan)
    if marker.exists():
        marker.unlink()
    for path, text in plan.writes.items():
        write_atomic(path, text)
    if plan.groups:
        write_atomic(plan.out / COMMANDS_FILE, commands_text(plan))
        (plan.out / COMMANDS_FILE).chmod(0o755)
    for step in plan.rendered.values():
        for final, partial in step.products:
            make_dir(final.parent)
            for path in (final, partial, report_of(final), report_of(partial)):
                path.unlink(missing_ok=True)
    for interface in plan.interfaces.values():
        if interface.kind == "fifo":
            if interface.path.exists() or interface.path.is_symlink():
                if not stat.S_ISFIFO(interface.path.stat().st_mode):
                    raise HeimdallError(f"{interface.path} exists and is not a FIFO", hint="remove it")
                interface.path.unlink()
            os.mkfifo(interface.path)
        elif interface.kind == "file" and interface.name in plan.prelim.get("files", []):
            interface.path.parent.mkdir(parents=True, exist_ok=True)
            interface.path.touch(exist_ok=True)
    said: list[str] = []
    for command in plan.prelim.get("commands", []):
        context = {**placeholders(), "out": str(plan.out), "res": str(plan.res),
                   "file:": {n: str(i.path) for n, i in plan.interfaces.items()}}
        argv = [expand(str(a), context, "[errand].commands") for a in command]
        done = subprocess.run(argv, cwd=plan.out, capture_output=True, text=True, encoding="utf-8")
        said += clean(f"$ {' '.join(argv)}\n{done.stdout}{done.stderr}").rstrip("\n").split("\n")
        if done.returncode != 0:
            _prelim_log(logs, said)
            raise HeimdallError(f"a command of [errand].commands failed ({done.returncode}): {' '.join(argv)}",
                                where=str(logs / "prelim.log"))
    if said:
        _prelim_log(logs, said)


def _prelim_log(logs: Path, lines: list[str]) -> None:
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "prelim.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ── compute ─────────────────────────────────────────────────────────────────────────────────────────────────

PLUGINS = "plugins"


def loads(plan: PointPlan, step: Step) -> dict[str, str]:
    """`[command] loads` (`{variable = suffix}`): the tool opens every file of that suffix in the variable's folder and in
    its own install, however few it uses. When all it uses are files of ours (`step.loads`), the variable is given a
    folder of the Run's, `run/plugins/<key>/`, with those and the folder's other files, as links, and `::`, which ends
    the search there. Set as the tool starts: no identity has it, and the products are the same."""
    out = {}
    for variable, suffix in step.folder.get("command", "loads", {}).items() if step.loads else ():
        source = Path(str(step.env.get(variable, "")))
        if not source.is_dir() or any(path.parent != source for path in step.loads):
            continue
        wanted = sorted({path.name for path in step.loads}
                        | {path.name for path in source.iterdir() if path.suffix != suffix})
        key = hashlib.sha256("\n".join([str(source), *wanted]).encode("utf-8")).hexdigest()[:12]
        folder = plan.folders.record / "run" / PLUGINS / key
        if not folder.is_dir():
            making = folder.with_name(f".{key}.{socket.gethostname()}.{os.getpid()}.{threading.get_ident()}")
            making.mkdir(parents=True, exist_ok=True)
            for name in wanted:
                (making / name).symlink_to(source / name)
            try:
                making.rename(folder)
            except OSError:                            # another worker's is there
                shutil.rmtree(making, ignore_errors=True)
                if not folder.is_dir():
                    raise
        out[variable] = f"{folder}::"
    return out


def tools_of(plan: PointPlan, group: list[Step]) -> list[supervisor.Tool]:
    """A group's tools as the supervisor starts them: each in its folder, with its env, the folder of what it loads, and
    the point's context."""
    return [supervisor.Tool(step.tag, [str(a) for a in step.argv], step.cwd or plan.out,
                            env={**{k: str(v) for k, v in step.env.items()}, **loads(plan, step),
                                 "HEIMDALL_CONTEXT": str(plan.out / CONTEXT_FILE)},
                            status=step.status, stall_after=step.stall_after, timeout=step.timeout)
            for step in group]


def total_of(plan: PointPlan, step: Step) -> int | None:
    """The events a tool makes or reads, for its progress when its own lines do not say (today's `events_of`)."""
    folder, tool = step.folder, step.tool
    consumes = tool.consumes_events if tool.consumes_events is not None else folder.get("tool", "consumes_events", False)
    if folder.get("tool", "produces_events") or (consumes and not plan.deal):
        return plan.events or None
    return None


def ended(results: dict[str, ToolResult], done: supervisor.Ended, captures: dict) -> Failure | None:
    """A group's end into its tools' results; its Failure, or None."""
    for tag, end in done.tools.items():
        kept = results.setdefault(tag, ToolResult(tag))
        kept.exit, kept.seconds, kept.oom = end.exit, end.seconds, end.oom
        capture = captures.get(tag)
        if capture is not None:
            kept.warnings, kept.errors = capture.record.signals("warn"), capture.record.signals("error")
            kept.notices = capture.record.signals("notice")
            kept.reported = capture.record.reported()
            kept.count = capture.progress.count
    if done.ok:
        return None
    if done.cause == "cancelled":
        return Failure("cancelled", message=done.message)
    message = done.message
    reasons = captures[done.blamed].progress.reported.get("reason") if done.blamed in captures else None
    if done.cause == "failed" and reasons:            # what its rules say it is down to (V203), after its exit
        head = f"{done.blamed} exited with {supervisor.describe(done.tools[done.blamed].exit)}"
        message = f"{head}: {reasons[-1]}{message[len(head):]}" if message.startswith(head) else message
    results[done.blamed].cause, results[done.blamed].message = done.cause, message
    return Failure(done.cause, done.blamed, message)


def prepares(plan: PointPlan) -> list[tuple[Step, str, Path]]:
    """The prepare steps a point needs: (its step, its tag `<tag>:prepare`, its cache entry's stamp)."""
    return [(step, f"{step.tag}:prepare", step.prepare_dir / STAMP) for step in plan.rendered.values()
            if step.prepare_dir is not None and step.prepare_needed]


def apart(plan: PointPlan, step: Step) -> tuple[PointPlan, Step]:
    """A unit's plan and one of its steps for a prepare that is a task of its own: the unit's folder is not its to
    write in, so what the unit would write there is written in the entry's `given/`, and read from there."""
    given = step.prepare_dir / GIVEN
    for path, text in plan.writes.items():
        if path.is_relative_to(plan.out):
            write_atomic(given / path.relative_to(plan.out), text.replace(str(plan.out), str(given)))
    return replace(plan, out=given), replace(step, prepare_argv=[str(a).replace(str(plan.out), str(given))
                                                                 for a in step.prepare_argv])


def prepare_job(plan: PointPlan, step: Step, tag: str) -> supervisor.Tool:
    """A prepare step as a tool (today's `_prepare`): its argv in its cache entry, given an hour's silence."""
    return supervisor.Tool(tag, [str(a) for a in step.prepare_argv], step.prepare_dir,
                           env={**{k: str(v) for k, v in step.env.items()},
                                "HEIMDALL_CONTEXT": str(plan.out / CONTEXT_FILE)},
                           status=step.status, stall_after=max(step.stall_after, 3600.0), timeout=step.timeout)


def prepared(plan: PointPlan, step: Step, tag: str, stamp: Path, seconds: float, log: Path | None) -> Failure | None:
    """After a prepare step exited 0 (today's `_prepare`'s end): its marker checked, its log kept in the entry, its
    stamp written: what ran, how long, the card's sha256, the record and point that filled it."""
    marker = step.folder.spec["prepare"].get("marker")
    if marker and not (step.prepare_dir / marker).exists():
        return Failure("failed", step.tag, f"{tag} exited 0 but left no {marker} in {step.prepare_dir}")
    card = step.prepare_card or step.card_combined
    text = card.read_bytes() if card is not None and card.is_file() else plan.writes.get(card, "").encode("utf-8")
    sha = hashlib.sha256(text).hexdigest() if card is not None else ""
    if log is not None and log.is_file():
        shutil.copyfile(log, step.prepare_dir / PREPARE_LOG)
    write_atomic(stamp, json.dumps({"argv": [str(a) for a in step.prepare_argv], "finished": now(),
                                    "seconds": round(seconds, 3), "card_sha256": sha,
                                    "record": portable(plan.folders.record) if plan.folders else "",
                                    "point": plan.point.name}, indent=1, default=str) + "\n")
    return None


def settle(group: list[Step], results: dict[str, ToolResult]) -> Failure | None:
    """After a group succeeded: the count checks, then partial → final names. None when all is well (today's)."""
    for step in group:                           # [outputs] written = "requested": exit 0 means all of it
        if step.sidecar_written is not None and step.sidecar is not None:
            write_atomic(step.sidecar, json.dumps({"written": step.sidecar_written, "source": "requested",
                                                   "tool": step.tag}) + "\n")
    for step in group:
        if step.count_check is None:
            continue
        product, sidecar, reader, key = step.count_check
        counted = read_count(product, reader)
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            written = data["written_per_output"][key] if key else data["written"]   # a copy: its own share
        except (OSError, ValueError, KeyError, TypeError):
            written = None
        if counted is None or written is None or round(counted) != written:
            share = f" to {Path(key).name}" if key else ""
            message = (f"{step.tag} analysed {counted if counted is None else round(counted)} events; "
                       f"the producer wrote {written}{share} ({sidecar.name})")
            results.setdefault(step.tag, ToolResult(step.tag)).cause = "count"
            return Failure("count", step.tag, message)
        results[step.tag].message = f"count ok: {written} events"
        results[step.tag].count = written
    for step in group:
        for final, partial in step.products:
            if report_of(partial).exists():          # a report travels with its product
                report_of(partial).replace(report_of(final))
            if partial.exists():
                partial.replace(final)
            elif not final.exists():
                results.setdefault(step.tag, ToolResult(step.tag)).cause = "missing"
                return Failure("missing", step.tag, f"{step.tag} did not write {final.name}")
    return None


def empty_analyses(group: list[Step]) -> list[tuple[str, str]]:
    """A tool folder's `[checks] filled` (V195): its products' histograms with any entry; none filled is said, never
    failed (today's)."""
    notes = []
    for step in group:
        kind, _, prefix = str(step.folder.get("checks", "filled", "")).partition(":")
        if kind != "yoda":
            continue
        for final, _partial in step.products:
            got = hepfiles.filled(final, prefix or "/RAW/") if formats.is_yoda(final) else None
            if got is not None and got[1] and not got[0]:
                notes.append((step.tag, f"no histogram filled (0 of {got[1]}) in {final.name}: every event was vetoed"))
    return notes


def cleanup(plan: PointPlan) -> None:
    """FIFOs are removed when the point ends (doc:chains); files are kept, the context file too (today's)."""
    for interface in plan.interfaces.values():
        if interface.kind == "fifo" and interface.path.exists() and stat.S_ISFIFO(interface.path.stat().st_mode):
            interface.path.unlink()


# ── wrap ────────────────────────────────────────────────────────────────────────────────────────────────────

def merge_record(plan) -> tuple[dict, str]:
    """A merged point's record once its merges ran (design 22 P4, today's): the tree; each shard's tag, identity,
    events, seed, library key, count and σ; each merge's command, count and σ; the point's. And what failed its count
    check, "" when none."""
    from core.tools.tools import table_of
    out = {"format": MERGE_FORMAT, "point": plan.point.name, "events": plan.events, "tree": plan.tree, "shards": [],
           "merges": []}
    if plan.quorum:
        out.update(quorum=plan.quorum, used=list(plan.used))
    failed = []
    counted: dict[str, float | None] = {}

    def count(path, reader):
        if str(path) not in counted:
            counted[str(path)] = read_count(path, reader) if reader else None
        return counted[str(path)]
    readers = {}
    for level in plan.tree:
        for merge in level["merges"]:
            step = plan.rendered[merge["tag"]]
            first = plan.shards[0]
            producer = first.interfaces[level["product"]].producer
            table = table_of(first.rendered[producer])
            folder = first.rendered[producer if table == producer else f"{table}.1"].folder
            reader = readers.setdefault(level["product"], folder.get("outputs", "event_count"))
            inputs = [p for i in step.inputs for p in (i.paths if i.kind == "points" else [i.path])]
            output = step.products[0][0] if step.products else step.outputs[0].path
            got = [count(p, reader) for p in inputs]
            made = count(output, reader)
            out["merges"].append({"tag": merge["tag"], "level": level["level"], "mode": level["mode"], "argv": step.argv,
                                  "count": made, "inputs": got, "xsec_pb": hepfiles.xsec(output)})
            if level["mode"] == "append" and reader and made is not None and None not in got and abs(made - sum(got)) > 0.5:
                failed.append(f"{merge['tag']} merged {made:g} events of {sum(got):g} in its {len(got)} inputs")
    for shard in plan.shards:
        products = [i.path for i in shard.interfaces.values() if i.kind == "product" and not i.copy]
        tag = shard.point.name.rsplit("/", 1)[1]
        out["shards"].append({"tag": tag, **({"merged": tag in plan.used} if plan.quorum else {}),
                              "identity": shard.identity, "events": shard.events,
                              "seed": shard.seed, "library": shard.library,
                              "count": next((counted.get(str(p)) for p in products if str(p) in counted), None),
                              "xsec_pb": next((x for p in products if (x := hepfiles.xsec(p)) is not None), None)})
    finals = [m for m in out["merges"] if m["level"] == len(plan.tree)]
    out["count"] = finals[0]["count"] if finals else None
    out["xsec_pb"] = finals[0]["xsec_pb"] if finals else None
    return out, "; ".join(failed)


def wrap(plan: PointPlan, errand, configuration, started: str, results: dict[str, ToolResult]) -> Failure | None:
    """The point's records before its commit: a merged point's `merge.json` (its count check failing it), then its
    `provenance.json` (today's)."""
    if plan.shards:
        merged, wrong = merge_record(plan)
        write_atomic(provenance_file(plan).with_name(MERGE_RECORD), json.dumps(merged, indent=1, default=str) + "\n")
        if wrong:
            return Failure("count", message=f"its merges' count check: {wrong}")
    cleanup(plan)
    record = provenance(plan, errand, configuration, started, now(),
                        {tag: {"exit": r.exit, "seconds": round(r.seconds, 3), "note": r.message,
                               **{k: v for k, v in (("warnings", r.warnings), ("errors", r.errors),
                                                    ("notices", r.notices),
                                                    ("reported", r.reported)) if v}}
                         for tag, r in results.items()})
    write_atomic(provenance_file(plan), json.dumps(record, indent=1, default=str) + "\n")
    return None


def commit(plan: PointPlan, errand) -> None:
    """After `CommitOk`: `identity.json`, then `.complete` (holding the identity) last, each fsynced, and the folder;
    a pooled point's library index noted; the folder tidied."""
    normal = json.loads(json.dumps(identity_parts(plan), sort_keys=True, default=str))     # as `write_identity`
    _durable(identity_record(plan), json.dumps({"format": FORMAT, **normal}, indent=1, sort_keys=True) + "\n")
    _durable(complete_marker(plan), marker_text(plan) + "\n")
    if plan.library:
        library.note(plan, errand, "rerun" if plan.library in library.entries(plan.folders.assignment) else "created")
    tidy(plan)


def _durable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def tidy(plan: PointPlan) -> None:
    """A finished point's folder keeps its cards/ and config/, its commands and context, its logs and its outcome;
    its scratch files, its copies' `shards/` and what its tools left go, unless the run keeps `work` (V149). A merged
    point's `shards/` stays: each a shard's own folder. Never outside its Run's points/."""
    if keeping("work") or plan.folders is None or plan.out.parent != plan.folders.points or not plan.out.is_dir():
        return
    kept = {"cards", "config", LOCK_FILE, HOLDER_FILE, COMMANDS_FILE, CONTEXT_FILE, *OUTCOME}
    if plan.shards:                              # a merged point's shards' own folders (a plain point's: its copies')
        kept.add("shards")
    for entry in plan.out.iterdir():
        if entry.name in kept or (entry.suffix == ".log" and entry.is_file()):
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink(missing_ok=True)


# ── a failed tool asked again: [diagnose] (today's, its log plain) ─────────────────────────────────────────

def diagnose(plan: PointPlan, step: Step, code: int | None, logs: Path) -> str:
    """A tool folder's [diagnose] (V203): after an exit it names, the tool run once more with one more card, its
    outputs moved to a scratch folder, for at most `timeout` seconds; its output into `logs/<tag>.diagnose.log` and
    the lines matching `quote` (at most three) returned."""
    spec = step.folder.spec.get("diagnose") or {}
    if not spec or code not in spec.get("exits", []):
        return ""
    scratch = plan.out / "diagnose"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    card = scratch / f"diagnose.{spec.get('ext', 'txt')}"
    card.write_text("\n".join(spec.get("card", [])) + "\n", encoding="utf-8")
    moved = sorted(((str(i.path), str(scratch / i.path.name)) for i in step.outputs), key=lambda pair: -len(pair[0]))

    def away(arg) -> str:
        arg = str(arg)
        for path, there in moved:
            arg = arg.replace(path, there)
        return arg

    env = {**os.environ, **step.env, "HEIMDALL_CONTEXT": str(plan.out / CONTEXT_FILE)}
    env.pop("HEIMDALL_STATUS_FD", None)
    try:
        argv = [away(a) for a in step.argv] + [str(card)]
        if spec.get("program"):
            context = {**placeholders(), "exe": str(step.exe)}
            argv = [expand(str(a), context, f"{step.tag}: [diagnose].program") for a in spec["program"]] + argv[1:]
        done = subprocess.run(argv, cwd=step.cwd or plan.out, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=float(spec.get("timeout", 300)))
        text, code = (done.stdout + done.stderr).decode("utf-8", "replace"), done.returncode
    except subprocess.TimeoutExpired as late:
        text, code = ((late.stdout or b"") + (late.stderr or b"")).decode("utf-8", "replace"), None
    except OSError as error:
        text, code = f"could not run it again: {error}", None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    lines = clean(text).rstrip("\n").split("\n")
    logs.mkdir(parents=True, exist_ok=True)
    header = f"# tag {step.tag} (asked again: [diagnose]) · exit {code}\n"
    (logs / f"{step.tag}.diagnose.log").write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    pattern = re.compile(spec.get("quote", r"\bError\b"))
    quoted = list(dict.fromkeys(line.strip() for line in lines if pattern.search(line)))
    return "; ".join(quoted[:3])
