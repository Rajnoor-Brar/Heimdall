"""`[errand].sweep_runs` (V38, V79): the configurations a file runs in turn, read and checked, in no identity. A Run
is one configuration: a launch of a sweep is refused naming the one configuration a Run is, never one of it quietly; a named
configuration is a Run of its own. `[errand] notify = "desktop"` (V76) is the overseer's note at a direct Run's end."""

from __future__ import annotations

import subprocess

import pytest

from core.execution import overseer
from core.tools import identity
from core.tools import planning as session_plan
from core.primitives.errors import HeimdallError
from core.tools.request import RunRequest

from helpers import parse, plan, raw, file_text

CUSTOM = {"tool": "exec", "executable": "/bin/true"}


def several(**changes):
    """Four configurations a, b, c, d; the sweep runs a, b and d (V79: sweep_runs lists them)."""
    return raw(**{"errand__sweep_runs": ["a", "b", "d"], "errand__configuration": None, "errand__cfgs__one": None, "prelim": None,
                  "quantities": None, "static": None,
                  "tools__check": CUSTOM, "errand__cfgs__a": {"tools": ["check"]}, "errand__cfgs__b": {"tools": ["check"], "title": "Bee"},
                  "errand__cfgs__c": {"tools": ["check"]}, "errand__cfgs__d": {"tools": ["check"]}, **changes})


def test_the_keys_and_their_defaults(scratch):
    errand = parse(raw(), scratch)
    assert errand.sweep_runs is False and errand.runs(None) == ["one"]
    conf = errand.pick(None)
    assert conf.title == "one"
    assert parse(raw(errand__cfgs__one__title="PDFs at 27x920"), scratch).pick(None).title == "PDFs at 27x920"


@pytest.mark.parametrize("changes, message", [
    ({"errand__sweep_runs": 1}, "must be true or false or a list"),
    ({"errand__cfgs__one__swept": False}, "unknown key 'swept'"),
    ({"errand__configuration": None}, "needs 'configuration'"),
    ({"errand__sweep_runs": ["one", "nope"]}, "names 'nope', which is not a"),
    ({"errand__sweep_runs": ["one", "one"]}, "names a configuration twice"),
    ({"errand__sweep_runs": True, "errand__configuration": "nope"}, "not a \\[cfgs.<name>\\] table"),
])
def test_what_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        parse(raw(**changes), scratch)


def test_a_sweep_runs_its_listed_configurations_in_its_order(scratch):
    errand = parse(several(), scratch)
    assert errand.runs(None) == ["a", "b", "d"]
    assert errand.runs("c") == ["c"]                               # named: even one left out of the sweep
    assert parse(several(errand__sweep_runs=["d", "a"]), scratch).runs(None) == ["d", "a"]
    assert parse(several(errand__sweep_runs=True), scratch).runs(None) == ["a", "b", "c", "d"]   # true: every one
    with pytest.raises(HeimdallError, match=r"runs every configuration \(sweep_runs\) and names none"):
        errand.pick(None)
    assert parse(several(errand__sweep_runs=False, errand__configuration="b"), scratch).runs(None) == ["b"]


def test_a_configuration_may_still_be_named_sweep(scratch):
    errand = parse(raw(errand__cfgs__sweep={"tools": [["pythia", "rivet"]]}), scratch)
    assert errand.sweep_runs is False and set(errand.configurations) == {"one", "sweep"}


def test_a_sweep_changes_neither_identity_nor_seeds(scratch):
    _, _, alone = plan(raw(), scratch)
    _, _, swept = plan(raw(errand__sweep_runs=True, errand__cfgs__two={"tools": [["pythia", "rivet"]]}), scratch)
    assert identity.identity(alone) == identity.identity(swept)
    assert identity.seed_basis(alone) == identity.seed_basis(swept)


# ── a launch of a sweep, and the note at a Run's end ─────────────────────────────────────────────────

@pytest.fixture
def sweep_file(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    path = scratch / "sw.toml"
    path.write_text(file_text(several()), encoding="utf-8")
    return path


# ── heimdall runs -w follows on ───────────────────────────────────────────────────────────────────────


def test_a_launch_of_a_sweep_is_refused_naming_the_queue_and_a_named_one_is_a_run(sweep_file):
    request = RunRequest(config=str(sweep_file))
    planned = session_plan.build_plans(request, "a")
    with pytest.raises(HeimdallError) as refused:
        session_plan.refusals(request, planned)
    assert "runs 3 configurations in turn: a, b, d" in refused.value.render() and "a Run is one configuration" in refused.value.render()
    named = RunRequest(config=str(sweep_file), configuration="c")
    session_plan.refusals(named, session_plan.build_plans(named, "c"))          # one named: a Run of its own


def test_notify_desktop_sends_one_note_and_never_fails(scratch, monkeypatch):
    """V76: [errand] notify = "desktop" calls notify-send with the verdict; without it, nothing."""
    sent = []
    monkeypatch.setattr(overseer.shutil, "which", lambda name: "/usr/bin/notify-send")
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: sent.append(argv))
    errand = parse(raw(errand__notify="desktop"), scratch)
    assert overseer.notify(errand, "failed") and sent[-1][-1].endswith(": a point failed")
    assert not overseer.notify(parse(raw(), scratch), "done") and len(sent) == 1
    with pytest.raises(HeimdallError, match="one of none, desktop"):
        parse(raw(errand__notify="email"), scratch)
