"""The plot stage: one page per `plot_points` cell and object, drawn by matplotlib (rank 4).

doc:plots. After the points, from the complete ones:

* the objects are the 1D objects of the points' YODA product (not /RAW, /TMP or the run counters),
  narrowed by [plot].objects globs;
* each page's numbers are the engine's (plot.engine), read from the points' YODA files;
* titles and axis labels come from the analysis's Rivet .plot file (one label source, v1's D9), under
  a figure's own ([plot.figures.<figure>], V80); every text is LaTeX (V65), and may cite the points (V66):
  {cell}, {q:<quantity>} (a value's label), and what the tools' folders give ({opt:ETMIN}: Rivet's);
* reference data are drawn only through the explicit [plot.data].map (L18);
* one page document per page, .cache/…/plots/[<set>/]<cell>/<object>.toml, drawn by mpl to
  results/…/plots/<set>/<cell>/<object>.<fmt> with the set's index.html beside them (V164);
* the style is framework/plot/style/base.toml; a page's [style] holds only
  what is changed over it: Himinbjorg's style.toml, the work dir's style.toml, the
  [plot].style_file, then [plot]'s look keys, then its figure's, each checked against base.toml's
  keys and types.
"""

from __future__ import annotations

import fnmatch
import html
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import tomli_w

from . import plot_figures, plugins, progress, schema
from .errors import HeimdallError
from .paths import heimdall_root, results_root
from . import statstable
from .statstable import STATISTIC_COLUMNS, bars_wanted, statistics_of
from .sweep import group_tag
from .sweep_sets import OLDER_DRAWINGS, Group, chosen_points, set_cells, set_entries
from .plot_figures import (
    DEFAULT, FORMATS, Figure, Page, _matches, by_class, figures, formats_of, mpl)
from .plot_style import base_style, chosen, errand_style, look_of, merge_style, palette_of, style_of
from .plot_data import _LOGS, drawable, logs_of, page_log, recorded, say_left
from .plot_checks import _curve_label, _errand_shown, axes_of, compared, page_settings
from .plot_pages import compare_pages, layered, pages


# ── page statistics (V160): the engine's numbers, before the page is drawn ──────────────────────────────

#: What each metric is called after a legend entry (LaTeX, as every label).
METRIC_LABELS = {"area": "area", "abs_area": "$|\\Delta|$ area", "yield_weighted_abs_dev": "$|\\Delta|$/ref",
                    "yield_ratio": "area/ref", "mean_bin_ratio": "mean ratio", "mean_abs_ratio_dev": "|ratio-1|", "chi2": "$\\chi^{2}$", "chi2_ndf": "$\\chi^{2}$/ndf"}


def metric_label(name: str) -> str:
    """What a metric is called after a legend entry or on a metric figure's axis: METRIC_LABELS', else its registry title."""
    from stats.metrics import TITLES
    return METRIC_LABELS.get(name) or TITLES.get(name, name)


def _rows_with(page, metric: str) -> list[dict] | None:
    """A page's statistics rows, holding `metric` whether it is a base column or a registry metric."""
    return statistics_of(page, None if metric in STATISTIC_COLUMNS else [metric])


def _shown(value: float | None) -> str:
    return "–" if value is None or value != value else f"{value:.3g}"


#: legend.metric's values that are no metric: each curve's place on its observable's board in its stat set (round 26
#: C.2), and its loss there (round 50 P1.2).
RANK = "rank"
LOSS = "loss"


def _with_statistics(todo: list[Page], errand=None, say=print) -> None:
    """legend.metric (V160, V592): each curve's legend entry gains its number, read from the stat set its plot set
    reads (statstable.numbers_for: its point's row on the page's observable), in the page document every backend draws from: a
    metric's value, its loss, or its place on that observable's board ("rank"). A curve whose point the set does not
    hold shows "–", and the page's set says so once (F3); a page drawn in another lens than the set's names it after
    its numbers. Nothing is measured here."""
    asked = [p for p in todo if p.metric and not p.document["page"].get("heatmap")]
    named = statstable.named_of(errand)
    read: dict = {}
    short: dict = {}
    for page in asked:
        key = (page.numbers.parent if page.numbers else None, page.set)
        if key not in read:
            read[key] = (statstable.numbers_for(errand, page.set, key[0], named.get(page.set, ""))
                         if key[0] is not None else None)
        numbers = read[key]
        observable = page.object.lstrip("/")
        curves = page.document["curve"]
        reference = 0 if not page.document.get("data") else None       # no data: the first curve is the reference
        page.plain = [c["label"] for c in curves]
        lens = statstable.lens_note(numbers, page.document["page"]) if numbers else ""
        for i, curve in enumerate(curves):
            if i == reference:
                continue
            point = curve.get("point", "")
            value = numbers.number(point, observable, page.metric) if numbers else None
            if value is None:
                short.setdefault(key, set()).add(point or curve["label"])
            number = str(int(value)) if page.metric == RANK and value is not None else _shown(value)
            curve["label"] = f"{curve['label']} ({metric_label(page.metric)} {number}{lens})"
        page.config.write_text(tomli_w.dumps(page.document), encoding="utf-8")
    for (statistics, set_), points in short.items():
        numbers = read[(statistics, set_)]
        where = (f"not in stat set {numbers.name} (measured {numbers.measured})" if numbers
                 else f"in no stat set: {numbers.why}" if numbers is not None else "in no stat set (the pages have none)")
        say(f"plot: {set_ or 'compare'}: {len(points)} point(s) {where}: shown –")


def metric_pages(errand, figure: Figure, todo: list[Page], where: Path) -> list[Page]:
    """A metric figure's pages (V160): per cell and object its globs match among the drawn defined pages,
    the page's curves (its own reference curve left out) as bins 1, 2, …, labelled by the curves' labels, y
    their `metric` against the page's reference; `sort`: the smallest first. A Scatter2D per page, as a
    scan figure's (derive.scatter), into .cache/…/statistic/<name>/; drawn into the page's
    set's statistics/<set>/figures/<cell>/<name>/<object> (V164)."""
    module = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "derive.py", "derive")
    where.mkdir(parents=True, exist_ok=True)
    style, base = errand_style(errand), base_style()
    made = []
    for page in todo:
        if page.overlay or page.document["page"].get("heatmap") or page.object.startswith("/statistic/"):
            continue
        if not any(_matches(page.object, glob) for glob in figure.objects):
            continue
        rows = [r for r in (_rows_with(page, figure.metric) or []) if not r["is_reference"]]
        if figure.sort:
            rows.sort(key=lambda r: (r[figure.metric] != r[figure.metric], r[figure.metric]))   # NaN last
        if not rows:
            continue
        short = page.object.rsplit("/", 1)[-1]
        rel = "/".join(part for part in (page.cell, figure.name, short) if part)
        stem = f"{page.set}/{rel}".replace("/", "__")
        path = f"/FIGURES/{figure.name}"
        points = [(i + 1.0, 0.5, 0.5, r[figure.metric], r["area_err"] if figure.metric == "area" else 0.0)
                  for i, r in enumerate(rows) if r[figure.metric] == r[figure.metric]]
        if not points:
            continue
        kept = [r for r in rows if r[figure.metric] == r[figure.metric]]
        (where / f"{stem}.yoda").write_text(module.scatter(path, points), encoding="utf-8")
        reference = rows[0]["reference"]
        compared = "" if figure.metric == "area" else f" against {reference}"
        table = layered(layered({"axes": {"y": {"label": f"{metric_label(figure.metric)}{compared}"}, "x": {"label": ""}}},
                                figure.table),
                        {"ratio": {"show": False}, "curves": {"normalise": False, "void_empty": False, "min_entries": 0},
                         "axes": {"auto_range": False}})
        folder = page.numbers / "figures" if page.numbers else page.root
        name = f"{page.set}/figures/{rel}" if page.set else f"figures/{rel}"
        settings_page, override = page_settings(errand.plot, page.object, name, folder / rel, False, child=table,
                                                own_ranges=True)    # [plot]'s ranges are for its own pages
        settings_page.update({"markers": True, "x_labels": [r["curve"] for r in kept], "logx": False, "logy": False})
        layer = merge_style(style, look_of(override))
        document = {"page": settings_page, "style": layer,
                    "curve": [{"yoda": str(where / f"{stem}.yoda"), "path": path, "label": metric_label(figure.metric)}]}
        config = where / f"{stem}.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(tomli_w.dumps(document), encoding="utf-8")
        made.append(Page(name, config, folder / rel, cell=page.cell, object=f"/statistic/{figure.name}",
                         document=document, overrides={k for k, v in override.items() if v != DEFAULT},
                         style=style_of(layer, base=base), set=page.set, rel=rel, root=folder))
    return made


def write_index(where: Path, title: str, pages: list[tuple[str, str, Path]]) -> Path:
    """V70: <where>/index.html, a set's pages: a section per
    plot_points cell, each page shown by its PNG or SVG (an embedded PDF otherwise) and linked to every
    format drawn. `pages`: (cell, name, output without extension), in order."""
    def rel(path: Path) -> str:
        return html.escape(str(path.relative_to(where)) if path.is_relative_to(where) else str(path), quote=True)

    body, cells = [], {}
    for cell, name, output in pages:
        cells.setdefault(cell, []).append((name, output))
    for cell, members in cells.items():
        if cell:
            body.append(f"<h2>{html.escape(cell)}</h2>")
        body.append('<div class="grid">')
        for name, output in members:
            made = [output.with_name(f"{output.name}.{f}") for f in FORMATS]
            made = [m for m in made if m.is_file()]
            shown = next((m for m in made if m.suffix in (".png", ".svg")), None)
            pdf = next((m for m in made if m.suffix == ".pdf"), None)
            if shown:
                view = f'<a href="{rel(pdf or shown)}"><img src="{rel(shown)}" alt="{html.escape(name)}"></a>'
            elif pdf:
                view = f'<object data="{rel(pdf)}" type="application/pdf"><a href="{rel(pdf)}">{html.escape(name)}</a></object>'
            else:
                continue
            links = " ".join(f'<a href="{rel(m)}">{m.suffix[1:]}</a>' for m in made)
            body.append(f"<figure>{view}<figcaption>{html.escape(name.rsplit('/', 1)[-1])} · {links}</figcaption></figure>")
        body.append("</div>")
    index = where / "index.html"
    index.write_text(
        "<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>" + html.escape(title) + "</title><style>"
        "body{font-family:sans-serif;margin:1.5em}.grid{display:flex;flex-wrap:wrap;gap:1em}"
        "figure{margin:0;width:22em}img,object{width:100%;height:auto;min-height:18em;border:1px solid #ddd}"
        "figcaption{font-size:.85em;color:#444}</style></head><body><h1>" + html.escape(title) + "</h1>\n"
        + "\n".join(body) + "\n</body></html>\n", encoding="utf-8")
    return index


def _run_name(errand, configuration) -> str:
    from .config_imports import run_name
    return run_name(errand, configuration) if hasattr(configuration, "run_folder") else errand.name


def _preset_given(errand, name: str) -> set[str]:
    from .config_imports import preset_given
    return preset_given(errand, name)


def draw(errand, configuration, plans, say) -> int:
    """The plot stage: the engine's numbers for every page, then mpl draws them; it measures nothing (the stats
    stage does: measure.py). Returns the number of pages that failed. Compare figures are the job's, drawn once it has
    drawn its configurations (draw_compares). A failed page is said with why (mpl's error), its traceback logged in
    records/<A>/<E>/<R>/logs/plot/<page>.log (V204), which the line names.
    `say`: a progress.Reporter, whose steps are the stage's blocks, or a function of one line."""
    say = progress.of(say)
    say_left(errand, say)
    token = _LOGS.set(logs_of(plans))
    try:
        return run_stages([listed(errand, configuration, plans, say)], errand, say)[0]
    finally:
        _LOGS.reset(token)


@dataclass
class Stage:
    """A drawing's stage listed (round 41 P4.2): its passes, run with another stage's in one pool.run (run_stages);
    `then`, what follows them once they have run (plot's sheets, stats' metric figures), not on a stop; `failed`, what
    failed before any job was listed; `logs`, where its failures' logs go, when not the caller's (plot_data._LOGS)."""
    passes: list = field(default_factory=list)
    then: Callable[[], int] = lambda: 0
    failed: int = 0
    logs: Path | None = None


def listed(errand, configuration, plans, say, group: str = "plot") -> Stage:
    """The plot stage listed: its pages' pass (_listed; its jobs in `group`:<set>), then its sheets."""
    if not errand.plot:
        return Stage()
    _, other = drawable(plans)
    if other:                                        # V158: drawn as recorded, and named
        names = ", ".join(p.point.name for p in other[:4]) + (", …" if len(other) > 4 else "")
        say(f"plot: {len(other)} point(s) ran with other inputs than the config gives now ({names}): drawn as "
            f"recorded; heimdall run … --why says what changed")
    notes: list[str] = []
    todo = pages(errand, configuration, plans, notes)
    for note in dict.fromkeys(notes):                # V163: an axis a set pages by itself, a reference that matched nothing
        say(f"plot: {note}")
    if not todo:
        say("plot: no complete point has a YODA product to draw")
        return Stage()
    return Stage([_listed(errand, todo, f"{_run_name(errand, configuration)} · {configuration.folder}", say, group)],
                 lambda: sum(sheet(errand, figure, todo, say) for figure in by_class(errand)["sheet"])
                 + metric_figures(errand, todo, plans, say))


def metric_figures(errand, todo: list, plans: list, say) -> int:
    """The metric figures' pages (V160): from the numbers of the drawn pages, drawn into statistics/<set>/figures/
    (round 42 P3.3: plot's, its pages' numbers the engine's; the stats stage reads no page). The cache folder keeps the
    name `statistic`, as the pages' object `/statistic/<name>` does. The pages that failed."""
    failed = 0
    for figure in by_class(errand)["metric"] if todo else ():
        drawn = metric_pages(errand, figure, todo, plans[0].folders.pages / "statistic" / figure.name)
        if drawn:
            say(f"plot: metric {figure.name}, {len(drawn)} page(s)")
            failed += _draw(errand, drawn, f"{_errand_shown(errand)} · {figure.name}", say)
        else:
            say(f"plot: metric {figure.name}: no drawn page of {', '.join(figure.objects)} has its numbers")
    return failed


def draw_compares(errand, configuration, plans, say, done: set, others=None, should_stop=None) -> int:
    """The compare figures (V83) that name this configuration and are not in `done` (the names a job has drawn,
    added to as each is): each drawn once all of its configurations have complete points, else said to wait.
    `others(key)`: another configuration's plans, for an errand file (a plot document has its own). The pages that
    failed."""
    if not errand.plot or not by_class(errand)["compare"]:
        return 0
    say = progress.of(say)
    token = _LOGS.set(logs_of(plans))
    passes = []
    try:
        for figure in by_class(errand)["compare"]:
            key = f"{errand.assignment}/{getattr(errand, 'name', '')}/{figure.name}"   # an errand's compare/<name>
            named = compared(errand, figure)
            if key in done or configuration.key not in {c.ref for c in named if c.own or c.errand is errand}:
                continue
            done.add(key)
            sets, waiting = [], []
            for c in named:
                mine = (plans if c.ref == configuration.key and c.errand is errand else c.members if c.members is not None
                        else recorded(c.errand, c.configuration) if c.record else others(c.ref) if others else [])
                complete = drawable(mine)[0]
                if complete:
                    sets.append((c, complete))
                else:
                    waiting.append(c.ref)
            if waiting:
                say(f"plot: compare {figure.name} waits for {', '.join(waiting)}: no complete point yet")
                continue
            made = compare_pages(errand, figure, sets)
            say(f"plot: compare {figure.name}, {len(named)} configurations")
            passes.append(_listed(errand, made, f"{_errand_shown(errand)} · {figure.name}", say, "compare"))
        return run_passes(passes, errand, say, should_stop) if passes else 0   # every figure's pages in one pass (V542)
    finally:
        _LOGS.reset(token)


#: What each figure class makes, and where, for --plan (V170).
def _plan_outputs(errand, configuration, complete: list) -> list[str]:
    """--plan's lines for what else a drawing makes (V170): where its pages go, its figures, its statistics, and
    the runs drawn together."""
    settings = errand.plot or {}
    lines = []
    if complete:
        here = complete[0].folders
        lines.append(f"pages ({', '.join(formats_of(settings))}): {here.plots}/<set>/; "
                     f"documents in {here.pages}/<set>/")
    for figure in figures(errand):
        what = schema.figure_classes()[figure.kind].plan.format(
            name=figure.name, over=", ".join(figure.over) or "?", y=figure.y, x=figure.x, metric=figure.metric,
            configurations=", ".join(figure.configurations) or "the swept configurations")
        objects = f", objects {', '.join(figure.objects)}" if figure.objects else ""
        lines.append(f"figure {figure.key} ({figure.kind}{objects}): {what}")
    recipe = getattr(errand, "stats", None) or {}
    if "stats" not in getattr(configuration, "stages", ("stats",)):
        lines.append("statistics: none (the stats stage is not in [errand].stages)")
    else:
        where = complete[0].folders.statistics if complete else "statistics"
        how = ("; measured by [stats]: " + ", ".join(f"{k} = {v}" for k, v in recipe.items())) if recipe else ", from the pages"
        made = "statistics.csv, bars/, summary" if bars_wanted(errand) else "statistics.csv, summary; no bars/"
        lines.append(f"statistics: each set's {where}/<set>/ ({made}){how}")
    across = settings.get("across")
    if across:
        lines.append(f"across: {len(across)} set(s) of the Runs together ({', '.join(across)}): heimdall plot <A>/<E>/across")
    return lines


def plan_lines(errand, configuration, plans) -> list[str]:
    """`heimdall plot … --plan` (V163): each set's page cells and their curves, from the points whose record is
    complete, drawing nothing; with no sets, the plot_points cells. For writing sets against the real points."""
    complete = drawable(plans)[0]
    lines = [f"{_run_name(errand, configuration)} · {configuration.folder}: {len(complete)} of {len(plans)} point(s) complete"]
    settings = errand.plot or {}
    classes = by_class(errand)
    tables = [("[plot]", settings)] + [(f.where.split(": ", 1)[1], f.table) for f in figures(errand)
                                       if f in classes["defined"] or f in classes["overlay"]]
    shown = False
    for at, table in tables:
        wanted = table.get("sets")
        if not wanted or wanted == DEFAULT:
            continue
        shown = True
        drawing = table.get("draw") if table is settings else None
        for spec in set_entries(wanted, f"{errand.path}: {at}.sets"):
            if drawing not in (None, DEFAULT) and spec.name not in drawing:
                lines.append(f"set {spec.name} ({at}): not drawn ([plot].draw: {', '.join(drawing)})")
                continue
            split = int(chosen("split", 0, 0, (spec.keys, table, settings)) or 0)
            extra = (f", objects {', '.join(spec.keys['objects'])}" if spec.keys.get("objects") else "") + \
                    (f", split {split}" if split else "")
            if not spec.axes:
                picked = []
                for selector in spec.selectors:
                    try:
                        picked += [m for m in chosen_points(errand, complete, selector, at) if m not in picked]
                    except HeimdallError:
                        pass
                lines.append(f"set {spec.name} ({at}): {len(picked)} curve(s){extra}: "
                             + "; ".join(m.point.name for m in picked))
                continue
            palette = style_of(errand_style(errand), look_of(spec.keys)).get("curves", {}).get("palette", [])
            cells, notes = set_cells(errand, complete, spec, palette_of(palette))
            roles = cells[0].roles if cells else {}
            look = ", ".join(f"{role} by {q}" for role, q in roles.items())
            names = [*spec.held, *(spec.pages or {}), *(q for c in spec.curves for q in c), *(spec.reference or {})]
            derived_ = [q for q in dict.fromkeys(names) if getattr(errand.quantities.get(q), "derived_from", None)]
            made_from = " and ".join(f"{q} ({errand.quantities[q].derived_from}, part {settings['derived'][q].get('part', 0)})"
                                     for q in derived_)
            lines.append(f"set {spec.name} ({at}): {len(cells)} page cell(s), {sum(len(c.members) for c in cells)} "
                         f"curve(s){extra}" + (f", from [plot.derived] {made_from}" if made_from else "")
                         + (f"; {look}" if look else ""))
            for c in cells:
                labels = [_curve_label(errand, m, c.labelled)
                          + (f" (merges {', '.join(leaf.point.name for leaf in m.leaves)}; {m.entry.how})" if isinstance(m, Group) else "")
                          for m in c.members]
                lines.append(f"  {spec.name}/{c.key}" if c.key else f"  {spec.name}")
                lines[-1] += f": {len(c.members)} curve(s): {'; '.join(labels)}"
            lines += [f"  note: {note}" for note in notes]
    lines += _plan_outputs(errand, configuration, complete)
    if not shown:
        page_groups, curve_groups = axes_of(configuration)
        by: dict[str, list] = {}
        for m in complete:
            by.setdefault("_".join(group_tag(errand.quantities, g, m.point.choice) for g in page_groups), []).append(m)
        lines.append(f"no sets: {len(by)} page cell(s) by plot_points ({', '.join(g[0] for g in page_groups) or 'none'})")
        for key, members in by.items():
            lines.append(f"  {key or '(one cell)'}: {len(members)} curve(s): "
                         + "; ".join(_curve_label(errand, m, curve_groups) for m in members))
    return lines


def sheet(errand, figure: Figure, todo: list[Page], say) -> int:
    """A sheet figure (V89): in each set (V164), the drawn pages its globs name (by their names in the set), in
    their order, tiled `columns` wide by framework/plot/figures/layout.py into plots/<set>/sheets/
    <name>.pdf, and its .png rendered from that PDF (V102). A set none of its globs names is passed over; 1 when no set has its pages, or one has
    some of them only, or it could not be made."""
    module = plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "layout.py", "layout")
    by_set: dict[str, list[Page]] = {}
    for page in todo:
        by_set.setdefault(page.set, []).append(page)
    tiled = 0
    for set_, pages_ in by_set.items():
        chosen_pages: list[Page] = []
        missing = []
        for glob in figure.table_pages:
            found = [p for p in pages_ if fnmatch.fnmatch(p.rel, glob) and p not in chosen_pages]
            if not found:
                missing.append(glob)
            chosen_pages += found
        if not chosen_pages:
            continue
        where = f"sheet {figure.name}" + (f" ({set_})" if set_ else "")
        if missing:
            say(f"plot: {where}: '{missing[0]}' names no page drawn here")
            return 1
        columns = figure.columns or min(3, len(chosen_pages))
        made = []
        files = {fmt: [Path(f"{p.output}.{fmt}") for p in chosen_pages] for fmt in formats_of(errand.plot)}
        try:
            formats = module.tile(files, chosen_pages[0].root / "sheets" / figure.name, columns)
        except ValueError as error:
            say(f"plot: {where}: {error}")
            return 1
        made += [", ".join(formats)] if formats else []
        say(f"plot: {where}, {len(chosen_pages)} page(s) in {columns} column(s)"
            + (f" ({'; '.join(made)})" if made else ": no pdf or png to tile"))
        tiled += 1
    if not tiled:
        say(f"plot: sheet {figure.name}: '{figure.table_pages[0]}' names no page drawn here")
        return 1
    return 0


def _clear(folder: Path, keep: tuple[str, ...] = ()) -> None:
    """A set's or statistics folder before it is drawn again (V164): it holds its last drawing alone, but for the
    names in `keep` (an older drawing's backend folders, OLDER_DRAWINGS). Only ever under results/."""
    if not (folder.is_dir() and not folder.is_symlink() and folder.resolve().is_relative_to(results_root().resolve())):
        return
    if not keep:
        shutil.rmtree(folder)
        return
    for entry in folder.iterdir():
        if entry.name in keep and entry.is_dir():
            continue
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def write_sets_index(plots: Path, title: str) -> Path | None:
    """plots/index.html (V164): every set drawn there, linked to its index.html and to its statistics'
    summary.html (V199)."""
    rows = []
    for folder in sorted(p for p in plots.iterdir() if p.is_dir()) if plots.is_dir() else ():
        links = [f'<a href="{html.escape(folder.name)}/index.html">pages</a>'] \
            if (folder / "index.html").is_file() else []
        if links and (plots.parent / "statistics" / folder.name / "summary.html").is_file():
            links.append(f'<a href="../statistics/{html.escape(folder.name)}/summary.html">statistics</a>')
        if links:
            rows.append(f"<li>{html.escape(folder.name)}: {' · '.join(links)}</li>")
    if not rows:
        return None
    index = plots / "index.html"
    index.write_text("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>" + html.escape(title)
                     + "</title><style>body{font-family:sans-serif;margin:1.5em}</style></head><body><h1>"
                     + html.escape(title) + "</h1>\n<ul>\n" + "\n".join(rows) + "\n</ul>\n</body></html>\n", encoding="utf-8")
    return index


def _ranges_of(page: Page) -> Path:
    return page.config.with_name(page.config.name + ".ranges.json")


def _computed(todo: list[Page]) -> dict[str, str]:
    """Each page's numbers from the engine (round 23), in this process, each file read once: Page.computed, its
    ranges (Page.ranges) and ranges.json and stats.json beside its document, as Paint wrote them. A page the
    engine refuses (explicit ends that leave no range) is left without; {its name: why}."""
    from plot.engine import load, page as engine
    reader, refused = load.Reader(), {}
    for page in todo:
        try:
            page.computed = engine.numbers(page, reader)
        except HeimdallError as error:
            page.computed, page.ranges = None, {}
            refused[page.name] = error.message
            continue
        page.ranges = page.computed.to_ranges()
        _written(page)
    return refused


def _written(page: Page) -> None:
    """A page's ranges.json and stats.json, the engine's (a heat map: its ranges alone)."""
    _ranges_of(page).write_text(page.computed.to_ranges_json() + "\n", encoding="utf-8")
    if not page.computed.heatmap:
        page.config.with_name(page.config.name + ".stats.json").write_text(page.computed.to_stats_json() + "\n",
                                                                           encoding="utf-8")


def _draw(errand, todo: list[Page], title: str, say, should_stop=None) -> int:
    """The engine's numbers for these pages, then mpl draws them, an index a set (V164: plots/<set>/, cleared first but
    for an older drawing's backend folders). A page the engine refuses is said failed and drawn by none."""
    say = progress.of(say)
    return run_passes([_listed(errand, todo, title, say)], errand, say, should_stop)


def run_passes(passes: list, errand, say, should_stop=None) -> int:
    """Passes run as one graph through the command's pool (draw.pool, V542), at most `[plot] workers` jobs at once; each
    finished with the outcome, a stop's too (V543: what was whole is kept). The jobs that failed, by each finish."""
    outcome = _pooled(passes, errand, say, should_stop)
    return sum(p.finish(outcome) for p in passes)


def run_stages(stages: list[Stage], errand, say, should_stop=None, each=None) -> list[int]:
    """Stages' passes as one graph (run_passes' pool, its `draw` row said by `say`), then each stage in its order: its
    passes finished, then its `then`, then `each(i, failed)`; a stage's `logs`, where its failures' logs go, set the while
    (a report's drawings: each its own). On a Ctrl-C, every stage's passes finished with the stop's outcome, and raised;
    on `should_stop` (a run's stop, round 42 P0.2), finished with it and no `then` run. What failed, a stage each."""
    from draw.pool import Outcome
    passes = [p for s in stages for p in s.passes]
    try:
        outcome = _pooled(passes, errand, say, should_stop, finish=False) if any(p.jobs for p in passes) else Outcome()
    except KeyboardInterrupt as stop:
        cut = stop.outcome
        for s in stages:
            _logged(s, lambda s=s: [p.finish(cut) for p in s.passes])
        raise
    failed = []
    for i, s in enumerate(stages):
        failed.append(s.failed + _logged(s, lambda s=s: sum(p.finish(outcome) for p in s.passes)
                                         + (0 if outcome.stopped else s.then())))
        if each is not None:
            each(i, failed[-1])
    return failed


def _logged(stage: Stage, run):
    if stage.logs is None:
        return run()
    token = _LOGS.set(stage.logs)
    try:
        return run()
    finally:
        _LOGS.reset(token)


def _pooled(passes: list, errand, say, should_stop=None, finish: bool = True):
    """One pool.run of these passes' jobs (no draw row without any): its outcome; on a stop, every pass finished with
    the stop's (`finish`), and raised."""
    from draw import pool
    from draw.graph import Graph
    settings = plot_figures.drawing_settings(errand.plot)
    jobs = [job for p in passes for job in p.jobs]
    say.step("draw", len(jobs), "job")                       # one row for every kind drawn (W2)
    try:
        outcome = pool.run(Graph(jobs), workers=int(settings.get("workers", 4)), say_done=progress.Drawn(say, jobs),   # Q25
                           should_stop=should_stop or (lambda: False), grace=float(settings.get("stop_grace", 10)),
                           tasks_per_child=int(settings.get("max_tasks_per_child", 100)),
                           stamps={group: book for p in passes for group, book in p.stamps.items()})
    except KeyboardInterrupt as stop:
        for p in passes if finish else ():
            p.finish(stop.outcome)
        raise
    say.end("draw")                                          # its last line, its own
    return outcome


def _listed(errand, todo: list[Page], title: str, say, group: str = "plot"):
    """A set of pages' pass (draw.graph.Pass): the engine's numbers, each set's folder cleared, each page a job; its
    finish says the failures, writes the indexes, and lets go of the sets a stop left whole (`say.cleared`)."""
    from draw.graph import Pass
    refused = _computed(todo)                                # round 23: the engine, in this process
    for name, why in refused.items():
        say(f"plot: {name} failed: {why}")
    groups: dict[tuple, list[Page]] = {}                     # a set's pages: one folder each
    for page in todo:
        groups.setdefault((page.root, page.set), []).append(page)
    for root, _ in groups:
        _clear(root, keep=OLDER_DRAWINGS)
    for (root, _), pages_ in groups.items():                 # fits are plot's: plots/<set>/fits.csv (round 42 P3.3)
        if root is not None:
            statstable.write_fits(root / statstable.FITS, pages_)
    say.cleared.update(set_ or "" for _, set_ in groups)     # half drawn until finished (a stop names them)
    _with_statistics(todo, errand, say)                      # V160, V592: a legend's numbers, from its stat set
    todo = [p for p in todo if p.ranges]                     # a page the engine refused has none
    cells: dict[str, list[Page]] = {}                        # a page set: one folder of pages (a cell's, or a merged figure's in it)
    for page in todo:
        cells.setdefault(page.name.rpartition("/")[0], []).append(page)
    listed = mpl().jobs(cells, plot_figures.drawing_settings(errand.plot), group)

    def finish(outcome) -> int:
        failed = len(refused) + mpl().said_of(listed, outcome, len(cells), say, page_log)
        cut = {id(page) for job, page in listed if job.id in outcome.stopped}
        for (root, set_), pages_ in groups.items():
            drawn = [p for p in pages_ if p in todo and any(p.output.with_name(f"{p.output.name}.{f}").is_file() for f in FORMATS)]
            if drawn:
                write_index(root, f"{title} · {set_}" if set_ else title, [(p.cell, p.rel, p.output) for p in drawn])
            if not any(id(p) in cut for p in pages_):
                say.cleared.discard(set_ or "")
        for root in {root.parent for root, set_ in groups if set_ and root is not None}:
            write_sets_index(root, title)                  # V164: plots/index.html, every set drawn there
        return failed
    return Pass([job for job, _ in listed], finish)
