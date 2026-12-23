"""The frame at each size (round 68): a page is one column, its panels one over the other; past what they need the frame
stands in the middle with its margins empty; and a low window shows them one at a time."""

from __future__ import annotations

import pytest
from test_pages import on, records, rest  # noqa: F401

from core.ui.formatting import FRAME
from core.ui.widgets.output import Output
from core.ui.widgets.picker import Picker
from core.ui.widgets.rows import Rows


@pytest.mark.parametrize("width, frame", [(80, 80), (110, 110), (150, 150), (152, FRAME), (180, FRAME), (260, FRAME)])
def test_the_frame_is_capped_and_in_the_middle(records, width, frame):  # noqa: F811
    async def do(app, pilot):
        top, body = app.base("#top").region, app.base("#body").region
        return (top.x, top.right), (body.x, body.right)
    top, body = on(do, size=(width, 46))
    assert top == body and abs((body[1] - body[0]) - frame) <= 1
    assert abs(body[0] - (width - body[1])) <= 1


@pytest.mark.parametrize("width", [90, 150, 240])
def test_a_command_pages_panels_stand_one_over_the_other(records, width):  # noqa: F811
    async def do(app, pilot):
        app.open_command("rank")
        await rest(app, pilot)
        page = app.base("#p-results")
        page.form.enter("target")
        await rest(app, pilot)
        return [w.region for w in (page.form, page.query_one(Picker), page.query_one(Output)) if w.display and w.region.width], page.classes
    regions, classes = on(do, size=(width, 50))
    assert len(regions) == 3 and len({(r.x, r.width) for r in regions if r.y != regions[1].y}) <= 2, (regions, classes)
    assert [r.y for r in regions] == sorted({r.y for r in regions})
    assert all(not a.overlaps(b) for n, a in enumerate(regions) for b in regions[n + 1:])


@pytest.mark.parametrize("width", [110, 150, 200, 260])
def test_the_about_is_nowhere_cut(records, width):  # noqa: F811
    async def do(app, pilot):
        cut = []
        for name in ("site", "draw", "rank"):
            app.open_command(name)
            await rest(app, pilot)
            rows = app.base("#p-sites" if name == "site" else "#p-results").query_one(Output).query_one(Rows)
            cut += [y for y in range(rows.size.height) if rows.render_line(y).text.rstrip().endswith("…")]
        return cut
    assert on(do, size=(width, 40)) == []


@pytest.mark.parametrize("width", [80, 150, 240])
def test_current_stands_over_past(records, width):  # noqa: F811
    async def do(app, pilot):
        return app.base("#current").region, app.base("#past").region
    current, past = on(do, page="runs", size=(width, 50))
    assert (current.x, current.width) == (past.x, past.width) and current.bottom <= past.y


@pytest.mark.parametrize("size", [(110, 30), (130, 46), (240, 55)])
def test_the_run_pages_lists_stand_beside_each_other_under_the_form(records, size):  # noqa: F811
    async def do(app, pilot):
        return [app.base(q).region for q in ("#p-run Form", "#errands", "#configurations", "#options")]
    form, *lists = on(do, size=size)
    assert len({(r.y, r.height) for r in lists}) == 1 and form.bottom <= lists[0].y
    assert all(a.right <= b.x and a.width >= 30 for a, b in zip(lists, lists[1:]))
