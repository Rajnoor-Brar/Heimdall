"""The progress weights (round 62 P8a; design 31 · 04): `[errand.stage_weights]`, `[errand.task_weights]` and
`[errand.chain_weights]` read over their defaults, key by key, a configuration's over the errand's; a negative weight,
a zero sum or an unknown key refused at planning, an unknown key naming the nearest."""

from __future__ import annotations

import pytest

from core.primitives.errors import HeimdallError
from helpers import parse, raw


def test_the_defaults_are_04s(scratch):
    conf = parse(raw(), scratch).pick(None)
    assert conf.stage_weights == {"pre": 0.05, "prepare": 0.05, "points": 0.85, "combine": 0.03, "post": 0.03, "stats": 0.02,
                                  "plot": 0.02, "report": 0.0, "pack": 0.0, "sync": 0.0}
    assert conf.task_weights == {"prep": 0.05, "compute": 0.90, "wrap": 0.05}
    assert conf.chain_weights == {}


def test_a_key_given_replaces_its_default_and_a_configuration_inherits(scratch):
    errand = parse(raw(errand__stage_weights={"points": 0.5}, errand__chain_weights={"rivet": 2},
                       errand__cfgs__one__task_weights={"wrap": 0.0}), scratch)
    conf = errand.pick(None)
    assert conf.stage_weights["points"] == 0.5 and conf.stage_weights["pre"] == 0.05
    assert conf.task_weights == {"prep": 0.05, "compute": 0.90, "wrap": 0.0}
    assert conf.chain_weights == {"rivet": 2.0}


@pytest.mark.parametrize("changes, match", [
    ({"errand__stage_weights": {"points": -1}}, r"stage_weights.points = -1: a weight is a number ≥ 0"),
    ({"errand__task_weights": {"prep": 0, "compute": 0, "wrap": 0}}, "task_weights: its weights sum to 0"),
    ({"errand__stage_weights": {"pre": 0, "prepare": 0, "points": 0, "combine": 0, "post": 0, "stats": 0, "plot": 0}},
     "stage_weights: its weights sum to 0"),
    ({"errand__task_weights": {"compute": "most"}}, "a weight is a number"),
    ({"errand__chain_weights": {"pythia": True}}, "a weight is a number"),
])
def test_a_bad_weight_is_refused(scratch, changes, match):
    with pytest.raises(HeimdallError, match=match) as caught:
        parse(raw(**changes), scratch)
    assert caught.value.where


@pytest.mark.parametrize("table, key, near", [
    ("stage_weights", "pointz", "points"), ("task_weights", "computes", "compute"), ("chain_weights", "rivett", "rivet"),
])
def test_an_unknown_key_names_the_nearest(scratch, table, key, near):
    with pytest.raises(HeimdallError, match=f"unknown key '{key}' in {table}") as caught:
        parse(raw(**{f"errand__{table}": {key: 1}}), scratch)
    assert f"'{near}'" in caught.value.hint


def test_a_chain_all_zero_is_taken(scratch):
    assert parse(raw(errand__chain_weights={"pythia": 0, "rivet": 0}), scratch).pick(None).chain_weights == {
        "pythia": 0.0, "rivet": 0.0}
