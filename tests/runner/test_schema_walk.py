"""The walk (schema.walk, run.toml's [tree]): every table of an errand file and of a plot document is checked because it
is there. An unknown key written into any table the tree places is refused, and the refusal's place is that table's;
a table at no place is refused as an unknown table."""

from __future__ import annotations

import copy
import tomllib

import pytest
import tomli_w

from runner import config, plotdoc, schema
from runner.errors import HeimdallError
from runner.paths import configs_root, results_root
from support import REPO

FIXTURES = sorted((REPO / "tests" / "fixtures" / "work" / "configs").glob("*/*.toml"))


def placed(data: dict, tree: str, path: tuple = (), where: str = "") -> list[tuple[tuple, str]]:
    """Each table of `data` the tree checks by a schema table: (its path in `data`, the place a refusal names)."""
    paths = schema.tree(tree)
    entry = schema._entry(paths, path)
    out = [(path, where)] if entry is not None and "table" in entry and not entry.get("extra") else []   # a tool's
    # unknown keys are its folder's options: tools checks them when it plans the tool
    for key, value in data.items():
        arrayed = any(part.endswith("[]") for part in path)
        if isinstance(value, dict) and (schema._entry(paths, path + (key,)) is not None or schema._under(paths, path + (key,))):
            out += placed(value, tree, path + (key,), f"{where}.{key}" if arrayed else f"[{'.'.join(path + (key,))}]")
        elif isinstance(value, list) and value and schema._entry(paths, path + (f"{key}[]",)) is not None:
            out += placed(value[0], tree, path + (f"{key}[]",), f"{where} {key} 1")       # the first entry
    return out


def written_into(data: dict, path: tuple, value) -> dict:
    copied = copy.deepcopy(data)
    table = copied
    for part in path:
        table = table[part] if not part.endswith("[]") else table[part[:-2]][0]
    table["zz_unknown"] = value
    return copied


def fixture_cases():
    for path in FIXTURES:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
        if "errand" not in raw:
            continue                                     # a recipe or a plot file, not an errand file
        for table, where in placed(raw, "errand"):
            yield pytest.param(path, table, where, id=f"{path.parent.name}/{path.stem}:{'.'.join(table)}")


def loaded(path, text: str):
    name = f"{path.parent.name}/{path.stem}"
    return config.load(name, text=text)


@pytest.mark.parametrize("path, table, where", list(fixture_cases()))
def test_an_unknown_key_in_any_table_of_an_errand_file_is_refused_where_it_was_written(scratch, path, table, where):
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    target = configs_root() / path.parent.name / path.name
    with pytest.raises(HeimdallError, match="unknown key 'zz_unknown'") as refused:
        loaded(path, tomli_w.dumps(written_into(raw, table, 1)))
    assert refused.value.where == f"{target}: {where}", refused.value.where
    with pytest.raises(HeimdallError, match=r"unknown table \[" + ".".join(p.removesuffix("[]") for p in table)
                       .replace(".", r"\.") + r"\.zz_unknown\]") as refused:
        loaded(path, tomli_w.dumps(written_into(raw, table, {"a": 1})))
    assert refused.value.where.startswith(f"{target}: {where}"), refused.value.where


def test_every_fixture_errand_file_loads_clean_as_written(scratch):
    for path in FIXTURES:
        if "errand" in tomllib.loads(path.read_text(encoding="utf-8")):
            loaded(path, path.read_text(encoding="utf-8"))


def test_a_table_under_a_configuration_that_no_key_names_is_an_unknown_table(scratch):
    path = REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "jets.toml"
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    name = next(iter(raw["cfgs"]))
    raw["cfgs"][name]["typo"] = {"a": 1}
    with pytest.raises(HeimdallError, match=rf"unknown table \[cfgs\.{name}\.typo\]"):
        loaded(path, tomli_w.dumps(raw))


def a_document() -> dict:
    return {"source": {"format": 1, "config": "Demo/t", "configuration": "one", "label": "01_one", "errand": "walk",
                       "assignment": "Demo", "folder": "Demo/walk/01_one"},
            "axes": {"vary": [], "plot_points": [], "combine": [], "fixed": {}},
            "quantities": {}, "members": {},
            "plot": {"curves": {"normalise": "area"}, "data": {"file": "ref.yoda", "map": {"d01": "/REF/d01"}},
                     "figures": {"f": {"objects": ["d01*"], "labels": ["a"]}}},
            "stats": {"summary": {"density": "compact"}}}


@pytest.mark.parametrize("table, where", placed(a_document(), "document"), ids=lambda v: str(v))
def test_an_unknown_key_in_any_table_of_a_plot_document_is_refused_where_it_was_written(scratch, table, where):
    target = results_root() / "Demo" / "walk" / "01_one" / plotdoc.FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(plotdoc.dumps(written_into(a_document(), table, 1)), encoding="utf-8")
    with pytest.raises(HeimdallError, match="unknown key 'zz_unknown'") as refused:
        plotdoc.load(target)
    assert refused.value.where == f"{target}: {where}"


def test_a_look_key_under_a_documents_plot_is_refused_and_sent_to_its_table(scratch):
    target = results_root() / "Demo" / "walk" / "01_one" / plotdoc.FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    document = a_document()
    document["plot"]["errors"] = "band"
    target.write_text(plotdoc.dumps(document), encoding="utf-8")
    with pytest.raises(HeimdallError, match="unknown key 'errors'") as refused:
        plotdoc.load(target)
    assert "belongs in [plot.curves]" in (refused.value.hint or "")

def test_the_hand_lists_of_tables_and_a_figures_own_keys_are_run_tomls():
    """schema.TABLES and FIGURE_OWN are hand lists (run.toml's top level also holds label, sections, titles and tree, and a
    figure's sub-tables carry no mark of their own): each name in them is run.toml's."""
    spec = schema.spec()
    assert set(schema.TABLES) <= {k for k, v in spec.items() if isinstance(v, dict)}
    assert set(schema.FIGURE_OWN) <= set(schema.keys("figure"))
