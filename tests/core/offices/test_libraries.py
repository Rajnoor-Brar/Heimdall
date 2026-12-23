"""The library's shelves (`core.offices.libraries`): what `verify` found is noted against the assignment it found it in."""

from __future__ import annotations

from core.offices import libraries
from core.primitives.paths import records_root
from core.tools import library

from helpers import trees  # noqa: F401  (the fixture)


def test_a_problem_is_noted_against_its_own_assignment_only(trees):  # noqa: F811
    for assignment in ("Good", "Bad"):
        (records_root() / assignment / "library").mkdir(parents=True)
    (records_root() / "Bad" / "library" / "0123456789abcdef").mkdir()      # an entry never completed, in no index
    tally: dict[str, int] = {}
    lines, problems = library.verify(tally=tally)
    assert problems == sum(tally.values()) == 2 and tally["Good"] == 0
    libraries.note(tally)
    found = {shelf.assignment: shelf for shelf in libraries.shelves(sizes=False)}
    assert (found["Good"].problems, found["Bad"].problems) == (0, 2) and found["Good"].verified
