"""mpl's drawing, read back from what it saves (round 24 P3.6, from tests/integration/test_paint.py's drawing tests):
the formats, a heat map's colours, a band's and a curve's alpha, the background, the aspect, symlog and logit axes, a
fill with a voided bin, the seven title slots, the palette, and a page that cannot be drawn. Each page is a document
naming YODA files, its numbers the engine's (`plot._computed`), drawn by `plot_figures.mpl()`. The arithmetic is the
engine's own tests' (tests/runner/test_engine_*.py)."""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest
import tomli_w

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

REPO = Path(__file__).resolve().parents[2]
LEGACY = REPO / "tests" / "reference" / "legacy_run"
PATH = "/photo_eic/d01-x01-y01"
TITLES = {"top_left": "top left", "top_center": "Top centre", "top_right": "top right", "right_up": "right up",
          "right_middle": "middle", "right_bottom": "bottom", "right_ratio": "ratio"}


# ── pages ────────────────────────────────────────────────────────────────────────────────────────

def histogram(where: Path, name: str, values, *, edges=(0.0, 1.0, 2.0, 3.0, 4.0), entries=None, errors=None) -> Path:
    """A Rivet-shaped YODA file: `values` as an Estimate1D at PATH, its errors √value or `errors`, and its /RAW twin
    when `entries` is given."""
    yoda = pytest.importorskip("yoda")
    estimate = yoda.BinnedEstimate1D(list(edges), PATH)
    for index, value in enumerate(values, start=1):
        estimate.bin(index).setVal(value)
        estimate.bin(index).setErr(errors[index - 1] if errors else math.sqrt(abs(value)) if value else 0.0)
    objects = [estimate]
    if entries is not None:
        raw = yoda.Histo1D(list(edges), "/RAW" + PATH)
        for index, count in enumerate(entries):
            for _ in range(count):
                raw.fill((edges[index] + edges[index + 1]) / 2, 1.0)
        objects.append(raw)
    target = where / f"{name}.yoda"
    yoda.write(objects, str(target))
    return target


def sourced(where: Path, name: str, values, stat, sys, *, edges=(0.0, 1.0, 2.0, 3.0, 4.0), up=None) -> Path:
    """A reference-shaped YODA file: `values` as an Estimate1D at PATH, each bin's error in two sources, `stat` and
    `sys` (YODA's down part negative); `up`, when given, the stat source's part above instead of its part below."""
    yoda = pytest.importorskip("yoda")
    estimate = yoda.BinnedEstimate1D(list(edges), PATH)
    for index, value in enumerate(values, start=1):
        b = estimate.bin(index)
        b.setVal(value)
        b.setErr((-stat[index - 1], (up or stat)[index - 1]), "stat")
        b.setErr((-sys[index - 1], sys[index - 1]), "sys")
    target = where / f"{name}.yoda"
    yoda.write([estimate], str(target))
    return target


def flowed(where: Path, name: str, values, under: float, over: float, *, edges=(0.0, 1.0, 2.0, 3.0, 4.0)) -> Path:
    """A Histo1D at PATH: `values` filled at the bins' centres, `under` below the first edge, `over` past the last."""
    yoda = pytest.importorskip("yoda")
    h = yoda.BinnedHisto1D(list(edges), PATH)
    for index, value in enumerate(values):
        h.fill(0.5 * (edges[index] + edges[index + 1]), value)
    if under:
        h.fill(edges[0] - 1.0, under)
    if over:
        h.fill(edges[-1] + 1.0, over)
    target = where / f"{name}.yoda"
    yoda.write([h], str(target))
    return target


def curve(yoda: Path, label: str = "", path: str = PATH, **extra) -> dict:
    """A page document's curve: its YODA file and path, as the plot stage writes them."""
    return {"yoda": str(yoda), "path": path, "label": label or yoda.stem, **extra}


def page(where: Path, name: str, curves: list[dict], *, keys: dict | None = None, style: dict | None = None,
         data: dict | None = None, fmt: str = "png"):
    """A Page of these curves (and data), `keys` its page keys, `style` its layer over base.toml (100 dpi unless it
    says), its numbers the engine's; its document written beside it, as the plot stage's."""
    from plots import plot
    from plots import plot_figures
    from plots import plot_style
    keys = {"ratio": False, "logx": False, "logy": False, "formats": [fmt], **(keys or {})}
    layer = plot_style.merge_style({"output": {"dpi": 100}}, style or {})
    document = {"page": {"name": name, **keys}, "style": layer, "curve": curves, **({"data": data} if data else {})}
    config = where / f"{name}.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    made = plot_figures.Page(name, config, where / name, object=PATH, document=document,
                             style=plot_style.style_of(layer), rel=name, root=where,
                             sources=[Path(c["yoda"]) for c in curves], variants=[c["path"] for c in curves])   # as the stage's
    refused = plot._computed([made])
    assert not refused, refused
    return made


def drawn(where: Path, name: str, curves: list[dict], fmt: str = "png", **kwargs) -> Path:
    """The page drawn by mpl: its file."""
    from plots import plot_figures
    plot_figures.mpl()._page(page(where, name, curves, fmt=fmt, **kwargs), {})
    return where / f"{name}.{fmt}"


def pixels(png: Path):
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    return np.asarray(Image.open(png).convert("RGB"), dtype=int)


def heat_map(where: Path) -> Path:
    yoda = pytest.importorskip("yoda")
    h = yoda.Histo2D(4, 0, 4, 3, 0, 3, "/photo_eic/d90-x01-y01")
    for i in range(60):
        h.fill(i % 4 + 0.5, i % 3 + 0.5, 1.0 + i % 7)        # not one value: a map shows its colours
    target = where / "h2.yoda"
    if not target.exists():
        yoda.write([h], str(target))
    return target


def heat_drawn(where: Path, name: str, style: dict, **keys) -> Path:
    """The fixture heat map drawn by mpl with `style` over base.toml: its PNG."""
    return drawn(where, name, [curve(heat_map(where), "h", "/photo_eic/d90-x01-y01")],
                 keys={"heatmap": True, **keys}, style=style)


# ── formats and failures ─────────────────────────────────────────────────────────────────────────

def test_a_page_is_saved_in_every_format(scratch):
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n, raw="/RAW" + PATH) for n in ("MSTW", "NNLO")]
    data = curve(LEGACY / "ydmrg" / "photo_eic_data.yoda", "data", "/REF/photo_eic/d01-x01-y01")
    made = page(scratch, "every", curves, data=data,
                keys={"formats": ["pdf", "png", "svg"], "ratio": True, "logy": True, "titles": {"top_center": r"$-3.5 < \eta < 3.5$"},
                      "x_label": "$E_T$ [GeV]", "void_empty": True, "min_entries": 10, "auto_range": True, "range_pad": 1})
    from plots import plot_figures
    plot_figures.mpl()._page(made, {})
    for fmt in ("pdf", "png", "svg"):
        assert (scratch / f"every.{fmt}").stat().st_size > 1000


def test_the_pool_is_bounded_by_the_processs_affinity_and_by_workers(scratch, monkeypatch):
    """Round 25 P4.1 (V469), on the command's pool since round 41 (V542): under a fake affinity of two cores, three pages
    and `[plot] workers` 4 take two slots; one page draws in this process."""
    from painter.draw import pool
    from painter.mpl import backend
    started = []

    class Pool(__import__("concurrent.futures").futures.Executor):       # draws in-process, keeping its size
        def submit(self, fn, *args, **kwargs):
            done = __import__("concurrent.futures").futures.Future()
            done.set_result(fn(*args, **kwargs))
            return done

    monkeypatch.setattr(pool.os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.setattr(pool, "_executor", lambda workers, tasks: started.append(workers) or Pool())
    pages = [page(scratch, f"p{i}", [curve(histogram(scratch, f"h{i}", [5.0, 3.0, 4.0, 2.0]))]) for i in range(3)]
    assert backend.draw({"": pages}, {"workers": 4}, lambda line: None) == 0
    assert set(started) == {2}
    started.clear()
    assert backend.draw({"": pages[:1]}, {"workers": 4}, lambda line: None) == 0 and started == []


def test_a_page_mpl_cannot_draw_is_counted_and_said_and_the_rest_are_drawn(scratch):
    """In Paint's exit codes' place: draw() returns the pages not drawn, says each with why, and draws the others."""
    from plots import plot_figures
    good = page(scratch, "good", [curve(histogram(scratch, "a", [5.0, 3.0, 4.0, 2.0]))])
    bad = page(scratch, "bad", [curve(histogram(scratch, "b", [4.0, 2.0, 3.0, 1.0]))])
    bad.style = {**bad.style, "output": {**bad.style["output"], "font": object()}}      # nothing mpl can set
    said: list[str] = []
    assert plot_figures.mpl().draw({"": [good, bad]}, {"workers": 1}, said.append) == 1
    assert (scratch / "good.png").is_file() and not (scratch / "bad.png").exists()
    assert any(line.startswith("plot (mpl): bad failed: ") for line in said)
    assert "plot (mpl): 1 of 2 page(s) drawn in 1 page set(s)" in said


def test_a_failed_pages_traceback_is_logged_in_the_drawings_log_folder(scratch):
    """V204: a page mpl cannot draw leaves its traceback in the drawing's log folder (records/<A>/<E>/<R>/logs/plot/),
    named by the page, and the line saying it failed names that log; with no drawing under way (heimdall plot FILE)
    nothing is written."""
    from plots import plot_data
    from plots import plot_figures
    bad = page(scratch, "bad", [curve(histogram(scratch, "b", [4.0, 2.0, 3.0, 1.0]))])
    bad.style = {**bad.style, "output": {**bad.style["output"], "font": object()}}
    logs = scratch / "logs" / "plot"
    token = plot_data._LOGS.set(logs)
    try:
        said: list[str] = []
        assert plot_figures.mpl().draw({"": [bad]}, {"workers": 1}, said.append, plot_data.page_log) == 1
    finally:
        plot_data._LOGS.reset(token)
    log = logs / "bad.log"
    assert "Traceback (most recent call last)" in log.read_text(encoding="utf-8")
    assert any(line.startswith("plot (mpl): bad failed: ") and line.endswith(f"(log: {log})") for line in said), said
    said.clear()
    assert plot_figures.mpl().draw({"": [bad]}, {"workers": 1}, said.append, plot_data.page_log) == 1
    assert not any("(log: " in line for line in said)


# ── colours and alphas ───────────────────────────────────────────────────────────────────────────

def test_a_heat_map_is_drawn_in_heat_maps_colours(scratch):
    """The heat map in viridis (the default) and in cividis: both drawn, and the two differ."""
    import numpy as np
    viridis, cividis = (pixels(heat_drawn(scratch, f"heat_{m}", {"heat": {"map": m}})) for m in ("viridis", "cividis"))
    assert viridis.shape == cividis.shape and (np.abs(viridis - cividis).sum(axis=2) > 30).any()


def band_pixels(png: Path, alpha: float) -> int:
    """How many pixels are pure blue laid at `alpha` over the white page, coarsely: (255(1-a), 255(1-a), 255)."""
    import numpy as np
    rgb, level = pixels(png).astype(float), 255 * (1 - alpha)
    return int(np.sum((abs(rgb[..., 0] - level) < 8) & (abs(rgb[..., 1] - level) < 8) & (rgb[..., 2] > 245)))


def test_an_envelope_is_drawn_at_band_alpha_in_the_frame_and_the_ratio(scratch, monkeypatch):
    """The envelope (a curve's band members) is a fill_between in both panels; each carries the style's band_alpha."""
    from matplotlib.collections import PolyCollection
    from plots import plot_figures
    a = histogram(scratch, "a", [5.0, 0.0, 0.0, 2.0], entries=[50, 0, 0, 20])
    b = histogram(scratch, "b", [4.0, 0.0, 3.0, 1.0], entries=[40, 0, 3, 10])
    made = page(scratch, "band", [curve(a, "a", band=[{"yoda": str(b), "path": PATH}])],
                keys={"ratio": True, "auto_range": True}, style={"curves": {"band_alpha": 0.5}})
    backend, figures = plot_figures.mpl(), []
    real = backend._figure
    monkeypatch.setattr(backend, "_figure", lambda *args: figures.append(real(*args)) or figures[-1])
    backend._page(made, {})
    (figure,) = figures
    alphas = [[c.get_alpha() for c in ax.collections if isinstance(c, PolyCollection)] for ax in figure.axes]
    assert [set(x) for x in alphas if x] == [{0.5}, {0.5}]           # the frame's and the ratio's (a fill per run of bins)


def flat(where: Path, name: str, style: dict, look: dict | None = None) -> Path:
    """A flat blue curve without error bars into a PNG, `style` over base.toml and `look` its own."""
    line = histogram(where, f"flat_{name}", [4.0, 4.0, 4.0, 4.0], errors=[0.0] * 4)
    style = {**style, "curves": {"errors": "none", **style.get("curves", {})}}      # no bar over the step
    return drawn(where, name, [curve(line, "flat", **({"style": look} if look else {}))],
                 keys={"y_range": [0.0, 5.0]}, style=style)


@pytest.mark.parametrize("name, style, look, alpha, other", [
    ("own", {"curves": {"palette": ["#0000FF80"], "width": 6.0}}, None, 128 / 255, 1.0),      # the colour's own
    ("over", {"curves": {"palette": ["#0000FF80"], "width": 6.0, "alpha": 0.25}}, None, 0.25, 128 / 255),
    ("look", {"curves": {"palette": ["#0000FF80"], "width": 6.0, "alpha": 0.25}}, {"alpha": 0.75}, 0.75, 0.25),
    ("fill", {"curves": {"palette": ["#0000FF"], "fill": "zero", "fill_alpha": 0.6}}, None, 0.6, 128 / 255),
    ("fill_own", {"curves": {"palette": ["#0000FF80"], "fill": "zero"}}, None, 128 / 255, 0.6),
    ("fill_look", {"curves": {"palette": ["#0000FF80"], "fill": "zero", "fill_alpha": 0.9}}, {"fill_alpha": 0.25},
     0.25, 0.9),                                   # (0.6 is the line at 0.5 over this fill)
])
def test_a_curve_is_drawn_at_its_alpha_by_one_rule(scratch, name, style, look, alpha, other):
    """Round 08 P2.6: a line's (or a fill's) alpha is its own key; else the style's, where a layer above base.toml sets
    it; else its colour's aa / 255; else base.toml's: the blue at that alpha over the white page."""
    png = flat(scratch, name, style, look)
    assert band_pixels(png, alpha) > 300 and band_pixels(png, other) < 50


@pytest.mark.parametrize("ground, corner", [("none", 0), ("#ff000080", 128), ("#00ff00", 255)])
def test_a_png_keeps_the_backgrounds_alpha(scratch, ground, corner):
    """Round 08 P3.1: page.background fills the page: "none" leaves a PNG's corners transparent, an aa translucent."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    png = flat(scratch, f"ground_{ground.strip('#')}", {"output": {"dpi": 300, "background": ground}})
    rgba = np.asarray(Image.open(png).convert("RGBA"), dtype=int)
    assert abs(rgba[2, 2, 3] - corner) <= 2 and rgba[2, 2, 3] == rgba[-3, -3, 3]
    if corner:
        assert abs(rgba[2, 2, :3] - np.array([int(ground[i:i + 2], 16) for i in (1, 3, 5)])).max() <= 2
    assert (rgba[..., 3] == 255).sum() > 500             # the frame and the curve stay opaque over any background


def test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said(scratch):
    """Round 08 P4.1, P4.2: the default palette, `distinct`, by name in base.toml, is resolved from
    framework/plot/palettes.toml: twelve curves stroke its first twelve colours; past a palette's length it is served
    again from its start, and mpl says so (a palette of twelve, `rainbow`, with thirteen curves). Counts are read
    from palettes.toml."""
    from plots import plot_figures
    from plots import plot_style
    curves = [curve(histogram(scratch, f"c{n:02d}", [4.0 + n, 9.0, 16.0, 9.0])) for n in range(13)]
    stroked, said = {}, {}
    for count, style in ((12, None), (13, {"curves": {"palette": "rainbow"}})):
        lines: list[str] = []
        made = page(scratch, f"palette_{count}", curves[:count], style=style, fmt="svg")
        assert plot_figures.mpl().draw({"": [made]}, {"workers": 1}, lines.append) == 0, lines
        text = (scratch / f"palette_{count}.svg").read_text(encoding="utf-8")
        stroked[count], said[count] = {c.lower() for c in re.findall(r'stroke[=:]\s*"?(#[0-9a-fA-F]{6})', text)}, "\n".join(lines)
    distinct = {c.lower() for c in plot_style.palettes()["distinct"][:12]}
    assert distinct <= stroked[12] and "served again" not in said[12]
    held = len(plot_style.palettes()["rainbow"])
    assert f"13 curves take the palette 'rainbow', which holds {held}: served again from its start" in said[13]


# ── the page's shape: aspect, scales, fills ──────────────────────────────────────────────────────

@pytest.mark.parametrize("ratio", [False, True])
def test_page_aspect_sets_the_height_from_the_frames_width(scratch, ratio):
    """Round 08 P3.1: output.aspect with output.size = [width, "auto"]: the page as tall as a main frame aspect times its
    width needs, with the margins and a ratio pad (ratio.heights, ratio.gap points apart)."""
    from plots import plot_style
    Image = pytest.importorskip("PIL.Image")
    line = histogram(scratch, f"aspect_{ratio}", [4.0, 4.0, 4.0, 4.0], errors=[0.0] * 4)
    png = drawn(scratch, f"aspect_{ratio}", [curve(line, "flat")], data=curve(line, "data"), keys={"ratio": ratio},
                style={"output": {"size": [4.0, "auto"], "aspect": 0.75}})
    base = plot_style.base_style()
    m, r = base["output"]["margins"], base["ratio"]
    frame = 0.75 * 4.0 * (1 - m["left"] - m["right"])
    tall = frame * sum(r["heights"]) / r["heights"][0] + r["gap"] / 72 if ratio else frame
    assert Image.open(png).size == (400, pytest.approx(100 * tall / (1 - m["top"] - m["bottom"]), abs=1))


@pytest.mark.parametrize("scale, values", [
    ("symlog", [-80.0, -2.0, 3.0, 90.0]),                   # both signs, across the linear part
    ("logit", [0.01, 0.2, 0.7, 0.99]),                      # fractions, near both ends
])
def test_symlog_and_logit_axes_are_drawn(scratch, scale, values):
    """Round 08 P3.3: axes.y.scale = "symlog" or "logit" draws the page, on its own axis, unlike its linear one; a
    logit axis's ends are inside (0, 1), the engine's."""
    import numpy as np
    from plots import plot_figures
    line = histogram(scratch, scale, values, errors=[0.05 * abs(v) for v in values])
    shown = {}
    for kind in ("linear", scale):
        made = page(scratch, f"{scale}_{kind}", [curve(line, scale)], data=curve(line, "data"), keys={"ratio": True},
                    style={"output": {"dpi": 50}, "axes": {"y": {"scale": kind}}})
        plot_figures.mpl()._page(made, {})
        shown[kind] = (pixels(scratch / f"{scale}_{kind}.png"), made.computed)
    (linear, _), (drawn_, numbers) = shown["linear"], shown[scale]
    assert linear.shape == drawn_.shape and (np.abs(linear - drawn_).sum(axis=2) > 30).any()
    if scale == "logit":
        assert 0 < numbers.y.lo < values[0] and values[-1] < numbers.y.hi < 1 and not numbers.y_tool


def frame_of(rgb) -> tuple[int, int, int, int]:
    """The frame's left, right, top and bottom pixels: the columns and rows that are grey or black (not white, not a
    colour) over half the page; mpl's frame is a light grey where it meets a fill, and near black but tinted where a
    fill overlaps a thin one."""
    import numpy as np
    dark = ((rgb.max(axis=2) - rgb.min(axis=2) < 20) & (rgb.sum(axis=2) < 690)) | (rgb.max(axis=2) < 60)
    columns, rows = np.flatnonzero(dark.sum(axis=0) > 0.5 * rgb.shape[0]), np.flatnonzero(dark.sum(axis=1) > 0.5 * rgb.shape[1])
    return columns[0], columns[-1], rows[0], rows[-1]


def shaded_bins(png: Path, edges, x_range) -> list[bool]:
    """Whether each bin is shaded just inside the frame's bottom edge: most of a patch a third of the way across it
    (off its centre's error bar and the axis's ticks) is bluer than the white page."""
    import numpy as np
    rgb = pixels(png)
    left, right, _, bottom = frame_of(rgb)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        column = round(left + (lo + 0.35 * (hi - lo) - x_range[0]) / (x_range[1] - x_range[0]) * (right - left))
        patch = rgb[bottom - 12:bottom - 1, column - 2:column + 3]
        out.append(bool(np.mean(patch[..., 2] - patch[..., 0] > 30) > 0.5))
    return out


@pytest.mark.parametrize("to", ["axis", "zero"])
def test_a_fill_shades_its_bins_and_a_voided_bin_is_a_gap(scratch, to):
    """A curve with bins 2 and 3 voided (no entries), filled: bins 1 and 4 are shaded inside the frame's bottom edge,
    and 2 and 3 are not."""
    from plots import plot_figures
    edges = (0.0, 1.0, 2.0, 3.0, 4.0)
    line = histogram(scratch, "a", [5.0, 0.0, 0.0, 2.0], entries=[50, 0, 0, 20])
    look = {"colour": "#0000FF", "fill": to, "fill_alpha": 0.5}
    made = page(scratch, f"filled_{to}", [curve(line, "a", raw="/RAW" + PATH, style=look)],
                keys={"auto_range": True, "min_entries": 10})
    plot_figures.mpl()._page(made, {})
    assert made.ranges["voided"] == [2, 3]                             # 1-based, as ranges.json says them
    x = (made.computed.x.lo, made.computed.x.hi)
    assert shaded_bins(scratch / f"filled_{to}.png", edges, x) == [True, False, False, True]


# ── seven title slots ────────────────────────────────────────────────────────────────────────────

def titled(where: Path, histograms: list[Path], titles: dict, name: str, *, legend="top-right", ratio=True):
    """A page of two curves (the second the first's ratio), with `titles`: its PNG as an array."""
    return pixels(drawn(where, name, [curve(h) for h in histograms], keys={"ratio": ratio, **({"titles": titles} if titles else {})},
                        style={"legend": {"position": legend}}))


def ink_box(a, b) -> tuple[int, int, int, int]:
    """Where two drawings of one layout differ: left, right, top, bottom pixels. A page saved to its ink's extent
    (mpl's bbox_inches="tight") can round a pixel apart when one text is blanked: the two are compared where both are."""
    import numpy as np
    assert abs(a.shape[0] - b.shape[0]) <= 1 and abs(a.shape[1] - b.shape[1]) <= 1, (a.shape, b.shape)
    h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
    a, b = a[:h, :w], b[:h, :w]
    ys, xs = np.nonzero(np.abs(a - b).sum(axis=2) > 60)
    assert len(xs), "no difference"
    return xs.min(), xs.max(), ys.min(), ys.max()


def frame_rows(rgb) -> list[float]:
    """The rows of the frames' horizontal edges, top to bottom: the main frame's top, the joint, the ratio's bottom."""
    import numpy as np
    dark = (rgb.max(axis=2) - rgb.min(axis=2) < 20) & (rgb.sum(axis=2) < 690)
    rows = np.flatnonzero(dark.sum(axis=1) > 0.5 * rgb.shape[1])
    groups = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)
    return [float(g.mean()) for g in groups]


@pytest.fixture
def two(scratch) -> list[Path]:
    return [histogram(scratch, "a", [5.0, 3.0, 4.0, 2.0]), histogram(scratch, "b", [4.0, 2.0, 3.0, 1.0])]


@pytest.mark.parametrize("legend", ["top-right", "out-right"])
def test_all_seven_titles_are_drawn_where_named_and_none_is_cut(scratch, two, legend):
    """Each slot's ink (the page with all seven against it with that one a space: one layout) is where it is named:
    the top three above the frame, at its left, centre and right; the right four in one column past the frame, an
    out-right legend past them (frame, titles, colour bar, legend: the developer's, 2026-12-09), turned to read down, hung from the frame's top, at its middle, up from its bottom and at the
    ratio pad's middle. No ink touches the page's edge."""
    import numpy as np
    every = titled(scratch, two, TITLES, "all", legend=legend)
    box = {slot: ink_box(every, titled(scratch, two, {**TITLES, slot: " "}, slot, legend=legend)) for slot in TITLES}
    left, right, *_ = frame_of(every)
    top, joint, foot = frame_rows(every)[0], frame_rows(every)[1], frame_rows(every)[-1]
    for slot in ("top_left", "top_center", "top_right"):
        assert box[slot][3] < top, slot                                             # above the frame
    assert abs(box["top_left"][0] - left) <= 6 and box["top_right"][1] >= right - 6
    assert left < 0.5 * (box["top_center"][0] + box["top_center"][1]) < right
    assert box["top_left"][1] < box["top_center"][0] and box["top_center"][1] < box["top_right"][0]
    side = [box[s] for s in ("right_up", "right_middle", "right_bottom", "right_ratio")]
    rest = np.abs(every - 255).sum(axis=2) > 60
    for x0, x1, y0, y1 in side:
        rest[y0:y1 + 1, x0:x1 + 1] = False
    assert all(b[0] > right and b[3] - b[2] > b[1] - b[0] for b in side)          # past the frame, turned
    assert max(b[0] for b in side) - min(b[0] for b in side) <= 5                 # one column, but for a descender
    columns = np.flatnonzero(rest[int(top):int(foot)].any(axis=0))
    near, far = min(b[0] for b in side), max(b[1] for b in side)
    if legend == "out-right":                                                      # next to the frame, the legend
        assert not rest[int(top):int(foot), near:far + 1].any() and columns.max() > far   # past them
        assert columns[columns < near].max() < columns[columns > far].min()
    else:
        assert near > columns.max()                                                # past all else
    middle = lambda b: 0.5 * (b[2] + b[3])
    assert abs(box["right_up"][2] - top) <= 6 and abs(box["right_bottom"][3] - joint) <= 6
    assert abs(middle(box["right_middle"]) - 0.5 * (top + joint)) <= 6
    assert abs(middle(box["right_ratio"]) - 0.5 * (joint + foot)) <= 6
    ink = np.abs(every - 255).sum(axis=2) > 60
    assert not (ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any())   # none cut


def test_right_ratio_titles_nothing_on_a_page_without_a_ratio_pad(scratch, two):
    import numpy as np
    plain = titled(scratch, two, {}, "plain", ratio=False)
    assert np.array_equal(plain, titled(scratch, two, {"right_ratio": "ratio"}, "lone", ratio=False))


def test_the_top_titles_are_anchored_to_the_frame_beside_an_outside_legend(scratch, two):
    """Round 08 P2.3: with an out-right legend, top_right ends at the frame's right edge and top_left starts at its
    left (Paint once anchored them past the legend's column), to 6 px at 100 dpi."""
    titles = {"top_left": "top left", "top_right": "top right"}
    every = titled(scratch, two, titles, "anchored", legend="out-right")
    left, right, *_ = frame_of(every)
    tl = ink_box(every, titled(scratch, two, {**titles, "top_left": " "}, "no_left", legend="out-right"))
    tr = ink_box(every, titled(scratch, two, {**titles, "top_right": " "}, "no_right", legend="out-right"))
    assert abs(tl[0] - left) <= 6 and abs(tr[1] - right) <= 6, (left, right, tl, tr)


def test_no_drawer_imports_pyplot():
    """Round 25 P4.2: pages and views are drawn on a `Figure` of their own (no pyplot, so no global figure manager
    and nothing to close); a page's rcParams are a context's, never pyplot's global ones."""
    import ast
    root = Path(__file__).resolve().parents[2] / "framework3" / "painter"
    imported = {}
    for path in [*root.glob("mpl/*.py"), *root.glob("figures/bars*.py"), *root.parent.glob("plots/summary/summary_*.py")]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [f"{node.module}.{a.name}" for a in node.names] if isinstance(node, ast.ImportFrom) and node.module else []
            if any(n.startswith("matplotlib.pyplot") for n in names):
                imported[path.name] = names
    assert not imported, imported


def test_one_tick_grammar_for_every_axis():
    """Round 25 P4.4: `ticks` "auto", { count = N } (at most N a round step apart) or { interval = x }, the key written
    last winning in one table; `minor` the gaps a step is cut into (0: none; "auto": 5 under a table), the same for
    axes.x, axes.y and the ratio pad (ratio.ticks, ratio.minor)."""
    import matplotlib as mpl
    from painter.mpl import backend
    fig = backend.new_figure(4.0, 3.0, 50.0)
    ax = fig.add_subplot()
    ax.set_xlim(0.0, 10.0)
    seen = lambda locs: [float(v) for v in locs if 0.0 <= v <= 10.0]       # noqa: E731 (a locator marks past the view)
    backend._ticks(ax.xaxis, {"count": 4}, "auto", (0.0, 10.0), "linear")  # 10 / 4 = 2.5: the round step is 5
    assert seen(ax.xaxis.get_majorticklocs()) == [0.0, 5.0, 10.0]
    assert isinstance(ax.xaxis.get_minor_locator(), mpl.ticker.AutoMinorLocator)
    assert len(seen(ax.xaxis.get_minorticklocs())) == 8                   # 5 gaps a step: 4 minor ticks in each
    backend._ticks(ax.xaxis, {"interval": 2.5}, 0, (0.0, 10.0), "linear")
    assert seen(ax.xaxis.get_majorticklocs()) == [0.0, 2.5, 5.0, 7.5, 10.0]
    assert isinstance(ax.xaxis.get_minor_locator(), mpl.ticker.NullLocator)
    backend._ticks(ax.xaxis, {"interval": 2.5, "count": 2}, 0, (0.0, 10.0), "linear")    # count, written last, wins
    assert seen(ax.xaxis.get_majorticklocs()) == [0.0, 5.0, 10.0]
    with pytest.raises(ValueError, match="at most 99"):
        backend._ticks(ax.xaxis, {"interval": 0.01}, 0, (0.0, 10.0), "linear")
    ax.set_yscale("log")
    ax.set_ylim(1.0, 1e3)
    before = type(ax.yaxis.get_major_locator())
    backend._ticks(ax.yaxis, {"count": 4}, "auto", (1.0, 1e3), "log")      # a log axis keeps its decades
    assert type(ax.yaxis.get_major_locator()) is before


@pytest.mark.parametrize("layers, drawn", [
    ([{"count": 12}, {"interval": 0.1}], {"interval": 0.1}),             # a later layer's interval overrides a count
    ([{"interval": 0.1}, {"count": 5}], {"count": 5}),                   # and a count an interval
    ([{"count": 12, "interval": 0.1}, {"count": 5}], {"count": 5}),
    ([{"count": 5, "interval": 0.2}], {"interval": 0.2}),                 # in one table, the key written last
    ([{"interval": 0.2, "count": 5}], {"count": 5}),
    ([{"count": 5}, "auto"], "auto"),                                     # "auto" overrides both
    (["auto", {"interval": 0.5}], {"interval": 0.5}),
])
def test_ticks_set_last_win_whole(layers, drawn):
    """Round 25: an axis's ticks are one value, never merged key by key: whichever of count and interval is set last
    wins, in the style's layers and in the page keys' (a set's over [plot]'s)."""
    from plots import plot_pages
    from plots import plot_style
    styled = plot_style.style_of(*({"ratio": {"ticks": t}, "axes": {"y": {"ticks": t}}} for t in layers))
    assert styled["ratio"]["ticks"] == styled["axes"]["y"]["ticks"] == drawn
    paged: dict = {"axes": {"x": {"ticks": "auto"}}}
    for t in layers:
        paged = plot_pages.layered(paged, {"axes": {"x": {"ticks": t}}})
    assert paged["axes"]["x"]["ticks"] == drawn


@pytest.mark.parametrize("heatmap", [False, True])
def test_the_grid_is_drawn_under_the_frame_and_the_axes(scratch, heatmap):
    """Round 25: the grid lies below the frame's lines and the axes' ticks and labels (over a heat map's cells, under
    a curve page's lines), drawn at the ticks the axis has when the page is drawn; matplotlib's own gridlines are off."""
    from painter.mpl import backend
    from plots import plot_style
    style = plot_style.base_style()
    style["axes"]["grid"] = "both"
    fig = backend.new_figure(4.0, 3.0, 50.0)
    ax = fig.add_subplot()
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 3.0)
    backend._axes(ax, None, {"heatmap": heatmap}, style)
    grids = [a for a in ax.get_children() if type(a).__name__ == "Grid"]
    assert len(grids) == 2
    below = min(min(s.get_zorder() for s in ax.spines.values()), ax.xaxis.get_zorder(), ax.yaxis.get_zorder())
    assert all(g.get_zorder() < below for g in grids)
    assert not any(line.get_visible() for t in ax.xaxis.get_major_ticks() for line in [t.gridline])
    fig.savefig(scratch / f"grid_{heatmap}.png")                         # the grid draws at the drawing's ticks


def test_the_grid_draws_the_major_lines_and_with_both_the_minor_too():
    """axes.grid none, major, both: each draws more than the one before, pixel for pixel (the minor lines are
    #f9f9f9, too near white for a coarse comparison)."""
    import matplotlib
    import numpy as np
    from painter.mpl import backend
    from plots import plot_style

    def frame(grid: str):
        style = plot_style.base_style()
        style["axes"]["grid"] = grid
        with matplotlib.rc_context(backend._rc(style)):
            fig = backend.new_figure(4.0, 3.0, 50.0)
            ax = fig.add_subplot()
            ax.set_xlim(0.0, 10.0)
            ax.set_ylim(0.0, 3.0)
            backend._axes(ax, None, {}, style)
            fig.canvas.draw()
            return np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    none, major, both = frame("none"), frame("major"), frame("both")
    assert (none != major).any(axis=2).sum() > 100 and (major != both).any(axis=2).sum() > 100


def embedded_truetype(pdf: bytes) -> bool:
    """A PDF whose fonts are embedded as TrueType (/FontFile2), none as Type 3, and no creation date."""
    return b"/FontFile2" in pdf and b"/Type3" not in pdf and b"/CreationDate" not in pdf


def test_a_pages_pdf_embeds_its_fonts_as_truetype_and_is_undated(scratch):
    """Round 25 P4.5 (Q9, Q17): `pdf.fonttype` 42, the text a PDF reader can select and search, not Type 3 glyphs."""
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n, raw="/RAW" + PATH) for n in ("MSTW", "NNLO")]
    assert embedded_truetype(drawn(scratch, "fonts", curves, fmt="pdf").read_bytes())


def test_a_frame_keeps_one_hierarchy_of_layers(scratch, monkeypatch):
    """The developer's word (round 25): the frame (its lines, ticks, labels, titles) over the data, the data over the
    curves, the curves over the fills, the fills over the grid; the legend over all. Eighteen curves: the last of
    them still under the data (5 + k once put a sixteenth over it)."""
    import matplotlib.collections as mc
    import matplotlib.lines as ml
    from painter.mpl import backend
    seen = []
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: seen.append(fig))
    curves = [curve(LEGACY / f"mini_27x920_ep_{('MSTW', 'NNLO')[k % 2]}.yoda", f"c{k}", raw="/RAW" + PATH)
              for k in range(18)]
    data = curve(LEGACY / "mini_27x920_ep_MSTW.yoda", "data", raw="/RAW" + PATH)
    drawn(scratch, "layers", curves, data=data, keys={"ratio": True}, style={"curves": {"fill": "zero"}})
    fig = seen[0]
    L = backend.LAYER
    for ax in fig.axes:
        frame = {p.get_zorder() for p in (ax.xaxis, ax.yaxis, *ax.spines.values())}
        assert frame == {L["frame"]}
        drawn_in = [a for a in ax.get_children() if isinstance(a, (ml.Line2D, mc.Collection)) and a.get_visible()]
        bands = sorted(L.values()) + [float("inf")]
        band = {z: max(b for b in bands if b <= z) for z in {a.get_zorder() for a in drawn_in}}   # a layer up to the next
        assert drawn_in and set(band.values()) <= {L["fill"], L["curves"], L["data"]}, band        # errorbar's markers: +0.1
        grids = [a for a in ax.get_children() if type(a).__name__ == "Grid"]
        assert grids and all(g.get_zorder() == L["grid"] < min(band) for g in grids)
        assert len([z for z, b in band.items() if b == L["curves"]]) == 18     # a layer each, in both pads
    legends = [a for ax in fig.axes for a in ax.get_children() if type(a).__name__ == "Legend"] + fig.legends
    assert legends and all(g.get_zorder() == L["legend"] for g in legends)
    assert list(L.values()) == sorted(L.values())               # the table is bottom to top


def test_a_log_ratio_pad_marks_1_2_and_5_a_decade_as_numbers(scratch, monkeypatch):
    """ratio.scale = "log": the pad's y is log, its window above 0, its labels 0.5, 1, 2 as numbers."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n, raw="/RAW" + PATH) for n in ("MSTW", "NNLO")]
    data = curve(LEGACY / "mini_27x920_ep_MSTW.yoda", "data", raw="/RAW" + PATH)
    drawn(scratch, "logratio", curves, data=data, keys={"ratio": True},
          style={"ratio": {"scale": "log", "range": [0.5, 2.0]}})         # its limits' 0: log_limits' floor
    rax = seen[0].axes[1]
    assert rax.get_yscale() == "log"
    lo, hi = rax.get_ylim()
    from plots import plot_style
    assert plot_style.base_style()["ratio"]["log_limits"][0] <= lo <= 0.5 and hi >= 2.0    # log_limits' floor for 0
    seen[0].canvas.draw()
    shown = [t.get_text() for t in rax.yaxis.get_majorticklabels() if t.get_text()]
    assert {"0.5", "1", "2"} <= set(shown), shown


def test_columns_give_the_datas_entry_a_row_of_its_own():
    """legend.data_marker "special" (the developer's word, round 25): matplotlib fills columns top to bottom, so the
    data's entry heads the first, blanks head the others, the curves below in their order; "common" leaves them."""
    from painter.mpl import backend
    handles, labels = list("Dabcde"), ["data", "a", "b", "c", "d", "e"]
    shown, named = backend._columns(handles, labels, 3, True)
    assert named == ["data", "a", "b", "", "c", "d", "", "e", ""]          # 3 columns of 3: the data's row alone
    assert backend._columns(handles, labels, 3, False) == (handles, labels)
    assert backend._columns(handles, labels, 1, True) == (handles, labels)    # one column: nothing to share


@pytest.mark.parametrize("marker, alone", [("special", True), ("common", False)])
def test_an_outside_legends_data_row_is_its_own_when_special(scratch, monkeypatch, marker, alone):
    from painter.mpl import backend
    seen = []
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: seen.append(fig))
    curves = [curve(LEGACY / f"mini_27x920_ep_{('MSTW', 'NNLO')[k % 2]}.yoda", f"curve {k}", raw="/RAW" + PATH)
              for k in range(4)]
    data = curve(LEGACY / "mini_27x920_ep_MSTW.yoda", "data", raw="/RAW" + PATH)
    drawn(scratch, f"columns_{marker}", curves, data=data, keys={"ratio": True},
          style={"legend": {"position": "out-bottom", "data_marker": marker}})
    fig = seen[0]
    fig.canvas.draw()
    legend = fig.legends[-1]
    assert legend._ncols > 1                                               # several columns fit
    rows = {}
    for text in legend.get_texts():
        if text.get_text():
            rows.setdefault(round(text.get_window_extent().y0), []).append(text.get_text())
    data_row = next(r for r in rows.values() if "data" in r)
    assert (data_row == ["data"]) is alone


@pytest.mark.parametrize("gap", [0.0, 4.0])
def test_edge_labels_rest_inside_their_pad(scratch, monkeypatch, gap):
    """Round 27 P5a.1 (the developer's item 1): axes.edge_labels "inside", the default: every y tick label of either pad
    lies within its pad (one on the edge rests on it), joined or apart; the edge's labels are drawn, none dropped."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n, raw="/RAW" + PATH) for n in ("MSTW", "NNLO")]
    drawn(scratch, f"edges{gap:g}", curves, keys={"ratio": True}, style={"ratio": {"gap": gap, "range": [0.5, 1.5]}})
    fig = seen[0]
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    edged = 0
    for ax in fig.axes:
        box = ax.get_window_extent(renderer)
        lo, hi = ax.get_ylim()
        for tick in ax.yaxis.get_major_ticks():
            label = tick.label1
            if not (label.get_visible() and label.get_text() and lo <= tick.get_loc() <= hi):
                continue
            extent = label.get_window_extent(renderer)
            assert box.y0 - 0.5 <= extent.y0 and extent.y1 <= box.y1 + 0.5, (ax, label.get_text())
            edged += tick.get_loc() in (lo, hi)
    assert edged >= 2                                     # the main pad's lowest and the ratio pad's ends, drawn


def test_edge_labels_drop_keeps_the_joints_old_look(scratch, monkeypatch):
    """axes.edge_labels "drop": a joined pad's ratio top is cut below its window, as before round 27."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n, raw="/RAW" + PATH) for n in ("MSTW", "NNLO")]
    for how in ("drop", "inside"):
        drawn(scratch, f"edges{how}", curves, keys={"ratio": True},
              style={"ratio": {"gap": 0.0, "range": [0.5, 1.5]}, "axes": {"edge_labels": how}})
    dropped, inside = (fig.axes[1].get_ylim()[1] for fig in seen)
    assert dropped < inside


def test_a_grid_is_chosen_per_axis_and_pad_in_its_own_look():
    """Round 27 P5a.2 (item 5): axes.x.grid, axes.y.grid and ratio.grid, each none | major | both, "auto" axes.grid's;
    axes.grid_look's colour, width, style and alpha per major and minor; ratio.unity a line at 1."""
    from painter.mpl import backend
    from plots import plot_style
    style = plot_style.style_of({"axes": {"grid": "none", "y": {"grid": "both"},
                                          "grid_look": {"minor": {"colour": "#ff0000", "width": 1.5, "style": "dashed"}}},
                                 "ratio": {"grid": "major", "unity": True}})
    fig = backend.new_figure(4.0, 3.0, 50.0)
    ax, rax = fig.add_subplot(211), fig.add_subplot(212)
    for a in (ax, rax):
        a.set_xlim(0.0, 10.0)
        a.set_ylim(0.0, 3.0)
    backend._axes(ax, rax, {}, style)
    fig.canvas.draw()

    def grids(a):
        return [g for g in a.get_children() if type(g).__name__ == "Grid"]
    assert len(grids(ax)) == 2 and len(grids(rax)) == 1               # main: y major and minor; ratio: y major; no x
    seen = []
    from matplotlib.collections import LineCollection
    real = LineCollection.draw
    try:
        LineCollection.draw = lambda self, r: (seen.append(self), real(self, r))[1]
        fig.canvas.draw()
    finally:
        LineCollection.draw = real
    red = [c for c in seen if tuple(c.get_edgecolor()[0][:3]) == (1.0, 0.0, 0.0)]
    assert red and red[0].get_linewidth()[0] == 1.5 and red[0].get_linestyle()[0][1] is not None    # dashed
    assert not any(all(abs(seg[0][0] - seg[1][0]) < 1e-12 for seg in c.get_segments()) and c.get_segments() for c in seen
                   if c.get_transform() == ax.get_xaxis_transform())                                 # no x lines
    assert any(abs(line.get_ydata()[0] - 1.0) < 1e-12 for line in rax.get_lines())                   # the line at 1


def _discrete(where: Path, name: str, axis, values) -> Path:
    yoda = pytest.importorskip("yoda")
    h = yoda.BinnedHisto1D(list(axis), PATH)
    for edge, value in zip(axis, values):
        h.fill(edge, value)
    target = where / f"{name}.yoda"
    yoda.write([h], str(target))
    return target


@pytest.mark.parametrize("names, turned", [(["pp", "pA", "AA"], 0),
                                           ([f"a long category name {i}" for i in range(8)], 45)])
def test_a_categorical_axis_names_each_bin_and_turns_names_that_collide(scratch, monkeypatch, names, turned):
    """Round 27 P5a.3 (item 7): a BinnedHisto<s> is drawn with a tick per category at its bin's centre, named;
    category_rotation "auto": 0, or 45 where neighbours' names would overlap."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    yoda = _discrete(scratch, f"cat{len(names)}", names, [float(i + 1) for i in range(len(names))])
    drawn(scratch, f"cat{len(names)}", [curve(yoda, "c")])
    ax = seen[0].axes[0]
    assert ax.get_xticks().tolist() == [float(i) for i in range(len(names))]
    assert [t.get_text() for t in ax.get_xticklabels()] == names
    assert {t.get_rotation() for t in ax.get_xticklabels()} == {turned}
    assert ax.get_xlim() == (-0.5, len(names) - 0.5)


def test_an_integer_axis_draws_where_its_rule_says_and_measures_alike(scratch, monkeypatch):
    """Round 27 P5a.4 (item 8, Q13): axes.x.integer centre, left, right draw value n at [n−½, n+½), [n, n+1), (n−1, n];
    the ticks are integers; the statistics are the same under all three."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    yoda = _discrete(scratch, "ints", [1, 2, 5], [1.0, 3.0, 4.0])
    stats, spans = set(), []
    for rule, shift in (("centre", 0.0), ("left", 0.5), ("right", -0.5)):
        made = page(scratch, f"int_{rule}", [curve(yoda, "c")], style={"axes": {"x": {"integer": rule}}})
        stats.add(made.computed.to_stats_json().replace(f"int_{rule}", "p"))
        from plots import plot_figures
        plot_figures.mpl()._page(made, {})
        ax = seen[-1].axes[0]
        spans.append(ax.get_xlim())
        assert ax.get_xlim() == (0.5 + shift, 5.5 + shift)
        assert all(float(t).is_integer() for t in ax.get_xticks())
    assert len(stats) == 1 and len(set(spans)) == 3


def _legend_of(scratch, monkeypatch, name, legend_style, position="top-right"):
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n) for n in ("MSTW", "NNLO")]
    drawn(scratch, name, curves, keys={"legend_header": "A header"},
          style={"legend": {"position": position, **legend_style}})
    fig = seen[0]
    fig.canvas.draw()
    legends = [a for a in fig.axes[0].get_children() + fig.legends if type(a).__name__ == "Legend" and a.get_visible()]
    return fig, legends[0]


@pytest.mark.parametrize("gap", [2.0, 12.0])
@pytest.mark.parametrize("position", ["top-right", "out-right"])
def test_legend_header_gap_is_the_points_between_the_header_and_the_first_entry(scratch, monkeypatch, gap, position):
    """Round 28 P5b.1 (item 10): legend.header_gap, in points, between the header's line and the first entry's, ±0.5 pt;
    in the frame and outside it."""
    fig, legend = _legend_of(scratch, monkeypatch, f"hg{gap:g}{position}", {"header_gap": gap}, position)
    renderer = fig.canvas.get_renderer()
    header = legend.get_title().get_window_extent(renderer)
    first = legend.get_texts()[0].get_window_extent(renderer)
    rows = legend._legend_handle_box.get_window_extent(renderer)
    assert first.y1 <= rows.y1 + 0.5
    assert abs((header.y0 - rows.y1) * 72.0 / fig.dpi - gap) <= 0.5


def test_legend_header_gap_auto_keeps_the_entries_own_gap(scratch, monkeypatch):
    """header_gap "auto", the default: matplotlib's, as before round 28 (labelspacing × the text size)."""
    _, legend = _legend_of(scratch, monkeypatch, "hgauto", {})
    assert legend._legend_box.sep == pytest.approx(legend.labelspacing * legend._fontsize)


def test_legend_scale_doubles_its_sizes_and_spacings(scratch, monkeypatch):
    """Round 28 P5b.2 (item 2, Q14): legend.scale 2 doubles the entries' and header's sizes, the symbol, its gap and
    the header gap."""
    out = {}
    for k in (1.0, 2.0):
        _, legend = _legend_of(scratch, monkeypatch, f"ls{k:g}", {"scale": k, "header_gap": 3.0})
        out[k] = (legend.get_texts()[0].get_fontsize(), legend.get_title().get_fontsize(),
                  legend.handlelength * legend._fontsize, legend.handletextpad * legend._fontsize, legend._legend_box.sep)
        monkeypatch.undo()
    assert out[2.0] == pytest.approx(tuple(2 * v for v in out[1.0]))


def _fills_of(fig):
    from matplotlib.collections import FillBetweenPolyCollection
    return [c for c in fig.axes[0].collections if isinstance(c, FillBetweenPolyCollection)]


@pytest.mark.parametrize("how", ["outline", "hatch://", "hatch:x"])
def test_a_fill_style_draws_the_fill_and_its_legend_box_alike(scratch, monkeypatch, how):
    """Round 28 P5b.3 (item 2, Q14): curves.fill_style outline draws the fill's edge alone, hatch:<pattern> the pattern
    in the fill's colour (3.11's hatchcolor); the legend's box is drawn the same way. A curve's own fill_style wins."""
    import matplotlib.colors as mc
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "fa", [4.0, 3.0, 2.0, 1.0])
    b = histogram(scratch, "fb", [3.0, 2.0, 1.0, 1.0])
    curves = [curve(a, "a", style={"colour": "#ff0000"}), curve(b, "b", style={"colour": "#0000ff", "fill_style": "solid"})]
    drawn(scratch, f"fill{how.replace(':', '').replace('/', 's')}", curves,
          style={"curves": {"fill": "zero", "fill_style": how}, "legend": {"position": "top-right"}})
    fig = seen[0]
    styled, solid = _fills_of(fig)[0], _fills_of(fig)[-1]
    assert mc.to_hex(solid.get_facecolor()[0]) == "#0000ff"                  # the curve's own: solid
    assert len(styled.get_facecolor()) == 0 or styled.get_facecolor()[0][3] == 0.0      # nothing filled
    if how == "outline":
        assert mc.to_hex(styled.get_edgecolor()[0]) == "#ff0000"
    else:
        assert styled.get_hatch() == how[6:] and mc.to_hex(styled.get_hatchcolor()[0]) == "#ff0000"
    box = fig.axes[0].get_legend() or next(a for a in fig.axes[0].get_children() if type(a).__name__ == "Legend")
    patches = [h for h in box.legend_handles if type(h).__name__ == "Rectangle"]
    assert patches and (patches[0].get_hatch() or None) == (how[6:] if how != "outline" else None)


def test_a_stacks_fill_starts_at_the_curve_below(scratch, monkeypatch):
    """curves.stack: the second curve is drawn as the sum, its fill from the first's values, not from 0."""
    import numpy as np
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "sa", [4.0, 3.0, 2.0, 1.0])
    b = histogram(scratch, "sb", [1.0, 1.0, 1.0, 1.0])
    drawn(scratch, "stack", [curve(a, "a"), curve(b, "b")], style={"curves": {"fill": "zero", "stack": True}})
    upper = _fills_of(seen[0])[-1]
    ys = np.concatenate([p.vertices[:, 1] for p in upper.get_paths()])
    assert ys.min() == pytest.approx(1.0) and ys.max() == pytest.approx(5.0)       # from a's lowest to the sum's highest


def _pads_drawn(scratch, monkeypatch, name, pads):
    """A page of curves a and b over data, with these [[plot.pads]], drawn by mpl: its figure."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "pa", [4.0, 3.0, 2.0, 1.0])
    b = histogram(scratch, "pb", [5.0, 3.0, 1.0, 1.0])
    data = curve(histogram(scratch, "pdata", [4.5, 3.0, 1.5, 1.0]), "data")
    drawn(scratch, name, [curve(a, "a"), curve(b, "b")], data=data, keys={"ratio": True, "pads": pads, "x_label": "E"},
          style={"output": {"aspect": 0.75}})
    return seen[0]


def test_three_pads_are_drawn_under_the_frame_each_titled_by_its_reference(scratch, monkeypatch):
    """Round 30 P5d.1: a ratio pad against data, a difference pad against b and a pull pad: four frames sharing x, the x
    title under the lowest alone, each pad's title naming its reference, the pull's window symmetric at least ±3, and
    no ratio pad of ratio.show's besides."""
    fig = _pads_drawn(scratch, monkeypatch, "pads", [{}, {"reference": "b", "curves": ["a"], "kind": "difference"},
                                                    {"kind": "pull", "height": 1.0}])
    ax, ratio, difference, pull = fig.axes
    assert [a.get_ylabel() for a in (ratio, difference, pull)] == ["MC / Data", "− b", "pull vs data"]
    assert [a.get_xlabel() for a in fig.axes] == ["", "", "", "E"]
    assert pull.get_ylim()[0] == -pull.get_ylim()[1] and pull.get_ylim()[1] >= 3.0
    assert difference.get_ylim()[0] == -difference.get_ylim()[1]
    heights = [a.get_position().height for a in fig.axes]
    assert heights[3] == pytest.approx(heights[1] / 2, rel=0.02) and heights[0] > heights[1]
    assert all(a.get_shared_x_axes().joined(ax, a) for a in fig.axes[1:])


def test_pads_edges_rest_inside_each_pad_and_a_pads_range_marks_its_overflow(scratch, monkeypatch):
    """P5d.2: each pad's y labels at its edges rest inside it; a pad's own range gets overflow marks past it (a's
    ratio of 4.0/4.5 over [0, 0.5] marked), none without one."""
    fig = _pads_drawn(scratch, monkeypatch, "pads_edges", [{"range": [0.0, 0.5]}, {"kind": "pull"}])
    fig.canvas.draw()
    for pad in fig.axes[1:]:
        lo, hi = pad.get_ylim()
        aligned = {round(t.get_loc(), 6): t.label1.get_verticalalignment() for t in pad.yaxis.get_major_ticks()}
        assert aligned.get(round(lo, 6), "bottom") == "bottom" and aligned.get(round(hi, 6), "top") == "top"
    marks = lambda a: [line for line in a.lines if not line.get_clip_on()]
    assert marks(fig.axes[1]) and not marks(fig.axes[2])


def _fitted(scratch, monkeypatch, name, fits, pads=()):
    """A page of curve a (falling) over data, with these [[plot.fits]] (and pads), drawn by mpl: its figure and numbers."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "fa", [8.0, 6.0, 4.1, 2.0])
    data = curve(histogram(scratch, "fdata", [8.5, 6.0, 3.5, 2.0]), "data")
    made = page(scratch, name, [curve(a, "a")], data=data, keys={"fits": fits, "pads": list(pads)})
    from plots import plot_figures
    plot_figures.mpl()._page(made, {})
    return seen[0], made.computed


def test_a_fit_is_drawn_dashed_over_its_range_with_its_band_and_its_numbers_in_the_legend(scratch, monkeypatch):
    """Round 31 P5e.2: a pol1 over [0.5, 3.5], drawn dashed in its curve's colour with its ±1σ band; its legend entry its
    label, each parameter and χ²/ndf."""
    fig, numbers = _fitted(scratch, monkeypatch, "fit", [{"model": "pol1", "range": [0.5, 3.5], "draw": "band", "label": "line"}])
    ax = fig.axes[0]
    dashed = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(dashed) == 1 and dashed[0].get_xdata().min() == pytest.approx(0.5) and dashed[0].get_xdata().max() == pytest.approx(3.5)
    assert numbers.fits[0].fit.valid and numbers.method["fits"][0]["model"] == "pol1"
    texts = [t.get_text() for t in (ax.get_legend() or fig.legends[0]).get_texts()]
    assert any(t.startswith("line\nc0 = ") and "χ²/ndf" in t for t in texts)
    assert any(type(c).__name__ in ("PolyCollection", "FillBetweenPolyCollection") for c in ax.collections)


def test_a_fit_in_a_box_and_an_invalid_fit_said_not_drawn(scratch, monkeypatch):
    fig, numbers = _fitted(scratch, monkeypatch, "fit_box", [{"model": "pol1", "show": "box", "label": "boxed"},
                                                            {"model": "pol5", "label": "too many"}])
    ax = fig.axes[0]
    assert len([line for line in ax.lines if line.get_linestyle() == "--"]) == 1
    assert any("fit 2 (too many): not valid" in w for w in numbers.warnings)
    boxes = [a for a in ax.get_children() if type(a).__name__ == "AnchoredText"]
    assert boxes and "boxed\nc0 = " in boxes[0].txt.get_text()


def test_a_pad_takes_a_fit_as_its_reference(scratch, monkeypatch):
    fig, numbers = _fitted(scratch, monkeypatch, "fit_pad", [{"model": "pol1", "label": "line"}],
                           pads=[{"reference": "fit:line", "kind": "pull"}])
    assert fig.axes[1].get_ylabel() == "pull vs line" and numbers.pads[0].against == "fit:line"
    assert all(abs(v) < 3 for v in numbers.pads[0].series[0].y.tolist())


def _caps(fig) -> list:
    """The main frame's error bars that carry caps (data.errors "split"'s inner bars)."""
    from matplotlib.container import ErrorbarContainer
    return [c for c in fig.axes[0].containers if isinstance(c, ErrorbarContainer) and c.lines[1]]


@pytest.mark.parametrize("errors, inner", [("split", 1), ("total", 0)])
def test_split_data_errors_draw_the_stat_part_capped_inside_the_total(scratch, monkeypatch, errors, inner):
    """Round 32 C1: data with a stat source draw its part as an inner capped bar (data.errors "split", the default);
    "total" one bar; data without a stat source one bar, whatever data.errors says."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "sa", [4.0, 3.0, 2.0, 1.0])
    data = sourced(scratch, "sdata", [4.5, 3.0, 1.5, 1.0], [0.2, 0.2, 0.1, 0.1], [0.4, 0.3, 0.2, 0.2])
    drawn(scratch, f"split_{errors}", [curve(a, "a")], data=curve(data, "data"), style={"data": {"errors": errors}})
    caps = _caps(seen[0])
    assert len(caps) == inner
    if inner:
        segments = caps[0].lines[2][0].get_segments()
        assert [round(float(s[1][1] - s[0][1]), 6) for s in segments] == [0.4, 0.4, 0.2, 0.2]
    plain = histogram(scratch, "plain", [4.5, 3.0, 1.5, 1.0])
    drawn(scratch, f"split_none_{errors}", [curve(a, "a")], data=curve(plain, "data"), style={"data": {"errors": errors}})
    assert not _caps(seen[1])


def test_asymmetric_errors_are_drawn_as_they_are_in_the_frame_and_the_ratio(scratch, monkeypatch):
    """Round 32 C2: data whose errors differ below and above draw each part, in the main frame and in the ratio pad
    (over a curve of no error); the method record says the statistics take their mean (Q20)."""
    from painter.mpl import backend
    from matplotlib.container import ErrorbarContainer
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "asym_a", [4.0, 4.0, 4.0, 4.0], errors=[0.0, 0.0, 0.0, 0.0])
    data = sourced(scratch, "asym_data", [4.0, 4.0, 4.0, 4.0], [0.4] * 4, [0.0] * 4, up=[0.8] * 4)
    made = page(scratch, "asym", [curve(a, "a")], data=curve(data, "data"), keys={"ratio": True},
                style={"data": {"errors": "total"}})
    from plots import plot_figures
    plot_figures.mpl()._page(made, {})
    frame, ratio = seen[0].axes[:2]
    bars = next(c for c in frame.containers if isinstance(c, ErrorbarContainer) and not c.lines[1])
    spans = {(round(float(s[0][1]), 6), round(float(s[1][1]), 6)) for s in bars.lines[2][-1].get_segments()}
    assert spans == {(3.6, 4.8)}
    pad = next(c for c in ratio.containers if isinstance(c, ErrorbarContainer))
    spans = {(round(float(s[0][1]), 6), round(float(s[1][1]), 6)) for s in pad.lines[2][-1].get_segments()}
    assert spans == {(0.9, 1.2)}
    assert made.computed.method["errors"]["measured"] == "their mean (Q20)"


def test_a_label_block_is_filled_from_rivet_and_drawn_in_its_corner(scratch, monkeypatch):
    """Round 32 C3: the label block's text with Rivet's metadata for the page's analysis and the Run's name, drawn
    without a frame inside the main frame's corner; a page without one draws none."""
    pytest.importorskip("rivet")
    from painter.mpl import backend
    from plots import plot_figures
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    a = histogram(scratch, "label_a", [4.0, 3.0, 2.0, 1.0])
    made = page(scratch, "label_block", [curve(a, "a")],
                keys={"label_block": {"text": "{analysis}, {summary} [{run}]", "place": "bottom-right"}, "run": "r7"})
    made.object = "/MC_JETS/d01-x01-y01"
    plot_figures.mpl()._page(made, {})
    ax = seen[0].axes[0]
    boxes = [a for a in ax.get_children() if type(a).__name__ == "AnchoredText"]
    assert [b.txt.get_text() for b in boxes] == ["MC_JETS, Monte Carlo validation observables for jet production [r7]"]
    seen[0].canvas.draw()
    box, frame = boxes[0].get_window_extent(), ax.get_window_extent()
    assert box.x1 <= frame.x1 + 1 and box.y0 >= frame.y0 - 1 and box.y1 < frame.y0 + frame.height / 2
    plot_figures.mpl()._page(page(scratch, "label_none", [curve(a, "a")]), {})
    assert not [a for a in seen[1].axes[0].get_children() if type(a).__name__ == "AnchoredText"]


@pytest.mark.parametrize("how", ["label", "corner", "off"])
def test_a_shared_power_of_ten_goes_into_the_y_title_or_its_corner_or_away(scratch, monkeypatch, how):
    """Round 32 C4: y labels sharing 10⁶ (values to 4·10⁶, past matplotlib's limits): "label" (the default) titles the axis "y [×10⁶]" and hides
    the offset text; "corner" keeps matplotlib's; "off" writes the numbers whole. Labels sharing none are unchanged."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    big = histogram(scratch, "big", [4.0e6, 3.0e6, 2.0e6, 1.0e6])
    drawn(scratch, f"exponent_{how}", [curve(big, "big")], keys={"y_label": "y"},
          style={"axes": {"y": {"exponent": how}}})
    ax = seen[0].axes[0]
    seen[0].canvas.draw()
    shown = ax.yaxis.offsetText.get_visible() and bool(ax.yaxis.offsetText.get_text())
    assert (ax.get_ylabel(), shown) == {"label": (r"y [$\times 10^{6}$]", False), "corner": ("y", True),
                                        "off": ("y", False)}[how]
    small = histogram(scratch, "small", [4.0, 3.0, 2.0, 1.0])
    drawn(scratch, f"exponent_small_{how}", [curve(small, "small")], keys={"y_label": "y"},
          style={"axes": {"y": {"exponent": how}}})
    assert seen[1].axes[0].get_ylabel() == "y"


def test_the_y_titles_align_on_every_page_with_a_ratio_pad(scratch, monkeypatch):
    """Round 32 C5: the main frame's and the ratio pad's y titles share one x, whatever axes.title_pad says, though
    the main frame's tick labels are wider (values to 400 against the ratio's to 1.5)."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    wide = histogram(scratch, "wide", [400.0, 300.0, 200.0, 100.0])
    data = curve(histogram(scratch, "wide_data", [410.0, 290.0, 210.0, 95.0]), "data")
    drawn(scratch, "align", [curve(wide, "wide")], data=data, keys={"ratio": True, "y_label": "y", "ratio_label": "r"})
    seen[0].canvas.draw()
    renderer = seen[0].canvas.get_renderer()
    main, ratio = (a.yaxis.label.get_transform().transform(a.yaxis.label.get_position())[0] for a in seen[0].axes[:2])
    assert main == pytest.approx(ratio, abs=0.01)
    assert seen[0].axes[0].yaxis.label.get_window_extent(renderer).x0 < seen[0].axes[0].get_window_extent().x0


def _flow_page(scratch, monkeypatch, name, flow, curves=2, **style):
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    made = [curve(flowed(scratch, f"{name}_{n}", [4.0, 3.0, 2.0, 1.0], 1.5 + n, 0.25 * n), f"c{n}") for n in range(curves)]
    drawn(scratch, name, made, style={"axes": {"x": {"flow": flow, **style}}})
    return seen[0].axes[0]


def test_flow_arrows_say_each_curves_count_past_each_end_and_none_draws_nothing(scratch, monkeypatch):
    """Round 32 C7: axes.x.flow "arrows": each curve's underflow at the left ("◀ 1.5"), its overflow at the right when
    not 0 (c0's is 0: no line); "none", the default, draws none."""
    ax = _flow_page(scratch, monkeypatch, "flow_arrows", "arrows")
    texts = sorted(t.get_text() for t in ax.texts)
    assert texts == ["0.25 ▶", "◀ 1.5", "◀ 2.5"]
    assert not [t for t in _flow_page(scratch, monkeypatch, "flow_none", "none").texts if "◀" in t.get_text()]


def test_flow_arrows_stop_at_flow_max_and_say_how_many_more(scratch, monkeypatch):
    ax = _flow_page(scratch, monkeypatch, "flow_max", "arrows", curves=4, flow_max=2)
    lows = [t.get_text() for t in ax.texts if "◀" in t.get_text() or "more" in t.get_text()]
    assert lows.count("+2 more") == 1 and len([t for t in lows if "◀" in t]) == 2


def test_flow_bins_grow_the_range_by_half_a_bin_each_side_hatched(scratch, monkeypatch):
    """axes.x.flow "bins": a hatched half-width bin past each end with a flow, the x range grown to hold it, its tick
    "≤ 0" and "≥ 4"."""
    ax = _flow_page(scratch, monkeypatch, "flow_bins", "bins")
    assert ax.get_xlim() == pytest.approx((-0.5, 4.5))
    hatched = [p for p in ax.patches if p.get_hatch()]
    assert len(hatched) == 3 and {round(p.get_height(), 6) for p in hatched} == {1.5, 2.5, 0.25}
    assert {t.get_text() for t in ax.texts} >= {"≤ 0", "≥ 4"}


def test_metadata_say_what_made_each_file_and_two_draws_are_the_same_bytes(scratch):
    """Round 32 C9: every format names Heimdall and matplotlib, the page's path, the Run and its document's hash
    (doc:<12 hex>); a PDF's Info read by `re` on its bytes, a PNG's text by Pillow, an SVG's metadata as text. Drawn
    twice, each format is the same bytes."""
    import hashlib
    import json
    import re as regex
    Image = pytest.importorskip("PIL.Image")
    from plots import plot_figures
    a = histogram(scratch, "meta_a", [4.0, 3.0, 2.0, 1.0])
    made = page(scratch, "meta", [curve(a, "a")], keys={"formats": ["pdf", "png", "svg"], "run": "r9"})
    made.rel = "totality/em/d01-x01-y01"
    digest = "doc:" + hashlib.sha256(json.dumps(made.document, sort_keys=True, separators=(",", ":"),
                                                default=str).encode("utf-8")).hexdigest()[:12]
    plot_figures.mpl()._page(made, {})
    first = {fmt: (scratch / f"meta.{fmt}").read_bytes() for fmt in ("pdf", "png", "svg")}
    pdf = first["pdf"].decode("latin-1")
    for key, value in (("Creator", "Heimdall, matplotlib "), ("Title", "totality/em/d01-x01-y01"), ("Subject", "r9"),
                       ("Keywords", digest)):
        assert regex.search(rf"/{key} \({regex.escape(value)}", pdf), key
    assert "/CreationDate" not in pdf and "/ModDate" not in pdf
    info = Image.open(scratch / "meta.png").info
    assert info["Title"] == "totality/em/d01-x01-y01" and info["Subject"] == "r9" and info["Keywords"] == digest
    svg = first["svg"].decode("utf-8")
    assert "<dc:title>totality/em/d01-x01-y01</dc:title>" in svg and digest in svg and "Heimdall, matplotlib" in svg
    plot_figures.mpl()._page(made, {})
    assert {fmt: (scratch / f"meta.{fmt}").read_bytes() for fmt in ("pdf", "png", "svg")} == first


def _swept(scratch, monkeypatch, name, values, *, numeric=True, style=None, n=None):
    """A page of len(values) curves, one per value of a sweep "mass" ("m=<v>"), coloured by it as plot_pages writes
    the page's `sweep`; drawn by mpl: its figure."""
    from painter.mpl import backend
    from plots import plot_figures
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(histogram(scratch, f"{name}_{i}", [4.0 + i, 3.0, 2.0, 1.0]), f"m={v}") for i, v in enumerate(values)]
    sweep = {"quantity": "mass", "auto": False, "numeric": numeric, "values": [float(v) if numeric else float(i) for i, v in enumerate(values)],
             "labels": [str(v) for v in values]}
    plot_figures.mpl()._page(page(scratch, name, curves, keys={"sweep": sweep}, style=style), {})
    return seen[0]


def test_colour_by_gives_each_curve_the_colour_maps_colour_at_its_value(scratch, monkeypatch):
    """Round 33 P7b.1: a page coloured by a sweep: each curve's steps in curves.colormap at its value, linear over the
    values; the first line style for all, past the palette's wrap; LogNorm where they span more than a factor 100."""
    import matplotlib as mpl
    values = [1.0 + i for i in range(12)]
    fig = _swept(scratch, monkeypatch, "colour_by_lin", values, style={"curves": {"colormap": "plasma"}})
    ax = fig.axes[0]
    norm = mpl.colors.Normalize(1.0, 12.0)
    want = [mpl.colors.to_hex(mpl.colormaps["plasma"](norm(v))) for v in values]
    steps = [line for line in ax.lines if line.get_drawstyle().startswith("steps")]
    assert [mpl.colors.to_hex(line.get_color()) for line in steps] == want
    assert {line.get_linestyle() for line in steps} == {"-"}
    logs = [1.0, 10.0, 1000.0]
    ax = _swept(scratch, monkeypatch, "colour_by_log", logs).axes[0]
    norm = mpl.colors.LogNorm(1.0, 1000.0)
    steps = [line for line in ax.lines if line.get_drawstyle().startswith("steps")]
    assert [mpl.colors.to_hex(line.get_color()) for line in steps] == [
        mpl.colors.to_hex(mpl.colormaps["viridis"](norm(v))) for v in logs]


def test_colour_bar_names_the_sweep_and_its_values_and_the_curves_leave_the_legend(scratch, monkeypatch):
    """Round 33 P7b.2: a vertical colour bar right of the frame, titled by the quantity, a tick at each value (at most
    12) labelled as the curves are; the legend keeps no curve."""
    fig = _swept(scratch, monkeypatch, "colour_bar", [10, 20, 40], style={"legend": {"position": "top-right"}})
    ax, bar = fig.axes[0], fig.axes[-1]
    assert bar is not ax and bar.get_ylabel() == "mass"
    assert [t.get_text() for t in bar.get_yticklabels()] == ["10", "20", "40"]
    assert bar.get_position().x0 > ax.get_position().x1
    legend = ax.get_legend()
    assert legend is None or not any(t.get_text().startswith("m=") for t in legend.get_texts())
    words = _swept(scratch, monkeypatch, "colour_bar_words", ["a", "b"], numeric=False).axes[-1]
    assert [t.get_text() for t in words.get_yticklabels()] == ["a", "b"]


def test_right_of_the_frame_come_its_titles_then_its_colour_bar_then_an_outside_legend(scratch, monkeypatch):
    """The developer's, 2026-12-09: frame, titles, colour bar, legend, left to right; the legend at the frame's top."""
    from painter.mpl import backend
    from plots import plot_figures
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(histogram(scratch, f"order_{i}", [4.0 + i, 3.0, 2.0, 1.0]), f"m={v}") for i, v in enumerate((1, 2))]
    sweep = {"quantity": "mass", "auto": False, "numeric": True, "values": [1.0, 2.0], "labels": ["1", "2"]}
    data = curve(histogram(scratch, "order_d", [4.5, 2.8, 2.1, 1.2]), "data")
    made = page(scratch, "order", curves, data=data, keys={"sweep": sweep, "titles": {"right_up": "a right title"}},
                style={"legend": {"position": "out-right"}})
    plot_figures.mpl()._page(made, {})
    fig = seen[0]
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax, bar = fig.axes[0], fig.axes[-1]
    title, = [t for t in fig.texts if t.get_text() == "a right title"]
    legend, = fig.legends
    frame, said = ax.get_window_extent(renderer), title.get_window_extent(renderer)
    shown, named = bar.get_window_extent(renderer), legend.get_window_extent(renderer)
    assert frame.x1 < said.x0 and said.x1 < shown.x0 and bar.get_tightbbox(renderer).x1 < named.x0
    assert abs(named.y1 - frame.y1) <= 2                                       # the legend at the frame's top


def test_colour_by_keys_are_checked_as_a_style_is():
    """Round 33: curves.colormap a colour map (design plan 21: a name, its _r, or stops; a name no layer of the merged
    style knows is refused there, since another layer's [colormaps] may define it); colour_by "auto", a name or false;
    colour_by_after a whole number."""
    from plots import plot_style
    from core.primitives.errors import HeimdallError
    for good in ({"colormap": "coolwarm"}, {"colormap": "batlow_r"}, {"colormap": ["#ffffff", "#000000"]},
                 {"colour_by": False}, {"colour_by": "mass"}, {"colour_by_after": 0}):
        plot_style.check_style({"curves": good}, "here")
    with pytest.raises(HeimdallError, match="is not a colour map"):
        plot_style.check_maps(plot_style.style_of({"curves": {"colormap": "nope"}}), "here")
    for bad, said in (({"colormap": ["#ffffff"]}, "at least two"), ({"colour_by": True}, "is not of the kind"),
                      ({"colour_by": ""}, "is not of the kind"), ({"colour_by_after": -1}, "is not of the kind")):
        with pytest.raises(HeimdallError, match=said):
            plot_style.check_style({"curves": bad}, "here")


def _saved(scratch, monkeypatch, name, settings, keys=None, curves=None):
    """A page of two curves over data, a ratio pad, drawn by mpl with these settings: [(figure, path)] as saved."""
    from painter.mpl import backend
    from plots import plot_figures
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, path, *a, **k: (seen.append((fig, path)), save(fig, path, *a, **k)))
    curves = curves or [curve(histogram(scratch, f"{name}_a", [4.0, 3.0, 2.0, 1.0]), "a"),
                        curve(histogram(scratch, f"{name}_b", [5.0, 2.5, 2.0, 1.5]), "b")]
    data = curve(histogram(scratch, f"{name}_d", [4.5, 2.8, 2.1, 1.2]), "data")
    made = page(scratch, name, curves, data=data, keys={"ratio": True, **(keys or {})})
    plot_figures.mpl()._page(made, settings)
    return seen, made


def test_numbers_csv_holds_each_bin_of_each_curve_as_drawn_with_its_ratio(scratch, monkeypatch):
    """Round 35 P7d.1 (H6): <page>.numbers.csv beside the page: `#` lines from the method, then the data and each curve
    a row a bin, its values those of the drawn steps, with its ratio to the data; output.numbers false writes none."""
    import csv
    seen, made = _saved(scratch, monkeypatch, "numbers_csv", {}, keys={"normalise": "area"})
    text = (scratch / "numbers_csv.numbers.csv").read_text(encoding="utf-8")
    head = [line for line in text.splitlines() if line.startswith("#")]
    assert "# normalise: area" in head and any(line.startswith("# span: ") for line in head)
    rows = list(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))
    assert [r["curve"] for r in rows] == ["data"] * 4 + ["a"] * 4 + ["b"] * 4
    ax = seen[0][0].axes[0]
    steps = [line for line in ax.lines if line.get_drawstyle().startswith("steps")]
    for label, line in zip("ab", steps):
        mine = [float(r["value"]) for r in rows if r["curve"] == label]
        assert mine == pytest.approx(list(line.get_ydata()[:-1]), rel=1e-6)          # the drawing holds 7 digits
    numbers = made.computed
    assert [float(r["ratio"]) for r in rows if r["curve"] == "a"] == pytest.approx(numbers.ratios[0].y.tolist(), rel=1e-9)
    assert all(r["ratio"] == "" for r in rows if r["curve"] == "data")
    _saved(scratch, monkeypatch, "numbers_off", {"output": {"numbers": False}})
    assert not (scratch / "numbers_off.numbers.csv").exists()


def test_working_draws_its_own_file_marked_and_leaves_the_page_byte_for_byte(scratch, monkeypatch):
    """Round 35 P7d.2 (F5): with settings' "working" (plot --working) or output.working, <page>.working.png beside the
    page: a voided bin hatched, the span's lines, a box naming the normalisation and each curve's factor; the page's own
    bytes as without it; off by default."""
    zeroed = [curve(histogram(scratch, f"w_{n}", values), n) for n, values in (("a", [4.0, 0.0, 2.0, 1.0]),
                                                                                ("b", [5.0, 0.0, 2.0, 1.5]))]
    keys = {"void_empty": True, "normalise": "first"}
    plain, _ = _saved(scratch, monkeypatch, "work_plain", {}, keys=keys, curves=zeroed)
    assert [p for _, p in plain] == [f"{scratch / 'work_plain'}.png"]
    before = (scratch / "work_plain.png").read_bytes()
    marked, made = _saved(scratch, monkeypatch, "work_plain", {"working": True}, keys=keys, curves=zeroed)
    assert (scratch / "work_plain.png").read_bytes() == before
    assert [p for _, p in marked] == [f"{scratch / 'work_plain'}.png", f"{scratch / 'work_plain'}.working.png"]
    ax = marked[1][0].axes[0]
    assert any(p.get_hatch() for p in ax.patches)                              # the voided bin
    box = next(t.get_text() for t in ax.texts if "normalise:" in t.get_text())
    assert "normalise: first" in box and "a: × " in box and "voided: 1 bin(s)" in box
    assert made.computed.method["factors"] == pytest.approx([0.25, 0.2])
    again, _ = _saved(scratch, monkeypatch, "work_key", {"output": {"working": True}}, keys=keys, curves=zeroed)
    assert len(again) == 2


def test_a_pages_order_lists_its_legend_and_its_highlight_draws_on_top_at_full_alpha(scratch, monkeypatch):
    """Round 50 P1.3: the page's `order` lists the curves' legend entries (their colours stay their index's); its
    `highlight` draws those curves over the rest, which are at half their alpha."""
    from painter.mpl import backend
    seen, save = [], backend.save
    monkeypatch.setattr(backend, "save", lambda fig, *a, **k: (seen.append(fig), save(fig, *a, **k)))
    curves = [curve(LEGACY / f"mini_27x920_ep_{n}.yoda", n) for n in ("MSTW", "NNLO")]
    drawn(scratch, "ordered", curves, keys={"order": [1, 0], "highlight": [0]}, style={"legend": {"position": "top-right"}})
    fig = seen[0]
    legend = next(a for a in fig.axes[0].get_children() if type(a).__name__ == "Legend")
    assert [t.get_text() for t in legend.get_texts()] == ["NNLO", "MSTW"]
    lines = {round(l.get_zorder(), 6): l for l in fig.axes[0].get_lines() if l.get_xydata().size > 2}
    top, under = lines[max(lines)], lines[min(lines)]
    assert top.get_alpha() == pytest.approx(2 * under.get_alpha())


def test_in_order_moves_only_the_curves_handles():
    from painter.mpl import backend
    handles = {"data": "d", 0: "a", 1: "b", 2: "c", ("fit", 0): "f"}
    assert list(backend._in_order(handles, [2, 0, 1]).items()) == [("data", "d"), (2, "c"), (0, "a"), (1, "b"), (("fit", 0), "f")]
