"""`sensitivity` (round 44 P1.2, S-16): how much of the scored points' ln-loss variance, ℓ = ln(δ + L), each varied
quantity and each pair of them carries; and the same, observable by observable, of ln(δ + its loss).

On a full grid (every combination of the varied values present, each as often) a term's sum of squares is its matched
effect: a quantity's Σ n_v (ℓ̄_v − ℓ̄)², a pair's Σ n_ab (ℓ̄_ab − ℓ̄_a − ℓ̄_b + ℓ̄)². Otherwise it is the type-II ANOVA of ℓ
on every main effect and pairwise interaction, dummy-coded (statsmodels' `anova_lm(typ=2)`). A share is a term's sum of
squares over the total, Σ (ℓ − ℓ̄)²; what no term holds is the residual. Each row says its method; a pair with an empty
stratum says how many (V556: its estimate is ANOVA's over the strata it has)."""

from __future__ import annotations

import itertools
import math
import warnings

from .common import quantities, scored
from .marginals import DELTA

COLUMNS = ("term", "kind", "df", "ss", "share", "method", "empty_strata", "points")
OBSERVABLE_COLUMNS = ("observable", *COLUMNS)


def full(tags: list[dict], every: dict) -> bool:
    """Whether every combination of `every`'s values is present among `tags`, each as often."""
    counts: dict = {}
    for t in tags:
        key = tuple(t[q] for q in every)
        counts[key] = counts.get(key, 0) + 1
    return len(counts) == math.prod(len(v) for v in every.values()) and len(set(counts.values())) == 1


def matched(ell: list[float], tags: list[dict], every: dict) -> dict:
    """{term: (df, ss)} by matched effects (a full grid)."""
    import numpy as np
    y = np.asarray(ell, dtype=float)
    grand = y.mean()

    def means(*qs):
        groups: dict = {}
        for v, t in zip(y, tags):
            groups.setdefault(tuple(t[q] for q in qs), []).append(v)
        return {k: (float(np.mean(v)), len(v)) for k, v in groups.items()}
    out, main = {}, {}
    for q in every:
        main[q] = means(q)
        out[q] = (len(every[q]) - 1, sum(n * (m - grand) ** 2 for m, n in main[q].values()))
    for q, r in itertools.combinations(every, 2):
        cells = means(q, r)
        ss = sum(n * (m - main[q][(a,)][0] - main[r][(b,)][0] + grand) ** 2 for (a, b), (m, n) in cells.items())
        out[f"{q} × {r}"] = ((len(every[q]) - 1) * (len(every[r]) - 1), ss)
    return out


def anova(ell: list[float], tags: list[dict], every: dict) -> tuple[dict, str]:
    """({term: (df, ss)}, its method) by type-II ANOVA (statsmodels): main effects and pairwise interactions; main effects
    alone ("anova, main effects") when the points leave the interactions no residual; ({}, why) when not even those."""
    import pandas as pd
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    from statsmodels.tools.sm_exceptions import SingularMatrixWarning
    names = {q: f"q{k}" for k, q in enumerate(every)}
    frame = pd.DataFrame({"ell": ell, **{names[q]: [str(t[q]) for t in tags] for q in every}})
    mains = [f"C({names[q]})" for q in every]
    pairs = [f"C({names[q]}):C({names[r]})" for q, r in itertools.combinations(every, 2)]
    for terms, method in ((mains + pairs, "anova"), (mains, "anova, main effects")):
        if terms is mains and not pairs:
            continue
        with warnings.catch_warnings():               # an empty stratum leaves the dummies rank-deficient: its rows say so
            warnings.simplefilter("ignore", SingularMatrixWarning)
            fit = smf.ols("ell ~ " + " + ".join(terms), data=frame).fit()
        if fit.df_resid >= 1:
            break
    else:
        return {}, f"not estimable: {len(ell)} points, no residual left by the main effects"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SingularMatrixWarning)
        table = anova_lm(fit, typ=2)
    back = {f"C({names[q]})": q for q in every} | {f"C({names[q]}):C({names[r]})": f"{q} × {r}"
                                                   for q, r in itertools.combinations(every, 2)}
    return {back[t]: (float(row["df"]), float(row["sum_sq"])) for t, row in table.iterrows() if t in back}, method


def decompose(ell: list[float], tags: list[dict], every: dict) -> list[dict]:
    """The rows of one decomposition: a row a term, then the residual."""
    import numpy as np
    y = np.asarray(ell, dtype=float)
    total = float(((y - y.mean()) ** 2).sum())
    if len(y) < 2 or not every:
        return []
    terms, method = (matched(ell, tags, every), "matched") if full(tags, every) else anova(ell, tags, every)
    if not terms:
        return []
    rows = []
    for term, (df, ss) in terms.items():
        empty = 0
        if " × " in term:
            q, r = term.split(" × ")
            seen = {(t[q], t[r]) for t in tags}
            empty = len(every[q]) * len(every[r]) - len(seen)
        rows.append({"term": term, "kind": "interaction" if " × " in term else "main", "df": df, "ss": ss,
                     "share": ss / total if total > 0 else math.nan, "method": method, "empty_strata": empty,
                     "points": len(y)})
    held = sum(r["ss"] for r in rows if r["ss"] == r["ss"])
    rows.append({"term": "residual", "kind": "residual", "df": "", "ss": total - held,
                 "share": (total - held) / total if total > 0 else math.nan, "method": method, "empty_strata": 0,
                 "points": len(y)})
    return rows


def run(i):
    from . import Result, Table
    points = scored(i.ranked)
    every = quantities(i)
    tags = [{q: str(i.values.get(p.point, {}).get(q)) for q in every} for p in points]
    rows = decompose([math.log(DELTA + p.loss) for p in points], tags, every)
    per = []
    for o in dict.fromkeys(o for p in points for o in p.pages):
        held = [(p, t) for p, t in zip(points, tags) if o in p.pages and p.pages[o] == p.pages[o]]
        if len(held) < 2:
            continue
        mine = {q: sorted({t[q] for _, t in held}) for q in every}
        mine = {q: v for q, v in mine.items() if len(v) > 1}
        per += [{"observable": o, **r} for r in decompose([math.log(DELTA + p.pages[o]) for p, _ in held],
                                                          [t for _, t in held], mine)]
    method = rows[0]["method"] if rows else ""
    said = {"matched": "matched effects: a full grid", "anova": "type-II ANOVA (statsmodels): the grid is not full",
            "anova, main effects": "type-II ANOVA (statsmodels) of the main effects alone: the grid is not full, and "
                                   "its points leave the pairs' interactions no residual",
            "": f"not estimable: {len(points)} points leave the main effects no residual"}[method]
    choices = (("sensitivity", f"{said}, over {', '.join(every)}"),) if every else ()
    return Result({"": Table(COLUMNS, rows), "observables": Table(OBSERVABLE_COLUMNS, per)}, choices)
