"""What a configuration's `needs` asks before `heimdall run` starts it (design 36, P4): whether each Run it names is there
as asked, and the order of several. Inside a chain the needed Run's end is read as its turn comes
(`core.execution.chain.unmet`)."""

from __future__ import annotations

from dataclasses import replace

from core.cli.run import STAGES
from core.primitives.errors import HeimdallError


def of_it(request, key: str):
    """`request`, asked of the configuration `key` that another needs: whole, and nothing complete run again."""
    return replace(request, configuration=key, points=None, stages=STAGES, rerun=False, mark=None, card=None,
                   overwrite=False, new_serial=False, restat=False, redraw=False)


def standing(request, key: str, rule: str) -> str:
    """Why `key`'s Run is not `rule` yet, as it is configured now; "" when it is."""
    from core.primitives.paths import records_root
    from core.tools import planning, record, tools_point
    from core.watcher import runs
    planned = planning.build_plans(of_it(request, key), key)
    folder = tools_point.run_folders(planned.errand, planned.configuration).record
    last = runs.entry(folder, records_root())
    if last is not None and (last.live or last.state == "queued"):
        return f"{last.aer} is {'queued' if last.state == 'queued' else 'running'}"
    units = [u for u in (planned.pre, *planned.every, planned.post, *planned.combined) if u is not None]
    left = sum(not record.is_complete(unit) for unit in units)
    if rule == "ended":
        return "it has not run" if last is None and left else ""
    if left:
        return f"{left} of its {len(units)} points to run" if left < len(units) or last is not None else "it has not run"
    return f"{last.aer} ended {last.state}" if last is not None and last.state != "done" else ""


def arrange(request, errand, keys: list[str], *, with_needs: bool = False) -> tuple[list[str], list[str], dict]:
    """`keys` in the order their needs ask for, their own where nothing asks: (the order, what `with_needs` put into it,
    each need of another Run that is not met: (configuration, need, what is asked) → why)."""
    order: list[str] = []
    added: list[str] = []
    unmet: dict[tuple[str, str, str], str] = {}
    found: dict[tuple[str, str], str] = {}

    def visit(key: str) -> None:
        if key in order:
            return
        for need, rule in errand.configurations[key].needs.items():
            if need in keys or need in added:
                visit(need)
                continue
            if (need, rule) not in found:
                found[need, rule] = standing(request, need, rule)
            if not found[need, rule]:
                continue
            if with_needs:
                added.append(need)
                visit(need)
            else:
                unmet[key, need, rule] = found[need, rule]
        order.append(key)
    for key in keys:
        visit(key)
    return order, added, unmet


def refuse(request, errand, unmet: dict) -> None:
    if unmet:
        (key, need, rule), why = next(iter(unmet.items()))
        raise HeimdallError(f"configuration '{key}' needs '{need}' {rule}: {why}", where=f"{errand.path}: [cfgs.{key}].needs",
                            hint=f"--with-needs runs it first; or heimdall run {request.config} {need}")


def lines(errand, key: str, keys: list[str], unmet: dict) -> list[str]:
    """`--plan`'s lines on what `key` waits for."""
    out = []
    for need, rule in errand.configurations[key].needs.items():
        why = unmet.get((key, need, rule))
        out.append(f"needs: {need} {rule}: " + ("before it, in this command" if need in keys else "met" if not why else
                                                f"{why}; a run refuses, --with-needs runs it first"))
    return out
