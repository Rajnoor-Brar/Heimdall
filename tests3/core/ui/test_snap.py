"""SVG namespaces are metadata; changed colors, text, and positions remain snapshot failures."""

import pytest

import snap


KEPT = '<svg><style>.terminal-1-r1 {fill:red}</style><text class="terminal-1-r1" x="1" clip-path="url(#terminal-1-line-0)">terminal-1</text></svg>'


@pytest.fixture
def saved(tmp_path, monkeypatch):
    monkeypatch.setattr(snap, "SNAPSHOTS", tmp_path)
    (tmp_path / "table.svg").write_text(KEPT, encoding="utf-8")


def test_generated_namespace_does_not_change_snapshot(saved):
    snap.compare("table", KEPT.replace("terminal-1-", "terminal-999-"))


@pytest.mark.parametrize("old,new", [("fill:red", "fill:blue"), ('x="1"', 'x="2"'), (">terminal-1<", ">terminal-999<")])
def test_snapshot_still_rejects_changed_content(saved, old, new):
    with pytest.raises(AssertionError, match="differs from its snapshot"):
        snap.compare("table", KEPT.replace(old, new))
