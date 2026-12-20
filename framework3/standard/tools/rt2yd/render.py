"""rt2yd's own code (round 51 P4.2, R6): its identity hashes the converter, core/primitives/formats.py (today's
framework/runner/formats.py byte for byte; runner/formats.py is its alias, round 65 P10d4), so a converter change
reruns its points and nothing else's (the script itself is hashed as its executable)."""

from __future__ import annotations

import hashlib
from pathlib import Path

CONVERTER = Path(__file__).resolve().parents[3] / "core" / "primitives" / "formats.py"


def options(extra: dict, targeted: dict, context: dict) -> dict:
    """No option renders: only the converter's sha256 joins the identity."""
    return {"identity": {"converter_sha256": hashlib.sha256(CONVERTER.read_bytes()).hexdigest()}}
