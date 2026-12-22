"""Points and pages from a configuration's `points` and `plot_points` (rank 1).

doc:sweeps–5.2. `points`, read by config, is the sweep's axes (`vary` inside the code): one product is a string
entry per quantity, an independent axis taking the values its spec chose (`chosen`), a compound quantity's fields
a list entry, an entangled group that moves together; a sum of terms is one `Listed` entry, a row a point, a row
setting some of the quantities (V154). The points are the grid of the axes, in their order. Pages are the grid of
the `plot_points` axes, and every other swept quantity becomes the curves on a page.
"""

from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field

from core.primitives.errors import HeimdallError
from core.primitives.values import label_of, tag_of, resolve as resolve_values


@dataclass
class Point:
    index: int                                      # 1-based
    name: str                                       # tags joined by "_", in vary order; "point" if none
    choice: dict[str, int] = field(default_factory=dict)   # swept quantity → value index
    page: tuple = ()                                # the plot_points part of the choice
    stage: str = ""                                 # "pre", "post", "combined" (a merged group, V35): not a point


class Listed(list):
    """A configuration's points (doc:sweeps): the quantities its expression names, in the order they first appear
    (the list itself, so the code that reads a group as its names reads this too), and its rows, each
    {quantity: value index}, a row's left-out quantities filled from fixed. A row may still leave a quantity out
    (none fixed): that point sets nothing for it, the card's own value stands. `collapsed`: rows given twice, kept
    once."""
    def __init__(self, members, rows: list[dict[str, int]], collapsed: list[dict[str, int]] | None = None):
        super().__init__(members)
        self.rows = rows
        self.collapsed = list(collapsed or [])


def axes(configuration) -> list[list[str]]:
    return [entry if isinstance(entry, list) else [entry] for entry in configuration.vary]


def split_axes(configuration) -> tuple[list, list]:
    """(page groups, curve groups): a group with a member in plot_points makes pages, as a whole; a listed group is
    split, the members plot_points names making pages and the others curves (V154)."""
    pages_, curves = [], []
    for group in axes(configuration):
        named = [m for m in group if m in configuration.plot_points]
        if not named:
            curves.append(group)
        elif isinstance(group, Listed):
            pages_.append(Listed(named, group.rows))
            if rest := [m for m in group if m not in named]:
                curves.append(Listed(rest, group.rows))
        else:
            pages_.append(group)
    return pages_, curves


def group_key(group, choice: dict):
    """What tells a group's points apart: its value index (an entangled group moves together), or a listed
    group's members' indices (-1 where a row leaves one out)."""
    if isinstance(group, Listed):
        return tuple(choice.get(m, -1) for m in group)
    return choice[group[0]]


def group_tag(quantities: dict, group, choice: dict) -> str:
    """A group's tag at a point: its first quantity's, or a listed group's present members' joined."""
    if isinstance(group, Listed):
        return "_".join(tag_of(quantities[m], choice[m]) for m in group if m in choice)
    return tag_of(quantities[group[0]], choice[group[0]])


def group_labels(quantities: dict, group, choice: dict) -> list[str]:
    """A group's labels at a point: its first quantity's, or a listed group's present members'."""
    if isinstance(group, Listed):
        return [label_of(quantities[m], choice[m]) for m in group if m in choice]
    return [label_of(quantities[group[0]], choice[group[0]])]


#: Names a point may not have: what lives beside the points in a configuration's folder.
RESERVED = ("plots", "pre", "post", "cluster")
#: A merged point's shards' folder, <point>/shards/<tag> (design 22): a shard is named so in a Run, and <point>/<tag>
#: in a set.
SHARDS = "shards"


def points(errand, configuration) -> list[Point]:
    groups = axes(configuration)
    ranges = [range(len(group.rows)) if isinstance(group, Listed)
              else configuration.chosen.get(group[0], range(len(errand.quantities[group[0]].values))) for group in groups]
    page_groups = split_axes(configuration)[0]
    out: list[Point] = []
    for number, combination in enumerate(itertools.product(*ranges), start=1):
        choice: dict[str, int] = {}
        for group, index in zip(groups, combination):
            choice.update(group.rows[index] if isinstance(group, Listed) else {name: index for name in group})
        tags = [tag_of(errand.quantities[name], choice[name]) for group in groups for name in group
                if name in choice and not errand.quantities[name].silent]   # a compound quantity's later fields (v3)
        page = tuple(group_key(group, choice) for group in page_groups)
        out.append(Point(index=number, name="_".join(tags) or "point", choice=choice, page=page))
    names = [p.name for p in out]
    for name in names:
        if name in RESERVED:
            raise HeimdallError(f"a point is named '{name}', which is where the configuration's "
                           + {"plots": "pages", "pre": "pre stage", "post": "post stage", "cluster": "cluster submissions"}[name]
                           + " live", where=f"{errand.path}",
                           hint=f"give that value another tag; {', '.join(RESERVED)} are reserved")
    counts = Counter(names)
    clashes = sorted(name for name, count in counts.items() if count > 1)
    if clashes:
        details, quantities = [], []
        for name in dict.fromkeys(name for group in groups for name in group):
            quantity = errand.quantities[name]
            if quantity.silent:
                continue
            tagged = {}
            for index in sorted({p.choice[name] for p in out if name in p.choice}):
                tagged.setdefault(tag_of(quantity, index), []).append(index)
            for tag, indices in tagged.items():
                if len(indices) > 1:
                    values = " and ".join(f"{i + 1} ({quantity.values[i]!r})" for i in indices)
                    details.append(f'{name}: values {values} both tag as "{tag}"' if len(indices) == 2 else
                                   f'{name}: values {values} all tag as "{tag}"')
                    if name not in quantities:
                        quantities.append(name)
        shared = sum(counts[name] for name in clashes)
        summary = f"{shared} points would share {len(clashes)} names, e.g. {clashes[0]}"
        if not details:
            details.append("these points would share a directory: " + ", ".join(clashes[:3])
                           + (f"; … and {len(clashes) - 3} more" if len(clashes) > 3 else ""))
        raise HeimdallError("; ".join([*details, summary]), where=f"{errand.path}",
                           hint="give " + (", ".join(quantities) or "the swept quantities")
                           + " distinct tags, one per value")
    return out


def pages(configuration, point_list: list[Point]) -> dict[tuple, list[Point]]:
    """page key → its points, in point order. No plot_points: one page with every point."""
    out: dict[tuple, list[Point]] = {}
    for point in point_list:
        out.setdefault(point.page, []).append(point)
    return out


def select_points(errand, configuration, point_list: list[Point], selector: str | None) -> list[Point]:
    """--points: comma-separated tags, 1-based indices, point names or quantity=<value spec> filters (a tag, a glob, a
    bundle, `#N`: doc:sweeps). A whole
    point name picks that point alone (heimdall run --with slurm's jobs name theirs, V114), before any tag match."""
    if not selector:
        return point_list
    chosen = []
    for item in [s.strip() for s in selector.split(",") if s.strip()]:
        if "=" in item:
            name, _, wanted = item.partition("=")
            if name not in errand.quantities:
                raise HeimdallError(f"--points: '{name}' is not a quantity")
            found = resolve_values(errand.quantities[name], wanted, "--points", said="--points names")
            matched = [p for p in point_list if name in p.choice and p.choice[name] in found]
        elif item.isdigit():
            matched = [p for p in point_list if p.index == int(item)]
        else:
            matched = [p for p in point_list if p.name == item] or [p for p in point_list if item in p.name.split("_")]
        if not matched:
            raise HeimdallError(f"--points: '{item}' matches no point", hint=", ".join(p.name for p in point_list[:8]))
        chosen += [p for p in matched if p not in chosen]
    return chosen
