"""The new tree plans every fixture configuration as today's code did (round 61 P2d): tests3/fixtures/plans.json,
written by tests3/golden/record.py on the old tree, against `core.tools.planning.build_plans`.

For each configuration: the stages, the pre and post stages, and each unit (a plain point or a merged one, its shards,
quorum and merge tree): its name, its identity parts (binaries masked), each step's argv, and, when the fixture work's
build is the one recorded, its identity and seed. A refusal is compared by its message. A difference names the
configuration and the first key that differs. The recorded file is never rewritten to make this pass.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import summary
from conftest import REPO, SCRATCH, WORK

PLANS = REPO / "tests3" / "fixtures" / "plans.json"


def _recorded() -> dict:
    return json.loads(PLANS.read_text(encoding="utf-8"))


def plan_now(name: str, key: str) -> dict:
    """One configuration planned by the new tree, summarised as the recorder summarises."""
    from core.primitives import errors, paths
    from core.tools import identity, planning
    from core.tools.request import RunRequest
    request = RunRequest(config=name, configuration=key, plan=True)
    paths.forget_work()
    try:
        planned = planning.build_plans(request, key)
    except errors.HeimdallError as exc:
        return {"refusal": exc.message}
    return summary.configuration(planned, planning.stages_of(request, planned.configuration), identity, paths,
                                 str(SCRATCH))


def test_the_recorded_plans_cover_the_fixture_work():
    data = _recorded()
    assert len(data["configurations"]) >= 40 and all("|" in key for key in data["configurations"])
    assert str(Path.home()) not in PLANS.read_text(encoding="utf-8")


def test_every_configuration_plans_as_it_did(work_built):
    data = _recorded()
    same_build = summary.build_digest(WORK) == data["build_digest"]
    differences = []
    for entry, kept in sorted(data["configurations"].items()):
        name, key = entry.split("|")
        now = plan_now(name, key)
        if "refusal" in kept:
            if now.get("refusal") != kept["refusal"]:
                differences.append(f"{entry}: refused {kept['refusal']!r}, now {now.get('refusal', 'planned')!r}")
            continue
        kept = summary.mapped({k: v for k, v in kept.items() if k != "plot_refusal"})   # plot checks: the run command's (F3)
        if not same_build:
            kept, now = summary.without_build(kept), summary.without_build(now)
        if found := summary.first_difference(kept, now):
            differences.append(f"{entry}: {found}")
    assert not differences, ("planned otherwise than recorded (identities and seeds compared: "
                             f"{same_build}):\n  " + "\n  ".join(differences[:20]))


def test_the_build_compared_is_the_recorded_one(work_built):
    """The identities and seeds are compared only when the fixture work's build is the recorded one: say when not."""
    if summary.build_digest(WORK) != _recorded()["build_digest"]:
        pytest.xfail("the fixture work's build differs from the recorded one: identities and seeds were not compared "
                     "(parts and argv were); tests3/golden/record.py records this build")


def test_the_one_move_is_mapped_and_nothing_else():
    out = "{scratch}/records/Decay/decay/01_costheta/logs/noct/cards/pythia.cmnd"
    assert summary.moved(out) == "{scratch}/records/Decay/decay/01_costheta/points/noct/cards/pythia.cmnd"
    product = "{scratch}/results/Decay/decay/01_costheta/points/noct/decay.partial.root"
    assert summary.moved(product) == product
    assert summary.moved("{scratch}/records/A/E/R/logs.txt") == "{scratch}/records/A/E/R/logs.txt"


def test_a_difference_names_the_first_key():
    assert summary.first_difference({"units": [{"seed": 1}]}, {"units": [{"seed": 2}]}) == "units[0].seed: recorded 1, now 2"
    assert summary.first_difference({"a": 1}, {"a": 1, "b": 2}) == ".b: only now"
