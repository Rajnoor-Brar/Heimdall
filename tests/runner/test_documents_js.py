"""heimdall.js's logic by Node's own tests (round 43 P3.3, W3, D20): `node --test tests/js/`, run when node is on PATH
(the base has it) and skipped, naming it, otherwise."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from support import REPO


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH: heimdall.js's tests need it")
def test_heimdall_js_passes_its_node_tests():
    run = subprocess.run(["node", "--test", "--test-reporter=tap", str(REPO / "tests" / "js" / "heimdall.test.js")], capture_output=True,
                         text=True, encoding="utf-8", timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "# fail 0" in run.stdout and "# pass 10" in run.stdout, run.stdout
