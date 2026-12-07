"""A Slurm submission looked at from its login node (rank 5; round 47, design 24): the submission a JOB or a Run names
(`heimdall runs JOB|<A>/<E>/<R>`, `-s`, `--sync`)."""

from __future__ import annotations

from pathlib import Path

from . import paths, record_snapshot, runs, session_jobs
from .errors import HeimdallError


def submission_named(ref: str) -> tuple[Path, runs.RunEntry | None] | None:
    """The Slurm submission a Run names (round 47 P0): `<A>/<E>/<R>`, or a path into a Run, its latest submission and its
    registry entry (None when this machine's registry has none). None when `ref` is no Run's form: a job's, for run_ref."""
    if "/" not in ref:
        return None
    from .cluster import submissions_of
    run = record_snapshot.record_of(ref, need_snapshot=False)
    if run is None:
        raise HeimdallError(f"no Run {ref}", hint="a Run is <A>/<E>/<R>, as records/ holds it; a job is as heimdall runs lists it")
    folders = submissions_of(run)
    if not folders:
        raise HeimdallError(f"{run.relative_to(paths.records_root())} has no Slurm submission", where=str(run / "cluster"),
                            hint="heimdall run CONFIG --with slurm submits one")
    entry = next((e for e in runs.entries() if e.cluster and e.submission == str(folders[-1])), None)
    return folders[-1], entry


def submission_of(ref: str) -> Path:
    """The submission folder a JOB or a Run names: refused for a job that is no Slurm submission, or one with no jobs yet."""
    named = submission_named(ref)
    if named:
        return named[0]
    entry = session_jobs.run_ref(ref)[0]
    if not entry.cluster:
        raise HeimdallError(f"{entry.id} is no Slurm submission", hint="heimdall runs lists them: on Slurm")
    if not entry.submission or not Path(entry.submission).is_dir():
        raise HeimdallError(f"{entry.id} is a submission with no jobs yet")
    return Path(entry.submission)
