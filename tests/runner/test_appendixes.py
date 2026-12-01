"""A Run's folder named by its appendixes (doc:errand-file): `<prefix tags>_<folder>_<suffix tags>`. Unset, they name
it as before them, `NN_<folder>`, `NN_<folder>_<count>` for an events list."""

from __future__ import annotations

import pytest

from runner import config, config_imports, tools_point
from runner.errors import HeimdallError

from helpers import parse, raw

#: Every fixture configuration's Run folder, as the code before the appendixes named it (taken at 19b63c5).
BEFORE = {
    "Decay/decay": {
        "single": "single", "masswindow": "masswindow", "costheta": "costheta", "cuts_grid": "cuts_grid",
        "sets": "sets", "energy": "energy", "replicas": "replicas",
    },
    "Demo/herwig": {"single": "05_single", "export": "05_export"},
    "Demo/inproc_jets": {
        "single": "01_single", "pdf": "01_pdf", "energies": "02_energies", "energy_pdf": "03_energy_pdf",
        "mpi": "04_mpi", "mpi_onoff": "05_mpi_onoff", "mpi_grid": "06_mpi_grid", "pthatmin": "07_pthatmin",
        "process": "08_process", "radius": "09_radius", "replicas": "10_replicas",
    },
    "Demo/inproc_validation": {"default": "01_default", "ptref": "01_ptref", "mpi": "01_mpi", "single": "01_single"},
    "Demo/jets": {
        "single": "03_single", "pdf": "01_pdf", "energies": "02_energies", "energy_pdf": "03_energy_pdf",
        "mpi": "04_mpi", "mpi_onoff": "05_mpi_onoff", "mpi_grid": "06_mpi_grid", "pthatmin": "07_pthatmin",
        "process": "08_process", "radius": "09_radius", "inproc": "11_inproc", "delphes": "12_delphes",
        "replicas": "10_replicas",
    },
    "Demo/madgraph": {"single": "07_single"},
    "Demo/seed_sweep": {"default": "01_default", "spread": "01_spread"},
    "Demo/sherpa": {"single": "04_single", "pdf": "01_pdf"},
    "Demo/validation": {"default": "default", "single": "single"},
    "Demo/whizard": {"single": "06_single"},
    "Generators/generators": {"compare": "compare"},}


def test_the_default_appendixes_name_every_fixture_configuration_s_folder_as_before():
    now = {name: {key: tools_point.run_dir(errand, c).name for key, c in errand.configurations.items()}
           for name in BEFORE for errand in [config.load(name)]}
    assert now == BEFORE


def test_an_events_list_keeps_its_folder_bare_and_its_count_in_the_suffix(scratch):
    for serial, names in ((None, ["one_1k", "one_2.5M"]), (3, ["03_one_1k", "03_one_2.5M"])):
        errand = parse(raw(errand__cfgs__one__event_count=[1000, 2500000], errand__cfgs__one__serial=serial,
                           errand__configuration="one_1k"), scratch)
        assert [c.folder for c in errand.configurations.values()] == ["one", "one"]
        assert [tools_point.run_dir(errand, c).name for c in errand.configurations.values()] == names


def one(scratch, **table):
    """configuration `one` (serial 1) of the base errand with `table` laid in its own table."""
    data = raw(errand__cfgs__one__serial=1, **{f"errand__cfgs__one__{k}": v for k, v in table.items()})
    return parse(data, scratch).pick("one")


def test_a_fixed_quantity_in_the_suffix_appends_its_tag(scratch):
    c = one(scratch, suffix=["pdf"], static={"pdf": "NNPDF23lo"})
    assert tools_point.name_of(c, c.serial) == "01_one_NNPDF23lo" and c.appendix_notes == []


def test_a_name_in_both_is_the_suffix_s_and_said_when_its_own_table_names_both(scratch):
    c = one(scratch, prefix=["serial"], suffix=["serial", "pdf"], static={"pdf": "MSTW08lo"})
    assert tools_point.name_of(c, 1) == "one_01_MSTW08lo"
    assert c.appendix_notes == ["serial is in both prefix and suffix: it names the folder's end"]


def test_a_quantity_the_configuration_varies_is_left_out_and_said(scratch):
    c = one(scratch, suffix=["pdf"], sweeps=["pdf"])
    assert tools_point.name_of(c, 1) == "01_one"
    assert c.appendix_notes == ["pdf varies here: left out of the folder's name"]


def test_a_name_not_a_quantity_is_refused_with_the_nearest(scratch):
    with pytest.raises(HeimdallError, match="not a quantity, serial or events") as caught:
        one(scratch, suffix=["pfd"])
    assert "pdf" in str(caught.value.hint)


def test_a_quantity_with_no_tag_here_is_refused(scratch):
    with pytest.raises(HeimdallError, match="has no tag here"):
        one(scratch, suffix=["pdf"])


def test_the_serial_s_place_is_a_pattern_of_digits(scratch):
    c = one(scratch, prefix=[], suffix=["serial", "pdf"], static={"pdf": "MSTW08lo"})
    pattern = tools_point.name_pattern(c)
    assert pattern.fullmatch("one_07_MSTW08lo")[1] == "07" and not pattern.fullmatch("one_7_MSTW08lo")


def two(scratch, suffix) -> dict:
    """Two configurations of one folder fixing other pdfs, named by `suffix`, the runner numbering both."""
    cfg = lambda tag: {"tools": [["pythia", "rivet"]], "label": "pair", "static": {"pdf": tag}, "suffix": suffix}
    return raw(errand__cfgs={"a": cfg("MSTW08lo"), "b": cfg("NNPDF23lo")}, errand__configuration="a")


def test_two_configurations_fixing_other_pdfs_named_by_them_share_no_folder(scratch):
    errand = parse(two(scratch, ["pdf"]), scratch)
    assert {tools_point.label_of(c) for c in errand.configurations.values()} == {"pair_MSTW08lo", "pair_NNPDF23lo"}
    config_imports._own_folders(errand)                                      # as config.load checks it
    with pytest.raises(HeimdallError, match="would both write Demo/t/NN_pair"):
        config_imports._own_folders(parse(two(scratch, []), scratch))


def test_points_json_and_the_run_started_event_name_the_run_s_folder(scratch):
    from types import SimpleNamespace
    from runner import record, stages, stopping
    from helpers import plan
    data = raw(errand__cfgs__one__serial=1, errand__cfgs__one__prefix=[], errand__cfgs__one__suffix=["serial"])
    errand, c, point = plan(data, scratch, "one")
    assert record.points_manifest([point], errand, c)["folder"] == "one_01"
    planned = SimpleNamespace(errand=errand, configuration=c, plans=[point])
    assert stages.started(planned, stopping.Stopper(), None, "", "t", {})["folder"] == "one_01"
