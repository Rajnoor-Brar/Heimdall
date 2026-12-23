"""Progress (rank 3, round 62 P8a; design 31 · 04): pure functions over the staff's own numbers, each value with its
`method`, the text that says how it was made (every shown number says so).

- a task's `P_j` from its phase and its compute fraction `C_j` (`[errand.task_weights]`);
- `C_j` over its chain's groups (`[errand.chain_weights]`): a group ended 1, a running group the least of its counted
  tools' fractions, a group with no count 0 until it ends; all weights 0, the groups count equally;
- a point with shards: its `q` most advanced shards (spares beyond add nothing), 1 once merged;
- a stage's `F_S`, weighted by events (1 for a unit without), failed, spared and cancelled units out of both sums;
- the run's `P` over the stages present (`[errand.stage_weights]`), renormalised.

`Fraction` is 02's struct; P6c's `.state` takes it from here."""

from __future__ import annotations

from dataclasses import dataclass

import msgspec

from core.primitives.spec import Weights

#: The stages in their order (02 § StageRow).
STAGES = ("pre", "prepare", "points", "combine", "post", "stats", "plot", "report", "pack", "sync")
#: The phases a task's progress reads (04): queued and leased are 0, done is 1.
PHASES = ("queued", "leased", "prep", "compute", "wrap", "committing", "done")
#: A unit in these states leaves a stage's sums: progress is of what will be done.
OUT = frozenset({"failed", "spared", "cancelled"})


class Fraction(msgspec.Struct, frozen=True, kw_only=True):
    value: float                                    # 0..1
    method: str


@dataclass(frozen=True)
class Group:
    """A chain's group as its worker sees it: its tools' tags, whether it ended, each tool's count and total (None:
    the tool has no count)."""
    tags: tuple[str, ...]
    ended: bool = False
    counts: tuple[tuple[int, int | None], ...] = ()


@dataclass(frozen=True)
class Unit:
    """A unit of a stage: its events (0: none, counted as 1), its progress, its state."""
    events: int
    progress: float
    state: str = "running"


def _w(weight: float, places: int = 3) -> str:
    """A weight as 04's method text writes it: `.056`, `1`, `0`."""
    text = f"{weight:.{places}f}".rstrip("0").rstrip(".")
    return text[1:] if text.startswith("0.") else text


def _pct(value: float) -> str:
    return f"{100 * value:.1f} %"


# ── a task ─────────────────────────────────────────────────────────────────────────────────────────────────

def compute_fraction(groups: list[Group], weights: list[float]) -> Fraction:
    """`C_j` (04): Σ ω_g f_g / Σ ω_g over the chain's groups, every ω_g 0 counting equally."""
    if len(groups) != len(weights):
        raise ValueError(f"{len(groups)} groups, {len(weights)} weights")
    if not groups:
        return Fraction(value=0.0, method="no groups")
    equal = not any(w > 0 for w in weights)
    used = [1.0] * len(groups) if equal else [float(w) for w in weights]
    parts = []
    for group in groups:
        if group.ended:
            parts.append(1.0)
            continue
        known = [min(max(x / total, 0.0), 1.0) for x, total in group.counts if total]
        parts.append(min(known) if known else 0.0)
    value = sum(w * f for w, f in zip(used, parts)) / sum(used)
    chain = ", ".join(f"{'+'.join(g.tags)} {_w(w)}" for g, w in zip(groups, used))
    method = (f"chain {chain}" + (" (every weight 0: equal)" if equal else "")
              + "; a running group its slowest counted tool, uncounted 0 until it ends")
    return Fraction(value=value, method=method)


def task_progress(phase: str, weights: Weights = Weights(), compute: Fraction | None = None) -> Fraction:
    """`P_j` (04) from the task's phase; `compute`: its `C_j`, read in `compute`."""
    if phase not in PHASES:
        raise ValueError(f"no phase {phase!r} (one of {', '.join(PHASES)})")
    p, c = weights.prep, weights.compute
    value = {"queued": 0.0, "leased": 0.0, "prep": p / 2, "wrap": p + c, "committing": p + c, "done": 1.0}.get(phase)
    if value is None:                                # compute
        value = p + c * (compute.value if compute is not None else 0.0)
    method = f"{phase}; task {_w(p, 2)}/{_w(c, 2)}/{_w(weights.wrap, 2)}"
    if phase == "compute" and compute is not None:
        method += f"; {compute.method}"
    return Fraction(value=value, method=method)


# ── a point, a stage, the run ──────────────────────────────────────────────────────────────────────────────

def point_progress(shards: list[float], quorum: int, *, merged: bool = False) -> Fraction:
    """A point with shards (04): the mean of its `quorum` most advanced shards, at most 1; 1 once merged."""
    if merged:
        return Fraction(value=1.0, method="merged")
    top = sorted(shards, reverse=True)[:quorum]
    spare = max(len(shards) - quorum, 0)
    value = min(1.0, sum(top) / quorum) if quorum else 0.0
    return Fraction(value=value, method=f"its {quorum} most advanced shards of {len(shards)}"
                                       + (f" ({spare} spare add nothing)" if spare else ""))


def stage_fraction(units: list[Unit]) -> Fraction:
    """`F_S` (04): Σ e_j P_j / Σ e_j, e_j a unit's events or 1; failed, spared and cancelled units out of both."""
    counted = [u for u in units if u.state not in OUT]
    left = len(units) - len(counted)
    total = sum(max(u.events, 0) or 1 for u in counted)
    value = sum((max(u.events, 0) or 1) * u.progress for u in counted) / total if total else 0.0
    method = f"events-weighted over {len(counted)} units" + (f" ({left} failed, spared or cancelled left out)"
                                                            if left else "")
    return Fraction(value=value, method=method)


def run_progress(stages: dict[str, Fraction], weights: dict[str, float], *, task: Weights | None = None,
                 chain: str = "") -> Fraction:
    """The run's `P` (04): Σ W_S F_S / Σ W_S over the stages present, renormalised; every present weight 0 counting
    equally. `task`, `chain`: the weights a task's progress used, named in the method."""
    present = [s for s in STAGES if s in stages] + [s for s in stages if s not in STAGES]
    raw = {s: float(weights.get(s, 0.0)) for s in present}
    total = sum(raw.values())
    used = {s: (w / total if total else 1 / len(present)) for s, w in raw.items()} if present else {}
    value = sum(used[s] * stages[s].value for s in present)
    absent = [s for s in STAGES if s not in stages and weights.get(s, 0.0) > 0]
    shown = " ".join(f"{s} {_w(w)}" for s, w in used.items() if w > 0 or not total)
    method = f"events-weighted; stages {shown or 'none'}"
    if zero := [s for s in present if raw[s] == 0 and total]:
        method += f" ({', '.join(zero)} weigh 0)"
    if absent:
        method += f" ({', '.join(absent)} not run)"
    if task is not None:
        method += f"; task {_w(task.prep, 2)}/{_w(task.compute, 2)}/{_w(task.wrap, 2)}"
    if chain:
        method += f"; chain {chain}"
    return Fraction(value=value, method=method)


def described(value: Fraction) -> str:
    """`50.0 % (events-weighted; …)`: a fraction as a line shows it."""
    return f"{_pct(value.value)} ({value.method})"
