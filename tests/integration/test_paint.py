"""Paint against the legacy plotting (P3 S2 rows 2–3): ranges, voids and gutters, by --dump-ranges.

The legacy run (tests/reference/legacy_run) kept what its ydmrg step made from the two mini YODAs:
the voided copies (min_entries = 10, voided across both curves) and auto_range.plot (padded by one
bin, over the curves and the data). Paint must reproduce both for every object, from the raw YODAs.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import tomli_w

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PAINT = apps() / "Paint.exe"
YD2RT = apps() / "App_yd2rt.exe"
LEGACY = REPO / "tests" / "reference" / "legacy_run"
OBJECTS = [f"d{n:02d}-x01-y01" for n in range(1, 18)]

pytestmark = pytest.mark.skipif(not (PAINT.exists() and YD2RT.exists()), reason="Paint.exe, App_yd2rt.exe not built (heimdall build --framework)")


@pytest.fixture(scope="module")
def inputs(tmp_path_factory) -> dict[str, Path]:
    where = tmp_path_factory.mktemp("paint")
    out = {}
    for name, source in (("MSTW", LEGACY / "mini_27x920_ep_MSTW.yoda"), ("NNLO", LEGACY / "mini_27x920_ep_NNLO.yoda"),
                         ("data", LEGACY / "ydmrg" / "photo_eic_data.yoda")):
        out[name] = where / f"{name}.root"
        done = subprocess.run([str(YD2RT), str(source), str(out[name]), "--keep-raw"], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0, done.stderr
    out["dir"] = where
    return out


def page(inputs, obj: str, *, data: str | None = None, **keys) -> Path:
    document = {
        "page": {"name": obj, "output": str(inputs["dir"] / obj), **keys},
        "curve": [{"file": str(inputs[n]), "object": f"photo_eic/{obj}", "raw": f"RAW/photo_eic/{obj}", "label": n}
                  for n in ("MSTW", "NNLO")],
    }
    if data:
        document["data"] = {"file": str(inputs["data"]), "object": f"REF/photo_eic/{data}", "label": "data"}
    path = inputs["dir"] / f"{obj}.{abs(hash(json.dumps(keys, sort_keys=True, default=str)))}.toml"
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    return path


def dump(path: Path) -> dict:
    done = subprocess.run([str(PAINT), str(path), "--dump-ranges"], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def legacy_ranges() -> dict[str, tuple[float, float]]:
    text = (LEGACY / "ydmrg" / "auto_range.plot").read_text(encoding="utf-8")
    return {m[0]: (float(m[1]), float(m[2]))
            for m in re.findall(r"# BEGIN PLOT /photo_eic/(\S+)\nXMin=(\S+)\nXMax=(\S+)", text)}


def legacy_voids(name: str) -> dict[str, list[int]]:
    """1-based indices of the NaN bins of every Estimate1D in a legacy voided YODA."""
    text = (LEGACY / "ydmrg" / name).read_text(encoding="utf-8")
    out = {}
    for obj, body in re.findall(r"BEGIN YODA_ESTIMATE1D_V3 /photo_eic/(\S+)\n(.*?)END YODA", text, re.S):
        rows = [line.split()[0] for line in body.split("# value", 1)[1].splitlines()[1:] if line.strip()]
        out[obj] = [i for i, value in enumerate(rows[1:-1], start=1) if value == "nan"]   # without under/overflow
    return out


LEGACY_PAGE = {"void_empty": True, "min_entries": 10, "auto_range": True, "range_pad": 1}


def test_auto_range_equals_the_legacy_ranges(inputs):
    want = legacy_ranges()
    assert sorted(want) == OBJECTS
    for obj in OBJECTS:
        got = dump(page(inputs, obj, data=obj if obj <= "d12" else None, **LEGACY_PAGE))["x"]
        assert got == pytest.approx(list(want[obj]), rel=1e-5), obj      # the legacy file wrote %g


def test_voided_bins_equal_the_legacy_voids(inputs):
    mstw, nnlo = legacy_voids("void_000_mini_27x920_ep_MSTW.yoda"), legacy_voids("void_001_mini_27x920_ep_NNLO.yoda")
    assert sorted(mstw) == OBJECTS and mstw == nnlo                          # voided across the page
    for obj in OBJECTS:
        assert dump(page(inputs, obj, **LEGACY_PAGE))["voided"] == mstw[obj], obj


def test_y_gutter_puts_the_top_at_one_plus_the_gutter_times_the_largest(inputs):
    uproot = pytest.importorskip("uproot")
    for obj in ("d01-x01-y01", "d02-x01-y01", "d13-x01-y01"):
        ranges = dump(page(inputs, obj, auto_range=False, y_gutter=0.5))
        largest = max(max(uproot.open(inputs[n])[f"photo_eic/{obj}"].values()) for n in ("MSTW", "NNLO"))
        assert ranges["largest"] == pytest.approx(largest, rel=1e-9)
        assert ranges["y"][1] == pytest.approx(1.5 * largest, rel=1e-9)
        assert ranges["y"][0] == 0.0


def test_x_gutter_widens_symmetrically(inputs):
    plain = dump(page(inputs, "d02-x01-y01", **LEGACY_PAGE))["x"]
    wide = dump(page(inputs, "d02-x01-y01", x_gutter=0.2, **LEGACY_PAGE))["x"]
    assert wide[1] - wide[0] == pytest.approx(1.2 * (plain[1] - plain[0]))
    assert wide[0] + wide[1] == pytest.approx(plain[0] + plain[1])


def test_axis_ranges_override_only_the_requested_limits(inputs):
    plain = dump(page(inputs, "d02-x01-y01", auto_range=False))
    ranged = dump(page(inputs, "d02-x01-y01", auto_range=False, x_range=["default", 20], y_range=[-2, 1]))
    assert ranged["x"] == pytest.approx([plain["x"][0], 20])
    assert ranged["largest"] > ranged["y"][1]
    assert ranged["y"] == pytest.approx([-2, 1])
    assert not ranged["x_tool"] and not ranged["y_tool"]


def test_log_y_gutter_is_a_fraction_of_the_decades(inputs):
    ranges = dump(page(inputs, "d01-x01-y01", logy=True, y_gutter=0.5, **LEGACY_PAGE))
    low, high, largest = ranges["y"][0], ranges["y"][1], ranges["largest"]
    assert low > 0
    assert math.log10(high / largest) == pytest.approx(0.5 * math.log10(largest / low))


def test_a_zero_gutter_ends_the_axis_at_the_largest_value(inputs):
    """V55: 0 is a gutter like any other (no headroom); only "default" leaves the range to ROOT."""
    ranges = dump(page(inputs, "d02-x01-y01", y_gutter=0, **LEGACY_PAGE))
    assert not ranges["y_tool"] and ranges["y"][1] == pytest.approx(ranges["largest"], rel=1e-12)


def test_no_gutter_leaves_the_range_to_root(inputs):
    """"default": the range ROOT picks for one histogram holding every drawn value (THistPainter:
    5% of the span above and below, 0 if that crosses it; on a log axis ×0.5 below and ×2·0.9/0.95 above)."""
    for value in ("default",):
        linear = dump(page(inputs, "d02-x01-y01", y_gutter=value, x_gutter=value, **LEGACY_PAGE))
        assert linear["y_tool"] and not linear["x_tool"]                    # x is auto_range's, not the tool's
        assert linear["x"] == dump(page(inputs, "d02-x01-y01", **LEGACY_PAGE))["x"]
        top, bottom = linear["y"][1], linear["y"][0]
        assert 0.0 <= bottom < linear["largest"]                                 # d02 sits well above 0
        assert top == pytest.approx(linear["largest"] + 0.05 * (linear["largest"] - bottom), rel=1e-9)
        log = dump(page(inputs, "d01-x01-y01", logy=True, y_gutter=value, **LEGACY_PAGE))
        assert log["y"][1] == pytest.approx(log["largest"] * 2 * 0.9 / 0.95, rel=1e-9)
    assert dump(page(inputs, "d02-x01-y01", x_gutter="default", auto_range=False))["x_tool"]


def test_a_gutter_is_a_number_or_default(inputs):
    for bad in (-1, "auto"):
        done = subprocess.run([str(PAINT), str(page(inputs, "d02-x01-y01", y_gutter=bad)), "--dump-ranges"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert done.returncode == 1 and "y_gutter" in done.stdout + done.stderr


def test_data_that_lines_up_nowhere_is_dropped(inputs):
    # an eta table of the data against an ET histogram: no edge in common
    assert dump(page(inputs, "d01-x01-y01", data="d02-x01-y01"))["data_bins"] == 0
    assert dump(page(inputs, "d01-x01-y01", data="d01-x01-y01"))["data_bins"] > 0


def test_a_page_is_saved_in_every_format(inputs):
    config = page(inputs, "d01-x01-y01", data="d01-x01-y01", formats=["pdf", "png", "svg"], ratio=True,
                  logy=True, titles={"top_center": "-3.5 < #eta < 3.5"}, x_label="E_{T} [GeV]", **LEGACY_PAGE)
    done = subprocess.run([str(PAINT), str(config)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    for fmt in ("pdf", "png", "svg"):
        assert (inputs["dir"] / f"d01-x01-y01.{fmt}").stat().st_size > 1000


@pytest.mark.parametrize(("y_range", "edge"), [
    (["default", 10_000], "top"),
    ([10_000, "default"], "bottom"),
])
def test_explicit_y_range_draws_clipped_overflow_marks_outside_the_frame(inputs, y_range, edge):
    config = page(inputs, "d02-x01-y01", formats=["svg"], auto_range=False, y_range=y_range)
    done = subprocess.run([str(PAINT), str(config)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr

    root = ET.parse(inputs["dir"] / "d02-x01-y01.svg").getroot()
    frame = next(node for node in root.iter() if node.tag.endswith("rect")
                 and node.get("fill") == "none" and node.get("stroke") == "black")
    top = float(frame.get("y"))
    bottom = top + float(frame.get("height"))
    markers = []
    for node in root.iter():
        if not node.tag.endswith("path") or node.get("stroke") not in {A, B}:
            continue
        path = re.fullmatch(r"M([-+\d.eE]+),([-+\d.eE]+)h\s*([-+\d.eE]+)", node.get("d", ""))
        if path:
            y, width = float(path.group(2)), float(node.get("stroke-width", "0"))
            outside = y < top if edge == "top" else y > bottom
            if outside:
                markers.append((node.get("stroke"), y, width))
    assert len(markers) >= 2
    assert {colour for colour, _, _ in markers} == {A, B}
    assert all(width < 4 for _, _, width in markers)
    gap = 2 * 72 / 300
    if edge == "top":
        assert all(top - y == pytest.approx(gap, abs=0.01) for _, y, _ in markers)
    else:
        assert all(y - bottom == pytest.approx(gap, abs=0.01) for _, y, _ in markers)


# ── x_range and y_range: explicit ends only, display only; overflow marks ───────────────────────

def held(page):
    """The page as the plot stage holds it (round 23 P2.1): each curve, band member and the data named by YODA file and
    path, from Page.sources, variants, bands and data, as the engine reads them; a ROOT raw name kept as `root_raw`."""
    from dataclasses import replace
    document = dict(page.document)
    entries = document.get("curve", [{} for _ in page.sources])
    bands = page.bands or [[]] * len(page.sources)
    curves = []
    for entry, source, variant, members in zip(entries, page.sources, page.variants, bands):
        named = {"label": "", **entry, "yoda": str(source), "path": variant}
        if "raw" in entry and not entry["raw"].startswith("/"):
            named |= {"root_raw": entry["raw"], "raw": "/" + entry["raw"]}
        if members:
            named["band"] = [{"yoda": str(m), "path": v} for m, v in members]
        curves.append(named)
    document["curve"] = curves
    if page.data and "data" in document:
        document["data"] = {**document["data"], "yoda": str(page.data[0]), "path": page.data[1]}
    return replace(page, document=document)


def small_page(where: Path, name: str, curves: list[Path], **keys) -> Path:
    document = {"page": {"name": name, "output": str(where / name), **keys},
                "curve": [{"file": str(c), "object": "photo_eic/d01-x01-y01", "label": c.stem} for c in curves]}
    path = where / f"{name}.toml"
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    return path


def paint(*args) -> subprocess.CompletedProcess:
    return subprocess.run([str(PAINT), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")


@pytest.mark.parametrize("name, values, edges, keys", [
    ("empty_log_y", [0.0, 0.0, 0.0, 0.0], (0.0, 1.0, 2.0, 3.0, 4.0), {"logy": True}),                # y from 0
    ("zero_mc_log_y", [0.0, 0.0], (0.0, 1.0, 2.0), {"logy": True, "y_gutter": 0.5}),
    ("log_x_from_0", [5.0, 1.0, 2.0, 3.0], (0.0, 1.0, 2.0, 3.0, 4.0), {"logx": True}),
])
def test_a_calculated_range_is_never_refused(scratch, name, values, edges, keys):
    """Only an axis with an explicit end is checked: these pages draw, and keep their statistics."""
    config = small_page(scratch, name, [v1_curve(scratch, name, values, edges=edges)], formats=["png"], **keys)
    done = paint(config, "--ranges")
    assert done.returncode == 0, done.stderr
    assert (scratch / f"{name}.png").is_file() and Path(f"{config}.stats.json").is_file()


@pytest.mark.parametrize("keys, axis", [
    ({"x_range": [5, "default"]}, "x_range"),                    # past the calculated maximum, 4
    ({"x_range": ["default", -1]}, "x_range"),
    ({"logx": True, "x_range": [0, 3]}, "x_range"),             # an explicit 0 on a log axis
    ({"logy": True, "y_range": [-1, 10]}, "y_range"),
    ({"y_range": ["default", -5]}, "y_range"),                   # below the calculated minimum, 0
])
def test_explicit_ranges_that_leave_nothing_are_the_pages_error(v1, keys, axis):
    where, curves = v1
    config = small_page(where, "refused", curves, **keys)
    for mode in ("--dump-ranges", "--ranges-only"):
        done = paint(config, mode)
        assert done.returncode == 1 and axis in done.stdout + done.stderr, (keys, mode)


def test_the_ranges_only_show_the_statistics_are_the_pages(v1):
    """x_range and y_range narrow no statistic: they are taken over the span auto-range and the gutters give."""
    where, curves = v1
    numbers = []
    for name, keys in (("whole", {}), ("narrow", {"x_range": [1.5, 2.5], "y_range": [0.5, 2]})):
        config = small_page(where, name, curves, auto_range=True, **keys)
        assert paint(config, "--ranges-only").returncode == 0
        numbers.append(json.loads(Path(f"{config}.stats.json").read_text(encoding="utf-8")))
        ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
        assert ranges["x"] == ([0, 4] if not keys else [1.5, 2.5])
    whole, narrow = numbers
    assert narrow["x"] == whole["x"] == [0, 4]
    assert narrow["curves"] == whole["curves"] and whole["curves"][1]["bins"] == 4      # all 4, though x_range holds none whole


def test_paints_ranges_are_what_mpl_is_handed(v1):
    """The handoff: Paint's --ranges, with explicit ends, read back as the mpl backend's axis limits."""
    from runner import plot_figures, plot_style
    where, curves = v1
    config = small_page(where, "handed", curves, auto_range=True, x_range=["default", 3.5], y_range=[0.5, "default"])
    assert paint(config, "--ranges-only").returncode == 0
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    assert ranges["x"] == [0, 3.5] and ranges["y"][0] == 0.5 and ranges["y"][1] > 5
    assert not ranges["x_tool"] and not ranges["y_tool"]
    from plot.engine import page as engine
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page("handed", config, where / "handed", object=variant,
                     document={"page": tomllib.loads(config.read_text(encoding="utf-8"))["page"]}, style=plot_style.base_style(),
                     sources=[c.with_suffix(".yoda") for c in curves], variants=[variant] * len(curves))
    (xlo, xhi), (ylo, yhi) = plot_figures.backend("mpl")._limits(engine.numbers(held(page)))      # round 23: the engine's
    assert (xlo, xhi, ylo) == (0.0, 3.5, 0.5) and yhi == pytest.approx(float(ranges["y"][1]), rel=1e-9)


def svg_lines(svg: Path) -> tuple[list[tuple[float, float]], list[tuple[str, float, float, float, float]]]:
    """A page's frames, (top, bottom) from the top down, and its one-segment horizontal lines in colour:
    (colour, y, x, length, stroke width)."""
    root = ET.parse(svg).getroot()
    frames = sorted({(float(n.get("y")), float(n.get("y")) + float(n.get("height"))) for n in root.iter()
                     if n.tag.endswith("rect") and n.get("fill") == "none" and n.get("stroke") == "black"})
    lines = []
    for node in root.iter():
        found = re.fullmatch(r"M([-+\d.eE]+),([-+\d.eE]+)h\s*([-+\d.eE]+)", node.get("d", "")) if node.tag.endswith("path") else None
        if found and node.get("stroke") not in (None, "black", "#000000"):
            x, y, length = map(float, found.groups())
            lines.append((node.get("stroke"), y, x, length, float(node.get("stroke-width", "0"))))
    return frames, lines


GAP = 2 * 72 / 300                      # 2 px at the base style's 300 dpi, in the SVG's points
A, B = "#0072b2", "#d55e00"             # the palette's first two (distinct's): curve a [5, 0, 0, 2], b [4, 0, 3, 1]


def marks_at(lines, y: float) -> list[tuple[str, float, float]]:
    return sorted((colour, x, length) for colour, at, x, length, _ in lines if at == pytest.approx(y, abs=0.01))


def test_curves_past_one_end_split_a_bin_the_nearest_first(v1):
    """Above 0.5: bin 1 b (3.5 past) then a (4.5), bin 3 b alone, bin 4 b (0.5) then a (1.5); bin 2 none."""
    where, curves = v1
    config = small_page(where, "split", curves, formats=["svg"], y_range=["default", 0.5])
    assert paint(config).returncode == 0
    frames, lines = svg_lines(where / "split.svg")
    (top, _), = frames
    marks = marks_at(lines, top - GAP)
    assert [c for c, _, _ in sorted(marks, key=lambda m: m[1])] == [B, A, B, B, A]
    halves, whole = [l for _, _, l in marks if l < 50], [l for _, _, l in marks if l > 50]
    assert len(halves) == 4 and len(whole) == 1 and all(2 * h == pytest.approx(whole[0], abs=0.01) for h in halves)
    assert all(width < 4 for _, y, _, _, width in lines if y == pytest.approx(top - GAP, abs=0.01))


def test_a_mark_covers_only_the_bins_part_within_x(v1):
    where, curves = v1
    config = small_page(where, "clipped", curves, formats=["svg"], y_range=["default", 0.5], x_range=[0.5, 4])
    assert paint(config).returncode == 0
    frames, lines = svg_lines(where / "clipped.svg")
    (top, _), = frames
    marks = sorted(marks_at(lines, top - GAP), key=lambda m: m[1])
    bin1 = marks[0][2] + marks[1][2]                              # bin 1 from 0.5: half a bin
    assert bin1 == pytest.approx(0.5 * marks[2][2], abs=0.02)      # bin 3, whole, b alone


def test_on_a_log_axis_an_empty_bin_gets_no_mark(v1):
    """Below 1.5 on log y: a's and b's empty bins are not marked, b's 1 in bin 4 is."""
    where, curves = v1
    config = small_page(where, "log", curves, formats=["svg"], logy=True, y_range=[1.5, "default"])
    assert paint(config).returncode == 0
    frames, lines = svg_lines(where / "log.svg")
    (_, bottom), = frames
    assert [c for c, _, _ in marks_at(lines, bottom + GAP)] == [B]


@pytest.mark.parametrize("gap, inside", [(0.0, True), (6.0, False)])
def test_with_a_joined_ratio_pad_the_lower_marks_are_inside_the_frame(v1, gap, inside):
    """Below 3.5 with a ratio pad: a mark where the pad leaves room for it, else 2 px inside the frame."""
    where, curves = v1
    config = small_page(where, f"ratio{gap:g}", curves, formats=["svg"], ratio=True, y_range=[3.5, "default"])
    document = tomllib.loads(config.read_text(encoding="utf-8"))
    document["style"] = {"ratio": {"gap": gap}}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    assert paint(config).returncode == 0
    frames, lines = svg_lines(where / f"ratio{gap:g}.svg")
    (_, bottom), (ratio_top, _) = frames[0], frames[1]
    assert (ratio_top - bottom == pytest.approx(gap, abs=0.05))
    marks = marks_at(lines, bottom - GAP if inside else bottom + GAP)
    assert sorted(c for c, _, _ in marks) == sorted([A, B, B, A, A, B])      # bins 2, 3, 4: both curves each
    assert not marks_at(lines, bottom + GAP if inside else bottom - GAP)


def vertical_lines(svg: Path) -> list[tuple[str, float, float, float]]:
    """A page's one-segment vertical lines in the base style's curve width (curves, bars), in pixels as Paint rounds
    it: (colour, x, y, length), from the top down."""
    from runner import plot_style
    page = plot_style.base_style()
    width = str(max(1, math.floor(float(page["curves"]["width"]) * float(page["output"]["dpi"]) / 72.0 + 0.5)))   # lround
    out = []
    for node in ET.parse(svg).getroot().iter():
        found = re.fullmatch(r"M([-+\d.eE]+),([-+\d.eE]+)v\s*([-+\d.eE]+)", node.get("d", "")) if node.tag.endswith("path") else None
        if found and node.get("stroke-width") == width:
            x, y, length = map(float, found.groups())
            out.append((node.get("stroke"), x, min(y, y + length), abs(length)))
    return out


def test_a_range_cuts_what_it_shows_never_what_reaches_into_it(scratch):
    """The ranges only show, and cut at the frame (the user, 2026-11-01): data at 900 and 1100 ± 300, MC at 1200 ±
    400, y 0–1000. The data bar and the MC bar whose centres are past 1000 are drawn from 800 to the frame's top
    (ROOT alone leaves them out); the ratio pad draws 1200/900 = 1.33 within its own range, whatever the main pad
    cuts."""
    mc = v1_curve(scratch, "mc", [1200.0, 500.0, 300.0], edges=(0.0, 1.0, 2.0, 3.0), errors=[400.0, 20.0, 20.0])
    data = v1_curve(scratch, "data", [900.0, 1100.0, 300.0], edges=(0.0, 1.0, 2.0, 3.0), errors=[50.0, 300.0, 20.0])
    document = {"page": {"name": "cut", "output": str(scratch / "cut"), "y_range": [0, 1000], "ratio": True,
                         "formats": ["svg"]},
                "curve": [{"file": str(mc), "object": "photo_eic/d01-x01-y01", "label": "MC"}],
                "data": {"file": str(data), "object": "photo_eic/d01-x01-y01", "label": "data"}}
    config = scratch / "cut.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    done = paint(config, "--ranges")
    assert done.returncode == 0, done.stderr
    frames, _ = svg_lines(scratch / "cut.svg")
    (top, bottom), (ratio_top, ratio_bottom) = frames
    unit = (bottom - top) / 1000
    lines = vertical_lines(scratch / "cut.svg")
    root = ET.parse(scratch / "cut.svg").getroot()
    left, width = next((float(n.get("x")), float(n.get("width"))) for n in root.iter() if n.tag.endswith("rect")
                       and n.get("stroke") == "black")
    centre = [left + width * (i + 0.5) / 3 for i in range(3)]

    def cut_at(colour, x):
        return [(y, length) for c, at, y, length in lines if c == colour and at == pytest.approx(x, abs=0.05)
                and y == pytest.approx(top, abs=0.05)]
    assert cut_at("black", centre[1]) == [(pytest.approx(top, abs=0.05), pytest.approx(200 * unit, abs=0.05))]
    assert cut_at(A, centre[0]) == [(pytest.approx(top, abs=0.05), pytest.approx(200 * unit, abs=0.05))]
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    assert ranges["y"] == [0, 1000] and ranges["largest"] == 1200          # the numbers are the curve's own
    ratio_bars = [(y, length) for c, at, y, length in lines if c == A and at == pytest.approx(centre[0], abs=0.05)
                  and y > ratio_top - 0.05]
    assert ratio_bars and all(y + length <= ratio_bottom + 0.05 for y, length in ratio_bars)   # 1.33 ± 0.44, inside


def heat_map(where: Path, name: str, **keys) -> Path:
    yoda = pytest.importorskip("yoda")
    h = yoda.Histo2D(4, 0, 4, 3, 0, 3, "/photo_eic/d90-x01-y01")
    for i in range(60):
        h.fill(i % 4 + 0.5, i % 3 + 0.5, 1.0 + i % 7)        # not one value: a map shows its colours
    source, target = where / "h2.yoda", where / "h2.root"
    if not target.exists():
        yoda.write([h], str(source))
        assert subprocess.run([str(YD2RT), str(source), str(target)], capture_output=True).returncode == 0
    document = {"page": {"name": name, "output": str(where / name), "heatmap": True, "formats": ["png"], **keys},
                "curve": [{"file": str(target), "object": "photo_eic/d90-x01-y01", "label": "h"}]}
    path = where / f"{name}.toml"
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    return path


@pytest.mark.parametrize("keys, refused", [
    ({}, ""),
    ({"x_range": [0.5, 2.5], "y_range": ["default", 2]}, ""),              # inside: widened to whole bins
    ({"x_range": [-3, 10]}, ""),                                            # past it: kept within it
    ({"x_range": [5, 9]}, "x_range"),                                       # misses it
    ({"y_range": ["default", -1]}, "y_range"),
    ({"logx": True, "x_range": [0, 2]}, "x_range"),
])
def test_a_heat_maps_range_is_checked_against_its_histogram(scratch, keys, refused):
    config = heat_map(scratch, "map", **keys)
    done = paint(config)
    if refused:
        assert done.returncode == 1 and refused in done.stdout + done.stderr
        assert ("misses the heat map" in done.stdout + done.stderr) == (keys == {"x_range": [5, 9]})
        assert not (scratch / "map.png").exists()
    else:
        assert done.returncode == 0, done.stderr
        assert (scratch / "map.png").is_file()
        (scratch / "map.png").unlink()
    assert paint(config, "--dump-ranges").stdout.strip() == '{"heatmap": true}'


def heat_drawn(where: Path, backend: str, name: str, style: dict, **keys) -> Path:
    """The fixture heat map drawn by `backend` with `style` over base.toml: its PNG."""
    from runner import plot_figures, plot_style
    config = heat_map(where, name, **keys)
    document = tomllib.loads(config.read_text(encoding="utf-8"))
    document["style"] = style
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        done = paint(config)
        assert done.returncode == 0, done.stderr
        return where / f"{name}.png"
    variant = "/photo_eic/d90-x01-y01"
    page = plot_figures.Page(name, config, where / f"mpl_{name}", object=variant, ranges={"heatmap": True},
                     style=plot_style.merge_style(plot_style.base_style(), style), document={"page": document["page"],
                                                                                 "curve": document["curve"]},
                     sources=[where / "h2.yoda"], variants=[variant])
    plot_figures.backend("mpl")._page(held(page), {})
    return where / f"mpl_{name}.png"


@pytest.mark.parametrize("backend", ["root", "mpl"])
def test_both_backends_draw_a_heat_map_in_heat_maps_colours(scratch, backend):
    """The heat map in viridis (the default) and in cividis: each backend draws both, and the two differ."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    viridis, cividis = (np.asarray(Image.open(heat_drawn(scratch, backend, f"{backend}_{m}", {"heat": {"map": m}})).convert("RGB"),
                                   dtype=int) for m in ("viridis", "cividis"))
    assert viridis.shape == cividis.shape and (np.abs(viridis - cividis).sum(axis=2) > 30).any()


def test_exit_codes(inputs):
    usage = subprocess.run([str(PAINT)], capture_output=True, text=True, encoding="utf-8")
    bad = inputs["dir"] / "bad.toml"
    bad.write_text("[page]\nname = 'x'\n", encoding="utf-8")                                   # no output, no curves
    missing = page(inputs, "d99-x01-y01")
    assert usage.returncode == 2
    assert subprocess.run([str(PAINT), str(bad)], capture_output=True).returncode == 1
    assert subprocess.run([str(PAINT), str(missing)], capture_output=True).returncode == 4


# ── v1's transform vectors (tests/python/plot/test_plot_pipeline.py at rework/v1-final) ────────

def v1_curve(where: Path, name: str, values, *, edges=(0.0, 1.0, 2.0, 3.0, 4.0), entries=None, errors=None) -> Path:
    """A Rivet-shaped histogram, and its /RAW twin when `entries` is given, converted to ROOT; its errors √value,
    or `errors`."""
    yoda = pytest.importorskip("yoda")
    estimate = yoda.BinnedEstimate1D(list(edges), "/photo_eic/d01-x01-y01")
    for index, value in enumerate(values, start=1):
        estimate.bin(index).setVal(value)
        estimate.bin(index).setErr(errors[index - 1] if errors else math.sqrt(abs(value)) if value else 0.0)
    objects = [estimate]
    if entries is not None:
        raw = yoda.Histo1D(list(edges), "/RAW/photo_eic/d01-x01-y01")
        for index, count in enumerate(entries):
            for _ in range(count):
                raw.fill((edges[index] + edges[index + 1]) / 2, 1.0)
        objects.append(raw)
    source, target = where / f"{name}.yoda", where / f"{name}.root"
    yoda.write(objects, str(source))
    assert subprocess.run([str(YD2RT), str(source), str(target), "--keep-raw"], capture_output=True).returncode == 0
    return target


def v1_page(where: Path, curves: list[Path], *, data: Path | None = None, **keys) -> dict:
    keys = {"auto_range": True, **keys}             # v1's rule, stated: a page without it is ROOT's own range (V55)
    document = {"page": {"name": "v1", "output": str(where / "v1"), **keys},
                "curve": [{"file": str(c), "object": "photo_eic/d01-x01-y01", "label": c.stem,
                           **({"raw": "RAW/photo_eic/d01-x01-y01"} if keys.get("min_entries") else {})} for c in curves]}
    if data:
        document["data"] = {"file": str(data), "object": "photo_eic/d01-x01-y01", "label": "data"}
    path = where / f"v1.{len(list(where.glob('v1.*.toml')))}.toml"
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    return dump(path)


@pytest.fixture
def v1(scratch):
    """Two curves: bin 2 is empty in both, bin 3 only in one."""
    return scratch, [v1_curve(scratch, "a", [5.0, 0.0, 0.0, 2.0], entries=[50, 0, 0, 20]),
                     v1_curve(scratch, "b", [4.0, 0.0, 3.0, 1.0], entries=[40, 0, 3, 10])]


def test_v1_a_bin_empty_in_every_curve_is_voided(v1):
    where, curves = v1
    assert v1_page(where, curves, void_empty=True)["voided"] == [2]


def test_v1_a_bin_too_few_entries_went_into_is_voided(v1):
    where, curves = v1
    assert v1_page(where, curves, void_empty=True, min_entries=25)["voided"] == [2, 3, 4]


def test_v1_voiding_is_a_no_op_when_nothing_is_asked_for(v1):
    where, curves = v1
    assert v1_page(where, curves)["voided"] == []


def test_v1_auto_range_clips_to_the_filled_bins(v1):
    where, curves = v1
    assert v1_page(where, curves, range_pad=0)["x"] == [0, 4]


def test_v1_auto_range_pads_by_whole_bins(scratch):
    middle = [v1_curve(scratch, "c", [0.0, 7.0, 0.0, 0.0])]
    assert v1_page(scratch, middle, range_pad=1)["x"] == [0, 3]
    assert v1_page(scratch, middle, range_pad=0)["x"] == [1, 2]


def test_v1_nothing_filled_leaves_the_full_range(scratch):
    empty = [v1_curve(scratch, "e", [0.0, 0.0], edges=(0.0, 1.0, 2.0))]
    assert v1_page(scratch, empty)["x"] == [0, 2]


def test_v1_data_is_trimmed_to_its_longest_aligned_run(scratch):
    mc = [v1_curve(scratch, "mc", [1.0, 1.0, 1.0, 1.0])]
    aligned = v1_curve(scratch, "ref", [1.0, 2.0, 3.0], edges=(0.5, 1.0, 2.0, 3.0))
    unaligned = v1_curve(scratch, "bad", [1.0, 2.0], edges=(0.1, 0.9, 1.7))
    assert v1_page(scratch, mc, data=aligned)["data_bins"] == 2           # [1, 2, 3]: the 0.5 edge goes
    assert v1_page(scratch, mc, data=unaligned)["data_bins"] == 0


# ── the style (Style.hh, src/Apps/Paint/base.toml) ─────────────────────────────────────────

def dump_style(path: Path | None = None, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(PAINT), *([str(path)] if path else []), "--dump-style", *extra],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def test_the_base_style_is_base_toml():
    done = dump_style()
    assert done.returncode == 0, done.stderr
    assert tomllib.loads(done.stdout) == tomllib.loads((REPO / "src/Apps/Paint/base.toml").read_text(encoding="utf-8"))


def test_a_page_style_merges_over_the_base_and_is_checked(inputs):
    config = page(inputs, "d01-x01-y01", formats=["png"])
    document = tomllib.loads(config.read_text(encoding="utf-8"))
    document["style"] = {"output": {"dpi": 100}, "legend": {"position": [0.4, 0.9]}}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    merged = tomllib.loads(dump_style(config).stdout)
    assert merged["output"]["dpi"] == 100 and merged["legend"]["position"] == [0.4, 0.9]
    assert merged["text"] == tomllib.loads((REPO / "src/Apps/Paint/base.toml").read_text(encoding="utf-8"))["text"]
    done = subprocess.run([str(PAINT), str(config)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    Image = pytest.importorskip("PIL.Image")
    assert Image.open(inputs["dir"] / "d01-x01-y01.png").size == (467, 421)   # size × dpi
    for bad, message in (({"legend": {"place": 1}}, "legend.place"), ({"output": {"dpi": "x"}}, "output.dpi"),
                         ({"curves": {"errors": "dots"}}, "curves.errors")):
        document["style"] = bad
        config.write_text(tomli_w.dumps(document), encoding="utf-8")
        done = subprocess.run([str(PAINT), str(config)], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 1 and message in done.stderr + done.stdout


def test_many_pages_in_one_paint_each_with_its_outcome_and_ranges(inputs):
    """V64: one ROOT for many pages; a bad page does not stop the rest; --ranges writes what --dump-ranges prints."""
    good = page(inputs, "d01-x01-y01", **LEGACY_PAGE)
    other = page(inputs, "d02-x01-y01", **LEGACY_PAGE)
    bad = inputs["dir"] / "broken.toml"
    bad.write_text('[page]\nname = "x"\noutput = "/nonexistent/dir/x"\n', encoding="utf-8")   # no [[curve]]
    done = subprocess.run([str(PAINT), str(good), str(bad), str(other), "--ranges"], capture_output=True, text=True,
                          encoding="utf-8")
    lines = [json.loads(l) for l in done.stdout.splitlines() if l.startswith("{")]
    assert done.returncode == 1 and [l["ok"] for l in lines] == [True, False, True]
    assert "curve" in lines[1]["error"]
    for config in (good, other):
        written = json.loads(Path(str(config) + ".ranges.json").read_text(encoding="utf-8"))
        assert written == dump(config)


def test_a_curve_may_have_its_own_look(inputs):
    """V67: a curve's style (colour, line, width) is drawn; an unknown line is the page's error."""
    config = page(inputs, "d01-x01-y01")
    document = tomllib.loads(config.read_text(encoding="utf-8"))
    document["curve"][0]["style"] = {"colour": "#109618", "line": "dashed", "width": 2.0}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    assert subprocess.run([str(PAINT), str(config)], capture_output=True).returncode == 0
    document["curve"][1]["style"] = {"line": "wavy"}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    done = subprocess.run([str(PAINT), str(config)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 1 and "style.line" in done.stdout + done.stderr


def test_normalise_scales_every_curve_to_unit_area(v1):
    """V68: Σ y·Δx = 1 per curve over the drawn bins; a: 5/7 at most, b: 4/8."""
    where, curves = v1
    assert v1_page(where, curves)["largest"] == pytest.approx(5.0)
    assert v1_page(where, curves, normalise="area")["largest"] == pytest.approx(5.0 / 7.0)
    assert v1_page(where, curves, normalise=False)["largest"] == pytest.approx(5.0)


def test_normalise_is_area_or_false(v1):
    where, curves = v1
    path = where / "bad_normalise.toml"
    path.write_text(tomli_w.dumps({"page": {"name": "v1", "output": str(where / "v1"), "normalise": "peak"},
                                   "curve": [{"file": str(curves[0]), "object": "photo_eic/d01-x01-y01", "label": "a"}]}), encoding="utf-8")
    done = subprocess.run([str(PAINT), str(path), "--dump-ranges"], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 1 and "normalise" in done.stdout + done.stderr


def test_a_band_curve_spans_its_members(v1):
    """V69: a curve's band members widen the range to their envelope; a member of other bins is no band."""
    where, (a, b) = v1
    alone = v1_page(where, [b])
    path = where / "band.toml"
    document = {"page": {"name": "v1", "output": str(where / "band"), "auto_range": True},
                "curve": [{"file": str(b), "object": "photo_eic/d01-x01-y01", "label": "b",
                           "band": [{"file": str(a), "object": "photo_eic/d01-x01-y01"}]}]}
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    assert alone["largest"] == pytest.approx(4.0) and dump(path)["largest"] == pytest.approx(5.0)
    assert subprocess.run([str(PAINT), str(path)], capture_output=True).returncode == 0


def test_a_real_batch_is_counted_while_it_runs(scratch, monkeypatch):
    """Paint writes a page's JSON line, and flushes, as it finishes the page: the first count is heard while the
    later pages are still drawn, well before its stdout ends."""
    import time
    from runner import plot
    configs = [small_page(scratch, f"page{n}", [v1_curve(scratch, f"c{n}", [1.0, 2.0, 3.0, 4.0])], formats=["png", "pdf"])
               for n in range(3)]
    heard, waited, real = [], [], subprocess.Popen.wait

    def wait(self, *args, **kwargs):                     # called once its stdout has ended
        waited.append(time.monotonic())
        return real(self, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "wait", wait)
    outcomes = plot._paint(PAINT, configs, counted=lambda n: heard.append((n, time.monotonic())))
    assert all(ok for ok, _ in outcomes.values()), outcomes
    assert [n for n, _ in heard][:3] == [1, 2, 3]
    assert waited[0] - heard[0][1] > 0.01, (heard, waited)      # two pages drawn after the first was counted


# ── curves.band_alpha: a band's opacity, Paint's and mpl's ──────────────────────────────────────

def band_pixels(png: Path, alpha: float) -> int:
    """How many pixels are pure blue laid at `alpha` over the white page, coarsely: (255(1-a), 255(1-a), 255)."""
    Image = pytest.importorskip("PIL.Image")
    import numpy as np
    rgb, level = np.asarray(Image.open(png).convert("RGB"), dtype=float), 255 * (1 - alpha)
    return int(np.sum((abs(rgb[..., 0] - level) < 8) & (abs(rgb[..., 1] - level) < 8) & (rgb[..., 2] > 245)))


@pytest.mark.parametrize("alpha, other", [(0.5, 0.25), (0.25, 0.5)])
def test_paint_draws_a_band_at_band_alpha(v1, alpha, other):
    where, (a, _) = v1
    path = where / f"alpha{alpha}.toml"
    document = {"page": {"name": "v1", "output": str(where / f"alpha{alpha}"), "auto_range": True, "formats": ["png"]},
                "style": {"output": {"dpi": 100}, "curves": {"palette": ["#0000FF"], "errors": "band", "band_alpha": alpha}},
                "curve": [{"file": str(a), "object": "photo_eic/d01-x01-y01", "label": "a"}]}
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    done = paint(path)
    assert done.returncode == 0, done.stderr
    png = where / f"alpha{alpha}.png"
    assert band_pixels(png, alpha) > 500 and band_pixels(png, other) < 50


def test_a_band_alpha_outside_zero_to_one_is_refused(v1):
    where, (a, _) = v1
    path = where / "alpha_bad.toml"
    path.write_text(tomli_w.dumps({"page": {"name": "v1", "output": str(where / "alpha_bad")},
                                   "style": {"curves": {"band_alpha": 1.5}},
                                   "curve": [{"file": str(a), "object": "photo_eic/d01-x01-y01", "label": "a"}]}), encoding="utf-8")
    done = paint(path)
    assert done.returncode == 1 and "curves.band_alpha must be from 0 to 1" in done.stderr + done.stdout


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_mpl_draws_an_envelope_at_band_alpha_in_the_frame_and_the_ratio(v1, monkeypatch):
    """The envelope (a curve's band members) is a fill_between in both panels; each carries the style's band_alpha."""
    from matplotlib.collections import PolyCollection
    from runner import plot_figures, plot_style
    where, (a, b) = v1
    config = small_page(where, "mplband", [a], auto_range=True)
    assert paint(config, "--ranges-only").returncode == 0
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    style = plot_style.base_style()
    style["curves"]["band_alpha"] = 0.5
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page("mplband", config, where / "mplband", object=variant, ranges=ranges, style=style,
                     document={"page": {"logx": False, "logy": False, "ratio": True, "formats": ["png"]}, "curve": [{"label": "a"}]},
                     sources=[a.with_suffix(".yoda")], variants=[variant], bands=[[(b.with_suffix(".yoda"), variant)]])
    backend, figures = plot_figures.backend("mpl"), []
    real = backend._figure
    monkeypatch.setattr(backend, "_figure", lambda *args: figures.append(real(*args)) or figures[-1])
    backend._page(held(page), {})
    (figure,) = figures
    alphas = [[c.get_alpha() for c in ax.collections if isinstance(c, PolyCollection)] for ax in figure.axes]
    assert [set(x) for x in alphas if x] == [{0.5}, {0.5}]           # the frame's and the ratio's (a fill per run of bins)


# ── alphas: one rule in both backends ─────────────────────────────────────────────────────────

def alpha_drawn(where: Path, backend: str, name: str, style: dict, look: dict | None = None) -> Path:
    """A flat blue curve without error bars, drawn by `backend` into a PNG with `style` over base.toml, and `look` its own."""
    from runner import plot_figures, plot_style
    curve = v1_curve(where, f"flat_{name}", [4.0, 4.0, 4.0, 4.0], errors=[0.0] * 4)
    entry = {"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": "flat", **({"style": look} if look else {})}
    keys = {"ratio": False, "logx": False, "logy": False, "y_range": [0.0, 5.0]}
    style = {"output": {"dpi": 100}, **style, "curves": {"errors": "none", **style.get("curves", {})}}    # no bar over the step
    document = {"page": {"name": name, "output": str(where / f"root_{name}"), "formats": ["png"], **keys},
                "style": style, "curve": [entry]}
    config = where / f"{name}.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        done = paint(config)
        assert done.returncode == 0, done.stderr
        return where / f"root_{name}.png"
    assert paint(config, "--ranges-only").returncode == 0
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page(name, config, where / f"mpl_{name}", object=variant, ranges=ranges,
                     style=plot_style.merge_style(plot_style.base_style(), style),
                     document={"page": {**keys, "formats": ["png"]}, "style": style, "curve": [entry]},
                     sources=[curve.with_suffix(".yoda")], variants=[variant], bands=[[]])
    plot_figures.backend("mpl")._page(held(page), {})
    return where / f"mpl_{name}.png"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.parametrize("name, style, look, alpha, other", [
    ("own", {"curves": {"palette": ["#0000FF80"], "width": 6.0}}, None, 128 / 255, 1.0),      # the colour's own
    ("over", {"curves": {"palette": ["#0000FF80"], "width": 6.0, "alpha": 0.25}}, None, 0.25, 128 / 255),
    ("look", {"curves": {"palette": ["#0000FF80"], "width": 6.0, "alpha": 0.25}}, {"alpha": 0.75}, 0.75, 0.25),
    ("fill", {"curves": {"palette": ["#0000FF"], "fill": "zero", "fill_alpha": 0.6}}, None, 0.6, 128 / 255),
    ("fill_own", {"curves": {"palette": ["#0000FF80"], "fill": "zero"}}, None, 128 / 255, 0.6),
    ("fill_look", {"curves": {"palette": ["#0000FF80"], "fill": "zero", "fill_alpha": 0.9}}, {"fill_alpha": 0.25},
     0.25, 0.9),                                   # (0.6 is the line at 0.5 over this fill)
])
def test_a_curve_is_drawn_at_its_alpha_by_one_rule(scratch, backend, name, style, look, alpha, other):
    """Round 08 P2.6: a line's (or a fill's) alpha is its own key; else the style's, where a layer above base.toml sets
    it; else its colour's aa / 255; else base.toml's. Both backends lay the blue at that alpha over the white page."""
    png = alpha_drawn(scratch, backend, f"{backend}_{name}", style, look)
    assert band_pixels(png, alpha) > 300 and band_pixels(png, other) < 50


# ── page.background and page.aspect ─────────────────────────────────────────────────────────────

@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.parametrize("ground, corner", [("none", 0), ("#ff000080", 128), ("#00ff00", 255)])
def test_a_png_keeps_the_backgrounds_alpha(scratch, backend, ground, corner):
    """Round 08 P3.1: page.background fills the page: "none" leaves a PNG's corners transparent, an aa translucent,
    in both backends (ROOT writes RGB only: Paint draws the page on white and on black and keeps what differs)."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    png = alpha_drawn(scratch, backend, f"ground_{backend}_{ground.strip('#')}", {"output": {"background": ground}})
    rgba = np.asarray(Image.open(png).convert("RGBA"), dtype=int)
    assert abs(rgba[2, 2, 3] - corner) <= 2 and rgba[2, 2, 3] == rgba[-3, -3, 3]
    if corner:
        assert abs(rgba[2, 2, :3] - np.array([int(ground[i:i + 2], 16) for i in (1, 3, 5)])).max() <= 2
    ink = rgba[..., 3] == 255                         # the frame and the curve stay opaque over any background
    assert ink.sum() > 500


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.parametrize("ratio", [False, True])
def test_page_aspect_sets_the_height_from_the_frames_width(scratch, backend, ratio):
    """Round 08 P3.1: output.aspect with output.size = [width, "auto"]: the page as tall as a main frame aspect times its
    width needs, with the margins and a ratio pad (ratio.heights, ratio.gap points apart)."""
    from runner import plot_figures, plot_style
    Image = pytest.importorskip("PIL.Image")
    style = {"output": {"size": [4.0, "auto"], "aspect": 0.75}}
    where = scratch / f"aspect_{ratio}"
    where.mkdir()
    curve = v1_curve(where, "flat", [4.0, 4.0, 4.0, 4.0], errors=[0.0] * 4)
    keys = {"ratio": ratio, "logx": False, "logy": False}
    config = where / "aspect.toml"
    document = {"page": {"name": "aspect", "output": str(where / "root"), "formats": ["png"], **keys},
                "style": {"output": {"dpi": 100, **style["output"]}},
                "curve": [{"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": "flat"}],
                "data": {"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": "data"}}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        assert paint(config).returncode == 0
        png = where / "root.png"
    else:
        assert paint(config, "--ranges-only").returncode == 0
        ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
        variant = "/photo_eic/d01-x01-y01"
        page = plot_figures.Page("aspect", config, where / "mpl", object=variant, ranges=ranges,
                         style=plot_style.style_of(document["style"]), document={**document, "page": {**keys, "formats": ["png"]}},
                         data=(curve.with_suffix(".yoda"), variant), sources=[curve.with_suffix(".yoda")],
                         variants=[variant], bands=[[]])
        plot_figures.backend("mpl")._page(held(page), {})
        png = where / "mpl.png"
    base = plot_style.base_style()
    m, r = base["output"]["margins"], base["ratio"]
    frame = 0.75 * 4.0 * (1 - m["left"] - m["right"])
    tall = frame * sum(r["heights"]) / r["heights"][0] + r["gap"] / 72 if ratio else frame
    assert Image.open(png).size == (400, pytest.approx(100 * tall / (1 - m["top"] - m["bottom"]), abs=1))


def test_page_aspect_and_an_auto_height_come_together(scratch):
    """Round 08 P3.1: a number output.aspect needs output.size = [width, "auto"], and "auto" needs the number: Paint and
    the runner refuse either alone, naming both keys."""
    from runner import plot_style
    from runner.errors import HeimdallError
    for page in ({"aspect": 1.0}, {"size": [4.0, "auto"]}):
        with pytest.raises(HeimdallError, match="output.size .* output.aspect"):
            plot_style.style_of({"output": page})
    where = scratch / "fit"
    where.mkdir()
    curve = v1_curve(where, "flat", [4.0, 4.0, 4.0, 4.0])
    for page in ({"aspect": 1.0}, {"size": [4.0, "auto"]}):
        config = where / "fit.toml"
        config.write_text(tomli_w.dumps({"page": {"name": "fit", "output": str(where / "fit")}, "style": {"output": page},
                                         "curve": [{"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": "a"}]}),
                          encoding="utf-8")
        done = paint(config)
        assert done.returncode == 1 and "output.aspect" in done.stdout + done.stderr and "output.size" in done.stdout + done.stderr


def scaled_png(where: Path, backend: str, name: str, values: list[float], style: dict) -> Path:
    """One curve and itself as data, drawn by `backend` with `style`: its PNG."""
    from runner import plot_figures, plot_style
    curve = v1_curve(where, name, values, errors=[0.05 * abs(v) for v in values])
    keys = {"ratio": True, "logx": False, "logy": False}
    config = where / f"{name}.toml"
    document = {"page": {"name": name, "output": str(where / f"root_{name}"), "formats": ["png"], **keys},
                "style": {"output": {"dpi": 50}, **style},
                "curve": [{"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": name}],
                "data": {"file": str(curve), "object": "photo_eic/d01-x01-y01", "label": "data"}}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        done = paint(config)
        assert done.returncode == 0, done.stdout + done.stderr
        return where / f"root_{name}.png"
    done = paint(config, "--ranges-only")
    assert done.returncode == 0, done.stdout + done.stderr
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page(name, config, where / f"mpl_{name}", object=variant, ranges=ranges,
                     style=plot_style.style_of(document["style"]), document={**document, "page": {**keys, "formats": ["png"]}},
                     data=(curve.with_suffix(".yoda"), variant), sources=[curve.with_suffix(".yoda")],
                     variants=[variant], bands=[[]])
    plot_figures.backend("mpl")._page(held(page), {})
    return where / f"mpl_{name}.png"


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.parametrize("scale, values", [
    ("symlog", [-80.0, -2.0, 3.0, 90.0]),                   # both signs, across the linear part
    ("logit", [0.01, 0.2, 0.7, 0.99]),                      # fractions, near both ends
])
def test_symlog_and_logit_axes_are_drawn_by_both_backends(scratch, backend, scale, values):
    """Round 08 P3.3: axes.y.scale = "symlog" or "logit" draws the page, on its own axis, unlike its linear one; a
    logit axis's ends are inside (0, 1), Paint's, handed to mpl."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    where = scratch / f"{scale}_{backend}"
    where.mkdir()
    linear, shown = (np.asarray(Image.open(scaled_png(where, backend, f"{scale}_{kind}", values,
                                                      {"axes": {"y": {"scale": kind}}})).convert("RGB"), dtype=int)
                     for kind in ("linear", scale))
    assert linear.shape == shown.shape and (np.abs(linear - shown).sum(axis=2) > 30).any()
    if scale == "logit":
        ranges = json.loads((where / "logit_logit.toml.ranges.json").read_text(encoding="utf-8")) if backend == "mpl" \
            else dump(where / "logit_logit.toml")
        assert 0 < ranges["y"][0] < values[0] and values[-1] < ranges["y"][1] < 1 and not ranges["y_tool"]


def test_a_heat_maps_axes_are_linear_or_log(scratch):
    """Round 08 P3.3: a heat map refuses a symlog or logit x or y, in Paint and in the runner's check."""
    config = heat_map(scratch, "heat_symlog")
    document = tomllib.loads(config.read_text(encoding="utf-8"))
    document["style"] = {"axes": {"x": {"scale": "symlog"}}}
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    done = paint(config)
    assert done.returncode == 1 and "symlog" in done.stdout + done.stderr


# ── a curve's fill: Paint and mpl shade the same bins ─────────────────────────────────────────────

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
    Image = pytest.importorskip("PIL.Image")
    rgb = np.asarray(Image.open(png).convert("RGB"), dtype=int)
    left, right, _, bottom = frame_of(rgb)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        column = round(left + (lo + 0.35 * (hi - lo) - x_range[0]) / (x_range[1] - x_range[0]) * (right - left))
        patch = rgb[bottom - 12:bottom - 1, column - 2:column + 3]
        out.append(bool(np.mean(patch[..., 2] - patch[..., 0] > 30) > 0.5))
    return out


@pytest.mark.parametrize("to", ["axis", "zero"])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_paint_and_mpl_fill_the_same_bins_and_a_voided_bin_is_a_gap(scratch, to):
    """A curve with bins 2 and 3 voided (no entries), filled: in both backends bins 1 and 4 are shaded inside the
    frame's bottom edge, and 2 and 3 are not."""
    from runner import plot_figures, plot_style
    edges = (0.0, 1.0, 2.0, 3.0, 4.0)
    curve = v1_curve(scratch, "a", [5.0, 0.0, 0.0, 2.0], entries=[50, 0, 0, 20])
    look = {"colour": "#0000FF", "fill": to, "fill_alpha": 0.5}
    document = {"page": {"name": "filled", "output": str(scratch / "filled"), "auto_range": True, "min_entries": 10,
                         "logy": False, "formats": ["png"]},
                "style": {"output": {"dpi": 100}},
                "curve": [{"file": str(curve), "object": "photo_eic/d01-x01-y01", "raw": "RAW/photo_eic/d01-x01-y01",
                           "label": "a", "style": look}]}
    config = scratch / "filled.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    assert paint(config, "--ranges-only").returncode == 0
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    done = paint(config)
    assert done.returncode == 0, done.stderr
    assert ranges["voided"] == [2, 3]
    paint_shaded = shaded_bins(scratch / "filled.png", edges, ranges["x"])
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page("filled", config, scratch / "mplfilled", object=variant, ranges=ranges,
                     style=plot_style.merge_style(plot_style.base_style(), document["style"]),
                     document={"page": {"logx": False, "logy": False, "ratio": False, "formats": ["png"]}, "curve": document["curve"]},
                     sources=[curve.with_suffix(".yoda")], variants=[variant], bands=[[]])
    plot_figures.backend("mpl")._page(held(page), {})
    mpl_shaded = shaded_bins(scratch / "mplfilled.png", edges, ranges["x"])
    assert paint_shaded == mpl_shaded == [True, False, False, True]


def test_paint_refuses_fill_zero_on_a_log_axis(v1):
    where, (a, _) = v1
    path = where / "logfill.toml"
    path.write_text(tomli_w.dumps({"page": {"name": "v1", "output": str(where / "logfill"), "logy": True},
                                   "style": {"curves": {"fill": "zero"}},
                                   "curve": [{"file": str(a), "object": "photo_eic/d01-x01-y01", "label": "a"}]}), encoding="utf-8")
    done = paint(path)
    assert done.returncode == 1 and 'fill = "zero" needs a linear or symlog y axis' in done.stderr + done.stdout


# ── seven title slots ─────────────────────────────────────────────────────────────────────────

TITLES = {"top_left": "top left", "top_center": "Top centre", "top_right": "top right", "right_up": "right up",
          "right_middle": "middle", "right_bottom": "bottom", "right_ratio": "ratio"}


def titled(scratch, backend: str, curves: list[Path], titles: dict, name: str, *, legend="top-right", ratio=True):
    """A page of two curves (the second the first's ratio), with `titles`, drawn by `backend`: its PNG as an array."""
    import numpy as np
    from runner import plot_figures, plot_style
    Image = pytest.importorskip("PIL.Image")
    sources = [{"file": str(c), "object": "photo_eic/d01-x01-y01", "label": c.stem} for c in curves]
    document = {"page": {"name": name, "output": str(scratch / f"root_{name}"), "ratio": ratio, "logx": False, "logy": False,
                         "formats": ["png"], **({"titles": titles} if titles else {})},
                "style": {"output": {"dpi": 100}, "legend": {"position": legend}}, "curve": sources}
    config = scratch / f"{name}.toml"
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    if backend == "root":
        done = paint(config)
        assert done.returncode == 0, done.stderr
        return np.asarray(Image.open(scratch / f"root_{name}.png").convert("RGB"), dtype=int)
    assert paint(config, "--ranges-only").returncode == 0
    ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
    variant = "/photo_eic/d01-x01-y01"
    page = plot_figures.Page(name, config, scratch / f"mpl_{name}", object=variant, ranges=ranges,
                     style=plot_style.merge_style(plot_style.base_style(), document["style"]),
                     document={"page": {k: v for k, v in document["page"].items() if k in ("ratio", "logx", "logy", "titles", "formats")},
                               "curve": sources},
                     sources=[c.with_suffix(".yoda") for c in curves], variants=[variant] * len(curves), bands=[[]] * len(curves))
    plot_figures.backend("mpl")._page(held(page), {})
    return np.asarray(Image.open(scratch / f"mpl_{name}.png").convert("RGB"), dtype=int)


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


@pytest.mark.parametrize("legend", ["top-right", "out-right"])
@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_all_seven_titles_are_drawn_where_named_and_none_is_cut(scratch, backend, legend):
    """Each slot's ink (the page with all seven against it with that one a space: one layout) is where it is named:
    the top three above the frame, at its left, centre and right; the right four in one column past the frame and an
    out-right legend, turned to read down, hung from the frame's top, at its middle, up from its bottom and at the
    ratio pad's middle. No ink touches the page's edge."""
    import numpy as np
    curves = [v1_curve(scratch, "a", [5.0, 3.0, 4.0, 2.0]), v1_curve(scratch, "b", [4.0, 2.0, 3.0, 1.0])]
    every = titled(scratch, backend, curves, TITLES, "all", legend=legend)
    box = {slot: ink_box(every, titled(scratch, backend, curves, {**TITLES, slot: " "}, slot, legend=legend)) for slot in TITLES}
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
                                                                                    # ("right up": Palatino's, 4 px)
    assert min(b[0] for b in side) > np.flatnonzero(rest[int(top):int(foot)].any(axis=0)).max()   # past all else
    middle = lambda b: 0.5 * (b[2] + b[3])
    assert abs(box["right_up"][2] - top) <= 6 and abs(box["right_bottom"][3] - joint) <= 6
    assert abs(middle(box["right_middle"]) - 0.5 * (top + joint)) <= 6
    assert abs(middle(box["right_ratio"]) - 0.5 * (joint + foot)) <= 6
    ink = np.abs(every - 255).sum(axis=2) > 60
    assert not (ink[0].any() or ink[-1].any() or ink[:, 0].any() or ink[:, -1].any())   # none cut


@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_right_ratio_titles_nothing_on_a_page_without_a_ratio_pad(scratch, backend):
    import numpy as np
    curves = [v1_curve(scratch, "a", [5.0, 3.0, 4.0, 2.0]), v1_curve(scratch, "b", [4.0, 2.0, 3.0, 1.0])]
    plain = titled(scratch, backend, curves, {}, "plain", ratio=False)
    assert np.array_equal(plain, titled(scratch, backend, curves, {"right_ratio": "ratio"}, "lone", ratio=False))


def test_a_heat_map_draws_its_top_titles_and_refuses_a_right_one(scratch):
    """Its corners and its centre above the frame, as a 1D page's; a right slot is where its colour scale is."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    assert paint(heat_map(scratch, "bare")).returncode == 0
    done = paint(heat_map(scratch, "titled", titles={"top_left": "left", "top_center": "centre", "top_right": "right"}))
    assert done.returncode == 0, done.stderr
    bare, drawn = (np.asarray(Image.open(scratch / f"{n}.png").convert("RGB"), dtype=int) for n in ("bare", "titled"))
    assert bare.shape == drawn.shape and not np.array_equal(bare, drawn)
    done = paint(heat_map(scratch, "sided", titles={"right_middle": "no room"}))
    assert done.returncode == 1 and "a heat map has no right titles" in done.stdout + done.stderr
    done = paint(heat_map(scratch, "typo", titles={"top_centre": "x"}))
    assert done.returncode == 1 and "[page.titles].top_centre is not a slot" in done.stdout + done.stderr


def styled_page(where: Path, name: str, curves: list[Path], style: dict, *, data: Path | None = None, **keys) -> Path:
    """small_page with a [style] and, optionally, data."""
    document = {"page": {"name": name, "output": str(where / name), **keys}, "style": style,
                "curve": [{"file": str(c), "object": "photo_eic/d01-x01-y01", "label": c.stem} for c in curves]}
    if data:
        document["data"] = {"file": str(data), "object": "photo_eic/d01-x01-y01", "label": "data"}
    path = where / f"{name}.toml"
    path.write_text(tomli_w.dumps(document), encoding="utf-8")
    return path


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("backend", ["root", "mpl"])
def test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said(scratch, backend):
    """Round 08 P4.1, P4.2: the default palette, `distinct`, by name in base.toml, is resolved by each backend from
    framework/plot/palettes.toml: twelve curves stroke its twelve colours; with a thirteenth the palette is served
    again from its start, and the backend says so."""
    from runner import plot_figures, plot_style
    curves = [v1_curve(scratch, f"c{n:02d}", [4.0 + n, 9.0, 16.0, 9.0]) for n in range(13)]
    stroked, said = {}, {}
    for count in (12, 13):
        name = f"{backend}_{count}"
        config = styled_page(scratch, name, curves[:count], {}, formats=["svg"], ratio=False, logx=False, logy=False)
        document = tomllib.loads(config.read_text(encoding="utf-8"))
        if backend == "root":
            done = paint(config)
            assert done.returncode == 0, done.stderr
            svg, said[count] = scratch / f"{name}.svg", done.stdout + done.stderr
        else:
            assert paint(config, "--ranges-only").returncode == 0
            ranges = json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))
            variant = "/photo_eic/d01-x01-y01"
            page = plot_figures.Page(name, config, scratch / f"mpl_{name}", object=variant, ranges=ranges,
                             style=plot_style.style_of({}), document=document, sources=[c.with_suffix(".yoda") for c in curves[:count]],
                             variants=[variant] * count, bands=[[]] * count)
            lines = []
            assert plot_figures.backend("mpl").draw({"": [held(page)]}, {"formats": ["svg"]}, lines.append) == 0, lines
            svg, said[count] = scratch / f"mpl_{name}.svg", "\n".join(lines)
        text = svg.read_text(encoding="utf-8").replace('stroke="black"', 'stroke="#000000"')     # ROOT's SVG names black
        stroked[count] = {c.lower() for c in re.findall(r'stroke[=:]\s*"?(#[0-9a-fA-F]{6})', text)}
    distinct = {c.lower() for c in plot_style.palettes()["distinct"]}
    assert distinct <= stroked[12] and "served again" not in said[12]
    assert "13 curves take the palette 'distinct', which holds 12: served again from its start" in said[13]


def test_paint_cycles_mkhtmls_line_styles_and_spans_a_curves_bars(scratch):
    """Round 08 P1.4: curves.lines as mkhtml's LineProperties: six curves on a five-colour palette are five solid
    lines and a dashed one, in the first colour; with curves.x_bars a curve's error bar spans its bin."""
    from runner import plot_style
    curve = v1_curve(scratch, "mc", [4.0, 9.0, 16.0, 9.0], errors=[1.0, 1.0, 1.0, 1.0])
    config = styled_page(scratch, "six", [curve] * 6, {"curves": {"palette": "mkhtml", "lines": ["solid", "dashed"], "x_bars": True}},
                         formats=["svg"])
    done = paint(config)
    assert done.returncode == 0, done.stderr
    root = ET.parse(scratch / "six.svg").getroot()
    dashed = {n.get("stroke").lower() for n in root.iter() if n.tag.endswith("path") and n.get("stroke-dasharray")}
    assert dashed == {plot_style.palette_of("mkhtml")[0].lower()}
    frames, lines = svg_lines(scratch / "six.svg")
    left, width = next((float(n.get("x")), float(n.get("width"))) for n in root.iter() if n.tag.endswith("rect")
                       and n.get("stroke") == "black")
    bin_width = width / 4
    halves = [abs(length) for _, _, _, length, _ in lines if abs(abs(length) - bin_width / 2) < 1.0]
    assert halves, "no curve bar spans half a bin either side of its centre"


@pytest.mark.parametrize("shape", [[50.0, 30.0, 20.0, 12.0, 8.0, 5.0], [5.0, 8.0, 12.0, 20.0, 30.0, 50.0],
                                   [20.0, 21.0, 20.0, 19.0, 20.0, 21.0], [5.0, 20.0, 50.0, 50.0, 20.0, 5.0]])
def test_an_auto_legend_is_where_mkhtmls_rule_puts_it(scratch, shape):
    """Round 08 P1.4: legend.position = "auto" is YODA's plotting.utils.legendDefaults over the reference on the
    drawn axes (falling, rising, flat, peaked), handed on in the ranges as one of nine places."""
    pytest.importorskip("yoda")
    import yoda
    import yoda.plotting.utils as putils
    edges = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    curve = v1_curve(scratch, "ref", shape, edges=edges, errors=[0.5] * 6)
    config = styled_page(scratch, "auto", [curve], {"legend": {"position": "auto"}})
    done = paint(config, "--dump-ranges")
    assert done.returncode == 0, done.stderr
    ranges = json.loads(done.stdout)
    ref = yoda.read(str(scratch / "ref.yoda"))["/photo_eic/d01-x01-y01"].mkScatter()
    _, _, anchor, _ = putils.legendDefaults(ref, tuple(ranges["x"]), tuple(ranges["y"]), False, False)
    named = {"upper left": "top-left", "upper center": "top-center", "upper right": "top-right",
             "center left": "middle-left", "center": "center", "center right": "middle-right",
             "lower left": "bottom-left", "lower center": "bottom-center", "lower right": "bottom-right"}
    assert ranges["legend"] == named[anchor]


def test_paints_ratio_is_mpls_on_merged_bins(scratch):
    """Round 08 P1.4: a curve finer than the data is laid on the data's bins by the same weighted mean in Paint
    (--dump-ratio) and mpl (backend.on_bins): each data bin the inverse-relative-variance mean of the two curve bins
    it covers. The numbers agree to 7 digits."""
    pytest.importorskip("yoda")
    import numpy as np
    import yoda
    from runner import plot_figures
    fine = v1_curve(scratch, "fine", [10.0, 14.0, 9.0, 7.0, 5.0, 6.0, 3.0, 2.0],
                    edges=(0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0), errors=[1.0, 3.0, 0.5, 1.0, 0.4, 2.0, 0.3, 0.2])
    data = v1_curve(scratch, "data", [11.0, 8.0, 5.0, 2.4], errors=[1.0, 1.0, 0.5, 0.3])
    config = styled_page(scratch, "merged", [fine], {}, data=data, ratio=True)
    done = paint(config, "--dump-ratio")
    assert done.returncode == 0, done.stderr
    painted = json.loads(done.stdout)
    read = lambda name: yoda.read(str(scratch / f"{name}.yoda"))["/photo_eic/d01-x01-y01"].mkScatter()
    ref = read("data")
    ref_edges = np.append(np.asarray(ref.xMins(), dtype=float), max(ref.xMaxs()))
    y, errs = plot_figures.backend("mpl").on_bins(ref_edges, read("fine"))
    ref_y = np.asarray(ref.yVals(), dtype=float)
    assert np.allclose(painted["ratio"][0], y / ref_y, rtol=1e-7, atol=0)
    assert np.allclose(painted["error"][0], errs[0] / np.abs(ref_y), rtol=1e-7, atol=0)
    assert not np.allclose(painted["ratio"][0][0], 12.0 / 11.0)                 # not the plain mean


def test_a_palatino_pdf_embeds_palatino(scratch):
    """Round 08 P1.4: page.font = "palatino" draws ROOT's serif slots in TeX Gyre Pagella, and the PDF, renamed,
    embeds the machine's Palatino through Ghostscript (ROOT's PDF names only Times)."""
    import shutil
    if not (shutil.which("gs") and shutil.which("pdffonts")):
        pytest.skip("needs gs and pdffonts")
    curve = v1_curve(scratch, "mc", [4.0, 9.0, 16.0, 9.0])
    config = styled_page(scratch, "pal", [curve], {"output": {"font": "palatino"}}, formats=["pdf", "png"],
                         x_label="p_{T} [GeV]")
    done = paint(config)
    assert done.returncode == 0, done.stderr
    if "Pagella is not installed" in done.stderr:
        pytest.skip("TeX Gyre Pagella is not installed")
    fonts = subprocess.run(["pdffonts", str(scratch / "pal.pdf")], capture_output=True, text=True).stdout
    assert "Times" not in fonts and any("Palatino-Roman" in l and " yes " in l for l in fonts.splitlines()), fonts
    assert (scratch / "pal.png").is_file() and not list(scratch.glob("pal.pdf.*"))


def test_a_centred_auto_legend_is_centred_by_what_it_draws(scratch):
    """Round 08 P1.4: a legend `auto` puts at top-center is centred by its drawn width, a TLatex header's commands
    left out: it starts inside the frame, left of its middle (counted whole, it began left of the frame)."""
    curve = v1_curve(scratch, "flat", [20.0, 21.0, 20.0, 19.0, 20.0, 21.0], edges=(0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
                     errors=[0.5] * 6)
    config = styled_page(scratch, "centred", [curve], {"legend": {"position": "auto"}}, formats=["svg"],
                         legend_header="#it{E}_{#it{T}}^{#it{jet}} > 5 GeV, #it{k}_{#it{T}} alg")
    done = paint(config, "--ranges")
    assert done.returncode == 0, done.stderr
    assert json.loads(Path(f"{config}.ranges.json").read_text(encoding="utf-8"))["legend"] == "top-center"
    root = ET.parse(scratch / "centred.svg").getroot()
    left, width = next((float(n.get("x")), float(n.get("width"))) for n in root.iter() if n.tag.endswith("rect")
                       and n.get("stroke") == "black")
    _, lines = svg_lines(scratch / "centred.svg")
    from runner import plot_style
    long = float(plot_style.base_style()["legend"]["symbol"])                  # the "+"'s line, legend.symbol points (the SVG's unit)
    symbol, = [x for _, _, x, length, _ in lines if abs(length - long) < 0.5]
    assert left < symbol < left + 0.5 * width


def test_the_ratio_title_is_at_its_pads_middle(scratch):
    """The ratio pad's y title is centred on the pad, whatever axes.titles_at_ends says of the others: turned to read
    up from its anchor, it starts below the pad's middle (at the pad's top end it would start above it)."""
    mc = v1_curve(scratch, "mc", [9.0, 5.0, 3.0])
    data = v1_curve(scratch, "data", [8.0, 6.0, 3.0])
    config = styled_page(scratch, "ratio", [mc], {"axes": {"titles_at_ends": True}}, data=data, ratio=True,
                         formats=["svg"], ratio_label="Ratio")
    done = paint(config)
    assert done.returncode == 0, done.stderr
    root = ET.parse(scratch / "ratio.svg").getroot()
    frames = sorted({(float(n.get("y")), float(n.get("height"))) for n in root.iter() if n.tag.endswith("rect")
                     and n.get("fill") == "none" and n.get("stroke") == "black"})
    top, height = frames[-1]                                             # the ratio pad, the lower frame
    anchor = next(float(n.get("y")) for n in root.iter() if n.tag.endswith("text") and (n.text or "").strip() == "Ratio")
    assert top + 0.5 * height < anchor < top + height


def test_each_y_title_clears_its_own_pads_tick_labels(scratch):
    """Round 08: axes.title_offset's y 0 (the default) is ROOT's automatic offset, each pad's own. Left of the frame,
    the main pad's title is apart from its 5-digit labels ("30000"; the fixed 1.55 overlapped them), and the ratio
    pad's from its own, shorter labels: in each pad's rows there are blank columns between the title's ink and the labels'."""
    import numpy as np
    Image = pytest.importorskip("PIL.Image")
    mc = v1_curve(scratch, "mc", [30000.0, 5000.0, 300.0])
    data = v1_curve(scratch, "data", [28000.0, 6000.0, 310.0])
    config = styled_page(scratch, "wide", [mc], {"output": {"dpi": 100}}, data=data, ratio=True, formats=["png"],
                         ratio_label="Ratio", y_label="Long title")
    done = paint(config)
    assert done.returncode == 0, done.stderr
    rgb = np.asarray(Image.open(scratch / "wide.png").convert("RGB"), dtype=int)
    top, joint, foot = frame_rows(rgb)[0], frame_rows(rgb)[1], frame_rows(rgb)[-1]
    dark = rgb.sum(axis=2) < 400
    left = int(np.flatnonzero(dark[int(top) + 2:int(joint) - 2].sum(axis=0) > 0.9 * (joint - top - 4))[0])
    for lo, hi in ((top, joint), (joint, foot)):
        columns = np.flatnonzero(dark[int(lo) + 4:int(hi) - 4, :left - 1].any(axis=0))
        runs = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
        assert len(runs) >= 2 and runs[1][0] - runs[0][-1] >= 3, [(r[0], r[-1]) for r in runs]


def test_the_main_pads_lowest_label_gives_way_at_a_joined_ratio(scratch):
    """Round 08: on a log page whose frame starts just under a decade (95), "10²" would stand at the joint, on the
    ratio's top label; it is not drawn. The decades above it are."""
    mc = v1_curve(scratch, "mc", [190.0, 2000.0, 15000.0])
    config = styled_page(scratch, "joint", [mc, v1_curve(scratch, "other", [200.0, 2100.0, 14000.0])], {}, ratio=True,
                         logy=True, y_range=[95.0, 20000.0], formats=["svg"])
    done = paint(config)
    assert done.returncode == 0, done.stderr
    texts = [(n.text or "").strip() for n in ET.parse(scratch / "joint.svg").getroot().iter() if n.tag.endswith("text")]
    assert texts.count("10") == 2                       # 10³ and 10⁴; not 10²


@pytest.mark.parametrize("backend", ["root", "mpl"])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_the_top_titles_are_anchored_to_the_frame_beside_an_outside_legend(scratch, backend):
    """Round 08 P2.3: with an out-right legend, top_right ends at the frame's right edge and top_left starts
    at its left, in both backends (Paint once anchored them past the legend's column). Their ink is compared, to
    6 px at 100 dpi, as the seven titles' are: ROOT's right-aligned text ends a few pixels short of its anchor."""
    curves = [v1_curve(scratch, "a", [5.0, 3.0, 4.0, 2.0]), v1_curve(scratch, "b", [4.0, 2.0, 3.0, 1.0])]
    titles = {"top_left": "top left", "top_right": "top right"}
    every = titled(scratch, backend, curves, titles, "anchored", legend="out-right")
    left, right, *_ = frame_of(every)
    tl = ink_box(every, titled(scratch, backend, curves, {**titles, "top_left": " "}, "no_left", legend="out-right"))
    tr = ink_box(every, titled(scratch, backend, curves, {**titles, "top_right": " "}, "no_right", legend="out-right"))
    assert abs(tl[0] - left) <= 6 and abs(tr[1] - right) <= 6, (left, right, tl, tr)


@pytest.mark.parametrize("values, corner", [([1.0, 1.0, 1.0, 1.0, 8.0, 9.0, 9.0, 9.0], "top-left"),
                                            ([9.0, 9.0, 9.0, 8.0, 1.0, 1.0, 1.0, 1.0], "top-right"),
                                            ([9.0, 9.0, 9.0, 1.0, 1.0, 9.0, 9.0, 9.0], "bottom-right")])
def test_paint_chooses_best_with_the_ranges(scratch, values, corner):
    """Round 08 P2.3: legend.position = "best" is chosen with the ranges (`--dump-ranges`' "legend", which mpl draws):
    the named corner whose legend box covers the fewest points, ties to top-right; curves high on the right leave
    the top left. The last, high at both ends, has a point under both top corners and none under the bottom ones:
    bottom-right."""
    edges = tuple(float(e) for e in range(9))
    config = styled_page(scratch, "best", [v1_curve(scratch, "mc", values, edges=edges)], {"legend": {"position": "best"}},
                         formats=["png"])
    done = paint(config, "--dump-ranges")
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["legend"] == corner
