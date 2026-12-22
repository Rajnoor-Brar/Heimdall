"""`core/offices/shell.py` runs as a script under an image host's own Python (`launch.sh`'s `--install-shim --shell`),
which has none of the base's packages and none of the tree: it imports the standard library alone (round 65 A28)."""

from __future__ import annotations

import ast
import subprocess
import sys

from conftest import REPO

SHELL = REPO / "framework" / "core" / "offices" / "shell.py"


def test_the_shell_module_imports_the_standard_library_alone():
    tree = ast.parse(SHELL.read_text(encoding="utf-8"))
    found = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    found |= {node.module.split(".")[0] for node in ast.walk(tree)
              if isinstance(node, ast.ImportFrom) and node.module and not node.level}
    assert found and found <= set(sys.stdlib_module_names) | {"__future__"}, found - set(sys.stdlib_module_names)


def test_the_shell_module_runs_isolated_with_no_path_but_its_own(tmp_path):
    """`python3 -I` (no site, no PYTHONPATH), from an empty folder: it writes an image host's block into the rc files
    of `HOME`, a scratch home here (it once ran with the user's own and replaced their ~/.bashrc's block)."""
    home = tmp_path / "home"
    home.mkdir()
    (home / ".bashrc").write_text("# the user's own\n", encoding="utf-8")
    env = {"HOME": str(home), "SHELL": "/bin/bash", "PATH": "/usr/bin:/bin"}
    done = subprocess.run(["/usr/bin/python3", "-I", str(SHELL), "image", str(tmp_path / "state"), str(tmp_path / "shim")],
                          cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert "# >>> Heimdall >>>" in (home / ".bashrc").read_text(encoding="utf-8")
