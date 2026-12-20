"""`heimdall u-env stack doctor` and recipes/engine/verify.py: a package's checks from its
recipe, the scan for libraries that no longer resolve, the report and the support matrix."""

from __future__ import annotations

import sys

import pytest

from core.offices import doctor
from core.primitives import plugins
from support import shipped_release

from tests3.conftest import REPO  # noqa: E402


@pytest.fixture(scope="module")
def verify():
    return plugins.load(REPO / "recipes" / "engine" / "verify.py", "verify")


def rows(verify, entries, tmp_path, quick=False):
    return verify.run("pkg", entries, lambda text: text.replace("{dir}", str(tmp_path)), sys.executable,
                      {"PATH": "/usr/bin:/bin"}, quick=quick)


def test_each_kind_of_check(verify, tmp_path):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "libX.so").touch()
    out = rows(verify, [
        {"name": "says hello", "command": "echo hello world", "has": ["hello"]},
        {"name": "says goodbye", "command": "echo hello", "has": ["goodbye"]},
        {"name": "fails", "command": "sh -c 'echo error: broken >&2; exit 3'"},
        {"name": "python", "python": "print('events', 100)", "expect": "^events 100"},
        {"name": "wrong output", "python": "print('events', 99)", "expect": "^events 100"},
        {"name": "files", "files": ["{dir}/lib/libX.*"]},
        {"name": "files lost", "files": ["{dir}/lib/libY.*"]},
        {"name": "slow", "command": "true", "slow": True},
    ], tmp_path, quick=True)
    results = {name: (result, note) for _, name, result, note in out}
    assert results["says hello"][0] == "ok"
    assert results["says goodbye"] == ("MISSING", "goodbye")
    assert results["fails"] == ("FAIL", "error: broken")
    assert results["python"][0] == "ok" and results["wrong output"][0] == "FAIL"
    assert results["files"][0] == "ok" and results["files lost"] == ("MISSING", "libY.*")
    assert results["slow"][0] == "n/a"


def test_a_bad_entry_is_named(verify):
    assert verify.problems("x", [{"name": "a"}])                     # no kind
    assert verify.problems("x", [{"name": "a", "command": "true", "files": []}])   # two kinds
    assert verify.problems("x", [{"command": "true"}])                # no name
    assert verify.problems("x", [{"name": "a", "command": "true", "colour": 1}])
    assert not verify.problems("x", [{"name": "a", "command": "true", "expect": "x"}])


def test_every_recipes_checks_are_well_formed(verify):
    import tomllib
    packages = {f.parent.name: tomllib.loads(f.read_text(encoding="utf-8")) for f in (REPO / "recipes" / "packages").glob("*/recipe.toml")}
    checked = [name for name, p in packages.items() if p.get("verify")]
    for name in checked:
        assert not verify.problems(name, packages[name]["verify"]), name
    primary = {"python", "lhapdf", "hepmc3", "fastjet", "fjcontrib", "root", "hdf5", "yoda", "rivet", "pythia8",
               "thepeg", "herwig", "delphes", "pdfsets", "sherpa", "madgraph", "whizard", "onnxruntime", "geant4",
               "madanalysis5"}
    assert primary <= set(checked)                                    # every @primary package says what it must do


def test_the_scan_finds_a_library_that_no_longer_resolves(verify, tmp_path, monkeypatch):
    lib = tmp_path / "pkg" / "lib"
    lib.mkdir(parents=True)
    (lib / "libA.so").write_bytes(b"\x7fELF" + b"\0" * 60)
    (lib / "readme.txt").write_text("not a binary", encoding="utf-8")
    monkeypatch.setattr(verify, "links_of", lambda path: "\tlibgsl.so.27 => not found\n\tlibpython3.12.so.1.0 => not found\n")
    monkeypatch.setattr(verify, "MAC", False)
    checked, lost = verify.scan(tmp_path / "pkg")
    assert checked == 1 and lost == ["libgsl.so.27 (libA.so)"]        # libpython comes from the interpreter


def test_the_report_and_the_support_matrix(tmp_path, monkeypatch):
    monkeypatch.setattr(doctor, "heimdall_root", lambda: tmp_path)
    sample = [("system", "os", "ok", "Linux x86_64"), ("root", "version", "ok", "6.40.04"),
              ("root", "libraries (root/)", "FAIL", "libgsl.so.27 (libMathMore.so)"),
              ("whizard", "linked", "MISSING", "not linked: LHAPDF")]
    text = "\n".join(doctor.render(sample, colour=False))
    assert "root\n  version" in text and "summary: ok 2, MISSING 1, FAIL 1, n/a 0" in text
    path = doctor.record(sample)
    assert path.parent == tmp_path / "recipes" / "support"
    table = "\n".join(doctor.matrix())
    assert path.stem in table and "root: libraries (root/): FAIL: libgsl.so.27" in table


def test_the_stack_status_comes_from_the_recipes(tmp_path, monkeypatch):
    """Audit 3, phase 3.2: `heimdall u-env stack status` lists every recipe installed in the loaded stack, with no
    list of its own; a package not built here shows no release (its version is the libraries' block's)."""
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    monkeypatch.delenv("HEIMDALL_STACK", raising=False)
    stamps = tmp_path / "stack" / ".stamps"
    stamps.mkdir(parents=True)
    release = shipped_release("fastjet")                               # the recipe's, whichever it is
    (stamps / f"fastjet-{release}").touch()                            # built here, before digests
    (tmp_path / "stack" / "hepmc3").mkdir()                            # there, but not built here
    lines = doctor.stack_status()
    assert lines[0] == f"the stack: {tmp_path.resolve() / 'stack'}"
    first = lines[2:lines.index("")]                                  # the recipes' block
    rows = {line.split()[0]: line.split()[1:] for line in first if not line.startswith("  (")}
    assert rows["fastjet"][:2] == [release, "built"] and rows["hepmc3"][:2] == ["?", "installed"]
    assert "rivet" not in rows and any("libraries a module may require" in line for line in lines)


def test_stack_status_takes_json_with_a_key_per_column(capsys):
    import json
    from core.cli import commands as cli
    from core.cli import parse as cli_parse
    assert cli.cmd_stack(cli_parse.parse(["u-env", "stack", "status", "--json"])) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows and all(set(r) == {k for k, _ in doctor.STACK_COLUMNS} for r in rows)
    assert {r["package"] for r in rows} == {r["package"] for r in doctor.stack_rows()}


def test_the_tex_rows_name_each_engine_and_what_it_lacks(monkeypatch):
    """Round 43 P4.5: latexmk and each engine with its version, then each engine's packages by kpsewhich; a lack said
    with where it comes from."""
    from documents import typeset
    monkeypatch.setattr(doctor.shutil, "which", lambda program: None if program == "lualatex" else f"/usr/bin/{program}")
    monkeypatch.setattr(doctor, "first_line", lambda argv: f"{argv[0]} 1.0")
    monkeypatch.setattr(typeset, "missing", lambda engine: ["lualatex", "luaotfload-main.lua"] if engine == "lualatex" else [])
    rows = {name: (state, said) for _, name, state, said in doctor.tex_rows()}
    assert rows["latexmk"] == ("ok", "latexmk 1.0") and rows["lualatex"] == ("MISSING", "not on PATH")
    assert rows["lualatex's packages"][0] == "MISSING" and "luaotfload-main.lua not found" in rows["lualatex's packages"][1]
    assert "texlive-luatex" in rows["lualatex's packages"][1] and rows["pdflatex's packages"] == ("ok", "all found by kpsewhich")
    assert "recipes/texlive.py install" in rows["lualatex's packages"][1]


def test_the_tex_in_use_is_heimdalls_when_first_on_path_else_said(monkeypatch, tmp_path):
    """Round 43 P6.3: Heimdall's TeX Live (<stack>/texlive/<year>/bin/<arch>/) named when latexmk is it; there but
    not first on PATH, said; none, the system's."""
    from core.primitives import paths
    monkeypatch.setattr(paths, "installs_dir", lambda: tmp_path)
    monkeypatch.setattr(doctor.shutil, "which", lambda program: "/usr/bin/latexmk")
    assert doctor.tex_in_use() == ("ok", "the system's (/usr/bin)")
    ours = tmp_path / "texlive" / "2026" / "bin" / "x86_64-linux"
    ours.mkdir(parents=True)
    (ours / "latexmk").write_text("")
    state, said = doctor.tex_in_use()
    assert state == "MISSING" and "not first on PATH" in said
    monkeypatch.setattr(doctor.shutil, "which", lambda program: str(ours / "latexmk"))
    assert doctor.tex_in_use() == ("ok", f"Heimdall's TeX Live 2026 ({tmp_path / 'texlive' / '2026'})")
