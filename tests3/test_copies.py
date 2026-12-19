"""Each copy in framework3/COPIED.toml still matches its source (round 61 P0d, F2): a fix merged into a copied file
from `main` is ported to its copy, never lost."""

import subprocess
import tomllib

from conftest import REPO

COPIED = REPO / "framework3" / "COPIED.toml"


def _copies() -> list[dict]:
    return tomllib.loads(COPIED.read_text(encoding="utf-8")).get("copy", [])


def _blobs(paths: list[str]) -> dict[str, str]:
    """Each path's blob as the working tree holds it (`git hash-object`), so an uncommitted edit counts too."""
    if not paths:
        return {}
    done = subprocess.run(["git", "hash-object", "--", *paths], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", check=True)
    return dict(zip(paths, done.stdout.split()))


def test_each_entry_names_from_to_and_blob():
    for entry in _copies():
        assert {"from", "to", "blob"} <= set(entry) <= {"from", "to", "blob", "edited", "split"}, entry
        assert all(entry.get(k, True) is True for k in ("edited", "split")), entry
        assert entry["to"].startswith(("framework3/", "tests3/")), entry


def test_no_copy_is_recorded_twice():
    """A `to` once, but a module several sources were split into (each of its entries `split`); a `from` once a `to`."""
    copies = _copies()
    tos = [entry["to"] for entry in copies]
    twice = {t for t in tos if tos.count(t) > 1}
    assert not [e for e in copies if e["to"] in twice and not e.get("split")], sorted(twice)
    pairs = [(entry["from"], entry["to"]) for entry in copies]
    assert len(pairs) == len(set(pairs)), sorted(p for p in pairs if pairs.count(p) > 1)


def test_each_copy_exists():
    missing = [entry["to"] for entry in _copies() if not (REPO / entry["to"]).is_file()]
    assert not missing, "copies missing:\n  " + "\n  ".join(missing)


def test_no_source_moved_since_it_was_copied():
    copies = _copies()
    gone = [e["from"] for e in copies if not (REPO / e["from"]).is_file()]
    now = _blobs([e["from"] for e in copies if (REPO / e["from"]).is_file()])
    moved = [f"{e['from']} -> {e['to']}" for e in copies if e["from"] in now and now[e["from"]] != e["blob"]]
    assert not gone and not moved, ("sources changed since copied; port each change to its copy, then record "
                                    "the new blob:\n  " + "\n  ".join(moved + [f"{g} (gone)" for g in gone]))
