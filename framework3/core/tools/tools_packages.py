"""A tool folder as data (`Folder`, rank 2) and the packages it runs on: the stack's installed packages and their
versions (`package_states`, `version_of`), the notes its meta gives, and the hint for one that is missing."""

from __future__ import annotations

import functools
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.primitives import plugins
from core.primitives.errors import HeimdallError
from core.primitives.paths import heimdall_root


# ── tool folders ───────────────────────────────────────────────────────────────────────────────

@dataclass
class Folder:
    name: str
    dir: Path
    spec: dict
    origin: str = "shipped"                               # work, machine or shipped: where the nearest is
    chain: tuple = ()                                     # ((origin, dir), …) nearest first: it, then what it extends

    def get(self, section: str, key: str, default: Any = None) -> Any:
        return self.spec.get(section, {}).get(key, default)

    def find(self, file: str) -> Path | None:
        """A file of the folder: the nearest folder's, else the one it extends (render.py, filters.toml …)."""
        return next((d / file for _, d in (self.chain or (("", self.dir),)) if (d / file).is_file()), None)

    @property
    def card_style(self) -> str:
        return self.get("card", "style", "none")

    @property
    def plugin(self):
        """<tool>/render.py, for `[card] style = "render"` (doc:tool-contract): the nearest folder's, or the extended one's."""
        path = self.find("render.py")
        if path is None:
            raise HeimdallError(f'{self.name} has [card] style = "render" but no render.py', where=str(self.dir))
        return plugins.load(path, "render")

    def hook(self, name: str):
        """A function of the folder's render.py, or None (V60): the folder's own code, called by name."""
        if self.find("render.py") is None:
            return None
        return getattr(self.plugin, name, None)

    @property
    def filters(self) -> list[dict]:
        path = self.find("filters.toml")
        return tomllib.loads(path.read_text(encoding="utf-8")).get("rule", []) if path else []


# ── the packages a tool folder runs ([tool] packages) ────────────────────────────────────

@functools.lru_cache(maxsize=1)
def _installed():
    """recipes/engine/build_stack.py's view of the loaded stack (Himinbjorg's, or an isolated toolkit's):
    (the module, its recipes, its placeholders); None when it cannot be read."""
    try:
        bs = plugins.load(heimdall_root() / "recipes" / "engine" / "build_stack.py", "build_stack")
        stack = os.environ.get("HEIMDALL_STACK", "")
        _, settings, packages = bs.options([f"packages=@{stack}"] if stack else [])
        return bs, packages, bs.context(settings)
    except (SystemExit, Exception):                                # build_stack dies with SystemExit
        return None


def package_states(names: list[str]) -> dict[str, str]:
    """How each package is installed: "built 3.0.5", "ready-made 3.0.0" (from conda-forge, in the base),
    "installed" (there, not by the build), "missing", or "unknown" (no such recipe)."""
    view = _installed()
    out = {}
    for name in names:
        if view is None or name not in view[1]:
            out[name] = "unknown"
            continue
        bs, packages, c = view
        now = bs.state(name, packages[name], c)
        version = c.get("version_" + name.replace("-", "_"), "")
        out[name] = ("missing" if not now else f"built {version}".strip() if now.startswith("built") else
                     f"built {version}, its recipe changed since".replace("  ", " ") if now == "changed" else
                     f"ready-made {version}".strip() if now == "ready-made" else now)
    return out


def missing_hint(folder) -> str:
    """What to do about a tool whose program is not there: its packages, and the two ways to get them."""
    named = folder.get("tool", "packages", [])
    states = package_states(named)
    gone = [n for n, s in states.items() if s == "missing"]
    if gone:
        names = " ".join(gone)
        return (f"its package{'s' if len(gone) > 1 else ''} {', '.join(gone)}: not installed: bifrost -b {names} "
                f"(built from the recipe) or bifrost -c {names} (from conda-forge)")
    if named:
        return f"its packages: {'; '.join(f'{n} {s}' for n, s in states.items())}; is the environment loaded? gjallarhorn"
    return "gjallarhorn first (the environment puts the stack on PATH)"


_VERSIONS: dict[str, str] = {}                      # a folder's version command → its first line


_OUTPUTS: dict[str, str] = {}                       # [checks] info_dirs_command → its output


def version_of(folder: Folder) -> str:
    command = folder.get("identity", "version")
    if isinstance(command, str) and command.startswith("stack:"):    # env/stack.toml's command (V78)
        command = _stack().version_command(command.removeprefix("stack:"))
    if not command:
        return ""
    key = " ".join(command)
    if key not in _VERSIONS:
        try:
            out = subprocess.run(command, capture_output=True, text=True, timeout=30, encoding="utf-8")
            _VERSIONS[key] = (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else ""
        except (OSError, subprocess.SubprocessError):
            _VERSIONS[key] = "?"
    return _VERSIONS[key]


@functools.cache
def _stack_version(name: str) -> str:
    return _stack().version(name)


def _numbers(text: str) -> tuple[int, ...] | None:
    found = re.search(r"\d+(?:\.\d+)*", text or "")
    return tuple(int(part) for part in found[0].split(".")) if found else None


def meta_notes(errand) -> list[str]:
    """[config.meta].versions (V97) against the stack: a warning for each package whose version is not
    the one the file was run with (`6.5` matches 6.5.6: what is written is compared). Never a refusal:
    the run goes ahead at the user's own risk."""
    out = []
    for name, written in errand.meta.get("versions", {}).items():
        found = _stack_version(name)
        want, have = _numbers(written), _numbers(found)
        if have is None:
            out.append(f"{errand.path.name} was run with {name} {written}; the stack gives no version of it to compare")
        elif want is None or have[:len(want)] != want:
            out.append(f"{errand.path.name} was run with {name} {written}; the stack has {found} (it runs anyway, at your own risk)")
    return out


@functools.lru_cache(maxsize=1)
def _stack():
    """env/stack.py, the stack registry's reader (V78)."""
    return plugins.load(heimdall_root() / "env" / "stack.py", "stack")
