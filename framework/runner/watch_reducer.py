"""The reducer of a run's events (rank 4): each event folded into `State`, the points and their groups, their verdicts, and the
signals line; no screen."""

from __future__ import annotations

import time
from pathlib import Path

from .status import LEVELS, ToolState, apply
from .tools_point import SHARDS


def duration(seconds: float) -> str:
    """'42.3s', '4min 12s', '2h 58min 7s': how long a point or a tool took."""
    if seconds < 59.95:
        return f"{seconds:.1f}s"
    hours, rest = divmod(round(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}h {minutes}min {secs}s" if hours else f"{minutes}min {secs}s"


SHOWN = 3                                       # a block's distinct warnings (errors) shown, at most (V200)


def signals_line(name: str, said: dict[tuple[str, str], int]) -> str:
    """A block's line for what its tools warned of (or erred), V200: "   warnings: 3 (sherpa 2, rivet 1): <msg>
    (×2); <msg>", the most frequent SHOWN first; "" for none."""
    if not said:
        return ""
    total = sum(said.values())
    by_tool: dict[str, int] = {}
    for (tag, _), count in said.items():
        by_tool[tag or "run"] = by_tool.get(tag or "run", 0) + count
    first = sorted(said.items(), key=lambda kv: -kv[1])[:SHOWN]
    shown = "; ".join(f"{text[:110]}{' (×' + str(count) + ')' if count > 1 else ''}" for (_, text), count in first)
    more = " …" if len(said) > SHOWN else ""
    tools = ", ".join(f"{tag} {count}" for tag, count in by_tool.items())
    return f"   {name}: {total} ({tools}): {shown}{more}"


# ── the reducer ───────────────────────────────────────────────────────────────────────────────

class _Point:
    """One running point: its heading (prefix and name, so a view can embolden the name), when it
    started, the lines its block will carry, and its tools."""

    def __init__(self, prefix: str, name: str, started: float):
        self.prefix, self.name, self.started = prefix, name, started
        self.notes: list[str] = []
        self.failed: list[str] = []
        self.states: list[ToolState] = []
        self.last = 0.0                              # the plain view's last progress line
        self.said: dict[str, dict[tuple[str, str], int]] = {"warn": {}, "error": {}}   # (tool, message) → count (V200)
        self.counts: dict[str, tuple[float, int]] = {}  # a stage's step: (when, count) of its first count, the rate

    @property
    def heading(self) -> str:
        return self.prefix + self.name


#: A point's verdict word, by how it ended: the groups of a late watcher's grids, in their order.
GROUPS = ("complete", "held", "done", "failed", "stopped", "spare")


HELD = "running in another session"


def verdict_of(event: dict) -> str:
    """An ended point's group: a skip is `complete`, or `held` when another session runs it (its message says so)."""
    state = event.get("state")
    if state == "skipped":
        return "held" if str(event.get("msg", "")).startswith(HELD) else "complete"
    return state if state in ("done", "stopped", "spare") else "failed"


def groups_of(records: list[dict], record: str = "") -> list[tuple[str, str, list[str]]]:
    """Ended points as groups, (word, hint, names by index), in GROUPS' order, each only when it has a point; the held
    a group a holder, its hint the skip's own words. `record`: the run's <A>/<E>/<R>, for the failed group's hint."""
    hints = {"complete": "--rerun to run them again", "done": "",
             "failed": f"heimdall log {record or '<A>/<E>/<R>'}/<point> says why",
             "stopped": "partial outputs keep their .partial names",
             "spare": "their point merged without them (V592)"}
    found: dict[tuple[str, str], list[dict]] = {}
    for event in records:
        word = verdict_of(event)
        hint = str(event.get("msg", "")).removesuffix(": skipped") if word == "held" else hints[word]
        found.setdefault((word, hint), []).append(event)
    ordered = sorted(found.items(), key=lambda item: GROUPS.index(item[0][0]))
    return [(word, hint, [e.get("point", "") for e in sorted(events, key=lambda e: e.get("index") or 0)])
            for (word, hint), events in ordered]


def rate(per_second: float, unit: str = "") -> str:
    """'2,812/s', '18/min', '4/h': a count's rate, per second from 1/s, else per minute from 1/min, else per hour; so a
    slow step (a point a minute) never reads 0/s. `unit` goes before the slash ("ev")."""
    scale, per = (1, "s") if per_second >= 1 or per_second <= 0 else (60, "min") if per_second * 60 >= 1 else (3600, "h")
    return f"{per_second * scale:,.0f}{' ' + unit if unit else ''}/{per}"


def grid(names: list[str], columns: int, width: int | None) -> list[str]:
    """`names` in rows of `columns`, in their order, joined by ` | `, each row led by a space, each cell padded to the
    longest name. With `width` (a console's columns) a cell that would make a row longer is cut, ending in `…`; a cell
    is never under 8 characters, so `columns` is lowered until one fits. `width=None` (a log) cuts nothing."""
    if not names:
        return []
    cell = max(len(name) for name in names)
    columns = max(1, columns)
    if width is not None:
        while columns > 1 and (width - 1 - 3 * (columns - 1)) // columns < min(cell, 8):
            columns -= 1
        cell = max(1, min(cell, (width - 1 - 3 * (columns - 1)) // columns))

    def fit(name: str) -> str:
        return (name if len(name) <= cell else name[:cell - 1] + "…").ljust(cell)

    return [" " + " | ".join(fit(name) for name in names[at:at + columns]).rstrip() for at in range(0, len(names), columns)]


class State:
    """Events in, what to print out: `apply` returns ("title", header, title), ("say", text),
    ("block", point, verdict, seconds, lines, finished) and ("ended", groups) items (`groups`: the points that ended
    before the view began, by verdict, see `groups_of`). Points are numbered in the order they start, per run;
    in a sweep of runs (events with `run`, V75) a heading names its run, since a pipelined sweep's runs
    overlap and two runs have points of the same name."""

    def __init__(self):
        self.total: dict[str, int] = {}
        self.number: dict[str, int] = {}
        self.points: dict[tuple[str, str], _Point] = {}
        self.ended: dict[str, int] = {}                  # the points ended, by verdict (done, failed, stopped, spare, complete, held)
        self.record: dict[str, str] = {}                 # a run's record, <A>/<E>/<R> (its `run started` names it)
        self.gathered: dict[str, list[dict]] = {}        # a run's skips before its first point starts: one grid
        self.events: dict[tuple[str, str], int] = {}     # each point's events, from its run's start (`point_events`)
        self.over: set[tuple[str, str]] = set()          # the points ended or skipped: none of their events is left

    def _heading(self, event: dict) -> tuple[str, str]:
        name, index, run = event["point"], event.get("index", 1), event.get("run", "")
        of = f" ({run})" if run else ""
        if event.get("stage") == "combined":
            return f"── combined{of}: ", name
        if index == 0:
            return f"── post (after every point){of}", ""
        if index < 0:
            return f"── pre (before every point){of}", ""
        point, cut, tag = name.partition(f"/{SHARDS}/")
        if cut:                                          # a shard (design 22): under its point, not numbered as one
            return f"── {point}, shard {tag}{of}: ", name
        self.number[run] = self.number.get(run, 0) + 1
        total = str(self.total.get(run) or "?")
        return f"── point {self.number[run]:>{len(total)}}/{total}{of}: ", name

    def _state(self, key: tuple[str, str], tag: str) -> ToolState | None:
        part = self.points.get(key)
        if part is None:
            return None
        found = next((s for s in part.states if s.tag == tag), None)
        if found is None:
            found = ToolState(point=key[1], tag=tag)
            part.states.append(found)
        return found

    def _gathered(self, run: str) -> list[tuple]:
        """The skips a run's start gathered, as one ("ended", groups); after it, a skip is a line of its own."""
        skips = self.gathered.pop(run, None)
        return [("ended", groups_of(skips, self.record.get(run, "")))] if skips else []

    def apply(self, event: dict) -> list[tuple]:
        kind, point, tag, run = event.get("k"), event.get("point", ""), event.get("tool", ""), event.get("run", "")
        key = (run, point)
        if kind == "run" and event.get("state") != "started":
            return self._gathered(run)
        if kind == "point" and event.get("state") == "started" and run in self.gathered:
            return self._gathered(run) + self.apply(event)
        if kind == "run":
            if event.get("state") == "started":
                self.gathered[run] = []
                self.total[run], self.number[run] = event.get("points", 0), 0
                if event.get("record"):
                    self.record[run] = "/".join(Path(event["record"]).parts[-3:])
                if not run:                              # a run of its own: a new start
                    self.points, self.ended, self.events, self.over = {}, {}, {}, set()
                self.events.update({(run, name): int(n) for name, n in (event.get("point_events") or {}).items()})
                return [("title", event.get("header", ""), event.get("title", ""))]
            return []
        if kind == "say":
            return [("say", event.get("msg", ""))]
        if kind == "snapshot":                           # a late watcher: what ended before it came, in one
            records = event.get("ended") or []
            for record in records:
                word = verdict_of(record)
                self.over.add((run, record.get("point", "")))
                self.ended[word] = self.ended.get(word, 0) + 1
                if ((record.get("index") or 0) > 0 and record.get("stage") != "combined"
                        and f"/{SHARDS}/" not in record.get("point", "")):
                    self.number[run] = self.number.get(run, 0) + 1      # a live point after them is numbered on
            return [("ended", groups_of(records, self.record.get(run, "")))] if records else []
        if kind == "step":                               # a stage's step (progress.Reporter): a section, a row a step
            return self._step(event)
        if kind == "parallelism":                        # a live `heimdall runs --jobs JOB M`
            return [("say", f"   {event.get('to')} points at once now" + (f" (was {event['from']})" if event.get("from") else "")
                     + (": the points over it with the least progress run again later" if event.get("forced") else ""))]
        if kind == "point":
            state = event.get("state")
            if state == "started":
                prefix, name = self._heading(event)
                self.points[key] = _Point(prefix, name, event.get("t", time.time()))
                return []
            if state == "requeued":                      # `--jobs … --force` (V484): back in the run's todo, not ended
                prefix, name = self._heading(event)
                self.points.pop(key, None)
                return [("say", f"{prefix}{name}: {event.get('msg') or 'requeued: it runs again from its start'}")]
            if state == "skipped":
                self.over.add(key)
                word = verdict_of(event)
                self.ended[word] = self.ended.get(word, 0) + 1
                prefix, name = self._heading(event)
                if run in self.gathered:                 # a run's already-complete points: gathered for one grid
                    self.gathered[run].append(event)
                    return []
                return [("say", f"{prefix}{name}: {event.get('msg') or 'complete, skipped (--rerun to run it again)'}")]
            ended = event.get("t", time.time())
            self.over.add(key)
            word = verdict_of(event)
            self.ended[word] = self.ended.get(word, 0) + 1
            part = self.points.pop(key, None) or _Point("── ", point, ended)
            seconds = ended - part.started
            for level, tools in (event.get("repeats") or {}).items():     # what the bus said once, counted
                for tool_tag, counted in tools.items():
                    if level in part.said:
                        part.said[level].update({(tool_tag, text): count for text, count in counted.items()})
            shown = {(s.tag, s.error) for s in part.states if s.exit not in (0, None) and s.error}   # on its exit line
            errors = {k: n for k, n in part.said["error"].items() if k not in shown}
            said = [line for name, kept in (("errors", errors), ("warnings", part.said["warn"]))
                    if (line := signals_line(name, kept))]
            if state == "done":
                return [("block", part, "ok", seconds, [*part.notes, *said, f"   done → {event.get('res', '')}"], ended)]
            if state == "stopped":
                return [("block", part, "stopped", seconds, [*part.notes, *part.failed, *said,
                                                             "   partial outputs keep their .partial names"], ended)]
            if state == "spare":                         # its point merged without it (V592): neither failed nor stopped
                return [("block", part, "spare", seconds, [*part.notes, *said, f"   {event.get('msg', '')}"], ended)]
            blame = f" [{event['cause']}]" if event.get("cause") else ""
            return [("block", part, f"FAILED{blame}", seconds,
                     [*part.notes, *part.failed, *said, f"   {event.get('msg', '')}"], ended)]
        part = self.points.get(key)
        if kind == "note":
            if part is not None:
                part.notes.append(event.get("msg", ""))
            return []
        if kind == "tool":
            self._state(key, tag)
            return []
        tool = self._state(key, tag)
        if tool is None:
            return []
        if kind == "log" and (level := LEVELS.get(str(event.get("level", "")))):
            said = part.said[level]
            said[(tag, str(event.get("msg", "")))] = said.get((tag, str(event.get("msg", ""))), 0) + 1
        if kind == "exit":
            tool.running, tool.exit = False, event.get("code")
            verdict = "ok" if event.get("code") == 0 else f"exit {event.get('code')}"
            if tag.endswith(":prepare"):
                part.notes.append(f"   {tag}: {verdict} after {duration(event.get('seconds', 0))}")
            elif event.get("code") != 0:
                extra = f"  ({tool.error})" if tool.error else ""
                part.failed.append(f"   {tag}: {verdict} after {duration(event.get('seconds', 0))}{extra}")
            return []
        apply(tool, event)
        return []

    def _step(self, event: dict) -> list[tuple]:
        """A stage's section (doc:views): opened by its first step, `── <stage> · <Run>`, never counted among the
        run's points; each step a row (done of total, its rate, its extras' note under it); a step's last line kept
        for the block; the stage's end (a step with no name) makes the section a block."""
        stage, name, state, at = event.get("stage", ""), event.get("name", ""), event.get("state"), event.get("t", time.time())
        key = (event.get("run", ""), f"{stage}\0{event.get('of', '')}")
        part = self.points.get(key)
        if name == "" and state == "ended":
            if part is None:
                return []
            self.points.pop(key)
            verdict = event.get("line") or "ok"
            return [("block", part, verdict, at - part.started, list(part.notes), at)]
        if part is None:
            if state != "started":                      # a stage's count heard after its end (a watcher's replay)
                return []
            part = self.points[key] = _Point(f"── {stage} · ", event.get("of", ""), at)
        if state != "started" and name not in part.counts:
            return []                                   # a step's count heard after it ended
        row = self._state(key, name)
        extra = event.get("extra") or {}
        if state == "started":
            row.running, row.done, row.total, row.phase, row.warning = True, 0, event.get("total"), "", ""
            part.counts[name] = (at, 0)
        elif state == "counted":
            row.done = event.get("done", row.done)
            row.total = event.get("total", row.total)
            first_at, first = part.counts.setdefault(name, (at, row.done or 0))
            if at > first_at and row.done is not None:
                row.rate = (row.done - first) / (at - first_at)
        elif state == "ended":
            row.running = False
            part.states = [s for s in part.states if s is not row]   # a finished step leaves its row
            part.counts.pop(name, None)
            if event.get("line"):
                part.notes.append(f"   {event['line']}")
        if "phase" in extra:
            row.phase = str(extra["phase"])
        if "note" in extra:
            row.warning = str(extra["note"])
        row.last_activity = time.monotonic()
        return []

    def running(self) -> list[_Point]:
        return list(self.points.values())

    def summary(self) -> str:
        """`running R · done D/T · failed F · E ev/s`: what the live frame's hidden rows would say in sum (a point
        skipped as complete is done; the rate is the running tools' together)."""
        total = sum(s.rate or 0 for part in self.points.values() for s in part.states if s.running)
        done = self.ended.get("done", 0) + self.ended.get("complete", 0)
        left = self.eta()
        return (f"running {len(self.points)} · done {done}/{sum(self.total.values()) or '?'} · "
                f"failed {self.ended.get('failed', 0)} · {rate(total, 'ev')}"
                + (f" · ~{duration(left)} left" if left is not None else ""))

    def eta(self) -> float | None:
        """Seconds left, roughly: the events left over the events a second now. The events left are each running
        point's (its tool that counts the most, total less done; none counted yet, its whole count) and every point
        not begun nor ended (its `point_events`); the rate is each running point's fastest tool, summed, so a chain's
        tools reading the same events count them once. None when a run gave no counts or nothing has a rate yet."""
        if not self.events:
            return None
        left, per_second = 0, 0.0
        for key, events in self.events.items():
            if key in self.over:
                continue
            part = self.points.get(key)
            if part is None:
                left += events
                continue
            counted = [s for s in part.states if s.total]
            top = max(counted, key=lambda s: s.total, default=None)
            left += max(0, top.total - (top.done or 0)) if top else events
            per_second += max((s.rate or 0 for s in part.states if s.running), default=0)
        return left / per_second if per_second > 0 else None


def socket_of(pid: int):
    """A callable for follow(): the watch socket of process `pid` once it has one, else None."""
    from .events import hubs, open_stream, pid_of

    def connect():
        for name in hubs():
            if pid_of(name) == pid:
                try:
                    return open_stream(name, timeout=1.0)
                except OSError:
                    return None
        return None
    return connect


def started(pid: int, proc, timeout: float | None = None) -> dict | None:
    """--detach (V183): wait until worker `pid` has said its run started (its greeting, or None when it ended
    first)."""
    from .events import Lines
    connect = socket_of(pid)
    until = None if timeout is None else time.monotonic() + timeout
    hello, sock = None, None
    while sock is None:
        if proc.poll() is not None or (until is not None and time.monotonic() > until):
            return None
        sock = connect()
        if sock is None:
            time.sleep(0.1)
    with sock:
        lines = Lines()
        while True:
            data = sock.recv(65536)
            if not data:
                return hello if proc.poll() is None else None
            for event in lines.feed(data):
                if event.get("k") == "hello":
                    hello = event
                elif event.get("k") == "run" and event.get("state") in ("started", "finished"):
                    return hello
