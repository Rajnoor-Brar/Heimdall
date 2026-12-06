"""Sites driven from this client (design 19 P4, round 46 P11): machine.toml's [sites], profiles tried in order and the
one that answered kept, the twin made and sent to (its manifest refusing a send after an edit there), `run --on`,
`runs` reading the twin once, `retrieve` (the inbox first), `<site>:A/E/R` read in place, `unify`. The site is this
machine: a fake `ssh` runs its command here with the site's own $HOME, registry and Himinbjorg, under the test's
scratch; rsync is the real one, through that ssh."""

from __future__ import annotations

import json
import os
import shutil
import time
import tomllib
from pathlib import Path

import pytest

from test_cluster import RUN, Work

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync")

#: ssh as a site answers it: its options skipped, a host of $SITE_DOWN timing out, the command run by bash in the
#: site's home with the site's environment (no HEIMDALL_* root of the client's); a command
#: holding $SITE_DROP ends as a dropped master does.
SSH = '''#!/usr/bin/env python3
import os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["STUBLOG"], "a") as log:
    log.write("ssh " + " ".join(args) + "\\n")
i = 0
while args[i].startswith("-"):
    i += 2 if args[i] in ("-o", "-p", "-i", "-l") else 1
host, rest = args[i], args[i + 1:]
if host in os.environ.get("SITE_DOWN", "").split():
    print(f"ssh: connect to host {host} port 22: Connection timed out", file=sys.stderr)
    sys.exit(255)
if os.environ.get("SITE_DROP") and os.environ["SITE_DROP"] in " ".join(rest):     # the master gone mid-command
    sys.exit(255)
home = os.environ["SITE_HOME"]
env = {k: v for k, v in os.environ.items() if k not in ("HEIMDALL_WORK", "HEIMDALL_RECORDS", "HEIMDALL_RESULTS",
       "HEIMDALL_CACHE", "HEIMDALL_REPORTS", "HEIMDALL_CONFIGS")}
env.update(HOME=home, HEIMDALL_RUNS=home + "/runs", HIMINBJORG=home + "/Himinbjorg", HEIMDALL_MACHINE=home + "/Himinbjorg",
           HEIMDALL_WORKDIRS=home + "/workdirs.toml")
sys.exit(subprocess.run(["bash", "-c", " ".join(rest)], cwd=home, env=env).returncode)
'''


class Client(Work):
    """test_cluster's work dir, its twin on the site `hpc` at ~/work/t, this machine's [sites.hpc] with two profiles."""

    def __init__(self, root: Path):
        super().__init__(root)
        self.heimdall_toml('[work]\nname = "t"\n\n[sites.hpc]\nwork = "~/work/t"\n')
        self.machine, self.home = root / "machine", root / "site"
        self.machine.mkdir()
        (self.home / "Himinbjorg").mkdir(parents=True)
        from support import HEIMDALL
        (self.machine / "machine.toml").write_text(
            f'[sites.hpc]\nssh = ["hpc", "hpc-ts"]\nroute = "image"\nheimdall = "{HEIMDALL}"\n', encoding="utf-8")
        (root / "bin" / "ssh").write_text(SSH, encoding="utf-8")
        (root / "bin" / "ssh").chmod(0o755)
        self.env.update(HIMINBJORG=str(self.machine), HEIMDALL_MACHINE=str(self.machine), SITE_HOME=str(self.home),
                        HEIMDALL_RUNS=str(root / "runs"))

    @property
    def twin(self) -> Path:
        return self.home / "work" / "t"

    def kept(self) -> str:
        return tomllib.loads((self.machine / "sites" / "hpc.toml").read_text(encoding="utf-8"))["profile"]


@pytest.fixture
def client(scratch):
    return Client(scratch)


def ran(client: Client, *args: str, code: int = 0, **env):
    done = client.heimdall(*args, **env)
    assert done.returncode == code, done.stdout + done.stderr
    return done


def test_connect_the_first_profile_that_answers_is_kept_and_utils_sites_says_each(client):
    ran(client, "site", "init", "hpc", SITE_DOWN="hpc")
    assert client.kept() == "hpc-ts"
    said = ran(client, "utils", "sites", "hpc", SITE_DOWN="hpc", code=0).stdout
    assert "hpc: no answer (ssh: connect to host hpc port 22" in said and "hpc-ts: answers in" in said and "in use" in said
    failed = ran(client, "site", "send", "hpc", SITE_DOWN="hpc hpc-ts", code=2).stderr
    assert "the site hpc answers on no profile" in failed and "hpc-ts: ssh: connect" in failed
    ran(client, "site", "send", "hpc", "--via", "hpc")
    assert client.kept() == "hpc"


def test_connect_a_twin_that_names_another_work_dir_is_refused(client):
    ran(client, "site", "init", "hpc")
    (client.twin / "heimdall.toml").write_text('[work]\nname = "other"\n', encoding="utf-8")
    said = ran(client, "site", "send", "hpc", code=2).stderr
    assert "is not this work dir's twin (its heimdall.toml names 'other')" in said
    assert "is another work dir ('other')" in ran(client, "site", "init", "hpc", code=2).stderr


def test_init_makes_the_twin_and_sends_the_inputs_with_a_manifest(client):
    (client.root / "modules").mkdir()
    (client.root / "modules" / "m.txt").write_text("m\n", encoding="utf-8")
    said = ran(client, "site", "init", "hpc").stdout
    assert "twin ready: hpc:~/work/t" in said
    assert (client.twin / "configs" / "P" / "c.toml").is_file() and (client.twin / "modules" / "m.txt").is_file()
    manifest = tomllib.loads((client.twin / ".heimdall" / "sent.toml").read_text(encoding="utf-8"))
    assert manifest["work"] == str(client.root) and "configs/P/c.toml" in manifest["files"] and "heimdall.toml" in manifest["files"]


def test_init_refuses_a_folder_that_holds_files(client):
    client.twin.mkdir(parents=True)
    (client.twin / "notes.txt").write_text("x\n", encoding="utf-8")
    assert "holds files and is no work dir" in ran(client, "site", "init", "hpc", code=2).stderr


def test_send_an_edit_on_the_twin_refuses_it_and_overwrite_sends_anyway(client):
    ran(client, "site", "init", "hpc")
    (client.twin / "configs" / "P" / "c.toml").write_text("# edited there\n", encoding="utf-8")
    said = ran(client, "site", "send", "hpc", code=2).stderr
    assert "1 file(s) changed on hpc's twin since the last send: configs/P/c.toml" in said and "--overwrite" in said
    ran(client, "site", "send", "hpc", "--overwrite")
    assert (client.twin / "configs" / "P" / "c.toml").read_text() == (client.root / "configs" / "P" / "c.toml").read_text()


def test_send_from_a_second_client_is_allowed_and_said(client):
    ran(client, "site", "init", "hpc")
    sent = client.twin / ".heimdall" / "sent.toml"
    sent.write_text(sent.read_text(encoding="utf-8").replace(f'work = "{client.root}"', 'work = "/elsewhere/t"'), encoding="utf-8")
    assert "note: last sent from" in ran(client, "site", "send", "hpc").stdout


def wait_complete(folder: Path, seconds: float = 120) -> None:
    end = time.monotonic() + seconds
    while not list(folder.glob("points/*/.complete")):
        assert time.monotonic() < end, f"no point completed in {folder}"
        time.sleep(0.5)


def test_run_on_a_site_runs_in_the_twin_and_runs_reads_it_back(client):
    ran(client, "site", "init", "hpc")
    said = ran(client, "run", "P/c", "--on", "hpc").stdout
    assert "on hpc: its run " in said
    wait_complete(client.twin / "records" / "P" / "c" / RUN)
    (entry,) = [json.loads(p.read_text()) for p in (client.root.parent / "runs").glob("*.json")]
    assert entry["kind"] == "site" and entry["site"] == "hpc" and entry["twin"] == "~/work/t" and entry["twin_id"]
    assert "--detach" in entry["argv"] and "--on" not in entry["argv"]
    end = time.monotonic() + 60
    while True:
        rows = json.loads(ran(client, "runs", "--json", "--month").stdout)
        if rows[0]["state"] == "done" or time.monotonic() > end:
            break
        time.sleep(1)
    assert rows[0]["kind"] == "site" and rows[0]["state"] == "done", rows


def test_run_a_submission_on_a_site_names_the_twins_entry(client):
    ran(client, "site", "init", "hpc")
    said = ran(client, "run", "P/c", "--on", "hpc", "--with", "slurm").stdout
    assert "workers" in said and "on hpc: its run " in said
    (there,) = [json.loads(p.read_text()) for p in (client.home / "runs").glob("*.json")]
    (here,) = [json.loads(p.read_text()) for p in (client.root.parent / "runs").glob("*.json")]
    assert there["kind"] == "cluster" and here["twin_id"] == there["id"] and "--detach" not in here["argv"]


def test_run_a_plan_on_a_site_writes_no_entry_here(client):
    ran(client, "site", "init", "hpc")
    assert "(to run; library" in ran(client, "run", "P/c", "--on", "hpc", "--plan").stdout
    assert not list((client.root.parent / "runs").glob("*.json"))


def test_run_via_and_overwrite_go_with_on(client):
    assert "--via goes with --on" in ran(client, "run", "P/c", "--via", "hpc", code=2).stderr


def fetched_run(client: Client) -> Path:
    ran(client, "site", "init", "hpc")
    ran(client, "run", "P/c", "--on", "hpc")
    wait_complete(client.twin / "records" / "P" / "c" / RUN)
    time.sleep(2)                                                    # the detached run's own end
    return client.root / "sites" / "hpc"


def test_retrieve_fetches_a_run_without_logs_and_says_its_size(client):
    snapshot = fetched_run(client)
    assert " GB" in ran(client, "retrieve", "hpc", "P/c", "--plan").stdout and not snapshot.exists()
    said = ran(client, "retrieve", "hpc", "P/c").stdout
    assert f"fetched into {snapshot}" in said
    assert list((snapshot / "records" / "P" / "c" / RUN).glob("points/*/.complete"))
    assert not (snapshot / "records" / "P" / "c" / RUN / "logs").exists()
    note = tomllib.loads((snapshot / "sync.toml").read_text(encoding="utf-8"))
    assert note["site"] == "hpc" and note["fetched"] == ["P/c"]


def test_retrieve_a_site_run_is_read_in_place(client, monkeypatch):
    from runner import paths, site
    from types import SimpleNamespace
    fetched_run(client)
    ran(client, "retrieve", "hpc", "P/c")
    for var in ("HEIMDALL_WORK", "HEIMDALL_RECORDS", "HEIMDALL_RESULTS", "HEIMDALL_REPORTS"):    # read_in_place sets three
        monkeypatch.setenv(var, str(client.root))
    paths.reset()
    args = SimpleNamespace(config=f"hpc:P/c/{RUN}", runs=["hpc:P/c/x", "plain"], other=None)
    site.read_in_place(args)
    assert args.config == f"P/c/{RUN}" and args.runs == ["P/c/x", "plain"]
    assert paths.records_root() == client.root / "sites" / "hpc" / "records"
    paths.reset()


def test_unify_copies_the_run_under_the_next_number_or_as_named(client):
    fetched_run(client)
    ran(client, "retrieve", "hpc", "P/c")
    (client.root / "records" / "P" / "c" / RUN).mkdir(parents=True)              # this client's own 01
    (client.root / "records" / "P" / "c" / RUN / "x").write_text("", encoding="utf-8")
    said = ran(client, "unify", "hpc", f"P/c/{RUN}").stdout
    new = RUN.replace("01", "02")
    assert f"as P/c/{new}" in said
    unified = tomllib.loads((client.root / "records" / "P" / "c" / new / "unified.toml").read_text(encoding="utf-8"))
    assert unified["unified_from"] == f"hpc:P/c/{RUN}"
    assert list((client.root / "records" / "P" / "c" / new).glob("points/*/.complete"))
    assert "already holds a Run" in ran(client, "unify", "hpc", f"P/c/{RUN}", "--as", f"P/c/{new}", code=2).stderr
    ran(client, "unify", "hpc", f"P/c/{RUN}", "--as", "P/c/07_three")
    assert (client.root / "records" / "P" / "c" / "07_three" / "unified.toml").is_file()


def test_unify_refuses_a_run_never_fetched(client):
    assert "is no fetched Run" in ran(client, "unify", "hpc", "P/c/09_x", code=2).stderr


def test_inbox_retrieve_takes_a_pushed_run_when_the_site_is_not_reached(client):
    pushed = client.machine / "inbox" / "hpc" / "t"
    record = pushed / "records" / "P" / "c" / RUN
    (record / "points" / "a").mkdir(parents=True)
    (record / "points" / "a" / ".complete").write_text("id\n", encoding="utf-8")
    (pushed / "results" / "P" / "c" / RUN).mkdir(parents=True)
    (record / "sync.toml").write_text(f'site = "hpc"\nwork = "t"\nrun = "P/c/{RUN}"\ntime = "2026-12-06T10:00:00+00:00"\n'
                                      'heimdall = "abc"\n', encoding="utf-8")
    said = ran(client, "retrieve", "hpc", "P/c", SITE_DOWN="hpc hpc-ts").stdout
    assert f"from the inbox: hpc:P/c/{RUN}" in said and "the inbox's Runs alone" in said
    assert (client.root / "sites" / "hpc" / "records" / "P" / "c" / RUN / "points" / "a" / ".complete").is_file()
    again = ran(client, "retrieve", "hpc", "P/c", SITE_DOWN="hpc hpc-ts", code=2).stderr      # nothing newer: the site needed
    assert "answers on no profile" in again
    assert os.environ.get("SITE_DOWN") is None


def test_views_site_do_runs_a_command_in_the_twin_and_a_drop_says_how_to_reconnect(client):
    ran(client, "site", "init", "hpc")
    said = ran(client, "site", "do", "hpc", "--", "u-env", "where").stdout
    assert str(client.twin) in said
    dropped = ran(client, "site", "do", "hpc", "--", "runs", "-w", code=255, SITE_DROP="runs -w").stderr
    assert "the connection to hpc dropped; again: heimdall site do hpc -- runs -w" in dropped
    assert "site init takes no command" in ran(client, "site", "init", "hpc", "x", code=2).stderr
