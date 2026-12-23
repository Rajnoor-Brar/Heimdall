"""What this machine knows of its sites without asking them (round 68): machine.toml's `[sites]`, this work dir's twin on
each, when one last answered, and the Runs fetched from it or waiting in the inbox. Read only; no site is reached."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from core.offices import site
from core.primitives import paths
from core.ui import formatting as fmt


@dataclass(frozen=True)
class SiteFacts:
    name: str
    twin: str                                          # this work dir's folder there; '' when it has none
    lines: tuple[str, ...]                             # markup
    acts: tuple[tuple[str, str], ...]                  # (key, label)
    slurm: bool = False                                # its Runs go to Slurm


#: A button of a site: the words after `heimdall`, whether a press runs them, and whether it needs a twin.
ACTS = {"check": ("Try the connection", "site", "test {site}", True, False),
        "open": ("Open its Runs", "site", "do {site} -- runs --10", True, True),
        "watch": ("Watch there", "site", "do {site} -- runs -w", True, True),
        "run": ("Run an errand there", "site", "do {site} -- run {errand}{slurm}", False, True),
        "send": ("Send this work dir", "site", "send {site}", False, True),
        "init": ("Make the twin", "site", "init {site}", False, True),
        "fetch": ("Fetch Runs", "retrieve", "{site}", False, True),
        "unify": ("Take a fetched Run in", "unify", "{site}", False, False)}


def names() -> list[str]:
    return list(site.sites_settings()[1])


def every() -> list[SiteFacts]:
    tables, work = site.sites_settings()[1], paths.find_work()
    placed = paths.work_meta(work)["sites"] if work is not None else {}
    return [of(name, table, placed.get(name, {}).get("work", ""), work) for name, table in tables.items()]


def of(name: str, table: dict, twin: str, work: Path | None) -> SiteFacts:
    last = site.last_answer(name)
    others = [p for p in table["ssh"] if p != last.get("profile")]
    reached = f"[$success]answered {fmt.when(last.get('time', ''))}[/] {fmt.muted('through ' + last['profile'])}" if last.get("profile") else \
        fmt.muted("has not answered yet")
    lines = [f"[bold]{fmt.esc(name)}[/]   {reached}", ""]
    lines.append(_line("ssh", ", ".join(table["ssh"]) if not last else ", ".join([last["profile"], *others])))
    lines.append(_line("twin", twin) if twin else
                 _line("twin", "") + ("[$warning]none for this work dir[/]" if work is not None else fmt.muted("open a work dir to see it (W)")))
    route = "Heimdall's image" if table.get("route") == "image" else "its own Heimdall"
    lines.append(_line("runs with", f"{table.get('with', 'direct')}, {route} at {table.get('heimdall', site.Site.heimdall)}"))
    got, note, waiting = fetched(name, work), {}, pushed(name, work)
    if work is not None:
        try:
            note = tomllib.loads((work / "sites" / name / site.SYNC_FILE).read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            pass
    lines.append(_line("fetched", f"{len(got)} Run{'' if len(got) == 1 else 's'}" + (f", last {fmt.when(note['time'])}" if note.get("time") else ""))
                 + (f"   [bold $primary]{waiting} more pushed, not fetched[/]" if waiting else ""))
    acts = tuple((key, act[0]) for key, act in ACTS.items() if (twin or not act[4]) and (key != "unify" or got))
    return SiteFacts(name, twin, tuple(lines), acts, table.get("with") == "slurm")


def _line(name: str, text: str) -> str:
    return fmt.muted(f"{name:<11}") + fmt.esc(text)


def fetched(name: str, work: Path | None) -> list[str]:
    """The Runs in sites/<name>/, as A/E/R."""
    root = work / "sites" / name / "records" if work is not None else None
    if root is None or not root.is_dir():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.glob("*/*/*") if p.is_dir() and p.parent.name != "library" and p.parent.parent.name != "library")


def pushed(name: str, work: Path | None) -> int:
    """The Runs the site has pushed to this machine's inbox since the last fetch."""
    if work is None:
        return 0
    inbox = paths.himinbjorg() / "inbox" / name / paths.work_meta(work)["name"] / "records"
    last = ""
    try:
        last = tomllib.loads((work / "sites" / name / site.SYNC_FILE).read_text(encoding="utf-8")).get("time", "")
    except (OSError, tomllib.TOMLDecodeError):
        pass
    n = 0
    for note in inbox.glob("**/" + site.SYNC_FILE) if inbox.is_dir() else ():
        try:
            n += tomllib.loads(note.read_text(encoding="utf-8")).get("time", "") > last
        except (OSError, tomllib.TOMLDecodeError):
            continue
    return n
