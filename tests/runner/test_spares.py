"""Spare shards (round 54, V592): `spares = K` beside a plain split runs K more shards of the same size, and the first N
complete are merged. P1: the setting and the shards; P2: identity and --plan; P3: the quorum run directly; P4: on Slurm;
P5: the counts and records."""

from __future__ import annotations

import pytest

from runner.errors import HeimdallError

from helpers import parse, raw
from test_shards_plan import merged_plans


def configuration(scratch, **changes):
    return parse(raw(**changes), scratch).pick(None)


# ── P1: the setting and the shards ───────────────────────────────────────────────────────────────

def test_setting_spares_beside_a_split_keeps_the_events(scratch):
    conf = configuration(scratch, errand__event_count=12, errand__cfgs__one__shard_events=4, errand__cfgs__one__spares=2)
    assert (conf.events, conf.shards, conf.shard_events, conf.spares) == (12, 3, 4, 2)


def test_setting_spares_are_inherited_from_the_errand(scratch):
    conf = configuration(scratch, errand__event_count=12, errand__cfgs__one__shards=3, errand__spares=1)
    assert conf.spares == 1


def test_setting_no_spares_is_zero(scratch):
    assert configuration(scratch, errand__cfgs__one__shards=2).spares == 0


@pytest.mark.parametrize("changes, message", [
    ({"errand__cfgs__one__spares": 2}, "spares need a plain split"),
    ({"errand__cfgs__one__shards": 3, "errand__cfgs__one__spares": 1}, "shards of one size: 10 events in 3 shards"),
    ({"errand__cfgs__one__shard_events": 4, "errand__cfgs__one__spares": 1}, "shards of one size: 10 events in shards of 4"),
    ({"errand__cfgs__one__shards": 2, "errand__cfgs__one__spares": -1}, "spares"),
])
def test_setting_what_cannot_have_spares_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        configuration(scratch, **changes)


def test_shards_the_spares_follow_the_split_each_of_its_size(scratch):
    from runner import sweep, tools
    errand = parse(raw(errand__event_count=12, errand__cfgs__one__shard_events=4, errand__cfgs__one__spares=2), scratch)
    conf = errand.pick(None)
    (unit,) = tools.units(errand, conf, sweep.points(errand, conf))
    assert [p.name for p in unit.shards] == [f"point/shards/shard{k}" for k in range(1, 6)]
    assert unit.events == [4] * 5 and unit.index == [1, 2, 3, 4, 5] and unit.quorum == 3


def test_shards_each_spare_is_seeded_as_a_shard(scratch):
    _, _, (point,) = merged_plans(raw(errand__event_count=12, errand__cfgs__one__shard_events=4,
                                      errand__cfgs__one__spares=2), scratch)
    assert [s.rendered["pythia"].identity_parts.get("replica") for s in point.shards] == [None, [2], [3], [4], [5]]
    assert len({s.seed for s in point.shards}) == 5
