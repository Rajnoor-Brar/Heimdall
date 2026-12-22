"""The frame at each width (round 68): one panel when narrow, two, three when wide; and past what the panels need the
frame stands in the middle with its margins empty."""

from __future__ import annotations

import pytest
from test_pages import on, records, rest  # noqa: F401

from core.ui.app import FRAME, FRAME_WIDE
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Picker
from core.ui.widgets.rows import Rows


@pytest.mark.parametrize("width, frame", [(80, 80), (110, 110), (150, 150), (179, FRAME), (180, 180), (260, FRAME_WIDE)])
def test_the_frame_is_capped_and_in_the_middle(records, width, frame):  # noqa: F811
    async def do(app, pilot):
        top, body = app.base("#top").region, app.base("#body").region
        return (top.x, top.right), (body.x, body.right)
    top, body = on(do, size=(width, 46))
    assert top == body and abs((body[1] - body[0]) - frame) <= 1
    assert abs(body[0] - (width - body[1])) <= 1


@pytest.mark.parametrize("width, columns", [(90, 1), (150, 2), (200, 3)])
def test_a_command_page_has_as_many_panels_as_fit(records, width, columns):  # noqa: F811
    async def do(app, pilot):
        app.open_command("rank")
        await rest(app, pilot)
        page = app.base("#p-results")
        page.form.enter("target")
        await rest(app, pilot)
        return [w.region for w in (page.form, page.query_one(Picker), page.query_one(Output)) if w.display and w.region.width], page.classes
    regions, classes = on(do, size=(width, 50))
    assert len({r.x for r in regions}) == columns, (regions, classes)
    assert all(not a.overlaps(b) for n, a in enumerate(regions) for b in regions[n + 1:])


@pytest.mark.parametrize("width", [110, 150, 200, 260])
def test_the_about_is_nowhere_cut(records, width):  # noqa: F811
    async def do(app, pilot):
        cut = []
        for name in ("site", "plot", "rank"):
            app.open_command(name)
            await rest(app, pilot)
            rows = app.base("#p-sites" if name == "site" else "#p-results").query_one(Output).query_one(Rows)
            cut += [y for y in range(rows.size.height) if rows.render_line(y).text.rstrip().endswith("…")]
        return cut
    assert on(do, size=(width, 40)) == []
