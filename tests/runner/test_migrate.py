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


def test_the_old_titles_become_titles_slots_at_every_level():
    """`title`, `title_left` and `title_right` in [plot], a set, a figure (inline, dotted,
    as its table) and a report section's plot: each a `titles` slot at its level, its `=` column and comment kept;
    a configuration's own `title`, a section's own and a string's text left. Once: read with nothing renamed;
    twice: nothing changes."""
    new = migrate.titles_text(TITLES_OLD)
    assert migrate.titles_text(new) == new
    assert 'titles.top_center = "#sqrt{s} = 318 GeV"   # every page\n' in new and 'titles.top_right = "Pythia 8"\n' in new
    assert 'title = "the Run\'s header"     # a configuration\'s own: left\n' in new
    raw = tomllib.loads(new)
    assert config.renamed(raw, "configs/Demo/t.toml", recorded=False) is raw                # no old name left
    plot = raw["plot"]
    assert plot["titles"] == {"top_center": "#sqrt{s} = 318 GeV", "top_right": "Pythia 8"}
    assert plot["sets"][0]["titles"] == {"top_left": "LO"}
    assert raw["errand"]["cfgs"]["one"]["title"] == "the Run's header"
    figures = plot["figures"]
    assert (figures["d01"]["titles"], figures["d02"]["titles"]) == ({"top_center": "own"}, {"top_center": "dotted"})
    assert figures["d04"]["titles"] == {"top_center": "k_T\ntitle = in a string"}
    assert raw["report"]["section"][0] == {"title": "Standings", "plot": {"titles": {"top_center": "a section's pages"}}}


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


def test_a_work_dir_from_before_the_rename_takes_heimdalls_names(scratch, monkeypatch, capsys):
    """V213: `heimdall migrate --names`: hep.toml → heimdall.toml, and the old names in the work dir's own
    files (configs, cards, modules, Makefile, editor settings); what runs made is left alone; a dry run writes
    nothing."""
    work = scratch / "old"
    files = {
        "hep.toml": '# hep.toml — the marker\n[work]\nname = "old"\n',
        "Makefile": "ifndef HEP\n$(error HEP is not set)\nendif\ninclude $(HEP)/framework/work.mk\n",
        "configs/P/a.toml": '# $HEP/docs/04\n[tools.x]\nprogram = ["{hep}/framework/x.py"]\n',
        "configs/P/a.sin": "# hep: beam_structure = pdf_builtin, epa\nmodel = SM\n",
        "modules/P/m.py": 'import os\nimport hepkit\npath = os.environ["HEP_CONTEXT"]\nrun = hepkit.Status()\n',
        ".vscode/settings.json": '{"workbench.colorTheme": "HEP Contrast Light", "workbench.iconTheme": "hep-icons"}\n',
        "results/P/r/c/plot.toml": "# {hep} as a run wrote it\n",
    }
    for name, text in files.items():
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text(text, encoding="utf-8")
    monkeypatch.delenv("HEIMDALL_WORK", raising=False)
    monkeypatch.chdir(work / "configs")
    assert migrate.old_marker() == work.resolve()
    args = argparse.Namespace(names=True, apply=False)
    assert cli.cmd_migrate(args) == 0
    said = capsys.readouterr().out
    assert "6 file(s) to rewrite, the marker to rename (a dry run" in said and "+program = [\"{heimdall}/framework/x.py\"]" in said
    assert (work / "hep.toml").is_file() and not (work / "heimdall.toml").exists()
    args.apply = True
    assert cli.cmd_migrate(args) == 0
    assert not (work / "hep.toml").exists()
    assert (work / "heimdall.toml").read_text(encoding="utf-8").startswith("# heimdall.toml — the marker")
    assert (work / "Makefile").read_text(encoding="utf-8") == \
        "ifndef HEIMDALL\n$(error HEIMDALL is not set)\nendif\ninclude $(HEIMDALL)/framework/work.mk\n"
    assert (work / "configs/P/a.sin").read_text(encoding="utf-8").startswith("# heimdall: beam_structure")
    assert (work / "modules/P/m.py").read_text(encoding="utf-8") == \
        'import os\nimport heimdallkit\npath = os.environ["HEIMDALL_CONTEXT"]\nrun = heimdallkit.Status()\n'
    assert "Heimdall Contrast Light" in (work / ".vscode/settings.json").read_text(encoding="utf-8")
    assert (work / "results/P/r/c/plot.toml").read_text(encoding="utf-8") == files["results/P/r/c/plot.toml"]
    assert cli.cmd_migrate(args) == 0 and "nothing to migrate" in capsys.readouterr().out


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


@pytest.mark.parametrize("old,where,expected", [
    ('score.mean = "median"\nscore.veto = 3.0\n', ("ranking",), {"over_pages": "median", "veto_loss": 3.0}),
    ('["score"]\nmean = "median"\n', ("ranking",), {"over_pages": "median"}),
    ("[[plot.sets]]\nname = \"mine\"\npoints = [\"a=1\"]\n\n[plot.sets.score]\nmean = \"median\"\nmetrics = [\"shape\"]\n",
     ("plot", "sets", 0, "ranking"), {"over_pages": "median", "metrics": ["log_dev_shrunk"]}),
])
def test_every_form_the_refusal_names_migrate_rewrites(old, where, expected):
    """A dotted key, a quoted header and a set's own table under [[plot.sets]]: each refused as it is, read after migrate."""
    with pytest.raises(HeimdallError, match="renamed"):
        config.renamed(tomllib.loads(old), "configs/P/study.toml", recorded=False)
    new = tomllib.loads(migrate.ranking_text(old))
    assert config.renamed(new, "configs/P/study.toml", recorded=False) is new
    got = new
    for step in where:
        got = got[step]
    assert got == expected


def test_the_ranking_names_are_rewritten_by_line_and_a_records_are_left(scratch, monkeypatch):
    """`migrate.ranking_text` rewrites every old name a user writes in a config and a recipe: once, they load with
    nothing renamed; twice, nothing changes. An id in a comment's prose and a quantity's key `shape` are left, and a
    tool's arguments (hashed) too. `errand_changes` rewrites configs/, not a record's snapshot: that is read."""
    import tomli_w
    from helpers import BASE
    base = {**BASE, "quantities": {**BASE["quantities"], "shape": {"values": ["a", "b"]}},
            "tools": {**BASE["tools"], "rivet": {**BASE["tools"]["rivet"], "arguments": ["heimdall score x"]}}}
    old = tomli_w.dumps(base) + "\n" + RANKING_OLD
    new = migrate.ranking_text(old)
    assert migrate.ranking_text(new) == new and migrate.ranking_text(RECIPE_OLD) == migrate.ranking_text(migrate.ranking_text(RECIPE_OLD))
    raw = tomllib.loads(new)
    assert config.renamed(raw, "configs/P/study.toml", recorded=False) is raw            # no old name left
    errand = config.parse(raw, scratch / "study.toml")
    assert errand.ranking == {"cost": "median", "over_pages": "rms", "veto_loss": 3.0, "metrics": ["log_dev_shrunk", "log_yield_ratio"],
                              "thresholds": {"peak_pull2": [5, 20]}}
    assert errand.stats["metrics"] == ["chi2_ndf", "mean_abs_ratio_dev"] and errand.plot["legend_metric"] == "mean_abs_ratio_dev"
    assert errand.plot["sets"][0]["ranking"] == {"over_pages": "median", "veto_loss": 2.0, "metrics": ["log_dev_l4"]}
    assert errand.plot["figures"]["rank"] == {"class": "metric", "metric": "yield_ratio", "objects": ["d01-*"]}
    assert "\n# heimdall rank P/study; heimdall explain ranking.mean says how. The shape of a curve" in new
    assert 'cost      = "median"   # how a metric becomes a cost\n' in new and "# [ranking.weights]\n" in new
    assert "shape" in raw["quantities"] and raw["tools"]["rivet"]["arguments"] == ["heimdall score x"]
    recipe = tomllib.loads(migrate.ranking_text(RECIPE_OLD))
    assert recipe["report"]["section"][0]["stats"] == ["leaderboard", "category:accuracy", "chi2_sigma:ranking", "peak_pull2"]
    assert config.renamed(recipe, "configs/P/weekly.toml", recorded=False) is recipe
    assert "see heimdall explain ranking" in migrate.ranking_text(RECIPE_OLD)
    work = scratch / "w"
    for name, text in {"heimdall.toml": '[work]\nname = "w"\n', "configs/P/study.toml": old,
                       "records/P/s/01_a/config/P/study.toml": old,
                       "records/P/s/01_a/config/snapshot.toml": '[snapshot]\nconfig = "P/study"\n\n[files]\n'}.items():
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text(text, encoding="utf-8")
    changes = migrate.errand_changes(work)
    assert changes[work / "configs/P/study.toml"] == (old, new)
    assert work / "records/P/s/01_a/config/P/study.toml" not in changes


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
