"""`[ui]` (round 68; design 34, U5): its defaults, machine.toml's over them, and what it refuses."""

from __future__ import annotations

import pytest

from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.ui import settings


def test_its_defaults(monkeypatch):
    monkeypatch.setattr(paths, "machine_settings", dict)
    assert settings.ui() == {"open": "auto", "theme": "light", "density": "normal", "refresh": 1.0}


@pytest.mark.parametrize("given, said", [({"themes": "dark"}, "no 'themes'"), ({"density": "micro"}, "one of compact"),
                                         ({"refresh": 0}, "0.2 or more"), ({"refresh": True}, "0.2 or more")])
def test_what_it_refuses(given, said, monkeypatch):
    monkeypatch.setattr(paths, "machine_settings", lambda: {"ui": given})
    with pytest.raises(HeimdallError, match=said):
        settings.ui()


def test_the_machines_over_them(monkeypatch):
    monkeypatch.setattr(paths, "machine_settings", lambda: {"ui": {"theme": "dark"}})
    assert settings.ui()["theme"] == "dark"
