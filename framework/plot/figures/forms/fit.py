"""Text measured, nothing clipped (round 52 P2, doc:live-view-layout). `texts(look)`: the rc sizes every form's text
takes from `[layout.text]` while a figure is composed. `fit(out, look)`: once a figure is drawn, a labelled panel
keeps `layout.plot_share` of the figure's width (of its
column's, in a figure of several; a column narrower than the mean by its grid's width ratios, as a duet overview's,
that much less): the figure widens up to `layout.width_most`, then its row labels wrap
on word boundaries (`layout.wrap` lines at most), shrink down to `text.least`, and are cut with "…", each said in the
figure's notes. `clipped(fig)`: every text that runs past the figure's edge, a note the stats stage says."""

from __future__ import annotations

import textwrap

ELLIPSIS = "…"


def texts(look: dict) -> dict:
    """matplotlib's rc text sizes from the look's [layout.text]."""
    t = look["layout"]["text"]
    return {"axes.titlesize": t["title"], "axes.labelsize": t["label"], "xtick.labelsize": t["tick"],
            "ytick.labelsize": t["tick"], "legend.fontsize": t["legend"], "legend.title_fontsize": t["legend"],
            "figure.titlesize": t["title"], "font.size": t["note"]}


def _words(label) -> bool:
    """Whether a tick label is words (a row's name), not a number of an axis."""
    text = label.get_text().replace("\n", " ").strip().replace("−", "-")
    if not text:
        return False
    try:
        float(text)
        return False
    except ValueError:
        return True


def _labelled(fig) -> list:
    """The axes whose y tick labels name rows (a labelled form's), colour bars left out."""
    return [ax for ax in fig.axes if not hasattr(ax, "_colorbar") and ax.get_label() != "<colorbar>"
            and any(_words(t) for t in ax.get_yticklabels())]


def _share(fig, axes: list) -> float:
    """The least plotting width of `axes`, a fraction of the figure's, less what their labels run past its edges (a
    layout that cannot fit them leaves the axes where they were)."""
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                     # constrained layout's "not applied": measured below
        fig.draw_without_rendering()
    renderer, edge = fig.canvas.get_renderer(), fig.bbox
    shares = []
    for ax in axes:                                         # what its row labels run past the left edge
        lefts = [t.get_window_extent(renderer).x0 for t in ax.get_yticklabels() if t.get_visible() and t.get_text()]
        over = max(0.0, edge.x0 - min(lefts)) if lefts else 0.0
        shares.append(max(0.0, ax.bbox.width - over) / edge.width / _narrow(ax))
    return min(shares)


def _narrow(ax) -> float:
    """A panel's column width over its grid's mean column, when its grid's columns are given narrower (a duet
    overview's, as their cells): its share of the plot asked less in proportion; 1 at the mean or wider."""
    spec = ax.get_subplotspec() if hasattr(ax, "get_subplotspec") else None
    ratios = spec.get_gridspec().get_width_ratios() if spec is not None else None
    if not ratios:
        return 1.0
    own = sum(ratios[k] for k in range(spec.colspan.start, spec.colspan.stop)) / len(spec.colspan)
    return min(1.0, own / (sum(ratios) / len(ratios)))


def _wrapped(text: str, lines: int) -> str:
    """`text` on at most `lines` lines, broken at words, as evenly as it goes; unchanged when it has no space."""
    flat = " ".join(text.split())
    if lines <= 1 or " " not in flat:
        return flat
    width = -(-len(flat) // lines)
    while True:
        out = textwrap.wrap(flat, width, break_long_words=False)
        if len(out) <= lines:
            return "\n".join(out)
        width += 1


def _shorter(line: str) -> str:
    """`line` two characters shorter, a mathtext span ($…$) it would cut into dropped whole: never half a formula."""
    out = line[:-2]
    if out.count("$") % 2:                                  # inside a span: back to before its opening $
        out = out[:out.rfind("$")]
    return out.rstrip()


def fit(out, look: dict) -> None:
    """A drawn figure's labelled panels kept at `plot_share` of its width (the module's rules), said in `out.notes`."""
    fig = out.figure
    axes = _labelled(fig)
    if not axes:
        return
    size, least = look["layout"], look["layout"]["text"]["least"]
    share = _share(fig, axes)
    panels = [ax for ax in fig.axes if ax.get_label() != "<colorbar>" and not hasattr(ax, "_colorbar")]
    columns = len({round(ax.get_position().x0, 2) for ax in panels}) or 1
    wanted = size["plot_share"] / columns                   # a figure of several columns: each column its share
    if share >= wanted:
        return
    w, h = fig.get_size_inches()
    rest = w * (1 - share)                                  # what is not the plot: labels, titles, the bar, in inches
    fig.set_size_inches(min(size["width_most"], max(w, rest / (1 - wanted) + 0.01)), h)
    share = _share(fig, axes)
    if share >= wanted:
        return
    ticks = {ax: list(ax.get_yticks()) for ax in axes}
    shown = {ax: [t.get_text() for t in ax.get_yticklabels()] for ax in axes}
    font = look["layout"]["text"]["tick"]

    def apply() -> float:
        for ax in axes:
            ax.set_yticks(ticks[ax], shown[ax], fontsize=font)
        return _share(fig, axes)

    words = lambda text: any(c.isalpha() for c in text)     # noqa: E731: a row's name, not a number
    shown = {ax: [_wrapped(t, size["wrap"]) if words(t) else t for t in shown[ax]] for ax in axes}
    added = max(sum(t.count("\n") for t in shown[ax]) for ax in axes)
    if added:                                               # each added line its row's height: rows never overlap
        w, h = fig.get_size_inches()
        fig.set_size_inches(w, h + added * size["row"])
    share = apply()                                         # wrapped on words
    while share < wanted and font > least:                  # shrunk
        font = max(least, font - 0.5)
        share = apply()
    cut = set()
    while share < wanted:                                   # cut, the longest line first
        ax, k = max(((ax, k) for ax in axes for k, t in enumerate(shown[ax]) if words(t)),
                    key=lambda at: max(len(line) for line in shown[at[0]][at[1]].split("\n")), default=(None, 0))
        if ax is None:
            break
        lines = shown[ax][k].removesuffix(ELLIPSIS).split("\n")
        m = max(range(len(lines)), key=lambda i: len(lines[i]))
        if len(lines[m]) <= 4:
            break
        lines[m] = _shorter(lines[m])
        shown[ax][k] = "\n".join(lines) + ELLIPSIS
        cut.add((id(ax), k))
        share = apply()
    if cut:
        out.notes.append(f"{len(cut)} label(s) cut to keep the plot {wanted:.0%} of the width")


def clipped(fig) -> list[str]:
    """Each visible text whose extent runs past the figure, as `text clipped: "<text>"`: measured after two layout
    passes, as the constrained layout still moves a label after the first (a duet's, which a full draw keeps inside)."""
    import warnings

    from matplotlib.text import Text
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fig.draw_without_rendering()
        fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    edge = fig.bbox
    ticks, drawn = set(), set()                             # an axis's tick labels: only those it draws count
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                ticks.update(map(id, (tick.label1, tick.label2)))
            for tick in axis._update_ticks() if ax.axison else ():       # an axes switched off draws none
                drawn.update(id(t) for t in (tick.label1, tick.label2) if t.get_visible())
    found = []
    for t in fig.findobj(Text):
        text = t.get_text().strip()
        if not text or not t.get_visible() or t.figure is None or (id(t) in ticks and id(t) not in drawn):
            continue
        box = t.get_window_extent(renderer)
        if box.x0 < edge.x0 - 1 or box.x1 > edge.x1 + 1 or box.y0 < edge.y0 - 1 or box.y1 > edge.y1 + 1:
            found.append(f'text clipped: "{" ".join(text.split())}"')
    return list(dict.fromkeys(found))
