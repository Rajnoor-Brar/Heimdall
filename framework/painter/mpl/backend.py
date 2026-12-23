"""One job: a page document drawn with matplotlib, in this process (round 24: it draws every page).

doc:plots, doc:plot-backends (V71). The pages Paint drew, drawn with matplotlib from what Paint read: the page
document (its labels, titles, log axes, ratio, legend header) and its style, base.toml with the page's layers over it
(plot.style_of: Page.style), and the page's numbers from the engine (plot.engine, round 23: Paint's arithmetic, ported).
Every style key means what it meant to Paint:

* the page: output.size and output.dpi, output.font, output.margins around the frames, the text sizes (text.*);
* the curves: the engine's series, voided, aligned, normalised and enveloped as Paint's (`_Points` reads each as a
  scatter: its errors below and above, a band curve's envelope); each a curve's own colour, line and width,
  else the next of curves.palette, at curves.width, its errors as curves.errors says (bars, a band, none);
* the reference data: data.colour, marker, marker_size and x_bars;
* the axes: axes.tick_length (the minor half), ticks_all_sides, titles_at_ends, title_pad, label_offset, frame_width;
  each axis's ticks and minor (`_ticks`: "auto", at most N a round step apart, or the values listed);
* the legend: legend.position ("auto" the engine's place, "best" matplotlib's own, Q7), inset, spacing, symbol and
  gap; outside the frame (V185) it is placed beside
  what is drawn, and the page grows to hold it;
* the ratio pad: ratio.heights, range and limits (Paint's window, the engine's `ratio.window`), ticks and minor (as
  an axis's), decimals and gap,
  with every curve over the reference on its bins by `on_bins` (mkhtml's weighted mean) and YODA's safeDiv;
* explicit numeric `y_range` ends: Paint's overflow marks, thin lines in a curve's colour 2 px beyond the
  frame (inside it where the ratio pad joins), split across a bin when several curves pass the same end.

The values are rounded to 7 digits. Pages go to results/…/plots/<set>/, with an index.html (INDEX).
"""

from __future__ import annotations

import functools
import math
import os
from pathlib import Path

from painter.draw.pool import cores as _cores  # noqa: F401 (the stats' pool read it here until round 41 P4.2)
from core.primitives import colormaps
from core.primitives.labels import lines_of, mathtext
from core.primitives.palettes import load as load_palettes
from core.primitives.paths import heimdall_root, work_build

INDEX = True                               # the core writes plots/<set>/index.html (V70's write_index)
_LINES = {"": "-", "solid": "-", "dashed": "--", "dotted": ":", "dashdot": "-."}       # Paint's line names
_FONTS = {"serif": ("serif", "stix"), "sans": ("sans-serif", "dejavusans"), "mono": ("monospace", "dejavusans"),
          "palatino": ("serif", "custom")}
#: output.font = "palatino" (mkhtml's Palatino, without LaTeX): the first of these a machine has, for text and math.
_PALATINO = ["TeX Gyre Pagella", "P052", "Palatino", "DejaVu Serif"]
#: What lies under what in a frame (the developer's word, round 25), bottom to top: a heat map's cells, the grid, the
#: fills, curves.between, the curves (each curve in its order inside its band, `_curve_layer`), the data, then the frame:
#: its lines, ticks, tick labels and axis titles, over everything drawn in it; the legend over all.
LAYER = {"cells": 0.5, "grid": 1.0, "fill": 2.0, "between": 3.0, "curves": 5.0, "data": 20.0, "frame": 30.0, "legend": 40.0}
_HEAT_SCALE = 0.14                         # a heat map's right margin past a 1D page's: its colour scale (Paint's)
_JOINED = 1e-4                             # a joined ratio pad's top, below its window's: no label over the frame's


def _palette(value) -> list[str]:
    """curves.palette's colours: a name resolved (framework/schemas/style/palettes.toml; the runner has checked it), a list as
    it is."""
    return list(load_palettes().curves[value]) if isinstance(value, str) else list(value)


def _served_again(page) -> str:
    """What the page says when more of its curves take the palette than it holds, else ""."""
    palette = page.style["curves"]["palette"]
    if _sweep_of(page.document, page.style):            # round 33: coloured by value, the palette unused
        return ""
    plain = sum(1 for c in page.document.get("curve", []) if not (c.get("style") or {}).get("colour"))
    held = len(_palette(palette))
    if plain <= held:
        return ""
    named = f"'{palette}'" if isinstance(palette, str) else "given"
    return f"{plain} curves take the palette {named}, which holds {held}: served again from its start"


@functools.cache
def _markers() -> dict:
    """framework/schemas/style/markers.toml: data.marker's names, each {"mpl", "filled"} (the runner has checked the name)."""
    import tomllib
    return tomllib.loads((heimdall_root() / "framework" / "schemas" / "style" / "markers.toml").read_text(encoding="utf-8"))


def draw(batches: dict, settings: dict, say, log=None) -> int:
    """Every page of every batch, one pass of jobs through the command's pool (draw.pool, V542); returns how many were not
    drawn. `log(name, traceback)`, the caller's, keeps a failed page's traceback and gives its path, or None (V204:
    `plot_data.page_log` while a drawing is under way)."""
    from painter.draw import pool
    from painter.draw.graph import Graph
    listed = jobs(batches, settings)
    count = getattr(say, "count", None)                      # a progress.Reporter: each page settled, counted
    settled = []

    def said(job, state):
        settled.append(job.id)
        if count:
            count("draw", len(settled))
    settings = settings or {}
    outcome = pool.run(Graph(job for job, _ in listed), workers=int(settings.get("workers", 4)), say_done=said,   # Q25
                       tasks_per_child=int(settings.get("max_tasks_per_child", 100)), grace=float(settings.get("stop_grace", 10)))
    return said_of(listed, outcome, len(batches), say, log)


def said_of(listed, outcome, sets: int, say, log=None) -> int:
    """What a pass of pages leaves said: each page that failed, with why (and its log), a page whose curves took the
    palette again, and the end line; returns the pages not drawn."""
    failed = 0
    for job, page in listed:
        why, trace = outcome.failed.get(job.id) or ((f"not drawn: it needed {outcome.skipped[job.id]}", "")
                                                    if job.id in outcome.skipped else ("stopped", "") if job.id in outcome.stopped else ("", ""))
        if why:
            failed += 1
            kept = log(page.name, trace) if log and trace else None
            say(f"plot (mpl): {page.name} failed: {why}" + (f" (log: {kept})" if kept else ""))
        elif not page.document.get("page", {}).get("heatmap") and (again := _served_again(page)):
            say(f"plot (mpl): {page.name}: {again}")
    say(f"plot (mpl): {len(listed) - failed} of {len(listed)} page(s) drawn in {sets} page set(s)")
    return failed


def jobs(batches: dict, settings: dict, group: str = "plot") -> list:
    """Each page a `py` job (draw.graph.Job, V542) with its page: id `<group>:<name>`, group `<group>:<set>`, its cost
    its curves, its files its writes, drawn by `_drawn` in a worker."""
    from painter.draw.graph import Call, Job
    out = []
    for name, pages in batches.items():
        for page in pages:
            page.output.parent.mkdir(parents=True, exist_ok=True)
            out.append((Job(f"{group}:{page.name}", "py", Call(__name__, "_drawn", (page, settings)),
                            writes=tuple(Path(p) for p in outputs(page, settings)), group=f"{group}:{name}", label="page",
                            cost=float(max(1, len(page.document.get("curve", []))))), page))
    return out


def outputs(page, settings: dict) -> list[str]:
    """The files `_page` writes for a page: a file a format, its numbers beside a 1D page's (output.numbers), and its
    working twin a format (output.working, --working)."""
    formats = page.document["page"].get("formats", ["pdf"])
    formats = ["pdf"] if formats == "default" else formats
    out = [f"{page.output}.{fmt}" for fmt in formats]
    if page.document["page"].get("heatmap"):
        return out
    output = (settings or {}).get("output") or {}
    if output.get("numbers", True):
        out.append(f"{page.output}.numbers.csv")
    if output.get("working", False) or (settings or {}).get("working"):
        out += [f"{page.output}.working.{fmt}" for fmt in formats]
    return out


def _drawn(page, settings, *, writes=()) -> int:
    """A page job's work: the page drawn, each of its files written under the name the pool gave it (`writes`, in
    `outputs`' order); its curves' count."""
    _page(page, settings, dict(zip(outputs(page, settings), map(str, writes))))
    return len(page.document.get("curve", []))


def _text(text: str) -> str:
    """A page's LaTeX text as matplotlib draws it: each line (\\newline) with its math closed (V47), as mathtext. A
    blank text is kept as it is: a slot holding a space keeps its room."""
    return "\n".join(mathtext(line) for line in lines_of(text)) if text.strip() else text


def colour(name) -> str:
    """A style's colour as matplotlib takes it, without its alpha: #rrggbb (the runner has checked it). Its alpha is
    passed apart (`alpha=`, which would replace a colour's own), as `_alpha` finds it."""
    return str(name)[:7]


def _given(layer: dict, prefix: str = "") -> frozenset[str]:
    """The dotted style keys a page's layers above base.toml set: its document's `style` (the house's style.toml,
    [plot].style_file's file, [plot]'s look keys, a set's, the figure's), as Paint's page [style] is."""
    out: set[str] = set()
    for key, value in layer.items():
        if value != "default":
            out |= _given(value, f"{prefix}{key}.") if isinstance(value, dict) else {prefix + key}
    return frozenset(out)


def _alpha(own, given: frozenset, key: str, style: dict, name, fallback: float) -> float:
    """One drawn thing's opacity, as Paint's alphaOf (Draw.hh): its own key (`own`, not None) when one applies to it;
    else the style-wide `key` (dotted) when a layer above base.toml sets it (`given`); else its colour's alpha, aa / 255
    of "#rrggbbaa" (`name`); else base.toml's `fallback`."""
    if own is not None and own != "default":
        return float(own)
    if key in given:
        table, leaf = key.split(".")
        return float(style[table][leaf])
    name = str(name)
    return int(name[7:9], 16) / 255 if len(name) == 9 else float(fallback)


# ── one page ───────────────────────────────────────────────────────────────────────────────────

def _page(page, settings: dict, named: dict | None = None) -> None:
    """One page drawn and saved; `named` maps a file `outputs` lists to the name it is written under (a job's)."""
    import matplotlib

    def to(path: str) -> str:
        return (named or {}).get(path, path)

    os.environ["RIVET_ANALYSIS_PATH"] = str(work_build() / "Rivet")
    os.environ["RIVET_DATA_PATH"] = os.pathsep.join(filter(None, [str(work_build() / "Rivet"), os.environ.get("RIVET_DATA_PATH")]))
    heat = bool(page.document["page"].get("heatmap"))
    numbers = None if heat else _at_integers(_numbers(page), page.style)
    curves, reference, window = ([], None, None) if heat else _inputs(numbers, page)
    with matplotlib.rc_context():
        matplotlib.rcdefaults()                  # whatever ran before in this process decides nothing (V164)
        matplotlib.rcParams.update(_rc(page.style))
        fig = _heatmap(page) if heat else _figure(curves, reference, page, numbers, window)
        formats = page.document["page"].get("formats", ["pdf"])                          # [plot.output]'s, as the page has them
        drawn = [s for s, t in page.document["page"].get("titles", {}).items()            # right_ratio: by a ratio pad,
                 if t and (s != "right_ratio" or len(fig.axes) > 1)]                          # the second axes
        outside = isinstance(page.style["legend"]["position"], str) and page.style["legend"]["position"].startswith("out-")
        ground = page.style["output"]["background"]                                          # "none": transparent
        under = {"transparent": True} if ground == "none" else {"facecolor": _rgba(ground)}
        told = told_of(page)                                                                 # round 32 C9
        tight = {"bbox_inches": "tight"} if drawn or outside else {}
        for fmt in (["pdf"] if formats == "default" else formats):                         # the page grows to hold them
            save(fig, to(f"{page.output}.{fmt}"), fmt, **under, **tight, told=told)
        if heat:
            return
        output = (settings or {}).get("output") or {}
        if output.get("numbers", True):                     # round 35 P7d.1: the numbers it drew, beside it
            Path(to(f"{page.output}.numbers.csv")).write_text(numbers.to_csv(ratio=window is not None), encoding="utf-8")
        if output.get("working", False) or (settings or {}).get("working"):     # P7d.2: --working, its own file
            from painter.mpl import working
            again = _figure(curves, reference, page, numbers, window)
            working.annotate(again.axes[0], numbers, float(page.style["text"]["legend"]) * 0.8)
            for fmt in (["pdf"] if formats == "default" else formats):
                save(again, to(f"{page.output}.working.{fmt}"), fmt, **under, **tight, told=told)


def new_figure(width: float, height: float, dpi: float):
    """A page's figure without pyplot (no global figure manager to close): a `Figure` on its own Agg canvas, made
    under the rcParams in force, as `plt.figure` makes one."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fig = Figure(figsize=(width, height), dpi=dpi)
    FigureCanvasAgg(fig)
    return fig


def told_of(page) -> dict:
    """What a page's files say made them (round 32 C9): Creator "Heimdall, matplotlib <version>", Title the page's
    path, Subject the Run's name, Keywords "doc:" and the first 12 hex of the sha256 of its document (canonical JSON)."""
    import hashlib
    import json

    import matplotlib
    document = json.dumps(page.document, sort_keys=True, separators=(",", ":"), default=str)
    return {"Creator": f"Heimdall, matplotlib {matplotlib.__version__}", "Title": page.rel or page.name,
            "Subject": str(page.document.get("page", {}).get("run", "")),
            "Keywords": "doc:" + hashlib.sha256(document.encode("utf-8")).hexdigest()[:12]}


def save(fig, path: str, fmt: str, told: dict | None = None, **options) -> None:
    """A page's file, the same bytes each time it is drawn from the same numbers: no creation date in a PDF or an SVG,
    an SVG's ids from a fixed salt (the page's path, with `told`). `told` (told_of): what made it, in the PDF's Info,
    the SVG's metadata and the PNG's text chunks."""
    import matplotlib
    told = dict(told or {})
    kind = fmt.lower()
    if kind == "pdf":
        meta = {"CreationDate": None, "ModDate": None, **told} if told else {"CreationDate": None}
    elif kind == "svg":
        meta = {"Date": None, **({"Creator": told["Creator"], "Title": told["Title"], "Description": told["Subject"],
                                  "Keywords": [told["Keywords"]]} if told else {})}
    elif kind == "png":
        meta = {k: v for k, v in told.items()} or None
    else:
        meta = None
    if kind == "pdf" and told:
        meta["Producer"] = told["Creator"]
    with matplotlib.rc_context({"svg.hashsalt": told.get("Title", "heimdall") if told else "heimdall"}):
        fig.savefig(path, format=fmt.upper(), **options, **({"metadata": meta} if meta else {}))


def _rc(style: dict) -> dict:
    """matplotlib's settings for a page's style: its font, text sizes, ticks and line width (Paint's Look)."""
    family, math_font = _FONTS[style["output"]["font"]]
    text, axes = style["text"], style["axes"]
    out = {"font.family": family, "mathtext.fontset": math_font, "savefig.dpi": "figure",
           "pdf.fonttype": 42, "ps.fonttype": 42,                  # fonts embedded as TrueType, not Type 3 (round 25 P4.5)
           **({"font.serif": _PALATINO, "mathtext.rm": _PALATINO[0], "mathtext.it": f"{_PALATINO[0]}:italic",
               "mathtext.bf": f"{_PALATINO[0]}:bold",
               "mathtext.cal": "DejaVu Sans"}                    # what "cursive", its default, falls to, with a warning a page
              if style["output"]["font"] == "palatino" else {}),
           "axes.labelsize": text["title"], "legend.fontsize": text["legend"] * float(style["legend"]["scale"]),
           "legend.title_fontsize": text["header"] * float(style["legend"]["scale"]),             # legend.scale (round 28)
           "lines.linewidth": style["curves"]["width"], "legend.frameon": False, "axes.linewidth": axes["frame_width"]}
    for axis in ("x", "y"):
        out |= {f"{axis}tick.labelsize": text["labels"], f"{axis}tick.direction": "in",
                f"{axis}tick.major.size": axes["tick_length"], f"{axis}tick.minor.size": 0.5 * axes["tick_length"],
                f"{axis}tick.major.pad": axes["label_offset"], f"{axis}tick.minor.pad": axes["label_offset"],
                f"{axis}tick.minor.visible": True, f"{axis}tick.major.width": axes["frame_width"],
                f"{axis}tick.minor.width": axes["frame_width"]}
    out |= {"xtick.top": axes["ticks_all_sides"], "ytick.right": axes["ticks_all_sides"]}
    return out


def _numbers(page):
    """The page's numbers from the engine (round 23): its curves as drawn, ranges, legend place and ratios; the plot
    stage's (Page.computed), else computed here."""
    if getattr(page, "computed", None) is not None:
        return page.computed
    from painter.engine import page as engine
    return engine.numbers(page)


_INTEGER_SHIFT = {"centre": 0.0, "left": 0.5, "right": -0.5}


def _at_integers(numbers, style: dict):
    """A discrete integer axis drawn where axes.x.integer puts each value n (round 27 P5a.4): centre [n−½, n+½), left
    [n, n+1), right (n−1, n]. The engine holds n ± ½, and its numbers are the same under all three: only the drawn
    edges and the x range move."""
    import dataclasses

    from painter.engine import ranges
    shift = _INTEGER_SHIFT[style["axes"]["x"]["integer"]]
    if not shift or not numbers.curves or not numbers.curves[0].integer:
        return numbers
    move = lambda s: s.but(lo=s.lo + shift, hi=s.hi + shift)
    return dataclasses.replace(
        numbers, curves=tuple(move(c) for c in numbers.curves), bands=tuple(tuple(move(m) for m in b) for b in numbers.bands),
        data=move(numbers.data) if numbers.data is not None else None, ratios=tuple(move(r) for r in numbers.ratios),
        pads=tuple(dataclasses.replace(p, series=tuple(move(r) for r in p.series),
                                       own=move(p.own) if p.own is not None else None) for p in numbers.pads),
        x=ranges.Range(numbers.x.lo + shift, numbers.x.hi + shift))


class _Points:
    """An engine series as the drawing reads a scatter: its bins' edges, values, and each value's ends (its errors
    below and above; a band curve's, its members' envelope, the value itself where the envelope is void)."""

    def __init__(self, series, band: bool = False):
        self.s, self.band = series, band

    def xMins(self):
        return self.s.lo.tolist()

    def xMaxs(self):
        return self.s.hi.tolist()

    def yVals(self):
        return self.s.y.tolist()

    def yMins(self):
        if self.band:
            return [lo if math.isfinite(lo) else y for lo, y in zip(self.s.band_lo.tolist(), self.s.y.tolist())]
        return (self.s.y - self.s.err_lo).tolist()

    def yMaxs(self):
        if self.band:
            return [hi if math.isfinite(hi) else y for hi, y in zip(self.s.band_hi.tolist(), self.s.y.tolist())]
        return (self.s.y + self.s.err_hi).tolist()


def _inputs(numbers, page):
    """The page's curves, each {"label", "scatter", "look", "fill", "index", "layer", "band", "markers"}, in the
    document's order (`layer`: its index, past every other curve's when the page's `highlight` holds it, round 50); the reference ({"label", "scatter"}, or None); and the ratio pad's window (None without a pad): all the
    engine's (voided, aligned, normalised, enveloped), as Paint computed them."""
    from painter.engine import ratio

    doc = page.document["page"]
    markers = bool(doc.get("markers"))
    curves, top = [], set(doc.get("highlight", ()))
    for index, (series, curve) in enumerate(zip(numbers.curves, page.document["curve"])):
        look = {k: v for k, v in curve.get("style", {}).items() if v != "default"}       # "default": the style's
        curves.append({"label": _text(curve["label"]), "scatter": _Points(series, series.band), "look": look,
                       "fill": _fill_of(curve, page.style), "index": index, "band": series.band, "markers": markers,
                       "layer": index + len(numbers.curves) if index in top else index})

    reference = None
    if numbers.data is not None and not page.overlay:
        reference = {"label": _text(page.document["data"]["label"]), "scatter": _Points(numbers.data)}

    window = None
    if doc["ratio"] and curves:
        style = page.style["ratio"]
        log = style["scale"] == "log"
        shown, limits = ratio.log_ends(style) if log else (style["range"], style["limits"])   # log: no end at or below 0
        window = ratio.window(numbers.ratios, numbers.x.lo, numbers.x.hi, shown, limits, log=log)
    return curves, reference, window


def _fill_of(curve: dict, style: dict) -> dict | None:
    """A curve's fill, as Paint takes it: its look's fill, else the style's curves.fill; its look's fill_alpha (`own`,
    None when not set) and fill_colour (None: the curve's own), whose alpha `_pens` finds. None for no fill."""
    own = {k: v for k, v in curve.get("style", {}).items() if v != "default"}      # "default": the style's, as if left out
    how = own.get("fill", style["curves"]["fill"])
    if how == "none":
        return None
    return {"to": how, "own": own.get("fill_alpha"), "colour": own.get("fill_colour"),
            "style": own.get("fill_style", style["curves"]["fill_style"]),
            "hatch": {k: own.get(f"hatch_{k}") for k in ("colour", "alpha", "width")}}


def _r(values):
    """7 significant digits, as the values are kept."""
    import numpy as np
    return np.array([float(f"{v:.6e}") for v in np.asarray(values, dtype=float).ravel()]).reshape(np.shape(values))


def on_bins(ref_edges, scatter):
    """A curve laid on the reference's bins, as Paint lays it: (y, [down, up]) per reference bin. A bin the curve's
    bins cover exactly (one or several, each finite) is their mean weighted by the inverse of each one's relative
    variance (mkhtml's rule, each bin counted once; a bin without an error weighs 1), its errors that mean's; any
    other bin is NaN. Bins that match one to one keep the curve's numbers."""
    import numpy as np
    lo, hi = np.asarray(scatter.xMins(), dtype=float), np.asarray(scatter.xMaxs(), dtype=float)
    y = np.asarray(scatter.yVals(), dtype=float)
    down, up = np.abs(y - np.asarray(scatter.yMins(), dtype=float)), np.abs(np.asarray(scatter.yMaxs(), dtype=float) - y)
    n = len(ref_edges) - 1
    out, errs = np.full(n, np.nan), np.full((2, n), np.nan)
    for j in range(n):
        a, b = ref_edges[j], ref_edges[j + 1]
        eps_a, eps_b = 1e-9 * abs(a) + 1e-12, 1e-9 * abs(b) + 1e-12
        inside = (lo >= a - eps_a) & (hi <= b + eps_b)
        if not inside.any() or not np.isclose(np.sum(hi[inside] - lo[inside]), b - a) \
                or not np.all(np.isfinite(y[inside])):
            continue
        yi, di, ui = y[inside], down[inside], up[inside]
        with np.errstate(divide="ignore", invalid="ignore"):
            rel = np.where(yi != 0, 0.5 * ((di / yi) ** 2 + (ui / yi) ** 2), 0.0)
        w = np.where(rel > 0, 1.0 / np.where(rel > 0, rel, 1.0), 1.0)
        out[j] = np.sum(w * yi) / np.sum(w)
        errs[0, j] = np.sqrt(np.sum((w * di) ** 2)) / np.sum(w)
        errs[1, j] = np.sqrt(np.sum((w * ui) ** 2)) / np.sum(w)
    return out, errs


def _sweep_of(document: dict, style: dict) -> dict | None:
    """The page's sweep its curves are coloured by (round 33), as plot_pages wrote it, unless the style says otherwise:
    curves.colour_by false, or a sweep "auto" chose with colour_by_after curves or fewer."""
    sweep, curves = document.get("page", {}).get("sweep"), style["curves"]
    if not sweep or curves["colour_by"] is False:
        return None
    return None if sweep.get("auto") and len(sweep["values"]) <= curves["colour_by_after"] else sweep


def _sweep_scale(sweep: dict, style: dict):
    """A sweep's colours (round 33 P7b.1): curves.colormap over its values, linear, or logarithmic where they are numbers,
    all above 0 and spanning more than a factor 100. One value alone sits at the map's middle. The values spread over
    curves.colormap_range's part of the map (plan 21), the colour bar showing that part. The range is plot/scale's, floored
    by curves.min_spread; one value alone ±10 % (V557)."""
    import matplotlib as mpl
    import numpy as np
    values = np.asarray(sweep["values"], dtype=float)
    lo, hi = float(values.min()), float(values.max())
    log = bool(sweep["numeric"] and lo > 0 and hi > 100 * lo)
    shown = _range(values, "curves", style, log)
    norm = (mpl.colors.LogNorm if log else mpl.colors.Normalize)(shown.lo, shown.hi)
    return norm, _map_part(_colormap(style, "curves", "colormap"), style["curves"].get("colormap_range", [0.0, 1.0]))


def _range(values, table: str, style: dict, log: bool):
    """A colour scale's range (plot/scale.range_of, V557) over `values`, floored by `<table>.min_spread`; an absolute floor
    on a log scale refused, naming the key."""
    from painter.scale import range_of
    from core.primitives.errors import HeimdallError
    try:
        return range_of(values, "value", style[table].get("min_spread", False), log)
    except ValueError as error:
        raise HeimdallError(f"style '{table}.min_spread': {error}",
                            hint='a percentage: "1%" spans at least a factor 1.01') from None


def _colormap(style: dict, table: str, key: str):
    """The colour map at a look key (heat.map, curves.colormap): a name or its stops, from runner.colormaps and the
    style's own [colormaps] (plan 21)."""
    return colormaps.colormap(style[table][key], style.get("colormaps"), where=f"style '{table}.{key}'")


def _map_part(cmap, part):
    """`cmap` from part[0] to part[1] of its length (curves.colormap_range), itself for the whole."""
    import matplotlib as mpl
    import numpy as np
    lo, hi = float(part[0]), float(part[1])
    if (lo, hi) == (0.0, 1.0):
        return cmap
    return mpl.colors.ListedColormap(cmap(np.linspace(lo, hi, 256)), name=f"{cmap.name}[{lo:g}:{hi:g}]")


def _pens(curves: list, style: dict, given: frozenset = frozenset(), sweep: dict | None = None) -> list[dict]:
    """Each curve's pen (Draw.hh pens, V67): its own colour, line and width where its look gives them; the others
    take curves.palette in turn, and curves.lines' style, the next each time the palette wraps (mkhtml's
    LineProperties: five curves solid, the sixth dashed). Its line's alpha, its band's and its fill's are `_alpha`'s,
    over the style's layers above base.toml (`given`); a fill's colour (None: the curve's) is resolved here. On a page
    coloured by a sweep (round 33), every curve takes the colour map's colour at its value, the first line style."""
    import matplotlib as mpl
    palette, lines, nxt, out = _palette(style["curves"]["palette"]), style["curves"]["lines"], 0, []
    alphas = style["curves"]
    scale = _sweep_scale(sweep, style) if sweep else None
    for i, c in enumerate(curves):
        look, line = c["look"], lines[0]
        if scale:
            norm, cmap = scale
            name = mpl.colors.to_hex(cmap(norm(sweep["values"][i])))
        elif look.get("colour") is not None:
            name = str(look["colour"])
        else:
            name, line, nxt = str(palette[nxt % len(palette)]), lines[(nxt // len(palette)) % len(lines)], nxt + 1
        out.append({"color": colour(name), "linestyle": _LINES[look.get("line") or line],
                    "linewidth": float(look["width"]) if look.get("width") else float(style["curves"]["width"]),
                    "alpha": _alpha(look.get("alpha"), given, "curves.alpha", style, name, 1.0),
                    "band_alpha": _alpha(None, given, "curves.band_alpha", style, name, alphas["band_alpha"]), "own": name})
        pen = out[-1]
        pen["band"] = _looks(style["curves"]["band_style"], pen["color"], pen["band_alpha"],
                             _hatch({}, name, pen["alpha"], style))
        fill = c.get("fill")
        if fill:
            shade = fill["colour"] or name
            alpha = _alpha(fill["own"], given, "curves.fill_alpha", style, shade, alphas["fill_alpha"])
            pen["fill"] = {"to": fill["to"], "colour": colour(shade), "alpha": alpha,
                           "looks": _looks(fill["style"], colour(shade), alpha, _hatch(fill["hatch"], shade, pen["alpha"], style),
                                           "facecolor")}
    return out


def _hatch(own: dict, shade: str, line_alpha: float, style: dict) -> dict:
    """A hatch's look (round 47): its own colour (`own`, else the fill's `shade`), alpha (its own, else its own colour's
    aa, else the curve line's `line_alpha`, as a hatch was drawn before) and width in points (its own, else
    curves.hatch_width)."""
    name = own.get("colour") or shade
    return {"colour": colour(name), "alpha": _alpha(own.get("alpha"), frozenset(), "", style, own.get("colour") or "", line_alpha),
            "width": float(own.get("width") or style["curves"]["hatch_width"])}


def _looks(how: str, shade: str, alpha: float, hatch: dict, solid_key: str = "color") -> list[dict]:
    """How a fill, a shading or a band is drawn (`fill_style`'s grammar), each a fill_between's keywords, the lowest
    first: solid, `shade` at `alpha`; outline, its edge alone at the hatch's alpha; hatch:<p>, the pattern in the hatch's
    colour, alpha and width; solid+hatch:<p>, the solid and the hatch over it (round 47, V554). `solid_key`: a solid's
    colour keyword as each drew it before (a band's and a shading's `color`, a fill's `facecolor`: a PDF's and an SVG's
    bytes differ), so no page drawn before moves."""
    solid = {solid_key: shade, "alpha": alpha, "linewidth": 0}
    if how == "solid":
        return [solid]
    if how == "outline":
        return [{"facecolor": "none", "edgecolor": shade, "alpha": hatch["alpha"],
                 "linewidth": float(_rc_value("lines.linewidth"))}]
    pattern = how.split("hatch:", 1)[1]
    hatched = {"facecolor": "none", "hatch": pattern, "hatchcolor": hatch["colour"], "hatch_linewidth": hatch["width"],
               "edgecolor": "none", "alpha": hatch["alpha"], "linewidth": 0}
    return [solid, hatched] if how.startswith("solid+") else [hatched]


def _shade(fill_between, looks: list[dict], *args, **kwargs) -> tuple:
    """`fill_between(*args, **kwargs)` once a look, the lowest first; the legend's box, a Patch a look (a tuple of
    them, drawn overlaid)."""
    for look in looks:
        fill_between(*args, **kwargs, **look)
    return _boxes(looks)


def _boxes(looks: list[dict]) -> tuple:
    """A legend's boxes for these looks, a Patch each (a solid's colour its face's alone, as a box was drawn before)."""
    from matplotlib.patches import Patch
    return tuple(Patch(**{("facecolor" if k == "color" else k): v for k, v in look.items()}) for look in looks)


def _size(style: dict, ratio: bool, below: list | None = None) -> tuple[float, float]:
    """The page's inches, as Paint's Style::fitHeight finds them: output.size, or with output.aspect (size's height
    "auto") as tall as a main frame aspect times its width needs, with the margins and, on a page with a ratio pad,
    the pad (ratio.heights, ratio.gap points apart); with [[plot.pads]] (round 30), `below` their heights, each its own
    gap apart."""
    page = style["output"]
    width, height = page["size"]
    if page["aspect"] == "auto":
        return float(width), float(height)
    margins, heights = page["margins"], style["ratio"]["heights"]
    frame = float(page["aspect"]) * float(width) * (1 - margins["left"] - margins["right"])
    if below:
        tall = frame * (heights[0] + sum(below)) / heights[0] + len(below) * float(style["ratio"]["gap"]) / 72.0
    else:
        tall = frame * (heights[0] + heights[1]) / heights[0] + float(style["ratio"]["gap"]) / 72.0 if ratio else frame
    return float(width), tall / (1 - margins["top"] - margins["bottom"])


def _pad_label(pad, data_label: str) -> str:
    """A pad's y title (round 30): its own, else one naming its reference: "MC / Data" or "/ <label>" for a ratio,
    "− Data" or "− <label>" for a difference, "pull vs Data" or "pull vs <label>" for a pull."""
    if pad.label:
        return _text(pad.label)
    name = data_label if pad.against == "data" else _text(pad.against[4:] if pad.against.startswith("fit:") else pad.against)
    return {"ratio": "MC / Data" if pad.against == "data" else f"/ {name}", "difference": f"− {name}",
            "pull": f"pull vs {name}"}[pad.kind]


PULL_LEAST = 3.0                                     # a pull pad's window: at least ±3 σ


def _pad_window(pad, numbers, style: dict) -> tuple[float, float]:
    """A pad's y range (round 30): its own `range`; else a ratio's as the ratio pad's (ratio.range widened, within
    ratio.limits), a difference's symmetric about 0 around its curves and its reference's errors, a pull's symmetric,
    at least ±PULL_LEAST."""
    from painter.engine import ratio
    if pad.range:
        return pad.range
    lo, hi = numbers.x.lo, numbers.x.hi
    if pad.kind == "ratio":
        return ratio.window(pad.series, lo, hi, style["ratio"]["range"], style["ratio"]["limits"])
    if pad.kind == "difference":
        low, high = ratio.symmetric_window(pad.series + ((pad.own,) if pad.own is not None else ()), lo, hi, 0.0)
        return (low, high) if high > 0 else (-1.0, 1.0)
    return ratio.symmetric_window(pad.series, lo, hi, PULL_LEAST)


def _pad(pax, pad, curves: list, pens: list, numbers, style: dict, data_label: str) -> None:
    """One of [[plot.pads]] (round 30 P5d.1): its reference's own errors (the data's points at 1 or 0, a curve's band
    in its colour), each of its curves against it in the curve's pen as the ratio pad draws them, its window, title
    and y ticks (ratio.ticks, ratio.minor, ratio.decimals). Linear always."""
    import matplotlib as mpl
    import numpy as np
    errors, data = style["curves"]["errors"], style["data"]
    if pad.own is not None:
        s, at = pad.own, 0.5 * (pad.own.lo + pad.own.hi)
        if pad.own.data:
            shape = _markers()[data["marker"]]
            pax.errorbar(at, _r(s.y), xerr=[at - s.lo, s.hi - at] if data["x_bars"] else None, yerr=_r(s.err),
                         fmt=shape["mpl"], color=colour(data["colour"]), markersize=float(data["marker_size"]),
                         markerfacecolor=None if shape.get("filled", True) else "none",
                         elinewidth=float(style["curves"]["width"]), linewidth=0, zorder=LAYER["data"])
        else:
            mine = next(f.curve for f in numbers.fits if f.label == pad.against[4:]) if pad.against.startswith("fit:") \
                else [c.label for c in numbers.curves].index(pad.against)
            edges = np.append(s.lo, s.hi[-1])
            _band(pax, edges, _r(s.y - s.err), _r(s.y + s.err), pens[mine], _curve_layer(mine))
    for i, s in zip(pad.indices, pad.series):
        pen, c = pens[i], curves[i]
        edges, y, err = np.append(s.lo, s.hi[-1]), _r(s.y), _r(s.err)
        if all(np.isnan(v) for v in y):
            continue
        zorder, x = _curve_layer(i), 0.5 * (s.lo + s.hi)
        _steps(pax, edges, y, pen, zorder)
        if pad.kind == "pull":
            continue
        if c["band"] or errors == "band":
            _band(pax, edges, y - err, y + err, pen, zorder)
        elif errors == "bars":
            pax.errorbar(x, y, yerr=err, fmt="none", ecolor=pen["color"], elinewidth=pen["linewidth"],
                         xerr=[x - s.lo, s.hi - x] if style["curves"]["x_bars"] else None, alpha=pen["alpha"],
                         zorder=zorder)
    lo, hi = _pad_window(pad, numbers, style)
    pax.set_ylim(lo, hi)
    pax.set_ylabel(_pad_label(pad, data_label), **_title_place("y", style, centred=True))
    _ticks(pax.yaxis, style["ratio"]["ticks"], style["ratio"]["minor"], (lo, hi), "linear")
    pax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g") if not style["ratio"]["decimals"]
                                  else mpl.ticker.ScalarFormatter(useOffset=False))


CORNERS = {"top-left": "upper left", "top-right": "upper right", "bottom-left": "lower left", "bottom-right": "lower right"}


def _flows(numbers, end: str) -> list[tuple[int, float]]:
    """Each curve's flow past `end` ("lo", "hi"), (its index, its value), where it is finite and not 0."""
    return [(i, getattr(s, f"flow_{end}")) for i, s in enumerate(numbers.curves)
            if math.isfinite(getattr(s, f"flow_{end}")) and getattr(s, f"flow_{end}") != 0]


def _flow_arrows(ax, numbers, pens: list, style: dict) -> None:
    """axes.x.flow "arrows" (round 32 C7): past each end with a flow, a line a curve, "◀ count" at the left and
    "count ▶" at the right, in the curve's colour, inside the frame's lower corners; at most axes.x.flow_max lines,
    then "+n more"."""
    most = int(style["axes"]["x"]["flow_max"])
    size = float(style["text"]["legend"]) * float(style["legend"]["scale"])
    for end, x, ha in (("lo", 0.01, "left"), ("hi", 0.99, "right")):
        found = _flows(numbers, end)
        lines = [(f"◀ {v:.3g}" if end == "lo" else f"{v:.3g} ▶", pens[i]["color"]) for i, v in found[:most]]
        if len(found) > most:
            lines.append((f"+{len(found) - most} more", "black"))
        for n, (text, shade) in enumerate(lines):
            ax.text(x, 0.02 + n * 0.055, text, transform=ax.transAxes, ha=ha, va="bottom", color=shade, fontsize=size,
                    zorder=LAYER["legend"])


def _flow_bins(ax, numbers, pens: list, xlo: float, xhi: float) -> tuple[float, float, list]:
    """axes.x.flow "bins" (round 32 C7): past each end with a flow, a half-width bin (half the end bin's width) holding
    each curve's flow, hatched in its colour. Returns the x range grown to hold them, and each bin's centre and its
    tick's text, "≤ a" or "≥ b" (`_flow_ticks`)."""
    curves = numbers.curves
    if not curves:
        return xlo, xhi, []
    first, last = curves[0], curves[0]
    marks = []
    for end, edge, width in (("lo", float(first.lo[0]), 0.5 * float(first.hi[0] - first.lo[0])),
                             ("hi", float(last.hi[-1]), 0.5 * float(last.hi[-1] - last.lo[-1]))):
        found = _flows(numbers, end)
        if not found:
            continue
        a, b = (edge - width, edge) if end == "lo" else (edge, edge + width)
        for i, value in found:
            ax.bar(0.5 * (a + b), value, width=b - a, fill=False, hatch="////", edgecolor=pens[i]["color"],
                   linewidth=pens[i]["linewidth"], zorder=_curve_layer(i))
        marks.append((0.5 * (a + b), f"≤ {edge:g}" if end == "lo" else f"≥ {edge:g}"))
        xlo, xhi = (min(xlo, a), xhi) if end == "lo" else (xlo, max(xhi, b))
    return xlo, xhi, marks


def _flow_ticks(lowest, marks: list, style: dict) -> None:
    """The flow bins' ticks: each text under its bin's centre, below the lowest frame, as a tick label sits."""
    import matplotlib as mpl
    pad = float(mpl.rcParams["xtick.major.pad"]) + float(mpl.rcParams["xtick.major.size"])
    for x, text in marks:
        lowest.annotate(text, xy=(x, 0.0), xycoords=lowest.get_xaxis_transform(), xytext=(0.0, -pad),
                        textcoords="offset points", ha="center", va="top", fontsize=float(style["text"]["labels"]))


def _exponent(ax, how: str) -> None:
    """axes.y.exponent (round 32 C4): where the y tick labels share a power of ten, "label" moves it into the y title
    ("… [×10ⁿ]") and hides matplotlib's offset text; "off" writes the numbers whole; "corner" leaves matplotlib's own.
    Labels sharing no power: nothing changes."""
    import matplotlib as mpl
    fmt = ax.yaxis.get_major_formatter()
    if how == "corner" or not isinstance(fmt, mpl.ticker.ScalarFormatter):
        return
    if how == "off":
        fmt.set_scientific(False)
        return
    fmt.set_locs(ax.yaxis.get_majorticklocs())
    power = fmt.orderOfMagnitude
    if power and not fmt.offset:                             # an added offset stays matplotlib's
        ax.yaxis.offsetText.set_visible(False)
        title = ax.get_ylabel()
        ax.set_ylabel((title + " " if title else "") + rf"[$\times 10^{{{power}}}$]")


def _label_block(ax, page, block: dict, style: dict) -> None:
    """[plot.label] (round 32 C3): its text, each {field} filled from Rivet's metadata for the page's analysis and the
    Run's name (meta.text_of), in a box without a frame at its corner of the main frame, at text.corner's size."""
    from matplotlib.offsetbox import AnchoredText

    from painter.mpl import meta
    text = meta.text_of(block.get("text", ""), page.object, page.document["page"].get("run", ""))
    if not text.strip():
        return
    box = AnchoredText(_text(text), loc=CORNERS[block.get("place", "top-left")], frameon=False,
                       prop={"size": float(style["text"]["corner"])})
    box.set_zorder(LAYER["legend"])
    ax.add_artist(box)


def _fit_lines(one) -> list[str]:
    """A fit's text (round 31 P5e.2): its label, each parameter as value ± error, and χ²/ndf."""
    f = one.fit
    ratio = f"{f.chi2 / f.ndf:.3g}" if f.ndf > 0 else "–"
    return [_text(one.label)] + [f"{n} = {v:.4g} ± {e:.2g}" for n, v, e in zip(f.names, f.values, f.errors)] \
        + [f"χ²/ndf = {f.chi2:.3g}/{f.ndf} = {ratio}"]


def _fits(ax, numbers, pens: list, style: dict) -> list[tuple]:
    """Each valid fit of the page drawn over its range in its curve's colour (dashed), with its ±1σ band at the curve's
    band alpha for draw = "band": per fit, its legend handle and text (show = "legend": the label and its numbers;
    "box": the label; "none": no entry), (None, "") for an invalid fit (said by the engine, not drawn)."""
    import numpy as np
    from matplotlib.lines import Line2D
    out = []
    for one in numbers.fits:
        if not one.fit.valid:
            out.append((None, ""))
            continue
        pen = pens[one.curve]
        lo, hi = max(one.fit.range[0], numbers.x.lo), min(one.fit.range[1], numbers.x.hi)
        x = np.geomspace(lo, hi, 200) if ax.get_xscale() == "log" and lo > 0 else np.linspace(lo, hi, 200)
        zorder = _curve_layer(one.curve) + 0.5
        look = dict(color=pen["color"], linestyle="--", linewidth=pen["linewidth"], alpha=pen["alpha"])
        ax.plot(x, one.fit.at(x), zorder=zorder, **look)
        if one.draw == "band":
            low, high = one.fit.band(x)
            _shade(ax.fill_between, pen["band"], x, low, high, zorder=zorder)
        text = {"legend": "\n".join(_fit_lines(one)), "box": _text(one.label), "none": ""}[one.show]
        out.append((Line2D([], [], **look) if text else None, text))
    return out


def _fit_box(ax, boxed: list, style: dict) -> None:
    """show = "box": every such fit's numbers in one box at the frame's lower left, at the legend's text size."""
    from matplotlib.offsetbox import AnchoredText
    box = AnchoredText("\n\n".join("\n".join(lines) for lines in boxed), loc="lower left", frameon=False,
                       prop={"size": float(style["text"]["legend"]) * float(style["legend"]["scale"])})
    box.set_zorder(LAYER["legend"])
    ax.add_artist(box)


def _pad_marks(pad, pens: list) -> list[dict]:
    """A pad's curves as `_overflow_marks` takes them (P5d.2): each one's edges, values and pen."""
    import numpy as np
    return [{"edges": np.append(s.lo, s.hi[-1]), "y": _r(s.y), "low": _r(s.y), "high": _r(s.y),
             "zorder": _curve_layer(i), **_line(pens[i])} for i, s in zip(pad.indices, pad.series)]


def _rgba(name: str) -> tuple[float, float, float, float]:
    """A "#rrggbb" or "#rrggbbaa" colour as matplotlib's (r, g, b, a), from 0 to 1."""
    parts = [int(name[i:i + 2], 16) / 255 for i in range(1, len(name), 2)]
    return tuple(parts + [1.0] * (4 - len(parts)))


def _figure(curves: list, reference: dict | None, page, numbers, window):
    """The page: its frames within output.margins (the main one over a ratio pad by ratio.heights, ratio.gap
    apart), the curves and the reference, the axes, the legend, the titles and the overflow marks."""
    import matplotlib as mpl
    import numpy as np

    style, doc = page.style, page.document["page"]
    pads = tuple(numbers.pads)                       # round 30: [[plot.pads]], each its own frame; ratio.show none then
    parts = [p.height or float(style["ratio"]["heights"][1]) for p in pads]
    width, height = _size(style, bool(doc["ratio"]), parts or None)
    margins = style["output"]["margins"]
    frame = dict(left=margins["left"], right=1 - margins["right"], top=1 - margins["top"], bottom=margins["bottom"])
    fig = new_figure(width, height, float(style["output"]["dpi"]))
    ratio = bool(doc["ratio"]) and window is not None and not pads
    lows = []                                        # the frames under the main one: the ratio pad, or the pads
    if pads:
        gap, n = float(style["ratio"]["gap"]) / 72.0, len(pads) + 1
        tall = height * (frame["top"] - frame["bottom"])
        grid = fig.add_gridspec(n, 1, height_ratios=[float(style["ratio"]["heights"][0])] + parts,
                                hspace=n * gap / max(tall - (n - 1) * gap, 1e-6), **frame)
        ax, rax = fig.add_subplot(grid[0]), None
        lows = [fig.add_subplot(grid[i], sharex=ax) for i in range(1, n)]
    elif ratio:
        gap = float(style["ratio"]["gap"]) / 72.0                                   # inches between the frames
        tall = height * (frame["top"] - frame["bottom"])
        grid = fig.add_gridspec(2, 1, height_ratios=[float(h) for h in style["ratio"]["heights"]],
                                hspace=2 * gap / max(tall - gap, 1e-6), **frame)
        ax = fig.add_subplot(grid[0])
        rax = fig.add_subplot(grid[1], sharex=ax)
        lows = [rax]
    else:
        ax, rax = fig.add_subplot(fig.add_gridspec(1, 1, **frame)[0]), None

    scatters = [c["scatter"] for c in curves] + ([reference["scatter"]] if reference else [])
    names = numbers.curves[0].categories if numbers.curves else ()     # a categorical axis: linear, its bins named
    sx, sy = "linear" if names else _scale(doc, style, "x"), _scale(doc, style, "y")
    logy = sy == "log" and any(np.any(np.asarray(s.yVals()) > 0) for s in scatters)
    (xlo, xhi), y_given = _limits(numbers)
    if xlo is None:
        xlo, xhi = min(min(s.xMins()) for s in scatters), max(max(s.xMaxs()) for s in scatters)
    ylim = y_given if y_given[0] is not None and not (logy and y_given[0] <= 0) else _ylim(scatters, logy, float(style["axes"]["y"]["margin"]))
    _set_scale(ax, "x", sx, style)
    _set_scale(ax, "y", "log" if logy else sy if sy != "log" else "linear", style)

    given = _given(page.document.get("style", {}))
    sweep = _sweep_of(page.document, style)
    pens = _pens(curves, style, given, sweep)
    if doc.get("highlight"):                                 # round 50: the rest at half their alpha
        for c, pen in zip(curves, pens):
            if c["index"] not in doc["highlight"]:
                pen["alpha"] *= 0.5

    def shading(b):                                 # its colour as written, else its `from` curve's; its alpha by the rule
        name = b.get("colour") or pens[b["from"]]["own"]
        alpha = _alpha(b.get("alpha"), given, "curves.fill_alpha", style, name, style["curves"]["fill_alpha"])
        hatch = _hatch({k: b.get(f"hatch_{k}") for k in ("colour", "alpha", "width")}, name, pens[b["from"]]["alpha"], style)
        return {"from": b["from"], "to": b["to"], "label": b.get("label"),
                "looks": _looks(b.get("fill_style", "solid"), colour(name), alpha, hatch)}
    between = [shading(b) for b in page.document.get("fill_between", [])]
    handles, overflow = _curves(ax, rax, curves, reference, pens, style, (ylim[0], logy), between, given)
    fitted = _fits(ax, numbers, pens, style)               # round 31 P5e.2: each valid fit over its range
    flow, flow_marks = style["axes"]["x"]["flow"], []
    if flow == "bins" and sx == "linear" and not names:   # round 32 C7: room for a half-width bin past each end
        xlo, xhi, flow_marks = _flow_bins(ax, numbers, pens, xlo, xhi)
    ax.set_xlim(xlo, xhi)
    ax.set_ylim(*ylim)

    _axes(ax, rax, doc, style, lows, [1.0 if p.kind == "ratio" else 0.0 for p in pads] or (1.0,))
    lowest = lows[-1] if lows else ax
    for pax, pad in zip(lows if pads else (), pads):
        _pad(pax, pad, curves, pens, numbers, style, _text((page.document.get("data") or {}).get("label", "Data")))
    if pads:                                                 # round 32 C5: every frame's title in one column
        fig.align_ylabels((ax, *lows))
    if rax is not None:
        lo, hi = window
        log = style["ratio"]["scale"] == "log"
        cut = not style["ratio"]["gap"] and style["axes"]["edge_labels"] == "drop"     # the joint's top label cut
        if log:                                                # ratios as factors: 0.5 and 2 alike from 1
            rax.set_yscale("log")
            hi = hi / (hi / lo) ** _JOINED if cut else hi
        rax.set_ylim(lo, hi - _JOINED * (hi - lo) if cut and not log else hi)
        rax.set_ylabel(_text(doc.get("ratio_label", "Ratio")), **_title_place("y", style, centred=True))
        _ticks(rax.yaxis, style["ratio"]["ticks"], style["ratio"]["minor"], (lo, hi), "log" if log else "linear")
        if log:                                                # 1, 2 and 5 a decade, named as numbers (0.5, 1, 2)
            rax.yaxis.set_major_locator(mpl.ticker.LogLocator(base=10.0, subs=(1.0, 2.0, 5.0), numticks=np.inf))
            rax.yaxis.set_minor_locator(mpl.ticker.LogLocator(base=10.0, subs=np.arange(1.0, 10.0), numticks=np.inf)
                                        if style["ratio"]["minor"] not in (0, 1) else mpl.ticker.NullLocator())
            rax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
        rax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%g") if log or not style["ratio"]["decimals"]
                                      else mpl.ticker.ScalarFormatter(useOffset=False))
        fig.align_ylabels((ax, rax))                          # round 32 C5: both titles in one column, always
    if logy:
        ax.yaxis.set_major_locator(mpl.ticker.LogLocator(base=10.0, numticks=np.inf))
        ax.yaxis.set_minor_locator(mpl.ticker.LogLocator(base=10.0, subs=np.arange(0.1, 1, 0.1), numticks=np.inf))
    if not logy:
        _exponent(ax, style["axes"]["y"]["exponent"])
    if rax is not None and not style["ratio"]["gap"] and style["axes"]["edge_labels"] == "drop":   # as Paint's
        ax.yaxis.set_major_formatter(_below_joint(mpl, ax.yaxis.get_major_formatter(), ax, float(style["text"]["labels"])))
    if doc.get("x_labels"):                                  # V160: a statistic's points named under their bins
        s = curves[0]["scatter"]
        lowest.set_xticks(0.5 * (np.asarray(s.xMins()) + np.asarray(s.xMaxs())), [_text(t) for t in doc["x_labels"]],
                               rotation=90)
        lowest.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    elif names:                                              # round 27 P5a.3: a tick per category, its name
        _categories(fig, lowest, numbers.curves[0], style["axes"]["x"]["category_rotation"])
    elif numbers.curves and numbers.curves[0].integer and style["axes"]["x"]["ticks"] == "auto":
        lowest.xaxis.set_major_locator(mpl.ticker.MaxNLocator(integer=True))     # P5a.4: on integers

    if sweep:                                                # round 33 P7b.2: the curves in the colour bar
        handles = {k: h for k, h in handles.items() if not isinstance(k, int)}
    listed = [curves[i] for i in doc["order"]] if doc.get("order") else curves     # round 50: the board's order
    handles = _in_order(handles, [c["index"] for c in listed])
    labels = ([reference["label"]] if reference else []) + ([] if sweep else [c["label"] for c in listed]) \
        + [_text(b["label"]) for b in between if b["label"]]
    for n, (h, text) in enumerate(_key(doc.get("legend_key", []) if style["legend"]["key"] else [], style, pens)):  # V538
        handles[("key", n)] = h
        labels.append(text)
    handles.update({("fit", n): h for n, (h, _) in enumerate(fitted) if h is not None})
    labels += [text for h, text in fitted if h is not None]
    header, fixed = _text(doc.get("legend_header", "")), [_text(t) for t in doc.get("quantities", [])]
    if fixed and style["legend"]["quantities"] == "header":   # round 28 P5b.4: the fixed quantities under the header
        header = "\n".join(([header] if header else []) + fixed)
    legend = _legend(fig, ax, list(handles.values()), labels, header, style, numbers.legend or "top-right")
    if fixed and style["legend"]["quantities"] == "corner":
        _quantities(ax, fixed, style)
    if flow == "arrows":                                     # round 32 C7
        _flow_arrows(ax, numbers, pens, style)
    _flow_ticks(lowest, flow_marks, style)
    if doc.get("label_block"):                               # round 32 C3: the analysis label block
        _label_block(ax, page, doc["label_block"], style)
    boxed = [_fit_lines(f) for f in numbers.fits if f.fit.valid and f.show == "box"]
    if boxed:
        _fit_box(ax, boxed, style)
    if style["axes"]["edge_labels"] == "inside":
        for a in (ax, *lows):                               # each joint's labels within their own pad
            _inside(a.yaxis, "y")
        if not doc.get("x_labels") and not names:
            _inside(lowest.xaxis, "x")
    _titles(ax, page)
    out = legend is not None and isinstance(style["legend"]["position"], str) and style["legend"]["position"].startswith("out-")
    if out:
        legend.set_visible(False)                       # placed last: the right titles next to the frame, it past them
    _right(fig, ax, rax if not pads else lows[0], page, below=lows)    # frame, titles, bar, legend (2026-12-09)
    bar = _colour_bar(fig, ax, sweep, style, None) if sweep else None
    if out:
        _outside(fig, ax, rax, legend, style, data=reference is not None, below=lows, beside=(bar,) if bar else ())
    _overflow_marks(ax, overflow, doc.get("y_range", ["default", "default"]), lows[0] if lows else None)
    for i, (pax, pad) in enumerate(zip(lows if pads else (), pads)):     # P5d.2: a pad's marks past its own range
        if pad.range:
            _overflow_marks(pax, _pad_marks(pad, pens), list(pad.range), lows[i + 1] if i + 1 < len(lows) else None,
                            over=lows[i - 1] if i else ax)
    return fig


def _limits(numbers) -> tuple[tuple, tuple]:
    """The axes' ranges Paint drew: ((x low, x high), (y low, y high)), an axis (None, None) where the page leaves it
    to the tool (no gutter: `x_tool`/`y_tool`), as ROOT chose it for Paint."""
    out = []
    for (lo, hi), tool in (((numbers.x.lo, numbers.x.hi), numbers.x_tool), ((numbers.y.lo, numbers.y.hi), numbers.y_tool)):
        given = not tool and math.isfinite(lo) and math.isfinite(hi)
        out.append((float(lo), float(hi)) if given else (None, None))
    return out[0], out[1]


def _step(width: float) -> float:
    """The smallest 1, 2 or 5 × 10^k at least `width`: the round step giving at most n ticks over a range n widths wide."""
    power = 10.0 ** math.floor(math.log10(width))
    return next(m * power for m in (1, 2, 5, 10) if m * power >= width * (1 - 1e-9))


def _heatmap(page):
    """A heat map page as Paint drew it (Draw.hh heatmapAs): the page's one 2D object, each bin coloured by heat.map
    from its value (a Histo2D's sum of weights, an Estimate2D's value: what App_yd2rt hands Paint), an empty bin left
    blank; log z with the page's logz; the colour scale beside the frame, titled z_label, in the right margin, 0.14 of
    the page wider than a 1D page's; the frame, ticks, titles and text a 1D page's. x_range and y_range take the whole
    bins holding their ends, within the object."""
    import matplotlib as mpl
    import numpy as np
    import yoda

    style, doc = page.style, page.document["page"]
    made = yoda.read(str(page.sources[0]))[page.variants[0]]
    xs, ys = np.asarray(made.xEdges(), dtype=float), np.asarray(made.yEdges(), dtype=float)
    z = np.full((len(ys) - 1, len(xs) - 1), np.nan)
    for b in made.bins():
        value = b.sumW() if hasattr(b, "sumW") else b.val()
        z[np.searchsorted(ys, b.yMid()) - 1, np.searchsorted(xs, b.xMid()) - 1] = value
    logz = _scale(doc, style, "z") == "log"
    finite = z[np.isfinite(z)]
    z[~np.isfinite(z) | (z == 0) | ((z <= 0) if logz else False)] = np.nan          # ROOT's COLZ leaves these blank
    shown = z[np.isfinite(z)]
    # ROOT's z: the bins' least to greatest (a log z's above 0), 10 % either way if they are one; heat.min_spread floors it
    ranged = _range(shown if logz else finite, "heat", style, logz)
    norm = (mpl.colors.LogNorm if logz else mpl.colors.Normalize)(ranged.lo, ranged.hi)

    width, height = _size(style, bool(doc.get("ratio")))
    margins = style["output"]["margins"]
    right = 1 - margins["right"] - _HEAT_SCALE
    fig = new_figure(width, height, float(style["output"]["dpi"]))
    ax = fig.add_subplot(fig.add_gridspec(1, 1, left=margins["left"], right=right, top=1 - margins["top"],
                                          bottom=margins["bottom"])[0])
    ax.set_xscale(_scale(doc, style, "x"))
    ax.set_yscale(_scale(doc, style, "y"))
    mesh = ax.pcolormesh(xs, ys, np.ma.masked_invalid(z), cmap=_colormap(style, "heat", "map"), norm=norm, rasterized=False,
                         zorder=LAYER["cells"])
    numbers = _numbers(page)                             # the engine's: its ends widened to whole bins
    ax.set_xlim(numbers.x.lo, numbers.x.hi)
    ax.set_ylim(numbers.y.lo, numbers.y.hi)
    _axes(ax, None, doc, style)
    frame = ax.get_position()
    scale = fig.add_axes((right + 0.01, frame.y0, 0.04, frame.height))
    bar = fig.colorbar(mesh, cax=scale)
    bar.set_label(_text(doc.get("z_label", "")), **_title_place("y", style))
    bar.outline.set_linewidth(float(style["axes"]["frame_width"]))
    scale.tick_params(which="both", direction="out", width=float(style["axes"]["frame_width"]))
    _titles(ax, page)
    return fig


def _categories(fig, ax, s, rotation) -> None:
    """A categorical axis's ticks (round 27 P5a.3): one at each bin's centre with its name, no minor ones; turned by
    `rotation` degrees, or with "auto" 0, or 45 where two neighbours' names would overlap."""
    import matplotlib as mpl

    ax.set_xticks(0.5 * (s.lo + s.hi), [_text(n) for n in s.categories])
    ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    if rotation == "auto":
        renderer = fig.canvas.get_renderer()
        boxes = [t.get_window_extent(renderer) for t in ax.get_xticklabels() if t.get_visible() and t.get_text()]
        rotation = 45 if any(a.x1 > b.x0 for a, b in zip(boxes, boxes[1:])) else 0
    if rotation:
        for t in ax.get_xticklabels():
            t.set_rotation(rotation)
            t.set_horizontalalignment("right" if rotation > 0 else "left")
            t.set_rotation_mode("anchor")


def _below_joint(mpl, inner, ax, size: float):
    """`ax`'s y formatter that leaves out its lowest label when it stands within one label's height (`size`, points)
    of the frame's bottom, where a joined ratio pad's top label is, as Paint's; every other label as `inner` writes it."""

    class BelowJoint(mpl.ticker.Formatter):
        def set_axis(self, axis):
            super().set_axis(axis)
            inner.set_axis(axis)

        def set_locs(self, locs):
            super().set_locs(locs)
            inner.set_locs(locs)

        def get_offset(self):
            return inner.get_offset()

        def __call__(self, x, pos=None):
            lo, hi = ax.get_ylim()
            if ax.get_yscale() == "log":
                at = (math.log10(x) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) if x > 0 and lo > 0 else -1.0
            else:
                at = (x - lo) / (hi - lo)
            height = ax.get_position().height * ax.figure.get_size_inches()[1] * 72.0
            return "" if -1e-9 <= at and at * height < size else inner(x, pos)

    return BelowJoint()


def _inside(axis, name: str) -> None:
    """axes.edge_labels "inside" (round 27 P5a.1): a major tick label whose tick lies on its pad's edge rests on that
    edge within its pad: y's lowest va="bottom", its highest va="top"; x's leftmost ha="left", its rightmost
    ha="right". The ticks are made now, as many as the locator gives at these limits, so none drawn later is copied
    from an edge's tick."""
    lo, hi = axis.get_view_interval()
    scale = axis.get_transform()
    a, b = (float(v) for v in scale.transform([lo, hi]))
    locs = list(axis.get_majorticklocs())
    ticks = axis.get_major_ticks(len(locs))
    for tick, loc in zip(ticks, locs):
        if not math.isfinite(at := float(scale.transform([loc])[0])) or b == a:
            continue
        where = (at - a) / (b - a)
        end = "low" if abs(where) < 1e-6 else "high" if abs(where - 1) < 1e-6 else ""
        if not end:
            continue
        for label in (tick.label1, tick.label2):
            if name == "y":
                label.set_verticalalignment("bottom" if end == "low" else "top")
            else:
                label.set_horizontalalignment("left" if end == "low" else "right")


def _title_place(axis: str, style: dict, centred: bool = False) -> dict:
    """An axis title's place: at its axis's end (the x title's right, the y title's top) or centred
    (axes.titles_at_ends; the ratio pad's always, `centred`), axes.title_pad points from the tick labels ("auto": half
    the title's size)."""
    ends = style["axes"]["titles_at_ends"] and not centred
    given = style["axes"]["title_pad"][0 if axis == "x" else 1]
    pad = 0.5 * float(style["text"]["title"]) if given == "auto" else float(given)
    if axis == "x":
        return {"loc": "right" if ends else "center", "labelpad": pad}
    return {"loc": "top" if ends else "center", "labelpad": pad}


def _scale(doc: dict, style: dict, axis: str) -> str:
    """The axis's scale: axes.<axis>.scale's, or with "auto" the page's own (its .plot's LogX, LogY, LogZ), as Paint's Page."""
    chosen = style["axes"][axis]["scale"]
    return chosen if chosen != "auto" else "log" if doc.get(f"log{axis}") else "linear"


def _set_scale(ax, name: str, scale: str, style: dict) -> None:
    """One axis's scale; symlog as Paint's (Transform.hh symlog: base 10, linear within axes.symlog_linear, linscale
    1), logit labelled as Paint's (%g: 0.01, 0.5, 0.99)."""
    import matplotlib as mpl
    set_scale, axis = (ax.set_xscale, ax.xaxis) if name == "x" else (ax.set_yscale, ax.yaxis)
    if scale == "symlog":
        set_scale("symlog", linthresh=float(style["axes"]["symlog_linear"]), linscale=1.0, base=10)
    elif scale == "logit":
        set_scale("logit")
        axis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:.15g}"))
        axis.set_minor_formatter(mpl.ticker.NullFormatter())
    else:
        set_scale(scale)


_GRID_WIDTH = 0.5                          # Draw.hh's gridWidth; the colours are palettes.toml's [grid], as Paint's


def _axes(ax, rax, doc: dict, style: dict, below: list | None = None, unity: tuple = (1.0,)) -> None:
    """The axis titles, below the lowest frame and beside the main one, the ticks on every side asked, axes.<axis>.ticks
    and .minor (`_ticks`; the ratio pad's y is ratio.ticks and .minor), and axes.grid under all else. `below`: the
    frames under the main one (the ratio pad, or round 30's pads), each with ratio.grid and, with ratio.unity, a line
    at its `unity` value (1 for a ratio, 0 for a difference or pull)."""
    below = list(below) if below else ([rax] if rax is not None else [])
    lowest = below[-1] if below else ax
    lowest.set_xlabel(_text(doc.get("x_label", "")), **_title_place("x", style))
    ax.set_ylabel(_text(doc.get("y_label", "")), **_title_place("y", style))
    for a in ([ax] + below)[:-1]:
        a.tick_params(axis="x", which="both", labelbottom=False)
    for a in [ax] + below:
        a.tick_params(which="both", top=style["axes"]["ticks_all_sides"], right=style["axes"]["ticks_all_sides"])
    for name, axis, scale in (("x", ax.xaxis, ax.get_xscale()), ("y", ax.yaxis, ax.get_yscale())):
        _ticks(axis, style["axes"][name]["ticks"], style["axes"][name]["minor"], sorted(axis.get_view_interval()), scale)
    for a in [ax] + below:                                  # the frame over all drawn in it (LAYER)
        for part in (a.xaxis, a.yaxis, *a.spines.values()):
            part.set_zorder(LAYER["frame"])
    for a, y_key in [(ax, ("axes", "y"))] + [(b, ("ratio",)) for b in below]:
        chosen = {"x": _grid_of(style, ("axes", "x")), "y": _grid_of(style, y_key)}   # over a heat map's cells; under the rest
        for which in ("major", "minor"):
            named = tuple(n for n in ("x", "y") if chosen[n] == "both" or (which == "major" and chosen[n] == "major"))
            if named:
                a.add_artist(_grid(a, which, _grid_look(style, which), named))
    if style["ratio"]["unity"]:                             # the line at 1, in the frame's colour, under the curves
        import matplotlib
        for b, at in zip(below, unity):
            b.axhline(at, color=matplotlib.rcParams["axes.edgecolor"], linewidth=float(style["axes"]["frame_width"]),
                      zorder=LAYER["grid"])


def _grid_of(style: dict, at: tuple) -> str:
    """One axis's grid (round 27 P5a.2): axes.x.grid, axes.y.grid or ratio.grid; "auto" is axes.grid's."""
    table = style
    for part in at:
        table = table[part]
    given = table.get("grid", "auto")
    return style["axes"]["grid"] if given == "auto" else given


def _grid_look(style: dict, which: str) -> dict:
    """The look of the grid's `which` lines: axes.grid_look's, its "auto" colour palettes.toml's [grid]."""
    look = dict(style["axes"].get("grid_look", {}).get(which, {}))
    named = look.get("colour", "auto")
    return {"colour": load_palettes().grid[which] if named == "auto" else colour(named),
            "alpha": float(look.get("alpha", 1.0)), "width": float(look.get("width", _GRID_WIDTH)),
            "style": _LINES.get(look.get("style", "solid"), "-")}


def _grid(ax, which: str, look, named: tuple = ("x", "y")):
    """The grid of one frame, under its frame and its axes (round 25): matplotlib draws a gridline with its tick, at
    the axis's zorder, so one could cross the other axis's ticks, and over a heat map tie with the frame's lines. These
    lie at LAYER's grid, at the ticks the axis has when the page is drawn: the `named` axes' lines, in `look`
    (`_grid_look`; a colour alone, round 25's look)."""
    import matplotlib as mpl
    from matplotlib.collections import LineCollection
    look = look if isinstance(look, dict) else {"colour": look, "alpha": 1.0, "width": _GRID_WIDTH, "style": "-"}

    class Grid(mpl.artist.Artist):
        def draw(self, renderer):
            for axis, transform, across in ((ax.xaxis, ax.get_xaxis_transform(), True),
                                            (ax.yaxis, ax.get_yaxis_transform(), False)):
                if ("x" if across else "y") not in named:
                    continue
                lo, hi = sorted(axis.get_view_interval())
                slack = 1e-9 * max(abs(lo), abs(hi), hi - lo)
                at = [float(v) for v in (axis.get_majorticklocs() if which == "major" else axis.get_minorticklocs())
                      if lo - slack <= v <= hi + slack]
                lines = LineCollection([[(v, 0.0), (v, 1.0)] if across else [(0.0, v), (1.0, v)] for v in at],
                                       colors=look["colour"], linewidths=look["width"], linestyles=look["style"],
                                       alpha=look["alpha"] if look["alpha"] < 1 else None, transform=transform, snap=True)
                lines.set_figure(self.get_figure())
                lines.draw(renderer)

    grid = Grid()
    grid.set_zorder(LAYER["grid"])
    return grid


#: The most labelled ticks an `interval` may give over its axis's range.
_MOST_TICKS = 99


def _ticks(axis, ticks, minor, span, scale: str) -> None:
    """One axis's ticks, one grammar for every axis (round 25): `ticks` "auto" leaves matplotlib's; on a linear axis,
    { count = N } at most N a round step apart (`_step`: the smallest 1, 2 or 5 × 10^k giving at most N over `span`),
    { interval = x } a tick every x; a table holding both takes the key written last. A log axis keeps its decades.
    `minor` N cuts each step into N on a linear axis, 0 (or 1) draws none; "auto" is 5 under a table and matplotlib's
    own under "auto"."""
    import matplotlib as mpl
    given = isinstance(ticks, dict) and bool(ticks)
    if given and scale == "linear":
        key = list(ticks)[-1]
        lo, hi = span
        step = float(ticks[key]) if key == "interval" else _step((hi - lo) / int(ticks[key]))
        if (hi - lo) / step > _MOST_TICKS:
            raise ValueError(f"ticks = {{ interval = {ticks[key]:g} }} marks {(hi - lo) / step:.0f} ticks over "
                             f"{lo:g} to {hi:g}: at most {_MOST_TICKS}")
        axis.set_major_locator(mpl.ticker.MultipleLocator(step))
    cuts = 5 if minor == "auto" and given and scale == "linear" else minor
    if cuts == "auto":
        return
    if int(cuts) <= 1:
        axis.set_minor_locator(mpl.ticker.NullLocator())
    elif scale == "linear":
        axis.set_minor_locator(mpl.ticker.AutoMinorLocator(int(cuts)))


def _ylim(scatters: list, logy: bool, margin: float = 0.1) -> tuple[float, float]:
    """The y range when the page leaves it to the tool (axes.y.gutter "native"), as mkhtml leaves room: `margin`
    (axes.y.margin) of the largest value above it and down to 0 (linear; below a negative smallest by as much), or the
    decades around the values widened by as much (log)."""
    import numpy as np
    values = np.concatenate([np.asarray(s.yVals(), dtype=float) for s in scatters])
    values = values[np.isfinite(values)]
    if not values.size:
        return (0.1, 1.0) if logy else (0.0, 1.0)
    if logy:
        positive = values[values > 0]
        top = (1 + margin) * 10 ** math.ceil(math.log10(positive.max()))
        return float((1 - margin) * 10 ** math.floor(math.log10(positive.min()))), float(top)
    biggest, smallest = float(values.max()), float(values.min())
    top = (1 + margin) * biggest if biggest > 0 else (1 - margin) * biggest
    bottom = 0.0 if smallest > -1e-4 else (1 + margin) * smallest
    return (bottom, top) if not math.isclose(bottom, top) else (bottom, bottom + 1.0)


def _legend(fig, ax, handles: list, labels: list[str], header: str, style: dict, chosen: str = "top-right"):
    """The legend as Paint drew it (Draw.hh legend): no frame, the header first, a "+" in each curve's pen beside
    each entry, on the right of right-aligned text at the right; a named corner inset legend.inset points from the
    frame's, [x, y] its top-right corner in fractions of the frame. "auto" and "best" are `chosen`, where Paint put
    it (the ranges' "legend"): by mkhtml's rule a corner or the middle of an edge or of the frame, or the corner
    over the fewest points. None with nothing to show."""
    if not labels:
        return None
    s, scale = style["legend"], float(style["legend"]["scale"])          # round 28 P5b.2: sizes and spacings alike
    size = float(style["text"]["legend"]) * scale
    where = chosen if s["position"] in ("auto", "best") else s["position"]
    frame = ax.get_position()
    w_in, h_in = fig.get_size_inches()
    ix, iy = (float(v) / 72.0 for v in s["inset"])
    ix, iy = ix / (frame.width * w_in), iy / (frame.height * h_in)                     # fractions of the frame
    right = True
    if isinstance(where, list):
        place = {"loc": "upper right", "bbox_to_anchor": (float(where[0]), float(where[1]))}
    elif where.startswith("out-"):
        place = {"loc": "upper right", "bbox_to_anchor": (1 - ix, 1 - iy)}              # _outside moves it
    elif where == "best":                                                              # Q7: matplotlib's own
        place = {"loc": "best"}
    else:
        v = "top" if "top" in where else "bottom" if "bottom" in where else "middle"
        h = "right" if "right" in where else "left" if "left" in where else "center"
        right, loc = h == "right", f"{ {'top': 'upper', 'bottom': 'lower', 'middle': 'center'}[v]} {h}"
        place = {"loc": "center" if loc == "center center" else loc,
                 "bbox_to_anchor": ({"left": ix, "center": 0.5, "right": 1 - ix}[h], {"top": 1 - iy, "middle": 0.5, "bottom": iy}[v])}
    legend = ax.legend(handles, labels, title=header or None, borderaxespad=0.0, borderpad=0.0, frameon=False,
                       labelspacing=max(0.0, float(s["spacing"]) - 1.0), handlelength=float(s["symbol"]) * scale / size,
                       handletextpad=float(s["gap"]) * scale / size, alignment="right" if right else "left",
                       markerfirst=not right, handler_map=_handlers(), **place)
    _header_gap(legend, style)
    legend.set_zorder(LAYER["legend"])
    ax.add_artist(legend)
    return legend


def _key(keys: list, style: dict, pens: list) -> list[tuple]:
    """legend_key's entries (round 40, V538): each key's title on a line of its own (no handle), then a line per value,
    a dash's in legend.key_colour, a colour's solid, at the curves' width."""
    from matplotlib.lines import Line2D
    width = pens[0]["linewidth"] if pens else 1.0
    out = []
    for key in keys:
        out.append((Line2D([], [], linestyle="none", marker="none"), _text(key["title"])))
        out += [(Line2D([], [], color=colour(e["colour"]) if "colour" in e else colour(style["legend"]["key_colour"]),
                        linestyle=_LINES[e.get("line", "solid")], linewidth=width), _text(e["label"]))
                for e in key["entries"]]
    return out


def _quantities(ax, lines: list[str], style: dict) -> None:
    """legend.quantities "corner" (round 28 P5b.4): the page's fixed quantities, a line each, in the frame's corner
    legend.quantities_at, legend.inset points in, at the legend's text size; over the curves."""
    from matplotlib.offsetbox import AnchoredText
    corner = style["legend"]["quantities_at"]
    v, h = corner.split("-")
    loc = f"{'upper' if v == 'top' else 'lower'} {h}"
    fig = ax.get_figure()
    frame, (w_in, h_in) = ax.get_position(), fig.get_size_inches()
    ix, iy = (float(x) / 72.0 for x in style["legend"]["inset"])
    ix, iy = ix / (frame.width * w_in), iy / (frame.height * h_in)
    at = (ix if h == "left" else 1 - ix, 1 - iy if v == "top" else iy)
    box = AnchoredText("\n".join(lines), loc=loc, bbox_to_anchor=at, bbox_transform=ax.transAxes, frameon=False,
                       borderpad=0.0, pad=0.0,
                       prop={"size": float(style["text"]["legend"]) * float(style["legend"]["scale"]),
                             "ha": h, "multialignment": h})
    box.set_zorder(LAYER["legend"])
    ax.add_artist(box)


def _header_gap(legend, style: dict) -> None:
    """legend.header_gap (round 28 P5b.1): the points between the header and the first entry, × legend.scale, set on
    the legend's own packer (matplotlib puts its title labelspacing from the entries); "auto" leaves that."""
    gap = style["legend"]["header_gap"]
    if gap != "auto" and legend.get_title().get_text():
        legend._legend_box.sep = float(gap) * float(style["legend"]["scale"])


def _curves(ax, rax, curves: list, reference: dict | None, pens: list, style: dict, bottom: tuple[float, bool],
            between: list = (), given: frozenset = frozenset()) -> tuple[dict, list]:
    """The curves as Paint drew them (Draw.hh curve), then the reference's points, in the main frame and the ratio
    pad. A curve: its fill first, under every curve, down to 0 or the frame's bottom (`bottom`: it, and whether y is
    log); its steps per run of finite bins (a voided bin a gap); its errors as curves.errors says, bars at the bins'
    centres (across the bin with curves.x_bars), a band or none, and a band curve its members' envelope, as a band, each
    at its pen's alphas (`_pens`). With the page's markers (V86), a marker per bin with its bar. The reference at
    data.alpha set above base.toml (`given`), else data.colour's own alpha. Each of `between` shades between two curves (by their document
    index), over the fills and under the lines (LAYER's between), in both panels; one with a label gets a legend box. The
    ratio pad: every curve and the reference over the reference (the first curve without one), on its bins."""
    import numpy as np
    import yoda.plotting.utils as putils

    errors = style["curves"]["errors"]
    data = style["data"]
    data_alpha = _alpha(None, given, "data.alpha", style, data["colour"], 1.0)
    shape = _markers()[data["marker"]]
    marker, filled = shape["mpl"], shape.get("filled", True)
    markersize = float(data["marker_size"])
    handles, overflow, shown, ratios, fills, styles = {}, [], {}, {}, {}, {}
    below = None                                     # curves.stack: the curve below's values
    if reference is not None:
        handles["data"] = _points(ax, reference["scatter"], colour(data["colour"]), marker, filled, markersize,
                                  float(style["curves"]["width"]), bool(data["x_bars"]), zorder=LAYER["data"], alpha=data_alpha)
        _stat(ax, reference["scatter"].s, colour(data["colour"]), markersize, float(style["curves"]["width"]),
              data["errors"], data_alpha)
    for c, pen in zip(curves, pens):
        k, s = c["index"], c["scatter"]
        zorder = _curve_layer(c["layer"])
        edges = np.append(np.asarray(s.xMins(), dtype=float), max(s.xMaxs()))
        x, y = 0.5 * (edges[:-1] + edges[1:]), _r(s.yVals())
        down, up = np.abs(_r(np.asarray(s.yVals()) - np.asarray(s.yMins()))), np.abs(_r(np.asarray(s.yMaxs()) - np.asarray(s.yVals())))
        shown[k] = (edges, y)
        styles[k] = {"color": pen["color"]}
        if pen.get("fill"):                          # a stack's from the curve below (round 28 P5b.3)
            base = below if below is not None else 0.0 if pen["fill"]["to"] == "zero" else bottom[0]
            fills[k] = _fill(ax, edges, y, pen["fill"], base, bottom[1])
        if style["curves"]["stack"]:                 # the engine's stack: every curve on one binning
            below = y
        as_band = c["band"] or errors == "band"
        low, high = (y - down, y + up) if as_band else (y.copy(), y.copy())
        overflow.append({"edges": edges, "y": y, "low": low, "high": high, "zorder": zorder, **_line(pen)})
        if c["markers"]:
            drawn = _points(ax, s, pen["color"], marker, filled, markersize, pen["linewidth"], False, zorder,
                            bars=errors != "none", alpha=pen["alpha"])
        else:
            _steps(ax, edges, y, pen, zorder)
            if as_band:
                _band(ax, edges, y - down, y + up, pen, zorder)
            elif errors == "bars":
                ax.errorbar(x, y, xerr=[x - edges[:-1], edges[1:] - x] if style["curves"]["x_bars"] else None,
                            yerr=np.array([down, up]), fmt="none", ecolor=pen["color"], elinewidth=pen["linewidth"],
                            alpha=pen["alpha"], zorder=zorder)
            drawn = _plus(ax, pen)
        handles[k] = (*fills[k], drawn) if k in fills else drawn      # a filled curve: its "+" over its boxes

    if rax is not None:
        first = reference["scatter"] if reference is not None else curves[0]["scatter"]
        ref_edges = np.append(np.asarray(first.xMins(), dtype=float), max(first.xMaxs()))
        ref_x = 0.5 * (ref_edges[:-1] + ref_edges[1:])
        ref_y = on_bins(ref_edges, first)[0]
        members = ([("data", reference["scatter"], None)] if reference is not None else []) \
            + [(c["index"], c["scatter"], (c, pen)) for c, pen in zip(curves, pens)]
        for k, s, drawn in members:
            y, yerr = on_bins(ref_edges, s)
            ratio = _r(putils.safeDiv(y, ref_y))
            downs, ups = _r(np.abs(putils.safeDiv(yerr[0], ref_y))), _r(np.abs(putils.safeDiv(yerr[1], ref_y)))
            if k != "data":
                ratios[k] = (ref_edges, ratio)
            if all(np.isnan(v) for v in ratio):
                continue
            if drawn is None:                                           # the data: its points
                rax.errorbar(ref_x, ratio, xerr=[ref_x - ref_edges[:-1], ref_edges[1:] - ref_x] if data["x_bars"] else None,
                             yerr=[downs, ups], fmt=marker, color=colour(data["colour"]), markersize=markersize,
                             markerfacecolor=None if filled else "none", elinewidth=float(style["curves"]["width"]),
                             linewidth=0, alpha=data_alpha, zorder=LAYER["data"])
                continue
            c, pen = drawn
            zorder = _curve_layer(c["layer"])
            if c["markers"]:
                rax.errorbar(ref_x, ratio, yerr=[downs, ups] if errors != "none" else None, fmt=marker,
                             color=pen["color"], markersize=markersize, markerfacecolor=None if filled else "none",
                             elinewidth=pen["linewidth"], alpha=pen["alpha"], zorder=zorder)
                continue
            _steps(rax, ref_edges, ratio, pen, zorder)
            as_band = c["band"] or errors == "band"
            bars = errors == "bars" and not as_band
            rax.errorbar(ref_x, ratio, yerr=[downs, ups] if bars else None, fmt="none", ecolor=pen["color"],
                         xerr=[ref_x - ref_edges[:-1], ref_edges[1:] - ref_x] if bars and style["curves"]["x_bars"] else None,
                         elinewidth=pen["linewidth"], alpha=pen["alpha"], zorder=zorder)
            if as_band:
                _band(rax, ref_edges, ratio - downs, ratio + ups, pen, zorder)
    _between(ax, rax, between, styles, shown, ratios, handles, bottom)
    return handles, overflow


def _line(pen: dict) -> dict:
    """A pen's line, as matplotlib's plot takes it: colour, alpha, style and width."""
    return {k: pen[k] for k in ("color", "alpha", "linestyle", "linewidth")}


def _in_order(handles: dict, order: list[int]) -> dict:
    """The legend's handles with the curves' (their int keys) in `order`, each in the place the first of them held."""
    curves = [k for k in order if k in handles]
    out, put = {}, False
    for k, h in handles.items():
        if not isinstance(k, int):
            out[k] = h
        elif not put:
            out.update({c: handles[c] for c in curves})
            put = True
    return out


def _curve_layer(index: int) -> float:
    """A curve's layer: LAYER's curves, the later curve over the earlier, all under the data however many."""
    return LAYER["curves"] + (LAYER["data"] - LAYER["curves"]) * min(index, 999) / 1000


def _steps(ax, edges, y, pen: dict, zorder: float) -> None:
    """A curve's steps, per run of finite bins: a run does not drop to the axis at its ends (Paint's "][")."""
    import numpy as np
    for i, j in _runs(np.isfinite(y)):
        ax.plot(edges[i:j + 1], np.append(y[i:j], y[j - 1]), drawstyle="steps-post", solid_joinstyle="miter",
                zorder=zorder, **_line(pen))


def _band(ax, edges, low, high, pen: dict, zorder: float) -> None:
    """An error band (or an envelope), per run of bins finite in both edges, in the curve's colour, drawn as
    curves.band_style says (the pen's `band` looks)."""
    import numpy as np
    for i, j in _runs(np.isfinite(low) & np.isfinite(high)):
        _shade(ax.fill_between, pen["band"], edges[i:j + 1], np.append(low[i:j], low[j - 1]),
               np.append(high[i:j], high[j - 1]), step="post", zorder=zorder)


def _plus(ax, pen: dict):
    """A curve's legend symbol, Paint's "+": its line across in the curve's style, a solid bar up."""
    import numpy as np
    handle = ax.errorbar([np.nan], [np.nan], xerr=[1.0], yerr=[1.0], fmt="none", ecolor=pen["color"],
                         elinewidth=pen["linewidth"], alpha=pen["alpha"])
    handle[-1][0].set_linestyle(pen["linestyle"])
    return handle


def _points(ax, s, shade: str, marker: str, filled: bool, size: float, width: float, xbars: bool, zorder: float,
            bars: bool = True, alpha: float = 1.0):
    """Points at the bins' centres with their error bars (the reference data, a curve drawn as markers)."""
    import numpy as np
    lo, hi = np.asarray(s.xMins(), dtype=float), np.asarray(s.xMaxs(), dtype=float)
    x, y = 0.5 * (lo + hi), _r(s.yVals())
    yerr = [np.abs(_r(np.asarray(s.yVals()) - np.asarray(s.yMins()))), np.abs(_r(np.asarray(s.yMaxs()) - np.asarray(s.yVals())))]
    return ax.errorbar(x, y, xerr=[x - lo, hi - x] if xbars else None, yerr=yerr if bars else None, fmt=marker,
                       color=shade, markersize=size, markerfacecolor=None if filled else "none", elinewidth=width,
                       linewidth=0, alpha=alpha, zorder=zorder)


def _stat(ax, s, shade: str, size: float, width: float, errors: str, alpha: float) -> None:
    """data.errors "split" (round 32 C1): where the data carry a `stat` source, its part of the error as an inner bar,
    capped, over the total's; "total", or no `stat` source: nothing more."""
    if errors != "split" or not len(s.stat_lo):
        return
    x = 0.5 * (s.lo + s.hi)
    ax.errorbar(x, _r(s.y), yerr=[_r(s.stat_lo), _r(s.stat_hi)], fmt="none", ecolor=shade, elinewidth=width,
                capsize=size, capthick=width, alpha=alpha, zorder=LAYER["data"] + 0.01)


def _runs(finite) -> list[tuple[int, int]]:
    """The runs of True in `finite`, [first, past the last): a voided bin is a gap (Paint's runs)."""
    out, i = [], 0
    while i < len(finite):
        if not finite[i]:
            i += 1
            continue
        j = i
        while j < len(finite) and finite[j]:
            j += 1
        out.append((i, j))
        i = j
    return out


def _between(ax, rax, between: list, styles: dict, shown: dict, ratios: dict, handles: dict, bottom: tuple[float, bool]) -> None:
    """Each fill_between: `from`'s steps and `to`'s, per run of bins finite in both, in the main panel (`shown`: each
    curve's edges and values) and the ratio panel (`ratios`, over the reference); its colour `from`'s when it names
    none. On a log axis a value below the frame's bottom is taken at it."""
    import numpy as np
    for n, b in enumerate(between):
        panels = [(ax, shown, bottom[1])] + ([(rax, ratios, False)] if rax is not None else [])
        for axis, values, logy in panels:
            if b["from"] not in values or b["to"] not in values:
                continue
            (edges, a), (_, z) = values[b["from"]], values[b["to"]]
            finite = np.isfinite(a) & np.isfinite(z)
            if logy:
                a, z = np.maximum(a, bottom[0]), np.maximum(z, bottom[0])
            for i, j in _runs(finite):
                _shade(axis.fill_between, b["looks"], edges[i:j + 1], np.append(a[i:j], a[j - 1]),
                       np.append(z[i:j], z[j - 1]), step="post", zorder=LAYER["between"])
        if b["label"]:
            boxes = _boxes(b["looks"])
            handles[("between", n)] = boxes[0] if len(boxes) == 1 else boxes


def _fill(ax, edges, y, fill: dict, base, logy: bool) -> tuple:
    """One fill (`_pens`': its looks): per run of finite bins (a voided bin is a gap), the steps closed down to `base`
    (a number, or a stack's curve below, bin by bin); below every line (LAYER's fill). On a log axis a bin below the
    base fills nothing. curves.fill_style (round 28 P5b.3; round 47's solid+hatch and a hatch's own colour, alpha and
    width): `_looks`. Its legend boxes, Patches drawn the same way, are returned."""
    import numpy as np
    bases = np.broadcast_to(np.asarray(base, dtype=float), np.shape(y))
    for i, j in _runs(np.isfinite(y)):
        floor = bases[i:j]
        top = np.maximum(y[i:j], floor) if logy else y[i:j]
        _shade(ax.fill_between, fill["looks"], edges[i:j + 1], np.append(top, top[-1]), np.append(floor, floor[-1]),
               step="post", zorder=LAYER["fill"])
    return _boxes(fill["looks"])


def _handlers() -> dict:
    """The legend's handlers: a fill's box keeps its hatch's width, which matplotlib's copy of a Patch leaves out."""
    from matplotlib.legend_handler import HandlerPatch
    from matplotlib.patches import Patch

    def keep(box, patch):
        box.update_from(patch)
        box.set_hatch_linewidth(patch.get_hatch_linewidth())
    return {Patch: HandlerPatch(update_func=keep)}


def _rc_value(name: str):
    import matplotlib
    return matplotlib.rcParams[name]


def _outside(fig, ax, rax, legend, style: dict, data: bool = False, below: list = (), beside: tuple = ()) -> None:
    """legend.position out-right, out-left, out-top, out-bottom (V185): the legend beside what is drawn (the
    frames with their labels and titles, as drawn; out-right past the right titles and `beside`, a colour bar, at the
    frame's top: the developer's, 2026-12-09), inset points away; above or below, in as many columns as
    fit the frame's width. `data`: its first entry is the data's, which legend.data_marker "special" sets in a row
    of its own over the columns (`_columns`). The page grows to hold it (saved with bbox_inches="tight")."""
    where = style["legend"]["position"]
    renderer = fig.canvas.get_renderer()
    fig.canvas.draw()
    to_figure = fig.transFigure.inverted()
    axes = [ax, *below] if below else [a for a in (ax, rax) if a is not None]
    drawn = [a.get_tightbbox(renderer).transformed(to_figure) for a in axes]
    width_in, height_in = fig.get_size_inches()
    reach = max(b.x1 for b in drawn)
    if where == "out-right":                         # the right titles (turned texts: their column, a line wide, so
        reach = max([reach, *(t.get_position()[0] + 1.2 * t.get_fontsize() / 72.0 / width_in   # what they say moves
                              for t in fig.texts if t.get_rotation() == 270)])                  # nothing) and a bar
        drawn += [a.get_tightbbox(renderer).transformed(to_figure) for a in beside if a is not None]
        reach = max([reach, *(b.x1 for b in drawn)])
    frame = ax.get_position()
    ix, iy = (v / 72.0 for v in style["legend"]["inset"])
    handles, labels = legend.legend_handles, [t.get_text() for t in legend.get_texts()]
    title = legend.get_title().get_text()
    legend.set_visible(False)                        # the axes' legend and an artist of its own: hidden as both
    if where == "out-right":
        spots = [dict(loc="upper left", bbox_to_anchor=(reach + ix / width_in, frame.y1), ncol=1)]
    elif where == "out-left":
        spots = [dict(loc="upper right", bbox_to_anchor=(min(b.x0 for b in drawn) - ix / width_in, frame.y1), ncol=1,
                      markerfirst=False, alignment="right")]
    else:
        y = max(b.y1 for b in drawn) + iy / height_in if where == "out-top" else min(b.y0 for b in drawn) - iy / height_in
        spots = [dict(loc="lower left" if where == "out-top" else "upper left", bbox_to_anchor=(frame.x0, y), ncol=n)
                 for n in range(len(labels), 0, -1)]
    alone = data and style["legend"]["data_marker"] == "special"
    for spot in spots:                                   # the most columns that fit the frame's width
        shown, named = _columns(handles, labels, spot["ncol"], alone)
        placed = fig.legend(shown, named, title=title or None, bbox_transform=fig.transFigure, borderaxespad=0.0,
                            frameon=False, handler_map=_handlers(), **spot)
        _header_gap(placed, style)
        placed.set_zorder(LAYER["legend"])
        if spot is spots[-1] or placed.get_window_extent(renderer).width <= frame.width * width_in * fig.dpi:
            return
        placed.remove()


def _columns(handles: list, labels: list[str], n: int, alone: bool) -> tuple[list, list[str]]:
    """A legend's entries for `n` columns, which matplotlib fills column by column. `alone`: the first (the data's)
    in a row of its own, blanks beside it, the rest in the columns below in their order, each column padded to the
    rows with blanks; else as they are (legend.data_marker "common")."""
    if not alone or n < 2 or len(handles) < 2:
        return handles, labels
    from matplotlib.lines import Line2D
    rest = list(zip(handles[1:], labels[1:]))
    rows = -(-len(rest) // n)                            # the rows below the data's
    blank = (Line2D([], [], linestyle="none", marker="none"), "")
    cells = []
    for c in range(n):
        column = rest[c * rows:(c + 1) * rows]
        cells += [(handles[0], labels[0]) if c == 0 else blank] + column + [blank] * (rows - len(column))
    return [h for h, _ in cells], [t for _, t in cells]


def _overflow_marks(ax, curves: list[dict], y_range: list, rax=None, over=None) -> None:
    """Paint's overflow marks (the deleted src/Apps/Paint/Draw.hh): a curve's bin past an explicit `y_range` end gets a
    thin line in its colour 2 px beyond that frame edge, over the bin's part within x; curves past the same
    end in the same bin share its width, the nearest first. Where the figure has less room beyond the edge
    than the mark needs (the ratio pad `rax` joined to the frame), it is drawn 2 px inside instead. On a
    log axis a value <= 0 is not marked; the data (`IsRef`) never are. `over`: a frame above (a pad's, round 30), whose
    gap bounds the room above as `rax`'s does below."""
    bounds = [float(e) if isinstance(e, (int, float)) and not isinstance(e, bool) else None for e in y_range]
    if not any(bound is not None for bound in bounds):
        return
    logy = ax.get_yscale() == "log"
    groups = {}
    for curve in curves:
        edges, values = curve["edges"], curve.get("y", curve["low"])
        for i, (low, high) in enumerate(zip(curve["low"], curve["high"])):
            if logy and low <= 0 < values[i]:
                low = values[i]                                      # a log axis: positive edges only
            if i + 1 >= len(edges) or not (math.isfinite(float(low)) and math.isfinite(float(high))):
                continue
            for above, limit, value in ((False, bounds[0], low), (True, bounds[1], high)):
                if limit is None or (value <= limit if above else value >= limit) or (logy and value <= 0):
                    continue
                key = (float(edges[i]), float(edges[i + 1]), above)
                groups.setdefault(key, []).append((abs(float(value) - limit), curve))
    if not groups:
        return

    fig = ax.figure
    fig.canvas.draw()
    frame = ax.get_window_extent()
    if frame.height <= 0:
        return
    # pixels beyond each edge: with a ratio pad half the gap, as Paint's top pad is clipped there
    below = 0.5 * (frame.y0 - rax.get_window_extent().y1) if rax is not None else frame.y0
    room = {True: 0.5 * (over.get_window_extent().y0 - frame.y1) if over is not None else fig.bbox.height - frame.y1,
            False: below}
    xlo, xhi = ax.get_xlim()
    if ax.get_xscale() == "log" and xlo <= 0:
        return
    transform = ax.get_xaxis_transform()
    inverse = transform.inverted()
    for (lo, hi, above), members in groups.items():
        lo, hi = max(lo, xlo), min(hi, xhi)
        if not lo < hi:
            continue
        pixel_lo = transform.transform((lo, 0.5))[0]
        pixel_hi = transform.transform((hi, 0.5))[0]
        members.sort(key=lambda member: member[0])
        widths = [max(0.5, 0.6 * float(curve["linewidth"])) for _, curve in members]
        step = 2 if room[above] >= 2 + 0.5 * max(widths) * fig.dpi / 72 else -2
        y = 1 + step / frame.height if above else -step / frame.height
        for i, ((_, curve), width) in enumerate(zip(members, widths)):
            left = pixel_lo + (pixel_hi - pixel_lo) * i / len(members)
            right = pixel_lo + (pixel_hi - pixel_lo) * (i + 1) / len(members)
            x1 = inverse.transform((left, 0.5))[0]
            x2 = inverse.transform((right, 0.5))[0]
            ax.plot([x1, x2], [y, y], transform=transform, clip_on=False, color=curve["color"],
                    linestyle=curve["linestyle"], linewidth=width, alpha=curve["alpha"], zorder=curve["zorder"],
                    solid_capstyle="butt")


def _titles(ax, page) -> None:
    """titles.top_center above the frame, top_left and top_right over its corners."""
    titles, text = page.document["page"].get("titles", {}), page.style["text"]
    left, right, main = (_text(titles.get(k, "")) for k in ("top_left", "top_right", "top_center"))
    place = dict(xycoords="axes fraction", textcoords="offset points", va="bottom")
    if left:
        ax.annotate(left, (0, 1), xytext=(0, 3), ha="left", fontsize=text["corner"], **place)
    if right:
        ax.annotate(right, (1, 1), xytext=(0, 3), ha="right", fontsize=text["corner"], **place)
    if main:
        lift = 3 + (1.5 * text["corner"] if left or right else 0)
        ax.annotate(main, (0.5, 1), xytext=(0, lift), ha="center", fontsize=text["page_title"], **place)


RIGHT = ("right_up", "right_middle", "right_bottom", "right_ratio")


def _colour_bar(fig, ax, sweep: dict, style: dict, legend):
    """A sweep's colour bar (round 33 P7b.2): beside the main frame, text.side points past its right edge and the
    right titles (past `legend` when one is given out-right; the page gives none: its legend goes past the bar), a twentieth of its width wide and as tall as it; titled by the quantity, its ticks at the values
    drawn (their labels) when there are at most 12, else its locator's (numbers) or every few labels."""
    import matplotlib as mpl
    norm, cmap = _sweep_scale(sweep, style)
    frame, side = ax.get_position(), float(style["text"]["side"]) / 72.0 / fig.get_size_inches()[0]
    x = frame.x1 + side
    renderer = fig.canvas.get_renderer()                 # past the right titles (turned texts), when there are any
    turned = [t.get_position()[0] + 1.2 * t.get_fontsize() / 72.0 / fig.get_size_inches()[0] for t in fig.texts
              if t.get_rotation() == 270]                # their column, a line wide
    if turned:
        x = max(x, max(turned) + side)
    if legend is not None and isinstance(style["legend"]["position"], str) and style["legend"]["position"] == "out-right":
        renderer = fig.canvas.get_renderer()
        x = max(x, legend.get_window_extent(renderer).transformed(fig.transFigure.inverted()).x1 + side)
    cax = fig.add_axes((x, frame.y0, 0.05 * frame.width, frame.height))
    bar = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    bar.set_label(_text(sweep["quantity"]), fontsize=float(style["text"]["title"]))
    values, labels = sweep["values"], [_text(t) for t in sweep["labels"]]
    if len(values) <= 12 or not sweep["numeric"]:
        step = max(1, math.ceil(len(values) / 12))
        bar.set_ticks(values[::step], labels=labels[::step])
        bar.ax.minorticks_off()
    bar.ax.tick_params(labelsize=float(style["text"]["labels"]))
    return cax


def _right(fig, ax, rax, page, below: list = (), beside: tuple = ()) -> None:
    """titles.right_up, right_middle and right_bottom beside the main frame (hung from its top, at its middle, up from
    its bottom), right_ratio beside the ratio pad's middle: turned 270°, to read downward, half text.side past all that
    is drawn on the right (the frames with their labels, `beside`), before a colour bar and an out-right legend
    (placed after them, past them: frame, titles, colour bar, legend, the developer's, 2026-12-09). The page grows
    to hold them (saved with bbox_inches="tight"); right_ratio is not drawn on a page without a ratio pad."""
    titles, side = page.document["page"].get("titles", {}), float(page.style["text"]["side"])
    slots = [(s, titles[s]) for s in RIGHT if titles.get(s) and (s != "right_ratio" or rax is not None)]
    if not slots:
        return
    renderer = fig.canvas.get_renderer()
    fig.canvas.draw()
    to_figure = fig.transFigure.inverted()
    drawn = [a.get_tightbbox(renderer).transformed(to_figure) for a in ((ax, *below) if below else (ax, rax)) + tuple(beside)
             if a is not None]
    drawn += [legend.get_window_extent(renderer).transformed(to_figure) for legend in fig.legends]
    x = max(b.x1 for b in drawn) + 0.5 * side / 72.0 / fig.get_size_inches()[0]
    main = ax.get_position()
    at = {"right_up": (main.y1, "top"), "right_middle": (0.5 * (main.y0 + main.y1), "center"), "right_bottom": (main.y0, "bottom")}
    if rax is not None:
        pad = rax.get_position()
        at["right_ratio"] = (0.5 * (pad.y0 + pad.y1), "center")
    for slot, text in slots:
        y, va = at[slot]
        fig.text(x, y, _text(text), rotation=270, ha="left", va=va, fontsize=side)
