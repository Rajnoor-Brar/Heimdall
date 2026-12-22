"""Paint's frozen answers (tests/golden/paint/, README there): read for the engine's tests."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "tests" / "golden" / "paint"


def answers() -> dict[str, dict]:
    """Every golden by its page's name."""
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(GOLDEN.glob("*.json"))}


def file_of(name: str) -> Path:
    """A golden's input: `repo:<path>` under the repository, else beside the goldens."""
    return REPO / name[5:] if name.startswith("repo:") else GOLDEN / name


def array(values) -> np.ndarray:
    """A golden's list, null read as NaN."""
    return np.array([math.nan if v is None else v for v in values], dtype=float)


def same(got, want, rel: float = 0.0) -> bool:
    """Equal arrays, NaN for NaN; `rel`: a relative tolerance (0: exactly)."""
    got, want = np.asarray(got, dtype=float), array(want) if isinstance(want, list) else np.asarray(want, dtype=float)
    if got.shape != want.shape:
        return False
    nan = np.isnan(got) | np.isnan(want)
    if not np.array_equal(np.isnan(got), np.isnan(want)):
        return False
    if rel == 0.0:
        return bool(np.array_equal(got[~nan], want[~nan]))
    return bool(np.allclose(got[~nan], want[~nan], rtol=rel, atol=0.0))


def page_of(golden: dict):
    """A golden's page as the engine takes it: its document's settings, its curves and data by YODA, its style."""
    from types import SimpleNamespace
    yo = golden["yoda"]
    curve = lambda c: {"yoda": str(file_of(c["yoda"])), "path": c["path"], "raw": c.get("raw"), "label": c.get("label", ""),
                       "band": [{"yoda": str(file_of(m["yoda"])), "path": m["path"]} for m in c.get("band", [])]}
    document = {"page": golden["document"]["page"], "curve": [curve(c) for c in yo["curves"]]}
    if yo.get("data"):
        document["data"] = {"yoda": str(file_of(yo["data"]["yoda"])), "path": yo["data"]["path"],
                            "label": yo["data"].get("label", "data")}
    return SimpleNamespace(name=yo["name"], document=document, style=golden.get("style") or {})
