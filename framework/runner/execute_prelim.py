"""A point's [prelim] and its count checks (rank 3), doc:connections: the commands run before the chain (`prepare`), their
log, each product's event count read (`read_count`), a failed tool asked again (`diagnose`, [diagnose]), and a merged
point's count check and its merge.json (`merge_record`, design 22 P4)."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import time
from pathlib import Path

from . import hepfiles
from .errors import HeimdallError
from .paths import log_settings, placeholders
from .record import attempts, complete_marker
from .fileio import write_atomic
from .status import clean_text, digest
from .tools_argv import CONTEXT_FILE
from .tools_cards import expand
from .tools_point import PointPlan, Step


# ── the count check ────────────────────────────────────────────────────────────────────────────

def read_count(path: Path, reader: str) -> float | None:
    """`yoda:/RAW/_EVTCOUNT` → the counter's numEntries, read from the YODA text;
    `json:events` → that key of the product's report, <product>.json (the module kit writes it);
    `root:Delphes` → that tree's entries (uproot, imported only here: the runner is stdlib otherwise)."""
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


# ── [prelim] ───────────────────────────────────────────────────────────────────────────────────

#: A point's commands, beside its cards (V187): each tool's command line as it was run, for the record.
COMMANDS_FILE = "commands.sh"


def commands_text(plan: PointPlan) -> str:
    """The commands a point's tools are given (V187), as a shell script in the point's working folder: the
    context every tool reads, the FIFOs, each prepare step, then each group's tools (run together, joined by
    the FIFOs), with the folder and environment each runs in. What the runner adds besides (its status pipe,
    HEIMDALL_STATUS_FD) is left out. For the record, and to run a tool again by hand."""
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


HISTORY = "history"                  # a point's earlier attempts' logs and cards (V201)


def full_of(log: Path) -> Path:
    """A digest's whole log (V201): <tag>.log → <tag>.full.log, <tag>.prepare.log → <tag>.prepare.full.log."""
    return log.with_name(log.name.removesuffix(".log") + ".full.log")


def rotate(plan: PointPlan, digests: int, full: int) -> Path | None:
    """An attempt begins (V201): the last one's logs (*.log: digests, whole logs, prelim.log) move into the point's
    history/<n>/ with a copy of its cards/, n being that attempt's number (attempts.jsonl), or for a record that
    has none, the next free one; then the `digests` newest folders keep their digests and cards, the `full`
    newest their whole logs, and older ones go. The folder, or None when there was nothing to keep."""
    logs = sorted(p for p in plan.out.glob("*.log") if p.is_file()) if plan.out.is_dir() else []
    if not logs:
        return None
    history = plan.out / HISTORY
    taken = [int(p.name) for p in history.iterdir() if p.is_dir() and p.name.isdigit()] if history.is_dir() else []
    number = len(attempts(plan))
    if number < 1 or number in taken:
        number = max(taken, default=0) + 1
    target = history / str(number)
    target.mkdir(parents=True)
    for log in logs:
        log.replace(target / log.name)
    if (plan.out / "cards").is_dir():
        shutil.copytree(plan.out / "cards", target / "cards")
    folders = sorted((p for p in history.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: -int(p.name))
    for place, folder in enumerate(folders):
        if place >= digests:
            shutil.rmtree(folder)
        elif place >= full:
            for whole in folder.glob("*.full.log"):
                whole.unlink()
    return target


def make_dir(path: Path) -> None:
    """`path` a folder, made with its parents. A link to nothing is replaced by a folder: a pooled point's link into a
    library entry (`../../library/<key>`) outlives the entry when the library is emptied or the config stops pooling,
    and a run of the point must not die on it; it holds nothing, so nothing is lost. Several workers and sessions make
    the same folders at once, on a shared disk (NFS) too, where `mkdir` may say "File exists" for a folder another made a
    moment before and `is_dir` not yet see it: asked again a few times. What stays a non-folder is refused naming it
    (a point that cannot be prepared fails alone; it never ends the run with a traceback)."""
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


def prepare(plan: PointPlan, logs: bool = False, attempt: int = 0) -> None:
    for directory in (plan.out, plan.res):        # a log is made by what writes it (V149)
        make_dir(directory)
    settings = log_settings()
    rotate(plan, settings["digests"], settings["full"])          # the last attempt's logs into history/ (V201)
    marker = complete_marker(plan)
    if marker.exists():
        marker.unlink()                  # an attempt is under way: whatever was complete no longer is
    for path, text in plan.writes.items():
        write_atomic(path, text)
    if plan.groups:                      # V187: what its tools are given, kept with its cards
        write_atomic(plan.out / COMMANDS_FILE, commands_text(plan))
        (plan.out / COMMANDS_FILE).chmod(0o755)
    for step in plan.rendered.values():  # a product left by an earlier attempt must not pass for this one's
        for final, partial in step.products:
            make_dir(final.parent)                                   # a copy's is under records/…/logs/<point>/shards/
            for path in (final, partial, report_of(final), report_of(partial)):
                path.unlink(missing_ok=True)
    for interface in plan.interfaces.values():
        if interface.kind == "fifo":
            if interface.path.exists() or interface.path.is_symlink():
                if not stat.S_ISFIFO(interface.path.stat().st_mode):
                    raise HeimdallError(f"{interface.path} exists and is not a FIFO", hint="remove it")
                interface.path.unlink()  # fresh per attempt
            os.mkfifo(interface.path)
        elif interface.kind == "file" and interface.name in plan.prelim.get("files", []):
            interface.path.parent.mkdir(parents=True, exist_ok=True)     # a merge's intermediate is under merges/
            interface.path.touch(exist_ok=True)
    said: list[str] = []
    for command in plan.prelim.get("commands", []):
        context = {**placeholders(), "out": str(plan.out), "res": str(plan.res),
                   "file:": {n: str(i.path) for n, i in plan.interfaces.items()}}
        argv = [x for a in command for x in ([expand(str(a), context, "[errand].commands")])]
        done = subprocess.run(argv, cwd=plan.out, capture_output=True, text=True, encoding="utf-8")
        said += clean_text(f"$ {' '.join(argv)}\n{done.stdout}{done.stderr}").rstrip("\n").split("\n")
        if done.returncode != 0:
            _prelim_log(plan, said, logs, attempt, settings, done.returncode)
            raise HeimdallError(f"a command of [errand].commands failed ({done.returncode}): {' '.join(argv)}",
                           where=str(plan.out / "prelim.log"))
    if said:
        _prelim_log(plan, said, logs, attempt, settings, 0)


def _prelim_log(plan: PointPlan, lines: list[str], logs: bool, attempt: int, settings: dict, code: int) -> None:
    """[prelim]'s output (V201): prelim.log its digest, prelim.full.log the whole of it with `logs`."""
    numbered = list(enumerate(lines, 1))
    header = {"tag": "prelim", "attempt": attempt or "", "exit": code}
    (plan.out / "prelim.log").write_text(digest(numbered[:settings["head"]], numbered[-settings["tail"]:] if settings["tail"] else [],
                                                [], 0, len(lines), 0, header), encoding="utf-8")
    if logs:
        (plan.out / "prelim.full.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ── a failed tool asked again: [diagnose] ──────────────────────────────────────────────────────

def diagnose(plan: PointPlan, step: Step, code: int | None) -> str:
    """A tool folder's [diagnose] (V203): after an exit it names (`exits`), the tool is run once more as it was,
    with one more card (`card`'s lines, a file of `ext`) after its own and its outputs moved to a scratch folder,
    for at most `timeout` seconds; `program` (the folder's placeholders, {exe} the tool's) runs in place of its
    executable, with the same arguments. Its output's digest is <tag>.diagnose.log; the lines matching `quote` (at most
    three) are returned, for the failure to quote; "" when there is none, or no [diagnose]."""
    spec = step.folder.spec.get("diagnose") or {}
    if not spec or code not in spec.get("exits", []):
        return ""
    scratch = plan.out / "diagnose"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    card = scratch / f"diagnose.{spec.get('ext', 'txt')}"
    card.write_text("\n".join(spec.get("card", [])) + "\n", encoding="utf-8")
    moved = sorted(((str(i.path), str(scratch / i.path.name)) for i in step.outputs), key=lambda pair: -len(pair[0]))

    def away(arg) -> str:                 # an output, a joined list of them (`a+b,c`) or a path made from one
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
        done = subprocess.run(argv, cwd=step.cwd or plan.out,
                              env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=float(spec.get("timeout", 300)))
        text, code = (done.stdout + done.stderr).decode("utf-8", "replace"), done.returncode
    except subprocess.TimeoutExpired as late:
        text, code = ((late.stdout or b"") + (late.stderr or b"")).decode("utf-8", "replace"), None
    except OSError as error:
        text, code = f"could not run it again: {error}", None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    lines = clean_text(text).rstrip("\n").split("\n")
    pattern = re.compile(spec.get("quote", r"\bError\b"))
    quoted = list(dict.fromkeys(line.strip() for line in lines if pattern.search(line)))
    numbered = list(enumerate(lines, 1))
    settings = log_settings()
    (plan.out / f"{step.tag}.diagnose.log").write_text(
        digest(numbered[:settings["head"]], numbered[-settings["tail"]:] if settings["tail"] else [],
               [(n, line) for n, line in numbered if pattern.search(line)][:500], len(quoted), len(lines), 0,
               {"tag": f"{step.tag} (asked again: [diagnose])", "exit": code}), encoding="utf-8")
    return "; ".join(quoted[:3])


# ── after the merges: the count check and merge.json (P4) ────────────────────────────────────────────

MERGE_RECORD = "merge.json"     # a merged point's record, beside its provenance.json
MERGE_FORMAT = 1


def merge_record(plan) -> tuple[dict, str]:
    """A merged point's record once its merges ran (design 22 P4): the tree; each shard's tag, identity, events, seed,
    library key, count and σ; each merge's command, count and σ; the point's. And what failed its count check, "" when
    none: an append merge's count is the sum of what it merged; a stack's components are recorded, not summed."""
    from .tools import table_of
    from .hepfiles import xsec
    out = {"format": MERGE_FORMAT, "point": plan.point.name, "events": plan.events, "tree": plan.tree, "shards": [],
           "merges": []}
    if plan.quorum:                                     # spares (V596): the first `quorum` complete were merged
        out.update(quorum=plan.quorum, used=list(plan.used))
    failed = []
    counted: dict[str, float | None] = {}               # a path's count, read once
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
            folder = first.rendered[producer if table == producer else f"{table}.1"].folder    # a copied table's: a copy's
            reader = readers.setdefault(level["product"], folder.get("outputs", "event_count"))
            inputs = [p for i in step.inputs for p in (i.paths if i.kind == "points" else [i.path])]
            output = step.products[0][0] if step.products else step.outputs[0].path
            got = [count(p, reader) for p in inputs]
            made = count(output, reader)
            out["merges"].append({"tag": merge["tag"], "level": level["level"], "mode": level["mode"], "argv": step.argv,
                                  "count": made, "inputs": got, "xsec_pb": xsec(output)})
            if level["mode"] == "append" and reader and made is not None and None not in got and abs(made - sum(got)) > 0.5:
                failed.append(f"{merge['tag']} merged {made:g} events of {sum(got):g} in its {len(got)} inputs")
    for shard in plan.shards:
        products = [i.path for i in shard.interfaces.values() if i.kind == "product" and not i.copy]
        tag = shard.point.name.rsplit("/", 1)[1]
        out["shards"].append({"tag": tag, **({"merged": tag in plan.used} if plan.quorum else {}),
                              "identity": shard.identity, "events": shard.events,
                              "seed": shard.seed, "library": shard.library,
                              "count": next((counted.get(str(p)) for p in products if str(p) in counted), None),
                              "xsec_pb": next((x for p in products if (x := xsec(p)) is not None), None)})
    finals = [m for m in out["merges"] if m["level"] == len(plan.tree)]
    out["count"] = finals[0]["count"] if finals else None
    out["xsec_pb"] = finals[0]["xsec_pb"] if finals else None
    return out, "; ".join(failed)
