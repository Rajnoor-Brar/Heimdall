"""A point planned as shards and merges (design 22 P3, round 46 P3): combine's forms and a plain split's sizes (P3.1),
the shards and the merge tree (P3.2), the point's identity (P3.3), and --plan and --why (P3.4)."""

from __future__ import annotations

import pytest

from core.errand.config_model import shard_sizes
from core.primitives.errors import HeimdallError

from helpers import parse, raw

REPLICA = {"target": "pythia/seed", "values": [1, 2, 3], "tags": ["s1", "s2", "s3"]}


def configuration(scratch, **changes):
    return parse(raw(**changes), scratch).pick(None)


# ── P3.1: the forms and the sizes ───────────────────────────────────────────────────────────────

def test_form_a_list_is_every_quantity_appended(scratch):
    conf = configuration(scratch, quantities__replica=REPLICA, errand__cfgs__one__sweeps=["pdf", "replica"],
                         errand__cfgs__one__combine=["replica"])
    assert conf.combine == {"replica": "append"}


def test_form_a_table_gives_each_quantity_its_mode(scratch):
    conf = configuration(scratch, quantities__replica=REPLICA, errand__cfgs__one__sweeps=["pdf", "replica"],
                         errand__cfgs__one__combine={"replica": "append", "pdf": "stack"})
    assert conf.combine == {"replica": "append", "pdf": "stack"}


def test_form_an_unknown_mode_is_refused_naming_the_two(scratch):
    with pytest.raises(HeimdallError, match="combine.replica = 'split': a mode is 'append' or 'stack'"):
        configuration(scratch, quantities__replica=REPLICA, errand__cfgs__one__sweeps=["pdf", "replica"],
                      errand__cfgs__one__combine={"replica": "split"})


def test_form_a_table_still_names_only_swept_axes(scratch):
    with pytest.raises(HeimdallError, match="combine names 'replica', which is not swept here"):
        configuration(scratch, quantities__replica=REPLICA, errand__cfgs__one__combine={"replica": "append"})


@pytest.mark.parametrize("events, shards, shard_events, sizes", [
    (1_000_000, 3, 0, [333_334, 333_333, 333_333]),
    (1_000_000, 0, 250_000, [250_000] * 4),
    (1_050_000, 0, 250_000, [250_000] * 4 + [50_000]),
    (10, 0, 0, []),
])
def test_size_of_a_split(events, shards, shard_events, sizes):
    assert shard_sizes(events, shards, shard_events) == sizes and sum(sizes) in (events, 0)


def test_size_shards_and_shard_events_without_events_make_their_product(scratch):
    conf = configuration(scratch, errand__event_count=None, errand__cfgs__one__shards=4,
                         errand__cfgs__one__shard_events=250_000)
    assert (conf.events, conf.shards, conf.shard_events, conf.shard_note) == (1_000_000, 4, 250_000, "")


def test_size_all_three_disagreeing_the_shard_size_wins_and_says_so(scratch):
    conf = configuration(scratch, errand__event_count=1_000_000, errand__cfgs__one__shards=3,
                         errand__cfgs__one__shard_events=250_000)
    assert (conf.events, conf.shards, conf.shard_events) == (1_000_000, 4, 250_000)
    assert conf.shard_note == "shards = 3 set aside: shard_events = 250,000 makes 4 shard(s) of 1,000,000 events"


def test_size_events_and_shards_alone(scratch):
    conf = configuration(scratch, errand__event_count=1_000_000, errand__cfgs__one__shards=3)
    assert (conf.events, conf.shards, conf.shard_events, conf.shard_note) == (1_000_000, 3, 0, "")


@pytest.mark.parametrize("changes, message", [
    ({"errand__event_count": None, "errand__cfgs__one__shards": 4}, "no events"),
    ({"errand__cfgs__one__shards": 11}, "shards = 11 is more than the 10 events"),
    ({"errand__cfgs__one__shards": 0}, "shards"),
])
def test_size_what_cannot_split_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        configuration(scratch, **changes)


# ── P3.2: the shards and the tree ────────────────────────────────────────────────────────────────

def merged_plans(data, scratch):
    """A configuration's points as session_plan plans them: merged points of shards, identities and seeds set."""
    from core.errand import quantities
    from core.tools import record
    from core.errand import sweep
    from core.tools import tools
    from core.tools import tools_argv
    from core.tools.planning import _planned_points
    errand = parse(data, scratch)
    conf = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, conf)
    _, plans = _planned_points(errand, conf, master, points, tools.units(errand, conf, points))
    record.assign_seeds(tools.shards_of(plans))
    for plan in tools.shards_of(plans):
        tools_argv.finalise(plan, plan.seed)
    return errand, conf, plans


def replicas(**changes):
    return raw(**{"quantities__replica": REPLICA, "errand__cfgs__one__sweeps": ["pdf", "replica"],
                  "errand__cfgs__one__combine": ["replica"], **changes})


def unsharded(data, scratch, point: int, events: int):
    """The point `point` of `data` without combine or a split, planned at `events`: what a shard is."""
    from core.tools import identity
    from core.errand import quantities
    from core.errand import sweep
    from core.tools import tools
    errand = parse(data, scratch)
    conf = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plan = tools.plan_point(errand, conf, sweep.points(errand, conf)[point], master, events=events)
    return identity.identity(plan)


def test_tree_the_replicas_of_each_pdf_are_one_point_of_three_shards(scratch):
    _, _, plans = merged_plans(replicas(), scratch)
    assert [p.point.name for p in plans] == ["MSTW08lo", "NNPDF23lo"]
    first = plans[0]
    assert [s.point.name for s in first.shards] == ["MSTW08lo/shards/s1", "MSTW08lo/shards/s2", "MSTW08lo/shards/s3"]
    assert [s.events for s in first.shards] == [4, 3, 3] and first.events == 10          # append: 10 among three
    assert first.point.choice == {"pdf": 0} and first.shards[1].point.choice == {"pdf": 0, "replica": 1}
    assert first.shards[0].res == first.res / "shards" / "s1" and first.shards[0].out == first.out / "shards" / "s1"
    assert [[s.tag for s in g] for g in first.groups] == [["rivet.append"]]
    merge = first.rendered["rivet.append"]
    assert merge.argv[1:4] == ["-e", "-o", str(first.res / "jets.partial.yoda")]
    assert merge.argv[4:] == [str(s.res / "jets.yoda") for s in first.shards]
    assert first.tree == [{"level": 1, "mode": "append", "combines": ["replica"], "product": "jets.yoda",
                           "merges": [{"tag": "rivet.append", "shards": ["s1", "s2", "s3"], "args": []}]}]


def test_tree_appends_merge_below_stacks(scratch):
    _, _, plans = merged_plans(replicas(errand__cfgs__one__combine={"replica": "append", "pdf": "stack"}), scratch)
    (point,) = plans
    assert point.point.name == "combined" and len(point.shards) == 6
    assert [[s.tag for s in g] for g in point.groups] == [["rivet.append.MSTW08lo", "rivet.append.NNPDF23lo"], ["rivet.stack"]]
    first, stack = point.rendered["rivet.append.MSTW08lo"], point.rendered["rivet.stack"]
    assert "-e" in first.argv and first.argv[-3:] == [str(s.res / "jets.yoda") for s in point.shards[:3]]
    assert "-e" not in stack.argv and stack.argv[-2:] == [str(point.out / "merges" / f"jets.{t}.yoda")
                                                          for t in ("MSTW08lo", "NNPDF23lo")]
    assert stack.argv[stack.argv.index("-o") + 1] == str(point.res / "jets.partial.yoda")
    assert [s.events for s in point.shards] == [4, 3, 3, 4, 3, 3] and point.events == 10      # 10 per component
    assert [level["mode"] for level in point.tree] == ["append", "stack"]


def test_tree_a_stack_alone_gives_each_shard_the_events(scratch):
    _, _, plans = merged_plans(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__combine={"pdf": "stack"}), scratch)
    (point,) = plans
    assert [s.events for s in point.shards] == [10, 10] and point.events == 10 and "-e" not in point.rendered["rivet.stack"].argv


def test_tree_what_runs_once_reads_the_merged_product(scratch):
    data = replicas(errand__cfgs__one__tools=[["pythia", "rivet"], "yd2rt"],
                    tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"})
    _, _, plans = merged_plans(data, scratch)
    first = plans[0]
    assert [[s.tag for s in g] for g in first.groups] == [["rivet.append"], ["yd2rt"]]
    assert "yd2rt" not in first.shards[0].rendered                    # the shard's chain ends with the merged tool's group
    assert str(first.res / "jets.yoda") in first.rendered["yd2rt"].argv


def test_tree_a_selector_with_a_post_shard_tool_keeps_its_selectors_and_alternatives(scratch):
    data = raw(
        errand__cfgs__one__tools=[["@gen", "rivet"], "yd2rt"],
        errand__cfgs__one__sweeps=["gen"],
        errand__cfgs__one__shards=2,
        tools__first={"tool": "pythia", "baseconfig": "ep.cmnd", "output_file": "events.hepmc"},
        tools__alt={"tool": "pythia", "baseconfig": "ep.cmnd", "output_file": "events.hepmc"},
        tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"},
        quantities__gen={"values": ["first", "alt"], "tags": ["f1", "al"]},
        quantities__only_first={"values": [10.0, 20.0], "tags": ["t10", "t20"], "target": "first",
                                "key": "PhaseSpace:pTHatMin"},
        static={"pdf": "MSTW08lo", "only_first": "t10"},
    )
    _, _, plans = merged_plans(data, scratch)
    assert [p.point.name for p in plans] == ["f1", "al"]
    assert plans[0].shards[0].consumers["gen"] == [] and "first" in plans[0].shards[0].rendered
    assert plans[1].shards[0].consumers["gen"] == [] and "alt" in plans[1].shards[0].rendered
    assert plans[1].shards[0].consumers["only_first"] == []
    assert "yd2rt" not in plans[0].shards[0].rendered and str(plans[0].res / "jets.yoda") in plans[0].rendered["yd2rt"].argv


def test_tree_combined_selector_plans_each_shard_and_refuses_different_once(scratch):
    data = raw(
        errand__cfgs__one__tools=[["@gen", "rivet"], "yd2rt"],
        errand__cfgs__one__sweeps=["gen"],
        errand__cfgs__one__combine={"gen": "stack"},
        tools__alt={"tool": "pythia", "baseconfig": "ep.cmnd", "output_file": "events.hepmc"},
        tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"},
        quantities__gen={"values": ["pythia", "alt"], "tags": ["py", "al"]},
        static={"pdf": "MSTW08lo"},
    )
    _, _, (point,) = merged_plans(data, scratch)
    assert "pythia" in point.shards[0].rendered and "alt" in point.shards[1].rendered
    assert [[s.tag for s in g] for g in point.groups] == [["rivet.stack"], ["yd2rt"]]

    bad = raw(
        errand__cfgs__one__tools=[["pythia", "rivet"], "@after"],
        errand__cfgs__one__sweeps=["after"],
        errand__cfgs__one__combine={"after": "stack"},
        tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"},
        quantities__after={"values": ["yd2rt", []], "tags": ["with", "without"]},
        static={"pdf": "MSTW08lo"},
    )
    with pytest.raises(HeimdallError, match="share what runs once after the merge"):
        merged_plans(bad, scratch)


def test_tree_a_product_with_no_handler_is_refused(scratch):
    data = replicas(errand__cfgs__one__tools=["pythia"], prelim={}, tools__rivet=None)
    with pytest.raises(HeimdallError, match="pythia writes events.hepmc inside a shard and has no \\[shard\\] handler"):
        merged_plans(data, scratch)


def test_seeds_every_shard_has_its_own_and_its_unsharded_identity(scratch):
    data = replicas()
    _, _, plans = merged_plans(data, scratch)
    every = [s for p in plans for s in p.shards]
    assert len({s.seed for s in every}) == 6 and all(s.seed for s in every) and not plans[0].seed
    alone = raw(quantities__replica=REPLICA, errand__cfgs__one__sweeps=["pdf", "replica"])
    assert plans[0].shards[1].identity == unsharded(alone, scratch, 1, 3)


def test_seeds_a_splits_first_shard_is_an_unsharded_point_and_the_others_replicas(scratch):
    _, _, plans = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    (point,) = plans
    assert [s.point.name for s in point.shards] == [f"point/shards/shard{k}" for k in (1, 2, 3)]
    assert [s.events for s in point.shards] == [4, 3, 3]
    assert point.shards[0].identity == unsharded(raw(), scratch, 0, 4)
    assert point.shards[1].rendered["pythia"].identity_parts["replica"] == [2]
    assert "replica" not in point.shards[0].rendered["pythia"].identity_parts


def test_library_each_shard_is_keyed_as_a_point(scratch):
    from core.tools import library
    _, _, plans = merged_plans(replicas(errand__library=True), scratch)
    shard = plans[0].shards[0]
    assert shard.library == library.key(shard) == shard.identity and not plans[0].library


# ── P3.3: the point's identity ───────────────────────────────────────────────────────────────────

#: The seed-sweep fixture's 20 replica points at f339de9 (the golden file then, unchanged since a451c24): the sha256 of
#: each one's masked identity parts, its first 20 digits. Taken from that file by hand, not by the code under test.
F339DE9 = {
    "MSTW08lo_s1": "4d14588a84281ae60976", "MSTW08lo_s2": "c894e2a9913eecfe8f76", "MSTW08lo_s3": "7d15da02f7356cd624c0",
    "MSTW08lo_s4": "b4b5cfdb3dd8dd5c9d2b", "MSTW08lo_s5": "ce161804162f2b23cabc", "NNPDF23lo_s1": "60c2086542c8ae60a8ae",
    "NNPDF23lo_s2": "6480f4ef7aa5ce850f63", "NNPDF23lo_s3": "87585f0676cada9212fb", "NNPDF23lo_s4": "9c3d98c429cec15e295b",
    "NNPDF23lo_s5": "407500915d7f1a8e79df", "NNPDF23nlo_s1": "16a4b2de745cf5fd4072", "NNPDF23nlo_s2": "eaa6762c7b6cd6330a5b",
    "NNPDF23nlo_s3": "0b586012bc400a111a3d", "NNPDF23nlo_s4": "6e4ee762762ba931b78f", "NNPDF23nlo_s5": "d3a9875f42bf25a933ac",
    "PDF4LHC21_s1": "4b925a4543acaa3a4853", "PDF4LHC21_s2": "c7aa6f5012985583eaba", "PDF4LHC21_s3": "c2f3a46f9e676b19cca5",
    "PDF4LHC21_s4": "88af22ef528387d73609", "PDF4LHC21_s5": "384b5455587a4bcbadb4",
}


def test_identity_each_seed_sweep_shard_is_the_replica_point_it_was(work_built):
    import hashlib
    import json
    from test_identity_golden import collect
    now = collect()
    found = {}
    for name in F339DE9:
        pdf, seed = name.rsplit("_", 1)
        parts = now[f"Demo/seed_sweep|default|{pdf}/shards/{seed}"]
        found[name] = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:20]
    assert found == F339DE9
    merged = now["Demo/seed_sweep|default|MSTW08lo"]
    assert merged["shards"] == [f"<MSTW08lo/shards/s{k}>" for k in range(1, 6)] and merged["events"] == 5_000_000
    assert [t["tag"] for t in merged["tools"]] == ["rivet.append"]


def test_identity_adding_a_value_plans_only_its_shard_and_the_merges(scratch):
    four = {**REPLICA, "values": [1, 2, 3, 4], "tags": ["s1", "s2", "s3", "s4"]}
    five = {**REPLICA, "values": [1, 2, 3, 4, 5], "tags": ["s1", "s2", "s3", "s4", "s5"]}
    _, _, before = merged_plans(replicas(quantities__replica=four, errand__event_count=40), scratch)
    _, _, after = merged_plans(replicas(quantities__replica=five, errand__event_count=50), scratch)   # 10 a shard, as before
    assert [s.identity for s in after[0].shards[:4]] == [s.identity for s in before[0].shards]
    assert after[0].shards[4].identity not in {s.identity for s in before[0].shards}
    assert after[0].identity != before[0].identity


def test_identity_a_changed_handler_merges_again_and_generates_nothing(scratch):
    _, _, plain = merged_plans(replicas(), scratch)
    _, _, stacked = merged_plans(replicas(errand__cfgs__one__combine={"replica": "stack"}), scratch)
    assert plain[0].identity != stacked[0].identity
    assert [s.events for s in stacked[0].shards] == [10, 10, 10]                     # stack: events each


def test_identity_a_million_in_three_shards(scratch):
    _, _, plans = merged_plans(raw(errand__event_count=1_000_000, errand__cfgs__one__shards=3), scratch)
    assert [s.events for s in plans[0].shards] == [333_334, 333_333, 333_333] and plans[0].events == 1_000_000


def test_identity_swept_events_share_their_first_shards(scratch):
    events = {"values": [20, 50], "tags": ["e20", "e50"]}
    _, _, plans = merged_plans(raw(quantities__events=events, errand__cfgs__one__sweeps=["events"],
                                   errand__cfgs__one__shard_events=10), scratch)
    small, large = plans
    assert (small.point.name, large.point.name) == ("e20", "e50") and (len(small.shards), len(large.shards)) == (2, 5)
    assert [s.identity for s in large.shards[:2]] == [s.identity for s in small.shards]
    assert (small.events, large.events) == (20, 50)


# ── P3.4: --plan and --why ───────────────────────────────────────────────────────────────────────

def test_plan_text_prints_each_points_tree(scratch, capsys):
    from core.ui.printers.plan import print_plan
    errand, conf, plans = merged_plans(replicas(errand__cfgs__one__combine={"replica": "append", "pdf": "stack"}), scratch)
    print_plan(errand, conf, plans)
    out = capsys.readouterr().out
    assert "1 point(s) (6 shards), 10 events" in out
    assert "point 1 combined   identity " in out and "10 events, 6 shards (append replica, stack pdf)" in out
    seed = plans[0].shards[0].seed
    key = plans[0].shards[0].library[:16]
    assert f"  shard {'MSTW08lo_s1':14s} {4:>12,} events   seed {seed}   (library {key}, to run)" in out
    assert "  merge 1 append (3): " in out and "  merge 2 stack (2): " in out


def test_plan_text_says_the_shards_set_aside(scratch, capsys):
    from core.ui.printers.plan import print_plan
    errand, conf, plans = merged_plans(raw(errand__cfgs__one__shards=3, errand__cfgs__one__shard_events=5), scratch)
    print_plan(errand, conf, plans)
    out = capsys.readouterr().out
    assert "note: shards = 3 set aside: shard_events = 5 makes 2 shard(s) of 10 events" in out
    assert "  shard shard1" in out and "  shard shard2" in out and "shard3" not in out


def test_plan_text_says_what_runs_once(scratch, capsys):
    from core.ui.printers.plan import print_plan
    data = replicas(errand__cfgs__one__tools=[["pythia", "rivet"], "yd2rt"],
                    tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"})
    errand, conf, plans = merged_plans(data, scratch)
    print_plan(errand, conf, plans[:1])
    assert "  once  yd2rt" in capsys.readouterr().out


def test_why_names_a_changed_shard_and_a_changed_handler(scratch):
    from core.tools import record
    _, _, before = merged_plans(replicas(), scratch)
    record.write_identity(before[0])
    changed = {**REPLICA, "values": [1, 2, 4]}
    _, _, after = merged_plans(replicas(quantities__replica=changed), scratch)
    lines = record.why(after[0])
    assert lines[0].startswith("shard s3: new or changed (identity ") and len(lines) == 2
    assert lines[1] == "1 shard(s) it merged before are not among its shards now"
    _, _, stacked = merged_plans(replicas(errand__cfgs__one__combine={"replica": "stack"}), scratch)
    named = record.why(stacked[0])
    assert any("rivet.stack" in line or "rivet.append" in line for line in named)
