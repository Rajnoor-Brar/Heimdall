"""`tree`: a dendrogram from (parent, child, height) rows, as `rankstats.average_linkage` writes them: a leaf is a
child that is no parent, a merge's height its rows'. Encoding: `parent`, `child`, `height`, and `names` ({leaf: its
label}); option `order` (the leaves' order, as the clustering gave it; else from the root, children in their rows'
order). The leaves across the bottom, the merges up by height."""

from __future__ import annotations

from painter.figures.forms import Drawn, label, number


def leaves_from(root, children: dict) -> list:
    """The leaves under `root`, depth first, children in their rows' order."""
    out, stack = [], [root]
    while stack:
        node = stack.pop()
        if node in children:
            stack.extend(reversed(children[node]))
        else:
            out.append(node)
    return out


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    pk, ck, hk = encoding["parent"], encoding["child"], encoding["height"]
    children: dict = {}
    height: dict = {}
    for r in rows:
        children.setdefault(r[pk], []).append(r[ck])
        height[r[pk]] = number(r.get(hk)) or 0.0
    kids = {r[ck] for r in rows}
    roots = [p for p in children if p not in kids]
    order = list(encoding.get("order") or [leaf for root in roots for leaf in leaves_from(root, children)])
    x = {leaf: float(k) for k, leaf in enumerate(order)}
    y = {leaf: 0.0 for leaf in order}

    def place(node):
        if node in x:
            return x[node]
        xs = [place(c) for c in children[node]]
        x[node], y[node] = sum(xs) / len(xs), height[node]
        return x[node]

    ink = look["colours"]["ink"]
    artists = []
    for root in roots:
        place(root)
    for p, cs in children.items():
        xs = [x[c] for c in cs]
        artists += ax.plot([min(xs), max(xs)], [y[p], y[p]], color=ink, linewidth=look["layout"]["line"]["rule"])
        for c in cs:
            artists += ax.plot([x[c], x[c]], [y[c], y[p]], color=ink, linewidth=look["layout"]["line"]["rule"])
    names = encoding.get("names") or {}
    ax.set_xticks(range(len(order)), [label(encoding, str(names.get(leaf, leaf))) for leaf in order], rotation=90)
    ax.set_ylabel(label(encoding, hk))
    ax.set_xlim(-0.5, len(order) - 0.5)
    csv = [{pk: r[pk], ck: r[ck], hk: r.get(hk)} for r in rows]
    return Drawn(artists, {}, (pk, ck, hk), csv, None, None, [], {"order": order})
