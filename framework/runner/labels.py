"""Labels: Rivet's .plot keys, LaTeX as written, and ROOT TLatex read as LaTeX (rank 1).

What the plot stage and mpl share about text: the `.plot` blocks of an analysis (build/Rivet first, then Rivet's own),
YODA's text macros, line breaks (V47, V48), and a TLatex label, as configs wrote them before, read as LaTeX (V65).
"""

from __future__ import annotations

import functools
import re
import tomllib
from pathlib import Path

from . import hepfiles
from .errors import HeimdallError
from .paths import heimdall_root

# ── LaTeX ($…$ in Rivet .plot files) ──────────────────────────────────────────────────────────────

def latex() -> dict:
    """framework/schema/latex.toml: the LaTeX → TLatex commands (read by nothing since round 24), YODA's macros,
    TLatex → mathtext (V61);
    the work dir's latex.toml over it, table by table (its own macros and commands)."""
    from .paths import find_work
    work = find_work()
    own = work / "latex.toml" if work is not None else None
    return _latex(str(own), own.stat().st_mtime_ns) if own is not None and own.is_file() else _latex("", 0)


@functools.cache
def _latex(own: str, stamp: int) -> dict:
    shipped = tomllib.loads((heimdall_root() / "framework" / "schema" / "latex.toml").read_text(encoding="utf-8"))
    if not own:
        return shipped
    try:
        mine = tomllib.loads(Path(own).read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"cannot parse the work dir's latex.toml: {error}", where=own) from None
    for table, entries in mine.items():
        if table not in shipped or not isinstance(entries, dict):
            raise HeimdallError(f"latex.toml has no table [{table}]", where=own, hint=", ".join(shipped))
        shipped[table] = {**shipped[table], **entries}
    return shipped


_MACROS, _PLAIN = latex()["macros"]["math"], latex()["macros"]["text"]       # YODA's macros, in and out of math


def macros(text: str) -> str:
    """YODA's macros expanded by us (V48): `\\mathrm{GeV}` inside `$…$`, `GeV` outside. Rivet's own
    expansion of `\\GeV` uses `\\xspace`, which LaTeX-typeset matplotlib text does not define."""
    pattern = re.compile(r"\\(" + "|".join(_MACROS) + r")(?![A-Za-z])")
    parts = text.split("$")
    return "$".join(pattern.sub(lambda m: (_MACROS if i % 2 else _PLAIN)[m[1]], part) for i, part in enumerate(parts))


def lines_of(text: str) -> list[str]:
    """A label's lines, split at `\\newline` or `\\\\`, each with its math closed: a `$…$` left open
    across a break is closed before it and reopened after (`$a \\newline b$` → `$a$`, `$b$`)."""
    lines, open_math = [], False
    for line in re.split(r"\\newline(?![A-Za-z])|\\\\", text):
        line = ("$" if open_math else "") + line.strip()
        open_math = line.count("$") % 2 == 1
        lines.append(line + ("$" if open_math else ""))
    return lines


# ── one label language (V65): LaTeX. TLatex, as configs wrote labels before, is converted on reading ──

_TLATEX = re.compile(r"(?<!\\)(?:#[A-Za-z]+|[_^]\{)")


def is_tlatex(text: str) -> bool:
    """A label in ROOT's TLatex (`#sqrt{s}`, `p_{T}`), not LaTeX: it has no `$` and a TLatex mark."""
    return "$" not in text and bool(_TLATEX.search(text))


def from_tlatex(text: str) -> str:
    """TLatex → LaTeX, faithfully (V65): word by word, a word with a TLatex mark becomes math, its
    `#<name>` a `\\<name>` (latex.toml's [mathtext] for the ones that differ) and its letters
    `\\mathrm{…}`, since TLatex draws them upright: `p_{T0}^{ref}` → `$\\mathrm{p}_{\\mathrm{T0}}^{\\mathrm{ref}}$`,
    as TLatex drew it. A word without one is text, as written."""
    inverse = latex()["mathtext"]

    def word(w: str) -> str:
        if not _TLATEX.search(w):
            return w
        w = re.sub(r"(?<!\\)#([A-Za-z]+)", lambda m: inverse[m[1]] if m[1] in inverse and not inverse[m[1]].isalpha()
                   else "\\" + inverse.get(m[1], m[1]), w)                  # #sqrt → \sqrt, #it → \mathit, #LT → <
        w = re.sub(r"(?<![\\A-Za-z])([A-Za-z][A-Za-z0-9]*)", lambda m: "\\mathrm{" + m[1] + "}", w)   # upright, as TLatex
        w = re.sub(r"\\(mathit|mathbf)\{\\mathrm\{([^{}]*)\}\}", r"\\\1{\2}", w)      # #it{Q}: italic after all
        w = re.sub(r"(?<!\\)_(?!\{)", r"\\_", w)                        # a bare _ in math: the character
        return f"${w}$"
    return " ".join(word(w) for w in text.split(" "))


_SYMBOL = re.compile(r"""
    (?:\#[A-Za-z]+(?:\{(?:[^{}]|\{[^{}]*\})*\})*      # a #command with its arguments: #hat{p}, #sqrt{s}
     | [A-Za-z][A-Za-z0-9]*)                              # or a word
    (?:[_^]\{(?:[^{}]|\{[^{}]*\})*\})*                  # and its sub- and superscripts
    """, re.X)


def natural(text: str) -> str:
    r"""TLatex → LaTeX as a physicist writes it (V79, the user's choice for migrating configs): each
    symbol (a word with `_{…}`/`^{…}`, or a `#command{…}`) becomes math, the rest stays text; a one-letter
    symbol is italic, as LaTeX sets it, and a longer word upright: `E_{T} > 4 GeV` → `$E_{T}$ > 4 GeV`,
    `p_{T0}^{ref}` → `$p_{T0}^{\mathrm{ref}}$`, `anti-k_{T}` → `anti-$k_{T}$`, `#sqrt{s}` → `$\sqrt{s}$`.
    Unlike from_tlatex() it changes the look (italic letters); a label without TLatex is returned as is."""
    if not is_tlatex(text):
        return text
    inverse = latex()["mathtext"]

    def words(inner: str) -> str:                         # a run of two letters or more is upright
        return re.sub(r"(?<![\\A-Za-z])([A-Za-z]{2,})(?![A-Za-z])", r"\\mathrm{\1}", inner)

    def symbol(match: re.Match) -> str:
        token = match[0]
        if not _TLATEX.search(token):
            return token
        out = re.sub(r"#([A-Za-z]+)", lambda m: inverse[m[1]] if m[1] in inverse and not inverse[m[1]].isalpha()
                     else "\\" + inverse.get(m[1], m[1]), token)
        out = re.sub(r"\{([^{}]*)\}", lambda m: "{" + words(m[1]) + "}", out)
        base = re.match(r"[A-Za-z]{2,}(?=[_^{]|$)", out)
        if base:                                          # MPI_{on}: a word, upright
            out = "\\mathrm{" + base[0] + "}" + out[base.end():]
        return f"${out}$"
    return _SYMBOL.sub(symbol, text)


def mathtext(text: str) -> str:
    """A LaTeX label as matplotlib draws it (the mpl backend, V65): YODA's macros expanded, `<` and `>`
    of the text set as math (LaTeX's text font prints > as ¿), the escapes \\_ \\^ \\# of the text the
    characters, and ':' (which separates mkhtml's options) a space."""
    parts = macros(text).split("$")
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"[<>]", lambda m: f"${m[0]}$", re.sub(r"\\([_^#\\])", r"\1", parts[i]))
    return "$".join(parts).replace(":", " ")


def canonical(text: str) -> str:
    """A label as the plot stage keeps it: LaTeX. A TLatex one is converted."""
    return from_tlatex(text) if is_tlatex(text) else text


@functools.cache
def _plot_blocks(analysis: str) -> tuple:
    """The `# BEGIN PLOT` blocks of an analysis's .plot file: build/Rivet first, then Rivet's own."""
    for place in hepfiles.rivet_dirs():
        path = place / f"{analysis}.plot"
        if not path.is_file():
            continue
        blocks = []
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern, body in re.findall(r"^# BEGIN PLOT (\S+)\n(.*?)^# END PLOT", text, re.S | re.M):
            keys = dict(line.split("=", 1) for line in body.splitlines() if "=" in line and not line.startswith("#"))
            try:
                blocks.append((re.compile(pattern), {k.strip(): v.strip() for k, v in keys.items()}))
            except re.error:
                continue
        return tuple(blocks)
    return ()


def labels_of(path: str) -> dict:
    """The .plot keys that apply to a YODA path, later blocks winning, as in Rivet."""
    analysis, short = path.strip("/").split("/", 1)[0].split(":")[0], path.rsplit("/", 1)[-1]
    keys: dict = {}
    for pattern, block in _plot_blocks(analysis):
        if pattern.match(f"/{analysis}/{short}"):
            keys.update(block)
    return keys
