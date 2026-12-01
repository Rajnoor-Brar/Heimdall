"""One key, one meaning (round 08 P2.1): every leaf key of framework/plot/style/base.toml changes what both backends draw.

One page (data, two curves, a ratio pad, every title slot, a legend header) is drawn at output.dpi = 50 by Paint and by
mpl, as base.toml has it and with one key changed to its CHANGED value. Each backend's PNG must differ between the
two, by pixels. A key without a CHANGED row fails, so a new key says how it shows; a row may name other keys it
needs set first (`curves.band_alpha` shows only on a band; "page:<key>" is a page key), drawn both times. UNREAD lists the keys a backend does
not draw yet, each with the step that makes it: strict, so a step that makes one pass must strike it."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest
import tomli_w

from support import apps
from test_paint import heat_drawn, paint, v1_curve

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (apps() / "Paint.exe").exists(), reason="Paint.exe not built (heimdall build --framework)")]

BASE = Path(__file__).resolve().parents[2] / "framework" / "plot" / "style" / "base.toml"
OBJECT = "photo_eic/d01-x01-y01"
TITLES = {"top_left": "top left", "top_center": "Top centre", "top_right": "top right", "right_up": "right up",
          "right_middle": "middle", "right_bottom": "bottom", "right_ratio": "ratio"}

# key: (its changed value, {other dotted key: value} drawn both times so that the key shows)
CHANGED: dict[str, tuple] = {
    "output.size": ([5.5, 4.21], {}),
    "output.aspect": (0.6, {"output.size": [4.67, "auto"], "output.aspect": 1.0}),   # a number needs size's "auto" both times
    "output.background": ("#ffcc00", {}),
    "output.dpi": (60, {}),
    "output.font": ("sans", {}),
    "output.margins.left": (0.2, {}),
    "output.margins.right": (0.1, {}),
    "output.margins.top": (0.15, {}),
    "output.margins.bottom": (0.2, {}),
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
    "axes.tick_length": (20.0, {}),
    "axes.ticks_all_sides": (False, {}),
    "axes.titles_at_ends": (False, {}),
    "axes.title_offset": ([2.0, 2.5], {}),
    "axes.label_offset": (12.0, {}),
    "axes.frame_width": (3.0, {}),
    "axes.x.ticks": (3, {}),
    "axes.y.ticks": (3, {}),
    "axes.grid": ("both", {}),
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
    "ratio.divisions": (505, {}),
    "ratio.decimals": (False, {}),
    "ratio.gap": (12.0, {}),
    "heat.map": ("cividis", {}),
}

# (backend, key): the step that makes the backend draw it
UNREAD: dict[tuple[str, str], str] = {
}


def leaves(table: dict, prefix: str = "") -> list[str]:
    out = []
    for key, value in table.items():
        out += leaves(value, f"{prefix}{key}.") if isinstance(value, dict) else [prefix + key]
    return out


KEYS = leaves(tomllib.loads(BASE.read_text(encoding="utf-8")))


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
    where = tmp_path_factory.mktemp("one_meaning")
    edges = (0.0, 1.0, 2.0, 3.0, 4.0)
    return where, [v1_curve(where, "alpha", [9.0, 6.0, 4.0, 2.0], edges=edges),
                   v1_curve(where, "beta", [8.0, 7.0, 3.0, 2.5], edges=edges)], \
        v1_curve(where, "data", [8.5, 6.5, 3.5, 2.2], edges=edges)


def drawn(sources, backend: str, dotted: dict, name: str, fmt: str) -> Path:
    """The page drawn by `backend` into `fmt` with `dotted` style keys over base.toml (and dpi 50 unless set)."""
    from runner import plot_figures, plot_style
    where, curves, data = sources
    style = nested({"output.dpi": 50, **{k: v for k, v in dotted.items() if not k.startswith("page:")}})
    page_keys = {"formats": [fmt], "ratio": True, "logx": False, "logy": False, "titles": TITLES, "legend_header": "header",
                 "x_label": "x", "y_label": "y", "ratio_label": "Ratio",
                 **{k[5:]: v for k, v in dotted.items() if k.startswith("page:")}}
    curve_list = [{"file": str(c), "object": OBJECT, "label": c.stem} for c in curves]
    reference = {"file": str(data), "object": OBJECT, "label": "data"}
    document = {"page": {"name": name, "output": str(where / f"root_{name}"), "formats": [fmt], **page_keys},
                "style": style, "curve": curve_list, "data": reference}
    config = where / f"{name}.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        done = paint(config)
        assert done.returncode == 0, done.stderr
        return where / f"root_{name}.{fmt}"
    done = paint(config, "--ranges-only")
    assert done.returncode == 0, done.stderr
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    variant = "/" + OBJECT
    named = lambda entry, source: {**entry, "yoda": str(source.with_suffix(".yoda")), "path": variant}   # the engine's
    page = plot_figures.Page(name, config, where / f"mpl_{name}", object=variant, ranges=ranges,
                     style=plot_style.merge_style(plot_style.base_style(), style), data=(data.with_suffix(".yoda"), variant),
                     document={"page": page_keys, "style": style, "curve": [named(e, c) for e, c in zip(curve_list, curves)],
                               "data": named(reference, data)},
                     sources=[c.with_suffix(".yoda") for c in curves], variants=[variant] * len(curves),
                     bands=[[]] * len(curves))
    plot_figures.backend("mpl")._page(page, {})
    return where / f"mpl_{name}.{fmt}"


def draw(sources, backend: str, dotted: dict, name: str):
    """The page's PNG, as pixels: a heat map's for a heat.* key."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    if any(k.startswith("heat.") or k == "axes.z.scale" for k in dotted):
        png = heat_drawn(sources[0], backend, name, nested({"output.dpi": 50, **dotted}))
    else:
        png = drawn(sources, backend, dotted, name, "png")
    return np.asarray(Image.open(png).convert("RGB"), dtype=int)


def draw_pdf(sources, backend: str, dotted: dict, name: str) -> Path:
    return drawn(sources, backend, dotted, name, "pdf")


def differs(a, b) -> bool:
    import numpy as np
    return a.shape != b.shape or bool((np.abs(a - b).sum(axis=2) > 30).any())


def test_every_key_has_a_changed_row():
    assert sorted(set(KEYS) - set(CHANGED)) == [], "a base.toml key with no CHANGED row: say how it shows"
    assert sorted(set(CHANGED) - set(KEYS)) == [], "a CHANGED row for a key base.toml no longer has"


def test_unread_names_only_real_keys():
    assert all(key in KEYS and backend in ("root", "mpl") for backend, key in UNREAD)


@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.parametrize("key", KEYS)
def test_each_key_changes_what_each_backend_draws(sources, backend, key, request):
    if (backend, key) in UNREAD:
        request.applymarker(pytest.mark.xfail(strict=True, reason=f"{backend} reads {key} from {UNREAD[backend, key]}"))
    value, needs = CHANGED[key]
    safe = key.replace(".", "_")
    if key.startswith("heat."):                               # a heat map both times: base.toml's value first
        node = tomllib.loads(BASE.read_text(encoding="utf-8"))
        for part in key.split("."):
            node = node[part]
        needs = {**needs, key: node}
    before = draw(sources, backend, needs, f"{backend}_{safe}_base")
    after = draw(sources, backend, {**needs, key: value}, f"{backend}_{safe}_changed")
    assert differs(before, after), f"{backend} draws the same page with {key} = {value!r}"
