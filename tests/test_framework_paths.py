"""No text of the framework's names a path that is not there (round 66 P0a2): the CLI's help, the schemas' docs,
the messages, the docstrings and the TOML files' heads. `<x>` in a path stands for any one name."""

from __future__ import annotations

import re
import subprocess

from conftest import REPO

#: What names today's tree on purpose: the copies' sources, and the CLI the inventory was read from.
HISTORY = {"framework/COPIED.toml", "framework/core/cli/INVENTORY.toml"}
PATH = re.compile(r"framework3?/[\w./<>-]*[\w>]")


def tracked(*under: str) -> list[str]:
    done = subprocess.run(["git", "-C", str(REPO), "ls-files", *under], capture_output=True, text=True, encoding="utf-8",
                          check=True)
    return done.stdout.split()


def there(path: str) -> bool:
    """A tracked file, its name without its suffix, or a folder that holds one; not a leftover __pycache__'s folder."""
    pattern = re.sub("<[^<>]*>", "*", path)
    return any(found.is_file() and "__pycache__" not in found.parts or found.is_dir()
               and any(p.is_file() and "__pycache__" not in p.parts for p in found.rglob("*"))
               for found in (*REPO.glob(pattern), *REPO.glob(pattern + ".*")))


def test_every_framework_path_the_framework_names_is_there():
    known: dict[str, bool] = {}
    gone = []
    for name in tracked("framework", "env/complete.bash"):
        if name in HISTORY or not (REPO / name).is_file():
            continue
        try:
            text = (REPO / name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for path in PATH.findall(line):
                if not known.setdefault(path, there(path)):
                    gone.append(f"{name}:{n}: {path}")
    assert not gone, "paths that are not there:\n  " + "\n  ".join(gone[:40])


def test_no_stray_file_at_the_root():
    """`=` was one: a shell's `> =`, tracked by mistake."""
    odd = [name for name in tracked() if "/" not in name and not re.match(r"[\w.]", name)]
    assert not odd, odd
