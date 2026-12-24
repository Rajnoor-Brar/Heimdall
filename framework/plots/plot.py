"""The plot stage: one page per `plot_points` batch and object, drawn by matplotlib (rank 4).

doc:plots. After the points, from the complete ones:

* the objects are the 1D objects of the points' YODA product (not /RAW, /TMP or the run counters),
  narrowed by [plot].objects globs;
* each page's numbers are the engine's (plot.engine), read from the points' YODA files;
* titles and axis labels come from the analysis's Rivet .plot file (one label source, v1's D9), under
  a figure's own ([plot.figures.<figure>], V80); every text is LaTeX (V65), and may cite the points (V66):
  {batch}, {q:<quantity>} (a value's label), and what the tools' folders give ({opt:ETMIN}: Rivet's);
* reference data are drawn only through the explicit [plot.data].map (L18);
* one page document per page, .cache/…/plots/[<set>/]<batch>/<object>.toml, drawn by mpl to
  results/…/plots/<set>/<batch>/<object>.<fmt> with the set's index.html beside them (V164);
* the style is framework/schemas/style/base.toml; a page's [style] holds only
  what is changed over it: Himinbjorg's style.toml, the work dir's style.toml, the
  [plot].style_file, then [plot]'s look keys, then its figure's, each checked against base.toml's
  keys and types.
"""

from __future__ import annotations

import fnmatch
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import tomli_w

from plots import plot_figures
from core.primitives import plugins
from plots import progress
from core.errand import schema
from core.primitives.errors import HeimdallError
from core.primitives.paths import heimdall_root, results_root
from plots import statstable
from core.errand.sweep import group_tag
from core.errand.sweep_sets import (
    OLDER_DRAWINGS, TOTALITY, Group, chosen_points, drawn_names, effective_draw, set_batches, set_entries)
from plots.plot_figures import (
    DEFAULT, FORMATS, Figure, Page, by_class, figures, formats_of, mpl)
from plots.plot_style import chosen, errand_style, look_of, palette_of, style_of
from plots.plot_data import _LOGS, drawable, logs_of, page_log, recorded, say_left
from plots.plot_checks import _curve_label, _errand_shown, axes_of, compared
from plots.plot_pages import compare_pages, pages


# ── page statistics (V160): the engine's numbers, before the page is drawn ──────────────────────────────

#: What each metric is called after a legend entry (LaTeX, as every label).
METRIC_LABELS = {"area": "area", "abs_area": "$|\\Delta|$ area", "yield_weighted_abs_dev": "$|\\Delta|$/ref",
                    "yield_ratio": "area/ref", "mean_bin_ratio": "mean ratio", "mean_abs_ratio_dev": "|ratio-1|", "chi2": "$\\chi^{2}$", "chi2_ndf": "$\\chi^{2}$/ndf"}


def metric_label(name: str) -> str:
    """What a metric is called after a legend entry: METRIC_LABELS', else its registry title."""
    from stats.metrics import TITLES
    return METRIC_LABELS.get(name) or TITLES.get(name, name)


def _shown(value: float | None) -> str:
    return "–" if value is None or value != value else f"{value:.3g}"


#: legend.metric's values that are no metric: each curve's place on its observable's board in its stat set (round 26
#: C.2), and its loss there (round 50 P1.2).
RANK = "rank"
LOSS = "loss"


def _with_statistics(todo: list[Page], errand=None, say=print) -> None:
    """What a page shows from its stat set (V160, V592), read from the set its plot set reads (statstable.numbers_for)
    into the page document every backend draws from; nothing is measured here. legend.metric: each curve's entry gains
    its point's number on the page's observable, a metric's value, its loss or its place on that observable's board
    ("rank"); a point the set does not hold shows "–", and the page's set says so once (F3); a page drawn in another
    lens than the set's names it after its numbers. legend.flag: " ♦" after a point the set's ensemble flags.
    curves.order "rank": the page's `order`, the curves by their board places (the reference first, a point off the
    board last); curves.highlight N: the page's `highlight`, the first N of them. A page asking none is not written."""
    asked = [p for p in todo if not p.document["page"].get("heatmap") and _asks(p)]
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
        lens = statstable.lens_note(numbers, page.document["page"]) if numbers and page.metric else ""
        looks = page.style or {}
        flag = bool(looks.get("legend", {}).get("flag"))
        for i, curve in enumerate(curves):
            if i == reference:
                continue
            point = curve.get("point", "")
            if page.metric:
                value = numbers.number(point, observable, page.metric) if numbers else None
                if value is None:
                    short.setdefault(key, set()).add(point or curve["label"])
                number = str(int(value)) if page.metric == RANK and value is not None else _shown(value)
                curve["label"] = f"{curve['label']} ({metric_label(page.metric)} {number}{lens})"
            if flag and numbers and point in numbers.flagged:
                curve["label"] += " ♦"
        board = _board(curves, reference, numbers, observable)
        if looks.get("curves", {}).get("order") == RANK:
            page.document["page"]["order"] = board
        top = int(looks.get("curves", {}).get("highlight") or 0)
        if top:
            page.document["page"]["highlight"] = [i for i in board if i != reference][:top]
        page.config.write_text(tomli_w.dumps(page.document), encoding="utf-8")
    for (statistics, set_), points in short.items():
        numbers = read[(statistics, set_)]
        where = (f"not in stat set {numbers.name} (measured {numbers.measured})" if numbers
                 else f"in no stat set: {numbers.why}" if numbers is not None else "in no stat set (the pages have none)")
        say(f"plot: {set_ or 'compare'}: {len(points)} point(s) {where}: shown –")


def _asks(page: Page) -> bool:
    """Whether a page shows anything from its stat set: legend.metric, legend.flag, curves.order "rank", curves.highlight."""
    looks = page.style or {}
    return bool(page.metric or looks.get("legend", {}).get("flag") or looks.get("curves", {}).get("order") == RANK
                or looks.get("curves", {}).get("highlight"))


def _board(curves: list, reference, numbers, observable: str) -> list[int]:
    """The curves' indices in their stat set's order on `observable`: the reference first, then by board place, a
    point off the board (or every point, with no set) after them in document order."""
    place = (lambda i: numbers.place.get((curves[i].get("point", ""), observable))) if numbers else (lambda i: None)
    rest = [i for i in range(len(curves)) if i != reference]
    on = sorted((i for i in rest if place(i) is not None), key=place)
    return ([reference] if reference is not None else []) + on + [i for i in rest if place(i) is None]


def _shell_meta(crumbs: list, links: list) -> dict:
    """A gallery's meta (V601): its crumbs and links, Heimdall's revision and today's date for its footer."""
    from datetime import date
    from core.tools import record
    return {"crumbs": crumbs, "links": links, "version": record.git_state(heimdall_root()).get("revision", "")[:12],
            "date": date.today().isoformat(), "stamp": ""}


def _set_links(where: Path) -> list[tuple[str, str]]:
    """A set's index's links (V601): the sets' index when it is plots/<set>/, its statistics' summary.html and
    explorer.html when there."""
    from stats import folders as stat_folders
    if where.parent.name != "plots":
        return []
    measured = stat_folders.found(where.parent.parent / "statistics")
    folder = stat_folders.summary_of(measured[where.name]) if where.name in measured else None
    pages = [(name, folder / f"{name}.html") for name in ("summary", "explorer")] if folder is not None else []
    return [("all sets", "../index.html")] + [(name, "../../" + page.relative_to(where.parent.parent).as_posix())
                                              for name, page in pages if page.is_file()]


def write_index(where: Path, title: str, pages: list[tuple[str, str, Path]]) -> Path:
    """V70, V601: <where>/index.html, a set's pages in the one shell (documents.html.gallery): a section per
    plot_points batch, each page shown by its SVG or PNG (an embedded PDF otherwise) and linked to every format
    drawn. `pages`: (batch, name, output without extension), in order."""
    from documents import html as dhtml, model as dm

    def rel(path: Path) -> str:
        return (path.relative_to(where) if path.is_relative_to(where) else path).as_posix()

    batches: dict[str, list] = {}
    for batch, name, output in pages:
        made = [m for m in (output.with_name(f"{output.name}.{f}") for f in FORMATS) if m.is_file()]
        shown = next((m for m in made if m.suffix in (".png", ".svg")), None)
        pdf = next((m for m in made if m.suffix == ".pdf"), None)
        if shown or pdf:
            batches.setdefault(batch, []).append((rel(pdf or shown), rel(shown or pdf), name.rsplit("/", 1)[-1], 0, ""))
    sections = [(batch, dm.Grid(f"b-{batch}", f"{len(figures)} page{'s' if len(figures) != 1 else ''}", figures, 3))
                for batch, figures in batches.items()]
    crumbs = [(part, "") for part in title.split(" · ")]
    index = where / "index.html"
    index.write_text(dhtml.gallery(title, sections, where, _shell_meta(crumbs, _set_links(where))), encoding="utf-8")
    return index


def _run_name(errand, configuration) -> str:
    from core.errand.config_imports import run_name
    return run_name(errand, configuration) if hasattr(configuration, "run_folder") else errand.name


def _preset_given(errand, name: str) -> set[str]:
    from core.errand.config_imports import preset_given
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
    `then`, what follows them once they have run (plot's sheets and view figures, stats' sets index), not on a stop; `failed`, what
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
        complete = drawable(plans)[0]
        say(f"plot: {nothing_drawn(errand, configuration, len(complete))}" if complete else
            "plot: no complete point has a YODA product to draw")
        return Stage()
    return Stage([_listed(errand, todo, f"{_run_name(errand, configuration)} · {configuration.folder}", say, group)],
                 lambda: sum(sheet(errand, figure, todo, say) for figure in by_class(errand)["sheet"])
                 + sum(view_figure(errand, figure, todo, say) for figure in by_class(errand)["view"]))


def nothing_drawn(errand, configuration, complete: int) -> str:
    """Why `complete` points give no page: `draw` names no set, or those it names select none of them."""
    settings = errand.plot or {}
    raw_draw, across = effective_draw(errand, configuration, settings)
    drawing = drawn_names(raw_draw, across=across)
    if drawing is not None and not drawing:
        return "nothing to draw: [plot].draw names no set"
    return f"nothing to draw: {', '.join(drawing or ['the sets'])} select(s) none of the {complete} complete point(s)"


def view_figure(errand, figure: Figure, todo: list[Page], say) -> int:
    """A view figure (round 50, I4): in each plot set drawn, its stat set's view folder (`figure.stats`, else the set
    the plot set reads), statistics/<set>/views/<view>/, copied byte for byte into plots/<plot set>/<name>/; never
    drawn again. 1 when a set has not drawn that view."""
    from stats import folders as stat_folders
    named = statstable.named_of(errand)
    failed, done = 0, set()
    for page in todo:
        if page.root is None or page.numbers is None or page.root in done:
            continue
        done.add(page.root)
        stat_set = figure.stats or statstable.stat_set_of(errand, page.set, named.get(page.set, ""))
        source = stat_folders.views_of(stat_folders.numbers_of(page.numbers.parent, stat_set,
                                                               statstable.declared(errand))) / figure.view
        if not source.is_dir():
            say(f"plot: view {figure.name} ({page.set}): stat set {stat_set} has no view {figure.view} ({source})")
            failed = 1
            continue
        shutil.copytree(source, page.root / figure.name, dirs_exist_ok=True)
        say(f"plot: view {figure.name} ({page.set}): {stat_set}'s {figure.view}")
    return failed


def draw_compares(errand, configuration, plans, say, done: set, others=None, should_stop=None, sweep: tuple = ()) -> int:
    """The compare figures (V83) that name this configuration and are not in `done` (the names a job has drawn,
    added to as each is): each drawn once all of its configurations have complete points, else said to wait.
    `others(key)`: another configuration's plans, for an errand file (a plot document has its own). `sweep`: a queued
    sweep's configurations in order, of which this is one: a figure is drawn by the last of them it names, once a job.
    The pages that failed."""
    if not errand.plot or not by_class(errand)["compare"]:
        return 0
    say = progress.of(say)
    token = _LOGS.set(logs_of(plans))
    passes = []
    try:
        for figure in by_class(errand)["compare"]:
            key = f"{errand.assignment}/{getattr(errand, 'name', '')}/{figure.name}"   # an errand's compare/<name>
            named = compared(errand, figure)
            refs = {c.ref for c in named if c.own or c.errand is errand}
            if key in done or configuration.key not in refs:
                continue
            if sweep and [k for k in sweep if k in refs][-1:] != [configuration.key]:
                continue                                    # a later member of its sweep draws it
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
            name=figure.name, y=figure.y, x=figure.x, view=figure.view, stats=figure.stats,
            configurations=", ".join(figure.configurations) or "the swept configurations")
        objects = f", objects {', '.join(figure.objects)}" if figure.objects else ""
        lines.append(f"figure {figure.key} ({figure.kind}{objects}): {what}")
    recipe = getattr(errand, "stats", None) or {}
    if "stats" not in getattr(configuration, "stages", ("stats",)):
        lines.append("statistics: none (the stats stage is not in [errand].stages)")
    else:
        where = complete[0].folders.statistics if complete else "statistics"
        how = ("; measured by [stats]: " + ", ".join(f"{k} = {v}" for k, v in recipe.items())) if recipe else ", from the pages"
        lines.append(f"statistics: {where}/numbers/, views/ and summary, each set's in {where}/<set>/ once the errand "
                     f"declares sets{how}")
    across = settings.get("across")
    if across:
        lines.append(f"across: {len(across)} set(s) of the Runs together ({', '.join(across)}): heimdall draw <A>/<E>/across")
    return lines


def plan_lines(errand, configuration, plans) -> list[str]:
    """`heimdall draw … --plan` (V163): each set's batches and their curves, from the points whose record is
    complete, drawing nothing; with no sets, the plot_points batches. For writing sets against the real points."""
    complete = drawable(plans)[0]
    lines = [f"{_run_name(errand, configuration)} · {configuration.folder}: {len(complete)} of {len(plans)} point(s) complete"]
    settings = errand.plot or {}
    classes = by_class(errand)
    tables = [("[plot]", settings)] + [(f.where.split(": ", 1)[1], f.table) for f in figures(errand)
                                       if f in classes["defined"] or f in classes["overlay"]]
    shown = given = False
    for at, table in tables:
        wanted = table.get("sets")
        if not wanted or wanted == DEFAULT:
            continue
        given = True
        raw_draw, across = effective_draw(errand, configuration, table) if table is settings else (None, True)
        drawing = drawn_names(raw_draw, across=across)
        for spec in set_entries(wanted, f"{errand.path}: {at}.sets"):
            if drawing is not None and spec.name not in drawing:
                why = f"[plot].draw: {', '.join(drawing)}" if isinstance(raw_draw, list) else f"no draw set: defaulting to {TOTALITY}"
                lines.append(f"set {spec.name} ({at}): not drawn ({why})")
                continue
            shown = True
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
            batches, notes = set_batches(errand, complete, spec, palette_of(palette))
            roles = batches[0].roles if batches else {}
            look = ", ".join(f"{role} by {q}" for role, q in roles.items())
            names = [*spec.held, *(spec.pages or {}), *(q for c in spec.curves for q in c), *(spec.reference or {})]
            derived_ = [q for q in dict.fromkeys(names) if getattr(errand.quantities.get(q), "derived_from", None)]
            made_from = " and ".join(f"{q} ({errand.quantities[q].derived_from}, part {settings['derived'][q].get('part', 0)})"
                                     for q in derived_)
            lines.append(f"set {spec.name} ({at}): {len(batches)} batch(es), {sum(len(c.members) for c in batches)} "
                         f"curve(s){extra}" + (f", from [plot.derived] {made_from}" if made_from else "")
                         + (f"; {look}" if look else ""))
            for c in batches:
                labels = [_curve_label(errand, m, c.labelled)
                          + (f" (merges {', '.join(leaf.point.name for leaf in m.leaves)}; {m.entry.how})" if isinstance(m, Group) else "")
                          for m in c.members]
                lines.append(f"  {spec.name}/{c.key}" if c.key else f"  {spec.name}")
                lines[-1] += f": {len(c.members)} curve(s): {'; '.join(labels)}"
            lines += [f"  note: {note}" for note in notes]
    lines += _plan_outputs(errand, configuration, complete)
    if given and not shown:
        lines.append(nothing_drawn(errand, configuration, len(complete)))
    elif not shown:
        page_groups, curve_groups = axes_of(configuration)
        by: dict[str, list] = {}
        for m in complete:
            by.setdefault("_".join(group_tag(errand.quantities, g, m.point.choice) for g in page_groups), []).append(m)
        lines.append(f"no sets: {len(by)} batch(es) by plot_points ({', '.join(g[0] for g in page_groups) or 'none'})")
        for key, members in by.items():
            lines.append(f"  {key or '(one batch)'}: {len(members)} curve(s): "
                         + "; ".join(_curve_label(errand, m, curve_groups) for m in members))
    return lines


def sheet(errand, figure: Figure, todo: list[Page], say) -> int:
    """A sheet figure (V89): in each set (V164), the drawn pages its globs name (by their names in the set), in
    their order, tiled `columns` wide by framework/painter/figures/layout.py into plots/<set>/sheets/
    <name>.pdf, and its .png rendered from that PDF (V102). A set none of its globs names is passed over; 1 when no set has its pages, or one has
    some of them only, or it could not be made."""
    module = plugins.load(heimdall_root() / "framework" / "painter" / "figures" / "layout.py", "layout")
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
    """plots/index.html (V164, V601): every set drawn there, linked to its index.html and to its statistics'
    summary.html (V199), in the one shell."""
    from documents import html as dhtml
    from stats import folders as stat_folders
    rows, measured = [], stat_folders.found(plots.parent / "statistics")
    for folder in sorted(p for p in plots.iterdir() if p.is_dir()) if plots.is_dir() else ():
        links = [("pages", f"{folder.name}/index.html")] if (folder / "index.html").is_file() else []
        summary = stat_folders.summary_of(measured[folder.name]) / "summary.html" if folder.name in measured else None
        if links and summary is not None and summary.is_file():
            links.append(("statistics", "../" + summary.relative_to(plots.parent).as_posix()))
        if links:
            rows.append((folder.name, links))
    if not rows:
        return None
    index = plots / "index.html"
    crumbs = [(part, "") for part in title.split(" · ")]
    index.write_text(dhtml.gallery(title, [("", rows)], plots, _shell_meta(crumbs, [])), encoding="utf-8")
    return index


def _ranges_of(page: Page) -> Path:
    return page.config.with_name(page.config.name + ".ranges.json")


def _computed(todo: list[Page]) -> dict[str, str]:
    """Each page's numbers from the engine (round 23), in this process, each file read once: Page.computed, its
    ranges (Page.ranges) and ranges.json and stats.json beside its document, as Paint wrote them. A page the
    engine refuses (explicit ends that leave no range) is left without; {its name: why}."""
    from painter.engine import load, page as engine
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
    from painter.draw.pool import Outcome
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
    from painter.draw import pool
    from painter.draw.graph import Graph
    settings = plot_figures.drawing_settings(errand.plot)
    jobs = [job for p in passes for job in p.jobs]
    say.step("draw", sum(job.pages for job in jobs), "page")     # one row for every kind drawn (W2)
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
    from painter.draw.graph import Pass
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
    batches: dict[str, list[Page]] = {}                        # a page set: one folder of pages (a batch's, or a figure's in it)
    for page in todo:
        batches.setdefault(page.name.rpartition("/")[0], []).append(page)
    listed = mpl().jobs(batches, plot_figures.drawing_settings(errand.plot), group)

    def finish(outcome) -> int:
        failed = len(refused) + mpl().said_of(listed, outcome, len(batches), say, page_log)
        cut = {id(page) for job, page in listed if job.id in outcome.stopped}
        for (root, set_), pages_ in groups.items():
            drawn = [p for p in pages_ if p in todo and any(p.output.with_name(f"{p.output.name}.{f}").is_file() for f in FORMATS)]
            if drawn:
                write_index(root, f"{title} · {set_}" if set_ else title, [(p.batch, p.rel, p.output) for p in drawn])
            if not any(id(p) in cut for p in pages_):
                say.cleared.discard(set_ or "")
        for root in {root.parent for root, set_ in groups if set_ and root is not None}:
            write_sets_index(root, title)                  # V164: plots/index.html, every set drawn there
        return failed
    return Pass([job for job, _ in listed], finish)
