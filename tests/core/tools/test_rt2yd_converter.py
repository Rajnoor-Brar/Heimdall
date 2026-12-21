"""Round 65 P10d4 (L1 a, F3): rt2yd's identity holds its converter's sha256, and the converter's bytes stay today's
`framework/runner/formats.py`: the moved plugin hashes `core/primitives/formats.py`, never the `runner/formats.py`
alias, so no rt2yd point reruns at the switch."""

from __future__ import annotations

from core.primitives import paths, plugins

#: sha256 of framework/runner/formats.py at round 65's pickup: every rt2yd identity holds it.
TODAYS = "a17919232ce16224371535f8ecded249d05ec15c33004a9daa404da395c1d864"


def test_the_moved_rt2yd_hashes_todays_converter():
    render = plugins.load(paths.shipped_tools() / "rt2yd" / "render.py", "render")
    assert render.CONVERTER == paths.tree() / "core" / "primitives" / "formats.py"
    assert render.options({}, {}, {}) == {"identity": {"converter_sha256": TODAYS}}
