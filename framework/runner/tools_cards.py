"""A card's values and a step's files (rank 2): placeholders expanded and native values looked up, the files' hashes
(`sha256_file`), a tool's executable, and the products merged (`combiner`, `merge_files`)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .config_model import Tool
from .errors import HeimdallError, did_you_mean
from .paths import heimdall_root, placeholders, resolve
from .tools_folders import folders
from .tools_packages import Folder, missing_hint


# ── placeholders ───────────────────────────────────────────────────────────────────────────────

def expand(template: str, context: dict[str, Any], where: str) -> str | list[str]:
    """`{name}` and `{name:arg}` replaced from `context`; `{{`/`}}` are literal braces. A template
    that is exactly one placeholder whose value is a list becomes that list (spliced into argv)."""
    whole = re.fullmatch(r"\{([a-z_]+(?::[^{}]*)?)\}", template)
    if whole and isinstance(_lookup(whole.group(1), context, where), list):
        return [str(v) for v in _lookup(whole.group(1), context, where)]
    out, i = [], 0
    while i < len(template):
        if template.startswith("{{", i):
            out.append("{"); i += 2
        elif template.startswith("}}", i):
            out.append("}"); i += 2
        elif template[i] == "{":
            end = template.index("}", i)
            value = _lookup(template[i + 1:end], context, where)
            out.append(",".join(map(str, value)) if isinstance(value, list) else str(value))
            i = end + 1
        else:
            out.append(template[i]); i += 1
    return "".join(out)


def _lookup(name: str, context: dict, where: str):
    if name in context:
        return context[name]
    head, _, arg = name.partition(":")
    table = context.get(f"{head}:")
    if isinstance(table, dict) and arg in table:
        return table[arg]
    raise HeimdallError(f"unknown placeholder {{{name}}}", where=where,
                   hint=did_you_mean(name, [k for k in context if not k.endswith(":")]))


# ── values in native cards ─────────────────────────────────────────────────────────────────────

def native(value: Any, bools: list[str], fmt: str = "") -> str:
    if fmt:
        return fmt.format(value)
    if isinstance(value, bool):
        return bools[0] if value else bools[1]
    if isinstance(value, float):
        return repr(value)
    return str(value)


_HASHES: dict[tuple, str] = {}


def sha256_file(path: Path) -> str:
    """A file's sha256, once per process for each (path, size, mtime): a plan hashes every binary and
    base card of every point, and a sweep has many points with one App_Pythia (V54)."""
    info = Path(path).stat()
    key = (str(path), info.st_size, info.st_mtime_ns)
    if key not in _HASHES:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        _HASHES[key] = digest.hexdigest()
    return _HASHES[key]


def combiner() -> tuple[str, tuple[str, ...]]:
    """The tool folder that merges points (V60: [outputs] combines = ["yoda"], the merge folder), and the
    product suffixes it merges."""
    for name, folder in folders().items():
        if folder.get("outputs", "combines"):
            return name, tuple("." + s for s in folder.get("outputs", "combines"))
    raise HeimdallError("no tool folder says [outputs] combines: nothing can merge the points")


def merge_files(sources: list[Path], target: Path) -> Path:
    """`sources` merged into `target` by the combine folder's own command, its options at their defaults,
    outside any point (V82: a merged figure); written beside the target and moved into place."""
    name, _ = combiner()
    folder = folders()[name]
    partial = target.with_name(target.stem + ".partial" + target.suffix)
    context: dict[str, Any] = {**placeholders(), "inputs": [str(s) for s in sources], "output": str(target),
                               "partial:": {"output": str(partial)}}
    context["exe"] = str(executable_of(Tool(tag=name, uses=name), folder, ""))
    for key, rule in folder.spec.get("options", {}).items():
        if rule.get("kind") == "flag":
            context[key] = [rule["flag"]] if rule.get("default", False) else []
        else:
            default = rule.get("default", [] if rule.get("kind") == "list" else "")
            context[key] = [str(v) for v in default] if isinstance(default, list) else str(default)
    argv: list[str] = []
    for template in folder.get("command", "argv", ["{exe}"]):
        piece = expand(template, context, f"{name}/tool.toml [command].argv")
        if isinstance(piece, list):
            argv.extend(piece)
        elif piece != "":
            argv.append(piece)
    env = {**os.environ, **{k: expand(v, context, f"{name}/tool.toml [command].env")
                            for k, v in folder.get("command", "env", {}).items()}}
    target.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(argv, capture_output=True, text=True, env=env, encoding="utf-8")
    if done.returncode != 0 or not partial.exists():
        raise HeimdallError(f"merging {len(sources)} files failed: {(done.stderr or done.stdout).strip()[-300:]}",
                       where=str(target), hint=" ".join(argv)[:300])
    partial.replace(target)
    return target


def executable_of(tool, folder: Folder, assignment: str) -> Path:
    """A folder's executable (`{heimdall}`/`{work}` expanded, else PATH), or a custom table's (doc:paths): bare →
    build/<A>/<E>, which must exist; `path:<command>` → that command on PATH, asked for by
    name. A bare name never falls back to PATH (V54): a missing build would run a system binary."""
    if tool.executable:
        where = f"[tools.{tool.tag}].executable"
        if tool.executable.startswith("path:"):
            command = tool.executable[len("path:"):]
            found = shutil.which(command)
            if not found:
                raise HeimdallError(f"'{command}' is not a command on PATH", where=where, hint="gjallarhorn first")
            return Path(found)
        candidate = resolve(tool.executable, "executable", assignment=assignment, where=where)
        if candidate.exists():
            return candidate
        on_path = "/" not in tool.executable and shutil.which(tool.executable)
        raise HeimdallError(f"executable '{tool.executable}' is not built: {candidate}", where=where,
                       hint=(f"for the command on PATH write executable = \"path:{tool.executable}\"" if on_path
                             else f"build it (make modules/{assignment}/{Path(tool.executable).stem}.cc → .exe)"))
    template = folder.get("tool", "executable")
    if not template:
        raise HeimdallError(f"[tools.{tool.tag}] needs executable = \"...\"", where=f"[tools.{tool.tag}]")
    text = expand(template, placeholders(), f"{folder.name}/tool.toml")
    if "/" in text:
        path = Path(text)
        if not path.exists():
            rel = path.relative_to(heimdall_root()) if path.is_relative_to(heimdall_root()) else path
            raise HeimdallError(f"{rel} is not built", where=f"tool '{folder.name}'",
                           hint="heimdall utils build --framework" if path.is_relative_to(heimdall_root()) else "heimdall utils build")
        return path
    found = shutil.which(text)
    if not found:
        raise HeimdallError(f"'{text}' is not on PATH", where=f"tool '{folder.name}'", hint=missing_hint(folder))
    return Path(found)
