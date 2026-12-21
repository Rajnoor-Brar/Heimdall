"""UI snapshots have a fixed color mode; monochrome regressions opt in explicitly."""

import pytest


@pytest.fixture(autouse=True)
def color_mode(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
