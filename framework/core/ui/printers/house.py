"""`heimdall show`, `show` and `log`'s printers (rank 8, round 64 P10a): today's `runner/house_status.py`, its
`status`, `show_data` and `show_lines`, `log_target` and their helpers, copied (`COPIED.toml`, split) over the new
records. Changed from today's: a point's attempts are its tries in the Run's `work.db` (`core.watcher.record`), not
an `attempts.jsonl`; a point's and a tool's log are its logstream's lines (`logs/<attempt>/points/<p>/`), not
`logs/<point>/<tool>.log`; and where the new records hold more (a point's tries and requeues, which launch), it is
said after today's lines. Round 65 P10d3: `wants_colour` too, the listings' (`heimdall tools`)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from core.errand import config_imports
from core.primitives import fileio
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import disk_size, human_size, records_root, results_root, unportable
from core.tools import tools_point
from core.tools.record import cause_text, constants, constants_lines, held_by, holder, provenance_file, state_of
from core.tools.record_snapshot import read_labels, run_mark
from core.tools.targets import log_target  # noqa: F401  (show and log read it here)
from core.ui import formatting as fmt
from core.watcher import record as recorded


def _json_of(path: Path) -> dict:
    """A record's JSON file as a dict; {} when it is not there or not readable (a claim to check, never a failure)."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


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
        found, tries = {}, recorded.tries_of(record)
        for entry in table.get("points") or []:
            rows = recorded.attempts(record, entry.get("name", ""))
            found[entry["name"]] = {"state": entry.get("state", "?"), "attempts": len(rows),
                                    "events": None, "seed": entry.get("seed"), "tries": tries.get(entry["name"])}
        if not table:                                     # no points.json yet: the points the work.db holds
            for name in tries:
                rows = recorded.attempts(record, name)
                found[name] = {"state": rows[-1].get("verdict", "?") if rows else "?", "attempts": len(rows),
                               "events": None, "seed": None, "tries": tries[name]}
        consts = table.get("constants") or {}
        return {"view": "run", "record": rel, "mark": labels.get("mark") or "",
                "labels": {k: v for k, v in labels.items() if k != "mark" and v},
                "errand": table.get("run"), "configuration": table.get("configuration"), "config_file": unportable(str(table["config_file"])) if table.get("config_file") else None,
                "events": consts.get("events"), "threads": consts.get("threads"), "seeds": consts.get("seeds"),
                "points": found,
                "results": str(results_root() / Path(rel)), "records": str(record)}
    entry = next((e for e in table.get("points") or [] if e.get("name") == point), {})
    rows, unread = recorded.attempts(record, point), 0
    if not entry and not rows and not (record / "points" / point).is_dir():
        names = sorted(e["name"] for e in table.get("points") or [])
        raise HeimdallError(f"no point {point} in {record.name}", hint=did_you_mean(point, names) or
                       (f"its points: {', '.join(names[:8])}{' …' if len(names) > 8 else ''}" if names else "it has none"))
    ident = _json_of(record / "points" / point / "identity.json")
    prov = _json_of(record / "points" / point / "provenance.json")
    if tag is not None:
        mine = next((t for t in prov.get("tools") or [] if t.get("tag") == tag), None)
        lines = recorded.tool_lines(record, point, tag)
        if mine is None and not lines:
            there = [t.get("tag") for t in prov.get("tools") or []]
            raise HeimdallError(f"no tool {tag} in {rel}/{point}", hint=did_you_mean(tag, there) or
                           (f"its tools: {', '.join(there)}" if there else "it recorded no tools"))
        tail = lines[-20:]
        return {"view": "tool", "record": rel, "point": point, "tag": tag, "provenance": mine, "log_tail": tail}
    sigma, why = _sigma([{"tools": {t.get("tag"): t.get("result") or {} for t in prov.get("tools") or []}}]
                        if prov.get("tools") else rows)         # the provenance's tools keep what each reported
    last = rows[-1] if rows else {}
    out = {"view": "point", "record": rel, "point": point, "state": entry.get("state") or last.get("verdict") or "?",
           "identity": prov.get("identity") or entry.get("identity"), "seed": prov.get("seed", entry.get("seed")),
           "events": prov.get("events"), "threads": prov.get("threads"),
           "values": {k: v.get("tag") or v.get("value") for k, v in (prov.get("values") or {}).items()},
           "unread": unread, "attempts": [{"n": r.get("n"), "finished": r.get("finished", ""), "verdict": r.get("verdict"),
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
    if (said := recorded.tool_lines(record, point)):            # its logstream's last lines, its tools' together
        out["log_tail"].append({"log": f"logs/{recorded.last_attempt(record):03d}/points/{point}", "lines": said[-5:]})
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
                   f" · seeds {data['seeds'] or '–'}")
        counts = ", ".join(f"{n} {s}" for s in STATES if (n := sum(1 for p in data["points"].values() if p["state"] == s)))
        out.append(f"  {len(data['points'])} point(s)" + (f": {counts}" if counts else ""))
        width = max([8] + [len(n) for n in data["points"]])
        for name, p in data["points"].items():
            out.append(f"    {name:{width}s}  {p['state']:10s} {p['attempts']} attempt(s)")
        out += [f"  records {data['records']}", f"  results {data['results']}"]
        tried = [f"{name} {p['tries'][0]} ({p['tries'][1]})" for name, p in data["points"].items() if p.get("tries")]
        if tried:                                       # the new records' more: each point's tries (requeues)
            out.append(f"  tries (requeues): {', '.join(tried)}")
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
            out += ["", f"── last {len(data['log_tail'])} line(s) of {data['tag']} in its point's logstream", *data["log_tail"]]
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


def _state(stage, record: Path) -> tuple[str, dict | None]:
    """`record.state_of`, with a point's last try in the Run's work.db when no attempts.jsonl says it failed."""
    state, last = state_of(stage)
    if state in ("incomplete", "to run") and (tried := recorded.attempts(record, stage.point.name)) \
            and tried[-1]["verdict"] in ("failed", "stopped"):
        return tried[-1]["verdict"], tried[-1]
    return state, last


def _stages_of(p) -> list:
    """What a plan runs that has a record, in order: its pre stage, points, combined groups and post stage."""
    return [*([p.pre] if p.pre and p.configuration.library != "existing_only" else []), *p.every, *p.combined, *([p.post] if p.post else [])]


def counted_row(p, running: set[Path]) -> dict:
    """A planned configuration as one row: its Run, mark, points, and what it runs by state (STATES' order)."""
    record = tools_point.run_folders(p.errand, p.configuration).record
    states = [_state(s, record)[0] for s in _stages_of(p)]
    return {"points": len(p.every), "run": str(tools_point.run_dir(p.errand, p.configuration)), "mark": run_mark(record),
            "running": record.resolve() in running, "states": {s: states.count(s) for s in STATES if states.count(s)}}


def status(planned: list, running: set[Path], each: bool = True) -> list[str]:
    """Per configuration, its counts by state, its constants (V200: events, threads, seeds, tools), then, with `each`,
    a line per point: its state, when it finished, its results' size, and why a failed or stopped one ended.
    `running`: the record folders of the live Runs."""
    lines = []
    for p in planned:
        stages = _stages_of(p)
        record = tools_point.run_folders(p.errand, p.configuration).record
        found = [_state(s, record) for s in stages]
        states = [state for state, _ in found]
        live = record.resolve() in running
        counts = ", ".join(f"{states.count(s)} {s}" for s in STATES if states.count(s)) + shards_said(p.every)
        mark = run_mark(tools_point.run_folders(p.errand, p.configuration).record)        # V223
        lines.append(f"{config_imports.run_name(p.errand, p.configuration)} · {p.configuration.key}{f' [{mark}]' if mark else ''} "
                     f"({tools_point.run_dir(p.errand, p.configuration)}): {counts}" + ("   [running]" if live else ""))
        lines += constants_lines(constants(p.every, p.errand, p.configuration, machine=False))
        if not each:
            continue
        width = max([24] + [len(s.point.name) for s in stages])        # the states in one column
        for row in _stage_rows(stages, found):
            lines.append(f"  {row['point']:{width}s} {row['state']:10s} {row['when']:16s} {row['size']:>9s}  {row['why']}".rstrip())
    return lines


def shards_said(points: list) -> str:
    """The shards counted within their points (design 22 P5): `; 12 points (48 shards): 30 shards done`; "" with none."""
    shards = [s for plan in points for s in getattr(plan, "shards", None) or ()]
    if not shards:
        return ""
    states = {id(s): state_of(s)[0] for s in shards}
    done = sum(state == "complete" for state in states.values())
    spares = waiting = 0
    for plan in points:
        if quorum := getattr(plan, "quorum", 0):       # V596
            spares += len(plan.shards) - quorum
            mine = [states[id(s)] for s in plan.shards]
            needed = max(quorum - mine.count("complete") - mine.count("running"), 0)     # still to start
            waiting += max(mine.count("to run") - needed, 0) if mine.count("complete") < quorum else 0
    said = f", {fmt.spares(spares)}" if spares else ""
    said += (", waiting" if waiting == spares else f", {waiting} waiting") if waiting else ""
    return f"; {len(points)} points ({len(shards)} shards{said}): {done} shards done"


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


#: `heimdall show <A>/<E> --each --json`'s keys: a row a stage of each configuration (its pre stage, points, combined groups, post).
STATUS_COLUMNS = [("config", "config"), ("configuration", "configuration"), ("run", "run"), ("mark", "mark"),
                  ("running", "running"), ("point", "point"), ("state", "state"), ("when", "when"), ("size", "size"),
                  ("why", "why")]


def status_rows(planned: list, running: set[Path]) -> list[dict]:
    """`heimdall show --each --json`: status's lines as rows, a row a stage, each naming its configuration and Run."""
    rows = []
    for p in planned:
        stages = _stages_of(p)
        folder = tools_point.run_folders(p.errand, p.configuration).record
        named = {"config": str(p.errand.path), "configuration": p.configuration.key,
                 "run": str(tools_point.run_dir(p.errand, p.configuration)), "mark": run_mark(folder),
                 "running": folder.resolve() in running}
        rows += [{**named, **row} for row in _stage_rows(stages, [_state(s, folder) for s in stages])]
    return rows


#: A point's states, in the order `heimdall show` counts them.
STATES = ("complete", "stale", "running", "failed", "stopped", "incomplete", "to run", "absent")


def _local(stamp: str) -> str:
    """An attempt's time (ISO, UTC) as local "YYYY-mm-dd HH:MM"; as given when it is not one."""
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(fileio.epoch(stamp)))
    except (TypeError, ValueError):
        return str(stamp)


def wants_colour(stream, plain: bool = False) -> bool:
    """Colour for a listing: a terminal, not asked for plain, no NO_COLOR (set and not empty) and no dumb TERM."""
    return bool(getattr(stream, "isatty", lambda: False)()) and not plain and not os.environ.get("NO_COLOR") \
        and os.environ.get("TERM") != "dumb"
