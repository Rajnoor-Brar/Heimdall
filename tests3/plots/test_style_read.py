"""One key, one meaning (round 08 P2.1; round 24 P3.6, from tests/integration/test_one_meaning.py): every leaf key of
framework/plot/style/base.toml changes what mpl draws.

One page (data, two curves, a ratio pad, every title slot, a legend header) is drawn at output.dpi = 50, as base.toml
has it and with one key changed to its CHANGED value. The two PNGs must differ, by pixels. A key without a CHANGED row
fails, so a new key says how it shows; a row may name other keys it needs set first (`curves.band_alpha` shows only on
a band; "page:<key>" is a page key), drawn both times. UNREAD lists the keys mpl does not draw yet, each with the step
that makes it: strict, so a step that makes one pass must strike it."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from plots import plot_style
from test_mpl_drawing import curve, drawn, heat_drawn, histogram, pixels

pytestmark = [pytest.mark.slow, pytest.mark.filterwarnings("ignore::DeprecationWarning")]

BASE = Path(__file__).resolve().parents[2] / "framework3" / "schemas" / "style" / "base.toml"
TITLES = {"top_left": "top left", "top_center": "Top centre", "top_right": "top right", "right_up": "right up",
          "right_middle": "middle", "right_bottom": "bottom", "right_ratio": "ratio"}

#: The page's two curves as one quantity's values (round 33), as plot_pages writes a named curves.colour_by's sweep.
SWEPT = {"quantity": "mass", "auto": False, "numeric": True, "values": [1.0, 2.0], "labels": ["1", "2"]}

# key: (its changed value, {other dotted key: value} drawn both times so that the key shows)
CHANGED: dict[str, tuple] = {
    "output.size": ([5.5, 4.21], {"output.size": [4.67, 4.21], "output.aspect": "auto"}),   # a fixed size, against a fixed size
    "output.aspect": (0.6, {"output.size": [4.67, "auto"], "output.aspect": 1.0}),   # a number needs size's "auto" both times
    "output.background": ("#ffcc00", {}),
    "output.dpi": (60, {}),
    "output.font": ("sans", {}),
    "output.margins.left": (0.2, {}),
    "output.margins.right": (0.1, {}),
    "output.margins.top": (0.15, {"output.size": [4.67, 4.21], "output.aspect": "auto"}),          # at a fixed size; under aspect the page grows
    "output.margins.bottom": (0.2, {"output.size": [4.67, 4.21], "output.aspect": "auto"}),
    "text.title": (16.0, {}),
    "text.labels": (12.0, {}),
    "text.legend": (14.0, {}),
    "text.header": (16.0, {}),
    "text.page_title": (18.0, {}),
    "text.corner": (14.0, {}),
    "text.side": (14.0, {}),
    "curves.palette": (["#109618", "#990099"], {}),
    "curves.width": (3.0, {}),
    "curves.lines": (["dotted"], {}),
    "curves.x_bars": (False, {"curves.lines": ["dotted"]}),   # a solid bar over a dotted step: else the bar is the step
    "curves.errors": ("none", {}),
    "curves.fill": ("zero", {}),
    "curves.band_alpha": (0.9, {"curves.errors": "band"}),
    "curves.fill_alpha": (0.9, {"curves.fill": "zero"}),
    "curves.alpha": (0.5, {}),
    "data.colour": ("#3366FF", {}),
    "data.marker": ("square", {}),
    "data.marker_size": (6.0, {}),
    "data.x_bars": (False, {}),
    "data.alpha": (0.5, {}),
    "data.errors": ("total", {"source:stat": True}),                     # data with a stat source
    "axes.y.exponent": ("off", {"source:large": True}),                 # values sharing a power of ten
    "axes.x.flow": ("arrows", {"source:flow": True}),                    # histograms with under- and overflow
    "axes.x.flow_max": (1, {"source:flow": True, "axes.x.flow": "arrows"}),
    "axes.tick_length": (20.0, {}),
    "axes.ticks_all_sides": (False, {}),
    "axes.titles_at_ends": (False, {}),
    "axes.title_pad": ([12.0, 15.0], {}),
    "axes.label_offset": (12.0, {}),
    "axes.frame_width": (3.0, {}),
    "axes.x.ticks": ({"count": 3}, {}),
    "axes.y.ticks": ({"count": 3}, {}),
    "axes.x.minor": (2, {"axes.x.ticks": {"count": 3}}),
    "axes.y.minor": (2, {"axes.y.ticks": {"count": 3}}),
    "axes.y.margin": (1.0, {}),                  # the page sets no gutter: matplotlib's room above
    "axes.grid": ("both", {"axes.grid": "none", "output.dpi": 300}),   # from none, its 0.5 pt lines whole pixels; the
                                                    # minor (#f9f9f9) are within 30 of white: test_mpl_drawing has both over major
    "axes.x.scale": ("symlog", {}),
    "axes.y.scale": ("log", {}),
    "axes.z.scale": ("log", {}),                 # a heat map's, as heat.*
    "axes.symlog_linear": (5.0, {"axes.y.scale": "symlog"}),
    "legend.position": ("bottom-left", {}),
    "legend.inset": ([30.0, 30.0], {}),
    "legend.spacing": (2.5, {}),
    "legend.symbol": (40.0, {}),
    "legend.gap": (20.0, {}),
    "ratio.heights": ([1.0, 1.0], {}),
    "ratio.range": ([0.2, 3.0], {}),
    "ratio.limits": ([0.95, 1.05], {}),
    "ratio.ticks": ({"interval": 0.25}, {}),
    "ratio.minor": (0, {}),
    "ratio.decimals": (False, {}),
    "ratio.gap": (12.0, {}),
    "legend.data_marker": ("common", {"legend.position": "out-bottom"}),    # the data's row shared
    "ratio.scale": ("log", {}),
    "heat.map": ("cividis", {}),
    "heat.whole_bins": (False, {"page:x_range": [0.5, 3.5]}),   # ends inside bins
    "heat.min_spread": (1000.0, {}),                  # wider than the bins' spread: their colours closer
    "axes.edge_labels": ("drop", {"ratio.gap": 0.0}),                 # a joined pad's joint (round 27)
    "axes.x.grid": ("both", {"axes.grid": "none", "output.dpi": 300}),
    "axes.y.grid": ("both", {"axes.grid": "none", "output.dpi": 300}),
    "ratio.grid": ("both", {"axes.grid": "none", "output.dpi": 300}),
    "ratio.unity": (True, {}),
    "axes.grid_look.major.colour": ("#ff0000", {"axes.grid": "both", "output.dpi": 300}),
    "axes.grid_look.major.alpha": (0.0, {"axes.grid": "both", "output.dpi": 300}),
    "axes.grid_look.major.width": (3.0, {"axes.grid": "both", "output.dpi": 300}),
    "axes.grid_look.major.style": ("dashed", {**{"axes.grid": "both", "output.dpi": 300}, "axes.grid_look.major.width": 3.0}),
    "axes.grid_look.minor.colour": ("#ff0000", {"axes.grid": "both", "output.dpi": 300}),                  # base.toml's near white: dark both times
    "axes.grid_look.minor.alpha": (0.0, {"axes.grid": "both", "axes.grid_look.minor.colour": "#000000", "output.dpi": 300}),
    "axes.grid_look.minor.width": (3.0, {"axes.grid": "both", "axes.grid_look.minor.colour": "#000000", "output.dpi": 300}),
    "axes.grid_look.minor.style": ("dashed", {**{"axes.grid": "both", "axes.grid_look.minor.colour": "#000000", "output.dpi": 300}, "axes.grid_look.minor.width": 3.0}),
    "axes.x.integer": ("left", {"source:integer": True}),               # an integer axis's sources
    "axes.x.category_rotation": (60.0, {"page:categories": ["a", "b", "c", "d"]}),   # the bins named
    "legend.header_gap": (20.0, {}),                                    # round 28
    "legend.scale": (2.0, {}),
    "curves.fill_style": ("hatch:x", {"curves.fill": "zero"}),
    "curves.hatch_width": (3.0, {"curves.fill": "zero", "curves.fill_style": "hatch:x"}),   # round 47
    "curves.band_style": ("hatch:x", {"curves.errors": "band"}),
    "curves.stack": (True, {}),
    "legend.quantities": ("corner", {"page:quantities": ["pdf = one"]}),
    "curves.colour_by": (False, {"page:sweep": SWEPT}),                 # a sweep named: coloured, then the palette
    "curves.colour_by_after": (1, {"page:sweep": {**SWEPT, "auto": True}}),   # "auto"'s two curves: past 1, not 8
    "curves.colormap": ("magma", {"page:sweep": SWEPT}),
    "curves.colormap_range": ([0.2, 0.8], {"page:sweep": SWEPT}),       # plan 21: a part of the map
    "curves.min_spread": (100.0, {"page:sweep": SWEPT}),                # 1 and 2 near the map's middle
    "legend.quantities_at": ("bottom-left", {"legend.quantities": "corner", "page:quantities": ["pdf = one"]}),
    "legend.key": (False, {"page:legend_key": [{"title": "lepton", "entries": [{"label": "em", "line": "solid"},
                                                                         {"label": "ep", "line": "dashed"}]}]}),   # round 40
    "legend.key_colour": ("#ff0000", {"page:legend_key": [{"title": "lepton", "entries": [{"label": "em", "line": "solid"},
                                                                                        {"label": "ep", "line": "dashed"}]}]}),
}

# key: the step that makes mpl draw it
UNREAD: dict[str, str] = {
}

#: The keys the runner reads, not mpl: what they show comes from a page's stat set, written into its document (round 50
#: P1.3), so a style alone draws nothing different. Each names the test that shows it; mpl's side (the document's
#: `order` and `highlight`) is test_mpl_drawing's.
BY_THE_RUNNER: dict[str, str] = {
    "legend.flag": "test_plot_numbers.py::test_flag_marks_the_points_the_sets_ensemble_flags",
    "curves.order": "test_plot_numbers.py::test_order_by_rank_and_highlight_write_the_boards_order_into_the_page",
    "curves.highlight": "test_plot_numbers.py::test_order_by_rank_and_highlight_write_the_boards_order_into_the_page",
}


def leaves(table: dict, prefix: str = "") -> list[str]:
    out = []
    for key, value in table.items():
        out += leaves(value, f"{prefix}{key}.") if isinstance(value, dict) else [prefix + key]
    return out


#: Every key a style sets: base.toml's own (plot_style.BASE_ONLY, ratio.log_limits) no style sets, so it has no row
#: here; test_mpl_drawing's log ratio pad draws its effect.
KEYS = [k for k in leaves(tomllib.loads(BASE.read_text(encoding="utf-8"))) if k not in plot_style.BASE_ONLY]


def nested(dotted: dict) -> dict:
    """{"a.b": 1} as {"a": {"b": 1}}."""
    out: dict = {}
    for key, value in dotted.items():
        *head, last = key.split(".")
        node = out
        for part in head:
            node = node.setdefault(part, {})
        node[last] = value
    return out


@pytest.fixture(scope="module")
def sources(tmp_path_factory):
    where = tmp_path_factory.mktemp("style_read")
    edges = (0.0, 1.0, 2.0, 3.0, 4.0)
    return where, [histogram(where, "alpha", [9.0, 6.0, 4.0, 2.0], edges=edges),
                   histogram(where, "beta", [8.0, 7.0, 3.0, 2.5], edges=edges)], \
        histogram(where, "data", [8.5, 6.5, 3.5, 2.2], edges=edges)


def integer_sources(where: Path) -> tuple[list, Path]:
    """The page's curves and data on a discrete integer axis (a BinnedHisto<i>, values 1 to 4), for axes.x.integer."""
    yoda = pytest.importorskip("yoda")
    from test_mpl_drawing import PATH
    made = []
    for name, values in (("ialpha", [9.0, 6.0, 4.0, 2.0]), ("ibeta", [8.0, 7.0, 3.0, 2.5]), ("idata", [8.5, 6.5, 3.5, 2.2])):
        h = yoda.BinnedHisto1D([1, 2, 3, 4], PATH)
        for n, value in enumerate(values, start=1):
            h.fill(n, value)
        target = where / f"{name}.yoda"
        yoda.write([h], str(target))
        made.append(target)
    return made[:2], made[2]


def draw(sources, dotted: dict, name: str):
    """The page's PNG with `dotted` style keys over base.toml (and dpi 50 unless set), as pixels: a heat map's for a
    heat.* key; "source:integer" draws curves on an integer axis; "source:stat" data with a stat source; "source:large" values sharing a power of ten; "source:flow" histograms with flow."""
    where, curves, data = sources
    if dotted.get("source:integer"):
        curves, data = integer_sources(where)
    if dotted.get("source:large"):                    # values to 9·10⁶: labels sharing 10⁶ (round 32 C4)
        curves = [histogram(where, f"large_{n}", [v * 1e6 for v in values], edges=(0.0, 1.0, 2.0, 3.0, 4.0))
                  for n, values in (("a", [9.0, 6.0, 4.0, 2.0]), ("b", [8.0, 7.0, 3.0, 2.5]))]
        data = histogram(where, "large_data", [8.5e6, 6.5e6, 3.5e6, 2.2e6], edges=(0.0, 1.0, 2.0, 3.0, 4.0))
    if dotted.get("source:flow"):                     # Histo1Ds with under- and overflow (round 32 C7)
        from test_mpl_drawing import flowed
        curves = [flowed(where, f"flow_{n}", values, 2.0, 1.0) for n, values in
                  (("a", [9.0, 6.0, 4.0, 2.0]), ("b", [8.0, 7.0, 3.0, 2.5]))]
    if dotted.get("source:stat"):                     # the data's errors in two sources, stat and sys (round 32 C1)
        from test_mpl_drawing import sourced
        data = sourced(where, "stat_data", [8.5, 6.5, 3.5, 2.2], [0.4, 0.4, 0.3, 0.3], [0.8, 0.6, 0.5, 0.4])
    style = nested({"output.dpi": 50, **{k: v for k, v in dotted.items() if not k.startswith(("page:", "source:"))}})
    page_keys = {k[5:]: v for k, v in dotted.items() if k.startswith("page:")}
    if any(k.startswith("heat.") or k == "axes.z.scale" for k in dotted):
        return pixels(heat_drawn(where, name, style, **page_keys))
    keys = {"ratio": True, "titles": TITLES, "legend_header": "header", "x_label": "x", "y_label": "y",
            "ratio_label": "Ratio", **page_keys}
    return pixels(drawn(where, name, [curve(c) for c in curves], data=curve(data, "data"), keys=keys, style=style))


def draw_pdf(sources, dotted: dict, name: str) -> Path:
    """The page as a PDF, `dotted` style keys over base.toml (dpi 50 unless set)."""
    where, curves, data = sources
    style = nested({"output.dpi": 50, **dotted})
    keys = {"ratio": True, "titles": TITLES, "legend_header": "header", "x_label": "x", "y_label": "y", "ratio_label": "Ratio"}
    return drawn(where, name, [curve(c) for c in curves], "pdf", data=curve(data, "data"), keys=keys, style=style)


def differs(a, b) -> bool:
    import numpy as np
    return a.shape != b.shape or bool((np.abs(a - b).sum(axis=2) > 30).any())


def test_every_key_has_a_changed_row():
    assert sorted(set(KEYS) - set(CHANGED) - set(BY_THE_RUNNER)) == [], "a base.toml key with no CHANGED row: say how it shows"
    assert sorted((set(CHANGED) | set(BY_THE_RUNNER)) - set(KEYS)) == [], "a row for a key base.toml no longer has"


def test_each_key_the_runner_reads_names_a_test_that_shows_it():
    for key, named in BY_THE_RUNNER.items():
        module, test = named.split("::")
        assert f"def {test}(" in (Path(__file__).parent / module).read_text(encoding="utf-8"), key


def test_unread_names_only_real_keys():
    assert all(key in KEYS for key in UNREAD)


@pytest.mark.parametrize("key", [k for k in KEYS if k not in BY_THE_RUNNER])
def test_each_key_changes_what_mpl_draws(sources, key, request):
    if key in UNREAD:
        request.applymarker(pytest.mark.xfail(strict=True, reason=f"mpl reads {key} from {UNREAD[key]}"))
    value, needs = CHANGED[key]
    safe = key.replace(".", "_")
    if key.startswith("heat."):                               # a heat map both times: base.toml's value first
        node = tomllib.loads(BASE.read_text(encoding="utf-8"))
        for part in key.split("."):
            node = node[part]
        needs = {**needs, key: node}
    before = draw(sources, needs, f"{safe}_base")
    after = draw(sources, {**needs, key: value}, f"{safe}_changed")
    assert differs(before, after), f"mpl draws the same page with {key} = {value!r}"


def test_a_size_and_aspect_that_disagree_say_which_is_the_default_and_which_a_layer_set():
    from core.primitives.errors import HeimdallError
    with pytest.raises(HeimdallError) as caught:
        plot_style.style_of({"output": {"size": [4.67, 5.6]}})
    text = str(caught.value)
    assert "output.size = [4.67, 5.6] (set by a style layer)" in text and "output.aspect = 0.8 (base.toml default)" in text
    assert 'size = [4.67, "auto"] to keep aspect 0.8, or aspect = "auto"' in caught.value.hint
    with pytest.raises(HeimdallError) as caught:
        plot_style.style_of({"output": {"aspect": "auto"}})
    assert "(base.toml default)" in str(caught.value) and "aspect = \"auto\" (set by a style layer)" in str(caught.value)
