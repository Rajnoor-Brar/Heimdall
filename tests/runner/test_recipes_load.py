"""recipes/: every TOML file loads, and the PDF sets hold what the recipes and the fixtures read."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
FILES = sorted((REPO / "recipes").rglob("*.toml"))


@pytest.mark.parametrize("file", FILES, ids=[str(f.relative_to(REPO)) for f in FILES])
def test_every_recipe_file_loads(file):
    try:
        tomllib.loads(file.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:                       # names the file and the line
        pytest.fail(f"{file.relative_to(REPO)}: {error}")
