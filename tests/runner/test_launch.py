"""A launch (design 29 P2.1): a local run's `launches/<stamp>/launch.json`, one a run; a run started inside a launch
joins it; an older Heimdall's `cluster/<stamp>/jobs.toml` read as it is."""

from __future__ import annotations

from runner import cluster, launch

from test_cluster import RUN, work  # noqa: F401  (work: the fixture)


def _run(work):  # noqa: F811
    return work.root / "records" / "P" / "c" / RUN


def test_a_local_run_begins_its_own_launch(work):  # noqa: F811
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    [folder] = launch.of_run(_run(work))
    made = launch.read(folder)
    assert folder.parent.name == "launches" and made["stamp"] == folder.name and made["format"] == launch.FORMAT
    assert made["scheduler"] == "local" and made["configuration"] == "three" and made["points"] == ["a"]
    assert made["phases"] == ["points"] and made["expected"] == {"points": {"local": 1}} and made["complete"] == []
    assert made["units"] == {"a": 10} and made["asks"] == {} and made["pid"] > 0
    assert cluster.submissions_of(_run(work)) == []                    # not a Slurm submission
    assert work.heimdall("run", "P/c", "--stages", "points", "--plain").returncode == 0
    second = launch.read(launch.of_run(_run(work))[-1])
    assert len(launch.of_run(_run(work))) == 2 and second["complete"] == ["a"] and second["points"] == ["b", "c"]


def test_a_run_inside_a_launch_joins_it(work):  # noqa: F811
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    [folder] = launch.of_run(_run(work))
    again = work.heimdall("run", "P/c", "--points", "b", "--stages", "points", "--plain", **{launch.VAR: str(folder)})
    assert again.returncode == 0 and launch.of_run(_run(work)) == [folder]


def test_an_older_submission_is_read_as_it_is(scratch):
    run = scratch / "R"
    old = run / launch.OLD_FOLDER / "20261206-120000"
    old.mkdir(parents=True)
    (old / launch.SLURM).write_text('stamp = "20261206-120000"\nconfiguration = "one"\npoints = ["a"]\njobs = { finish = "7" }\n',
                                    encoding="utf-8")
    new = launch.begin(run, {"scheduler": "slurm", "points": ["b"]}, run / launch.FOLDER / "20261207-120000")
    (new / launch.SLURM).write_text('jobs = { finish = "8" }\n', encoding="utf-8")
    plain = launch.begin(run, {"scheduler": "local"})
    assert launch.of_run(run) == [old, new, plain] and cluster.submissions_of(run) == [old, new]
    assert launch.recorded(old) == {"stamp": "20261206-120000", "configuration": "one", "points": ["a"], "jobs": {"finish": "7"}}
    assert launch.recorded(new)["jobs"] == {"finish": "8"} and launch.recorded(new)["points"] == ["b"]
    launch.note(new, asks={"stop": True})
    assert launch.read(new)["asks"] == {"stop": True} and launch.read(new)["points"] == ["b"]
    assert not (old / launch.LAUNCH).exists()                         # never rewritten


def test_runs_watch_names_one_point(work):  # noqa: F811
    """`heimdall runs -w <A>/<E>/<R>/<point>` (design 29 P3.2): that point, from its records."""
    assert work.heimdall("run", "P/c", "--points", "a", "--stages", "points", "--plain").returncode == 0
    done = work.heimdall("runs", "-w", f"P/c/{RUN}/a")
    assert done.returncode == 0 and done.stdout.strip() == "a is not running; its last attempt: ok", done.stdout + done.stderr
