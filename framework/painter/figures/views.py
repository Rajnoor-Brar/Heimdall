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
import shutil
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
    alone: bool = False                              # its pages a PDF of their own, <item>.pdf (duet's overview)


@dataclass
class Context:
    """What a view reads beside its tables: the set's folder, `best_n`, the quantities' labels, the look and the
    quantities' values' labels ({quantity: {tag: label}}, a compound quantity's later fields left out) and their
    numbers where a value is one ({quantity: {tag: number}}, a duet's contour)."""
    folder: Path
    best_n: int = 5
    labels: dict = field(default_factory=dict)
    look: dict = field(default_factory=dict)
    values: dict = field(default_factory=dict)
    numeric: dict = field(default_factory=dict)
    only: str = ""                                  # of a view drawn a job a pair, this pair's items alone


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
    """The forest and the ranks' spread on shared rows, one legend above naming each part (the developer's)."""
    yield Item("", {"": _marginal_rows(c)}, {"*": {"labels": {**c.labels, "effect": "matched effect on ln loss",
                                                              "rank_median": "rank of its points"}},
                                             "main": {"legend": {"dot": "matched effect", "bold": "± 1 s.e.",
                                                                 "marks": {"the best point": "its quantity's best value"}}},
                                             "right": {"headers": False,
                                                       "legend": {"dot": "median rank", "bold": "rank 16–84%",
                                                                  "thin": "best to worst rank",
                                                                  "marks": {"the best point": "its quantity's best value"}}}})


def _parallel(c: Context):
    board, values = (read(c.folder, "leaderboard") or []), read(c.folder, "values/quantities") or []
    quantities = [k for k in (values[0] if values else {}) if k not in ("point", "label", "stratum")
                  and (not c.values or k in c.values)]    # a compound quantity's later field, in a set measured before
    of = {(r["point"], r["stratum"]): r for r in values}
    marks = point_marks(c)
    rows = [{**{q: of.get((r["point"], r["stratum"]), {}).get(q) for q in quantities}, "point": r["point"],
             "label": r.get("label") or r["point"], "loss": r["loss"], "marks": marks.get(r["point"], "")} for r in reversed(board)]          # the best drawn last, on top
    look = c.look.get("parallel") or {}
    orders = {q: sorted({str(r[q]) for r in values if r.get(q) not in (None, "")}, key=natural) for q in quantities}
    inverted = bool(look.get("loss_inversed", False))
    if look.get("nodes_sorted", True):          # the marginals' order up each axis (the developer's, 2026-12-08): the
        marginal: dict = {}                     # best lowest, as on the loss axis; both turned over by loss_inversed
        for r in read(c.folder, "marginals") or []:
            marginal.setdefault(r["quantity"], []).append(r["value"])
        orders = {q: [*(v for v in marginal.get(q, []) if v in words), *(v for v in words if v not in marginal.get(q, []))]
                  for q, words in orders.items()}
        if inverted:                            # the best on top, as the loss axis then
            orders = {q: words[::-1] for q, words in orders.items()}
    words, table = {q: c.values.get(q) or {} for q in quantities}, look.get("nodes", "table") == "table"
    common = {"axes": [*quantities, "loss"], "labels": c.labels, "orders": orders, "paths": look.get("paths", "field"),
              "fan": look.get("field_fan", 0.6), "box": look.get("box", False), "words": words,
              "inverted": ["loss"] if inverted else []}
    if look.get("split", True):                 # A4 (the developer's): the named nodes a page, then the lines a page
        yield Item("lines", {"": rows}, {"*": {**common, "nodes": "markers"}})          # the lines first (2026-12-09)
        yield Item("nodes", {"": rows}, {"*": {**common, "nodes": "axes", "lines": False}})
        return
    yield Item("", {"": rows}, {"*": {**common, "nodes": look.get("nodes", "table")}},
               {"wider": table_width(c, words, orders) if table else 0.0})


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
    """The duets' pairs (q, r), as their matrices name them: the two columns before `loss`."""
    out = []
    for path in sorted((c.folder / "duets").glob("*.matrix.csv")):
        with path.open(encoding="utf-8") as f:
            columns = next(csv.reader(f))
        at = columns.index("loss")
        out.append((columns[at - 2], columns[at - 1]))
    return out


def _duet_cells(c: Context, q: str, r: str) -> tuple[list, list, list]:
    """A pair's cells (q, r, loss by [duet] cell, the best and top points' marks) and its sides' rows."""
    colour = (c.look.get("duet") or {}).get("cell", "mean")
    marks = point_marks(c)
    cells, top, right = [], [], []
    for row in (read(c.folder, f"duets/{q}-{r}") or []):
        if row["axis"] == "":
            cells.append({q: row["q"], r: row["r"], "loss": row[colour], "marks": _cell_marks(marks, row["best_point"])})
        else:
            side, value = (top, row["q"]) if row["axis"] == q else (right, row["r"])
            side += [{row["axis"]: value, "of": of, "loss": row[of]} for of in OF]
    return cells, top, right


def _cell_marks(marks: dict, point: str) -> str:
    """A duet cell's marks: its point's best and top (vetoed and flagged are the leaderboard's)."""
    return marks.get(point, "").replace("vetoed", "").replace("flagged", "").strip()


#: The duet overview's one figure (round 52, the developer's): every pair's grid small, as a triangle, one colour scale.
OVERVIEW = {"composition": "repeat", "form": {"form": "grid", "table": "{x}|{y}",
                                              "encoding": {"colour": "loss", "mark_cells": True, "kind": "loss"}}}


def cell_rules(duet: dict) -> dict:
    """A duet grid's cells by [duet], the pair's, the overview's and the matrix's alike: their shape (aspect), their
    marks' area (mark_scale), shrunk in a small cell (mark_room, mark_follow)."""
    return {"aspect": duet.get("aspect", 1.0), "mark_scale": duet.get("mark_scale", 0.8),
            "mark_room": duet.get("mark_room", 60.0), "mark_follow": duet.get("mark_follow", 0.6)}


def _numbered(c: Context, q: str, r: str, cells: list, top: list, right: list) -> tuple | None:
    """A pair's cells and sides with each tag its value's number (Context.numeric), for a contour; None when a value
    of either quantity has none, or two of its tags share one (a compound quantity's: one place, two strata)."""
    at = {k: c.numeric.get(k) or {} for k in (q, r)}
    if any(row[k] not in at[k] for row in cells for k in (q, r)):
        return None
    for k in (q, r):
        tags = {row[k] for row in cells}
        if len({at[k][t] for t in tags}) < len(tags):
            return None
    swap = lambda rows, keys: [{**row, **{k: at[k][row[k]] for k in keys if k in row}} for row in rows]  # noqa: E731
    return swap(cells, (q, r)), swap(top, (q,)), swap(right, (r,))


def _duet(c: Context):
    """A pair a page, views/duet/<q>-<r>: its title the pair, its subtitle what a cell and a side are, its cells
    [duet] aspect, its sides in ink (round 52 P3.1); `[duet] form = "contour"` draws a pair whose values are numbers
    as a contour of its cells, `levels` bands, `best_lines` at 1.5× and 2× the best, a pair without numbers as a grid,
    said in its subtitle; with three quantities or more varied, every pair at once as one more, views/duet/overview
    (its own PDF, overview.pdf; the summary's, S, alone), a grid always."""
    duet = c.look.get("duet") or {}
    room = {"pad": duet.get("side_pad", 0.2), "min_span": duet.get("side_min_span", 0.1), "ticks": duet.get("side_ticks", 4)}
    overview, names = {}, []
    for q, r in pairs(c):
        cells, top, right = _duet_cells(c, q, r)
        subtitle = (f"a cell: the {duet.get('cell', 'mean')} loss of its points · the sides: each value's best, "
                    "mean and worst loss")
        main, own = {"row": r, "column": q, **cell_rules(duet)}, {}
        numbered = _numbered(c, q, r, cells, top, right) if duet.get("form") == "contour" else None
        if numbered:
            tables = dict(zip(("", "top", "right"), numbered))
            own = {"main": {"form": "contour", "encoding": {
                "x": q, "y": r, "value": "loss", "kind": "loss", "labels": c.labels,
                "levels": duet.get("levels", 12), "lines": duet.get("best_lines", False)}}}
            subtitle = subtitle.replace("a cell: the", "the field: each stratum's")
        else:
            tables = {"": cells, "top": top, "right": right}
            if duet.get("form") == "contour":
                subtitle += " · a grid: their values are not one number each"
        yield Item(f"{q}-{r}", tables,
                   {"main": main,
                    "top": {"x": q, "ink": True, "mark_least": True, "grid": duet.get("gridlines", True), **room},
                    "right": {"y": r, "ink": True, "mark_least": True, "grid": duet.get("gridlines", True), **room},
                    "*": {"labels": c.labels}},
                   {"title": f"{c.labels.get(q, q)} × {c.labels.get(r, r)}", "subtitle": subtitle, **own})
        overview[f"{q}|{r}"] = overview[f"{r}|{q}"] = cells
        names += [n for n in (q, r) if n not in names]
    if len(names) >= 3:
        yield Item("overview", overview, {}, {**OVERVIEW, "form": {**OVERVIEW["form"], "encoding": {
            **OVERVIEW["form"]["encoding"], "labels": c.labels, **cell_rules(duet)}},
            "pairs": names}, where=("S",), alone=True)


def _panel(row: dict, c: Context, sides=("row ", "column ")) -> str:
    """A panel's fixed values, `<q> = v`, of its `sides` (a matrix's "row …" and "column …" columns)."""
    return " · ".join(f"{c.labels.get(k.split(' ', 1)[1], k.split(' ', 1)[1])} = {v}" for k, v in row.items()
                      if k.startswith(sides))


#: A duet matrix's most panels in the summary's PDF: past them, the web page alone (views.toml's doc).
PDF_PANELS = 12


def _duet_matrix(c: Context):
    for q, r in pairs(c):
        marks = point_marks(c)                          # a cell its best point's marks, as the duet's (none in a set
        rows = [{**row, "panel": _panel(row, c), "strip": _panel(row, c, ("row ",)), "head": _panel(row, c, ("column ",)),
                 "marks": _cell_marks(marks, row.get("best_point", ""))}     # measured before the matrix named it)
                for row in (read(c.folder, f"duets/{q}-{r}.matrix") or [])]
        many = len({row["panel"] for row in rows}) > PDF_PANELS
        yield Item(f"{q}-{r}", {"": rows}, {"*": {"row": r, "column": q, "labels": c.labels, "strip_row": "strip",
                                                  "strip_column": "head", **cell_rules(c.look.get("duet") or {})}},
                   {"strip": True}, where=("H",) if many else ())


def _profile(c: Context):
    """A quantity a page: its values' best, mean and worst loss in ink (round 52, the developer's), each line's markers
    small but at its least and greatest loss; [profile] gridlines."""
    own = c.look.get("profile") or {}
    for path in sorted((c.folder / "profiles").glob("*.csv")):
        q = path.stem
        rows = [{"value": r["value"], "of": of, "loss": r[of]} for r in (read(c.folder, f"profiles/{q}") or []) if r["of"] == "loss"
                for of in OF]
        yield Item(q, {"": rows}, {"*": {"labels": {"value": c.labels.get(q, q)}, "ink": True, "mark_ends": True,
                                         "grid": own.get("gridlines", True)}})


#: The sensitivity grid's most observables a page: past them, its observables over pages (round 52 P4.1).
SENSITIVITY_ROWS = 40


def _sensitivity(c: Context):
    """The observables' shares as a grid under the set's as bars (round 52 P4.1): a term's quantities by their labels,
    a pair's wrapped at its ×; each share to 2 significant figures, one below [sensitivity] least_share a dot;
    SENSITIVITY_ROWS observables a page."""
    per = read(c.folder, "sensitivity/observables") or []
    terms = list(dict.fromkeys(r["term"] for r in per))
    whole = {r["term"]: r for r in (read(c.folder, "sensitivity") or [])}
    named = {t: " ×\n".join(c.labels.get(q, q) for q in t.split(" × ")) for t in terms}     # a pair's term its words
    least = (c.look.get("sensitivity") or {}).get("least_share", 0.001)
    observables = list(dict.fromkeys(r["observable"] for r in per))
    pages = [observables[k:k + SENSITIVITY_ROWS] for k in range(0, len(observables), SENSITIVITY_ROWS)] or [[]]
    for k, mine in enumerate(pages):
        yield Item(f"page-{k + 1}" if len(pages) > 1 else "", {"": [r for r in per if r["observable"] in mine],
                                                                "set": [whole[t] for t in terms if t in whole]},
                   {"*": {"labels": {**named, "share": "share of the ln-loss variance"}},
                    "main": {"digits": 2, "least": least, "column_order": terms},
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
            rows.append({"slice": slice_, "metric": "loss", "cost": r["loss"],
                         "raw": f"{_f(r['loss']):.3g}" if _f(r["loss"]) is not None else ""})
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
    own = c.look.get("consensus") or {}
    for path in sorted((c.folder / "ensemble").rglob("*.curves.csv")):
        o = path.relative_to(c.folder / "ensemble").as_posix()[:-len(".curves.csv")]
        band = [{**r, "one": 1.0} for r in (read(c.folder, f"ensemble/{o}") or [])]
        flagged = [r for r in (read(c.folder, f"ensemble/{o}.curves") or []) if r["flagged"] == "True"]
        if flagged:
            yield Item(o, {"band": band, "": flagged}, {"*": {"labels": {"ratio": "ratio to the ensemble median"},
                                                              "log_y": "symlog", "legend": own.get("legend_at", "inside")}})


def _pareto(c: Context):
    """A page a pair of categories (the developer's, 2026-12-09), `[pareto] pairs`: "all" (every pair of the
    categories that vary over the points, ordered by their mean shares; a category the same for every point left
    out, said), "top" (the two largest mean shares alone) or [[a, b], …] (category ids). A point per point, its front
    (over every category) its marker, the pair's own front joined as a staircase. More than one pair: each page the
    web page's, and with `overview` (and three categories or more) every pair at once as a triangle, the summary's
    (overview.pdf)."""
    from stats.metrics import CATEGORIES
    cats, fronts = read(c.folder, "categories") or [], read(c.folder, "pareto") or []
    own = c.look.get("pareto") or {}
    titles = {t: k for k, t in CATEGORIES.items()}
    shares = {titles[k[:-len(" share")]]: [_f(r[k]) for r in cats if _f(r[k]) is not None]
              for k in (cats[0] if cats else {}) if k.endswith(" share") and k[:-len(" share")] in titles}
    ranked = sorted(shares, key=lambda k: -sum(shares[k]) / max(len(shares[k]), 1))
    flat = [k for k in ranked if len({r.get(k) for r in fronts}) <= 1]          # the same for every point: no axis
    varied = [k for k in ranked if k not in flat]
    wanted = own.get("pairs", "all")
    if wanted == "top":
        chosen = [tuple(ranked[:2])] if len(ranked) >= 2 else []
    elif wanted == "all":
        chosen = [(a, b) for i, a in enumerate(varied) for b in varied[i + 1:]]
    else:
        chosen = [tuple(pair) for pair in wanted if all(k in shares for k in pair)]
    if not chosen:
        return
    marks = point_marks(c)
    base = [{"point": r["point"], "label": r.get("label") or r["point"], "front": r["front"],
             "first": r["front"] == "1", "marks": marks.get(r["point"], "")} for r in fronts]
    named = {"front": "front", **{k: CATEGORIES[k] for k in shares}}
    many = len(chosen) > 1
    overview = {}
    for x, y in chosen:
        rows = [{**b, "x": r.get(x), "y": r.get(y), x: r.get(x), y: r.get(y)} for b, r in zip(base, fronts)]
        edge = _front_of_two([(_f(r["x"]), _f(r["y"]), k) for k, r in enumerate(rows)])
        for k, r in enumerate(rows):
            r["edge"] = k in edge
        overview[f"{x}|{y}"] = overview[f"{y}|{x}"] = rows
        yield Item(f"{x}-{y}" if many else "", {"": rows},
                   {"*": {"labels": {**named, "x": CATEGORIES[x], "y": CATEGORIES[y]}, "legend": "right",
                          "join": "edge", "joined": "step", "join_label": "the front on these two costs"}},
                   where=("H",) if many and own.get("overview", True) else ())
    names = list(dict.fromkeys(k for pair in chosen for k in pair))
    if many and own.get("overview", True) and len(names) >= 3:
        said = f"left out, the same for every point: {', '.join(CATEGORIES[k] for k in flat)}" if flat else None
        yield Item("overview", overview, {}, {
            "composition": "repeat", "pairs": names, "subtitle": said, "legend_corner": True,
            "form": {"form": "scatter", "table": "{x}|{y}", "encoding": {
                "class": "front", "join": "edge", "joined": "step", "key": "point", "labels": named,
                "join_label": "the front on two costs"}}}, where=("S", "H"), alone=True)


def _front_of_two(points: list[tuple]) -> set:
    """The points no other beats on both shown costs (each lower is better), their indices: the line pareto joins. The
    fronts its markers say are over every category, so the first of them, seen on two, is no line (the developer's,
    2026-12-09: it zigzagged)."""
    edge, least = set(), float("inf")
    for x, y, k in sorted(p for p in points if p[0] is not None and p[1] is not None):
        if y < least:
            edge.add(k)
            least = y
    return edge


def _duet_slices(c: Context):
    for q, r in pairs(c):
        if c.only and c.only != f"{q}-{r}":
            continue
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
    """A panel a ranking metric, titled by its name (round 52 P5.1): its points' values in the analysis' bins, drawn
    in [distribution] look ("mpl" or "root"), its good and bad thresholds lines (good_line, bad_line: dashed and
    solid) named once, in the first panel's legend; in `rows` rows (else `columns` across), each panel `aspect` wide
    to its height, the figure `figure_width` inches wide (the developer's, 2026-12-09)."""
    from stats.metrics import symbol, title_of
    own = c.look.get("distribution") or {}
    rows = []
    for r in read(c.folder, "values/bins") or ():
        named = [(n, _f(r[n])) for n in ("good", "bad")]
        title = title_of(r["metric"])
        rows.append({**r, "thresholds": [t for _, t in named if t is not None],
                     "threshold_names": [n for n, t in named if t is not None],
                     "title": title if title != r["metric"] else symbol(r["metric"])})
    yield Item("", {"": rows}, {"*": {"labels": {"count": "points", "good": "good threshold", "bad": "bad threshold"},
                                      "title": "title", "look": own.get("look", "mpl"), "threshold_legend": True,
                                      "threshold_styles": {"good": own.get("good_line", "--"),
                                                           "bad": own.get("bad_line", "-")}}},
               {"rows": own.get("rows", 2), "columns": own.get("columns", 3), "aspect": own.get("aspect", 1.6),
                "width": own.get("figure_width", 12.0), "legend_once": True})


PREPARE = {"leaderboard": _leaderboard, "ranks": _ranks, "forest": _marginals, "rank_spread": _marginals,
           "marginals": _marginals, "parallel": _parallel, "duet": _duet, "duet_matrix": _duet_matrix,
           "profile": _profile, "sensitivity": _sensitivity, "strata": _strata,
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
    from painter.figures.forms.compose import compose
    return [(item, o) for item in items(view, c) for o in clips_said(view, compose(spec_of(view, item), item.tables,
                                                                                 drawn_look(c.look)))]


def clips_said(view, outs: list) -> list:
    """A view's figures, each clipped text's note named by the view (`<view>: text clipped: "…"`, round 52 P2.3) in its
    CSV header and said once on stderr."""
    from core.primitives.errors import say_once
    for o in outs:
        o.notes = [f"{view.id}: {n}" if n.startswith("text clipped") else n for n in o.notes]
        for n in o.notes:
            if ": text clipped" in n:
                say_once(n, n)
    return outs


def csv_of(o, page: str | None = None) -> str:
    """What a figure drew, as one CSV: a row a drawn row, its panel first (its page before it, `page` given); its colour
    ranges and notes in its header."""
    from painter.figures.forms import csv_text
    columns, rows, header = _csv_parts(o, page)
    return csv_text(columns, rows, header)


def _csv_parts(o, page: str | None) -> tuple[list, list, list]:
    from painter.figures.forms import range_line
    first = ["page", "panel"] if page is not None else ["panel"]
    columns = [*first, *dict.fromkeys(str(k) for d in o.drawn.values() for k in d.columns)]
    rows = [{**({"page": page} if page is not None else {}), "panel": name, **{str(k): v for k, v in row.items()}}
            for name, d in o.drawn.items() for row in d.rows]
    header = list(dict.fromkeys(line for d in o.drawn.values() for line in range_line(d))) + o.notes
    return columns, rows, header


def _sheets_line(sheets: list[str] | None) -> str:
    import json
    return f"# pages: {json.dumps(sheets, ensure_ascii=False)}\n" if sheets else ""


def pages_csv(named: list[tuple[str, object]], sheets: list[str] | None = None) -> str:
    """A view's pages' figures as its one CSV (round 52, the developer's): one figure as csv_of; several, a `page` column
    first naming each row's page, every page's header lines (each page's notes after its name). `sheets`: the pages the
    view's one PDF holds, in order, its header's first line (`# pages: ["<page>", …]`, the report's, round 52) when
    they are not the view's own name alone."""
    said = _sheets_line(sheets)
    if len(named) == 1:
        return said + csv_of(named[0][1])
    return said + _pages_text([(page, *_csv_parts(o, page)) for page, o in named])


def _pages_text(parts: list[tuple]) -> str:
    """The CSV of pages, each its (name, columns, rows, header)."""
    from painter.figures.forms import csv_text
    columns, rows, header = [], [], []
    for page, c, r, h in parts:
        columns += [x for x in c if x not in columns]
        rows += r
        header += [line if line.startswith("colour range") else f"{page}: {line}" for line in h]
    return csv_text(columns, rows, list(dict.fromkeys(header)))


def formats_of(formats: list[str]) -> list[str]:
    """The formats a view is drawn in: png, pdf and svg of `formats`, png when none is."""
    return [f for f in formats if f in ("png", "pdf", "svg")] or ["png"]


def page_name(view, item_name: str, figure_name: str) -> str:
    """A page's name in its view's folder: its item's and figure's, else the view's own; colons as dashes, as the
    view's folder and its one PDF and CSV are named."""
    return ("-".join(n for n in (item_name, figure_name) if n) or view.id).replace(":", "-")


def folder_of(view, out: Path) -> Path:
    """A view's folder, views/<view>/ beside the set's numbers folder `out` (stats.folders; Path() for the path under
    the set); a declared view's colons as dashes (views/metric-<metric>-<quantity>/)."""
    from stats import folders
    return folders.views_of(out) / view.id.replace(":", "-")


def stem_of(view, item_name: str, figure_name: str, out: Path) -> Path:
    """A page's image path without its suffix: views/<view>/<item>[-<page>]."""
    return folder_of(view, out) / page_name(view, item_name, figure_name)


def pdf_of(view, item, out: Path) -> Path:
    """The PDF a page of `item` is in: its own, <item>.pdf, when it stands alone; else the view's one, <view>.pdf."""
    name = item.name if item.alone else view.id.replace(":", "-")
    return folder_of(view, out) / f"{name}.pdf"


def files_of(view, pages: list[tuple], out: Path, formats: list[str]) -> list[Path]:
    """A view's files, `pages` its (item, figure name) in order: each page's image a format but PDF, then each PDF
    (the view's one holding its pages, an alone item's its own), then the view's one CSV."""
    drawn = formats_of(formats)
    images = [stem.with_name(f"{stem.name}.{f}") for stem in (stem_of(view, i.name, f, out) for i, f in pages)
              for f in drawn if f != "pdf"]
    pdfs = list(dict.fromkeys(pdf_of(view, i, out) for i, _ in pages)) if "pdf" in drawn else []
    return [*images, *pdfs, folder_of(view, out) / f"{view.id.replace(':', '-')}.csv"]


def listing(view, c: Context) -> list[tuple]:
    """A view's pages, (item, figure name) in order (compose.names), nothing drawn: what its job writes."""
    from painter.figures.forms.compose import names
    return [(item, name) for item in items(view, c) for name in names(spec_of(view, item), item.tables)]


#: Views whose preparer reads [duet]: the rest's stamps leave it out.
DUET = ("duet", "duet_matrix")

#: The duet family, the landscapes' heirs (round 44 P5.2): their loss map is [stats] landscape_map's, else stats'
#: style.toml's [landscape] map, over [scale.kind.loss] map.
DUETS = ("duet", "duet_matrix", "duet_slices")


#: The look's leaves the forms read (plot/figures/forms): a view's stamp holds these and no other of [colours], [page].
READS = {"colours": ("ink", "muted", "surface", "series", "bar_below"), "page": ("small", "body", "dpis")}
#: The look's tables a view's forms read whole (round 52): its sizes.
WHOLE = ("layout",)


def look_of(view, look: dict, *, layout_of) -> dict:
    """The look a view is given and its stamp holds (round 41 P5.2, V545): the colours and page keys the forms read
    (READS), [scale]'s own least spread and its kinds' (the value kind's colours for series, the view's own kind's
    scale; the duet family's loss map the landscape's, DUETS), and [duet] and [parallel] where their preparers read
    them."""
    scale = look.get("scale", {})
    kinds = {k: scale.get("kind", {}).get(k, {}) for k in dict.fromkeys(("value", view.kind or "value"))}
    out = {section: {k: look[section][k] for k in keys if k in look.get(section, {})} for section, keys in READS.items()}
    out.update({section: look[section] for section in WHOLE if section in look})
    if "layout" in look:                                # its own [view.<view>] over [layout]: only its stamp changes
        out["layout"] = layout_of(look, view.id)          # plots.look's, handed in: the painter reads no plots (P10c)
    if view.id in DUETS and "map" in look.get("landscape", {}):  # its loss map the landscape's, as drawn (drawn_look)
        kinds["loss"] = {k: v for k, v in kinds.get("loss", {}).items() if k != "map"}
        out["landscape"] = {"map": look["landscape"]["map"]}
    out["scale"] = {**{k: v for k, v in scale.items() if k != "kind"}, "kind": kinds}
    if view.id in DUET and "duet" in look:
        out["duet"] = look["duet"]
    for own in ("parallel", "sensitivity", "distribution", "profile", "consensus", "pareto"):        # a view's own section, read by its preparer
        if view.id == own and own in look:
            out[own] = look[own]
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
    """A view's figures (draw_view's (item, Out)s) saved as its files (files_of); the paths written."""
    pages = [(item, o.name) for item, o in drawn]
    return _save(view, drawn, files_of(view, pages, out, formats), out, look)


#: A view PDF's page sizes, inches (width, height), by `[layout] page` (the developer's: A4 by default).
SHEETS = {"a4": (8.27, 11.69), "letter": (8.5, 11.0)}


def sheet(fig, look: dict) -> dict:
    """A view's PDF page: the figure top-centred on `[layout] page`'s sheet, `page_margin` from its top, as drawn,
    nothing scaled ("figure": the figure's own size); a figure wider or taller than the sheet less its margins makes
    its page that much larger."""
    from matplotlib.transforms import Bbox
    page = SHEETS.get(look["layout"].get("page", "a4"))
    if page is None:
        return {}
    margin = float(look["layout"].get("page_margin", 1.25))
    w, h = fig.get_size_inches()
    width, height = max(page[0], w + 2 * margin), max(page[1], h + 2 * margin)
    left = -(width - w) / 2
    return {"bbox_inches": Bbox([[left, h + margin - height], [left + width, h + margin]])}


def _save(view, drawn, paths: list[Path], out: Path, look: dict, partials: list[Path] | None = None,
          keep: Path | None = None) -> list[Path]:
    """A view's figures, `drawn` an iterable of (item, Out) drawn as it is read, at `paths` (files_of's order), each
    written as its partial when given: an image a page and every page in its PDF as each is drawn (and then let go),
    the one CSV last. `keep`: a pair's pages (draw_pair), what the CSV has of them pickled there in its place."""
    import contextlib
    import pickle

    import matplotlib
    from matplotlib.backends.backend_pdf import PdfPages

    from painter.draw import ticks
    from painter.figures.forms import RC, UNDATED, save
    target = dict(zip(paths, partials or paths))
    for path in target.values():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    images: dict = {}                                   # a page's stem (an item's name may hold a folder) → its images
    for p in paths:
        if p.suffix not in (".pdf", ".csv", ROWS):
            images.setdefault(p.parent / p.stem, []).append(p)
    named, sheets, own = [], [], folder_of(view, out) / f"{view.id.replace(':', '-')}.pdf"
    with contextlib.ExitStack() as stack:
        stack.enter_context(matplotlib.rc_context(RC))
        books = {own if keep else p: stack.enter_context(PdfPages(target[p], metadata=UNDATED["pdf"]))
                 for p in paths if p.suffix == ".pdf"}
        for item, o in drawn:
            page = page_name(view, item.name, o.name)
            for path in images.get(stem_of(view, item.name, o.name, out), ()):
                save(o.figure, target[path], look)
            book = books.get(pdf_of(view, item, out))
            if book is not None:
                book.savefig(o.figure, dpi=look["page"]["dpis"][-1], facecolor=look["colours"]["surface"],
                             **sheet(o.figure, look))
            o.figure.clear()                                # its CSV kept, the figure let go
            ticks.page()
            named.append((page, o))
            if pdf_of(view, item, out) == own:
                sheets.append(page)
    if keep is not None:
        Path(target[keep]).write_bytes(pickle.dumps([(page, *_csv_parts(o, page)) for page, o in named]))
        return paths
    csv = next(p for p in paths if p.suffix == ".csv")
    Path(target[csv]).write_text(pages_csv(named, None if sheets == [own.stem] else sheets), encoding="utf-8")
    return paths


def caption_of(view, item_name: str, labels: dict) -> str:
    """An item's caption on the summary: a pair's quantities "x × y", a quantity's label, an observable's or a matrix's
    name; "" for a view of one item."""
    if item_name == "overview" and view.split == "pair":
        return "every pair"
    if view.split == "pair":
        return " × ".join(labels.get(q, q) for q in item_name.split("-", 1))
    return labels.get(item_name, item_name) if view.split == "quantity" else item_name


def shown(view, pages: list[tuple], formats: list[str], labels: dict, out: Path) -> list[dict]:
    """A view's pages as the summary shows them (round 44 P5.3), `out` the set's numbers: each its image and the view's
    CSV under the set (`path`, `csv`), its caption, where it goes (the item's, else its view's), the file the PDF sets
    (`printed`: its PDF, else its PNG, absolute; None when neither is drawn) and its page there (`page`, from 1)."""
    from stats import folders
    drawn = formats_of(formats)
    image = next((f for f in ("png", "svg") if f in drawn), None)
    csv = (folder_of(view, Path()) / f"{view.id.replace(':', '-')}.csv").as_posix()
    out_, count = [], {}
    for item, name in pages:
        stem = stem_of(view, item.name, name, Path())
        pdf = pdf_of(view, item, Path())
        count[pdf] = count.get(pdf, 0) + 1
        if "pdf" in drawn:
            printed, page = str(folders.summary_of(out) / pdf), count[pdf]
        elif image == "png":
            printed, page = str(folders.summary_of(out) / f"{stem.as_posix()}.png"), 1
        else:
            printed, page = None, 1
        out_.append({"view": view.id, "title": view.title, "doc": view.doc, "where": tuple(item.where or view.where),
                     "path": f"{stem.as_posix()}.{image}" if image else pdf.as_posix(), "csv": csv,
                     "caption": " · ".join(t for t in (caption_of(view, item.name, labels), name) if t),
                     "printed": printed, "page": page})
    return out_


def view_named(name: str):
    """A view by its id, or a declared one by its "metric:<metric>:<quantity>"."""
    from stats import views
    return views._metric(name, "views") if name.startswith(f"{views.DECLARED}:") else views.catalogue()[name]


#: The views whose pages are a job a pair: hundreds of pages, a pair's its items `<pair>/<item>`.
PAIRED = ("duet_slices",)
#: What a pair's job keeps for the view's CSV.
ROWS = ".rows"


def parts_of(view, pages: list[tuple], formats: list[str], work: Path | None) -> list[str]:
    """The pairs of a view whose pages are drawn a job a pair, in order; [] when one job draws it: another view, one
    pair, no working folder `work` for the parts, or no `pdfunite` to join their PDFs."""
    if view.id not in PAIRED or work is None or ("pdf" in formats_of(formats) and not shutil.which("pdfunite")):
        return []
    found = list(dict.fromkeys(item.name.partition("/")[0] for item, _ in pages))
    return found if len(found) > 1 else []


def pair_files(view, pages: list[tuple], pair: str, out: Path, formats: list[str], work: Path) -> list[Path]:
    """A pair's job's files: its pages' images beside the view's, then its PDF and its rows in `work`."""
    mine = [p for p in files_of(view, [(i, f) for i, f in pages if i.name.partition("/")[0] == pair], out, formats)
            if p.suffix not in (".pdf", ".csv")]
    here = Path(work) / "parts" / view.id
    return [*mine, *([here / f"{pair}.pdf"] if "pdf" in formats_of(formats) else []), here / f"{pair}{ROWS}"]


def draw_pair(name: str, folder: Path, pair: str, formats: list[str], look: dict, labels: dict, best_n: int,
              values: dict, numeric: dict, work: Path, *, writes) -> list[Path]:
    """A pair's pages of a view as one drawing job (parts_of), its files pair_files'."""
    from painter.figures.forms.compose import compose
    view = view_named(name)
    c = Context(Path(folder), best_n, labels, look, values, numeric, only=pair)
    paths = pair_files(view, listing(view, c), pair, Path(folder), formats, work)
    drawn = ((item, o) for item in items(view, c)
             for o in clips_said(view, compose(spec_of(view, item), item.tables, drawn_look(look))))
    return _save(view, drawn, paths, Path(folder), look, list(writes), keep=paths[-1])


def join_pairs(parts: list[tuple], *, writes) -> list[Path]:
    """A view's one PDF and one CSV, `writes`, of its pairs' `parts`, each its (PDF or None, rows), in order."""
    import pickle
    pages = [page for _, rows in parts for page in pickle.loads(Path(rows).read_bytes())]
    books = [str(book) for book, _ in parts if book is not None]
    if books:
        _join_pdfs(books, Path(writes[0]))
    Path(writes[-1]).write_text(_sheets_line([page for page, *_ in pages] if books else None) + _pages_text(pages),
                                encoding="utf-8")
    return list(writes)


def _join_pdfs(books: list[str], target: Path) -> None:
    """PDFs as one, in order, by poppler's pdfunite, whose trailer's /ID is the time's: made their content's, so the same
    numbers give the same bytes."""
    import hashlib
    import subprocess

    from core.primitives.errors import HeimdallError
    done = subprocess.run(["pdfunite", *books, str(target)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise HeimdallError(f"pdfunite could not join {len(books)} PDFs: {(done.stderr or done.stdout).strip()[-300:]}")
    data = target.read_bytes()
    at = data.rindex(b"trailer")
    name = hashlib.md5(b"".join(Path(b).read_bytes() for b in books), usedforsecurity=False).hexdigest().encode()
    end = re.sub(rb"/ID \[.*\](?=\s*/Root)", b"/ID [<" + name + b"><" + name + b">]", data[at:], count=1, flags=re.S)
    target.write_bytes(data[:at] + end)


def draw_item(name: str, folder: Path, formats: list[str], look: dict, labels: dict, best_n: int,
              values: dict | None = None, numeric: dict | None = None, *, writes) -> list[Path]:
    """A view as one drawing job (draw.pool): every page of its items composed from the set's tables in `folder`, its
    files (files_of) written as the job's partial ones, `writes`, in that order."""
    from painter.figures.forms.compose import compose
    view = view_named(name)
    c = Context(Path(folder), best_n, labels, look, values or {}, numeric or {})
    made = items(view, c)
    paths = files_of(view, listing(view, c), Path(folder), formats)
    drawn = ((item, o) for item in made
             for o in clips_said(view, compose(spec_of(view, item), item.tables, drawn_look(look))))
    return _save(view, drawn, paths, Path(folder), look, list(writes))
