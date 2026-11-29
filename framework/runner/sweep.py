"""Points and pages from `vary` and `plot_points` (rank 1).

doc:sweeps–5.2. A string entry of `vary` is an independent axis; a list
entry is an entangled group that moves together (value i with value i); a `Listed` entry is listed
combinations of quantities, a row each, a row setting some of them (V154). The points are the grid of
the axes, in `vary` order. Pages are the grid of the `plot_points` axes, and every other swept
quantity becomes the curves on a page.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

from .errors import HeimdallError


@dataclass
class Point:
    index: int                                      # 1-based
    name: str                                       # tags joined by "_", in vary order; "point" if none
    choice: dict[str, int] = field(default_factory=dict)   # swept quantity → value index
    page: tuple = ()                                # the plot_points part of the choice
    stage: str = ""                                 # "pre", "post", "combined" (a merged group, V35): not a point


def tag_of(quantity, index: int) -> str:
    if quantity.tags:
        return quantity.tags[index]
    text = re.sub(r"[^A-Za-z0-9.+-]+", "-", str(quantity.values[index])).strip("-")
    return text or f"{quantity.name}{index + 1}"


def label_of(quantity, index: int) -> str:
    return quantity.labels[index] if quantity.labels else tag_of(quantity, index)


class Listed(list):
    """A `vary` entry of listed combinations (V154): the quantities it sets, in the order they first appear in
    its rows (the list itself, so the code that reads a group as its names reads this too), and its rows, each
    {quantity: value index} for the quantities that row sets. A row may leave a quantity out: that point sets
    nothing for it."""
    def __init__(self, members, rows: list[dict[str, int]]):
        super().__init__(members)
        self.rows = rows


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


def kept(errand, group: list[str]) -> list[int]:
    """The value indices an axis varies: all but those its quantities `exclude` (1-based, V42). An
    entangled group moves together, so a value excluded by any of its quantities leaves the group."""
    dropped = {i - 1 for name in group for i in errand.quantities[name].exclude}
    indices = [i for i in range(len(errand.quantities[group[0]].values)) if i not in dropped]
    if not indices:
        raise HeimdallError(f"exclude leaves the entangled group {group} no value", where=f"{errand.path}",
                       hint="its quantities' exclude lists together cover every value")
    return indices


#: Names a point may not have: what lives beside the points in a configuration's folder.
RESERVED = ("plots", "pre", "post", "cluster")


def points(errand, configuration) -> list[Point]:
    groups = axes(configuration)
    ranges = [range(len(group.rows)) if isinstance(group, Listed) else kept(errand, group) for group in groups]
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
    clashes = sorted({n for n in names if names.count(n) > 1})
    if clashes:
        raise HeimdallError(f"these points would share a directory: {', '.join(clashes)}", where=f"{errand.path}",
                       hint="give the swept quantities distinct tags (see C11)")
    return out


def pages(configuration, point_list: list[Point]) -> dict[tuple, list[Point]]:
    """page key → its points, in point order. No plot_points: one page with every point."""
    out: dict[tuple, list[Point]] = {}
    for point in point_list:
        out.setdefault(point.page, []).append(point)
    return out


def select_points(errand, configuration, point_list: list[Point], selector: str | None) -> list[Point]:
    """--points: comma-separated tags, 1-based indices, point names or quantity=tag filters. A whole
    point name picks that point alone (heimdall cluster's jobs name theirs, V114), before any tag match."""
    if not selector:
        return point_list
    chosen = []
    for item in [s.strip() for s in selector.split(",") if s.strip()]:
        if "=" in item:
            name, _, wanted = item.partition("=")
            if name not in errand.quantities:
                raise HeimdallError(f"--points: '{name}' is not a quantity")
            matched = [p for p in point_list if name in p.choice and tag_of(errand.quantities[name], p.choice[name]) == wanted]
        elif item.isdigit():
            matched = [p for p in point_list if p.index == int(item)]
        else:
            matched = [p for p in point_list if p.name == item] or [p for p in point_list if item in p.name.split("_")]
        if not matched:
            raise HeimdallError(f"--points: '{item}' matches no point", hint=", ".join(p.name for p in point_list[:8]))
        chosen += [p for p in matched if p not in chosen]
    return chosen
