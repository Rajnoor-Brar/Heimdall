"""The chain's scopes (round 49, design 23 P2): `{ before = [...] }` as the chain's first entry and `{ after = [...] }`
as its last are the pre and post stages' tools, planned exactly as `pre`/`post` were; `[errand] before`/`after` for
every configuration; `pre`/`post` read as them until 2027-01-01, said once; a misplaced entry refused."""

from __future__ import annotations

import pytest

from runner import config, errors, paths, session_plan
from runner.errors import HeimdallError
from runner.request import RunRequest

ERRAND = '''[errand]
name = "scoped"
assignment = "Demo"
configuration = "one"
events = 10
threads = 1
{errand}

[cfgs.one]
serial = 1
points = "q"
{cfg}

[tools.make]
uses       = "exec"
executable = "/bin/true"
arguments  = ["{{partial:output}}"]
consumes   = ["q"]
output     = "x.txt"

[tools.fetch]
uses       = "exec"
executable = "/bin/true"
arguments  = ["{{partial:output}}"]
output     = "shared.txt"

[tools.merge]
uses       = "exec"
executable = "/bin/true"
input      = "x.txt"
arguments  = ["{{inputs}}", "{{partial:output}}"]
output     = "all.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}]
'''

NEW = 'chain = [{ before = ["fetch"] }, "make", { after = ["merge"] }]'
OLD = 'chain = ["make"]\npre = ["fetch"]\npost = ["merge"]'


@pytest.fixture
def work(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "Demo").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    monkeypatch.setattr(errors, "_SAID", set())
    paths.reset()
    yield root
    paths.reset()


def write(work, cfg: str, errand: str = "") -> str:
    path = work / "configs" / "Demo" / "scoped.toml"
    path.write_text(ERRAND.format(cfg=cfg, errand=errand), encoding="utf-8")
    return str(path)


def configuration(work, cfg: str, errand: str = ""):
    return config.load(write(work, cfg, errand)).pick(None)


def stages(work, cfg: str, errand: str = "") -> tuple:
    planned = session_plan.build_plans(RunRequest(config=write(work, cfg, errand)), None)
    return planned.pre.identity, planned.post.identity, [p.identity for p in planned.plans]


def test_the_chains_ends_are_the_pre_and_post_tools(work):
    conf = configuration(work, NEW)
    assert (conf.pre, conf.chain, conf.post) == ([["fetch"]], [["make"]], [["merge"]])


def test_both_spellings_plan_the_same_identities(work):
    assert stages(work, NEW) == stages(work, OLD)


def test_pre_and_post_are_read_and_said_once(work, capsys):
    conf = configuration(work, OLD)
    assert (conf.pre, conf.post) == ([["fetch"]], [["merge"]])
    configuration(work, OLD)
    said = capsys.readouterr().err
    assert said.count("pre = [...] is now before = [...]") == 1 and said.count("post = [...] is now after = [...]") == 1
    assert "until 2027-01-01" in said


def test_errand_before_and_after_reach_every_configuration_unless_its_chain_says(work):
    conf = configuration(work, 'chain = ["make"]', 'before = ["fetch"]\nafter = ["merge"]')
    assert (conf.pre, conf.post) == ([["fetch"]], [["merge"]])
    conf = configuration(work, 'chain = [{ before = ["make"] }, "make"]', 'before = ["fetch"]')
    assert conf.pre == [["make"]]
    conf = configuration(work, 'chain = ["make"]', 'pre = ["fetch"]')                        # the old name on [errand]
    assert conf.pre == [["fetch"]]


@pytest.mark.parametrize("cfg, match", [
    ('chain = ["make", { before = ["fetch"] }]', r"a \{ before = \[\.\.\.\] \} entry is the chain's first entry"),
    ('chain = [{ after = ["merge"] }, "make"]', r"a \{ after = \[\.\.\.\] \} entry is the chain's last entry"),
    ('chain = [{ before = ["fetch"], after = ["merge"] }, "make"]', "holds before = \\[...\\] or after = \\[...\\] alone"),
    ('chain = [{ before = [] }, "make"]', r"a list of them"),
    ('chain = [{ before = ["fetch"] }]', "the chain has no tools for its points"),
    ('chain = [{ before = ["fetch"] }, "make"]\nbefore = ["fetch"]', r"both before = \[\.\.\.\] and the chain's"),
    ('chain = ["make"]\npre = ["fetch"]\nbefore = ["fetch"]', "both pre and before"),
    ('chain = [{ before = ["nope"] }, "make"]', "'nope' is not a \\[tools.<name>\\] table"),
])
def test_a_misplaced_or_doubled_scope_is_refused(work, cfg, match):
    with pytest.raises(HeimdallError, match=match):
        configuration(work, cfg)


def test_stages_post_alone_without_after_tools_names_the_chains_last_entry(work):
    path = write(work, 'chain = ["make"]')
    request = RunRequest(config=path, stages="post")
    with pytest.raises(HeimdallError, match="has no post tools") as caught:
        session_plan.refusals(request, session_plan.build_plans(request, None))
    assert "{ after = " in caught.value.hint
