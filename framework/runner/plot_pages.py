"""The pages (rank 4): one per `plot_points` cell and object, from the merged sweep, a figure's own cells and the
rest, the compared pages, the derived figures, a set's tables and the merged curves; titles and axis labels from
the analysis's Rivet .plot file (one label source, v1's D9), under a figure's own ([plot.figures.<figure>], V80)."""

from __future__ import annotations

import fnmatch
import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

import tomli_w

from . import hepfiles, plot_style, plugins, schema
from .errors import HeimdallError
from .labels import canonical, labels_of
from .paths import heimdall_root
from .quantities import quantity_label
from .plot_checks import (
    _banded, _curve_label, _curve_look, _errand_of, _errand_shown, axes_of, check_figures, endpoints, filler,
    override_of, page_settings, texts_of)
from .plot_data import (
    Member, _cached, _sha, base_of, data_source, drawable, objects_of, raws_of, rivet_analysis, rivet_reference, rivet_version,
    yoda_of)
from .plot_figures import DEFAULT, Figure, Page, RIGHT_SLOTS, _matches, by_class, figures, group
from .plot_style import (
    _check_fills, base_style, chosen, errand_style, fill_between_of, look_of, merge_style, palette_of,
    scale_of, style_of, titles_of)
from .sweep import group_key, group_labels, group_tag
from .sweep_sets import Group, chosen_points, legend_groups, legend_key, read_alike, set_cells, set_entries
from .tools_cards import merge_files
from .tools_point import label_of
from .values import label_of as value_label


# ── pages ────────────────────────────────────────────────────────────────────────────────────

def page_keys(keys: dict) -> dict:
    """A set's keys that lay over [plot]'s for its pages (V163): its objects choose its pages; its look keys are in
    its tables, the page style's layer (look_of)."""
    return {k: v for k, v in keys.items() if k != "objects"}


RANGES = ("axes.x.range", "axes.y.range")


def layered(below: dict, above: dict) -> dict:
    """`above`'s page keys over `below`'s (a set's over [plot]'s, V163), table by table (`axes.y` and `titles` slot by
    slot); a range's ends each over its own: `"default"` at one end is the layer below's end (V131)."""
    out = dict(below)
    for key, value in above.items():
        if key == "ticks":                          # an axis's ticks: one value, the layer above's whole (round 25)
            out[key] = plot_style.last_ticks(value)
            continue
        out[key] = layered(below[key], value) if isinstance(value, dict) and isinstance(below.get(key), dict) else value
    for name in RANGES:
        if schema.has_path(above, name):
            set_path(out, name, endpoints(name, (above, below)))
    return out


def set_path(table: dict, dotted: str, value) -> None:
    """`table`'s key at a path of [plot]'s tree set, its tables made as needed (copies: a layer is never changed)."""
    *heads, last = dotted.split(".")
    for head in heads:
        table[head] = dict(table[head]) if isinstance(table.get(head), dict) else {}
        table = table[head]
    table[last] = value


def pages(errand, configuration, plans, notes: list | None = None, documents: str = "") -> list[Page]:
    """Write the document of every page from the points whose record is complete (drawable); returns the
    pages. `notes`: what the sets say (V163), for the stage to say. `documents`: a folder of the working
    folder's for the page documents (the statistics' own, V168), the merged sweep shared."""
    complete = drawable(plans)[0]
    if not complete:
        return []
    check_figures(errand, configuration)
    declared = figures(errand)
    here = complete[0].folders
    out_dir = here.pages                                          # .cache/<A>/plots/<E>/<R>: documents, working files (V164)
    page_groups, curve_groups = axes_of(configuration)
    sources = point_yodas(errand, complete)
    standins = merged_curves(errand, complete, sources, out_dir / "sets")       # set-merge: a `merge` entry's curves
    classes = group(declared)
    drawn = [f for f in declared if f in classes["defined"] or f in classes["overlay"]] + derived_figures(declared)
    made = _pages(errand, complete, sources, drawn, page_groups, curve_groups, out_dir / documents if documents else out_dir,
                  here.plots, here.statistics, implicit=True, labels_from=_labels_from(declared, sources), notes=notes,
                  standins=standins)
    for figure in classes["merged"]:        # V82: points merged over an axis, for it alone
        members, yodas = _merged(errand, figure, complete, sources, page_groups + curve_groups, out_dir / "merged" / figure.name)
        kept = [g for g in curve_groups if not set(g) & set(figure.over)]
        made += _pages(errand, members, yodas, [replace(figure, kind="defined")], page_groups, kept,
                       out_dir / documents if documents else out_dir, here.plots, here.statistics, implicit=False,
                       folder=figure.name, grouped=False)
    for figure in classes["scan"]:                                   # V85: a number per point against a quantity
        members, yodas = _scanned(errand, figure, complete, sources, page_groups + curve_groups, out_dir / "scan" / figure.name)
        kept = [g for g in curve_groups if figure.x not in g]
        table = layered({"axes": {"x": {"label": quantity_label(errand.quantities[figure.x], axis=True)}, "y": {"label": SCAN_LABELS.get(figure.y, figure.y.replace(":", " "))}}},
                        figure.table)
        made += _pages(errand, members, yodas, [replace(figure, kind="defined", objects=(f"/FIGURES/{figure.name}",),
                                                              table=table, type=figure.type or "Scatter2D")],
                       page_groups, kept, out_dir / documents if documents else out_dir, here.plots, here.statistics,
                       implicit=False, grouped=False)
    return made


#: A scan figure's y axis title when it sets none (V85).
SCAN_LABELS = {"sigma": r"$\sigma$ [pb]", "entries": "entries", "integral": "integral", "mean": "mean"}


def _scanned(errand, figure: Figure, complete: list, sources: dict, groups: list, where: Path) -> tuple[list, dict]:
    """A scan figure's members (V85): per value of the axes other than x, a stand-in plan named by their
    tags, its YODA one Scatter2D /FIGURES/<name>: a point per value of x, at that value, its y the number
    the figure reads of the point (framework/plot/figures/derive.py), its x range reaching halfway to its
    nearer neighbour on both sides, so it is centred on its value and every backend can draw it as a
    bin (a scan is drawn as markers, V86). Remade only when a member's YODA or the figure changed."""
    module = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "derive.py", "derive")
    quantity = errand.quantities[figure.x]
    kept = [g for g in groups if figure.x not in g]
    by: dict[tuple, list] = {}
    for plan in complete:
        by.setdefault(tuple(group_key(g, plan.point.choice) for g in kept), []).append(plan)
    where.mkdir(parents=True, exist_ok=True)
    glob = figure.objects[0] if figure.objects else ""
    members, yodas = [], {}
    for key, plans in by.items():
        name = "_".join(group_tag(errand.quantities, g, plans[0].point.choice) for g in kept) or "scan"
        plans = sorted(plans, key=lambda p: float(quantity.values[p.values[figure.x]]))
        target, stamp = where / f"{name}.yoda", where / f"{name}.sha256"
        xs = [float(quantity.values[p.values[figure.x]]) for p in plans]
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        halves = [min([g for g in (gaps[i - 1] if i else None, gaps[i] if i < len(gaps) else None) if g] or [1.0]) / 2
                  for i in range(len(xs))]
        digest = ("\n".join(f"{p.point.name} {_sha(sources[p.point.name])}" for p in plans)
                  + f"\n{figure.y} {glob} {xs} {halves}")
        def build(plans=plans, xs=xs, halves=halves, target=target):
            points = []
            for plan, x, half in zip(plans, xs, halves):
                lo, hi = x - half, x + half
                try:
                    value, error = module.scan_value(str(sources[plan.point.name]), figure.y, glob)
                except ValueError as error:
                    raise HeimdallError(f"figure '{figure.key}' at {plan.point.name}: {error}", where=figure.where) from None
                points.append((x, x - lo, hi - x, value, error))
            target.write_text(module.scatter(f"/FIGURES/{figure.name}", points), encoding="utf-8")
        _cached(target, stamp, digest, build)
        first = plans[0]
        members.append(replace(first, point=replace(first.point, name=name),
                               values={q: i for q, i in first.values.items() if q != figure.x}))
        yodas[name] = target
    return members, yodas


#: A compare figure's curve axis (V83): the configuration, in its members' choice; not a quantity name.
CONFIGURATION = "@configuration"


def compare_pages(errand, figure: Figure, sets: list[tuple]) -> list[Page]:
    """A compare figure's pages (V83): its objects' pages, one per page cell of the configurations, whose
    curves are every configuration's points (or combined groups), labelled by the configuration first.
    `sets`: (configuration, its complete plans) in the figure's order. Into
    records/<A>/<E>/compare/<name>/ and results/<A>/<E>/compare/<name>/."""
    members, yodas = [], {}
    for number, (c, plans) in enumerate(sets):
        shown = label_of(c.configuration) if hasattr(c.configuration, "prefix") else c.configuration.folder
        label = figure.labels[number] if figure.labels else shown if c.own else f"{_errand_shown(c.errand)} {shown}"
        sources = point_yodas(c.errand, plans)
        for plan in plans:
            name = f"{re.sub(r'[^A-Za-z0-9_.-]+', '_', c.ref)}_{plan.point.name}"
            members.append(replace(plan, point=replace(plan.point, name=name, choice={**plan.point.choice, CONFIGURATION: number}),
                                   context={**plan.context, "curve_label": label, **({} if c.errand is errand else {"errand": c.errand})}))
            yodas[name] = sources[plan.point.name]
    first = next(plans[0] for c, plans in sets if c.errand is errand)    # this run's folder (V88)
    out_dir, res_dir = first.folders.compare(figure.name)
    page_groups, curve_groups = axes_of(sets[0][0].configuration)
    return _pages(errand, members, yodas, [replace(figure, kind="defined")], page_groups,
                  [[CONFIGURATION]] + curve_groups, out_dir, res_dir, res_dir / "statistics", implicit=False,
                  grouped=False, set_name="")


def derived_figures(declared: list) -> list[Figure]:
    """A derived figure draws its object as a defined figure does (V84): /FIGURES/<name>, its pages."""
    return [replace(f, kind="defined", objects=(f"/FIGURES/{f.name}",)) for f in group(declared)["derived"]]


def _labels_from(declared: list, sources: dict) -> dict[str, str]:
    """A derived object's labels are its first object's (.plot): /FIGURES/<name> → that object's path."""
    out = {}
    every = list(dict.fromkeys(base_of(o) for path in sources.values() for o in objects_of(path)))
    for figure in group(declared)["derived"]:
        first = next((o for o in every if not o.startswith("/FIGURES") and _matches(o, figure.objects[0])), None)
        if first:
            out[f"/FIGURES/{figure.name}"] = first
    return out


def _set_tables(errand) -> list[dict]:
    """The tables whose `sets` are drawn: [plot]'s, then each defined or overlay figure's own."""
    settings = errand.plot or {}
    classes = by_class(errand)
    return [settings] + [f.table for f in figures(errand) if f in classes["defined"] or f in classes["overlay"]]


def merged_curves(errand, complete: list, sources: dict, where: Path) -> dict:
    """set-merge: the curve each `merge` entry of a drawn set makes, written under `where` and added to `sources`
    ({name: YODA}), with the stand-in member that draws it ({name: member}) and, for a band, the two stand-ins whose objects
    are its edges (`<name>__lo`, `<name>__hi`). `combine` pools the members' statistics (the combine folder's command); any
    other `how` is a mean taken bin by bin (stats/merge.py). Rebuilt only when a member, `how`, its settings or the band
    changed (a stamp of their sha256). A name two sets give different curves is refused."""
    merging = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "curves.py", "curves")
    settings = errand.plot or {}
    drawing = settings.get("draw")
    stand: dict = {}
    seen: dict[str, tuple] = {}

    def file_of(item) -> Path:
        if isinstance(item, Group):
            return make(item)
        return sources[item.point.name]

    def make(group: Group) -> Path:
        name = group.point.name
        files = [file_of(m) for m in group.members]
        entry = group.entry
        identity = (tuple(leaf.point.name for leaf in group.leaves), entry.how, repr(sorted(entry.settings.items())), entry.band)
        if name in seen:
            if seen[name] != identity:
                raise HeimdallError(f"two sets draw different curves as '{name}'", where=f"{errand.path}: [plot].sets",
                                    hint="give each merge entry a tag of its own: tag = \"…\"")
            return sources[name]
        if name in sources:
            raise HeimdallError(f"the merged curve '{name}' has the name of a point", hint="give the entry a tag of its own: tag = \"…\"")
        target, stamp = where / f"{name}.yoda", where / f"{name}.sha256"
        digest = "\n".join([*(f"{f.name} {_sha(f)}" for f in files), *map(str, identity)])
        def build(files=files, target=target, entry=entry, name=name):
            where.mkdir(parents=True, exist_ok=True)
            if entry.how == "combine":
                merge_files(files, target)
            else:
                merging.merge_yoda(files, target, entry.how, entry.settings)
            if entry.band:
                merging.band_yoda(files, where / f"{name}__lo.yoda", where / f"{name}__hi.yoda", entry.band)
        _cached(target, stamp, digest, build)
        first = group.leaves[0]
        made = replace(first, point=group.point, values=group.values,
                       context={**first.context, "curve_label": group.label, "members": [leaf.point.name for leaf in group.leaves]},
                       **({"yoda": target, "identity": digest, "recorded": digest} if isinstance(first, Member) else {}))
        seen[name] = identity
        sources[name] = target
        stand[name] = made
        if entry.band:
            for side in ("lo", "hi"):
                edge = f"{name}__{side}"
                sources[edge] = where / f"{edge}.yoda"
                stand[edge] = replace(made, point=replace(group.point, name=edge),
                                      **({"yoda": sources[edge]} if isinstance(first, Member) else {}))
        return target

    for table in _set_tables(errand):
        wanted = table.get("sets")
        if not wanted or wanted == DEFAULT:
            continue
        for spec in set_entries(wanted, f"{errand.path}: [plot].sets"):
            if not spec.merge or (table is settings and drawing not in (None, DEFAULT) and spec.name not in drawing):
                continue
            cells, _ = set_cells(errand, complete, spec)
            for cell in cells:
                for member in cell.members:
                    if isinstance(member, Group):
                        make(member)
    return stand


def point_yodas(errand, complete: list) -> dict[str, Path]:
    """Each complete point's YODA, as the pages read it: its product, or with a derived figure (V84) a
    copy with the derived objects after its own (records/…/plots/derived/<point>.yoda), made by
    framework/plot/figures/derive.py and remade only when the product or the figures changed."""
    plain = {p.point.name: yoda_of(p) for p in complete}
    derived = by_class(errand)["derived"]
    if not derived:
        return plain
    module = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "derive.py", "derive")
    where = complete[0].folders.pages / "derived"
    where.mkdir(parents=True, exist_ok=True)
    specs = [(f.name, f.op, list(f.objects)) for f in derived]
    out = {}
    for name, source in plain.items():
        target, stamp = where / f"{name}.yoda", where / f"{name}.sha256"
        digest = f"{_sha(source)} {json.dumps(specs)}"
        def build(source=source, target=target, name=name):
            text = [hepfiles.yoda_text(source).rstrip("\n") + "\n\n"]
            for figure, spec in zip(derived, specs):
                try:
                    text.append(module.derive(str(source), [spec]))
                except ValueError as error:
                    raise HeimdallError(f"figure '{figure.key}' at {name}: {error}", where=figure.where) from None
            target.write_text("".join(text), encoding="utf-8")
        _cached(target, stamp, digest, build)
        out[name] = target
    return out


def _merged(errand, figure: Figure, complete: list, sources: dict, groups: list, where: Path) -> tuple[list, dict]:
    """A merged figure's members: per value of the axes it does not merge, one stand-in plan named by
    their tags, its YODA the members' merged by the combine folder's command; rebuilt only when a
    member's YODA changed (a stamp of their sha256, as merge's)."""
    kept = [g for g in groups if not set(g) & set(figure.over)]
    by: dict[tuple, list] = {}
    for plan in complete:
        by.setdefault(tuple(group_key(g, plan.point.choice) for g in kept), []).append(plan)
    members, yodas = [], {}
    for key, plans in by.items():
        name = "_".join(group_tag(errand.quantities, g, plans[0].point.choice) for g in kept) or "merged"
        target = where / f"{name}.yoda"
        stamp = where / f"{name}.sha256"
        digest = "\n".join(f"{p.point.name} {_sha(sources[p.point.name])}" for p in plans)
        _cached(target, stamp, digest, lambda plans=plans, target=target: merge_files([sources[p.point.name] for p in plans], target))
        first = plans[0]
        members.append(replace(first, point=replace(first.point, name=name),
                               values={q: i for q, i in first.values.items() if q not in figure.over}))
        yodas[name] = target
    return members, yodas


@dataclass
class _Paging:
    """What the stages of `_pages` share: the call's arguments, then what each stage adds (the members' objects, the
    figures' claims, the texts and looks), each field set once."""
    errand: object
    complete: list
    yodas: dict
    page_groups: list
    curve_groups: list
    out_dir: Path
    plots_dir: Path
    stats_dir: Path
    folder: str
    grouped: bool
    notes: list | None
    set_name: str
    standins: dict
    labels_from: dict
    settings: dict = field(default_factory=dict)
    everyone: list = field(default_factory=list)
    raws: dict = field(default_factory=dict)
    variants: dict = field(default_factory=dict)       # member → base path → its full paths
    two_d: set = field(default_factory=set)            # V87: heat maps, a page per member
    every: list = field(default_factory=list)          # every object: a figure may name any, drawn alone or not
    objects: list = field(default_factory=list)        # the objects that get pages
    claimed: dict = field(default_factory=dict)        # an object → the declared defined figure that takes its pages
    data: dict = field(default_factory=dict)
    data_file: Path | None = None                     # the reference data's file, found once, when a page draws it
    rivet: dict = field(default_factory=dict)          # a `rivet:` map value's analysis → its file, found once
    by_page: dict = field(default_factory=dict)
    style: dict = field(default_factory=dict)
    base: dict = field(default_factory=dict)
    known: dict = field(default_factory=dict)
    where: str = ""
    palette: list = field(default_factory=list)


def _pages(errand, complete: list, yodas: dict, declared: list, page_groups: list, curve_groups: list,
           out_dir: Path, plots_dir: Path, stats_dir: Path, *, implicit: bool, folder: str = "",
           labels_from: dict | None = None, grouped: bool = True, notes: list | None = None,
           set_name: str = "totality", standins: dict | None = None) -> list[Page]:
    """The pages of these figures from these members (a point, or a merged figure's stand-in), their YODAs
    `yodas` by name. `implicit`: [plot].objects's
    pages too. `folder`: the figure's own, between the cell and the object. `grouped`: the members may be
    paged by `sets` and `split` (V159, V163); a merged, scan or compare figure's stand-ins page by plot_points.
    `notes`: what the sets say (an axis they page by themselves, a reference matching nothing). V164: a page is
    drawn into <plots_dir>/<set>/<cell>/<object> (`set_name` with no [plot].sets: totality; "" none, a
    compare figure's), its numbers into <stats_dir>/<set>/, its document into <out_dir>/<set>/."""
    p = _Paging(errand, complete, yodas, page_groups, curve_groups, out_dir, plots_dir, stats_dir, folder,
                grouped, notes, set_name, standins or {}, labels_from or {})
    pages_of = _read_members(p)
    _claim(p, declared, pages_of, implicit)
    _texts(p)
    _check_types(p, declared)
    made = [page for cell in _todo(p) for page in _object_pages(p, *cell)]
    for figure in group(declared)["overlay"]:                      # V51: several objects of a point on one page
        made += _overlay_pages(p, figure)
    return made


def _read_members(p: _Paging) -> list[str]:
    """Stage 1: each member's objects (1D, and 2D for heat maps) and raw entries; the points' objects returned."""
    p.settings = p.errand.plot
    p.everyone = [*p.complete, *p.standins.values()]              # set-merge: the curves of `merge` entries, by their sets
    p.raws = {plan.point.name: raws_of(p.yodas[plan.point.name]) for plan in p.everyone}
    for plan in p.everyone:
        for full in objects_of(p.yodas[plan.point.name]):
            p.variants.setdefault(plan.point.name, {}).setdefault(base_of(full), []).append(full)
        for full in hepfiles.objects_2d(p.yodas[plan.point.name]):
            p.variants.setdefault(plan.point.name, {}).setdefault(base_of(full), []).append(full)
            p.two_d.add(base_of(full))
    objects = list(dict.fromkeys(b for plan in p.complete for b in p.variants.get(plan.point.name, {})))  # the points' pages
    p.every = list(objects)
    return objects


def _fulls(p: _Paging, o: str) -> list[str]:
    return [f for v in p.variants.values() for f in v.get(o, [])]


def _claim(p: _Paging, declared: list, objects: list[str], implicit: bool) -> None:
    """Stage 2: the implicit figure's objects ([plot].objects) and those each declared defined figure takes."""
    wanted = p.settings.get("objects", [])                 # the implicit figure: defined pages of these
    wanted = [] if wanted == DEFAULT else wanted
    if not implicit:
        objects = []
    elif wanted:
        objects = [o for o in objects if any(fnmatch.fnmatch(o, g) or any(fnmatch.fnmatch(f, g) for f in _fulls(p, o))
                                             for g in wanted)]
        if not objects:
            raise HeimdallError(f"[plot].objects {wanted} match no object of the points' YODAs",
                           where=f"{p.errand.path}: [plot].objects")
    for figure in group(declared)["defined"]:              # a declared defined figure takes its objects' pages
        found = [o for o in p.every if any(_matches(o, g, _fulls(p, o)) for g in figure.objects)]
        if not found:
            raise HeimdallError(f"figure '{figure.key}': {list(figure.objects)} match no object of the points' YODAs",
                           where=f"{figure.where}.objects")
        for o in found:
            if o in p.claimed:
                raise HeimdallError(f"figures '{p.claimed[o].key}' and '{figure.key}' both make the pages of {o}",
                               where=f"{figure.where}.objects",
                               hint="one recipe per page: narrow a glob; what every page shares goes in [plot]")
            p.claimed[o] = figure
    p.objects = [o for o in p.every if o in objects or o in p.claimed]


def _texts(p: _Paging) -> None:
    """Stages 3 and 4: the reference data, the members by their page cell, the style, and the texts each member's
    labels read."""
    # data.use = false (V44): the [plot.data] table stays but is not drawn; a ratio then divides by
    # each page's first curve, the first value of its curve axis. A figure may set it, and band, for its own
    p.data = p.settings.get("data", {})
    for plan in p.complete:                                # a member of another run reads its own quantities (V88)
        key = "_".join(group_tag(_errand_of(p.errand, plan).quantities, g, plan.point.choice) for g in p.page_groups)
        p.by_page.setdefault(key, []).append(plan)
    p.style, p.base = errand_style(p.errand), base_style()
    p.known = {plan.point.name: texts_of(_errand_of(p.errand, plan), plan, ", ".join(
                   label for g in p.page_groups
                   for label in group_labels(_errand_of(p.errand, plan).quantities, g, plan.point.choice)))
               for plan in p.everyone}
    p.where = f"{p.errand.path}: [plot]"
    p.palette = palette_of(style_of(p.style, base=p.base).get("curves", {}).get("palette", []))


def _band_of(p: _Paging, override, keys=None) -> list:
    return list(chosen("curves.band", [], [], (override, keys or {}, p.settings)) or [])


def _page_fill(p: _Paging, plans, cell: str | None = None):
    texts = {q.point.name: p.known[q.point.name] if cell is None else {**p.known[q.point.name], "cell": cell} for q in plans}
    return filler(list(texts.values()), p.where)


def _curve_fill(p: _Paging, plan):
    return filler([p.known[plan.point.name]], p.where)


def _cells(p: _Paging, override) -> list[tuple[str, str, list, str | None, list, tuple, dict, dict]]:
    """V159, V163, V164: the pages' cells, (set, key within it, members, {cell}'s text or None, the groups that
    tell their curves apart, the groups their entries name and whether those are blank (legend.names, V537), the
    set's page keys, each curve's look by point name): by plot_points (curves by the
    curve axes; the set `set_name`), or by [plot].sets; each cut by split. A V159 set's or a cut's curves are
    labelled by the quantities that differ on it; a V163 set's by its curve axes that differ (set_cells)."""
    made = _set_cells(p, override)
    if made is None:
        made = [(p.set_name, key, members, None, p.curve_groups, {}, {}, {}) for key, members in p.by_page.items()]
    cut = []
    for set_, key, members, text, labelled, keys, looks, roles in made:
        split = int(chosen("split", 0, 0, (override, keys, p.settings)) or 0) if p.grouped else 0
        if not split:
            cut.append((set_, key, members, text, labelled, keys, looks, roles, False))
            continue
        cut += [(set_, f"{key}-{i}" if key else f"part{i}", members[at:at + split], text, labelled, keys, looks, roles, True)
                for i, at in enumerate(range(0, len(members), split), start=1)]
    every = p.page_groups + p.curve_groups
    out = []
    for set_, key, members, text, labelled, keys, looks, roles, was_cut in cut:
        if labelled is None or (was_cut and labelled is p.curve_groups):
            differ = [g for g in every if len({group_key(g, m.point.choice) for m in members}) > 1]
            labelled = differ or every
        names = chosen("legend.names", "auto", "auto", (override, layered(p.settings, page_keys(keys))))   # V537
        shown, blank = legend_groups(labelled, names, quantities := p.errand.quantities, members)
        read_alike(p.notes if p.notes is not None else [], set_, key, labelled, shown, members, roles, quantities)
        out.append((set_, key, members, text, labelled, (shown, blank, legend_key(roles, shown, members, looks, quantities)),
                    keys, looks))   # V538: the key of a hidden quantity with a look
    return out


def _set_cells(p: _Paging, override) -> list:
    """The cells [plot].sets make, (set, key, members, text, labelled or None, keys, looks); None with no sets."""
    wanted = chosen("sets", [], [], (override, p.settings)) if p.grouped else []
    if wanted in (DEFAULT, None) or not wanted:
        return None
    made = []
    drawing = p.settings.get("draw") if not override.get("sets") else None    # V167: [plot].draw, --sets
    for spec in set_entries(wanted, f"{p.where}.sets"):
        if drawing not in (None, DEFAULT) and spec.name not in drawing:
            continue
        if spec.axes:                                 # V163: a cell per combination of its page axes
            found, said = set_cells(p.errand, p.complete, spec, palette_of(merge_style({"curves": {"palette": p.palette}},
                                                                            look_of(spec.keys))["curves"]["palette"]),
                                    looked=set(p.settings.get("looks") or {}))
            if p.notes is not None:
                p.notes.extend(said)
            made += [(spec.name, c.key, [p.standins[m.point.name] if isinstance(m, Group) else m for m in c.members],
                      c.text, c.labelled, spec.keys, c.looks, c.roles) for c in found]
            continue
        picked = []
        for selector in spec.selectors:
            try:
                found = chosen_points(p.errand, p.complete, selector, f"{p.where}.sets")
            except HeimdallError:                          # its points are not complete (plan time names a typo)
                found = []
            picked += [m for m in found if m not in picked]
        name = spec.name
        if name.startswith("#"):
            name = picked[0].point.name if picked else name[1:]
        if picked:
            made.append((name, "", picked, name, None, spec.keys, {}, {}))
    return made


def _located(p: _Paging, set_: str, rel: str) -> tuple[str, Path, Path, Path, Path]:
    """A page's name, document, output, its set's folder and statistics folder (V164; round 24: no backend's folder)."""
    name = f"{set_}/{rel}" if set_ else rel
    root = p.plots_dir / set_ if set_ else p.plots_dir
    return name, p.out_dir / f"{name}.toml", root / rel, root, p.stats_dir / set_ if set_ else p.stats_dir


def _place(p: _Paging, key, stem):
    return "/".join(part for part in (key, p.folder, stem) if part)


def _written(p: _Paging, name, config, output, cell, object_, page, layer, folded, label_of, look_of, override, keys,
             here, place_, data_entry=None, data_of=None, overlay="", weight=None, between=()) -> Page:
    """A page's document from its curves (V170: one for the defined and the overlay pages): each curve's file,
    object, raw entries, label (`label_of`), look (`look_of`) and band; its data; written, and its Page."""
    set_, rel, root, numbers = place_
    base, yodas = p.base, p.yodas
    document = {"page": page, "style": layer, "curve": [
        {"yoda": str(yodas[plan.point.name]), "path": full, "point": plan.point.name,
         **({"raw": "/RAW" + full} if "/RAW" + full in p.raws[plan.point.name] else {}),
         "label": label_of(plan, full, folded_members),
         **({"style": look} if (look := look_of(plan)) else {}),
         **({"band": [{"yoda": str(yodas[m.point.name]), "path": f, "point": m.point.name}
                      for m, f in folded_members]} if folded_members else {})}
        for plan, full, folded_members in folded]}
    if data_entry:
        document["data"] = data_entry
    if between:
        document["fill_between"] = list(between)
    whole = style_of(layer, base=base)
    document["page"] = {**{k: v for k, v in page.items() if k != "legend_key" or whole["legend"]["key"]},
                        **{f"log{axis}": scale_of(document, axis, whole) == "log" for axis in "xy"}}
    if whole["legend"]["quantities"] != "none":       # round 28 P5b.4: written only when shown
        document["page"]["quantities"] = fixed_lines(p, [plan for plan, _, _ in folded])
    if (sweep := sweep_of(p, [plan for plan, _, _ in folded], whole["curves"], name)):   # round 33 P7b: only where coloured
        document["page"]["sweep"] = sweep
    # (the scale resolved: the statistics read log x from the page)
    _check_fills(name, document, whole)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    return Page(name=name, config=config, output=output, cell=cell, object=object_, document=document, weight=weight,
                sources=[yodas[plan.point.name] for plan, _, _ in folded], variants=[full for _, full, _ in folded],
                bands=[[(yodas[m.point.name], f) for m, f in ms] for _, _, ms in folded], data=data_of,
                overrides={k for k, v in {**keys, **override}.items() if v != DEFAULT},
                style=style_of(layer, base=base), metric=_metric_of(override, here), overlay=overlay,
                set=set_, rel=rel, root=root, numbers=numbers,
                merged={plan.point.name: plan.context["members"] for plan, _, _ in folded if "members" in plan.context},
                runs={plan.point.name: plan.context["run"] for plan, _, _ in folded if plan.context.get("run")})


def sweep_of(p: _Paging, plans: list, curves: dict, page: str) -> dict | None:
    """The quantity a page's curves are coloured by (round 33 P7b.1), and each curve's value: curves.colour_by "auto"
    a page whose curves are each one value of the one quantity varying over them, more than colour_by_after of them;
    a quantity's name, always; false, never. Its values as numbers where every one is, else their places in the
    quantity; their labels as the legend writes them. None: the palette, and the page's document as before."""
    how = curves["colour_by"]
    if how is False or not plans:
        return None
    auto = how == "auto"
    quantities = _errand_of(p.errand, plans[0]).quantities
    if how == "auto":
        varying = [n for n, q in quantities.items() if not q.silent and len({plan.values.get(n) for plan in plans}) > 1]
        held = [plan.values.get(varying[0]) for plan in plans] if len(varying) == 1 else []
        if len(plans) <= curves["colour_by_after"] or not held or None in held or len(set(held)) < len(held):
            return None
        how = varying[0]
    elif how not in quantities:
        raise HeimdallError(f"style 'curves.colour_by' = {how!r} names no quantity of the run", where=page,
                            hint="a quantity's name, \"auto\" or false; one of " + ", ".join(quantities))
    quantity, held = quantities[how], [plan.values.get(how) for plan in plans]
    if None in held:
        raise HeimdallError(f"style 'curves.colour_by' = {how!r}: a curve of the page has no value of it", where=page)
    try:
        values = [float(quantity.values[i]) for i in held]
        numeric = not any(isinstance(quantity.values[i], bool) for i in held)
    except (TypeError, ValueError):
        numeric = False
    return {"quantity": how, "auto": auto, "numeric": numeric, "values": values if numeric else [float(i) for i in held],
            "labels": [value_label(quantity, i) for i in held]}


def fixed_lines(p: _Paging, plans: list) -> list[str]:
    """legend.quantities' lines (round 28 P5b.4): each swept quantity whose value is one on every curve of the page (its
    page axes', the set's fixed ones), `label = value label` (V539), in the errand's quantity order. A quantity with one
    value in the whole errand is the study's constant, and is left out."""
    if not plans:
        return []
    quantities = _errand_of(p.errand, plans[0]).quantities
    lines = []
    for name, quantity in quantities.items():
        if len(quantity.values) < 2 or quantity.silent:
            continue
        held = {plan.values.get(name) for plan in plans}
        if len(held) == 1 and None not in held:
            lines.append(f"{quantity_label(quantity)} = {value_label(quantity, held.pop())}")      # V539: its label
    return lines


def _check_types(p: _Paging, declared: list) -> None:
    """A figure's `type` against its objects: a heat map draws 2D objects, Hist1D and Scatter2D 1D ones."""
    for figure in declared:                                # what a figure draws is what its objects are
        mine = [o for o in p.objects if p.claimed.get(o) is figure]       # only a defined figure claims objects
        flat = [o for o in mine if o not in p.two_d]
        if figure.type == "HeatMap" and flat:
            raise HeimdallError(f"figure '{figure.key}' is a HeatMap, and {flat[0]} is a 1D object", where=f"{figure.where}.type",
                           hint="a heat map draws a 2D object; leave type out to draw each as it is")
        if figure.type in ("Hist1D", "Scatter2D") and set(mine) & p.two_d:
            raise HeimdallError(f"figure '{figure.key}' is a {figure.type}, and {sorted(set(mine) & p.two_d)[0]} is a 2D object",
                           where=f"{figure.where}.type", hint='a 2D object is drawn as a heat map: type = "HeatMap", or leave it out')


def _chosen_objects(p: _Paging, keys, path) -> bool:
    """A set's own objects (V163): its pages are of these alone."""
    return not keys.get("objects") or any(_matches(path, g, _fulls(p, path)) for g in keys["objects"])


def _todo(p: _Paging) -> list:
    """Stage 5: each page of an object, (its cell's seven parts, the object): [plot]'s cells for the objects no
    figure pages by its own `sets` or `split`, and each such figure's own cells for its objects."""
    own = {o: f for o, f in p.claimed.items() if o in p.objects and ({"sets", "split"} & set(f.table))}
    todo = [(*cell, path) for cell in _cells(p, {}) for path in p.objects
            if path not in own and _chosen_objects(p, cell[6], path)]
    todo += [(*cell, path) for path, f in own.items() for cell in _cells(p, override_of(f.table))
             if _chosen_objects(p, cell[6], path)]
    return todo


def _reference(p: _Paging, override, here, short: str):
    """The reference data a page draws ([plot.data].map, unless data.use is false), its file found once: (its object or
    None, the file, what the page document records of it). A map value `rivet:<Analysis>` (round 29 P5c.2) is that
    analysis's /REF/<Analysis>/<object> in Rivet's own reference file, recorded with the analysis and Rivet's version."""
    drawn = p.data if chosen("data.use", True, True, (override, here)) is not False else {}
    reference = drawn.get("map", {}).get(short) if drawn else None
    if analysis := rivet_analysis(reference):
        if analysis not in p.rivet:
            p.rivet[analysis] = rivet_reference(analysis, f"{p.where}.data.map.{short}")
        return f"/REF/{analysis}/{short}", p.rivet[analysis], {"analysis": analysis, "version": rivet_version()}
    if reference and p.data_file is None:
        p.data_file = data_source(p.data["file"], p.errand)
    return reference, p.data_file, {}


def _object_pages(p: _Paging, set_, key, members, cell_text, labelled, legend, keys, looks, path) -> list[Page]:
    """Stage 6: an object's page in a cell (a heat map's, a page per member and variant)."""
    errand, settings, variants = p.errand, p.settings, p.variants
    short = path.rsplit("/", 1)[-1]
    rel = _place(p, key, short)
    name, config, output, root, numbers = _located(p, set_, rel)
    figure = p.claimed.get(path)
    override = override_of(figure.table if figure else None)
    here = layered(settings, page_keys(keys))             # a set's page keys over [plot]'s, a figure's over both (V163)
    if path in p.two_d:                                    # V87: a page per member and variant
        return [_heatmap(plan, full, *_located(p, set_, _place(p, key, f"{short}/{plan.point.name}")), here, override,
                         (p.style, p.base), key, _curve_fill(p, plan), set_)
                for plan in members for full in variants.get(plan.point.name, {}).get(path, [])]
    reference, source, provenance = _reference(p, override, here, short)
    band = _band_of(p, override, keys)
    line_groups = [g for g in labelled if not set(g) & set(band)]     # what tells a band curve from another
    named, blank = [g for g in legend[0] if not set(g) & set(band)], legend[1]     # what its entry names (V537)
    curves = [(plan, full) for plan in members for full in variants.get(plan.point.name, {}).get(path, [])]
    fill = _page_fill(p, [plan for plan, _ in curves] or members, cell_text)
    folded = _banded(curves, p.curve_groups, band, lambda q, f: variants[q.point.name][path].index(f))
    standins = p.standins
    folded = [(plan, full, members or ([(standins[f"{plan.point.name}__lo"], full), (standins[f"{plan.point.name}__hi"], full)]
                                       if f"{plan.point.name}__lo" in standins else []))
              for plan, full, members in folded]                     # a merged curve's own band: its edges
    envelope = f" ({', '.join(band)} envelope)" if band else ""
    page, override = page_settings(here, p.labels_from.get(path, path), name, output,
                                   reference is not None, fill=fill, child=override)
    if figure is not None and figure.type == "Scatter2D":
        page["markers"] = True                                       # V86
    page.update({"legend_key": legend[2]} if legend[2] and not band else {})    # V538: _written keeps it with legend.key
    page["run"] = p.errand.name or ""                                # round 32 C9: each file's Subject (and C3's {run})
    several = {plan.point.name for plan, _ in curves if len(variants[plan.point.name][path]) > 1}
    layer = merge_style(p.style, look_of(keys), look_of(override))
    return [_written(
        p, name, config, output, key, path, page, layer, folded,
        lambda plan, full, folded_members: _curve_label(errand, plan, named, _curve_fill(p, plan), blank)
        + (f" [{full.strip('/').split('/')[0].partition(':')[2]}]" if plan.point.name in several else "")
        + (envelope if folded_members else ""),
        lambda plan: {**_curve_look(errand, plan, line_groups, settings.get("looks")), **looks.get(plan.point.name, {})},
        override, keys, here, (set_, rel, root, numbers),
        data_entry={"yoda": str(source), "path": reference,
                    "label": canonical(fill(p.data.get("legend", "Data"))), **provenance} if reference else None,
        data_of=(source, reference) if reference else None, weight=figure.weight if figure else None,
        between=fill_between_of(errand, chosen("curves.between", [], [], (override, here)), folded, p.yodas, name, fill))]


def _overlay_pages(p: _Paging, figure) -> list[Page]:
    """Stage 7: an overlay figure's pages (V51), several objects of a point on one page, one in each of its cells."""
    errand, settings, variants = p.errand, p.settings, p.variants
    name, table = figure.name, figure.table
    paths = []
    for glob in figure.objects:
        found = [o for o in p.every if _matches(o, glob)]
        if not found:
            raise HeimdallError(f"figure '{figure.key}': '{glob}' matches no object of the points' YODAs",
                           where=f"{figure.where}.objects")
        if found[0] in p.two_d:
            raise HeimdallError(f"figure '{figure.key}': {found[0]} is a 2D object, which a heat map draws alone",
                           where=f"{figure.where}.objects", hint="an overlay draws 1D objects together")
        paths.append(found[0])
    labels = list(figure.labels) or [q.rsplit("/", 1)[-1] for q in paths]
    made = []
    for set_, key, members, cell_text, _, (labelled, blank, _), keys, _ in _cells(p, override_of(table)):
        rel = _place(p, key, name)
        full_name, config, output, root, numbers = _located(p, set_, rel)
        here = layered(settings, page_keys(keys))
        named = {}
        for plan in members:
            for path, label in zip(paths, labels):
                if path in variants.get(plan.point.name, {}):
                    named[(plan.point.name, variants[plan.point.name][path][0])] = canonical(_curve_fill(p, plan)(label))
        curves = [(plan, full) for plan in members for (point, full) in named if point == plan.point.name]
        band = _band_of(p, table, keys)
        line_groups = [g for g in labelled if not set(g) & set(band)]
        folded = _banded(curves, p.curve_groups, band, lambda q, f: f)    # V69, an overlay's own band
        envelope = f" ({', '.join(band)} envelope)" if band else ""
        page, override = page_settings(here, paths[0], full_name, output, False, child=table,
                                       fill=_page_fill(p, [plan for plan, _ in curves] or members, cell_text))
        if figure.type == "Scatter2D":
            page["markers"] = True                                       # V86
        layer = merge_style(p.style, look_of(keys), look_of(override))
        lines = {plan.point.name for plan, _, _ in folded}
        made.append(_written(
            p, full_name, config, output, key, f"/overlay/{name}", page, layer, folded,
            lambda plan, full, folded_members: named[(plan.point.name, full)]
            + (f", {label}" if len(lines) > 1 and (label := _curve_label(errand, plan, line_groups, _curve_fill(p, plan), blank))
               else "")
            + (envelope if folded_members else ""),
            lambda plan: {}, override, keys, here, (set_, rel, root, numbers), overlay=name, weight=figure.weight))
    return made


def _metric_of(override: dict, settings: dict) -> str:
    chosen_one = chosen("legend.metric", "none", "none", (override, settings))
    if chosen_one in ("none", DEFAULT, None):
        return ""
    return chosen_one


def _heatmap(plan, full: str, name: str, config: Path, output: Path, root: Path, numbers: Path, settings: dict,
             override: dict, styles: tuple[dict, dict], cell: str, fill, set_name: str) -> Page:
    """A heat map page (V87): one member's 2D object, its .plot labels (ZLabel, LogZ too), its figure's
    and [plot]'s titles; no ratio, data, voiding or calculated range: axes.x.range
    and axes.y.range only from its own figure (a 1D page's y is not a heat map's). `styles`: the run's style layers
    and base.toml."""
    style, base = styles
    labels = labels_of(full)
    page, override = page_settings(settings, full, name, output, False, fill=fill, child=override, own_ranges=True)
    right = [slot for slot, text in titles_of((override, settings), "").items() if slot in RIGHT_SLOTS and text]
    if right:
        raise HeimdallError(f"{name}: a heat map has no {right[0]}: its colour scale is on the right",
                            hint=f"set titles.{right[0]} = \"\" for this figure, or keep the text in a top slot")
    for slot in RIGHT_SLOTS:                     # the analysis's Title at titles.native: no right slot on a heat map
        page["titles"].pop(slot, None)
    page.update({"heatmap": True, "ratio": False, "z_label": canonical(fill(labels.get("ZLabel", ""))),
                 "logz": labels.get("LogZ") == "1"})
    layer = merge_style(style, look_of(override))
    for axis in "xy":
        if (scale := style_of(layer, base=base)["axes"][axis]["scale"]) in ("symlog", "logit"):
            raise HeimdallError(f'{name}: a heat map\'s {axis} axis is linear or log, not "{scale}"',
                                hint=f'set axes.{axis}.scale = "auto" for this figure')
    document = {"page": page, "style": layer, "curve": [{"yoda": str(yoda_of(plan)), "path": full, "point": plan.point.name,
                                                         "label": plan.point.name}]}
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(tomli_w.dumps(document), encoding="utf-8")
    rel = name.split("/", 1)[1] if set_name else name
    return Page(name, config, output, cell=cell, object=base_of(full), document=document, sources=[yoda_of(plan)],
                variants=[full], overrides={k for k, v in override.items() if v != DEFAULT},
                style=style_of(layer, base=base), set=set_name, rel=rel, root=root, numbers=numbers)
