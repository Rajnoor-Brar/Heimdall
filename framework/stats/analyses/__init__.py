"""The analyses of a ranked stat set (round 42 S-14, V552): a registry, as metrics and means are. An analysis is an id,
what it needs, and a pure function of the ranked set to its tables; every one whose needs are met is computed (K1), a
set's `analyses = [...]` narrows them, and one left out says why (`--plan`, the record). Each table is written by one
writer, `write`: statistics/<set>/<id>.csv, and <id>/<name>.csv for a table of its own (a float at 10 digits, an absent
value empty). The functions they are made of moved here from stats/ranking.py (P4.4), their numbers unchanged.
"""

from __future__ import annotations

import dataclasses
from dataclasses import replace, dataclass, field
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Table:
    columns: tuple
    rows: list


@dataclass(frozen=True)
class Result:
    tables: dict                                     # name → Table: "" is <id>.csv, any other <id>/<name>.csv
    choices: tuple = ()                              # what it chose, for the record (stats.method.Choice)


@dataclass(frozen=True)
class Inputs:
    """What an analysis reads: the set's rows, its ranking (its points, marginals, baseline, settings), the points'
    values ({point: {quantity: tag}}), `best_n`, the observables' weights as ranked, the set's seed (I5: its
    numbers stamp's first 16 hex digits), its groups ({group: its observables}) and its curves ({observable: {point:
    [(lo, hi, y) a bin]}}, the store's measured bins)."""
    rows: list
    ranked: object
    values: dict = field(default_factory=dict)
    best_n: int = 5
    page_weights: dict | None = None
    seed: int = 0
    groups: dict = field(default_factory=dict)
    curves: dict = field(default_factory=dict)

    @property
    def settings(self):
        return self.ranked.settings


@dataclass(frozen=True)
class Analysis:
    id: str
    needs: tuple                                     # names of NEEDS
    run: Callable[[Inputs], Result]
    answers: str                                     # what it answers, a line for `heimdall explain` and the record


#: What an analysis may need, each a test of (settings, values) and the line said when it fails.
NEEDS = {"values": (lambda st, values: bool(values), "no point's values are known"),
         "baseline": (lambda st, values: bool(values) and bool(st.baseline), "no baseline is named ([ranking] baseline)"),
         "observables_named": (lambda st, values: bool(st.head_to_head),
                               "no observable is named ([ranking] head_to_head)"),
         "two_varied": (lambda st, values: _varied(values) >= 2, "fewer than two quantities are varied")}


def _varied(values: dict) -> int:
    from .marginals import varied
    return len(varied(values)) if values else 0


def _float(v):
    return "" if v is None else ("%.10g" % v) if isinstance(v, float) else v


LEADERBOARD_COLUMNS = ("rank", "point", "stratum", "loss", "worst_observable", "worst_loss", "vetoed", "failed_observables",
                       "gate", "observables", "of", "dominated")


def _leaderboard(i: Inputs) -> Result:
    rows = [{"rank": p.rank, "point": p.point, "stratum": p.stratum, "loss": p.loss, "worst_observable": p.worst_page,
             "worst_loss": p.worst_loss, "vetoed": p.vetoed, "failed_observables": p.failed_pages, "gate": p.gate_reason,
             "observables": p.n_pages, "of": p.of_pages, "dominated": p.dominated} for p in i.ranked.points]
    return Result({"": Table(LEADERBOARD_COLUMNS, rows)})


def _values(i: Inputs) -> Result:
    names = list(dict.fromkeys(n for p in i.ranked.points for n in p.values))
    debiased = list(dict.fromkeys(n for p in i.ranked.points for n in p.debiased))
    rows = [{"point": p.point, "stratum": p.stratum, **p.values, **{f"{n} debiased": v for n, v in p.debiased.items()}}
            for p in i.ranked.points]
    from .values_tables import BIN_COLUMNS, BINS, bins, quantities
    return Result({"": Table(("point", "stratum", *names, *(f"{n} debiased" for n in debiased)), rows),
                   "quantities": Table(*quantities(i)), "bins": Table(BIN_COLUMNS, bins(i))},
                  (("bins", f"{BINS} equal bins over each ranking metric's point values, in log past a factor 100"),))


RANK_SPREAD = ("rank_median", "rank_16", "rank_84", "rank_best", "rank_worst")


def _rank_spread(i: Inputs, quantity: str, value: str) -> dict:
    """V8: the ranks of a value's ranked points: median, 16 and 84 % (linear between ranks), best and worst."""
    import numpy as np
    ranks = [p.rank for p in i.ranked.points if p.rank is not None and str(i.values.get(p.point, {}).get(quantity)) == value]
    if not ranks:
        return dict.fromkeys(RANK_SPREAD)
    q = np.percentile(ranks, [50, 16, 84])
    return dict(zip(RANK_SPREAD, (float(q[0]), float(q[1]), float(q[2]), min(ranks), max(ranks))))


def _marginals(i: Inputs) -> Result:
    from .marginals import MarginalRow
    fields = tuple(f.name for f in dataclasses.fields(MarginalRow))
    rows = [{"quantity": m.quantity, **dataclasses.asdict(r), **_rank_spread(i, m.quantity, r.value)}
            for m in i.ranked.marginals for r in m.rows]
    return Result({"": Table(("quantity", *fields, *RANK_SPREAD), rows)})


def _best_by_value(i: Inputs) -> Result:
    from .best_by_value import BEST_COLUMNS, best_by_value
    return Result({"": Table(BEST_COLUMNS, best_by_value(i.ranked, i.values, i.best_n))})


OBSERVABLE_COLUMNS = ("point", "stratum", "observable", "loss")


def _observables(i: Inputs) -> Result:
    from .observables import PAGE_COLUMNS, page_board, pages_of
    every = [{"point": p.point, "stratum": p.stratum, "observable": o, "loss": loss}
             for p in i.ranked.points for o, loss in p.pages.items()]
    return Result({"": Table(OBSERVABLE_COLUMNS, every),
                   **{page: Table(PAGE_COLUMNS, page_board(i.ranked, page)) for page in pages_of(i.ranked)}})


BASELINE_COLUMNS = ("stratum", "point", "partner", "loss", "base", "delta", "is_baseline")


def _baseline(i: Inputs) -> Result:
    found = i.ranked.baseline
    rows = [{c: getattr(r, c) for c in BASELINE_COLUMNS} for r in (found.rows if found is not None else [])]
    return Result({"": Table(BASELINE_COLUMNS, rows)})


def _head_to_head(i: Inputs) -> Result:
    from .head_to_head import head_to_head, matched_pages
    names = list(i.settings.metrics)
    rows = []
    for page in matched_pages(i.rows, i.settings.head_to_head):
        played = head_to_head(i.rows, page, i.settings)
        rows += [{"observable": played["page"], "a": pair["a"], "b": pair["b"], "loss": pair["loss"], **pair["metrics"]}
                 for pair in played["pairs"]]
    return Result({"": Table(("observable", "a", "b", "loss", *names), rows)})


def _new(name: str, i: Inputs) -> Result:
    import importlib
    return importlib.import_module(f"{__name__}.{name}").run(i)


#: Every analysis, in the order it is computed and listed.
REGISTRY = {a.id: a for a in (
    Analysis("leaderboard", (), _leaderboard, "each point's loss and rank, its worst observable, its observables n of N"),
    Analysis("values", (), _values, "each point's median of each metric over its observables; debiased beside it when asked"),
    Analysis("observables", (), _observables, "point × observable loss; each observable's own leaderboard"),
    Analysis("marginals", ("values",), _marginals, "each value of a quantity: its matched effect, standard error, best"),
    Analysis("best_by_value", ("values",), _best_by_value, "each value's best points"),
    Analysis("categories", (), lambda i: _new("categories", i), "each point's cost per category and its share"),
    Analysis("profiles", ("values",), lambda i: _new("profiles", i),
             "each value of a quantity: the best, mean and worst over the rest, of the loss, a category or a metric"),
    Analysis("duets", ("two_varied",), lambda i: _new("duets", i),
             "each pair of quantities: each stratum's mean loss, each axis's section, a panel per stratum of the rest"),
    Analysis("slices", ("values",), lambda i: _new("slices", i),
             "each observable: each value's mean metrics, costs and loss; the leader's worst observables"),
    Analysis("sensitivity", ("values",), lambda i: _new("sensitivity", i),
             "each varied quantity's and pair's share of the ln-loss variance; the same per observable"),
    Analysis("correlations", (), lambda i: _new("correlations", i),
             "Spearman's ρ of metric × metric, observable × observable and quantity × metric, each clustered"),
    Analysis("robustness", (), lambda i: _new("robustness", i),
             "each point's rank over resampled observables, and the order under each other chain, by Kendall's τ-b"),
    Analysis("pareto", (), lambda i: _new("pareto", i),
             "each point's non-dominated front over the categories' costs, and over the groups' losses when the set has groups"),
    Analysis("ensemble", (), lambda i: _new("ensemble", i),
             "each point's modified band depth among the set's curves, each observable's and their median; the band"),
    Analysis("baseline", ("baseline",), _baseline, "each point against the baseline"),
    Analysis("head_to_head", ("observables_named",), _head_to_head, "the named observables' points pairwise"),
)}


def chosen(settings, values: dict, narrowed=None) -> tuple[list[str], dict[str, str]]:
    """The analyses computed and those left out with why: every one whose needs are met (K1), within `narrowed` (a
    set's `analyses`; None: every one)."""
    out, left = [], {}
    for a in REGISTRY.values():
        if narrowed is not None and a.id not in narrowed:
            left[a.id] = "not in the set's analyses"
            continue
        failed = [NEEDS[n][1] for n in a.needs if not NEEDS[n][0](settings, values)]
        if failed:
            left[a.id] = failed[0]
        else:
            out.append(a.id)
    return out, left


def run(inputs: Inputs, narrowed=None, said=None) -> tuple[dict, dict]:
    """Each analysis chosen, run: ({id: Result}, {id: why it was left out}). `said`: told each id as it begins."""
    ids, left = chosen(inputs.settings, inputs.values, narrowed)
    results = {}
    for i in ids:
        if said is not None:
            said(i)
        results[i] = REGISTRY[i].run(inputs)
    return results, left


#: A point's column and its label's beside it (round 50 P1.4): a table naming a point names its label too.
LABELLED = {"point": "label", "partner": "partner_label", "best_point": "best_label"}
#: Head to head's points, `a` and `b`, labelled in its table alone (a quantity may be named so).
PAIRED = (("observable", "a", "b"), {"a": "a_label", "b": "b_label"})


def labelled(results: dict, labels: dict) -> dict:
    """`results` with each table's point columns (LABELLED) followed by their labels, from `labels` {point: label}, a
    point it lacks by its name. A table with no point column is as it was."""
    out = {}
    for id_, result in results.items():
        tables = {}
        for name, table in result.tables.items():
            named = {**LABELLED, **(PAIRED[1] if table.columns[:3] == PAIRED[0] else {})}
            pairs = [(c, named[c]) for c in table.columns if c in named and named[c] not in table.columns]
            if not pairs:
                tables[name] = table
                continue
            columns = tuple(x for c in table.columns for x in ((c, named[c]) if (c, named.get(c)) in pairs else (c,)))
            rows = [{**r, **{to: labels.get(r.get(c), r.get(c)) for c, to in pairs}} for r in table.rows]
            tables[name] = Table(columns, rows)
        out[id_] = replace(result, tables=tables)
    return out


def write(folder: Path, results: dict) -> None:
    """Every result's tables under `folder` (statistics/<set>/), written whole; an analysis not computed leaves no table
    (its <id>.csv and <id>/ removed), nor does a table with no row."""
    import csv
    import io
    import shutil
    from core.primitives import fileio
    folder = Path(folder)
    for id_ in REGISTRY:
        shutil.rmtree(folder / id_, ignore_errors=True)
        if id_ not in results:
            (folder / f"{id_}.csv").unlink(missing_ok=True)
    for id_, result in results.items():
        for name, table in result.tables.items():
            path = folder / (f"{id_}.csv" if name == "" else f"{id_}/{name}.csv")
            if not table.rows:
                path.unlink(missing_ok=True)
                continue
            out = io.StringIO()
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(table.columns)
            for r in table.rows:
                writer.writerow([_float(r.get(c)) for c in table.columns])
            path.parent.mkdir(parents=True, exist_ok=True)
            fileio.write_atomic(path, out.getvalue())
