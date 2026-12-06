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
    """What a view reads beside its tables: the set's folder, `best_n`, the quantities' labels and the look."""
    folder: Path
    best_n: int = 5
    labels: dict = field(default_factory=dict)
    look: dict = field(default_factory=dict)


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
    board, cats = read(c.folder, "leaderboard"), read(c.folder, "categories")
    marks = point_marks(c)
    names = [k for k in (cats[0] if cats else {}) if f"{k} share" in cats[0]]
    share = {(r["point"], r["cell"]): r for r in cats or ()}
    rows = []
    for r in _kept(board, marks):
        loss, mine = _f(r["loss"]), share.get((r["point"], r["cell"]), {})
        for n in names:
            s = _f(mine.get(f"{n} share"))
            if loss is not None and s is not None:
                rows.append({"point": r["point"], "category": n, "part": loss * s, "marks": marks.get(r["point"], "")})
    yield Item("", {"": rows}, {"*": {"labels": {"part": "loss, by its categories' shares", **c.labels}}})


def _ranks(c: Context):
    marks = point_marks(c)
    rows = [{**r, "shown": f"{r['point']}  P(1) {_f(r['p_best']) or 0:.2f}", "marks": marks.get(r["point"], "")}
            for r in _kept(read(c.folder, "robustness"), marks)]
    yield Item("", {"": rows}, {"*": {"labels": {"rank_median": "rank over resamples: median, 16–84 %"}}})


def _marginal_rows(c: Context) -> list:
    out = []
    for r in read(c.folder, "marginals"):
        e, se = _f(r.get("effect")), _f(r.get("effect_se"))
        out.append({**r, "effect_lo": e - se if None not in (e, se) else None,
                    "effect_hi": e + se if None not in (e, se) else None,
                    "marks": "best" if _f(r.get("vs_best")) == 0 else ""})
    return out


def _marginals(c: Context):
    yield Item("", {"": _marginal_rows(c)}, {"*": {"labels": {**c.labels, "effect": "matched effect on ln loss",
                                                              "rank_median": "rank of its points"}}})


def _parallel(c: Context):
    board, values = read(c.folder, "leaderboard"), read(c.folder, "values/quantities") or []
    quantities = [k for k in (values[0] if values else {}) if k not in ("point", "cell")]
    of = {(r["point"], r["cell"]): r for r in values}
    marks = point_marks(c)
    rows = [{**{q: of.get((r["point"], r["cell"]), {}).get(q) for q in quantities}, "point": r["point"], "loss": r["loss"],
             "marks": marks.get(r["point"], "")} for r in reversed(board)]          # the best drawn last, on top
    yield Item("", {"": rows}, {"*": {"axes": [*quantities, "loss"], "labels": c.labels}})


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
    for row in read(c.folder, f"duets/{q}-{r}"):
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


def _duet_matrix(c: Context):
    for q, r in pairs(c):
        rows = [{**row, "panel": _panel(row, c)} for row in read(c.folder, f"duets/{q}-{r}.matrix")]
        yield Item(f"{q}-{r}", {"": rows}, {"*": {"row": r, "column": q, "labels": c.labels}})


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
        rows = [{"value": r["value"], "of": of, "loss": r[of]} for r in read(c.folder, f"profiles/{q}") if r["of"] == "loss"
                for of in OF]
        yield Item(q, {"": rows}, {"*": {"labels": {"value": c.labels.get(q, q)}}})


def _sensitivity(c: Context):
    per = read(c.folder, "sensitivity/observables") or []
    terms = list(dict.fromkeys(r["term"] for r in per))
    whole = {r["term"]: r for r in read(c.folder, "sensitivity")}
    named = {t: " × ".join(c.labels.get(q, q) for q in t.split(" × ")) for t in terms}     # a pair's term its words
    yield Item("", {"": per, "set": [whole[t] for t in terms if t in whole]},
               {"*": {"labels": {**named, "share": "share of the ln-loss variance"}},
                "top": {"labels": {**named, "share": "the set's"}}})


def _strata(c: Context):
    from stats.metrics import CATEGORIES, REGISTRY
    worst = {r["observable"] for r in read(c.folder, "slices/worst") or ()}
    for path in sorted((c.folder / "slices").rglob("*.csv")):
        o = path.relative_to(c.folder / "slices").with_suffix("").as_posix()
        if o == "worst":
            continue
        table = read(c.folder, f"slices/{o}")
        metrics = [k[:-len(" cost")] for k in (table[0] if table else {}) if k.endswith(" cost")]
        order = sorted(metrics, key=lambda m: list(CATEGORIES).index(REGISTRY[m].category) if m in REGISTRY else 99)
        groups: dict = {}
        for m in order:
            groups.setdefault(CATEGORIES.get(REGISTRY[m].category, "") if m in REGISTRY else "", []).append(m)
        rows = []
        for r in table:
            slice_ = f"{c.labels.get(r['quantity'], r['quantity'])} {r['value']}"
            rows += [{"slice": slice_, "metric": m, "cost": r[f"{m} cost"], "raw": f"{_f(r[m]):.3g}" if _f(r[m]) is not None else ""}
                     for m in order]
            rows.append({"slice": slice_, "metric": "loss", "cost": r["loss"], "raw": f"{_f(r['loss']):.3g}"})
        yield Item(o, {"": rows}, {"*": {"column_order": [*order, "loss"], "column_groups": groups,
                                         "row_order": list(dict.fromkeys(x["slice"] for x in rows))}},
                   where=("S", "H", "R", "P") if o in worst else ("H", "R", "P"))


def _correlations(c: Context):
    for name in ("metrics", "observables"):
        matrix, tree = read(c.folder, f"correlations/{name}"), read(c.folder, f"correlations/{name}.tree")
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
        band = [{**r, "one": 1.0} for r in read(c.folder, f"ensemble/{o}")]
        flagged = [r for r in read(c.folder, f"ensemble/{o}.curves") if r["flagged"] == "True"]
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
    rows = [{"point": r["point"], "x": r.get(x), "y": r.get(y), "front": r["front"], "first": r["front"] == "1",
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
        rows = [{**r, "marks": marks.get(r["point"], "")} for r in read(c.folder, f"observables/{o}")[:c.best_n]]
        yield Item(o, {"": rows}, {"*": {"labels": {"loss": f"loss on {o}"}}})


def _metric(c: Context, metric: str, quantity: str):
    values, quantities = read(c.folder, "values") or [], read(c.folder, "values/quantities") or []
    of = {(r["point"], r["cell"]): r for r in quantities}
    rest = [k for k in (quantities[0] if quantities else {}) if k not in ("point", "cell", quantity)]
    if not quantities or quantity not in quantities[0]:
        return
    rows = [{"value": of[r["point"], r["cell"]][quantity], "metric": r.get(metric),
             "stratum": ", ".join(f"{c.labels.get(k, k)} {of[r['point'], r['cell']][k]}" for k in rest) or "all"}
            for r in values if (r["point"], r["cell"]) in of]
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
    if view.declared:
        return list(_metric(c, *view.declared))
    return list(PREPARE[view.id](c))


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


def draw_view(view, c: Context) -> list[tuple[Item, object]]:
    """Each of a view's items composed: (item, Out) a figure, its colour scale by the view's kind."""
    from plot.figures.forms.compose import compose
    out = []
    for item in items(view, c):
        spec = _laid(view.composition, {"*": {"kind": view.kind or "value"}} if view.kind else {})
        spec = {**_laid(spec, item.adding), **item.composing}
        out += [(item, o) for o in compose(spec, item.tables, c.look)]
    return out


def csv_of(o) -> str:
    """What a figure drew, as one CSV: a row a drawn row, its panel first; its colour ranges and notes in its header."""
    from plot.figures.forms import csv_text, range_line
    columns = ["panel", *dict.fromkeys(str(k) for d in o.drawn.values() for k in d.columns)]
    rows = [{"panel": name, **{str(k): v for k, v in row.items()}} for name, d in o.drawn.items() for row in d.rows]
    header = list(dict.fromkeys(line for d in o.drawn.values() for line in range_line(d))) + o.notes
    return csv_text(columns, rows, header)


def write(view, drawn: list, out: Path, formats: list[str], look: dict) -> list[Path]:
    """Each figure saved as views/<view>/<item>[-<page>].<fmt> (a declared view's colons as dashes: views/metric-<metric>-
    <quantity>/), its CSV beside it; the paths written."""
    from plot.figures.forms import save
    written = []
    for item, o in drawn:
        name = "-".join(n for n in (item.name, o.name) if n) or view.id
        stem = out / "views" / view.id.replace(":", "-") / name
        stem.parent.mkdir(parents=True, exist_ok=True)
        for fmt in formats:
            save(o.figure, stem.with_name(f"{stem.name}.{fmt}"), look)
            written.append(stem.with_name(f"{stem.name}.{fmt}"))
        stem.with_name(f"{stem.name}.csv").write_text(csv_of(o), encoding="utf-8")
        written.append(stem.with_name(f"{stem.name}.csv"))
    return written
