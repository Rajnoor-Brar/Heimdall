"""recipes/engine/build_stack.py: the stack's build, from recipes/toolkits/ and settings.toml. Only
plans and dry runs here (nothing is built or downloaded); every prefix is a tmp_path."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from core.primitives import plugins
from support import shipped_release
import http.server
import io
import tarfile
import threading

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def bs():
    return plugins.load(REPO / "recipes" / "engine" / "build_stack.py", "build_stack")


def release(name: str) -> str:
    """A recipe's release as the repo has it now (the pixi's from base.toml): a test names no version of its own."""
    import tomllib
    if name == "pixi":
        return tomllib.loads((REPO / "recipes" / "config" / "base.toml").read_text(encoding="utf-8"))["pixi"]["release"]
    return shipped_release(name)


def planned(bs, prefix, *args):
    _, s, packages = bs.options([f"machine={prefix}", *args])
    c = bs.context(s)
    return bs.plan(s, packages, c), packages, c


def test_core_and_all_follow_the_file(bs, tmp_path):
    (core, added), packages, _ = planned(bs, tmp_path)
    assert added == []
    assert core == [n for n, p in packages.items() if p.get("group") == "core"]
    assert core[0] == "python" and core.index("pdfsets") == core.index("lhapdf") + 1    # Pythia8's check reads a set
    (everything, _), _, _ = planned(bs, tmp_path, "packages=all")
    assert everything == [n for n, p in packages.items() if p.get("group") in ("core", "extra")]
    assert "evtgen" in packages and "evtgen" not in everything        # the toolkits' join only by name or @kit
    for name in everything:                                        # each after what it needs
        assert all(everything.index(need) < everything.index(name) for need in packages[name].get("needs", []))


def test_needs_are_added_only_when_missing(bs, tmp_path):
    (order, added), _, _ = planned(bs, tmp_path, "packages=rivet")
    assert order == ["python", "hepmc3", "yoda", "fastjet", "fjcontrib", "rivet"]
    assert added == order[:-1]
    stamps = tmp_path / "stack" / ".stamps"
    stamps.mkdir(parents=True)
    for name in ("python", f"hepmc3-{release('hepmc3')}", f"yoda-{release('yoda')}"):
        (stamps / name).touch()
    (tmp_path / "stack" / "fastjet" / "lib").mkdir(parents=True)    # FastJet installed otherwise: its dir
    (order, added), _, _ = planned(bs, tmp_path, "packages=rivet")
    assert order == ["fjcontrib", "rivet"]                         # fjcontrib's probe is its library


def test_overrides_reach_the_tarball_and_the_arguments(bs, tmp_path):
    (_, _), packages, c = planned(bs, tmp_path, "root.release=6.42.00", "graphics=OFF", "root.extra=-Da=1 -Db=2")
    file, url = bs.tarball("root", packages["root"], c)
    assert file.name == "root-6.42.00.tar.gz" and url.endswith("root_v6.42.00.source.tar.gz")
    k = bs.scope("root", packages["root"], c)
    args = bs.words(packages["root"]["args"], k)
    assert "-Dx11=OFF" in args and packages["root"]["extra"] == "-Da=1 -Db=2"
    k["names"] = ["a", "b"]
    assert bs.words(["-x", "{names}", "-y={names}"], k) == ["-x", "a", "b", "-y=a b"]   # a list's words
    _, s, packages = bs.options([f"machine={tmp_path}", "madgraph5.release=3.6.2", "--try"])    # not listed: tried
    assert "/3.6.x/" in bs.tarball("madgraph5", packages["madgraph5"], bs.context(s))[1]   # {series}


@pytest.mark.parametrize("arg", ["corez=3", "root.relase=1", "nope.release=1", "bogus", "cores=abc",
                                 "packages=foo"])
def test_mistakes_are_refused(bs, tmp_path, arg):
    with pytest.raises(SystemExit):
        planned(bs, tmp_path, arg)


def test_a_config_file_changes_and_adds_packages(bs, tmp_path):
    extra = tmp_path / "my.toml"
    extra.write_text('[settings]\ncores = 3\n[packages.root]\nrelease = "6.42.00"\n'
                     '[packages.mine]\nrelease = "1"\nurl = "https://x/mine-{release}.tgz"\nkind = "cmake"\nneeds = ["root"]\n', encoding="utf-8")
    (order, added), packages, c = planned(bs, tmp_path, "--config", str(extra), "packages=mine", "cores=2")
    assert order == ["python", "root", "mine"] and added == ["python", "root"]
    assert c["cores"] == 2 and packages["root"]["release"] == "6.42.00"   # the command line wins over the file



def test_zero_compilers_follow_what_the_machine_has_free(bs, monkeypatch):
    """V192: cores = 0 takes the idle CPUs, and root_cores = 0 one ROOT/Rivet compiler per 1.3 GB of the memory
    available now, so a build started beside runs takes fewer; a number given is taken as it is."""
    monkeypatch.setattr(bs.os, "sched_getaffinity", lambda pid: set(range(24)), raising=False)
    monkeypatch.setattr(bs.os, "getloadavg", lambda: (7.6, 0.0, 0.0))
    monkeypatch.setattr(bs, "available_kb", lambda: 16_000_000)
    assert bs.compilers({"cores": 0, "root_cores": 0}) == (16, 12)       # 24 CPUs less a load of 8; 16 GB free
    monkeypatch.setattr(bs, "available_kb", lambda: 7_900_000)            # runs going beside it
    assert bs.compilers({"cores": 0, "root_cores": 0}) == (16, 6)
    monkeypatch.setattr(bs.os, "getloadavg", lambda: (30.0, 0.0, 0.0))
    assert bs.compilers({"cores": 0, "root_cores": 0}) == (1, 1)          # never fewer than one
    assert bs.compilers({"cores": 4, "root_cores": 4}) == (4, 4)


def test_zero_cores_in_a_slurm_job_are_the_job_s_own(bs, monkeypatch):
    """V517: a busy shared node's load average is other users' jobs; the job's CPUs are its own, all of them."""
    monkeypatch.setattr(bs.os, "sched_getaffinity", lambda pid: set(range(8)), raising=False)
    monkeypatch.setattr(bs.os, "getloadavg", lambda: (60.0, 0.0, 0.0))
    monkeypatch.setattr(bs, "available_kb", lambda: 64_000_000)
    monkeypatch.setenv("SLURM_JOB_ID", "173686")
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "8")
    assert bs.compilers({"cores": 0, "root_cores": 0}) == (8, 8)
    monkeypatch.setenv("SLURM_CPUS_PER_TASK", "6")                       # an affinity wider than the job
    assert bs.idle_cpus() == 6
    monkeypatch.delenv("SLURM_CPUS_PER_TASK")
    assert bs.idle_cpus() == 8
    monkeypatch.delenv("SLURM_JOB_ID")
    assert bs.idle_cpus() == 1                                            # outside Slurm the load counts


def test_available_memory_is_linux_s_memavailable(bs, monkeypatch, tmp_path):
    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal:       16131048 kB\nMemFree:  100 kB\nMemAvailable:    7978316 kB\n", encoding="utf-8")
    real = bs.Path
    monkeypatch.setattr(bs, "Path", lambda p, *a: real(meminfo) if str(p) == "/proc/meminfo" else real(p, *a))
    assert bs.available_kb() == 7978316


def test_machine_toml_is_this_machines_layer(bs, tmp_path):
    """Audit 3, phase 3.1: lists append, unless the table says replace; scalars replace; the command line wins."""
    (tmp_path / "machine.toml").write_text(
        '[settings]\ncores = 7\nroot_cores = 2\npdf_sets = ["NNPDF31_nnlo_as_0118"]\nsetup_extra = ["module load x"]\n'
        '[env]\nFOO = "bar"\n'
        '[packages.root]\nargs = ["-Dmine=ON"]\n'
        '[packages.yoda]\nargs = ["--x"]\nreplace = ["args"]\n'
        '[packages.mine]\nrelease = "1"\nurl = "https://x/mine-{release}.tgz"\nkind = "cmake"\nneeds = ["root"]\n'
        '[slurm]\naccount = "lab"\n', encoding="utf-8")
    shipped = bs.shipped()
    (order, _), packages, c = planned(bs, tmp_path, "packages=mine", "cores=3")
    assert c["cores"] == 3 and c["root_cores"] == 2                # the command line wins; the file's own stays
    assert c["pdf_sets"][-1] == "NNPDF31_nnlo_as_0118" and len(c["pdf_sets"]) > 1
    assert c["setup_extra"] == ["module load x"] and c["env"]["FOO"] == "bar" and "CXXFLAGS" in c["env"]
    assert packages["root"]["args"] == [*shipped["root"]["args"], "-Dbuiltin_pcre=ON", "-Dmine=ON"]   # its release's, then the layer's
    assert packages["yoda"]["args"] == ["--x"]
    assert order[-1] == "mine" and "machine.toml" in c["_layers"]


@pytest.mark.parametrize("text, message", [
    ('[setting]\ncores = 1\n', r"no table \[setting\]"),
    ('[settings]\nmachine = "/x"\n', "no key 'machine'"),
    ('[settings]\nkores = 1\n', "no key 'kores'"),
    ('[packages.root]\nrelease_ = "1"\n', "no key 'release_'"),
    ('[packages.root]\nreplace = "extra"\n', "replace is a list"),
])
def test_machine_toml_is_checked(bs, tmp_path, text, message):
    (tmp_path / "machine.toml").write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        bs.options([f"machine={tmp_path}"])


def test_machine_toml_s_clients_and_sites_are_heimdall_s_and_read_past(bs, tmp_path):
    """Round 46 P9 and P11: a site's [clients] and a client's [sites] never stop a build."""
    (tmp_path / "machine.toml").write_text('[clients.lab]\nssh = "lab"\ninbox = "i"\n\n[sites.hpc]\nssh = ["hpc"]\n',
                                           encoding="utf-8")
    assert bs.options([f"machine={tmp_path}"])[1]["cores"] is not None


def test_the_templates_examples_are_the_tables_the_build_reads(bs, tmp_path):
    """recipes/config/machine.template.toml, a new root's machine.toml: all commented out; uncommented, it reads."""
    import tomllib
    template = (REPO / "recipes" / "config" / "machine.template.toml").read_text(encoding="utf-8")
    assert all(line.startswith("#") for line in template.splitlines() if line.strip())
    examples = template.split("\n\n", 1)[1]                          # after the header
    text = "\n".join(line[2:] if line.startswith("# ") else line for line in examples.splitlines())
    # [watch] is still accepted, for the files that have it, and read by nothing: no example
    assert list(tomllib.loads(text)) == [t for t in bs.MACHINE_TABLES if t != "watch"]
    (tmp_path / "machine.toml").write_text(text, encoding="utf-8")
    _, s, packages = bs.options([f"machine={tmp_path}"])
    assert s["cores"] == 20 and packages["root"]["extra"][-1] == "-Dcuda=ON"

def test_the_dry_run_is_a_bash_script_and_writes_nothing(bs, tmp_path, capsys):
    """The default: the conda base first (pixi fetched and checked, the manifest, `pixi install`, the
    activation), then every build inside it (doc:base)."""
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=all", "root_cores=2"])
    script = capsys.readouterr().out
    assert not prefix.exists()
    assert script.isascii()                                         # any locale can print and save it
    assert subprocess.run(["bash", "-n"], input=script, text=True, encoding="utf-8").returncode == 0
    env = prefix / "base" / ".pixi" / "envs" / "default"
    for line in ("set -euo pipefail", "-p0 -i " + str(REPO / "recipes/packages/fastjet"), "--with-hepmcversion=3",
                 "make fragile-shared-install", f"cmake --build {prefix}/forge/build/root -j2",
                 f"{prefix}/forge/downloads/pixi-{release('pixi')}-", "sha256sum -c -", f"cat > {prefix}/base/pixi.toml <<'EOF'",
                 f"{prefix}/forge/pixi/bin/pixi install --manifest-path {prefix}/base/pixi.toml",
                 f"source {prefix}/base/activate.sh", f"{env}/bin/python {REPO}/recipes/pth.py",
                 f"-DPython3_EXECUTABLE={env}/bin/python", f"--with-zlib={env}", f"export LDFLAGS='-L{env}/lib -Wl,-rpath,{env}/lib",
                 f"--with-root={prefix}/stack/root", "lhapdf install CT14lo CT14nlo", f"{prefix}/forge/downloads/root-{release('root')}.tar.gz"):
        assert line in script, line
    assert "apt-get" not in script and "-m venv" not in script and "unset VIRTUAL_ENV" in script
    assert script.index("pixi install") < script.index("source ") < script.index("# == python")
    assert "gjallarhorn.sh <<" not in script and "machine.sh" not in script   # gjallarhorn.sh is tracked; no extra lines on Linux
    assert script.index("# == root") < script.index("# == pythia8")


def test_the_system_base_is_retired(bs, tmp_path):
    """Heimdall builds on its conda base only: base=system, or a Himinbjorg made before the base (a venv/, no base/),
    is refused with how to make the base; never switched over silently."""
    with pytest.raises(SystemExit, match='base = "system" is retired.*--base'):
        bs.options([f"machine={tmp_path / 'new'}", "base=system"])
    (tmp_path / "old" / "venv").mkdir(parents=True)
    with pytest.raises(SystemExit, match="retired.*has a venv/ and no base/"):
        bs.options([f"machine={tmp_path / 'old'}"])
    (tmp_path / "old" / "base").mkdir()
    assert bs.options([f"machine={tmp_path / 'old'}"])[1]["base"] == "conda"
    assert bs.options([f"machine={tmp_path / 'new'}"])[1]["base"] == "conda"
    with pytest.raises(SystemExit, match="base is"):
        bs.options([f"machine={tmp_path}", "base=brew"])
    settings = bs.read(REPO / "recipes" / "config" / "settings.toml")
    assert not {"apt_packages", "system", "python"} & set(settings) and "apt" not in bs.FIELDS


def test_the_mac_overlay(bs, tmp_path, monkeypatch, capsys):
    """recipes/config/platforms.toml's [mac] and the recipes' os = "mac" blocks, laid by themselves with macOS switched on:
    ROOT through Cocoa, absolute install names, DYLD_LIBRARY_PATH, the macOS ONNX Runtime."""
    monkeypatch.setattr(bs, "MAC", True)
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=all"])
    script = capsys.readouterr().out
    root = next(line for line in script.splitlines() if line.startswith(f"cmake -S {prefix}/forge/src/root "))
    assert root.index("-Dx11=OFF") < root.index("-Dcocoa=ON")        # the overlay's come last, and win
    assert f"-DCMAKE_INSTALL_NAME_DIR={prefix}/stack/hepmc3/lib" in script
    assert "-DCMAKE_INSTALL_NAME_DIR" not in next(line for line in script.splitlines()
                                                  if line.startswith(f"cmake -S {prefix}/forge/src/sherpa "))
    for line in ("export DYLD_LIBRARY_PATH=", "onnxruntime-osx-", "recipes/madgraph.py configure",
                 "export DYLD_LIBRARY_PATH=$LD_LIBRARY_PATH", f"cat > {prefix}/machine.sh"):
        assert line in script, line
    assert "homebrew" not in script.lower() and "export LD_LIBRARY_PATH=" not in script
    assert subprocess.run(["bash", "-n"], input=script, text=True, encoding="utf-8").returncode == 0


def test_the_mac_on_the_conda_base_needs_no_homebrew(bs, tmp_path, monkeypatch, capsys):
    """The Mac on its conda base: no {HOMEBREW_PREFIX} anywhere (it is not set), the base's GSL and rpath, the
    compilers its activation names ({fc}, {cxx}), and libc++ 23's define under its clang."""
    monkeypatch.setattr(bs, "MAC", True)
    monkeypatch.delenv("HOMEBREW_PREFIX", raising=False)
    monkeypatch.setattr(bs.os, "uname", lambda: type("U", (), {"sysname": "Darwin", "machine": "arm64"})())
    prefix = tmp_path / "heimdall"
    env = prefix / "base" / ".pixi" / "envs" / "default"           # the base as conda-forge's clang 23 leaves it
    (env / "etc" / "conda" / "activate.d").mkdir(parents=True)
    (env / "etc" / "conda" / "activate.d" / "activate-clang_osx-arm64.sh").write_text(
        '_tc_activation activate arm64-apple-darwin20.0.0- "CC,arm64-apple-darwin20.0.0-clang" '
        '"CXX,arm64-apple-darwin20.0.0-clang++"\n', encoding="utf-8")
    (env / "etc" / "conda" / "activate.d" / "activate-gfortran_osx-arm64.sh").write_text(
        '_tc_activation activate arm64-apple-darwin20.0.0- "FC,arm64-apple-darwin20.0.0-gfortran"\n', encoding="utf-8")
    (env / "conda-meta").mkdir()
    (env / "conda-meta" / "clang-23.1.0-default_h1234_0.json").write_text("{}", encoding="utf-8")
    newer = ["root.release=6.42.00", "fastjet.release=3.5.3", "yoda.release=2.1.5", "rivet.release=4.1.5",
             "madanalysis5.release=1.11.3"]                       # the Mac's own, as its machine.toml pins them
    bs.main(["--dry-run", f"machine={prefix}", "packages=@primary", *newer])
    script = capsys.readouterr().out
    thepeg = next(line for line in script.splitlines() if "./configure" in line and "/thepeg " in line)
    assert f"--with-gsl={env}" in thepeg and f"'LDFLAGS=-L{env}/lib -Wl,-rpath,{env}/lib -lc++'" in thepeg
    assert f"-p0 -i {bs.REPO}/recipes/packages/lhapdf/lhapdf-6.5.6-mac-python.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/yoda/yoda-2.1.5-mac-python.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/rivet/rivet-4.1.5-mac-python.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/hepmc3/hepmc3-3.3.1-iterator.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/fastjet/fastjet-3.5.3-iterator.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/fastjet/fastjet-3.5.3-siscone-thread-local-ranlux.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/root/root-mac-llvm-headers.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/root/root-6.42.00-mac-cstdlib.patch" in script
    assert f"-d {prefix}/stack/madanalysis5 -p0 -i {bs.REPO}/recipes/packages/madanalysis5/madanalysis5-1.11.3-algorithm.patch" in script
    assert f"-p0 -i {bs.REPO}/recipes/packages/qcdloop/qcdloop-1.9.0-mac-arm64.patch" in script
    qcdloop = next(line for line in script.splitlines() if "./configure" in line and "/qcdloop " in line)
    assert "FC=arm64-apple-darwin20.0.0-gfortran" in qcdloop and "F77=arm64-apple-darwin20.0.0-gfortran" in qcdloop
    whizard = next(line for line in script.splitlines() if "./configure" in line and "/whizard " in line)
    assert "FC=arm64-apple-darwin20.0.0-gfortran" in whizard
    assert "fortran_compiler=arm64-apple-darwin20.0.0-gfortran cpp_compiler=arm64-apple-darwin20.0.0-clang++" in script
    assert "-Druntime_cxxmodules=OFF" in next(line for line in script.splitlines()
                                              if line.startswith(f"cmake -S {prefix}/forge/src/root "))
    assert "-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23" in script
    assert "homebrew" not in script.lower() and "-rpath-link" not in script and "aarch64-apple-darwin" in script
    assert 'platforms = ["osx-arm64"]' in script and "clangxx_osx-arm64" in script and "gcc_linux-64" not in script


def test_the_base_carries_what_decks_need(bs):
    """The decks group, named for heimdall deck (retired, V212): poppler for a page's PNG (sheets, reports), pandoc."""
    assert {"pandoc", "poppler"} <= set(bs.read(bs.BASE_FILE)["base"]["tools"]["decks"])


# ── toolkits (recipes/toolkits/, doc:toolkits) ─────────────────────────────────────────────────

def test_every_toolkit_plans_and_names_only_packages(bs, tmp_path):
    _, _, packages = bs.options([f"machine={tmp_path}"])
    kits = bs.kit_files(tmp_path)
    assert {"standard", "lab", "bsm-recast", "heavy-flavour", "detector", "key4hep"} <= set(kits)
    for name in kits:
        (order, _), _, _ = planned(bs, tmp_path, f"packages=@{name}")
        assert order, name
        for package in order:                                        # each after what it needs
            assert all(order.index(n) < order.index(package) for n in packages[package].get("needs", []) if n in order)
    (lab, _), _, _ = planned(bs, tmp_path, "packages=@lab")
    (everything, _), _, _ = planned(bs, tmp_path, "packages=all")
    assert lab == everything and "hdf5" in lab                       # HDF5 in the lab set (the user's decision)
    (primary, _), _, _ = planned(bs, tmp_path, "packages=@primary")
    assert primary == [n for n in packages if n in {*everything, "hepmc2", "madanalysis5"}]   # the primary workflow:
                                                                    # ~/HEP's, MadAnalysis 5 and HepMC2, in the file's order
    (standard, _), _, _ = planned(bs, tmp_path, "packages=@standard")
    (core, _), _, _ = planned(bs, tmp_path, "packages=core")
    assert standard == core


def test_the_recipes_are_one_file_each_and_each_toolkit_one_more(bs):
    """Round 58 P3.1: recipes/packages/ holds every recipe, in order.toml's order; standard.toml is a toolkit only;
    the toolkits hold no recipe of their own."""
    standard, recipes = bs.read(REPO / "recipes" / "toolkits" / "standard.toml"), bs.shipped()
    assert len(recipes) >= 48 and set(standard) == {"description", "standard"} and standard["standard"] == {"core": True}
    assert list(recipes) == bs.read(bs.ORDER)["order"]
    for file in (REPO / "recipes" / "toolkits").glob("*.toml"):
        data = bs.read(file)
        assert set(data) <= bs.KIT_FIELDS, file.name
        assert set(data.get("packages", {})) <= set(recipes), file.name
    for name in ("heavy-ion", "data"):                               # HDF5 named where the user asked
        assert bs.read(REPO / "recipes" / "toolkits" / f"{name}.toml")["standard"]["hdf5"] is True
    assert not (REPO / "recipes" / "packages.toml").exists() and not (REPO / "recipes" / "toolkits.toml").exists()


def test_the_shells_package_list_is_the_recipes(bs):
    """env/packages.sh is generated from the recipes (make registry), so the shell's list cannot drift."""
    assert (REPO / "env" / "packages.sh").read_text(encoding="utf-8") == bs.packages_sh(), "run: make registry"
    text = bs.packages_sh()
    for folder in ("LHAPDF", "herwig7", "hdf5", "podio", "adept"):   # the isolated stacks' too
        assert f" {folder}" in text or f'"{folder}' in text
    assert "xrootd" not in text and "pdfsets" not in text


def test_every_stack_toml_library_is_a_recipe_or_the_systems(bs):
    """env/stack.toml stays written by hand (its hash keys flags.mk: an edit rebuilds every app and module);
    each of its entries is a recipe's library, or one the base provides."""
    import tomllib
    stack = tomllib.loads((REPO / "env" / "stack.toml").read_text(encoding="utf-8"))
    recipes = bs.shipped()
    conda = {"toml": "tomlplusplus", "zstd": "zstd", "zlib": "zlib"}             # the base's
    base = {e for group in bs.read(bs.BASE_FILE)["base"]["libraries"].values() for e in group}
    named = {"onnx": "onnxruntime", "madgraph": "madgraph5"}
    for entry in stack:
        if entry in conda:
            assert conda[entry] in base, entry
        else:
            assert named.get(entry, entry) in recipes, entry


def test_a_toolkit_brings_what_it_needs(bs, tmp_path):
    (order, added), _, _ = planned(bs, tmp_path, "packages=@heavy-flavour")
    assert order[-3:] == ["photospp", "tauolapp", "evtgen"]              # PHOTOS++ and TAUOLA++ before EvtGen
    assert "photospp" in added and "tauolapp" in added
    (mixed, _), _, _ = planned(bs, tmp_path, "packages=@data rivet")     # toolkits and names together
    assert {"highfive", "hepdata", "rivet", "hdf5"} <= set(mixed)
    (ions, _), _, _ = planned(bs, tmp_path, "packages=@heavy-ion")
    assert ions.index("hdf5") < ions.index("yoda")                       # YODA after HDF5: .yoda.h5


@pytest.mark.parametrize("arg", ["packages=@nope", "packages=@"])
def test_an_unknown_toolkit_is_refused(bs, tmp_path, arg):
    with pytest.raises(SystemExit):
        planned(bs, tmp_path, arg)


def test_external_packages_are_never_built(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=@key4hep @cms @fluka"])
    out = capsys.readouterr()
    fetched = [line for line in out.out.splitlines() if "curl -fL" in line]
    assert "# == key4hep" not in out.out and all("/pixi-" in line for line in fetched)   # but the base's pixi
    for name in ("key4hep", "cmssw", "fluka"):
        assert f"{name}: external" in out.err, name
    _, _, packages = bs.options([f"machine={tmp_path}"])
    assert all(p.get("how") for p in packages.values() if p["kind"] == "external")


def test_new_recipes_say_so_and_bring_their_base_packages(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=@detector"])           # the base: conda-forge's names
    out = capsys.readouterr()
    assert "dd4hep 01-38  (a recipe not yet proven by a build)" in out.err
    manifest = out.out
    assert 'eigen = "*"' in manifest and 'nlohmann_json = "*"' in manifest and 'xerces-c = "*"' in manifest
    _, _, packages = bs.options([f"machine={tmp_path}"])
    proven = [n for n, p in packages.items() if p.get("group") in ("core", "extra")]
    assert not [n for n in proven if packages[n].get("status", "proven") != "proven"]   # the lab PC's defaults are proven
    assert packages["root"]["release"] == "6.40.04" and packages["fastjet"]["release"] == "3.5.0"   # its releases


# ── isolated toolkits, and a machine's own (<Himinbjorg>/toolkits/) ──────────────────────────

def test_an_isolated_toolkit_builds_a_stack_of_its_own(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=@key4hep-src"])
    script = capsys.readouterr().out
    base = prefix / "stacks" / "key4hep-src"
    root = next(line for line in script.splitlines() if line.startswith(f"cmake -S {prefix}/forge/src/root "))  # forge/src/ is shared
    assert f"-DCMAKE_INSTALL_PREFIX={base}/stack/root" in root and "-DCMAKE_CXX_STANDARD=20" in root
    assert f"pixi install --manifest-path {base}/base/pixi.toml" in script      # a base of its own
    assert f"{prefix}/forge/pixi/bin/pixi" in script                            # one pixi per machine
    assert "-DGEANT4_BUILD_CXXSTD=20" in script                     # the toolkit's [packages.geant4]
    assert f"cat > {base}/gjallarhorn.sh" in script and "HEIMDALL_STACK_REQUEST=key4hep-src" in script
    assert f"{prefix}/stack/" not in script                           # the default stack is not touched


def test_the_default_stack_keeps_cxx17(bs, tmp_path):
    (_, _), _, c = planned(bs, tmp_path, "packages=@detector")
    assert c["cxx_std"] == 17 and c["stack"] == "" and c["inst"] == str(tmp_path.resolve() / "stack")


def write_kit(root, name, text):
    (root / "toolkits").mkdir(parents=True, exist_ok=True)
    (root / "toolkits" / f"{name}.toml").write_text(text, encoding="utf-8")


def test_a_machines_toolkit_extends_one_takes_one_out_and_adds_a_recipe(bs, tmp_path, capsys):
    """06_Plan 3.2's row: <machine>/toolkits/mine.toml, extends = "lab", one package off, one recipe added."""
    write_kit(tmp_path, "mine", 'description = "mine"\nextends = "lab"\n[standard]\nsherpa = false\n'
              '[packages.rivet]\nrelease = "4.1.4"\n'
              '[packages.mygen]\nrelease = "1.2"\nurl = "https://example.org/mygen-{release}.tar.gz"\n'
              'kind = "cmake"\nneeds = ["hepmc3"]\n')
    before = sorted(p.relative_to(REPO) for p in (REPO / "recipes").rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    (order, _), packages, _ = planned(bs, tmp_path, "packages=@mine")
    (lab, _), _, _ = planned(bs, tmp_path, "packages=@lab")
    assert "sherpa" not in order and order[-1] == "mygen" and set(order) == set(lab) - {"sherpa"} | {"mygen"}
    assert packages["rivet"]["release"] == "4.1.4"
    bs.main(["--list", "@mine", f"machine={tmp_path}"])
    out = capsys.readouterr().out
    assert "@lab: all" in out and "@mine: its recipe" in out and "release ← @mine" in out
    bs.main(["--toolkits", f"machine={tmp_path}"])
    assert f"this machine's ({tmp_path / 'toolkits' / 'mine.toml'})" in capsys.readouterr().out
    after = sorted(p.relative_to(REPO) for p in (REPO / "recipes").rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    assert before == after                                             # Heimdall's tree untouched


def test_a_machines_toolkit_of_a_shipped_name_is_used_and_may_extend_it(bs, tmp_path, capsys):
    write_kit(tmp_path, "lab", 'description = "the lab, without ONNX"\nextends = "lab"\n[standard]\nonnxruntime = false\n')
    (order, _), _, _ = planned(bs, tmp_path, "packages=@lab")
    (everything, _), _, _ = planned(bs, tmp_path, "packages=all")
    assert order == [n for n in everything if n != "onnxruntime"]
    bs.main(["--toolkits", f"machine={tmp_path}"])
    assert "over Heimdall's" in capsys.readouterr().out


@pytest.mark.parametrize("name, text, message", [
    ("mine", '[standard]\ncore = true\n[settings]\ncxx_std = 20\n', "must be isolated"),
    ("mine", 'colour = "red"\n', "no key colour"),
    ("mine", '[standard]\nnope = true\n', "no group or package 'nope'"),
    ("mine", '[standard]\ncore = "yes"\n', "true or false"),
    ("mine", 'extends = "mine2"\n', "no toolkit 'mine2'"),
    ("mine", '[packages.rivet]\nrelaese = "1"\n', "no key 'relaese'"),
    ("mine", '[settings]\npackages = "all"\n', "no key 'packages'"),
    ("standard", '[standard]\ncore = true\n', "@standard is Heimdall's recipes"),
])
def test_a_bad_toolkit_is_refused(bs, tmp_path, name, text, message):
    write_kit(tmp_path, name, text)
    with pytest.raises(SystemExit, match=message):
        planned(bs, tmp_path, f"packages=@{name}")


def test_toolkits_that_go_round_are_refused(bs, tmp_path):
    write_kit(tmp_path, "a", 'extends = "b"\n')
    write_kit(tmp_path, "b", 'extends = "a"\n')
    with pytest.raises(SystemExit, match="go round"):
        planned(bs, tmp_path, "packages=@a")


def test_extending_an_isolated_toolkit_is_isolated(bs, tmp_path):
    write_kit(tmp_path, "gpu-mine", 'extends = "gpu-sim"\n[standard]\ng4hepem = true\n')
    (_, _), _, c = planned(bs, tmp_path, "packages=@gpu-mine")
    assert c["stack"] == "gpu-mine" and c["cxx_std"] == 20


def test_one_isolated_stack_per_run(bs, tmp_path):
    with pytest.raises(SystemExit):
        planned(bs, tmp_path, "packages=@key4hep-src @gpu-sim")
    with pytest.raises(SystemExit):
        planned(bs, tmp_path, "_stack=sneaky")                       # the internal key is not a setting


# ── downloads ───────────────────────────────────────────

def a_tarball() -> bytes:
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w:gz") as tar:
        data = b"x" * 200_000
        info = tarfile.TarInfo("pkg-1/big.txt")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    return raw.getvalue()


@pytest.fixture
def server():
    """A local web server: /good.tgz an archive, /page.tgz a web page with status 200, /short.tgz an
    archive cut off after a third (its Content-Length says the whole), /ranged.tgz honours Range."""
    body = a_tarball()
    hits: dict[str, int] = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            hits[self.path] = hits.get(self.path, 0) + 1
            if self.path == "/good.tgz":
                self._send(200, body)
            elif self.path == "/page.tgz":
                self._send(200, b"<!DOCTYPE html><html>no such release</html>")
            elif self.path == "/short.tgz":
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body[: len(body) // 3])
            elif self.path == "/ranged.tgz":
                start = int(self.headers.get("Range", "bytes=0-").split("=")[1].rstrip("-") or 0)
                if hits[self.path] == 1:                              # the first answer stops half-way
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body[: len(body) // 2])
                else:
                    self._send(206 if start else 200, body[start:])
            else:
                self._send(404, b"not here")

        def _send(self, code, data):
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}", body, hits
    httpd.shutdown()


def test_a_web_page_and_a_cut_off_file_are_not_archives(bs, tmp_path):
    page, short, good = tmp_path / "page.tgz", tmp_path / "short.tgz", tmp_path / "good.tgz"
    page.write_bytes(b"<!DOCTYPE html><html></html>")
    body = a_tarball()
    short.write_bytes(body[: len(body) // 3])
    good.write_bytes(body)
    assert "web page" in bs.archive_problem(page)
    assert "cut off" in bs.archive_problem(short)
    assert bs.archive_problem(good) is None
    assert "sha256 differs" in bs.archive_problem(good, "0" * 64)
    assert bs.archive_problem(good, bs.sha256_of(good)) is None


def test_downloads_try_mirrors_refuse_pages_and_resume(bs, tmp_path, server, monkeypatch):
    base, body, hits = server
    monkeypatch.setattr(bs, "BACKOFF", 0)
    shell = bs.Shell(False, {})
    first = tmp_path / "a.tgz"
    bs.fetch([(first, [f"{base}/page.tgz", f"{base}/missing.tgz", f"{base}/good.tgz"], "")], shell)
    assert first.read_bytes() == body                                # the page refused, the 404 skipped, the mirror taken
    resumed = tmp_path / "b.tgz"
    bs.fetch([(resumed, [f"{base}/ranged.tgz"], "")], shell)
    assert resumed.read_bytes() == body and hits["/ranged.tgz"] == 2   # the second request resumed the first
    with pytest.raises(SystemExit):
        bs.fetch([(tmp_path / "c.tgz", [f"{base}/page.tgz"], "")], shell)
    assert not (tmp_path / "c.tgz").exists()
    damaged = tmp_path / "d.tgz"                                     # an archive left cut off by an earlier run
    damaged.write_bytes(body[:1000])
    bs.fetch([(damaged, [f"{base}/good.tgz"], "")], shell)
    assert damaged.read_bytes() == body


def test_each_download_settles_as_a_line(bs, tmp_path, server, monkeypatch, capsys):
    """Off a terminal (pytest's stderr), the downloads' progress is a settled line per file: its size and check."""
    base, body, _ = server
    bs.fetch([(tmp_path / "a.tgz", [f"{base}/good.tgz"], "")], bs.Shell(False, {}))
    err = capsys.readouterr().err
    assert "  ✓ a.tgz" in err and "an archive (no sha256 to check)" in err and "four at a time" in err


def test_a_short_answer_is_retried_then_refused(bs, tmp_path, server, monkeypatch):
    base, _, hits = server
    monkeypatch.setattr(bs, "BACKOFF", 0)
    assert "IncompleteRead" in bs.download(tmp_path / "s.tgz", f"{base}/short.tgz")
    assert hits["/short.tgz"] == bs.ATTEMPTS


def test_the_dry_run_prints_the_whole_build_unless_resumed(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    stamps = prefix / "stack" / ".stamps"
    stamps.mkdir(parents=True)
    (stamps / f"hepmc3-{release('hepmc3')}").touch()
    bs.main(["--dry-run", f"machine={prefix}", "packages=rivet"])
    whole = capsys.readouterr().out
    assert "# == hepmc3" in whole and "--retry-all-errors" in whole and "-C -" in whole
    assert f"cedar-tools.web.cern.ch/downloads/Rivet-{release('rivet')}.tar.gz" in whole and "yoda.hepforge.org" in whole
    bs.main(["--dry-run", "--resume", f"machine={prefix}", "packages=rivet"])
    assert "# == hepmc3" not in capsys.readouterr().out


def test_pythia_and_rivet_come_from_where_they_live_now(bs, tmp_path):
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    assert bs.urls_of("pythia8", packages["pythia8"], c)[0].startswith("https://pythia.org/releases/pythia83/")
    assert bs.urls_of("rivet", packages["rivet"], c)[0].startswith("https://cedar-tools.web.cern.ch/")
    assert "pdfsets" in packages["whizard"]["needs"]                 # its LHAPDF needs CT10 and cteq6l1 first


# ── a clean build environment, the preflight, explicit options (phase 1.2) ─────────────────────

def test_the_build_leaves_another_stack_out(bs, tmp_path, monkeypatch):
    other = tmp_path / "old" / "bin"
    other.mkdir(parents=True)
    (other / "root-config").touch()
    monkeypatch.setenv("PATH", f"{other}:/usr/bin:/bin")
    monkeypatch.setenv("ROOTSYS", str(tmp_path / "old"))
    monkeypatch.setenv("LD_LIBRARY_PATH", str(tmp_path / "old" / "lib"))
    monkeypatch.setenv("LC_ALL", "C")
    (_, _), _, c = planned(bs, tmp_path)
    env, dropped = bs.clean_environment(c)
    assert "ROOTSYS" not in env and "LD_LIBRARY_PATH" not in env and env["LC_ALL"] == "C"
    assert env["PATH"] == "/usr/bin:/bin"
    assert "ROOTSYS" in dropped and f"PATH:{other}" in dropped


def test_the_build_keeps_openmpis_root_permission(bs, tmp_path, monkeypatch):
    """An image builds as root (--fakeroot): heimdall.def allows OpenMPI's mpirun as root, and its check must see it."""
    monkeypatch.setenv("OMPI_ALLOW_RUN_AS_ROOT", "1")
    monkeypatch.setenv("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")
    monkeypatch.setenv("OMPI_MCA_btl", "self")                       # any other of OpenMPI's settings is not the build's
    (_, _), _, c = planned(bs, tmp_path)
    env, _ = bs.clean_environment(c)
    assert env["OMPI_ALLOW_RUN_AS_ROOT"] == env["OMPI_ALLOW_RUN_AS_ROOT_CONFIRM"] == "1" and "OMPI_MCA_btl" not in env


def test_a_mac_build_goes_through_install_sh(bs, tmp_path, monkeypatch):
    """On macOS the platform's fixes are laid by themselves; Xcode's check and the Python are install.sh's."""
    monkeypatch.setattr(bs, "MAC", True)
    monkeypatch.delenv("HEIMDALL_INSTALL_SH", raising=False)
    _, s, packages = bs.options([f"machine={tmp_path}"])
    assert "platform mac" in s["_layers"] and "-Dcocoa=ON" in packages["root"]["extra"]
    with pytest.raises(SystemExit) as stop:
        bs.preflight(s, bs.context(s), [])
    assert "./install.sh --yes" in str(stop.value)
    monkeypatch.setenv("HEIMDALL_INSTALL_SH", "1")
    monkeypatch.setattr(bs.shutil, "which", lambda name: None if name == "brew" else "/usr/bin/" + name)
    bs.preflight(s, bs.context(s), [])                              # through install.sh: no stop


def test_a_platform_is_laid_only_where_it_is(bs, tmp_path):
    _, s, packages = bs.options([f"machine={tmp_path}"])
    assert "platform mac" not in s.get("_layers", []) and "extra" not in packages["root"]
    with pytest.raises(SystemExit, match="no platform 'nope'"):
        bs.options(["--platform", "nope", f"machine={tmp_path}"])


def test_yoda_takes_hdf5_only_from_the_stack(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=yoda"])
    alone = next(line for line in capsys.readouterr().out.splitlines() if "./configure" in line and "/yoda " in line)
    assert "--disable-h5" in alone and "--enable-h5" not in alone
    bs.main(["--dry-run", f"machine={prefix}", "packages=yoda hdf5"])
    script = capsys.readouterr().out
    assert script.index("# == hdf5") < script.index("# == yoda")    # the optional one first
    yoda = next(line for line in script.splitlines() if "./configure" in line and "/yoda " in line)
    assert yoda.index("--disable-h5") < yoda.index("--enable-h5")   # the later wins
    assert f"--with-hdf5={prefix}/stack/hdf5/bin/plain-h5cc" in yoda
    assert "plain-h5cc".endswith("h5cc")          # YODA's ax_lib_hdf5.m4: the name says "serial", else h5 is off
    assert f"hdf5-{release('hdf5')}.tar.gz -C" in script and "--strip-components=2" in script
    assert "recipes/helpers/h5cc_plain.py" in script


def test_h5cc_plain_answers_in_one_line_each(tmp_path):
    install = tmp_path / "hdf5"
    (install / "bin").mkdir(parents=True)
    subprocess.run(["python3", str(REPO / "recipes/helpers/h5cc_plain.py"), str(install), "2.2.0"], check=True,
                   capture_output=True)
    show = subprocess.run([str(install / "bin/plain-h5cc"), "-showconfig"], capture_output=True, text=True, encoding="utf-8").stdout
    assert show.splitlines() == ["HDF5 Version: 2.2.0", f"Installation point: {install}", "Extra libraries: -lz"]
    assert subprocess.run([str(install / "bin/plain-h5cc"), "-show"], capture_output=True, text=True, encoding="utf-8").stdout.strip() \
        == f"cc -I{install}/include -L{install}/lib -lhdf5"


# ── stamps, rebuilds, overrides, the ABI guard, the Mac's fixes (phase 1.3) ────────────────────

def stamped(bs, prefix, name, content=None, packages=None, c=None):
    _, s, packages = bs.options([f"machine={prefix}"]) if packages is None else (None, None, packages)
    c = c or bs.context(s)
    file = bs.stamp(name, packages[name], c)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(bs.digest(name, packages[name], c) if content is None else content, encoding="utf-8")
    return packages, c


def test_a_stamp_knows_the_recipe_it_was_built_with(bs, tmp_path):
    packages, c = stamped(bs, tmp_path, "fastjet")
    assert bs.state("fastjet", packages["fastjet"], c) == "built"
    packages["fastjet"]["args"] = [*packages["fastjet"]["args"], "--enable-extra"]
    assert bs.state("fastjet", packages["fastjet"], c) == "changed"
    stamped(bs, tmp_path, "hepmc3", content="", packages=packages, c=c)
    assert bs.state("hepmc3", packages["hepmc3"], c) == "built (no digest)"
    bs.building("root", packages["root"], c).touch()
    assert bs.state("root", packages["root"], c) == "failed" and not bs.present("root", packages["root"], c)
    (Path(c["inst"]) / "yoda").mkdir()
    assert bs.state("yoda", packages["yoda"], c) == "installed"


def test_a_stamp_keeps_its_builds_minutes_under_the_digest(bs, tmp_path):
    """The digest is the stamp's first line; `minutes=<n>` under it is the next build's estimate, unless the recipe
    gives `minutes`."""
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    p = packages["fastjet"]
    assert bs.estimate("fastjet", p, c) is None
    stamped(bs, tmp_path, "fastjet", content=f"{bs.digest('fastjet', p, c)}\nminutes=4.5\n", packages=packages, c=c)
    assert bs.state("fastjet", p, c) == "built" and bs.estimate("fastjet", p, c) == 4.5
    assert bs.estimate("fastjet", {**p, "minutes": 7}, c) == 7.0


@pytest.mark.parametrize("argv, said", [
    (["tar", "xf", "a.tgz"], "unpack"), (["patch", "-d", "x", "-p0", "-i", "/r/fastjet-3.5.0-a.patch"], "patch fastjet-3.5.0-a.patch"),
    (["./configure", "--prefix=x"], "configure"), (["cmake", "-S", "s", "-B", "b"], "configure"),
    (["make", "-j4"], "compile"), (["cmake", "--build", "b", "-j4"], "compile"),
    (["make", "install"], "install"), (["cmake", "--install", "b"], "install"), (["sh", "-c", "x"], "sh")])
def test_each_build_command_names_its_stage(bs, argv, said):
    assert bs.stage(argv) == said


def test_installed_is_used_failed_is_built_again(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    _, s, packages = bs.options([f"machine={prefix}"])
    c = bs.context(s)
    (Path(c["inst"]) / "fastjet").mkdir(parents=True)                # installed some other way: used
    stamped(bs, prefix, "hepmc3", packages=packages, c=c)
    bs.building("python", packages["python"], c).touch()             # an attempt that did not finish
    bs.main(["--dry-run", "--resume", f"machine={prefix}", "packages=fastjet hepmc3 python"])
    script = capsys.readouterr().out
    assert "# == fastjet" not in script and "# == hepmc3" not in script and "# == python" in script


def test_rebuild_takes_what_depends_on_it(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    _, s, packages = bs.options([f"machine={prefix}"])
    c = bs.context(s)
    for name in ("python", "lhapdf", "hepmc3", "fastjet", "thepeg", "herwig", "rivet"):
        stamped(bs, prefix, name, packages=packages, c=c)
    assert bs.rebuild_set(["thepeg"], packages, c) == ["thepeg", "herwig"]
    bs.main(["--dry-run", "--resume", "--rebuild", "thepeg", f"machine={prefix}"])
    script = capsys.readouterr().out
    assert "# == thepeg" in script and "# == herwig" in script and "# == rivet" not in script
    with pytest.raises(SystemExit):
        bs.main(["--dry-run", "--rebuild", "nope", f"machine={prefix}"])


def test_rebuild_all_rebuilds_set_or_installed_and_refuses_rebuild_all_word(bs, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bs, "MAC", False)
    prefix = tmp_path / "heimdall"
    _, s, packages = bs.options([f"machine={prefix}"])
    c = bs.context(s)
    for name in ("python", "lhapdf", "pdfsets", "hepmc3", "fastjet", "pythia8"):
        stamped(bs, prefix, name, packages=packages, c=c)
    capsys.readouterr()

    # 1. packages= given: rebuilds every non-ready-made, non-external package in the planned order (including python & pdfsets)
    bs.main(["--dry-run", "--resume", f"machine={prefix}", "packages=@primary", "--rebuild-all"])
    script = capsys.readouterr().out
    (_, s_primary, p_primary) = bs.options([f"machine={prefix}", "packages=@primary"])
    order, _ = bs.plan(s_primary, p_primary, bs.context(s_primary))
    expected = [n for n in order if not bs.ready_made(p_primary[n]) and p_primary[n]["kind"] != "external"]
    assert "python" in expected and "pdfsets" in expected
    for name in expected:
        assert f"# == {name}" in script

    # 2. packages= omitted: rebuilds every non-ready-made, non-external installed or failed package, skipping absent ones
    partial = tmp_path / "partial"
    _, sp, pp = bs.options([f"machine={partial}"])
    cp = bs.context(sp)
    for name in ("python", "lhapdf", "qcdloop"):
        stamped(bs, partial, name, packages=pp, c=cp)
    bs.building("fastjet", pp["fastjet"], cp).touch()
    capsys.readouterr()
    bs.main(["--dry-run", "--resume", f"machine={partial}", "--rebuild-all"])
    partial_script = capsys.readouterr().out
    assert all(f"# == {name}" in partial_script for name in ("python", "lhapdf", "fastjet", "qcdloop"))
    assert "# == rivet" not in partial_script and "# == pythia8" not in partial_script

    # 3. packages= omitted on an empty prefix: reports nothing installed and does not fall back to core
    empty = tmp_path / "empty"
    capsys.readouterr()
    bs.main(["--dry-run", "--resume", f"machine={empty}", "--rebuild-all"])
    captured = capsys.readouterr()
    assert captured.out == "" and "nothing is installed to rebuild" in captured.err

    # 4. --rebuild all (space, not --rebuild-all) is still refused as an unknown package
    with pytest.raises(SystemExit) as stop:
        bs.main(["--dry-run", "--rebuild", "all", f"machine={prefix}"])
    assert "no package 'all'" in str(stop.value)


def test_overrides_append_and_reach_the_environment(bs, tmp_path, monkeypatch):
    _, s, packages = bs.options(["--platform", "mac", f"machine={tmp_path}",
                                 "root.extra+=-Dfoo=ON", "thepeg.extra+='LDFLAGS=-L/x -lc++'",
                                 "delphes.env.EXTRA=1", "env.MY_FLAG=yes", "pdf_sets=CT10,cteq6l1"])
    assert packages["root"]["extra"][-1] == "-Dfoo=ON" and "-Dcocoa=ON" in packages["root"]["extra"]
    assert packages["thepeg"]["extra"][-1] == "LDFLAGS=-L/x -lc++"
    assert packages["delphes"]["env"] == {"PYTHIA8": "{dir_pythia8}", "EXTRA": "1"}
    assert s["env"]["MY_FLAG"] == "yes" and s["pdf_sets"] == ["CT10", "cteq6l1"]


def test_the_build_s_library_path_has_lib64_as_the_shell_s_does(bs, monkeypatch):
    """CMake installs into lib64/ on a RHEL-like OS: a package checked against HepMC3 there must find it."""
    monkeypatch.setattr(bs, "MAC", False)
    paths, _ = bs.environment({"env": {}}, {"inst": "/S", "venv": "/V", "py": "3.12"}, {"hepmc3": {"kind": "cmake"}})
    assert paths["LD_LIBRARY_PATH"] == ["/S/hepmc3/lib", "/S/hepmc3/lib64"]
    assert "lib64" in (bs.REPO / "env" / "heimdall_env.sh").read_text(encoding="utf-8")


def test_a_cmake_install_goes_into_lib_never_lib64(bs, tmp_path, capsys):
    """What needs HepMC3 names hepmc3/lib: Pythia's configure, ThePEG's, rivet-build's flags."""
    bs.main(["--dry-run", f"machine={tmp_path / 'heimdall'}", "packages=hepmc3"])
    [line] = [x for x in capsys.readouterr().out.splitlines() if x.lstrip().startswith("cmake -S") and "/hepmc3" in x]
    assert "-DCMAKE_INSTALL_LIBDIR=lib " in line


def test_another_cxx_standard_on_a_built_stack_is_refused(bs, tmp_path):
    prefix = tmp_path / "heimdall"
    stamps = prefix / "stack" / ".stamps"
    stamps.mkdir(parents=True)
    (stamps / "cxx_std").write_text("17\n", encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        bs.main([f"machine={prefix}", "cxx_std=20", "packages=fastjet"])
    assert "would mix ABIs" in str(stop.value)


def test_the_macs_fixes_are_recipe_lines(bs, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bs, "MAC", True)
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=@primary"])
    lines = capsys.readouterr().out.splitlines()
    thepeg = next(line for line in lines if "./configure" in line and "/thepeg " in line)
    env = prefix / "base" / ".pixi" / "envs" / "default"
    for part in ("THEPEG_DYNAMIC_TYPE_INFO_BUG", "_LIBCPP_ENABLE_CXX17_REMOVED_BINDERS", f"--with-gsl={env}", "-lc++'"):
        assert part in thepeg, part
    herwig = next(line for line in lines if "./configure" in line and "/herwig " in line)
    assert "-fdefault-integer-8" in herwig and "THEPEG_DYNAMIC_TYPE_INFO_BUG" in herwig
    whizard = next(line for line in lines if "./configure" in line and "/whizard " in line)
    assert "CXXLIBS=-lc++" in whizard


def test_a_failure_shows_its_errors_first(bs, tmp_path):
    log = tmp_path / "x.log"
    log.write_text("\n".join(["checking things", *(f"warning: noise {i}" for i in range(200)),
                               "../include/ThePEG/Repository/RandomGenerator.h:15:10: fatal error: 'gsl/gsl_rng.h' file not found",
                               *(f"warning: more noise {i}" for i in range(50)), "make: *** [Makefile:444: all-recursive] Error 1"]), encoding="utf-8")
    excerpt = bs.failure_excerpt(log)
    assert excerpt.startswith("the first errors:") and "gsl/gsl_rng.h" in excerpt
    assert excerpt.index("gsl/gsl_rng.h") < excerpt.index("the log's end:")


# ── after an OS upgrade (phase 2.3) ────────────────────────────────────────────────────────────

def test_rebuild_broken_takes_what_lost_a_library_and_what_needs_it(bs, tmp_path, monkeypatch, capsys):
    prefix = tmp_path / "heimdall"
    _, s, packages = bs.options([f"machine={prefix}"])
    c = bs.context(s)
    for name in ("python", "lhapdf", "hepmc3", "fastjet", "root", "delphes", "rivet"):
        stamped(bs, prefix, name, packages=packages, c=c)
        (Path(c["inst"]) / packages[name].get("install", name)).mkdir(parents=True, exist_ok=True)

    class Scan:
        def problems(self, name, entries):
            return []

        def scan(self, folder):
            return (3, ["libgsl.so.27 (libMathMore.so)"]) if folder.name == "root" else (3, [])

    monkeypatch.setattr(bs, "checker", lambda: Scan())
    assert bs.broken(packages, c) == {"root": ["libgsl.so.27 (libMathMore.so)"]}
    bs.main(["--dry-run", "--resume", "--rebuild-broken", f"machine={prefix}"])
    out = capsys.readouterr()
    assert "root: needs libgsl.so.27" in out.err
    assert "# == root" in out.out and "# == delphes" in out.out and "# == rivet" not in out.out


# ── the conda base (doc:base) ───────────────────────────────────────────────────────────────

def a_base(c, **installed):
    """A base as pixi leaves it, for the tests: conda-meta/<name>-<version>-<build>.json for each."""
    meta = Path(c["base"]) / "conda-meta"
    meta.mkdir(parents=True, exist_ok=True)
    for file in meta.glob("*.json"):
        file.unlink()
    for name, version in installed.items():
        (meta / f"{name.replace('_', '-') if name in ('lz4_c', 'fastjet_cxx') else name}-{version}-h0_0.json").write_text("{}", encoding="utf-8")


def test_the_manifest_is_the_base_list_the_python_packages_and_the_runs_recipes(bs, tmp_path):
    (order, _), packages, c = planned(bs, tmp_path, "packages=@tuning", "base_packages=scipy 'gsl 2.8.*'",
                                      "python_packages+=pandas")
    text = bs.manifest_text(order, packages, c)
    import tomllib
    manifest = tomllib.loads(text)
    deps = manifest["dependencies"]
    assert manifest["workspace"]["channels"] == ["conda-forge"] and manifest["workspace"]["platforms"] == [c["conda_platform"]]
    assert list(deps)[0] == "python" and deps["python"] == "3.12.*"
    assert deps["gxx_linux-64"] == "15.*" and deps["sysroot_linux-64"] == "*"    # this platform's compilers;
    # the sysroot the newest the solve allows: a ready-made ROOT pins 2.17
    assert deps["tomli-w"] == "*" and deps["matplotlib-base"] == "*" and deps["pandas"] == "*"   # conda-forge's names
    assert deps["eigen"] == "*"                                                # professor's own (`base`)
    assert deps["scipy"] == "*" and deps["gsl"] == "2.8.*"                     # base_packages; a spec wins over "*"
    assert "clangxx_osx-arm64" not in deps and "rivet" not in deps            # rivet is built here
    assert text.isascii() and text.startswith("# base/pixi.toml")


def test_the_base_gives_the_unprefixed_binutils(bs, tmp_path, monkeypatch):
    """MadGraph's OneLOop (create.py) runs a bare `ar`: conda's compilers give only x86_64-conda-linux-gnu-ar, and an
    image's OS none (its build failed at madgraph, round 46 P12.6); the lab PC's /usr/bin/ar had hidden it. On macOS,
    cctools provides Darwin ar/ranlib without GNU binutils clobbering it."""
    import tomllib
    monkeypatch.setattr(bs, "MAC", False)
    monkeypatch.setattr(bs.os, "uname", lambda: type("U", (), {"sysname": "Linux", "machine": "x86_64"})())
    (order, _), packages, c = planned(bs, tmp_path)
    deps = tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]
    assert deps["binutils"] == "*" and deps["libuuid"] == "*"
    monkeypatch.setattr(bs, "MAC", True)
    monkeypatch.setattr(bs.os, "uname", lambda: type("U", (), {"sysname": "Darwin", "machine": "arm64"})())
    (order_mac, _), packages_mac, c_mac = planned(bs, tmp_path)
    deps_mac = tomllib.loads(bs.manifest_text(order_mac, packages_mac, c_mac))["dependencies"]
    assert deps_mac["cctools"] == "*" and "binutils" not in deps_mac and "libuuid" not in deps_mac


def test_madanalysis5_brings_six_and_requests_into_the_base(bs, tmp_path):
    """MadAnalysis5 imports six (madanalysis/enumeration) and requests (its update check, which a missing one breaks
    with an UnboundLocalError): hpc's base lacked both and its build stopped at each (round 46 P12.0); the lab PC's
    and the image's had them only through other packages."""
    import tomllib
    (order, _), packages, c = planned(bs, tmp_path, "packages=madanalysis5")
    deps = tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]
    assert deps["six"] == "*" and deps["requests"] == "*"


def test_glibc_the_base_floor_is_written_only_when_given(bs, tmp_path):
    """Design 19 P3 step 1: base_glibc as the manifest's system-requirements; unset, none (pixi's 2.28, as before)."""
    import tomllib
    (order, _), packages, c = planned(bs, tmp_path, "base_glibc=2.17")
    manifest = tomllib.loads(bs.manifest_text(order, packages, c))
    assert manifest["system-requirements"]["libc"] == {"family": "glibc", "version": "2.17"} and manifest["dependencies"]
    (order, _), packages, c = planned(bs, tmp_path)
    assert "system-requirements" not in tomllib.loads(bs.manifest_text(order, packages, c))


def test_from_conda_forge_takes_what_conda_forge_carries_ready_made(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=@lab", "from=conda-forge"])
    out = capsys.readouterr()
    import tomllib
    deps = tomllib.loads(out.out.split("pixi.toml <<'EOF'\n")[1].split("EOF\n")[0])["dependencies"]
    for name in ("root", "rivet", "yoda", "hepmc3", "lhapdf", "fastjet-cxx", "fastjet-contrib", "pythia8", "herwig",
                 "thepeg", "sherpa", "delphes", "geant4", "hdf5", "onnxruntime-cpp"):
        assert name in deps, name
    for name in ("root", "rivet", "pythia8", "herwig"):
        assert f"{name}: ready-made from conda-forge" in out.err and f"# == {name}" not in out.out, name
    for name in ("madgraph5", "whizard", "pdfsets"):                           # not on conda-forge: built here
        assert f"# == {name}" in out.out, name
    whizard = next(line for line in out.out.splitlines() if "./configure" in line and "/whizard " in line)
    env = prefix / "base" / ".pixi" / "envs" / "default"
    assert f"--with-hepmc={env}" in whizard and f"--with-pythia8={env}" in whizard   # {dir_…}: the base's
    assert f"fastjet-{release('fastjet')}" not in out.out and f"root_v{release('root')}" not in out.out          # nothing ready-made is fetched
    bs.main(["--list", "@standard", "from=conda-forge", f"machine={prefix}"])
    listing = capsys.readouterr().out
    assert any(line.startswith("root ") and " conda " in line for line in listing.splitlines())
    assert "base:    conda-forge, not made yet" in listing


def test_a_ready_made_package_brings_what_it_needs_ready_made_too(bs, tmp_path):
    """Two FastJets, conda-forge's under a ready-made Rivet and the stack's, would be one too many."""
    with pytest.raises(SystemExit, match="rivet from conda-forge brings its own fastjet-cxx, and fastjet would be built"):
        bs.main(["--dry-run", f"machine={tmp_path}", "packages=rivet", "rivet.from=conda-forge",
                 "yoda.from=conda-forge", "hepmc3.from=conda-forge"])
    with pytest.raises(SystemExit, match="names no conda package"):
        bs.options([f"machine={tmp_path}", "whizard.from=conda-forge"])
    with pytest.raises(SystemExit, match="from is"):
        bs.options([f"machine={tmp_path}", "root.from=brew"])


def test_from_conda_forge_is_every_recipe_with_a_conda_package_but_one_given_its_own(bs, tmp_path):
    _, s, packages = bs.options([f"machine={tmp_path}", "from=conda-forge", "madgraph5.from=source", "root.from=source"])
    assert packages["fastjet"]["from"] == "conda-forge" and packages["root"]["from"] == "source"
    assert "from" not in packages["whizard"]                                    # no conda package: built here
    with pytest.raises(SystemExit, match="from is 'source' or 'conda-forge', not 'brew'"):
        bs.options([f"machine={tmp_path}", "from=brew"])


def test_a_ready_made_package_is_where_conda_forge_put_it(bs, tmp_path):
    (order, _), packages, c = planned(bs, tmp_path, "packages=core", "from=conda-forge")
    assert c["dir_root"] == c["base"] == c["venv"] and c["dir_rivet"] == c["base"]
    assert bs.state("root", packages["root"], c) == ""                       # not in the base yet
    a_base(c, root="6.40.04", python="3.12.15")
    c = bs.context(bs.options([f"machine={tmp_path}", "packages=core", "from=conda-forge"])[1])
    assert bs.state("root", packages["root"], c) == "ready-made" and bs.present("root", packages["root"], c)
    assert bs.scope("root", packages["root"], c)["install"] == c["base"]
    (order, _), packages, c = planned(bs, tmp_path, "packages=rivet")
    assert c["dir_fastjet"] == f"{c['inst']}/fastjet" and c["dir_lhapdf"] == f"{c['inst']}/LHAPDF"


def test_a_change_in_the_bases_libraries_marks_what_was_built_on_them(bs, tmp_path):
    """A stamp holds the base's libraries (doc:base): gsl's build changing makes every package built
    here "changed"; pandoc's (a tool) changes nothing; a base not made yet has none."""
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    a_base(c, python="3.12.15", gsl="2.8", pandoc="3.12.1", libstdcxx="15.3.0")
    c = bs.context(s)
    stamped(bs, tmp_path, "fastjet", packages=packages, c=c)
    assert c["base_hash"] and bs.state("fastjet", packages["fastjet"], c) == "built"
    a_base(c, python="3.12.15", gsl="2.8", pandoc="3.13.0", libstdcxx="15.3.0")
    assert bs.state("fastjet", packages["fastjet"], bs.context(s)) == "built"
    a_base(c, python="3.12.15", gsl="2.9", pandoc="3.13.0", libstdcxx="15.3.0")
    assert bs.state("fastjet", packages["fastjet"], bs.context(s)) == "changed"
    _, new, _ = bs.options([f"machine={tmp_path / 'new'}"])
    assert bs.context(new)["base_hash"] == ""


def test_the_activation_is_conda_s_less_the_compile_flags(bs, tmp_path):
    """base/activate.sh runs the base's activate.d (the compilers' CC, CXX …) and leaves CFLAGS & co. unset:
    the build and rules.mk set their own. gjallarhorn.sh sources it; quit takes it out (test_setup.py)."""
    _, s, _ = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    hook = Path(c["base"]) / "etc" / "conda" / "activate.d"
    hook.mkdir(parents=True)
    (hook / "activate-gxx.sh").write_text("export CXX=x86_64-conda-linux-gnu-c++ CXXFLAGS='-march=nocona'\n", encoding="utf-8")
    Path(c["base_dir"], "activate.sh").write_text(bs.activate_text(c), encoding="utf-8")
    env = bs.activation(c, {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "CFLAGS": "-O3"})
    assert env["CONDA_PREFIX"] == c["base"] and env["PATH"].startswith(f"{c['base']}/bin:")
    assert env["CXX"] == "x86_64-conda-linux-gnu-c++" and "CXXFLAGS" not in env and "CFLAGS" not in env
    assert subprocess.run(["bash", "-n", str(Path(c["base_dir"], "activate.sh"))]).returncode == 0


def test_a_ready_made_root_sets_the_stacks_standard_and_pins_its_build(bs, tmp_path):
    """conda-forge builds ROOT for C++20 and 23 only: taken ready-made, it makes the stack C++20, so what is
    built here against it matches, and the base asks for that build; a standard set otherwise is refused."""
    import tomllib
    (order, _), packages, c = planned(bs, tmp_path, "packages=core", "from=conda-forge")
    assert c["cxx_std"] == 20 and bs.ORIGINS["cxx_std"] == ["root from conda-forge (built for C++20 or C++23)"]
    deps = tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]
    assert deps["root"] == "*" and deps["root_base"] == {"version": "*", "build": "cxx20*"}
    (order, _), packages, c = planned(bs, tmp_path, "packages=core", "from=conda-forge", "cxx_std=23")      # one of them
    assert tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]["root_base"]["build"] == "cxx23*"
    with pytest.raises(SystemExit, match=r"root from conda-forge is built for C\+\+20 or C\+\+23, and cxx_std = 17"):
        bs.options([f"machine={tmp_path}", "packages=core", "from=conda-forge", "cxx_std=17"])
    assert planned(bs, tmp_path, "packages=@standard")[2]["cxx_std"] == 17            # built here: the stack's own


def test_what_the_base_holds_ready_made_stays_so(bs, tmp_path):
    """A root made with an @…-conda toolkit is read without it (heimdall u-env stack doctor, heimdall u-env stack status, a later build):
    a recipe whose package is in the base, and which the stack did not build, is the base's."""
    _, s, _ = bs.options([f"machine={tmp_path}"])
    a_base(bs.context(s), python="3.12.15", root="6.40.04", fastjet_cxx="3.5.2")
    _, s, packages = bs.options([f"machine={tmp_path}"])
    assert bs.ready_made(packages["root"]) and bs.ready_made(packages["fastjet"]) and not bs.ready_made(packages["rivet"])
    assert bs.ORIGINS["root.from"] == ["the base (ready-made there)"] and s["cxx_std"] == 20
    (tmp_path / "stack" / "fastjet").mkdir(parents=True)                        # built here: the stack's
    _, s, packages = bs.options([f"machine={tmp_path}", "root.from=source"])    # a layer's `from` wins
    assert not bs.ready_made(packages["fastjet"]) and not bs.ready_made(packages["root"]) and s["cxx_std"] == 17


def test_the_base_gets_the_pkg_config_files_conda_forge_lacks(bs, tmp_path):
    """conda-forge's toml++ ships no tomlplusplus.pc, which env/stack.toml's probe asks pkg-config for: the
    base gets one in base/pkgconfig/, which activate.sh puts on PKG_CONFIG_PATH."""
    _, s, _ = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    a_base(c, python="3.12.15")
    assert bs.pkgconfig_files(bs.context(s)) == {}
    a_base(c, python="3.12.15", tomlplusplus="3.4.0")
    files = bs.pkgconfig_files(bs.context(s))
    assert list(files) == ["tomlplusplus"] and "Version: 3.4.0\n" in files["tomlplusplus"]
    assert f"Cflags: -I{c['base']}/include\n" in files["tomlplusplus"]
    Path(c["base_dir"], "activate.sh").write_text(bs.activate_text(c), encoding="utf-8")
    env = bs.activation(c, {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PKG_CONFIG_PATH": "/x"})
    assert env["PKG_CONFIG_PATH"] == f"{c['base_dir']}/pkgconfig:/x"



def test_the_base_keeps_what_it_holds_whatever_the_run_s_set(bs, tmp_path):
    """A later run of another set (a plain --base, `bifrost`) keeps a ready-made package the base holds and a
    library a recipe built here needs; a toolkit's ready-made package outside its set is not added."""
    import tomllib
    (order, _), packages, c = planned(bs, tmp_path, "packages=core", "from=conda-forge")
    deps = tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]
    assert "root" in deps and "sherpa" not in deps and "geant4" not in deps         # ready-made, outside core
    a_base(c, python="3.12.15", sherpa="3.0.0", root="6.40.04")
    stamped(bs, tmp_path, "professor", packages=packages, c=c)                     # built here, on eigen
    (order, _), packages, c = planned(bs, tmp_path, "packages=fastjet")
    deps = tomllib.loads(bs.manifest_text(order, packages, c))["dependencies"]
    assert "sherpa" in deps and "root" in deps and "eigen" in deps


def test_pypi_packages_are_pixi_s_pypi_dependencies(bs, tmp_path):
    """recipes/config/base.toml's own (every machine's), then the machine's `base_pypi`, whose spec wins."""
    import tomllib
    (order, _), packages, c = planned(bs, tmp_path)
    shipped = tomllib.loads(bs.manifest_text(order, packages, c))["pypi-dependencies"]
    assert {"pyzmq", "textual", "backports.zstd", "pyarrow"} <= set(shipped)
    assert all(spec.startswith("==") for spec in shipped.values()), "as tested: never a newer one by itself"
    (order, _), packages, c = planned(bs, tmp_path, "base_pypi=iminuit 'pyhf >=0.7' 'pyarrow >=20'")
    given = tomllib.loads(bs.manifest_text(order, packages, c))["pypi-dependencies"]
    assert given == {**shipped, "iminuit": "*", "pyhf": ">=0.7", "pyarrow": ">=20"}


def test_the_machine_s_recipes_are_as_standard_s(bs, tmp_path, capsys):
    """<Himinbjorg>/recipes.toml: new recipes and changes to standard's, laid right after Heimdall's."""
    (tmp_path / "recipes.toml").write_text(
        '[packages.mytool]\nrelease = "1.2"\nurl = "https://example.org/mytool-{release}.tar.gz"\nkind = "cmake"\n'
        'needs = ["hepmc3"]\nargs = ["-DHEPMC3={dir_hepmc3}", "-DTOOL={version_hepmc3}", "-DBIN={bin_hepmc3}"]\n'
        '\n[packages.fastjet]\nextra = ["--enable-mine"]\n', encoding="utf-8")
    (order, _), packages, c = planned(bs, tmp_path, "packages=mytool fastjet")
    assert order[-1] == "mytool" and "hepmc3" in order and bs.ORIGINS["mytool.release"] == ["recipes.toml"]
    bs.main(["--dry-run", f"machine={tmp_path}", "packages=mytool fastjet"])
    script = capsys.readouterr().out
    assert f"-DHEPMC3={tmp_path}/stack/hepmc3" in script and "-DTOOL=3.3.1" in script
    assert f"-DBIN={tmp_path}/stack/hepmc3/bin" in script and "--enable-mine" in script
    (tmp_path / "recipes.toml").write_text("[settings]\ncores = 2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"no table \[settings\]"):
        bs.options([f"machine={tmp_path}"])


def test_optional_flags_are_gated_by_the_package_and_its_version(bs, tmp_path, capsys):
    (tmp_path / "recipes.toml").write_text(
        '[packages.mytool]\nrelease = "1"\nurl = "https://example.org/m-{release}.tgz"\nkind = "autotools"\n'
        'needs = ["root"]\noptional = { "root >=6.30" = ["--new-root"], "root <6.30" = ["--old-root"], '
        '"hdf5" = ["--h5={dir_hdf5}"] }\n', encoding="utf-8")
    bs.main(["--dry-run", f"machine={tmp_path}", "packages=mytool"])
    configure = next(l for l in capsys.readouterr().out.splitlines() if "./configure" in l and "/mytool" in l)
    assert "--new-root" in configure and "--old-root" not in configure and "--h5" not in configure
    bs.main(["--dry-run", f"machine={tmp_path}", "packages=mytool hdf5", "root.release=6.28.12", "--try"])
    configure = next(l for l in capsys.readouterr().out.splitlines() if "./configure" in l and "/mytool" in l)
    assert "--old-root" in configure and "--new-root" not in configure and f"--h5={tmp_path}/stack/hdf5" in configure
    for version, spec, ok in (("6.40.04", ">=6.30,<7", True), ("3.03.01", "3.3.*", True), ("8318", ">8312", True),
                              ("1.104", "==1.105", False), ("", ">=1", False)):
        assert bs.version_ok(version, spec) is ok, (version, spec)


def test_a_ready_made_package_s_version_is_the_base_s(bs, tmp_path):
    (order, _), packages, c = planned(bs, tmp_path, "packages=core", "from=conda-forge")
    a_base(c, python="3.12.15", root="6.40.04", fastjet_cxx="3.5.2")
    c = bs.context(bs.options([f"machine={tmp_path}", "packages=core", "from=conda-forge"])[1])
    assert c["version_root"] == "6.40.04" and c["version_fastjet"] == "3.5.2" and c["bin_root"] == f"{c['base']}/bin"
    assert c["version_pythia8"] == ""             # ready-made, not in the base yet: unknown (the base comes first)
    assert c["version_lhapdf"] == "" and bs.context(bs.options([f"machine={tmp_path}"])[1])["version_sherpa"] == "3.0.5"


def test_a_tool_is_built_with_a_toolkit_s_changes_but_not_its_set(bs, tmp_path, capsys):
    write_kit(tmp_path, "mine", '[standard]\nall = true\n\n[packages.rivet]\nextra = ["--enable-mine"]\n')
    (order, _), packages, c = planned(bs, tmp_path, "packages=rivet@mine")
    assert "rivet" in order and "sherpa" not in order and "geant4" not in order
    assert packages["rivet"]["extra"][-1:] == ["--enable-mine"]                 # after the base's
    (order, _), packages, c = planned(bs, tmp_path, "packages=geant4@gpu-sim")
    assert c["stack"] == "gpu-sim" and "geant4" in order and "adept" not in order       # isolated: its own stack
    with pytest.raises(SystemExit):
        planned(bs, tmp_path, "packages=rivet@")


def test_an_unpinned_archive_is_named_by_the_doctor(bs, monkeypatch, tmp_path):
    """V193: a package built from an archive with no sha256 is said (n/a, never a failure); a pinned one is not."""
    _, s, packages = bs.options([f"machine={tmp_path}", "packages=fastjet"])
    c = bs.context(s)
    monkeypatch.setattr(bs, "state", lambda name, p, c: "built" if name == "fastjet" else "")
    monkeypatch.setattr(bs, "checks", lambda *a, **k: [])
    pinned = {"fastjet": packages["fastjet"]}
    assert pinned["fastjet"]["sha256"]
    assert not [r for r in bs.doctor_rows(pinned, c, {}) if r[1] == "archive checksum"]
    unpinned = {"fastjet": {k: v for k, v in packages["fastjet"].items() if k != "sha256"}}
    assert ("fastjet", "archive checksum", "n/a") == bs.doctor_rows(unpinned, c, {})[0][:3]


def test_pinned_checksums_are_sha256s(bs):
    shipped = bs.shipped()
    pinned = {f"{n} {r}": t["sha256"] for n, p in shipped.items() for r, t in p.get("releases", {}).items() if t.get("sha256")}
    assert len(pinned) >= 26 and all(len(v) == 64 and set(v) <= set("0123456789abcdef") for v in pinned.values())


def test_madgraphs_loop_tools_apply_the_heptools_patch(monkeypatch, tmp_path):
    """Its offline installers made to build on macOS, by a patch: a rewrite read the tarball's ._*.sh forks as text."""
    mg = plugins.load(REPO / "recipes" / "madgraph.py", "madgraph")
    assert mg.HEPTOOLS_PATCH == REPO / "recipes" / "packages" / "madgraph5" / "heptools-installers.patch"
    text = mg.HEPTOOLS_PATCH.read_text(encoding="utf-8")
    assert {line.split()[1] for line in text.splitlines() if line.startswith("--- ")} == {
        f"HEPToolsInstallers/{f}" for f in ("installCOLLIER.sh", "installNinja.sh", "installOneLOop.sh",
                                            "installPYTHIA8.sh", "installPYTHIA8_hepmc3.sh")}
    assert '+\t./configure' in text and 'CPPFLAGS="${CPPFLAGS:+${CPPFLAGS} }-DNINJA_NO_EXCEPTIONS -fPIC"' in text
    assert "#include <exception>" in text and "+      sed -i.bak " in text
    calls = []
    monkeypatch.setattr(mg.subprocess, "run", lambda argv, **kw: calls.append((list(argv), kw.get("cwd"))))
    mg.loop_tools(tmp_path, None)
    heptools = tmp_path / "HEPTools"
    assert calls[0][0][:2] == ["tar", "xzf"] and calls[1] == (["patch", "-p0", "-i", str(mg.HEPTOOLS_PATCH)], heptools)


def test_a_recipes_exports_reach_the_shell_after_its_defaults(bs, tmp_path):
    """LHAPDF's recipe moves its data folder (--datadir); the shell is told by the recipe's exports, written when
    it is built, and a rebuild replaces its line only. No file: the shell's default stands (round 58 P0.3)."""
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    lhapdf = packages["lhapdf"]
    assert lhapdf["exports"] == {"LHAPDF_DATA_PATH": "{install}/data/LHAPDF"}
    assert bs.digest("lhapdf", lhapdf, c) == bs.digest("lhapdf", {k: v for k, v in lhapdf.items() if k != "exports"}, c)
    (tmp_path / "stack" / ".stamps").mkdir(parents=True)
    bs.note_exports("other", {"exports": {"OTHER_DIR": "/x"}}, c)
    bs.note_exports("lhapdf", lhapdf, c)
    bs.note_exports("lhapdf", lhapdf, c)                                         # built again: one line still
    lines = (tmp_path / "stack" / ".stamps" / "exports").read_text(encoding="utf-8").splitlines()
    assert lines == ["other OTHER_DIR /x", f"lhapdf LHAPDF_DATA_PATH {tmp_path}/stack/LHAPDF/data/LHAPDF"]

    def shell_sees(install):
        script = f'HIMINBJORG={tmp_path} HEIMDALL_INSTALL={install} source {bs.REPO}/env/heimdall_env.sh >/dev/null 2>&1; ' \
                 'echo "$LHAPDF_DATA_PATH|${OTHER_DIR-}"'
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env={"HOME": str(tmp_path),
                              "PATH": "/usr/bin:/bin"}).stdout.strip().splitlines()[-1]

    (tmp_path / "stack" / "LHAPDF").mkdir()
    assert shell_sees(tmp_path / "stack") == f"{tmp_path}/stack/LHAPDF/data/LHAPDF|/x"
    (tmp_path / "stack" / ".stamps" / "exports").unlink()
    assert shell_sees(tmp_path / "stack") == f"{tmp_path}/stack/LHAPDF/share/LHAPDF|"


def test_exports_is_a_table_of_variables(bs, tmp_path):
    with pytest.raises(SystemExit):
        bs.options([f"machine={tmp_path}", 'lhapdf.exports=["x"]'])


def test_a_rebuild_installs_into_an_empty_folder(bs, tmp_path, capsys):
    """The old install is moved aside before the first package installing into its folder is configured, and removed
    after the last (FastJet's folder is fjcontrib's too); a stale file there is gone, and an aside a failed try left
    is the one kept."""
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=fjcontrib hepmc3"])
    script = capsys.readouterr().out
    for folder, first, last in ((f"{prefix}/stack/fastjet", "# == fastjet", "# == fjcontrib"),
                                (f"{prefix}/stack/hepmc3", "# == hepmc3", "# == hepmc3")):
        moved, removed = f"aside {folder}\n", f"rm -rf {folder}.old\n"
        assert script.count(moved) == 1 and script.count(removed) == 1, folder
        start = script.index(first)
        assert start < script.index(moved, start) < script.index("cmake -S" if "hepmc3" in folder else "./configure", start)
        assert script.index(removed) > script.index(last) and script.index(removed) > script.index(moved)
    stale = tmp_path / "hepmc3"
    (stale / "lib64").mkdir(parents=True)
    (stale / "lib64" / "libHepMC3.so").write_text("old", encoding="utf-8")
    subprocess.run(bs.aside(str(stale)), check=True)
    assert not stale.exists() and (tmp_path / "hepmc3.old" / "lib64" / "libHepMC3.so").exists()
    (stale / "lib").mkdir(parents=True)                                  # a try that failed half-way, then again
    subprocess.run(bs.aside(str(stale)), check=True)
    assert not stale.exists() and (tmp_path / "hepmc3.old" / "lib64" / "libHepMC3.so").exists()
    subprocess.run(bs.aside(str(tmp_path / "never")), check=True)        # a first build: nothing to move


def test_a_shared_folder_whose_other_package_stays_is_installed_over(bs, tmp_path, capsys):
    stamped(bs, tmp_path, "fastjet")
    bs.main(["--dry-run", "--resume", f"machine={tmp_path}", "packages=fjcontrib"])
    out, err = capsys.readouterr()
    assert "# == fjcontrib" in out and "aside " not in out and ".old" not in out
    assert f"{tmp_path}/stack/fastjet is also fastjet's, not rebuilt here: installed over, not cleared" in err


def test_pixi_install_is_tried_again_with_a_growing_wait_and_says_so(bs, tmp_path, monkeypatch, capsys):
    count, log = tmp_path / "count", tmp_path / "base.log"
    pixi = tmp_path / "pixi"
    pixi.write_text(f'#!/bin/bash\necho x >> {count}\n[ "$(wc -l < {count})" -ge 3 ] || {{ echo "stream error received"; exit 1; }}\n',
                    encoding="utf-8")
    pixi.chmod(0o755)
    slept: list[float] = []
    monkeypatch.setattr(bs.time, "sleep", slept.append)
    shell = bs.Shell(False, dict(os.environ))
    shell.name, shell.log = "base", log
    watch = (tmp_path / "pixi.lock", tmp_path / "conda-meta")
    bs.pixi_install(shell, [str(pixi), "install"], {}, watch, 3, 60)
    assert slept == [60, 120] and count.read_text(encoding="utf-8").count("x") == 3
    text = log.read_text(encoding="utf-8")
    assert "pixi install failed (try 1 of 3): again in 60 s" in text and "pixi install failed (try 2 of 3): again in 120 s" in text
    assert "the base: pixi install failed (try 2 of 3)" in capsys.readouterr().err
    count.unlink()
    with pytest.raises(SystemExit):                                    # its last try's failure is the build's
        bs.pixi_install(shell, [str(pixi), "install"], {}, watch, 2, 1)
    assert slept == [60, 120, 1]


def test_the_dry_run_tries_pixi_install_as_often(bs, tmp_path, capsys):
    prefix = tmp_path / "heimdall"
    bs.main(["--dry-run", f"machine={prefix}", "packages=fastjet", "base_tries=4", "base_wait=10"])
    script = capsys.readouterr().out
    assert subprocess.run(["bash", "-n"], input=script, text=True, encoding="utf-8").returncode == 0
    assert "for try in $(seq 4); do " in script and "sleep $(( 10 * 2 ** (try - 1) )); done" in script


def test_what_the_base_also_holds_is_linked_from_its_own_folder_first(bs):
    """conda-forge's ROOT needs its own Pythia, so the base has one beside the stack's (2026-12-23: main164 took it)."""
    run = {"sources": "/f/src", "forge": "/f", "inst": "/s", "venv": "/b", "cxxflags": "-O2", "conda_meta": {}}
    pythia = {"release": "8319", "conda": "pythia8"}
    assert bs.scope("pythia8", pythia, run)["cxxflags"] == "-O2"                       # one Pythia: as it was
    both = {**run, "conda_meta": {"pythia8": "8.312-py312_107"}}
    lib = "/s/pythia8/lib"
    ours = f"-L{lib} -Wl,-rpath,{lib}" + ("" if bs.MAC else f" -Wl,-rpath-link,{lib}")
    assert bs.scope("pythia8", pythia, both)["cxxflags"] == f"{ours} -O2"
    # and for what is built after it, whose link line starts with the base's (Whizard, 2026-12-23)
    assert bs.leaves("pythia8", pythia, both, {"LDFLAGS": "-L/b/lib"})["LDFLAGS"] == f"{ours} -L/b/lib"
    assert bs.leaves("pythia8", pythia, run, {"LDFLAGS": "-L/b/lib"}) == {"LDFLAGS": "-L/b/lib"}
    assert bs.scope("pythia8", {**pythia, "from": "conda-forge"}, both)["cxxflags"] == "-O2"      # that one is it
    assert bs.scope("lhapdf", {"release": "6.5.6"}, both)["cxxflags"] == "-O2"


def test_what_a_package_exports_is_set_for_what_is_built_after_it(bs, tmp_path, capsys):
    """conda-forge's Pythia sets PYTHIA8DATA to its own data as the base is loaded: 8.319 then read 8.312's and stopped."""
    bs.main(["--dry-run", f"machine={tmp_path}", "packages=pythia8"])
    script = capsys.readouterr().out
    line = f"export PYTHIA8DATA={tmp_path}/stack/pythia8/share/Pythia8/xmldoc"
    assert script.index("make install", script.index("# == pythia8")) < script.index(line)
    assert script.index(f"export LHAPDF_DATA_PATH={tmp_path}/stack/LHAPDF/data/LHAPDF") < script.index("# == pythia8")
