"""The two roots and path resolution (doc:layout; doc:paths)."""

from __future__ import annotations

from pathlib import Path

import pytest

from runner import paths, tools_cards
from runner.errors import HeimdallError
from support import REPO, WORK


@pytest.fixture
def fresh():
    """The cached roots forgotten before and after: a test that moves the roots leaves no trace."""
    paths.reset()
    yield
    paths.reset()


def make_work(folder: Path, name: str = "w") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "heimdall.toml").write_text(f'[work]\nname = "{name}"\n', encoding="utf-8")
    return folder


# ── Heimdall ────────────────────────────────────────────────────────────────────────────────────

def test_heimdall_is_where_the_code_is():
    assert paths.heimdall_root() == REPO
    assert paths.is_heimdall(REPO)


def test_another_heimdalls_heimdall_is_refused(monkeypatch, scratch, fresh):
    monkeypatch.setenv("HEIMDALL", str(scratch))
    with pytest.raises(HeimdallError, match="two Heimdalls"):
        paths.heimdall_root()


def test_apps_go_with_the_loaded_stack_in_the_himinbjorg(monkeypatch, tmp_path):
    for var in ("HEIMDALL_STACK", "HEIMDALL_APPS", "HEIMDALL_FORGE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    assert paths.himinbjorg() == tmp_path
    assert paths.apps_dir() == tmp_path / "apps" and paths.forge_dir() == tmp_path / "forge"
    monkeypatch.setenv("HEIMDALL_STACK", "gpu-sim")
    assert paths.apps_dir() == tmp_path / "stacks" / "gpu-sim" / "apps"
    assert paths.forge_dir() == tmp_path / "stacks" / "gpu-sim" / "forge"
    monkeypatch.setenv("HEIMDALL_APPS", "/elsewhere/apps")                   # gjallarhorn.sh's own answer wins
    assert paths.apps_dir() == Path("/elsewhere/apps")
    monkeypatch.delenv("HIMINBJORG")
    monkeypatch.delenv(paths.OLD_MACHINE_VAR, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    assert paths.himinbjorg() == tmp_path / "home" / "Himinbjorg"     # the default


def test_the_old_machine_variable_is_read_when_himinbjorg_is_unset_and_said_once(monkeypatch, tmp_path, capsys):
    """Round 46 P1.3 (design 19 D6): an rc block of before sets only HEIMDALL_MACHINE."""
    from runner import errors
    monkeypatch.setattr(errors, "_SAID", set())
    monkeypatch.delenv("HIMINBJORG")
    monkeypatch.setenv("HEIMDALL_MACHINE", str(tmp_path / "old"))
    assert paths.himinbjorg() == paths.himinbjorg() == tmp_path / "old"
    assert capsys.readouterr().err.count("$HEIMDALL_MACHINE is now $HIMINBJORG") == 1
    monkeypatch.setenv("HIMINBJORG", str(tmp_path / "new"))                    # the new name wins, silently
    assert paths.himinbjorg() == tmp_path / "new" and capsys.readouterr().err == ""


def test_an_identity_names_paths_by_their_root(monkeypatch, tmp_path):
    monkeypatch.setenv("HEIMDALL_APPS", str(tmp_path / "apps"))
    assert paths.portable(tmp_path / "apps" / "App_Pythia.exe") == "{apps}/App_Pythia.exe"
    assert paths.portable(WORK / "build" / "Rivet" / "Rivet_x.so") == "{work}/build/Rivet/Rivet_x.so"
    assert paths.portable(REPO / "framework" / "x") == "{heimdall}/framework/x"
    assert paths.portable("/usr/bin/rivet") == "/usr/bin/rivet"


# ── the work dir ────────────────────────────────────────────────────────────────────────────────

def test_the_tests_work_in_the_scratch_copy_of_the_fixture():
    assert paths.work_root() == WORK
    assert paths.configs_root() == WORK / "configs"
    assert paths.work_meta(WORK)["name"] == "fixture"


def test_the_work_dir_is_found_by_walking_up(monkeypatch, scratch, fresh):
    monkeypatch.delenv("HEIMDALL_WORK")
    work = make_work(scratch / "study")
    (work / "configs" / "P").mkdir(parents=True)
    monkeypatch.chdir(work / "configs" / "P")
    assert paths.work_root() == work.resolve()


def test_a_heimdall_toml_without_work_is_no_marker(monkeypatch, scratch, fresh):
    monkeypatch.delenv("HEIMDALL_WORK")
    (scratch / "heimdall.toml").write_text('[framework]\nexpects = ""\n', encoding="utf-8")
    monkeypatch.chdir(scratch)
    assert not paths.is_work(scratch)
    assert paths.find_work() is None


def test_outside_a_work_dir_is_an_error_naming_heimdall_setup(monkeypatch, scratch, fresh):
    monkeypatch.delenv("HEIMDALL_WORK")
    monkeypatch.chdir(scratch)
    with pytest.raises(HeimdallError, match="not inside a work dir") as caught:
        paths.work_root()
    assert "heimdall utils setup" in caught.value.hint


def test_markers_under_heimdalls_tests_are_skipped(monkeypatch, fresh):
    monkeypatch.delenv("HEIMDALL_WORK")
    monkeypatch.chdir(REPO / "tests" / "fixtures" / "work" / "configs")
    assert paths.find_work() is None                     # the fixture is found only through HEIMDALL_WORK


def test_heimdall_work_must_be_a_work_dir(monkeypatch, scratch, fresh):
    monkeypatch.setenv("HEIMDALL_WORK", str(scratch))
    with pytest.raises(HeimdallError, match="is not a work dir"):
        paths.work_root()


def test_heimdall_toml_refuses_what_it_does_not_know(scratch):
    work = make_work(scratch / "w")
    (work / "heimdall.toml").write_text('[work]\nname = "w"\ncolour = "red"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="unknown key 'work.colour'"):
        paths.work_meta(work)
    (work / "heimdall.toml").write_text('[work]\n[extra]\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="unknown table 'extra'"):
        paths.work_meta(work)


def test_a_work_dirs_name_is_its_folders_unless_given(scratch):
    work = make_work(scratch / "Top-Quark")
    (work / "heimdall.toml").write_text("[work]\n", encoding="utf-8")
    assert paths.work_meta(work) == {"name": "Top-Quark", "expects": "", "slurm": {}, "sites": {}, "with": "", "keep": [],
                                      "log": {}}


# ── resolution ──────────────────────────────────────────────────────────────────────────────────

def test_a_bare_name_takes_its_keys_convention_root():
    assert paths.resolve("ep.cmnd", "card", assignment="Demo") == \
        WORK / "configs" / "Demo" / "ep.cmnd"
    assert paths.resolve("Decay.exe", "executable", assignment="Decay") == WORK / "build" / "Decay" / "Decay.exe"
    assert paths.resolve("jets_data.yoda", "data") == WORK / "datasets" / "jets_data.yoda"


def test_dot_slash_is_the_work_dir_not_the_working_directory(monkeypatch, scratch):
    monkeypatch.chdir(scratch)
    assert paths.resolve("./datasets/jets_data.yoda", "card", assignment="X") == WORK / "datasets" / "jets_data.yoda"


def test_an_absolute_path_is_kept():
    assert paths.resolve("/tmp/x.cmnd", "card", assignment="P") == Path("/tmp/x.cmnd")


@pytest.mark.parametrize("value", ["../x.cmnd", "a/../b", ".."])
def test_climbing_out_is_refused(value):
    with pytest.raises(HeimdallError, match="climbs out") as caught:
        paths.resolve(value, "card", assignment="P")
    assert "./" in caught.value.hint


def test_an_explicit_root_wins():
    assert paths.resolve("events.hepmc", "prelim", root=Path("/o/p")) == Path("/o/p/events.hepmc")


def test_config_lookup_makes_toml_optional():
    target = WORK / "configs" / "Demo" / "jets.toml"
    assert paths.config_file("Demo/jets") == target
    assert paths.config_file("Demo/jets.toml") == target
    with pytest.raises(HeimdallError, match="no errand file"):
        paths.config_file("Demo/nope")


def test_tests_write_into_the_scratch():
    scratch = WORK.parent                                             # Himinbjorg's forge/scratch
    assert paths.results_root() == scratch / "results"
    assert paths.records_root() == scratch / "records" and not hasattr(paths, "logs_root")   # logs: records/<run>/logs (V157)
    assert paths.cache_root() == scratch / "cache"
    assert paths.reports_root() == scratch / "reports"


def test_without_the_variables_the_work_dirs_folders(monkeypatch):
    for var in ("HEIMDALL_RESULTS", "HEIMDALL_RECORDS", "HEIMDALL_CACHE", "HEIMDALL_REPORTS"):
        monkeypatch.delenv(var)
    assert paths.results_root() == WORK / "results"
    assert paths.records_root() == WORK / "records"
    assert paths.cache_root() == WORK / ".cache"
    assert paths.reports_root() == WORK / "reports"


# ── placeholders ────────────────────────────────────────────────────────────────────────────────

def test_heimdall_and_work_are_the_placeholders():
    assert paths.placeholders() == {"heimdall": str(REPO), "apps": str(paths.apps_dir()), "work": str(WORK)}
    assert tools_cards.expand("{apps}/Paint.exe", paths.placeholders(), "t") == f"{paths.apps_dir()}/Paint.exe"
    assert tools_cards.expand("{work}/build/Rivet", paths.placeholders(), "t") == f"{WORK}/build/Rivet"


def test_machine_settings_are_read_from_the_himinbjorg(tmp_path, monkeypatch):
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    assert paths.machine_file() == tmp_path / "machine.toml" and paths.machine_settings() == {}
    (tmp_path / "machine.toml").write_text('[slurm]\naccount = "lab"\n', encoding="utf-8")
    assert paths.machine_settings() == {"slurm": {"account": "lab"}}
    (tmp_path / "machine.toml").write_text('[cluster\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="this machine's settings"):
        paths.machine_settings()


def test_the_work_dir_is_found_once_a_process_for_a_start_and_a_heimdall_work(monkeypatch, tmp_path):
    from runner import paths
    from runner.errors import HeimdallError
    one, two = tmp_path / "one", tmp_path / "two"
    for folder in (one, two):
        folder.mkdir()
        (folder / "heimdall.toml").write_text('[work]\nname = "w"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORK", str(one))
    assert paths.find_work() == one.resolve()
    (one / "heimdall.toml").unlink()
    assert paths.find_work() == one.resolve()                        # the answer kept
    monkeypatch.setenv("HEIMDALL_WORK", str(two))
    assert paths.find_work() == two.resolve()                        # another HEIMDALL_WORK: found again
    monkeypatch.setenv("HEIMDALL_WORK", str(one))
    paths.forget_work()
    with pytest.raises(HeimdallError, match="is not a work dir"):
        paths.find_work()


@pytest.mark.parametrize("table, columns, refused", [
    (None, 5, None),
    ("[watch]\ncolumns = 3\n", 3, None),
    ("[watch]\ncolumns = 0\n", None, "from 1 to 12"),
    ('[watch]\ncolumns = "5"\n', None, "from 1 to 12"),
    ("[watch]\ncolums = 3\n", None, "columns"),
])
def test_the_watch_grids_columns_are_the_machines(tmp_path, monkeypatch, table, columns, refused):
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    if table is not None:
        (tmp_path / "machine.toml").write_text(table, encoding="utf-8")
    if refused is None:
        assert paths.watch_settings() == {"columns": columns}
    else:
        with pytest.raises(HeimdallError) as error:
            paths.watch_settings()
        assert refused in f"{error.value} {getattr(error.value, 'hint', '')}"


# ── the free-space floor (V443) ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("table, floor, refused", [
    (None, 1, None),
    ("[disk]\nfree_gb = 0\n", 0, None),
    ("[disk]\nfree_gb = 2.5\n", 2.5, None),
    ("[disk]\nfree_gb = -1\n", None, "a number of GB, 0 or more"),
    ('[disk]\nfree_gb = "1"\n', None, "a number of GB, 0 or more"),
    ("[disk]\nfree_gb = true\n", None, "a number of GB, 0 or more"),
    ("[disk]\nfre_gb = 1\n", None, "free_gb"),
    ("disk = 1\n", None, "is a table"),
])
def test_the_disk_floor_is_the_machines(tmp_path, monkeypatch, table, floor, refused):
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    if table is not None:
        (tmp_path / "machine.toml").write_text(table, encoding="utf-8")
    if refused is None:
        assert paths.disk_settings() == {"free_gb": floor}
    else:
        with pytest.raises(HeimdallError) as error:
            paths.disk_settings()
        assert refused in f"{error.value} {error.value.hint}" and str(tmp_path / "machine.toml") in error.value.where


def usage_of(free: dict):
    """shutil.disk_usage faked: its real named tuple, `free` bytes by the folder measured."""
    import shutil
    return lambda path: shutil._ntuple_diskusage(10 ** 12, 10 ** 12 - free[Path(path)], free[Path(path)])


def test_check_free_refuses_each_filesystem_below_the_floor_and_measures_a_folder_not_made_at_its_parent(tmp_path, monkeypatch):
    monkeypatch.setenv("HIMINBJORG", str(tmp_path))
    (tmp_path / "machine.toml").write_text("[disk]\nfree_gb = 2\n", encoding="utf-8")
    full, roomy = tmp_path / "full", tmp_path / "roomy"
    full.mkdir()
    roomy.mkdir()
    monkeypatch.setattr(paths.shutil, "disk_usage", usage_of({full: int(0.5e9), roomy: int(50e9)}))
    monkeypatch.setattr(paths, "_device", lambda path: str(path))       # each folder its own filesystem
    with pytest.raises(HeimdallError) as error:
        paths.check_free([full / "records" / "new", roomy], "a run")
    message = error.value.message
    assert "a run" in message and f"{full}: 0.50 GB free, under the floor of 2 GB" in message and str(roomy) not in message
    assert error.value.hint == "clear space, or lower [disk] free_gb in machine.toml"
    paths.check_free([roomy], "a run")                                   # above the floor: nothing said
    (tmp_path / "machine.toml").write_text("[disk]\nfree_gb = 0\n", encoding="utf-8")
    paths.check_free([full], "a run")                                    # 0: off
