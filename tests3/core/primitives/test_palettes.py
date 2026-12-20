"""framework/plot/palettes.toml: the curves' palettes by name, scored, and read alike by the runner and the backends.

The scores are computed here, by the formulas written out (no colour library): WCAG 2's contrast on white, CIE76 ΔE
(sRGB, D65) between each pair, and the same under deuteranopia, Machado, Oliveira and Fernandes (2009) at severity 1,
applied to linear RGB. The floors are what these formulas give the shipped colours, rounded down.
"""

from __future__ import annotations

import itertools
import math

import pytest

from plots import plot_figures
from plots import plot_style
from core.primitives.errors import HeimdallError

#: sRGB (linear) to XYZ, and D65's white.
XYZ = ((0.4124564, 0.3575761, 0.1804375), (0.2126729, 0.7151522, 0.0721750), (0.0193339, 0.1191920, 0.9503041))
WHITE = (0.95047, 1.0, 1.08883)
#: Machado 2009, deuteranopia at severity 1.0, on linear RGB.
DEUTERANOPIA = ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))


def linear(colour: str) -> tuple[float, ...]:
    def one(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(one(int(colour[i:i + 2], 16) / 255) for i in (1, 3, 5))


def contrast(colour: str) -> float:
    """WCAG 2: (white's luminance + 0.05) / (the colour's + 0.05)."""
    r, g, b = linear(colour)
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


def lab(rgb) -> tuple[float, float, float]:
    x, y, z = (sum(m * c for m, c in zip(row, rgb)) / w for row, w in zip(XYZ, WHITE))
    f = [v ** (1 / 3) if v > (6 / 29) ** 3 else v / (3 * (6 / 29) ** 2) + 4 / 29 for v in (x, y, z)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def deuteranope(rgb) -> tuple[float, ...]:
    return tuple(min(1.0, max(0.0, sum(m * c for m, c in zip(row, rgb)))) for row in DEUTERANOPIA)


def least_delta(colours: list[str], seen=lambda rgb: rgb) -> float:
    """CIE76: the least distance in L*a*b* between two of `colours`, as `seen`."""
    return min(math.dist(lab(seen(linear(a))), lab(seen(linear(b)))) for a, b in itertools.combinations(colours, 2))


@pytest.mark.parametrize("name, count, least_contrast, delta, delta_deuteranope", [
    ("distinct", 12, 1.29, 22.3, 7.8),             # the developer's colours: floors at what they measure
    ("distinct", 8, None, 22.3, 7.8),              # its first eight
    ("rainbow", 12, 1.47, 13.7, 5.4),
    ("similar", 7, 1.42, 10.4, None),
])
def test_a_palettes_colours_keep_their_scores(name, count, least_contrast, delta, delta_deuteranope):
    colours = plot_style.palettes()[name][:count]
    assert len(colours) == count and len({c.lower() for c in colours}) == count
    if least_contrast is not None:
        assert min(map(contrast, colours)) >= least_contrast
    assert least_delta(colours) >= delta
    if delta_deuteranope is not None:
        assert least_delta(colours, deuteranope) >= delta_deuteranope


def test_similar_darkens_in_order():
    lightness = [lab(linear(c))[0] for c in plot_style.palettes()["similar"]]
    assert lightness == sorted(lightness, reverse=True)


def test_every_palette_is_colours_and_distinct_is_the_default():
    for name, colours in plot_style.palettes().items():
        assert colours and all(plot_style.is_colour(c) for c in colours), name
    assert plot_style.base_style()["curves"]["palette"] == "distinct"
    palettes = plot_style.palettes()
    assert palettes["paint"] == palettes["mkhtml"][:5] == ["#EE3311", "#3366FF", "#109618", "#FF9900", "#990099"]


def test_a_palette_is_a_name_or_colours_and_resolves_alike_in_the_runner_and_mpl():
    mpl = plot_figures.mpl()
    for value in ("rainbow", ["#123456", "#abcdef"]):
        plot_style.check_style({"curves": {"palette": value}}, "here")
        assert plot_style.palette_of(value) == mpl._palette(value)
    assert plot_style.palette_of("similar") == plot_style.palettes()["similar"]
    with pytest.raises(HeimdallError, match="'pastel' is not a palette") as caught:
        plot_style.check_style({"curves": {"palette": "pastel"}}, "here")
    assert "distinct" in caught.value.hint
    with pytest.raises(HeimdallError, match="is not a colour"):
        plot_style.check_style({"curves": {"palette": ["red"]}}, "here")
    with pytest.raises(HeimdallError, match="is not a palette"):
        plot_style.palette_of("pastel")


# ── the report's and the terminal's colours: palettes.toml's [report], [terminal], [grid] (round 08 P4.3) ──────────

def test_the_shipped_file_loads_with_every_report_key():
    from core.primitives import palettes
    loaded = palettes.load()
    assert set(palettes.REPORT) <= set(loaded.report) and loaded.grid.keys() >= {"major", "minor"}
    assert {"running", "done", "failed"} <= set(loaded.terminal["state"]) and "ongoing" in loaded.terminal["count"]
    assert loaded.rgb("ink") == (11 / 255, 11 / 255, 11 / 255)
    assert (loaded.report["scale"], loaded.report["ratio"]) == ("report_scale", "report_ratio")   # colour maps (plan 21)


@pytest.mark.parametrize("key, value, said", [
    ("ink", '"#0b0b0b80"', "report.ink = '#0b0b0b80' is not an opaque colour"),     # the report's are opaque
    ("bar_wild", '"#e64980"', "report.bar_wild = '#e64980' is not two opaque colours"),
    ("muted", '"grey"', "report.muted = 'grey' is not an opaque colour"),
    ("shade", '"grey"', "working.shade = 'grey' is not #rrggbb or #rrggbbaa"),        # round 35: a working file's
    ("scale", '"pastels"', "report.scale = 'pastels' is not a colour map"),           # plan 21: a map's name
    ("ratio", '["#ffffff"]', "a colour map's stops are a list of at least two"),
])
def test_a_report_colour_that_is_not_rrggbb_is_refused_naming_its_key(scratch, monkeypatch, key, value, said):
    import re
    from core.primitives import palettes
    shipped = palettes.path().read_text(encoding="utf-8")
    broken = scratch / "palettes.toml"
    broken.write_text(re.sub(rf"(?m)^{key}( *)= .*$", lambda m: f"{key}{m[1]}= {value}", shipped, count=1), encoding="utf-8")
    monkeypatch.setattr(palettes, "path", lambda: broken)
    palettes.load.cache_clear()
    try:
        with pytest.raises(HeimdallError, match=re.escape(said)):
            palettes.load()
    finally:
        palettes.load.cache_clear()


def test_a_working_files_colours_are_palettes_toml_s():
    """Round 35: [working]'s shade, span and box, the box translucent; working.py draws with them."""
    from painter.mpl import working
    from core.primitives import palettes
    shown = palettes.load().working
    assert sorted(shown) == ["box", "shade", "span"] and len(shown["box"]) == 9
    assert (working.SHADE, working.SPAN, working.BOX) == (shown["shade"], shown["span"], shown["box"])


def test_no_colour_is_written_in_the_runner_or_the_plotting_code():
    """Every colour drawn is palettes.toml's: no string that is a colour, and no (r, g, b) of floats, in
    framework/runner/ or framework/plot/. A colour inside a hint or a template's text is an example, not drawn."""
    import ast
    import re
    from pathlib import Path
    colour = re.compile(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?")
    framework = Path(__file__).resolve().parents[2] / "framework"
    found = []
    for path in sorted([*framework.glob("runner/*.py"), *framework.glob("plot/**/*.py")]):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and colour.fullmatch(node.value):
                found.append(f"{path.relative_to(framework)}:{node.lineno}: {node.value}")
            if (isinstance(node, ast.Tuple) and len(node.elts) == 3 and all(
                    isinstance(e, ast.Constant) and isinstance(e.value, float) and 0 <= e.value <= 1 for e in node.elts)):
                found.append(f"{path.relative_to(framework)}:{node.lineno}: an (r, g, b)")
    assert not found, "colours written in the code:\n  " + "\n  ".join(found)


def test_petroffs_palettes_are_matplotlibs_colours_and_distinct_stays_the_default():
    """Round 32 C8: petroff10 and petroff8, as matplotlib 3.10's styles hold them (copied, so they do not move with it);
    the default palette is still distinct."""
    import matplotlib.style
    for name in ("petroff10", "petroff8"):
        shipped = [c.lower() for c in matplotlib.style.library[name]["axes.prop_cycle"].by_key()["color"]]
        assert [c.lower() for c in plot_style.palettes()[name]] == shipped
    assert plot_style.base_style()["curves"]["palette"] == "distinct"
