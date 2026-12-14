"""Where things are, and how a name in a config becomes a path (rank 0).

doc:paths; doc:layout Three roots:

* **Heimdall** (`heimdall_root()`): the framework, as git has it. Always the one this code runs from; a
  `$HEIMDALL` that names another is refused.
* **Himinbjorg** (`himinbjorg()`, `$HIMINBJORG`, once `$HEIMDALL_MACHINE`, by default ~/Himinbjorg): what this machine
  built — the stack, the venv, Heimdall's compiled apps, downloads and builds.
* **the work dir** (`work_root()`): configs, modules, datasets and what runs make. `$HEIMDALL_WORK`, or the
  first folder up from the working directory whose `heimdall.toml` has a `[work]` table (as git finds its
  repository). Markers under Heimdall's `tests/` are skipped: the tests' fixture is found only
  through `$HEIMDALL_WORK`.

Every key that takes a path has exactly one convention root: there is no search path and no
fallback, because a lookup that tries several places is how one of v1's bugs happened.

    bare `name`     → the convention root of the key + name
    `./sub/name`    → the work dir + sub/name (not the working directory: V13)
    `/abs/path`     → as written
    `../x`          → refused; write ./… instead
"""

from __future__ import annotations

import contextlib
import functools
import os
import re
import shutil
import subprocess
import time
import tomllib
from pathlib import Path

from .errors import HeimdallError, did_you_mean, say_retired

#: A folder is Heimdall when it holds all of these.
MARKERS = ("framework/runner", "framework/tools", "framework/schema/run.toml")
#: A work dir's marker: a heimdall.toml with a [work] table.
MARKER_FILE = "heimdall.toml"

HEIMDALL_VAR = "HEIMDALL"
WORK_VAR = "HEIMDALL_WORK"
RESULTS_VAR = "HEIMDALL_RESULTS"
RECORDS_VAR = "HEIMDALL_RECORDS"
CACHE_VAR = "HEIMDALL_CACHE"
CONFIGS_VAR = "HEIMDALL_CONFIGS"
REPORTS_VAR = "HEIMDALL_REPORTS"


def usable_cores() -> int:
    """The cores this process may run on (`taskset` narrows them, K3), else the machine's (macOS has no affinity); at
    least one. What counts cores to use (parallelism = "auto", --plan's note, utils build's -j, a draw pool) reads this;
    `threads = 0` stays the machine's os.cpu_count(), since it is in an identity. In a Slurm job, what it asked for,
    `$SLURM_CPUS_PER_TASK` (design 19 P2, A2): a site that binds no affinity (`param`) shows every CPU of the node; a
    `taskset` inside the job narrows it further, so the smaller of the two."""
    allocated = os.environ.get("SLURM_CPUS_PER_TASK", "")
    try:
        affinity = max(len(os.sched_getaffinity(0)), 1)
    except AttributeError:
        affinity = os.cpu_count() or 1
    if allocated.isdigit() and int(allocated) > 0:
        return min(int(allocated), affinity)
    return affinity


def is_heimdall(path: Path) -> bool:
    return all((path / marker).exists() for marker in MARKERS)


@functools.cache
def heimdall_root() -> Path:
    """Heimdall: where this code is (framework/runner/paths.py, two levels up)."""
    root = Path(__file__).resolve().parents[2]
    if not is_heimdall(root):
        raise HeimdallError(f"{root} is not a Heimdall", hint=f"it must contain {', '.join(MARKERS)}")
    given = os.environ.get(HEIMDALL_VAR)
    if given and Path(given).expanduser().resolve() != root:
        raise HeimdallError(f"two Heimdalls: ${HEIMDALL_VAR} is {given}, this is {root}",
                       hint="source the gjallarhorn.sh of the one you mean")
    return root


#: heimdall.toml's tables and keys (doc:layout): any other is refused. [sites.<site>] work is its twin there (site.py). [slurm] (once [cluster]) is the
#: machine's defaults for heimdall run --with slurm (V114): its keys are the errand file's, checked by cluster.py.
WORK_KEYS = {"work": ("name",), "framework": ("expects",), "run": ("keep", "log", "with")}
#: `[run] with`: how `heimdall run` runs its points when no --with or --here says (design 19 D10).
WITH = ("direct", "slurm")
#: What a point's logs keep (V201), `[run] log` in heimdall.toml or machine.toml (the work dir's over the machine's):
#: a digest's first and last lines, the earlier attempts kept with their digests and cards and with their whole
#: logs, and a detached worker's progress line every so many seconds.
LOG_DEFAULTS = {"head": 100, "tail": 200, "digests": 9, "full": 3, "worker_every": 60, "runs": 5, "compact": True}
#: How the watch views read on this machine's terminal: `columns`, a grid's names a row (watch.grid).
WATCH_DEFAULTS = {"columns": 5}
#: How a run's state files are kept and read on this machine (design 29): a point's live.json rewritten every
#: `live_every` seconds, a job's state.json every `heartbeat`; a job silent `lost_after` seconds is asked after, and a
#: point's live.json `stalled_after` intervals old while its job lives is stalled. Its filesystem's speed decides.
RUNS_DEFAULTS = {"live_every": 5, "heartbeat": 10, "lost_after": 180, "stalled_after": 6}
#: The free space a run or a drawing needs on each filesystem it writes, in GB (V443); `0` turns the floor off.
DISK_DEFAULTS = {"free_gb": 1}
#: What a run keeps beyond records/ and results/ (V149); by default nothing more than a finished point's cards
#: and configs, each tool's digest (V201), and the prepare caches.
KEEP_WORDS = {"logs": "every tool's whole output (records/<A>/<E>/<R>/logs/<point>/<tool>.full.log; its digest, <tool>.log, always)",
              "journal": "every event but heartbeats (status.jsonl, for heimdall runs -w --file): about 2 MB a point per "
                         "million events at one thread, for Pythia",
              "work": "a finished point's whole working folder (scratch files, copies, what its tools left)",
              "cache": "card checks, converted reference data, the plot stage's working files and skip markers"}
WORK_TABLES = ("slurm", "sites")


def _slurm_table(data: dict, where: str) -> dict:
    """A settings file's tables, `[cluster]` read as `[slurm]` until 2027-01-01 and said once (round 46 P1.2, D11)."""
    if "cluster" not in data:
        return data
    if "slurm" in data:
        raise HeimdallError("both [cluster] and [slurm]: [cluster] is [slurm]'s old name", where=where, hint="keep [slurm]")
    data = dict(data)
    data["slurm"] = data.pop("cluster")
    say_retired("[cluster]", "[slurm]", where)
    return data


def with_value(given, where: str) -> str:
    """`[run] with`, checked: one of WITH."""
    if given not in WITH:
        raise HeimdallError(f"[run] with is {given!r}", where=where, hint=f"one of {', '.join(WITH)}")
    return given


def work_meta(root: Path) -> dict:
    """A work dir's heimdall.toml, checked: its name ([work] name, else the folder's), [framework] expects, and
    [slurm] as written (`[cluster]` its old name), [run] keep, log and with."""
    marker = root / MARKER_FILE
    try:
        data = tomllib.loads(marker.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read {marker}: {error}") from None
    data = _slurm_table(data, str(marker))
    known = ", ".join([*(f"[{table}] {' '.join(keys)}" for table, keys in WORK_KEYS.items()),
                       *(f"[{table}]" for table in WORK_TABLES)])
    for table, value in data.items():
        if table in WORK_TABLES and isinstance(value, dict):
            continue
        if table not in WORK_KEYS or not isinstance(value, dict):
            raise HeimdallError(f"unknown table '{table}'", where=str(marker), hint=f"heimdall.toml has {known}")
        for key, item in value.items():
            if key not in WORK_KEYS[table]:
                raise HeimdallError(f"unknown key '{table}.{key}'", where=str(marker), hint=f"heimdall.toml has {known}")
            if (table, key) == ("run", "keep"):
                keep_words(item, f"{marker}: [run] keep")
            elif (table, key) == ("run", "log"):
                log_values(item, f"{marker}: [run] log")
            elif (table, key) == ("run", "with"):
                with_value(item, f"{marker}: [run] with")
            elif not isinstance(item, str):
                raise HeimdallError(f"'{table}.{key}' must be a string, got {item!r}", where=str(marker))
    return {"name": data.get("work", {}).get("name") or root.name,
            "expects": data.get("framework", {}).get("expects", ""),
            "slurm": dict(data.get("slurm", {})),
            "sites": dict(data.get("sites", {})),
            "with": data.get("run", {}).get("with", ""),
            "keep": sorted(keep_words(data.get("run", {}).get("keep", []), f"{marker}: [run] keep")),
            "log": log_values(data.get("run", {}).get("log", {}), f"{marker}: [run] log")}


def log_values(given, where: str) -> dict:
    """`[run] log`'s table, checked: each key one of LOG_DEFAULTS, each value a whole number ≥ 0 (compact: a bool)."""
    if not isinstance(given, dict):
        shown = ", ".join(f"{k} = {str(v).lower() if isinstance(v, bool) else v}" for k, v in LOG_DEFAULTS.items())
        raise HeimdallError(f"{where}: a table, {{ {shown} }}", where=where)
    for key, value in given.items():
        if key not in LOG_DEFAULTS:
            raise HeimdallError(f"{where}: no '{key}' to set", where=where,
                           hint=did_you_mean(key, LOG_DEFAULTS) or f"it has {', '.join(LOG_DEFAULTS)}")
        if isinstance(LOG_DEFAULTS[key], bool):              # compact: true or false
            if not isinstance(value, bool):
                raise HeimdallError(f"{where}: {key} is true or false, got {value!r}", where=where)
        elif isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise HeimdallError(f"{where}: {key} must be a whole number ≥ 0, got {value!r}", where=where)
    return dict(given)


def log_settings() -> dict:
    """What a run's logs keep (V201): LOG_DEFAULTS, under machine.toml's [run] log, under the work dir's."""
    out = dict(LOG_DEFAULTS)
    out.update(log_values(machine_settings().get("run", {}).get("log", {}), f"{machine_file()}: [run] log"))
    try:
        work = find_work()
    except HeimdallError:
        work = None
    if work is not None:
        out.update(work_meta(work)["log"])
    return out


def run_with() -> str:
    """`[run] with` (design 19 D10): how `heimdall run` runs its points when no --with or --here says, the work dir's
    heimdall.toml over machine.toml's; "" when neither says."""
    given = machine_settings().get("run", {}).get("with", "")
    if given:
        with_value(given, f"{machine_file()}: [run] with")
    try:
        work = find_work()
    except HeimdallError:
        work = None
    return (work_meta(work)["with"] if work is not None else "") or given


def watch_settings() -> dict:
    """machine.toml's [watch] over WATCH_DEFAULTS: the machine's alone, never a work dir's or an errand's (it says how
    the developer's terminal reads, not what a study is). `columns` is a whole number from 1 to 12."""
    given = machine_settings().get("watch", {})
    where = f"{machine_file()}: [watch]"
    if not isinstance(given, dict):
        raise HeimdallError(f"{where} is a table, [watch] columns = 5", where=str(machine_file()))
    for key, value in given.items():
        if key not in WATCH_DEFAULTS:
            raise HeimdallError(f"{where}: no '{key}' to set", where=str(machine_file()),
                                hint=did_you_mean(key, WATCH_DEFAULTS) or f"it has {', '.join(WATCH_DEFAULTS)}")
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 12:
            raise HeimdallError(f"{where}: {key} must be a whole number from 1 to 12, got {value!r}",
                                where=str(machine_file()))
    return {**WATCH_DEFAULTS, **given}


def runs_settings() -> dict:
    """machine.toml's [runs] over RUNS_DEFAULTS, the machine's alone: each a number of seconds above 0, but
    `stalled_after`, a whole number of intervals, 1 or more."""
    given = machine_settings().get("runs", {})
    where = f"{machine_file()}: [runs]"
    if not isinstance(given, dict):
        raise HeimdallError(f"{where} is a table, [runs] live_every = 5", where=str(machine_file()))
    for key, value in given.items():
        if key not in RUNS_DEFAULTS:
            raise HeimdallError(f"{where}: no '{key}' to set", where=str(machine_file()),
                                hint=did_you_mean(key, RUNS_DEFAULTS) or f"it has {', '.join(RUNS_DEFAULTS)}")
        whole = key == "stalled_after"
        if isinstance(value, bool) or not isinstance(value, int if whole else (int, float)) or value < (1 if whole else 0) \
                or (not whole and value == 0):
            raise HeimdallError(f"{where}: {key} must be " + ("a whole number, 1 or more" if whole else
                                                              "a number of seconds above 0") + f", got {value!r}",
                                where=str(machine_file()))
    return {**RUNS_DEFAULTS, **given}


def disk_settings() -> dict:
    """machine.toml's [disk] over DISK_DEFAULTS, the machine's alone: `free_gb`, a number of GB, 0 or more."""
    given = machine_settings().get("disk", {})
    where = f"{machine_file()}: [disk]"
    if not isinstance(given, dict):
        raise HeimdallError(f"{where} is a table, [disk] free_gb = 1", where=str(machine_file()))
    for key, value in given.items():
        if key not in DISK_DEFAULTS:
            raise HeimdallError(f"{where}: no '{key}' to set", where=str(machine_file()),
                                hint=did_you_mean(key, DISK_DEFAULTS) or f"it has {', '.join(DISK_DEFAULTS)}")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise HeimdallError(f"{where}: {key} must be a number of GB, 0 or more (0: off), got {value!r}",
                                where=str(machine_file()))
    return {**DISK_DEFAULTS, **given}


def _made(path: Path) -> Path:
    """`path`, or its nearest parent that exists: where a folder not yet made would be written."""
    path = Path(path)
    while not path.exists() and path != path.parent:
        path = path.parent
    return path


def _device(path: Path):
    return path.stat().st_dev


def check_free(folders, what: str) -> None:
    """Refused when a filesystem among `folders`' (each measured at its nearest existing parent) has less free space
    than machine.toml's [disk] free_gb (V443): a run or a drawing started there would end in a full disk, part-written."""
    floor = disk_settings()["free_gb"]
    if not floor:
        return
    short, seen = [], set()
    for folder in folders:
        made = _made(folder)
        device = _device(made)
        if device in seen:
            continue
        seen.add(device)
        free = shutil.disk_usage(made).free / 1e9
        if free < floor:
            short.append(f"{made}: {free:.2f} GB free, under the floor of {floor:g} GB")
    if short:
        raise HeimdallError(f"{what} needs room on the disk: " + "; ".join(short), where=str(machine_file()),
                            hint="clear space, or lower [disk] free_gb in machine.toml")


def keep_words(given, where: str = "--keep") -> set[str]:
    """`keep` words, from a list or "logs,work": each one of KEEP_WORDS."""
    words = given.split(",") if isinstance(given, str) else given
    if not isinstance(words, list) or not all(isinstance(w, str) for w in words):
        raise HeimdallError(f"{where}: a list of words ({', '.join(KEEP_WORDS)})", where=where)
    out = {w.strip() for w in words if w.strip()}
    if unknown := sorted(out - set(KEEP_WORDS)):
        raise HeimdallError(f"nothing called {', '.join(repr(u) for u in unknown)} to keep", where=where,
                       hint=did_you_mean(unknown[0], KEEP_WORDS) or "; ".join(f"{w}: {d}" for w, d in KEEP_WORDS.items()))
    return out


_KEEP_ASKED: set[str] = set()                     # this command's own (--keep, --logs, --journal)


def ask_keep(words) -> None:
    """The command line's keep words, for this process (cli.main)."""
    _KEEP_ASKED.clear()
    _KEEP_ASKED.update(keep_words(list(words)))


def keep() -> set[str]:
    """What this run keeps: the command line's words, the work dir's heimdall.toml [run] keep and the machine's
    machine.toml [run] keep, together."""
    words = set(_KEEP_ASKED) | keep_words(machine_settings().get("run", {}).get("keep", []), f"{machine_file()}: [run] keep")
    try:
        work = find_work()
    except HeimdallError:
        work = None
    return words | (set(work_meta(work)["keep"]) if work is not None else set())


def keeping(word: str) -> bool:
    return word in keep()


def is_work(path: Path) -> bool:
    """A work dir: a heimdall.toml with a [work] table."""
    marker = path / MARKER_FILE
    if not marker.is_file():
        return False
    try:
        return isinstance(tomllib.loads(marker.read_text(encoding="utf-8")).get("work"), dict)
    except (OSError, tomllib.TOMLDecodeError):
        return False


@functools.cache
def _search(start: str) -> Path | None:
    tests = heimdall_root() / "tests"
    for candidate in [Path(start), *Path(start).parents]:
        if candidate.is_relative_to(tests):
            continue
        if is_work(candidate):
            return candidate
    return None


_FOUND: dict[tuple[str, str | None], Path | None] = {}


def find_work(start: Path | None = None) -> Path | None:
    """The work dir: $HEIMDALL_WORK, or the walk up from `start` (the working directory); None outside one. One answer a
    process for a start and a $HEIMDALL_WORK (a plan asks it for every point): `forget_work` forgets them."""
    given = os.environ.get(WORK_VAR)
    key = (str(start or Path.cwd()), given)
    if key in _FOUND:
        return _FOUND[key]
    if given:
        root = Path(given).expanduser().resolve()
        if not is_work(root):
            raise HeimdallError(f"${WORK_VAR} = {root} is not a work dir",
                           hint=f"a work dir has a {MARKER_FILE} with a [work] table: heimdall utils setup <dir>")
    else:
        root = _search(str((start or Path.cwd()).resolve()))
    _FOUND[key] = root
    return root


def forget_work() -> None:
    """Forget every `find_work` answer: a work dir made, moved or marked since."""
    _FOUND.clear()


def work_root() -> Path:
    root = find_work()
    if root is None:
        raise HeimdallError("not inside a work dir", where=str(Path.cwd()),
                       hint="cd into one, or make one: heimdall utils setup <dir>")
    return root


def reset() -> None:
    """Forget the cached search (tests that make and move work dirs, or tool folders)."""
    forget_work()
    _search.cache_clear()
    heimdall_root.cache_clear()
    _tool_chains.cache_clear()


def _rooted(var: str, name: str) -> Path:
    value = os.environ.get(var)
    return Path(value).resolve() if value else work_root() / name


def results_root() -> Path:
    """Where products go: $HEIMDALL_RESULTS (tests set it) or <work>/results."""
    return _rooted(RESULTS_VAR, "results")


def records_root() -> Path:
    """What runs recorded, a folder per configuration (V157, tools_point.RunFolders): its points' provenance,
    identity and .complete (`points/`, precious), their working folders (`logs/`: cards, configs,
    logs, FIFOs, scratch files; safe to delete), the page documents (`plots/`), the run's snapshot
    (`config/`), points.json and cluster submissions. $HEIMDALL_RECORDS (tests set it) or <work>/records;
    `heimdall u-rec clean` takes only logs and leftovers unless told --records."""
    return _rooted(RECORDS_VAR, "records")


def cache_root() -> Path:
    """Derived, rebuilt on demand: prepare caches, card checks, converted reference data. $HEIMDALL_CACHE
    (tests set it) or <work>/.cache."""
    return _rooted(CACHE_VAR, ".cache")


def reports_root() -> Path:
    """Where reports are built (heimdall u-res report, V207–V211): $HEIMDALL_REPORTS (tests set it) or <work>/reports."""
    return _rooted(REPORTS_VAR, "reports")


def dataset_listed(path: Path) -> bool:
    """Whether the work dir's datasets.toml lists this file of datasets/ (heimdall utils setup fetches it)."""
    import tomllib
    work = find_work()
    manifest = work / "datasets.toml" if work is not None else None
    try:
        files = tomllib.loads(manifest.read_text(encoding="utf-8")).get("files", {}) if manifest and manifest.is_file() else {}
        return Path(path).resolve().relative_to((work / "datasets").resolve()).as_posix() in files
    except (ValueError, OSError, tomllib.TOMLDecodeError):
        return False


def configs_root() -> Path:
    """Where errand files and their cards are: $HEIMDALL_CONFIGS or <work>/configs (a record's snapshot, V158)."""
    return _rooted(CONFIGS_VAR, "configs")


def config_name(errand) -> str:
    """How `heimdall run` names a run's config: <A>/<E>, its path under configs/ without .toml."""
    path = Path(errand.path).resolve()
    try:
        return str(path.relative_to(configs_root().resolve()).with_suffix(""))
    except ValueError:
        return f"{errand.assignment}/{path.stem}"


#: A record's snapshot file, in its config/ folder (record.py writes it).
SNAPSHOT = "snapshot.toml"


def in_record() -> bool:
    """True while configs_root() is a record's config/ (configs_at, over a snapshot): its files keep their old names."""
    return (configs_root() / SNAPSHOT).is_file()


@contextlib.contextmanager
def configs_at(folder: Path):
    """configs_root() at `folder` while the block runs: a record's snapshot, read as configs/ is (V158)."""
    before = os.environ.get(CONFIGS_VAR)
    os.environ[CONFIGS_VAR] = str(folder)
    try:
        yield folder
    finally:
        if before is None:
            os.environ.pop(CONFIGS_VAR, None)
        else:
            os.environ[CONFIGS_VAR] = before


def work_build() -> Path:
    """The work dir's compiled things: module programs, Rivet/, deps/, flags.mk."""
    return work_root() / "build"


def datasets_root() -> Path:
    return work_root() / "datasets"


STACK_VAR = "HEIMDALL_STACK"
MACHINE_VAR = "HIMINBJORG"
#: MACHINE_VAR's old name (design 19 D6), read when it is unset until 2027-01-01 and said once.
OLD_MACHINE_VAR = "HEIMDALL_MACHINE"
#: Himinbjorg when $HIMINBJORG is not set (the user's choice, 2026-10-12: Heimdall's hall).
DEFAULT_MACHINE = "~/Himinbjorg"


def himinbjorg() -> Path:
    """What this machine built, apart from the checkout: $HIMINBJORG, else its old name $HEIMDALL_MACHINE (said once),
    else ~/Himinbjorg."""
    given = os.environ.get(MACHINE_VAR)
    if not given and (given := os.environ.get(OLD_MACHINE_VAR)):
        say_retired(f"${OLD_MACHINE_VAR}", f"${MACHINE_VAR}", "an old rc block or script: export HIMINBJORG instead")
    return Path(given or DEFAULT_MACHINE).expanduser()


#: Where the run registry is, when not <Himinbjorg>/runs (tests set it).
RUNS_VAR = "HEIMDALL_RUNS"


def runs_folder() -> Path:
    """The run registry's folder (runs.folder; a hub's greeting names it, V445): $HEIMDALL_RUNS, else <Himinbjorg>/runs."""
    given = os.environ.get(RUNS_VAR)
    return Path(given).expanduser() if given else himinbjorg() / "runs"


def machine_file() -> Path:
    """This machine's settings: <Himinbjorg>/machine.toml (recipes/machine.template.toml says what)."""
    return himinbjorg() / "machine.toml"


def machine_settings() -> dict:
    """machine.toml's tables ({} when there is none): [settings], [env] and [packages.<name>] are the
    stack build's (recipes/build_stack.py), [slurm] (once [cluster]) is heimdall run --with slurm's defaults for every
    work dir, and makes this machine a login node."""
    file = machine_file()
    try:
        return _slurm_table(tomllib.loads(file.read_text(encoding="utf-8")), str(file))
    except FileNotFoundError:
        return {}
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"cannot read this machine's settings: {error}", where=str(file)) from None


#: The image's own Himinbjorg, read-only, set inside an image (heimdall.def's %environment; design 19 P3 step 3).
IMAGE_ROOT_VAR = "HIMINBJORG_IMAGE"


def program_root() -> Path:
    """What runs: inside an image its own Himinbjorg ($HIMINBJORG_IMAGE), else Himinbjorg. What is kept (runs/,
    workdirs.toml, machine.toml, tools/, style.toml, images/, forge/) is always himinbjorg()'s, the host's."""
    given = os.environ.get(IMAGE_ROOT_VAR)
    return Path(given) if given else himinbjorg()


#: The shim's relay (recipes/platforms/container/shim.sh): a folder through which a process in an image asks the host
#: to run one of Slurm's commands (V583).
RELAY_VAR = "HEIMDALL_RELAY"
#: The longest a relayed command is waited for before the relay is taken for gone.
RELAY_WAIT = 300.0


def host_run(argv: list[str], timeout: float | None = None) -> subprocess.CompletedProcess:
    """One of Slurm's commands, run here, or inside an image on the host through the shim's relay: as subprocess.run
    with the output captured as text (errors replaced)."""
    relay = os.environ.get(RELAY_VAR)
    if not relay:
        return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    ask = f"{relay}/{os.getpid()}-{time.monotonic_ns()}"
    Path(f"{ask}.write").write_bytes(b"".join(a.encode() + b"\0" for a in argv))
    os.replace(f"{ask}.write", f"{ask}.req")
    begun, limit = time.monotonic(), timeout or RELAY_WAIT
    while not os.path.exists(f"{ask}.rc"):
        if time.monotonic() - begun > limit:
            if timeout:
                raise subprocess.TimeoutExpired(argv, timeout)
            raise HeimdallError(f"the shim's relay did not run {argv[0]} in {limit:g} s", where=relay,
                                hint="the shim that started this command has ended, or is stuck")
        time.sleep(0.05)
    said = [Path(f"{ask}.{end}").read_text(encoding="utf-8", errors="replace") for end in ("rc", "out", "err")]
    for end in ("rc", "out", "err"):
        Path(f"{ask}.{end}").unlink(missing_ok=True)
    return subprocess.CompletedProcess(argv, int(said[0].strip() or 1), said[1], said[2])


def host_which(command: str) -> str | None:
    """Where a command is on this machine, or inside an image on the host (the relay's `which`)."""
    if not os.environ.get(RELAY_VAR):
        return shutil.which(command)
    done = host_run(["which", command])
    return done.stdout.strip() or None if done.returncode == 0 else None


def stack_dir() -> Path:
    """The loaded stack's base: the program root, or its stacks/<toolkit>/ for an isolated toolkit's
    (gjallarhorn.sh sets $HEIMDALL_STACK; doc:stack). Its compiled apps and builds go with it: they
    are linked against that stack."""
    name = os.environ.get(STACK_VAR)
    return program_root() / "stacks" / name if name else program_root()


def apps_dir() -> Path:
    """Heimdall's compiled apps (App_*.exe) and Herwig's repository, for the loaded stack."""
    return Path(os.environ["HEIMDALL_APPS"]) if os.environ.get("HEIMDALL_APPS") else stack_dir() / "apps"


def forge_dir() -> Path:
    """Builds in progress for the loaded stack: make/ (Heimdall's intermediates), tests/, scratch/."""
    if os.environ.get("HEIMDALL_FORGE"):
        return Path(os.environ["HEIMDALL_FORGE"])
    return himinbjorg() / "forge" if os.environ.get(IMAGE_ROOT_VAR) else stack_dir() / "forge"


def tool_roots() -> list[tuple[str, Path]]:
    """Where tool folders are, nearest first: the work dir's tools/
    ("work"), Himinbjorg's tools/ ("machine"), Heimdall's framework/tools/ ("shipped")."""
    out = []
    work = find_work()
    if work is not None:
        out.append(("work", work / "tools"))
    out.append(("machine", himinbjorg() / "tools"))
    out.append(("shipped", heimdall_root() / "framework" / "tools"))
    return out


def tool_chains() -> dict[str, list[tuple[str, Path]]]:
    """Each tool folder's name → the folders that make it, nearest first: the first folder of that name on
    the search path (tool_roots), then, when its tool.toml says extends = "<name>", the chain of <name>
    (of its own name: the next folder of it down the path). A nearer folder without extends replaces a
    farther one whole."""
    return _tool_chains(tuple((origin, str(root)) for origin, root in tool_roots()))


@functools.cache
def _tool_chains(roots: tuple[tuple[str, str], ...]) -> dict[str, list[tuple[str, Path]]]:
    found: dict[str, list[tuple[str, Path]]] = {}
    for origin, root in roots:
        for folder in sorted(Path(root).iterdir()) if Path(root).is_dir() else ():
            if folder.is_dir() and not folder.name.startswith((".", "_")):
                found.setdefault(folder.name, []).append((origin, folder))

    def chain(name: str, level: int, seen: tuple[Path, ...]) -> list[tuple[str, Path]]:
        places = found.get(name, [])
        if level >= len(places):
            below = f" below {places[-1][1]}" if places else ""
            raise HeimdallError(f"no tool folder '{name}'{below} to extend", where=str(seen[-1] / "tool.toml"),
                           hint="tool folders: " + ", ".join(sorted(found)))
        origin, folder = places[level]
        if folder in seen:
            raise HeimdallError("tool folders extend each other in a circle: "
                           + " → ".join(f.name for f in (*seen, folder)), where=str(folder / "tool.toml"))
        spec_file = folder / "tool.toml"
        extends = None
        if spec_file.is_file():
            try:
                extends = tomllib.loads(spec_file.read_text(encoding="utf-8")).get("extends")
            except tomllib.TOMLDecodeError as error:
                raise HeimdallError(f"not valid TOML: {error}", where=str(spec_file)) from None
        if extends is None:
            return [(origin, folder)]
        if not isinstance(extends, str):
            raise HeimdallError("extends names one tool folder", where=str(spec_file))
        return [(origin, folder), *chain(extends, level + 1 if extends == name else 0, (*seen, folder))]

    return {name: chain(name, 0, ()) for name in found}


def placeholders() -> dict[str, str]:
    """{heimdall}, {apps} and {work} (doc:layout); {work} only inside a work dir."""
    out = {"heimdall": str(heimdall_root()), "apps": str(apps_dir())}
    work = find_work()
    if work is not None:
        out["work"] = str(work)
    return out


def portable(path) -> str:
    """A path as an identity records it: under a known root, written with that root's placeholder, so
    a point's identity does not change when Heimdall, Himinbjorg, the stack or a work dir moves."""
    return portable_texts()(str(path))


def portable_texts():
    """A function writing every known root inside a string as its placeholder ({apps}, {stack}, {base},
    {work}, {machine}, {heimdall}), the longest root first, as it is written and as it resolves: an argv's
    `--input=/…/x`, a card's path, paths joined with commas. What a fingerprint holds (V137). {stack}
    is the loaded stack's installs ($HEIMDALL_INSTALL), where a standard tool's program is found; {base} the
    loaded conda base ($HEIMDALL_BASE), whose Python runs a script tool (it moves with its stack, not with
    Himinbjorg's name)."""
    work = find_work()
    return _portable_texts(str(apps_dir()), str(installs_dir()), str(himinbjorg()), str(heimdall_root()),
                           str(work) if work is not None else "", str(base_dir() or ""), program=str(program_root()))


def identity_texts():
    """portable_texts for what an identity hashes: also a configs root other than the work dir's configs/ (a
    record's snapshot, V158) written as it reads there, `{work}/configs/…`, so a run of its snapshot plans its
    points to the identities they ran with (a card's path is in Pythia's argv; its content's sha256 is
    hashed anyway). A record's provenance keeps the real paths (portable)."""
    work = find_work()
    if work is None or configs_root().resolve() == (work / "configs").resolve():
        return portable_texts()
    return _portable_texts(str(apps_dir()), str(installs_dir()), str(himinbjorg()), str(heimdall_root()),
                           str(work), str(base_dir() or ""), str(configs_root()), program=str(program_root()))


def installs_dir() -> Path:
    """The loaded stack's installs: $HEIMDALL_INSTALL, else <stack>/stack."""
    return Path(os.environ["HEIMDALL_INSTALL"]) if os.environ.get("HEIMDALL_INSTALL") else stack_dir() / "stack"


def base_dir() -> Path | None:
    """The loaded stack's conda base ($HEIMDALL_BASE: base/.pixi/envs/default), or None (a venv's stack)."""
    return Path(os.environ["HEIMDALL_BASE"]) if os.environ.get("HEIMDALL_BASE") else None


@functools.lru_cache(maxsize=8)
def _portable_texts(apps: str, installs: str, machine: str, heimdall: str, work: str, base: str = "", configs: str = "",
                    program: str = ""):
    roots = [("{apps}", apps), ("{stack}", installs), ("{machine}", machine), ("{heimdall}", heimdall)]
    if program and program != machine:                   # an image's own Himinbjorg reads as the host's
        roots.append(("{machine}", program))
    if work:
        roots.append(("{work}", work))
    if configs:                                          # identity_texts: a configs root elsewhere reads as configs/
        roots.append(("{work}/configs", configs))
    if base:
        roots.append(("{base}", base))
    pairs = []
    for name, root in roots:
        for form in {str(Path(root).expanduser()), str(Path(root).expanduser().resolve())}:
            if form not in ("", "/"):
                pairs.append((form, name))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    patterns = [(re.compile(re.escape(form) + r"(?=/|$|[^\w.\-])"), name) for form, name in pairs]

    def portable_text(text: str) -> str:
        for pattern, name in patterns:
            text = pattern.sub(lambda _: name, text)
        return text
    return portable_text


def unportable(text: str) -> str:
    """A path portable() wrote, under today's roots ({work}, {heimdall}, {apps}, {machine}); anything else as
    it is (a record written before, with absolute paths)."""
    roots = {"{apps}": apps_dir, "{stack}": installs_dir, "{machine}": himinbjorg, "{heimdall}": heimdall_root, "{work}": work_root,
             "{base}": lambda: base_dir() or ""}
    for name, root in roots.items():
        if text == name or text.startswith(name + "/"):
            return str(root()) + text[len(name):]
    return text


#: Keys whose root is the point's own directory: resolve() is always given it (`root=`).
POINT_KEYS = ("prelim", "input", "output")

#: Keys whose bare names are beside the file that names them (the errand file, an imported file): resolve() is
#: given that file's folder (`folder=`), which every errand file gives; ROOTS' configs/<A>/ is for a caller with none.
BESIDE = ("master", "import", "card", "filters", "style_file")

#: The convention root of each path-taking key, as a function of the assignment (doc:paths).
ROOTS = {
    "config":     lambda assignment: configs_root(),
    "master":     lambda assignment: configs_root() / assignment,
    "import":     lambda assignment: configs_root() / assignment,
    "card": lambda assignment: configs_root() / assignment,
    "executable": lambda assignment: work_build() / assignment,
    "data":       lambda assignment: datasets_root(),
    "filters":    lambda assignment: configs_root() / assignment,
    "style_file": lambda assignment: configs_root() / assignment,
}


def resolve(value: str, key: str, *, assignment: str = "", root: Path | None = None, folder: Path | None = None,
            where: str | None = None) -> Path:
    """The path a config value names, under the rules above.

    `root` overrides the convention root (the runner passes a point's directory for `[prelim]`
    names and outputs); `folder`, the folder of the file naming it, is the root of a BESIDE key's bare
    name; otherwise `key` picks it from ROOTS.
    """
    if not isinstance(value, str) or not value:
        raise HeimdallError(f"expected a path, got {value!r}", where=where)
    if value.startswith("../") or value == ".." or "/../" in value:
        raise HeimdallError(f"'{value}' climbs out of its root", where=where,
                       hint="write it relative to the work dir as ./…, or give an absolute path")
    if value.startswith("/"):
        return Path(value)
    if value.startswith("./"):
        return work_root() / value[2:]
    if root is None:
        if key in POINT_KEYS:
            raise HeimdallError(f"'{key}' paths are under a point's directory, which was not given", where=where)
        if key not in ROOTS:
            raise HeimdallError(f"no convention root for key '{key}'", where=where)
        root = Path(folder) if folder is not None and key in BESIDE else ROOTS[key](assignment)
    return root / value


def config_file(name: str) -> Path:
    """`heimdall run <config>`: configs/<config>, `.toml` optional, unless it starts with ./ or /."""
    path = resolve(name, "config")
    if path.suffix != ".toml" and not path.exists():
        path = path.with_name(path.name + ".toml")
    if not path.is_file():
        raise HeimdallError(f"no errand file '{name}'", where=str(path),
                       hint="configs are looked up under configs/<folder>/<E>.toml; "
                            "start the name with ./ to give a path from the work dir")
    return path


def disk_size(path: Path) -> int:
    """The bytes of a file, or of every file under a folder; 0 for what is not there."""
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def human_size(size: int) -> str:
    """`size` bytes as "12 B", "3.4 kB", "1.2 MB" or "5.6 GB"."""
    for unit in ("B", "kB", "MB", "GB"):
        if size < 1000 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000
    return ""
