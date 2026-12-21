"""Module programs in the chain: the module folder's argv, the producer's sidecar only for a
file chain, the count check through the kit's report, and seeds that follow the generator."""

from __future__ import annotations

import json

from core.execution import point as execute
from core.execution import point as execute_prelim
from core.tools import identity
from core.errand import quantities
from core.tools import record
from core.errand import sweep
from core.tools import tools
from core.tools.tools_point import Step

from helpers import parse, plan, raw

MODULE = {"tool": "module", "executable": "/bin/true", "output_file": "decay.root"}


def test_a_module_reading_a_fifo_gets_no_sidecar_and_is_count_checked(scratch):
    data = raw(prelim={"fifo": ["events.hepmc", "to_module.hepmc"]},
               errand__cfgs__one__tools=[["pythia", "rivet", "decay"]],
               tools__pythia__output_file=["events.hepmc", "to_module.hepmc"],
               tools__decay={**MODULE, "input": "to_module.hepmc"})
    _, _, p = plan(data, scratch)
    step = p.rendered["decay"]
    fifo = str(p.interfaces["to_module.hepmc"].path)
    partial = step.products[0][1]
    assert step.argv == ["/bin/true", str(step.config_path), f"--input={fifo}", f"--output={partial}",
                         "--events=10", "--sidecar="]            # a FIFO's sidecar appears only after the stream
    assert step.config_path in p.writes                           # a kit program always gets a config
    assert step.count_check == (partial, p.rendered["pythia"].sidecar, "json:events", None)   # not a shard: every event


def test_a_module_in_a_later_group_gets_the_producer_sidecar(scratch):
    data = raw(prelim={"files": ["events.hepmc"]}, errand__cfgs__one__tools=["pythia", "decay"],
               tools__decay={**MODULE, "input": "events.hepmc"})
    _, _, p = plan(data, scratch)
    assert f"--sidecar={p.rendered['pythia'].sidecar}" in p.rendered["decay"].argv


def test_the_count_check_reads_the_report_and_it_follows_its_product(scratch):
    partial, final = scratch / "decay.partial.root", scratch / "decay.root"
    partial.write_text("root", encoding="utf-8")
    execute_prelim.report_of(partial).write_text(json.dumps({"events": 12, "sum_w": 12.0}), encoding="utf-8")
    assert execute_prelim.read_count(partial, "json:events") == 12
    assert execute_prelim.read_count(scratch / "missing.root", "json:events") is None
    step = Step(tag="decay", tool=None, folder=None, group=0, exe=scratch)
    step.products = [(final, partial)]
    assert execute.settle([step], {}) is None
    assert final.exists() and json.loads(execute_prelim.report_of(final).read_text(encoding="utf-8"))["events"] == 12
    assert not execute_prelim.report_of(partial).exists()


def _plans(data, scratch, configuration):
    errand = parse(data, scratch)
    conf = errand.pick(configuration)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = []
    for point in sweep.points(errand, conf):
        p = tools.plan_point(errand, conf, point, master)
        p.identity = identity.identity(p)
        plans.append(p)
    record.assign_seeds(plans)
    return plans


def test_seeds_follow_the_generator_not_the_rest_of_the_chain(scratch):
    """The same generator setup gives the same events in any configuration (the chain against an
    integrated program, P4 S1 row 6); within one plan, points never share a seed block (V9)."""
    data = raw(errand__cfgs__two={"tools": [["pythia", "rivet"], "yd2rt"]},
               tools__yd2rt={"tool": "yd2rt", "input": "jets.yoda", "output_file": "jets.root"},
               errand__cfgs__sweep={"tools": [["pythia", "rivet"]], "sweeps": ["radius"]},
               quantities__radius={"target": "rivet/photo_eic", "key": "R", "values": [0.4, 0.7], "tags": ["r04", "r07"]})
    [one], [two] = _plans(data, scratch, "one"), _plans(data, scratch, "two")
    assert one.identity != two.identity and one.seed == two.seed
    swept = _plans(data, scratch, "sweep")                       # one generator setup, two points
    assert identity.seed_basis(swept[0]) == identity.seed_basis(swept[1])
    assert abs(swept[0].seed - swept[1].seed) >= swept[0].threads
