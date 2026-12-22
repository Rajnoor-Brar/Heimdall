"""One job: a Run's page sets, `[plot].sets` read into pages (rank 1), V159, V163: each set's spec (`set_entries`,
`SetSpec`) with its curve looks and colours and its merge entries (`MergeEntry`), and its batches (`set_batches`)."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field, replace

from core.primitives import palettes, values
from . import schema
from core.primitives.errors import HeimdallError, did_you_mean
from .sweep import SHARDS, Listed, Point, axes, group_key, label_of, split_axes, tag_of


# ── page sets (V159): pages of chosen points, whatever the plot axes; V163: of axes, as products ─────────

#: Names a set may not have (V164): older drawings' backend folders, in plots/<set>/ (and older layouts' in plots/).
RESERVED_SETS = ("root", "mpl", "yoda", "statistics")
#: An older drawing's backend folders in a set's folder (before round 24): read by nothing, kept by a drawing, listed by
#: heimdall u-rec clean.
OLDER_DRAWINGS = ("root", "mpl", "yoda")


#: A set table's own keys (V163); the rest are [plot] page keys, for its pages.
SET_KEYS = ("name", "points", "where", "pages", "curves", "merge", "reference", "look", "ranking", "stats")


#: The line styles a curve may take (Paint's, the deleted src/Apps/Paint/Page.hh), in the order a look's line axis
#: takes them.
CURVE_LINES = ("solid", "dashed", "dotted", "dashdot")


#: What a curve's fill reaches down to (framework/schemas/style/base.toml's curves.fill): nothing, y = 0, the frame's bottom.
CURVE_FILLS = ("none", "zero", "axis")

#: How a fill is drawn (round 28 P5b.3): solid, its outline alone, or hatched in a pattern of matplotlib's marks.
HATCHES = "/\\|-+xoO.*"


#: The fill styles' words, for a hint.
FILL_STYLES = f"solid | outline | hatch:<pattern> | solid+hatch:<pattern>, a pattern of {HATCHES}"


def fill_style_ok(value) -> bool:
    """solid | outline | hatch:<pattern> | solid+hatch:<pattern> (round 47: the fill under the hatch), the pattern of
    HATCHES' marks (repeated for density: "hatch://")."""
    if value in ("solid", "outline"):
        return True
    if not isinstance(value, str):
        return False
    pattern = value.removeprefix("solid+").removeprefix("hatch:") if value.startswith(("hatch:", "solid+hatch:")) else ""
    return bool(pattern) and set(pattern) <= set(HATCHES)


#: A look's keys: its line's, then its fill's, then its hatch's (round 47).
LOOK_KEYS = ("colour", "line", "width", "alpha", "fill", "fill_alpha", "fill_colour", "fill_style", "hatch_colour",
             "hatch_alpha", "hatch_width")


#: Every drawn colour, in both backends: #rrggbb, or #rrggbbaa with an alpha.
COLOUR = palettes.COLOUR                  # "#rrggbb" or "#rrggbbaa": one pattern, the palettes'


COLOUR_HINT = 'write it as "#rrggbb", or "#rrggbbaa" with an alpha'


def is_colour(value) -> bool:
    return isinstance(value, str) and COLOUR.fullmatch(value) is not None


def check_curve_style(look, where: str) -> None:
    """A quantity value's curve look (V67): colour (COLOUR), line, width (points), alpha (its line's, 0 to 1, over its
    colour's own); its fill (CURVE_FILLS),
    fill_alpha (0 to 1), fill_colour (a colour; the curve's own when left out) and fill_style (`fill_style_ok`); its
    hatch's hatch_colour (the fill's when left out), hatch_alpha (its line's when left out) and hatch_width (points);
    "default" for a key is the
    style's, as if left out."""
    if not isinstance(look, dict):
        raise HeimdallError(f"a style is a table, {{ {', '.join(LOOK_KEYS)} }}", where=where)
    for key, value in look.items():
        if value == schema.DEFAULT:
            continue
        number = isinstance(value, (int, float)) and not isinstance(value, bool)
        if key in ("colour", "fill_colour", "hatch_colour"):
            ok = is_colour(value)
        elif key == "line":
            ok = value in CURVE_LINES
        elif key in ("width", "hatch_width"):
            ok = number and value > 0
        elif key == "fill":
            ok = value in CURVE_FILLS
        elif key == "fill_style":
            ok = fill_style_ok(value)
        elif key in ("alpha", "fill_alpha", "hatch_alpha"):
            ok = number and 0 <= value <= 1
        else:
            raise HeimdallError(f"a style has no key '{key}'", where=where, hint=did_you_mean(key, list(LOOK_KEYS))
                           or f"its keys: {', '.join(LOOK_KEYS)}")
        if not ok:
            raise HeimdallError(f"style {key} = {value!r} is not one", where=where,
                           hint={"colour": COLOUR_HINT, "fill_colour": COLOUR_HINT, "hatch_colour": COLOUR_HINT,
                                 "line": " | ".join(CURVE_LINES), "width": "a number of points > 0",
                                 "hatch_width": "a number of points > 0", "fill": " | ".join(CURVE_FILLS),
                                 "alpha": "a number from 0 (clear) to 1 (opaque)",
                                 "fill_alpha": "a number from 0 (clear) to 1 (opaque)",
                                 "hatch_alpha": "a number from 0 (clear) to 1 (opaque)",
                                 "fill_style": FILL_STYLES}[key])


#: What a merge entry may carry besides its quantity.
MERGE_KEYS = ("how", "label", "tag", "band", "settings")


MERGE_KEY = "merge"           # the set's key, a contract word


#: How an entry's curves become one: `combine` pools the points' statistics (rivet-merge -e); any other is a mean of
#: stats.means.REGISTRY, taken bin by bin; `linear` by default.
MERGE_COMBINE = "combine"


MERGE_BANDS = (False, "minmax", "std")


@dataclass
class MergeEntry:
    """One entry of a set's `merge` (set-merge): a quantity's values (`what`, a filter's value) merged into one curve by
    `how`, labelled `label`, named `tag`, with a `band` (False, "minmax" or "std")."""
    quantity: str
    what: object = "all"
    how: str = "linear"
    label: str = ""
    tag: str = ""
    band: object = False
    settings: dict = field(default_factory=dict)        # the mean's own (`floor`, `alpha`, …), checked against it


def _merge_shape(merge, where: str) -> list[MergeEntry]:
    """A set's `merge` as written: a table or a list of tables, each one quantity's filter beside `how`, `label`, `tag` and
    `band`. The shapes are checked here, the quantity and its values by check_set."""
    from stats import means
    entries = [merge] if isinstance(merge, dict) else merge
    if not isinstance(entries, list) or not entries:
        raise HeimdallError("a set's merge is an entry, { quantity = … }, or a list of them", where=where,
                            hint='merge = [{ events = "all", how = "combine" }, { pdf = ["a", "b"], label = "Both" }]')
    out = []
    for k, entry in enumerate(entries, start=1):
        at = f"{where}[{k}]"
        if not isinstance(entry, dict):
            raise HeimdallError("a merge entry is a table: { quantity = what, how = …, label = …, tag = …, band = … }", where=at)
        named = [key for key in entry if key not in MERGE_KEYS]
        if len(named) != 1:
            raise HeimdallError("an entry of the set names one quantity" + (f", not {len(named)}" if named else ""), where=at,
                                hint=f"{{ pdf = [\"a\", \"b\"], how = \"linear\" }}; its other keys: {', '.join(MERGE_KEYS)}")
        how = entry.get("how", "linear")
        known = [MERGE_COMBINE, *means.REGISTRY]
        if how not in known:
            raise HeimdallError(f"no way to join curves called '{how}'", where=f"{at}.how",
                                hint=did_you_mean(str(how), known) or f"how: {', '.join(known)}")
        for key in ("label", "tag"):
            if key in entry and not (isinstance(entry[key], str) and entry[key]):
                raise HeimdallError(f"an entry's {key} is a string", where=f"{at}.{key}")
        if "tag" in entry and entry["tag"] != re.sub(r"[^A-Za-z0-9._+-]+", "-", entry["tag"]):
            raise HeimdallError(f"a curve's tag is letters, digits and . _ + - ({entry['tag']!r})", where=f"{at}.tag")
        band = entry.get("band", False)
        if band not in MERGE_BANDS or band is True:
            raise HeimdallError(f"a merge band is false, \"minmax\" or \"std\", not {band!r}", where=f"{at}.band")
        given = entry.get("settings", {})
        if not isinstance(given, dict):
            raise HeimdallError("an entry's settings are a table: { floor = 1e-6 }", where=f"{at}.settings")
        allowed = () if how == MERGE_COMBINE else means.REGISTRY[how].settings
        if given and (how == MERGE_COMBINE or set(given) - set(allowed)):
            bad = sorted(set(given) - set(allowed))[0]
            raise HeimdallError(f"{how} takes no setting '{bad}'", where=f"{at}.settings",
                                hint=("its settings: " + ", ".join(allowed)) if allowed else f"{how} has none")
        what = _filter_shape({named[0]: entry[named[0]]}, at)[named[0]]
        out.append(MergeEntry(named[0], what, how, entry.get("label", ""), entry.get("tag", ""), band, dict(given)))
    return out


@dataclass
class SetSpec:
    """One entry of [plot].sets. V159's: a folder of the points its selectors name, in their order. V163's
    table: `pages`, a filter whose keys are the page axes (a batch per combination of their values among
    the set's points), and `curves`, a filter or a list of them (the union, in order); a filter is
    {quantity: what}, every combination of its quantities' values (an outer product). `pages = "none"` (or
    [] or {}: V178) is no page axis at all: a page per object, every curve on it."""
    name: str                                   # its folder
    selectors: list = field(default_factory=list)   # V159's points
    pages: dict | None = None                   # quantity → its matcher (the raw value); {}: none; None: unset
    curves: list = field(default_factory=list)  # filters
    merge: list = field(default_factory=list)   # MergeEntry: the quantities whose values become one curve
    reference: dict | None = None               # a filter: the curve moved first on each page
    look: object = None                         # {"colour": q, "line": q}, "palette", or None (automatic)
    ranking: dict = field(default_factory=dict) # [ranking] keys for this set's pages, over the errand's
    keys: dict = field(default_factory=dict)    # the [plot] page keys it sets for its pages
    stats: str = ""                             # the stat set its pages read their numbers from (round 50 P1.1)
    where: str = ""                             # where it is written, for its errors
    held: dict = field(default_factory=dict)    # its `where`, a filter: the points it keeps, neither paged nor named
    page_groups: list = field(default_factory=list)  # `pages` as a list of filters: each makes its batches in turn

    @property
    def axes(self) -> bool:
        """It names its axes (V163): its pages are batches of them, an axis it does not name is paged."""
        return self.pages is not None or bool(self.curves) or bool(self.merge) or bool(self.held)


def set_page_keys() -> tuple[str, ...]:
    """What a set table may set for its pages (V163): [plot]'s page keys but sets (its tables, `axes`, `curves`, …,
    with theirs), and objects."""
    return tuple(k for k, e in schema.keys("plot").items() if e.get("page") and k != "sets") + ("objects",)


def set_entries(sets, where: str) -> list[SetSpec]:
    """[plot].sets as SetSpecs, in order: a selector alone names its folder (`"pdf=X"` → `pdf-X`, an index
    the point's own name later), a list is `set<k>` (its place), a table its `name` (`set<k>` when it has
    none), and a table's page keys as a figure's are. The named form (V167), `[plot.sets.<name>]`, is a table
    of them: each a set table, or a selector or list of them, named by its key. Shapes are checked here; what
    the selectors and filters match is chosen_points', resolve's and check_set's."""
    page_keys = set_page_keys()
    if isinstance(sets, dict):
        entries = []
        for name, entry in sets.items():
            if isinstance(entry, dict):
                if "name" in entry and entry["name"] != name:
                    raise HeimdallError(f"[plot.sets.{name}] is named by its key: it takes no name", where=f"{where}.{name}.name")
                entries.append({**entry, "name": name})
            else:
                entries.append({"name": name, "points": entry if isinstance(entry, list) else [entry]})
        sets = entries
    out = []
    for k, entry in enumerate(sets or [], start=1):
        at = f"{where}[{k}]"
        spec = SetSpec("", where=at)
        if isinstance(entry, dict):
            unknown = sorted(set(entry) - set(SET_KEYS) - set(page_keys))
            if unknown:
                raise HeimdallError(f"a set takes no '{unknown[0]}'", where=at,
                               hint=did_you_mean(unknown[0], [*SET_KEYS, *page_keys]) or
                               f"a set's keys: {', '.join(SET_KEYS)}, and [plot]'s page keys")
            name = entry.get("name", f"set{k}")
            if not isinstance(name, str) or not name:
                raise HeimdallError("a set's name is its folder: a string", where=f"{at}.name")
            selectors = entry.get("points", [])
            if not isinstance(selectors, list):
                raise HeimdallError("a set's points are a list of selectors", where=f"{at}.points")
            if isinstance(entry.get("pages"), list) and entry["pages"]:   # a list of filters, each its batches in turn
                spec.page_groups = [_pages_shape(g, f"{at}.pages[{i}]") for i, g in enumerate(entry["pages"], 1)]
                if {} in spec.page_groups:
                    raise HeimdallError("a list of pages is of filters: \"none\" is the set's pages alone", where=f"{at}.pages")
                spec.pages = {q: what for g in spec.page_groups for q, what in g.items()}   # every page axis, for the checks
            else:
                spec.pages = _pages_shape(entry["pages"], f"{at}.pages") if "pages" in entry else None
            spec.held = _filter_shape(entry["where"], f"{at}.where") if "where" in entry else {}
            curves = entry.get("curves", [])
            curves = [curves] if isinstance(curves, dict) else curves
            if not isinstance(curves, list):
                raise HeimdallError("a set's curves are a filter, { quantity = … }, or a list of them", where=f"{at}.curves")
            spec.curves = [_filter_shape(c, f"{at}.curves[{i}]", styled=True) for i, c in enumerate(curves, start=1)]
            spec.merge = _merge_shape(entry["merge"], f"{at}.merge") if "merge" in entry else []
            spec.reference = _filter_shape(entry["reference"], f"{at}.reference") if "reference" in entry else None
            spec.look = _look_shape(entry["look"], f"{at}.look") if "look" in entry else None
            spec.ranking = dict(entry.get("ranking") or {})
            spec.stats = entry.get("stats", "")
            if not isinstance(spec.stats, str):
                raise HeimdallError("a set's stats names one stat set: a string", where=f"{at}.stats")
            # a set is an entry of [plot].sets, a value and not a table of the tree: its ranking and page keys are checked here
            schema.check(spec.ranking, "ranking", f"{at}.ranking")
            spec.keys = {key: value for key, value in entry.items() if key not in SET_KEYS}
            schema.walk_page(spec.keys, at, page_keys)
            if not selectors and not spec.axes:
                raise HeimdallError("a set names its points: points = […], pages = { … } or curves = { … }", where=at,
                               hint='{ name = "lo", pages = { generator = "all" }, curves = { pdf = ["a", "b"] } }')
            if not spec.axes and (spec.reference or spec.look):
                raise HeimdallError("reference and look are a set's with pages or curves", where=at,
                               hint="a set of points alone draws them in the order named: the first is the reference")
            named = set(spec.pages or {}) & {q for c in spec.curves for q in c}
            if named:
                raise HeimdallError(f"a set names {sorted(named)[0]} in both pages and curves", where=at,
                               hint="an axis makes pages or curves, not both")
            roles = [*(spec.pages or {}), *(q for c in spec.curves for q in c)]
            for q in spec.held:
                if q in roles or q in {m.quantity for m in spec.merge}:
                    raise HeimdallError(f"a set names {q} in where and in {'pages' if q in (spec.pages or {}) else 'curves' if q in roles else 'merge'}: "
                                        "a quantity has one role in a set", where=f"{at}.where",
                                        hint="where keeps points by it; pages, curves and merge draw by it")
            for q in dict.fromkeys(m.quantity for m in spec.merge):
                if q in roles:
                    raise HeimdallError(f"a set names {q} in merge and in {'pages' if q in (spec.pages or {}) else 'curves'}",
                                        where=at, hint="an axis makes pages, curves or one merged curve: one role")
        elif isinstance(entry, list):
            name, selectors = f"set{k}", entry
            if not selectors:
                raise HeimdallError("a set names at least one point", where=at)
        else:
            name, selectors = None, [entry]
        for item in selectors:
            if isinstance(item, bool) or not isinstance(item, (int, str)) or item == "" or (isinstance(item, int) and item < 1):
                raise HeimdallError("a set's points are 1-based indices, names, globs, tags, \"quantity=tag\" or \"all\"",
                               where=at, hint=f"got {item!r}")
        if name is None:
            name = re.sub(r"[^A-Za-z0-9._+-]+", "-", str(entry)).strip("-") or f"set{k}"
            name = f"#{entry}" if isinstance(entry, int) else name      # the point's name, once it is known
        if "/" in name or name in (".", "..", "index.html", *RESERVED_SETS):
            raise HeimdallError(f"a set's folder may not be {name!r}", where=at,
                           hint=f"{', '.join(RESERVED_SETS)} are the backends' folders" if name in RESERVED_SETS else None)
        spec.name, spec.selectors = name, list(selectors)
        out.append(spec)
    names = [s.name for s in out]
    clashes = sorted({n for n in names if names.count(n) > 1})
    if clashes:
        raise HeimdallError(f"two sets share the folder {clashes[0]}", where=where, hint='name them: { name = "…", points = […] }')
    return out


#: What a styled value of a curves filter holds besides its tag (or value): its curves' look …
STYLE_KEYS = LOOK_KEYS


#: … and a styled list of values besides its tags: their looks, in their order.
LIST_KEYS = {"colours": "colour", "lines": "line", "widths": "width"}


#: The spellings a styled value may use for these.
SPELLINGS = {"color": "colour", "colors": "colours"}


#: The set every plot document holds (V167): the whole run, as a page grid that reads well.
TOTALITY = "totality"


def is_across(errand) -> bool:
    """Whether `errand` is an across-Runs plot document (level = "name"), which has no `totality` set."""
    source = getattr(errand, "source", None)
    return isinstance(source, dict) and source.get("level") == "name"


def effective_draw(errand, configuration, table: dict) -> tuple[object, bool]:
    """The raw `draw` setting for [plot] (`list` if given, else `None`), and whether `errand` is an across
    document (which has no `totality` set). `configuration.draw` overrides `table.get("draw")`."""
    draw = getattr(configuration, "draw", None)
    if draw is None and isinstance(table.get("draw"), list):
        draw = table["draw"]
    return draw, is_across(errand)


def drawn_names(draw, *, across: bool = False) -> list[str] | None:
    """Which sets of [plot] are drawn: `draw` when it is a list, `[TOTALITY]` when no `draw` is given (and not an
    across document), or `None` for an across document (every set)."""
    if isinstance(draw, list):
        return list(draw)
    if across:
        return None
    return [TOTALITY]


def omitted_draw_note(sets, draw, *, across: bool = False) -> str:
    """When no `draw` is set and [plot].sets defines sets beyond totality, explain why they are skipped."""
    if isinstance(draw, list) or across or not sets or sets == schema.DEFAULT:
        return ""
    skipped = [s.name for s in set_entries(sets, "[plot].sets") if s.name != TOTALITY]
    if not skipped:
        return ""
    return f"no draw set: drawing {TOTALITY} only (skipping {', '.join(skipped)})"


def named_sets(sets) -> dict:
    """[plot].sets in the named form (V167): {name: its table}, in order; a V159 entry is { points = […] }."""
    if not sets or sets == schema.DEFAULT:
        return {}
    if isinstance(sets, dict):
        return dict(sets)
    out = {}
    for spec, entry in zip(set_entries(sets, "[plot].sets"), sets):
        out[spec.name] = {k: v for k, v in entry.items() if k != "name"} if isinstance(entry, dict) else {"points": spec.selectors}
    return out


def totality(configuration, members: list, values=None) -> dict:
    """The totality set's table (V167, the user's rule): every point, nothing excluded. With plot_points, its pages
    along them and its curves along the rest; else its curves along the axis whose number of values among the
    members is in 4–7 and closest to 5 (none in 4–7: the closest to 5; a tie: the earlier in vary), its pages
    along every other axis that takes several values. An entangled group is one axis, named by its first
    quantity; listed points one, named by all its quantities. Combined axes are no axis."""
    combined = set(configuration.combine)
    groups = [g for g in axes(configuration) if not set(g) & combined]

    def names(group) -> list[str]:
        return list(group) if isinstance(group, Listed) else [group[0]]

    def count(group) -> int:
        return len({group_key(group, getattr(m, "point", m).choice) for m in members})

    if configuration.plot_points:
        paged, curved = split_axes(configuration)
        pages = [g for g in paged if not set(g) & combined]
        curves = [g for g in curved if not set(g) & combined]
    elif groups:
        counts = [count(g) for g in groups]
        pool = [i for i, n in enumerate(counts) if 4 <= n <= 7] or list(range(len(groups)))
        best = min(pool, key=lambda i: (abs(counts[i] - 5), i))
        curves = [groups[best]]
        pages = [g for i, g in enumerate(groups) if i != best and counts[i] > 1]
    else:
        return {"points": ["all"]}
    table = {}
    if pages:
        table["pages"] = {q: "all" for g in pages for q in names(g)}
    if curves:
        table["curves"] = {q: "all" for g in curves for q in names(g)}
    return table or {"points": ["all"]}


#: What a set's pages may be for none at all (V178): a page per object, every curve on it.
NO_PAGES = ("none", [], {})


def _pages_shape(pages, where: str) -> dict:
    """A set's pages as written: a filter, or NO_PAGES (as {}); a list of filters is set_entries'."""
    if any(pages == none and type(pages) is type(none) for none in NO_PAGES):
        return {}
    if not isinstance(pages, dict):
        raise HeimdallError("a set's pages are a filter, { quantity = … }, or \"none\" (a page per object, every curve on "
                       "it)", where=where, hint='pages = { generator = "all" }, or pages = "none"')
    return _filter_shape(pages, where)


def _tree_hint(name: str, where: str) -> str | None:
    """A set's `curves` is its curve filter, of quantities: a key of [plot.curves] written there (band, between, the
    look) is told where it goes."""
    if ".curves" not in where or name not in {*schema.keys("curves"), *schema.look_keys("curves")}:
        return None
    return (f"a set's curves is its curve filter: [plot.curves] {name} is [plot]'s, or a figure's for the set's pages "
            '(sets = ["<set>"] in the figure)')


def _filter_shape(table, where: str, styled: bool = False) -> dict:
    """A filter as written: {quantity: "all" | a tag or glob | "!tag" | a number | a list of those}. In a
    curves filter (`styled`) a value may be a table, { tag = "pdf1", colour = "#d62728", line, width } (or
    `value = <number>` for the tag): the look of the curves this filter draws with it; or several values with
    theirs, in order, { tags = "all" | […] | "<glob>" (or all = true), colours = […], lines = […], widths = […] }.
    `color` and `colors` are `colour` and `colours`."""
    if not isinstance(table, dict) or not table:
        raise HeimdallError("a filter is a table of quantities: { pdf = [\"a\", \"b\"], generator = \"all\" }", where=where)
    out = {}
    for name, what in table.items():
        items = []
        for item in what if isinstance(what, list) else [what]:
            if isinstance(item, dict):
                if not styled:
                    raise HeimdallError(f"{name}: a value with its own look is a curves filter's", where=f"{where}.{name}",
                                   hint=_tree_hint(name, where) or 'curves = { pdf = [{ tag = "pdf1", colour = "#d62728" }, "pdf2"] }')
                item = {SPELLINGS.get(k, k): v for k, v in item.items()}
                if item.get("all") is True and "tags" not in item:
                    item = {"tags": "all", **{k: v for k, v in item.items() if k != "all"}}
                if "tags" in item:                   # several values, their looks in order
                    if set(item) - {"tags", *LIST_KEYS} or len(item) < 2 or \
                            not all(isinstance(item[k], list) and item[k] for k in LIST_KEYS if k in item):
                        raise HeimdallError(f"{name}: values with their looks are {{ tags = \"all\" | […], colours = […], "
                                       "lines = […], widths = […] }", where=f"{where}.{name}", hint=_tree_hint(name, where) or f"got {item!r}")
                    for key, one in LIST_KEYS.items():
                        for k, look in enumerate(item.get(key, []), start=1):
                            check_curve_style({one: look}, f"{where}.{name}.{key}[{k}]")
                    items.append(item)
                    for tag in item["tags"] if isinstance(item["tags"], list) else [item["tags"]]:
                        if isinstance(tag, bool) or not isinstance(tag, (int, float, str)) or tag == "":
                            raise HeimdallError(f"{name}: tags are tags, globs, \"all\" or numbers", where=f"{where}.{name}",
                                           hint=f"got {tag!r}")
                    continue
                tagged = [k for k in ("tag", "value") if k in item]
                if len(tagged) != 1 or set(item) - {*tagged, *STYLE_KEYS} or len(item) < 2:
                    raise HeimdallError(f"{name}: a value with its own look is {{ tag = \"<tag>\", {', '.join(STYLE_KEYS)} }}",
                                   where=f"{where}.{name}", hint=_tree_hint(name, where) or f"got {item!r}")
                check_curve_style({k: v for k, v in item.items() if k in STYLE_KEYS}, f"{where}.{name}")
                items.append(item)
                item = item[tagged[0]]
            else:
                items.append(item)
            if isinstance(item, bool) or not isinstance(item, (int, float, str)) or item == "":
                raise HeimdallError(f"{name}: a filter's values are \"all\", tags, globs, \"!tag\" or numbers",
                               where=f"{where}.{name}", hint=f"got {item!r}")
        if isinstance(what, list) and not what:
            raise HeimdallError(f"{name}: a filter names at least one value", where=f"{where}.{name}", hint='"all": every one')
        out[name] = items if isinstance(what, list) else items[0]
    return out


def _bare(item) -> list:
    """A filter's value without its look: a styled value's tag (or value), a styled list's tags."""
    if not isinstance(item, dict):
        return [item]
    if "tags" in item:
        return item["tags"] if isinstance(item["tags"], list) else [item["tags"]]
    return [item.get("tag", item.get("value"))]


def value_styles(errand, name: str, what, where: str) -> dict[int, dict]:
    """A curves filter's styled values for one quantity: value index → the look its table gives (a styled
    list's i-th look to its i-th value; fewer looks than values is refused)."""
    out = {}
    for item in what if isinstance(what, list) else [what]:
        if not isinstance(item, dict):
            continue
        indices = resolve(errand, name, _bare(item), where)
        if "tags" in item:
            for key, one in LIST_KEYS.items():
                given = item.get(key)
                if given is None:
                    continue
                if len(given) < len(indices):
                    tags = ", ".join(tag_of(errand.quantities[name], i) for i in indices)
                    raise HeimdallError(f"{name}: {len(given)} {key} for {len(indices)} values ({tags})", where=f"{where}.{name}",
                                   hint=f"one each, in that order; fewer would repeat: give {len(indices) - len(given)} more")
                for index, look in zip(indices, given):
                    if look != schema.DEFAULT:
                        out[index] = {**out.get(index, {}), one: look}
            continue
        look = {k: v for k, v in item.items() if k in STYLE_KEYS and v != schema.DEFAULT}
        for index in indices:
            out[index] = {**out.get(index, {}), **look}
    return out


def _look_shape(look, where: str):
    if look == "palette":
        return look
    if not isinstance(look, dict) or not look or set(look) - {"colour", "line"} or \
            not all(isinstance(v, str) and v for v in look.values()):
        raise HeimdallError('look is { colour = "<quantity>", line = "<quantity>" } (either or both), or "palette"', where=where)
    if look.get("colour") and look.get("colour") == look.get("line"):
        raise HeimdallError("look gives one quantity both the colour and the line", where=where)
    return dict(look)


def values_of(member) -> dict:
    """quantity → value index of a member: a plan's or a recorded member's values (swept and fixed), or a
    sweep Point's choice; over its point's choice, which a combined group's values alone leave out."""
    values, choice = getattr(member, "values", None), getattr(member, "point", member).choice
    return {**choice, **values} if isinstance(values, dict) else choice


def resolve(errand, name: str, what, where: str) -> list[int]:
    """A filter's value for one quantity as its value indices, in the order written (values.resolve: "all", a bundle,
    a tag, a glob, a number, "#N", "!…", a list of those); a styled value by its tag. A part naming no value is refused,
    with the tags."""
    if name not in errand.quantities:
        raise HeimdallError(f"a set names '{name}', which is not a quantity", where=where,
                       hint=_tree_hint(name, where) or did_you_mean(name, list(errand.quantities))
                       or f"quantities: {', '.join(errand.quantities)}")
    items = [bare for i in (what if isinstance(what, list) else [what]) for bare in _bare(i)]
    return values.resolve(errand.quantities[name], items, where, said="a set names")


@dataclass
class Batch:
    """A batch of a set (V163): its folder under the set's ("" for one batch), its text ({batch}), its
    members in curve order, the groups that label its curves, each curve's look ({point name: style}) and the
    set's look (role → quantity)."""
    key: str
    text: str
    members: list
    labelled: list
    looks: dict = field(default_factory=dict)
    roles: dict = field(default_factory=dict)


@dataclass
class Group:
    """The curve a set's `merge` entry makes of `members` (set-merge): points equal on every axis it does not merge. It
    stands in a batch where a point does (`point`, `values`), with the merged quantity left out of both; `members` are
    the points (or the groups an earlier entry made) it is made of, `how` and `band` say how it is drawn."""
    point: Point
    values: dict
    members: list
    entry: MergeEntry
    merged: dict = field(default_factory=dict)      # quantity → the tag its merge gave, this entry's and those before it

    @property
    def leaves(self) -> list:
        """The points it is made of, however deep: in the order written."""
        return [leaf for m in self.members for leaf in (m.leaves if isinstance(m, Group) else [m])]

    @property
    def label(self) -> str:
        return self.entry.label or f"{self.entry.quantity}, merged"


def merge_groups(errand, picked: list, spec: SetSpec, values=values_of) -> list:
    """`picked` with each `merge` entry applied in the order written: the members whose value of its quantity the entry names
    become one Group for each combination of the other axes, taking the place of the first of them; a combination with one
    member stays that point, and a member the entry does not name or does not have the quantity stays as it is."""
    items = list(picked)
    quantities = errand.quantities
    for entry in spec.merge:
        wanted = set(resolve(errand, entry.quantity, entry.what, f"{spec.where}.merge"))
        groups: dict[tuple, list] = {}
        for m in items:
            if values(m).get(entry.quantity) in wanted:
                key = (tuple(sorted((q, i) for q, i in values(m).items() if q != entry.quantity)),
                       tuple(sorted(getattr(m, "merged", {}).items())))        # what an earlier entry made of it counts
                groups.setdefault(key, []).append(m)
        out, made = [], set()
        for m in items:
            key = next((k for k, g in groups.items() if m in g), None)
            if key is None or len(groups[key]) == 1:
                out.append(m)
            elif key not in made:
                made.add(key)
                first = groups[key][0]
                point = getattr(first, "point", first)
                rest = {q: i for q, i in values(first).items() if q != entry.quantity}
                choice = {q: i for q, i in point.choice.items() if q != entry.quantity}
                tag = entry.tag or f"{entry.quantity}_merged"
                before = dict(getattr(first, "merged", {}))
                parts = [tag_of(quantities[q], i) for q, i in choice.items()
                         if q in quantities and not getattr(quantities[q], "silent", False)] + [*before.values(), tag]
                out.append(Group(replace(point, name="_".join(parts), choice=choice, stage="merged"), rest, groups[key], entry,
                                 {**before, entry.quantity: tag}))
        items = out
    return items


def derived_sources(quantities: dict, names) -> set[str]:
    """The sources of the derived axes among `names`: what a set that names them names too (it pages by them)."""
    return {quantities[q].derived_from for q in names if getattr(quantities.get(q), "derived_from", None)}


def derived_shown(quantities: dict, axes: list, named, varies) -> list:
    """The axes a page's curves are labelled by: a source of derived axes the set names is shown as those of its
    derived axes that vary on the page (`varies(q)`), in their order, and as itself when none does."""
    out = []
    for q in axes:
        kids = [d for d, dq in quantities.items() if getattr(dq, "derived_from", None) == q]
        if kids and set(kids) & set(named):
            out += [k for k in kids if varies(k) and k not in out] or [q]
        elif q not in out:
            out.append(q)
    return out


#: legend.names' forms (V537), for a refusal's hint.
NAMES_FORMS = '"auto"; a list of quantities, ["pdf"]; { hide = ["pdf"] }; [] for blank entries'


def check_legend_names(value, quantities, where: str) -> None:
    """legend.names (V537): "auto", a list of strings, or a table whose one key `hide` holds a list of strings; each
    string a quantity of the run or a derived axis (`quantities`, their names). Refused, naming legend.names."""
    here = f"{where}.legend.names"
    if value in ("auto", "default"):
        return
    listed = value.get("hide") if isinstance(value, dict) and set(value) == {"hide"} else value
    if not isinstance(listed, list) or not all(isinstance(n, str) for n in listed):
        raise HeimdallError(f"legend.names = {value!r} is none of its forms", where=here, hint=NAMES_FORMS)
    for name in listed:
        if name not in quantities:
            raise HeimdallError(f"legend.names: '{name}' is no quantity of the run", where=here,
                                hint=did_you_mean(name, list(quantities)) or f"the quantities: {', '.join(quantities)}")


def legend_groups(labelled: list, names, quantities: dict, members: list, values=None) -> tuple[list, bool]:
    """The groups a page's curve entries name under legend.names (V537), and whether the entries are blank. "auto":
    `labelled`. A list: for each name in order, the first group of `labelled` holding it, kept where it varies among
    `members` (or where nothing of `labelled` varies: a page labelled by every group); a derived axis of a source in
    `labelled`, varying, by itself. `{ hide }`: `labelled` less each group holding a hidden name or a derived axis of
    one. Blank when nothing is left of a list or a hide (`[]` too): the entries name no quantity."""
    if names in ("auto", "default", None):
        return labelled, False
    values = values or values_of

    def varies(group) -> bool:
        return len({tuple(values(m).get(q, -1) for q in group) for m in members}) > 1

    if isinstance(names, dict):
        hidden = set(names.get("hide") or ())
        hidden |= {d for d, q in quantities.items() if getattr(q, "derived_from", None) in hidden}
        kept = [g for g in labelled if not set(g) & hidden]
        return kept, not kept
    anything = any(varies(g) for g in labelled)
    out = []
    for name in names:
        group = next((g for g in labelled if name in g and g not in out), None)
        source = getattr(quantities.get(name), "derived_from", None)
        if group is not None:
            if varies(group) or not anything:
                out.append(group)
        elif source and any(source in g for g in labelled) and varies([name]):
            out.append([name])
    return out, not out


def legend_key(roles: dict, shown: list, members: list, looks: dict, quantities: dict, values=None) -> list[dict]:
    """The legend's key (V538): for each look role of the set (`roles`, role → quantity) whose quantity no shown group
    holds and which takes several values among `members`, its label (quantity_label) and an entry per value, in curve
    order, with that value's colour or dash as `looks` (point name → style) gives the first curve of it."""
    from .quantities import quantity_label
    values = values or values_of
    out = []
    for role, q in roles.items():
        if any(q in g for g in shown) or q not in quantities:
            continue
        first = {}
        for m in members:
            first.setdefault(values(m).get(q), getattr(m, "point", m).name)
        first.pop(None, None)
        if len(first) > 1:
            out.append({"title": quantity_label(quantities[q]), "entries": [
                {"label": label_of(quantities[q], i), **({role: looks[n][role]} if role in looks.get(n, {}) else {})}
                for i, n in first.items()]})
    return out


def read_alike(said: list, name: str, batch: str, labelled: list, shown: list, members: list, roles: dict,
               quantities: dict, values=None) -> None:
    """What the plot stage says (into `said`) of a batch whose legend.names leaves two curves the same entry (V538): for
    a quantity that alone tells them apart and carries no look (no role of the set, no style of its own), the first
    such pair, once per set and quantity."""
    values = values or values_of
    seen = {}
    for m in members:
        key = tuple(tuple(values(m).get(q, -1) for q in g) for g in shown)
        if key not in seen:
            seen[key] = m
            continue
        other = seen[key]
        apart = [q for g in labelled for q in g if values(m).get(q) != values(other).get(q)]
        bare = [q for q in apart if q not in roles.values() and not getattr(quantities.get(q), "styles", None)]
        if bare and len(bare) == len(apart) and not any(s.startswith(f"set {name}: ") and f"hides {bare[0]}," in s
                                                        for s in said):
            a, b = (getattr(x, "point", x).name for x in (other, m))
            said.append(f"set {name}: on {batch or name}, {a} and {b} read alike in the legend (legend.names hides "
                        f"{bare[0]}, which has no look): give {bare[0]} a look, or name it")


def value_order(quantity, index) -> tuple:
    """Where a curve sorts by `quantity`: by its value when the quantity's values are all numbers (E_e 5, 9, 10, 18),
    else by the value's place in the quantity; a curve without the quantity last."""
    numbers = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in quantity.values)
    if index is None or not 0 <= index < len(quantity.values):
        return (1, 0)
    return (0, quantity.values[index] if numbers else index)


def set_batches(errand, members: list, spec: SetSpec, palette=(), *, values=values_of, looked=(),
                by_value: bool = False) -> tuple[list[Batch], list[str]]:
    """A V163 set's batches from these members (in point order), and what the plot stage says of them.
    The members are those that match `points` (if any), `pages` and one of `curves` (none: every member);
    a batch per combination of the page axes present, in the order written (\"all\": the quantity's); its
    curves each curve filter in turn, by the order its values are written (its first key outermost), then
    point order; a member two filters match is drawn once; with no `curves`, point order, but a list of pages
    (`by_value`) sorts each page's curves by the axes that label them (`value_order`). A swept quantity neither
    names, taking several values, pages too (a page per value; said), but with `pages = "none"` (V178) it joins the curves: nothing
    pages. `reference` moves the curve it matches first. The look:
    `look`'s colour axis takes `palette` by the value's place in the set (the same on every page), its line
    axis CURVE_LINES; with no look, two varying curve axes, one with at most 4 values: that one the line. A
    curves filter's styled value ({ tag, colour, line, width }) gives the curves it draws their look, over the set's."""
    if len(spec.page_groups) > 1:                     # a list of pages: each filter's batches in turn, a batch made once
        batches, notes = [], []
        for group in spec.page_groups:
            found, said = set_batches(errand, members, replace(spec, pages=group, page_groups=[]), palette,
                                    values=values, looked=looked, by_value=True)
            batches += [c for c in found if c.key not in {k.key for k in batches}]
            notes += [n for n in said if n not in notes]
        return batches, notes
    by_value = by_value or bool(spec.page_groups)    # a list of one filter, too
    where = spec.where
    picked = list(members)
    if spec.selectors:
        picked = []
        for selector in spec.selectors:
            try:
                found = chosen_points(errand, members, selector, where)
            except HeimdallError:                          # its points are not complete (plan time names a typo)
                found = []
            picked += [m for m in found if m not in picked]
        if spec.axes:                                 # a filter then: the curves' order is theirs
            picked.sort(key=members.index)
    pages_ = {q: resolve(errand, q, what, f"{where}.pages") for q, what in (spec.pages or {}).items()}
    held = {q: resolve(errand, q, what, f"{where}.where") for q, what in spec.held.items()}
    curves = [{q: resolve(errand, q, what, f"{where}.curves") for q, what in c.items()} for c in spec.curves]
    styled = [{q: value_styles(errand, q, what, f"{where}.curves") for q, what in c.items()} for c in spec.curves]

    every = {q: len(errand.quantities[q].values) for flt in [held, pages_, *curves] for q in flt}

    def matches(m, flt) -> bool:                      # "all" takes a point a listed row leaves without the quantity
        got = values(m)
        return all(got.get(q) in indices or (got.get(q) is None and len(set(indices)) == every[q])
                   for q, indices in flt.items())

    picked = [m for m in picked if matches(m, held) and matches(m, pages_)]     # `where` first: its points alone
    own: dict[str, dict] = {}                         # a curve's look from its filter's styled values
    if curves:
        ordered = []
        for flt, looks_of in zip(curves, styled):
            mine = [m for m in picked if m not in ordered and matches(m, flt)]
            def rank(m, flt=flt) -> tuple:           # a point a listed row leaves without q: after q's values
                got = values(m)
                return tuple(flt[q].index(got[q]) if got.get(q) in flt[q] else len(flt[q]) for q in flt)
            mine.sort(key=rank)                       # stable: point order next
            for m in mine:
                style = {k: v for q in flt for k, v in looks_of[q].get(values(m).get(q), {}).items()}
                if style:
                    own[getattr(m, "point", m).name] = style
            ordered += mine
        picked = ordered
    if spec.merge:
        picked = merge_groups(errand, picked, spec, values)
    notes = []
    quantities = errand.quantities                    # a compound's later fields ride with its first (V186):
    swept = list(dict.fromkeys(q for m in picked for q in getattr(m, "point", m).choice    # never an axis of their own
                               if not getattr(quantities.get(q), "silent", False)))
    merged = list(dict.fromkeys(e.quantity for e in spec.merge))
    named = set(pages_) | {q for flt in curves for q in flt} | set(merged) | set(held)   # `where`'s page nothing
    derived_named = {q for q in named if getattr(quantities.get(q), "derived_from", None)}
    named |= derived_sources(quantities, named)          # a derived axis's source pages with it, not by itself

    def varies(q, among) -> bool:
        return len({values(m).get(q) for m in among}) > 1

    paged = spec.pages != {}                          # pages = "none" (V178): no axis pages, not even the unnamed
    loose = [q for q in swept if q not in named and varies(q, picked)] if curves else []
    extra = loose if paged else []
    if extra:
        notes.append(f"set {spec.name}: {', '.join(extra)} " + ("is" if len(extra) == 1 else "are")
                     + " named by neither pages nor curves and take" + ("s" if len(extra) == 1 else "")
                     + " several values: a page each")
    page_axes = list(pages_) + extra
    curve_axes = list(dict.fromkeys([q for flt in curves for q in flt] + [q for q in merged if q in swept]
                                    + ([] if paged else loose))) if curves else [q for q in swept if q not in page_axes]

    def order_of(q, index):
        return pages_[q].index(index) if index in pages_.get(q, ()) else (len(pages_[q]) if q in pages_ else index)

    batches: dict[tuple, list] = {}
    for m in picked:
        batches.setdefault(tuple(values(m).get(q, -1) for q in page_axes), []).append(m)
    keys = sorted(batches, key=lambda key: tuple(order_of(q, i) for q, i in zip(page_axes, key)))
    look = _look_of(errand, spec, curve_axes, picked, values, looked)
    slots = {role: look_slots(q, picked, values) for role, q in look.items()}
    out = []
    reference = {q: resolve(errand, q, what, f"{where}.reference") for q, what in (spec.reference or {}).items()}
    missed = []
    for key in keys:
        mine = batches[key]
        differ = [q for q in curve_axes if varies(q, mine)] or [q for q in curve_axes if varies(q, picked)] or curve_axes
        differ = derived_shown(quantities, differ, derived_named, lambda q: varies(q, mine))
        if by_value and not curves:                   # a pages list's page: its curves by the values that label them
            mine = sorted(mine, key=lambda m: tuple(value_order(quantities[q], values(m).get(q)) for q in differ))
        if reference:
            first = next((m for m in mine if matches(m, reference)), None)
            if first is None:
                missed.append(key)
            else:
                mine = [first] + [m for m in mine if m is not first]
        name = "_".join(tag_of(quantities[q], i) for q, i in zip(page_axes, key) if i != -1)
        text = ", ".join(label_of(quantities[q], i) for q, i in zip(page_axes, key) if i != -1)
        looks = {}
        for m in mine:
            style = {}
            for role, q in look.items():
                slot = slots[role].get(values(m).get(q))
                if slot is None:
                    continue
                if role == "colour" and palette:
                    style["colour"] = palette[slot % len(palette)]
                elif role == "line":
                    style["line"] = CURVE_LINES[slot % len(CURVE_LINES)]
            style.update(own.get(getattr(m, "point", m).name, {}))       # a value's own look over the set's
            if style:
                looks[getattr(m, "point", m).name] = style
        out.append(Batch(name, text or spec.name, mine, [[q] for q in differ], looks, dict(look)))
    if missed:
        notes.append(f"set {spec.name}: reference matches no curve on {len(missed)} of {len(keys)} batch(es): "
                     "their first curve is the reference")
    alike = []                                        # curves on one page with the same colour and line
    for batch in out:
        seen: dict[tuple, str] = {}
        for m in batch.members:
            got = batch.looks.get(getattr(m, "point", m).name, {})
            key = (got.get("colour"), got.get("line", "solid"), got.get("width"))
            if got.get("colour") is None:
                continue
            if key in seen:
                alike.append((batch.key, seen[key], getattr(m, "point", m).name))
            seen.setdefault(key, getattr(m, "point", m).name)
    if alike:
        batch, a, b = alike[0]
        notes.append(f"set {spec.name}: {len(alike)} curve(s) look like another on its page ({a} and {b}"
                     + (f" on {batch}" if batch else "") + "): give them colours of their own, or the set a longer palette, "
                     "[plot] curves.palette = [\"#rrggbb\", …]")
    return out, notes


def check_set(errand, spec: SetSpec, points: list, combined=(), *, values=values_of) -> None:
    """At plan time (V163): a set table's filters name quantities of the configuration's points (swept or
    fixed, not combined away), each value they name is a value some point has, and its look names curve
    axes, the line one with at most len(CURVE_LINES) values among the set's points."""
    present: dict[str, set] = {}
    for m in points:
        for q, i in values(m).items():
            present.setdefault(q, set()).add(i)
    pages = [(f"pages[{k}]", g) for k, g in enumerate(spec.page_groups, 1)] or [("pages", spec.pages or {})]
    filters = [("where", spec.held), *pages] + [(f"curves[{k}]", c) for k, c in enumerate(spec.curves, 1)] + \
        [("reference", spec.reference or {})]
    for at, flt in filters:
        for q, what in flt.items():
            here = f"{spec.where}.{at}.{q}"
            resolve(errand, q, what, here)                # its quantity and tags
            if q in combined:
                raise HeimdallError(f"a set names {q}, which the configuration combines away", where=here,
                               hint="its points are merged over it: name another axis")
            if q not in present:
                raise HeimdallError(f"a set names {q}, which no point of the configuration sets", where=here,
                               hint="vary it or fix it in the configuration, or leave it out of the set")
            if at.startswith("curves"):
                value_styles(errand, q, what, here)          # a styled list's looks: one per value
            quantity = errand.quantities[q]
            named = [b for item in (what if isinstance(what, list) else [what]) for b in _bare(item)
                     if not (isinstance(b, str) and (b == "all" or b.startswith("!") or any(c in b for c in "*?[")))]
            for one in named:                             # a tag or number named alone is a value some point has
                if not set(resolve(errand, q, one, here)) & present[q]:
                    shown = [tag_of(quantity, i) for i in sorted(present[q])]
                    raise HeimdallError(f"a set names {q} = {one!r}, which no point of the configuration has",
                                   where=here, hint=f"its points have {q}: {', '.join(shown)}")
    made: dict[tuple, int] = {}
    for k, entry in enumerate(spec.merge, 1):
        here = f"{spec.where}.{MERGE_KEY}[{k}].{entry.quantity}"
        resolve(errand, entry.quantity, entry.what, here)
        if entry.quantity in combined:
            raise HeimdallError(f"a set merges {entry.quantity}, which the configuration combines away", where=here,
                                hint="its points are merged over it already: name another axis")
        if entry.quantity not in present:
            raise HeimdallError(f"a set merges {entry.quantity}, which no point of the configuration sets", where=here,
                                hint="vary it or fix it in the configuration, or leave it out of the set")
        tag = entry.tag or f"{entry.quantity}_merged"
        quantity = errand.quantities[entry.quantity]
        if tag in [tag_of(quantity, i) for i in range(len(quantity.values))]:
            raise HeimdallError(f"the tag '{tag}' of the joined curve is one of {entry.quantity}'s already", where=f"{here}.tag",
                                hint="give the merged curve a tag of its own: tag = \"…\"")
        if (entry.quantity, tag) in made:
            raise HeimdallError(f"two entries of {entry.quantity} share the tag '{tag}'", where=f"{here}.tag",
                                hint="a tag each: the curves are named by it")
        made[(entry.quantity, tag)] = k
    if isinstance(spec.look, dict):
        batches, _ = set_batches(errand, points, spec, values=values)
        picked = [m for c in batches for m in c.members]
        curve_axes = [q for flt in spec.curves for q in flt] + (list(present) if spec.pages == {} else []) \
            if spec.curves else [q for q in present if q not in (spec.pages or {})]
        for role, q in spec.look.items():
            if q not in curve_axes:
                raise HeimdallError(f"look's {role} is {q}, which is not one of the set's curve axes", where=f"{spec.where}.look",
                               hint=f"its curve axes: {', '.join(dict.fromkeys(curve_axes)) or 'none'}")
        line = spec.look.get("line")
        if line and len(look_slots(line, picked, values)) > len(CURVE_LINES):
            raise HeimdallError(f"look's line is {line}, which takes {len(look_slots(line, picked, values))} values in the set: "
                           f"there are {len(CURVE_LINES)} line styles", where=f"{spec.where}.look",
                           hint="give the line to an axis of at most 4 values, and the colour to this one")


def _look_of(errand, spec: SetSpec, curve_axes: list, picked: list, values, looked=()) -> dict[str, str]:
    """role → quantity: the set's look, or with none the automatic one (V163): two curve axes varying in the
    set, neither with styles of its own (V67), one with at most len(CURVE_LINES) values: it takes the line style,
    the other the colour."""
    if spec.look == "palette":
        return {}
    if isinstance(spec.look, dict):
        return dict(spec.look)
    varying = [q for q in curve_axes if len({values(m).get(q) for m in picked}) > 1]
    if len(varying) != 2 or any(errand.quantities[q].styles or q in looked for q in varying):   # V171: [plot.looks] too
        return {}
    counts = {q: len({values(m).get(q) for m in picked}) for q in varying}
    line = min(varying, key=lambda q: (counts[q], varying.index(q)))
    if counts[line] > len(CURVE_LINES):
        return {}
    return {"colour": next(q for q in varying if q != line), "line": line}


def look_slots(q: str, picked: list, values) -> dict[int, int]:
    """A look axis's value index → its slot: its place among the set's values, in curve order."""
    seen = list(dict.fromkeys(values(m).get(q) for m in picked if values(m).get(q) is not None))
    return {index: slot for slot, index in enumerate(seen)}


def chosen_points(errand, point_list: list, selector, where: str) -> list:
    """What one selector of a set names, in point order: a 1-based index, "all", a point's name, a glob of
    names, "quantity=tag", or a tag of any swept or fixed quantity's (every point with it). `point_list`
    holds sweep Points, or anything with a `.point` that is one. An unknown selector is refused."""
    def point(m):
        return getattr(m, "point", m)

    def name_of(m) -> str:                                   # a shard, <point>/shards/<tag>, is named <point>/<tag>
        return point(m).name.replace(f"/{SHARDS}/", "/")

    shard = isinstance(selector, str) and "/" in selector    # design 22 P5: one shard's curve, by <point>/<shard>
    point_list = [m for m in point_list if (f"/{SHARDS}/" in point(m).name) == shard]
    if isinstance(selector, int):
        found = [m for m in point_list if point(m).index == selector]
    elif selector == "all":
        found = list(point_list)
    elif "=" in selector:
        name, _, wanted = selector.partition("=")
        if name not in errand.quantities:
            raise HeimdallError(f"a set names '{selector}', and '{name}' is not a quantity", where=where,
                           hint=did_you_mean(name, list(errand.quantities)))
        found = [m for m in point_list if name in point(m).choice and tag_of(errand.quantities[name], point(m).choice[name]) == wanted]
    elif any(c in selector for c in "*?["):
        found = [m for m in point_list if fnmatch.fnmatchcase(name_of(m), selector)]
    else:
        found = [m for m in point_list if name_of(m) == selector] or \
                [m for m in point_list if any(tag_of(errand.quantities[q], i) == selector
                                              for q, i in point(m).choice.items() if q in errand.quantities)]
    if not found:
        raise HeimdallError(f"a set names '{selector}', which matches no {'shard' if shard else 'point'}", where=where,
                       hint=", ".join(name_of(m) for m in point_list[:6]) + (", …" if len(point_list) > 6 else "")
                       or ("a shard is <point>/<shard> of a configuration that combines" if shard else ""))
    return found
