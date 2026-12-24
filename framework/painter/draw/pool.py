"""A pass's jobs run through the command's one pool (round 41, V542, V543, doc:plot-backends).

`run(graph, workers=…)` runs a `draw.graph.Graph` and returns its `Outcome`. At most `slots` jobs run at once, `py`
and `cmd` alike: `min(jobs, cores, workers)`, the cores this process may run on (`taskset` narrows them). A `py` job
goes to the command's one process pool, made lazily at the first job and kept for the command's later passes: a
forkserver, matplotlib (Agg) and runner.plugins preloaded, each worker replaced after `tasks_per_child` jobs and deaf
to SIGINT, so a stop reaches the parent alone. A job runs in its worker under the parent's environment and folder as
they were when it was started, and leaves the worker as it found them. A `cmd` job's argv run in order from a thread
of the parent. At one slot every job runs in this process, no pool made.

A job's `writes` are its files: a `py` job's function gets them as `writes=`, each `<name>.part<suffix>`, renamed to
its name when the job is done; a file not made fails the job. A job's failure is its own: the jobs needing it are
skipped, its group is incomplete. A dead worker breaks the pool: it is made again and the jobs that were running are
run again one at a time, each alone, so the one that kills its worker is failed and the rest go on. A stop (`should_stop`
or a KeyboardInterrupt) starts nothing more, gives running `py` jobs `grace` seconds, ends running `cmd` jobs at once,
removes a stopped `py` job's `.part` files once its process is ended, and leaves every group with a job not done
incomplete; the KeyboardInterrupt is raised again, carrying the outcome.
"""

from __future__ import annotations

import atexit
import concurrent.futures as futures
import importlib
import itertools
import multiprocessing
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import traceback
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, field
from pathlib import Path

from core.primitives import plugins

from painter.draw import ticks
from painter.draw.graph import Call, Graph, Job

PRELOAD = ["matplotlib", "matplotlib.backends.backend_agg", "core.primitives.plugins"]
_POLL = 0.1                                      # seconds between looks at should_stop while jobs run


@dataclass
class Outcome:
    done: dict = field(default_factory=dict)          # id → the job's result
    failed: dict = field(default_factory=dict)        # id → (why, traceback)
    skipped: dict = field(default_factory=dict)       # id → the failed job it needed
    stopped: set = field(default_factory=set)
    kept: set = field(default_factory=set)            # done before: its stamp stored and its files there (draw.stamps)
    whole: set = field(default_factory=set)           # groups every job of which is done
    incomplete: set = field(default_factory=set)


def cores() -> int:
    """The cores this process may run on (`taskset` narrows them), else the machine's (macOS has no affinity)."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count() or 1


# ── the command's one pool ───────────────────────────────────────────────────────────────────────

_pool: futures.ProcessPoolExecutor | None = None
_shape: tuple[int, int] = (0, 0)                     # (workers, tasks per child) it was made with


def _deaf() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def _context():
    context = multiprocessing.get_context("forkserver")
    context.set_forkserver_preload(PRELOAD)
    return context


def _executor(workers: int, tasks_per_child: int) -> futures.ProcessPoolExecutor:
    """The command's pool, made when first asked for, and again when asked for more workers or another task limit."""
    global _pool, _shape
    if _pool is None or _shape[0] < workers or _shape[1] != tasks_per_child:
        _drop(wait=True)
        _pool = futures.ProcessPoolExecutor(workers, mp_context=_context(), initializer=_deaf,
                                            max_tasks_per_child=tasks_per_child)
        _shape = (workers, tasks_per_child)
    return _pool


def _drop(*, wait: bool, kill: bool = False) -> None:
    """The pool shut down (its processes ended first when `kill`), so the next job makes another."""
    global _pool, _shape
    if _pool is None:
        return
    processes = list((getattr(_pool, "_processes", None) or {}).values()) if kill else []
    for process in processes:
        process.terminate()
    for process in processes:                          # ended before anything of theirs is cleared
        process.join(5.0)
        if process.is_alive():
            process.kill()
            process.join()
    _pool.shutdown(wait=wait, cancel_futures=True)
    _pool, _shape = None, (0, 0)


atexit.register(lambda: _drop(wait=False, kill=True))


# ── one job's work ──────────────────────────────────────────────────────────────────────────────

def partial(path: Path) -> Path:
    """Where a job writes `path` before it is done: `<name>.part<suffix>` beside it."""
    path = Path(path)
    return path.with_name(f"{path.stem}.part{path.suffix}")


def _function(call: Call):
    where = call.where
    module = plugins.load(where, where.stem) if isinstance(where, Path) else importlib.import_module(where)
    return getattr(module, call.function)


def _call(call: Call, writes: tuple, environ: dict | None, folder: str | None, pages=None):
    """A `py` job's work, in a worker or here: ("ok", result) or ("failed", why, traceback). Under the parent's
    environment and folder when given; the process's own are put back after, whatever the job set. `pages`: who hears
    its pages (draw.ticks)."""
    kept_environ, kept_folder = dict(os.environ), os.getcwd()
    try:
        if environ is not None:
            os.environ.clear()
            os.environ.update(environ)
        if folder:
            os.chdir(folder)
        function = _function(call)
        with ticks.heard_by(pages):
            result = function(*call.args, writes=tuple(map(partial, writes))) if writes else function(*call.args)
        return ("ok", result)
    except Exception as error:                     # a job's failure is that job's
        return ("failed", f"{type(error).__name__}: {error}", traceback.format_exc())
    finally:
        os.environ.clear()
        os.environ.update(kept_environ)
        os.chdir(kept_folder)


def _alone(connection, call, writes, environ, folder) -> None:
    """A job run again alone, in a process of its own (after its pool died): its result sent back."""
    _deaf()
    connection.send(_call(call, writes, environ, folder))
    connection.close()


class _Commands:
    """`cmd` jobs, each from a thread of the parent: its argv in order, the first that fails ending it."""

    def __init__(self, slots: int):
        self.threads = futures.ThreadPoolExecutor(max_workers=slots, thread_name_prefix="draw-cmd")
        self.running: dict[str, subprocess.Popen] = {}
        self.lock = threading.Lock()
        self.ended = False

    def submit(self, job: Job):
        return self.threads.submit(self._run, job)

    def _run(self, job: Job):
        tails = []
        for argv, cwd in job.run:
            with self.lock:
                if self.ended:
                    return ("failed", "stopped", "")
                process = subprocess.Popen(list(argv), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                           stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
                self.running[job.id] = process
            out, _ = process.communicate()
            with self.lock:
                self.running.pop(job.id, None)
            tails.append(out)
            if process.returncode:
                return ("failed", f"{Path(argv[0]).name} exited {process.returncode}", "".join(tails)[-4000:])
        return ("ok", len(job.run))

    def end(self) -> None:
        with self.lock:
            self.ended = True
            for process in self.running.values():
                process.terminate()
        self.threads.shutdown(wait=True)


# ── the scheduler ───────────────────────────────────────────────────────────────────────────────

def run(graph: Graph, *, workers: int, say_done=None, should_stop=lambda: False, grace: float = 10.0,
        tasks_per_child: int = 100, stamps: dict | None = None) -> Outcome:
    """Every job of `graph` run (see the module's text); `say_done(job, state)` in this process as each settles,
    state one of done, kept, failed, skipped, stopped; its `page(job, drawn)`, when it has one, as a job of several
    pages draws them. `stamps`: a group's draw.stamps.Stamps; a job of it whose stamp
    is stored and whose files are there is kept, done without running (its `after` asked all the same), and one done
    is recorded there at once."""
    return _Pass(graph, workers, say_done, should_stop, grace, tasks_per_child, stamps or {}).run()


class _Pass:
    def __init__(self, graph, workers, say_done, should_stop, grace, tasks_per_child, stamps):
        self.graph, self.say_done, self.should_stop, self.stamps = graph, say_done, should_stop, stamps
        self.grace, self.tasks = float(grace), int(tasks_per_child)
        self.slots = max(1, min(len(graph) or 1, cores(), int(workers)))
        self.outcome = Outcome()
        self.running: dict = {}                     # future → job
        self.said_page = getattr(say_done, "page", None)
        self.pages: dict[str, tuple[Path, int]] = {}   # a running job's id → its pages' file (draw.ticks), what it held
        self.folder: Path | None = None                # where those files are, this machine's own
        self.commands: _Commands | None = None

    # the settled jobs
    def _settled(self) -> set:
        o = self.outcome
        return set(o.done) | set(o.failed) | set(o.skipped) | o.stopped

    def _say(self, job: Job, state: str) -> None:
        if self.say_done:
            self.say_done(job, state)

    def _heard(self, job: Job) -> Path | None:
        """The file a job of several pages counts them in, when someone asks."""
        if self.said_page is None or job.pages < 2:
            return None
        if self.folder is None:
            self.folder = Path(tempfile.mkdtemp(prefix="heimdall-pages-"))
        self.pages[job.id] = (self.folder / str(len(self.pages)), 0)
        return self.pages[job.id][0]

    def _say_pages(self) -> None:
        for job in list(self.running.values()):
            path, before = self.pages.get(job.id, (None, 0))
            if path is not None and path.exists() and (drawn := path.stat().st_size) > before:
                self.pages[job.id] = (path, drawn)
                self.said_page(job, drawn)

    def _finish(self, job: Job, result) -> None:
        """A job's result taken: its files renamed into place, its `after` asked for more jobs; or its failure, and
        the jobs needing it skipped."""
        if result[0] == "ok":
            missing = [p for p in job.writes if not (partial(p) if job.kind == "py" else Path(p)).exists()]
            if missing:
                result = ("failed", f"did not write {missing[0]}", "")
            else:
                for path in job.writes if job.kind == "py" else ():
                    partial(path).replace(path)
        if result[0] == "ok":
            self.outcome.done[job.id] = result[1]
            if job.group in self.stamps:
                self.stamps[job.group].done(job)
            self._say(job, "done")
            if job.after and not self._stopping:
                self.graph.add(job.after(result[1]) or [])
            return
        for path in job.writes if job.kind == "py" else ():
            partial(path).unlink(missing_ok=True)
        self.outcome.failed[job.id] = (result[1], result[2])
        self._say(job, "failed")
        for later in self.graph.needing(job.id):
            if later not in self._settled():
                self.outcome.skipped[later] = job.id
                self._say(self.graph.jobs[later], "skipped")

    def _keep(self) -> None:
        """Every ready job whose stamp is stored and whose files are there settled as kept, and what their `after`s add
        looked at too."""
        while not self._stopping:
            kept = [job for job in self._ready({j.id for j in self.running.values()})
                    if job.group in self.stamps and self.stamps[job.group].kept(job)]
            if not kept:
                return
            for job in kept:
                self.outcome.done[job.id] = None
                self.outcome.kept.add(job.id)
                self._say(job, "kept")
                if job.after:
                    self.graph.add(job.after(None) or [])

    def _ready(self, busy=()) -> list[Job]:
        """The graph's ready jobs, each prepared from the outcome so far (Graph.prepared) before its stamp is read."""
        settled = self._settled()
        return [self.graph.prepared(job, self.outcome)
                for job in self.graph.ready(self.outcome.done, settled | set(busy), settled)]

    def _start(self, job: Job):
        for path in job.writes:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        if job.kind == "cmd":
            if self.commands is None:
                self.commands = _Commands(self.slots)
            return self.commands.submit(job)
        return _executor(self.slots, self.tasks).submit(_call, job.run, job.writes, dict(os.environ), os.getcwd(),
                                                        self._heard(job))

    def run(self) -> Outcome:
        self._stopping = False
        try:
            if self.slots == 1:
                self._serial()
            else:
                self._parallel()
        except KeyboardInterrupt as stop:
            self._stop()
            self._groups()
            stop.outcome = self.outcome
            raise
        finally:
            if self.commands is not None:
                self.commands.end()
            if self.folder is not None:
                shutil.rmtree(self.folder, ignore_errors=True)
        self._groups()
        return self.outcome

    def _serial(self) -> None:
        while True:
            if self._stopping or self.should_stop():
                break
            self._keep()
            ready = self._ready()
            if not ready:
                return
            job = ready[0]
            for path in job.writes:
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            if job.kind == "cmd":
                self.commands = self.commands or _Commands(1)
                result = self.commands._run(job)
            else:
                result = _call(job.run, job.writes, None, None, self._counting(job))
            self._finish(job, result)
        self._stop()

    def _counting(self, job: Job):
        """A job of several pages in this process: each said at once."""
        if self.said_page is None or job.pages < 2:
            return None
        drawn = itertools.count(1)
        return lambda: self.said_page(job, next(drawn))

    def _parallel(self) -> None:
        while True:
            if self._stopping or self.should_stop():
                self._stop()
                return
            self._keep()
            busy = set(j.id for j in self.running.values())
            try:
                for job in self._ready(busy)[:self.slots - len(self.running)]:
                    self.running[self._start(job)] = job
            except BrokenProcessPool:                # it died before its futures said so: mended, `job` still ready
                self._mend([])
                continue
            if not self.running:
                return
            finished, _ = futures.wait(list(self.running), timeout=_POLL, return_when=futures.FIRST_COMPLETED)
            self._say_pages()
            broken = []
            for future in finished:
                job = self.running.pop(future)
                error = future.exception()
                if isinstance(error, BrokenProcessPool):
                    broken.append(job)
                elif error is not None:
                    self._finish(job, ("failed", f"{type(error).__name__}: {error}",
                                       "".join(traceback.format_exception(error))))
                else:
                    self._finish(job, future.result())
            if broken:
                self._mend(broken)

    def _mend(self, broken: list) -> None:
        """The pool died under `broken` (and every py job then running): made again, and each of them run again alone,
        in a process of its own, so the one that kills its worker is failed by its exit code."""
        dying = [f for f, j in self.running.items() if j.kind == "py"]
        futures.wait(dying, timeout=5.0)               # the dead pool settles them: each broken, or done before it died
        for future in dying:
            job = self.running.pop(future)
            error = future.exception() if future.done() else BrokenProcessPool()
            if isinstance(error, BrokenProcessPool):
                broken.append(job)
            else:
                self._finish(job, future.result() if error is None else ("failed", f"{type(error).__name__}: {error}", ""))
        _drop(wait=False, kill=True)
        context = _context()
        for job in broken:
            if self._stopping or self.should_stop():
                self._stopping = True
                return
            reader, writer = context.Pipe(duplex=False)
            process = context.Process(target=_alone, args=(writer, job.run, job.writes, dict(os.environ), os.getcwd()))
            process.start()
            writer.close()
            result = None
            while process.is_alive() or reader.poll():
                if reader.poll(_POLL):
                    try:
                        result = reader.recv()
                    except EOFError:
                        pass
                    break
                if self.should_stop():
                    self._stopping = True
                    process.join(self.grace)
                    process.terminate()
                    break
            process.join()
            if self._stopping and result is None:
                return
            self._finish(job, result or ("failed", f"its worker died (exit {process.exitcode})", ""))

    def _stop(self) -> None:
        """Nothing more started; running py jobs given `grace` seconds, running cmd jobs ended at once; every job not
        settled is stopped."""
        self._stopping = True
        if self.commands is not None:
            self.commands.end()
        for future, job in list(self.running.items()):
            if job.kind == "cmd":                  # ended: stopped, whatever it exited with
                del self.running[future]
        if self.running:
            finished, _ = futures.wait(list(self.running), timeout=self.grace)
            for future in finished:
                job = self.running.pop(future)
                error = future.exception()
                if error is None:
                    self._finish(job, future.result())
                elif not isinstance(error, BrokenProcessPool):
                    self._finish(job, ("failed", f"{type(error).__name__}: {error}", ""))
            if self.running:
                _drop(wait=False, kill=True)
            self.running.clear()
        for job in self.graph:
            if job.id not in self._settled():
                self.outcome.stopped.add(job.id)
                for path in job.writes if job.kind == "py" else ():   # its process ended: nothing writes them now
                    partial(path).unlink(missing_ok=True)
                self._say(job, "stopped")

    def _groups(self) -> None:
        o = self.outcome
        for job in self.graph:
            (o.incomplete if job.id not in o.done else o.whole).add(job.group)
        o.whole -= o.incomplete
