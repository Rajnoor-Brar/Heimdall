"""Names with slashes drawn as a tree (round 68; the prototype's errand and Run trees): `assignment ─┬─ errand ─┬─ run`,
one row a leaf. Only text is made here; `widgets.rows` draws it."""

from __future__ import annotations


def rows(names: list[str], own: str = "all") -> list[tuple[str, str, str]]:
    """(the branches, the leaf's label, the leaf's name) a row, the names in their order. A name that has others under it
    is a leaf of its own there, labelled `own`."""
    root: dict = {}
    for name in names:
        node = root
        for part in name.split("/"):
            node = node.setdefault(part, {})
        node[""] = {}                                  # a name ends here
    out = []
    width = max((len(k) for k, v in root.items() if set(v) != {""}), default=0)
    for key, node in root.items():
        out += _row(key, node, key, width, own)
    return out


def _row(label: str, node: dict, path: str, width: int, own: str) -> list[tuple[str, str, str]]:
    """The rows of `label` and what is under it, its siblings' labels `width` wide."""
    if set(node) == {""}:
        return [("", label, path)]
    inner = max((len(k) for k, v in node.items() if k and set(v) != {""}), default=0)
    blocks = [[("", own, path)] if not key else _row(key, below, f"{path}/{key}", inner, own)
              for key, below in node.items()]
    out = []
    for at, block in enumerate(blocks):
        only, first, last = len(blocks) == 1, at == 0, at == len(blocks) - 1
        for n, (branch, leaf, name) in enumerate(block):
            if n:
                joint = "   " if last else " │ "
            else:
                joint = "───" if only else "─┬─" if first else " └─" if last else " ├─"
            head = f"{label:<{width}} " if first and n == 0 else " " * (width + 1)
            out.append((f"{head}{joint} {branch}", leaf, name))
    return out
