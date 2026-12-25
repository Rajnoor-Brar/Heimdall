"""The tool search path: a work dir's tools/, Himinbjorg's tools/,
Heimdall's standard/tools/, nearest first; `extends` lays a folder over another; `heimdall tools` says which."""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from core.primitives import paths
from core.errand import quantities
from core.tools import tools_folders
from core.primitives.errors import HeimdallError
from support import HEIMDALL, REPO

SHIPPED = REPO / "framework" / "standard" / "tools"
SCRIPT = ('#!/usr/bin/env python3\nimport sys\nargs = [a for a in sys.argv[1:] if a]          # [config,] output\n'
          'open(args[-1], "w").write(open(args[0]).read() if len(args) > 1 else "x\\n")\n')


@pytest.fixture
def roots(scratch, monkeypatch):
    """A work dir and a Himinbjorg of the test's own: their tools/ are searched before Heimdall's."""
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


def folder(root: Path, name: str, text: str | None = None, copy_of: str | None = None) -> Path:
    target = root / "tools" / name
    if copy_of:
        shutil.copytree(SHIPPED / copy_of, target, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        target.mkdir(parents=True)
    if text is not None:
        (target / "tool.toml").write_text(text, encoding="utf-8")
    paths.reset()
    return target


def row(name: str) -> dict:
    return next(r for r in tools_folders.folder_rows() if r["tool"] == name)


def test_the_shipped_folders_are_the_last_on_the_path(roots):
    work, machine = roots
    assert paths.tool_roots() == [("work", work / "tools"), ("machine", machine / "tools"), ("shipped", SHIPPED)]
    known = tools_folders.folders()
    assert {"pythia", "rivet", "exec", "module"} <= set(known) and known["pythia"].origin == "shipped"
    assert "lhapdf" not in known and "figures" not in known           # plugins and mappings only: no tool.toml


def test_a_work_dirs_folder_is_a_tool_and_heimdall_tools_says_so(roots):
    work, _ = roots
    folder(work, "fit", copy_of="exec")
    assert tools_folders.folders()["fit"].origin == "work" and tools_folders.folders()["fit"].dir == work / "tools" / "fit"
    assert row("fit")["from"] == "work" and row("pythia")["from"] == "shipped"


def test_extends_lays_a_folder_over_the_shipped_one(roots):
    work, _ = roots
    folder(work, "sherpa", 'extends = "sherpa"\n[tool]\nexecutable = "/bin/true"\n')
    mine, shipped = tools_folders.folders()["sherpa"], tomllib.loads((SHIPPED / "sherpa" / "tool.toml").read_text(encoding="utf-8"))
    assert mine.origin == "work" and mine.get("tool", "executable") == "/bin/true"
    assert mine.get("tool", "category") == shipped["tool"]["category"] and mine.spec["card"] == shipped["card"]
    assert "extends" not in mine.spec
    assert mine.find("render.py") == SHIPPED / "sherpa" / "render.py"            # the extended folder's files
    assert mine.plugin is tools_folders.folders()["sherpa"].plugin
    assert row("sherpa")["from"] == "work, extends sherpa (shipped)"


def test_a_folder_without_extends_replaces_the_shipped_one(roots):
    work, _ = roots
    folder(work, "rivet", '[tool]\ncategory = "mine"\n')
    assert tools_folders.folders()["rivet"].spec == {"tool": {"category": "mine"}}


def test_the_himinbjorgs_folders_sit_between(roots):
    work, machine = roots
    folder(machine, "fit", copy_of="exec")
    assert tools_folders.folders()["fit"].origin == "machine"
    folder(work, "fit", 'extends = "fit"\n[tool]\nstatus = "mine"\n')
    fit = tools_folders.folders()["fit"]
    assert fit.origin == "work" and [o for o, _ in fit.chain] == ["work", "machine"]
    assert fit.get("tool", "status") == "mine" and fit.get("tool", "config_file") is True


@pytest.mark.parametrize("texts, message", [
    ({"a": 'extends = "nope"\n'}, "no tool folder 'nope'"),
    ({"a": 'extends = "b"\n', "b": 'extends = "a"\n'}, "in a circle"),
    ({"a": 'extends = 3\n'}, "extends names one tool folder"),
    ({"a": '[tool]\nexecutible = "x"\n'}, "unknown key \\[tool\\].executible"),
])
def test_a_bad_folder_is_refused(roots, texts, message):
    work, _ = roots
    for name, text in texts.items():
        folder(work, name, text)
    with pytest.raises(HeimdallError, match=message):
        tools_folders.folders()


def test_a_folders_mappings_lay_over_the_extended_ones(roots):
    work, _ = roots
    shipped = tomllib.loads((SHIPPED / "pythia" / "quantities.toml").read_text(encoding="utf-8"))
    name = next(iter(shipped))
    mine = folder(work, "pythia", 'extends = "pythia"\n')
    (mine / "quantities.toml").write_text(f'{name} = "Mine:{name}"\n', encoding="utf-8")
    mapped = quantities.compatible(quantities.load_master("P", None), "pythia")
    assert mapped[name] == f"Mine:{name}" and set(shipped) <= set(mapped)


def test_a_run_uses_a_work_dirs_tool(roots):
    """06_Plan's row: a work dir's tools/fit/, copied from the shipped custom folder, runs; Heimdall's tree is not touched."""
    work, _ = roots
    folder(work, "fit", copy_of="exec")
    script = work / "make.py"
    script.write_text(SCRIPT, encoding="utf-8")
    script.chmod(0o755)
    (work / "configs" / "P" / "c.toml").write_text(f"""[errand]
name = "c"
assignment = "P"
configuration = "two"
events = 1
threads = 1

[cfgs.two]
points = "q"
chain = ["make"]

[tools.make]
uses        = "fit"
executable  = "{script}"
arguments   = ["{{partial:output}}"]
consumes    = ["q"]
output      = "x.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}]
""", encoding="utf-8")
    before = sorted(p for p in SHIPPED.rglob("*") if "__pycache__" not in p.parts)
    done = subprocess.run([str(HEIMDALL), "run", "P/c", "--wait"], cwd=work, capture_output=True, text=True, encoding="utf-8",
                          timeout=300, env={k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"})
    assert done.returncode == 0, done.stdout + done.stderr
    assert len(list((work / "results").rglob("x.txt"))) == 2
    assert sorted(p for p in SHIPPED.rglob("*") if "__pycache__" not in p.parts) == before


def test_inert_is_refused_under_the_render_style_and_on_an_owned_key(roots):
    """[card] inert (doc:tool-contract) is the append style's: the runner parses no rendered card. A key the runner
    owns is set by it, so it is never inert."""
    work, _ = roots
    folder(work, "sherpa", 'extends = "sherpa"\n[card]\ninert = ["EVENT_DISPLAY*"]\n')
    with pytest.raises(HeimdallError, match="inert.*append style"):
        tools_folders.folders()
    shutil.rmtree(work / "tools" / "sherpa")
    folder(work, "pythia", 'extends = "pythia"\n[card]\ninert = ["Random:*"]\n')
    with pytest.raises(HeimdallError, match="Random:seed.*both owned and inert"):
        tools_folders.folders()


def test_a_work_dirs_gravity_is_laid_over_heimdalls_and_moves_a_line_no_quantity_names(roots):
    """[card.gravity] (doc:tool-contract): a work dir's tools/pythia/ adds a setting to Heimdall's list."""
    from core.tools import cards
    work, _ = roots
    folder(work, "pythia", 'extends = "pythia"\n[card.gravity]\n"PDF:pSet" = -1\n')
    rules = tools_folders.folders()["pythia"].spec["card"]
    base = cards.parse("Beams:eCM = 200.\nPDF:pSet = 13\nTune:pp = 14\n", rules, "b.cmnd")
    assert cards.write(cards.merge([base], rules), rules) == ["Tune:pp = 14", "PDF:pSet = 13", "Beams:eCM = 200.0"]


def test_a_folders_leading_and_a_gravity_that_is_no_integer_are_refused(roots):
    work, _ = roots
    folder(work, "pythia", 'extends = "pythia"\n[card]\nleading = ["Tune:pp"]\n')
    with pytest.raises(HeimdallError, match="leading is now .card.gravity.") as caught:
        tools_folders.folders()
    assert "tools/pythia/tool.toml" in caught.value.where
    for bad in ("1.5", "true", '"first"'):
        (work / "tools" / "pythia" / "tool.toml").write_text(f'extends = "pythia"\n[card.gravity]\n"PDF:pSet" = {bad}\n', encoding="utf-8")
        paths.reset()
        with pytest.raises(HeimdallError, match="PDF:pSet.*integer"):
            tools_folders.folders()



@pytest.mark.parametrize("text, said", [
    ('refused = [{ pattern = "(", why = "w", hint = "h" }]', "not a regular expression"),
    ('refused = [{ pattern = "x", why = "w" }]', "pattern, why and hint"),
    ('refused = ["x"]', "pattern, why and hint"),
    ('reads = { include = "tunes/" }', "list"),
])
def test_a_folders_refused_lines_and_read_files_are_checked_with_it(roots, text, said):
    folder(roots[0], "pythia", f'extends = "pythia"\n[card]\n{text}\n')
    with pytest.raises(HeimdallError, match=said) as caught:
        tools_folders.folders()
    assert "tools/pythia" in caught.value.where


@pytest.mark.parametrize("tool, card, said", [
    ("sherpa", 'refused = [{ pattern = "x", why = "w", hint = "h" }]', "refused is the append style's"),
    ("sherpa", 'reads = { include = ["a/"] }', "reads is the append style's"),
    ("herwig", 'reads = { read = ["a/"] }', "reads is a free card's"),
    ("herwig", "group = '^(x):'", "group is a free card's"),
    ("rivet", 'gravity = { x = 1 }', "gravity. orders a card's lines"),
])
def test_a_card_key_that_would_not_be_read_is_refused(roots, tool, card, said):
    work, _ = roots
    folder(work, tool, f'extends = "{tool}"\n[card]\n{card}\n')
    with pytest.raises(HeimdallError, match=said) as caught:
        tools_folders.folders()
    assert f"tools/{tool}/tool.toml" in caught.value.where
