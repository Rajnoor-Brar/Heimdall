"""Shards run, merged by whoever ends the last (design 22 P4, round 46 P4): the shard is the unit; the thread that
completes a point's last shard merges it, under the point's lock; a failed shard reruns alone; merge.json and the
count check. The chain is real: a work dir's producer, whose [shard] names a merger of its own, run by `heimdall run`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from core.primitives import paths
from support import HEIMDALL3 as HEIMDALL

MAKE = '''#!/usr/bin/env python3
import json, os, sys
args = [a for a in sys.argv[1:] if a]
config, out = args[0], args[-1]
value = open(config).read().split("q = ")[1].split()[0]
work = os.environ["HEIMDALL_WORK"]
open(os.path.join(work, "made.log"), "a").write(value + "\\n")
if os.path.exists(os.path.join(work, "fail_" + value)):
    sys.exit(3)
open(out, "w").write(value + "\\n")
final = out.replace(".partial", "")
json.dump({"events": int(os.environ.get("EVENTS", "0") or 0) or 5}, open(final + ".json", "w"))
'''
CAT = '''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
out = args[args.index("-o") + 1]
inputs = [a for a in args if not a.startswith("-") and a != out]
open(out, "w").write("".join(open(p).read() for p in inputs))
events = sum(json.load(open(p + ".json"))["events"] for p in inputs)
if os.path.exists(os.path.join(os.environ["HEIMDALL_WORK"], "drop_one")):
    events -= 1
json.dump({"events": events}, open(out.replace(".partial", "") + ".json", "w"))
'''
GEN = '''[tool]
category    = "custom"
config_file = true
status      = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "{config}", "{arguments}"]

[outputs]
event_count = "json:events"

[shard]
handler = "cat"
append  = {}
stack   = {}
'''
CAT_TOML = '''[tool]
category   = "merger"
executable = "{work}/tools/cat/cat.py"
status     = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "-o", "{partial:output}", "{shards}"]
'''
ERRAND = '''[errand]
name = "s"
assignment = "P"
configuration = "one"
events = 10
threads = 1
library = {library}

[cfgs.one]
points  = {{ q = "all", r = "all" }}
combine = {combine}
chain   = ["make"]

[tools.make]
uses        = "gen"
executable  = "{script}"
arguments   = ["{{partial:output}}"]
consumes    = ["q", "r"]
output      = "x.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}]

[quantities.r]
points = [{{ tag = "r1", value = 1 }}, {{ tag = "r2", value = 2 }}, {{ tag = "r3", value = 3 }}]
'''


@pytest.fixture
def work(scratch, monkeypatch):
    """A work dir of the test's own, with the producer and the merger as its tools."""
    root = scratch / "w"
    (root / "configs" / "P").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for name, text, script in (("gen", GEN, None), ("cat", CAT_TOML, CAT)):
        (root / "tools" / name).mkdir(parents=True)
        (root / "tools" / name / "tool.toml").write_text(text, encoding="utf-8")
        if script:
            (root / "tools" / name / "cat.py").write_text(script, encoding="utf-8")
            (root / "tools" / name / "cat.py").chmod(0o755)
    (root / "make.py").write_text(MAKE, encoding="utf-8")
    (root / "make.py").chmod(0o755)
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield root
    paths.reset()


def run(work: Path, combine: str = '["r"]', *more: str, library: str = "false", name: str = "s",
        alike: bool = False) -> subprocess.CompletedProcess:
    """`alike`: a and b hold one value, so their shards are the same samples; `name`: another errand of them."""
    text = ERRAND.format(combine=combine, script=work / "make.py", library=library).replace('name = "s"', f'name = "{name}"')
    (work / "configs" / "P" / f"{name}.toml").write_text(text.replace(
        '{ tag = "b", value = 2 }', '{ tag = "b", value = 1 }') if alike else text, encoding="utf-8")
    return subprocess.run([str(HEIMDALL), "run", f"P/{name}", "--wait", "--stages", "points",
                           "--runs", '{"busy_wait": 0.5}', *more], cwd=work,
                          capture_output=True, text=True, encoding="utf-8", timeout=300,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "PY3": sys.executable})


def made(work: Path) -> list[str]:
    log = work / "made.log"
    return log.read_text(encoding="utf-8").split() if log.exists() else []


def point_dir(work: Path, kind: str, name: str) -> Path:
    (found,) = (work / kind).glob(f"P/s/*/points/{name}") if kind == "results" else (work / kind).glob(f"P/s/*/points/{name}")
    return found


def test_unit_each_shard_runs_and_the_last_merges_its_point(work):
    done = run(work)
    assert done.returncode == 0, done.stdout + done.stderr
    assert sorted(made(work)) == ["1", "1", "1", "2", "2", "2"]                  # six shards, each once
    for name, value in (("a", "1"), ("b", "2")):
        merged = point_dir(work, "results", name)
        assert (merged / "x.txt").read_text(encoding="utf-8") == f"{value}\n" * 3
        assert sorted(p.name for p in (merged / "shards").iterdir()) == ["r1", "r2", "r3"]
        record = point_dir(work, "records", name)
        assert (record / ".complete").is_file() and (record / "shards" / "r1" / ".complete").is_file()


def test_merge_json_holds_the_tree_the_shards_and_the_counts(work):
    assert run(work).returncode == 0
    merged = json.loads((point_dir(work, "records", "a") / "merge.json").read_text(encoding="utf-8"))
    assert merged["point"] == "a" and merged["events"] == 10 and merged["count"] == 15.0
    assert [s["tag"] for s in merged["shards"]] == ["r1", "r2", "r3"] and [s["events"] for s in merged["shards"]] == [4, 3, 3]
    assert all(s["identity"] and s["seed"] for s in merged["shards"]) and [s["count"] for s in merged["shards"]] == [5.0] * 3
    (merge,) = merged["merges"]
    assert merge["mode"] == "append" and merge["inputs"] == [5.0] * 3 and merge["argv"][1] == "-o"


def test_merge_an_append_whose_count_is_not_the_sum_fails_and_keeps_its_shards(work):
    (work / "drop_one").write_text("", encoding="utf-8")
    done = run(work)
    record = point_dir(work, "records", "a")
    from core.watcher import record as watched
    said = watched.attempts(record.parent.parent, "a")[-1]["message"]
    assert done.returncode != 0 and "merged 14 events of 15 in its 3 inputs" in said, said
    assert not (record / ".complete").exists() and (record / "shards" / "r2" / ".complete").is_file()
    (work / "drop_one").unlink()
    before = len(made(work))
    assert run(work).returncode == 0 and len(made(work)) == before          # merged again, nothing generated
    assert (record / ".complete").is_file()


def test_merge_stack_records_each_component(work):
    done = run(work, '{ q = "stack", r = "append" }')
    assert done.returncode == 0, done.stdout + done.stderr
    merged = json.loads((point_dir(work, "records", "combined") / "merge.json").read_text(encoding="utf-8"))
    assert [(m["level"], m["mode"], m["inputs"]) for m in merged["merges"]] == [
        (1, "append", [5.0] * 3), (1, "append", [5.0] * 3), (2, "stack", [15.0, 15.0])]
    assert (point_dir(work, "results", "combined") / "x.txt").read_text(encoding="utf-8") == "1\n1\n1\n2\n2\n2\n"
    shards = point_dir(work, "results", "combined") / "shards"
    assert {d.name: (d / "x.txt").read_text(encoding="utf-8") for d in shards.iterdir()} == {   # each shard's own, untouched
        f"{q}_{r}": f"{v}\n" for q, v in (("a", 1), ("b", 2)) for r in ("r1", "r2", "r3")}


def test_unit_a_failed_shard_reruns_alone_and_then_its_point_merges(work):
    (work / "fail_2").write_text("", encoding="utf-8")
    assert run(work).returncode != 0
    assert sorted(made(work)) == ["1", "1", "1", "2", "2", "2"]
    assert (point_dir(work, "records", "a") / ".complete").is_file()
    assert not (point_dir(work, "records", "b") / ".complete").exists()
    (work / "fail_2").unlink()
    done = run(work)
    assert done.returncode == 0, done.stdout + done.stderr
    assert sorted(made(work)[6:]) == ["2", "2", "2"]                          # b's shards alone, then b merged
    assert (point_dir(work, "records", "b") / ".complete").is_file()


def test_unit_a_rerun_reruns_the_shards_and_merges_once(work):
    assert run(work).returncode == 0
    done = run(work, '["r"]', "--rerun")
    assert done.returncode == 0, done.stdout + done.stderr
    assert len(made(work)) == 12
    from core.watcher import record as watched
    assert len(watched.attempts(point_dir(work, "records", "a").parent.parent, "a")) == 2   # merged once a run


def test_unit_a_shard_is_linked_to_its_library_entry_and_kept_by_prune(work):
    from core.tools import library
    done = run(work, library="true")
    assert done.returncode == 0, done.stdout + done.stderr
    shard = point_dir(work, "records", "a") / "shards" / "r1"
    assert shard.is_symlink() and Path(os.readlink(shard)).parent.name == "library"
    assert (point_dir(work, "results", "a") / "shards" / "r1").is_symlink()
    linked = library.links("P")
    assert len(linked) == 6 and all(len(found) == 2 for found in linked.values())   # six entries, records' and results'
    assert library.prune("P") == ["nothing to prune: every library point is linked"]   # each shard's entry
    assert library.verify("P")[1] == 0


def test_a_library_shard_two_points_share_is_made_once(work):
    done = run(work, library="true", alike=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert made(work) == ["1"] * 3                                 # three samples, not six
    for name in ("a", "b"):
        assert (point_dir(work, "results", name) / "x.txt").read_text(encoding="utf-8") == "1\n" * 3
        assert (point_dir(work, "records", name) / "shards" / "r1").is_symlink()


def test_a_rerun_makes_a_shared_library_shard_again_once(work):
    assert run(work, library="true", alike=True).returncode == 0
    done = run(work, '["r"]', "--rerun", library="true", alike=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert made(work) == ["1"] * 6


def test_a_point_whose_shards_are_all_in_the_library_links_and_merges_them(work):
    from core.tools import library
    assert run(work, library="true").returncode == 0
    done = run(work, library="true", name="t")
    assert done.returncode == 0, done.stdout + done.stderr
    assert len(made(work)) == 6                                    # t made none
    (merged,) = (work / "results").glob("P/t/*/points/a/x.txt")
    assert merged.read_text(encoding="utf-8") == "1\n" * 3
    assert all(len(found) == 4 for found in library.links("P").values())     # each entry linked by both Runs
    assert all(len(entry["runs"]) == 2 for entry in library.entries("P").values())


def test_a_merge_links_a_shard_another_run_put_in_the_library_since_the_launch(work):
    """A spare this Run never ran is among the complete ones its merge takes."""
    from core.execution import point as pointmod
    from core.tools import planning
    from core.tools.request import RunRequest
    assert run(work, library="true").returncode == 0
    planned = planning.build_plans(RunRequest(config="P/s", configuration="one"), "one")
    merged = next(p for p in planned.every if p.point.name == "a")
    shard = merged.folders.points / "a" / "shards" / "r2"
    shard.unlink()
    pointmod.enter(merged)
    assert shard.is_symlink()
