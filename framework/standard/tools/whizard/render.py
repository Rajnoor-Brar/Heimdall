"""framework/standard/tools/whizard/render.py — Whizard's SINDARIN point card (doc:tool-contract, L13).

SINDARIN is a script: an assignment takes effect when it runs, and the base card's `integrate` and
`simulate` read what is set at that moment. So the point's settings come FIRST, sorted, and the base
LAST, the opposite of Pythia's "later wins", and a base that assigns what the plan owns (seed,
n_events, beams, …), or what a quantity or a setting of the point sets too, is refused, because it would
run after the point's value and replace it. The card
written is the final config: the base inlined as written, without its comments, in place of an
`include`, so the card holds the whole input.

* Beams are named, not numbered: PDG codes become the model's own names (SM.mdl), and the base
  card states its structure-function chain in a comment, `# heimdall: beam_structure = pdf_builtin, epa`,
  which the runner reads (`[card] directives`) before the comments go.
* The events go to `$sample`, absolute, because generation runs in the prepare cache (where the
  compiled library and the grids are); Whizard appends `.hepmc` itself.
* The integration card (`prepare_card`) is the point card without `n_events`, `$sample` and
  `sample_format`: `--execute` runs before the card, so it cannot switch the output off (v1).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from core.tools import cards
from runner.errors import HeimdallError

GENERATION = ("n_events", "$sample", "sample_format")
ASSIGNMENT = re.compile(r"^\s*([?$]?[A-Za-z_][A-Za-z0-9_]*)\s*=")
ANYWHERE = re.compile(r"([?$]?\b[A-Za-z_][A-Za-z0-9_]*)\s*=(?![=>])")       # not `==`, nor a chain's `=>`


def assigned(base: str):
    """(line number, name) of each assignment of a card, wherever it stands: SINDARIN takes several on one line, and in
    an `if` or a `scan`. Not one in a string or a comment."""
    for number, line in enumerate(base.splitlines(), start=1):
        code = re.split(r"[#!]", re.sub(r'"[^"]*"', '""', line), maxsplit=1)[0]
        for match in ANYWHERE.finditer(code):
            yield number, match.group(1)


def names(model: str = "SM") -> dict[int, str]:
    """PDG code → the model's name for it, both signs, from share/whizard/models/<model>.mdl."""
    exe = shutil.which("whizard")
    path = Path(exe).resolve().parent.parent / "share" / "whizard" / "models" / f"{model}.mdl" if exe else None
    if path is None or not path.is_file():
        raise HeimdallError(f"no Whizard model file for {model}", hint="gjallarhorn: whizard on PATH")
    found: dict[int, str] = {}
    code = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if m := re.match(r"^\s*particle\s+\S+\s+(-?\d+)", line):
            code = int(m.group(1))
        elif code is not None and (m := re.match(r"^\s*(name|anti)\s+(.*)$", line)):
            tokens = [t for t in m.group(2).split() if not t.startswith('"')]
            if tokens:
                found.setdefault(code if m.group(1) == "name" else -code, tokens[0])
    return found


def literal(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    text = str(value)
    return text if re.fullmatch(r"[-+]?[\d.eE+-]+", text) else f'"{text}"'


def card(bases: list[str], overrides: list, context: dict) -> str:
    if len(bases) != 1:
        raise HeimdallError("a Whizard tool takes one base card", where=f"[tools.{context.get('tag')}].card",
                            hint='when a quantity gives each point its card (to = { "whizard/card" = true }), its table has none')
    base = bases[0]
    owned = sorted({name.lower() for _, name in assigned(base)} & set(context["owned"]))
    if owned:
        raise HeimdallError(f"the base card sets {', '.join(owned)}, which the plan owns",
                       where=f"[tools.{context.get('tag')}].card",
                       hint="SINDARIN runs the base after the point card, so it would replace the plan's value")
    given = {key.lower(): origin for key, _, origin in overrides}
    for number, name in assigned(base):
        if name.lower() in given:
            raise HeimdallError(f"the base card sets {name}, which {given[name.lower()]} sets too",
                                where=f"{context['base_names'][0]}:{number}",
                                hint="take it out of the base card: Whizard runs the base last, so its value would win")
    lines = []
    structure = context.get("directives", {}).get("beam_structure")
    for key, value, origin in overrides:               # the runner's Override (L26)
        if key == "beams":
            table = names()
            missing = [c for c in value if int(c) not in table]
            if missing:
                raise HeimdallError(f"the SM model has no name for PDG {missing[0]}", where=origin)
            chain = f" => {structure}" if structure else ""
            lines.append(f"beams = {', '.join(table[int(c)] for c in value)}{chain}")
        elif key == "beams_momentum":
            lines.append(f"beams_momentum = {', '.join(f'{float(e)} GeV' for e in value)}")
        else:
            lines.append(f"{key} = {literal(value)}")
    lines.append("seed = {seed}")
    output = context.get("output", "")
    if output:
        stem = output[: -len(".hepmc")] if output.endswith(".hepmc") else output
        lines += ["sample_format = hepmc", f'$sample = "{stem}"']
    lines += [line.strip() for _, line in cards.cleaned(base, context.get("rules", {"comment": "#"}))]
    return "\n".join(lines) + "\n"


def prepare_card(lines: list[str], bases: list[str], context: dict) -> str:
    """The integration: the point card without the generation settings, so `simulate` makes none."""
    kept = [line for line in lines if not ((m := ASSIGNMENT.match(line)) and m.group(1).lower() in GENERATION)]
    return "\n".join(kept) + "\n"
