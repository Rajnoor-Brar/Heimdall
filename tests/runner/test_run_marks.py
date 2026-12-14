"""A configuration folder's mark (V223): where it comes from (`--mark` over the one its record has over
its configuration's `mark` key), where it is kept (records/<run>/mark, the truth, and its plot document's
[source].mark), `heimdall u-rec mark` showing, setting and clearing it, the refusals, and what shows it (`heimdall runs`,
`heimdall status`). A mark is never part of a point's identity."""

from __future__ import annotations

import os
import tomllib

import pytest

from helpers import parse, raw, file_text
from runner import cli, cli_parse, config, config_model, house_status, identity, record, record_snapshot, runs, tools
from runner.errors import HeimdallError
from runner.paths import records_root, results_root

TRUE = {"true": {"tool": "exec", "executable": "/bin/true"}}


def study(scratch, name: str = "marked", **changes):
    """configs/Demo/<name>.toml: one point of /bin/true, its configuration `one` (folder Demo/<name>/01_one, the runner's number), whose
    records and results an earlier session left are gone first."""
    import shutil
    for root in (records_root(), results_root()):
        shutil.rmtree(root / "Demo" / name, ignore_errors=True)
    folder = scratch / "configs" / "Demo"
    folder.mkdir(parents=True, exist_ok=True)
    data = raw(errand__name=name, errand__cfgs__one__tools=[["true"]], tools=TRUE, prelim={}, quantities={}, **changes)
    path = folder / f"{name}.toml"
    path.write_text(file_text(data), encoding="utf-8")
    return path


@pytest.fixture
def configs(scratch):
    os.environ["HEIMDALL_CONFIGS"] = str(scratch / "configs")
    yield scratch
    os.environ.pop("HEIMDALL_CONFIGS", None)


def run(path, *more) -> int:
    return cli.main(["run", str(path), "--plain", *more])


def kept(name: str = "marked") -> tuple[str | None, str | None]:
    """The folder's mark as its record holds it, and as its plot document's [source] does."""
    rel = f"Demo/{name}/01_one"
    document = results_root() / rel / "plot.toml"
    source = tomllib.loads(document.read_text(encoding="utf-8"))["source"] if document.is_file() else {}
    return record_snapshot.run_mark(records_root() / rel), source.get("mark")


def test_a_mark_is_a_short_name():
    for good in ("nlo", "run2.v1", "pdf+scale", "A_b-3", "x" * 40):
        assert config_model.check_mark(good) == good
    for bad in ("", "two words", "x" * 41, "nlo/2", "é", 3):
        with pytest.raises(HeimdallError, match="letters, digits, '.', '_', '\\+' and '-', at most 40"):
            config_model.check_mark(bad, "--mark")


def test_a_configuration_inherits_its_mark_and_a_bad_one_is_refused(scratch):
    assert parse(raw(errand__mark="lo"), scratch).pick("one").mark == "lo"
    assert parse(raw(errand__mark="lo", errand__cfgs__one__mark=""), scratch).pick("one").mark == ""    # "": none
    assert parse(raw(errand__cfgs__one__mark="nlo"), scratch).pick("one").mark == "nlo"
    assert parse(raw(), scratch).pick("one").mark == ""
    with pytest.raises(HeimdallError) as error:
        parse(raw(errand__cfgs__one__mark="n lo"), scratch)
    assert "[cfgs.one].mark" in str(error.value.where)


def test_the_words_before_marks_are_refused(scratch, capsys):
    """A Run's tag was renamed its mark: the old key, flag and command are refused, never read as the mark."""
    for old in ({"errand__tag": "lo"}, {"errand__cfgs__one__tag": "lo"}):
        with pytest.raises(HeimdallError, match="tag"):
            parse(raw(**old), scratch)
    with pytest.raises(SystemExit):
        cli_parse.parser().parse_args(["run", "x.toml", "--tag", "lo"])
    with pytest.raises(SystemExit):
        cli_parse.parser().parse_args(["tag", "Demo/x/01_one"])
    for path in ("errand.mark", "cfg.mark"):
        assert cli.main(["utils", "explain", path]) == 0
    capsys.readouterr()
    assert cli.main(["utils", "explain", "errand.tag"]) != 0
    assert cli.main(["utils", "explain", "cfg.tag"]) == 0                        # a bare leaf: the one `tag` there is
    assert capsys.readouterr().out.startswith("[quantities.<q>].points[].tag")


def test_a_mark_moves_no_identity(scratch):
    """identity.identity hashes what decides a result: a mark is none of it."""
    from runner import quantities, sweep

    def identities(data):
        errand = parse(data, scratch)
        conf = errand.pick("one")
        master = quantities.load_master(errand.assignment, errand.master_toml)
        return [identity.identity(tools.plan_point(errand, conf, p, master)) for p in sweep.points(errand, conf)]

    assert identities(raw(errand__cfgs__one__mark="nlo")) == identities(raw())


def test_the_mark_comes_from_the_flag_else_the_folder_else_the_configuration(configs):
    path = study(configs, errand__cfgs__one__mark="cfg")
    assert run(path, "--rerun") == 0
    assert kept() == ("cfg", "cfg")                                     # the configuration's key, the first time
    assert cli.main(["u-rec", "mark", "Demo/marked/01_one", "mine"]) == 0
    assert kept() == ("mine", "mine")
    assert run(path) == 0
    assert kept() == ("mine", "mine")                                   # run again: the folder keeps its own
    assert run(path, "--mark", "flag") == 0
    assert kept() == ("flag", "flag")                                   # --mark over both
    (entry, *_) = sorted(runs.entries(), key=lambda e: e.started or 0, reverse=True)
    assert entry.configuration_tags == {"one": "flag"}               # the registry carries it


def test_an_unmarked_run_writes_no_mark(configs):
    path = study(configs, "plain")
    assert run(path, "--rerun") == 0
    assert kept("plain") == (None, None)
    assert not (records_root() / "Demo/plain/01_one" / record_snapshot.MARK_FILE).exists()
    (entry,) = runs.entries()
    assert "configuration_tags" not in entry.as_dict()


def test_a_plan_says_the_mark_and_writes_none(configs, capsys):
    path = study(configs, "planned", errand__mark="lo")
    assert run(path, "--plan", "--mark", "nlo") == 0
    assert "mark: nlo (--mark)" in capsys.readouterr().out
    assert run(path, "--plan") == 0
    assert "mark: lo ([errand])" in capsys.readouterr().out
    assert record_snapshot.run_mark(records_root() / "Demo/planned/01_one") is None


def test_a_bad_flag_is_refused_before_anything_runs(configs, capsys):
    path = study(configs, "refused")
    assert run(path, "--mark", "no good") == 2
    assert "is not a mark" in capsys.readouterr().err
    assert not (records_root() / "Demo/refused").exists() and not runs.entries()


def test_heimdall_mark_shows_sets_and_clears(configs, capsys):
    path = study(configs, "shown")
    assert run(path, "--rerun") == 0
    capsys.readouterr()
    assert cli.main(["u-rec", "mark", "Demo/shown/01_one"]) == 0
    assert capsys.readouterr().out == "Demo/shown/01_one has no mark\n"
    assert cli.main(["u-rec", "mark", str(results_root() / "Demo/shown/01_one"), "v1"]) == 0     # a path under results/ too
    assert capsys.readouterr().out == "Demo/shown/01_one: marked v1\n"
    assert kept("shown") == ("v1", "v1")
    assert cli.main(["u-rec", "mark", "Demo/shown/01_one", "v2"]) == 0
    assert capsys.readouterr().out == "Demo/shown/01_one: marked v2 (was v1)\n"
    assert cli.main(["u-rec", "mark", "Demo/shown/01_one"]) == 0
    assert capsys.readouterr().out == "Demo/shown/01_one: v2\n"
    document = (results_root() / "Demo/shown/01_one/plot.toml").read_text(encoding="utf-8")
    assert document.startswith("# A run's plot document")                 # rewritten whole, its header kept
    assert cli.main(["u-rec", "mark", "Demo/shown/01_one", "--clear"]) == 0
    assert capsys.readouterr().out == "Demo/shown/01_one: its mark v2 removed\n"
    assert kept("shown") == ("", None)                                    # cleared: kept as none
    assert run(path) == 0
    assert kept("shown") == ("", None)                                    # nothing gives it one again


def test_a_cleared_mark_is_not_given_again_by_the_key(configs, capsys):
    """--clear lasts: the configuration's `mark` key gives a folder its mark once, never after heimdall u-rec mark took it;
    --mark gives one again. A path into the folder (its plot.toml) names the folder."""
    path = study(configs, "keyed", errand__cfgs__one__mark="lo")
    assert run(path, "--rerun") == 0
    assert kept("keyed") == ("lo", "lo")
    assert cli.main(["u-rec", "mark", str(results_root() / "Demo/keyed/01_one/plot.toml"), "--clear"]) == 0
    assert run(path) == 0
    assert kept("keyed") == ("", None)
    assert run(path, "--mark", "nlo") == 0
    assert kept("keyed") == ("nlo", "nlo")


def test_a_mark_naming_no_folder_is_refused_written_or_read(configs):
    """A mark names folders (a page cell of @mark): never . or .., nor a leading dot; one edited into the record by
    hand is refused when read, naming the file."""
    for bad in (".", "..", ".hidden"):
        with pytest.raises(HeimdallError, match="is not a mark"):
            config_model.check_mark(bad)
    path = study(configs, "edited")
    assert run(path, "--rerun") == 0
    (records_root() / "Demo/edited/01_one" / record_snapshot.MARK_FILE).write_text(f'format = {record.FORMAT}\n[labels]\nmark = ".."\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="is not a mark") as refused:
        record_snapshot.run_mark(records_root() / "Demo/edited/01_one")
    assert str(record_snapshot.MARK_FILE) in str(refused.value.where)


def test_heimdall_mark_refuses(configs, capsys):
    path = study(configs, "refusals")
    assert run(path, "--rerun") == 0
    capsys.readouterr()
    for argv, said in ((["u-rec", "mark", "Demo/refusals/01_one", "a b"], "is not a mark"),
                       (["u-rec", "mark", "Demo/refusals/01_one", "x", "--clear"], "one or the other"),
                       (["u-rec", "mark", "Demo/refusals/01_one/single", "x"], "names a point"),
                       (["u-rec", "mark", "Demo/refusals/none", "x"], "no record Demo/refusals/none"),
                       (["u-rec", "mark", "Demo/refusals"], "names no record")):
        assert cli.main(argv) == 2, argv
        assert said in capsys.readouterr().err, argv
    assert record_snapshot.run_mark(records_root() / "Demo/refusals/01_one") is None


def test_a_mark_without_a_plot_document_is_the_records(configs):
    path = study(configs, "nodoc")
    assert run(path, "--rerun") == 0
    (results_root() / "Demo/nodoc/01_one/plot.toml").unlink()
    assert cli.main(["u-rec", "mark", "Demo/nodoc/01_one", "kept"]) == 0
    assert record_snapshot.run_mark(records_root() / "Demo/nodoc/01_one") == "kept"
    assert not (results_root() / "Demo/nodoc/01_one/plot.toml").exists()


def test_runs_and_status_show_the_mark(configs, capsys):
    entry = runs.RunEntry.parse({"id": "20261031-1200-ab", "config": "/w/configs/Demo/t.toml", "work": "/w",
                                 "configurations": ["one", "two"], "configuration_serials": {"one": 2},
                                 "configuration_tags": {"one": "nlo"}, "started": 1.0, "finished": 2.0,
                                 "code": 0, "pid": 1, "host": runs.host()})
    lines = house_status.runs_listing([entry], [], {}, now=3.0, limit=5)
    assert "    Demo/t · 02_one [nlo], two" in lines
    path = study(configs, "status", errand__cfgs__one__mark="lo")
    assert run(path, "--rerun") == 0
    capsys.readouterr()
    assert cli.main(["status", str(path)]) == 0
    assert capsys.readouterr().out.splitlines()[0].startswith("status · one [lo] (Demo/status/01_one): 1 complete")


def test_the_mark_file_is_toml_with_labels(tmp_path):
    folder = tmp_path / "r"
    folder.mkdir()
    (folder / record_snapshot.MARK_FILE).write_text("", encoding="utf-8")                       # empty: a cleared Run
    assert record_snapshot.read_labels(folder) == {"mark": ""} and record_snapshot.run_mark(folder) == ""
    record_snapshot.write_labels(folder, {"shower": "new", "mark": "nlo"})
    assert (folder / record_snapshot.MARK_FILE).read_text(encoding="utf-8") == f'format = {record.FORMAT}\n\n[labels]\nmark = "nlo"\nshower = "new"\n'
    assert record_snapshot.run_mark(folder) == "nlo" and record_snapshot.run_labels(folder) == {"shower": "new"}
    record_snapshot.write_run_mark(folder, "lo")                                               # the mark moves, the labels stay
    assert record_snapshot.read_labels(folder) == {"mark": "lo", "shower": "new"}
    record_snapshot.write_run_mark(folder, None)
    assert record_snapshot.read_labels(folder) == {"shower": "new"} and record_snapshot.run_mark(folder) is None
    record_snapshot.write_labels(folder, None)
    assert record_snapshot.read_labels(folder) is None
    (folder / record_snapshot.MARK_FILE).write_text("format = 9\n[labels]\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match="format 9"):
        record_snapshot.read_labels(folder)


def test_an_old_records_tag_is_refused_naming_it_never_lost_unsaid(tmp_path):
    folder = tmp_path / "r"
    folder.mkdir()
    (folder / record_snapshot.MARK_FILE).write_text(f"format = {record.FORMAT}\n[labels]\ntag = \"lo\"\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match="'tag' was the mark's name"):
        record_snapshot.read_labels(folder)
    (folder / record_snapshot.MARK_FILE).unlink()
    (folder / "tag").write_text("lo\n", encoding="utf-8")                                      # a record from before round 10
    with pytest.raises(HeimdallError, match="a 'tag' file") as caught:
        record_snapshot.read_labels(folder)
    assert caught.value.where == str(folder / "tag")


def test_heimdall_mark_sets_labels_and_a_bare_word_is_the_mark(configs, capsys):
    path = study(configs, "labels")
    assert run(path, "--rerun") == 0
    capsys.readouterr()
    rel = "Demo/labels/01_one"
    assert cli.main(["u-rec", "mark", rel, "shower=new", "nlo", "pdfset=v2"]) == 0
    assert capsys.readouterr().out == f"{rel}: shower = new, marked nlo, pdfset = v2\n"
    assert record_snapshot.read_labels(records_root() / rel) == {"mark": "nlo", "shower": "new", "pdfset": "v2"}
    source = tomllib.loads((results_root() / rel / "plot.toml").read_text(encoding="utf-8"))["source"]
    assert source["mark"] == "nlo" and source["labels"] == {"shower": "new", "pdfset": "v2"}       # mirrored
    assert cli.main(["u-rec", "mark", rel]) == 0
    assert capsys.readouterr().out == f"{rel}: nlo, pdfset=v2, shower=new\n"
    assert cli.main(["u-rec", "mark", rel, "shower=", "pdfset=v3"]) == 0                                    # key= removes, the rest changes
    assert capsys.readouterr().out == f"{rel}: shower removed, pdfset = v3\n"
    assert record_snapshot.read_labels(records_root() / rel) == {"mark": "nlo", "pdfset": "v3"}
    assert cli.main(["u-rec", "mark", rel, "mark="]) == 0                                                    # mark= clears the mark alone
    assert record_snapshot.read_labels(records_root() / rel) == {"mark": "", "pdfset": "v3"}
    assert cli.main(["u-rec", "mark", rel, "--clear"]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"{rel}: pdfset=v3 removed"
    assert record_snapshot.read_labels(records_root() / rel) == {"mark": ""}
    source = tomllib.loads((results_root() / rel / "plot.toml").read_text(encoding="utf-8"))["source"]
    assert "mark" not in source and "labels" not in source


def test_a_mark_given_by_a_run_leaves_its_labels(configs):
    path = study(configs, "keeps")
    assert run(path, "--rerun") == 0
    assert cli.main(["u-rec", "mark", "Demo/keeps/01_one", "shower=new"]) == 0
    assert run(path, "--mark", "nlo") == 0
    assert record_snapshot.read_labels(records_root() / "Demo/keeps/01_one") == {"mark": "nlo", "shower": "new"}
    assert tomllib.loads((results_root() / "Demo/keeps/01_one/plot.toml").read_text(encoding="utf-8"))["source"]["labels"] == {"shower": "new"}


def test_a_label_is_a_lower_case_name_and_a_mark_like_value(configs, capsys):
    path = study(configs, "badlabels")
    assert run(path, "--rerun") == 0
    for words, said in ((["Shower=new"], "is not one"), (["run=x"], "attribute of every across page"),
                        (["events=5"], "attribute of every across page"), (["shower=a b"], "is not a mark"),
                        (["shower=new", "--clear"], "one or the other")):
        assert cli.main(["u-rec", "mark", "Demo/badlabels/01_one", *words]) == 2, words
        assert said in capsys.readouterr().err, words
    assert record_snapshot.read_labels(records_root() / "Demo/badlabels/01_one") is None            # nothing written by the refused
