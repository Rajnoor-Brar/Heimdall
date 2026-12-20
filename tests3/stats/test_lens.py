"""stats/lens.py and stats/reference.py (round 42 P1.3, S-3): a lens from [plot] and [stats], named lenses, its key;
each reference kind resolved, a selector matching two points refused naming both."""

from __future__ import annotations

import pytest

from painter.engine.series import Series
from core.primitives.errors import HeimdallError
from stats import reference
from stats.lens import Lens


def test_the_drawn_lens_is_plots_curve_keys_with_stats_over_them():
    plot = {"curves": {"normalise": "area", "void_empty": True, "min_entries": 3},
            "axes": {"auto_range": True, "range_pad": 2}}
    drawn = Lens.of({}, plot)
    assert (drawn.name, drawn.normalise, drawn.void_empty, drawn.min_entries, drawn.window, drawn.pad) == \
           ("drawn", "area", True, 3, "reference", 2)
    over = Lens.of({"normalise": "data", "auto_range": False, "min_entries": 0}, plot)
    assert (over.normalise, over.window, over.min_entries) == ("data", "full", 0)
    assert Lens.of({}, {}).window == "reference" and Lens.of({}, {}).normalise is False


def test_an_unset_key_is_its_schema_default_as_a_page_draws_it():
    """auto_range unset is true (the schema's default): the drawn lens's window is the reference's, as the page's span."""
    import tomllib
    from core.primitives.paths import heimdall_root
    from stats.lens import PLOT_DEFAULTS, PLOT_KEYS
    schema = tomllib.loads((heimdall_root() / "framework3" / "schemas" / "run.toml").read_text(encoding="utf-8"))
    assert {key: schema[table][name]["default"] for key, (table, name) in PLOT_KEYS.items()} == PLOT_DEFAULTS
    assert Lens.of({}, {"axes": {"auto_range": False}}).window == "full"


def test_todays_stats_normalise_gives_todays_behaviour():
    """[stats] normalise = "area" (V168): the lens compares shapes alone, whatever [plot] draws."""
    assert Lens.of({"normalise": "area"}, {"curves": {"normalise": False}}).normalise == "area"


def test_a_named_lens_lays_its_table_over_the_drawn_one():
    stats = {"lens": "shape", "lenses": {"shape": {"normalise": "area", "window": [1.0, 5.0], "rebin": "nested",
                                                   "fallback": {"generator": "py8"}}}}
    shape = Lens.of(stats, {"curves": {"void_empty": True}})
    assert (shape.name, shape.normalise, shape.window, shape.rebin, shape.void_empty, shape.fallback) == \
           ("shape", "area", (1.0, 5.0), "nested", True, (("generator", "py8"),))
    assert Lens.of(stats, {}, name="drawn").name == "drawn"


@pytest.mark.parametrize("table, words", [
    ({"normalize": "area"}, "no key 'normalize'"),
    ({"window": [5.0, 1.0]}, "is not [lo, hi]"),
    ({"window": "page"}, "window = 'page'"),
    ({"rebin": "linear"}, "rebin = 'linear'"),
    ({"reference": "curves"}, "reference = 'curves'"),
    ({"centres": "left"}, "centres = 'left'")])
def test_a_wrong_lens_is_refused_naming_its_key(table, words):
    with pytest.raises(HeimdallError, match=words.replace("[", r"\[").replace("]", r"\]")):
        Lens.of({"lens": "l", "lenses": {"l": table}}, {})


def test_an_unknown_lens_is_refused_with_the_names():
    with pytest.raises(HeimdallError, match="no lens 'shap'") as raised:
        Lens.of({"lens": "shap", "lenses": {"shape": {}}}, {})
    assert "shape" in str(raised.value.hint)


def test_the_key_is_what_the_lens_does_not_its_name():
    a = Lens.of({"lens": "a", "lenses": {"a": {"normalise": "area"}}}, {})
    b = Lens.of({"lens": "b", "lenses": {"b": {"normalise": "area"}}}, {})
    assert a.key == b.key and a.key != Lens.of({}, {}).key and len(a.key) == 64


def test_centres_is_read_into_the_lens():
    """E6: tilt and log_ratio_roughness take `centres_mode`; [stats] centres reaches them through the lens."""
    assert Lens.of({"centres": "barycentre"}, {}).centres == "barycentre"


# ── references ──────────────────────────────────────────────────────────────────────────────────

POINTS = {"py8_a": {"generator": "py8", "pdf": "A"}, "py8_b": {"generator": "py8", "pdf": "B"},
          "hw7_a": {"generator": "hw7", "pdf": "A"}}


def flat(value: float, data: bool = False) -> Series:
    return Series([0.0, 1.0], [1.0, 2.0], [value, value], [0.1, 0.1], [0.1, 0.1], [0.1, 0.1], data=data)


def resolved(lens: Lens, mapped: dict):
    return reference.resolve(lens, "d01-x01-y01", data=lambda o: mapped.get(o), points=POINTS,
                             read=lambda file, path: flat(5.0, data=True), curve=lambda p, o: flat(len(p)), set_name="all")


def test_data_where_the_map_has_it():
    got = resolved(Lens(), {"d01-x01-y01": ("/d/ATLAS.yoda", "/REF/ATLAS/d01-x01-y01")})
    assert (got.kind, got.identity) == ("data", "data:/d/ATLAS.yoda#/REF/ATLAS/d01-x01-y01")
    assert got.sha256 == reference.bins_sha(flat(5.0)) and not got.set_level


def test_a_point_by_its_selector_and_the_fallback_where_there_is_no_data():
    assert resolved(Lens(reference="point:hw7_a"), {}).identity == "point:hw7_a"
    assert resolved(Lens(reference="point:generator=py8,pdf=B"), {}).identity == "point:py8_b"
    fallback = resolved(Lens(fallback=(("generator", "hw7"),)), {})
    assert (fallback.identity, fallback.via) == ("point:hw7_a", "fallback")


def test_no_data_and_no_fallback_is_the_sets_ensemble_and_none_is_none():
    ensemble = resolved(Lens(), {})
    assert (ensemble.identity, ensemble.set_level, ensemble.series) == ("ensemble:all", True, None)
    assert resolved(Lens(reference="none"), {}).kind == "none"


def test_a_selector_matching_two_points_or_none_is_refused_naming_them():
    with pytest.raises(HeimdallError, match="matches 2 point") as two:
        resolved(Lens(fallback=(("generator", "py8"),)), {})
    assert "py8_a, py8_b" in str(two.value)
    with pytest.raises(HeimdallError, match="matches 0 point"):
        resolved(Lens(reference="point:sherpa*"), {})


def test_a_reference_is_shown_by_a_short_name_and_kept_whole_in_the_tables():
    """Round 42 P3.4: a figure's "against …" and a report's read the data by its file's name, a point by its own, the
    ensemble by its set; a page's label as it is."""
    assert reference.shown("data:/a/b/ZEUS_2010.yoda.gz#/REF/ZEUS/d01-x01-y01") == "data (ZEUS_2010.yoda.gz)"
    assert reference.shown("point:py8_a") == "py8_a"
    assert reference.shown("ensemble:all") == "the ensemble of all" and reference.shown("ensemble") == "the ensemble"
    assert reference.shown("MSTW 2008 LO") == "MSTW 2008 LO" and reference.shown("") == ""
