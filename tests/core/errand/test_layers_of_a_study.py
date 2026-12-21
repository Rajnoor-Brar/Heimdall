"""A study's own layers over Heimdall's: the machine's and the work
dir's style.toml under a run's style; a vocabulary name declared by a tool folder; the work dir's
latex.toml; the plot code in framework/plot/."""

from __future__ import annotations

import shutil
import tomllib

import pytest

from core.primitives import labels
from core.primitives import paths
from plots import plot_figures
from plots import plot_style
from core.errand import quantities
from utilities.knowledge import explain as house_explain
from core.primitives.errors import HeimdallError
from support import REPO


@pytest.fixture
def roots(scratch, monkeypatch):
    work, machine = scratch / "w", scratch / "m"
    (work / "configs" / "P").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    machine.mkdir()
    for var, value in (("HEIMDALL_WORK", work), ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_CACHE", work / "cache"), ("HEIMDALL_RESULTS", work / "results"),
                       ("HIMINBJORG", machine)):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield work, machine
    paths.reset()


def test_the_style_layers_lie_between_base_toml_and_the_run(roots):
    work, machine = roots
    (machine / "style.toml").write_text('[output]\ndpi = 150\nfont = "sans"\n', encoding="utf-8")
    (work / "style.toml").write_text('[output]\ndpi = 200\n', encoding="utf-8")
    assert plot_style.house_style() == {"output": {"dpi": 200, "font": "sans"}}            # the work dir's over the machine's
    (work / "style.toml").write_text('[output]\ndip = 200\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="no key 'output.dip'") as caught:
        plot_style.house_style()
    assert str(work / "style.toml") in str(caught.value.where)


def test_a_folder_declares_a_quantity_and_it_binds_without_a_key(roots):
    work, _ = roots
    shutil.copytree(REPO / "framework" / "standard" / "tools" / "exec", work / "tools" / "fit", ignore=shutil.ignore_patterns("__pycache__"))
    (work / "tools" / "fit" / "quantities.toml").write_text(
        'window = { key = "window", shape = ["float", "float"], unit = "GeV", doc = "the fit window" }\n', encoding="utf-8")
    paths.reset()
    entry = quantities.vocabulary()["window"]
    assert entry["shape"] == ["float", "float"] and entry["declared"].endswith("tools/fit/quantities.toml")
    shown = "\n".join(house_explain.explain("window"))
    assert "declared by" in shown and "the fit window" in shown and "fit {'key': 'window'" in shown
    assert "window" not in quantities.shipped_vocabulary()                        # Heimdall's stays Heimdall's


def test_a_declaration_may_not_redefine_heimdalls_words(roots):
    work, _ = roots
    folder = work / "tools" / "fit"
    shutil.copytree(REPO / "framework" / "standard" / "tools" / "exec", folder, ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "quantities.toml").write_text('sqrts = { key = "e", shape = "float" }\n', encoding="utf-8")
    paths.reset()
    with pytest.raises(HeimdallError, match="declares 'sqrts', which Heimdall's vocabulary has"):
        quantities.vocabulary()


def test_the_work_dirs_latex_toml_adds_to_heimdalls(roots):
    work, _ = roots
    shipped = labels.latex()
    table = next(name for name, value in shipped.items() if isinstance(value, dict))
    (work / "latex.toml").write_text(f'[{table}]\nmyword = "my"\n', encoding="utf-8")
    mine = labels.latex()
    assert mine[table]["myword"] == "my" and set(shipped[table]) <= set(mine[table])
    (work / "latex.toml").write_text('[nope]\nx = "y"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"latex.toml has no table \[nope\]"):
        labels.latex()
    assert "tlatex" not in shipped                       # read by nothing once no label became TLatex (round 24)
    (work / "latex.toml").write_text('[tlatex]\nle = "#leq"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"latex.toml has no table \[tlatex\]"):
        labels.latex()


def test_the_plot_code_is_in_framework_plot():
    assert (REPO / "framework" / "painter" / "mpl" / "backend.py").is_file()
    assert not (REPO / "framework" / "standard" / "tools" / "mpl").exists() and not (REPO / "framework" / "standard" / "tools" / "figures").exists()
    assert plot_figures.mpl() is not None


def test_a_declared_quantity_reaches_its_tool_in_a_run(roots):
    """doc:chains's row: [quantities.window] binds to the folder that declared it, with no key or target."""
    import os
    import subprocess
    from support import HEIMDALL
    work, _ = roots
    shutil.copytree(REPO / "framework" / "standard" / "tools" / "exec", work / "tools" / "fit", ignore=shutil.ignore_patterns("__pycache__"))
    (work / "tools" / "fit" / "quantities.toml").write_text(
        'window = { config = "cuts.window", shape = ["float", "float"], doc = "the fit window" }\n', encoding="utf-8")
    script = work / "copy.py"
    script.write_text('#!/usr/bin/env python3\nimport sys\nopen(sys.argv[2], "w").write(open(sys.argv[1]).read())\n',
                      encoding="utf-8")
    script.chmod(0o755)
    (work / "configs" / "P" / "c.toml").write_text(f"""[errand]
name = "c"
assignment = "P"
configuration = "one"
events = 1
threads = 1

[cfgs.one]
chain = ["fit"]
points = "window"

[tools.fit]
uses        = "fit"
executable  = "{script}"
arguments   = ["{{partial:output}}"]
output      = "config.txt"

[quantities.window]
points = [{{ tag = "low", value = [1.0, 2.0] }}, {{ tag = "high", value = [3.0, 4.0] }}]
""", encoding="utf-8")
    done = subprocess.run([str(HEIMDALL), "run", "P/c", "--wait"], cwd=work, capture_output=True, text=True, timeout=300,
                          env={k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, encoding="utf-8")
    assert done.returncode == 0, done.stdout + done.stderr
    written = sorted(tomllib.loads(p.read_text(encoding="utf-8"))["cuts"]["window"] for p in (work / "results").rglob("config.txt"))
    assert written == [[1.0, 2.0], [3.0, 4.0]]
