"""Seeds assigned across a plan, skip-unchanged and provenance (rank 3).

doc:identity, doc:provenance. What an identity and a seed hash is `identity`'s.

* Seeds (`seed`, V39; a plan's `seed_type`): the threads of a point use base … base+threads−1, and the base is
  - "identity" (the default): lo + int(basis[:12], 16) mod (hi − lo + 1 − threads), [lo, hi] the point's seed range (V54). The basis is the
    generator's own identity (the `produces_events` steps: their cards, binaries and replica
    values), so the same generator setup gives the same events in any configuration: the chain's
    point and an integrated program's. Without a seeded step it is the point's identity.
    Blocks are checked for overlap across the whole plan, and a clash moves up by `threads` (L4),
    so two points of one plan never share events (V9);
  - "manual": exactly the value of a quantity targeting <tool>/seed, else the integer `seed`. Points
    with one generator setup whose blocks overlap without being the same are refused: they would
    repeat some of each other's events;
  - "random": drawn from the OS when the point runs (disjoint as above); a complete point keeps the
    seed its provenance.json records.
* A point is complete when records/…/<point>/.complete holds its identity. It is written last,
  after the count checks, so a half-written point is never skipped.
* A configuration folder may have a mark (V223), records/<A>/<E>/<R>/mark: a name for people, never in an identity.
* Each attempt at a point ends with a line in its records' attempts.jsonl (V200): when, with what identity
  and cards, its verdict and cause, and each tool's exit, stall, warnings, errors and what it reported. A
  record without the file (it ran before V200) has no cause to give.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import platform
import secrets
import socket
import subprocess
import time
from pathlib import Path
from typing import Any, cast

from core.errand.config_model import seed_parts
from core.primitives import fileio
from core.primitives.fileio import write_atomic
from core.primitives.errors import HeimdallError
from core.primitives.paths import find_work, heimdall_root, portable, work_meta
from core.primitives.image import inside
from .tools_point import PointPlan, RunFolders, run_dir, run_folders
from .tools_packages import package_states, version_of
from .identity import identity_parts, manual_seed_of, seed_basis, seed_of


def _run_name(errand, configuration) -> str:
    from core.errand.config_imports import run_name
    return run_name(errand, configuration)


#: The layout version of a record file: points.json, provenance.json and identity.json carry it as `format`, plot.toml
#: in [source]. A file without it is format 0 (before the key), read as it always was; a newer one is refused. 2: an
#: identity hashes each tool's final config, with no base card hashes (doc:identity), so an older Heimdall, which would
#: take every point as stale, refuses a record instead. 3: points.json names its paths relative to the Run's folder in
#: their tree (`manifest_path` reads both), so a copied Run reads its own files; an older Heimdall would join them
#: to its own folder, so it refuses one instead.
FORMAT = 3

#: What a point's records and digests cost on disk, by default (`--plan` states it): bytes and files, measured on a
#: Pythia → Rivet point (its one folder records/…/points/<p>/ (G14 a), its configs/<p>/, its tools' logs and its share
#: of points.json; held by a slow test). Today's 40 kB in 15 files held each tool's digest in the point's folder.
RECORD_BYTES = 15_000
RECORD_FILES = 12
#: A journal's `xsec` line, as App_Pythia sends one a chunk of 100 events a thread (measured: its mean).
JOURNAL_LINE = 204


def manifest_path(run_folder: Path, text: str) -> Path:
    """A path points.json names, read: a relative one (format 3) joined to its Run's folder in its own tree, the
    results Run folder for `products` and `results`, the records one for `output`; an absolute one (format 2) as it
    is (doc:provenance)."""
    path = Path(text)
    return path if path.is_absolute() else run_folder / path


def check_format(data, where: str | Path) -> None:
    """Refuse a record file with no `format` (made before records had one), or written by a newer Heimdall than this
    one reads (its `format` above FORMAT)."""
    if not isinstance(data, dict) or "format" not in data:
        raise HeimdallError("this record has no format: it was made before records had one", where=str(where),
                            hint="run it again")
    found = data["format"]
    if isinstance(found, int) and not isinstance(found, bool) and found > FORMAT:
        raise HeimdallError(f"this record is format {found}; this Heimdall reads up to {FORMAT}", where=str(where),
                       hint="update Heimdall (git pull in its checkout) to read it")


def identity_record(plan: PointPlan) -> Path:
    return record_dir(plan) / "identity.json"


def write_identity(plan: PointPlan) -> None:
    """The parts of a completed point's identity (V57): a record, beside .complete."""
    normal = json.loads(json.dumps(identity_parts(plan), sort_keys=True, default=str))
    write_atomic(identity_record(plan), json.dumps({"format": FORMAT, **normal}, indent=1, sort_keys=True) + "\n")   # outside the hashed parts


def why(plan: PointPlan, limit: int = 24) -> list[str]:
    """`--why` (V57): what differs between the identity a point last completed with and this plan's."""
    if is_complete(plan):
        return []
    if plan.library:
        return [f"it is not in the library yet (key {plan.library[:16]})" if not complete_marker(plan).exists()
                else f"its library entry {plan.library[:16]} completed for another key"]
    record = identity_record(plan)
    if not record.is_file():
        return ["it has not completed with a recorded identity (never run, or before V57)"
                if not complete_marker(plan).exists() else "its last identity was not recorded (it ran before V57)"]
    try:
        old = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["its identity record is unreadable"]
    check_format(old, record)
    old.pop("format", None)                                  # the record's own version, not a part of the identity
    new = json.loads(json.dumps(identity_parts(plan), sort_keys=True, default=str))
    if old == new:
        return ["nothing changed since it last ran: it did not complete (failed or stopped)"]
    said = []
    if plan.shards and isinstance(old.get("shards"), list):  # a merged point: its shards by name (design 22)
        known = set(old.pop("shards"))
        new.pop("shards", None)
        said = [f"shard {s.point.name.rsplit('/', 1)[1]}: new or changed (identity {s.identity[:12]})"
                for s in plan.shards if s.identity not in known]
        if gone := len(known - {s.identity for s in plan.shards}):
            said.append(f"{gone} shard(s) it merged before are not among its shards now")
    lines = said + _diff(_by_tag(old), _by_tag(new), "")
    return lines[:limit] + ([f"… and {len(lines) - limit} more"] if len(lines) > limit else [])


def _by_tag(parts: dict) -> dict:
    out = dict(parts)
    if isinstance(out.get("tools"), list):
        out["tools"] = {t.get("tag", str(i)): t for i, t in enumerate(out["tools"])}
    return out


def _short(value) -> str:
    text = json.dumps(value, default=str)
    return text if len(text) <= 70 else text[:67] + "…"


def _diff(old, new, at: str) -> list[str]:
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for key in sorted(set(old) | set(new), key=str):
            where = f"{at}.{key}" if at else str(key)
            if key not in old:
                out.append(f"{where}: added {_short(new[key])}")
            elif key not in new:
                out.append(f"{where}: removed (was {_short(old[key])})")
            elif old[key] != new[key]:
                out += _diff(old[key], new[key], where)
        return out
    if isinstance(old, list) and isinstance(new, list) and all(isinstance(v, str) for v in old + new):
        gone, came = [v for v in old if v not in new], [v for v in new if v not in old]
        if gone or came:
            return [f"{at}: - {_short(v)}" for v in gone] + [f"{at}: + {_short(v)}" for v in came]
        return [f"{at}: the same lines, in another order"]
    return [f"{at}: {_short(old)} → {_short(new)}"]


def assign_seeds(plans: list[PointPlan], rerun: frozenset[str] = frozenset(), given: dict | None = None) -> None:
    """A seed block per point (V39): given ("manual"), kept from a complete point's provenance or
    drawn ("random"; `rerun` names the points about to run again, which draw anew; `given`, a point's seed as its
    launch drew it, for a worker planning the Run again), else from the generator's identity; the last two disjoint
    across the plan."""
    given = given or {}
    taken: list[tuple[int, int]] = []

    def clear(base: int, threads: int) -> bool:
        return not any(base < end and start < base + threads for start, end in taken)

    kept = {id(p) for p in plans if p.library and p.point.name not in rerun and p.point.name not in given
            and _library_seed(p, taken)}
    plans = [p for p in plans if id(p) not in kept]          # a library hit keeps the seed it was made with
    by_setup: dict[str, list[PointPlan]] = {}
    for plan in [p for p in plans if p.seed_type == "manual"]:
        plan.seed = manual_seed_of(plan)
        for other in by_setup.setdefault(seed_basis(plan, replica=False), []):
            if other.seed != plan.seed and plan.seed < other.seed + other.threads and other.seed < plan.seed + plan.threads:
                raise HeimdallError(f"points {other.point.name} (seed {other.seed}) and {plan.point.name} (seed {plan.seed}) "
                               f"have one generator setup and overlapping seed blocks at threads = {plan.threads}",
                               where=f"point {plan.point.name}",
                               hint=f"they would repeat some of each other's events: space the seeds by ≥ {plan.threads}")
        by_setup[seed_basis(plan, replica=False)].append(plan)
    for plan in [p for p in plans if p.seed_type == "random"]:
        plan.seed, plan.seed_kept = (given.get(plan.point.name) or (0 if plan.point.name in rerun
                                                                     else _recorded_seed(plan))), True
        if plan.seed:
            taken.append((plan.seed, plan.seed + plan.threads))
    for plan in [p for p in plans if p.seed_type == "random" and not p.seed]:
        plan.seed_kept = False
        lo, hi = plan.seed_range
        while not clear(base := lo + secrets.randbelow(hi - lo + 1 - plan.threads), plan.threads):
            pass
        taken.append((base, base + plan.threads))
        plan.seed = base
    for plan in sorted([p for p in plans if p.seed_type == "identity"], key=lambda p: p.identity):
        lo, hi = plan.seed_range
        base = seed_of(seed_basis(plan), plan.threads, plan.seed_range)
        while not clear(base, plan.threads):
            base = lo + (base - lo + plan.threads) % (hi - lo + 1 - plan.threads)
        taken.append((base, base + plan.threads))
        plan.seed = base


def _library_seed(plan: PointPlan, taken: list) -> bool:
    """A library point complete in its entry takes the seed it was made with (its provenance.json): the first Run's, whatever
    this plan's seed rule would give. True when it did (the block is then taken)."""
    seed = _recorded_seed(plan)
    if not seed:
        return False
    plan.seed, plan.seed_kept = seed, True
    taken.append((seed, seed + plan.threads))
    return True


def _recorded_seed(plan: PointPlan) -> int:
    """A complete point's seed, from its provenance.json (0 when it is not complete, or unreadable)."""
    if not is_complete(plan):
        return 0
    try:
        return int(json.loads(provenance_file(plan).read_text(encoding="utf-8"))["seed"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def _folders(plan: PointPlan) -> RunFolders:
    """A planned point's folders: `PointPlan.folders` is None only before planning gives it its configuration's, and
    every reader here reads a planned point. A cast for the type checker, nothing checked."""
    return cast(RunFolders, plan.folders)


def record_dir(plan: PointPlan) -> Path:
    """A point's or stage's records, records/<A>/<E>/<R>/points/<name>/: since G14 a the same folder as its {out}, the
    outcome's four files beside what it ran with; a pooled point's, its library entry."""
    return _folders(plan).library_entry(plan.library) if plan.library else _folders(plan).points / plan.point.name


def provenance_file(plan: PointPlan) -> Path:
    return record_dir(plan) / "provenance.json"


ATTEMPTS = "attempts.jsonl"
ATTEMPT_VERSION = 1
NEWER_LINES = "(a newer Heimdall's lines: shown as far as they are understood)"


def newer_lines(rows: list[dict], version: int) -> bool:
    """Whether a JSON-lines file's rows hold one of a newer Heimdall (its `v` above `version`): kept, read as far as
    its fields are known, and said once (NEWER_LINES)."""
    return any(isinstance(v := row.get("v"), int) and not isinstance(v, bool) and v > version for row in rows)


def attempts_file(plan: PointPlan) -> Path:
    """A point's attempts (V200): a JSON line each, in its records, beside its provenance."""
    return record_dir(plan) / ATTEMPTS


def attempts(plan: PointPlan) -> list[dict]:
    """A point's attempts, oldest first; [] for a record without the file (one older than V200). A line that
    is not JSON (a write cut short) is passed over (`read_attempts` counts them)."""
    return read_attempts(attempts_file(plan))[0]


def read_attempts(path: Path) -> tuple[list[dict], int]:
    """An attempts.jsonl's attempts, oldest first, and how many of its lines were not read (fileio.read_lines); ([], 0)
    when there is none."""
    try:
        return fileio.read_lines(path)
    except OSError:
        return [], 0


def append_attempt(plan: PointPlan, data: dict) -> int:
    """An attempt's line appended (under the point's lock: one writer); its number, the last read one's `n` + 1, from 1."""
    rows = attempts(plan)
    last = rows[-1].get("n") if rows else 0
    number = (last if isinstance(last, int) and not isinstance(last, bool) else len(rows)) + 1
    path = attempts_file(plan)
    path.parent.mkdir(parents=True, exist_ok=True)
    fileio.append_line(path, {"v": ATTEMPT_VERSION, "n": number, **data})
    return number


def card_hashes(plan: PointPlan) -> dict[str, str]:
    """Each tool's combined card's sha256, as the point wrote it: what an attempt ran with."""
    return {tag: hashlib.sha256(plan.writes.get(step.card_combined, "").encode("utf-8")).hexdigest()
            for tag, step in plan.rendered.items() if step.card_combined}


def cause_text(attempt: dict) -> str:
    """An attempt's cause in a few words (V200): "sherpa:prepare stalled (silent 5200 s)", "pythia failed (exit
    code 3)", "stopped", "[prelim] failed"; "" for one that went well."""
    verdict, cause, blamed = attempt.get("verdict"), attempt.get("cause", ""), attempt.get("blamed", "")
    if verdict == "ok":
        return ""
    if cause == "requeued":                      # a `--jobs … --force` (V484): it runs again in the same run
        return "stopped and requeued (--jobs --force)"
    if verdict == "stopped" or cause == "stopped":
        return "stopped"
    if cause == "prelim":
        return "[prelim] failed"
    tool = (attempt.get("tools") or {}).get(blamed, {})
    detail = ""
    if cause == "stalled" and tool.get("stall"):
        detail = f" (silent {tool['stall'].get('silent', '?')} s)"
    elif cause == "failed" and tool.get("exit") is not None:
        code = tool["exit"]
        detail = f" (signal {-code})" if code < 0 else f" (exit code {code})"
    elif cause in ("count", "missing") and attempt.get("message"):
        detail = f": {attempt['message']}"
    return f"{blamed or 'a tool'} {cause or 'failed'}{detail}".strip()


def state_of(plan: PointPlan) -> tuple[str, dict | None]:
    """A point's state and its last attempt (V200): absent (`library = "existing_only"`, not in the library); running (a session holds its lock); complete; stale
    (complete for an earlier identity: a changed setup reruns it); failed or stopped (its last attempt's
    verdict); incomplete (begun, with no attempt recorded: before V200); to run (never begun, or its logs
    are gone)."""
    if getattr(plan, "absent", ""):                  # library = "existing_only": planned, never run
        return "absent", None
    if holder(plan) is not None:
        return "running", None
    made = attempts(plan)
    last = made[-1] if made else None
    if is_complete(plan):
        return "complete", last
    if complete_marker(plan).exists() or recorded_identity(plan) is not None:
        return "stale", last                     # a library point's link to an entry made for another key is stale too
    if last is not None and last.get("verdict") in ("failed", "stopped"):
        return last["verdict"], last
    if any(at.exists() and any(p.name not in (LOCK_FILE, HOLDER_FILE) for p in at.iterdir()) for at in (plan.out, record_dir(plan))):
        return "incomplete", last                # a library point's lock is in its entry: the entry alone is not begun
    return "to run", last


def manifest_file(plans: list) -> Path:
    """A configuration's points.json: in its records, beside its points' folder."""
    return plans[0].folders.manifest


def complete_marker(plan: PointPlan) -> Path:
    return record_dir(plan) / ".complete"     # recorded: beside the provenance


def marker_text(plan: PointPlan) -> str:
    """What a point's .complete holds: its identity, or for a library point (`plan.library`) the library key, since the
    entry is shared by Runs whose identities differ in the point's name."""
    return plan.library or plan.identity


def is_complete(plan: PointPlan) -> bool:
    return recorded_identity(plan) == plan.identity


def stale(plan: PointPlan, rerun) -> bool:
    """Whether a point or stage is to run: not complete; or `rerun` True (--rerun); or `rerun` a time (a resumed
    --rerun job: `--rerun-since`), complete before it, so what the paused job ran itself is not run again."""
    if rerun is True or not is_complete(plan):
        return True
    if isinstance(rerun, float):
        try:
            return complete_marker(plan).stat().st_mtime < rerun
        except OSError:
            return True
    return False


def recorded_identity(plan: PointPlan) -> str | None:
    """The identity a stage last completed with; None when it never did (or a run of it is under way). A library point's
    marker holds the library key: when it is the plan's, the plan's own identity is what it completed with. A library
    point whose Run folder links another entry than its key's holds other physics there: that entry's key."""
    marker = complete_marker(plan)
    if plan.library and (at := _folders(plan).points / plan.point.name).is_symlink():
        linked = os.path.normpath(at.parent / os.readlink(at))
        if linked != os.path.normpath(_folders(plan).library_entry(plan.library)):
            marker = Path(linked) / ".complete"
    try:
        text = marker.read_text(encoding="utf-8").strip() if marker.is_file() else None
    except OSError:
        return None
    return plan.identity if text is not None and plan.library and text == plan.library else text


def overwritten(stages) -> list:
    """The stages that completed with other inputs than they are planned with now: running one replaces
    what it made (v3's serials, doc:errand-file)."""
    return [s for s in stages if (old := recorded_identity(s)) is not None and old != s.identity]


LOCK_FILE = ".lock"
#: Who holds a point's lock, beside it (design 29 P1.1): written whole and renamed in once the lock is had, removed
#: before it is let go, so a reader that finds the lock held finds a holder (never `pid ? on ?`).
HOLDER_FILE = ".lock.holder"


def lock_file(plan: PointPlan) -> Path:
    """Where a point's lock is: its working folder's `.lock`, or for a library point its library entry's, so one session runs
    the entry whichever Run asks."""
    return _folders(plan).library_entry(plan.library) / LOCK_FILE if plan.library else plan.out / LOCK_FILE


def holder_file(plan: PointPlan) -> Path:
    return lock_file(plan).with_name(HOLDER_FILE)


#: What this process's holder files say beside host, pid and since: its launch's folder (design 29 P2.3), set by the
#: run (session), so a job can tell its siblings' locks from another session's.
HOLDER_EXTRA: dict = {}


class PointLock:
    """one session runs a point at a time. An flock on the point's `.lock` (in its logs folder), and beside it
    `.lock.holder`, who holds it ({host, pid, since}); the kernel lets the lock go when that process ends, however
    it ends, so a lock is never stale on this host (a holder file a dead process left is read only while held)."""

    def __init__(self, plan: PointPlan):
        self.path = lock_file(plan)
        self.who = self.path.with_name(HOLDER_FILE)
        self.fd: int | None = None

    def acquire(self, wait: bool = False, stopper=None) -> bool:
        """True once this process holds it. Without `wait`, False at once when another does; with it,
        polled until free (a stop or a pause, the stopper halted, ends the wait with False)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not wait or (stopper is not None and stopper.halted):
                    os.close(fd)
                    return False
                time.sleep(1.0)
        try:
            write_atomic(self.who, json.dumps({"host": socket.gethostname(), "pid": os.getpid(), "since": now(),
                                                **HOLDER_EXTRA}))
        except BaseException:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
            raise
        self.fd = fd
        return True

    def release(self) -> None:
        if self.fd is not None:
            self.who.unlink(missing_ok=True)             # while still held: no reader finds the lock held and nameless
            fcntl.flock(self.fd, fcntl.LOCK_UN)
            os.close(self.fd)
            self.fd = None


def holder(plan: PointPlan) -> dict | None:
    """Who runs this point now ({host, pid, since}); None when no process does. A held lock's `.lock.holder` is
    looked for again, the lock with it, while its holder renames it in or takes it away before letting go; after
    that, what the lock file itself says (an older Heimdall wrote the holder there)."""
    path = lock_file(plan)
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return None
    try:
        for _ in range(50):
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                try:
                    return json.loads(path.with_name(HOLDER_FILE).read_text(encoding="utf-8"))
                except FileNotFoundError:
                    time.sleep(0.002)
                    continue
                except (OSError, ValueError):
                    break
            fcntl.flock(fd, fcntl.LOCK_UN)
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8") or "{}") or {"pid": "?", "host": "?"}
        except (OSError, ValueError):
            return {"pid": "?", "host": "?"}
    finally:
        os.close(fd)


def held_by(who: dict) -> str:
    return f"pid {who.get('pid', '?')} on {who.get('host', '?')}" + (f", since {who['since']}" if who.get("since") else "")


def git_state(root: Path) -> dict:
    """The git state of the repository a folder is in: its revision and whether the folder's
    tracked files changed; `subfolder` when the folder is not the repository's top, `unborn` when the
    repository has no commit yet. {} when the folder is in no repository."""
    def git(*args) -> str:
        try:
            return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                                  timeout=10, encoding="utf-8").stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    top = git("rev-parse", "--show-toplevel") if Path(root).is_dir() else ""
    if not top:                                # an image's Heimdall is a copy, no git: the revision it was built at (F3)
        held = inside() if Path(root).resolve() == heimdall_root().resolve() else None
        if held and (given := os.environ.get("HEIMDALL_DEV_REVISION")):   # a checkout over it: read on the host (round 48)
            revision, _, mark = given.partition("+")
            return {"revision": revision, "dirty": mark == "dirty", "image": held["path"],
                    "checkout": os.environ.get("HEIMDALL_DEV", "")}
        return {"revision": held["labels"]["heimdall.revision"], "dirty": False, "image": held["path"]} \
            if held and held["labels"].get("heimdall.revision") else {}
    revision = git("rev-parse", "--verify", "-q", "HEAD")
    state = {"revision": revision, "dirty": bool(git("status", "--porcelain", "--untracked-files=no", "--", "."))}
    if not revision:
        state["unborn"] = True
    sub = Path(root).resolve().relative_to(Path(top).resolve()).as_posix()
    if sub != ".":
        state["subfolder"] = sub
    return state


def work_record() -> dict:
    """The work dir a point ran in: its name (heimdall.toml) and folder; {} outside one (tests set the roots)."""
    work = find_work()
    if work is None:
        return {}
    return {"name": work_meta(work)["name"], "root": str(work)}


def revision_changes(recorded: dict) -> list[str]:
    """How a provenance's git states ({"heimdall": …, "work": …}) differ from today's: a line for each
    repo whose revision moved, or that had uncommitted changes then (`heimdall u-rec reproduce` warns, V77)."""
    now = {"heimdall": git_state(heimdall_root()), "work": git_state(Path(w["root"])) if (w := work_record()) else {}}
    out = []
    for repo in ("heimdall", "work"):
        then = recorded.get(repo) or {}
        if not then.get("revision"):
            continue
        today = now[repo].get("revision", "")
        if then["revision"] != today:
            out.append(f"{repo} was at {then['revision'][:12]} when it ran, and is at {today[:12] or '(no git)'} now")
        if then.get("dirty"):
            out.append(f"{repo} had uncommitted changes when it ran: what they were is not recorded")
    return out


def provenance(plan: PointPlan, errand, configuration, started: str, finished: str, results: dict) -> dict:
    tools = []
    for tag, step in plan.rendered.items():
        entry = {"tag": tag, "tool": step.tool.uses, "exe": portable(step.exe), "version": version_of(step.folder),
                 "argv": [portable(a) for a in step.argv], "ran": step.group >= 0, "result": results.get(tag, {})}
        if step.exe.is_file():
            entry["exe_sha256"] = step.identity_parts.get("exe_sha256", "")
        if named := step.folder.get("tool", "packages", []):            # how they were installed (not identity)
            entry["packages"] = package_states(named)
        if step.card_combined:
            entry["card"] = portable(step.card_combined)
            entry["card_sha256"] = hashlib.sha256(plan.writes.get(step.card_combined, "").encode("utf-8")).hexdigest()
        if step.config_path:
            entry["config"] = portable(step.config_path)
        tools.append(entry)
    return {
        "format": FORMAT,
        "point": plan.point.name,
        "run": _run_name(errand, configuration), "project": errand.assignment, "configuration": configuration.key,
        "config_file": portable(errand.path), "sets": list(getattr(errand, "sets", [])),    # what reproduces it (V77)
        "values": {name: {"index": index, "tag": _tag(errand, name, index), "value": errand.quantities[name].values[index]}
                   for name, index in plan.values.items()},
        "identity": plan.identity, "seed": plan.seed, "threads": plan.threads, "events": plan.events,
        **({"shards_merged": plan.used, "spares": [s.point.name.rsplit("/", 1)[1] for s in plan.shards
                                                   if s.point.name.rsplit("/", 1)[1] not in plan.used]}
           if plan.quorum else {}),                                   # with spares: which merged (V596)
        "tools": tools,
        "host": socket.gethostname(), "platform": platform.platform(), "user": os.environ.get("USER", ""),
        "git": {"heimdall": git_state(heimdall_root()),                # two repos (doc:layout)
                "work": git_state(Path(work["root"])) if (work := work_record()) else {}},
        "heimdall": str(heimdall_root()), "work": work, "stack": os.environ.get("HEIMDALL_STACK", ""),
        **({"image": held} if (held := inside()) else {}),         # an Apptainer image's path and labels (V150)
        "started": started, "finished": finished,
    }


def _tag(errand, name: str, index: int) -> str:
    from core.errand.sweep import tag_of
    return tag_of(errand.quantities[name], index)


def now() -> str:
    return fileio.iso()


def points_manifest(plans: list[PointPlan], errand, configuration, known: dict | None = None) -> dict:
    """points.json (doc:run-flow): every point's values, page, products and state, for plot and post tools, and the run's
    constants (V200; `known`: as the run began, its points' counts made again)."""
    from core.errand.sweep import label_of, split_axes, tag_of
    page_names = [name for group in split_axes(configuration)[0] for name in group]    # a listed group's paged members (V154)
    points = []
    folders = run_folders(errand, configuration)
    for plan in plans:
        quantity = errand.quantities
        points.append({
            "name": plan.point.name, "index": plan.point.index,
            "values": {name: {"tag": tag_of(quantity[name], i), "label": label_of(quantity[name], i),
                              "value": quantity[name].values[i], "swept": name in plan.point.choice}
                       for name, i in plan.values.items()},
            "page": [tag_of(quantity[name], plan.point.choice[name]) for name in page_names],
            "products": {i.name: _under(i.path, folders.results) for i in plan.interfaces.values()
                         if i.kind == "product" and not i.copy},
            "results": _under(plan.res, folders.results), "output": _under(plan.out, folders.record),
            "identity": marker_text(plan), "seed": plan.seed, "complete": is_complete(plan),     # a library point's: its key
            **({"library": plan.library[:16]} if plan.library else {}),
            "texts": {k: v for step in plan.rendered.values() for k, v in step.texts.items()},   # {opt:…} (V158)
            **_last(plan),                                                                     # V200
        })
    return {"format": FORMAT, "run": _run_name(errand, configuration),
            "folder": run_dir(errand, configuration).name,                         # the Run's folder, as named (doc:provenance)
            "project": errand.assignment, "configuration": configuration.key,
            **({"serial": configuration.serial} if configuration.serial is not None else {}),
            "roots": {"records": str(folders.record), "results": str(folders.results)},   # for post tools alone
            "config_file": portable(errand.path), "plot_points": configuration.plot_points,
            "constants": _counted(known, plans) if known else constants(plans, errand, configuration), "points": points}


def relative_manifest(data: dict, records: Path, results: Path) -> dict:
    """A points.json of any format written again as this one writes it (format 3): its points' paths relative to the
    Run's `records` and `results` folders, `roots` and a portable `config_file` (library.adopt)."""
    def entry(e: dict) -> dict:
        return {**e, **({"products": {k: _under(manifest_path(results, v), results) for k, v in e["products"].items()}}
                        if isinstance(e.get("products"), dict) else {}),
                **({"results": _under(manifest_path(results, e["results"]), results)} if e.get("results") else {}),
                **({"output": _under(manifest_path(records, e["output"]), records)} if e.get("output") else {})}
    return {**data, "format": FORMAT, "roots": {"records": str(records), "results": str(results)},
            **({"config_file": portable(data["config_file"])} if data.get("config_file") else {}),
            "points": [entry(e) for e in data.get("points", [])]}


def _under(path, folder: Path) -> str:
    """`path` relative to its Run's `folder` (format 3), as `manifest_path` reads it; absolute when it is elsewhere."""
    try:
        return str(Path(path).relative_to(folder))
    except ValueError:
        return str(path)


def _counted(known: dict, plans: list[PointPlan]) -> dict:
    from collections import Counter
    return {**known, "points": dict(Counter(state_of(p)[0] for p in plans))}


def _last(plan: PointPlan) -> dict:
    """A point's state and, when its last attempt failed, its cause (points.json, V200)."""
    state, last = state_of(plan)
    if state == "absent":
        return {"state": state, "cause": plan.absent}
    return {"state": state, **({"cause": cause_text(last)} if last and state in ("failed", "stopped") else {})}


def constants(plans: list[PointPlan], errand, configuration, machine: bool = True) -> dict:
    """What every point of a run shares (V200, the user's ask): its events, threads, parallelism and seed rule;
    its chain and stages; its fixed quantities; each tool (folder, executable, version, packages, analyses); the
    base cards and their sha256s; the data it is compared with; and (`machine`) the revisions, host, stack and
    image, and the points by state. In points.json, and in the run's `run started` event."""
    from collections import Counter
    from core.errand.sweep import label_of, tag_of
    seed_type, manual_seed = seed_parts(configuration.seed)
    out: dict = {"events": configuration.events, "threads": configuration.threads,
                 "parallelism": "auto" if configuration.parallelism_auto else configuration.parallelism,
                 "seeds": seed_type if seed_type != "manual" else ["manual", manual_seed],
                 "chain": configuration.chain,
                 "stages": {k: v for k, v in (("pre", configuration.pre), ("post", configuration.post),
                                              ("combine", configuration.combine)) if v}}
    swept = {name for plan in plans for name in plan.point.choice}          # what the points vary
    fixed = {}
    for name, tag in configuration.fixed.items():
        if name in swept:                              # a file's default the configuration varies
            continue
        quantity = errand.quantities.get(name)
        index = next((i for i in range(len(quantity.values)) if tag_of(quantity, i) == tag), None) if quantity else None
        fixed[name] = {"tag": tag, **({"label": label_of(quantity, index), "value": quantity.values[index]}
                                      if index is not None else {})}
    if fixed:
        out["fixed"] = fixed
    tools, cards = {}, {}
    for plan in plans:
        for tag, step in plan.rendered.items():
            if tag in tools:
                continue
            entry = {"tool": step.tool.uses, "folder": str(getattr(step.folder, "name", "")), "exe": portable(step.exe)}
            if machine:
                entry["version"] = version_of(step.folder)
                if named := step.folder.get("tool", "packages", []):
                    entry["packages"] = package_states(named)
            if analyses := (step.tool.extra or {}).get("analyses"):
                entry["analyses"] = analyses
            tools[tag] = entry
            for base in step.card_base:
                if base.is_file() and base.name not in cards:
                    cards[base.name] = hashlib.sha256(base.read_bytes()).hexdigest()
    out["tools"] = tools
    if cards:
        out["base_cards"] = cards
    data = (configuration.own or {}).get("data") or (errand.plot or {}).get("data")
    if data:
        out["data"] = data
    if machine:
        out["git"] = {"heimdall": git_state(heimdall_root()), "work": git_state(Path(w["root"])) if (w := work_record()) else {}}
        out["host"], out["stack"] = socket.gethostname(), os.environ.get("HEIMDALL_STACK", "")
        if held := inside():
            out["image"] = held
        out["points"] = dict(Counter(state_of(p)[0] for p in plans))
    return out


def constants_lines(data: dict) -> list[str]:
    """A run's constants in two lines, as `heimdall status` heads its points with them (V200)."""
    seeds: Any = data.get("seeds")
    first = [f"{data.get('events', 0):,} events", f"{data.get('threads', 1)} thread(s)",
             f"{data.get('parallelism', 1)} at once", f"seeds {seeds if isinstance(seeds, str) else ' '.join(map(str, seeds))}"]
    if fixed := data.get("fixed"):
        first.append("fixed " + ", ".join(f"{k} {v.get('tag')}" for k, v in fixed.items()))
    tools = [f"{tag} ({t.get('tool')}{' ' + t['version'] if t.get('version') else ''})" for tag, t in data.get("tools", {}).items()]
    return ["   " + " · ".join(first), *(["   tools: " + ", ".join(tools)] if tools else [])]
