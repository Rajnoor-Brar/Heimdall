"""framework/documents/typeset.py — latexmk, the one typesetter (round 43 P4.3, R43 § TeX and latexmk, D3, D11, V598):
pdflatex and lualatex are run by latexmk alone, which runs them as often as the contents and the labels need.

* `argv(engine, main, epoch)`: the command a project's folder runs: latexmk with the engine's switch (SWITCH),
  nonstop and halting at the first error; under `env SOURCE_DATE_EPOCH=<epoch> FORCE_SOURCE_DATE=1` when `epoch` is
  given (the tree's stamp time), so the same input gives the same PDF bytes. A drawing job's run (draw.graph.Job) is
  `((argv, folder),)`; its caller makes the job (documents imports no draw).
* `run(folder, engine, main, epoch, what)`: the same, run now; the PDF, or a ValueError naming `what` with the log's
  first error (`failure`).
* `pages(folder, main)`: each label's page, from the .aux: a part's and a section's by its anchor (the web page's
  links to the PDF, html.render's `pages`).
* `lacking(engine)`: the programs typesetting with `engine` runs that are not on PATH (latexmk, the engine), quick;
  `missing(engine)`: all it needs that is not here (NEEDS: those programs, the files kpsewhich finds), empty when
  nothing is; `heimdall doctor` and `check` say it.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

#: latexmk's switch for each engine.
SWITCH = {"lualatex": "-lualatex", "pdflatex": "-pdf"}
#: What heimdall.sty loads, both engines: packages kpsewhich finds as <name>.sty.
PACKAGES = ("geometry", "xcolor", "graphicx", "array", "longtable", "booktabs", "fvextra", "multicol", "enumitem",
            "titlesec", "titletoc", "fancyhdr", "lastpage", "microtype", "hyperref")
#: Each engine's own: its programs, then its packages and files (a font, luaotfload's Lua) by kpsewhich.
NEEDS = {"lualatex": {"programs": ("latexmk", "lualatex"),
                      "files": ("fontspec.sty", "unicode-math.sty", "luaotfload-main.lua", "texgyreheros-regular.otf",
                                "texgyretermes-regular.otf", "texgyretermes-math.otf", "latinmodern-math.otf",
                                "lmmono10-regular.otf", "DejaVuSans.ttf")},
         "pdflatex": {"programs": ("latexmk", "pdflatex"),
                      "files": ("fontenc.sty", "inputenc.sty", "textcomp.sty", "lmodern.sty", "tgheros.sty",
                                "tgtermes.sty", "sansmath.sty")}}
#: What latexmk and the engine leave beside the PDF.
LEFTOVERS = (".aux", ".log", ".out", ".toc", ".lof", ".lot", ".fls", ".fdb_latexmk")


def argv(engine: str, main: str = "main.tex", epoch: int | None = None) -> list[str]:
    if engine not in SWITCH:
        raise ValueError(f"no TeX engine {engine!r}: one of {', '.join(SWITCH)}")
    command = ["latexmk", SWITCH[engine], "-interaction=nonstopmode", "-halt-on-error", main]
    return ["env", f"SOURCE_DATE_EPOCH={int(epoch)}", "FORCE_SOURCE_DATE=1", *command] if epoch is not None else command


def failure(log: Path, said: str = "") -> str:
    """A typesetting's first error: the log's first `!` line, with the line it stopped at; else the last of `said`."""
    text = log.read_text(errors="replace", encoding="utf-8") if log.is_file() else ""
    lines = text.splitlines()
    for k, line in enumerate(lines):
        if line.startswith("!"):
            at = next((x.strip() for x in lines[k + 1:k + 12] if re.match(r"l\.\d+", x)), "")
            return line + (f" ({at})" if at else "")
    return (said.strip().splitlines() or ["latexmk failed"])[-1]


def lacking(engine: str) -> list[str]:
    """The programs typesetting with `engine` runs that are not on PATH."""
    return [p for p in NEEDS[engine]["programs"] if not shutil.which(p)]


def run(folder: Path, engine: str, main: str = "main.tex", epoch: int | None = None, what: str = "the document") -> Path:
    """`main` in `folder` typeset by latexmk with `engine`; its PDF. A ValueError names `what` and the first error."""
    absent = lacking(engine)
    if absent:
        raise ValueError(f"{what} is typeset by latexmk and {engine}: {', '.join(absent)} not on PATH")
    folder = Path(folder)
    done = subprocess.run(argv(engine, main, epoch), cwd=folder, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    made = folder / Path(main).with_suffix(".pdf")
    if done.returncode != 0 or not made.is_file():
        raise ValueError(f"{engine} could not lay out {what}: {failure(folder / Path(main).with_suffix('.log'), done.stdout + done.stderr)}")
    return made


_LABEL = re.compile(r"^\\newlabel\{([^{}]+)\}\{\{[^{}]*\}\{(\d+)\}")


def pages(folder: Path, main: str = "main.tex") -> dict[str, int]:
    """Each label's page in the typeset PDF, by the .aux (none when it is not there)."""
    aux = Path(folder) / Path(main).with_suffix(".aux")
    if not aux.is_file():
        return {}
    return {m[1]: int(m[2]) for m in map(_LABEL.match, aux.read_text(errors="replace", encoding="utf-8").splitlines()) if m}


def missing(engine: str) -> list[str]:
    """What typesetting with `engine` needs and is not here: a program not on PATH, a file kpsewhich does not find."""
    absent = lacking(engine)
    files = [*(f"{p}.sty" for p in PACKAGES), *NEEDS[engine]["files"]]
    if not shutil.which("kpsewhich"):
        return [*absent, "kpsewhich"]
    found = subprocess.run(["kpsewhich", *files], capture_output=True, text=True, encoding="utf-8").stdout.split()
    names = {Path(f).name for f in found}
    return absent + [f for f in files if f not in names]
