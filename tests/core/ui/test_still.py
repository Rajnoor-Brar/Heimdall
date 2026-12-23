"""Nothing flickers (round 68): a refresh that brings nothing new, or only other numbers, lays the screen out not once,
takes no widget down, and a list keeps what it shows while the new is read."""

from __future__ import annotations

import shutil
from dataclasses import replace

import pytest
from test_pages import FIXTURES, attempts, on, records, rest  # noqa: F401
from textual.content import Content
from textual.screen import Screen

from core.ui import formatting as fmt
from core.ui.screens.runs import Entry
from core.ui.screens.watch import ForemanCard
from core.ui.widgets.picker import Choice, Picker


@pytest.fixture
def laid(monkeypatch):
    """How often the screen was laid out anew."""
    count, real = [], Screen._refresh_layout
    monkeypatch.setattr(Screen, "_refresh_layout", lambda self, *a, **k: (count.append(1), real(self, *a, **k))[1])
    return count


@pytest.mark.parametrize("text", ["[a", "a[,b]", "x[1]", "[/]", "cut [sho…", "a\\", "[bold]x[/bold]", " [ "])
def test_any_text_goes_into_markup_as_it_is(text):
    assert Content.from_markup(f"[bold]{fmt.esc(text)}[/] end").plain.replace("\u200b", "") == f"{text} end"


@pytest.mark.parametrize("page", ["runs", "watch", "jobs", "run", "results", "records", "library", "sites", "work dir", "machine"])
def test_a_refresh_with_nothing_new_lays_nothing_out(records, laid, page):  # noqa: F811
    async def do(app, pilot):
        if page == "watch":
            await app.watch_page.watch_record(records / "Demo/jets/02_pdf")
        await rest(app, pilot)
        laid.clear()
        for _ in range(5):
            app.tick()
            app.look()
            await rest(app, pilot)
        return len(laid)
    assert on(do, page=page) == 0


def test_other_numbers_lay_nothing_out(records, laid):  # noqa: F811
    async def do(app, pilot):
        page = app.watch_page
        await page.watch_record(records / "Demo/jets/02_pdf")
        await rest(app, pilot)
        laid.clear()
        seen = [app.export_screenshot()]
        for _ in range(2):
            page.now = replace(page.now, elapsed_s=page.now.elapsed_s + 1)
            page.draw_head()
            await page.draw_foremen()
            await rest(app, pilot)
            seen.append(app.export_screenshot())
        return len(laid), len({"".join(shot.split("elapsed")[1:])[:60] for shot in seen})
    assert on(do, page="watch") == (0, 3)                # drawn each time, and never laid out


def test_a_new_run_leaves_the_others_entries_in_place(records):  # noqa: F811
    async def do(app, pilot):
        before = {e.facts.entry.aer: e for e in app.query(Entry)}
        shutil.copytree(FIXTURES / "finished", records / "Demo/jets/09_new")
        attempts(records / "Demo/jets/09_new", verdict="done", points={"complete": 3, "failed": 0})
        app.look()
        await rest(app, pilot)
        after = {e.facts.entry.aer: e for e in app.query(Entry)}
        firsts = [len(app.base(f"#{card}").query(".entry.first")) for card in ("current", "past")]
        return [after[a] is e for a, e in before.items()], set(after) - set(before), firsts
    kept, came, firsts = on(do, page="runs")
    assert all(kept) and came == {"Demo/jets/09_new"} and firsts == [1, 1]


def test_one_run_is_open_when_another_was_chosen_elsewhere(records):  # noqa: F811
    async def do(app, pilot):
        page = app.base("#p-runs")
        other = next(e for e in app.query(Entry) if not e.is_open)
        page.chosen = other.facts.entry.record           # as a launch or a button does
        app.look()
        await rest(app, pilot)
        return [e.facts.entry.record for e in app.query(Entry) if e.is_open] == [page.chosen]
    assert on(do, page="runs")


def test_a_foreman_that_joins_leaves_the_others_as_they_are(records):  # noqa: F811
    async def do(app, pilot):
        page = app.watch_page
        await page.watch_record(records / "Demo/jets/02_pdf")
        await rest(app, pilot)
        first = page.query_one(ForemanCard)
        first.is_open = True
        one = page.now.foremen[0]
        page.now = replace(page.now, foremen=(*page.now.foremen, replace(one, foreman="f99")))
        await page.draw_foremen()
        cards = list(page.query(ForemanCard))
        return cards[0] is first, first.is_open, len(cards)
    same, still_open, n = on(do, page="watch")
    assert same and still_open and n >= 2


def test_a_worker_between_two_tasks_keeps_its_place(records, monkeypatch):  # noqa: F811
    from core.ui.screens import watch
    async def do(app, pilot):
        page = app.watch_page
        await page.watch_record(records / "Demo/jets/02_pdf")
        await rest(app, pilot)
        card = next(c for c in page.query(ForemanCard) if any(w.task for w in c.now.workers))
        card.is_open = True
        _, *drawn = card.drawn_as
        card.draw(card.now, *drawn)
        height, f = len(card.lines), card.now
        idle = replace(f, workers=tuple(replace(w, task="", point="", tools=(), progress=None) for w in f.workers))
        card.draw(idle, *drawn)
        held, said = len(card.lines), card.text()
        monkeypatch.setattr(watch, "HOLD", 0.0)
        card.draw(idle, *drawn)
        return height, held, "next task" in said, "idle" in card.text()
    height, held, waits, idle = on(do, page="watch")
    assert held == height and waits and idle


def test_a_list_keeps_what_it_shows_until_the_new_is_read(records):  # noqa: F811
    async def do(app, pilot):
        app.open_command("rank")
        await rest(app, pilot)
        picker = app.base("#p-results").query_one(Picker)
        picker.show("Pick a file", [Choice("a.yoda"), Choice("b.yoda")])
        picker.wait()
        took, form = [], app.base("#p-results").form
        form.fill = took.append
        picker.rows.post_message(picker.rows.Chosen(picker.rows))
        await rest(app, pilot)
        early, text = list(took), picker.rows.text()
        picker.show("Pick a file", [Choice("c.yoda")])
        picker.rows.post_message(picker.rows.Chosen(picker.rows))
        await rest(app, pilot)
        return text, early, took
    text, early, took = on(do)
    assert "a.yoda" in text and early == [] and len(took) == 1
