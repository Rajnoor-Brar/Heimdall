"""One job: a plot document written and read, one Run's and the Runs' together (rank 4), V165:
results/<A>/<E>/<R>/plot.toml, what every drawing reads.

doc:plots. It holds two kinds of table:

* **what the run knows**, rewritten by every run of that folder: [source] (the config, the configuration, the
  folder, its tag from its record, Heimdall's revision, when), [axes] (the sweep's axes, plot_points, combine, the fixed values),
  [quantities.<q>] (its points, in its order, as an errand file's: points = [{ tag, value, label, style }], V172)
  and [members.<point>] (each point
  or combined group the pages draw: its value indices, its YODA under the folder, the identity it ran with,
  whether it was complete, the texts its tools give);
* **what the user chooses**, [plot] and [stats]: written once, from the errand file's (resolved: its imports,
  -D, its style_file laid under [plot]'s look keys, the data file's path made absolute), and then kept. It changes
  only by `heimdall draw … --with <config> --keep style` or by hand; a run that finds the config's otherwise says so.

So a drawing needs this file and the folder's points/ alone: no errand file, snapshot, tool folder or stack.
`load` gives what plot.py reads of a run, a configuration and its members (Doc, DocConfiguration,
plot_checks.Member), so the page code is the same for a drawing from a document as it was from a plan.
"""

from __future__ import annotations

import re
import hashlib
import sys
from dataclasses import dataclass, field
from pathlib import Path

import tomli_w

from core.errand import derived
from core.primitives import fileio
from core.errand import schema
from core.primitives import values
from core.errand.config import check_read_for
from core.errand.config_imports import preset_given, presets_named, run_name
from core.errand.config_model import Quantity, count_name
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import cache_root, config_name, records_root, results_root
from plots.plot_data import Member, assembled, data_source, sources_of
from plots.plot_figures import DEFAULT
from plots.plot_style import style_file
from core.errand.sweep import SHARDS, Listed, Point
from core.tools.record import FORMAT, check_format
from core.tools.tools_point import RunFolders, label_of

FILE = "plot.toml"
HEADER = ("# A run's plot document: what every drawing of this folder reads. [source], [axes], [quantities] and\n"
          "# [members] are the run's, rewritten by every run of the folder; [plot] and [stats] are yours: edit them to\n"
          "# restyle this run alone, or take the config's with heimdall draw <A>/<E>/<R> --with <config> --keep style.\n\n")


@dataclass
class DocConfiguration:
    """A configuration as a drawing reads it: its key, label, axes and fixed values."""
    key: str
    folder: str
    vary: list
    plot_points: list
    combine: list
    fixed: dict                   # quantity → "#N" (sweep.select's), the fixed values; the document writes the tag
    serial: int | None = None
    title: str = ""
    chosen: dict = field(default_factory=dict)    # an axis's value indices, from its points spec; absent: all
    stacked: list = field(default_factory=list)   # the combined quantities stacked (design 22): a count is per component


@dataclass
class Doc:
    """An errand as a drawing reads it (plot.py's `errand`): its plot document."""
    path: Path                    # the plot.toml (the page code's messages name it)
    assignment: str
    name: str
    plot: dict
    stats: dict
    quantities: dict
    configuration: DocConfiguration
    source: dict = field(default_factory=dict)
    sweep_runs: bool = False
    ranking: dict = field(default_factory=dict)   # [ranking]: how its statistics are ranked, copied from the config
    left: dict = field(default_factory=dict)      # member → why it is not drawn (a value its [quantities] no longer lists)
    included: dict = field(default_factory=dict)  # "<table>.<key>" → the preset that gave it ([source] presets, laid under)

    @property
    def configurations(self) -> dict:
        return {self.configuration.key: self.configuration}

    def runs(self, wanted=None) -> list[str]:
        return [self.configuration.key]

    def sibling(self, ref: str):
        """Another configuration's plot document, for a compare figure (V165): (Doc, DocConfiguration, members),
        or None when it has none yet. `ref` is a configuration of the same errand file (its newest folder beside
        this one), a record (<A>/<E>/<R>), or "<config>:<cfg>" (that config's configuration, its newest)."""
        if ":" not in ref and ref.count("/") == 2:
            target = results_root() / ref / FILE
        elif ":" in ref:
            from core.errand.config import load as load_config
            from core.tools.serials import resolve
            from core.tools.tools_point import run_folders
            owner = load_config(ref.rsplit(":", 1)[0])
            configuration = owner.pick(ref.rsplit(":", 1)[1])
            if configuration.serial_auto:                   # the Run of its baseline, else where that file last ran
                configuration.serial, line = resolve(owner, configuration, "plot")
                if line:
                    print(line, file=sys.stderr)
            target = path_of(run_folders(owner, configuration).results)
        else:
            import tomllib
            found = []
            for candidate in sorted(self.path.parent.parent.glob(f"*/{FILE}")):
                try:
                    source = tomllib.loads(candidate.read_text(encoding="utf-8")).get("source", {})
                except (OSError, tomllib.TOMLDecodeError):
                    continue
                if source.get("configuration") == ref and source.get("config") == self.source.get("config"):
                    found.append(candidate)
            target = found[-1] if found else None
        return load(target) if target is not None and target.is_file() else None


def path_of(results: Path) -> Path:
    return results / FILE


def rekey(results: Path, keys: dict[str, str]) -> int:
    """A Run's document after `heimdall library adopt`: each member whose `identity` is one of `keys` (an identity the point
    ran with → its library key) names the key, as a run writes it for a library point, so the drawing finds it complete
    through its link. Only those lines change, so the user's [plot] stays as written. The members re-keyed (0 when there
    is no document)."""
    path = path_of(results)
    if not keys or not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8")
    count = 0

    def swap(match: re.Match) -> str:
        nonlocal count
        key = keys.get(match.group(2))
        if key is None:
            return match.group(0)
        count += 1
        return f'{match.group(1)}"{key}"'
    text = re.sub(r'^(identity\s*=\s*)"([0-9a-f]{64})"', swap, text, flags=re.M)
    if count:
        fileio.write_atomic(path, text)
    return count


# ── writing ─────────────────────────────────────────────────────────────────────────────────────

def _chosen(configuration, quantities: dict) -> dict:
    """`[axes].chosen`: each axis that takes other than all its values in order, its values' tags (none: {})."""
    from core.errand.sweep import tag_of
    out = {q: [tag_of(quantities[q], i) for i in found] for q, found in getattr(configuration, "chosen", {}).items()
           if list(found) != list(range(len(quantities[q].values)))}
    return {"chosen": out} if out else {}


def _sweeps(configuration) -> list:
    out = []
    for entry in configuration.vary:
        if isinstance(entry, Listed):
            out.append({"listed": list(entry), "rows": [dict(row) for row in entry.rows]})
        else:
            out.append(entry if isinstance(entry, str) else list(entry))
    return out


#: The tables of a document that get a header of their own (V173): everything below one of these is written
#: inline under it, as an errand file is written by hand ("*": any key). The document's order: members last.
#: The keys of [source]: what `made` and `document` write.
SOURCE_KEYS = ("format", "config", "configuration", "label", "title", "errand", "assignment", "folder", "serial", "mark",
               "labels", "from", "heimdall", "presets", "written", "level")


def check_source(source: dict, path: Path) -> None:
    """[source]'s keys: one it does not know is refused, as an errand file's are."""
    for key in source:
        if key not in SOURCE_KEYS:
            raise HeimdallError(f"unknown key '{key}'", where=f"{path}: [source]",
                                hint=did_you_mean(key, SOURCE_KEYS) or f"known keys: {', '.join(SOURCE_KEYS)}")


HEADERS = (("source",), ("axes",), ("quantities", "*"), ("plot",), ("plot", "data"), ("plot", "data", "map"),
           *(("plot", *at) for at in schema.tree("look") if at != ("data",)), ("plot", "derived"), ("plot", "sets", "*"),
           ("plot", "across", "*"), ("plot", "figures", "*"), ("plot", "looks", "*"), ("stats",), ("ranking",), ("from",),
           ("members", "*"))
ORDER = ("source", "from", "axes", "quantities", "plot", "stats", "ranking", "members")
#: A short figure stays on one line under [plot.figures], `<name> = { … }`, when that line is this wide at most; a
#: longer one gets a header of its own.
INLINE_WIDTH = 100
#: A member's keys in the order a document writes them: what it is first, its value indices after.
MEMBER_ORDER = ("index", "identity", "complete", "planned", "events", "stage", "yoda", "yodas", "choice", "values", "texts")


def _key(k: str) -> str:
    import re
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else tomli_w.dumps({k: 0}).split(" = ")[0]


def _inline(value) -> str:
    """A value as an inline TOML value: a table { k = v, … }, a list [a, b], a string or number as tomli_w writes it."""
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{_key(k)} = {_inline(v)}" for k, v in value.items()) + " }" if value else "{}"
    if isinstance(value, list):
        return "[" + ", ".join(_inline(v) for v in value) + "]"
    return tomli_w.dumps({"x": value})[len("x = "):].rstrip("\n")


def _matches_path(path: tuple, pattern: tuple) -> bool:
    return len(path) == len(pattern) and all(q == "*" or p == q for p, q in zip(path, pattern))


def _kind(path: tuple) -> str:
    """"header" (a table of its own), "collection" (a table whose entries are), or "inline"."""
    if any(_matches_path(path, h) for h in HEADERS):
        return "header"
    if any(len(h) > len(path) and _matches_path(path, h[:len(path)]) for h in HEADERS):
        return "collection"
    return "inline"


def _lines(key: str, value) -> list[str]:
    """`key = value`, a list of tables one entry a line (a quantity's points, a set's curves)."""
    if isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
        return [f"{_key(key)} = ["] + [f"  {_inline(v)}," for v in value] + ["]"]
    return [f"{_key(key)} = {_inline(value)}"]


def _tags(table: dict) -> list[str]:
    """A document quantity's tags, in its points' order."""
    return [str(row.get("tag")) for row in table.get("points", [])]


def by_tag(data: dict) -> dict:
    """A document whose members name their values by tag, and its fixed values too, not by their place in
    [quantities.<q>].points: a point moved, added or taken out of the list leaves every other member's value as it
    was. A value already a tag, or of a quantity the document does not list, stays as it is."""
    tags = {q: _tags(t) for q, t in (data.get("quantities") or {}).items() if isinstance(t, dict)}

    def named(values: dict) -> dict:
        return {q: tags[q][i] if isinstance(i, int) and not isinstance(i, bool) and q in tags and 0 <= i < len(tags[q]) else i
                for q, i in values.items()}

    for entry in (data.get("members") or {}).values():
        for key in ("choice", "values"):
            if isinstance(entry.get(key), dict):
                entry[key] = named(entry[key])
        for shard in (entry.get("shards") or {}).values():
            if isinstance(shard, dict) and isinstance(shard.get("choice"), dict):
                shard["choice"] = named(shard["choice"])
    fixed = (data.get("axes") or {}).get("fixed")
    if isinstance(fixed, dict):
        for q, mark in list(fixed.items()):
            if isinstance(mark, str) and mark[:1] == "#" and mark[1:].isdigit() and q in tags \
                    and 0 <= int(mark[1:]) - 1 < len(tags[q]):
                fixed[q] = tags[q][int(mark[1:]) - 1]
    return data


def dumps(data: dict) -> str:
    """A document as TOML (V172, V173): a header for each of HEADERS' tables, everything below it inline (a member's
    choice and values, a set's pages and curves, a quantity's points a line each), a figure on one line under
    [plot.figures] when it fits INLINE_WIDTH, the tables in ORDER (members last);
    its members' values and its fixed values by tag (by_tag), whichever writer made it."""
    data = by_tag(data)
    out: list[list[str]] = []

    def walk(path: tuple, table: dict) -> None:
        here = [f"[{'.'.join(_key(k) for k in path)}]"]
        nested = []
        items = list(table.items())
        if len(path) == 2 and path[0] == "members":
            items.sort(key=lambda kv: MEMBER_ORDER.index(kv[0]) if kv[0] in MEMBER_ORDER else len(MEMBER_ORDER))
        for k, v in items:
            short = path == ("plot", "figures") and len(f"{_key(k)} = {_inline(v)}") <= INLINE_WIDTH
            if isinstance(v, dict) and _kind(path + (k,)) != "inline" and not short:
                nested.append((k, v))
            else:
                here += _lines(k, v)
        if len(here) > 1 or (_kind(path) == "header" and not nested):
            out.append(here)
        for k, v in nested:
            walk(path + (k,), v)

    for top in sorted(data, key=lambda k: (ORDER.index(k) if k in ORDER else len(ORDER), k)):
        value = data[top]
        if isinstance(value, dict) and _kind((top,)) != "inline":
            walk((top,), value)
        else:
            out.append(_lines(top, value))
    return "\n\n".join("\n".join(block) for block in out) + "\n"


def _rows(values: list, tags: list, labels: list, styles: list) -> list[dict]:
    """A quantity's points as an errand file writes them (V172): { tag, value, label }, and style where it has one."""
    return [{"tag": str(tag), "value": value, "label": label, **({"style": dict(style)} if style else {})}
            for tag, value, label, style in zip(tags, values, labels, styles or [{}] * len(values))]


def _quantity(q) -> dict:
    from core.errand.sweep import label_of, tag_of
    indices = range(len(q.values))
    out = {"points": _rows(list(q.values), [tag_of(q, i) for i in indices], [label_of(q, i) for i in indices], list(q.styles))}
    if q.silent:
        out["silent"] = True
    if q.label:                                           # V539: what a reader sees for it, written only when set
        out["label"] = q.label
    if q.bundles:                                         # resolved, as tags: the document's sets name them alone
        out["bundles"] = {name: [tag_of(q, i) for i in found] for name, found in q.bundles.items()}
    return out


#: A document's [quantities.<q>]'s keys: `exclude`, an older document's, is read as its [axes].chosen.
QUANTITY_KEYS = ("points", "exclude", "silent", "bundles", "label")


def _quantity_of(name: str, table: dict, where: str = "") -> Quantity:
    """A document's [quantities.<q>]: its points (V172), its label (V539), and its bundles as tags lists."""
    for key in table:
        if key not in QUANTITY_KEYS:
            raise HeimdallError(f"unknown key '{key}'", where=f"{where}[quantities.{name}]",
                                hint=did_you_mean(key, QUANTITY_KEYS) or f"known keys: {', '.join(QUANTITY_KEYS)}")
    rows = list(table.get("points", []))
    styles = [dict(r.get("style", {})) for r in rows]
    quantity = Quantity(name, [r.get("value") for r in rows], tags=[str(r["tag"]) for r in rows],
                        labels=[r.get("label", r["tag"]) for r in rows], styles=styles if any(styles) else [],
                        silent=bool(table.get("silent", False)), label=str(table.get("label", "")))
    quantity.bundles = values.read_bundles(quantity, dict(table.get("bundles", {})), f"{where}[quantities.{name}]")
    return quantity


def with_derived(doc, members: list) -> None:
    """A loaded document's derived axes: each a quantity of `doc`, and each member that has the source its index
    in it (a member without the source has none)."""
    built = derived.axes(doc.plot, doc.quantities, f"{doc.path}: [plot]")
    doc.quantities.update({name: quantity for name, (quantity, _) in built.items()})
    for member in members:
        member.values.update(derived.extended(member.values, built))


def _member(plan) -> dict:
    """A plan's or a recorded member's entry: what the pages need of it. A planned point complete with other
    inputs than its plan has now (a card changed, the stack rebuilt) is drawn as recorded (V158): its entry
    names the identity it ran with, and `planned`, the one it would run with now."""
    from core.tools.record import recorded_identity
    sources = sources_of(plan)                    # its YODA products: `yoda` for one, `yodas` for several (round 49)
    planned = None
    if isinstance(plan, Member):
        identity = plan.identity or ""
        complete, texts = plan.recorded is not None and plan.recorded == plan.identity, dict(plan.texts)
    else:
        made = recorded_identity(plan)
        identity, complete = made or plan.identity or "", made is not None
        if made is not None and made == plan.identity and getattr(plan, "library", ""):
            identity = plan.library          # a library point's .complete holds its key, which a reader compares with this
        planned = plan.identity if made is not None and made != plan.identity else None
        texts = {k: v for step in plan.rendered.values() for k, v in step.texts.items()}
    point = plan.point
    entry = {"index": point.index, "choice": dict(point.choice), "values": dict(plan.values),
             "identity": identity, "complete": bool(complete and sources and all(s.is_file() for s in sources))}
    if planned:
        entry["planned"] = planned
    events = getattr(plan, "events", 0) or _provenance_events(plan.folders, point.name)
    if events:
        entry["events"] = int(events)
    if point.stage:
        entry["stage"] = point.stage
    if sources:
        results = plan.folders.results
        said = [str(s.relative_to(results)) if s.is_relative_to(results) else str(s) for s in sources]
        entry.update({"yoda": said[0]} if len(said) == 1 else {"yodas": said})
    if texts:
        entry["texts"] = texts
    shards = getattr(plan, "shards", None) or []                # design 22 P5: a set may draw one, <point>/<shard>
    if getattr(plan, "quorum", 0) and complete:                 # spares (V596): the shards its curve holds, as run
        entry["merged_shards"] = _provenance(plan.folders, point.name).get("shards_merged", [])
    if shards:
        entry["shards"] = {shard.point.name.rsplit("/", 1)[1]: {k: v for k, v in _member(shard).items() if k in SHARD_KEYS}
                           for shard in shards}
    return entry


#: What a member's entry keeps of each of its shards: enough to draw one alone.
SHARD_KEYS = ("identity", "complete", "planned", "events", "yoda", "yodas", "choice")


def _provenance(folders, name: str) -> dict:
    """A point's provenance.json, {} when it has none."""
    import json
    path = folders.points / name / "provenance.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    check_format(data, path)
    return data if isinstance(data, dict) else {}


def _provenance_events(folders, name: str) -> int:
    """The events a point ran with, as its provenance says (0 when none)."""
    value = _provenance(folders, name).get("events", 0)
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def unpreset(errand, name: str, table: dict | None) -> dict:
    """A config's or a document's [<name>] without the keys a preset gave it: a document keeps the user's choices; its
    presets are read when it is."""
    given = preset_given(errand, name)
    return {k: v for k, v in (table or {}).items() if k not in given}


def ranking_chosen(errand) -> dict:
    """The config's [ranking] as a document keeps it."""
    return unpreset(errand, "ranking", getattr(errand, "ranking", None))


def chosen_of(errand, configuration, members: list, picks=None) -> tuple[dict, dict]:
    """The errand file's [plot] and [stats] as a document keeps them: its style_file laid under [plot]'s look keys, the data
    file's path absolute (Rivet's own data named as it is); its sets named (V167), the totality set first
    (sweep_sets.totality, from these members and `configuration`'s axes: the run's own, unless the config defines
    one), and [errand].draw's list (of `picks`, the config's configuration; else `configuration`) as `draw`."""
    picks = picks if picks is not None else configuration
    from core.errand.sweep_sets import TOTALITY, named_sets, totality
    plot = {k: v for k, v in unpreset(errand, "plot", errand.plot).items() if k not in (ACROSS, FROM)}   # the Name level's (V169, V224)
    if plot:
        sets = named_sets(plot.get("sets"))
        plot["sets"] = {TOTALITY: totality(configuration, members), **sets} if TOTALITY not in sets else sets
        picked = getattr(picks, "draw", None)
        if isinstance(picked, list) and "draw" not in plot:
            plot["draw"] = list(picked)
    plot = _styled_and_sourced(errand, plot)
    return plot, unpreset(errand, "stats", getattr(errand, "stats", None))


def _styled_and_sourced(errand, plot: dict) -> dict:
    """An errand's [plot] with its style_file laid under it and its data file made a path (a rivet: name kept)."""
    named = plot.pop("style_file", DEFAULT)
    if named not in (DEFAULT, None, schema.NATIVE):
        from plots.plot_style import lay_under
        plot = lay_under(style_file(named, errand.assignment, f"{errand.path}: [plot].style_file", errand.folder), plot)
    data = plot.get("data")
    if isinstance(data, dict) and isinstance(data.get("file"), str) and not data["file"].startswith("rivet:"):
        plot["data"] = {**data, "file": str(data_source(data["file"], errand, convert=False))}
    return plot


#: [plot]'s key that trims a Run's document to what its points use (doc:plots).
TRIM_KEY = "only_import_used"
#: A set's filters, each a table or (pages, curves) a list of tables: the union.
SET_FILTERS = ("where", "pages", "curves", "reference")


def _used(quantities: dict, members: dict) -> dict[str, set[int]]:
    """quantity → the value indices a document's members use (their choice and values, swept and fixed)."""
    out: dict[str, set[int]] = {}
    for entry in members.values():
        for name, index in {**entry.get("choice", {}), **entry.get("values", {})}.items():
            if name in quantities and isinstance(index, int):
                out.setdefault(name, set()).add(index)
    return out


def _selects(table: dict, read: dict, members: dict) -> bool | None:
    """Whether a filter matches a member: each quantity's value among the indices it names. None: it names a quantity the
    document has not, or a value no quantity has (the drawing says which)."""
    from core.errand.sweep_sets import _bare
    found = {}
    for name, what in table.items():
        if name not in read:
            return None
        items = [bare for i in (what if isinstance(what, list) else [what]) for bare in _bare(i)]
        try:
            found[name] = set(values.resolve(read[name], items, "", said="a set names"))
        except HeimdallError:
            return None
    return any(all({**m.get("choice", {}), **m.get("values", {})}.get(n) in idx for n, idx in found.items())
               for m in members.values())


def trim(plot: dict, quantities: dict, members: dict) -> tuple[dict, list[str]]:
    """A document's [plot] with only what its members use (only_import_used, doc:plots): each [plot.looks.<q>] the tags
    they use (a quantity the document has not, gone; a derived axis's, kept), the sets whose filters select one of
    them (one naming a quantity the document has not, gone; totality kept), and a curves filter's value looks of
    used tags. A `draw` that would be left with no set is kept as written, its sets with it: an empty one draws nothing
    and says nothing. (the trimmed [plot], the sets that select no member). [quantities] is not trimmed: sets resolve
    against it. `members`: a plan's, by index, or a written document's, by tag."""
    from core.errand.sweep_sets import TOTALITY
    read = {name: _quantity_of(name, table) for name, table in quantities.items()}
    places = {name: {tag: i for i, tag in enumerate(quantity.tags)} for name, quantity in read.items()}
    members = {name: {**entry, **{key: _placed(entry[key], places) for key in ("choice", "values") if key in entry}}
               for name, entry in members.items()}
    used = _used(quantities, members)
    derived_axes = set(plot.get("derived") or {})
    out = dict(plot)
    if isinstance(plot.get("looks"), dict):
        out["looks"] = {}
        for name, looks in plot["looks"].items():
            if name in derived_axes or not isinstance(looks, dict):
                out["looks"][name] = looks
            elif name in read:
                tags = {read[name].tags[i] for i in used.get(name, ())}
                if kept := {tag: look for tag, look in looks.items() if tag in tags}:
                    out["looks"][name] = kept
    dropped = []
    if isinstance(plot.get("sets"), dict):
        out["sets"] = {}
        for name, spec in plot["sets"].items():
            if name == TOTALITY or not isinstance(spec, dict):
                out["sets"][name] = spec
                continue
            selects = True
            for key in SET_FILTERS:
                given = spec.get(key)
                tables = [t for t in (given if isinstance(given, list) else [given]) if isinstance(t, dict)]
                if tables:
                    said = [_selects({q: v for q, v in t.items() if q not in derived_axes}, read, members) for t in tables]
                    selects = selects and any(said)
            merges = spec.get("merge")
            for entry in merges if isinstance(merges, list) else [merges] if merges else []:
                if isinstance(entry, dict) and any(k not in read and k not in derived_axes
                                                   for k in entry if k not in ("how", "label", "tag", "band", "settings")):
                    selects = False
            if not selects:
                dropped.append(name)
                continue
            out["sets"][name] = _curve_looks(spec, read, used)
    if dropped and isinstance(out.get("draw"), list):
        if left := [name for name in out["draw"] if name not in dropped]:
            out["draw"] = left
        else:
            out["sets"].update({name: plot["sets"][name] for name in out["draw"]})
    return out, dropped


def _curve_looks(spec: dict, read: dict, used: dict) -> dict:
    """A set's curves filters without the value looks ({ tag = …, colour = … }) of tags no member uses; a quantity's
    filter that would be left empty stays as written."""
    curves = spec.get("curves")
    if not curves:
        return spec
    def kept(table):
        if not isinstance(table, dict):
            return table
        out = {}
        for name, what in table.items():
            if name not in read or not isinstance(what, list):
                out[name] = what
                continue
            tags = {read[name].tags[i] for i in used.get(name, ())}
            left = [i for i in what if not (isinstance(i, dict) and "tags" not in i and str(i.get("tag", "")) not in tags
                                            and "tag" in i)]
            out[name] = left or what
        return out
    return {**spec, "curves": [kept(t) for t in curves] if isinstance(curves, list) else kept(curves)}


def gained(kept: dict, trimmed: dict) -> tuple[dict, list[str]]:
    """A kept document's [plot] with the looks of used values it has none for, from the trimmed config's: a look already
    kept is never changed. (the [plot], the tags given a look)."""
    added, looks = [], {q: dict(t) if isinstance(t, dict) else t for q, t in (kept.get("looks") or {}).items()}
    for name, given in (trimmed.get("looks") or {}).items():
        if not isinstance(given, dict) or not isinstance(looks.get(name, {}), dict):
            continue
        for tag, look in given.items():
            if tag not in looks.setdefault(name, {}):
                looks[name][tag] = look
                added.append(tag)
    return ({**kept, "looks": looks} if added else kept), added


def known(errand, configuration, members: list) -> dict:
    """The tables a run rewrites: [source], [axes], [quantities], [members]."""
    from core.errand.quantities import static_values
    from core.tools.record_snapshot import run_labels, run_mark
    names = {q for m in members for q in (*m.values, *m.point.choice)}      # a combined group's: its choice alone
    names |= {q for e in configuration.vary for q in ([e] if isinstance(e, str) else e)}   # every axis, combined too
    static = static_values(errand, configuration) if hasattr(configuration, "chain") else {}   # a Configuration, not a drawing's
    from core.primitives.paths import heimdall_root
    from core.tools.record import git_state
    entries = {m.point.name: _member(m) for m in members}
    for member in members:                     # a merged point's plan keeps what its merge reads: a set may name the rest
        if getattr(member, "shards", None) and not isinstance(member, Member):
            entry = entries[member.point.name]
            entry["values"] = {**{q: i for q, i in static.items() if q in errand.quantities}, **entry["values"]}
            names |= {q for q in static if q in errand.quantities}
    revision = git_state(heimdall_root()).get("revision", "")
    results = members[0].folders.results if members else None
    mark = run_mark(members[0].folders.record) if members else None            # V223: the record's, the truth
    labels = run_labels(members[0].folders.record) if members else {}
    return {
        "source": {"format": FORMAT, "config": config_name(errand) if hasattr(errand, "imported") else errand.source.get("config", ""),
                   "configuration": configuration.key, "label": label_of(configuration),
                   "title": getattr(configuration, "title", "") or "",
                   "errand": run_name(errand, configuration), "assignment": errand.assignment,
                   "folder": str(results.relative_to(results_root())) if results and results.is_relative_to(results_root()) else "",
                   **({"serial": configuration.serial} if configuration.serial is not None else {}),
                   **({"mark": mark} if mark else {}),
                   **({"labels": labels} if labels else {}),
                   **({"heimdall": revision} if revision else {}),
                   "presets": presets_written(errand),
                   "written": fileio.iso()},
        "axes": {"vary": _sweeps(configuration), "plot_points": list(configuration.plot_points),
                 "combine": list(configuration.combine), **_chosen(configuration, errand.quantities),
                 **({"stacked": _stacked(configuration)} if _stacked(configuration) else {}),
                 "fixed": {q: f"#{i + 1}" for q, i in static.items()} if static else dict(configuration.fixed)},
        "quantities": {q: _quantity(errand.quantities[q]) for q in errand.quantities if q in names},
        "members": entries,
    }



def _stacked(configuration) -> list[str]:
    """The combined quantities a configuration stacks (design 22): its merged points' counts are a component's."""
    combine = configuration.combine if isinstance(configuration.combine, dict) else {}
    return [q for q, mode in combine.items() if mode == "stack"]

def write(errand, configuration, members: list) -> tuple[Path | None, list[str]]:
    """results/<A>/<E>/<R>/plot.toml (V165) for these members (the points, or the combined groups): what the run knows
    rewritten, what the user chose kept (written from the config the first time). Returns the file and what to
    say: the config's [plot] differing from the document's kept one."""
    if not members:
        return None, []
    check_read_for(errand, configuration)                                       # V179: its own data, not another's
    target = path_of(members[0].folders.results)
    made = known(errand, configuration, members)
    notes = []
    plot, stats = chosen_of(errand, configuration, members)
    trimming = plot.get(TRIM_KEY, True) is not False
    if trimming:
        draw = list(plot.get("draw") or [])
        plot, dropped = trim(plot, made["quantities"], made["members"])
        drawn = [name for name in dropped if name in draw]
        if drawn and len(drawn) == len(draw):
            notes.append(f"plot: draw's {', '.join(drawn)} select(s) none of this Run's points: nothing is drawn")
        elif drawn:
            notes.append(f"plot: {', '.join(drawn)} in draw select(s) none of this Run's points: left out")
    ranking = ranking_chosen(errand)
    if target.is_file():
        import tomllib
        try:
            kept = tomllib.loads(target.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as error:
            raise HeimdallError(f"the plot document cannot be read: {error}", where=str(target),
                           hint="fix it, or remove it: the next run writes it again from the config") from None
        if "plot" in kept or "stats" in kept:
            if trimming and "plot" in kept:
                kept["plot"], added = gained(kept["plot"], plot)
                if added:
                    notes.append(f"plot: {len(added)} new value(s) take their look from the config: {', '.join(added)}")
            mine = trim(kept.get("plot", {}), made["quantities"], made["members"])[0] if trimming else kept.get("plot", {})
            if (mine, kept.get("stats", {})) != (plot, stats):
                rel = made["source"]["folder"] or str(target.parent)
                notes.append(f"the config's [plot] differs from {rel}/{FILE}'s, which is drawn: heimdall draw {rel} "
                             f"--with {made['source']['config']} --keep style takes the config's")
            plot, stats = kept.get("plot", {}), kept.get("stats", {})
        if "ranking" in kept:
            ranking = kept["ranking"]                                           # the user's, as [plot] and [stats] are
    made["plot"] = plot
    if stats:
        made["stats"] = stats
    if ranking:
        made["ranking"] = ranking
    target.parent.mkdir(parents=True, exist_ok=True)
    fileio.write_atomic(target, HEADER + dumps(made))
    return target, notes


def write_chosen(target: Path, plot: dict, stats: dict, wanted: dict | None = None, ranking: dict | None = None) -> list[str]:
    """A document's [plot] and [stats] replaced (--keep style), its [ranking] when `ranking` is given, and a Name level's
    [from] when `wanted` (V224); what the run knows left as it is. The sets left out, which select none of its points."""
    import tomllib
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    if wanted is not None:
        data["from"] = dict(wanted)
    dropped: list[str] = []
    if "members" in data and plot.get(TRIM_KEY, True) is not False:
        plot, dropped = trim(plot, data.get("quantities", {}), data["members"])
    data["plot"] = plot
    data.pop("stats", None)
    if stats:
        data["stats"] = stats
    if ranking is not None:
        data.pop("ranking", None)
        if ranking:
            data["ranking"] = dict(ranking)
    fileio.write_atomic(target, (ACROSS_HEADER if "members" not in data and "from" in data else HEADER) + dumps(data))
    return dropped


def write_mark(target: Path, mark: str | None, labels: dict | None = None) -> None:
    """A document's [source].mark and [source].labels set from its record's (None, {}: removed), the rest left as it is
    (`heimdall mark`)."""
    import tomllib
    try:
        data = tomllib.loads(target.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise HeimdallError(f"the plot document cannot be read: {error}", where=str(target),
                            hint="fix it, or remove it: the next run writes it again from the config") from None
    source = data.setdefault("source", {})
    source.pop("mark", None)
    source.pop("labels", None)
    if mark:
        source["mark"] = mark
    if labels:
        source["labels"] = dict(labels)
    fileio.write_atomic(target, HEADER + dumps(data))


# ── reading ─────────────────────────────────────────────────────────────────────────────────────

def _folders(results: Path, assignment: str) -> RunFolders:
    """A document's folders: records/ and .cache/ where its folder of results/ says; a folder copied elsewhere
    has its working files in .cache/<A>/plots/elsewhere/<its path's hash>/."""
    results = results.resolve()
    root = results_root().resolve()
    if results.is_relative_to(root) and len(results.relative_to(root).parts) == 3:
        rel = results.relative_to(root)
        return RunFolders(assignment, records_root() / rel, results, cache_root() / rel.parts[0] / "plots" / Path(*rel.parts[1:]))
    key = hashlib.sha256(str(results).encode()).hexdigest()[:12]
    return RunFolders(assignment, results / ".records", results, cache_root() / assignment / "plots" / "elsewhere" / key)


def _sweeps_of(entries: list) -> list:
    out = []
    for entry in entries:
        if isinstance(entry, dict):
            out.append(Listed(entry["listed"], [dict(row) for row in entry["rows"]]))
        else:
            out.append(entry)
    return out


def with_presets(data: dict, source: dict, path: Path) -> tuple[dict, dict]:
    """A document's [plot], [stats] and [ranking] with its presets laid under them, as they are in the checkout now (G9),
    and which preset gave each key."""
    from core.errand.config_imports import laid
    own = {t: dict(data.get(t, {})) for t in ("plot", "stats", "ranking")}
    return laid(own, presets_named(source), source.get("assignment", ""), f"{path}: [source].presets")


def presets_written(errand):
    """What a document's [source] presets says: the config's presets as resolved, false for none."""
    named = getattr(errand, "presets", None)
    if named is None:                                        # a document's own errand (rewritten from its record)
        named = presets_named(getattr(errand, "source", None) or {})
    return list(named) or False


def load(path: Path, folders: RunFolders | None = None) -> tuple[Doc, DocConfiguration, list[Member]]:
    """A plot document: the run, configuration and members a drawing reads. A member is complete when its
    record's .complete holds the identity the document names (records/ there), else as the document says.
    `folders`: draw into these instead (pages, numbers, working files, logs); each member's YODA and
    completeness are still read from the document's own, which nothing writes then."""
    import tomllib
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise HeimdallError(f"no plot document: {error.strerror}", where=str(path),
                       hint="a run writes it") from None
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"the plot document cannot be read: {error}", where=str(path)) from None
    from core.errand import config_check
    schema.walk(data, "document", str(path))                 # what the user may change, as an errand file's
    for table, rules in (("plot", config_check.plot_rules), ("stats", config_check.stats_rules), ("ranking", config_check.ranking_rules)):
        if table in data:
            rules(data[table], f"{path}: [{table}]")
    if "members" not in data and "from" in data:             # the runs of an errand file together (V169)
        return load_across(path, data, folders)
    missing = [t for t in ("source", "axes", "members") if t not in data]
    if missing:
        raise HeimdallError(f"the plot document has no [{missing[0]}]", where=str(path),
                       hint="a run writes it whole")
    source, axes = data["source"], data["axes"]
    check_format(source, path)
    check_source(source, path)
    quantities = {name: _quantity_of(name, table, f"{path}: ") for name, table in data.get("quantities", {}).items()}
    places = {name: {tag: i for i, tag in enumerate(_tags(table))} for name, table in data.get("quantities", {}).items()}
    fixed = {q: f"#{places[q][mark] + 1}" if isinstance(mark, str) and q in places and mark in places[q] else mark
             for q, mark in dict(axes.get("fixed", {})).items()}
    chosen = {q: [places[q][t] for t in tags if t in places.get(q, {})] for q, tags in dict(axes.get("chosen", {})).items()}
    for name, table in data.get("quantities", {}).items():          # an older document's exclude: the values it kept
        if table.get("exclude") and name not in chosen:
            chosen[name] = [i for i in range(len(_tags(table))) if i + 1 not in set(table["exclude"])]
    configuration = DocConfiguration(source.get("configuration", ""), source.get("label", source.get("configuration", "")),
                                     _sweeps_of(axes.get("vary", [])), list(axes.get("plot_points", [])),
                                     list(axes.get("combine", [])), fixed, source.get("serial"),
                                     source.get("title", ""), chosen, list(axes.get("stacked", [])))
    tables, gave = with_presets(data, source, path)
    doc = Doc(path, source.get("assignment", ""), source.get("errand", ""), tables["plot"], tables["stats"],
              quantities, configuration, dict(source), ranking=tables["ranking"], included=gave)
    own = _folders(path.parent, doc.assignment)
    members = []
    for name, entry in data["members"].items():
        values, choice, gone = _placed(entry.get("values", {}), places), _placed(entry.get("choice", {}), places), None
        for q, i in {**values, **choice}.items():
            if isinstance(i, str):
                gone = f"its {q} {i} is not in [quantities.{q}]"
                break
        if gone:
            doc.left[name] = gone
            continue
        yodas = _yodas(entry, own)
        yoda = assembled(name, yodas, (folders or own).pages)
        marker = own.points / name / ".complete"
        if own.record.is_dir():
            recorded = marker.read_text(encoding="utf-8").strip() if marker.is_file() else None
        else:                                                # copied away from its records: as it says
            recorded = entry.get("identity", "") if entry.get("complete") else None
        point = Point(index=int(entry.get("index", 0)), name=name, choice=choice, stage=entry.get("stage", ""))
        context = {**({"planned": entry["planned"]} if entry.get("planned") else {}),
                   **({"events": int(entry["events"])} if entry.get("events") else {})}
        members.append(Member(point, values, folders or own, yoda, dict(entry.get("texts", {})), context,
                              entry.get("identity", ""), recorded,
                              _shard_members(name, entry, values, places, own, folders, dict(entry.get("texts", {}))),
                              yodas if len(yodas) > 1 else []))
    check_indices(path, quantities, members)
    with_derived(doc, members)
    return doc, configuration, members


def _shard_members(name: str, entry: dict, values: dict, places: dict, own, folders, texts: dict) -> list:
    """A member's shards as its entry keeps them (design 22 P5), each a Member named <point>/shards/<tag>, complete by
    its own marker; a shard whose value the document no longer lists is left out."""
    out = []
    for tag, shard in (entry.get("shards") or {}).items():
        choice = _placed(shard.get("choice", {}), places)
        if any(isinstance(i, str) for i in choice.values()):
            continue
        full = f"{name}/{SHARDS}/{tag}"
        yodas = _yodas(shard, own)
        yoda = assembled(full, yodas, (folders or own).pages)
        marker = own.points / full / ".complete"
        if own.record.is_dir():
            recorded = marker.read_text(encoding="utf-8").strip() if marker.is_file() else None
        else:
            recorded = shard.get("identity", "") if shard.get("complete") else None
        context = {**({"planned": shard["planned"]} if shard.get("planned") else {}),
                   **({"events": int(shard["events"])} if shard.get("events") else {})}
        out.append(Member(Point(index=0, name=full, choice=choice), {**values, **choice}, folders or own, yoda, texts,
                          context, shard.get("identity", ""), recorded, yodas=yodas if len(yodas) > 1 else []))
    return out


def _yodas(entry: dict, own) -> list[Path]:
    """A member's (or shard's) YODA products as its entry names them: `yoda`, one, or `yodas`, several (round 49), each
    under the document's results/ unless absolute."""
    named = entry.get("yodas") or ([entry["yoda"]] if entry.get("yoda") else [])
    return [own.results / y if not Path(y).is_absolute() else Path(y) for y in named]


def _placed(values: dict, places: dict) -> dict:
    """A member's values as indices into its document's [quantities]: a tag by its place there now (a tag the list no
    longer has stays a string, for load to leave the member out), an index (a document written before tags) as it is."""
    return {q: places[q].get(i, i) if isinstance(i, str) and q in places else i for q, i in values.items()}


def check_indices(path: Path, quantities: dict, members: list) -> None:
    """Every member's value is one of its quantity's points: a document written before tags names a value by its place
    in [quantities.<q>].points, so a point taken out of its list would move every later one's label."""
    for member in members:
        for name, index in member.values.items():
            quantity = quantities.get(name)
            if quantity is not None and not (isinstance(index, int) and 0 <= index < len(quantity.values)):
                raise HeimdallError(f"member {member.point.name} has {name} #{index + 1 if isinstance(index, int) else index}, "
                                    f"but [quantities.{name}] has {len(quantity.values)} point(s)", where=str(path),
                                    hint="this document names its members' values by place: put the point back")


def find(name: str) -> Path | None:
    """The plot document a command's argument names: a record (<A>/<E>/<R>), a path into records/ or
    results/ (or into a folder of results/), or any folder holding a plot.toml. None when it names none."""
    path = Path(name).expanduser()
    if path.is_dir() and (path / FILE).is_file():
        return (path / FILE).resolve()
    if path.is_file() and path.name == FILE:
        return path.resolve()
    from core.tools.record_snapshot import record_of
    try:
        found = record_of(name, need_snapshot=False)
    except HeimdallError:
        return None
    if found is None:
        return None
    doc = results_root() / found.relative_to(records_root()) / FILE
    return doc if doc.is_file() else None


# ── the runs of an errand file together (V169): results/<A>/<E>/plot.toml ─────────────────────────────────

#: An errand file's sets across its runs, [plot.across.<set>] (V169).
ACROSS = "across"
#: [plot.across_from] (V224): the errand file's [from], its keys the schema's table of that name.
FROM = "across_from"
#: [from]'s keys when the config gives none (V169).
FROM_DEFAULT = {"runs": ["*"], "prefer": "last"}
#: An unmarked run's @mark among marked ones: its label (its value is "").
UNMARKED = "unmarked"
NO_LABEL = "unlabelled"            # a Run without a label among Runs with it: its tag there (its label "–")
UNSET = "unset"                    # a quantity a Run never names: its tag there, never guessed (across-axes)
UNSET_LABEL = "not set"


def run_label(folder: str, mark: str = "", serial: int | None = None) -> str:
    """How a Run is named where Runs meet: `NN·<its mark, else its folder's label>` (03·nlo, 04·pdfs), its serial the one its
    document records, else (an older document) the folder's leading digits; one with none is named by its mark or folder
    alone. Always shown, so a Run added later changes no label."""
    found = re.match(r"(\d+)[_.-]?(.*)$", folder)
    if serial is not None:
        rest = found.group(2) if found and int(found.group(1)) == serial else folder
        return f"{serial:02d}·{mark or rest or folder}"
    digits, rest = (found.group(1), found.group(2)) if found else ("", folder)
    return f"{digits}·{mark or rest or folder}" if digits else (mark or folder)


ACROSS_HEADER = ("# The runs of an errand file together: their members, drawn into this folder's plots/<set>/ and\n"
                 "# statistics/<set>/. [from] says which runs (globs of their folders) and which point a duplicate is;\n"
                 "# [plot] and [stats] are yours (from the config's [plot] and its [plot.across] sets, by a run or --keep style).\n\n")


def across_path(assignment: str, errand: str) -> Path:
    return results_root() / assignment / errand / FILE


def across_chosen(errand) -> tuple[dict, dict]:
    """The Name level's [plot] and [stats], from an errand file: its [plot] (resolved as a run's) with its
    [plot.across] sets as the sets, and its [stats]."""
    from core.errand.sweep_sets import named_sets
    plot = unpreset(errand, "plot", errand.plot)
    plot = _styled_and_sourced(errand, plot)
    plot["sets"] = named_sets(plot.pop(ACROSS, None))
    plot.pop(FROM, None)                                    # the document's [from] (from_of)
    plot.pop("draw", None)
    figures = {k: v for k, v in (plot.get("figures") or {}).items() if not (isinstance(v, dict) and v.get("class") == "compare")}
    if "figures" in plot:                                   # a compare figure is one run's view of others: not here
        plot["figures"] = figures
    return plot, unpreset(errand, "stats", getattr(errand, "stats", None))


def from_of(errand) -> dict:
    """The Name level's [from] as an errand file gives it (V224): [plot.across_from] over the defaults (every run, the
    later of two the same point)."""
    return {**FROM_DEFAULT, **dict((errand.plot or {}).get(FROM) or {})}


def write_across(errand) -> tuple[Path | None, bool]:
    """results/<A>/<E>/plot.toml for an errand file with [plot.across] sets: written when there is none (what the
    user chooses is theirs after: --keep style rewrites it). Returns it and whether it was written now."""
    if not (errand.plot or {}).get(ACROSS):
        return None, False
    from core.errand.config_imports import errand_folder
    target = across_path(errand.assignment, errand_folder(errand, "plot <A>/<E>/across"))
    if target.is_file():
        return target, False
    plot, stats = across_chosen(errand)
    made = {"source": {"format": FORMAT, "config": config_name(errand), "errand": target.parent.name, "assignment": errand.assignment, "level": "name",
                       "presets": presets_written(errand), "written": fileio.iso()},
            "from": from_of(errand), "plot": plot}
    if stats:
        made["stats"] = stats
    if ranking_chosen(errand):
        made["ranking"] = ranking_chosen(errand)
    target.parent.mkdir(parents=True, exist_ok=True)
    fileio.write_atomic(target, ACROSS_HEADER + dumps(made))                                 # whole or not at all, as the other documents
    return target, True


@dataclass
class _Across:
    """What the stages of `load_across` share: the document's own tables, the Runs loaded, then what each stage
    adds (their counts, the quantities across them, the Runs' marks and labels), each field set once."""
    path: Path
    source: dict
    prefer: str
    ignored: list
    loaded: list                                             # (run name, doc, configuration, members), by folder
    usual: dict = field(default_factory=dict)                # a run's event count: what its members ran with
    tags: dict = field(default_factory=dict)                 # a quantity → (tag, label, value, style) across the Runs
    lacking: dict = field(default_factory=dict)              # a quantity some Run never names: its tag there, "unset"
    counts: list = field(default_factory=list)
    configurations: list = field(default_factory=list)
    run_marks: dict = field(default_factory=dict)
    marked: list = field(default_factory=list)
    run_labels: dict = field(default_factory=dict)
    label_keys: list = field(default_factory=list)
    label_values: dict = field(default_factory=dict)
    quantities: dict = field(default_factory=dict)


def load_across(path: Path, data: dict, into: RunFolders | None = None) -> tuple[Doc, DocConfiguration, list[Member]]:
    """The Name level (V169): every run's plot document beside it ([from].runs, globs of their folders), their
    members together, each named <R>__<point>, its quantities' indices by tag across the runs, with the
    attributes @run (its folder), @events (its event count, a tag like 10M), @configuration and, when a run is
    marked, @mark (its [source].mark; "" for an unmarked one, labelled unmarked; V224); @events and @mark count as
    axes (pages and labels may follow them), the others are named to be used. A point two runs have alike
    (every value's tag, the event count, the mark and the labels the same) is the later run's with prefer = "last" (said), both with "all".
    [from].ignore (V224): quantities (or @events) that are no axis: out of every member's choice and of what makes
    two points the same, kept in its values; each holds one value within a run."""
    across = _runs_loaded(path, data)
    _values_across(across)
    _quantities_across(across)
    assignment = across.source.get("assignment") or across.loaded[0][1].assignment
    errand = across.source.get("errand") or across.loaded[0][1].name
    folder = path.parent
    rel = folder.relative_to(results_root()) if folder.is_relative_to(results_root()) else Path(assignment) / errand
    folders = into or RunFolders(assignment, records_root() / rel, folder,
                                 cache_root() / assignment / "plots" / Path(*rel.parts[1:]) / "_across")
    members, swept, shadowed, kept = _members_across(across, folders)
    configuration = DocConfiguration(ACROSS, errand, [[q] for q in swept], [], [], {}, None, f"{errand}: its runs together")
    tables, gave = with_presets(data, across.source, path)
    doc = Doc(path, assignment, errand, tables["plot"], tables["stats"], across.quantities, configuration,
              {**across.source, "shadowed": shadowed, **({"ignored": kept} if kept else {})}, ranking=tables["ranking"],
              included=gave, left={f"{run_name}__{name}": why for run_name, run_doc, _, _ in across.loaded
                                   for name, why in run_doc.left.items()})
    with_derived(doc, members)
    return doc, configuration, members


def _runs_loaded(path: Path, data: dict) -> _Across:
    """Stage 1: the document's [source] checked, and the Runs [from].runs names loaded, each from its plot document."""
    import fnmatch
    source, wanted = dict(data.get("source", {})), dict(data.get("from", {}))
    check_source(source, path)
    globs, prefer = list(wanted.get("runs", FROM_DEFAULT["runs"])), wanted.get("prefer", FROM_DEFAULT["prefer"])
    ignored = list(dict.fromkeys(wanted.get("ignore", [])))
    folder = path.parent
    runs = [d for d in sorted(folder.iterdir()) if d.is_dir() and (d / FILE).is_file() and any(fnmatch.fnmatchcase(d.name, g) for g in globs)]
    if not runs:
        raise HeimdallError(f"no Run beside {path} has a plot document", where=f"{path}: [from].runs",
                       hint="runs = [\"04_*\", …] names them")
    return _Across(path, source, prefer, ignored, [(d.name, *load(d / FILE)) for d in runs])


def _values_across(across: _Across) -> None:
    """Stage 2: each Run's usual event count, every quantity's values across the Runs (a Run that never names one
    gives it "unset"), [from].ignore checked (V224), and the event counts."""
    loaded = across.loaded
    for run, doc, _, own in loaded:
        seen_counts = [n for n in (_member_events(doc, m) for m in own) if n]
        across.usual[run] = max(set(seen_counts), key=seen_counts.count) if seen_counts else 0
    for _, doc, _, _ in loaded:
        for name, q in doc.quantities.items():
            have = across.tags.setdefault(name, [])
            for i in range(len(q.values)):
                tag = q.tags[i] if q.tags else str(q.values[i])
                if tag not in [t for t, *_ in have]:
                    have.append((tag, q.labels[i] if q.labels else tag, q.values[i], q.styles[i] if q.styles else {}))
    for name, have in across.tags.items():
        if any(name not in m.values for _, _, _, own in loaded for m in own):
            blank = UNSET
            while blank in [t for t, *_ in have]:            # a value tagged "unset" keeps its name
                blank += "_"
            have.append((blank, UNSET_LABEL, blank, {}))
            across.lacking[name] = blank
    for name in across.ignored:                              # V224: a quantity of the runs, or @events
        if name != "@events" and name not in across.tags:
            allowed = [*across.tags, "@events"]
            raise HeimdallError(f"[from].ignore names '{name}', which is no quantity of the Runs",
                                where=f"{across.path}: [from].ignore",
                                hint=did_you_mean(name, allowed) or f"it takes: {', '.join(allowed)}")
    across.counts = sorted({n for run_name, doc, _, own in loaded for n in
                            [_member_events(doc, m) or across.usual[run_name] for m in own] if n})


def _quantities_across(across: _Across) -> None:
    """Stage 3: the Runs' marks and labels, and the quantities across them: each of theirs by tag, then @run,
    @events, @configuration, @mark (when a Run is marked) and each label's @key."""
    loaded, folder = across.loaded, across.path.parent
    across.configurations = configurations = list(dict.fromkeys(conf.key for _, _, conf, _ in loaded))
    labels = {conf.key: conf.folder for _, _, conf, _ in loaded}
    records = records_root() / folder.relative_to(results_root()) if folder.is_relative_to(results_root()) else None
    across.run_marks = run_marks = {run_name: _mark_of(doc, records / run_name if records else None)
                                    for run_name, doc, _, _ in loaded}
    across.marked = marked = list(dict.fromkeys(run_marks.values())) if any(run_marks.values()) else []
    across.run_labels = {run_name: _labels_of(doc, records / run_name if records else None) for run_name, doc, _, _ in loaded}
    across.label_keys = sorted({k for found in across.run_labels.values() for k in found})
    for key in across.label_keys:                            # `@shower` is an axis beside the quantities: not a quantity's name
        if key in across.tags:
            raise HeimdallError(f"a Run's label '{key}' is also a quantity of the Runs", where=str(across.path),
                                hint=f"heimdall mark RUN {key}= removes the label, or give the label another name")
    across.label_values = {k: list(dict.fromkeys(found.get(k, "") for found in across.run_labels.values()))
                           for k in across.label_keys}
    counts, quantities = across.counts, across.quantities
    quantities.update({name: Quantity(name, [v for _, _, v, _ in have], tags=[t for t, *_ in have],
                                      labels=[l for _, l, _, _ in have], styles=[s for *_, s in have] if any(s for *_, s in have) else [])
                       for name, have in across.tags.items()})
    quantities["@run"] = Quantity("@run", [r for r, *_ in loaded], tags=[r for r, *_ in loaded],
                                  labels=[run_label(r, run_marks[r], doc.source.get("serial")) for r, doc, *_ in loaded])
    stacking = {n for run_name, doc, conf, own in across.loaded if conf.stacked     # design 22: each component's own events
                for n in [_member_events(doc, m) or across.usual[run_name] for m in own] if n}
    plain = {n for run_name, doc, conf, own in across.loaded if not conf.stacked
             for n in [_member_events(doc, m) or across.usual[run_name] for m in own] if n}
    quantities["@events"] = Quantity("@events", counts, tags=[count_name(n) for n in counts],
                                     labels=[f"{count_name(n)} events" + (" per component" if n in stacking - plain else "")
                                             for n in counts])
    quantities["@configuration"] = Quantity("@configuration", configurations, tags=configurations,
                                            labels=[labels[k] for k in configurations])
    if marked:                                               # V224: only when a run is marked
        blank = UNMARKED
        while blank in marked:                               # a run marked "unmarked" keeps its name
            blank += "_"
        quantities["@mark"] = Quantity("@mark", marked, tags=[t or blank for t in marked],
                                       labels=[t or blank for t in marked])
    for key, found in across.label_values.items():           # a Run without the label: "–"
        blank = NO_LABEL
        while blank in found:
            blank += "_"
        quantities[f"@{key}"] = Quantity(f"@{key}", found, tags=[v or blank for v in found], labels=[v or "–" for v in found])


def _members_across(across: _Across, folders: RunFolders) -> tuple[list[Member], list[str], dict, dict]:
    """Stage 4: the members, each `<R>__<point>` with its values and choice by tag across the Runs; a point two Runs
    have alike is the later one's with prefer = "last". (members, the swept quantities, the shadowed points, each
    Run's ignored quantities' one value.)"""
    members, seen, shadowed = [], {}, {}
    kept: dict[str, dict[str, str]] = {}                     # each run's ignored quantities' one value
    swept: list[str] = []
    quantities, ignored = across.quantities, across.ignored
    for number, (run, doc, conf, own) in enumerate(across.loaded):
        index = {q: {(qq.tags[i] if qq.tags else str(qq.values[i])): i for i in range(len(qq.values))}
                 for q, qq in quantities.items()}
        held: dict[str, list] = {q: [] for q in ignored}     # what each ignored quantity holds in this run
        for m in own:
            member, key = _member_across(across, number, run, doc, conf, m, index, folders)
            for q in ignored:
                if q in member.values and quantities[q].tags[member.values[q]] not in held[q]:
                    held[q].append(quantities[q].tags[member.values[q]])
            swept += [q for q in member.point.choice if q not in swept]
            complete = member.recorded is not None and member.recorded == member.identity
            if across.prefer == "last" and key in seen:
                earlier, was_complete = seen[key]
                if complete or not was_complete:              # a later run's point, when it is there to draw
                    shadowed[earlier.point.name] = member.point.name
                    members = [x for x in members if x is not earlier]
                else:
                    continue
            seen[key] = (member, complete)
            members.append(member)
        for q, found in held.items():
            if len(found) > 1:
                raise HeimdallError(f"[from].ignore names {q}, which takes {len(found)} values in the Run {run}: "
                               f"{', '.join(found)}", where=f"{across.path}: [from].ignore",
                               hint=f"an ignored quantity holds one value in each Run: draw {q} as an axis (leave it out "
                                    "of ignore), or leave the Run out (runs = [\"<its folder's glob>\", …])")
        if ignored:
            kept[run] = {q: found[0] for q, found in held.items() if found}
    return members, swept, shadowed, kept


def _member_across(across: _Across, number: int, run_name: str, doc, conf, m, index: dict, folders: RunFolders):
    """One Run's member made a member across the Runs, and what makes two points the same: (member, key)."""
    from dataclasses import replace
    ignored, quantities, marked, label_keys = across.ignored, across.quantities, across.marked, across.label_keys

    def moved(choice: dict) -> dict:
        out = {}
        for q, i in choice.items():
            original = doc.quantities[q]
            tag = original.tags[i] if original.tags else str(original.values[i])
            out[q] = index[q][tag]
        return out
    events = _member_events(doc, m) or across.usual[run_name]
    absent = {q: index[q][tag] for q, tag in across.lacking.items() if q not in m.values}      # never named in this Run
    attributes = {"@run": number, "@configuration": across.configurations.index(conf.key),
                  **({"@events": across.counts.index(events)} if events else {}),
                  **({"@mark": marked.index(across.run_marks[run_name])} if marked else {}),
                  **{f"@{k}": across.label_values[k].index(across.run_labels[run_name].get(k, "")) for k in label_keys}}
    values = {**moved(m.values), **absent, **attributes}
    choice = {**{q: i for q, i in moved(m.point.choice).items() if q not in ignored},
              **{q: attributes[q] for q in ("@events", "@mark", *(f"@{k}" for k in label_keys)) if q in attributes and q not in ignored}}
    point = replace(m.point, name=f"{run_name}__{m.point.name}", choice=choice)
    member = replace(m, point=point, values=values, folders=folders,
                     context={**m.context, "run": run_label(run_name, across.run_marks[run_name], doc.source.get("serial"))})
    key = (tuple(sorted((q, quantities[q].tags[i]) for q, i in values.items() if not q.startswith("@") and q not in ignored)),
           events if "@events" not in ignored else None, across.run_marks[run_name],
           tuple(sorted(across.run_labels[run_name].items())))
    return member, key


def _mark_of(doc: Doc, record: Path | None) -> str:
    """A run's mark across runs: its record's, the truth, when the record is there (a mark given since its plot
    stage last wrote the document); else its document's [source].mark (a copied results/); checked either way."""
    from core.errand.config_model import check_mark
    from core.tools.record_snapshot import run_mark
    if record is not None and record.is_dir() and (kept := run_mark(record)) is not None:
        return kept
    mark = doc.source.get("mark")
    return check_mark(str(mark), f"{doc.path}: [source].mark") if mark else ""


def _labels_of(doc: Doc, record: Path | None) -> dict[str, str]:
    """A run's labels other than its mark, as `_mark_of` has its mark: its record's, else its document's [source].labels."""
    from core.tools.record_snapshot import MARK_FILE, check_label_key, checked_label, run_labels
    if record is not None and (record / MARK_FILE).is_file():
        return run_labels(record)
    given = doc.source.get("labels") or {}
    where = f"{doc.path}: [source].labels"
    return {check_label_key(k, where): checked_label(str(v), where) for k, v in given.items()}


def _member_events(doc: Doc, member: Member) -> int:
    """A member's event count: its document's, else its provenance's."""
    return int(member.context.get("events") or 0) or _provenance_events(member.folders, member.point.name)


@dataclass
class Restyled:
    """What a `--with FILE` gives one plot document: its [plot], [stats] and [ranking] as FILE's make them (and, for an
    errand's own document, its [from]); `changed`, the keys that differ from the document's own; `left`, why FILE
    cannot style it (then the rest is empty)."""
    plot: dict = field(default_factory=dict)
    stats: dict = field(default_factory=dict)
    ranking: dict | None = None
    wanted: dict | None = None
    changed: list = field(default_factory=list)
    left: str = ""


def restyled(target: Path, name: str) -> Restyled:
    """A document's style from FILE (`heimdall draw … --with FILE`, doc:plots): an errand file gives what a run of the
    document's configuration would write ([plot] with its sets and presets, [stats], [ranking]; an errand's own
    document, its [plot.across] sets and [from]); a plot file (a [plot] and no configurations) gives its [plot] alone,
    the document's [stats] kept. What the run knows is never FILE's. A configuration FILE lacks, or points FILE's sets
    cannot page, leave the document as it is (`left`)."""
    import tomllib
    from dataclasses import replace as with_
    from core.errand import config as configmod
    from core.errand import config_imports
    from plots import plot_checks
    path = configmod.config_file(name)
    raw = config_imports._toml(path)
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    across = "members" not in data and "from" in data
    if not any(k in raw for k in ("errand", "cfgs")):                 # a plot file
        new = Restyled(plot=configmod.plot_of(name), stats=dict(data.get("stats", {})))
        had = dict(data.get("plot", {}))
        new.changed = [f"[plot].{k}" for k in sorted({*had, *new.plot}) if had.get(k) != new.plot.get(k)]
        return new
    errand = configmod.load(name)
    plot_checks.validate(errand)
    if across:
        new_plot, new_stats = across_chosen(errand)
        wanted = from_of(errand) if (errand.plot or {}).get(FROM) is not None else None
        new = Restyled(new_plot, new_stats, ranking_chosen(errand), wanted)
        had, had_ranking = dict(data.get("plot", {})), dict(data.get("ranking", {}))
        new.changed = [f"[plot].{k}" for k in sorted({*had, *new.plot}) if had.get(k) != new.plot.get(k)]
        if wanted is not None and wanted != dict(data.get("from", {})):
            new.changed.insert(0, "[from]")
        if had_ranking != new.ranking:
            new.changed.append("[ranking]")
        return new
    doc, configuration, members = load(target)
    if configuration.key not in errand.configurations:
        return Restyled(left=f"{name} has no configuration '{configuration.key}'")
    live, picks = configmod.for_configuration(errand, configuration.key)     # V179: its own data
    new_plot, new_stats = chosen_of(live, configuration, members, picks=picks)
    new = Restyled(new_plot, new_stats, ranking_chosen(live))
    had_plot, had_stats = unpreset(doc, "plot", doc.plot), unpreset(doc, "stats", doc.stats)
    new.changed = [f"[plot].{k}" for k in sorted({*had_plot, *new_plot}) if had_plot.get(k) != new_plot.get(k)]
    new.changed += ["[stats]"] if had_stats != new_stats else []
    new.changed += ["[ranking]"] if ranking_chosen(doc) != new.ranking else []
    if new.changed:
        try:
            trial = with_(doc, plot=new_plot, stats=new_stats,                # its derived axes FILE's, not the document's
                          quantities={k: q for k, q in doc.quantities.items() if q.derived_from is None})
            with_derived(trial, [])
            plot_checks.check_figures(trial, configuration)
        except HeimdallError as error:
            return Restyled(left=f"{name}'s [plot] cannot draw its points: {error.message}")
    return new


def keep_style(target: Path, given: Restyled) -> list[str]:
    """`--keep style`: a document's [plot], [stats] and [ranking] written as `given` (restyled) has them; the sets left
    out (write_chosen)."""
    return write_chosen(target, given.plot, given.stats, given.wanted, ranking=given.ranking)
