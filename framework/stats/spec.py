"""Stat sets (design 20 A2, A4; round 42 S-7, V549): what a set of numbers is made of, apart from any plot set.

A stat set is its points (`where`, a filter as a plot set's: {quantity: a tag, a glob, "!tag", a bundle, "all" or a
list of those}), its observables (`objects`, a glob each, `{ "d01-*" = 2.0 }` with a weight, or a list of globs, weight
1), `groups` of observables (name → globs; a group's weight W split as W/n over its n members, A6), the `lens` it reads
the store through, `coverage`, `within` (the quantities it ranks inside), `ranking` (laid over [ranking]),
`analyses` (the stat analyses computed, stats/analyses; None: every one whose needs are met), `views` (the views drawn,
stats/views.py: a list of ids replacing the defaults, or "+id" and "-id" editing them; None: the defaults), `look`
(kept for round 44), and `like = "plot:<name>"`: that plot set's points and reference, read by the plot set's own
resolver, never copied (F8).

`all` is always there: every point, every observable, the default lens. `[stats] sets` names the sets computed (every
one, else). A name there that is a plot set and no stat set is refused, naming `like = "plot:<name>"` (round 50 P6.1).

The stats package reads no runner module: `check` is handed the Run's `resolve(quantity, what, where) -> [indices]`,
the indices each quantity's points have, the observables and the lenses.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field

from core.primitives.errors import HeimdallError, did_you_mean

ALL = "all"
LIKE = "plot:"
COVERAGE = ("any",)
KEYS = ("where", "objects", "groups", "lens", "coverage", "within", "ranking", "analyses", "views", "look", "like")


@dataclass(frozen=True)
class StatSet:
    name: str
    where: dict = field(default_factory=dict)
    objects: tuple = ()                         # (glob, weight) pairs; () is every observable, weight 1
    groups: tuple = ()                          # (name, (globs…)) pairs
    lens: str = ""                              # "" is [stats] lens
    coverage: str = "any"
    within: tuple = ()
    ranking: dict = field(default_factory=dict, hash=False)
    analyses: tuple | None = None
    views: tuple | None = None                  # None: the catalogue's defaults
    look: dict = field(default_factory=dict, hash=False)
    like: str = ""                              # "plot:<name>", or ""

    @property
    def plot_set(self) -> str:
        return self.like[len(LIKE):] if self.like.startswith(LIKE) else ""

    def described(self) -> dict:
        """The set as its set.json says it."""
        return {"name": self.name, "where": self.where, "objects": [list(o) for o in self.objects],
                "groups": {g: list(globs) for g, globs in self.groups}, "lens": self.lens, "coverage": self.coverage,
                "within": list(self.within), "ranking": self.ranking,
                "analyses": list(self.analyses) if self.analyses is not None else None, "like": self.like}

    def weight_of(self, observable: str) -> float | None:
        """An observable's weight in the set (A6), None when the set leaves it out: its `objects` glob's (the first
        that matches; every observable, weight 1, when it names none); then, in a group, that weight over the group's
        size (`split`, set by the caller from the observables present)."""
        if not self.objects:
            return 1.0
        for glob, weight in self.objects:
            if matches(observable, glob):
                return float(weight)
        return None


def matches(observable: str, glob: str) -> bool:
    """An observable (`ana/d01-x01-y01`, or a region `d01@low`) against a glob: a short name (`d01-*`) matches the
    object's own name, a path (`ana/d01-*`) the whole."""
    return fnmatch.fnmatchcase(observable if "/" in glob else observable.rsplit("/", 1)[-1], glob)


def parse(name: str, table, where: str) -> StatSet:
    """One `[stats.sets.<name>]`, its shape checked (what it names is `check`'s)."""
    if not isinstance(table, dict):
        raise HeimdallError(f"{where} is a table: {{ where = {{ pdf = \"NNPDF*\" }}, objects = [\"d01-*\"] }}", where=where)
    unknown = [k for k in table if k not in KEYS]
    if unknown:
        raise HeimdallError(f"{where} has no key '{unknown[0]}'", where=where,
                            hint=did_you_mean(unknown[0], list(KEYS)) or f"its keys: {', '.join(KEYS)}")
    from .folders import RESERVED
    if name in RESERVED:
        raise HeimdallError(f"{where}: '{name}' is a folder of statistics/ (stats.folders): a stat set has another name",
                            where=where, hint=f"names no set takes: {', '.join(RESERVED)}")
    if name in (ALL,) and table:
        raise HeimdallError(f"{where}: '{ALL}' is every point and every observable; a set of your own has another name",
                            where=where)
    out: dict = {"name": name}
    if "where" in table:
        if not isinstance(table["where"], dict):
            raise HeimdallError(f"{where}.where is a filter: {{ pdf = [\"a\", \"b\"], generator = \"all\" }}", where=where)
        out["where"] = dict(table["where"])
    if "objects" in table:
        given = table["objects"]
        pairs = [(g, 1.0) for g in given] if isinstance(given, list) else list(given.items()) if isinstance(given, dict) else None
        if not pairs or not all(isinstance(g, str) and g and isinstance(w, (int, float)) and not isinstance(w, bool)
                                and w >= 0 for g, w in pairs):
            raise HeimdallError(f"{where}.objects is a list of globs or a table glob → weight (≥ 0)", where=where,
                                hint='objects = ["d01-*"], or objects = { "d01-*" = 2.0, "d02-*" = 1.0 }')
        out["objects"] = tuple((g, float(w)) for g, w in pairs)
    if "groups" in table:
        groups = table["groups"]
        if not isinstance(groups, dict) or not all(isinstance(v, list) and v and all(isinstance(g, str) for g in v)
                                                   for v in groups.values()):
            raise HeimdallError(f"{where}.groups is a table name → [globs]", where=where,
                                hint='groups = { jets = ["d01-*", "d02-*"] }')
        out["groups"] = tuple((g, tuple(v)) for g, v in groups.items())
    for key, kind in (("lens", str), ("coverage", str), ("like", str)):
        if key in table:
            if not isinstance(table[key], kind) or not table[key]:
                raise HeimdallError(f"{where}.{key} is a name", where=where)
            out[key] = table[key]
    if out.get("coverage", "any") not in COVERAGE:
        raise HeimdallError(f"{where}.coverage = {out['coverage']!r} is not one of {', '.join(COVERAGE)}", where=where)
    if "like" in out and not out["like"].startswith(LIKE):
        raise HeimdallError(f"{where}.like is \"plot:<set>\": a plot set's points and reference", where=where,
                            hint=f'like = "plot:{out["like"]}"')
    for key in ("within", "analyses"):
        if key in table:
            value = table[key]
            if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
                raise HeimdallError(f"{where}.{key} is a list of names", where=where)
            out[key] = tuple(value)
    from .analyses import REGISTRY
    for name in out.get("analyses", ()):
        if name not in REGISTRY:
            raise HeimdallError(f"{where}.analyses names '{name}', which is no analysis", where=f"{where}.analyses",
                                hint=did_you_mean(name, list(REGISTRY)) or f"analyses: {', '.join(REGISTRY)}")
    if "views" in table:
        from .views import check
        check(table["views"], f"{where}.views")
        out["views"] = tuple(table["views"])
    for key in ("ranking", "look"):
        if key in table:
            if not isinstance(table[key], dict):
                raise HeimdallError(f"{where}.{key} is a table", where=where)
            out[key] = dict(table[key])
    return StatSet(**out)


def plot_set_named(name: str, where: str) -> HeimdallError:
    """`[stats] sets` (or `compute`) naming a plot set, which round 42's bridge read as a stat set like it: refused,
    naming the table to write (round 50 P6.1, Z1)."""
    from .settings import SCRIPT
    return HeimdallError(f"[stats] sets names the plot set {name}: write [stats.sets.{name}] like = \"plot:{name}\"",
                         where=where, hint=f"a stat set like a plot set is a table of its own ({SCRIPT})")


def sets_of(stats: dict | None, plot_sets=()) -> tuple[dict, list[str]]:
    """The stat sets computed ({name: StatSet}, `all` first) and the lines to say: `all`, each `[stats.sets.<name>]`,
    `[stats] sets` choosing among them (every one, else); a name there that is no stat set is refused, a plot set's
    (`plot_sets`) naming `like = "plot:<name>"` and the script that writes it (round 50 P6.1)."""
    stats = stats or {}
    tables = stats.get("sets")
    where = "[stats.sets]"
    if tables is not None and not isinstance(tables, dict):
        if isinstance(tables, list):                     # [stats] sets: the names computed, as [plot] draw
            tables = {}
        else:
            raise HeimdallError(f"{where} is a table of sets", where=where)
    declared = {ALL: StatSet(ALL)}
    for name, table in (tables or {}).items():
        declared[name] = parse(name, table, f"[stats.sets.{name}]")
    chosen = stats.get("sets") if isinstance(stats.get("sets"), list) else stats.get("compute")
    lines: list[str] = []
    if not chosen:
        return declared, lines
    out = {}
    for name in chosen:
        if name in declared:
            out[name] = declared[name]
        elif name in plot_sets:
            raise plot_set_named(name, "[stats] sets")
        else:
            raise HeimdallError(f"[stats] sets names '{name}', which is no stat set and no plot set", where="[stats] sets",
                                hint=did_you_mean(name, [*declared, *plot_sets]) or
                                f"stat sets: {', '.join(declared)}; plot sets: {', '.join(plot_sets) or 'none'}")
    return out, lines


def check(one: StatSet, *, resolve, present: dict, observables, lenses, plot_sets) -> None:
    """At plan time, as plot sets are (V163): each refusal naming its key. `resolve(quantity, what, where)` the value
    indices a filter names (refusing an unknown quantity or tag, with the tags); `present` {quantity: the indices its
    points have}; `observables` the Run's; `lenses` the names declared; `plot_sets` the plot sets' names."""
    at = "all" if one.name == ALL else f"[stats.sets.{one.name}]"
    varied = {q for q, have in present.items() if len(have) > 1}
    for q, what in one.where.items():
        here = f"{at}.where.{q}"
        indices = resolve(q, what, here)
        if q not in varied:
            raise HeimdallError(f"{here}: the Run does not vary {q}", where=here,
                                hint=f"it varies: {', '.join(sorted(varied)) or 'nothing'}")
        if not set(indices) & present[q]:
            raise HeimdallError(f"{here}: {what!r} is a tag no point of the Run has", where=here)
    for q in one.within:
        if q not in varied:
            raise HeimdallError(f"{at}.within names {q}, which the Run does not vary", where=f"{at}.within",
                                hint=did_you_mean(q, sorted(varied)) or f"it varies: {', '.join(sorted(varied)) or 'nothing'}")
    names = list(observables)
    for group, globs in one.groups:
        if not any(matches(o, g) for o in names for g in globs):
            raise HeimdallError(f"{at}.groups.{group} names no observable of the Run", where=f"{at}.groups.{group}",
                                hint=f"its observables: {', '.join(names[:6])}{', …' if len(names) > 6 else ''}")
    if one.lens and one.lens not in lenses:
        raise HeimdallError(f"{at}.lens names '{one.lens}', which is no lens", where=f"{at}.lens",
                            hint=did_you_mean(one.lens, list(lenses)) or f"lenses: {', '.join(lenses)}")
    if one.plot_set and one.plot_set not in plot_sets:
        raise HeimdallError(f"{at}.like names the plot set '{one.plot_set}', which [plot] has not", where=f"{at}.like",
                            hint=did_you_mean(one.plot_set, list(plot_sets)) or f"plot sets: {', '.join(plot_sets) or 'none'}")


def group_weights(one: StatSet, observables) -> dict:
    """Each observable's weight in the set (A6): its own (`weight_of`), and in a group the group's weight over its
    members present; an observable the set leaves out is not here."""
    out = {o: w for o in observables if (w := one.weight_of(o)) is not None}
    for _, globs in one.groups:
        members = [o for o in out if any(matches(o, g) for g in globs)]
        for o in members:
            out[o] = out[o] / len(members)
    return out


def stratum(one: StatSet, values: dict) -> str:
    """A point's stratum (A9): its tag of each quantity the set ranks `within` ("energies=5x41, pdf=a"), its rows' `stratum`,
    a leaderboard each; "" without `within`, one leaderboard."""
    return ", ".join(f"{q}={values.get(q, '–')}" for q in one.within)
