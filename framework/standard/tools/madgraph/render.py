"""framework/standard/tools/madgraph/render.py — MadGraph's launch script and proc card (doc:tool-contract, L14).

MadGraph hands over a matrix element, as an LHE file, and a `pythia` tool showers it. Two cards:

* the **proc card** (the base) becomes `prepare_card`: the processes and `output` into the prepare
  cache. That is minutes of Fortran and depends on the processes only, so the cache is keyed on
  the base card (`[prepare] key = "base"`), never on beams, events or seed;
* the **point card** is a launch script: the run named after the seed (so the LHE path is known),
  no shower or detector (the chain has its own), then the run-card values: nevents, iseed, the
  beams as lpp and their energies.

Both begin with `set automatic_html_opening False`: MadGraph opens a browser from a batch run
otherwise .
"""

from __future__ import annotations

import re

from core.tools import cards
from runner.errors import HeimdallError

QUIET = "set automatic_html_opening False"


def card(bases: list[str], overrides: list, context: dict) -> str:
    for text in bases:
        for line in text.splitlines():
            head = line.strip().split(" ", 1)[0].lower()
            if head in ("output", "launch"):
                raise HeimdallError(f"the proc card has its own `{head}` line", where=f"[tools.{context.get('tag')}].card",
                               hint="the runner writes `output` (into the prepare cache) and `launch` (with the point's values)")
        if not re.search(r"^\s*(generate|add\s+process)\s", text, re.M):
            raise HeimdallError("the proc card generates no process", where=f"[tools.{context.get('tag')}].card")
    lines = [QUIET, "launch {prepared}/process -n r{seed}", "shower=OFF", "detector=OFF", "analysis=OFF", "done",
             "set iseed {seed}"]
    for key, value, origin in overrides:               # the runner's Override (L26)
        if key == "beams":
            for index, code in enumerate(value, start=1):
                lpp = {int(k): v for k, v in context["render"]["lpp"].items()}
                if int(code) not in lpp:
                    raise HeimdallError(f"no MadGraph beam type (lpp) for PDG {code}", where=origin)
                lines.append(f"set lpp{index} {lpp[int(code)]}")
        elif isinstance(value, list):
            raise HeimdallError(f"'{key}' takes one value, not a list", where=origin)
        else:
            lines.append(f"set {key} {value}")
    lines.append("done")
    return "\n".join(lines) + "\n"


def prepare_card(lines: list[str], bases: list[str], context: dict) -> str:
    """The proc card with `output` into the cache: the process directory, built once."""
    rules = context.get("rules", {"comment": "#"})              # its commands in order, without comments
    proc = [line.strip() for text in bases for _, line in cards.cleaned(text, rules)]
    return "\n".join([QUIET, *proc, f"output {context['prepared']}/process -f"]) + "\n"
