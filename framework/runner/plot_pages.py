"""The pages (rank 4): one per `plot_points` cell and object, from the merged sweep, a figure's own cells and the
rest, the compared pages, the derived figures, a set's tables and the merged curves; titles and axis labels from
the analysis's Rivet .plot file (one label source, v1's D9), under a figure's own ([plot.figures.<figure>], V80)."""

from __future__ import annotations

import fnmatch
import json
import re
import tomli_w
from dataclasses import replace
from pathlib import Path

from . import hepfiles, plugins, schema
from .errors import HeimdallError
from .labels import canonical, labels_of
from .paths import cache_root, heimdall_root
from .plot_checks import (
    _banded, _curve_label, _curve_look, _errand_of, _errand_shown, axes_of, check_figures, endpoints, filler,
    override_of, page_settings, texts_of)
from .plot_data import (
    Member, _cached, _sha, base_of, convert, data_source, drawable, merge, objects_of, raws_of, root_name, yoda_of)
from .plot_figures import DEFAULT, Figure, Page, RIGHT_SLOTS, _matches, by_class, figures, group
from .plot_style import (
    _check_fills, base_style, chosen, errand_style, fill_between_of, for_root, look_of, merge_style, palette_of,
    scale_of, style_of, titles_of)
from .record import manifest_file
from .sweep import Group, chosen_points, group_key, group_labels, group_tag, set_cells, set_entries
from .tools import merge_files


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
    """Write the Paint config of every page from the points whose record is complete (drawable); returns the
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
    root = merge(sources, out_dir / f"{configuration.folder}.root", out_dir / "merged.sha256",
                 manifest_file(complete))
    classes = group(declared)
    drawn = [f for f in declared if f in classes["defined"] or f in classes["overlay"]] + derived_figures(declared)
    made = _pages(errand, complete, sources, root, drawn, page_groups, curve_groups, out_dir / documents if documents else out_dir,
                  here.plots, here.statistics, implicit=True, labels_from=_labels_from(declared, sources), notes=notes,
                  standins=standins)
    for figure in classes["merged"]:        # V82: points merged over an axis, for it alone
        members, yodas = _merged(errand, figure, complete, sources, page_groups + curve_groups, out_dir / "merged" / figure.name)
        kept = [g for g in curve_groups if not set(g) & set(figure.over)]
        root = merge(yodas, out_dir / "merged" / f"{figure.name}.root", out_dir / "merged" / f"{figure.name}.sha256")
        made += _pages(errand, members, yodas, root, [replace(figure, kind="defined")], page_groups, kept,
                       out_dir / documents if documents else out_dir, here.plots, here.statistics, implicit=False,
                       folder=figure.name, grouped=False)
    for figure in classes["scan"]:                                   # V85: a number per point against a quantity
        members, yodas = _scanned(errand, figure, complete, sources, page_groups + curve_groups, out_dir / "scan" / figure.name)
        kept = [g for g in curve_groups if figure.x not in g]
        root = merge(yodas, out_dir / "scan" / f"{figure.name}.root", out_dir / "scan" / f"{figure.name}.sha256")
        table = layered({"axes": {"x": {"label": figure.x}, "y": {"label": SCAN_LABELS.get(figure.y, figure.y.replace(":", " "))}}},
                        figure.table)
        made += _pages(errand, members, yodas, root, [replace(figure, kind="defined", objects=(f"/FIGURES/{figure.name}",),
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
    records/<A>/<E>/compare/<name>/ and results/<A>/<E>/compare/<name>/<backend>/."""
    members, yodas = [], {}
    for number, (c, plans) in enumerate(sets):
        label = figure.labels[number] if figure.labels else c.configuration.folder if c.own \
            else f"{_errand_shown(c.errand)} {c.configuration.folder}"
        sources = point_yodas(c.errand, plans)
        for plan in plans:
            name = f"{re.sub(r'[^A-Za-z0-9_.-]+', '_', c.ref)}_{plan.point.name}"
            members.append(replace(plan, point=replace(plan.point, name=name, choice={**plan.point.choice, CONFIGURATION: number}),
                                   context={**plan.context, "curve_label": label, **({} if c.errand is errand else {"errand": c.errand})}))
            yodas[name] = sources[plan.point.name]
    first = next(plans[0] for c, plans in sets if c.errand is errand)    # this run's folder (V88)
    out_dir, res_dir = first.folders.compare(figure.name)
    page_groups, curve_groups = axes_of(sets[0][0].configuration)
    root = merge(yodas, out_dir / f"{figure.name}.root", out_dir / "merged.sha256")
    return _pages(errand, members, yodas, root, [replace(figure, kind="defined")], page_groups,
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


def _pages(errand, complete: list, yodas: dict, merged: Path, declared: list, page_groups: list, curve_groups: list,
           out_dir: Path, plots_dir: Path, stats_dir: Path, *, implicit: bool, folder: str = "",
           labels_from: dict | None = None, grouped: bool = True, notes: list | None = None,
           set_name: str = "totality", standins: dict | None = None) -> list[Page]:
    """The pages of these figures from these members (a point, or a merged figure's stand-in: its name
    is its directory in `merged`, the ROOT file of their YODAs `yodas`). `implicit`: [plot].objects's
    pages too. `folder`: the figure's own, between the cell and the object. `grouped`: the members may be
    paged by `sets` and `split` (V159, V163); a merged, scan or compare figure's stand-ins page by plot_points.
    `notes`: what the sets say (an axis they page by themselves, a reference matching nothing). V164: a page is
    drawn into <plots_dir>/<set>/<backend>/<cell>/<object> (`set_name` with no [plot].sets: totality; "" none, a
    compare figure's), its numbers into <stats_dir>/<set>/, its document into <out_dir>/<set>/."""
    settings = errand.plot
    variants: dict[str, dict[str, list[str]]] = {}      # member → base path → its full paths
    standins = standins or {}                              # set-merge: the curves of `merge` entries, drawn by their sets
    everyone = [*complete, *standins.values()]
    raws = {plan.point.name: raws_of(yodas[plan.point.name]) for plan in everyone}
    two_d: set[str] = set()                                # V87: heat maps, a page per member
    for plan in everyone:
        for full in objects_of(yodas[plan.point.name]):
            variants.setdefault(plan.point.name, {}).setdefault(base_of(full), []).append(full)
        for full in hepfiles.objects_2d(yodas[plan.point.name]):
            variants.setdefault(plan.point.name, {}).setdefault(base_of(full), []).append(full)
            two_d.add(base_of(full))
    objects = list(dict.fromkeys(b for plan in complete for b in variants.get(plan.point.name, {})))     # the points' pages
    every = list(objects)                                  # a figure may name any object, drawn alone or not

    def fulls(o):
        return [f for v in variants.values() for f in v.get(o, [])]

    wanted = settings.get("objects", [])                   # the implicit figure: defined pages of these
    wanted = [] if wanted == DEFAULT else wanted
    if not implicit:
        objects = []
    elif wanted:
        objects = [o for o in objects if any(fnmatch.fnmatch(o, g) or any(fnmatch.fnmatch(f, g) for f in fulls(o))
                                             for g in wanted)]
        if not objects:
            raise HeimdallError(f"[plot].objects {wanted} match no object of the points' YODAs",
                           where=f"{errand.path}: [plot].objects")
    claimed: dict[str, Figure] = {}                        # a declared defined figure takes its objects' pages
    for figure in group(declared)["defined"]:
        found = [o for o in every if any(_matches(o, g, fulls(o)) for g in figure.objects)]
        if not found:
            raise HeimdallError(f"figure '{figure.key}': {list(figure.objects)} match no object of the points' YODAs",
                           where=f"{figure.where}.objects")
        for o in found:
            if o in claimed:
                raise HeimdallError(f"figures '{claimed[o].key}' and '{figure.key}' both make the pages of {o}",
                               where=f"{figure.where}.objects",
                               hint="one recipe per page: narrow a glob; what every page shares goes in [plot]")
            claimed[o] = figure
    objects = [o for o in every if o in objects or o in claimed]

    # data.use = false (V44): the [plot.data] table stays but is not drawn; a ratio then divides by
    # each page's first curve, the first value of its curve axis. A figure may set it, and band, for its own
    data = settings.get("data", {})
    data_file = source = None

    def band_of(override, keys=None) -> list:
        return list(chosen("curves.band", [], [], (override, keys or {}, settings)) or [])

    by_page: dict[str, list] = {}
    for plan in complete:                                  # a member of another run reads its own quantities (V88)
        key = "_".join(group_tag(_errand_of(errand, plan).quantities, g, plan.point.choice) for g in page_groups)
        by_page.setdefault(key, []).append(plan)

    style, base = errand_style(errand), base_style()
    known = {plan.point.name: texts_of(_errand_of(errand, plan), plan, ", ".join(
                 label for g in page_groups for label in group_labels(_errand_of(errand, plan).quantities, g, plan.point.choice)))
             for plan in everyone}
    where = f"{errand.path}: [plot]"

    def page_fill(plans, cell: str | None = None):
        texts = {p.point.name: known[p.point.name] if cell is None else {**known[p.point.name], "cell": cell} for p in plans}
        return filler(list(texts.values()), where)

    palette = palette_of(style_of(style, base=base).get("curves", {}).get("palette", []))

    def cells(override) -> list[tuple[str, str, list, str | None, list, dict, dict]]:
        """V159, V163, V164: the pages' cells, (set, key within it, members, {cell}'s text or None, the groups that
        label their curves, the set's page keys, each curve's look by point name): by plot_points (curves by the
        curve axes; the set `set_name`), or by [plot].sets; each cut by split. A V159 set's or a cut's curves are
        labelled by the quantities that differ on it; a V163 set's by its curve axes that differ (set_cells)."""
        tables = (override, settings)
        wanted = chosen("sets", [], [], tables) if grouped else []
        if wanted in (DEFAULT, None):
            wanted = []
        made = []                                     # (set, key, members, text, labelled or None, keys, looks)
        drawing = settings.get("draw") if not override.get("sets") else None    # V167: [plot].draw, --sets
        if wanted:
            for spec in set_entries(wanted, f"{where}.sets"):
                if drawing not in (None, DEFAULT) and spec.name not in drawing:
                    continue
                if spec.axes:                         # V163: a cell per combination of its page axes
                    found, said = set_cells(errand, complete, spec, palette_of(merge_style({"curves": {"palette": palette}},
                                                                                look_of(spec.keys))["curves"]["palette"]),
                                            looked=set(settings.get("looks") or {}))
                    if notes is not None:
                        notes.extend(said)
                    made += [(spec.name, c.key, [standins[m.point.name] if isinstance(m, Group) else m for m in c.members],
                              c.text, c.labelled, spec.keys, c.looks) for c in found]
                    continue
                picked = []
                for selector in spec.selectors:
                    try:
                        found = chosen_points(errand, complete, selector, f"{where}.sets")
                    except HeimdallError:                  # its points are not complete (plan time names a typo)
                        found = []
                    picked += [m for m in found if m not in picked]
                name = spec.name
                if name.startswith("#"):
                    name = picked[0].point.name if picked else name[1:]
                if picked:
                    made.append((name, "", picked, name, None, spec.keys, {}))
        else:
            made = [(set_name, key, members, None, curve_groups, {}, {}) for key, members in by_page.items()]
        cut = []
        for set_, key, members, text, labelled, keys, looks in made:
            split = int(chosen("split", 0, 0, (override, keys, settings)) or 0) if grouped else 0
            if not split:
                cut.append((set_, key, members, text, labelled, keys, looks, False))
                continue
            cut += [(set_, f"{key}-{i}" if key else f"part{i}", members[at:at + split], text, labelled, keys, looks, True)
                    for i, at in enumerate(range(0, len(members), split), start=1)]
        every = page_groups + curve_groups
        out = []
        for set_, key, members, text, labelled, keys, looks, was_cut in cut:
            if labelled is None or (was_cut and labelled is curve_groups):
                differ = [g for g in every if len({group_key(g, m.point.choice) for m in members}) > 1]
                labelled = differ or every
            out.append((set_, key, members, text, labelled, keys, looks))
        return out

    def located(set_: str, rel: str) -> tuple[str, Path, Path, Path, Path]:
        """A page's name, document, output (Paint's), its set's folder and statistics folder (V164)."""
        name = f"{set_}/{rel}" if set_ else rel
        root = plots_dir / set_ if set_ else plots_dir
        return name, out_dir / f"{name}.toml", root / "root" / rel, root, stats_dir / set_ if set_ else stats_dir

    def curve_fill(plan):
        return filler([known[plan.point.name]], where)

    def place(key, stem):
        return "/".join(part for part in (key, folder, stem) if part)

    def written(name, config, output, cell, object_, page, layer, folded, label_of, look_of, override, keys, here, place_,
                data_entry=None, data_of=None, overlay="", weight=None, between=()) -> Page:
        """A page's document from its curves (V170: one for the defined and the overlay pages): each curve's file,
        object, raw entries, label (`label_of`), look (`look_of`) and band; its data; written, and its Page."""
        set_, rel, root, numbers = place_
        document = {"page": page, "style": layer, "curve": [
            {"file": str(merged), "object": f"{plan.point.name}/{root_name(full)}",
             **({"raw": f"{plan.point.name}/RAW/{root_name(full)}"} if "/RAW" + full in raws[plan.point.name] else {}),
             "label": label_of(plan, full, folded_members),
             **({"style": look} if (look := look_of(plan)) else {}),
             **({"band": [{"file": str(merged), "object": f"{m.point.name}/{root_name(f)}"} for m, f in folded_members]}
                if folded_members else {})}
            for plan, full, folded_members in folded]}
        if data_entry:
            document["data"] = data_entry
        if between:
            document["fill_between"] = list(between)
        whole = style_of(layer, base=base)
        document["page"] = {**page, **{f"log{axis}": scale_of(document, axis, whole) == "log" for axis in "xy"}}
        # (the scale resolved: the statistics read log x from the page)
        _check_fills(name, document, whole)
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(tomli_w.dumps(for_root(document)), encoding="utf-8")
        return Page(name=name, config=config, output=output, cell=cell, object=object_, document=document, weight=weight,
                    sources=[yodas[plan.point.name] for plan, _, _ in folded], variants=[full for _, full, _ in folded],
                    bands=[[(yodas[m.point.name], f) for m, f in ms] for _, _, ms in folded], data=data_of,
                    overrides={k for k, v in {**keys, **override}.items() if v != DEFAULT},
                    style=style_of(layer, base=base), metric=_metric_of(override, here), overlay=overlay,
                    set=set_, rel=rel, root=root, numbers=numbers,
                    merged={plan.point.name: plan.context["members"] for plan, _, _ in folded if "members" in plan.context},
                    runs={plan.point.name: plan.context["run"] for plan, _, _ in folded if plan.context.get("run")})

    for figure in declared:                                # what a figure draws is what its objects are
        mine = [o for o in objects if claimed.get(o) is figure]           # only a defined figure claims objects
        flat = [o for o in mine if o not in two_d]
        if figure.type == "HeatMap" and flat:
            raise HeimdallError(f"figure '{figure.key}' is a HeatMap, and {flat[0]} is a 1D object", where=f"{figure.where}.type",
                           hint="a heat map draws a 2D object; leave type out to draw each as it is")
        if figure.type in ("Hist1D", "Scatter2D") and set(mine) & two_d:
            raise HeimdallError(f"figure '{figure.key}' is a {figure.type}, and {sorted(set(mine) & two_d)[0]} is a 2D object",
                           where=f"{figure.where}.type", hint='a 2D object is drawn as a heat map: type = "HeatMap", or leave it out')

    made = []
    own = {o: f for o, f in claimed.items() if o in objects and ({"sets", "split"} & set(f.table))}   # a figure's own cells
    def chosen_objects(keys, path) -> bool:
        """A set's own objects (V163): its pages are of these alone."""
        return not keys.get("objects") or any(_matches(path, g, fulls(path)) for g in keys["objects"])

    todo = [(*cell, path) for cell in cells({}) for path in objects if path not in own and chosen_objects(cell[5], path)]
    todo += [(*cell, path) for path, f in own.items() for cell in cells(override_of(f.table)) if chosen_objects(cell[5], path)]
    for set_, key, members, cell_text, labelled, keys, looks, path in todo:
        short = path.rsplit("/", 1)[-1]
        rel = place(key, short)
        name, config, output, root, numbers = located(set_, rel)
        figure = claimed.get(path)
        override = override_of(figure.table if figure else None)
        here = layered(settings, page_keys(keys))         # a set's page keys over [plot]'s, a figure's over both (V163)
        if path in two_d:                                  # V87: a page per member and variant
            made += [_heatmap(plan, full, *located(set_, place(key, f"{short}/{plan.point.name}")), here, override,
                              merged, (style, base), key, curve_fill(plan), set_)
                     for plan in members for full in variants.get(plan.point.name, {}).get(path, [])]
            continue
        drawn = data if chosen("data.use", True, True, (override, here)) is not False else {}
        reference = drawn.get("map", {}).get(short) if drawn else None
        if reference and data_file is None:                # converted once, when a page draws it
            source = data_source(data["file"], errand)
            data_file = convert(source, cache_root() / errand.assignment / "datasets" / f"{source.stem}.root")   # V149, V164
        band = band_of(override, keys)
        line_groups = [g for g in labelled if not set(g) & set(band)]     # what tells a band curve from another
        curves = [(plan, full) for plan in members for full in variants.get(plan.point.name, {}).get(path, [])]
        fill = page_fill([plan for plan, _ in curves] or members, cell_text)
        folded = _banded(curves, curve_groups, band, lambda p, f: variants[p.point.name][path].index(f))
        folded = [(plan, full, members or ([(standins[f"{plan.point.name}__lo"], full), (standins[f"{plan.point.name}__hi"], full)]
                                           if f"{plan.point.name}__lo" in standins else []))
                  for plan, full, members in folded]                     # a merged curve's own band: its edges
        envelope = f" ({', '.join(band)} envelope)" if band else ""
        page, override = page_settings(here, (labels_from or {}).get(path, path), name, output,
                                       reference is not None, fill=fill, child=override)
        if figure is not None and figure.type == "Scatter2D":
            page["markers"] = True                                       # V86
        several = {plan.point.name for plan, _ in curves if len(variants[plan.point.name][path]) > 1}
        layer = merge_style(style, look_of(keys), look_of(override))
        made.append(written(
            name, config, output, key, path, page, layer, folded,
            lambda plan, full, folded_members: _curve_label(errand, plan, line_groups, curve_fill(plan))
            + (f" [{full.strip('/').split('/')[0].partition(':')[2]}]" if plan.point.name in several else "")
            + (envelope if folded_members else ""),
            lambda plan: {**_curve_look(errand, plan, line_groups, settings.get("looks")), **looks.get(plan.point.name, {})},
            override, keys, here, (set_, rel, root, numbers),
            data_entry={"file": str(data_file), "object": root_name(reference),
                        "label": canonical(fill(data.get("legend", "Data")))} if reference else None,
            data_of=(source, reference) if reference else None, weight=figure.weight if figure else None,
            between=fill_between_of(errand, chosen("curves.between", [], [], (override, here)), folded, yodas, name, fill)))

    for figure in group(declared)["overlay"]:                      # V51: several objects of a point on one page
        name, table = figure.name, figure.table
        paths = []
        for glob in figure.objects:
            found = [o for o in every if _matches(o, glob)]
            if not found:
                raise HeimdallError(f"figure '{figure.key}': '{glob}' matches no object of the points' YODAs",
                               where=f"{figure.where}.objects")
            if found[0] in two_d:
                raise HeimdallError(f"figure '{figure.key}': {found[0]} is a 2D object, which a heat map draws alone",
                               where=f"{figure.where}.objects", hint="an overlay draws 1D objects together")
            paths.append(found[0])
        labels = list(figure.labels) or [p.rsplit("/", 1)[-1] for p in paths]
        for set_, key, members, cell_text, labelled, keys, _ in cells(override_of(table)):
            rel = place(key, name)
            full_name, config, output, root, numbers = located(set_, rel)
            here = layered(settings, page_keys(keys))
            named = {}
            for plan in members:
                for path, label in zip(paths, labels):
                    if path in variants.get(plan.point.name, {}):
                        named[(plan.point.name, variants[plan.point.name][path][0])] = canonical(curve_fill(plan)(label))
            curves = [(plan, full) for plan in members for (point, full) in named if point == plan.point.name]
            band = band_of(table, keys)
            line_groups = [g for g in labelled if not set(g) & set(band)]
            folded = _banded(curves, curve_groups, band, lambda p, f: f)          # V69, an overlay's own band
            envelope = f" ({', '.join(band)} envelope)" if band else ""
            page, override = page_settings(here, paths[0], full_name, output, False, child=table,
                                           fill=page_fill([plan for plan, _ in curves] or members, cell_text))
            if figure.type == "Scatter2D":
                page["markers"] = True                                       # V86
            layer = merge_style(style, look_of(keys), look_of(override))
            lines = {plan.point.name for plan, _, _ in folded}
            made.append(written(
                full_name, config, output, key, f"/overlay/{name}", page, layer, folded,
                lambda plan, full, folded_members: named[(plan.point.name, full)]
                + (f", {_curve_label(errand, plan, line_groups, curve_fill(plan))}" if len(lines) > 1 else "")
                + (envelope if folded_members else ""),
                lambda plan: {}, override, keys, here, (set_, rel, root, numbers), overlay=name, weight=figure.weight))
    return made


def _metric_of(override: dict, settings: dict) -> str:
    chosen_one = chosen("legend.metric", "none", "none", (override, settings))
    if chosen_one in ("none", DEFAULT, None):
        return ""
    return chosen_one


def _heatmap(plan, full: str, name: str, config: Path, output: Path, root: Path, numbers: Path, settings: dict,
             override: dict, merged: Path, styles: tuple[dict, dict], cell: str, fill, set_name: str) -> Page:
    """A heat map page (V87): one member's 2D object, its .plot labels (ZLabel, LogZ too), its figure's
    and [plot]'s titles, coloured by Paint; no ratio, data, voiding or calculated range: axes.x.range
    and axes.y.range only from its own figure (a 1D page's y is not a heat map's). `styles`: the run's style layers
    and base.toml."""
    style, base = styles
    labels = labels_of(full)
    page, override = page_settings(settings, full, name, output, False, fill=fill, child=override, own_ranges=True)
    right = [slot for slot, text in titles_of((override, settings), "").items() if slot in RIGHT_SLOTS and text]
    if right:
        raise HeimdallError(f"{name}: a heat map has no {right[0]}: its colour scale is on the right",
                            hint=f"set titles.{right[0]} = \"\" for this figure, or keep the text in a top slot")
    page.update({"heatmap": True, "ratio": False, "z_label": canonical(fill(labels.get("ZLabel", ""))),
                 "logz": labels.get("LogZ") == "1"})
    layer = merge_style(style, look_of(override))
    for axis in "xy":
        if (scale := style_of(layer, base=base)["axes"][axis]["scale"]) in ("symlog", "logit"):
            raise HeimdallError(f'{name}: a heat map\'s {axis} axis is linear or log, not "{scale}"',
                                hint=f'set axes.{axis}.scale = "auto" for this figure')
    document = {"page": page, "style": layer, "curve": [{"file": str(merged), "object": f"{plan.point.name}/{root_name(full)}",
                                                         "label": plan.point.name}]}
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(tomli_w.dumps(for_root(document)), encoding="utf-8")
    rel = name.split("/", 1)[1] if set_name else name
    return Page(name, config, output, cell=cell, object=base_of(full), document=document, sources=[yoda_of(plan)],
                variants=[full], overrides={k for k, v in override.items() if v != DEFAULT},
                style=style_of(layer, base=base), set=set_name, rel=rel, root=root, numbers=numbers)
