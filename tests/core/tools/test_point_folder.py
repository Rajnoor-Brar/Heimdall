"""A point's one folder (round 62 P5d; G14 a): a sharded fixture point's {out}, its shards' and its outcome's paths are
all in records/<A>/<E>/<R>/points/<p>/ (a pooled one's outcome in its library entry), and nothing is planned under the
Run's old logs/."""

from __future__ import annotations

from core.primitives import paths
from core.tools import planning, record
from core.tools.request import RunRequest

SHARDED = ("Demo/seed_sweep", "default")


def test_a_sharded_points_out_shards_and_outcome_are_one_folder(work_built):
    name, key = SHARDED
    paths.forget_work()
    planned = planning.build_plans(RunRequest(config=name, configuration=key, plan=True), key)
    plan = next(p for p in planned.plans if p.shards)
    folder = planned.plans[0].folders.points / plan.point.name
    assert plan.out == folder
    for outcome in (record.complete_marker(plan), record.provenance_file(plan)):
        assert outcome.parent == folder
    for shard in plan.shards:
        assert shard.out.parent.parent == folder and shard.out.parent.name == "shards"
        home = record.record_dir(shard)              # a pooled shard's outcome is its library entry's
        assert home == (shard.folders.library_entry(shard.library) if shard.library else shard.out)
    run = planned.plans[0].folders.record
    assert not any(str(p.out).startswith(str(run / "logs")) for p in planned.every)
