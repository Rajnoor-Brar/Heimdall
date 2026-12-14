"""Live runs by index: `heimdall runs` lists the running and the paused runs, each
with an index [N] in the order they began (a resumed run in its pause's place); `heimdall runs -w -i N` follows the Nth,
refused for a paused one; `heimdall runs --resume N` starts a paused run's own command again, detached, in its work
dir, by its checkout's heimdall; `--forget N` drops a pause from the list. The registry is the tests' scratch one."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest


from runner import (
    cli, house_render, house_status, paths, record, record_snapshot, runs, runs_recorder, session,
    session_plan, session_queue, session_signals, stopping)
from runner import cli_runs


def entry(started: float, **fields) -> str:
    """A recorded run of this process (so a running one is alive), begun at `started`."""
    run_id = runs.new_id(started)
    runs.begin(run_id, {"config": f"/w/configs/P/{fields.pop('name', 'a')}.toml", "configurations": ["c"], "work": "/w",
                        "started": started, **fields})
    return run_id


def paused(started: float, **fields) -> str:
    run_id = entry(started, **fields)
    runs.finish(run_id, 6, state="paused")
    return run_id


def snapshot(run_id: str, attempt: str, config_name: str = "P/b") -> Path:
    folder = paths.records_root() / "P" / run_id / attempt
    config = folder / "config" / f"{config_name}.toml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("[errand]\n", encoding="utf-8")
    (folder / "config" / record_snapshot.SNAPSHOT).write_text(
        f'[snapshot]\nconfig = "{config_name}"\nconfiguration = "c"\n', encoding="utf-8")
    return folder


@pytest.fixture
def no_sockets(monkeypatch):
    """No watch socket answers: the live runs are the registry's alone."""
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None: [])


@pytest.fixture
def mixed(no_sockets):
    """Running, paused, finished, forgotten and resumed entries, and one as a runner before pausing wrote it."""
    t0 = time.time() - 3600
    ids = {"resumed": paused(t0 - 600, name="e"),
           "pause": paused(t0, name="b", argv=["run", "P/b", "c", "--worker", "x"]),
           "done": entry(t0 + 100, name="c"),
           "forgotten": paused(t0 + 200, name="d"),
           "running": entry(t0 + 300, name="a")}
    runs.finish(ids["done"], 0)
    runs.update(ids["forgotten"], forgotten=t0 + 250)
    ids["again"] = entry(t0 + 400, name="e")                    # the resumed one's run: in its place
    runs.update(ids["resumed"], resumed_by=ids["again"])
    old = runs.new_id(t0 + 500)                                 # an old runner's entry: no state, progress or counts
    (runs.folder() / f"{old}.json").write_text(json.dumps(
        {"v": 1, "id": old, "kind": "run", **runs.here(), "started": t0 + 500, "config": "/w/configs/P/old.toml",
         "run": "old", "configurations": ["c"], "argv": ["run", "P/old"], "work": "/w", "checkout": "/x",
         "detached": True, "log": None}), encoding="utf-8")
    stopped = runs.new_id(t0 + 550)
    (runs.folder() / f"{stopped}.json").write_text(json.dumps(
        {"v": 1, "id": stopped, "kind": "run", **runs.here(), "started": t0 + 550, "finished": t0 + 560, "code": 6,
         "verdict": "stopped", "config": "/w/configs/P/old.toml", "configurations": ["c"]}), encoding="utf-8")
    ids["old"], ids["stopped"] = old, stopped
    return ids


def heads(out: str) -> list[str]:
    """The first line of each block of the current list: `[N] host | title | P/<name> [c]`."""
    return [line for line in out.splitlines() if line.startswith("[")]


def names(out: str) -> list[str]:
    """The configs' names of the blocks, in order, which tell the entries apart (their ids are not on a live block)."""
    return [Path(line.split(" | ")[2].split()[0]).stem for line in heads(out)]


def test_runs_lists_the_live_ones_indexed_in_the_order_they_began(capsys, mixed):
    assert cli.main(["runs"]) == 0
    out = capsys.readouterr().out
    current = out[out.index("current\n"):]                  # what ended lately is listed before it (V489)
    assert current.splitlines()[0] == "current" and out.startswith(f"ended in the last {house_status.RECENT_HOURS:g} hours")
    assert [line.split()[0] for line in heads(current)] == ["[1]", "[2]", "[3]", "[4]"]
    assert names(current) == ["e", "b", "a", "old"]           # again, pause, running, old
    for gone in ("done", "forgotten", "resumed", "stopped"):
        assert mixed[gone] not in current
    assert "    paused · " in out and "    heimdall runs --resume 2 · heimdall runs --forget 2" in out
    assert out.count("    running · ") == 3
    listed = [e.id for e, _ in house_status.live_entries(runs.entries(), [])]
    assert listed == [mixed["again"], mixed["pause"], mixed["running"], mixed["old"]]   # what -i and --resume take


def test_the_history_says_a_pause_was_resumed_or_forgotten(capsys, mixed):
    assert cli.main(["runs", "--10"]) == 0
    out = capsys.readouterr().out
    assert "    paused, resumed · " in out and "    paused, forgotten · " in out and "    stopped · " in out
    first = lambda run_id: next(line for line in out.splitlines() if run_id in line.split(" | ")[0])      # noqa: E731
    assert first(mixed["done"]).startswith(f"{mixed['done']} ")                  # each by its id; no index: not live
    assert first(mixed["pause"]).startswith(f"[2] {mixed['pause']} ")             # a live one keeps its index


def test_no_live_runs(capsys, no_sockets):
    assert cli.main(["runs"]) == 0
    assert capsys.readouterr().out.startswith("nothing in the current list on this machine: no run live, queued or paused")


def test_watch_follows_the_nth_live_run(capsys, mixed, monkeypatch):
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"]}
    name = f"heimdall-watch-{os.getpid()}-1"
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None:
                        [(name, hello)] if pid in (None, os.getpid()) else [])
    connected = []

    def connect(where: str, timeout: float = 2.0):            # events.connect's shape: a generator of events
        connected.append(where)
        yield hello
        yield {"k": "log", "msg": "from the run"}

    monkeypatch.setattr(cli_runs, "connect", connect)
    assert cli.main(["runs", "-w", "3", "--plain"]) == 0
    assert connected == [name]


@pytest.mark.parametrize(("argv", "said"), [
    (["runs", "-w", "2"], "heimdall: [2] "),
    (["runs", "--watch", "9"], "heimdall: no run [9] in the current list: it holds 4"),
    (["runs", "-w", "0"], "heimdall: no run [0] in the current list: it holds 4"),
    (["runs", "-w", "1", "--file", "x.jsonl"], "heimdall: --file follows a file, not a job"),
    (["runs", "--file", "x.jsonl"], "heimdall: --file goes with -w"),
])
def test_watch_refuses_a_pause_and_an_index_out_of_range(capsys, mixed, argv, said):
    assert cli.main(argv) == 2
    err = capsys.readouterr().err
    assert err.startswith(said)
    if argv[-1] == "2":                                        # the pause, named with its id
        assert err.startswith(f"heimdall: [2] {mixed['pause']} is paused: heimdall runs --resume 2")
    if "it holds" in said:                                    # the current list listed
        assert f"[2] {mixed['pause']}  P/b · c · paused" in err and f"[4] {mixed['old']}" in err


def test_resume_starts_its_own_command_detached_in_its_work_dir(capsys, mixed, monkeypatch, scratch):
    work = scratch / "work"
    work.mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "resume-test"\n', encoding="utf-8")
    first = snapshot(mixed["pause"], "01_first")
    latest = snapshot(mixed["pause"], "02_latest", config_name="P/b.v2")
    live = work / "configs" / "P" / "b.v2.toml"
    live.parent.mkdir(parents=True)
    live.write_text("[errand]\n", encoding="utf-8")
    monkeypatch.setenv(paths.WORK_VAR, str(work))
    runs.update(mixed["pause"], work=str(work), checkout=str(paths.heimdall_root()),
                records=[str(first), str(latest)],
                argv=["run", "/w/configs/P/live.toml", "c", "--worker", "x"])
    launched = []

    def relaunch(command: list[str], cwd: str, env: dict) -> subprocess.CompletedProcess:
        launched.append((command, cwd, env))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(runs, "relaunch", relaunch)
    assert cli.main(["runs", "--resume", "2"]) == 0
    ((command, cwd, env),) = launched
    assert command == [str(paths.heimdall_root() / "framework" / "bin" / "heimdall"), "run", "P/b.v2", "c", "--detach"]
    assert cwd == str(work) and env["HEIMDALL_WORK"] == str(work) and runs.ID.fullmatch(env[runs.ID_VAR])
    assert env[paths.CONFIGS_VAR] == str(latest / "config")
    assert str(first) not in env[paths.CONFIGS_VAR]
    assert paths.config_file(command[2]) == live
    with paths.configs_at(Path(env[paths.CONFIGS_VAR])):
        assert paths.config_file(command[2]) == latest / "config" / "P" / "b.v2.toml"
    after = runs.entry(mixed["pause"])
    assert after.resumed_by == env[runs.ID_VAR] and after.state == "paused"
    assert env[runs.CHAIN_VAR] == f"{mixed['pause']} 2"                    # its chain's second attempt
    assert "b" not in names(cli_out(capsys))                         # it left the current list
    assert runs.ID_VAR not in os.environ


def test_resume_refuses_a_pause_without_a_snapshot(capsys, mixed, monkeypatch, scratch):
    work = scratch / "work"
    work.mkdir()
    runs.update(mixed["pause"], work=str(work), checkout=str(paths.heimdall_root()), records=[])
    launched = []
    monkeypatch.setattr(runs, "relaunch", lambda *args: launched.append(args))

    assert cli.main(["runs", "--resume", "2"]) == 2
    assert "has no recorded config snapshot" in capsys.readouterr().err
    assert launched == [] and runs.paused(runs.entry(mixed["pause"]))


def cli_out(capsys) -> str:
    capsys.readouterr()
    assert cli.main(["runs"]) == 0
    return capsys.readouterr().out


def test_resume_refuses_a_running_one_and_keeps_a_pause_whose_command_failed(capsys, mixed, monkeypatch, scratch):
    monkeypatch.setattr(runs, "relaunch", lambda command, cwd, env: subprocess.CompletedProcess(command, 2))
    assert cli.main(["runs", "--resume", "3"]) == 2
    assert capsys.readouterr().err.startswith("heimdall: [3] is running, not paused: only a paused job is resumed")
    saved = snapshot(mixed["pause"], "01_saved")
    runs.update(mixed["pause"], work=str(scratch), checkout=str(paths.heimdall_root()), records=[str(saved)])
    assert cli.main(["runs", "--resume", "2"]) == 2
    assert "[2] stays paused" in capsys.readouterr().err
    assert runs.paused(runs.entry(mixed["pause"]))
    runs.update(mixed["pause"], checkout=str(scratch / "gone"))
    assert cli.main(["runs", "--resume", "2"]) == 2
    assert "'s Heimdall is not there" in capsys.readouterr().err


def test_forget_drops_a_pause_and_keeps_its_entry(capsys, mixed):
    assert cli.main(["runs", "--forget", "3"]) == 2                # a running one
    assert "is running, not paused" in capsys.readouterr().err
    assert cli.main(["runs", "--forget", "2"]) == 0
    assert (runs.folder() / f"{mixed['pause']}.json").is_file() and runs.entry(mixed["pause"]).forgotten
    listed = [e.id for e, _ in house_status.live_entries(runs.entries(), [])]
    assert listed == [mixed["again"], mixed["running"], mixed["old"]]


def test_again_is_its_argv_without_the_worker_detached():
    assert runs.again(runs.RunEntry.parse({"argv": ["run", "P/b", "--worker", "20261101-000000-h-abcd", "--plain", "--detach"]})) == \
        ["run", "P/b", "--plain", "--detach"]
    assert runs.again(runs.RunEntry.parse({"argv": ["run", "P/b", "c", "--worker=x", "-D", "errand.events=5"]})) == \
        ["run", "P/b", "c", "-D", "errand.events=5", "--detach"]
    assert runs.again(runs.RunEntry.parse({"argv": ["cluster", "P/b"]})) == [] and runs.again(runs.RunEntry.parse({})) == []


def test_a_detached_run_takes_the_id_it_is_given(monkeypatch, capsys):
    """--resume names its new run's id ($HEIMDALL_RUN_ID): the detached worker is spawned with it, and the variable
    is not handed on; an id already used is not taken."""
    given = runs.new_id()
    spawned = []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        spawned.append((run_id, os.environ.get(runs.ID_VAR)))
        return subprocess.Popen(["true"])

    monkeypatch.setattr(runs, "spawn", spawn)
    for taken in (True, False):
        monkeypatch.setenv(runs.ID_VAR, given)
        if not taken:
            runs.begin(given, {})
        assert cli.main(["run", "Demo/jets", "single", "--detach"]) == 1     # the worker ended before taking its entry
        assert (spawned[-1][0] == given) is taken and spawned[-1][1] is None
        assert runs.entry(spawned[-1][0]).verdict == "its worker never began"     # configuration's entry, finished


def test_again_keeps_what_a_paused_rerun_completed():
    """The review's 3: a resumed --rerun job reruns what was complete before the paused job began, not what it did."""
    assert runs.again(runs.RunEntry.parse({"argv": ["run", "P/b", "--rerun"], "started": 1700000000.5})) == \
        ["run", "P/b", "--rerun-since", "1700000000.5", "--detach"]
    assert runs.again(runs.RunEntry.parse({"argv": ["run", "P/b", "--rerun-since", "1600000000.0", "--rerun"], "started": 1700000000.5})) == \
        ["run", "P/b", "--rerun-since", "1600000000.0", "--detach"]


def test_a_resume_that_never_runs_leaves_its_pause_live(capsys, mixed, monkeypatch, scratch):
    """The review's 2: the resumed job's worker fails while it plans (exit 2): it clears `resumed_by`, so the pause
    stays live and can be resumed again."""
    runs.update(mixed["pause"], work=str(scratch), checkout=str(paths.heimdall_root()))
    saved = snapshot(mixed["pause"], "01_saved")
    runs.update(mixed["pause"], records=[str(saved)])

    def relaunch(command: list[str], cwd: str, env: dict) -> subprocess.CompletedProcess:
        assert runs.entry(mixed["pause"]).resumed_by == env[runs.ID_VAR]       # marked before it starts
        monkeypatch.setenv(runs.RESUMES_VAR, env[runs.RESUMES_VAR])
        assert cli.main(["run", str(scratch / "no-such.toml"), "--worker", env[runs.ID_VAR]]) == 2
        assert runs.RESUMES_VAR not in os.environ
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(runs, "relaunch", relaunch)
    assert cli.main(["runs", "--resume", "2"]) == 0
    assert runs.paused(runs.entry(mixed["pause"]))
    assert "b" in names(cli_out(capsys))


def test_a_listing_is_plain_without_a_terminal_or_with_plain_or_no_color(capsys, mixed, monkeypatch):
    assert cli.main(["runs"]) == 0
    assert "\x1b[" not in capsys.readouterr().out                 # not a terminal: plain
    class Tty:
        isatty = staticmethod(lambda: True)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    assert house_status.wants_colour(Tty())
    assert not house_status.wants_colour(Tty(), plain=True)
    monkeypatch.setenv("NO_COLOR", "1")
    assert not house_status.wants_colour(Tty())
    monkeypatch.setenv("NO_COLOR", "")                             # set and empty: colour stays (no-color.org)
    assert house_status.wants_colour(Tty())
    monkeypatch.delenv("NO_COLOR")
    monkeypatch.setenv("TERM", "dumb")
    assert not house_status.wants_colour(Tty())


def test_a_coloured_listing_carries_its_codes_and_says_the_same_words(mixed):
    plain = house_status.runs_listing(runs.entries(), [], {}, now=time.time())
    tinted = house_status.runs_listing(runs.entries(), [], {}, now=time.time(), color=True)
    strip = lambda line: __import__("re").sub(r"\x1b\[[0-9;]*m", "", line)          # noqa: E731
    assert [strip(line) for line in tinted] == plain
    out = "\n".join(tinted)
    assert "\x1b[1m[1]\x1b[0m" in out                              # the index, bold
    assert "\x1b[96mrunning\x1b[0m" in out and "\x1b[33mpaused\x1b[0m" in out        # bright cyan, yellow
    assert "\x1b[36mheimdall runs --resume 2 · heimdall runs --forget 2\x1b[0m" in out     # commands cyan
    assert __import__("re").search(r"\x1b\[36mheimdall runs -w pid:\d+ · heimdall runs -s pid:\d+\x1b\[0m", out)


def test_each_state_has_its_colour_and_a_finished_one_its_again():
    entry = {"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "finished": 10.0, "config": "/w/configs/P/a.toml",
             "configurations": ["c"]}
    end = time.strftime("%H:%M", time.localtime(10.0))
    for verdict, code in (("failed", "31"), ("stopped", "35"), ("done", "32")):
        lines = house_status.runs_listing([runs.RunEntry.parse({**entry, "verdict": verdict})], [], {}, now=20.0, limit=5, color=True)
        assert f"\x1b[{code}m{verdict}\x1b[0m" in "\n".join(lines)
        assert lines[2].endswith(f" · \x1b[{code}m{verdict} {end}\x1b[0m")    # its end, in its state's colour
        again = "heimdall runs --again 20261026-120000-pp-abcd"
        assert (again in "\n".join(lines)) == (verdict != "done")
    assert house_render.paint("x", "grey", True) == "\x1b[90mx\x1b[0m" and house_render.paint("x", "grey", False) == "x"
    assert set(house_status.STATE_STYLE) == set(runs.STAGES + runs.STATES) - {"live"}    # every word shown its colour


def test_state_keeps_the_runs_in_those_states_and_an_unknown_one_is_refused(capsys, mixed):
    assert cli.main(["runs", "--10", "--state", "paused,stopped"]) == 0
    out = capsys.readouterr().out
    states = [line.split()[0] for line in out.splitlines() if line.startswith("    ") and " · " in line and line[4].islower()
              and line.split()[0].rstrip(",") in runs.STATES]
    assert states and set(s.rstrip(",") for s in states) <= {"paused", "stopped"}
    assert "running" not in out and "    done" not in out
    assert cli.main(["runs", "--state", "paused"]) == 0                       # the current list: [N] stays its number
    out = capsys.readouterr().out
    assert [line.split()[0] for line in heads(out)] == ["[2]"] and names(out) == ["b"]
    assert cli.main(["runs", "--state", "failed"]) == 0
    assert capsys.readouterr().out == "no failed runs here\n"
    assert cli.main(["runs", "--state", "sleeping"]) == 2
    assert "the stages: running, plotting, measuring, reporting; the states: live, queued, held, paused, failed" in capsys.readouterr().err


def test_a_live_run_shows_its_stage_and_its_steps_count_and_is_typed_by_it(capsys, mixed):
    """A live run shows one word, its stage: `running` at its points (`ongoing` said only there), `plotting` or
    `reporting` with its latest step's count or phase after it; a plot job has no points' count. `--state` takes a
    stage, and `live` takes all three."""
    runs.update(mixed["running"], stage="plotting", step={"name": "stats", "done": 12, "total": 120, "phase": None},
                points_completed=12, points_total=12, active_parallel_points=0, counts={"done": 12, "failed": 0})
    job = entry(time.time() - 60, name="j", kind="plot", stage="reporting",
                step={"name": "report", "done": 31, "total": 31, "phase": "pass 1 of 2"})
    lines = house_status.runs_listing(runs.entries(), [], {})
    status = [line.strip() for line in lines if line.startswith("    ") and line.split()[0] in runs.STAGES + runs.STATES]
    assert "plotting · stats 12/120 · 12/12 · 12 done, 0 failed" in status
    assert "reporting · report pass 1 of 2" in status                         # no points: no count of them
    assert not any("ongoing" in line for line in status if not line.startswith("running"))
    tinted = "\n".join(house_status.runs_listing(runs.entries(), [], {}, color=True))
    assert "\x1b[36mplotting\x1b[0m" in tinted and "\x1b[36mreporting\x1b[0m" in tinted   # cyan, as Functional §6
    by_state = {}
    for typed in ("plotting", "reporting", "running", "live", "running,paused"):
        assert cli.main(["runs", "--state", typed]) == 0
        by_state[typed] = names(capsys.readouterr().out)
    assert by_state["plotting"] == ["a"] and by_state["reporting"] == ["j"]
    assert by_state["running"] == ["e", "old"] and by_state["live"] == ["e", "a", "old", "j"]
    assert by_state["running,paused"] == ["e", "b", "old"]
    runs.update(mixed["running"], stage=None)
    assert runs.state_of(runs.entry(mixed["running"])).text == "running"     # its stage ended: at its points again


def test_a_finished_plot_job_is_out_of_the_history_lists_unless_plots(capsys, mixed):
    """A `heimdall plot` job is in the current list while it is live, numbered as a run is; once it ends, the history
    lists leave it out, and `--plots` puts it in."""
    drawn = entry(time.time() - 120, name="drawn", kind="plot", stage="plotting", argv=["plot", "P/drawn"])
    runs.finish(drawn, 0, verdict="done")
    going = entry(time.time() - 60, name="going", kind="plot", stage="plotting", argv=["plot", "P/going"])
    assert cli.main(["runs"]) == 0
    out = capsys.readouterr().out
    assert "going" in names(out) and "drawn" not in names(out)
    assert cli.main(["runs", "--5"]) == 0
    out = capsys.readouterr().out
    assert drawn not in out and going in out
    assert cli.main(["runs", "--5", "--plots"]) == 0
    assert drawn in capsys.readouterr().out
    assert cli.main(["runs", "--week"]) == 0 and drawn not in capsys.readouterr().out


def test_a_runs_recorder_keeps_its_stage_and_its_latest_step_in_its_entry(no_sockets, monkeypatch):
    """The step events of a run's plot stage (progress.Reporter on its bus) put its stage and its latest step's count
    in its entry, as the Recorder keeps its points' counts; the stage's end clears both."""
    from runner import events, progress
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.0)                 # every count written at once: no timer left
    run_id = entry(time.time())
    bus, recorder = events.Bus(), runs_recorder.Recorder(run_id)
    bus.subscribe(recorder)
    plotting = progress.Reporter(bus=bus, of="A/E/R")
    plotting.step("plot (mpl)", 40, "page")
    plotting.count("plot (mpl)", 37)
    got = runs.entry(run_id)
    assert (got.stage, got.step["name"], got.step["done"], got.step["total"]) == ("plotting", "plot (mpl)", 37, 40)
    plotting.close()
    reporting = plotting.stage_of("reporting")
    reporting.step("report", 31, "figure")
    reporting.count("report", 31, phase="pass 2 of 2")
    assert runs.entry(run_id).stage == "reporting" and runs.entry(run_id).step["phase"] == "pass 2 of 2"
    assert runs.state_of(runs.entry(run_id)).text == "reporting"
    reporting.close()
    assert (runs.entry(run_id).stage, runs.entry(run_id).step) == (None, None)
    assert runs.state_of(runs.entry(run_id)).text == "running"
    recorder.close()


def test_the_first_line_is_cut_to_the_width_and_never_loses_its_index():
    entry = runs.RunEntry.parse({"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "config": "/w/configs/Demo/a_long_name.toml",
                                 "configurations": ["one", "two", "three"], "work": "/w", "pid": os.getpid(),
                                 "pstart": runs.started_at(os.getpid()), "host": runs.host()})
    (head, *_), = [house_status.runs_listing([entry], [], {"/w": "A study with a title"}, now=5.0, width=30)[1:2]]
    assert len(head) == 30 and head.startswith("[1] ") and head.endswith("…")
    colored = house_status.runs_listing([entry], [], {}, now=5.0, width=30, color=True)[1]
    assert colored.startswith("\x1b[1m[1]\x1b[0m ")


def test_a_run_records_its_parallelism_and_its_failures_as_it_goes(monkeypatch):
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.0)
    run_id = runs.new_id()
    runs.begin(run_id, {})
    recorder = runs_recorder.Recorder(run_id)
    recorder.event({"k": "run", "state": "started", "points": 3, "parallelism": 4})
    recorder.event({"k": "point", "point": "a", "state": "started", "index": 1})
    recorder.event({"k": "point", "point": "a", "state": "failed", "cause": "x", "msg": "m"})
    got = runs.entry(run_id)
    assert (got.parallelism, got.points_failed, got.points_completed) == (4, 1, 1)
    lines = house_status.runs_listing([runs.RunEntry.parse({**got.as_dict(), "kind": "run", "started": 1.0, "config": "/w/configs/P/a.toml",
                                                     "work": "/w", "pid": os.getpid(), "pstart": runs.started_at(os.getpid()),
                                                     "host": runs.host()})], [], {}, now=5.0)
    assert lines[4] == "    running · 0 ongoing · 1/3 (1 failed)"


def test_stop_stops_the_nth_live_run_and_refuses_a_pause(capsys, mixed, monkeypatch):
    assert cli.main(["runs", "-s", "2"]) == 2                      # [2] is the pause
    assert f"[2] {mixed['pause']} is paused: heimdall runs --resume 2" in capsys.readouterr().err
    assert cli.main(["runs", "-s", "9"]) == 2
    assert "no run [9] in the current list" in capsys.readouterr().err
    for flag in ("--hold", "--no-wait"):
        assert cli.main(["runs", flag]) == 2
        assert f"{flag} goes with -s" in capsys.readouterr().err
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"], "id": mixed["running"]}
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None:
                        [("heimdall-watch-x", hello)] if pid in (None, os.getpid()) else [])
    signalled = []
    real = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: signalled.append((pid, sig)) if sig else real(pid, sig))
    assert cli.main(["runs", "-s", "3", "--no-wait"]) == 0
    assert signalled == [(os.getpid(), __import__("signal").SIGINT)] and "stopping pid" in capsys.readouterr().out


def test_watch_and_stop_reach_a_job_by_every_form_and_ask_the_watch_sockets_once(capsys, mixed, monkeypatch):
    """`watch JOB` and `runs -w JOB` follow the job of each form; `runs -s 3` and `stop pid:N` signal the same worker,
    each asking the watch sockets once; a config is no JOB: it is read as an id's tail, and none ends so."""
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"], "id": mixed["running"]}
    name = f"heimdall-watch-{os.getpid()}-1"
    asked = []

    def live_runs(config=None, configuration=None, pid=None):     # house_status.live_runs' shape: (name, greeting), newest first
        asked.append((config, configuration, pid))
        return [(name, hello)] if pid in (None, os.getpid()) else []

    monkeypatch.setattr(house_status, "live_runs", live_runs)
    connected = []

    def connect(where: str, timeout: float = 2.0):
        connected.append(where)
        yield hello

    monkeypatch.setattr(cli_runs, "connect", connect)
    for typed in ("3", f"pid:{os.getpid()}", f"p:{os.getpid()}", "id:" + mixed["running"][-6:]):
        assert cli.main(["runs", "-w", typed, "--plain"]) == 0, typed
        assert cli.main(["runs", "-w", typed, "--plain"]) == 0, typed
    assert connected == [name] * 8
    assert cli.main(["runs", "-w", "Demo/jets"]) == 2
    assert "no run 'Demo/jets'" in capsys.readouterr().err
    signalled = []
    real = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: signalled.append((pid, sig)) if sig else real(pid, sig))
    for argv in (["runs", "-s", "3", "--no-wait"], ["runs", "-s", f"pid:{os.getpid()}", "--no-wait"]):
        asked.clear()
        signalled.clear()
        assert cli.main(argv) == 0, argv
        assert signalled == [(os.getpid(), __import__("signal").SIGINT)] and asked == [(None, None, None)], argv


def test_the_log_is_a_link_only_with_colour_and_its_text_is_the_same():
    entry = runs.RunEntry.parse({"id": "20261026-120000-pp-abcd", "kind": "run", "started": 0.0, "finished": 10.0, "verdict": "done",
                                 "config": "/w/configs/P/a.toml", "configurations": ["c"], "host": "lab", "log": "/runs/a b.log"})
    plain = house_status.runs_listing([entry], [], {}, now=20.0, limit=5)
    assert plain[-1] == "    log /runs/a b.log" and not any("\x1b" in line for line in plain)
    tinted = house_status.runs_listing([entry], [], {}, now=20.0, limit=5, color=True)
    assert tinted[-1] == "    log \x1b]8;;file://lab/runs/a%20b.log\x1b\\\x1b[2m/runs/a b.log\x1b[0m\x1b]8;;\x1b\\"
    assert house_status.link("x", "h", "relative", True) == "x" and house_status.link("x", "h", "/p", False) == "x"


@pytest.fixture
def failed_run(mixed, scratch):
    """A finished, failed run with its record's config snapshot, its checkout and work dir there."""
    work = scratch / "work"
    work.mkdir(exist_ok=True)
    run_id = entry(time.time() - 7200, name="z", argv=["run", "P/z", "c", "--worker", "x", "--rerun"])
    saved = snapshot(run_id, "01_saved", config_name="P/z")
    runs.update(run_id, work=str(work), checkout=str(paths.heimdall_root()), records=[str(saved)])
    runs.finish(run_id, 1, verdict="failed")
    return run_id


def test_a_relaunch_of_a_file_with_queued_to_never_waits(capsys, failed_run, monkeypatch):
    """`runs --again` (as `--resume` and `--resume-queue`, by relaunch_entry) of a run whose file sets queued-to
    adds `-D heimdall.run.queued_to=false`; of a file without it, nothing, so an older checkout is never handed it."""
    monkeypatch.delenv(runs.RESUMES_VAR, raising=False)
    launched = []
    monkeypatch.setattr(runs, "relaunch", lambda command, cwd, env: launched.append(command)
                        or subprocess.CompletedProcess(command, 0))
    assert cli.main(["runs", "--again", failed_run]) == 0
    assert "--set" not in launched[-1]
    saved = Path(runs.entry(failed_run).records[-1]) / "config" / "P" / "z.toml"
    saved.write_text('[errand]\n\n[heimdall.run]\nqueued_to = 2\n', encoding="utf-8")
    assert cli.main(["runs", "--again", failed_run]) == 0
    assert launched[-1][-2:] == ["-D", "heimdall.run.queued_to=false"]
    saved.write_text('[errand]\n\n[heimdall]\nqueued_to = "id:e17e"\n', encoding="utf-8")
    assert cli.main(["runs", "--again", failed_run]) == 0
    assert launched[-1][-2:] == ["-D", "heimdall.run.queued_to=false"]
    capsys.readouterr()


def test_again_runs_a_failed_runs_command_from_its_snapshot_and_leaves_its_entry(capsys, failed_run, monkeypatch):
    monkeypatch.delenv(runs.RESUMES_VAR, raising=False)         # what an earlier test's worker left in the process is no part of this
    launched = []
    monkeypatch.setattr(runs, "relaunch", lambda command, cwd, env: launched.append((command, cwd, env))
                        or subprocess.CompletedProcess(command, 0))
    assert cli.main(["runs", "--again", failed_run]) == 0
    (command, cwd, env), = launched
    assert command[0].endswith("framework/bin/heimdall") and command[1:3] == ["run", "P/z"] and command[-1] == "--detach"
    assert "--worker" not in command and "--rerun-since" in command and "--rerun" not in command
    assert cwd == runs.entry(failed_run).work and env[paths.CONFIGS_VAR].endswith("01_saved/config")
    assert env[runs.ID_VAR] != failed_run and runs.RESUMES_VAR not in env
    assert "resumed_by" not in runs.entry(failed_run).as_dict()      # a finished run's entry is left as it is
    out = capsys.readouterr().out
    assert f"running again {failed_run}" in out and "run again as" in out
    assert cli.main(["runs", "--again", "id:" + failed_run[-4:]]) == 0          # the tail of the id names it too
    assert len(launched) == 2


def test_again_refuses_a_run_that_goes_a_pause_and_what_is_not_there(capsys, mixed, failed_run, monkeypatch):
    launched = []
    monkeypatch.setattr(runs, "relaunch", lambda *args: launched.append(args))
    assert cli.main(["runs", "--again", "3"]) == 2                                     # [3] runs
    assert "[3] is running, not finished: only a run that ended is run again" in capsys.readouterr().err
    assert cli.main(["runs", "--again", "2"]) == 2                                     # [2] is the pause
    assert "[2] is paused, not finished: heimdall runs --resume 2" in capsys.readouterr().err
    assert cli.main(["runs", "--again", mixed["running"]]) == 2
    assert "[3] is running, not finished" in capsys.readouterr().err                       # by its id: the same run
    assert cli.main(["runs", "--again", "no-such-run"]) == 2
    assert "no run 'no-such-run'" in capsys.readouterr().err
    runs.update(failed_run, records=[])
    assert cli.main(["runs", "--again", failed_run]) == 2
    assert "has no recorded config snapshot" in capsys.readouterr().err
    assert launched == []


def test_again_says_when_its_command_failed_and_marks_nothing(capsys, failed_run, monkeypatch):
    monkeypatch.setattr(runs, "relaunch", lambda command, cwd, env: subprocess.CompletedProcess(command, 2))
    assert cli.main(["runs", "--again", failed_run]) == 2
    assert "not run again: its command exited 2" in capsys.readouterr().err


def test_i_prints_the_block_off_a_terminal_and_names_the_keys_that_fit(capsys, mixed, failed_run):
    assert cli.main(["runs", "-i", "2"]) == 0                       # not a terminal: the block alone
    out = capsys.readouterr().out
    assert out.startswith("run\n[2] ") and "paused" in out and "heimdall runs --resume 2" in out and "type " not in out
    assert cli_runs.act_on("3", {}, key_reader=lambda: "q") == 0
    assert "w watch · s stop · j set jobs · p pause · q leave" in capsys.readouterr().out
    assert cli_runs.act_on("2", {}, key_reader=lambda: "q") == 0
    assert "r resume · f forget · q leave" in capsys.readouterr().out
    assert cli_runs.act_on(failed_run, {}, key_reader=lambda: "q") == 0
    assert "a run again · q leave" in capsys.readouterr().out
    assert cli_runs.act_on(mixed["done"], {}, key_reader=lambda: "q") == 0
    assert "nothing to do with a run that is done" in capsys.readouterr().out


def test_an_action_needs_its_word_typed_and_anything_else_cancels(capsys, mixed, failed_run, monkeypatch):
    asked = []
    assert cli_runs.act_on("2", {}, key_reader=lambda: "f", line_reader=lambda text: asked.append(text) or "yes") == 0
    assert asked == ["type forget to forget it (anything else cancels): "]
    assert "cancelled: forget not done" in capsys.readouterr().out and runs.paused(runs.entry(mixed["pause"]))
    assert cli_runs.act_on("2", {}, key_reader=lambda: "f", line_reader=lambda text: "forget") == 0
    assert "forgotten: [2]" in capsys.readouterr().out and not runs.paused(runs.entry(mixed["pause"]))
    assert cli_runs.act_on("2", {}, key_reader=lambda: "x") == 0                                 # a key that does not fit
    assert "'x' is not one of: w s j p q" in capsys.readouterr().out       # [2] is now the running one
    launched = []
    monkeypatch.setattr(runs, "relaunch", lambda command, cwd, env: launched.append(command) or subprocess.CompletedProcess(command, 0))
    assert cli_runs.act_on(failed_run, {}, key_reader=lambda: "a", line_reader=lambda text: "run again") == 0
    assert launched == [] and "cancelled: run again not done" in capsys.readouterr().out
    assert cli_runs.act_on(failed_run, {}, key_reader=lambda: "a", line_reader=lambda text: "again") == 0
    assert len(launched) == 1


def test_the_stop_and_resume_keys_do_what_the_commands_do(capsys, mixed, monkeypatch):
    hello = {"k": "hello", "pid": os.getpid(), "config": "/w/configs/P/a.toml", "configurations": ["c"], "id": mixed["running"]}
    monkeypatch.setattr(house_status, "live_runs", lambda config=None, configuration=None, pid=None:
                        [("heimdall-watch-x", hello)] if pid in (None, os.getpid()) else [])
    stopped, resumed = [], []
    monkeypatch.setattr(cli_runs, "stop_job", lambda entry, found, hold, wait: stopped.append((found[1]["id"], hold, wait)) or 0)
    monkeypatch.setattr(cli_runs, "resume_run", lambda index: resumed.append(index) or 0)
    assert cli_runs.act_on("3", {}, key_reader=lambda: "s", line_reader=lambda text: "stop") == 0
    assert cli_runs.act_on("2", {}, key_reader=lambda: "r", line_reader=lambda text: "resume") == 0
    assert (stopped, resumed) == ([(mixed["running"], False, True)], [2])
    watched = []
    monkeypatch.setattr(cli_runs, "watch_job", lambda found, plain, keyed: watched.append(found[1]["id"]) or 0)
    assert cli_runs.act_on("3", {}, key_reader=lambda: "w") == 0                                 # watching asks for no word
    assert watched == [mixed["running"]]


def test_a_control_request_is_read_whole_and_a_bad_one_says_what_is_wrong():
    run_id = runs.new_id()
    assert runs.write_control(run_id, 3, by=77)
    got = runs.read_control(run_id)
    assert (got["parallelism"], got["by"]) == (3, 77) and isinstance(got["at"], float)
    assert not list(runs.folder().glob("*.tmp")) and runs.control_file(run_id).name == f"{run_id}.control.json"
    assert run_id not in [e.id for e in runs.entries()]            # a control file is no entry
    for text, said in (("", "is not JSON"), ("[1]", "no parallelism"), ('{"parallelism": 0}', "no parallelism of at least 1"),
                       ('{"parallelism": "4"}', "no parallelism"), ('{"parallelism": true}', "no parallelism")):
        runs.control_file(run_id).write_text(text, encoding="utf-8")
        with pytest.raises(ValueError, match=said):
            runs.read_control(run_id)
    runs.control_file(run_id).unlink()
    with pytest.raises(ValueError, match="there is no"):
        runs.read_control(run_id)


def test_a_request_applied_changes_the_cap_the_entry_and_tells_the_views(monkeypatch):
    from runner.events import Bus
    from runner.watch_reducer import State
    monkeypatch.setattr(runs_recorder.Recorder, "EVERY", 0.0)
    run_id = entry(time.time(), name="a")
    bus, heard = Bus(), []
    bus.subscribe(type("Listener", (), {"event": staticmethod(lambda event: heard.append(event))})())
    stopper = stopping.Stopper()
    recorder = runs_recorder.Recorder(run_id)
    recorder.event({"k": "run", "state": "started", "points": 4, "parallelism": 1, "cores": 2})
    assert runs.entry(run_id).parallelism == 1 and runs.entry(run_id).point_cores == 2
    session_signals.apply_control(stopper, run_id, bus, recorder)                 # nothing asked: a note, nothing changed
    assert stopper.parallelism is None and "ignored: there is no" in heard[-1]["msg"]
    runs.write_control(run_id, 3, by=42)
    session_signals.apply_control(stopper, run_id, bus, recorder)
    assert stopper.cap(1) == 3 and runs.entry(run_id).parallelism == 3
    assert heard[-1] == {"k": "parallelism", "from": 1, "to": 3, "by": 42, "point": "", "tool": ""} or \
        {k: heard[-1][k] for k in ("k", "from", "to", "by")} == {"k": "parallelism", "from": 1, "to": 3, "by": 42}
    assert State().apply(heard[-1]) == [("say", "   3 points at once now (was 1)")]
    runs.write_control(run_id, 10 ** 6)
    session_signals.apply_control(stopper, run_id, bus, recorder)
    assert stopper.cap(1) == 3 and "more than the 256" in heard[-1]["msg"]       # refused: the cap stays


def test_sigusr2_makes_a_worker_read_its_request_on_a_thread_of_its_own(monkeypatch):
    import signal
    from runner.events import Bus
    run_id = entry(time.time(), name="a")
    bus, heard = Bus(), []
    bus.subscribe(type("Listener", (), {"event": staticmethod(lambda event: heard.append(event))})())
    stopper = stopping.Stopper()
    previous = signal.getsignal(signal.SIGUSR2)
    try:
        session_signals.catch_control(stopper)
        session_signals.control_thread(stopper, run_id, bus, None)
        runs.write_control(run_id, 2)
        os.kill(os.getpid(), signal.SIGUSR2)
        deadline = time.time() + 5
        while stopper.parallelism is None and time.time() < deadline:
            time.sleep(0.02)
    finally:
        signal.signal(signal.SIGUSR2, previous)
    assert stopper.parallelism == 2 and any(e.get("k") == "parallelism" and e["to"] == 2 for e in heard)


@pytest.fixture
def goes(mixed, monkeypatch):
    """The running one [3] as this process (so it is alive), os.kill faked: what was signalled is in `sent`."""
    sent = []
    real = os.kill
    monkeypatch.setattr(os, "kill", lambda pid, sig: sent.append((pid, sig)) if sig else real(pid, sig))
    runs.update(mixed["running"], parallelism=1, point_cores=2)
    return sent


def test_jobs_writes_the_request_and_signals_the_worker(capsys, mixed, goes):
    import signal
    assert cli.main(["runs", "--jobs", "3", "4"]) == 0
    assert goes == [(os.getpid(), signal.SIGUSR2)]
    assert runs.read_control(mixed["running"])["parallelism"] == 4
    out = capsys.readouterr()
    assert "[3]" in out.out and "points at once 1 → 4" in out.out
    assert "4 at once × ~2 core(s) a point is more than the" in out.err or (os.cpu_count() or 1) >= 8


def test_jobs_is_refused_for_what_is_not_a_running_job_here(capsys, mixed, goes):
    for argv, said in ((["runs", "--jobs", "3", "x"], "--jobs 3 x: M is a number of points at once"),
                       (["runs", "--jobs", "3", "0"], "a number from 1 to 256"),
                       (["runs", "--jobs", "3", "9999"], "a number from 1 to 256"),
                       (["runs", "--jobs", "2", "2"], "is paused, not running"),
                       (["runs", "--jobs", mixed["stopped"], "2"], "is stopped, not running")):
        assert cli.main(argv) == 2, argv
        assert said in capsys.readouterr().err, argv
    runs.update(mixed["running"], kind="cluster")
    assert cli.main(["runs", "--jobs", "3", "2"]) == 2
    assert "cluster submission" in capsys.readouterr().err
    runs.update(mixed["running"], kind="run", pidns="pid:[1]")
    assert cli.main(["runs", "--jobs", "3", "2"]) == 2
    assert "another PID namespace's" in capsys.readouterr().err
    runs.update(mixed["running"], pidns=runs.here()["pidns"], uid=os.getuid() + 1)           # another user's: not in this user's list
    assert cli.main(["runs", "--jobs", mixed["running"], "2"]) == 2
    assert f"no run '{mixed['running']}'" in capsys.readouterr().err
    assert goes == [] and not runs.control_file(mixed["running"]).exists()      # nothing was written or signalled


def test_the_j_key_asks_for_a_number_and_does_what_jobs_does(capsys, mixed, goes):
    assert cli_runs.act_on("3", {}, key_reader=lambda: "j", line_reader=lambda text: "x") == 0
    assert "cancelled: 'x' is no number" in capsys.readouterr().out and goes == []
    assert cli_runs.act_on("3", {}, key_reader=lambda: "j", line_reader=lambda text: "3") == 0
    assert runs.read_control(mixed["running"])["parallelism"] == 3 and len(goes) == 1


def test_a_spawned_worker_ignores_sigusr2_until_its_handler_is_in():
    import signal
    previous = signal.getsignal(signal.SIGUSR2)
    try:
        runs._pause_ignored()
        assert signal.getsignal(signal.SIGUSR2) == signal.SIG_IGN and signal.getsignal(signal.SIGUSR1) == signal.SIG_IGN
    finally:
        signal.signal(signal.SIGUSR2, previous)
        signal.signal(signal.SIGUSR1, signal.SIG_DFL)


# ── configuration, then execution: every refusal before a worker; the entry from acceptance ───────────────

def spawned_by(monkeypatch) -> list[tuple[list[str], str, object]]:
    """runs.spawn faked: (argv, id, the entry as the worker found it) of each worker, which takes its entry over."""
    spawned = []

    def spawn(argv: list[str], run_id: str, log: Path) -> subprocess.Popen:
        proc = subprocess.Popen(["sleep", "0.5"])
        spawned.append((argv, run_id, runs.entry(run_id)))
        to = argv[argv.index("--queued-to") + 1] if "--queued-to" in argv else None
        runs.update(run_id, **runs.here(proc.pid), **({"queued": True, "queued_to": to} if to else {}))
        return proc

    monkeypatch.setattr(runs, "spawn", spawn)
    return spawned


@pytest.mark.parametrize("how", ["terminal", "detach", "queued", "sweep"])
def test_a_refusal_is_said_before_any_worker_on_every_path(how, monkeypatch, capsys, no_sockets):
    """A configuration whose run would be refused (--stages post, and it has no post tools): no worker, no entry."""
    from test_queue import sweep_of
    spawned = spawned_by(monkeypatch)
    before = runs.new_id()
    runs.begin(before, {})
    known = {e.id for e in runs.entries()}
    monkeypatch.setattr(session, "live", lambda args: how == "terminal")
    monkeypatch.setattr(session_queue, "live", lambda args: how == "terminal")
    argv = {"terminal": [], "detach": ["--detach"], "queued": ["--queued-to", before], "sweep": ["--detach"]}[how]
    if how == "sweep":                                   # a sweep refuses for its one configuration with no post
        sweep_of(monkeypatch, ["single", "pdf"])
        refused = lambda args, planned, alone=True: (_ for _ in ()).throw(
            cli.HeimdallError("refused")) if planned.configuration.key == "pdf" else None
        monkeypatch.setattr(session, "refusals", refused)
        monkeypatch.setattr(session_plan, "refusals", refused)
    assert cli.main(["run", "Demo/jets", *([] if how == "sweep" else ["single"]), "--stages", "post", *argv]) == 2
    assert not spawned and {e.id for e in runs.entries()} == known
    err = capsys.readouterr().err
    assert ("configuration 'pdf': refused" if how == "sweep" else "has no post tools") in err


def test_a_plan_writes_nothing(monkeypatch, capsys, no_sockets):
    known = {e.id for e in runs.entries()}
    monkeypatch.setattr(record_snapshot, "write_snapshot", lambda *a, **k: pytest.fail("--plan wrote config/"))
    assert cli.main(["run", "Demo/jets", "single", "--plan"]) == 0
    assert {e.id for e in runs.entries()} == known and "configuring" not in capsys.readouterr().out


def test_an_accepted_run_is_listed_and_recorded_before_its_worker_and_the_worker_takes_it_over(monkeypatch, capsys,
                                                                                            no_sockets):
    spawned = spawned_by(monkeypatch)
    assert cli.main(["run", "Demo/jets", "single", "--detach"]) == 0
    (argv, run_id, found), = spawned
    assert found is not None and found.pid == os.getpid() and runs.state_of(found).word == "live"
    assert argv[argv.index("--configured") + 1] == run_id
    taken = runs.entry(run_id)
    assert taken.pid != os.getpid() and taken.started == found.started          # its pid; when it was accepted stays
    snapshot = paths.records_root() / "Demo" / "jets"
    assert any(snapshot.glob(f"*/config/{record_snapshot.SNAPSHOT}"))                    # config/ written at acceptance
    out = capsys.readouterr().out
    assert out.startswith("configuring Demo/jets · single: 1 point(s) … ")
    assert "\nconfigured: Demo/jets/" in out and run_id in out.split("\nconfigured: ")[1].splitlines()[0]


def test_a_sweep_is_configured_whole_before_its_first_worker(monkeypatch, capsys, no_sockets):
    from test_queue import sweep_of
    sweep_of(monkeypatch, ["single", "pdf", "energies"])
    spawned = spawned_by(monkeypatch)
    assert cli.main(["run", "Demo/jets", "--detach"]) == 0
    first = spawned[0][2]
    ids = [run_id for _, run_id, _ in spawned]
    assert all(runs.entry(i) for i in ids) and first is not None
    assert [runs.entry(i).queued_to for i in ids] == [None, *ids[:2]]
    out = capsys.readouterr().out
    assert out.count("configuring Demo/jets · ") == 3 and "configured: 3 run(s): " in out
    assert out.index("configuring Demo/jets · energies") < out.index("configured: 3 run(s)")


@pytest.mark.parametrize("how", ["detach", "sweep"])
def test_q_to_its_question_runs_nothing_and_a_sweep_none_of_it(how, monkeypatch, capsys, no_sockets):
    """The question is asked in configuration, before a worker; q on any configuration of a sweep cancels it."""
    from runner import serials
    from test_queue import sweep_of
    spawned = spawned_by(monkeypatch)
    known = {e.id for e in runs.entries()}
    if how == "sweep":
        sweep_of(monkeypatch, ["single", "pdf"])
    asked = []

    def approve(args, errand, configuration, *, ask=True, stdin=None, out=print):
        asked.append((configuration.key, ask))
        if how == "detach" or configuration.key == "pdf":
            raise serials.Cancelled("not run: cancelled")
        return ""

    monkeypatch.setattr(serials, "approve", approve)
    assert cli.main(["run", "Demo/jets", *([] if how == "sweep" else ["single"]), "--detach"]) == 0
    assert not spawned and {e.id for e in runs.entries()} == known
    assert asked == ([("single", True)] if how == "detach" else [("single", True), ("pdf", True)])
    assert "not run: cancelled" in capsys.readouterr().out


# ── a stage's steps (progress.Reporter → the step event → watch_reducer.State) ──────────────────────────────────

def test_an_unknown_kind_of_event_is_passed_over():
    from runner.watch_reducer import State
    assert State().apply({"k": "never-heard-of", "point": "", "tool": ""}) == []


def stepped(*, verdict="ok"):
    """A plotting stage's events, as a run's plot stage emits them: two steps, a count each, their last lines."""
    from runner import events, progress
    bus, heard = events.Bus(), []
    bus.subscribe(heard.append)
    said = progress.Reporter(bus=bus, of="Demo/jets/01_pdf")
    said.step("plot (mpl)", 3, "page")
    said.count("plot (mpl)", 2)
    said("plot: p2 failed: no such file")                     # a failed page: its own line, at once
    said.end("plot (mpl)", "plot (mpl): 2 of 3 page(s) drawn; configs in x")
    said.step("stats", 2, "page")
    said.count("stats", 2, note="8 curve(s), 1 set(s) · 2 bar graph(s)")
    said.end("stats", "stats: statistics of 8 curve(s), 1 set(s), 2 bar graph(s) → y")
    said.close(verdict)
    return heard


def test_a_stage_is_a_section_its_steps_rows_and_its_end_a_block():
    from runner.watch import LiveView
    from runner.watch_reducer import State
    heard = stepped()
    state, shown = State(), []
    for event in heard[:2]:                                    # plot (mpl) started, counted: a section, a row
        shown += state.apply(event)
    (part,) = state.running()
    assert part.heading == "── plotting · Demo/jets/01_pdf" and shown == []
    (row,) = part.states
    assert (row.tag, row.done, row.total, row.running) == ("plot (mpl)", 2, 3, True)
    view = LiveView.__new__(LiveView)
    view.frame = 0
    (cells, note), = view._rows(part.states)
    assert cells[0] == "plot (mpl)" and cells[4] == "2/3" and note is None
    for event in heard[2:]:
        shown += state.apply(event)
    assert shown[0] == ("say", "plot: p2 failed: no such file")
    kind, ended, verdict, _, lines, _ = shown[-1]
    assert (kind, verdict) == ("block", "ok") and not state.running()
    assert lines == ["   plot (mpl): 2 of 3 page(s) drawn; configs in x",
                     "   stats: statistics of 8 curve(s), 1 set(s), 2 bar graph(s) → y"]
    assert sum(1 for item in shown if item[0] == "block") == 1  # one block a stage, not a step


def test_a_steps_note_is_its_extras_and_a_count_after_its_end_is_passed_over():
    from runner.watch_reducer import State
    heard = stepped()
    state = State()
    for event in heard[:6]:                                    # through stats counted
        state.apply(event)
    (row,) = state.running()[0].states
    assert row.tag == "stats" and row.warning == "8 curve(s), 1 set(s) · 2 bar graph(s)"
    counted = next(e for e in heard if e["name"] == "plot (mpl)" and e["state"] == "counted")
    assert state.apply(counted) == [] and [s.tag for s in state.running()[0].states] == ["stats"]
    for event in heard[6:]:
        state.apply(event)
    assert state.apply(counted) == [] and not state.running()   # a watcher's replay: no section again


def test_the_plain_view_prints_a_stage_as_one_block(capsys):
    import io
    from runner.watch import PlainView
    out = io.StringIO()
    view = PlainView(stream=out)
    for event in stepped(verdict="FAILED"):
        view.event(event)
    view.end()
    text = out.getvalue()
    assert "plot: p2 failed: no such file\n" in text
    assert "── plotting · Demo/jets/01_pdf ── FAILED after " in text
    assert "\n   plot (mpl): 2 of 3 page(s) drawn; configs in x\n   stats: statistics of" in text
    assert "\x1b" not in text


def test_without_a_bus_a_reporter_says_every_line_and_emits_nothing():
    from runner import progress
    said = []
    report = progress.Reporter(said.append)
    report.step("stats", 2, "page")
    report.count("stats", 1)
    report("stats: a line")
    report.end("stats", "stats: its last line")
    report.end("plot (mpl)")                                    # a step that said its own
    report.close()
    assert said == ["stats: a line", "stats: its last line"]
    assert progress.of(report) is report and progress.of(print).bus is None


def test_the_run_log_keeps_a_steps_start_and_end_and_its_counts_once_a_minute(scratch):
    import json
    from runner import events
    log = events.RunLog(scratch / "run.jsonl")
    heard = stepped()
    first = next(e for e in heard if e.get("state") == "counted")
    for event in [*heard, {**first, "t": first["t"] + 1}, {**first, "t": first["t"] + 61}]:
        log.event(event)
    log.close()
    kept = [json.loads(line) for line in (scratch / "run.jsonl").read_text().splitlines()]
    steps = [(e["name"], e["state"]) for e in kept if e["k"] == "step"]
    assert steps.count(("plot (mpl)", "counted")) == 2 and ("", "ended") in steps   # the first, and 61 s on


# ── the live view fitted to its console ──────────────────────────────────────────────────────────

KEYS_HINT = "d or Ctrl-C: detach · p: pause the run · s: stop the run"


def rendered(points: int, height: int = 24, width: int = 100, names=None) -> list[str]:
    """LiveView.render's rows for `points` running points of two tools each, a point n minutes old the nth (named
    `names[n]`, else `pdf_<n>`), drawn into a console of `width` × `height`."""
    import io
    from rich.console import Console
    from runner.watch import LiveView
    from runner.watch_reducer import State
    view = object.__new__(LiveView)
    view.console = Console(width=width, height=height, file=io.StringIO())
    view.state, view.hint, view.frame = State(), KEYS_HINT, 0
    now = time.time()
    view.state.apply({"k": "run", "state": "started", "points": points})
    for n in range(points):
        point = names[n] if names else f"pdf_{n:02d}"
        view.state.apply({"k": "point", "point": point, "state": "started", "index": n + 1, "t": now - 60 * (n + 1)})
        for tool, phase in (("pythia", "generating"), ("rivet", "analysing")):
            view.state.apply({"k": "tool", "point": point, "tool": tool})
            view.state.apply({"k": "phase", "point": point, "tool": tool, "phase": phase})
            view.state.apply({"k": "progress", "point": point, "tool": tool, "done": 1000 * (n + 1), "total": 100000})
    view.console.print(view.render())
    return view.console.file.getvalue().splitlines()


@pytest.mark.parametrize("points", [4, 8, 30])
def test_the_live_view_fits_its_console_with_the_keys_on_the_last_row(points):
    rows = rendered(points)
    assert len(rows) <= 24 and rows[-1] == KEYS_HINT, (points, len(rows))


@pytest.mark.parametrize("width", [40, 60, 80])
@pytest.mark.parametrize("points, height", [(4, 24), (4, 13), (8, 24), (30, 24), (2, 60)])
def test_a_narrow_console_wraps_no_row_and_keeps_the_keys_last(width, points, height):
    """A row never wraps: below its width a tool row's bar goes, then its rate, and what is left is cut."""
    rows = rendered(points, height=height, width=width)
    assert len(rows) <= height and all(len(row) <= width for row in rows), rows
    assert rows[-1] == KEYS_HINT[:width - 1] + "…" if len(KEYS_HINT) > width else rows[-1] == KEYS_HINT
    tools = [row for row in rows if row.lstrip().startswith(("pythia", "rivet"))]
    assert tools and all(row.count("pythia") + row.count("rivet") == 1 for row in tools)    # one tool a row
    wide = [row for row in rendered(points, height=height, width=100) if row.lstrip().startswith(("pythia", "rivet"))]
    if width >= 80:
        assert tools == wide                                                             # wide enough: as at 100, bar and all
    else:
        assert all(len(row) < len(full) for row, full in zip(tools, wide))               # the bar gone first


def test_a_frame_with_fewer_than_four_rows_for_points_shows_only_the_summary_and_the_keys():
    assert rendered(4, height=7) == ["running 4 · done 0/4 · failed 0 · 0 ev/s", "", KEYS_HINT]


def test_points_that_do_not_fit_in_full_are_stacked_the_longest_running_first_without_blank_lines():
    rows = rendered(4, height=13)
    assert [row.rstrip() for row in rows[2:8:3]] == ["point 4/4 · 04:00 · pdf_03", "point 3/4 · 03:00 · pdf_02"]
    assert rows[3].startswith("   pythia         · generating") and rows[4].startswith("   rivet          · analysing")
    assert rows[8] == "… and 2 more" and rows[-1] == KEYS_HINT and len(rows) == 11


def test_points_that_fit_are_drawn_in_full_as_before_under_the_summary():
    rows = rendered(4, height=60)
    blocks = []
    for n in range(1, 5):
        bar = "╸" if n > 2 else " "
        blocks += [f"point {n}/4 · 0{n}:00 · pdf_0{n - 1}",
                   f"   pythia         · generating {bar}                        {n}000/100.0k",
                   f"   rivet          · analysing  {bar}                        {n}000/100.0k", ""]
    assert rows == ["running 4 · done 0/4 · failed 0 · 0 ev/s", "", *blocks, KEYS_HINT]


def test_a_heading_is_its_number_its_time_then_its_name_the_time_in_the_etas_column():
    rows = rendered(2, height=60, names=["a_pt05", "PDF4LHC21_resolved_pt30"])
    headings = [row for row in rows if row.startswith("point ")]
    assert headings == ["point 1/2 · 01:00 · a_pt05", "point 2/2 · 02:00 · PDF4LHC21_resolved_pt30"]
    tools = [row for row in rows if row.startswith("   ")]
    assert {row.find("·", 11) for row in headings} == {row.index("·") for row in tools} == {18}   # the time's column, closed alike
    from runner.watch import clock
    assert clock(3 * 3600 + 5) == "03:00:05" and clock(65) == "01:05"                   # hours once there are some


def test_the_summary_counts_a_skipped_point_as_done_and_a_failed_one_as_failed():
    from runner.watch_reducer import State
    state = State()
    state.apply({"k": "run", "state": "started", "points": 5})
    for n in range(3):
        state.apply({"k": "point", "state": "started", "point": f"p{n}", "index": n + 1, "t": time.time()})
    state.apply({"k": "point", "state": "skipped", "point": "p3", "index": 4})
    state.apply({"k": "point", "state": "done", "point": "p0", "index": 1, "t": time.time()})
    state.apply({"k": "point", "state": "failed", "point": "p1", "index": 2, "t": time.time()})
    assert state.summary() == "running 1 · done 2/5 · failed 1 · 0 ev/s"


def test_the_summary_says_roughly_how_long_is_left_from_the_events_left_and_the_rate_now():
    """Left: a's 1,000 to go (pythia's count; rivet reading the same events counts them once) and c's 4,000 not begun;
    b is over. At a's fastest tool's 100 ev/s, 5,000 events are 50 s."""
    from runner.watch_reducer import State
    state = State()
    state.apply({"k": "run", "state": "started", "points": 3, "point_events": {"a": 4000, "b": 4000, "c": 4000}})
    assert state.eta() is None                                          # no rate yet
    state.apply({"k": "point", "state": "started", "point": "a", "index": 1, "t": time.time()})
    state.apply({"k": "point", "state": "done", "point": "b", "index": 2, "t": time.time()})
    state.apply({"k": "progress", "point": "a", "tool": "pythia", "done": 3000, "total": 4000, "rate": 100})
    state.apply({"k": "progress", "point": "a", "tool": "rivet", "done": 2990, "rate": 99})
    assert state.eta() == 50
    assert state.summary().endswith(" · 199 ev/s · ~50.0s left")
    assert State().summary().endswith("ev/s")                           # a run that gave no counts: no guess


def test_plain_counts_a_running_step_at_least_every_worker_every(monkeypatch):
    import io as _io
    from runner import watch
    clock = [1000.0]
    monkeypatch.setattr(watch.time, "monotonic", lambda: clock[0])
    out = _io.StringIO()
    view = watch.PlainView(stream=out, every=600)
    try:
        step = {"k": "step", "stage": "plotting", "of": "Demo/jets/01_pdf", "name": "stats"}
        view.event({**step, "state": "started", "done": 0, "total": 492, "unit": "page", "t": 0.0})
        for second in range(0, 1501, 30):                 # a count every 30 s, no end
            clock[0] = 1000.0 + second
            view.event({**step, "state": "counted", "done": second // 3, "t": float(second)})
            view._tick()
        view.flush()
    finally:
        view.end()
    counts = [line for line in out.getvalue().splitlines() if "stats" in line and "/492" in line]
    assert len(counts) >= 2, out.getvalue()


def snapshot_of(done=8, failed=3, skipped=1, run_record="/w/records/Demo/jets/01_pdf") -> list[dict]:
    """A run started and a late watcher's snapshot of its ended points (the hub's records: ending events)."""
    states = ["done"] * done + ["failed"] * failed + ["skipped"] * skipped
    records = [{"k": "point", "state": state, "point": f"p{n:02d}", "index": n, "t": 100.0 + n,
                "started": None if state == "skipped" else 50.0 + n} for n, state in enumerate(states, start=1)]
    return [{"k": "run", "state": "started", "points": len(records) + 1, "record": run_record},
            {"k": "snapshot", "ended": records}]


def test_a_snapshot_is_one_ended_item_and_a_later_point_is_drawn_as_a_block():
    from runner.watch_reducer import State
    state = State()
    items = [item for event in snapshot_of() for item in state.apply(event)]
    items += state.apply({"k": "point", "state": "started", "point": "p13", "index": 13, "t": 200.0})
    items += state.apply({"k": "point", "state": "done", "point": "p13", "index": 13, "t": 260.0, "res": "results/p13"})
    kinds = [item[0] for item in items]
    assert kinds == ["title", "ended", "block"], kinds
    groups = items[1][1]
    assert [(word, len(names)) for word, _, names in groups] == [("complete", 1), ("done", 8), ("failed", 3)]
    assert groups[2][1] == "heimdall log Demo/jets/01_pdf/<point> says why"
    assert items[2][1].heading.startswith("── point 13/13: ")      # numbered after the ended ones


def test_a_live_view_counts_a_snapshots_points_in_its_summary():
    import io
    from rich.console import Console
    from runner.watch import LiveView
    from runner.watch_reducer import State
    view = object.__new__(LiveView)
    view.console = Console(width=100, height=24, file=io.StringIO())
    view.state, view.hint, view.frame = State(), KEYS_HINT, 0
    for event in snapshot_of():
        view.state.apply(event)
    out = io.StringIO()
    Console(width=100, height=24, file=out).print(view.render())
    assert out.getvalue().splitlines()[0] == "running 0 · done 9/13 · failed 3 · 0 ev/s"


@pytest.mark.parametrize("names, columns, width, rows", [
    ([f"p{n:02d}" for n in range(12)], 5, None, [5, 5, 2]),
    ([f"{n:02d}" + "x" * 18 for n in range(5)], 5, 40, None),
    ([f"{n:02d}" + "x" * 18 for n in range(5)], 5, 20, None),
    ([f"{n:02d}" + "x" * 18 for n in range(5)], 5, None, [5]),
])
def test_grid_puts_names_in_rows_and_cuts_them_to_the_width(names, columns, width, rows):
    from runner.watch_reducer import grid
    got = grid(names, columns, width)
    cells = [row[1:].split(" | ") for row in got]
    if rows is not None:
        assert [len(c) for c in cells] == rows and all(row.startswith(" ") for row in got)
        assert [c.strip() for row in cells for c in row] == names           # nothing cut, in the order given
    if width is not None:
        assert all(len(row) <= width for row in got), got
        assert all(c.strip().endswith("…") for row in cells for c in row)
        assert all(len(c) >= 8 for row in cells for c in row[:-1]) or len(cells[0]) == 1
    if width == 20:
        assert len(cells[0]) < 5                                          # the columns lowered


def test_a_runs_already_complete_points_are_one_grid_then_a_live_point_is_its_block():
    import io
    from runner.watch import PlainView
    out = io.StringIO()
    view = PlainView(stream=out)
    try:
        view.event({"k": "run", "state": "started", "points": 8, "record": "/w/records/Demo/jets/01_pdf"})
        for n in range(1, 8):
            view.event({"k": "point", "state": "skipped", "point": f"p{n}", "index": n})
        view.event({"k": "point", "state": "started", "point": "p8", "index": 8, "t": 100.0})
        view.event({"k": "point", "state": "done", "point": "p8", "index": 8, "t": 160.0, "res": "results/p8"})
        view.flush()
    finally:
        view.end()
    lines = out.getvalue().splitlines()
    at = lines.index("── 7 points complete (--rerun to run them again)")
    assert lines[at + 1] == " p1 | p2 | p3 | p4 | p5" and lines[at + 2] == " p6 | p7"
    assert lines[at + 4].startswith("── point 8/8: p8 ── ok after")


def test_a_live_view_prints_a_snapshots_grids_with_their_hints():
    import io
    from rich.console import Console
    from runner.watch import LiveView
    from runner.watch_reducer import State
    view = object.__new__(LiveView)
    view.console = Console(width=100, height=24, file=io.StringIO())
    view.state, view.hint, view.frame = State(), KEYS_HINT, 0
    said = []
    view.say = said.append
    for event in snapshot_of(skipped=0):
        for item in view.state.apply(event):
            view._show(item)
    assert "── 8 points done" in said and " p01 | p02 | p03 | p04 | p05" in said
    assert "── 3 points failed (heimdall log Demo/jets/01_pdf/<point> says why)" in said


def test_a_slow_writer_never_holds_the_bus(scratch):
    """K4: the Journal, the run log and the Recorder hear the bus through a Writer, a queue and a thread of their own,
    so a subscriber that takes 0.2 s an event leaves emit at once; close() drains, in order, then closes what it wraps."""
    import json
    import threading
    import time
    from runner.events import Bus, Journal, Writer
    heard, threads = [], set()

    class Slow:
        def event(self, event):
            threads.add(threading.current_thread().name)
            time.sleep(0.2)
            heard.append(event["n"])

        def close(self):
            return {"heard": len(heard)}

    class Broken:
        def event(self, event):
            raise OSError("disk full")

    bus, slow = Bus(), Writer(Slow(), "slow")
    journal = Writer(Journal(scratch / "status.jsonl"), "journal")
    broken = Writer(Broken())
    for each in (slow, journal, broken):
        bus.subscribe(each)
    began = time.monotonic()
    for n in range(10):
        bus.emit("p", "t", {"k": "say", "msg": "x" * 100_000, "n": n})       # 1 MB said
    assert time.monotonic() - began < 0.5                                   # not 10 × 0.2 s
    assert slow.close() == {"heard": 10} and heard == list(range(10))
    assert threads == {"heimdall-writer-slow"} and threading.current_thread().name not in threads
    journal.close()
    broken.close()
    lines = (scratch / "status.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["n"] for line in lines] == list(range(10))
    bus.emit("p", "t", {"k": "say", "msg": "late", "n": 10})              # after close: dropped
    assert heard == list(range(10))
