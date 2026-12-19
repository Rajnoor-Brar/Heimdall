"""What a task is handed and what it hands back (rank 0, design 31 · 02 § TaskSpec and Outcome, round 61 RD7).

msgspec Structs, stored as msgpack in `work.db` (`tasks.spec`, `tasks.outcome`, `tries.outcome`) and sent on the wire.
The task graph (core.tools.graph) makes a TaskSpec; a worker (round 62) runs it and answers an Outcome. Everything a
worker needs to run a chain is in its spec: it never reads the work dir's configs/ (R3).

Beyond 02's list, decided at round 61 (its notes): a Step carries its own `stall_after` and `timeout` (today's are a
tool's, `tools_point.Step`), and `prelim` is the plan's `[prelim]` table as today's planning keeps it (FIFO names
and commands by key), not a list of argv.
"""

from __future__ import annotations

import msgspec

FORMAT = 1


class Step(msgspec.Struct, frozen=True, kw_only=True):
    """One tool of a chain group, as it runs: its argv and env written whole, `{out}` and `{res}` resolved."""
    tag: str
    tool: str                                       # its folder's name
    argv: list[str]
    env: dict[str, str] = {}
    cwd: str | None = None
    status: str = "none"                            # standard | filters | none
    filters: list[dict] = []                        # inline, from its folder's filters.toml
    flash_fast: bool = False                        # done in a blink: weighs 0 in compute (04)
    display: str = ""                               # its name in a progress row
    stall_after: float = 300.0
    timeout: float = 0.0


class Prepare(msgspec.Struct, frozen=True, kw_only=True):
    """A tool's prepare step ([prepare]): run once into its cache entry, keyed by the card, under the cache's flock."""
    tag: str
    dir: str
    argv: list[str]
    card: str | None = None


class Weights(msgspec.Struct, frozen=True, kw_only=True):
    """A task's own weights (04, `[errand.task_weights]`): prep, compute, wrap, summing to 1."""
    prep: float = 0.05
    compute: float = 0.90
    wrap: float = 0.05


class TaskSpec(msgspec.Struct, frozen=True, kw_only=True):
    format: int = FORMAT
    kind: str                                       # chain | internal
    name: str
    stage: str
    point: str | None = None
    shard: str | None = None
    out: str = ""                                   # records-relative: the point's {out}
    res: str = ""                                   # results-relative: the point's {res}
    cores: int = 1
    threads: int = 1
    events: int = 0
    chain: list[list[Step]] = []                    # a chain task's groups, each run at once
    argv: list[str] = []                            # an internal task's `heimdall stage …`
    prelim: dict[str, list[str]] = {}
    prepare: list[Prepare] = []
    weights: Weights = Weights()
    group_weights: list[float] = []
    counts: dict[str, int] = {}                     # each counted tool's expected total
    stall_after: float = 300.0
    timeout: float = 0.0
    identity: str = ""
    env: dict[str, str] = {}


class ToolOutcome(msgspec.Struct, frozen=True, kw_only=True):
    exit: int | None = None
    signal: int | None = None
    seconds: float = 0.0
    count: int | None = None
    sigma: float | None = None
    warnings: list[tuple[str, int]] = []            # (first line, count)
    errors: list[tuple[str, int]] = []
    oom: bool = False


class Outcome(msgspec.Struct, frozen=True, kw_only=True):
    format: int = FORMAT
    verdict: str                                    # done | failed | cancelled | requeued | denied | lost | busy
    cause: str = ""
    blamed: str = ""
    message: str = ""
    seconds: float = 0.0
    tools: dict[str, ToolOutcome] = {}
    counts: dict[str, int] = {}
    peak_rss_mb: float = 0.0


def encode(value) -> bytes:
    return msgspec.msgpack.encode(value)


def decode_spec(data: bytes) -> TaskSpec:
    return msgspec.msgpack.decode(data, type=TaskSpec)


def decode_outcome(data: bytes) -> Outcome:
    return msgspec.msgpack.decode(data, type=Outcome)
