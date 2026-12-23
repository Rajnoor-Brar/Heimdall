"""A tool's streams into records (design 31 03 § Capture): bytes into lines across reads (a line, an escape sequence or
a UTF-8 character cut by a read waits for its rest; `\\r` ends a frame, `\\r\\n` a line); each line cleaned of CSI, OSC,
other escapes, C1 and control characters; classified by the status protocol (its own pipe), else the tool's
`filters.toml` rules, else plain; and emitted:

- progress and phases → the tool's state (`ToolProgress`, a worker's `ToolRow`), never a record;
- a warning or an error → `tool.warning` (2) / `tool.error` (3), its first occurrence with the line, its repeats
  counted and said once at the end with the count; a status message of level notice (what a tool chose or mended in
  its own code) → `tool.notice` (1), the same way;
- a plain line → `tool.line` (0: kept at TRACES only);
- every line, frames folded → the tail (`Ring`), written to `<tool>.<fence>.log` on a failure; at VERBOSE and above
  every line goes to the whole stream as it comes: `<tool>.<fence>.log` plain under THROUGHPUT, `.log.zst` under
  NORMAL and ARCHIVE, one zstd frame a flush.

It reads nothing itself: the worker (round 62) feeds it what its pipes give."""

from __future__ import annotations

import codecs
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from core.logging import catalogue
from core.logging.ring import Ring

#: ECMA-48: a CSI (colours, cursor moves), an OSC (a title; BEL or ST ends it), a charset's choice, a two-byte escape.
ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[()*+][0-9A-Za-z]|\x1b[@-_=>78]"
                    r"|\x9b[0-?]*[ -/]*[@-~]|\x9d[^\x07\x9c]*[\x07\x9c]")
#: What is left after them: ASCII controls but tab, DEL, and the C1 block.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
ENDS = re.compile(r"[\r\n]")
LONGEST = 1 << 20                                      # a line past this is cut: a tool that never ends a line
STATUS_MARK = '{"t": '                                 # where a status line begins: a cut one resynchronises at it
SIGNALS = 50                    # distinct warnings (and errors) a try keeps for its provenance (today's V200)
FACTS = 20                      # `fact` lines a try keeps (today's V203)
#: A status `log` message's level → the level it is said at, and that level's criticality.
SAID = {"notice": "notice", "warn": "warning", "warning": "warning", "error": "error"}
CRIT = {"notice": 1, "warning": 2, "error": 3}
ENVELOPE = ("k", "v", "t", "point", "tool", "run")     # a status message's own keys: no `summary` field


def clean(text: str) -> str:
    return CONTROL.sub("", ESCAPE.sub("", text))


def said_key(text: str) -> str:
    """A message as it is said once: its digits as # ("event 1234 failed" is "event 1235 failed")."""
    return re.sub(r"\d+", "#", text)


class Lines:
    """Bytes into (text, frame) pairs, across reads; the same pairs however the bytes are cut. `frame`: a line a lone
    `\r` ended (a counter's, which the next replaces)."""

    def __init__(self):
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._rest = ""

    def feed(self, data: bytes, final: bool = False) -> list[tuple[str, bool]]:
        text = self._rest + self._decoder.decode(data, final=final)
        out: list[tuple[str, bool]] = []
        start = 0
        while (m := ENDS.search(text, start)) is not None:
            at = m.start()
            if text[at] == "\n":
                out.append((text[start:at], False))
                start = at + 1
            elif at + 1 == len(text):                  # a `\r` last: its `\n` may come in the next read
                if final:
                    out.append((text[start:at], True))
                    start = at + 1
                break
            elif text[at + 1] == "\n":
                out.append((text[start:at], False))
                start = at + 2
            else:
                out.append((text[start:at], True))
                start = at + 1
        self._rest = text[start:]
        if (final and self._rest) or len(self._rest) > LONGEST:
            out.append((self._rest, False))
            self._rest = ""
        return [(clean(line), frame) for line, frame in out]


@dataclass
class ToolProgress:
    """What the worker's `ToolRow` shows of a tool: its phase, its count of total, its last line and when."""
    tag: str
    phase: str = ""
    count: int | None = None
    total: int | None = None
    last_line: str = ""
    last_line_at: float = 0.0
    reported: dict = field(default_factory=dict)       # summary fields, cross sections, facts: the tool's own word


class Capture:
    """One tool's capture in one try. `stream`: its records' Stream (a `core.logging.stream.Stream`); `rules`: its
    filters.toml's `[[rule]]`s; `folder`: where its `.log` files go; `level`, `packaging`: the launch's."""

    def __init__(self, tool: str, fence: int, *, stream, rules: list[dict] = (), folder: Path, task: str | None = None,
                 level: int = 2, packaging: str = "normal", tail: int | None = None, settings: dict | None = None,
                 flush_every: float | None = None):
        given = catalogue.defaults()
        self.tool, self.fence, self.task, self.stream = tool, fence, task, stream
        self.rules = [(re.compile(r["match"]), r) for r in rules]
        self.folder, self.level = Path(folder), catalogue.intensity(level)
        self.pack = catalogue.packaging(packaging, settings)
        self.progress = ToolProgress(tool)
        self.ring = Ring(tail if tail is not None else given["tool_tail"])
        self.lines = {"out": Lines(), "err": Lines()}
        self._status = ""
        self.seen: dict[str, dict[str, list]] = {"notice": {}, "warning": {}, "error": {}}   # key → [count, first line]
        self.record = Kept()                           # what its provenance keeps, as today's status.Reader
        self.flush_every = float(flush_every if flush_every is not None else given["flush_every"])
        self._whole = None                             # the whole stream's file, at VERBOSE and above
        self._buffer: list[str] = []
        self._flushed = time.monotonic()
        self._zstd = None

    # ── input ────────────────────────────────────────────────────────────────────────────────────────────────

    def feed(self, data: bytes, pipe: str = "out", final: bool = False) -> None:
        """What a read of the tool's stdout (`out`) or stderr (`err`) gave; `final` at its end."""
        for text, frame in self.lines[pipe].feed(data, final=final):
            self._line(text, frame)

    def feed_status(self, data: bytes) -> None:
        """What a read of the status pipe gave: JSON lines (src/Status.hh), a cut one read from its last mark."""
        *lines, self._status = (self._status + data.decode("utf-8", "replace")).split("\n")
        for line in lines:
            if not line.strip():
                continue
            message = _parsed(line)
            if message is None:                        # cut (a full pipe dropped its end): read on from its last mark
                self.record.lost += 1
                if (mark := line.rfind(STATUS_MARK, 1)) > 0:
                    message = _parsed(line[mark:])
            if isinstance(message, dict) and "k" in message:
                self._message(message)

    # ── lines ────────────────────────────────────────────────────────────────────────────────────────────────

    def _line(self, text: str, frame: bool) -> None:
        if not frame:
            self.record.count += 1
        if frame:
            self.ring.rewrite(text)
        else:
            self.ring.line(text)
            self._write_whole(text)
        if text.strip():
            self.progress.last_line, self.progress.last_line_at = text.strip()[:200], time.monotonic()
        for pattern, rule in self.rules:
            match = pattern.search(text)
            if match is not None:
                if self._rule(rule, match, text):
                    return
                break
        if not frame:
            self.stream.log(0, "tool.line", task=self.task, fence=self.fence, tool=self.tool, line=text)

    def _rule(self, rule: dict, match: re.Match, text: str) -> bool:
        """A matched rule's message; whether the line is said by it (a plain line otherwise). A rule never fails a
        run: a capture it cannot read is no message."""
        emit, groups = rule.get("emit", "ignore"), match.groupdict()
        try:
            if rule.get("phase") and emit != "phase":
                self.progress.phase = rule["phase"]
            if emit == "progress":
                self.progress.count = int(groups["done"].replace(",", "").replace(" ", ""))
                if groups.get("total"):
                    self.progress.total = int(groups["total"].replace(",", ""))
                if groups.get("xsec"):
                    self.record.cross_section(groups)
                return True
            if emit == "phase":
                self.progress.phase = rule.get("phase") or groups.get("phase") or match.group(0)
                return True
            if emit in ("warn", "warning", "error"):
                self._said("error" if emit == "error" else "warning", text.strip()[:300])
                return True
            if emit in ("reason", "stat") and rule.get("level") in ("warn", "warning", "error"):
                self._said("error" if rule["level"] == "error" else "warning", text.strip()[:300])
            if emit in ("xsec", "integration", "fact", "reason", "stat"):
                self.progress.reported.setdefault(emit, []).append(text.strip()[:300])
            if emit == "fact" and len(self.record.facts) < FACTS and text.strip() not in self.record.facts:
                self.record.facts.append(text.strip()[:300])
            if emit == "stat":
                self.record.stats[(groups.get("what") or text).strip()[:200]] = int(groups["count"].replace(",", ""))
            if emit in ("xsec", "integration") or (emit == "fact" and groups.get("xsec")):
                self.record.cross_section(groups)
        except (KeyError, ValueError, AttributeError, TypeError):
            pass
        return False

    def _message(self, message: dict) -> None:
        kind = message.get("k")
        if kind == "progress":
            self.progress.count = message.get("done", self.progress.count)
            self.progress.total = message.get("total", self.progress.total)
        elif kind == "phase":
            self.progress.phase = str(message.get("phase", ""))
        elif kind == "log" and str(message.get("level")) in SAID:
            self._said(SAID[message["level"]], str(message.get("msg", ""))[:300])
        elif kind not in ("heartbeat",):
            self.progress.reported.setdefault(str(kind), []).append(
                {k: v for k, v in message.items() if k not in ("k", "t", "v")})
        if kind == "xsec":
            self.record.xsec = (message.get("value_pb"), message.get("err_pb"))
        elif kind == "summary":
            self.record.summary.update({k: v for k, v in message.items() if k not in ENVELOPE})

    def _said(self, level: str, text: str) -> None:
        """A notice, a warning or an error: said at its first occurrence with its line; its repeats counted."""
        self.record.keep("warn" if level == "warning" else level, text)
        seen = self.seen[level].setdefault(said_key(text), [0, text])
        seen[0] += 1
        if seen[0] == 1:
            self.stream.log(CRIT[level], f"tool.{level}", task=self.task, fence=self.fence,
                            tool=self.tool, count=1, line=text)

    # ── the plain log ────────────────────────────────────────────────────────────────────────────────────────

    def _whole_path(self) -> Path:
        return self.folder / f"{self.tool}.{self.fence}{self.pack['stream']}"

    def _write_whole(self, text: str) -> None:
        if self.level < catalogue.intensity("verbose"):
            return
        self._buffer.append(text)
        if time.monotonic() - self._flushed >= self.flush_every or sum(map(len, self._buffer)) >= 1 << 16:
            self.flush()

    def flush(self) -> None:
        """The whole stream's lines so far: appended plain, or as one zstd frame (readable to its last frame)."""
        self._flushed = time.monotonic()
        if not self._buffer:
            return
        data = "".join(f"{line}\n" for line in self._buffer).encode("utf-8")
        self._buffer = []
        if self._whole is None:
            self.folder.mkdir(parents=True, exist_ok=True)
            self._whole = open(self._whole_path(), "ab")
        if self.pack["stream"].endswith(".zst"):
            if self._zstd is None:
                import zstandard
                self._zstd = zstandard.ZstdCompressor(level=int(self.pack["stream_level"]))
            data = self._zstd.compress(data)
        self._whole.write(data)
        self._whole.flush()

    def end(self, *, failed: bool) -> Path | None:
        """The try's end: the frame left on its line kept, the repeats said with their counts, the whole stream
        closed; on a failure the tail written to `<tool>.<fence>.log` (unless the whole plain stream is that file).
        Returns the tail's file, or None."""
        for pipe in self.lines.values():
            for text, frame in pipe.feed(b"", final=True):
                self._line(text, frame)
        if self.ring.frame is not None:
            self._write_whole(self.ring.frame)
        self.ring.end()
        for level, seen in self.seen.items():
            for count, text in seen.values():
                if count > 1:
                    self.stream.log(CRIT[level], f"tool.{level}", task=self.task, fence=self.fence,
                                    tool=self.tool, count=count, line=text)
        self.flush()
        if self._whole is not None:
            os.fsync(self._whole.fileno())
            self._whole.close()
            self._whole = None
        tail = self.folder / f"{self.tool}.{self.fence}.log"
        if not failed or (self._whole_path() == tail and tail.exists()):
            return None
        self.folder.mkdir(parents=True, exist_ok=True)
        tail.write_text(self.ring.text(), encoding="utf-8")
        return tail


@dataclass
class Kept:
    """What a try's provenance keeps of a tool's own word, as today's `status.Reader` keeps it (V200, V203): its
    notices, warnings and errors with their counts and first lines, its `fact` lines, its `stat` table, its `summary`
    fields merged, its last cross section, the status lines it could not read."""
    count: int = 0                                     # the lines it printed (a counter's rewrites not counted)
    #: level → text → [count, first line]
    kept: dict = field(default_factory=lambda: {"notice": {}, "warn": {}, "error": {}})
    more: dict = field(default_factory=lambda: {"notice": 0, "warn": 0, "error": 0})
    facts: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    summary: dict = field(default_factory=dict)
    xsec: tuple | None = None
    lost: int = 0

    def keep(self, level: str, text: str) -> None:
        kept = self.kept[level]
        if text in kept:
            kept[text][0] += 1
        elif len(kept) < SIGNALS:
            kept[text] = [1, self.count or None]
        else:
            self.more[level] += 1

    def cross_section(self, groups: dict) -> None:
        self.xsec = (float(groups["xsec"]), float(groups["xsec_err"]) if groups.get("xsec_err") else None)

    def signals(self, level: str) -> dict:
        """A level's messages, {text: [count, first line]}, and those past SIGNALS under "…"."""
        out = {text: list(entry) for text, entry in self.kept[level].items()}
        if self.more[level]:
            out["…"] = [self.more[level], None]
        return out

    def reported(self) -> dict:
        out: dict = {}
        if self.lost:
            out["status_lines_lost"] = self.lost
        if self.facts:
            out["facts"] = list(self.facts)
        if self.stats:
            out["stats"] = dict(self.stats)
        if self.summary:
            out["summary"] = dict(self.summary)
        if self.xsec and self.xsec[0] is not None:
            out["xsec_pb"] = list(self.xsec)
        return out


def _parsed(line: str):
    try:
        return json.loads(line)
    except ValueError:
        return None
