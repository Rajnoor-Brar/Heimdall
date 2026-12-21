"""A tool's captured text cleaned and digested (round 64 P10c): today's `runner/status.py`'s pure helpers, which the
plot stage's page logs use (`plots.plot_data`); the rest of `status.py` is today's execution, which the new tree
does not copy."""

from __future__ import annotations

import re

#: A terminal's escape sequences: a CSI (colours, cursor moves: Sherpa's ESC[1A and ESC[?25h), an OSC (a window
#: title), a character set's choice (ESC(B) and the two-character ones. Taken out of every line shown, matched or
#: saved (V195).
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b[()*+][0-9A-Za-z]|\x1b[@-_=>78]")
#: The control characters left after them: no saved text holds them either. A tab stays.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def clean(line: str) -> str:
    """One line as it is shown, matched and saved: its escape sequences and control characters out."""
    return CONTROL.sub("", ANSI.sub("", line))


def clean_text(text: str) -> str:
    """Several lines (a command's captured output) cleaned: each line as `clean` leaves it, and a line a bare
    carriage return rewrote at its last state, as a terminal shows it."""
    return "\n".join(clean(line.removesuffix("\r").rsplit("\r", 1)[-1]) for line in text.split("\n"))


def digest(head: list, tail: list, matched: list, matches: int, count: int, progress: int, header: dict) -> str:
    """A tool's digest (V201): a header line, then its whole output when the first and last lines hold it all,
    else the first lines, a line for what was left out, the lines its rules matched (numbered) and the last
    lines. Lines are (number, text)."""
    said = " · ".join(f"{k} {v}" for k, v in header.items() if v not in (None, ""))
    out = [f"# {said} · {count} line(s){f' ({progress} progress)' if progress else ''}"]
    last = head[-1][0] if head else 0
    rest = [(n, text) for n, text in tail if n > last]
    if not rest or rest[0][0] == last + 1:               # nothing between: the whole of it
        return "\n".join(out + [text for _, text in head + rest]) + "\n"
    out += [text for _, text in head]
    out.append(f"# … {rest[0][0] - last - 1} line(s) left out …")
    if matched:
        out.append(f"# the lines its rules matched ({matches}{f'; the first {len(matched)}' if matches > len(matched) else ''}), "
                   "with their numbers:")
        out += [f"{n:>9}  {text}" for n, text in matched]
    out.append(f"# its last {len(rest)} line(s):")
    out += [text for _, text in rest]
    return "\n".join(out) + "\n"
