"""A work dir in a test's scratch with stub Slurm commands first on PATH, and the new tree's `heimdall` run in it
(today's `tests/runner/test_cluster.py`'s `Work`, round 65 P10d5: that file is retired, its helper kept)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from support import HEIMDALL3

STUB = {
    "sbatch": '#!/bin/bash\nn=$(( $(cat "$STUBLOG.n" 2>/dev/null || echo 100) + 1 )); echo $n > "$STUBLOG.n"\n'
              'echo "sbatch $*" >> "$STUBLOG"; echo "$n"\n',
    "squeue": '#!/bin/bash\necho "squeue $*" >> "$STUBLOG"; cat "$STUBLOG.squeue" 2>/dev/null; exit 0\n',
    "sacct": '#!/bin/bash\necho "sacct $*" >> "$STUBLOG"; cat "$STUBLOG.sacct" 2>/dev/null; exit 0\n',
    "scancel": '#!/bin/bash\necho "scancel $*" >> "$STUBLOG"\n',
}
RUN = "01_three"                     # serial = 1: a points-only run writes no baseline to number by
TOOL = ('#!/usr/bin/env python3\nimport sys\nargs = [a for a in sys.argv[1:] if a]          # [config,] output\n'
        'open(args[-1], "w").write(open(args[0]).read() if len(args) > 1 else "pre\\n")\n')


def run_toml(tool: Path, *, cluster_lines: str = 'time = "00:10:00"', pre: bool = False, own: str = "") -> str:
    return f"""[errand]
name = "c"
assignment = "P"
configuration = "three"
events = 10
threads = 1

[cfgs.three]
serial = 1
points = "q"
chain = {'[{ before = ["prep"] }, "make"]' if pre else '["make"]'}
{own}

[tools.make]
uses        = "exec"
executable  = "{tool}"
arguments   = ["{{partial:output}}"]
consumes    = ["q"]
output      = "x.txt"
cores       = 3

[tools.prep]
uses        = "exec"
executable  = "{tool}"
arguments   = ["{{partial:output}}"]
output      = "y.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}, {{ tag = "c", value = 3 }}]

[slurm]
{cluster_lines}
"""


class Work:
    """A work dir in the test's scratch, its stubs first on PATH, and `heimdall` run in it."""

    def __init__(self, root: Path, **toml):
        self.root, self.log = root / "W", root / "stub.log"
        (self.root / "configs" / "P").mkdir(parents=True)
        (root / "bin").mkdir()
        for name, text in STUB.items():
            (root / "bin" / name).write_text(text, encoding="utf-8")
            (root / "bin" / name).chmod(0o755)
        self.tool = self.root / "make.py"
        self.tool.write_text(TOOL, encoding="utf-8")
        self.tool.chmod(0o755)
        self.heimdall_toml('[work]\nname = "t"\n')
        self.config(**toml)
        self.env = {**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "HEIMDALL_WORK": str(self.root),
                    "HEIMDALL_RECORDS": str(self.root / "records"), "HEIMDALL_CACHE": str(self.root / "cache"), "HEIMDALL_RESULTS": str(self.root / "results"),
                    "PATH": f"{root / 'bin'}{os.pathsep}{os.environ['PATH']}", "STUBLOG": str(self.log)}

    def calls(self) -> list[str]:
        """What Slurm's stubs were asked, one line a command."""
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.is_file() else []

    def heimdall_toml(self, text: str) -> None:
        (self.root / "heimdall.toml").write_text(text, encoding="utf-8")

    def config(self, **toml) -> None:
        (self.root / "configs" / "P" / "c.toml").write_text(run_toml(self.tool, **toml), encoding="utf-8")

    def heimdall(self, *args: str, **env) -> subprocess.CompletedProcess:
        return subprocess.run([str(HEIMDALL3), *args], cwd=self.root, env={**self.env, "PY3": sys.executable, **env}, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=300)
