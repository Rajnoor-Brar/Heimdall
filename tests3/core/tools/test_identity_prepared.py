"""A prepare step's `.cache/` path hashes as a token (doc:identity): `{prepared}` in its own step's parts,
`{prepared:<tag>}` in another's, so a moved work dir or another checkout keeps every identity."""

from __future__ import annotations

import json

from core.errand import config, quantities, sweep
from core.tools import identity, tools


def planned(name: str, key: str) -> list:
    """Every point's identity and its parts' text, as `heimdall run --plan` makes them."""
    errand = config.load(name)
    conf = errand.pick(key)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = [tools.plan_point(errand, conf, point, master) for point in sweep.points(errand, conf)]
    return [(identity.identity(p), json.dumps(identity.identity_parts(p), sort_keys=True, default=str)) for p in plans]


def test_a_prepared_point_in_two_cache_roots_has_one_identity(scratch, monkeypatch):
    found = {}
    for root in ("one", "two"):
        monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / root / ".cache"))
        found[root] = planned("Demo/sherpa", "single") + planned("Demo/herwig", "export")
    assert found["one"] == found["two"]
    text = "".join(parts for _, parts in found["one"])
    assert str(scratch) not in text and ".cache" not in text
    assert "{prepared}/Results" in text and "{prepared:herwig}/point.run" in text   # the probe lists herwig's
