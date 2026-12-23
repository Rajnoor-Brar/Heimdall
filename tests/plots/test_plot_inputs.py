"""Plot inputs (round 49, design 23 P1): every YODA product a point writes is read, assembled into one file per point
under its pages' folder; `plot_from` names which, in order; `.yoda.gz` read as it is; an object in two products
refused; the plot document's `yodas` for several, `yoda` for one as before. The Runs are written in the test's
scratch, as the runner writes them; no generator runs."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from core.errand import config
from core.primitives import hepfiles
from core.primitives import paths
from plots import plot_data
from plots import plotdoc
from core.primitives.errors import HeimdallError
from core.tools.tools_point import run_folders

ERRAND = '''[errand]
name = "two"
assignment = "Demo"
configuration = "one"
events = 1000
threads = 1

[cfgs.one]
serial = 1
points = "pdf"
chain  = [["make", "more"]]
{extra}

[tools.make]
uses       = "gen"
executable = "/bin/true"
output     = "jets.yoda"
consumes   = ["pdf"]

[tools.more]
uses       = "gen"
executable = "/bin/true"
output     = "{second}"

[quantities.pdf]
points = [{{ tag = "A", value = 1 }}, {{ tag = "B", value = 2 }}]
'''

GEN = """[tool]
category = "custom"
status   = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "{partial:output}"]

[outputs]
products = ["yoda"]
"""


def scatter(path: str, y: float = 1.0) -> str:
    return (f"BEGIN YODA_SCATTER2D_V3 {path}\nPath: {path}\nType: Scatter2D\n---\n"
            f"# val1\terr1-\terr1+\tval2\terr2-\terr2+\n0.5\t0.5\t0.5\t{y}\t0.1\t0.1\nEND YODA_SCATTER2D_V3\n\n")


def counter(path: str) -> str:
    return f"BEGIN YODA_COUNTER_V2 {path}\nPath: {path}\nType: Counter\n---\n# sumW\tsumW2\tnumEntries\n1\t1\t1\nEND YODA_COUNTER_V2\n\n"


@pytest.fixture
def work(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "Demo").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    (root / "tools" / "gen").mkdir(parents=True)
    (root / "tools" / "gen" / "tool.toml").write_text(GEN, encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    yield root
    paths.reset()


def loaded(work: Path, extra: str = "", second: str = "dis.yoda"):
    path = work / "configs" / "Demo" / "two.toml"
    path.write_text(ERRAND.format(extra=extra, second=second), encoding="utf-8")
    errand = config.load(str(path))
    return errand, errand.pick(None)


def recorded_run(errand, configuration, files: dict[str, str]) -> None:
    """A Run's record: points A and B complete, each with the products `files` names (output name → text)."""
    here = run_folders(errand, configuration)
    here.record.mkdir(parents=True)
    entries = [{"name": n, "index": i, "identity": f"id-{n}", "products": {f: f"points/{n}/{f}" for f in files}}
               for i, n in enumerate(("A", "B"), 1)]
    here.manifest.write_text(json.dumps({"format": 3, "points": entries}), encoding="utf-8")
    for name in ("A", "B"):
        (here.points / name).mkdir(parents=True, exist_ok=True)
        (here.points / name / ".complete").write_text(f"id-{name}\n", encoding="utf-8")
        (here.products / name).mkdir(parents=True, exist_ok=True)
        for file, text in files.items():
            target = here.products / name / file
            if file.endswith(".gz"):
                with gzip.open(target, "wt", encoding="utf-8") as handle:
                    handle.write(text)
            elif file.endswith(".h5"):                    # YODA writes it from the text (round 51)
                import yoda
                plain = target.with_name(target.name.removesuffix(".h5"))
                plain.write_text(text, encoding="utf-8")
                yoda.write(list(yoda.read(str(plain)).values()), str(target))
                plain.unlink()
            else:
                target.write_text(text, encoding="utf-8")


JETS = counter("/_EVTCOUNT") + scatter("/JETS/d01-x01-y01")
DIS = counter("/_EVTCOUNT") + scatter("/DIS/d01-x01-y01")


def test_two_products_assembled_into_one_file_with_both_analyses(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": DIS})
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda == run_folders(errand, conf).pages / "inputs" / "A.yoda"
    assert [y.name for y in a.yodas] == ["jets.yoda", "dis.yoda"]
    assert hepfiles.objects(a.yoda) == ["/JETS/d01-x01-y01", "/DIS/d01-x01-y01"]
    assert a.yoda.read_text(encoding="utf-8").count("BEGIN YODA_COUNTER_V2 /_EVTCOUNT") == 1    # the counters once, from the first
    assert plot_data.drawable([a])[0] == [a]


def test_one_product_is_read_as_it_is(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS})
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda == run_folders(errand, conf).products / "A" / "jets.yoda" and a.yodas == []
    assert not (run_folders(errand, conf).pages / "inputs").exists()


def test_plot_from_names_the_products_read_and_their_order(work):
    errand, conf = loaded(work, 'plot_from = ["dis.yoda"]')
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": DIS})
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda == run_folders(errand, conf).products / "A" / "dis.yoda"
    errand, conf = loaded(work, 'plot_from = ["dis.yoda", "jets.yoda"]')
    (a, _) = plot_data.recorded(errand, conf)
    assert hepfiles.objects(a.yoda) == ["/DIS/d01-x01-y01", "/JETS/d01-x01-y01"]


def test_an_object_in_two_products_is_refused_naming_both(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": JETS})
    with pytest.raises(HeimdallError, match=r"'/JETS/d01-x01-y01' is in both jets.yoda and dis.yoda") as caught:
        plot_data.recorded(errand, conf)
    assert "plot_from" in caught.value.hint


def test_a_gzipped_product_is_read(work):
    errand, conf = loaded(work, second="dis.yoda.gz")
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda.gz": DIS})
    (a, _) = plot_data.recorded(errand, conf)
    assert hepfiles.objects(a.yoda) == ["/JETS/d01-x01-y01", "/DIS/d01-x01-y01"]
    errand, conf = loaded(work, 'plot_from = ["dis.yoda.gz"]', second="dis.yoda.gz")
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda.name == "dis.yoda.gz" and hepfiles.objects(a.yoda) == ["/DIS/d01-x01-y01"]


def test_an_h5_product_is_read(work):
    """Round 51 P1.3: a .yoda.h5 product is assembled beside a .yoda one, and read alone as it is."""
    errand, conf = loaded(work, second="dis.yoda.h5")
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda.h5": DIS})
    (a, _) = plot_data.recorded(errand, conf)
    assert hepfiles.objects(a.yoda) == ["/JETS/d01-x01-y01", "/DIS/d01-x01-y01"]
    errand, conf = loaded(work, 'plot_from = ["dis.yoda.h5"]', second="dis.yoda.h5")
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda.name == "dis.yoda.h5" and hepfiles.objects(a.yoda) == ["/DIS/d01-x01-y01"]


def test_a_changed_product_assembles_again(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": DIS})
    (a, _) = plot_data.recorded(errand, conf)
    first = a.yoda.read_text(encoding="utf-8")
    (run_folders(errand, conf).products / "A" / "dis.yoda").write_text(DIS + scatter("/DIS/d02-x01-y01"), encoding="utf-8")
    (a, _) = plot_data.recorded(errand, conf)
    assert a.yoda.read_text(encoding="utf-8") != first and "/DIS/d02-x01-y01" in hepfiles.objects(a.yoda)


def test_plot_from_naming_no_product_is_refused_at_plan_time_and_is_in_no_identity(work):
    from core.cli.run import PlotChecks
    from core.tools import planning
    from core.tools.request import RunRequest
    config_path = str(work / "configs" / "Demo" / "two.toml")
    loaded(work)
    plain = [p.identity for p in planning.build_plans(RunRequest(config=config_path), None, checks=PlotChecks).plans]
    loaded(work, 'plot_from = ["dis.yoda"]')
    assert [p.identity for p in planning.build_plans(RunRequest(config=config_path), None, checks=PlotChecks).plans] == plain
    loaded(work, 'plot_from = ["dis.yod"]')
    with pytest.raises(HeimdallError, match="plot_from names 'dis.yod', which no point writes") as caught:
        planning.build_plans(RunRequest(config=config_path), None, checks=PlotChecks)
    assert "jets.yoda, dis.yoda" in caught.value.hint


def test_a_plans_yoda_is_its_products_assembly(work):
    from core.tools import planning
    from core.tools.request import RunRequest
    errand, conf = loaded(work)
    plan = planning.build_plans(RunRequest(config=str(work / "configs" / "Demo" / "two.toml")), None).plans[0]
    assert [p.name for p in plot_data.sources_of(plan)] == ["jets.yoda", "dis.yoda"]
    assert plot_data.yoda_of(plan) == run_folders(errand, conf).pages / "inputs" / "A.yoda"   # not yet made: no product
    assert not plot_data.yoda_of(plan).exists()


# ── P4: heimdall draw <target> -o DIR; ROOT members ──────────────────────────────────────────────────────────────────


def test_a_root_member_is_read_as_yoda(scratch):
    uproot = pytest.importorskip("uproot")
    import numpy as np
    path = scratch / "h.root"
    with uproot.recreate(path) as file:
        file["ANA/d01"] = (np.array([1.0, 2.0]), np.array([0.0, 1.0, 2.0]))
    made = plot_data.assembled("A", [path], scratch / "pages")
    assert made == scratch / "pages" / "inputs" / "A.yoda"
    assert hepfiles.objects(made) == ["/ANA/d01"]


def test_a_table_member_is_read_as_yoda(scratch):
    """Round 51 P2.4: a document's member naming a .csv is converted, as a ROOT member is."""
    path = scratch / "nnlo.csv"
    path.write_text("path,xlow,xhigh,y,err_stat\n/ANA/d01,0,1,2,0.5\n", encoding="utf-8")
    made = plot_data.assembled("A", [path], scratch / "pages")
    assert made == scratch / "pages" / "inputs" / "A.yoda"
    assert hepfiles.objects(made) == ["/ANA/d01"]


def test_the_document_says_yodas_for_several_and_yoda_for_one(work):
    from core.cli.late import write_documents
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": DIS})
    target, _ = write_documents(errand, conf, plot_data.recorded(errand, conf))
    text = target.read_text(encoding="utf-8")
    assert 'yodas = ["points/A/jets.yoda", "points/A/dis.yoda"]' in text and "yoda =" not in text
    _, _, members = plotdoc.load(target)
    assert [y.name for y in members[0].yodas] == ["jets.yoda", "dis.yoda"]
    assert hepfiles.objects(members[0].yoda) == ["/JETS/d01-x01-y01", "/DIS/d01-x01-y01"]
    errand, conf = loaded(work, 'plot_from = ["jets.yoda"]')
    target, _ = write_documents(errand, conf, plot_data.recorded(errand, conf))
    text = target.read_text(encoding="utf-8")
    assert 'yoda = "points/A/jets.yoda"' in text and "yodas" not in text



def test_a_member_missing_one_product_is_not_complete(work):
    from core.cli.late import write_documents
    errand, conf = loaded(work)
    recorded_run(errand, conf, {"jets.yoda": JETS, "dis.yoda": DIS})
    (run_folders(errand, conf).products / "B" / "dis.yoda").unlink()
    target, _ = write_documents(errand, conf, plot_data.recorded(errand, conf))
    _, _, members = plotdoc.load(target)
    assert plot_data.drawable(members)[0] == [members[0]]



def documented(work, files=None):
    from core.cli.late import write_documents
    errand, conf = loaded(work)
    recorded_run(errand, conf, files or {"jets.yoda": JETS, "dis.yoda": DIS})
    target, _ = write_documents(errand, conf, plot_data.recorded(errand, conf))
    return errand, conf, target



def test_export_writes_the_document_into_dir_with_absolute_products(work, scratch):
    from core.cli import drawing as cli_plot
    _, _, target = documented(work)
    before = sorted(p.name for p in target.parent.iterdir())
    out = cli_plot.exported([str(target.parent)], scratch / "one-off")
    assert sorted(p.name for p in target.parent.iterdir()) == before            # nothing beside the document
    text = (out / "plot.toml").read_text(encoding="utf-8")
    assert f'"{target.parent}/points/A/jets.yoda"' in text and (out / cli_plot.EXPORTED).is_file()
    _, _, members = plotdoc.load(out / "plot.toml")
    assert plot_data.drawable(members)[0] == members                             # complete as its record says
    assert hepfiles.objects(members[0].yoda) == ["/JETS/d01-x01-y01", "/DIS/d01-x01-y01"]
    assert cli_plot.exported([str(target.parent)], out) == out                  # again: the same folder



def test_export_refuses_a_folder_it_did_not_write_and_several_documents(work, scratch, monkeypatch):
    from core.cli import drawing as cli_plot
    _, _, target = documented(work)
    taken = scratch / "taken"
    taken.mkdir()
    (taken / "notes.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(HeimdallError, match="is not empty, and no earlier `draw -o` wrote it"):
        cli_plot.exported([str(target.parent)], taken)
    monkeypatch.setattr(cli_plot, "plot_documents", lambda targets: [target, target.parent.parent / "plot.toml"])
    with pytest.raises(HeimdallError, match="-o draws one document"):
        cli_plot.exported(["Demo/two"], scratch / "x")



def test_plot_takes_o(work):
    from core.cli import parse as cli_parse
    args = cli_parse.parser().parse_args(["plot", "./a", "-o", "out"])
    assert args.out == "out"
