"""The checks of an errand file's tables beyond their shape (rank 1): `[heimdall]`, `[slurm]`, `[stats]`,
`[ranking]`, `[report]`, `[plot]` and its figures. Every error names the file and the key (`where`) and says what to
do (`hint`).
"""

from __future__ import annotations

import re
from pathlib import Path

from . import plugins, schema
from .config_imports import _assignment_of, _import_path, _toml
from .config_model import PRESET
from .errors import HeimdallError, did_you_mean
from .paths import heimdall_root
from .sweep_sets import check_curve_style, set_entries


#: The page texts of [plot]'s tree (a figure's too), by path: LaTeX, never TLatex (V79).
TEXT_KEYS = ("labels", "legend.header", "axes.x.label", "axes.y.label", "data.legend")


def check_meta(meta: dict, where: str) -> None:
    """[config.meta] (V97): free keys for people; `versions` names packages of env/stack.toml, each
    with the version (a string) the file was run with. A misspelt package is refused, or its warning
    would never come; a version that differs is only a warning (tools_packages.meta_notes), never a refusal."""
    versions = meta.get("versions", {})
    if not isinstance(versions, dict):
        raise HeimdallError("[config.meta].versions is a table: package = \"version\"", where=f"{where}.versions",
                       hint='versions = { pythia8 = "8.317", rivet = "4.1.3" }')
    known = list(plugins.load(heimdall_root() / "env" / "stack.py", "stack").entries())
    for name, version in versions.items():
        if name not in known:
            raise HeimdallError(f"'{name}' is not a package of env/stack.toml", where=f"{where}.versions",
                           hint=did_you_mean(name, known) or f"packages: {', '.join(known)}")
        if not isinstance(version, str):
            raise HeimdallError(f"{name}'s version is a string (\"8.317\"), so its digits stay as written", where=f"{where}.versions.{name}")


def no_tlatex(value, where: str) -> None:
    """V79 (B5): a label is LaTeX. One written in TLatex is refused, with the LaTeX
    for it (labels.natural)."""
    from .labels import is_tlatex, natural
    for text in value if isinstance(value, list) else [value]:
        if isinstance(text, str) and is_tlatex(text):
            raise HeimdallError(f"'{text}' is TLatex; labels are LaTeX (see V65)", where=where,
                           hint=f"write '{natural(text)}'")


def _plot_texts(table: dict, where: str) -> None:
    for key in TEXT_KEYS:
        if schema.has_path(table, key):
            no_tlatex(schema.at_path(table, key), f"{where}.{key}")
    for slot, text in table.get("titles", {}).items() if isinstance(table.get("titles"), dict) else ():
        no_tlatex(text, f"{where}.titles.{slot}")
    for name, sub in table.get("figures", {}).items() if isinstance(table.get("figures"), dict) else ():
        if isinstance(sub, dict):
            _plot_texts(sub, f"{where}.figures.{name}")


def figure_tables(plot: dict) -> dict[str, tuple[dict, str]]:
    """The declared figures, key → (its table, where it was written)."""
    return {key: (table, f"[plot.figures.{key}]") for key, table in plot.get("figures", {}).items()}


#: The keys a [slurm.pre] or [slurm.finish] table may set: a job's resources (doc:scale; run.toml's [tree.slurm]).
CLUSTER_JOB_KEYS = tuple(schema.tree("slurm")[("pre",)]["only"])


def check_cluster(values, where: str) -> None:
    """[slurm] (V114; once [cluster]) alone, as a work dir's heimdall.toml or the machine's holds it: walked as an
    errand file's (its pre and finish tables the resource keys only), then its rules. `scheduler` is gone (D11)."""
    if isinstance(values, dict) and "scheduler" in values:
        raise HeimdallError("[slurm] scheduler is gone: [slurm] is Slurm's table, and another scheduler would have a "
                            "table of its own", where=f"{where} scheduler", hint="leave scheduler out")
    schema.walk(values, "slurm", where)
    _cluster_rules(values, where)


def _cluster_rules(values: dict, where: str) -> None:
    _one_line(values, where)


def _one_line(value, where: str) -> None:
    """Every [slurm] string is one line of a job script (an #SBATCH option, a setup line): a newline or another
    control character (a tab aside) would add a line of its own (V194)."""
    if isinstance(value, str) and any((ord(ch) < 32 and ch != "\t") or ord(ch) == 127 for ch in value):
        raise HeimdallError(f"{where} holds a control character (a newline?): each value is one line of the job script",
                       where=where, hint="split it into a list's entries, one line each")
    if isinstance(value, list):
        for i, item in enumerate(value):
            _one_line(item, f"{where}[{i}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            _one_line(item, f"{where}.{key}")


#: A typeset document's densities (framework/schema/documents.toml's [density]; report.toml's [report].density).
DENSITIES = ("compact", "dense", "normal", "roomy", "spacious")


def stats_rules(stats: dict, where: str) -> None:
    """[stats]'s rules beyond its keys: its metrics, summary and reference (a filter when a table)."""
    _check_stats_metrics(stats, where)
    if stats.get("summary"):                        # a recipe over the summary preset (round 43 P1.3): built, so checked
        from documents import build
        build.build("summary", stats["summary"], where=f"{where}.summary")
    if isinstance(stats.get("reference"), dict):
        from .sweep_sets import _filter_shape
        _filter_shape(stats["reference"], f"{where}.reference")


# ── a report's recipe ([report]) ─────────────────────────────────────────────────────────

def ranking_rules(ranking: dict, where: str, *, whole: bool = True) -> None:
    """[ranking]'s metric, mean and threshold names against the registries."""
    from stats import means, metrics            # numpy loads here, only when a file has a [ranking]
    known = list(metrics.REGISTRY)

    def metric_name(name, at):
        if name not in metrics.REGISTRY:
            raise HeimdallError(f"no metric '{name}'", where=at, hint=did_you_mean(name, known) or "metrics: heimdall utils explain ranking")

    given = ranking.get("metrics")
    for name in (given if isinstance(given, list) else (given or {})):
        metric_name(name, f"{where}.metrics")
    if isinstance(given, dict):
        for name, weight in given.items():
            if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
                raise HeimdallError(f"the weight of '{name}' is a number of zero or more", where=f"{where}.metrics.{name}", hint=f"got {weight!r}")
    for name, pair in (ranking.get("thresholds") or {}).items():
        metric_name(name, f"{where}.thresholds")
        if (not isinstance(pair, list) or len(pair) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in pair)
                or pair[0] == pair[1]):
            raise HeimdallError(f"thresholds of '{name}' are [good, bad], two different numbers", where=f"{where}.thresholds.{name}", hint=f"got {pair!r}")
        m = metrics.REGISTRY[name]
        if m.polarity != "descriptor" and not m._edge(pair[0]) < m._edge(pair[1]):   # NaN edges (a log scale at 0 or below) too
            raise HeimdallError(f"thresholds of '{name}' are reversed: good is past bad for {metrics.shown_name(m)}",
                                where=f"{where}.thresholds.{name}", hint=f"got {pair!r}; [good, bad] is {[pair[1], pair[0]]!r}?")
    for glob, weight in (ranking.get("weights") or {}).items():
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight < 0:
            raise HeimdallError(f"the weight of '{glob}' is a number of zero or more", where=f"{where}.weights.{glob}", hint=f"got {weight!r}")
    from stats.settings import refuse_over_pages
    refuse_over_pages(ranking, where)
    for key in ("over_metrics", "over_categories", "over_objects"):      # the chain's means (round 42)
        mean = ranking.get(key)
        if mean is not None and mean not in means.MEANS_BY_NAME:
            raise HeimdallError(f"no mean '{mean}'", where=f"{where}.{key}",
                                hint=did_you_mean(mean, means.MEANS_BY_NAME) or "means: heimdall utils explain ranking")
    trim = ranking.get("trim")
    if isinstance(trim, (int, float)) and not isinstance(trim, bool) and trim >= 0.5:
        raise HeimdallError("[ranking].trim is under 0.5", where=f"{where}.trim", hint=f"got {trim!r}; 0.2 trims a fifth off each end")
    if given is not None:                       # cct and tippett over metrics with a null (V594); a set's own metrics at measure
        from stats.settings import refuse_nulls
        refuse_nulls(ranking.get("aggregate", "rms"), list(given), f"{where}.aggregate")
    gates = [n for n, m in metrics.REGISTRY.items() if m.gate is not None]
    for name in ranking.get("gates") if isinstance(ranking.get("gates"), list) else ():
        if name not in gates:
            raise HeimdallError(f"'{name}' is not a gate metric", where=f"{where}.gates", hint="gates: " + ", ".join(gates))


def _check_stats_metrics(stats: dict, where: str) -> None:
    names = stats.get("metrics")
    if names:
        from stats import metrics
        for name in names:
            if name not in metrics.REGISTRY:
                raise HeimdallError(f"no metric '{name}'", where=f"{where}.metrics", hint=did_you_mean(name, metrics.REGISTRY) or "metrics: heimdall utils explain ranking")


#: What a report's section shows: exactly one of these (framework/schema/report.toml).
REPORT_ITEMS = ("pages", "compare", "stats", "include", "bars", "files", "tools")


#: The statistics summary's sections (bars.summary_model): the leaderboard, a category (`category:<name>`), a metric (`<metric>`,
#: or `<metric>:<part>`) and the head to head.
SUMMARY = ("leaderboard", "marginals", "baseline", "head-to-head")


PARTS = ("ranking", "crossed", "table")


def check_stats_key(key: str, at: str) -> None:
    """One entry of a section's `stats`: `leaderboard`, `head-to-head`, `category:<name>`, a metric with an optional
    part, or a view's id (`strata`, `duet`: its figures, round 50 P2.2)."""
    from stats import metrics
    statistic, _, part = key.partition(":")
    if statistic == "area":
        raise HeimdallError("stats: 'area' is no longer a summary table", where=f"{at}.stats",
                            hint="its metric is the area column of statistics.csv")
    if statistic == "category":
        if part not in metrics.CATEGORIES:
            raise HeimdallError(f"stats: no category '{part}'", where=f"{at}.stats",
                                hint=did_you_mean(part, metrics.CATEGORIES) or f"the categories: {', '.join(metrics.CATEGORIES)}")
        return
    if statistic in SUMMARY:
        if part:
            raise HeimdallError(f"stats: '{statistic}' has no parts", where=f"{at}.stats")
        return
    if statistic in metrics.REGISTRY:
        if part and part not in PARTS:
            raise HeimdallError(f"stats: no part '{part}' of {statistic}", where=f"{at}.stats",
                                hint=f"its parts: {', '.join(f'{statistic}:{p}' for p in PARTS)}")
        return
    if statistic in view_ids():                           # a view of the stat set (round 50 P2.2, R42 F12)
        if part:
            raise HeimdallError(f"stats: the view '{statistic}' has no parts", where=f"{at}.stats")
        return
    raise HeimdallError(f"stats: no section or view {key!r}", where=f"{at}.stats",
                        hint=did_you_mean(statistic, [*SUMMARY, *metrics.REGISTRY, *view_ids()])
                        or f"the sections: {', '.join(SUMMARY)}, category:<name>, <metric>; the views: {', '.join(view_ids())}")


def view_ids() -> tuple[str, ...]:
    """The views' ids a report's section may name in `stats` (schema/views.toml's catalogue)."""
    from stats import views
    return tuple(views.catalogue())


#: An errand file's [report] says neither: each folder is its own report's source, built where results/ has it (V209).
NOT_IN_A_RUN = ("from", "output")


#: A report section's keys renamed (round 50 P5, R42 Q1): the old one refused, naming its successor, before the schema
#: would call it unknown.
RENAMED = {"cells": "batches"}


#: [report]'s look keys before round 57 (V600): each refused, naming its key under [report.layout], before the schema
#: would call it unknown. forge/rewrites/stats_forms.py rewrites them.
REPORT_LAYOUT = {"font": "font", "size": "size", "accent": "accent", "density": "density", "columns": "figure_columns",
                 "contents": "contents_depth"}


def check_report(table, where: str, run_toml: bool = False) -> None:
    """[report], a report's recipe (V209): every key against schema/report.toml, each [[report.section]]
    titled and showing one item, its stats keys known and its plot keys checked as [plot]'s. An errand file's
    names neither from nor output: each of its folders is its report's source, and is built where it is."""
    for number, section in enumerate(table.get("section", []) if isinstance(table, dict) else (), 1):
        for old in (k for k in RENAMED if isinstance(section, dict) and k in section):
            raise HeimdallError(f"a section's {old} is {RENAMED[old]} (round 50): a set's page folders are its batches",
                                where=f"{where} section {number}.{old}", hint=f"{RENAMED[old]} = {section[old]!r}")
    for old in (k for k in REPORT_LAYOUT if isinstance(table, dict) and k in table):
        new = REPORT_LAYOUT[old]
        value = (2 if table[old] else 0) if old == "contents" else table[old]
        raise HeimdallError(f"[report] {old} is [report.layout] {new} (round 57): forge/rewrites/stats_forms.py rewrites it",
                            where=f"{where}.{old}", hint=f"[report.layout] {new} = {value!r}".replace("'", '"'))
    schema.walk(table, "report", where)
    _report_layout(table.get("layout", {}) if isinstance(table, dict) else {}, f"{where}.layout")
    _report_rules(table, where, run_toml)


def _report_layout(layout, where: str) -> None:
    """[report.layout]: its own keys (accent, figure_columns), and the documents' [layout] keys checked as a
    document's are (schema/documents.toml)."""
    from documents import build as dbuild
    if not isinstance(layout, dict):
        raise HeimdallError("[report.layout] is a table", where=where)
    if "accent" in layout and not (isinstance(layout["accent"], str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", layout["accent"])):
        raise HeimdallError(f"accent is a colour as #rrggbb, not {layout['accent']!r}", where=f"{where}.accent", hint='accent = "#2a78d6"')
    for key, least, most in (("size", 8, 12), ("figure_columns", 1, 4)):
        if key in layout and not (isinstance(layout[key], (int, float)) and least <= layout[key] <= most):
            raise HeimdallError(f"{key} is {least} to {most}, not {layout[key]!r}", where=f"{where}.{key}")
    rest = {k: v for k, v in layout.items() if k not in ("accent", "figure_columns")}
    dbuild.build("report", {"layout": rest}, where=where.rsplit(".layout", 1)[0])     # an unknown key, a bad value


def _report_rules(table: dict, where: str, run_toml: bool = False) -> None:
    for key in NOT_IN_A_RUN if run_toml else ():
        if key in table:
            raise HeimdallError(f"an errand file's [report] takes no {key}: each folder it writes is its report's source, "
                           "built into reports/ where results/ has it", where=f"{where}.{key}",
                           hint="a recipe of its own (configs/<A>/<E>.toml, [report] alone) takes from and output")
    for number, section in enumerate(table.get("section", []), 1):
        at = f"{where} section {number}"
        if "title" not in section:
            raise HeimdallError("a section needs a title", where=at)
        kinds = [k for k in REPORT_ITEMS if k in section]
        if len(kinds) != 1:
            raise HeimdallError(f"a section shows one of {', '.join(REPORT_ITEMS)}" + (f", not {' and '.join(kinds)}" if kinds else ""),
                           where=at, hint='pages = ["d01-*"], or stats = ["leaderboard"], …')
        for key in section.get("stats", []):
            check_stats_key(key, at)
        for key in section.get("include", []):
            check_include(key, f"{at}.include")
        if "plot" in section:
            if kinds[0] not in ("pages", "stats", "include", "bars"):
                raise HeimdallError(f"plot is a pages, stats or bars section's: the [plot] keys its pages or metrics are drawn with, "
                               f"not a {kinds[0]} section's", where=f"{at}.plot")
            plot_rules(section["plot"], f"{at}.plot")
        if "hide" in section and "tools" not in section:
            raise HeimdallError("hide is a tools section's: the varied lines it leaves out", where=f"{at}.hide")


def check_include(key: str, where: str) -> None:
    """A report section's `include` (round 57): a summary's section by its id, `summary.<section>`, refused naming the
    summary's sections otherwise."""
    from documents import build
    document, _, ident = key.partition(".")
    theirs = [s for p in [*build.preset("summary").get("part", []), *build.preset("summary").get("appendix", [])]
              for s in p["sections"]]
    if document != "summary" or ident not in theirs:
        near = did_you_mean(key, [f"summary.{s}" for s in theirs])
        raise HeimdallError(f"include: no summary section {key!r}", where=where,
                            hint=f"{near} " if near else "one of " + ", ".join(f"summary.{s}" for s in theirs))


def report_of(table: dict, path: Path, assignment: str, where: str, chain: tuple[Path, ...] = ()) -> tuple[dict, list[Path]]:
    """[report] with its template laid under it (V209): `template` names a recipe as [file].import names a file
    (a bare name beside the file naming it, <A>/<E> another assignment's, ./… the work dir's, heimdall:<name> a preset's
    [report]; .toml optional), whose keys this
    table's replace and whose sections come first; a template naming its own is followed, a circle refused.
    The table (without template), and the templates read."""
    named = table.get("template")
    if not named:
        return dict(table), []
    at = f"{where}.template"
    try:
        source = _import_path(named, assignment, at, path.parent)
    except HeimdallError:
        if isinstance(named, str) and named.startswith(PRESET):
            raise
        raise HeimdallError(f"no report template '{named}'", where=at,
                       hint="a bare name is beside the file naming it; <A>/<E> another assignment's; ./… the work dir's") from None
    chain = chain or (path.resolve(),)
    if source.resolve() in chain:
        raise HeimdallError("report templates go round in a circle: " + " → ".join(p.name for p in (*chain, source.resolve())), where=at)
    data = _toml(source)
    if isinstance(named, str) and named.startswith(PRESET):        # a preset is a recipe by its [report]
        data = {"report": data.get("report", {})}
    if set(data) != {"report"}:
        raise HeimdallError("a report's template is a recipe: a file with a [report] table and nothing else", where=str(source),
                       hint=f"its tables: {', '.join(data) or '(none)'}")
    check_report(data["report"], f"{source}: [report]")
    below, read = report_of(data["report"], source, _assignment_of(source, data, assignment), f"{source}: [report]",
                            (*chain, source.resolve()))
    merged = {k: v for k, v in below.items() if k != "section"}
    merged.update({k: v for k, v in table.items() if k not in ("section", "template")})
    sections = [*below.get("section", []), *table.get("section", [])]
    if sections:
        merged["section"] = sections
    return merged, [source.resolve(), *(p for p in read if p != source.resolve())]


def check_plot(plot: dict, where: str) -> None:
    """[plot] alone (a plot file's, `--with`), when the file is read (C11, V55): walked as an errand file's (every key,
    type and bound of [plot], [plot.data], [plot.across_from] and [plot.figures.<figure>]), then its rules."""
    schema.walk(plot, "plot", where)
    plot_rules(plot, where)


def plot_rules(plot: dict, where: str) -> None:
    """[plot]'s rules beyond its keys: its texts, sets, looks and each figure's class. What needs the style (base.toml),
    the objects is plot_checks.validate's and plot.pages'."""
    _plot_texts(plot, where)
    if plot.get("sets") and plot["sets"] != schema.DEFAULT:                 # V159, V163: their shapes, when read
        set_entries(plot["sets"], f"{where}.sets")
    if plot.get("across"):                                                 # V169: the sets across the runs
        set_entries(plot["across"], f"{where}.across")
    for quantity, looks in (plot.get("looks") or {}).items():               # V171: a value's look, by its tag
        if not isinstance(looks, dict):
            raise HeimdallError(f"[plot.looks.{quantity}] is a table: tag = \"#rrggbb\" or {{ colour, line, width }}",
                           where=f"{where}.looks.{quantity}")
        for tag, look in looks.items():
            check_curve_style({"colour": look} if isinstance(look, (str, int)) else look, f"{where}.looks.{quantity}.{tag}")
    for key, (table, written) in figure_tables(plot).items():
        check_figure(table, f"{where.removesuffix(': [plot]')}: {written}")


#: What a figure paging by plot_points cannot take: its members are groups it makes (V159).
POINT_PAGED = ("sets", "split")


def check_figure(table: dict, at: str) -> None:
    """A figure's class rules (framework/schema/figure_classes.toml), in its order: only, the other classes' own,
    refuses, pages_by, needs, values, objects, labels. Its keys' types and bounds are the walk's."""
    classes = schema.figure_classes()
    if table.get("class", "defined") not in classes:          # the key walk refuses it (a gone class with its successor)
        return
    cls = classes[table.get("class", "defined")]
    words = {"cls": cls.name, "a_cls": cls.article}

    def refuse(rule: dict, key: str | None, **more) -> HeimdallError:
        place = rule.get("where", key)
        return HeimdallError(rule["text"].format(**words, key=key, **more), where=f"{at}.{place}" if place else at,
                             hint=rule.get("hint"))

    if cls.pages_by == "sets" and table.get("sets") and table["sets"] != schema.DEFAULT:
        set_entries(table["sets"], f"{at}.sets")
    if cls.only is not None:
        if extra := sorted(set(table) - set(cls.only["keys"])):
            raise refuse(cls.only, extra[0])
    for other in classes.values():
        for rule in other.own if other is not cls else ():
            if given := [k for k in rule["keys"] if (table.get(k) if rule.get("truthy") else k in table)]:
                raise refuse(rule, given[0])
    for rule in cls.refuses:
        if given := [k for k in rule["keys"] if schema.has_path(table, k)]:
            raise refuse(rule, given[0])
    if cls.pages_by == "plot_points" and (given := sorted(set(POINT_PAGED) & set(table))):
        raise HeimdallError(f"{cls.article} figure pages by plot_points: {given[0]} is a defined or overlay figure's "
                            "(or [plot]'s)", where=f"{at}.{given[0]}", hint="its members are groups the figure makes, not the run's points")
    for rule in cls.needs:
        missing = [k for k in rule["keys"] if not table.get(k)]
        if missing and (not rule.get("any") or len(missing) == len(rule["keys"])):
            raise refuse(rule, missing[0])
    for rule in cls.values:
        value = table.get(rule["key"], "")
        if any(k not in table for k in rule.get("with", ())) or not re.fullmatch(rule["pattern"], str(value)):
            raise refuse(rule, rule["key"], value=value)
    rule, objects = cls.objects, table.get("objects") or []
    optional = any(table.get(k) in values for k, values in rule.get("optional_when", {}).items())
    if rule.get("needed", True) and not objects and not optional:
        raise HeimdallError("a figure needs objects = [\"d02-x01-y01\", …]: the objects its pages are made of",
                            where=f"{at}.objects")
    wanted = rule.get("count")
    if "by" in rule and str(table.get(rule["by"], "")).startswith(rule["prefix"]):
        wanted = rule["prefix_count"]
    if len(objects) > rule.get("max", len(objects)) or wanted is not None and not optional and len(objects) != wanted:
        named = {**table, "n": len(objects), "wanted": wanted, "objects": "object" if wanted == 1 else "objects"}
        raise HeimdallError(rule["text"].format_map(named), where=f"{at}.objects")
    labels = table.get("labels")
    if labels is None:
        return
    if cls.labels == "configurations":
        count = len(table.get("configurations", [])) or None
        if count is not None and len(labels) != count:
            raise HeimdallError(cls.labels_text.format(count=count), where=f"{at}.labels")
    elif cls.labels == "objects" and len(labels) != len(objects):
        raise HeimdallError(f"labels must give one label per object ({len(objects)})", where=f"{at}.labels")
