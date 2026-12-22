"""A run's request: what `heimdall run` was asked, read once from its parsed command line (`RunRequest.of`) and never
changed in place. The run path (planning, configuration, the stages, the queue) reads its fields, not `args`; a worker's
execution from its Run's config/, a look's passed-over keys and a cluster's planning each vary it with
`dataclasses.replace`. A command that plans as `run` does (cluster, reproduce, a check of a configuration) builds one."""

from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class RunRequest:
    config: str                                     # the errand file (or a record, resolved by cli.opened)
    configuration: str | None = None
    overrides: tuple[str, ...] = ()                 # -D KEY=VALUE, in order
    points: str | None = None                       # --points SEL
    stages: str | None = None                       # --stages LIST, as typed; None: the configuration's
    rerun: bool | float = False                     # --rerun; a resumed --rerun job: its --rerun-since time
    plan: bool = False
    why: bool = False
    show_config: bool = False
    card: str | None = None
    keep: tuple[str, ...] = ()
    restat: bool = False
    redraw: bool = False                            # --redraw: every stats drawing drawn again (V546)
    wait: bool = False
    mark: str | None = None
    detach: bool = False
    queued_to: str | None = None
    priority: bool = False
    grand: bool = False                             # --queue: the grand queue (V486)
    overwrite: bool = False                         # the answers to a Run's question (serials.ANSWERS)
    new_serial: bool = False
    plain: bool = False
    here: bool = False                              # --here: on a login node, run on it (site.on_login)
    force: bool = False                             # --force, with --here: beside a live submission (K7)
    command: str = "run"
    argv: tuple[str, ...] = ()                      # the command line as typed, for a worker's own
    from_file: frozenset[str] = frozenset()         # the options a [heimdall.run] preference gave
    # a worker's: given by the process that configured it
    worker: str | None = None
    configured: str | None = None
    serial_seen: str | None = None
    sweep_member: str | None = None
    as_configured: bool = False
    # resolved, never typed: the Run a record names or a worker executes into, and the config as typed
    into: Path | None = None
    record: Path | None = None
    configured_config: str | None = None

    @classmethod
    def of(cls, args) -> RunRequest:
        """The request a parsed command line makes: each field its option's value, an option the command does not
        declare (cluster's parser has no --why) its default."""
        given = {f.name: getattr(args, f.name) for f in fields(cls) if getattr(args, f.name, None) is not None}
        for name in ("overrides", "argv", "keep"):
            if name in given:
                given[name] = tuple(given[name])
        if "keep" in given:
            given["keep"] = tuple(word.strip() for item in given["keep"] for word in item.split(",") if word.strip())
        if "from_file" in given:
            given["from_file"] = frozenset(given["from_file"])
        if getattr(args, "rerun_since", None):      # a resumed --rerun job: the points it ran since are kept
            given["rerun"] = args.rerun_since
        return cls(**given)
