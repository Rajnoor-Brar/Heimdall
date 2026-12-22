"""points.json's constants (V200): the configuration's serial named when it has one. A point's attempts, their
causes and what their tools reported are the staff's (design 31 · 03): logs/attempts.jsonl, read by core/watcher."""

from __future__ import annotations

import pytest

from core.tools import record
from core.tools import planning as session_plan
from core.tools.request import RunRequest


@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


def test_points_json_names_the_configurations_serial_when_it_has_one(trees):
    p = session_plan.build_plans(RunRequest(config="Demo/jets"), "single")
    p.configuration.serial = 5
    assert record.points_manifest(p.every, p.errand, p.configuration)["serial"] == 5
    p.configuration.serial = None
    assert "serial" not in record.points_manifest(p.every, p.errand, p.configuration)
