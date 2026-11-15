"""framework/plot/mpl/backend.py — `[plot] backend = "mpl"`: the pages drawn with matplotlib, in this process.

doc:plots, doc:plot-backends (V71). The pages rivet-mkhtml draws, drawn without it (the retired yoda backend that
handed them to mkhtml is retired). **Until the user has verified them, they are mkhtml's look**, so
everything mkhtml decides comes from the library mkhtml runs on, called directly:

* the plot settings: rivet's `get_plot_configs` over the analyses' `.plot` files and the block written for
  the page (transforms.py `_plot_block`: ranges, log axes, legend, overridden labels);
* the curves: the points' objects with the page's voids, normalisation and band envelopes (transforms.py,
  applied in memory), made scatters by `mkPlotFriendlyScatter`;
* the numbers: YODA's `reshape`, `rebinTo` and `safeDiv` (so the ratio is mkhtml's, rebinned onto the
  reference by inverse relative variance), its legend placement (`legendDefaults`), colour cycle
  (`LineProperties`) and text macros (`preprocess`), and YODA's `default.mplstyle`;
* the drawing: the calls of mkhtml's generated script (YODA's `mkPlottingScript1D`), made here, then our
  own fixes (ratio ticks, a "best" legend, the titles), so no script is written or rerun.
* explicit numeric `y_range` ends: Paint's overflow marks, thin lines in a curve's colour 2 px beyond the
  frame (inside it where the ratio pad joins), split across a bin when several curves pass the same end.

The values are rounded to the 7 digits mkhtml's data files hold. Pages go to results/…/plots/mpl/, laid
out as Paint's, with an index.html (INDEX). It honours only the style keys mkhtml can (until verified, it
is mkhtml's look).
"""

from __future__ import annotations

import functools
import importlib.util
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from runner.errors import HeimdallError
from runner.hepfiles import base_path
from runner.labels import mathtext
from runner.paths import work_build

INDEX = True                               # the core writes plots/mpl/index.html (V70's write_index)
_TRANSFORMS = Path(__file__).with_name("transforms.py")
_STYLES = ["-", "--", "-.", ":"]
_BREAK = '"+"\\n"+r"'                    # YODA's preprocess writes \newline as code for the script's r"…" strings


def _raw(text: str) -> str:
    """A text as mkhtml's script has it in an r"…" literal (the legend's): its \newline a line break."""
    return text.replace(_BREAK, "\n")


@functools.cache
def _transforms():
    """transforms.py, loaded by path (a backend is a plugin, not a package): the voids, the normalisation, the
    envelopes, the reference, the ratio window and the page's `.plot` block."""
    spec = importlib.util.spec_from_file_location("heimdall_mpl_transforms", _TRANSFORMS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: What this backend draws beyond mkhtml's (V185): the legend outside the frame, a gap above the ratio pad.
OWN = {("legend", "position"): ("out-right", "out-left", "out-top", "out-bottom"), ("ratio", "gap"): None}


def _without_own(settings: dict) -> dict:
    """The settings with OWN's keys taken out of every style layer, for mkhtml's check."""
    def trimmed(style: dict) -> dict:
        out = {}
        for table, keys in style.items():
            if isinstance(keys, dict):
                keys = {k: v for k, v in keys.items()
                        if not ((table, k) in OWN and (OWN[(table, k)] is None or v in OWN[(table, k)]))}
            out[table] = keys
        return out
    out = {**settings, "style": trimmed(settings.get("style", {}))}
    if settings.get("figures"):
        out["figures"] = {k: {**t, "style": trimmed(t.get("style", {}))} if isinstance(t, dict) else t
                          for k, t in settings["figures"].items()}
    return out


def validate(settings: dict, beside_root: bool = False, curve_styles: list[dict] = ()) -> None:
    """mkhtml's limits (the pages are mkhtml's look until verified), but for OWN's keys."""
    _transforms().validate(_without_own(settings), beside_root=beside_root, curve_styles=curve_styles)


def draw(cells: dict, settings: dict, say) -> int:
    """Every page of every cell; returns how many were not drawn."""
    pages = [p for every in cells.values() for p in every]
    for page in pages:
        page.output.parent.mkdir(parents=True, exist_ok=True)
    workers = max(1, min(len(pages), os.cpu_count() or 1))
    jobs = [(page, settings) for page in pages]
    count = getattr(say, "count", None)                      # a progress.Reporter: each page drawn, counted
    outcomes = []
    if workers == 1:
        for job in jobs:
            outcomes.append(_one(job))
            if count:
                count("plot (mpl)", len(outcomes))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for why in pool.map(_one, jobs):
                outcomes.append(why)
                if count:
                    count("plot (mpl)", len(outcomes))
    failed = 0
    for page, why in zip(pages, outcomes):
        if why:
            failed += 1
            say(f"plot (mpl): {page.name} failed: {why}")
    say(f"plot (mpl): {len(pages) - failed} of {len(pages)} page(s) drawn in {len(cells)} page set(s)")
    return failed


def _one(job) -> str:
    page, settings = job
    try:
        _page(page, settings)
        return ""
    except Exception as error:                     # one page's failure is that page's (as Paint's)
        return f"{type(error).__name__}: {error}"


# ── one page ───────────────────────────────────────────────────────────────────────────────────

def _page(page, settings: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import yoda

    yb = _transforms()
    os.environ["RIVET_ANALYSIS_PATH"] = str(work_build() / "Rivet")
    os.environ["RIVET_DATA_PATH"] = os.pathsep.join(filter(None, [str(work_build() / "Rivet"), os.environ.get("RIVET_DATA_PATH")]))
    hists, features, window = _inputs(yb, yoda, page)
    with matplotlib.rc_context():
        matplotlib.rcdefaults()                  # as mkhtml's fresh process starts (V164): whatever ran before in this one
        plt.style.use(_style_file(yoda))
        plt.rcParams["legend.fontsize"] = page.style["text"]["legend"]     # what LegendFontSize sets (V50)
        plt.rcParams["legend.title_fontsize"] = page.style["text"]["header"]
        fig = _figure(plt, hists, features, page, yb, window)
        formats = settings.get("formats", ["pdf"])
        drawn = [s for s, t in page.document["page"].get("titles", {}).items()            # right_ratio: by a ratio pad,
                 if t and (s != "right_ratio" or len(fig.axes) > 1)]                          # the second axes
        titled = bool(drawn) \
            or page.style["legend"]["position"] in OWN[("legend", "position")]                # the page grows to hold it
        for fmt in (["pdf"] if formats == "default" else formats):
            fig.savefig(f"{page.output}.{fmt}", format=fmt.upper(), **({"bbox_inches": "tight"} if titled else {}))
        plt.close(fig)


def _style_file(yoda) -> str:
    for where in yoda.getYodaDataPath():
        path = Path(where) / "plotting" / "default.mplstyle"
        if path.is_file():
            return str(path)
    raise HeimdallError("YODA's default.mplstyle is not found", hint=f"searched {yoda.getYodaDataPath()}")


def _inputs(yb, yoda, page):
    """The page's curves as mkhtml gets them, its plot settings, and its ratio window."""
    import yoda.plotting.utils as putils
    from rivet.plotting.make_plots import type_conversion
    from yoda.plotting.mlp_preprocessor import preprocess
    import rivet

    doc, area = page.document["page"], page.document["page"].get("normalise") == "area"
    voided = page.ranges.get("voided", []) if not page.overlay else []
    read: dict = {}

    def objects(path):
        if path not in read:
            read[path] = yoda.read(str(path))
        return read[path]

    curves = []                                    # (title, object) per MC curve, mkhtml's order
    bands = page.bands or [[]] * len(page.sources)
    if page.overlay:
        for index, ((source, variant), curve) in enumerate(zip(zip(page.sources, page.variants), page.document["curve"])):
            copy = objects(source)[variant].clone()
            copy.setPath(page.object)
            if area:
                yb._normalise(copy)
            curves.append((mathtext(curve["label"]), copy, {**({"ConnectBins": 0} if doc.get("markers") else {}),
                                                            "fill": _fill_of(curve, page.style), "index": index}))
    else:
        order = list(dict.fromkeys(page.sources))   # one file per point, as mkhtml's argv
        for source in order:
            mine = [(v, b, c, i) for i, (s, v, b, c) in enumerate(zip(page.sources, page.variants, bands, page.document["curve"]))
                    if s == source]
            for variant, members, curve, index in sorted(mine, key=lambda m: m[0]):   # mkhtml sorts a file's variants
                copy = objects(source)[variant].clone()
                if voided:
                    yb._void(copy, voided, source)
                if area:
                    yb._normalise(copy)
                if members:
                    drawn = []
                    for member, mvariant in members:
                        m = objects(member)[mvariant].clone()
                        if voided:
                            yb._void(m, voided, member)
                        if area:
                            yb._normalise(m)
                        drawn.append(m)
                    yb._envelope(copy, drawn)
                look = {k: v for k, v in {"LineColor": curve.get("style", {}).get("colour"),
                                          "LineStyle": curve.get("style", {}).get("line"),
                                          "LineWidth": curve.get("style", {}).get("width")}.items() if v is not None}
                if members:
                    look.update(ErrorBand=1, ErrorBars=0)
                if doc.get("markers"):                         # V86: points, as mkhtml draws data
                    look["ConnectBins"] = 0
                look["fill"], look["index"] = _fill_of(curve, page.style), index      # index: its place in the document
                title = mathtext(curve["label"].split(" [")[0]) + rivet.extractOptionString(variant)
                curves.append((title, copy, look))

    reference = None
    if page.data and page.ranges.get("data_bins", 0) > 0 and not page.overlay:
        reference = yb._reference(yoda, page)

    window = None
    if doc["ratio"]:
        drawn = [yb._bins(c) for _, c, _ in curves]
        ref = yb._bins(reference) if reference is not None else (drawn[0] if drawn else None)
        if drawn:
            window = yb.ratio_window(drawn + ([ref] if reference is not None else []), ref, page.ranges["x"], page.style["ratio"])

    # the settings: the analysis's .plot files, then the page's block (rivet's own reader)
    from rivet.plotting import plot2yaml
    block = page.config.with_name(page.config.name + ".mpl.plot")
    block.write_text(yb._plot_block(page, window), encoding="utf-8")
    plot_id = base_path(page.object)
    features = plot2yaml.get_plot_configs(plot_id, plotdirs=rivet.getAnalysisPlotPaths(), config_files=[str(block)])
    features.pop("LegendFontSize", None)                       # its rcParams are set directly
    features["RatioPlot"] = int(bool(doc["ratio"]))
    if reference is not None and doc["ratio"]:                 # rivet's: the reference's, over the .plot's
        features["RatioPlotYLabel"] = reference.annotation("RatioPlotYLabel", "MC/Data")
    for key in list(features):
        if any(key.endswith(s) for s in ("Title", "Label")) and isinstance(features[key], str):
            features[key] = preprocess(features[key])

    hists = {}                                                 # label → (scatter, its features)
    if reference is not None:
        reference.setAnnotation("IsRef", True)
        label = mathtext(page.document["data"]["label"])
        hists[label] = (putils.mkPlotFriendlyScatter(reference), {"IsRef": True, "LineColor": "black", "Title": preprocess(label)})
    for i, (title, obj, look) in enumerate(curves):
        feats = {"Title": preprocess(str(type_conversion(title))), "ErrorBars": 1}
        feats.update({k: type_conversion(str(v)) for k, v in look.items() if k not in ("fill", "index")})
        feats["fill"], feats["index"] = look["fill"], look["index"]
        key = f"{i:02d}"
        while key in hists:
            key = "_" + key
        hists[key] = (putils.mkPlotFriendlyScatter(obj), feats)
    return hists, features, window


def _fill_of(curve: dict, style: dict) -> dict | None:
    """A curve's fill, as Paint takes it: its look's fill, fill_alpha and fill_colour, else the style's curves.fill
    and fill_alpha, and the curve's own colour (colour None). None for no fill."""
    own = {k: v for k, v in curve.get("style", {}).items() if v != "default"}      # "default": the style's, as if left out
    how = own.get("fill", style["curves"]["fill"])
    if how == "none":
        return None
    return {"to": how, "alpha": float(own.get("fill_alpha", style["curves"]["fill_alpha"])), "colour": own.get("fill_colour")}


def _r(values):
    """As mkhtml's data file holds them: 7 significant digits."""
    import numpy as np
    return np.array([float(f"{v:.6e}") for v in np.asarray(values, dtype=float).ravel()]).reshape(np.shape(values))


def _figure(plt, hists: dict, features: dict, page, yb, window):
    """mkhtml's mkPlottingScript1D and mkCurves1D, as calls (YODA 2.1)."""
    import matplotlib as mpl
    import numpy as np
    import yoda.plotting.utils as putils
    from yoda.plotting.fetch_data import LineProperties

    data = {k: h for k, (h, _) in hists.items()}
    feats = [f for _, f in hists.values()]
    logx, logy = int(features.get("LogX", 0)), int(features.get("LogY", 1))
    nonzero = any(np.any(h.yVals()) for h in data.values())
    xscale, yscale = ("log" if logx else "linear"), ("log" if logy and nonzero else "linear")

    xmin = float(features.get("XMin", min(min(h.xMins()) for h in data.values())))
    xmax = float(features.get("XMax", max(max(h.xMaxs()) for h in data.values())))
    xlim = (xmin, xmax)
    ylim = _ylim(features, data)

    # the legend, as mkhtml's 'Legend'
    entries = []
    for i, label in enumerate(data):
        entry = str(feats[i].get("Title", f"Curve {i + 1}")).replace(".yoda.gz", "").replace(".yoda", "")
        if entries and entry == "":
            continue
        entry = entry or "Curve 0"
        if entry.count("_") and entry.count("$") < 2:
            entry = entry.replace("_", r"\_")
        entries.append(_raw(entry))
    posx, posy, anchor, align = putils.legendDefaults(next(iter(data.values())), xlim, ylim, logx, logy)
    legend_xy = (float(features.get("LegendXPos", posx)), float(features.get("LegendYPos", posy)))
    anchor, align = features.get("LegendAnchor", anchor), features.get("LegendAlign", align)

    ratios = [list(data)] if features.get("RatioPlot", 1) else []
    ratio_logy = features.get("RatioPlotLogY", 0)

    fig_w, fig_h = plt.rcParams["figure.figsize"]
    specs = [float(features.get("PlotSizeY", 6))] + [float(features.get("RatioPlotYSize", 3)) for _ in ratios]
    fig_w *= float(features.get("PlotSizeX", 10)) / 10.0
    fig_h *= sum(specs) / 9.0
    if ratios:
        gap = float(page.style["ratio"].get("gap", 0.0)) / 72.0                 # inches between the frames (V185)
        room = fig_h * (plt.rcParams["figure.subplot.top"] - plt.rcParams["figure.subplot.bottom"])
        fig, (ax, rax) = plt.subplots(2, 1, sharex=True, figsize=(fig_w, fig_h),
                                      gridspec_kw={"height_ratios": tuple(specs), "hspace": 2 * gap / max(room - gap, 1e-6)})
    else:
        fig, ax = plt.subplots(1, 1)
        rax = None
    plt.subplots_adjust(left=plt.rcParams["figure.subplot.left"], right=plt.rcParams["figure.subplot.right"],
                        top=plt.rcParams["figure.subplot.top"], bottom=plt.rcParams["figure.subplot.bottom"])
    if rax is not None:
        lo, hi = float(features.get("RatioPlotYMin", 0.5)), float(features.get("RatioPlotYMax", 1.4999))
        tick = (hi - lo) / 5.0
        rax.yaxis.set_major_locator(mpl.ticker.MultipleLocator(round(tick, -int(math.floor(math.log10(abs(tick)))))))
        rax.set_ylim(lo, hi)
        rax.set_ylabel(features.get("RatioPlotYLabel", "Ratio"))

    defaults = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    colours, nxt = [], 0
    for f in feats:
        if "LineColor" in f:
            colours.append(f["LineColor"])
        else:
            colours.append(defaults[nxt % len(defaults)])
            nxt += 1
    for (label, h), f in zip(data.items(), feats):            # command-line tags become annotations
        for tag in ("Title", "LineStyle", "LineWidth", "ErrorBars", "ErrorBand", "ConnectBins"):
            if tag in f:
                h.setAnnotation(tag, f[tag])
        if f.get("IsRef"):
            h.setAnnotation("ConnectBins", 0)

    key_of = {f["index"]: k for k, f in zip(data, feats) if "index" in f}     # a document's curve → its curve here
    between = [{"from": key_of[b["from"]], "to": key_of[b["to"]], "colour": b.get("colour"), "label": b.get("label"),
                "alpha": float(b.get("alpha", page.style["curves"]["fill_alpha"]))} for b in page.document.get("fill_between", [])]
    handles, overflow = _curves(ax, rax, data, feats, colours, plt, float(page.style["curves"]["band_alpha"]),
                                (ylim[0], yscale == "log"), between)
    entries += [_raw(mathtext(b["label"])) for b in between if b["label"]]

    legend = ax.legend(list(handles.values()), entries, title=_raw(str(features.get("LegendTitle", ""))),
                       alignment="right" if align == "r" else "left",
                       **({"loc": "best"} if page.style["legend"]["position"] == "best" else {"loc": anchor, "bbox_to_anchor": legend_xy}),
                       **({"markerfirst": False} if align == "r" else {}))
    ax.add_artist(legend)

    x_label, y_label = features.get("XLabel", ""), features.get("YLabel", "")
    if rax is not None:
        rax.set_xlabel(x_label)
        rax.xaxis.set_label_coords(1.0, float(features.get("XLabelSep", -0.15)))
    else:
        ax.set_xlabel(x_label)
        ax.xaxis.set_label_coords(1.0, float(features.get("XLabelSep", -0.05)))
    ax.set_ylabel(y_label, ha="right", va="top")
    ax.yaxis.set_label_coords(float(features.get("YLabelSep", -0.11)), 1.0)
    ax.set_title(features.get("Title", ""), loc="left")
    ax.set_xscale(xscale)
    ax.set_yscale(yscale)
    if rax is not None:
        rax.set_yscale("log" if ratio_logy else "linear")
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    plt.rcParams["xtick.top"] = features.get("XTwosidedTicks", True)
    plt.rcParams["ytick.right"] = features.get("YTwosidedTicks", True)
    if logy:
        ax.yaxis.set_major_locator(mpl.ticker.LogLocator(base=10.0, numticks=np.inf))
        ax.yaxis.set_minor_locator(mpl.ticker.LogLocator(base=10.0, subs=np.arange(0.1, 1, 0.1), numticks=np.inf))
    if rax is not None and ratio_logy:
        rax.yaxis.set_major_locator(mpl.ticker.LogLocator(base=10.0, numticks=np.inf))
        rax.yaxis.set_minor_locator(mpl.ticker.LogLocator(base=10.0, subs=np.arange(0.1, 1, 0.1), numticks=np.inf))
    if rax is not None:
        fig.align_ylabels((ax, rax))
        # ratio.divisions, ROOT's rule (ratio_ticks)
        lo, hi = rax.get_ylim()
        divisions = int(page.style["ratio"]["divisions"])
        n1, n2 = max(divisions % 100, 1), (divisions // 100) % 100
        rax.yaxis.set_major_locator(mpl.ticker.MultipleLocator(yb._step((hi - lo) / n1)))
        if n2 > 1:
            rax.yaxis.set_minor_locator(mpl.ticker.AutoMinorLocator(n2))
    _titles(ax, page)
    if page.style["legend"]["position"] in OWN[("legend", "position")]:
        _outside(fig, ax, rax, legend, page.style)
    _right(fig, ax, rax, page)
    _overflow_marks(ax, overflow, page.document["page"].get("y_range", ["default", "default"]), rax)
    return fig


def _outside(fig, ax, rax, legend, style: dict) -> None:
    """legend.position out-right, out-left, out-top, out-bottom (V185): the legend beside what is drawn (the
    frames with their labels and titles, as drawn), inset points away; above or below, in as many columns as
    fit the frame's width. The page grows to hold it (saved with bbox_inches="tight")."""
    where = style["legend"]["position"]
    renderer = fig.canvas.get_renderer()
    fig.canvas.draw()
    to_figure = fig.transFigure.inverted()
    axes = [a for a in (ax, rax) if a is not None]
    drawn = [a.get_tightbbox(renderer).transformed(to_figure) for a in axes]
    frame = ax.get_position()
    width_in, height_in = fig.get_size_inches()
    ix, iy = (v / 72.0 for v in style["legend"]["inset"])
    handles, labels = legend.legend_handles, [t.get_text() for t in legend.get_texts()]
    title = legend.get_title().get_text()
    legend.set_visible(False)                        # the axes' legend and an artist of its own: hidden as both
    if where == "out-right":
        spots = [dict(loc="upper left", bbox_to_anchor=(max(b.x1 for b in drawn) + ix / width_in, frame.y1), ncol=1)]
    elif where == "out-left":
        spots = [dict(loc="upper right", bbox_to_anchor=(min(b.x0 for b in drawn) - ix / width_in, frame.y1), ncol=1,
                      markerfirst=False, alignment="right")]
    else:
        y = max(b.y1 for b in drawn) + iy / height_in if where == "out-top" else min(b.y0 for b in drawn) - iy / height_in
        spots = [dict(loc="lower left" if where == "out-top" else "upper left", bbox_to_anchor=(frame.x0, y), ncol=n)
                 for n in range(len(labels), 0, -1)]
    for spot in spots:                                   # the most columns that fit the frame's width
        placed = fig.legend(handles, labels, title=title or None, bbox_transform=fig.transFigure, borderaxespad=0.0,
                            frameon=False, **spot)
        if spot is spots[-1] or placed.get_window_extent(renderer).width <= frame.width * width_in * fig.dpi:
            return
        placed.remove()


def _ylim(features: dict, data: dict) -> tuple[float, float]:
    """mkhtml's y range when the page leaves it to the tool (no gutter); else the page's YMin/YMax."""
    import numpy as np
    import yoda.plotting.utils as putils
    biggest = np.nanmax([putils.safeMax(h.yVals(), 1.0) for h in data.values()])
    if features.get("YMax") is not None:
        ymax = float(features["YMax"])
    elif features.get("LogY", 1):
        ymax = 1.1 * 10 ** math.ceil(math.log10(biggest)) if biggest > 0 else 1.0
    else:
        ymax = 1.1 * biggest if biggest > 0.0 else 0.9 * biggest
    smallest = np.nanmin([putils.safeMin(h.yVals(), 0.0) for h in data.values()])
    positive = [y for h in data.values() for y in h.yVals() if y > 0]
    if features.get("YMin") is not None:
        ymin = float(features["YMin"])
    elif features.get("LogY", 1):
        ymin = 0.9 * 10 ** math.floor(math.log10(min(positive))) if positive else 0.11 * ymax
    elif features.get("ShowZero", 1):
        ymin = 0 if smallest > -1e-4 else 1.1 * smallest
    else:
        ymin = 1.1 * smallest if smallest < -1e-4 else 0 if smallest < 1e-4 else 0.9 * smallest
    if math.isclose(ymin, ymax):
        ymax = 10 * ymin if ymin else 1.0
    return float(ymin), float(ymax)


def _curves(ax, rax, data: dict, feats: list, colours: list, plt, band_alpha: float,
            bottom: tuple[float, bool], between: list = ()) -> tuple[dict, list]:
    """mkCurves1D's numbers and the script's drawing of them: the main panel, then the ratio panel. A curve's fill
    (feats' "fill", _fill_of) first, under every curve, down to 0 or to the frame's bottom (`bottom`: it, and whether
    the y axis is log), as Paint draws it. Each of `between` (from and to: curves' keys here) shades between two
    curves, over the fills and under the bands and lines (zorder 3), in both panels; one with a label gets a
    legend box (its handle under ("between", n), after the curves')."""
    import numpy as np
    import yoda.plotting.utils as putils
    from yoda.plotting.fetch_data import LineProperties

    errors = [f.get("ErrorBars", 1) for f in feats]
    props = LineProperties(colours, _STYLES)
    ref_label, ref = next(iter(data.items()))
    ref_x = 0.5 * (ref.xMins() + ref.xMaxs())
    ref_edges = np.append(ref.xMins(), max(ref.xMaxs()))
    ratio_keys = ["RatioPlot"] if rax is not None else []
    handles, styles, overflow, fills, shown, ratios = {}, {}, [], {}, {}, {}
    for i, (k, ao) in enumerate(data.items()):
        colidx, linestyle = next(props)
        zorder = 5 + i
        x = 0.5 * (ao.xMins() + ao.xMaxs())
        edges = np.append(ao.xMins(), max(ao.xMaxs()))
        y, xerr, yerr = putils.reshape(ref_x, ref_edges, ao)
        y, xerr, yerr = _r(y), np.abs(_r(xerr)), np.abs(_r(yerr))
        shown[k] = (edges, y)
        band = None
        if str(ao.annotation("ErrorBand", "0")) != "0":
            by, _, be = putils.reshape(ref_x, ref_edges, ao)
            dn, up = by - np.abs(be[0]), by + np.abs(be[1])
            band = (_r(np.insert(dn, 0, dn[0])), _r(np.insert(up, 0, up[0])))
        s = {"color": colours[colidx], "zorder": zorder}
        for r, pre in enumerate([""] + ratio_keys):
            histstyle = ao.annotation(pre + "ConnectBins", s["histstyle"] if pre else 1)
            s[pre] = {
                "linestyle": ao.annotation(pre + "LineStyle", ao.annotation("LineStyle", linestyle)),
                "linewidth": ao.annotation(pre + "LineWidth", ao.annotation("LineWidth", 1)),
                "alpha": ao.annotation(pre + "LineOpacity", ao.annotation("LineOpacity", 1.0)),
                "marker": ao.annotation(pre + "MarkerStyle", s[""]["marker"] if pre else "none" if histstyle else "o"),
                "markersize": ao.annotation(pre + "MarkerSize", ao.annotation("MarkerSize", 2)),
                "capsize": ao.annotation(pre + "ErrorCapSize", ao.annotation("ErrorCapSize", 0.0)),
                "xbars": int(ao.annotation(pre + "ErrorBars", ao.annotation("ErrorBars", int(errors[i])))),
                "ybars": int(ao.annotation(pre + "ErrorBars", ao.annotation("ErrorBars", int(errors[i] and True)))),
                "steps": None if ao.annotation(pre + "ConnectMarkers", ao.annotation("ConnectMarkers", 0)) else "steps-pre",
                "histstyle": histstyle,
            }
            if not pre:
                s["histstyle"] = histstyle
        styles[k] = s
        main = s[""]
        fill = feats[i].get("fill")
        if fill and not feats[i].get("IsRef"):
            fills[k] = _fill(ax, edges, y, fill, colours[colidx], 0.0 if fill["to"] == "zero" else bottom[0], bottom[1])
        if not feats[i].get("IsRef"):
            low, high = y.copy(), y.copy()
            if band is not None:
                low = np.minimum(low, band[0][1:])
                high = np.maximum(high, band[1][1:])
            overflow.append({"edges": edges, "y": y, "low": low, "high": high, "color": s["color"],
                             "linestyle": main["linestyle"], "linewidth": main["linewidth"],
                             "alpha": main["alpha"], "zorder": zorder})
        if not all(np.isnan(v) for v in y):
            if main["histstyle"]:
                xpos = edges if main["steps"] else x
                ypos = np.insert(y, 0, y[0]) if main["steps"] else y
                ax.plot(xpos, ypos, color=s["color"], linestyle=main["linestyle"], alpha=main["alpha"],
                        linewidth=main["linewidth"], drawstyle=main["steps"], solid_joinstyle="miter", zorder=zorder, label=k)
            tmp = ax.errorbar(x, y, xerr=np.array(xerr) * main["xbars"], yerr=np.array(yerr) * main["ybars"],
                              fmt=main["marker"], capsize=main["capsize"], alpha=main["alpha"], markersize=main["markersize"],
                              ecolor=s["color"], color=s["color"], zorder=zorder)
            tmp[-1][0].set_linestyle(main["linestyle"])
            tmp[-1][0].set_linewidth(main["linewidth"])
            if ao.annotation("Title", None):
                handles[k] = (fills[k], tmp) if k in fills else tmp     # a filled curve: its line over a box
            if band is not None:
                ax.fill_between(edges, band[0], band[1], color=s["color"], alpha=band_alpha, hatch=None, step="pre",
                                zorder=zorder, edgecolor=None)
    if rax is None:
        _between(ax, rax, between, styles, shown, ratios, handles, bottom)
        return handles, overflow

    # the ratio panel: every curve over the first (the reference), on its bins (mkhtml's rebinning)
    ref_y = putils.reshape(ref_x, ref_edges, ref, True)[0]
    ref_xerr = [np.abs(ref_x - ref_edges[:-1]), np.abs(ref_edges[1:] - ref_x)]
    for k, ao in data.items():
        s, rs = styles[k], styles[k]["RatioPlot"]
        y, _, yerr = putils.reshape(ref_x, ref_edges, ao, True)
        ratio = _r(putils.safeDiv(y, ref_y))
        ratios[k] = (ref_edges, ratio)
        downs, ups = _r(np.abs(putils.safeDiv(yerr[0], ref_y))), _r(np.abs(putils.safeDiv(yerr[1], ref_y)))
        if all(np.isnan(v) for v in ratio):
            continue
        if rs["histstyle"]:
            xpos = ref_edges if rs["steps"] else ref_x
            ypos = np.insert(ratio, 0, ratio[0]) if rs["steps"] else ratio
            rax.plot(xpos, ypos, color=s["color"], linewidth=s[""]["linewidth"], linestyle=rs["linestyle"], alpha=rs["alpha"],
                     drawstyle=rs["steps"], zorder=s["zorder"], solid_joinstyle="miter")
        tmp = rax.errorbar(ref_x, ratio, xerr=np.array(ref_xerr) * rs["xbars"], yerr=np.array([downs, ups]) * rs["ybars"],
                           fmt=rs["marker"], capsize=rs["capsize"], alpha=rs["alpha"], markersize=rs["markersize"],
                           ecolor=s["color"], color=s["color"])
        tmp[-1][0].set_linestyle(rs["linestyle"])
        tmp[-1][0].set_linewidth(rs["linewidth"])
        if str(ao.annotation("ErrorBand", "0")) != "0":
            by, _, be = putils.reshape(ref_x, ref_edges, ao, True)
            den = np.insert(ref_y, 0, ref_y[0])
            dn, up = by - np.abs(be[0]), by + np.abs(be[1])
            rax.fill_between(ref_edges, _r(putils.safeDiv(np.insert(dn, 0, dn[0]), den)), _r(putils.safeDiv(np.insert(up, 0, up[0]), den)),
                             color=s["color"], hatch=None, alpha=band_alpha, step="pre", zorder=s["zorder"], edgecolor=None)
    _between(ax, rax, between, styles, shown, ratios, handles, bottom)
    return handles, overflow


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
    from matplotlib.patches import Patch
    for n, b in enumerate(between):
        colour = b["colour"] or styles[b["from"]]["color"]
        panels = [(ax, shown, bottom[1])] + ([(rax, ratios, False)] if rax is not None else [])
        for axis, values, logy in panels:
            if b["from"] not in values or b["to"] not in values:
                continue
            (edges, a), (_, z) = values[b["from"]], values[b["to"]]
            finite = np.isfinite(a) & np.isfinite(z)
            if logy:
                a, z = np.maximum(a, bottom[0]), np.maximum(z, bottom[0])
            for i, j in _runs(finite):
                axis.fill_between(edges[i:j + 1], np.append(a[i:j], a[j - 1]), np.append(z[i:j], z[j - 1]), step="post",
                                  color=colour, alpha=b["alpha"], linewidth=0, zorder=3)
        if b["label"]:
            handles[("between", n)] = Patch(facecolor=colour, alpha=b["alpha"], linewidth=0)


def _fill(ax, edges, y, fill: dict, colour, base: float, logy: bool):
    """One fill: per run of finite bins (a voided bin is a gap), the steps closed down to `base`; below every line
    (zorder 2). On a log axis a bin below the base fills nothing. Its legend box, a Patch, is returned."""
    import numpy as np
    from matplotlib.patches import Patch
    colour = fill["colour"] or colour
    for i, j in _runs(np.isfinite(y)):
        top = np.maximum(y[i:j], base) if logy else y[i:j]
        ax.fill_between(edges[i:j + 1], np.append(top, top[-1]), base, step="post", color=colour, alpha=fill["alpha"],
                        linewidth=0, zorder=2)
    return Patch(facecolor=colour, alpha=fill["alpha"], linewidth=0)


def _overflow_marks(ax, curves: list[dict], y_range: list, rax=None) -> None:
    """Paint's overflow marks (src/Apps/Paint/Draw.hh): a curve's bin past an explicit `y_range` end gets a
    thin line in its colour 2 px beyond that frame edge, over the bin's part within x; curves past the same
    end in the same bin share its width, the nearest first. Where the figure has less room beyond the edge
    than the mark needs (the ratio pad `rax` joined to the frame), it is drawn 2 px inside instead. On a
    log axis a value <= 0 is not marked; the data (`IsRef`) never are."""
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
    room = {True: fig.bbox.height - frame.y1, False: below}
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
    left, right, main = (mathtext(titles.get(k, "")) for k in ("top_left", "top_right", "top_center"))
    place = dict(xycoords="axes fraction", textcoords="offset points", va="bottom")
    if left:
        ax.annotate(left, (0, 1), xytext=(0, 3), ha="left", fontsize=text["corner"], **place)
    if right:
        ax.annotate(right, (1, 1), xytext=(0, 3), ha="right", fontsize=text["corner"], **place)
    if main:
        lift = 3 + (1.5 * text["corner"] if left or right else 0)
        ax.annotate(main, (0.5, 1), xytext=(0, lift), ha="center", fontsize=text["page_title"], **place)


RIGHT = ("right_up", "right_middle", "right_bottom", "right_ratio")


def _right(fig, ax, rax, page) -> None:
    """titles.right_up, right_middle and right_bottom beside the main frame (hung from its top, at its middle, up from
    its bottom), right_ratio beside the ratio pad's middle: turned 270°, to read downward, half text.side past all that
    is drawn on the right (the frames with their labels, an out-right legend). The page grows to hold them (saved with
    bbox_inches="tight"); right_ratio is not drawn on a page without a ratio pad."""
    titles, side = page.document["page"].get("titles", {}), float(page.style["text"]["side"])
    slots = [(s, titles[s]) for s in RIGHT if titles.get(s) and (s != "right_ratio" or rax is not None)]
    if not slots:
        return
    renderer = fig.canvas.get_renderer()
    fig.canvas.draw()
    to_figure = fig.transFigure.inverted()
    drawn = [a.get_tightbbox(renderer).transformed(to_figure) for a in (ax, rax) if a is not None]
    drawn += [legend.get_window_extent(renderer).transformed(to_figure) for legend in fig.legends]
    x = max(b.x1 for b in drawn) + 0.5 * side / 72.0 / fig.get_size_inches()[0]
    main = ax.get_position()
    at = {"right_up": (main.y1, "top"), "right_middle": (0.5 * (main.y0 + main.y1), "center"), "right_bottom": (main.y0, "bottom")}
    if rax is not None:
        pad = rax.get_position()
        at["right_ratio"] = (0.5 * (pad.y0 + pad.y1), "center")
    for slot, text in slots:
        y, va = at[slot]
        fig.text(x, y, mathtext(text), rotation=270, ha="left", va=va, fontsize=side)
