"""Mergers (design 22 P2, round 46 P2.1): the `merger` category; a producing tool's [shard], its handler and what each
mode sets in it; {shards}; the refusals a plan makes of a mode a tool does not declare or a product with no handler."""

from __future__ import annotations

import shutil
import stat
from pathlib import Path

import pytest

from core.primitives import errors
from core.primitives import paths
from core.tools import tools_cards
from core.tools import tools_folders
from core.primitives.errors import HeimdallError

MERGER = ('[tool]\ncategory = "merger"\nexecutable = "{work}/tools/cat/cat.py"\n\n[card]\nstyle = "none"\n\n'
          '[command]\nargv = ["{exe}", "{header}", "-o", "{partial:output}", "{shards}"]\n\n'
          '[options]\nheader = { kind = "flag", flag = "--header", default = false }\n')
CAT = ('#!/usr/bin/env python3\nimport sys\nargs = sys.argv[1:]\nout = args[args.index("-o") + 1]\n'
       'files = [a for a in args if not a.startswith("-") and a != out]\n'
       'with open(out, "w") as f:\n'
       '    f.write("header\\n" if "--header" in args else "")\n'
       '    f.write("".join(open(p).read() for p in files) + " ".join(a for a in args if a.startswith("--x")))\n')


@pytest.fixture
def work(scratch, monkeypatch):
    """A work dir of the test's own: its tools/ searched before Heimdall's."""
    root = scratch / "w"
    (root / "configs" / "P").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORK", str(root))
    paths.reset()
    yield root
    paths.reset()


def folder(work: Path, name: str, text: str) -> Path:
    target = work / "tools" / name
    target.mkdir(parents=True, exist_ok=True)
    (target / "tool.toml").write_text(text, encoding="utf-8")
    paths.reset()
    return target


def producer(work: Path, shard: str) -> None:
    folder(work, "gen", f'[tool]\nexecutable = "x"\n\n[outputs]\nproducts = ["dat"]\n\n[shard]\n{shard}')


def test_merge_is_a_merger_and_the_combiner():
    assert tools_folders.folders()["merge"].get("tool", "category") == tools_folders.MERGER
    assert tools_cards.combiner() == ("merge", (".yoda",))


@pytest.mark.parametrize("mode, flagged", [("append", True), ("stack", False)])
def test_rivets_handler_is_merge_with_e_in_append_and_without_in_stack(scratch, mode, flagged):
    handler, settings = tools_cards.shard_handler("rivet", mode)
    shards = [scratch / "s1.yoda", scratch / "s2.yoda"]
    argv, env, partial = tools_cards.merger_argv(handler, shards, scratch / "jets.yoda", settings)
    assert handler == "merge" and ("-e" in argv) is flagged
    assert argv[-2:] == [str(s) for s in shards] and argv[argv.index("-o") + 1] == str(partial)
    assert partial == scratch / "jets.partial.yoda" and "RIVET_ANALYSIS_PATH" in env


def test_an_exec_merger_takes_shards_and_a_modes_args(work, scratch):
    tool = folder(work, "cat", MERGER)
    (tool / "cat.py").write_text(CAT, encoding="utf-8")
    (tool / "cat.py").chmod((tool / "cat.py").stat().st_mode | stat.S_IXUSR)
    producer(work, 'handler = "cat"\nappend = { header = true, args = ["--x1"] }\nstack = {}\n')
    shards = []
    for i in (1, 2, 3):
        shards.append(scratch / f"s{i}.dat")
        shards[-1].write_text(f"{i}\n", encoding="utf-8")
    handler, settings = tools_cards.shard_handler("gen", "append")
    argv, _, _ = tools_cards.merger_argv(handler, shards, scratch / "all.dat", settings)
    assert argv[1] == "--header" and argv[-4:] == [*map(str, shards), "--x1"]
    merged = tools_cards.merge_files(shards, scratch / "all.dat", handler, settings)
    assert merged.read_text(encoding="utf-8") == "header\n1\n2\n3\n--x1"
    handler, settings = tools_cards.shard_handler("gen", "stack")
    assert tools_cards.merge_files(shards, scratch / "sum.dat", handler, settings).read_text(encoding="utf-8") == "1\n2\n3\n"


def test_a_mode_the_tool_does_not_declare_is_refused_naming_its_modes(work):
    producer(work, 'handler = "merge"\nappend = { equivalent = true }\n')
    with pytest.raises(HeimdallError, match="gen cannot stack its shards: its \\[shard\\] allows append"):
        tools_cards.shard_handler("gen", "stack")


def test_a_product_written_in_a_shard_without_a_handler_is_refused_naming_it():
    with pytest.raises(HeimdallError, match="pythia writes hepmc inside a shard and has no \\[shard\\] handler"):
        tools_cards.shard_handler("pythia", "append", ("hepmc",))


def test_a_handler_that_is_no_merger_is_refused(work):
    producer(work, 'handler = "rivet"\nappend = {}\n')
    with pytest.raises(HeimdallError, match='handler = "rivet" is a folder of category "analysis-application", not a merger'):
        tools_folders.folders()


def test_a_handler_that_is_no_folder_is_refused(work):
    producer(work, 'handler = "merj"\nappend = {}\n')
    with pytest.raises(HeimdallError, match='handler = "merj" is no tool folder'):
        tools_folders.folders()


def test_a_mode_setting_an_option_the_handler_lacks_is_refused(work):
    producer(work, 'handler = "merge"\nappend = { equivalnt = true }\n')
    with pytest.raises(HeimdallError, match="append sets equivalnt, which merge has no option for") as caught:
        tools_folders.folders()
    assert "equivalent" in caught.value.hint


@pytest.mark.parametrize("shard, message", [
    ('append = {}\n', "handler names the merger folder"),
    ('handler = "merge"\nappend = true\n', "\\[shard\\].append is a table"),
    ('handler = "merge"\nsplit = {}\n', "unknown key \\[shard\\].split"),
    ('handler = "merge"\n', "allows no mode"),
    ('handler = "merge"\nappend = { args = "-e" }\n', "args is a list"),
])
def test_a_malformed_shard_table_is_refused(work, shard, message):
    producer(work, shard)
    with pytest.raises(HeimdallError, match=message):
        tools_folders.folders()


def test_the_new_shard_table_is_not_read_as_the_old_copies(scratch, capsys, monkeypatch):
    monkeypatch.setattr(errors, "_SAID", set())
    (scratch / "tool.toml").write_text('[tool]\nexecutable = "x"\n\n[shard]\nhandler = "merge"\nappend = {}\n',
                                       encoding="utf-8")
    spec = tools_folders._spec(scratch / "tool.toml")
    assert spec["shard"] == {"handler": "merge", "append": {}} and "copies" not in spec
    assert "is now" not in capsys.readouterr().err


def test_the_shipped_folders_load_with_their_handlers():
    known = tools_folders.folders()
    shards = {name: f.spec["shard"] for name, f in known.items() if "shard" in f.spec}
    assert shards == {"rivet": {"handler": "merge", "append": {"equivalent": True}, "stack": {"equivalent": False}},
                      "delphes": {"handler": "hadd", "append": {}}}


# ── hadd: Delphes's shards and copies (design 22 P6, round 46 P7) ───────────────────────────────────

def test_hadd_is_a_merger_delphes_handler_and_its_copies_merge(scratch):
    known = tools_folders.folders()
    assert known["hadd"].get("tool", "category") == tools_folders.MERGER and known["delphes"].get("copies", "merge") == "hadd"
    handler, settings = tools_cards.shard_handler("delphes", "append")
    shards = [scratch / "s1.root", scratch / "s2.root"]
    argv, _, partial = tools_cards.merger_argv(handler, shards, scratch / "delphes.root", settings)
    assert handler == "hadd" and argv[1:] == ["-f", str(partial), *map(str, shards)]
    assert partial == scratch / "delphes.partial.root"


def test_hadd_a_stack_of_delphes_is_refused_naming_the_tool():
    with pytest.raises(HeimdallError, match="delphes") as refused:
        tools_cards.shard_handler("delphes", "stack")
    assert "append" in str(refused.value) + (refused.value.hint or "")


@pytest.mark.skipif(not shutil.which("DelphesHepMC3") or not shutil.which("hadd"), reason="gjallarhorn: DelphesHepMC3, hadd")
def test_hadd_a_copies_merge_checks_the_merged_count_against_the_producer():
    """Design 22 P6's count check, for copies: the merged tree's entries against what Pythia wrote to every share (its
    sidecar, named by the first share, holds the total)."""
    from core.tools import planning as session_plan
    from core.tools.request import RunRequest
    planned = session_plan.build_plans(RunRequest(config="Demo/jets", overrides=("tools.delphes.copies=2",)), "delphes")
    (plan,) = planned.plans
    merge = plan.rendered["delphes.merge"]
    assert merge.argv[0].endswith("hadd") and merge.argv[1] == "-f"
    product, sidecar, reader, key = merge.count_check
    assert (product.name, sidecar.name, reader, key) == ("delphes.partial.root", "showered.s1.hepmc.json", "root:Delphes", None)
