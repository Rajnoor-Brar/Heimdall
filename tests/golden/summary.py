"""What tests/fixtures/plans.json records of a planned configuration (round 61 P1a), written once for both sides:
the recorder runs it on today's `runner`, tests/golden/test_plans.py on the new tree. It takes the modules it needs as
arguments and imports neither tree, so a difference between the two sides is the planning's, never the summary's.

A point's summary: its name, identity and seed; `parts`, the sha256 of its identity parts with every binary masked
and the scratch written `{scratch}` (as tests/runner/test_identity_golden.py masks them); each group's steps as
`[tag, argv]`, argv as an identity writes paths (`paths.identity_texts`); and a merged point's shards, quorum and
merge tree. The real identity and seed hash the fixture work's build (its module programs and Rivet plugins, compiled
per scratch folder), so they are compared only when that build is the one they were recorded with (`build_digest`);
`parts` is compared always.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

BINARY = "<binary>"


def masked(value, key: str = "", scratch: str = ""):
    """Identity parts with every binary's hash replaced and the scratch folder written as {scratch}."""
    if isinstance(value, dict):
        return {k: (BINARY if key == "files_sha256" and "/build/" in k else masked(v, k, scratch))
                for k, v in value.items()}
    if isinstance(value, list):
        return [masked(v, key, scratch) for v in value]
    if key == "exe_sha256":
        return BINARY
    if isinstance(value, str) and scratch:
        return value.replace(scratch, "{scratch}")
    return value


def build_digest(work: Path) -> str:
    """The sha256 over every file of the work's build/, by its path inside build/: what an identity hashes of it."""
    digest = hashlib.sha256()
    build = work / "build"
    for path in sorted(build.rglob("*")) if build.is_dir() else ():
        if path.is_file() and not path.is_symlink():
            digest.update(f"{path.relative_to(build).as_posix()}\0".encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _text(texts, scratch: str, seed: int = 0):
    """A path or argument as an identity writes it, the scratch as {scratch} and the point's own seed as {seed} (it
    follows the identity, compared on its own)."""
    exact = re.compile(rf"(?<!\d){seed}(?!\d)") if seed else None

    def write(value):
        text = texts(str(value)).replace(scratch, "{scratch}")
        return exact.sub("{seed}", text) if exact else text
    return write


def point(plan, identity, paths, scratch: str) -> dict:
    """One planned point, stage or merged point."""
    write = _text(paths.identity_texts(), scratch, plan.seed)
    parts = json.loads(json.dumps(identity.identity_parts(plan), sort_keys=True, default=str))
    if plan.shards:                                      # each shard by its name: its own summary holds its parts
        parts["shards"] = [f"<{s.point.name}>" for s in plan.shards]
    out = {
        "name": plan.point.name,
        "identity": plan.identity,
        "seed": plan.seed,
        "parts": hashlib.sha256(json.dumps(masked(parts, scratch=scratch), sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest(),
        "groups": [[[step.tag, [write(a) for a in step.argv]] for step in group] for group in plan.groups],
    }
    if plan.shards:
        out["shards"] = [point(s, identity, paths, scratch) for s in plan.shards]
        out["quorum"] = plan.quorum
        out["tree"] = json.loads(json.dumps(plan.tree, sort_keys=True, default=write))
    return out


def configuration(planned, stages, identity, paths, scratch: str) -> dict:
    """A configuration planned: the stages it runs, its pre and post stages, and its units (each plain or merged
    point, in order)."""
    return {
        "stages": sorted(stages),
        "pre": point(planned.pre, identity, paths, scratch) if planned.pre is not None else None,
        "post": point(planned.post, identity, paths, scratch) if planned.post is not None else None,
        "units": [point(p, identity, paths, scratch) for p in planned.every],
    }


def first_difference(kept, now, at: str = "") -> str:
    """Where two summaries first differ, as `units[3].groups[0][1]: kept … now …`; "" when equal."""
    if isinstance(kept, dict) and isinstance(now, dict):
        for key in sorted(set(kept) | set(now)):
            if key not in kept or key not in now:
                return f"{at}.{key}: {'only now' if key not in kept else 'only recorded'}"
            found = first_difference(kept[key], now[key], f"{at}.{key}" if at else key)
            if found:
                return found
        return ""
    if isinstance(kept, list) and isinstance(now, list):
        for i, (a, b) in enumerate(zip(kept, now)):
            found = first_difference(a, b, f"{at}[{i}]")
            if found:
                return found
        return f"{at}: {len(kept)} recorded, {len(now)} now" if len(kept) != len(now) else ""
    return "" if kept == now else f"{at}: recorded {kept!r}, now {now!r}"


def without_build(summary):
    """A summary without what hashes the work's build: every identity and seed (and the shards' names in a tree,
    which hold none), and the post stage's `parts`, which hold its points' identities. What is compared when the build
    differs from the recorded one."""
    if isinstance(summary, dict):
        return {k: without_build({n: w for n, w in v.items() if n != "parts"} if k == "post" and v else v)
                for k, v in summary.items() if k not in ("identity", "seed")}
    if isinstance(summary, list):
        return [without_build(v) for v in summary]
    return summary


#: The one move the recorded argv is mapped through (round 62 P5d, G14 a under Q2 a): a point's {out} was
#: records/<A>/<E>/<R>/logs/<p>/ and is records/<A>/<E>/<R>/points/<p>/, the folder of its outcome. Identities, seeds
#: and parts are compared unmapped.
MOVED = re.compile(r"(\{scratch\}/records/[^/]+/[^/]+/[^/]+)/logs/")


def moved(value):
    """The recorded argv with each point's {out} where it is now (MOVED); nothing else touched."""
    if isinstance(value, str):
        return MOVED.sub(r"\1/points/", value)
    if isinstance(value, list):
        return [moved(v) for v in value]
    return value


def mapped(kept: dict) -> dict:
    """A recorded configuration with each argv through `moved`."""
    units = []
    for unit in kept.get("units", []):
        unit = dict(unit, groups=moved(unit["groups"]))
        if "shards" in unit:
            unit["shards"] = [dict(s, groups=moved(s["groups"])) for s in unit["shards"]]
        units.append(unit)
    out = dict(kept, units=units)
    for stage in ("pre", "post"):
        if out.get(stage):
            out[stage] = dict(out[stage], groups=moved(out[stage]["groups"])) if "groups" in out[stage] else out[stage]
    return out
