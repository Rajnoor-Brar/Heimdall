"""The cards checked (rank 2): the points whose cards cover every swept value (`covering_points`), each card read by its
tool (`check_cards`, V59) unsharded where a step must be, and the views that show a card and where each value came from
(`card_view`, `describe`)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from . import cards
from .errors import HeimdallError
from .paths import cache_root, keeping, placeholders
from .sweep import tag_of
from .tools_argv import _normal, card_parser
from .tools_cards import expand
from .tools_point import PointPlan, Step


def card_view(plan: PointPlan, tag: str) -> list[str]:
    """`heimdall run --plan --card <tag>` (doc:errand-file): the tool's card for this point as the tool reads it,
    each line with where its value comes from: a base card's line (and the values it replaced), a setting, a
    quantity, the vocabulary, a built-in, or the runner (the seed, the footer)."""
    if tag not in plan.rendered:
        raise HeimdallError(f"--card: no tool table '{tag}' in this point", hint="its tools: " + ", ".join(plan.rendered))
    step = plan.rendered[tag]
    if step.card_combined is None:
        raise HeimdallError(f"--card {tag}: {step.folder.name} has no card", hint="its values are flags, options or a config file")
    if step.card_final:                                  # style append: the final config, each line's source
        entries, overrode = step.card_final
        rules = step.folder.spec.get("card", {})
        rows = [(e.line, e.origin + "".join(f", over {o.origin}" for o in overrode.get(e.normal, []) if e.key)
                 + (" (inert: not in the identity)" if cards.inert(e, rules) else "")) for e in entries]
        width = min(max((len(line) for line, _ in rows), default=20), 64)
        return [f"{tag}'s card for point {plan.point.name}: {step.card_combined}", *(f"  {line:{width}}  ← {origin}" for line, origin in rows)]
    parse = card_parser(step.folder)
    comment = step.folder.get("card", "comment", "#")
    rows: list[tuple[str, str]] = []
    render = step.folder.card_style == "render"
    for line in plan.writes.get(step.card_combined, "\n".join(step.card_lines)).splitlines():
        parsed = parse(line)
        if not line.strip() or line.lstrip().startswith(comment):
            rows.append((line, ""))
            continue
        if render:                                       # a YAML tree: a top-level key's line says who set it
            rows.append((line, _render_origin(step, line)))
            continue
        origin = step.card_origins.get(parsed[0]) if parsed else None
        rows.append((line, origin or "the base card"))
    width = min(max((len(line) for line, origin in rows if origin), default=20), 64)
    return [f"{tag}'s card for point {plan.point.name}: {step.card_combined}",
            *(f"  {line:{width}}  ← {origin}" if origin else f"  {line}" for line, origin in rows)]


_TOP_KEY = re.compile(r"^([A-Za-z_]\w*)\s*:")


def _render_origin(step: "Step", line: str) -> str:
    """Who set a rendered (YAML) card's line (V195): its top-level key's quantities, settings and built-ins (a
    path under it, `PDF_SET[1]`, counts), else the plan for a key the folder says it owns, else the base card. A
    line under a key (indented, a list's item) is that key's, and says nothing."""
    match = _TOP_KEY.match(line)
    if match is None:
        return ""
    name = match.group(1).lower()

    def set_by(key: str) -> list[str]:
        return list(dict.fromkeys(o for k, o in step.card_origins.items() if re.split(r"[\[:.]", k, maxsplit=1)[0] == key))

    if found := set_by(name):
        return ", ".join(found)
    if name == "mpi_pdf_set" and (pdf := set_by("pdf_set")):          # render.py moves it with PDF_SET
        return f"PDF_SET's ({', '.join(pdf)})"
    if name in {_normal(k) for k in step.folder.get("card", "owned", [])}:
        return "the plan"
    return "the base card"


_CHECKED: dict[str, list] = {}


def covering_points(plans: list[PointPlan]) -> list[PointPlan]:
    """The fewest points (greedily) whose values include every value of every swept quantity: their cards are checked in
    configuration, and a line one value writes is refused there; the rest are checked at their start. A point adding
    most unseen (quantity, value) pairs is taken first, the lowest index on a tie."""
    left = {(name, index) for plan in plans for name, index in plan.point.choice.items()}
    chosen: list[PointPlan] = []
    while left:
        best = max(plans, key=lambda p: (len(left & set(p.point.choice.items())), -p.point.index))
        gain = left & set(best.point.choice.items())
        if not gain:
            break
        chosen.append(best)
        left -= gain
    return chosen or plans[:1]


def check_cards(plan: PointPlan) -> None:
    """[checks] card (V59): the tool reads each card it is given and says which lines it rejects (Pythia:
    {apps}/App_PythiaCheck.exe), so a key it does not know or a value of the wrong kind is refused before
    anything runs, with no list of keys of ours. The card checked is the final config before seeds; the
    answer is kept by its text for the process, and in .cache/<A>/checks/ when the run keeps `cache` (a
    file there is read either way)."""
    for step in plan.rendered.values():
        command = step.folder.get("checks", "card")
        if not command or step.card_combined is None:
            continue
        rules = step.folder.spec.get("card", {})        # the final config before seeds, each line with its source
        lines = [(e.line, e.origin) for e in cards.final(cards.merge(step.card_sources, rules), rules)]
        text = "\n".join(line for line, _ in lines) + "\n"
        key = hashlib.sha256((step.folder.name + str(step.identity_parts.get("exe_sha256")) + text).encode()).hexdigest()[:16]
        cache = cache_root() / plan.folders.assignment / "checks" / step.folder.name / f"{key}.json"
        if key not in _CHECKED:
            kept = keeping("cache")                                    # on disk only when kept (V149)
            if cache.is_file():
                _CHECKED[key] = json.loads(cache.read_text(encoding="utf-8"))
            else:
                scratch = None if kept else tempfile.TemporaryDirectory(prefix="heimdall-check-")
                card = (cache.with_suffix(f".{os.getpid()}.card") if kept  # this process's: jobs may check at once
                        else Path(scratch.name) / f"{key}.card")
                argv = [expand(a, {**placeholders(), "card": str(card)}, f"{step.folder.name}/tool.toml [checks].card")
                        for a in command]
                checker = Path(argv[0])
                if not checker.is_file():
                    plan.notes.append(f"{step.tag}'s card is not checked: {checker.name} is not built (heimdall build --framework)")
                    continue
                try:
                    card.parent.mkdir(parents=True, exist_ok=True)
                    card.write_text(text, encoding="utf-8")
                    done = subprocess.run(argv, capture_output=True, text=True,
                                          encoding="utf-8", errors="replace", timeout=120)
                    if done.returncode not in (0, 1):
                        plan.notes.append(f"{step.tag}'s card check failed to run: {done.stderr.strip()[-160:]}")
                        continue
                    rejected = [json.loads(l) for l in done.stdout.splitlines() if l.startswith("{")]
                    _CHECKED[key] = rejected                       # this process's memo, kept or not
                    if kept:
                        partial = cache.with_suffix(f".{os.getpid()}.tmp")
                        partial.write_text(json.dumps(rejected) + "\n", encoding="utf-8")
                        partial.replace(cache)
                finally:
                    card.unlink(missing_ok=True)
                    if scratch is not None:
                        scratch.cleanup()
        rejected = _CHECKED[key]
        if rejected:
            shown = [f"{lines[r['line'] - 1][0]!r} ({lines[r['line'] - 1][1]})" for r in rejected[:4]]
            raise HeimdallError(f"{step.folder.name} rejects {len(rejected)} line(s) of [tools.{step.tag}]'s card: "
                           + "; ".join(shown) + (" …" if len(rejected) > 4 else ""),
                           where=f"[tools.{step.tag}]", hint="a key it does not know, or a value of the wrong kind")


def _unsharded(tag: str, plan: PointPlan) -> str:
    """rivet.3 → rivet.1–10 in --plan, where a quantity reaches every shard alike."""
    head, _, index = tag.rpartition(".")
    count = sum(1 for group in plan.groups for s in group if s.tag.rpartition(".")[0] == head
                and s.tag.rpartition(".")[2].isdigit())
    return f"{head}.1–{count}" if head and index.isdigit() and f"{head}.merge" in plan.rendered else tag


def describe(plan: PointPlan, errand) -> list[str]:
    """--plan: the groups, argv, connections and files of one point."""
    drawn = "  (random: drawn again by each run)" if plan.seed_type == "random" and not plan.seed_kept else ""
    lines = [f"point {plan.point.index} {plan.point.name}   identity {plan.identity[:12]}   seed {plan.seed}{drawn}"]
    for name, index in plan.values.items():
        quantity = errand.quantities[name]
        where = ", ".join(dict.fromkeys(f"{_unsharded(m.tag, plan)}:{m.key if m.form != 'seed' else 'seed'}"
                                        for m in plan.consumers.get(name, [])))
        lines.append(f"  {name:12s} = {tag_of(quantity, index):14s} → {where}")
    for g, group in enumerate(plan.groups, start=1):
        lines.append(f"  group {g}: {', '.join(s.tag for s in group)}")
        for step in group:
            lines.append(f"    {step.tag}: {' '.join(step.argv)}")
            for interface in step.inputs:
                where = (f"{interface.name} of {len(interface.paths)} point(s)" if interface.kind == "points"
                         else interface.path)
                lines.append(f"      reads  {interface.kind:7s} {where}")
            for interface in step.outputs:
                lines.append(f"      writes {interface.kind:7s} {interface.path}")
    for step in plan.rendered.values():
        if step.prepare_dir is not None and step.prepare_needed:
            state = "cached" if (step.prepare_dir / ".prepared").exists() else "to run"
            lines.append(f"  prepare {step.tag}: {' '.join(step.prepare_argv)}")
            lines.append(f"    in {step.prepare_dir}   ({state})")
    export_only = [t for t, s in plan.rendered.items() if s.group < 0]
    if export_only:
        lines.append(f"  configured, not run (exported): {', '.join(export_only)}")
    return lines
