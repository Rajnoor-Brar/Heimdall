"""`combine = ["replica"]` (V35), at plan time: what cannot be combined is refused when the file is read. C14: a combined
quantity is an axis of its own and not a page axis. Its groups are no stage of their own since round 59 (I-133: combine
is recorded, a set merges at drawing), so today's `post.plan_combined` cases are retired (tests3/LEDGER.toml)."""

from __future__ import annotations

import pytest

from core.tools import identity
from core.errand import quantities
from core.tools import record
from core.errand import sweep
from core.tools import tools
from core.tools import tools_argv
from core.primitives.errors import HeimdallError

from helpers import parse, raw

REPLICA = {"target": "pythia/seed", "values": [1, 2, 3], "tags": ["s1", "s2", "s3"]}


def seeded(**changes):
    return raw(**{"quantities__replica": REPLICA, "errand__cfgs__one__sweeps": ["pdf", "replica"],
                  "errand__cfgs__one__combine": ["replica"], **changes})


def build(data, scratch):
    errand = parse(data, scratch)
    conf = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = []
    for point in sweep.points(errand, conf):
        plan = tools.plan_point(errand, conf, point, master)
        plan.identity = identity.identity(plan)
        plans.append(plan)
    record.assign_seeds(plans)
    for plan in plans:
        tools_argv.finalise(plan, plan.seed)
    return errand, conf, plans










@pytest.mark.parametrize("changes, message", [
    ({"errand__cfgs__one__combine": ["pdf"], "errand__cfgs__one__sweeps": ["replica"]}, "not swept here"),
    ({"errand__cfgs__one__plot_points": ["replica"]}, "both combined and a page axis"),
])
def test_what_cannot_be_combined_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        build(seeded(**changes), scratch)
