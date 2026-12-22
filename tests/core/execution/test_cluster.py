"""heimdall run --with slurm (V114): [slurm] in its layers, the Slurm scripts, the chain of submissions, --status and
--cancel, with stub sbatch, squeue, sacct and scancel on PATH; and heimdall run's --stages, which the jobs
are. Every test has a work dir of its own, with a custom tool that writes its config: no generator."""

from __future__ import annotations

import multiprocessing
import os
from pathlib import Path
from types import SimpleNamespace

import pytest


from core.execution import slurm as cluster
from core.primitives import fileio
from core.primitives import paths
from core.tools import planning as session_plan
from core.errand import sweep
from work_stub import RUN, STUB, TOOL, Work, run_toml  # noqa: F401  (today's helpers, kept there)
from core.tools.request import RunRequest
from core.primitives.errors import HeimdallError







@pytest.fixture
def work(scratch):
    return Work(scratch)


@pytest.fixture
def inside(work, monkeypatch):
    """The work dir as this process's, for the tests that call the runner directly."""
    for var, value in (("HEIMDALL_WORK", work.root), ("HEIMDALL_RECORDS", work.root / "records"), ("HEIMDALL_CACHE", work.root / "cache"), ("HEIMDALL_RESULTS", work.root / "results"),
                       ("HIMINBJORG", work.root.parent / "machine")):   # no machine.toml but the test's
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield work
    paths.reset()


def plans(name: str = "P/c", sets=()):
    return session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), None)


# ── [slurm] ───────────────────────────────────────────────────────────────────────────────────

def test_an_unknown_cluster_key_is_refused_with_its_nearest(work):
    work.config(cluster_lines='tme = "00:10:00"')
    done = work.heimdall("utils", "check", "P/c")
    said = done.stdout + done.stderr                                    # heimdall utils check reports on stdout
    assert done.returncode == 2 and "unknown key 'tme'" in said and "did you mean 'time'?" in said


def test_a_cluster_value_is_one_line_of_the_script():
    """V194: a newline in an #SBATCH value or a setup line would add a line of its own to the job script."""
    from core.errand.config_check import check_cluster
    from core.primitives.errors import HeimdallError
    check_cluster({"account": "lab", "setup": ["module load gcc/13", "export X=1\t# a tab is fine"]}, "[slurm]")
    for values in ({"account": "lab\nrm -rf ~"}, {"setup": ["ok", "x\r"]}, {"sbatch": ["--x=\x00"]}):
        with pytest.raises(HeimdallError, match="a control character"):
            check_cluster(values, "[slurm]")


def test_pre_and_finish_take_only_a_jobs_resources(work):
    work.config(cluster_lines='time = "00:10:00"\n[slurm.finish]\nsetup = []')
    done = work.heimdall("utils", "check", "P/c")
    assert done.returncode == 2 and "unknown key 'setup'" in done.stdout + done.stderr


def test_the_layers_lowest_first(inside):
    inside.heimdall_toml('[work]\nname = "t"\n[slurm]\naccount = "lab"\npartition = "short"\ntime = "00:05:00"\n')
    inside.config(cluster_lines='time = "00:10:00"\ncpus = 4', own='slurm = { partition = "long" }')
    merged = cluster.settings(plans(sets=['slurm.memory="2G"']).configuration)
    assert merged == {"account": "lab", "partition": "long", "time": "00:10:00", "cpus": 4, "memory": "2G"}


def test_the_machines_defaults_lie_under_the_work_dirs(inside):
    """Audit 3, phase 3.1: machine.toml's [slurm] is every work dir's on this machine; heimdall.toml's wins."""
    machine = Path(os.environ["HIMINBJORG"])
    machine.mkdir()
    (machine / "machine.toml").write_text('[slurm]\naccount = "site"\npartition = "all"\nsetup = ["module load x"]\n',
                                          encoding="utf-8")
    inside.heimdall_toml('[work]\nname = "t"\n[slurm]\npartition = "short"\ntime = "00:06:00"\n')
    inside.config(cluster_lines="cpus = 2")
    merged = cluster.settings(plans().configuration)
    assert merged == {"account": "site", "partition": "short", "setup": ["module load x"], "time": "00:06:00", "cpus": 2}
    (machine / "machine.toml").write_text('[slurm]\nacount = "site"\n', encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        cluster.settings(plans().configuration)
    assert "machine.toml" in str(caught.value.where)


def test_an_isolated_stacks_jobs_load_it_from_the_himinbjorg(inside, monkeypatch):
    monkeypatch.setenv("HEIMDALL_STACK", "kit")
    assert cluster.loader() == Path(os.environ["HIMINBJORG"]) / "stacks" / "kit" / "gjallarhorn.sh"
    monkeypatch.delenv("HEIMDALL_STACK")
    assert cluster.loader() == paths.heimdall_root() / "gjallarhorn.sh"


def test_a_time_limit_is_required_in_some_layer(inside):
    inside.config(cluster_lines='cpus = 2')
    with pytest.raises(HeimdallError, match="needs each job's time limit"):
        cluster.settings(plans().configuration)


def test_cluster_settings_are_in_no_identity(inside):
    first = [p.identity for p in plans().every]
    inside.config(cluster_lines='time = "09:00:00"\ncpus = 12\nmax_running = 1')
    assert [p.identity for p in plans().every] == first


# ── the scripts and the submission ──────────────────────────────────────────────────────────────

def test_a_jobs_partition_is_the_shortest_that_holds_its_time_and_a_given_one_wins(inside):
    """[slurm] partitions (V586): a site's table, set once; each job with no partition goes to the shortest that holds
    its own time (hpc's day stops at 1 day); a partition given in any layer wins; a time none holds is refused."""
    table = 'partitions = { day = "1-00:00:00", week = "7-00:00:00", infinite = "30-00:00:00" }'
    inside.heimdall_toml(f'[work]\nname = "t"\n[slurm]\n{table}\n')

    def options(job: str) -> list[str]:
        merged = cluster.settings(plans().configuration)
        return cluster.directives(cluster.job_settings(merged, job), name="j", log=Path("j.log"), cpus=1)

    inside.config(cluster_lines='time = "2-00:00:00"\n[slurm.finish]\ntime = "01:00:00"')
    assert "--partition=week" in options("foreman") and "--partition=day" in options("finish")
    inside.config(cluster_lines='time = "2-00:00:00"\npartition = "infinite"')
    assert "--partition=infinite" in options("foreman")
    inside.config(cluster_lines='time = "31-00:00:00"')
    with pytest.raises(HeimdallError, match="no partition holds time 31-00:00:00: the longest is infinite"):
        options("foreman")


# ── heimdall run --stages: what a job is ─────────────────────────────────────────────────────────────

def test_a_points_stage_runs_its_points_alone(work):
    done = work.heimdall("run", "P/c", "--points", "b", "--stages", "points", "--wait")
    assert done.returncode == 0, done.stdout + done.stderr
    base = work.root / "records" / "P" / "c" / RUN
    assert (work.root / "results" / "P" / "c" / RUN / "points" / "b" / "x.txt").exists()
    done = work.heimdall("run", "P/c", "--stages", "combine,post,plot", "--wait")
    assert done.returncode == 0, done.stdout + done.stderr
    assert (base / "points.json").exists() and not any((base / "points" / "a").glob("*"))  # no point ran


def test_the_points_need_their_pre_stage(work):
    work.config(pre=True)
    done = work.heimdall("run", "P/c", "--stages", "points", "--wait")
    assert done.returncode == 2 and "the pre stage is not complete" in done.stderr
    assert work.heimdall("run", "P/c", "--stages", "pre,points", "--wait").returncode == 0


@pytest.mark.parametrize("args,message", [(("--stages", "points,plots"), "'plots' is not a stage"),
                                          (("--stages", "post", "--restat"), "configuration 'three' has no post tools"),
                                          (("--stages", "post", "--redraw"), "configuration 'three' has no post tools")])
def test_stages_are_named_and_alone(work, args, message):
    done = work.heimdall("run", "P/c", *args, "--wait")
    assert done.returncode == 2 and message in done.stderr


def test_a_whole_point_name_picks_that_point_alone():
    points = [SimpleNamespace(name="a", index=1), SimpleNamespace(name="a_x", index=2), SimpleNamespace(name="b_a", index=3)]
    assert [p.index for p in sweep.select_points(None, None, points, "a")] == [1]
    assert [p.index for p in sweep.select_points(None, None, points, "x")] == [2]      # a tag as before


def _write_many(target: str, text: str) -> None:
    for _ in range(200):
        fileio.write_atomic(Path(target), text)


def test_writers_on_one_file_never_rename_each_others(scratch):
    target = scratch / "points.json"
    texts = [f"{n}" * 4000 for n in range(4)]
    workers = [multiprocessing.Process(target=_write_many, args=(str(target), t)) for t in texts]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert all(w.exitcode == 0 for w in workers)
    assert target.read_text(encoding="utf-8") in texts and not list(scratch.glob("*.tmp"))


def test_an_image_is_refused_unless_the_plan_is_made_inside_it(work):
    sif = work.root / "stack.sif"
    sif.write_text("an image", encoding="utf-8")
    work.heimdall_toml(f'[work]\nname = "t"\n[slurm]\nsetup = ["module load apptainer"]\nimage = "{sif}"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] image" in done.stderr and "plan in the image" in done.stderr, done.stderr


def _threads(work, value: str, quantity: tuple = ()) -> None:
    work.config()
    path = work.root / "configs" / "P" / "c.toml"
    text = path.read_text(encoding="utf-8").replace("threads = 1", f"threads = {value}")
    if quantity:
        text = text.replace('points = "q"', 'points = ["q", "threads"]') + "\n[quantities.threads]\npoints = [" + \
            ", ".join(f'{{ tag = "t{v}", value = {v} }}' for v in quantity) + "]\n"
    path.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("plan", [True, False])
def test_threads_zero_is_refused_at_plan_and_at_a_submission(work, plan):
    _threads(work, "0")
    done = work.heimdall("run", "--with", "slurm", "P/c", *(["--plan"] if plan else []))
    assert done.returncode == 2 and "threads = 0 means every core" in done.stderr
    assert work.heimdall("run", "P/c", "--plan").returncode == 0                  # heimdall run is unchanged


def test_threads_quantity_holding_zero_is_refused(work):
    _threads(work, "1", quantity=(0, 2))
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "threads = 0" in done.stderr, done.stdout + done.stderr


def test_threads_two_is_submitted(work):
    _threads(work, "2", quantity=(1, 2))
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stdout + done.stderr


# ── a look: --stages plot, or [errand] stages = ["plot"], alike ──────────────────────────────────────────────

# ── a submission configured, then accepted: its jobs execute the Run as configured ──────────────────────

# ── run --with slurm, [run] with, and the old names (round 46 P1.2, design 19 D10, D11) ───────────────────────────

def test_heimdall_cluster_is_refused_naming_run_with_slurm(work):
    done = work.heimdall("cluster", "P/c", "--plan")
    assert done.returncode == 2 and "heimdall cluster is heimdall run … --with slurm now" in done.stderr


def test_the_old_cluster_table_is_refused_naming_slurm(work):
    work.heimdall_toml('[work]\nname = "t"\n[cluster]\naccount = "lab"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[cluster] is now [slurm]" in done.stderr
    work.heimdall_toml('[work]\nname = "t"\n[slurm]\naccount = "lab"\n')
    (work.root / "configs" / "P" / "c.toml").write_text(run_toml(work.tool).replace("[slurm]", "[cluster]"), encoding="utf-8")
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[cluster] is now [slurm]" in done.stderr


@pytest.mark.parametrize("where", ["errand", "heimdall.toml"])
def test_scheduler_is_refused_naming_the_slurm_table(work, where):
    if where == "errand":
        work.config(cluster_lines='time = "00:10:00"\nscheduler = "slurm"')
    else:
        work.heimdall_toml('[work]\nname = "t"\n[slurm]\nscheduler = "slurm"\n')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] scheduler is gone" in done.stderr


def test_a_scripts_paths_are_real_so_a_node_without_the_login_nodes_links_finds_them(tmp_path, monkeypatch):
    """A node may mount only the real path (no /home/<user> link to it): Himinbjorg, the loader and each root
    variable are written resolved, as the work dir is."""
    real, link = tmp_path / "real", tmp_path / "link"
    (real / "machine" / "stacks" / "kit").mkdir(parents=True)
    (real / "records").mkdir()
    link.symlink_to(real)
    monkeypatch.setenv("HIMINBJORG", str(link / "machine"))
    monkeypatch.setenv("HEIMDALL_RECORDS", str(link / "records"))
    monkeypatch.setenv(cluster.STACK_VAR, "kit")
    monkeypatch.setattr(cluster, "work_root", lambda: real)
    text = cluster.script([], {}, ["heimdall", "run", "x"], title="t")
    assert f"export HIMINBJORG={real / 'machine'}\n" in text
    assert f"source {real / 'machine' / 'stacks' / 'kit' / 'gjallarhorn.sh'}\n" in text
    assert f"export HEIMDALL_RECORDS={real / 'records'}\n" in text and str(link) not in text
