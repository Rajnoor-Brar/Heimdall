"""What the user sees while points run (rank 4).

doc:views, V72. A view hears the run's events (events.py) and nothing else: one
reducer, `State`, turns them into points and their tools, and the views render it, the same whether the
events come from the run in this process, from its watch socket (`heimdall runs -w`), or from a --journal file.

* `LiveView` (rich, on a terminal): each running point under its heading and time so far, one line
  per running tool — tool, phase, a bar, the count, rate and ETA — and its last warning on a line of its
  own under it, with each finished point printed above it.
* `PlainView` (a pipe, a log file, or `--plain`): one block per point when it ends, and a progress line
  every few seconds while it runs.

**A view never blocks the run.** Everything a view prints goes through `_Screen`, one background thread:
an event only queues a line, and the screen's own clock redraws, so a terminal that stops reading
(paused, Ctrl-S) stops the display, never the run (V32).
"""

from __future__ import annotations

import json
import os
import queue
import select
import selectors
import signal
import sys
import threading
import time
from pathlib import Path
from typing import NamedTuple

from .status import clean_text
from .watch_reducer import State, _Point, duration, grid, rate


NEWER = "(a newer Heimdall's stream: shown as far as it is understood)"


def show(shown, event: dict, told: list) -> None:
    """`event` to the view; before the first a newer Heimdall wrote (its `v` above events.VERSION), NEWER said once
    (`told` keeps that it was)."""
    from .events import VERSION
    if not told and isinstance(event.get("v"), int) and event["v"] > VERSION:
        told.append(True)
        shown.say(NEWER)
    shown.event(event)


def _count(value) -> str:
    if value is None:
        return "?"
    return f"{value / 1e6:.2f}M" if value >= 1e6 else f"{value / 1e3:.1f}k" if value >= 1e4 else str(value)


def finished_at(t: float) -> str:
    """'Tue 21 Oct 14:03': when a point ended, local time, for its block's heading."""
    return time.strftime("%a %d %b %H:%M", time.localtime(t))


def clock(seconds: float) -> str:
    """'00:42', '49:11', '09:47:17', '103:02:09': a running point's time so far, or an ETA; the hours
    only once there are some."""
    hours, rest = divmod(int(max(0.0, seconds)), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class _Columns(NamedTuple):
    """The live view's columns, as `LiveView._layout` measures them over the points shown."""
    left: int        # where the time column starts, less its " · ": past every `point N/T` and the tools' name box
    clock: int       # the time column's width: each point's time so far, each tool's ETA
    tags: int        # the tools' name box: the longest tool name shown
    phase: int
    count: int
    rate: int        # 0: no tool shown has a rate, and the column is left out


def _eta(state) -> str:
    if state.done and state.total and state.rate:
        return clock((state.total - state.done) / state.rate)
    return ""


def progress_text(state) -> str:
    parts = [f"{state.tag}"]
    if state.phase:
        parts.append(state.phase)
    if state.done is not None:
        parts.append(f"{_count(state.done)}/{_count(state.total)}" if state.total else _count(state.done))
    if state.rate:
        parts.append(rate(state.rate))
    if _eta(state):
        parts.append(f"ETA {_eta(state)}")
    return " ".join(parts)


# ── the screen ────────────────────────────────────────────────────────────────────────────────

class _Screen:
    """The one thread that talks to the terminal. `line()` queues a line and `frame()` replaces the
    latest live frame; neither waits. `tick`, if given, is called on the thread every half second.
    `close()` flushes for at most `timeout` seconds: a terminal that has stopped reading cannot keep the
    process from ending."""

    def __init__(self, write, update=None, start=None, stop=None, tick=None):
        self._write, self._update, self._start, self._stop_live, self._tick = write, update, start, stop, tick
        self._lines: queue.SimpleQueue = queue.SimpleQueue()
        self._frame = None
        self._wake = threading.Event()
        self._closing = False
        self._broken = False                     # the stream went away (a closed pipe): stop writing
        self._queued = self._done = 0            # lines queued (the caller) and written (the thread)
        self._thread = threading.Thread(target=self._loop, name="heimdall-view", daemon=True)
        self._thread.start()

    def line(self, text: str) -> None:
        self._queued += 1
        self._lines.put(text)
        self._wake.set()

    def drain(self, timeout: float = 3.0) -> bool:
        """Wait until every queued line is written (tests, and anything reading the stream after)."""
        until = time.monotonic() + timeout
        while self._done < self._queued and time.monotonic() < until and self._thread.is_alive():
            self._wake.set()
            time.sleep(0.01)
        return self._done >= self._queued

    def frame(self, renderable) -> None:
        self._frame = renderable
        self._wake.set()

    def _call(self, function, *args) -> None:
        if function is None or self._broken:
            return
        try:
            function(*args)
        except (OSError, ValueError):
            self._broken = True

    def _loop(self) -> None:
        self._call(self._start)
        while True:
            self._wake.wait(0.5)
            self._wake.clear()
            while True:
                try:
                    text = self._lines.get_nowait()
                except queue.Empty:
                    break
                self._call(self._write, text)
                self._done += 1
            if self._tick is not None and not self._closing:
                try:
                    self._tick()
                except Exception:                # a drawing error never stops the screen
                    pass
            latest, self._frame = self._frame, None
            if latest is not None:
                self._call(self._update, latest)
            if self._closing and self._lines.empty():
                self._call(self._stop_live)
                return

    def close(self, timeout: float = 3.0) -> None:
        self._closing = True
        self._wake.set()
        self._thread.join(timeout)


# ── the views ─────────────────────────────────────────────────────────────────────────────────

class PlainView:
    """One block per point, printed when it ends: its heading with the verdict, wall time and when it
    ended, a blank line, only what needs saying (a failed tool, a prepare step) and where the results
    are, and a blank line:

        ── point 2/4: NNPDF23lo ── ok after 1min 12s at Tue 21 Oct 14:03

           done → results/Demo/validation/default/NNPDF23lo


    While a point runs, a progress line every few seconds (the live view draws a table instead)."""

    bold = False
    columns = 5                                   # a grid's names a row (the instance's: machine.toml's [watch])

    def __init__(self, stream=None, every: float = 5.0):
        from .paths import watch_settings
        self.stream = stream or sys.stdout
        self.every = every
        self.columns = watch_settings()["columns"]     # machine.toml's [watch], read once
        self.state = State()
        self.hint = ""
        self._lock = threading.RLock()
        self.screen = self._screen()

    def keys(self, hint: str) -> None:
        """The keys a watcher may press (V183): said once here; the live view keeps them under its frame."""
        if hint and hint != self.hint:
            self.say(hint)
        self.hint = hint

    def _screen(self) -> _Screen:
        def write(text: str) -> None:
            print(text, file=self.stream, flush=True)
        return _Screen(write, tick=self._tick)

    def event(self, event: dict) -> None:
        """A bus subscriber: never blocks (the screen thread prints)."""
        with self._lock:
            for item in self.state.apply(event):
                self._show(item)

    def say(self, text: str) -> None:
        self.screen.line(clean_text(text))       # a worker's log is saved text: no terminal clutter (V195)

    def flush(self) -> None:
        self.screen.drain()

    def end(self) -> None:
        self.screen.close()

    def _show(self, item: tuple) -> None:
        if item[0] == "title":                    # a header, then the title: its first line bold, the rest as said
            for text in item[1:]:
                for number, line in enumerate(text.split("\n") if text else []):
                    self.say(self._title(line) if number == 0 else self._text(line))
        elif item[0] == "say":
            self.say(self._text(item[1]))
        elif item[0] == "ended":                  # the points that ended before the view began: a grid a group
            for word, hint, names in item[1]:
                self.say(self._text(f"── {len(names)} point{'s' if len(names) != 1 else ''} {word}"
                                    + (f" ({hint})" if hint else "")))
                for row in grid(names, self.columns, self._grid_width()):
                    self.say(self._text(row))
                self.say("")
        else:
            _, part, verdict, seconds, lines, ended = item
            for line in self._block(part, verdict, seconds, lines, ended):
                self.say(line)

    def _title(self, line: str) -> str:
        return line

    def _grid_width(self) -> int | None:
        """The width a grid is cut to: none in a log."""
        return None

    def _text(self, line: str) -> str:
        """A line of the run's, as this view prints it."""
        return line

    def _block(self, part: _Point, verdict: str, seconds: float, lines: list[str], ended: float) -> list[str]:
        return [f"{part.heading} ── {verdict} after {duration(seconds)} at {finished_at(ended)}", "", *lines, ""]

    def _tick(self) -> None:
        now = time.monotonic()
        with self._lock:
            for part in self.state.running():
                running = [s for s in part.states if s.running]
                if not running or now - part.last < self.every:
                    continue
                part.last = now
                line = " | ".join(progress_text(s) if (s.phase or s.done is not None) else f"{s.tag} … {s.last_line[:60]}"
                                  for s in running)
                self.say(f"   [{part.name or part.prefix.strip('─ ')}] {line}")


class LiveView(PlainView):
    """The rich version: the same blocks, and under them each running point: its heading and time so
    far, then its running tools, one line each, and a tool's last warning or error on a line of its own
    under its row (a tool with no count yet shows its last line there, dim):

        ── point 3/4: MSTW08lo ── ok after 9h 12min 4s at Tue 21 Oct 14:03

           done → results/Demo/validation/default/MSTW08lo

        point 4/4  · 01:03:17 · PDF4LHC21
          pythia   ·    49:11 · generating ━━━━━━━━━━━━━━━━━━━━━━━━ 1.70M/10.00M 2,812/s
          rivet.12            · analysing  ⠸                        1.70M
             ↳ WARN unvalidated analysis

    A point's time so far and its tools' ETAs share one right-aligned column, past the widest `point N/T` and the
    tools' name box, whose right edge meets it; the other columns line up across points; a blank line parts two
    running points."""

    SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    BAR = 24
    bold = True

    def __init__(self):
        from rich.console import Console
        from rich.live import Live
        self.console = Console()
        self.live = Live(console=self.console, refresh_per_second=4, transient=True,
                         vertical_overflow="crop")      # a guard only: render fits the frame to the console's height
        self.frame = 0
        super().__init__()

    def _screen(self) -> _Screen:            # rich's Live starts, prints, redraws and stops on the thread
        return _Screen(lambda text: self.console.print(text, highlight=False),
                       update=self.live.update, start=self.live.start, stop=self.live.stop, tick=self._tick)

    def _title(self, line: str) -> str:
        from rich.markup import escape
        return f"[bold]{escape(line)}[/bold]"

    def _text(self, line: str) -> str:
        """Escaped: a message's own brackets (`[quantities.pdf]`) are text, not rich's markup (V195)."""
        from rich.markup import escape
        return escape(line)

    def _grid_width(self) -> int | None:
        return self.console.size.width

    def _block(self, part: _Point, verdict: str, seconds: float, lines: list[str], ended: float) -> list[str]:
        from rich.markup import escape
        colour = "green" if verdict == "ok" else "yellow" if verdict in ("stopped", "spare") else "red"
        heading = part.prefix + (f"[bold]{part.name}[/bold]" if part.name else "")
        return [f"{heading} ── [{colour}]{verdict}[/{colour}] after {duration(seconds)} at {finished_at(ended)}", "",
                *(escape(line) for line in lines), ""]

    def _tick(self) -> None:
        with self._lock:
            self.frame += 1
            self.screen.frame(self.render())

    def keys(self, hint: str) -> None:
        self.hint = hint

    def _rows(self, states) -> list[tuple[list, tuple[str, str] | None]]:
        """A line per running tool, its cells (tool, ETA, phase, bar, count, rate), with the note for the line under
        it: (text, style), or None. `_tool` lays the cells out in the columns `_layout` measured."""
        from rich.markup import escape
        from rich.progress_bar import ProgressBar
        rows = []
        for s in states:
            if not s.running:
                continue
            spinner = self.SPIN[self.frame % len(self.SPIN)]
            if s.done is not None and s.total:
                bar = ProgressBar(total=s.total, completed=min(s.done, s.total), width=self.BAR)
                count = f"{_count(s.done)}/{_count(s.total)}"
            elif s.done is not None:
                bar, count = spinner, _count(s.done)
            else:
                bar, count = spinner, ""
            note = ((s.error, "red") if s.error else (s.warning, "yellow") if s.warning
                    else (s.last_line, "dim") if s.last_line and s.done is None else None)
            rows.append(([s.tag, _eta(s), escape(s.phase or ""), bar, count, rate(s.rate) if s.rate else ""], note))
        return rows

    def _layout(self, parts: list[_Point], now: float, rows: list[list]) -> _Columns:
        """The columns the points shown share: the time's (each point's time so far and each tool's ETA, right-aligned
        in one column past the widest `point N/T` and the tools' name box), the box's, and the phase's, count's and
        rate's widths."""
        tags = max((len(r[0]) for r in rows), default=0)
        left = max([len(self._what(p)) for p in parts if p.name] + [self.INDENT + tags])   # pre and post run on past it
        times = [clock(now - p.started) for p in parts] + [r[1] for r in rows]
        return _Columns(left, max(map(len, times), default=0), tags,
                        *(max((self._width(r[i]) for r in rows), default=0) for i in (2, 4, 5)))

    def _tool(self, row: list, cols: _Columns, indent: bool = True, before: int = 0) -> list:
        """A tool's row as a grid's cells: `pythia   ·  13:43 · generating ━━━╺━━━ 26.1k/100.0k 90/s`, its name
        left-aligned in a box whose right edge meets the time column, the ETA under each point's time, the rate last;
        fitted to the console's width past `before` columns (`_fit`)."""
        from rich.markup import escape
        tag, eta, phase, bar, count, per = row
        dot = " [dim]·[/dim] "
        lead = (" " * (cols.left - cols.tags) if indent else "") + f"[bold]{escape(tag)}[/bold]" + " " * (cols.tags - len(tag))
        lead += (dot if eta else "   ") + f"{eta:>{cols.clock}}" + dot.rstrip()
        bar = bar + " " * (self.BAR - self._width(bar)) if isinstance(bar, str) else bar      # a spinner: the bar's room
        cells = [lead, phase + " " * (cols.phase - self._width(phase)), bar]
        if cols.rate:
            return self._fit(cells + [count + " " * (cols.count - len(count)), f"{per:>{cols.rate}}"], before)
        return self._fit(cells + [count], before)

    def _fit(self, cells: list, before: int = 0) -> list:
        """A tool row's cells within the console's width (less `before`): past it the bar goes, then the rate; what is
        left is cut by its grid, never wrapped, so a row is one line and a frame's height is its rows'."""
        width = self.console.size.width - before
        used = lambda shown: sum(self._width(c) for c in shown) + len(shown) - 1      # noqa: E731  a space between cells
        if used(cells) > width:
            cells = cells[:2] + cells[3:]                    # the bar
        if used(cells) > width and len(cells) == 4:
            cells = cells[:3]                                # the rate
        return cells

    @staticmethod
    def _grid(cells: int):
        """A grid of `cells` columns, each one line: cut with an ellipsis, never wrapped."""
        from rich.table import Table
        table = Table.grid(padding=(0, 1))
        for _ in range(cells):
            table.add_column(no_wrap=True, overflow="ellipsis")
        return table

    def _width(self, cell) -> int:
        from rich.text import Text
        if not isinstance(cell, str):
            return self.BAR
        try:
            return Text.from_markup(cell).cell_len
        except Exception:                        # a tool's text that looks like markup
            return len(cell)

    #: Below this many rows for points, the frame shows only the summary and the keys.
    FEWEST = 4

    #: A tool's row sits at least this far in; further when a heading's `point N/T` is wider than it and its name box.
    INDENT = 2

    def _what(self, part: _Point) -> str:
        """`point  34/2520`, `combined (run)`, `pre (before every point)`: a heading's first words."""
        return part.prefix.replace("── ", "").rstrip(": ")

    def _heading(self, part: _Point, now: float, cols: _Columns) -> str:
        """`point   34/2520 ·    38:05 · <name>`: the number padded to the total's digits, the time so far in the column
        the tools' ETAs share (its hours once there are some, as an ETA's), the name last."""
        from rich.markup import escape
        name = f" · [bold]{escape(part.name)}[/bold]" if part.name else ""
        return f"{self._what(part):<{cols.left}} · {clock(now - part.started):>{cols.clock}}{name}"

    def _slowest(self, part: _Point):
        """The running tool furthest from its end (the least done of its total; one with no total after those with),
        for a point shown on one line."""
        running = [s for s in part.states if s.running] or part.states
        if not running:
            return None
        return min(running, key=lambda s: (s.done / s.total) if s.done is not None and s.total else 2.0)

    def render(self):
        """The frame, fitted to the console's height (read each time: a resize redraws at the next refresh): the summary
        line; the running points in full while they fit; when they do not, the longest-running first, each its heading
        and its tools' rows with no note and no blank line, and `… and N more` past the last that fits; one line a point
        when not even one fits so; the keys last. Under FEWEST rows for points, none is shown."""
        from rich.console import Group
        from rich.text import Text
        now = time.time()
        height = self.console.size.height
        parts = self.state.running()
        head = [Text(self.state.summary(), style="bold", no_wrap=True, overflow="ellipsis")]
        tail = [Text(""), Text(self.hint, style="dim", no_wrap=True, overflow="ellipsis")] if self.hint else []
        room = height - len(head) - len(tail) - (1 if parts else 0)      # a blank line under the summary
        if not parts or room < self.FEWEST:
            return Group(*head, *tail)
        full = [row for number, block in enumerate(self._blocks(parts, now, notes=True))
                for row in ([Text("")] if number else []) + block]
        if len(full) <= room:
            return Group(*head, Text(""), *full, *tail)
        oldest = sorted(parts, key=lambda part: part.started)
        shown, fitted, blocks = [], 0, self._blocks(oldest, now, notes=False)
        for number, block in enumerate(blocks):
            more = 1 if number + 1 < len(blocks) else 0               # the `… and N more` row, unless this is the last
            if len(shown) + len(block) + more > room:
                break
            shown += block
            fitted += 1
        if not shown:
            return Group(*head, Text(""), *self._short(oldest, now, room), *tail)
        left = len(oldest) - fitted
        if left:
            shown.append(Text(f"… and {left} more", style="dim"))
        return Group(*head, Text(""), *shown, *tail)

    def _blocks(self, parts: list[_Point], now: float, notes: bool) -> list[list]:
        """Each point's rows: its heading, then a row per running tool (and, with `notes`, a tool's note under its row).
        The columns line up across every point. One renderable a row."""
        from rich.text import Text
        sections = [(part, self._rows(part.states)) for part in parts]
        cols = self._layout(parts, now, [row for _, rows in sections for row, _ in rows])
        out = []
        for part, rows in sections:
            title = Text.from_markup(self._heading(part, now, cols))
            title.no_wrap, title.overflow = True, "ellipsis"
            block = [title]
            for row, note in rows:               # a grid per row, padded alike, so a note under it moves no column
                cells = self._tool(row, cols)
                table = self._grid(len(cells))
                table.add_row(*cells)
                block.append(table)
                if notes and note is not None:
                    block.append(Text(f"{' ' * (cols.left - cols.tags + 3)}↳ {note[0]}", style=note[1], no_wrap=True,
                                      overflow="ellipsis"))
            out.append(block)
        return out

    def _short(self, parts: list[_Point], now: float, room: int) -> list:
        """Each running point on one line, the longest-running first: its heading and time, its slowest tool's row;
        past `room` rows, the last row is `… and N more`. For a frame too low for one point's rows."""
        from rich.text import Text
        fits = parts if len(parts) <= room else parts[:room - 1]
        slowest = [self._slowest(part) for part in fits]
        rows = [self._rows([s])[0][0] if s is not None and s.running else None for s in slowest]
        cols = self._layout(fits, now, [row for row in rows if row is not None])
        headings = []
        for part in fits:
            heading = Text.from_markup(self._heading(part, now, cols))
            heading.no_wrap, heading.overflow = True, "ellipsis"
            headings.append(heading)
        before = max((h.cell_len for h in headings), default=0) + 1
        cells = [self._tool(row, cols, indent=False, before=before) if row is not None else [] for row in rows]
        table = self._grid(1 + max(map(len, cells), default=0))
        for heading, row in zip(headings, cells):
            table.add_row(heading, *row)
        shown = [table]
        if len(fits) < len(parts):
            shown.append(Text(f"… and {len(parts) - len(fits)} more", style="dim"))
        return shown


def view(plain: bool = False, every: float = 5.0) -> PlainView:
    """The live view on a terminal (when rich is there), plain lines otherwise (a progress line each `every`
    seconds: a detached run's log takes one a minute)."""
    if not plain and sys.stdout.isatty():
        try:
            return LiveView()
        except ImportError:
            pass
    return PlainView(every=every)


# ── heimdall runs -w ─────────────────────────────────────────────────────────────────────────────────

# ── keys, and following a run's socket (V183) ──────────────────────────────────────────────────

class Keys:
    """A terminal's keys, one at a time, unechoed (cbreak: ICANON and ECHO off, so a key needs no Enter and does
    not garble the view; ISIG kept, so Ctrl-C is still SIGINT; output untouched). The terminal is put back on
    leaving, at exit, on SIGTERM (then the default), on Ctrl-Z (and set again on fg). A process killed by
    SIGKILL cannot: `reset` mends the terminal."""

    def __init__(self, source):
        self.source = source                    # a file descriptor, or a stream (stdin)
        self.fd = -1
        self._saved = None
        self._handlers: dict = {}

    def __enter__(self) -> "Keys":
        import atexit
        import termios
        self.fd = self.source if isinstance(self.source, int) else self.source.fileno()
        self._saved = termios.tcgetattr(self.fd)
        self._cbreak()
        atexit.register(self.restore)
        if threading.current_thread() is threading.main_thread():
            for signum, handler in ((signal.SIGTERM, self._on_term), (signal.SIGTSTP, self._on_stop),
                                    (signal.SIGCONT, self._on_continue)):
                self._handlers[signum] = signal.signal(signum, handler)
        return self

    def _cbreak(self) -> None:
        import termios
        mode = termios.tcgetattr(self.fd)
        mode[3] &= ~(termios.ICANON | termios.ECHO)
        mode[6][termios.VMIN], mode[6][termios.VTIME] = 1, 0
        termios.tcsetattr(self.fd, termios.TCSANOW, mode)

    def restore(self) -> None:
        import termios
        if self._saved is not None:
            try:
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self._saved)
            except (OSError, termios.error):
                pass

    def _on_term(self, signum, frame) -> None:
        self.restore()
        signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)

    def _on_stop(self, signum, frame) -> None:
        self.restore()
        signal.signal(signal.SIGTSTP, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGTSTP)

    def _on_continue(self, signum, frame) -> None:
        signal.signal(signal.SIGTSTP, self._on_stop)
        try:
            if os.tcgetpgrp(self.fd) == os.getpgrp():
                self._cbreak()
        except OSError:
            pass

    def __exit__(self, *exc) -> None:
        self.restore()
        for signum, handler in self._handlers.items():
            signal.signal(signum, handler)
        self._saved = None


def _escape(fd: int, wait: float = 0.05) -> None:
    """The rest of an escape sequence, its ESC read: read and dropped, so that F2's `ESC O Q` or an arrow's
    `ESC [ A` is no `q` or `a`. CSI (`ESC [`, parameters, a final byte; the Linux console's F1–F5 `ESC [ [ A`),
    SS3 (`ESC O` and one byte), or Alt and a key (`ESC` and it). A lone ESC (nothing follows within `wait`)
    is dropped alone."""
    def byte() -> bytes:
        ready, _, _ = select.select([fd], [], [], wait)
        return os.read(fd, 1) if ready else b""
    second = byte()
    if second == b"[":
        first = byte()
        if first == b"[":                                   # ESC [ [ A: the final byte follows
            byte()
            return
        while first and not 0x40 <= first[0] <= 0x7e:       # parameters and intermediates, up to the final byte
            first = byte()
    elif second == b"O":
        byte()


def follow(source, *, plain: bool = False, keys: int | None = None, on_key=None, on_interrupt=None, proc=None,
           hint: str = "", every: float = 5.0) -> str:
    """Drive a view from a run's watch socket (V183), with keys. `source`: a connected socket, or a callable
    giving one or None (a worker that has not opened its socket yet), tried again while `proc` lives. `keys`:
    a file descriptor to read keys from (a terminal in cbreak, or a pipe in tests), each passed to
    `on_key(key, view)`; a SIGINT here (or a Ctrl-C byte from a pipe) calls `on_interrupt(view)`. Either may
    return how following ends. Returns "ended" (the run's stream ended), "dropped" (this watcher fell behind),
    "gone" (the worker ended before it had a socket), or what a key returned ("detached")."""
    from .events import Lines
    shown = view(plain, every)
    shown.keys(hint)
    interrupted = threading.Event()
    previous = None
    if threading.current_thread() is threading.main_thread():
        previous = signal.signal(signal.SIGINT, lambda signum, frame: interrupted.set())
    selector = selectors.DefaultSelector()
    if keys is not None:
        selector.register(keys, selectors.EVENT_READ, "keys")
    sock, lines, told = None, Lines(), []
    try:
        while True:
            if sock is None:
                sock = source() if callable(source) else source
                if sock is not None:
                    selector.register(sock, selectors.EVENT_READ, "events")
                elif proc is not None and proc.poll() is not None:
                    return "gone"
            if interrupted.is_set():
                interrupted.clear()
                if on_interrupt is not None and (outcome := on_interrupt(shown)):
                    return outcome
            for key, _ in selector.select(0.1 if sock is None else 0.25):
                if key.data == "keys":
                    pressed = os.read(keys, 1)
                    if not pressed:                       # the key source closed: keys no more
                        selector.unregister(keys)
                        keys = None
                        continue
                    if pressed == b"\x03":                 # Ctrl-C as a byte (a pipe, a raw terminal)
                        interrupted.set()
                        continue
                    if pressed == b"\x1b":                 # a function or arrow key: no letter of it is a key
                        _escape(keys)
                        continue
                    if on_key is not None and (outcome := on_key(pressed.decode("utf-8", "replace"), shown)):
                        return outcome
                    continue
                data = sock.recv(65536)
                if not data:
                    return "ended"
                for event in lines.feed(data):
                    if event.get("k") == "dropped":
                        return "dropped"
                    if event.get("k") != "hello":
                        show(shown, event, told)
    except OSError as error:
        shown.say(f"the run's watch socket went away ({error})")
        return "ended"
    finally:
        if previous is not None:
            signal.signal(signal.SIGINT, previous)
        selector.close()
        if sock is not None:
            sock.close()
        shown.end()


def tail(path: Path, lines: int = 40) -> list[str]:
    """A log's last lines."""
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
    except OSError:
        return []


def follow_events(events, *, plain: bool = False) -> int:
    """Drive a view from an iterator of events (a watch socket's) until it ends."""
    shown, told = view(plain), []
    try:
        for event in events:
            if event.get("k") != "hello":
                show(shown, event, told)
    except KeyboardInterrupt:
        pass
    except OSError as error:
        shown.say(f"the run's watch socket went away ({error})")
    finally:
        shown.end()
    return 0


def _inode(path: Path) -> int | None:
    try:
        return path.stat().st_ino
    except OSError:
        return None


def follow_file(journal: Path, *, plain: bool = False, idle_exit: float = 0.0) -> int:
    """`heimdall runs -w --file`: a --journal run's status.jsonl, a job's events.jsonl, or an older run's run.jsonl (V202), each the one run it
    holds (an older file of many runs: from its last run's start), followed until that run says it finished (or
    `idle_exit` seconds of silence). A run of a sweep of runs names the next one's journal when it finishes: follow
    on to it, from the run begun there since; a run begun after moves the file away, and the new one is read whole."""
    from .events import last_run
    shown = view(plain)
    appended = journal.name not in ("run.jsonl", "events.jsonl")    # an older status.jsonl may hold many: scanned
    offset, last = (last_run(journal)[0] if appended and journal.exists() else 0), time.monotonic()
    begun, told, inode = 0.0, [], _inode(journal)
    try:
        while True:
            size = journal.stat().st_size if journal.exists() else 0
            if size < offset or _inode(journal) != inode:     # the next run began the file afresh
                offset, inode = 0, _inode(journal)
            if size > offset:
                with open(journal, encoding="utf-8") as handle:
                    handle.seek(offset)
                    chunk = handle.read()
                complete = chunk[:chunk.rfind("\n") + 1]
                offset += len(complete.encode("utf-8"))
                last = time.monotonic()
                for line in complete.splitlines():
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    show(shown, event, told)
                    if event.get("k") == "run" and event.get("state") == "started":
                        begun = event.get("t", begun)
                    if event.get("k") == "run" and event.get("state") == "finished":
                        if not event.get("next"):
                            return 0
                        journal = Path(event["next"])
                        start, when = last_run(journal) if journal.exists() else (0, 0.0)
                        inode = _inode(journal)
                        offset = start if when >= begun else (journal.stat().st_size if journal.exists() else 0)
                        break
            if idle_exit and time.monotonic() - last > idle_exit:
                shown.say(f"no status for {idle_exit:.0f} s; leaving")
                return 0
            time.sleep(0.25)
    except KeyboardInterrupt:
        return 0
    finally:
        shown.end()
