"""A point's plan as data (rank 2): `Interface`, `Step` and `PointPlan`, and the folders of a Run and its points
(`RunFolders`, `run_folders`, `point_dirs`), with the serials a folder has taken; the cores a point keeps busy
(`cores_parts`, `demand`, doc:scale)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.errand.config_model import SERIAL, label_of, name_of, name_pattern  # noqa: F401 (the folder's name, its callers')
from core.primitives.paths import cache_root, records_root, results_root
from core.errand.sweep import SHARDS  # noqa: F401 (tools' and execute's)
from .tools_packages import Folder


#: Seeds a folder accepts unless its [card] seed_range says otherwise (V54): Pythia's, 1 … 9·10⁸, which
#: every seed was drawn from before, so an existing point keeps its seeds.
DEFAULT_SEED_RANGE = (1, 900_000_000)


# ── the plan of one point ──────────────────────────────────────────────────────────────────────

#: A point made of shards (design 22): a plain split's implicit quantity, the name of a point every swept quantity of
#: which is combined (and the folder of its shards, sweep.SHARDS).
INDEX = "shard"                 # its shards' tags: shard1 … shardN
COMBINED = "combined"           # as V35's group


@dataclass
class Interface:
    name: str
    path: Path
    kind: str                          # fifo | file | product | points (post: that product of every point)
    producer: str = ""                 # tag
    readers: list[str] = field(default_factory=list)
    group: int = -1
    paths: list[Path] = field(default_factory=list)   # kind points: one per point, in point order
    names: list[str] = field(default_factory=list)    # … and the points' names
    copy: bool = False                 # one copy's product: technical, merged into the table's own output


@dataclass
class Step:
    tag: str
    tool: Any                          # config.Tool
    folder: Folder
    group: int
    exe: Path
    argv: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    log: Path | None = None
    status: str = "none"               # standard | filters | none
    filters: list[dict] = field(default_factory=list)
    inputs: list[Interface] = field(default_factory=list)
    outputs: list[Interface] = field(default_factory=list)
    products: list[tuple[Path, Path]] = field(default_factory=list)   # (final, partial)
    sidecar: Path | None = None        # what it writes, as a producer of events
    count_check: tuple[Path, Path, str, str | None] | None = None     # (product partial, sidecar, reader, output key)
    stall_after: float = 300.0
    timeout: float = 0.0
    card_base: list[Path] = field(default_factory=list)                # the table's cards, then the point's own
    card_shared: int = 0               # how many of them are the table's: every point's
    card_lines: list[str] = field(default_factory=list)                # the point card, before seeds
    card_sources: list = field(default_factory=list)   # style append: the bases', the point's and the footer's cards.Source
    card_final: tuple = ()                             # style append, once finalised: (the final entries, what each overrode)
    card_point: Path | None = None
    card_combined: Path | None = None
    config_path: Path | None = None
    config_data: dict | None = None
    identity_parts: dict = field(default_factory=dict)
    loads: list[Path] = field(default_factory=list)   # the plugins it uses; empty when one of them is not a file of ours
    flags: list[str] = field(default_factory=list)       # a mapping's flag = "-N" values, for argv
    card_lines_for_key: list[str] = field(default_factory=list)
    cwd: Path | None = None            # where it runs (default: the point's output directory)
    prepare_dir: Path | None = None    # the prepare cache entry ([prepare]), keyed by the card
    prepare_argv: list[str] = field(default_factory=list)
    prepare_card: Path | None = None   # render.py's prepare_card(): the card the prepare step reads
    prepare_needed: bool = False       # in the chain, or asked for by an export with needs_prepare
    sidecar_written: int | None = None # [outputs] written = "requested": the runner writes the sidecar
    card_origins: dict = field(default_factory=dict)   # card key → where the point card's value came from (V59)
    placeholders: dict = field(default_factory=dict)   # argv placeholders a folder's hook gives (V60)
    texts: dict = field(default_factory=dict)          # page texts a folder's hook gives, {opt:ETMIN} (V66)


#: A prepare entry's stamp: it is filled.
STAMP = ".prepared"


@dataclass
class PointPlan:
    point: Any
    values: dict[str, int]             # active quantity → value index
    out: Path
    res: Path
    prelim: dict
    groups: list[list[Step]]
    rendered: dict[str, Step]          # every rendered tag, including export-only ones
    interfaces: dict[str, Interface]
    consumers: dict[str, list]
    identity: str = ""
    seed: int = 0
    threads: int = 1
    events: int = 0
    writes: dict[Path, str] = field(default_factory=dict)
    context: dict[str, Any] = field(default_factory=dict)   # post: {points}, the manifest
    context_tools: dict[str, dict] = field(default_factory=dict)   # the context file's [tools.<tag>] (doc:connections)
    products: list[str] = field(default_factory=list)       # generate_cards' "<tag>:<product>": in the identity
    upstream: list[str] = field(default_factory=list)       # post: the identities of the points
    deal: dict[str, str] = field(default_factory=dict)      # a dealt interface → its deal group (V31)
    folders: RunFolders | None = None                       # its configuration's records/ and results/ (V157)
    library: str = ""                                       # the points library's key when the point is pooled (library.key)
    seed_type: str = "identity"                             # a point's seed rule (V39); stages keep identity
    manual_seed: int | None = None
    seed_kept: bool = False                                 # random: a complete point's seed, from its provenance
    card_checked: bool = True                               # its cards read by their tools in configuration; else at its start
    changed: str = ""                                       # its inputs changed since configuration: why it is not run
    absent: str = ""                                        # library = "existing_only": why it is planned and never run
    seed_range: tuple[int, int] = DEFAULT_SEED_RANGE        # what every seeded step accepts (V54)
    notes: list[str] = field(default_factory=list)          # what --plan and the run should say (V59)
    shards: list = field(default_factory=list)              # a merged point's shards, each a PointPlan (tools.plan_unit, design 22)
    tree: list = field(default_factory=list)                # … and its merges by level: mode, quantities, each merge's shards
    quorum: int = 0                                         # … with spares (V596): how many it merges, the first complete
    used: list = field(default_factory=list)                # … and, once chosen (quorum.merged_for), their tags
    plot_from: list = field(default_factory=list)           # its configuration's plot_from: the YODA products drawn (round 49)


@dataclass(frozen=True)
class RunFolders:
    """A Run's folders, <A>/<E>/<R> (doc:layout, V157, V164): records/<A>/<E>/<R>/, what a job
    needs while it runs or is launched and what traces it back; results/<A>/<E>/<R>/, everything that matters once it
    is done; .cache/<A>/plots/<E>/<R>/, the drawing's working files, rebuilt on demand."""
    assignment: str
    record: Path                       # records/<A>/<E>/<R>
    results: Path                      # results/<A>/<E>/<R>
    cache: Path                        # .cache/<A>/plots/<E>/<R>

    @property
    def library_records(self) -> Path:     # the Assignment's points library: records/<A>/library/<key16>/ (points-library)
        return records_root() / self.assignment / "library"

    @property
    def library_results(self) -> Path:     # … and its products, results/<A>/library/<key16>/
        return results_root() / self.assignment / "library"

    def library_entry(self, key: str) -> Path:     # a library point's records: .complete (holding the key), identity.json,
        return self.library_records / key[:16]     # provenance.json, attempts.jsonl and the lock

    def library_product(self, key: str) -> Path:   # … and its products
        return self.library_results / key[:16]

    @property
    def points(self) -> Path:          # each point's one folder, {out} (G14 a): working while it runs (cards/, config/,
                                       # commands.sh, context.toml, FIFOs, scratch), its outcome after (.complete,
                                       # identity.json, provenance.json, merge.json); a merged point's shards in shards/
        return self.record / "points"

    @property
    def pages(self) -> Path:           # the page documents and the drawing's working files (V164): rebuilt on demand
        return self.cache

    @property
    def config(self) -> Path:          # the Run's inputs, configs/ (02 § The tree): its errand file, imports and cards
        return self.record / "configs"  # (V158's snapshot), and each point's given; written by the initiator only

    @property
    def drawing_logs(self) -> Path:    # a drawing's failure logs (V204), today's logs/plot/, beside the attempts' logs/<NNN>/
        return self.record / "logs" / "plot"

    @property
    def manifest(self) -> Path:
        return self.record / "points.json"

    @property
    def run_log(self) -> Path:         # the run's own account, the last run's (V202)
        return self.record / "run.jsonl"

    @property
    def run_logs(self) -> Path:        # the runs before it, up to [run] log.runs
        return self.record / "log"

    @property
    def journal(self) -> Path:         # --journal's events
        return self.record / "status.jsonl"

    @property
    def products(self) -> Path:        # each point's (and combined group's) products
        return self.results / "points"

    @property
    def plots(self) -> Path:           # the pages: plots/<set>/ (V164)
        return self.results / "plots"

    @property
    def statistics(self) -> Path:      # the pages' numbers: statistics/<set>/ (V164)
        return self.results / "statistics"

    def compare(self, name: str) -> tuple[Path, Path]:
        """A compare figure's page documents and pages: beside the configurations, in <A>/<E>/compare/ (its
        documents in .cache/)."""
        return self.cache.parent / "compare" / name, self.results.parent / "compare" / name


def run_dir(errand, configuration) -> Path:
    """<A>/<E>/<name_of> (V45, V46): `name` is [errand]'s, or the configuration's own; the folder its appendixes'
    tags around the configuration's folder (its table key when unset), with its serial when it has one."""
    return Path(errand.assignment) / (configuration.run_folder or errand.name) / name_of(configuration, configuration.serial)


#: A Run a dry run of a Slurm submission made (round 47 P5): its number is the next real configure's of its label.
DRY = ".dry"


def dry_run(record: Path) -> bool:
    """A Run folder a dry run made and nothing real has used since: its mark, and no config/, points/, run.jsonl or
    submission or launch in it."""
    return ((record / DRY).is_file() and not (record / "configs").exists() and not (record / "points").exists()
            and not (record / "run.jsonl").exists() and not any(record.glob("cluster/*/jobs.toml"))
            and not any(record.glob("launches/*/launch.json")))


def serials_taken(errand, configuration) -> set[int]:
    """The numbers of a configuration's folders on disk (name_pattern), in records/ and results/: where a
    configuration without a serial may already have run (doc:errand-file)."""
    if SERIAL not in (*configuration.prefix, *configuration.suffix):
        return set()                                            # no serial names its folders: one Run
    parent = Path(errand.assignment) / (configuration.run_folder or errand.name)
    numbered = name_pattern(configuration)
    found = set()
    for root in (records_root(), results_root()):
        if (root / parent).is_dir():
            found |= {int(m[1]) for entry in (root / parent).iterdir() if entry.is_dir() and (m := numbered.fullmatch(entry.name))}
    return found


def run_folders(errand, configuration) -> RunFolders:
    tail = run_dir(errand, configuration)
    return RunFolders(errand.assignment, records_root() / tail, results_root() / tail,
                      cache_root() / errand.assignment / "plots" / tail.relative_to(errand.assignment))


def point_dirs(errand, configuration, point) -> tuple[Path, Path]:
    """A point's folder, records/<A>/<E>/<R>/points/<name>, its {out} and its outcome's (G14 a), and its products'
    folder: results/<A>/<E>/<R>/points/<name> for a point or a combined group, results/<A>/<E>/<R>/<pre|post> for a
    stage (index ≤ 0), whose products a later stage names, so they stay where they were (V157)."""
    here = run_folders(errand, configuration)
    results = here.results if point.index <= 0 else here.products
    return here.points / point.name, results / point.name


# ── a point's cores (round 45 P3, doc:scale) ──────────────────────────────────────────────

@dataclass(frozen=True)
class CoreTerm:
    """One table of a point's busiest group, as it counts in the cores (doc:scale): its instances (a copied
    table's copies), each one's cores and why, and its `core_weight`, the share of them it keeps busy."""
    table: str
    instances: int
    count: int
    why: str
    weight: float

    def need(self, at: int = 1) -> int:
        """⌈at × instances × count × weight⌉: its cores with `at` points at once (the ceiling, not the floor)."""
        return math.ceil(at * self.instances * self.count * self.weight - 1e-9)

    def said(self, at: int = 1) -> str:
        return (f"{self.table} ⌈{at} × {self.instances} × {self.count} ({self.why}) × {self.weight:g}⌉ = "
                f"{self.need(at)}")


def cores_parts(plan: PointPlan) -> list[CoreTerm]:
    """The busiest group's tables, each a CoreTerm. A copy's cores: a generator counts its threads ("threads"), a
    table's own `cores` what it says ("cores = N"; 0 counts none), an integrated program (a program with a config file,
    in a point whose context has a generator that does not run as a process of its own: generate_cards) the
    generator's threads and one more ("threads + 1"), anything else one ("one") (V60: no tool named). Its weight: the
    table's `core_weight`, else its folder's, else 1. The busiest group is the one needing most with one point."""
    busiest: list[CoreTerm] = []
    integrated = any(s.group < 0 and s.folder.get("tool", "produces_events") for s in plan.rendered.values())
    for group in plan.groups:
        tables: dict[str, list] = {}
        for step in group:
            tables.setdefault(step.tool.copy_of or step.tag, []).append(step)
        terms = []
        for table, steps in tables.items():
            step = steps[0]
            if step.folder.get("tool", "produces_events"):
                count, why = plan.threads, "threads"
            elif step.tool.cores is not None:
                count, why = step.tool.cores, f"cores = {step.tool.cores}"
            elif integrated and step.folder.get("tool", "config_file"):
                count, why = plan.threads + 1, "threads + 1"
            else:
                count, why = 1, "one"
            weight = step.tool.core_weight
            if weight is None:
                weight = step.folder.get("tool", "core_weight")
            terms.append(CoreTerm(table, len(steps), count, why, 1.0 if weight is None else float(weight)))
        if not busiest or sum(t.need() for t in terms) > sum(t.need() for t in busiest):
            busiest = terms
    return busiest


def demand(plan: PointPlan, at: int = 1) -> int:
    """The cores `at` points like this one keep busy at once: Σ over its busiest group's tables of
    ⌈at × instances × per-instance cores × weight⌉ (the developer's rule, the ceiling instead of the floor)."""
    return sum(term.need(at) for term in cores_parts(plan))


def cores(plan: PointPlan) -> int:
    """About how many cores a point keeps busy, for the plan's note, a cluster job's CPUs and the registry's
    point_cores: demand at one point, at least one."""
    return max(demand(plan, 1), 1)


def costliest(plans: list[PointPlan], at: int = 1) -> PointPlan | None:
    """The plan whose `at` points at once need the most cores."""
    return max(plans, key=lambda p: demand(p, at), default=None)
