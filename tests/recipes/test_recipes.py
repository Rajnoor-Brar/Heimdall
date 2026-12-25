"""recipes/engine/recipe.py through build_stack.py: a recipe's releases, its [[when]] blocks, its patches and what its digest
holds (round 58 P2, doc:recipe-format). Only options, digests and dry runs: nothing is built or downloaded."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.primitives import plugins

REPO = Path(__file__).resolve().parents[2]

#: A recipe of the new form, added by a --config layer: three releases (one new, one broken), and a block of each kind.
MINE = '''
[packages.mine]
default = "1.2.0"
url = "https://x/mine-{release}.tgz"
kind = "cmake"
args = ["-DA=1"]
[packages.mine.releases."1.2.0"]
sha256 = "aaaa"
[packages.mine.releases."1.3.1"]
status = "new"
args = ["-DNEW=1"]
[packages.mine.releases."1.4.0"]
status = "broken"
why = "it crashes on start"
[[packages.mine.when]]
os = "mac"
extra = ["-DMAC=1"]
[[packages.mine.when]]
release = ">=1.3"
args = ["-DTHIRTEEN=1"]
[[packages.mine.when]]
os = "linux"
arch = "aarch64"
args = ["-DARM=1"]
[[packages.mine.when]]
has = "root >=6.30"
args = ["-DROOT=ON"]
'''


@pytest.fixture(scope="module")
def bs():
    return plugins.load(REPO / "recipes" / "engine" / "build_stack.py", "build_stack")


def mine(bs, tmp_path, *args, text=MINE):
    layer = tmp_path / "mine.toml"
    layer.write_text(text, encoding="utf-8")
    _, s, packages = bs.options([f"machine={tmp_path}", "--config", str(layer), *args])
    return packages["mine"], s


def test_the_default_release_is_taken_with_its_table(bs, tmp_path):
    p, s = mine(bs, tmp_path, "--arch", "x86_64")
    assert p["release"] == "1.2.0" and p["status"] == "proven" and p["sha256"] == "aaaa"
    assert p["args"] == ["-DA=1"]                                   # no block for 1.2.0 on x86_64 Linux
    assert "releases" not in p and "default" not in p and "when" not in p
    assert s["_said"]["mine"]["listed"] == ["1.2.0", "1.3.1", "1.4.0"]


def test_a_layers_release_wins_and_its_table_comes_before_the_blocks(bs, tmp_path):
    p, s = mine(bs, tmp_path, "mine.release=1.3.1", "--arch", "x86_64")
    assert p["release"] == "1.3.1" and p["status"] == "new" and "sha256" not in p
    assert p["args"] == ["-DA=1", "-DNEW=1", "-DTHIRTEEN=1"]        # the release's table, then `release = ">=1.3"`
    assert s["_said"]["mine"]["when"] == ["when release=>=1.3"]


def test_a_prefix_takes_the_newest_release_it_starts(bs, tmp_path):
    p, s = mine(bs, tmp_path, "mine.release=1.3")
    assert p["release"] == "1.3.1" and "1.3.1" in s["_said"]["mine"]["note"]
    p, _ = mine(bs, tmp_path, "mine.release=1.2")
    assert p["release"] == "1.2.0"


def test_an_unlisted_release_is_refused_naming_the_nearest_and_tried_on_its_table(bs, tmp_path):
    with pytest.raises(SystemExit) as stop:
        mine(bs, tmp_path, "mine.release=1.2.5")
    assert "listed: 1.2.0, 1.3.1, 1.4.0" in str(stop.value) and "the nearest is 1.2.0" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        mine(bs, tmp_path, "mine.release=0.9")                     # older than all: the oldest
    assert "the nearest is 1.2.0" in str(stop.value)
    p, _ = mine(bs, tmp_path, "mine.release=1.2.5", "--try")
    assert p["release"] == "1.2.5" and p["status"] == "new" and "sha256" not in p     # 1.2.0's sum is not its


def test_a_broken_release_is_refused_without_try(bs, tmp_path):
    with pytest.raises(SystemExit) as stop:
        mine(bs, tmp_path, "mine.release=1.4.0")
    assert "marked broken: it crashes on start" in str(stop.value)
    p, _ = mine(bs, tmp_path, "mine.release=1.4.0", "--try")
    assert p["release"] == "1.4.0" and p["status"] == "broken"


def test_os_and_arch_blocks_follow_the_host(bs, tmp_path):
    linux, _ = mine(bs, tmp_path, "--arch", "x86_64")
    arm, _ = mine(bs, tmp_path, "--arch", "aarch64")               # aarch64 read as arm64, as the block's
    mac, s = mine(bs, tmp_path, "--platform", "mac", "--arch", "arm64")
    assert "extra" not in linux and "-DARM=1" not in linux["args"]
    assert "-DARM=1" in arm["args"]
    assert mac["extra"] == ["-DMAC=1"] and "-DARM=1" not in mac["args"]
    assert s["_host"] == {"os": "mac", "arch": "arm64", "compiler": "clang", "compiler_version": ""}


def test_a_has_block_becomes_optional(bs, tmp_path):
    p, _ = mine(bs, tmp_path)
    assert p["optional"] == {"root >=6.30": ["-DROOT=ON"]}
    assert "-DROOT=ON" not in p["args"]                            # the build adds it when ROOT is there


@pytest.mark.parametrize("block, says", [
    ('[[packages.mine.when]]\nplatform = "mac"\nargs = ["-X"]\n', "no key platform"),
    ('[[packages.mine.when]]\nos = "windows"\nargs = ["-X"]\n', "os is linux or mac"),
    ('[[packages.mine.when]]\narch = "sparc"\nargs = ["-X"]\n', "arch is x86_64 or arm64"),
    ('[[packages.mine.when]]\nhas = "root"\nurl = "https://y"\n', "sets args or extra only"),
])
def test_a_wrong_block_is_refused(bs, tmp_path, block, says):
    with pytest.raises(SystemExit) as stop:
        mine(bs, tmp_path, text=MINE + block)
    assert says in str(stop.value) and "[packages.mine] when #5" in str(stop.value)


def test_a_recipe_without_releases_works_as_before(bs, tmp_path):
    """A machine's own recipe (recipes.toml) with `release` and no `releases`: any release, as before round 58."""
    (tmp_path / "recipes.toml").write_text('[packages.mine]\nrelease = "1"\nurl = "https://x/m-{release}.tgz"\n'
                                           'kind = "cmake"\n', encoding="utf-8")
    _, _, packages = bs.options([f"machine={tmp_path}", "mine.release=7.7"])
    assert packages["mine"]["release"] == "7.7" and "status" not in packages["mine"]


def test_a_layer_wins_over_its_release_table(bs, tmp_path):
    """A release's table lies under every layer, as the recipe does: fastjet.patch="" builds without the SISCone
    patch whichever release brings one, and a layer's list comes after the release's."""
    _, _, packages = bs.options([f"machine={tmp_path}", 'fastjet.patch=', "root.args+=-Dmine=ON"])
    assert packages["fastjet"]["patch"] == "" and bs.recipes.patch_paths("fastjet", packages["fastjet"]) == []
    assert packages["root"]["args"][-2:] == ["-Dbuiltin_pcre=ON", "-Dmine=ON"]
    _, _, packages = bs.options([f"machine={tmp_path}", "fastjet.release=3.5.3"])
    assert packages["fastjet"]["patch"] == "fastjet-3.5.3-siscone-thread-local-ranlux.patch"


def test_a_recipes_own_when_blocks_lie_under_the_layers_at_their_release(bs, tmp_path):
    """root's os = "mac" blocks: the headers patch before 6.42.02, then <cstdlib>'s as each release needs it (the
    release a layer takes); the command line's extra comes after the block's."""
    mac = ["--platform", "mac", "--arch", "arm64", f"machine={tmp_path}"]
    _, _, packages = bs.options([*mac, "root.extra+=-Dcocoa=OFF"])
    assert packages["root"]["patches"] == ["root-mac-llvm-headers.patch", "root-6.40.04-mac-cstdlib.patch"]
    assert packages["root"]["extra"][-1] == "-Dcocoa=OFF" and "-Dcocoa=ON" in packages["root"]["extra"]
    _, s, packages = bs.options([*mac, "root.release=6.42.00"])
    assert packages["root"]["patches"] == ["root-mac-llvm-headers.patch", "root-6.42.00-mac-cstdlib.patch"]
    assert "when os=mac release=>=6.42,<6.42.02" in s["_said"]["root"]["when"]
    assert s["_said"]["root"]["adds"][0] == "root-mac-llvm-headers.patch"                      # the installer's summary
    assert s["_said"]["root"]["adds"][1].startswith("-Dcocoa=ON")
    _, _, packages = bs.options([*mac, "root.release=6.42.02", "fastjet.release=3.6.0"])       # no patch made for them
    assert "patches" not in packages["root"] and "-Dcocoa=ON" in packages["root"]["extra"]
    assert bs.recipes.patch_paths("fastjet", packages["fastjet"]) == []
    _, _, packages = bs.options([f"machine={tmp_path}", "--arch", "x86_64"])
    assert "patches" not in packages["root"] and "-Dcocoa=ON" not in packages["root"].get("extra", [])


def test_list_shows_the_release_its_status_and_the_others(bs, tmp_path, capsys):
    (tmp_path / "toolkits").mkdir()                                  # a machine's toolkit holding the recipe
    (tmp_path / "toolkits" / "mykit.toml").write_text('description = "mine"\n' + MINE, encoding="utf-8")
    bs.main([f"machine={tmp_path}", "mine.release=1.3.1", "--list", "@mykit"])
    out = capsys.readouterr().out
    assert "release 1.3.1 (new); also listed: 1.2.0, 1.4.0" in out and "when release=>=1.3: laid" in out


def test_patches_come_in_order_from_the_recipes_folder_or_the_repo(bs):
    recipes = bs.recipes
    p = {"patch": "recipes/patches/a.patch", "patches": ["b.patch", "recipes/packages/other/c.patch"]}
    assert recipes.patch_paths("mine", p) == [REPO / "recipes/patches/a.patch", recipes.PACKAGES / "mine" / "b.patch",
                                              REPO / "recipes/packages/other/c.patch"]
    assert recipes.patch_paths("mine", {"patch": ""}) == []


def test_patches_append_across_layers_and_blocks(bs, tmp_path):
    text = MINE.replace('kind = "cmake"\n', 'kind = "cmake"\npatches = ["one.patch"]\n', 1) + \
        '[[packages.mine.when]]\nrelease = "1.2.*"\npatches = ["two.patch"]\n'
    p, _ = mine(bs, tmp_path, text=text)
    assert p["patches"] == ["one.patch", "two.patch"]


def test_one_patch_hashes_as_it_always_did_wherever_it_is(bs, tmp_path, monkeypatch):
    """One patch hashes as `recipes/patches/<file>` (where they all were before round 58) whichever key or path names
    it: moving it into its recipe's folder rebuilds nothing (baseline.py --compare checks the lab PC's stamps)."""
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    base = {k: v for k, v in packages["hepmc3"].items() if k not in ("patch", "patches")}
    name = "hepmc3-3.3.1-iterator.patch"
    forms = [base | {"patch": name}, base | {"patches": [name]}, base | {"patch": f"recipes/packages/hepmc3/{name}"}]
    assert len({bs.digest("hepmc3", p, c) for p in forms}) == 1
    own = tmp_path / "packages"
    (own / "hepmc3").mkdir(parents=True)
    (own / "hepmc3" / name).write_text("changed\n", encoding="utf-8")
    first = bs.digest("hepmc3", forms[1], c)
    monkeypatch.setattr(bs.recipes, "PACKAGES", own)
    assert bs.digest("hepmc3", forms[1], c) != first                            # its content is in it
    two = base | {"patches": [name, "recipes/packages/fastjet/fastjet-3.5.3-iterator.patch"]}
    assert bs.digest("hepmc3", two, c) != first


def test_a_helper_script_and_what_it_names_are_in_the_digest(bs, tmp_path, monkeypatch):
    """A recipe running {repo}/recipes/<x>.py is rebuilt when that script, or a file it names under
    recipes/packages/, changes."""
    _, s, packages = bs.options([f"machine={tmp_path}"])
    c = bs.context(s)
    repo = tmp_path / "repo"
    (repo / "recipes" / "packages" / "tool").mkdir(parents=True)
    helper = repo / "recipes" / "tool.py"
    helper.write_text('PATCH = HERE / "packages/tool/fix.patch"\n', encoding="utf-8")
    (repo / "recipes" / "packages" / "tool" / "fix.patch").write_text("one\n", encoding="utf-8")
    for module, name in ((bs, "REPO"), (bs.recipes, "REPO")):
        monkeypatch.setattr(module, name, repo)
    monkeypatch.setattr(bs.recipes, "RECIPES", repo / "recipes")
    p = dict(packages["fastjet"], post=["{venv}/bin/python {repo}/recipes/tool.py go {install}"])
    assert [f.name for f in bs.recipes.helpers(p)] == ["fix.patch", "tool.py"]
    first = bs.digest("fastjet", p, c)
    (repo / "recipes" / "packages" / "tool" / "fix.patch").write_text("two\n", encoding="utf-8")
    second = bs.digest("fastjet", p, c)
    helper.write_text('PATCH = HERE / "packages/tool/fix.patch"\n# changed\n', encoding="utf-8")
    assert len({first, second, bs.digest("fastjet", p, c)}) == 3
    plain = dict(packages["fastjet"])
    assert bs.recipes.helpers(plain) == []


def test_compilers_are_the_bases_activation_s(bs, tmp_path):
    folder = tmp_path / "etc" / "conda" / "activate.d"
    folder.mkdir(parents=True)
    (folder / "activate-gcc_linux-64.sh").write_text('_tc_activation activate "CC,x86_64-conda-linux-gnu-cc"\n'
                                                     '  "CC,other-cc"\n', encoding="utf-8")
    (folder / "activate-gfortran_linux-64.sh").write_text(
        '"FC,${CONDA_PREFIX}/bin/x86_64-conda-linux-gnu-gfortran"\n', encoding="utf-8")
    found = bs.recipes.compilers(tmp_path)
    assert found == {"cc": "x86_64-conda-linux-gnu-cc", "cxx": "c++",
                     "fc": f"{tmp_path}/bin/x86_64-conda-linux-gnu-gfortran"}
    assert bs.recipes.compilers(None) == {"cc": "cc", "cxx": "c++", "fc": "gfortran"}
    assert bs.expand("FC={fc} CC={cc}", {**found, "x": ""}) == f"FC={tmp_path}/bin/x86_64-conda-linux-gnu-gfortran " \
                                                                "CC=x86_64-conda-linux-gnu-cc"
