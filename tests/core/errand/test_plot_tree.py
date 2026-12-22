"""[plot] by object (round 09): every key of [plot], its old [plot.style] and a figure has one home in [plot]'s
tree. OLD_TO_NEW is the round's table of moves, here and in the work-dir rewrite only (framework/ keeps no old name):
each new path is a key `heimdall utils explain` answers and the walk takes; each old one is refused."""

from __future__ import annotations

import pytest

from core.errand import schema
from utilities.knowledge import explain as house_explain
from core.primitives.errors import HeimdallError

#: Old path → new path: `plot.` a key of [plot] (or of its old [plot.style]), `figure.` a figure's.
OLD_TO_NEW = {
    "plot.formats": "plot.output.formats",
    "plot.band": "plot.curves.band",
    "plot.fill_between": "plot.curves.between",
    "plot.ratio": "plot.ratio.show",
    "plot.y_gutter": "plot.axes.y.gutter",
    "plot.x_gutter": "plot.axes.x.gutter",
    "plot.x_range": "plot.axes.x.range",
    "plot.y_range": "plot.axes.y.range",
    "plot.auto_range": "plot.axes.auto_range",
    "plot.normalise": "plot.curves.normalise",
    "plot.void_empty": "plot.curves.void_empty",
    "plot.use_data": "plot.data.use",
    "plot.min_entries": "plot.curves.min_entries",
    "plot.range_pad": "plot.axes.range_pad",
    "plot.legend_metric": "plot.legend.metric",
    "plot.root_style": "plot.style_file",
    "plot.legend_header": "plot.legend.header",
    "plot.style.page.size": "plot.output.size",
    "plot.style.page.aspect": "plot.output.aspect",
    "plot.style.page.background": "plot.output.background",
    "plot.style.page.dpi": "plot.output.dpi",
    "plot.style.page.font": "plot.output.font",
    "plot.style.page.margins.left": "plot.output.margins.left",
    "plot.style.page.margins.right": "plot.output.margins.right",
    "plot.style.page.margins.top": "plot.output.margins.top",
    "plot.style.page.margins.bottom": "plot.output.margins.bottom",
    "plot.style.text.title": "plot.text.title",
    "plot.style.text.labels": "plot.text.labels",
    "plot.style.text.legend": "plot.text.legend",
    "plot.style.text.header": "plot.text.header",
    "plot.style.text.page_title": "plot.text.page_title",
    "plot.style.text.corner": "plot.text.corner",
    "plot.style.text.side": "plot.text.side",
    "plot.style.curves.palette": "plot.curves.palette",
    "plot.style.curves.width": "plot.curves.width",
    "plot.style.curves.lines": "plot.curves.lines",
    "plot.style.curves.x_bars": "plot.curves.x_bars",
    "plot.style.curves.errors": "plot.curves.errors",
    "plot.style.curves.fill": "plot.curves.fill",
    "plot.style.curves.alpha": "plot.curves.alpha",
    "plot.style.curves.band_alpha": "plot.curves.band_alpha",
    "plot.style.curves.fill_alpha": "plot.curves.fill_alpha",
    "plot.style.data.colour": "plot.data.colour",
    "plot.style.data.marker": "plot.data.marker",
    "plot.style.data.marker_size": "plot.data.marker_size",
    "plot.style.data.alpha": "plot.data.alpha",
    "plot.style.data.x_bars": "plot.data.x_bars",
    "plot.style.axes.tick_length": "plot.axes.tick_length",
    "plot.style.axes.ticks_all_sides": "plot.axes.ticks_all_sides",
    "plot.style.axes.grid": "plot.axes.grid",
    "plot.style.axes.titles_at_ends": "plot.axes.titles_at_ends",
    "plot.style.axes.title_offset": "plot.axes.title_pad",
    "plot.style.axes.label_offset": "plot.axes.label_offset",
    "plot.style.axes.frame_width": "plot.axes.frame_width",
    "plot.style.axes.symlog_linear": "plot.axes.symlog_linear",
    "plot.style.axes.scale.x": "plot.axes.x.scale",
    "plot.style.axes.scale.y": "plot.axes.y.scale",
    "plot.style.axes.scale.z": "plot.axes.z.scale",
    "plot.style.axes.ticks.x": "plot.axes.x.ticks",
    "plot.style.axes.ticks.y": "plot.axes.y.ticks",
    "plot.style.legend.position": "plot.legend.position",
    "plot.style.legend.inset": "plot.legend.inset",
    "plot.style.legend.spacing": "plot.legend.spacing",
    "plot.style.legend.symbol": "plot.legend.symbol",
    "plot.style.legend.gap": "plot.legend.gap",
    "plot.style.ratio.heights": "plot.ratio.heights",
    "plot.style.ratio.range": "plot.ratio.range",
    "plot.style.ratio.limits": "plot.ratio.limits",
    "plot.style.ratio.divisions": "plot.ratio.ticks",
    "plot.style.ratio.decimals": "plot.ratio.decimals",
    "plot.style.ratio.gap": "plot.ratio.gap",
    "plot.style.heat.map": "plot.heat.map",
    "figure.band": "figure.curves.band",
    "figure.fill_between": "figure.curves.between",
    "figure.ratio": "figure.ratio.show",
    "figure.y_gutter": "figure.axes.y.gutter",
    "figure.x_gutter": "figure.axes.x.gutter",
    "figure.x_range": "figure.axes.x.range",
    "figure.y_range": "figure.axes.y.range",
    "figure.auto_range": "figure.axes.auto_range",
    "figure.normalise": "figure.curves.normalise",
    "figure.void_empty": "figure.curves.void_empty",
    "figure.use_data": "figure.data.use",
    "figure.min_entries": "figure.curves.min_entries",
    "figure.range_pad": "figure.axes.range_pad",
    "figure.legend_metric": "figure.legend.metric",
    "figure.legend_header": "figure.legend.header",
    "figure.x_label": "figure.axes.x.label",
    "figure.y_label": "figure.axes.y.label",
}


#: Round 25's renames in matplotlib's terms: a key of the tree above renamed again (its round-23 move in OLD_TO_NEW
#: now lands on the new name), so kept apart, each table one-to-one.
RENAMED_25 = {
    "plot.axes.title_offset": "plot.axes.title_pad",                   # in points
    "plot.ratio.divisions": "plot.ratio.ticks",                        # ticks and minor
}


#: Old keys whose name is now a table of the tree (`ratio = true` was the pad's switch; [plot.ratio] is the pad).
TABLE_NOW = ("plot.ratio", "figure.ratio")


def explained(path: str) -> str:
    """A table's path as `heimdall utils explain` takes it: a figure's under a figure named f."""
    return path.replace("figure.", "plot.figures.f.", 1) if path.startswith("figure.") else path


def known(path: str) -> bool:
    """Whether the walk takes the key at `path` ([plot]'s tree, a figure's under figures.f)."""
    parts = explained(path).split(".")[1:]
    at = tuple("*" if n == 1 and parts[0] == "figures" else p for n, p in enumerate(parts[:-1]))
    entry = schema._entry(schema.tree("plot"), at)
    return entry is not None and parts[-1] in schema.known_keys(entry)


@pytest.mark.parametrize("old, new", OLD_TO_NEW.items(), ids=list(OLD_TO_NEW))
def test_each_new_path_is_explained_and_known_and_the_old_refused(old, new):
    assert house_explain.explain(explained(new)), new
    assert known(new), new
    if old in TABLE_NOW:                       # its name is a table of the tree now: a value there is no key
        assert schema.keys("plot")[old.rsplit(".", 1)[1]]["type"] == "table"
        return
    assert not known(old), old
    with pytest.raises(HeimdallError):
        house_explain.explain(explained(old))


@pytest.mark.parametrize("old, new", RENAMED_25.items(), ids=list(RENAMED_25))
def test_round_25s_renames_are_known_and_the_old_refused(old, new):
    assert house_explain.explain(explained(new)), new
    assert known(new) and not known(old), (old, new)
    with pytest.raises(HeimdallError):
        house_explain.explain(explained(old))


def test_no_two_old_paths_share_a_new_one():
    assert len(set(OLD_TO_NEW.values())) == len(OLD_TO_NEW)


def test_a_figure_moves_as_plot_does():
    """A figure's page key goes where [plot]'s goes: one tree under both."""
    for old, new in OLD_TO_NEW.items():
        if old.startswith("figure.") and f"plot.{old[7:]}" in OLD_TO_NEW:
            assert new[7:] == OLD_TO_NEW[f"plot.{old[7:]}"][5:], old


def test_the_style_table_is_gone():
    assert not known("plot.style") and not known("figure.style")
    with pytest.raises(HeimdallError):
        house_explain.explain("plot.style")
