"""What a beat says of its task (rank 5, round 62 P6c; design 31 · 04): its progress, from its phase, its group and its
tools' counts, weighed by its spec's task and group weights; and its work done, the events through its slowest
counting tool (what a rate samples). The foreman and the overseer read beats alike through these."""

from __future__ import annotations

from core.execution import wire
from core.logging.progress import Fraction, Group, compute_fraction, task_progress
from core.primitives.spec import TaskSpec, Weights

#: A worker's phase as 04's task progress names it.
PHASES = {"idle": "queued", "prep": "prep", "compute": "compute", "wrap": "wrap", "commit": "committing"}


def progress(beat: wire.WorkerBeat, spec: TaskSpec | None) -> Fraction:
    """`P_j` (04) of the task a beat names: the groups before its current one ended, the current one its tools'
    counts, the rest not begun."""
    count = max(beat.groups, len(spec.chain) if spec is not None else 0, 1)
    current = min(max(beat.group, 1), count)
    counts = tuple((t.count or 0, t.total) for t in beat.tools)
    groups = [Group((f"g{i}",), ended=i < current, counts=counts if i == current else ()) for i in range(1, count + 1)]
    weights = list(spec.group_weights) if spec is not None and len(spec.group_weights) == count else [1.0] * count
    compute = compute_fraction(groups, weights)
    return task_progress(PHASES.get(beat.phase, "queued"), spec.weights if spec is not None else Weights(), compute)


def done(beat: wire.WorkerBeat) -> int | None:
    """The events through the slowest counting tool: a rate's sample; None without a counted tool."""
    counted = [t.count or 0 for t in beat.tools if t.total]
    return min(counted) if counted else None

