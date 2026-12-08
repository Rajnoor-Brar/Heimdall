"""Stats' views drawn (round 44 P4, R42 § The catalogue, V558, V560): a view's figures from its views.toml entry and
its set's tables, statistics/<set>/<analysis>[/<name>].csv as the analyses wrote them.

Each view has a preparer, `PREPARE[<id>]`, that selects, joins and reshapes the tables it reads into the rows its
forms name, and computes nothing: a cell is a table's number, a mark a table's rank or flag. It yields an `Item` a
file (`split`): its name, its tables, keys laid into its forms' encodings (an order, labels) and into its composition
(a triangle's pairs), and where it goes when that is the item's own (`strata`: the summary holds the observables where
the leader is worst). `draw_view` composes each item; `write` saves it as `views/<view>/<item>.<fmt>`, the CSV of what
it drew beside it, its colour ranges and notes in its header."""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

TOP = 25                                              # the leaderboard's and the ranks' rows, every vetoed kept too
OF = ("best", "mean", "worst")


@dataclass
class Item:
    name: str
    tables: dict
    adding: dict = field(default_factory=dict)       # slot ("main", "top", "right", "form", "forms" or "*") → keys
    composing: dict = field(default_factory=dict)    # keys laid into the composition: `pairs`
    where: tuple = ()                                # () the view's own


@dataclass
class Context:
    """What a view reads beside its tables: the set's folder, `best_n`, the quantities' labels, the look and the
    quantities' values' labels ({quantity: {tag: label}}, a compound quantity's later fields left out)."""
    folder: Path
    best_n: int = 5
    labels: dict = field(default_factory=dict)
    look: dict = field(default_factory=dict)
    values: dict = field(default_factory=dict)


def read(folder: Path, name: str) -> list[dict] | None:
    """A table of the set's, `name` its path without .csv; None when it was not written."""
    path = folder / f"{name}.csv"
    if not path.is_file():
        return None
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _f(value) -> float | None:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def point_marks(c: Context) -> dict:
    """{point: its marks}: best (rank 1), top (rank to best_n), vetoed (the leaderboard's), flagged (the ensemble's)."""
    out: dict = {}
    for r in read(c.folder, "leaderboard") or ():
        rank = _f(r.get("rank"))
        words = [w for w, on in (("best", rank == 1), ("top", rank is not None and rank <= c.best_n),
                                 ("vetoed", r.get("vetoed") == "True")) if on]
        out[r["point"]] = words
    for r in read(c.folder, "ensemble") or ():
        if r.get("flagged") == "True":
            out.setdefault(r["point"], []).append("flagged")
    return {p: " ".join(w) for p, w in out.items()}


def _kept(rows: list, marks: dict) -> list:
    """The first TOP rows and every vetoed one after them."""
    return [r for k, r in enumerate(rows) if k < TOP or "vetoed" in marks.get(r["point"], "")]


def _leaderboard(c: Context):
    board, cats = (read(c.folder, "leaderboard") or []), (read(c.folder, "categories") or [])
    marks = point_marks(c)
    names = [k for k in (cats[0] if cats else {}) if f"{k} share" in cats[0]]
    share = {(r["point"], r["stratum"]): r for r in cats or ()}
    rows = []
    for r in _kept(board, marks):
        loss, mine = _f(r["loss"]), share.get((r["point"], r["stratum"]), {})
        for n in names:
            s = _f(mine.get(f"{n} share"))
            if loss is not None and s is not None:
                rows.append({"point": r["point"], "label": r.get("label") or r["point"], "category": n, "part": loss * s,
                             "marks": marks.get(r["point"], "")})
    yield Item("", {"": rows}, {"*": {"labels": {"part": "loss, by its categories' shares", **c.labels}}})


def _ranks(c: Context):
    marks = point_marks(c)
    rows = [{**r, "shown": f"{r.get('label') or r['point']}  P(1) {_f(r['p_best']) or 0:.2f}", "marks": marks.get(r["point"], "")}
            for r in _kept((read(c.folder, "robustness") or []), marks)]
    yield Item("", {"": rows}, {"*": {"labels": {"rank_median": "rank over resamples: median, 16–84 %"}}})


def _marginal_rows(c: Context) -> list:
    out = []
    for r in (read(c.folder, "marginals") or []):
        e, se = _f(r.get("effect")), _f(r.get("effect_se"))
        out.append({**r, "effect_lo": e - se if None not in (e, se) else None,
                    "effect_hi": e + se if None not in (e, se) else None,
                    "marks": "best" if _f(r.get("vs_best")) == 0 else ""})
    return out


def _marginals(c: Context):
    yield Item("", {"": _marginal_rows(c)}, {"*": {"labels": {**c.labels, "effect": "matched effect on ln loss",
                                                              "rank_median": "rank of its points"}}})


def _parallel(c: Context):
    board, values = (read(c.folder, "leaderboard") or []), read(c.folder, "values/quantities") or []
    quantities = [k for k in (values[0] if values else {}) if k not in ("point", "label", "stratum")
                  and (not c.values or k in c.values)]    # a compound quantity's later field, in a set measured before
    of = {(r["point"], r["stratum"]): r for r in values}
    marks = point_marks(c)
    rows = [{**{q: of.get((r["point"], r["stratum"]), {}).get(q) for q in quantities}, "point": r["point"],
             "label": r.get("label") or r["point"], "loss": r["loss"], "marks": marks.get(r["point"], "")} for r in reversed(board)]          # the best drawn last, on top
    orders = {q: sorted({str(r[q]) for r in values if r.get(q) not in (None, "")}, key=natural) for q in quantities}
    look = c.look.get("parallel") or {}
    words, table = {q: c.values.get(q) or {} for q in quantities}, look.get("nodes", "table") == "table"
    yield Item("", {"": rows}, {"*": {"axes": [*quantities, "loss"], "labels": c.labels, "orders": orders,
                                      "paths": look.get("paths", "field"), "fan": look.get("field_fan", 0.6),
                                      "box": look.get("box", False), "nodes": look.get("nodes", "table"),
                                      "words": words}}, {"wider": table_width(c, words, orders) if table else 0.0})


def table_width(c: Context, words: dict, orders: dict) -> float:
    """The inches the parallel view's node table takes beside its axes: each column its widest text (its header, its
    values' labels, mathtext's commands left out) at the look's small size, and a gap; the figure widens by it."""
    small = c.look["layout"]["text"]["note"]
    seen = lambda text: len(re.sub(r"\\[A-Za-z]+|[${}^_]", "", text))       # noqa: E731
    return sum((max([seen(c.labels.get(q, q)), *(seen(words[q].get(w, w)) for w in orders.get(q) or ())]) * 0.6 + 1.2)
               * small / 72 for q in words if orders.get(q) and not all(_f(w) is not None for w in orders[q]))


def natural(value: str) -> tuple:
    """A word's place among its quantity's values: its runs of digits as numbers (dr02 before dr16 before dr32)."""
    return tuple((0, float(p), "") if p[0].isdigit() else (1, 0.0, p) for p in re.findall(r"\d+(?:\.\d+)?|\D+", value))


def pairs(c: Context) -> list[tuple[str, str]]:
    """The duets' pairs (q, r), as their matrices name them."""
    out = []
    for path in sorted((c.folder / "duets").glob("*.matrix.csv")):
        with path.open(encoding="utf-8") as f:
            columns = next(csv.reader(f))
        out.append((columns[-4], columns[-3]))
    return out


def _duet_cells(c: Context, q: str, r: str) -> tuple[list, list, list]:
    """A pair's cells (q, r, loss by [duet] cell, the best and top points' marks) and its sides' rows."""
    colour = (c.look.get("duet") or {}).get("cell", "mean")
    marks = point_marks(c)
    cells, top, right = [], [], []
    for row in (read(c.folder, f"duets/{q}-{r}") or []):
        if row["axis"] == "":
            cells.append({q: row["q"], r: row["r"], "loss": row[colour], "marks": marks.get(row["best_point"], "")
                          .replace("vetoed", "").replace("flagged", "").strip()})
        else:
            side, value = (top, row["q"]) if row["axis"] == q else (right, row["r"])
            side += [{row["axis"]: value, "of": of, "loss": row[of]} for of in OF]
    return cells, top, right


def _duet(c: Context):
    for q, r in pairs(c):
        cells, top, right = _duet_cells(c, q, r)
        yield Item(f"{q}-{r}", {"": cells, "top": top, "right": right},
                   {"main": {"row": r, "column": q}, "top": {"x": q}, "right": {"y": r}, "*": {"labels": c.labels}})


def _panel(row: dict, c: Context) -> str:
    return ", ".join(f"{c.labels.get(k.split(' ', 1)[1], k.split(' ', 1)[1])} {v}" for k, v in row.items()
                     if k.startswith(("row ", "column ")))


#: A duet matrix's most panels in the summary's PDF: past them, the web page alone (views.toml's doc).
PDF_PANELS = 12


def _duet_matrix(c: Context):
    for q, r in pairs(c):
        rows = [{**row, "panel": _panel(row, c)} for row in (read(c.folder, f"duets/{q}-{r}.matrix") or [])]
        many = len({row["panel"] for row in rows}) > PDF_PANELS
        yield Item(f"{q}-{r}", {"": rows}, {"*": {"row": r, "column": q, "labels": c.labels}}, where=("H",) if many else ())


def _duet_overview(c: Context):
    tables, names = {}, []
    for q, r in pairs(c):
        cells = _duet_cells(c, q, r)[0]
        tables[f"{q}|{r}"] = tables[f"{r}|{q}"] = cells
        names += [n for n in (q, r) if n not in names]
    yield Item("", tables, {"*": {"labels": c.labels}}, {"pairs": names})


def _profile(c: Context):
    for path in sorted((c.folder / "profiles").glob("*.csv")):
        q = path.stem
        rows = [{"value": r["value"], "of": of, "loss": r[of]} for r in (read(c.folder, f"profiles/{q}") or []) if r["of"] == "loss"
                for of in OF]
        yield Item(q, {"": rows}, {"*": {"labels": {"value": c.labels.get(q, q)}}})


def _sensitivity(c: Context):
    per = read(c.folder, "sensitivity/observables") or []
    terms = list(dict.fromkeys(r["term"] for r in per))
    whole = {r["term"]: r for r in (read(c.folder, "sensitivity") or [])}
    named = {t: " × ".join(c.labels.get(q, q) for q in t.split(" × ")) for t in terms}     # a pair's term its words
    yield Item("", {"": per, "set": [whole[t] for t in terms if t in whole]},
               {"*": {"labels": {**named, "share": "share of the ln-loss variance"}},
                "top": {"labels": {**named, "share": "the set's"}}})


def slice_label(c: Context, quantity: str, tag: str) -> str:
    """A slice's row: its value's own label, the quantity's label before it unless the value's says what it sets
    (`x = v`); a value with no label of its own is said by its tag."""
    said = (c.values.get(quantity) or {}).get(tag) or tag
    return said if "=" in said else f"{c.labels.get(quantity, quantity)}: {said}"


def _strata(c: Context):
    from stats.metrics import CATEGORIES, REGISTRY, symbol
    worst = {r["observable"] for r in read(c.folder, "slices/worst") or ()}
    for path in sorted((c.folder / "slices").rglob("*.csv")):
        o = path.relative_to(c.folder / "slices").with_suffix("").as_posix()
        if o == "worst":
            continue
        table = (read(c.folder, f"slices/{o}") or [])
        metrics = [k[:-len(" cost")] for k in (table[0] if table else {}) if k.endswith(" cost")]
        order = sorted(metrics, key=lambda m: list(CATEGORIES).index(REGISTRY[m].category) if m in REGISTRY else 99)
        groups: dict = {}
        for m in order:
            groups.setdefault(CATEGORIES.get(REGISTRY[m].category, "") if m in REGISTRY else "", []).append(m)
        rows, quantities = [], {}
        for r in table:
            if c.values and r["quantity"] not in c.values:
                continue                                  # a compound quantity's later field, in a set measured before
            slice_ = slice_label(c, r["quantity"], r["value"])
            quantities.setdefault(c.labels.get(r["quantity"], r["quantity"]), []).append(slice_)
            rows += [{"slice": slice_, "metric": m, "cost": r[f"{m} cost"], "raw": f"{_f(r[m]):.3g}" if _f(r[m]) is not None else ""}
                     for m in order]
            rows.append({"slice": slice_, "metric": "loss", "cost": r["loss"], "raw": f"{_f(r['loss']):.3g}"})
        yield Item(o, {"": rows}, {"*": {"column_order": [*order, "loss"], "column_groups": groups,
                                         "row_order": list(dict.fromkeys(x["slice"] for x in rows)),
                                         "row_groups": quantities,
                                         "labels": {"slice": "", "metric": "", **{m: symbol(m) for m in order}}}},
                   where=("S", "H", "R", "P") if o in worst else ("H", "R", "P"))


def _correlations(c: Context):
    for name in ("metrics", "observables"):
        matrix, tree = (read(c.folder, f"correlations/{name}") or []), (read(c.folder, f"correlations/{name}.tree") or [])
        if not matrix:
            continue
        leaves = sorted((r for r in tree or () if r.get("leaf")), key=lambda r: int(r["order"]))
        order = [r["leaf"] for r in leaves] or list(dict.fromkeys(r["a"] for r in matrix))
        yield Item(name, {"": matrix, "tree": tree or []},
                   {"main": {"row_order": order, "column_order": order},
                    "top": {"order": [r["child"] for r in leaves], "names": {r["child"]: r["leaf"] for r in leaves}},
                    "*": {"labels": {"rho": "Spearman ρ", "a": "", "b": ""}}})


def _consensus(c: Context):
    for path in sorted((c.folder / "ensemble").rglob("*.curves.csv")):
        o = path.relative_to(c.folder / "ensemble").as_posix()[:-len(".curves.csv")]
        band = [{**r, "one": 1.0} for r in (read(c.folder, f"ensemble/{o}") or [])]
        flagged = [r for r in (read(c.folder, f"ensemble/{o}.curves") or []) if r["flagged"] == "True"]
        if flagged:
            yield Item(o, {"band": band, "": flagged}, {"*": {"labels": {"ratio": "ratio to the ensemble median"},
                                                              "log_y": "symlog"}})


def _pareto(c: Context):
    from stats.metrics import CATEGORIES
    cats, fronts = read(c.folder, "categories") or [], read(c.folder, "pareto") or []
    titles = {t: k for k, t in CATEGORIES.items()}
    shares = {titles[k[:-len(" share")]]: [_f(r[k]) for r in cats if _f(r[k]) is not None]
              for k in (cats[0] if cats else {}) if k.endswith(" share") and k[:-len(" share")] in titles}
    x, y = sorted(shares, key=lambda k: -sum(shares[k]) / max(len(shares[k]), 1))[:2] if len(shares) >= 2 else (None, None)
    if x is None:
        return
    marks = point_marks(c)
    rows = [{"point": r["point"], "label": r.get("label") or r["point"], "x": r.get(x), "y": r.get(y), "front": r["front"], "first": r["front"] == "1",
             "marks": marks.get(r["point"], "")} for r in fronts]
    yield Item("", {"": rows}, {"*": {"labels": {"x": CATEGORIES[x], "y": CATEGORIES[y], "front": "front"}}})


def _duet_slices(c: Context):
    for q, r in pairs(c):
        rows = read(c.folder, f"duets/{q}-{r}.observables") or []
        for o in dict.fromkeys(x["observable"] for x in rows):
            mine = [{**x, "panel": _panel(x, c) or o} for x in rows if x["observable"] == o]
            yield Item(f"{q}-{r}/{o}", {"": mine}, {"*": {"row": r, "column": q, "title": "panel", "labels": c.labels}})


def _observable_bars(c: Context):
    marks = point_marks(c)
    for path in sorted((c.folder / "observables").rglob("*.csv")):
        o = path.relative_to(c.folder / "observables").with_suffix("").as_posix()
        rows = [{**r, "marks": marks.get(r["point"], "")} for r in (read(c.folder, f"observables/{o}") or [])[:c.best_n]]
        yield Item(o, {"": rows}, {"*": {"labels": {"loss": f"loss on {o}"}}})


def _metric(c: Context, metric: str, quantity: str):
    values, quantities = read(c.folder, "values") or [], read(c.folder, "values/quantities") or []
    of = {(r["point"], r["stratum"]): r for r in quantities}
    rest = [k for k in (quantities[0] if quantities else {}) if k not in ("point", "label", "stratum", quantity)]
    if not quantities or quantity not in quantities[0]:
        return
    rows = [{"value": of[r["point"], r["stratum"]][quantity], "metric": r.get(metric),
             "stratum": ", ".join(f"{c.labels.get(k, k)} {of[r['point'], r['stratum']][k]}" for k in rest) or "all"}
            for r in values if (r["point"], r["stratum"]) in of]
    yield Item("", {"": rows}, {"*": {"labels": {"value": c.labels.get(quantity, quantity), "metric": metric}}})


def _distribution(c: Context):
    rows = [{**r, "thresholds": [t for t in (_f(r["good"]), _f(r["bad"])) if t is not None]}
            for r in read(c.folder, "values/bins") or ()]
    yield Item("", {"": rows}, {"*": {"labels": {"count": "points"}}})


PREPARE = {"leaderboard": _leaderboard, "ranks": _ranks, "forest": _marginals, "rank_spread": _marginals,
           "marginals": _marginals, "parallel": _parallel, "duet": _duet, "duet_matrix": _duet_matrix,
           "duet_overview": _duet_overview, "profile": _profile, "sensitivity": _sensitivity, "strata": _strata,
           "correlations": _correlations, "consensus": _consensus, "pareto": _pareto, "duet_slices": _duet_slices,
           "observable_bars": _observable_bars, "distribution": _distribution}


def items(view, c: Context) -> list[Item]:
    """A view's items, one a file."""
    made = _metric(c, *view.declared) if view.declared else PREPARE[view.id](c)
    return [i for i in made if any(i.tables.values())]                # a table the analysis did not write: no file


def _laid(spec: dict, adding: dict) -> dict:
    """`spec` with an item's `adding` laid into each slot's encoding: the slot's own keys over "*"'s."""
    out = dict(spec)
    for slot in ("main", "top", "bottom", "left", "right", "form"):
        if slot in out:
            out[slot] = {**out[slot], "encoding": {**out[slot].get("encoding", {}), **adding.get("*", {}),
                                                   **adding.get(slot, {})}}
    if "forms" in out:
        out["forms"] = [{**f, "encoding": {**f.get("encoding", {}), **adding.get("*", {}), **adding.get("forms", {})}}
                        for f in out["forms"]]
    return out


def spec_of(view, item: Item) -> dict:
    """An item's composition: its view's, the view's kind and the item's keys laid in."""
    spec = _laid(view.composition, {"*": {"kind": view.kind}} if view.kind else {})
    return {**_laid(spec, item.adding), **item.composing}


def draw_view(view, c: Context) -> list[tuple[Item, object]]:
    """Each of a view's items composed: (item, Out) a figure, its colour scale by the view's kind."""
    from plot.figures.forms.compose import compose
    return [(item, o) for item in items(view, c) for o in clips_said(view, compose(spec_of(view, item), item.tables,
                                                                                 drawn_look(c.look)))]


def clips_said(view, outs: list) -> list:
    """A view's figures, each clipped text's note named by the view (`<view>: text clipped: "…"`, round 52 P2.3) in its
    CSV header and said once on stderr."""
    from runner.errors import say_once
    for o in outs:
        o.notes = [f"{view.id}: {n}" if n.startswith("text clipped") else n for n in o.notes]
        for n in o.notes:
            if ": text clipped" in n:
                say_once(n, n)
    return outs


def csv_of(o) -> str:
    """What a figure drew, as one CSV: a row a drawn row, its panel first; its colour ranges and notes in its header."""
    from plot.figures.forms import csv_text, range_line
    columns = ["panel", *dict.fromkeys(str(k) for d in o.drawn.values() for k in d.columns)]
    rows = [{"panel": name, **{str(k): v for k, v in row.items()}} for name, d in o.drawn.items() for row in d.rows]
    header = list(dict.fromkeys(line for d in o.drawn.values() for line in range_line(d))) + o.notes
    return csv_text(columns, rows, header)


def formats_of(formats: list[str]) -> list[str]:
    """The formats a view is drawn in: png, pdf and svg of `formats`, png when none is."""
    return [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]


def stem_of(view, item_name: str, figure_name: str, out: Path) -> Path:
    """A figure's path without its suffix: views/<view>/<item>[-<page>] beside the set's numbers folder `out`
    (stats.folders; Path() for the path under the set); a declared view's colons as dashes
    (views/metric-<metric>-<quantity>/)."""
    from stats import folders
    return folders.views_of(out) / view.id.replace(":", "-") / ("-".join(n for n in (item_name, figure_name) if n) or view.id)


def files_of(view, item_name: str, figures: list[str], out: Path, formats: list[str]) -> list[Path]:
    """An item's files: each figure's image a format, then its CSV."""
    return [stem.with_name(f"{stem.name}.{suffix}") for stem in (stem_of(view, item_name, f, out) for f in figures)
            for suffix in (*formats_of(formats), "csv")]


def listing(view, c: Context) -> list[tuple[Item, list[str]]]:
    """A view's items and the figures each makes (compose.names), nothing drawn: what its jobs write."""
    from plot.figures.forms.compose import names
    return [(item, names(spec_of(view, item), item.tables)) for item in items(view, c)]


#: Views whose preparer reads [duet]: the rest's stamps leave it out.
DUET = ("duet", "duet_overview")

#: The duet family, the landscapes' heirs (round 44 P5.2): their loss map is [stats] landscape_map's, else stats'
#: style.toml's [landscape] map, over [scale.kind.loss] map.
DUETS = ("duet", "duet_matrix", "duet_overview", "duet_slices")


#: The look's leaves the forms read (plot/figures/forms): a view's stamp holds these and no other of [colours], [page].
READS = {"colours": ("ink", "muted", "surface", "series", "bar_below"), "page": ("small", "body", "dpis")}
#: The look's tables a view's forms read whole (round 52): its sizes.
WHOLE = ("layout",)


def look_of(view, look: dict) -> dict:
    """The look a view is given and its stamp holds (round 41 P5.2, V545): the colours and page keys the forms read
    (READS), [scale]'s own least spread and its kinds' (the value kind's colours for series, the view's own kind's
    scale; the duet family's loss map the landscape's, DUETS), and [duet] and [parallel] where their preparers read
    them."""
    scale = look.get("scale", {})
    kinds = {k: scale.get("kind", {}).get(k, {}) for k in dict.fromkeys(("value", view.kind or "value"))}
    out = {section: {k: look[section][k] for k in keys if k in look.get(section, {})} for section, keys in READS.items()}
    out.update({section: look[section] for section in WHOLE if section in look})
    if view.id in DUETS and "map" in look.get("landscape", {}):  # its loss map the landscape's, as drawn (drawn_look)
        kinds["loss"] = {k: v for k, v in kinds.get("loss", {}).items() if k != "map"}
        out["landscape"] = {"map": look["landscape"]["map"]}
    out["scale"] = {**{k: v for k, v in scale.items() if k != "kind"}, "kind": kinds}
    if view.id in DUET and "duet" in look:
        out["duet"] = look["duet"]
    if view.id == "parallel" and "parallel" in look:
        out["parallel"] = look["parallel"]
    return out


def drawn_look(look: dict) -> dict:
    """A view's look as its forms read it: a duet's landscape map (look_of) as its loss kind's."""
    if "landscape" not in look:
        return look
    scale = look.get("scale", {})
    kinds = {**scale.get("kind", {})}
    kinds["loss"] = {**kinds.get("loss", {}), "map": look["landscape"]["map"]}
    return {**look, "scale": {**scale, "kind": kinds}}


def write(view, drawn: list, out: Path, formats: list[str], look: dict) -> list[Path]:
    """Each figure saved as views/<view>/<item>[-<page>].<fmt>, its CSV beside it; the paths written."""
    written = []
    for item, o in drawn:
        written += _save(o, files_of(view, item.name, [o.name], out, formats), look)
    return written


def _save(o, paths: list[Path], look: dict, partials: list[Path] | None = None) -> list[Path]:
    """A figure at `paths` (its images, then its CSV), each written as its partial when given."""
    from plot.figures.forms import save
    for path, written in zip(paths, partials or paths):
        Path(written).parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".csv":
            Path(written).write_text(csv_of(o), encoding="utf-8")
        else:
            save(o.figure, written, look)
    return paths


def caption_of(view, item_name: str, labels: dict) -> str:
    """An item's caption on the summary: a pair's quantities "x × y", a quantity's label, an observable's or a matrix's
    name; "" for a view of one item."""
    if view.split == "pair":
        return " × ".join(labels.get(q, q) for q in item_name.split("-", 1))
    return labels.get(item_name, item_name) if view.split == "quantity" else item_name


def shown(view, item: Item, figures: list[str], formats: list[str], labels: dict, out: Path) -> list[dict]:
    """An item's figures as the summary shows them (round 44 P5.3), `out` the set's numbers: each its image and CSV
    under the set (`path`,
    `csv`), its caption, where it goes (the item's, else its view's) and the file the PDF sets (`printed`: its PDF, else
    its PNG, absolute; None when neither is drawn)."""
    from stats import folders
    drawn = formats_of(formats)
    image = next((f for f in ("png", "svg", "pdf") if f in drawn), None)
    printed = next((f for f in ("pdf", "png") if f in drawn), None)
    out_ = []
    for name in figures:
        stem = stem_of(view, item.name, name, Path())
        out_.append({"view": view.id, "title": view.title, "doc": view.doc, "where": tuple(item.where or view.where),
                     "path": f"{stem.as_posix()}.{image}", "csv": f"{stem.as_posix()}.csv",
                     "caption": " · ".join(t for t in (caption_of(view, item.name, labels), name) if t),
                     "printed": str(folders.summary_of(out) / f"{stem.as_posix()}.{printed}") if printed else None})
    return out_


def view_named(name: str):
    """A view by its id, or a declared one by its "metric:<metric>:<quantity>"."""
    from stats import views
    return views._metric(name, "views") if name.startswith(f"{views.DECLARED}:") else views.catalogue()[name]


def draw_item(name: str, folder: Path, item_name: str, formats: list[str], look: dict, labels: dict, best_n: int,
              values: dict | None = None, *, writes) -> list[Path]:
    """One item of a view as a drawing job (draw.pool): its figures composed from the set's tables in `folder`, each
    of their files written as the job's partial one, `writes`, in the order `files_of` lists them."""
    from plot.figures.forms.compose import compose
    view = view_named(name)
    c = Context(Path(folder), best_n, labels, look, values or {})
    item = next(i for i in items(view, c) if i.name == item_name)
    outs = clips_said(view, compose(spec_of(view, item), item.tables, drawn_look(look)))
    paths, done = files_of(view, item_name, [o.name for o in outs], Path(folder), formats), []
    per = len(formats_of(formats)) + 1
    for k, o in enumerate(outs):
        done += _save(o, paths[k * per:(k + 1) * per], look, list(writes)[k * per:(k + 1) * per])
    return done
