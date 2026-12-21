"""A work dir's sources and its git repository (phase 5.2 and 5.3): datasets.toml, `heimdall utils setup
--refresh`, and a work dir made in a git repository."""

from __future__ import annotations

import hashlib
import json
import subprocess

import pytest

from core.tools import record
from core.offices import setup
from core.primitives.errors import HeimdallError


@pytest.fixture
def quiet():
    lines: list[str] = []
    return lines.append, lines


@pytest.fixture
def git_identity(monkeypatch):
    for var, value in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@t"), ("GIT_COMMITTER_NAME", "t"),
                       ("GIT_COMMITTER_EMAIL", "t@t")):
        monkeypatch.setenv(var, value)


def git(where, *args) -> str:
    return subprocess.run(["git", *args], cwd=where, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def fresh_repo(where):
    """A hosting site's new repository, cloned: README.md, LICENSE and a .gitignore, committed."""
    where.mkdir(parents=True)
    git(where, "init", "-q")
    (where / "README.md").write_text("# My study\n\nWhat it is about.\n", encoding="utf-8")
    (where / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (where / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
    git(where, "add", "-A")
    git(where, "commit", "-q", "-m", "Initial commit")
    return where


def test_a_fresh_git_init_needs_no_adopt(scratch, quiet):
    target = scratch / "w"
    target.mkdir()
    git(target, "init", "-q")
    setup.setup(target, assignment="P", out=quiet[0])
    assert (target / "heimdall.toml").is_file() and (target / ".git").is_dir()
    assert git(target, "rev-parse", "--verify", "-q", "HEAD") == ""                 # .git untouched: no commit


def test_a_hosting_sites_repo_keeps_its_files_and_commits_only_what_was_added(scratch, quiet, git_identity):
    target = fresh_repo(scratch / "study")
    (target / "README.md").write_text("# My study\n\nWhat it is about, and more.\n", encoding="utf-8")
    git(target, "add", "README.md")                                                 # staged by the user
    added = setup.setup(target, assignment="P", git="yes", out=quiet[0])
    assert (target / "README.md").read_text(encoding="utf-8") == "# My study\n\nWhat it is about, and more.\n"
    assert (target / "LICENSE").read_text(encoding="utf-8") == "MIT\n"
    assert setup.GUIDE in added and "A Heimdall work dir" in (target / setup.GUIDE).read_text(encoding="utf-8")
    ignore = (target / ".gitignore").read_text(encoding="utf-8")
    assert ignore.startswith("*.pyc\n") and setup.BLOCK in ignore and "records/" in ignore and "logs/" not in ignore
    assert git(target, "log", "--format=%s").splitlines()[0].startswith("heimdall utils setup: the work dir study")
    assert len(git(target, "log", "--format=%s").splitlines()) == 2
    committed = git(target, "show", "--name-only", "--format=", "HEAD").split()
    assert "heimdall.toml" in committed and ".gitignore" in committed and "README.md" not in committed
    assert "M  README.md" in git(target, "status", "--short")                     # still staged
    assert any(line.startswith("merged .gitignore:") for line in quiet[1])
    assert any(line.startswith("kept README.md") for line in quiet[1])


def test_a_repository_that_ignores_a_work_dirs_file_tracks_it(scratch, quiet, git_identity):
    """GitHub's C++ .gitignore ignores `Makefile`, which a work dir needs: heimdall utils setup un-ignores what it
    wrote, in its marked block, and the commit takes it."""
    target = fresh_repo(scratch / "cpp")
    (target / ".gitignore").write_text("*.o\nMakefile\n.vscode/\n", encoding="utf-8")
    git(target, "commit", "-qam", "a C++ template")
    setup.setup(target, git="yes", out=quiet[0])
    committed = git(target, "show", "--name-only", "--format=", "HEAD").split()
    assert "Makefile" in committed and ".vscode/settings.json" in committed
    ignore = (target / ".gitignore").read_text(encoding="utf-8")
    assert "!/Makefile" in ignore and "!/.vscode/" in ignore and ignore.startswith("*.o\nMakefile\n")
    assert any("un-ignored" in line for line in quiet[1])
    assert setup.refresh(target, yes=True, out=quiet[0]) == 0 and "!/Makefile" in (target / ".gitignore").read_text(encoding="utf-8")


def test_inside_a_larger_repo_no_nested_git(scratch, quiet, git_identity):
    outer = fresh_repo(scratch / "big")
    setup.setup(outer / "analysis", git="yes", out=quiet[0])
    assert not (outer / "analysis" / ".git").exists()
    assert "analysis/heimdall.toml" in git(outer, "show", "--name-only", "--format=", "HEAD").split()
    state = record.git_state(outer / "analysis")
    assert state["subfolder"] == "analysis" and state["revision"] == git(outer, "rev-parse", "HEAD")
    setup.setup(outer / "own", git="new", out=quiet[0])
    assert (outer / "own" / ".git").is_dir()


def test_an_unborn_repository_is_recorded_as_one(scratch):
    target = scratch / "u"
    target.mkdir()
    git(target, "init", "-q")
    assert record.git_state(target) == {"revision": "", "dirty": False, "unborn": True}
    assert record.git_state(scratch / "nowhere-at-all") == {}


def test_next_steps_say_git_add_when_not_committed(scratch, quiet):
    target = fresh_repo(scratch / "r")
    added = setup.setup(target, assignment="P", out=quiet[0])
    lines = setup.next_steps(target, added, "P", None)
    assert "  heimdall utils check P/p" in lines and any(l.startswith("  git add -- ") for l in lines)


def test_datasets_are_fetched_from_the_manifest_and_checked(scratch, quiet):
    source = scratch / "remote.yoda"
    source.write_text("BEGIN YODA\n", encoding="utf-8")
    good = hashlib.sha256(source.read_bytes()).hexdigest()
    target = scratch / "w"
    setup.setup(target, out=quiet[0])
    (target / "datasets.toml").write_text(f'[files."zeus/2012.yoda"]\nurl = "{source.as_uri()}"\nsha256 = "{good}"\n',
                                          encoding="utf-8")
    setup.setup(target, out=quiet[0])                                             # heimdall utils setup . in a clone
    assert (target / "datasets" / "zeus" / "2012.yoda").read_text(encoding="utf-8") == "BEGIN YODA\n"
    assert "/zeus/2012.yoda" in (target / "datasets" / ".gitignore").read_text(encoding="utf-8")
    assert any(l.startswith("fetched datasets/zeus/2012.yoda") for l in quiet[1])
    (target / "datasets.toml").write_text(f'[files."b.yoda"]\nurl = "{source.as_uri()}"\nsha256 = "{"0" * 64}"\n',
                                          encoding="utf-8")
    with pytest.raises(HeimdallError, match="arrived with another sha256"):
        setup.fetch_datasets(target)
    assert not (target / "datasets" / "b.yoda").exists()


def test_refresh_brings_the_framework_files_up_to_date_and_leaves_the_users(scratch, quiet):
    target = scratch / "w"
    setup.setup(target, out=quiet[0])
    (target / "Makefile").write_text("old\n", encoding="utf-8")
    (target / "configs" / "mine.txt").write_text("mine\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match="differ from today's template"):
        setup.refresh(target, out=quiet[0])
    assert setup.refresh(target, yes=True, out=quiet[0]) == 1
    assert "include" in (target / "Makefile").read_text(encoding="utf-8")
    assert (target / "configs" / "mine.txt").read_text(encoding="utf-8") == "mine\n"
    assert setup.refresh(target, yes=True, out=quiet[0]) == 0                      # today's: nothing to do


def test_an_example_is_a_working_project(scratch, quiet):
    """7.2: `heimdall utils setup --example jets` copies the guide's Demo project into the reader's work dir,
    and the next commands take it to a page."""
    target = scratch / "study"
    added = setup.setup(target, example="jets", out=quiet[0])
    assert (target / "configs" / "Demo" / "jets.toml").is_file() and (target / "modules" / "Demo" / "Rivet" / "photo_eic.cc").is_file()
    assert "configs/Demo/ep.cmnd" in added and any(a.startswith("datasets/") for a in added)
    lines = setup.next_steps(target, added, None, None, example="jets")
    assert "  heimdall utils check Demo/jets" in lines and any(l.startswith("  heimdall run Demo/jets single") for l in lines)
    (target / "configs" / "Demo" / "jets.toml").write_text("mine\n", encoding="utf-8")
    setup.setup(target, example="jets", out=quiet[0])                               # again: never over a file
    assert (target / "configs" / "Demo" / "jets.toml").read_text(encoding="utf-8") == "mine\n"
    with pytest.raises(HeimdallError, match="no example 'jest'") as caught:
        setup.setup(target, example="jest", out=quiet[0])
    assert "jets" in caught.value.hint
