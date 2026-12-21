"""`heimdall run … --plan` (round 63 P9c; I-274): today's `print_plan`, copied into `core/ui/printers/plan.py`, with
`test_sweeps.py`'s case that calls it copied here; and the workers line (P0d)."""

from __future__ import annotations

import pytest

from core.tools import tools_argv
from core.ui.printers.plan import print_plan
from helpers import plans_of


def test_the_consumer_table_of_energy_pdf(capsys):
    errand, conf, _, plans = plans_of("Demo/jets", "energy_pdf")
    for p in plans:
        tools_argv.finalise(p, p.seed)
    print_plan(errand, conf, plans[:1])
    text = capsys.readouterr().out
    assert "energies     = 5x41           → pythia:['Beams:eA', 'Beams:eB']" in text
    assert "pdf          = MSTW08lo       → pythia:PDF:pSet" in text
    assert "lepton       = ep             → pythia:Beams:idB" in text


@pytest.mark.usefixtures("work_built")
def test_plan_prints_the_workers_and_launches_nothing(capsys):
    from core.cli.__main__ import main
    from core.primitives import paths
    paths.forget_work()
    before = set(paths.records_root().rglob("work.db"))          # other tests' Runs share the session's records
    assert main(["run", "Demo/jets", "single", "--plan"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("run ") and ("workers: " in text or "cores: " in text)
    assert "\nplot: " in text and "page(s) per object in totality" in text      # today's plot line (round 64)
    assert set(paths.records_root().rglob("work.db")) == before
