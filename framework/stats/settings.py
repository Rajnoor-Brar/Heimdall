"""The ranking's settings (round 42 P4.4, S-12): a merged `[ranking]` read and checked, each key's source kept ("default",
"[ranking]", "set <name>", "--<flag>"); `overlaid` lays a set's own over the errand's. The chain's keys (stats/chain.py)
are checked here with the rest. No ranking: stats/ranking.py ranks with these."""

from __future__ import annotations

from dataclasses import dataclass, field


from runner.errors import HeimdallError, did_you_mean

from . import means, metrics, presets

#: The chain's keys of [ranking] (round 42, stats/chain.py), checked with the rest.
CHAIN_KEYS = ("over_metrics", "over_categories", "over_objects", "category_weights", "priors", "stratum_weights",
              "objects_by", "debias")
OBJECTS_BY = ("equal", "decorrelated")
STRATUM_WEIGHTS = ("peer", "points")

COSTS = ("thresholds", "median", "mad", "minmax", "surprisal")


AGGREGATE = ("rms", "fisher", "topsis", "promethee", "cct", "tippett")
#: The aggregators that combine p-values (round 50 P4.3, V594): over the metrics with a null alone.
P_AGGREGATES = ("cct", "tippett")
#: The metrics with a null distribution (stats.aggregate.null_p): what surprisal and the p-value aggregators read.
NULLS = ("chi2_ndf", "chi2_sigma", "tail_excess_sigma")


CRITIC_MIN = 15          # observations CRITIC needs for a correlation matrix worth weighting by


P_FLOOR = 1e-300


BOOTSTRAP_MIN = 20       # resamples below which a rank interval is noise


@dataclass(frozen=True, kw_only=True)
class Settings:
    metrics: dict = field(default_factory=dict)        # id → weight
    cost: str = "thresholds"                           # one of COSTS: how a metric's value becomes a cost
    thresholds: dict = field(default_factory=dict)     # id → (good, bad) over the registry's
    weights: dict = field(default_factory=dict)        # object glob → page weight
    weights_by: str = "equal"
    over_metrics: str = "rms"                          # the chain (round 42, stats/chain.py): within a category
    over_categories: str = "rms"                       # over an observable's categories
    over_objects: str = "rms"                          # over a point's observables (`over_pages`, read as it)
    category_weights: dict = field(default_factory=dict)   # category → weight in over_categories
    priors: dict = field(default_factory=dict)         # quantity → {tag: weight}: where points are averaged (marginals)
    stratum_weights: str = "peer"                      # a marginal's peer groups: each once ("peer") or by its points
    objects_by: str = "equal"                          # "decorrelated": an observable ÷ its summed |ρ| with the others
    debias: bool = False                               # each metric value less its null beside it: shown, never a cost
    veto_loss: float | None = None                     # a page whose loss is above it fails, as a gate's does
    gates: object = False                              # False (none: a bad page costs), True (every gate metric), or ids
    aggregate: str = "rms"
    dominated: bool = False
    trim: float = 0.2                                  # α of a marginal's trimmed means
    trim_min: int = 5                                  # fewer values than this, and a trimmed mean trims nothing
    bootstrap: int = 200                               # robustness' resamples of the observables (round 44)
    by: tuple = ()
    baseline: object = None
    head_to_head: str | None = None                    # "<cell>/<object>" or "all": the pages the summary plays as matches
    detail: bool = False                               # the summary's per-metric sections, after their category's
    sources: dict = field(default_factory=dict)        # key → "default", "[ranking]", "set <name>" or "--<flag>"
    read_as: dict = field(default_factory=dict)        # old name → the key it was read as (X6), said once in the record

    @property
    def over_pages(self) -> str:
        """`over_objects` by its name before round 42 (X6)."""
        return self.over_objects

    def thresholds_of(self, name: str):
        return self.thresholds.get(name) or metrics.REGISTRY[name].thresholds

    def gate_ids(self) -> tuple:
        """The gate metrics in use: every metric with a gate level, none, or those named."""
        if self.gates is True:
            return tuple(n for n, m in metrics.REGISTRY.items() if m.gate is not None)
        return tuple(self.gates or ())

    def source(self, key: str) -> str:
        return self.sources.get(key, "default")


#: The keys of [ranking], in Settings' order: what a source is kept for.
KEYS = ("metrics", "cost", "thresholds", "weights", "weights_by", "over_pages", "veto_loss", "gates", "aggregate", "dominated",
        "trim", "trim_min", "bootstrap", "by", "baseline", "head_to_head", "detail", *CHAIN_KEYS)


def overlaid(table: dict | None = None, over: dict | None = None) -> dict:
    """A set's `ranking` laid over the errand's `[ranking]`, as a plain dict a statistics.json can hold."""
    return {**(table or {}), **(over or {})}


def settings_of(table: dict | None = None, flags: dict | None = None, sources: dict | None = None) -> Settings:
    """Settings from a merged `[ranking]` table (a sidecar's, or `overlaid(errand's, set's)`) with a command's `flags` over it;
    names are checked here too (a set's are not at parse). A key's source: "--<flag>" when a flag set it, else `sources[key]`
    when given (a sidecar's record), else "[ranking]" when the table has it, else "default"."""
    table, flags = dict(table or {}), dict(flags or {})
    merged = {**table, **flags}
    where = {key: ("--" + key.replace("_", "-") if key in flags else (sources or {}).get(key)
                   or ("[ranking]" if key in table else "default")) for key in KEYS}
    given = merged.get("metrics")
    if given is None:
        weights = {n: 1.0 for n in presets.ranking_metrics()}
    elif isinstance(given, dict):
        weights = {n: float(w) for n, w in given.items()}
    else:
        weights = {n: 1.0 for n in given}
    for name in weights:
        if name not in metrics.REGISTRY:
            raise HeimdallError(f"no metric '{name}'", hint=did_you_mean(name, metrics.REGISTRY) or "heimdall utils explain ranking")
    if not weights or sum(weights.values()) <= 0:
        raise HeimdallError("[ranking].metrics weighs no metric", hint="name at least one metric with a weight above zero")
    for key, choices in (("cost", COSTS), ("aggregate", AGGREGATE), ("weights_by", ("equal", "critic"))):
        if merged.get(key, choices[0]) not in choices:
            raise HeimdallError(f"[ranking].{key} is one of {', '.join(choices)}", hint=f"got {merged[key]!r}")
    refuse_nulls(merged.get("aggregate", "rms"), weights, "[ranking].aggregate")
    aliased = "over_pages" in merged and "over_objects" not in merged
    if aliased:                                                       # X6: today's name, the chain's last step
        merged["over_objects"] = merged["over_pages"]
        where["over_objects"] = where["over_pages"]
    for key in ("over_metrics", "over_categories", "over_objects"):
        mean = merged.get(key, "rms")
        if mean not in means.MEANS_BY_NAME:
            raise HeimdallError(f"no mean '{mean}'", where=f"[ranking].{key}",
                                hint=did_you_mean(mean, means.MEANS_BY_NAME) or "heimdall utils explain ranking")
    category_weights = merged.get("category_weights") or {}
    if not isinstance(category_weights, dict) or not all(k in metrics.CATEGORIES for k in category_weights) or not all(
            isinstance(w, (int, float)) and not isinstance(w, bool) and w >= 0 for w in category_weights.values()):
        bad = next((k for k in category_weights if k not in metrics.CATEGORIES), None) if isinstance(category_weights, dict) else None
        raise HeimdallError("[ranking].category_weights is a table category → weight (≥ 0)", where="[ranking].category_weights",
                            hint=(did_you_mean(bad, list(metrics.CATEGORIES)) if bad else None)
                            or f"categories: {', '.join(metrics.CATEGORIES)}")
    priors = merged.get("priors") or {}
    if not isinstance(priors, dict) or not all(isinstance(v, dict) and all(
            isinstance(w, (int, float)) and not isinstance(w, bool) and w >= 0 for w in v.values()) for v in priors.values()):
        raise HeimdallError("[ranking].priors is a table quantity → { tag = weight (≥ 0) }", where="[ranking].priors",
                            hint='priors = { pdf = { NNPDF23lo = 2 } }')
    for key, choices in (("stratum_weights", STRATUM_WEIGHTS), ("objects_by", OBJECTS_BY)):
        if merged.get(key, choices[0]) not in choices:
            raise HeimdallError(f"[ranking].{key} is one of {', '.join(choices)}", where=f"[ranking].{key}",
                                hint=f"got {merged[key]!r}")
    if not isinstance(merged.get("debias", False), bool):
        raise HeimdallError("[ranking].debias is true or false", where="[ranking].debias")
    thresholds = {}
    for name, pair in (merged.get("thresholds") or {}).items():
        if name not in metrics.REGISTRY:
            raise HeimdallError(f"no metric '{name}'", hint=did_you_mean(name, metrics.REGISTRY) or "heimdall utils explain ranking")
        thresholds[name] = (float(pair[0]), float(pair[1]))
    base = merged.get("baseline")
    if base is not None and not isinstance(base, (str, dict)):
        raise HeimdallError("[ranking].baseline is a point's name or a filter { quantity = \"value\" }", hint=f"got {base!r}")
    by = merged.get("by") or ()
    trim = merged.get("trim", 0.2)
    if isinstance(trim, bool) or not isinstance(trim, (int, float)) or not 0 <= trim < 0.5:
        raise HeimdallError("[ranking].trim is 0 or more and under 0.5", hint=f"got {trim!r}; 0.2 trims a fifth off each end")
    trim_min = merged.get("trim_min", 5)
    if isinstance(trim_min, bool) or not isinstance(trim_min, int) or trim_min < 0:
        raise HeimdallError("[ranking].trim_min is a whole number, 0 or more",
                            hint=f"got {trim_min!r}; 5 trims nothing below five values, 0 trims from three")
    bootstrap = merged.get("bootstrap", 200)
    if isinstance(bootstrap, bool) or not isinstance(bootstrap, int) or bootstrap < BOOTSTRAP_MIN:
        raise HeimdallError(f"[ranking].bootstrap is a whole number, {BOOTSTRAP_MIN} or more",
                            hint=f"got {bootstrap!r}; 200 by default")
    return Settings(trim=float(trim), trim_min=trim_min, bootstrap=bootstrap, metrics=weights, cost=merged.get("cost", "thresholds"), thresholds=thresholds,
                    weights=dict(merged.get("weights") or {}), weights_by=merged.get("weights_by", "equal"),
                    over_metrics=merged.get("over_metrics", "rms"), over_categories=merged.get("over_categories", "rms"),
                    over_objects=merged.get("over_objects", "rms"),
                    category_weights={k: float(w) for k, w in category_weights.items()},
                    priors={q: {str(t): float(w) for t, w in v.items()} for q, v in priors.items()},
                    stratum_weights=merged.get("stratum_weights", "peer"), objects_by=merged.get("objects_by", "equal"),
                    debias=bool(merged.get("debias", False)),
                    veto_loss=merged.get("veto_loss"), gates=gates_of(merged.get("gates", False)),
                    aggregate=merged.get("aggregate", "rms"), dominated=bool(merged.get("dominated", False)),
                    by=(by,) if isinstance(by, str) else tuple(by), baseline=merged.get("baseline"),
                    head_to_head=merged.get("head_to_head"), detail=bool(merged.get("detail", False)), sources=where,
                    read_as={"over_pages": "over_objects"} if aliased else {})


def refuse_nulls(aggregate: str, names, where: str) -> None:
    """A p-value aggregator (P_AGGREGATES) over a metric with no null refused, naming those that have one (V594)."""
    lacking = [n for n in names if n not in NULLS]
    if aggregate in P_AGGREGATES and lacking:
        raise HeimdallError(f"aggregate = \"{aggregate}\" combines p-values, and {', '.join(lacking)} "
                            f"{'has' if len(lacking) == 1 else 'have'} no null distribution", where=where,
                            hint=f"[ranking].metrics of those with one: {', '.join(NULLS)}")


def gates_of(given) -> object:
    """`[ranking].gates`: true (every gate metric), false, or a list of gate metric ids, checked."""
    if isinstance(given, bool):
        return given
    if isinstance(given, str):
        given = [given]
    if not isinstance(given, (list, tuple)):
        raise HeimdallError("[ranking].gates is true, false or a list of gate metrics", hint=f"got {given!r}")
    gates = [n for n, m in metrics.REGISTRY.items() if m.gate is not None]
    out = []
    for name in given:
        name = str(name)
        if name not in gates:
            raise HeimdallError(f"'{name}' is not a gate metric", hint="gates: " + ", ".join(gates))
        out.append(name)
    return tuple(out)
