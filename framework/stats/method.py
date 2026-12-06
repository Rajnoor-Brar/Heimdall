"""The record (round 42 P4.4, S-12): what a ranking applied and where each choice came from, as `Method`'s stages of
`Choice`s; the notes and formulas each states; the headers the leaderboard and marginals are drawn with. A pure
description: it ranks nothing (stats/ranking.py and stats/chain.py do)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar



from . import metrics
from .chain import weight_of
from .settings import Settings

if TYPE_CHECKING:
    from .chain import Obs
    from .ranking import Ranking

@dataclass(frozen=True)
class Choice:
    name: str                                         # what was chosen: "cost", "gate peak_bin_ratio", "cells"
    value: object                                     # JSON-safe: str, number, bool, list or dict of those
    source: str                                       # "registry", "default", "[ranking]", "set <name>", "--<flag>", "table"
    note: str = ""                                    # the sentence a reader needs beside it
    formula: str = ""                                 # what it computes, as LaTeX math: set on its own line in a PDF
    formula_text: str = ""                            # … and in plain text, for a web page; given whenever `formula` is
    lead: str = ""                                    # the paragraph's lead, set bold, in place of "<name>: <value>"


def said(value) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, float):
        return f"{value:g}"
    if isinstance(value, (list, tuple)):
        return ", ".join(said(v) for v in value) or "none"
    if isinstance(value, dict):
        return ", ".join(f"{k} = {said(v)}" for k, v in value.items()) or "none"
    return str(value)


#: The column words of the leaderboard and of a marginal, the summary's and `heimdall u-res rank`'s (which shortens some to fit 80
#: characters), each (words, glyph): ↓0 lower and never below 0, a loss or a cost; ↓ lower, a ratio.
BOARD_HEADERS = (("loss", "↓0"), ("worst page (highest loss)", ""), ("its loss", "↓0"))


MARGINAL_HEADERS = (("× vs peers", "↓"), ("± standard error", ""), ("× vs best value", "↓"), ("typical loss", "↓0"),
                    ("best loss, untrimmed", "↓0"),
                    ("peer groups", ""), ("set aside each end", ""), ("vetoed, broken", ""), ("groups with no peer", ""))


SAME_AS_BEST = "same as best (within 2 SE)"         # a marginal's value no further from the best than its noise


def separated(quantities) -> str:
    """What a marginal with no matched peer group says of its quantity: the others it cannot be told from."""
    return f"cannot be separated from {', '.join(quantities) or 'the points it holds'}"


#: What a choice's source says, the record's first line.
SOURCES = ("Where each choice below comes from: (default) Heimdall's own default · (registry) the metric's definition · "
           "([ranking]) your [ranking] table · (set <name>) a set's own [ranking] · (figure) a figure's own weight · "
           "(--<flag>) a flag given to the command · (table) worked out from these rows.")


@dataclass(frozen=True)
class Method:
    """What a ranking applied, stage by stage, each choice with its source: what the presenters render, never restate."""
    gates: tuple = ()
    metrics: tuple = ()
    cost: tuple = ()
    category: tuple = ()
    page_loss: tuple = ()
    pages: tuple = ()
    order: tuple = ()
    marginals: tuple = ()
    optin: tuple = ()
    analyses: tuple = ()                              # each analysis computed, or left out and why (stats/analyses)
    views: tuple = ()                                 # each view drawn, or left out and why (stats/views)
    STAGES: ClassVar[tuple] = ("gates", "metrics", "cost", "category", "page_loss", "pages", "order", "marginals", "optin",
                               "analyses", "views")
    TITLES: ClassVar[dict] = {"gates": "Gates", "metrics": "Metrics", "cost": "Cost", "category": "Category",
                              "page_loss": "Page loss", "pages": "Pages", "order": "Order", "marginals": "Marginals",
                              "optin": "Opt-in aggregators and views", "analyses": "Analyses", "views": "Views"}

    def as_dict(self) -> dict:
        return {stage: [{"name": c.name, "value": c.value, "source": c.source, "note": c.note}
                        | ({"formula": c.formula, "formula_text": c.formula_text} if c.formula else {})
                        | ({"lead": c.lead} if c.lead else {})
                        for c in getattr(self, stage)]
                for stage in self.STAGES if stage != "views" or self.views}     # a plot page's record has none

    @staticmethod
    def line(c: Choice) -> str:
        """A choice's sentence: "<lead> (<source>). <note>", or "<name>: <value> (<source>). <note>" without a lead."""
        return f"{c.lead or f'{c.name}: {said(c.value)}'} ({c.source})." + (f" {c.note}" if c.note else "")

    def lines(self, *stages) -> list[str]:
        """A sentence a choice (`line`); every stage when none is named."""
        return [self.line(c) for stage in (stages or self.STAGES) for c in getattr(self, stage)]

    def _of(self, stage: str, keep=lambda c: True) -> list[str]:
        return [line for c in getattr(self, stage) if keep(c) for line in Method(**{stage: (c,)}).lines(stage)]

    def made_by(self, kind: str, metrics=(), quantity: str = "") -> list[str]:
        """The sentences under a table, the choices that shaped its numbers, by its kind: "leaderboard"; "values" (the metric
        values of `metrics`); "category" (a category's ranking, its `metrics`); "detail" (a metric's own tables); "marginal"
        (`quantity`'s); "key_metrics" (the key metrics under `quantity`'s marginal, its `metrics`); "baseline";
        "head_to_head"; "key" (the reading key: the cost, the gates, the order)."""
        def of_metrics(c):
            return c.name == "values shown" or any(c.name == n or c.name.endswith(f" of {n}") for n in metrics)

        def not_vetoed(c):
            return not c.name.startswith("vetoed ")

        def over_pages(c):
            return c.name == "over_pages"
        parts = {"leaderboard": [("gates", not_vetoed), ("cost",), ("category",), ("page_loss",), ("pages",), ("order",)],
                 "values": [("metrics", of_metrics)],
                 "category": [("metrics", of_metrics), ("category",), ("pages",)],
                 "detail": [("metrics", of_metrics), ("optin", lambda c: c.name == "detail")],
                 "marginal": [("marginals", lambda c: c.name != "key metrics"
                               and (not c.name.startswith("strata of ") or c.name == f"strata of {quantity}"))],
                 "key_metrics": [("metrics", of_metrics), ("marginals", lambda c: c.name == "key metrics")],
                 "baseline": [("optin", lambda c: c.name == "baseline"), ("pages", over_pages)],
                 "head_to_head": [("optin", lambda c: c.name == "head_to_head")],
                 "key": [("cost",), ("gates", not_vetoed), ("order",)]}[kind]
        return [line for stage, *keep in parts for line in self._of(stage, *keep)]


COST_NOTES = {
    "thresholds": "Each metric has two thresholds fixed in advance, good and bad (listed under Metrics). First its value m is "
                  "turned into q, a number that is larger when worse: m itself for Lower the Better, −m for Higher the Better, "
                  "|log₁₀ m| for Target One, |m| for Target Zero (on a log-scale metric, log₁₀ m in place of m). A value at good "
                  "or better costs 0; at bad it costs 1; past bad the cost keeps growing, but more slowly: three times the "
                  "distance from good to bad costs 2. The thresholds are the metric's own, so a curve's cost does not depend on "
                  "the other curves on its page",
    "median": "each metric's oriented value over the median of the page's curves: pool-dependent, and not compressed",
    "mad": "each metric's distance to the page's median in units of their spread, through a softplus: pool-dependent, and not compressed",
    "minmax": "each metric 0 for the page's best curve, 1 for its worst: pool-dependent, and not compressed",
    "surprisal": "−ln of the probability a true curve reads as badly, under the metric's null: of the curve alone, not compressed",
}


COST_FORMULAS = {
    "thresholds": (r"z = \max\left(0,\ \frac{q - q_{\mathrm{good}}}{q_{\mathrm{bad}} - q_{\mathrm{good}}}\right), \qquad c = \log_2(1 + z)",
                   "z = max(0, (q − q_good) / (q_bad − q_good)) ; c = log₂(1 + z)"),
}


CATEGORY_FORMULA = (r"C = \sqrt{\frac{\sum_i w_i\, c_i^2}{\sum_i w_i}}", "C = √( Σ wᵢ cᵢ² / Σ wᵢ )")            # costs()


PAGE_FORMULA = (r"L_{\mathrm{page}} = \sqrt{\frac{1}{K} \sum_{k=1}^{K} C_k^2}",                            # costs()
                "L_page = √( mean of C² over its K categories )")


POINT_FORMULA = (r"L = \sqrt{\frac{\sum w_{\mathrm{page}}\, L_{\mathrm{page}}^2}{\sum w_{\mathrm{page}}}}",    # rank(): rms
                 "L = √( Σ w_page L_page² / Σ w_page )")




OPTIN_NOTES = {
    "aggregate": "how a point's pages become its loss; rms is the Grand Ranking, the others are opt-in and say what they cost",
    "dominated": "a column marking a point another beats on every category (Pareto); it moves no rank",
    "weights_by": "equal: the metric weights as given; critic: learned from the metrics' correlations, so pool-dependent",
    "baseline": "the point every loss is also shown against; it moves no rank",
    "head_to_head": "the pages the summary plays as matches; it moves no rank",
    "detail": "each metric's ranking, page cells against curves and object table, after its category; it moves no rank",
}


def _why_not(name: str) -> str:
    m = metrics.REGISTRY[name]
    if m.polarity == "descriptor":
        return "a descriptor: it describes a curve and has no better or worse"
    if m.gate is not None and not m.thresholds:
        return "a gate only"
    if m.shown:
        return "shown, not scored unless [ranking].metrics names it"
    return "not named in [ranking].metrics"


def pages_stage(rows: list[dict], obs: list[Obs], st: Settings, page_weights: dict | None) -> tuple:
    """The record's Pages stage: the mean over pages, each page whose weight is not 1 by default with its source, and the
    pages left out and why."""
    rms = st.over_objects == "rms"
    key = "over_pages" if st.read_as.get("over_pages") else "over_objects"      # the name given (X6: said by the stage)
    stage = [Choice("over_pages", st.over_objects, st.source("over_objects"),
                    ("The rms of its pages' losses" if rms else f"Its pages' losses averaged by {key} = {st.over_objects}")
                    + ", each page weighted (1 by default). This is the number the leaderboard ranks.",
                    *(POINT_FORMULA if rms else ("", "")), lead="Loss of a point" + ("" if rms else f": {st.over_objects}"))]
    if st.read_as.get("over_pages"):
        stage.append(Choice("over_pages read as over_objects", "over_objects", st.source("over_pages"),
                            "A bridge (round 42): the name before the chain; round 44 refuses it and its script rewrites it."))
    if st.objects_by != "equal":
        stage.append(Choice("objects_by", st.objects_by, st.source("objects_by"),
                            "Each page's weight is divided by its summed |ρ| (Spearman, over points) with the other pages' "
                            "losses: a page that says what the others say counts less. Times the weights below."))
    seen, plain = set(), 0
    for o in obs:
        if o.page in seen:
            continue
        seen.add(o.page)
        weight, source, note = weight_of(o.object, o.page, st, page_weights)
        if source == "default":
            plain += 1
        else:
            stage.append(Choice(f"page {o.page}", weight, source, note))
    if plain:
        stage.append(Choice("every other page", 1.0, "default", f"{plain} page(s): no figure weight and no glob of [ranking].weights"))
    every = {r["page"] for r in rows}
    if len(every - seen):
        stage.append(Choice("pages left out", len(every - seen), "table",
                            "against their first curve while other pages are against data: only pages against data are ranked"))
    empty = {o.page for o in obs} - {o.page for o in obs if o.loss == o.loss}
    if empty:
        stage.append(Choice("pages without a cost", len(empty), "table", "no metric on has a number there"))
    return tuple(stage)


def _unequal(result: "Ranking", st: Settings) -> tuple:
    """The chain's first mean, its weights not at 1 first (A7): each metric's, as given times CRITIC's when learned."""
    used = {n: result.weights.get(n, w) for n, w in st.metrics.items()}
    off = [f"{n} {w:.3g}" for n, w in used.items() if w != 1.0]
    if not off:
        return ()
    return (Choice("metric weights not at 1", off, st.source("metrics") if st.weights_by == "equal" else st.source("weights_by"),
                   f"every other metric 1 ({len(used) - len(off)} of {len(used)})"),)


def stages(result: "Ranking", rows: list[dict], obs: list[Obs]) -> dict:
    """The record's Metrics, Cost, Category, Page loss and Opt-in stages."""
    st = result.settings
    columns = {k for r in rows for k in r if k in metrics.REGISTRY}
    stage = []
    for name, weight in st.metrics.items():
        m = metrics.REGISTRY[name]
        if name not in columns:
            stage.append(Choice(name, "not in this table", "table", "its column is missing: it is skipped, not scored as zero"))
            continue
        stage.append(Choice(name, f"{metrics.shown_name(m)}, {m.scale} scale", "registry", f"category {m.category}"))
        good_bad = st.thresholds_of(name)
        if good_bad is not None:
            mine = name in st.thresholds
            stage.append(Choice(f"thresholds of {name}", list(good_bad), st.source("thresholds") if mine else "registry",
                                "" if mine else m.why))
        stage.append(Choice(f"weight of {name}", result.weights.get(name, weight), st.source("metrics") if st.weights_by == "equal"
                            else st.source("weights_by"), "" if st.weights_by == "equal" else f"given {weight:g}, times CRITIC's"))
    stage.append(Choice("values shown", "median over a point's pages", "default",
                        "Beside each point's loss, each scored, default and shown metric's median over its pages. They explain the "
                        "loss; they are not part of it.", lead="Metric values"))
    gates = set(st.gate_ids())
    for name in sorted(columns - set(st.metrics) - gates, key=list(metrics.REGISTRY).index):
        stage.append(Choice(name, "computed, not scored", "registry", _why_not(name)))
    if st.debias:
        stage.append(Choice("debias", True, st.source("debias"),
                            "Beside each value shown, the value less its null (χ²/ndf 1, a pull 0); never in a cost: the "
                            "thresholds already absorb the null."))
    cost = (Choice("cost", st.cost, st.source("cost"), COST_NOTES[st.cost] + ".", *(COST_FORMULAS.get(st.cost) or ("", "")),
                   lead="Cost of a metric" + ("" if st.cost == "thresholds" else f": {st.cost}")),)
    used: dict = {}
    for name in st.metrics:
        if name in columns:
            used.setdefault(metrics.REGISTRY[name].category, []).append(name)
    category = (Choice("mean in a category", st.over_metrics, st.source("over_metrics"),
                       ("The root mean square (rms) of its metrics' costs, each metric weighted as [ranking].metrics gives it (1 by "
                        "default). The rms lets one bad metric show rather than be averaged away.") if st.over_metrics == "rms" else
                       f"Its metrics' costs averaged by over_metrics = {st.over_metrics}, each metric weighted as "
                       "[ranking].metrics gives it (1 by default).", *(CATEGORY_FORMULA if st.over_metrics == "rms" else ("", "")),
                       lead="Cost of a category"),
                *_unequal(result, st),
                *(Choice(f"category {key}", names, "registry") for key, names in used.items()))
    had = list(dict.fromkeys(k for o in obs for k in o.categories))
    plain = st.over_categories == "rms" and not st.category_weights
    page_loss = (Choice("mean over categories", st.over_categories, st.source("over_categories"),
                        ("The rms of its categories' costs, each category counting once: a category of four metrics weighs as much "
                         "as a category of one.") if plain else
                        f"Its categories' costs averaged by over_categories = {st.over_categories}, each category weighted "
                        "(1 by default), whatever its number of metrics.", *(PAGE_FORMULA if plain else ("", "")),
                        lead="Loss of a page"),
                 *(Choice(f"weight of category {k}", w, st.source("category_weights")) for k, w in st.category_weights.items()
                   if w != 1.0),
                 Choice("categories with a cost", had, "table"))
    optin = []
    for key in ("aggregate", "dominated", "weights_by", "baseline", "head_to_head", "detail"):
        value = getattr(st, key)
        note = OPTIN_NOTES[key]
        if key == "aggregate" and value != "rms":
            note = next((n for n in result.notes if n.startswith(value)), note)
        if key == "weights_by" and value == "critic":
            note += ": " + ", ".join(f"{n} {w:.3g}" for n, w in result.weights.items())
        optin.append(Choice(key, value if value is not None else "none", st.source(key), note))
    return {"metrics": tuple(stage), "cost": cost, "category": category, "page_loss": page_loss, "optin": tuple(optin)}
