"""What the app says of a command (round 68): every command on a page has its words, a line to start from is one the
real parser takes, and the guide's page named is there."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from core.cli import parse as cli_parse
from core.cli.app import commands_of
from core.ui import about, commands

GUIDE = Path(__file__).resolve().parents[3] / "docs" / "stable" / "guide"
CHOSEN = {"run": "Demo/jets/01_a", "errand": "Demo/jets", "assignment": "Demo", "site": "lab"}
ON_A_PAGE = [name for names in commands.PAGES.values() for name in names]


@pytest.fixture(scope="module")
def known():
    return commands_of(cli_parse.parser())


def test_every_command_on_a_page_has_its_words_and_no_other():
    assert sorted(about.known()) == sorted(ON_A_PAGE)
    for name, of in about.known().items():
        assert set(of) <= {"does", "use", "touches", "try", "guide"} and of["does"] in about.DOES and of["use"], name
        assert "touches" in of or name in ("context",), name
        assert "guide" not in of or (GUIDE / of["guide"]).is_file(), of["guide"]


@pytest.mark.parametrize("name", ON_A_PAGE)
def test_a_line_to_start_from_is_one_the_parser_takes(known, name):
    found = about.starts(known[name], CHOSEN)
    assert len(found) == len(about.known()[name].get("try", []))
    for text, _ in found:
        line = commands.parse(known[name], text)
        assert not line.unknown, text
        if not text.startswith("heimdall u-rec diff"):                       # waits for the other Run
            assert cli_parse.parse(line.argv()) is not None
        assert commands.compose(line) == shlex.join(shlex.split(text))


def test_a_line_about_what_is_not_chosen_is_not_offered(known):
    assert about.starts(known["plot"], {}) == []
    assert [text for text, _ in about.starts(known["check"], CHOSEN)] == ["heimdall utils check Demo/jets"]


@pytest.mark.parametrize("width", [40, 72])
def test_the_about_names_every_argument_and_fits(known, width):
    for name in ON_A_PAGE:
        said = [re.sub(r"(?<!\\\\)\\[/?[^\\]]*\\]", "", text) for text, _ in about.lines(known[name], width, CHOSEN)]
        for arg in (*known[name].positionals, *known[name].options):
            assert any((arg.flag or arg.tag.lower()) in row for row in said), (name, arg.dest)
