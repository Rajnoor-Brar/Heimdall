"""The rt2yd tool (round 51 P4.2, R6): framework/bin/rt2yd converts a ROOT file to YODA; its folder's plan passes
the options as argv, and its identity hashes the converter."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from core.tools import identity

from helpers import plan, raw

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "framework" / "bin" / "rt2yd"      # {heimdall}/framework/bin/rt2yd: in every identity, before and after the switch


def _root(path):
    import numpy as np
    import uproot
    with uproot.recreate(path) as file:
        file["ANA/d01"] = (np.array([4.0, 9.0]), np.array([0.0, 1.0, 3.0]))
        file["ANA/d02"] = (np.array([1.0]), np.array([0.0, 1.0]))
    return path


def test_the_script_writes_the_yoda_file(scratch):
    pytest.importorskip("uproot")
    import yoda
    out = scratch / "a.yoda"
    done = subprocess.run([sys.executable, str(SCRIPT), str(_root(scratch / "a.root")), str(out), "--divide-width",
                           "d01"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    [h] = yoda.read(str(out)).values()
    assert h.path() == "/ANA/d01" and [b.val() for b in h.bins()] == [4.0, 4.5]
    assert "1 object(s) into a.yoda" in done.stderr


def test_a_file_with_nothing_to_convert_is_refused(scratch):
    pytest.importorskip("uproot")
    done = subprocess.run([sys.executable, str(SCRIPT), str(_root(scratch / "a.root")), str(scratch / "b.yoda"), "x*"],
                          capture_output=True, text=True)
    assert done.returncode == 2 and "holds nothing to convert matching ['x*']" in done.stderr


def _chain(**rt2yd):
    return raw(errand__cfgs__two={"tools": [["pythia", "rivet"], "yd2rt", "rt2yd"]},
               tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"},
               tools__rt2yd={"tool": "rt2yd", "input": "jets.root", "output_file": "back.yoda", **rt2yd})


def test_the_folder_passes_its_options_and_hashes_the_converter(scratch):
    import hashlib
    _, _, p = plan(_chain(select=["d01*"], divide_width=True), scratch, "two")
    step = p.rendered["rt2yd"]
    assert step.argv[0] == str(SCRIPT) and step.argv[-2:] == ["--divide-width", "d01*"]
    assert step.argv[1].endswith("jets.root") and "back" in step.argv[2]
    converter = REPO / "framework3" / "core" / "primitives" / "formats.py"
    assert step.identity_parts["converter_sha256"] == hashlib.sha256(converter.read_bytes()).hexdigest()
    assert step in [p.rendered[t] for t in p.rendered] and "converter_sha256" in str(identity.identity_parts(p))
    _, _, plain = plan(_chain(), scratch, "two")
    assert "--divide-width" not in plain.rendered["rt2yd"].argv
