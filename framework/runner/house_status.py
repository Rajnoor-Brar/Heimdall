"""What a Run is and was, read-only (rank 5): `heimdall status` (`status`), `heimdall runs`' listing (`runs_listing`),
`heimdall show` (`show_data`, `show_lines`) and `heimdall log` (`log_target`, `point_log`), with the live runs and the states' colours."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from . import config_imports, fileio, jobqueue, palettes, runs, tools_point
from .errors import HeimdallError, did_you_mean
from .events import greeting, hubs
from .house_render import paint
from .paths import disk_size, himinbjorg, host_which, human_size, records_root, results_root, unportable
from .record import ATTEMPT_VERSION, NEWER_LINES, newer_lines, read_attempts
from .record import cause_text, constants, constants_lines, held_by, holder, provenance_file, state_of
from .record_snapshot import read_labels, run_mark


# ── heimdall status ─────────────────────────────────────────────────────────────────────────────────

def live_runs(config: str | None = None, configuration: str | None = None, pid: int | None = None) -> list[tuple[str, dict]]:
    """The runs this user has going on this machine, as their watch sockets answer (V182): (name, greeting),
    newest first; only those of this process's registry (V445: a greeting's `registry`; one with none, an older
    Heimdall's, counts only for the default registry), of `config` (its path), naming `configuration`, of process `pid`."""
    found = []
    here = runs.folder().resolve()
    default = here == (himinbjorg() / "runs").resolve()
    for name in hubs():
        hello = greeting(name)
        if not hello or hello.get("uid", os.getuid()) != os.getuid():
            continue
        if (Path(hello["registry"]).resolve() != here) if isinstance(hello.get("registry"), str) else not default:
            continue
        if config is not None and hello.get("config") != config:
            continue
        if configuration and configuration not in hello.get("configurations", []):
            continue
        if pid is not None and hello.get("pid") != pid:
            continue
        found.append((name, hello))
    return sorted(found, key=lambda item: item[1].get("started", 0), reverse=True)


def running_configs() -> dict[str, list[str]]:
    """The jobs running on this machine (their watch sockets): config path → its configurations."""
    out: dict[str, list[str]] = {}
    for _, hello in live_runs():
        out.setdefault(hello.get("config", ""), []).extend(hello.get("configurations", []))
    return out


def runs_here(work: Path) -> list[dict]:
    """This user's live runs of the work dir `work` (V182): what clean waits for. A run
    from before the greeting named its work dir counts when its config is under `work`."""
    out = []
    for _, hello in live_runs():
        where = hello.get("work") or ""
        config = Path(hello.get("config") or "/")
        if where == str(work) or (not where and config.is_relative_to(work)):
            out.append(hello)
    return out


def _ago(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"
    return f"{seconds // 86400}d {seconds % 86400 // 3600}h"


def _config_name(config: str, work: str | None) -> str:
    """A config as `heimdall run` names it: <A>/<E> under its work dir's configs/, else its path."""
    path = Path(config or "")
    for root in ([Path(work) / "configs"] if work else []):
        try:
            return str(path.relative_to(root).with_suffix(""))
        except ValueError:
            pass
    return str(path)


RECENT_HOURS = 8                                       # `heimdall runs`: the runs ended this recently, before the current list
CONFIG_WIDTH = 40                                       # a listed config's characters at most: its end kept


def _shown_config(config: str, work: str | None) -> str:
    """A run's config in its listing: as `heimdall run` names it (<A>/<E> under its work dir's configs/), else relative to
    the current folder when under it, cut from its start to CONFIG_WIDTH."""
    shown = _config_name(config, work)
    if Path(shown).is_absolute():
        try:
            shown = str(Path(shown).relative_to(Path.cwd()))
        except ValueError:
            pass
    return shown if len(shown) <= CONFIG_WIDTH else "…" + shown[-(CONFIG_WIDTH - 1):]


def _records_line(records: list) -> str | None:
    """`<A>/<E> · <R>, …` from a run's record folders (records/<A>/<E>/<R>), an Errand's Runs together; a library
    entry (records/<A>/library/<key>) counted, not named. None when it has none."""
    errands: dict[str, list[str]] = {}
    pooled: dict[str, int] = {}
    for folder in records if isinstance(records, list) else []:
        parts = Path(str(folder)).parts
        if len(parts) < 3:
            continue
        if parts[-2] == "library":
            pooled[parts[-3]] = pooled.get(parts[-3], 0) + 1
            continue
        runs_of = errands.setdefault(f"{parts[-3]}/{parts[-2]}", [])
        if parts[-1] not in runs_of:
            runs_of.append(parts[-1])
    said = [f"{errand} · {', '.join(names)}" for errand, names in errands.items()]
    said += [f"{assignment}/library · {n} entr{'y' if n == 1 else 'ies'}" for assignment, n in pooled.items()]
    return "; ".join(said) or None


def _snapshot_record(config: str) -> list[str]:
    """The record a config snapshot is in (records/<A>/<E>/<R>/config/…, as --resume and --again run), for an entry
    that names no records (an older one, or one still planning)."""
    parts = Path(config or "").parts
    for i in range(len(parts) - 1, 3, -1):
        if parts[i] == "config" and parts[i - 4] == "records":
            return [str(Path(*parts[:i]))]
    return []


def states_of(entries: list[runs.RunEntry], by_pid: dict) -> list[tuple[runs.RunEntry, runs.RunState]]:
    """Each entry with what it says now (runs.state_of); a cluster submission's from one squeue for them all (V184)."""
    states = [(e, runs.state_of(e, by_pid)) for e in entries]
    submitted = [e for e, s in states if e.cluster and s.word == "submitted"]
    if submitted and host_which("squeue"):
        from .cluster import active
        queued = {line.split("|")[0].split("_")[0] for line in active([str(j) for e in submitted for j in e.jobs or []])}
        states = [(e, runs.RunState("on Slurm" if {str(j) for j in e.jobs or []} & queued else "ended") if e in submitted else s)
                  for e, s in states]
    return states


def _going(e: runs.RunEntry, state: runs.RunState) -> bool:
    """Whether an entry's job still goes: live, or where this process cannot tell; a submission on Slurm."""
    return state.word in ("live", "queued", "held", "unknown") \
        or ((e.cluster or e.kind == "site") and state.word in ("submitted", "on Slurm"))


def _unrecorded(states: list[tuple[runs.RunEntry, runs.RunState]], by_pid: dict) -> list[tuple[runs.RunEntry, runs.RunState]]:
    """The live sockets with no entry of a going job (a run from inside an image), as entries."""
    recorded = {e.pid for e, s in states if _going(e, s) and e.host == runs.host()}
    return [(runs.RunEntry.parse({"id": f"(pid {hello.get('pid')})", **hello, "configurations": hello.get("configurations")}),
             runs.RunState("live", "running (unrecorded)", stage="running")) for pid, hello in by_pid.items() if pid not in recorded]


def live_entries(entries: list[runs.RunEntry], live: list[tuple[str, dict]]) -> list[tuple[runs.RunEntry, runs.RunState]]:
    """The current list, (entry, state), as `heimdall runs` numbers it, `heimdall runs -w N` and `heimdall runs
    --resume`/`--forget` take them: the going jobs (recorded, and live sockets with no entry) and the paused runs
    neither resumed nor forgotten (runs.paused), in the order they began; a run that resumed a pause in that pause's
    place (its `resumed_by` chain's first start). [N] is the Nth, recomputed each time: a run that ends drops out."""
    by_pid = {hello.get("pid"): hello for _, hello in live}
    states = states_of(entries, by_pid)
    resumed = {e.resumed_by: e for e in entries if e.resumed_by}

    def began(e: runs.RunEntry, seen: frozenset = frozenset()) -> float:
        before = resumed.get(e.id)
        if before is not None and before.id not in seen:
            return began(before, seen | {e.id})
        return e.started or 0

    chosen = [(e, s) for e, s in states if _going(e, s) or runs.paused(e)] + _unrecorded(states, by_pid)
    return sorted(chosen, key=lambda item: (began(item[0]), item[0].started or 0, item[0].id))


def live_line(index: int, e: runs.RunEntry, state: runs.RunState) -> str:
    """One live run in a line, for a refusal that lists them: `[2] <id>  <A>/<E> · <configurations> · paused`."""
    cfgs = ", ".join(e.configurations or ([e.configuration] if e.configuration else []))
    return f"[{index}] {e.id or '?'}  {_config_name(e.config or '', e.work)} · {cfgs} · {state}"


#: Each word shown, runs.STAGES and runs.STATES, its colour (by `shown_word`): at its points bright cyan, drawing or
#: reporting cyan, done green, failed red, stopped magenta, waiting yellow or blue, the rest grey. `live` is never shown.
STATE_STYLE = palettes.load().terminal["state"]                     # framework/plot/palettes.toml's [terminal]


#: The words of a state line's counts: `3 done`, `1 failed`, `2 stopped`, `(1 with warnings)`, `2 ongoing`.
COUNT_STYLE = palettes.load().terminal["count"]


def wants_colour(stream, plain: bool = False) -> bool:
    """Colour for a listing: a terminal, not asked for plain, no NO_COLOR (set and not empty) and no dumb TERM."""
    return bool(getattr(stream, "isatty", lambda: False)()) and not plain and not os.environ.get("NO_COLOR") \
        and os.environ.get("TERM") != "dumb"


def link(shown: str, host: str, path: str, on: bool) -> str:
    """`shown` an OSC 8 hyperlink to file://<host><path> (a terminal checks the host, so over ssh a click opens no wrong
    file); `shown` alone when `on` is off, or the path is not absolute."""
    if not on or not shown or not path.startswith("/"):
        return shown
    from urllib.parse import quote
    return f"\x1b]8;;file://{host}{quote(path)}\x1b\\{shown}\x1b]8;;\x1b\\"


def short_id(run_id: str) -> str:
    """A run's id as a queue line names it: `…` and its last part (`…c6f9`)."""
    return "…" + run_id.rsplit("-", 1)[-1] if "-" in run_id else run_id


def shown_word(state: runs.RunState) -> str:
    """The one word a run shows: its stage when live, else its state."""
    return (state.stage or "running") if state.word == "live" else state.word


def in_states(state: runs.RunState, wanted: set[str]) -> bool:
    """Whether a run is in `--state`'s words: a stage names the live runs at it, `live` all three, a state itself."""
    return state.word in wanted or (state.word == "live" and shown_word(state) in wanted)


def check_states(text: str) -> set[str]:
    """`--state running,failed`: the stages and states named, or refused with the list."""
    wanted = {part.strip() for part in text.split(",") if part.strip()}
    for name in wanted:
        if name not in runs.STAGES and name not in runs.STATES:
            raise HeimdallError(f"no such state '{name}'",
                                hint="the stages: " + ", ".join(runs.STAGES) + "; the states: " + ", ".join(runs.STATES))
    return wanted


def _cut(text: str, width: int | None) -> str:
    """A line cut to `width` with a mark (its start, the index, is never cut): none when there is no width."""
    return text if not width or len(text) <= width else text[:max(width - 1, 1)] + "…"


def ended_at(e: runs.RunEntry, state: runs.RunState) -> tuple[float | None, bool]:
    """When a run ended, and whether that is a guess: its entry's `finished` (done, failed, stopped, paused: runs.finish
    writes it at every end). A lost run's process died without saying when, so its end is the last sign of it: its log's
    last write, else its entry's (the Recorder wrote progress while it went), else its start. Going: none."""
    if e.finished is not None:
        return e.finished, False
    if state.word != "lost":
        return None, False
    for path in ([Path(e.log)] if e.log else []) + ([runs.folder() / f"{e.id}.json"] if e.id else []):
        try:
            return max(path.stat().st_mtime, e.started or 0), True
        except OSError:
            pass
    return e.started or 0, True


def _end_stamp(state: runs.RunState, start: float, end: float | None, guessed: bool) -> str:
    """How a run ended and when, for its time line: `done 18:05` (`MM-DD HH:MM` on another day than it began; `~` before a
    guess); empty while it has no end."""
    if end is None:
        return ""
    same_day = time.localtime(start)[:3] == time.localtime(end)[:3]
    return f"{state.word} {'~' if guessed else ''}{time.strftime('%H:%M' if same_day else '%m-%d %H:%M', time.localtime(end))}"


def runs_listing(entries: list[runs.RunEntry], live: list[tuple[str, dict]], titles: dict[str, str],
                 now: float | None = None, limit: int | None = None, days: int | None = None,
                 states: set[str] | None = None, color: bool = False, width: int | None = None,
                 only: runs.RunEntry | None = None, plots: bool = False, recent: float | None = None,
                 ended_within: float | None = None) -> list[str]:
    """`heimdall runs` (V182): the current list by default (the live runs, recorded or a live socket with no entry,
    unrecorded, as from inside an image; the queued, held and paused), each with its index [N] (live_entries); `limit`, the latest N
    of any state; `days`, all begun within that age (neither with a finished `heimdall plot` job unless `plots`: a
    live one is in the current list, and a run's own drawing is its run's); `states` keeps those at these stages or in
    these states (a run of the current list keeps its [N]).
    The current list in the order its runs began ([N] stays put); a history list by when each ended (ended_at; a run still
    going last), the latest last. A block each (a history list's names the run's id first, the current list's its [N]):
        [N] <host> | <work dir's title> | [queue <q> P of L | ]<config>   (the config cut to CONFIG_WIDTH; a queue's place)
            MM-DD HH:MM · <span> · <state> HH:MM                        (began, how long, how it ended and when, in the
                                                                       state's colour; ~ before a lost run's log's last write)
            <A>/<E> · <R>, …                                           (its record folders: records/<A>/<E>/<R>)
            <state> · <P> ongoing · <ended>/<total> (<F> failed)      (NULL: not recorded, as by an older entry)
                                                                      (once it ended: · X done (W with warnings), F failed)
            pid P : heimdall runs -w pid:P · heimdall runs -s pid:P        (a pause's resume and forget, a failed or
            log <path>                                                 stopped one's --again, a cluster submission's)
    `color`: the state, the index, the commands and the log in colour (the caller says: wants_colour); `width`: the
    first line cut to it; `only`: this entry alone (of any list; a live one with its [N], its id first). `recent`: before
    the current list, the runs that ended within that many hours, as a history list names them (ended_within: that list
    alone, none of the current list's)."""
    now = time.time() if now is None else now
    if ended_within is not None:
        days = ended_within / 24
    selected, numbers, heading, live_list, live_numbers = _listed(entries, live, now, limit, days, states, plots, only)
    if ended_within is not None:                         # ended, and not a pause the current list still holds
        selected = [(e, s) for e, s in selected if not _going(e, s) and id(e) not in live_numbers]
        if not selected:
            return []
        heading = f"ended in the last {ended_within:g} hours"

    def where(work: str | None) -> str:
        return titles.get(work or "", "") or (Path(work).name if work else "")

    by_id = {e.id: e for e in entries if e.id}
    states_now = {id(e): s for e, s in states_of(entries, {hello.get("pid"): hello for _, hello in live})}
    places: dict[str, tuple[int, int]] = {}                 # a queued run's place in its queue, and the queue's length
    for queue in {e.queue_id for e in entries if e.queue_id}:
        chain = runs.queue_of(entries, queue)
        for n, member in enumerate(chain, 1):
            places[member.id] = (n, len(chain))

    def named(run_id: str | None) -> str:
        """A run as a queue line names it: its live [N] and its id's tail."""
        other = by_id.get(run_id or "")
        number = live_numbers.get(id(other)) if other is not None else None
        return (f"[{number}] " if number else "") + short_id(run_id or "?")

    def row(e: runs.RunEntry, state: runs.RunState, number: int | None) -> list[str]:
        started = e.started or 0
        end, guessed = ended_at(e, state)
        span = _ago((now if end is None else end) - started)
        when = time.strftime("%m-%d %H:%M", time.localtime(started))
        stamp = _end_stamp(state, started, end, guessed)
        timing = f"    {when} · {span}" + (" · " + paint(stamp, STATE_STYLE.get(state.word, "dim"), color) if stamp else "")
        chained = [] if live_list else runs.chain_states(entries, e, states_now)
        if len(chained) > 1:                                     # a run of attempts: each's state and end
            ends = [ended_at(a, s) for a, s in chained]
            timing += "\n    attempts: " + " · ".join(f"{n} " + paint(shown_word(s) + ("" if end is None else " " + (
                "~" * guessed) + time.strftime("%m-%d %H:%M", time.localtime(end))), STATE_STYLE.get(shown_word(s), ""), color)
                for n, ((a, s), (end, guessed)) in enumerate(zip(chained, ends), 1))
        shown = _shown_config(e.config or "", e.work)
        keys = [k for k in (e.configurations or ([e.configuration] if e.configuration else [])) if k]
        serials, tags, folders = e.configuration_serials or {}, e.configuration_tags or {}, e.configuration_folders or {}
        made = ", ".join((str(folders[key]) if folders.get(key) else                     # its folder, as named
                          f"{serials[key]:02d}_{key}" if isinstance(serials.get(key), int) else key)    # an older entry's
                         + (f" [{tags[key]}]" if tags.get(key) else "") for key in keys)      # NN_ only when it is known
        prefix = (f"[{number}] " if number else "") + ("" if live_list else f"{e.id or '?'} ")
        queued = (f"queue {short_id(e.queue_id)} {places[e.id][0]} of {places[e.id][1]} | "     # before the config, which is cut first
                  if e.queue_id and e.id in places and places[e.id][1] > 1 else "")
        head = _cut(f"{prefix}{e.host or runs.host()} | {where(e.work)} | {queued}{shown}", width)
        if number:
            head = paint(f"[{number}]", "bold", color) + head[len(f"[{number}]"):]
        recorded = _records_line(e.records or _snapshot_record(e.config or ""))
        config_line = f"    {recorded}" if recorded else f"    {shown} · {made}" if made else f"    {shown}"
        counted = ""
        if counts := e.counts:                                   # V202: its points, on the state line
            def tint(n: int, word: str, style: str) -> str:   # a count in its word's colour, a zero plain
                return paint(f"{n} {word}", COUNT_STYLE[style], color and n > 0)
            counted = (tint(counts.get('done', 0), "done", "done")
                       + (" (" + tint(counts['warned'], "with warnings", "warnings") + ")" if counts.get("warned") else "")
                       + ", " + tint(counts.get('failed', 0), "failed", "failed")
                       + (", " + tint(counts['stopped'], "stopped", "stopped") if counts.get("stopped") else ""))
        going, word, look = state.word == "live", state.word, shown_word(state)
        completed, total = e.points_completed, e.points_total
        shards_done, shards_total, spares = e.shards_completed, e.shards_total, 0
        if e.cluster and e.submission and total is None and Path(e.submission).is_dir():   # audit C4: its markers
            from .cluster_watch import progress                   # its shards' too (round 47 P2); no event file read
            seen = progress(Path(e.submission), running=False)
            completed, total, shards_done, shards_total = seen.points, seen.points_total, seen.shards, seen.shards_total
            spares = seen.spares                                   # V596: beside the shards it merges
        shown_state = state.text + (" (newer Heimdall)" if e.newer else "")
        parts = [paint(shown_state, STATE_STYLE.get(look, ""), color) if look in STATE_STYLE else shown_state]
        active = e.active_parallel_points
        if going and look == "running" and active is not None:     # ongoing counts points: only at them
            parts.append(paint(f"{active} ongoing", COUNT_STYLE["ongoing"], color))
        step = e.step if going and look != "running" and isinstance(e.step, dict) else None
        if step and step.get("name"):                            # the stage's latest step: its count, or its phase
            count = step.get("phase") or (f"{step.get('done', 0)}/{step['total']}" if step.get("total") is not None
                                          else f"{step.get('done', 0)}")
            parts.append(f"{step['name']} {count}")
        if not e.drawing:                                        # a plot or stats job has no points
            parts.append(f"{completed if completed is not None else 'NULL'}/{total if total is not None else 'NULL'}"
                         + (f" ({shards_done or 0}/{shards_total} shards" + (f", +{spares} spare" if spares else "") + ")"
                            if shards_total else "")
                         + (" (" + paint(f"{e.points_failed} failed", COUNT_STYLE["failed"], color) + ")"
                            if not e.counts and e.points_failed else ""))
        if counted:
            parts.append(counted)
        if word in ("queued", "held") and e.queued_to:
            parts.insert(1, f"behind {named(e.queued_to)}")
        tail = []
        if e.cluster:
            tail.append(f"    cluster jobs {', '.join(map(str, e.jobs or []))}: "
                        + paint(f"heimdall runs {'/'.join(Path(e.records[0]).parts[-3:]) if e.records else 'id:' + e.id}", "cyan", color)
                        + (" · " + paint(f"heimdall runs -s id:{e.id}", "cyan", color) if word in ("submitted", "on Slurm") else ""))
            if e.submission:
                tail.append("    logs " + link(paint(f"{e.submission}/logs", "dim", color), e.host or runs.host(),
                                               f"{e.submission}/logs", color))
        elif word in ("queued", "held"):
            ref = number or e.id
            tail.append(f"    pid {e.pid} : " + paint(f"heimdall runs --dispatch {ref} · heimdall runs --cancel {ref}", "cyan", color))
        elif going:
            watch = f"pid:{e.pid}"
            tail.append(f"    pid {e.pid} : " + paint(f"heimdall runs -w {watch} · heimdall runs -s {watch}", "cyan", color))
        elif number and runs.paused(e):
            tail.append("    " + paint(f"heimdall runs --resume {number} · heimdall runs --forget {number}", "cyan", color))
        elif word in ("failed", "stopped", "lost") and e.id:
            tail.append("    " + paint(f"heimdall runs --again {e.id}", "cyan", color))
        if e.log:
            tail.append("    log " + link(paint(e.log, "dim", color), e.host or runs.host(), e.log, color))
        return [head.rstrip(), *timing.split("\n"), config_line.rstrip(), "    " + " · ".join(parts), *tail]

    before = []                                         # the recently ended first, the current list last (nearest the prompt)
    if live_list and recent and only is None:
        before = runs_listing(entries, live, titles, now=now, states=states, color=color, width=width, plots=plots,
                              ended_within=recent)
        before = before + [""] if before else []
    if not selected:
        if live_list and before:
            return [*before, "nothing in the current list: no run live, queued or paused"]
        if states is not None and (limit is not None or days is not None or live_list):
            return [f"no {'/'.join(sorted(states))} runs here" + ("" if limit is None and days is None else " in that list")]
        if limit is None:
            if days is not None:
                return [f"no runs in the last {days} days on this machine ({runs.folder()})"]
            return [f"nothing in the current list on this machine: no run live, queued or paused ({runs.folder()})"]
        return [f"no runs on this machine in the last {runs.KEEP_DAYS} days ({runs.folder()})"]
    lines = [heading]
    if live_list and only is None and (grand := jobqueue.grand(entries)) != ([], []):    # V486
        lines[0] += f" · grand queue: {len(grand[0])} running of {jobqueue.grand_slots()} slot(s), {len(grand[1])} waiting"
    for i, (entry, state) in enumerate(selected):
        if i:
            lines.append("")
        lines += row(entry, state, numbers.get(id(entry)))
    return before + lines


def _listed(entries, live, now, limit, days, states, plots, only) -> tuple:
    """The runs `heimdall runs` shows, as runs_listing says: (each (entry, state), their [N], the heading, whether it is
    the current list, the live entries' [N])."""
    by_pid = {hello.get("pid"): hello for _, hello in live}
    live_numbers = {id(e): n for n, (e, _) in enumerate(live_entries(entries, live), 1)}
    if only is not None:
        found = states_of(entries, by_pid)
        selected = [(e, s) for e, s in found if e.id == only.id]
        heading = "run"
    elif limit is None and days is None:
        selected = live_entries(entries, live)
        heading = "current"
    else:
        found = [(e, s) for e, s in states_of(entries, by_pid) if plots or not e.drawing or _going(e, s)]
        latest = {runs.chain_of(entries, e)[-1].id for e, _ in found}      # a run once: its latest attempt
        found = [(e, s) for e, s in found if e.id in latest]
        unrecorded = _unrecorded(states_of(entries, by_pid), by_pid)

        def last(item) -> tuple:                         # when it ended; one still going is the latest
            end = ended_at(*item)[0]
            return (now if end is None else end, item[0].started or 0, item[0].id or "")
        if limit is not None:
            selected = sorted(found + unrecorded, key=last, reverse=True)[:limit]
            heading = f"latest {limit} runs"
        else:
            cutoff = now - (days or 0) * 86400
            selected = [item for item in found + unrecorded if cutoff <= last(item)[0] and (item[0].started or 0) <= now]
            heading = f"runs from the last {days} days"
        selected.sort(key=last)
    live_list = heading == "current"
    numbers = {id(e): n for n, (e, _) in enumerate(selected, 1)} if live_list else live_numbers
    if states is not None:
        selected = [(e, s) for e, s in selected if in_states(s, states)]
    return selected, numbers, heading, live_list, live_numbers


#: `heimdall runs --json`'s keys: a row a run (its [N] in the current list; times in seconds since the epoch).
RUNS_COLUMNS = [("number", "#"), ("id", "id"), ("kind", "kind"), ("host", "host"), ("work", "work dir"),
                ("config", "config"), ("configurations", "configurations"), ("records", "records"), ("state", "state"),
                ("started", "started"), ("ended", "ended"), ("points_completed", "done"), ("points_total", "of"),
                ("points_failed", "failed"), ("queue", "queue"), ("queued_to", "behind"), ("pid", "pid"), ("log", "log"),
                ("chain", "run"), ("attempt", "attempt"), ("attempts", "attempts")]


def runs_rows(entries: list[runs.RunEntry], live: list[tuple[str, dict]], titles: dict[str, str],
              now: float | None = None, limit: int | None = None, days: int | None = None,
              states: set[str] | None = None, plots: bool = False) -> list[dict]:
    """`heimdall runs --json`: the runs runs_listing shows, in its order, a row each (RUNS_COLUMNS)."""
    now = time.time() if now is None else now
    selected, numbers, *_ = _listed(entries, live, now, limit, days, states, plots, None)
    states_now = {id(e): s for e, s in states_of(entries, {hello.get("pid"): hello for _, hello in live})}
    rows = []
    for e, state in selected:
        end, _ = ended_at(e, state)
        chained = runs.chain_states(entries, e, states_now)
        rows.append({"number": numbers.get(id(e)), "id": e.id, "kind": e.kind, "host": e.host or runs.host(),
                     "work": titles.get(e.work or "", "") or e.work, "config": e.config,
                     "configurations": [k for k in (e.configurations or ([e.configuration] if e.configuration else [])) if k],
                     "records": [r for r in (e.records or []) if isinstance(r, str)], "state": state.text,
                     "started": e.started, "ended": end, "points_completed": e.points_completed,
                     "points_total": e.points_total, "points_failed": e.points_failed, "queue": e.queue_id,
                     "queued_to": e.queued_to, "pid": e.pid, "log": e.log,
                     "chain": runs.chain_id(entries, e), "attempt": next(n for n, (a, _) in enumerate(chained, 1) if a is e),
                     "attempts": [{"id": a.id, "state": s.word, "started": a.started, "ended": ended_at(a, s)[0]}
                                  for a, s in chained]})
    return rows


def log_target(target: str) -> tuple[Path, str | None, str | None]:
    """`heimdall log`'s argument (V202): a record, `<A>/<E>/<R>`, then a point and a tool, as names
    (`Demo/jets/01_pdf/MSTW08lo/pythia`) or as a path under records/ or results/ (a point's logs/<point>/<tag>.log
    too). (the record's folder, the point or None, the tool or None)."""
    path = Path(target).expanduser()
    parts = None
    if path.is_absolute() or target.startswith(("./", "../")) or path.exists():
        resolved = path.resolve()
        for root in (records_root().resolve(), results_root().resolve()):
            if resolved.is_relative_to(root):
                parts = list(resolved.relative_to(root).parts)
                break
    if parts is None:
        parts = [part for part in target.split("/") if part]
    if len(parts) < 3:
        raise HeimdallError(f"'{target}' names no record", hint="a record is <A>/<E>/<R> (heimdall runs names them), then "
                       "a point and a tool: heimdall log Demo/jets/01_pdf/MSTW08lo/pythia")
    record = records_root() / Path(*parts[:3])
    if not record.is_dir():
        raise HeimdallError(f"no record {'/'.join(parts[:3])}", where=str(record))
    rest = parts[3:]
    if rest and rest[0] in ("logs", "points"):
        rest = rest[1:]
    tag = rest[1].removesuffix(".log").removesuffix(".full") if len(rest) > 1 else None
    return record, (rest[0] if rest else None), tag


def point_log(record: Path, point: str, tag: str | None = None, full: bool = False,
              attempt: int | None = None) -> list[str]:
    """`heimdall log RECORD/POINT[/TOOL]` (V202): a point's attempts (when, verdict, why), then each of its tools'
    digests (`full`: their whole logs), the latest attempt's or (`attempt`) an earlier one's from its history/;
    with `tag`, that tool's alone."""
    logs = record / "logs" / point
    rows, unread = read_attempts(record / "points" / point / "attempts.jsonl")
    if not logs.is_dir() and not rows:
        names = sorted(p.name for p in (record / "logs").iterdir() if p.is_dir()) if (record / "logs").is_dir() else []
        raise HeimdallError(f"no point {point} in {record.name}", hint=did_you_mean(point, names) or
                       (f"its points: {', '.join(names[:8])}{' …' if len(names) > 8 else ''}" if names else "it has none"))
    latest = rows[-1]["n"] if rows else None
    folder = logs if attempt is None or attempt == latest else logs / "history" / str(attempt)
    if not folder.is_dir():
        kept = sorted(int(p.name) for p in (logs / "history").iterdir() if p.name.isdigit()) if (logs / "history").is_dir() else []
        raise HeimdallError(f"no logs of attempt {attempt} kept", where=str(folder),
                       hint=f"kept: {', '.join(map(str, kept))}" + (f" and the latest, {latest}" if latest else "") if kept
                       else "a point keeps its latest attempt's logs, and earlier ones' from the next attempt on")
    suffix = ".full.log" if full else ".log"
    if tag is not None:
        path = folder / f"{tag}{suffix}"
        if not path.is_file():
            there = sorted(p.name for p in folder.glob(f"*{suffix}") if full or not p.name.endswith(".full.log"))
            raise HeimdallError(f"no {path.name} in {folder}", hint=f"there: {', '.join(there)}" if there else
                           ("--full needs a run with --logs" if full else "nothing was logged there"))
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = [f"{point}: {len(rows)} attempt(s) recorded" + ("" if rows else " (it ran before attempts were recorded)")
           + (f" {unread_note(unread, 'attempts.jsonl')}" if unread else "")
           + (f" {NEWER_LINES}" if newer_lines(rows, ATTEMPT_VERSION) else "")]
    for row in rows:
        out.append(f"  {row.get('n', '?'):>3}  {_local(row.get('finished', '')):16s}  {row.get('verdict', '?'):8s} "
                   f"{cause_text(row)}".rstrip())
    said = sorted(p for p in folder.glob(f"*{suffix}") if full or not p.name.endswith(".full.log"))
    for path in said:
        out += ["", f"── {path.relative_to(record)}", *path.read_text(encoding="utf-8", errors="replace").splitlines()]
    if not said:
        out.append(f"no {'whole logs' if full else 'logs'} kept in {folder.relative_to(record)}"
                   + (" (--logs keeps them)" if full else ""))
    return out


def _json_of(path: Path) -> dict:
    """A record's JSON file as a dict; {} when it is not there or not readable (a claim to check, never a failure)."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def _attempt_rows(record: Path, point: str) -> list[dict]:
    return read_attempts(record / "points" / point / "attempts.jsonl")[0]


def unread_note(count: int, name: str) -> str:
    """What a reader passed over (fileio.read_lines), said: "(2 line(s) of attempts.jsonl not read)"."""
    return f"({count} line(s) of {name} not read)"


def _sigma(rows: list[dict]) -> tuple[list | None, str]:
    """A point's cross section, [σ pb, its error], from what its latest attempt's tools reported (`reported.xsec_pb`, which a
    generator's reader sets); else None and why: a σ read from the products needs a reader of that tool's file."""
    if not rows:
        return None, "no attempt recorded"
    for tag, result in (rows[-1].get("tools") or {}).items():
        found = (result.get("reported") or {}).get("xsec_pb")
        if isinstance(found, list) and found:
            return found, f"reported by {tag}"
    return None, "no tool of the latest attempt reported a cross section"


def show_data(record: Path, point: str | None = None, tag: str | None = None, parts: bool = False) -> dict:
    """`heimdall show RECORD[/POINT[/TOOL]]` (names P2): what a Run, a point or a tool did, read from the record alone
    (points.json, the points' identity.json, provenance.json and attempts.jsonl, and their logs), nothing run or checked.
    The Run's view lists its points; a point's has its identity, seed, tools, σ and products (`parts`: the identity's own
    parts); a tool's is its provenance entry and the end of its log."""
    rel = str(record.relative_to(records_root()))
    table = _json_of(record / "points.json")
    labels = read_labels(record) or {}
    if point is None:
        found = {}
        for entry in table.get("points") or []:
            rows = _attempt_rows(record, entry.get("name", ""))
            found[entry["name"]] = {"state": entry.get("state", "?"), "attempts": len(rows),
                                    "events": None, "seed": entry.get("seed")}
        if not table:
            for folder in sorted((record / "logs").iterdir()) if (record / "logs").is_dir() else []:
                if folder.is_dir():
                    rows = _attempt_rows(record, folder.name)
                    found[folder.name] = {"state": rows[-1].get("verdict", "?") if rows else "?", "attempts": len(rows),
                                          "events": None, "seed": None}
        consts = table.get("constants") or {}
        return {"view": "run", "record": rel, "mark": labels.get("mark") or "",
                "labels": {k: v for k, v in labels.items() if k != "mark" and v},
                "errand": table.get("run"), "configuration": table.get("configuration"), "config_file": unportable(str(table["config_file"])) if table.get("config_file") else None,
                "events": consts.get("events"), "threads": consts.get("threads"), "seeds": consts.get("seeds"),
                "parallelism": consts.get("parallelism"), "points": found,
                "results": str(results_root() / Path(rel)), "records": str(record)}
    entry = next((e for e in table.get("points") or [] if e.get("name") == point), {})
    rows, unread = read_attempts(record / "points" / point / "attempts.jsonl")
    if not entry and not rows and not (record / "points" / point).is_dir():
        names = sorted(e["name"] for e in table.get("points") or [])
        raise HeimdallError(f"no point {point} in {record.name}", hint=did_you_mean(point, names) or
                       (f"its points: {', '.join(names[:8])}{' …' if len(names) > 8 else ''}" if names else "it has none"))
    ident = _json_of(record / "points" / point / "identity.json")
    prov = _json_of(record / "points" / point / "provenance.json")
    if tag is not None:
        mine = next((t for t in prov.get("tools") or [] if t.get("tag") == tag), None)
        logfile = record / "logs" / point / f"{tag}.log"
        if mine is None and not logfile.is_file():
            there = [t.get("tag") for t in prov.get("tools") or []]
            raise HeimdallError(f"no tool {tag} in {rel}/{point}", hint=did_you_mean(tag, there) or
                           (f"its tools: {', '.join(there)}" if there else "it recorded no tools"))
        tail = logfile.read_text(encoding="utf-8", errors="replace").splitlines()[-20:] if logfile.is_file() else []
        return {"view": "tool", "record": rel, "point": point, "tag": tag, "provenance": mine, "log_tail": tail}
    sigma, why = _sigma(rows)
    last = rows[-1] if rows else {}
    out = {"view": "point", "record": rel, "point": point, "state": entry.get("state") or last.get("verdict") or "?",
           "identity": prov.get("identity") or entry.get("identity"), "seed": prov.get("seed", entry.get("seed")),
           "events": prov.get("events"), "threads": prov.get("threads"),
           "values": {k: v.get("tag") or v.get("value") for k, v in (prov.get("values") or {}).items()},
           "unread": unread, "newer": newer_lines(rows, ATTEMPT_VERSION), "attempts": [{"n": r.get("n"), "finished": r.get("finished", ""), "verdict": r.get("verdict"),
                         "cause": cause_text(r)} for r in rows],
           "tools": [{"tag": t.get("tag"), "tool": t.get("tool"), "version": t.get("version"),
                      "exit": (t.get("result") or {}).get("exit"), "seconds": (t.get("result") or {}).get("seconds")}
                     for t in prov.get("tools") or []],
           "sigma_pb": sigma, "sigma_note": why,
           "products": sorted(entry.get("products") or {}),
           "provenance": {k: prov.get(k) for k in ("host", "user", "started", "finished", "git", "work") if k in prov},
           "log_tail": []}
    if parts:
        out["parts"] = ident
    logs = record / "logs" / point
    for path in sorted(logs.glob("*.log")) if logs.is_dir() else []:
        if not path.name.endswith(".full.log"):
            out["log_tail"].append({"log": path.name, "lines": path.read_text(encoding="utf-8", errors="replace").splitlines()[-5:]})
    return out


def show_lines(data: dict) -> list[str]:
    """show_data's view as the plain text `heimdall show` prints."""
    rel = data["record"]
    if data["view"] == "run":
        head = f"{rel}" + (f"  [{data['mark']}]" if data["mark"] else "")
        out = [head]
        out += [f"  {k} = {v}" for k, v in data["labels"].items()]
        out.append(f"  errand {data['errand'] or '–'} · configuration {data['configuration'] or '–'}"
                   + (f" · {data['config_file']}" if data["config_file"] else ""))
        out.append(f"  events {data['events'] if data['events'] is not None else '–'} · threads {data['threads'] if data['threads'] is not None else '–'}"
                   f" · seeds {data['seeds'] or '–'} · parallelism {data['parallelism'] if data['parallelism'] is not None else '–'}")
        counts = ", ".join(f"{n} {s}" for s in STATES if (n := sum(1 for p in data["points"].values() if p["state"] == s)))
        out.append(f"  {len(data['points'])} point(s)" + (f": {counts}" if counts else ""))
        width = max([8] + [len(n) for n in data["points"]])
        for name, p in data["points"].items():
            out.append(f"    {name:{width}s}  {p['state']:10s} {p['attempts']} attempt(s)")
        out += [f"  records {data['records']}", f"  results {data['results']}"]
        return out
    if data["view"] == "tool":
        mine = data["provenance"] or {}
        out = [f"{rel}/{data['point']}/{data['tag']}"]
        for key in ("tool", "version", "exe", "exe_sha256", "ran"):
            if key in mine:
                out.append(f"  {key} = {mine[key]}")
        res = mine.get("result") or {}
        if res:
            out.append(f"  exit {res.get('exit')} in {res.get('seconds')} s" + (f" · {res['note']}" if res.get("note") else ""))
        if mine.get("argv"):
            out.append("  argv: " + " ".join(mine["argv"]))
        if data["log_tail"]:
            out += ["", f"── last {len(data['log_tail'])} line(s) of logs/{data['point']}/{data['tag']}.log", *data["log_tail"]]
        else:
            out.append("  no log kept")
        return out
    out = [f"{rel}/{data['point']}: {data['state']}"]
    out.append(f"  identity {(data['identity'] or '–')[:12]} · seed {data['seed'] if data['seed'] is not None else '–'}"
               f" · events {data['events'] if data['events'] is not None else '–'} · threads {data['threads'] if data['threads'] is not None else '–'}")
    if data["values"]:
        out.append("  " + " · ".join(f"{k} {v}" for k, v in data["values"].items()))
    if data["sigma_pb"]:
        sig = data["sigma_pb"]
        out.append(f"  σ = {sig[0]:.6g}" + (f" ± {sig[1]:.3g}" if len(sig) > 1 else "") + f" pb ({data['sigma_note']})")
    else:
        out.append(f"  σ = – ({data['sigma_note']})")
    for t in data["tools"]:
        version = str(t.get("version") or "")
        out.append(f"  tool {t['tag']}" + (f" ({version if version.startswith(t['tool']) else t['tool'] + ' ' + version})" if version else f" ({t['tool']})")
                   + f": exit {t['exit']} in {t['seconds']} s")
    out.append(f"  products: {', '.join(data['products'])}" if data["products"] else "  products: none recorded")
    if data.get("unread"):
        out.append(f"  {unread_note(data['unread'], 'attempts.jsonl')}")
    if data.get("newer"):
        out.append(f"  {NEWER_LINES}")
    for a in data["attempts"]:
        out.append(f"  attempt {a['n']:>3}  {_local(a['finished']):16s}  {a['verdict'] or '?':8s} {a['cause']}".rstrip())
    prov = data["provenance"]
    if prov:
        out.append(f"  ran on {prov.get('host', '?')} as {prov.get('user', '?')}, {prov.get('started', '?')} → {prov.get('finished', '?')}")
    if data.get("parts"):
        out += ["", "── identity parts", *json.dumps(data["parts"], indent=1, sort_keys=True).splitlines()]
    for log in data["log_tail"]:
        out += ["", f"── {log['log']} (end)", *log["lines"]]
    return out


def status(planned: list, running: dict[str, list[str]]) -> list[str]:
    """Per configuration, its counts by state, its constants (V200: events, threads, seeds, tools), then a line
    per point: its state, when it finished, its results' size, and why a failed or stopped one ended."""
    lines = []
    for p in planned:
        stages = [*([p.pre] if p.pre and p.configuration.library != "existing_only" else []), *p.every, *p.combined, *([p.post] if p.post else [])]
        found = [state_of(s) for s in stages]
        states = [state for state, _ in found]
        live = p.configuration.key in running.get(str(p.errand.path), [])
        counts = ", ".join(f"{states.count(s)} {s}" for s in STATES if states.count(s)) + shards_said(p.every)
        mark = run_mark(tools_point.run_folders(p.errand, p.configuration).record)        # V223
        lines.append(f"{config_imports.run_name(p.errand, p.configuration)} · {p.configuration.key}{f' [{mark}]' if mark else ''} "
                     f"({tools_point.run_dir(p.errand, p.configuration)}): {counts}" + ("   [running]" if live else ""))
        lines += constants_lines(constants(p.every, p.errand, p.configuration, machine=False))
        width = max([24] + [len(s.point.name) for s in stages])        # the states in one column
        for row in _stage_rows(stages, found):
            lines.append(f"  {row['point']:{width}s} {row['state']:10s} {row['when']:16s} {row['size']:>9s}  {row['why']}".rstrip())
    return lines


def shards_said(points: list) -> str:
    """The shards counted within their points (design 22 P5): `; 12 points (48 shards): 30 shards done`; "" with none."""
    shards = [s for plan in points for s in getattr(plan, "shards", None) or ()]
    if not shards:
        return ""
    done = sum(state_of(s)[0] == "complete" for s in shards)
    spares = sum(len(plan.shards) - plan.quorum for plan in points if getattr(plan, "quorum", 0))      # V596
    return f"; {len(points)} points ({len(shards)} shards{f', {spares} spare' if spares else ''}): {done} shards done"


def _stage_rows(stages: list, found: list) -> list[dict]:
    """A row a stage of a configuration: its point, its state, when (finished, or who holds it), its results' size,
    why a failed or stopped one ended."""
    rows = []
    for stage, (state, last) in zip(stages, found):
        when, why = "", ""
        provenance = provenance_file(stage)
        if state == "complete" and provenance.exists():
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(provenance.stat().st_mtime))
        elif state == "running" and (who := holder(stage)):
            when = f"({held_by(who)})"
        elif state in ("failed", "stopped") and last:
            when, why = _local(last.get("finished", "")), cause_text(last)
        elif state == "absent":                         # library = "existing_only": never run
            why = stage.absent
        rows.append({"point": stage.point.name, "state": state, "when": when,
                     "size": human_size(disk_size(stage.res)) if stage.res.exists() else "", "why": why})
    return rows


#: `heimdall status --json`'s keys: a row a stage of each configuration (its pre stage, points, combined groups, post).
STATUS_COLUMNS = [("config", "config"), ("configuration", "configuration"), ("run", "run"), ("mark", "mark"),
                  ("running", "running"), ("point", "point"), ("state", "state"), ("when", "when"), ("size", "size"),
                  ("why", "why")]


def status_rows(planned: list, running: dict[str, list[str]]) -> list[dict]:
    """`heimdall status --json`: status's lines as rows, a row a stage, each naming its configuration and Run."""
    rows = []
    for p in planned:
        stages = [*([p.pre] if p.pre and p.configuration.library != "existing_only" else []), *p.every, *p.combined, *([p.post] if p.post else [])]
        folder = tools_point.run_folders(p.errand, p.configuration).record
        named = {"config": str(p.errand.path), "configuration": p.configuration.key,
                 "run": str(tools_point.run_dir(p.errand, p.configuration)), "mark": run_mark(folder),
                 "running": p.configuration.key in running.get(str(p.errand.path), [])}
        rows += [{**named, **row} for row in _stage_rows(stages, [state_of(s) for s in stages])]
    return rows


#: A point's states, in the order `heimdall status` counts them.
STATES = ("complete", "stale", "running", "failed", "stopped", "incomplete", "to run", "absent")


def _local(stamp: str) -> str:
    """An attempt's time (ISO, UTC) as local "YYYY-mm-dd HH:MM"; as given when it is not one."""
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(fileio.epoch(stamp)))
    except (TypeError, ValueError):
        return str(stamp)
