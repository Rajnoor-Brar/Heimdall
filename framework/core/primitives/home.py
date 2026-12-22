"""What of a Run's records never leaves the machine that ran it (rank 0): the one rule `sync`, `retrieve` and `unify`
read, as a question of one file and as rsync's filters."""

from __future__ import annotations


def stays_home(rel: str, *, logs: bool = False) -> bool:
    """Whether a file of a Run's records, by its path in them, never leaves the machine that ran it: the Run's CURVE
    secrets (`run/keys/`), the live state (`live/` but `work.db`), and its logs but `logs/attempts.jsonl`, unless
    `logs`. `home_filters` says the same to rsync."""
    top, _, rest = rel.partition("/")
    return (rel == "run/keys" or rel.startswith("run/keys/") or top == "live" and rest not in ("", "work.db")
            or top == "logs" and rest not in ("", "attempts.jsonl") and not logs)


def home_filters(run: str, *, logs: bool = False) -> list[str]:
    """`stays_home` as rsync's filters, in their order (the first that matches holds); `run`: the Run's records as the
    transfer names them, `/records/*/*/*` for every one."""
    return [f"--exclude={run}/run/keys/", f"--include={run}/live/work.db", f"--exclude={run}/live/*",
            *([] if logs else [f"--include={run}/logs/attempts.jsonl", f"--exclude={run}/logs/*"])]
