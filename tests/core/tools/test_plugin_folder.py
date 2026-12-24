"""Rivet opens every library of its analysis path and its own for whichever analysis: a tool folder's
`[command] loads` gives it a folder of the Run's with what it uses alone, as it starts, and no identity says so."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.execution import point as pointmod
from core.tools import planning
from core.tools.identity import identity_parts
from core.tools.request import RunRequest
from helpers import trees  # noqa: F401  (a fixture)

pytestmark = pytest.mark.usefixtures("trees", "work_built")
PATH = "RIVET_ANALYSIS_PATH"


def _rivet(config: str, key: str, *sets):
    plan = planning.build_plans(RunRequest(config=config, configuration=key, overrides=tuple(sets)), key).every[0]
    return plan, next(s for s in plan.rendered.values() if s.folder.name == "rivet")


def _given(plan, step) -> str:
    return next(t for t in pointmod.tools_of(plan, [step])).env[PATH]


def test_a_tool_is_given_a_folder_of_what_it_uses_alone(work_built):
    source = work_built / "Rivet"
    other = source / "Rivet_an_other.so"
    other.write_bytes(b"not a library")                # a plugin this point does not use
    try:
        plan, step = _rivet("Demo/jets", "single")
        before = identity_parts(plan)
        given = _given(plan, step)
        folder = Path(given.removesuffix("::"))
        assert given.endswith("::") and folder.parent == plan.folders.record / "run" / "plugins"
        libraries = {p.name for p in folder.iterdir() if p.suffix == ".so"}
        assert libraries == {p.name for p in step.loads} and "Rivet_an_other.so" not in libraries
        assert {p.name for p in folder.iterdir() if p.suffix != ".so"} == {p.name for p in source.iterdir() if p.suffix != ".so"}
        assert all(p.resolve() == (source / p.name).resolve() for p in folder.iterdir())
        assert _given(plan, step) == given and not [p for p in folder.parent.iterdir() if p.name.startswith(".")]
        assert identity_parts(plan) == before and "plugins/" not in str(before)
        assert step.env[PATH] == str(source)           # what the plan and the provenance say of it stays
    finally:
        other.unlink()


def test_rivets_own_analyses_are_looked_for_where_they_are(work_built):
    """One analysis of Rivet's own: its library is in Rivet's install, which `::` would leave out."""
    plan, step = _rivet("Demo/seed_sweep", "spread")
    assert not step.loads and _given(plan, step) == str(work_built / "Rivet")
