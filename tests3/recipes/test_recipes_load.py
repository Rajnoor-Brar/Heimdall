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


#: The sets Heimdall reads itself, and who reads them: pdf_sets must hold each, whatever else it holds.
READ_HERE = {"CT14lo": "Pythia8's and pdfsets' checks", "CT10": "Whizard's configure", "cteq6l1": "Whizard's configure",
             "CT14nlo": "the stack tests", "CT18NLO": "the generator and report tests",
             "PDF4LHC21_40": "the Demo fixtures"}


def test_the_pdf_sets_hold_what_heimdall_reads():
    sets = tomllib.loads((REPO / "recipes" / "config" / "settings.toml").read_text(encoding="utf-8"))["pdf_sets"]
    missing = {name: why for name, why in READ_HERE.items() if name not in sets}
    assert not missing, f"pdf_sets lacks {missing}"
    pdfsets = (REPO / "recipes" / "packages" / "pdfsets" / "recipe.toml").read_text(encoding="utf-8")   # its check
    assert re.search(r"mkPDF\('CT14lo'", pdfsets)                 # the check this list keeps working
