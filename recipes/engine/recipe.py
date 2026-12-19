"""recipes/engine/recipe.py — one job: what a recipe resolves to on this host. Its releases (`default`, `[releases."<v>"]`),
its `[[when]]` blocks (os, arch, release, compiler, has), its patches, and the files its digest holds (round 58,
doc:recipe-format). build_stack.py lays the layers; this turns the laid recipe into the one that is built.

Standard library only, as build_stack.py.
"""

from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent                 # recipes/engine/
RECIPES = HERE.parent
REPO = RECIPES.parent
#: Where a recipe's own patches are, by name: recipes/packages/<name>/ (a path starting "recipes/" is the repo's).
PACKAGES = RECIPES / "packages"
#: What a [[when]] block may test; anything else in it is what it sets (and `why`, a note).
CONDITIONS = ("os", "arch", "release", "compiler", "has")
OSES, ARCHES = ("linux", "mac"), ("x86_64", "arm64")
STATUSES = ("proven", "new", "broken")
#: A recipe's command words naming one of Heimdall's helper scripts: hashed into its digest.
HELPER = re.compile(r"\{repo\}/(recipes/[\w./-]+\.(?:py|sh))")
#: A file a helper names under recipes/packages/ (madgraph.py's patch): what the helper reads, so hashed with it.
NAMED = re.compile(r"packages/[\w.-]+/[\w.-]+\.(?:patch|py|sh|txt)")


class Refused(Exception):
    """A recipe that cannot resolve: build_stack.py dies with its message."""


def arch_of(machine: str) -> str:
    """uname's machine as a condition reads it: aarch64 and arm64 are arm64."""
    return {"aarch64": "arm64", "amd64": "x86_64", "AMD64": "x86_64"}.get(machine, machine)


def key(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def pick(name: str, asked: str, listed: list[str], trying: bool) -> tuple[str, str, str]:
    """The listed release to take for `asked`: (release taken, the table's release, a note). Listed: itself. A prefix
    of listed ones ("6.42"): the newest. Else refused, naming the nearest (the newest not past it, else the oldest);
    with --try it is taken on the nearest's table."""
    if asked in listed:
        return asked, asked, ""
    starts = [r for r in listed if r.startswith(asked) and (len(r) == len(asked) or not r[len(asked)].isdigit())]
    if starts:
        best = max(starts, key=key)
        return best, best, f"{name}={asked}: the newest listed release it matches, {best}"
    below = [r for r in listed if key(r) <= key(asked)]
    nearest = max(below, key=key) if below else min(listed, key=key)
    if trying:
        return asked, nearest, f"{name} {asked} is not listed: built on {nearest}'s recipe, as new (--try)"
    raise Refused(f"{name} {asked} is not a listed release (listed: {', '.join(listed)}); the nearest is {nearest}: "
                  f"{name}.release={nearest}, or --try to build {asked} on {nearest}'s recipe")


def take_release(name: str, p: dict, lay, trying: bool = False) -> dict:
    """The release a recipe builds: a layer's `release`, else its `default`; its [releases."<v>"] table laid over it.
    Returns what --list and the installer say of it: {"status", "listed", "note", "why"}."""
    releases, default = p.pop("releases", None), p.pop("default", None)
    said = {"status": p.get("status", ""), "listed": [], "note": "", "why": ""}
    if releases is None:
        if default is not None and "release" not in p:
            p["release"] = default
        return said
    if not isinstance(releases, dict) or not all(isinstance(t, dict) for t in releases.values()):
        raise Refused(f"[packages.{name}].releases is a table of tables ([releases.\"<version>\"])")
    listed = sorted(releases, key=key)
    asked = str(p.get("release") or default or "")
    if not asked:
        raise Refused(f"[packages.{name}] lists releases but names no default")
    taken, table_of, note = pick(name, asked, listed, trying)
    table = dict(releases[table_of])
    status = table.pop("status", "proven")
    why = table.pop("why", "")
    if status not in STATUSES:
        raise Refused(f"[packages.{name}.releases.\"{table_of}\"].status is {', '.join(STATUSES)}")
    if taken != table_of:                                         # --try: another release on this table
        status = "new"
        table.pop("sha256", None)
    if status == "broken" and not trying:
        raise Refused(f"{name} {taken} is marked broken: {why or 'its recipe says so'} (--try builds it anyway)")
    lay(p, table, f"[packages.{name}.releases.\"{table_of}\"]")
    p["release"] = taken
    p["status"] = status
    said.update(status=status, listed=listed, note=note, why=why)
    return said


def holds(block: dict, host: dict, release: str, version_ok) -> bool:
    """A [[when]] block's conditions (but `has`, which the build decides) all hold on this host."""
    for cond in CONDITIONS:
        if cond not in block or cond == "has":
            continue
        want = block[cond]
        if cond == "os" and want != host["os"]:
            return False
        if cond == "arch" and arch_of(want) != host["arch"]:
            return False
        if cond == "release" and not version_ok(release, want):
            return False
        if cond == "compiler":
            family, _, spec = want.strip().partition(" ")
            if family != host.get("compiler", "") or not version_ok(host.get("compiler_version", ""), spec.strip()):
                return False
    return True


def adds(sets: dict) -> str:
    """What a laid block sets, in a few words, for the installer's summary: its patches by name, its arguments,
    the variables and other keys it changes."""
    out = []
    for key in ("patch", "patches"):
        if sets.get(key):
            out += [Path(str(f)).name for f in ([sets[key]] if key == "patch" else sets[key])]
    for key in ("args", "extra"):
        out += [str(w) for w in sets.get(key, [])]
    if sets.get("env"):
        out.append("env " + " ".join(sorted(sets["env"])))
    out += [k for k in sets if k not in ("patch", "patches", "args", "extra", "env", "replace")]
    return " ".join(out)


def apply_when(name: str, p: dict, host: dict, lay, version_ok, fields: set[str], added: list | None = None) -> list[str]:
    """Each [[when]] block of the recipe, in order: one whose conditions hold is laid over it as a layer is. A `has`
    block sets args or extra only, and becomes an `optional` entry (the build adds it when that package is there).
    Returns the blocks laid, as `when os=mac`, for --list; `added`, when given, gets what each sets (adds())."""
    laid = []
    for i, block in enumerate(p.pop("when", [])):
        where = f"[packages.{name}] when #{i + 1}"
        if not isinstance(block, dict):
            raise Refused(f"{where}: a [[when]] block is a table")
        if unknown := sorted(set(block) - set(CONDITIONS) - fields - {"why", "replace"}):
            raise Refused(f"{where}: no key {', '.join(unknown)} (a condition: {', '.join(CONDITIONS)}; or a recipe's key)")
        if "os" in block and block["os"] not in OSES:
            raise Refused(f"{where}: os is {' or '.join(OSES)}")
        if "arch" in block and arch_of(block["arch"]) not in ARCHES:
            raise Refused(f"{where}: arch is {' or '.join(ARCHES)}")
        sets = {k: v for k, v in block.items() if k not in CONDITIONS and k != "why"}
        if "has" in block:
            if set(sets) - {"args", "extra"}:
                raise Refused(f"{where}: a `has` block sets args or extra only (it is decided when the build runs)")
            if any(c in block for c in CONDITIONS if c != "has") and not holds(block, host, str(p.get("release", "")), version_ok):
                continue
            entry = p.setdefault("optional", {}).setdefault(block["has"], [])
            entry += [*sets.get("args", []), *sets.get("extra", [])]
            continue
        if not holds(block, host, str(p.get("release", "")), version_ok):
            continue
        lay(p, sets, where)
        laid.append("when " + " ".join(f"{c}={block[c]}" for c in CONDITIONS if c in block))
        if added is not None:
            added.append(adds(sets))
    return laid


def patch_paths(name: str, p: dict) -> list[Path]:
    """The patches a recipe applies, in order: its `patch` (one; "" none), then `patches`. A path starting
    "recipes/" is from the repo's root (and so is one with a folder in it); a bare name is the recipe's own,
    recipes/packages/<name>/<file>."""
    out = []
    for entry in ([p["patch"]] if p.get("patch") else []) + list(p.get("patches", [])):
        entry = str(entry)
        out.append(REPO / entry if "/" in entry else PACKAGES / name / entry)
    return out


def helpers(p: dict) -> list[Path]:
    """Heimdall's helper scripts a recipe's commands run ({repo}/recipes/…py or .sh), and the files each names under
    recipes/packages/: what its build reads besides the recipe."""
    words = []
    for field in ("pre", "post", "args", "extra"):
        value = p.get(field, [])
        words += [value] if isinstance(value, str) else [str(v) for v in value]
    scripts = {REPO / m for text in words for m in HELPER.findall(text)}
    named = {RECIPES / m for f in scripts if f.is_file()
             for m in NAMED.findall(f.read_text(encoding="utf-8", errors="replace"))}
    return sorted(scripts | named)


#: The compilers a build gets without a base's activation: the {cc}, {cxx} and {fc} placeholders' defaults.
COMPILERS = {"cc": "cc", "cxx": "c++", "fc": "gfortran"}
ACTIVATED = re.compile(r'"(CC|CXX|FC),([^"]+)"')


def compilers(env: Path | None) -> dict[str, str]:
    """{cc}, {cxx}, {fc}: what the base's conda activation (etc/conda/activate.d/) names CC, CXX and FC, so a recipe
    never writes a compiler's triple; without a base, cc, c++ and gfortran."""
    found = dict(COMPILERS)
    folder = env / "etc" / "conda" / "activate.d" if env else None
    if folder and folder.is_dir():
        seen = set()
        for script in sorted(folder.glob("*.sh")):
            for var, value in ACTIVATED.findall(script.read_text(encoding="utf-8", errors="replace")):
                if var not in seen:
                    seen.add(var)
                    found[var.lower()] = value.replace("${CONDA_PREFIX}", str(env)).replace("$CONDA_PREFIX", str(env))
    return found
