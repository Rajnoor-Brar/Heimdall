"""`heimdall migrate` (V79): run TOMLs and cards rewritten in today's forms, by line, comments kept."""

from __future__ import annotations

import argparse
import tomllib

import pytest

from runner import cli, config, migrate, tools
from runner.errors import HeimdallError

OLD = """\
[errand]
name        = "sw"
assignment  = "Demo"
event_count = 1
sweep_runs  = true                 # every configuration but c

[errand.a]
tools  = ["jets"]
sweeps = ["cut"]

[errand.c]
swept  = false
tools  = ["jets"]
sweeps = ["cut"]

[tools.jets]
tool       = "custom"
consumes   = ["cut"]
executable = "python3"             # the interpreter

[quantities.cut]
values = [4.0, 5.0]
labels = ["E_{T} > 4 GeV",
          "E_{T} > 5 GeV"]         # thresholds

[plot]
title = "#sqrt{s} = 318 GeV"
"""


def test_long_arrays_wrap_under_their_bracket():
    text = migrate._wrapped("labels = ", "[" + ", ".join(f'"label number {n}"' for n in range(8)) + "]", "", width=60)
    lines = text.splitlines()
    assert len(lines) > 1 and all(len(l) <= 60 for l in lines) and lines[1].startswith(" " * len("labels = ["))


def test_a_card_loses_the_lines_the_runner_sets():
    folder = tools.folders()["pythia"]
    card = "! a comment\nMain:numberOfEvents = 100\nPDF:pSet = 13\nRandom:seed = 0   ! time\n"
    assert migrate.card_text(card, folder) == "! a comment\nPDF:pSet = 13\n"


TITLES_OLD = """\
[errand]
name = "t"
assignment = "Demo"
configuration = "one"

[errand.cfgs.one]
title = "the Run's header"     # a configuration's own: left

[plot]
title       = "#sqrt{s} = 318 GeV"   # every page
title_right = "Pythia 8"
sets = [
  { name = "lo", pages = "none", title_left = "LO" },
]

[plot.figures]
d01 = { objects = ["d01-*"], title = "own", y_range = [0, 1] }
d02.title = "dotted"

[plot.figures.d04]
objects = ["d04-*"]
title = \'\'\'k_T
title = in a string\'\'\'

[[report.section]]
title = "Standings"
plot = { title = "a section's pages" }
"""


def test_the_old_titles_set_list_and_set_table_both_move():
    sets = tomllib.loads(migrate.titles_text('[plot]\nsets = [{ name = "a", title = "A" }]\n'))["plot"]["sets"]
    named = tomllib.loads(migrate.titles_text('[plot.sets.hi]\ntitle_left = "HI"\n'))["plot"]["sets"]
    assert sets == [{"name": "a", "titles": {"top_center": "A"}}] and named == {"hi": {"titles": {"top_left": "HI"}}}


def test_a_level_with_both_a_title_and_titles_is_refused_by_migrate(scratch):
    """Both cannot be written: migrate names the level and the line, the user moves it."""
    with pytest.raises(HeimdallError, match=r"\[plot.figures.f\] has both a title key and a titles table") as error:
        migrate.titles_text('[plot.figures.f]\nobjects = ["d01-*"]\ntitle = "a"\ntitles = { top_left = "b" }\n')
    assert error.value.where == "line 3" and "titles.top_center" in error.value.hint


FIGURES = """\
[errand]
name    = "fig"
configuration = "a"
event_count = 1
assignment = "Demo"

[errand.a]
tools  = ["jets"]
sweeps = []

[tools.jets]
tool       = "custom"
executable = "path:python3"

[plot]
ratio = true

[plot.object."d04-*"]              # the tails
normalise = "area"

[plot.object."/photo_eic/d0[5-6]*".style]
legend.position = "top-left"

[plot.overlay.eta]
objects = ["d02-x01-y01", "d11-x01-y01"]
ratio   = true
ratio.range  = [0.8, 1.1]
ratio.limits = [0.8, 1.1]
"""


@pytest.mark.parametrize(("old", "new"), [
    ('backend = "yoda"', 'backend = "mpl"'),
    ('backend     = ["root", "yoda"]   # both trees', 'backend     = ["root", "mpl"]   # both trees'),
    ('backend = "both"', 'backend = ["root", "mpl"]'),
    ('backend = ["yoda", "root", "mpl"]', 'backend = ["mpl", "root"]'),         # what it then names twice goes
    ('backend = "mpl"', 'backend = "mpl"'),
    ('backend = ["root", "mpl"]', 'backend = ["root", "mpl"]'),
])
def test_retired_plot_backends_become_mpl(old, new):
    """The yoda backend is retired: "yoda" is "mpl", "both" is root and mpl; layout and comment stay, and only [plot]'s key."""
    text = f'[errand]\nname = "x"\n\n[plot]\nformats = ["png"]\n{old}\n\n[tools.b]\nbackend = "yoda"\n'
    made = migrate.backend_text(text)
    assert made == text.replace(old, new, 1)                                # the other table's key is not [plot]'s
    assert migrate.backend_text(made) == made                                   # idempotent


def test_run_defaults_move_into_run():
    """V99: its keys after [errand]'s own, its value where both set one (it was the nearer layer)."""
    text = '[errand]\nname = "x"\nthreads = 4      # all\n\n[errand.defaults]\nthreads = 8\ntools = ["a"]   # every one\n\n[errand.cfgs.a]\nsweeps = []\n'
    new = migrate.defaults_text(text)
    assert new == '[errand]\nname = "x"\nthreads = 8\ntools = ["a"]   # every one\n\n[errand.cfgs.a]\nsweeps = []\n'
    assert migrate.defaults_text(new) == new


def test_master_becomes_config(scratch):
    """V93: the table and its two keys renamed, by line; the file then reads."""
    common = scratch / "common.toml"
    common.write_text('[static]\nenergies = "27x920"\n', encoding="utf-8")
    text = OLD.replace("[errand]\n", f'[master]                           # how the file is read\ninclude     = ["{common}"]\n\n[errand]\n', 1)
    new = migrate.config_text(text)
    assert new.startswith(f'[config]                           # how the file is read\nimport     = ["{common}"]\n')
    assert migrate.config_text(new) == new


def test_the_apps_become_the_himinbjorgs():
    """Audit 3, phase 3.1: the compiled apps left the checkout; High-Energy's {repo} paths go straight there."""
    text = ('exe = "{heimdall}/framework/Apps/App_Pythia.exe"\nrpo = "{repo}/build/Herwig/HerwigDefaults.rpo"\n'
            'kit = "{repo}/utils/Kit.hh"\ncard = "{repo}/configs/a.cmnd"\n')
    new = migrate.placeholder_text(text)
    assert new == ('exe = "{apps}/App_Pythia.exe"\nrpo = "{apps}/Herwig/HerwigDefaults.rpo"\n'
                   'kit = "{heimdall}/src/Kit.hh"\ncard = "{work}/configs/a.cmnd"\n')
    assert migrate.placeholder_text(new) == new


def test_exports_become_generate_cards_and_custom_becomes_exec():
    """Audit 3, phase 4.2: the keys move to the configurations whose chain runs the asking table (all of
    them: [errand]); {std:<key>} names the context file's value; tool = "custom" is "exec"."""
    text = ('[errand]\nname = "x"\n\n[errand.cfgs.a]\ntools = ["probe"]\n\n[errand.cfgs.b]\ntools = [["pythia", "rivet"]]\n\n'
            '[tools.probe]\ntool = "custom"\nexecutable = "x"\narguments = ["{std:herwig_run}"]\npythia_cmnd = true\n'
            'herwig_run = true\n\n[tools.pythia]\ntool = "pythia"\n\n[tools.rivet]\ntool = "rivet"\n\n'
            '[tools.herwig]\ntool = "herwig"\n')
    new = migrate.exports_text(migrate.formerly_text(text))
    data = tomllib.loads(new)
    assert data["tools"]["probe"]["tool"] == "exec" and "pythia_cmnd" not in data["tools"]["probe"]
    assert data["tools"]["probe"]["arguments"] == ["{context:herwig.run}"]
    assert data["errand"]["cfgs"]["a"]["generate_cards"] == ["pythia", "herwig:run"]
    assert "generate_cards" not in data["errand"]["cfgs"]["b"] and "generate_cards" not in data["errand"]
    assert migrate.exports_text(new) == new
    every = text.replace('tools = [["pythia", "rivet"]]', 'tools = ["probe"]')
    assert tomllib.loads(migrate.exports_text(every))["errand"]["generate_cards"] == ["pythia", "herwig:run"]


ERRAND_OLD = """\
# study.toml — the configuration named in [run] (a), a [run.cfgs.<cfg>] each; `--set run.threads=2` for less
[config]
import = [{ from = "common", only = ["quantities", "run.cfgs.b", "run.cfgs.c"] }]
drop   = ["run.cfgs.c"]

[run]
name          = "s"
project       = "P"
configuration = "a"
event_count   = 1

[run.cfgs.a]                  # the first
tools = ["x"]

# [run.cfgs.later]
# tools = ["x"]

[tools.x]
tool       = "exec"
executable = "path:true"

[report]
title = "{project} · {run} · {configuration}"
"""
COMMON_OLD = """\
[run]
name    = "common"
project = "P"

[run.cfgs.b]
tools = ["x"]

[run.cfgs.c]
tools = ["x"]

[quantities.q]
values = [1]
"""
DOCUMENT_OLD = """\
# A run's plot document
[source]
config = "P/study"
configuration = "a"
run = "s"
project = "P"
folder = "P/s/01_a"

[axes]
vary = []
"""


def test_the_plain_migration_reads_the_names_before_i112_first():
    """`heimdall migrate` rewrites [run] → [errand] before its older forms (V98's [run.<cfg>], V99's [run.defaults]),
    so a file of any age comes out in today's names."""
    old = '[run]\nname = "x"\nproject = "P"\nthreads = 4\n\n[run.defaults]\nthreads = 8\n\n[run.a]\ntools = ["t"]\n'
    new = migrate.defaults_text(migrate.cfgs_text(migrate.errand_text(old)))
    assert new == '[errand]\nname = "x"\nassignment = "P"\nthreads = 8\n\n[errand.cfgs.a]\ntools = ["t"]\n'
    assert migrate.errand_text(new) == new


@pytest.mark.parametrize(("old", "new"), [
    ('x_label = "\\"a[\\" b"\n[run]\nproject = "P"\n', 'x_label = "\\"a[\\" b"\n[errand]\nassignment = "P"\n'),
    ('run.cfgs."pt-50".threads = 4\n"run".events = 3\n', 'errand.cfgs."pt-50".threads = 4\nerrand.events = 3\n'),
    ('[[config.import]]\nfrom = "c"\nonly = ["run.cfgs.a", "run.project"]\n',
     '[[config.import]]\nfrom = "c"\nonly = ["errand.cfgs.a", "errand.assignment"]\n'),
    ('[config]\nimport = [\n  { from = "c", only = [\n    "run.cfgs.a" ] },\n]\n',
     '[config]\nimport = [\n  { from = "c", only = [\n    "errand.cfgs.a" ] },\n]\n'),
    ('config.import = [\n  { from = "c", only = [\n    "run.cfgs.a" ] },\n]\n',
     'config.import = [\n  { from = "c", only = [\n    "errand.cfgs.a" ] },\n]\n'),
    ('[tools.x]\narguments = "--set run.x=1 [run]"  # --set run.project=Q, [run].project\n',
     '[tools.x]\narguments = "--set run.x=1 [run]"  # --set errand.assignment=Q, [errand].assignment\n'),
    ('# a [errand] table\n# a [run] table\n', '# a [errand] table\n# an [errand] table\n'),
])
def test_the_errand_names_reach_every_spelling_and_no_value(old, new):
    """an escaped quote before [run], quoted and spaced dotted keys, [[config.import]]'s only and an
    only over lines, run.project → errand.assignment everywhere; a string value (a tool's arguments, hashed) is left
    as it is, only its comment rewritten; and a second pass changes nothing."""
    assert migrate.errand_text(old) == new and migrate.errand_text(new) == new
    assert migrate._set_name("run.project=Q") == "errand.assignment=Q" and migrate._set_name("run.threads=4") == "errand.threads=4"


def test_the_names_leave_a_base_card_alone(scratch, monkeypatch):
    """A base card's bytes are its points' identity: a comment in it naming --set run.x is not rewritten."""
    work = scratch / "w"
    (work / "configs" / "P").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n', encoding="utf-8")
    card = work / "configs" / "P" / "ep.cmnd"
    card.write_text("! run with --set run.events=10\nMain:numberOfEvents = 10\n", encoding="utf-8")
    assert card not in migrate.errand_changes(work)


def test_records_upgrade_gives_the_old_files_a_format_and_a_copy(scratch, monkeypatch, capsys):
    """`heimdall records upgrade`: the files below format 1 listed (dry run: nothing changes); then each gets
    `format`, a copy beside it, comments kept in plot.toml; a second run finds nothing; a newer file is not touched."""
    import json
    records, results = scratch / "records", scratch / "results"
    monkeypatch.setenv("HEIMDALL_RECORDS", str(records))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(results))
    run = records / "Demo" / "e" / "01_r"
    files = {run / "points.json": {"points": [], "run": "e"},
             run / "points" / "a" / "provenance.json": {"point": "a", "seed": 3},
             run / "points" / "a" / "identity.json": {"threads": 1, "events": 5},
             records / "Demo" / "other" / "01_r" / "points.json": {"points": []},
             run / "points" / "b" / "provenance.json": {"format": 99, "point": "b"}}
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    document = results / "Demo" / "e" / "01_r" / "plot.toml"
    document.parent.mkdir(parents=True)
    document.write_text("# a plot document\n[source]   # where from\nconfig = \"Demo/e\"\n\n[plot]\nratio = true\n", encoding="utf-8")
    argv = lambda **kw: argparse.Namespace(action="upgrade", scope="Demo/e", dry_run=False, **kw)

    assert cli.cmd_records(argparse.Namespace(action="upgrade", scope="Demo/e", dry_run=True)) == 0
    said = capsys.readouterr().out
    assert said.count("add format = 1") == 4 and "other" not in said and "(a dry run" in said
    assert "format" not in json.loads((run / "points.json").read_text(encoding="utf-8"))
    assert not list(scratch.rglob("*.bak"))

    assert cli.cmd_records(argv()) == 0
    assert "upgraded 4 of 4" in capsys.readouterr().out
    for name in ("points.json", "points/a/provenance.json", "points/a/identity.json"):
        assert json.loads((run / name).read_text(encoding="utf-8"))["format"] == 1
        assert "format" not in json.loads((run / (name + ".bak")).read_text(encoding="utf-8"))   # the copy is as it was
    assert list(json.loads((run / "points.json").read_text(encoding="utf-8")))[0] == "format"
    text = document.read_text(encoding="utf-8")
    assert text.startswith("# a plot document\n[source]   # where from\nformat = 1\nconfig =") and tomllib.loads(text)["source"]["format"] == 1
    assert json.loads((run / "points" / "b" / "provenance.json").read_text(encoding="utf-8"))["format"] == 99    # newer: left
    assert "format" not in json.loads((records / "Demo" / "other" / "01_r" / "points.json").read_text(encoding="utf-8"))   # out of scope

    assert cli.cmd_records(argv()) == 0
    assert "nothing to upgrade" in capsys.readouterr().out
    assert cli.cmd_records(argparse.Namespace(action="upgrade", scope="", dry_run=True)) == 0     # the other record is still old
    assert capsys.readouterr().out.count("add format = 1") == 1


RANKING_OLD = '''# heimdall score P/study; heimdall explain score.mean says how. The shape of a curve is not a metric here.
[score]
normalise = "median"   # how a metric becomes a cost
mean      = "rms"
veto      = 3.0
metrics   = ["shape", "norm"]
# [score.weights]

[score.thresholds]
worst = [5, 20]

[stats]
metrics = [
    "chi2_ndf",
    "ratio_dev",
]

[plot]
legend_statistic = "ratio_dev"
sets = [{ name = "lo", points = ["pdf=MSTW08lo"], score = { mean = "median", veto = 2.0, metrics = ["L4"] } }]

[plot.figures.rank]
class     = "statistic"
statistic = "area_ratio"
objects   = ["d01-*"]
'''
RECIPE_OLD = '''[report]
title = "x"

[[report.section]]
title = "Standings"
stats = ["standings", "purpose:shape", "chi2_z:ranking", "worst"]   # see heimdall explain score
'''


def test_records_upgrade_records_an_old_runs_baseline_so_a_run_of_its_config_matches_it(scratch, monkeypatch, capsys):
    """A Run made before it recorded what it was given matches nothing; `records upgrade` writes its config/ from its
    snapshot (dry run: nothing), a point that never completed left out and counted; then a run of its config goes in."""
    from runner import record
    from test_v3 import V3, _complete, _planned, written
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    real = record.write_given
    monkeypatch.setattr(record, "write_given", lambda *a, **k: None)          # as a run made before it
    own = V3.replace('threads = 1', 'threads = 1\nlibrary = false', 1)            # one physics: kept apart, not pooled
    whole = written(scratch, own.replace('name    = "pair"', 'name    = "old"'), "old.toml")
    part = written(scratch, own.replace('name    = "pair"', 'name    = "part"'), "part.toml")
    made = {}
    for path in (whole, part):
        p = made[path] = _planned(path, "pdf")
        _complete(p)
        record.write_atomic(record.manifest_file(p.every), __import__("json").dumps(
            record.points_manifest(p.every, p.errand, p.configuration)))
        record.write_snapshot(p.errand, p.configuration, p.every)
    left = made[part].every[1]
    record.complete_marker(left).unlink()                                    # never completed
    monkeypatch.setattr(record, "write_given", real)
    assert _planned(whole, "pdf").configuration.serial == 2                  # it matches nothing yet
    assert cli.cmd_records(argparse.Namespace(action="upgrade", scope="Demo", dry_run=True)) == 0
    out = capsys.readouterr().out
    assert out.count("record what the Run was given") == 2 and "2 Run(s) to record their baseline" in out
    old = made[whole].every[0].folders
    assert not (old.config / record.BASELINE).exists()
    assert cli.cmd_records(argparse.Namespace(action="upgrade", scope="Demo", dry_run=False)) == 0
    out = capsys.readouterr().out
    assert f"recorded {old.config}: its baseline and 2 point(s)\n" in out and "1 left out (no identity recorded)" in out
    again = _planned(whole, "pdf")
    assert again.configuration.serial == 1
    assert again.configuration.serial_lines == ["serial: 01_pdf has this baseline: its complete points are skipped"]
    assert not (left.folders.config / left.point.name).exists()
    assert cli.cmd_records(argparse.Namespace(action="upgrade", scope="Demo", dry_run=True)) == 0
    assert "record what the Run was given" not in capsys.readouterr().out
