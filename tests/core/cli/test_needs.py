"""Design 36, P4 (V766): a configuration that needs another's Run. What `needs` may say; a launch refused while one is
not there; `--with-needs`; a chain in the order needs ask for, and what follows a need that failed; `--plan`."""
import json
import time
from pathlib import Path

import pytest

from core.cli.__main__ import main
from core.errand import config
from core.execution import initiator
from core.primitives.errors import HeimdallError
from core.watcher import runs as found
from helpers import file_text, parse, raw, trees  # noqa: F401

FAST = {"beat_min": .05, "beat_max": .2, "lost_after": 1., "state_every": .1, "publish_every": .1}


def errand_of(needs: dict, exits: dict | None = None, sweep=()):
    """Configurations named by `needs`, each one tool that ends 0, or 1 when `exits` says so."""
    return raw(errand__configuration=None if sweep else next(iter(needs)), errand__sweep_runs=list(sweep) or None,
               errand__cfgs={name: {"tools": [name], **({"needs": need} if need is not None else {})}
                             for name, need in needs.items()},
               tools={name: {"tool": "exec", "executable": (exits or {}).get(name, "/bin/true")} for name in needs},
               quantities={}, static={}, prelim={}, plot={})


@pytest.fixture
def written(scratch, trees):  # noqa: F811
    def write(*args, **more) -> str:
        path = scratch / "needs.toml"
        path.write_text(file_text(errand_of(*args, **more)), encoding="utf-8")
        return str(path)
    return write


def run(path, *more) -> int:
    return main(["run", path, *more, "--stages", "points", "--runs", json.dumps(FAST), "--wait"])


def states() -> dict[str, tuple[str, str]]:
    return {e.aer.rsplit("_", 1)[-1]: (e.state, e.cause) for e in found.scan()}


def begun() -> list[str]:
    at = {e.aer.rsplit("_", 1)[-1]: next(line["at"] for line in initiator.attempts(e.record / "logs" / initiator.ATTEMPTS)
                                         if line["kind"] == "submitted") for e in found.scan()}
    return sorted(at, key=at.get)


# ── what the key says ────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("given, want", [
    ("a", {"a": "done"}), (["a", "b"], {"a": "done", "b": "done"}), ({"a": "ended", "b": "done"}, {"a": "ended", "b": "done"}),
    ([], {}), (None, {})])
def test_needs_is_a_name_a_list_or_a_table(scratch, given, want):
    assert parse(errand_of({"a": None, "b": None, "c": given}), scratch).configurations["c"].needs == want


@pytest.mark.parametrize("needs, said", [
    ({"a": None, "b": "aa"}, "needs names 'aa', which is not a configuration"),
    ({"a": None, "b": {"a": "finished"}}, "needs asks 'a' to be 'finished': done or ended"),
    ({"a": "a"}, "needs goes round in a circle: a → a"),
    ({"a": "c", "b": "a", "c": "b"}, "needs goes round in a circle"),
])
def test_what_needs_may_not_say(scratch, needs, said):
    with pytest.raises(HeimdallError, match=said):
        parse(errand_of(needs), scratch)


def test_a_family_is_each_of_its_configurations_and_extends_hands_needs_on(scratch):
    data = errand_of({"b": "a", "a": None, "c": None})
    data["errand"]["cfgs"]["a"]["event_count"] = [10, 20]
    data["errand"]["cfgs"]["c"]["extends"] = "b"
    of = parse(data, scratch).configurations
    assert of["b"].needs == of["c"].needs == {"a_10": "done", "a_20": "done"}


def test_needs_is_in_no_identity(written):
    from helpers import planned
    path = written({"a": None, "b": None})
    alone = planned(path, "b").plans[0].identity
    assert planned(written({"a": None, "b": "a"}), "b").plans[0].identity == alone


# ── a launch ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_launch_is_refused_until_its_need_is_done(written, capsys):
    path = written({"a": None, "b": "a"})
    assert run(path, "b") == 2
    said = capsys.readouterr().err
    assert "'b' needs 'a' done: it has not run" in said and "--with-needs" in said
    assert not states()
    assert run(path, "a") == 0 and run(path, "b") == 0
    assert states() == {"a": ("done", ""), "b": ("done", "")}


def test_with_needs_runs_what_is_not_there_first_and_that_alone(written):
    path = written({"a": None, "b": "a", "c": "b"})
    assert run(path, "c", "--with-needs") == 0
    assert begun() == ["a", "b", "c"]
    assert run(path, "c", "--with-needs", "--rerun") == 0
    assert {e.aer.rsplit("_", 1)[-1]: e.attempt for e in found.scan()} == {"a": 1, "b": 1, "c": 2}


def test_a_need_that_ended_failed_is_not_done_and_is_ended(written, capsys):
    path = written({"a": None, "b": "a", "c": {"a": "ended"}}, {"a": "/bin/false"})
    assert run(path, "c") == 2 and "needs 'a' ended: it has not run" in capsys.readouterr().err
    assert run(path, "a") == 1
    assert run(path, "b") == 2 and "needs 'a' done: 1 of its 1 points to run" in capsys.readouterr().err
    assert run(path, "c") == 0


def test_a_chain_goes_in_the_order_needs_ask_for(written):
    assert run(written({"a": "c", "b": None, "c": None}, sweep=["a", "b", "c"])) == 0
    assert begun() == ["c", "a", "b"]


def test_what_needs_a_failed_run_done_is_not_started_and_the_rest_of_the_chain_is(written, capsys):
    path = written({"a": None, "b": "a", "c": "b", "d": {"a": "ended"}, "e": None}, {"a": "/bin/false"}, sweep="abcde")
    assert run(path) == 1
    now = states()
    assert {k: v[0] for k, v in now.items()} == {"a": "failed", "b": "stopped", "c": "stopped", "d": "done", "e": "done"}
    assert now["b"][1].endswith("_a done, which ended failed") and now["c"][1].endswith("_b done, which ended stopped")
    assert "not started: needs " in capsys.readouterr().out


def test_on_slurm_the_waiting_overseer_ends_its_run_when_its_need_failed(written, scratch, monkeypatch):
    import fake_slurm
    env = fake_slurm.install(scratch / "slurm")
    monkeypatch.setenv("PATH", env["PATH"])
    monkeypatch.setenv("FAKE_SLURM", env["FAKE_SLURM"])
    path = written({"a": None, "b": "a", "c": None}, {"a": "/bin/false"}, sweep="abc")
    try:
        assert main(["run", path, "--stages", "points", "--runs", json.dumps(FAST), "--with", "slurm", "-D",
                     'slurm.time="00:10:00"', "-D", "slurm.sizes=[1]", "-D", 'slurm.advertise="127.0.0.1"']) == 0
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not {s for s, _ in states().values()} <= {"done", "failed", "stopped"}:
            time.sleep(.2)
        now = states()
        assert {k: v[0] for k, v in now.items()} == {"a": "failed", "b": "stopped", "c": "done"}
        assert now["b"][1].endswith("_a done, which ended failed")
    finally:
        fake_slurm.stop_all(Path(env["FAKE_SLURM"]))


# ── --plan ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_plan_says_what_a_configuration_needs_and_its_tasks(written, capsys):
    path = written({"a": None, "b": "a"})
    assert main(["run", path, "b", "--plan"]) == 0
    said = capsys.readouterr().out
    assert "needs: a done: it has not run; a run refuses, --with-needs runs it first" in said
    assert "\ntasks: " in said and "  points        1" in said and "after points" in said
    assert main(["run", path, "b", "--plan", "--with-needs"]) == 0
    assert "needs: a done: before it, in this command" in capsys.readouterr().out
    assert run(path, "a") == 0 and main(["run", path, "b", "--plan"]) == 0
    assert "needs: a done: met" in capsys.readouterr().out
    assert main(["run", path, "a", "--plan", "--stages", "points"]) == 0
    assert "tasks: none, all is complete" in capsys.readouterr().out


def test_show_config_and_a_plain_errand_ask_nothing(written, capsys):
    path = written({"a": None, "b": "a"})
    assert main(["run", path, "b", "--show-config"]) == 0
    assert config.load(path).configurations["a"].needs == {}
