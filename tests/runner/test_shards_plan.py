"""A point planned as shards and merges (design 22 P3, round 46 P3): combine's forms and a plain split's sizes (P3.1),
the shards and the merge tree (P3.2), the point's identity (P3.3), and --plan and --why (P3.4)."""

from __future__ import annotations

import pytest

from runner.config_model import shard_sizes
from runner.errors import HeimdallError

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
