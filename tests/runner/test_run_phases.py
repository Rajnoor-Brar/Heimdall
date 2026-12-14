"""The run manager's chain (design 29 P4.2), its children stood in for by a script that speaks the relay: a child that
exits with an error and no carry ends the chain with its code, as the error ends one process."""

from __future__ import annotations

import json
import subprocess
import sys
from types import SimpleNamespace

from runner import events, launch, run_phases, stopping

#: A phase's child: points fails as an input error would (exit 4, no carry); finish ends cleanly.
CHILD = r'''
import json, os, sys
from pathlib import Path
phase = json.loads(os.environ["HEIMDALL_PHASE"])
out = os.fdopen(int(os.environ["HEIMDALL_RELAY"]), "w")
if phase["phase"] == "points":
    out.write(json.dumps({"k": "run", "state": "started"}) + "\n")
    out.flush()
    sys.exit(4)
folder = Path(os.environ["HEIMDALL_LAUNCH"]) / "jobs" / phase["job"]
folder.mkdir(parents=True, exist_ok=True)
(folder / "carry.json").write_text(json.dumps({"verdict": "stats done"}))
out.write(json.dumps({"k": "run", "state": "finished", "verdict": "stats done"}) + "\n")
'''


def test_a_phase_that_errs_with_no_carry_ends_the_run_with_its_code(tmp_path, monkeypatch):
    child = tmp_path / "child.py"
    child.write_text(CHILD, encoding="utf-8")
    folder = launch.begin(tmp_path / "run", {"scheduler": "local", "phases": ["points", "finish"]})
    real = subprocess.Popen
    started = []

    def popen(argv, **kw):
        started.append(json.loads(kw["env"][run_phases.PHASE_VAR])["phase"])
        return real([sys.executable, str(child)], **kw)

    monkeypatch.setattr(run_phases.subprocess, "Popen", popen)
    bus, heard = events.Bus(), []
    bus.subscribe(heard.append)
    code = run_phases.manage(SimpleNamespace(argv=["run", "x"]), "E1", folder, frozenset({"points", "stats"}), bus,
                             stopping.Stopper())
    assert code == 4 and started == ["points"]
    assert not any(e.get("verdict") for e in heard)              # no finish ran to say "stats done"
