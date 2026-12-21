"""Blank lines from the Line API table must survive Textual's NO_COLOR filter."""

import asyncio

import pytest
from textual.app import App, ComposeResult
from textual.color import Color
from textual.filter import Monochrome

from core.ui.widgets.line_table import Column, LineTable


@pytest.mark.parametrize("rows", [[], [("point",)]])
def test_blank_table_lines_render_with_no_color(monkeypatch, rows):
    monkeypatch.setenv("NO_COLOR", "1")

    class TableApp(App):
        def compose(self) -> ComposeResult:
            yield LineTable([Column("Point", 10)])

    async def go():
        app = TableApp()
        async with app.run_test(size=(20, 5)) as pilot:
            table = app.query_one(LineTable)
            table.set_rows(rows)
            await pilot.pause()
            strip = table.render_line(4).apply_filter(Monochrome(), Color(0, 0, 0))
            assert strip.text == " " * 20
    asyncio.run(go())
