"""The Jobs page and the Library page: what they list, and that what changes something is shown, then asked."""

from __future__ import annotations

import json
import os
import shutil

import pytest

from core.offices import jobs, libraries
from core.primitives import processes
from core.ui import child as childmod
from core.ui.chrome import AskScreen
from core.ui.widgets.output import Output
from core.ui.widgets.rows import Rows
from test_pages import on, records, rest  # noqa: F401  (pytest fixture)


@pytest.fixture
def folder(tmp_path, monkeypatch):
    home = tmp_path / "jobs"
    for n, end in ((1, {"code": 0, "verdict": "done", "at": 30.0}), (2, None)):
        made = home / f"draw-{n}"
        made.mkdir(parents=True)
        (made / "job.json").write_text(json.dumps({"argv": ["draw", f"Demo/e{n}"], "begun": float(n), "host": os.uname().nodename, "pid": os.getpid(),
                                                   "started": processes.started(os.getpid())}), encoding="utf-8")
        (made / "output.log").write_text(f"said by {n}\n", encoding="utf-8")
        if end:
            (made / "end.json").write_text(json.dumps(end), encoding="utf-8")
    monkeypatch.setattr(jobs, "root", lambda work=None: home)
    monkeypatch.setattr(jobs.socket, "gethostname", lambda: os.uname().nodename)
    return home


def test_the_jobs_are_listed_and_the_chosen_ones_output_is_read(records, folder):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-jobs")
        rows = page.query_one(".list", Rows)
        first = page.chosen, list(page.said), rows.text()
        await pilot.press("up")
        await rest(app, pilot)
        return first, (page.chosen, list(page.said))
    first, second = on(do, page="jobs")
    assert first[:2] == ("draw-2", ["said by 2"]) and "RUNNING" in first[2] and "DONE" in first[2] and "heimdall draw Demo/e1" in first[2]
    assert second == ("draw-1", ["said by 1"])
    assert first[2].index("draw-1") < first[2].index("draw-2")            # the newest last (V767)


@pytest.mark.parametrize("size", [(150, 46), (80, 24)])
def test_the_newest_of_many_jobs_is_in_view(records, folder, size):  # noqa: F811
    for n in range(3, 25):
        shutil.copytree(folder / "draw-1", folder / f"draw-{n}")
        made = folder / f"draw-{n}" / "job.json"
        made.write_text(json.dumps({**json.loads(made.read_text(encoding="utf-8")), "begun": float(n)}), encoding="utf-8")

    async def do(app, pilot):
        page = app.base("#p-jobs")
        box, rows, card = page.query_one("#job-list VerticalScroll"), page.query_one(".list", Rows), page.query_one("#job-list")
        return page.chosen, rows.items[-1], box.is_vertical_scroll_end, box.max_scroll_y, box.region.bottom <= card.region.bottom - 1
    chosen, last, at_end, more, whole = on(do, page="jobs", size=size)
    assert chosen == last == "draw-24" and at_end and more > 0 and whole


def test_a_job_is_stopped_only_once_asked_and_answered(records, folder, monkeypatch):  # noqa: F811
    stopped = []
    monkeypatch.setattr(jobs.Job, "stop", lambda self, kill=False: stopped.append(self.name))
    async def do(app, pilot):
        await pilot.press("s")
        await pilot.pause()
        assert isinstance(app.screen, AskScreen) and stopped == []
        await pilot.press("enter")                     # on the safe answer: a second enter changes nothing
        await rest(app, pilot)
        assert stopped == [] and not isinstance(app.screen, AskScreen)
        await pilot.press("s", "tab", "enter")
        await rest(app, pilot)
    on(do, page="jobs")
    assert stopped == ["draw-2"]


def test_a_page_opens_on_the_job_it_is_given(records, folder):  # noqa: F811
    async def do(app, pilot):
        return app.base("#p-jobs").chosen
    assert on(do, page="jobs", job="draw-1") == "draw-1"


ROW = {"assignment": "Demo", "entry": "0123456789abcdef", "coordinates": {"pdf": "A"}, "events": 2000, "seed": 7, "complete": True,
       "made_by": "Demo/jets/01_pdf", "linked_by": []}


@pytest.fixture
def shelves(monkeypatch):
    monkeypatch.setattr(libraries, "shelves", lambda sizes=True, scope="": [
        libraries.Shelf("Demo", 1, 1, 1, 1000 if sizes else None, None), libraries.Shelf("Other", 0, 0, 0, 0 if sizes else None, None)])
    monkeypatch.setattr("core.ui.screens.library.library.list_rows", lambda scope="": [ROW] if scope == "Demo" else [])


def test_the_library_is_its_assignments_and_the_chosen_ones_points(records, shelves):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-library")
        first = page.query_one("#shelves Rows", Rows).text(), page.query_one("#points-of Rows", Rows).text()
        await pilot.press("down")
        await rest(app, pilot)
        return *first, page.chosen, page.query_one("#points-of Rows", Rows).text()
    table, points, chosen, none = on(do, page="library")
    assert "1.0 kB" in table and "never here" in table
    assert "pdf=A" in points and "no Run links it" in points
    assert (chosen, none) == ("Other", "none")


def test_what_changes_the_library_is_said_first_then_asked(records, shelves, monkeypatch):  # noqa: F811
    ran = []

    class Said(childmod.Child):
        async def run(self, on_line, columns=100, env=None):
            ran.append(self.argv)
            self.code = 0
            return 0
    monkeypatch.setattr("core.ui.widgets.output.child", lambda argv, work: Said(argv, work))
    async def do(app, pilot):
        await pilot.press("p")
        await rest(app, pilot)
        output = app.base("#p-library").query_one(Output)
        said = list(ran), [label for label, _ in output.said.answers], output.display
        output.start(output.said.answers[0][1])
        await rest(app, pilot)
        await pilot.press("escape")
        await pilot.pause()
        return said, output.display
    (first, answers, shown), after = on(do, page="library")
    assert first == [["library", "prune", "Demo"]] and answers == ["Do it", "Adopt's duplicates too"] and shown
    assert ran[-1] == ["library", "prune", "Demo", "--yes"] and not after


@pytest.mark.parametrize("line, page, text", [
    (["show", "Demo/jets"], "records", "heimdall show Demo/jets"), (["draw", "Demo/jets"], "results", "heimdall draw Demo/jets"),
    (["run", "Demo/jets", "--plan"], "run", "heimdall run Demo/jets --plan")])
def test_the_app_opens_with_a_commands_form_filled_in(records, monkeypatch, line, page, text):  # noqa: F811
    ran = []
    monkeypatch.setattr("core.ui.screens.command.Form.run_it", lambda self, key: ran.append(key))
    async def do(app, pilot):
        front = app.base(f"#p-{app.page}")
        return app.page, front.form.text
    assert on(do, page=page, command=line) == (page, text)
    assert ran == (["run"] if line[0] == "show" else [])              # one that only tells is run; no other
