"""The plot stage: one page per `plot_points` cell and object, drawn by Paint (rank 4).

doc:plots, doc:paint. After the points, from the complete ones:

* the objects are the 1D objects of the points' YODA product (not /RAW, /TMP or the run counters),
  narrowed by [plot].objects globs;
* the sweep is merged into one ROOT file, results/…/plots/root/<configuration>.root: a directory
  per point, raw entries included (so Paint can void by min_entries) and points.json inside. It is
  rebuilt only when a point's YODA changes, and it is what the pages read;
* titles and axis labels come from the analysis's Rivet .plot file (one label source, v1's D9), under
  a figure's own ([plot.figures.<figure>], V80); every text is LaTeX (V65), and may cite the points (V66):
  {cell}, {q:<quantity>} (a value's label), and what the tools' folders give ({opt:ETMIN}: Rivet's);
* reference data are drawn only through the explicit [plot.data].map (L18);
* one Paint config per page, records/…/plots/[<page>/]<object>.toml, drawn to
  results/…/plots/root/[<page>/]<object>.<fmt>; the mpl backend writes results/…/plots/mpl/, and
  backend = ["root", "mpl"] writes both from the same pages;
* the style is src/Apps/Paint/base.toml, which Paint reads itself; a page's [style] holds only
  what is changed over it: Himinbjorg's style.toml, the work dir's style.toml, the
  [plot].style_file, then [plot]'s look keys, then its figure's, each checked against base.toml's
  keys and types.
"""

from __future__ import annotations

import fnmatch
import html
import json
import os
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import tomli_w

from . import plugins, progress, schema
from .errors import HeimdallError
from .labels import tlatex
from .paths import apps_dir, heimdall_root, results_root
from .statstable import STATISTIC_COLUMNS, bars_wanted, statistics_of
from .sweep import group_tag
from .sweep_sets import Group, chosen_points, set_cells, set_entries
from .plot_figures import (
    BACKENDS, DEFAULT, FORMATS, Figure, PAINT_BATCH, Page, _matches, backend, backends, by_class, figures, formats_of)
from .plot_style import base_style, chosen, errand_style, for_root, look_of, merge_style, palette_of, style_of
from .plot_data import _LOGS, convert, drawable, failure_log, logs_of, recorded, root_name, say_left
from .plot_checks import _curve_label, _errand_shown, axes_of, compared, page_settings
from .plot_pages import compare_pages, layered, pages


# ── page statistics (V160): Paint's numbers, as it draws the page ──────────────────────────────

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


def _shown(value: float) -> str:
    return "–" if value != value else f"{value:.3g}"


def _with_statistics(todo: list[Page]) -> None:
    """legend.metric (V160): each curve's legend entry gains its number, from the statistics the engine wrote
    (`_computed`), in the page document every backend draws from."""
    asked = [p for p in todo if p.metric and not p.document["page"].get("heatmap")]
    for page in asked:
        rows = _rows_with(page, page.metric)
        if not rows:
            continue
        page.plain = [c["label"] for c in page.document["curve"]]
        for curve, row in zip(page.document["curve"], rows):
            if not row["is_reference"]:
                curve["label"] = f"{curve['label']} ({metric_label(page.metric)} {_shown(row[page.metric])})"
        page.config.write_text(tomli_w.dumps(for_root(page.document)), encoding="utf-8")


def metric_pages(errand, figure: Figure, todo: list[Page], where: Path) -> list[Page]:
    """A metric figure's pages (V160): per cell and object its globs match among the drawn defined pages,
    the page's curves (its own reference curve left out) as bins 1, 2, …, labelled by the curves' labels, y
    their `metric` against the page's reference; `sort`: the smallest first. A Scatter2D per page, as a
    scan figure's (derive.scatter), into .cache/…/statistic/<name>/, converted for Paint; drawn into the page's
    set's statistics/<set>/figures/<backend>/<cell>/<name>/<object> (V164)."""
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
        root = convert(where / f"{stem}.yoda", where / f"{stem}.root") if "root" in backends(errand.plot) else None
        reference = rows[0]["reference"]
        compared = "" if figure.metric == "area" else f" against {reference}"
        table = layered(layered({"axes": {"y": {"label": f"{metric_label(figure.metric)}{compared}"}, "x": {"label": ""}}},
                                figure.table),
                        {"ratio": {"show": False}, "curves": {"normalise": False, "void_empty": False, "min_entries": 0},
                         "axes": {"auto_range": False}})
        folder = page.numbers / "figures" if page.numbers else page.root
        name = f"{page.set}/figures/{rel}" if page.set else f"figures/{rel}"
        settings_page, override = page_settings(errand.plot, page.object, name, folder / "root" / rel, False, child=table,
                                                own_ranges=True)    # [plot]'s ranges are for its own pages
        settings_page.update({"markers": True, "x_labels": [r["curve"] for r in kept], "logx": False, "logy": False})
        layer = merge_style(style, look_of(override))
        document = {"page": settings_page, "style": layer,
                    "curve": [{"yoda": str(where / f"{stem}.yoda"), "path": path, **({"file": str(root)} if root else {}),
                               "object": root_name(path),
                               "label": metric_label(figure.metric)}]}
        config = where / f"{stem}.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        document_root = for_root(document)
        document_root["page"]["x_labels"] = [tlatex(label) for label in settings_page["x_labels"]]
        config.write_text(tomli_w.dumps(document_root), encoding="utf-8")
        made.append(Page(name, config, folder / "root" / rel, cell=page.cell, object=f"/statistic/{figure.name}",
                         document=document, overrides={k for k, v in override.items() if v != DEFAULT},
                         style=style_of(layer, base=base), set=page.set, rel=rel, root=folder))
    return made


def _paint(paint: Path, configs: list[Path], mode: list[str] = (), sets: dict[str, str] | None = None,
           counted=None, warned: list[str] | None = None) -> dict[str, tuple[bool, str]]:
    """Paint on many pages, PAINT_BATCH per process (V64): each config's (ok, why). A batch with a failed page
    leaves its output's digest in the drawing's log folder (V204), <set>.root.log for each set its pages are of
    (`sets`: config → set), and a failed page's why names it. Paint's stdout is read as it writes, a JSON line a
    page, and `counted(n)` hears the pages done so far (a one-page batch, when it ends); its stderr goes to a
    temporary file, so neither pipe can block. `warned` gathers what Paint warns of ("warn: …" on its stderr), a page's
    drawing all the same."""
    outcomes: dict[str, tuple[bool, str]] = {}
    for number, start in enumerate(range(0, len(configs), PAINT_BATCH), 1):
        batch = [str(c) for c in configs[start:start + PAINT_BATCH]]
        done = _paint_batch(paint, batch, mode, start, counted)
        if warned is not None:
            warned += [line[len("warn: "):] for line in done.stderr.splitlines() if line.startswith("warn: ")]
        if len(batch) == 1:
            outcomes[batch[0]] = (done.returncode == 0, _why(done) if done.returncode else "")
        else:
            for line in done.stdout.splitlines():
                if line.startswith("{"):
                    entry = json.loads(line)
                    outcomes[entry["page"]] = (entry["ok"], entry["error"])
            for config in batch:                              # a crash leaves the rest without a line
                outcomes.setdefault(config, (False, _why(done)))
        failed = [c for c in batch if not outcomes[c][0]]
        for set_ in dict.fromkeys((sets or {}).get(c, "") or "pages" for c in failed):
            log = failure_log(f"{set_}.root", done.stdout + done.stderr,
                              {"tag": "Paint", "batch": number, "pages": len(batch), "exit": done.returncode}, append=True)
            for config in (c for c in failed if ((sets or {}).get(c, "") or "pages") == set_ and log is not None):
                ok, why = outcomes[config]
                outcomes[config] = (ok, f"{why} (Paint's output: {log})")
        if counted is not None and (len(batch) == 1 or done.counted < len(batch)):   # one page, or a crash's rest
            counted(start + len(batch))
    return outcomes


def _paint_batch(paint: Path, batch: list[str], mode, before: int, counted) -> subprocess.CompletedProcess:
    """One Paint process on a batch: its stdout read line by line (`counted(before + pages)` at each page's JSON
    line), its stderr into a temporary file; what `subprocess.run` would give."""
    import tempfile
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as err:
        proc = subprocess.Popen([str(paint), *batch, *mode], stdout=subprocess.PIPE, stderr=err, text=True,
                                encoding="utf-8", errors="replace")
        lines, pages = [], 0
        try:
            for line in proc.stdout:
                lines.append(line)
                if counted is not None and len(batch) > 1 and line.startswith("{"):
                    pages += 1
                    counted(before + pages)
        except BaseException:                        # a stop: Paint ends with its batch, never left drawing alone
            proc.terminate()
            proc.wait()
            raise
        code = proc.wait()
        err.seek(0)
        done = subprocess.CompletedProcess(proc.args, code, "".join(lines), err.read())
        done.counted = pages                         # the pages counted as their lines came
        return done


def _why(done: subprocess.CompletedProcess) -> str:
    if done.returncode < 0 or done.returncode > 128:
        return f"Paint crashed (signal {abs(done.returncode) % 128})"
    for line in reversed((done.stderr + done.stdout).splitlines()):
        if line.strip() and not set(line.strip()) <= set("=-#"):
            return line.strip()[-200:]
    return f"exit {done.returncode}"


def write_index(where: Path, title: str, pages: list[tuple[str, str, Path]]) -> Path:
    """V70: <where>/index.html, the ROOT pages, as mpl's index is: a section per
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


def for_backend(page: Page, name: str) -> Page:
    """The page as another backend draws it: into its set's <name>/ instead of Paint's root/ (V164)."""
    return replace(page, output=page.root / name / page.rel) if page.root else page


def _run_name(errand, configuration) -> str:
    from .config_imports import run_name
    return run_name(errand, configuration) if hasattr(configuration, "run_folder") else errand.name


def _preset_given(errand, name: str) -> set[str]:
    from .config_imports import preset_given
    return preset_given(errand, name)


def draw(errand, configuration, plans, say, fallback: list | None = None) -> int:
    """The plot stage: Paint on every page, then any other backend on the same pages; it measures nothing (the stats
    stage does: measure.py). Returns the number of pages that failed, summed over the backends. Compare figures are
    the job's, drawn once it has drawn its configurations (draw_compares). A failed program's output is logged in records/<A>/<E>/<R>/logs/plot/ (V204).
    `say`: a progress.Reporter, whose steps are the stage's blocks, or a function of one line. `fallback`: a list, for a
    report's drawing (G6): each page Paint failed on is drawn by FALLBACK when Paint read it (its ranges written), and
    listed (set, page, why) either way."""
    say = progress.of(say)
    say_left(errand, say)
    token = _LOGS.set(logs_of(plans))
    try:
        return _draw_stage(errand, configuration, plans, say, fallback)
    finally:
        _LOGS.reset(token)


def _draw_stage(errand, configuration, plans, say, fallback=None) -> int:
    if not errand.plot:
        return 0
    paint = apps_dir() / "Paint.exe"
    if not paint.exists():
        raise HeimdallError(f"{paint} is not built", hint="heimdall build --framework")
    _, other = drawable(plans)
    if other:                                        # V158: drawn as recorded, and named
        names = ", ".join(p.point.name for p in other[:4]) + (", …" if len(other) > 4 else "")
        say(f"plot: {len(other)} point(s) ran with other inputs than the config gives now ({names}): drawn as "
            f"recorded; heimdall run … --why says what changed")
    notes: list[str] = []
    todo = pages(errand, configuration, plans, notes)
    for note in dict.fromkeys(notes):                # V163: an axis a set pages by itself, a reference that matched nothing
        say(f"plot: {note}")
    failed = _draw(errand, paint, todo, f"{_run_name(errand, configuration)} · {configuration.folder}", say,
                   fallback=fallback) if todo else 0
    if not todo:
        say("plot: no complete point has a YODA product to draw")
    for figure in by_class(errand)["sheet"] if todo else ():
        failed += sheet(errand, figure, todo, say)
    return failed


def draw_compares(errand, configuration, plans, say, done: set, others=None) -> int:
    """The compare figures (V83) that name this configuration and are not in `done` (the names a job has drawn,
    added to as each is): each drawn once all of its configurations have complete points, else said to wait.
    `others(key)`: another configuration's plans, for an errand file (a plot document has its own). The pages that
    failed."""
    if not errand.plot or not by_class(errand)["compare"]:
        return 0
    say = progress.of(say)
    paint = apps_dir() / "Paint.exe"
    if not paint.exists():
        raise HeimdallError(f"{paint} is not built", hint="heimdall build --framework")
    token = _LOGS.set(logs_of(plans))
    failed = 0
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
            failed += _draw(errand, paint, made, f"{_errand_shown(errand)} · {figure.name}", say)
    finally:
        _LOGS.reset(token)
    return failed


#: What each figure class makes, and where, for --plan (V170).
def _plan_outputs(errand, configuration, complete: list) -> list[str]:
    """--plan's lines for what else a drawing makes (V170): where its pages go, its figures, its statistics, and
    the runs drawn together."""
    settings = errand.plot or {}
    lines = []
    if complete:
        here = complete[0].folders
        lines.append(f"pages ({', '.join(backends(settings))}; {', '.join(formats_of(settings))}): {here.plots}/<set>/<backend>/; "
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
    their order, tiled `columns` wide by framework/plot/figures/layout.py into plots/<set>/<backend>/sheets/
    <name>.pdf, and its .png rendered from that PDF (V102), for Paint's pages and mpl's (mkhtml lays its files
    out its own way). A set none of its globs names is passed over; 1 when no set has its pages, or one has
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
        for name in (n for n in backends(errand.plot) if n in ("root", "mpl")):
            drawn = [p if name == "root" else for_backend(p, name) for p in chosen_pages]
            files = {fmt: [Path(f"{p.output}.{fmt}") for p in drawn] for fmt in formats_of(errand.plot)}
            try:
                formats = module.tile(files, chosen_pages[0].root / name / "sheets" / figure.name, columns)
            except ValueError as error:
                say(f"plot: {where} ({name}): {error}")
                return 1
            made += [f"{name}: {', '.join(formats)}"] if formats else []
        say(f"plot: {where}, {len(chosen_pages)} page(s) in {columns} column(s)"
            + (f" ({'; '.join(made)})" if made else ": no pdf or png to tile"))
        tiled += 1
    if not tiled:
        say(f"plot: sheet {figure.name}: '{figure.table_pages[0]}' names no page drawn here")
        return 1
    return 0


def _clear(folder: Path) -> None:
    """A set's backend or statistics folder before it is drawn again (V164): it holds its last drawing alone.
    Only ever under results/."""
    if folder.is_dir() and not folder.is_symlink() and folder.resolve().is_relative_to(results_root().resolve()):
        shutil.rmtree(folder)


def write_sets_index(plots: Path, title: str) -> Path | None:
    """plots/index.html (V164): every set drawn there, linked to each backend's index of it and to its statistics'
    summary.html (V199)."""
    rows = []
    for folder in sorted(p for p in plots.iterdir() if p.is_dir()) if plots.is_dir() else ():
        links = [f'<a href="{html.escape(folder.name)}/{b}/index.html">{b}</a>' for b in BACKENDS
                 if (folder / b / "index.html").is_file()]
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


#: The backend that draws a page Paint read but failed to draw, for a report (G6), and what a report says of it.
FALLBACK = "mpl"
FELL_BACK = "drawn by mpl: Paint failed on this page"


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


def _draw(errand, paint: Path, todo: list[Page], title: str, say, fallback: list | None = None) -> int:
    """Paint on these pages, then the other backends on the same pages, an index each (V164: plots/<set>/<backend>/,
    cleared first). `fallback`: see draw."""
    say = progress.of(say)
    names = backends(errand.plot)
    others = [n for n in names if n != "root"]
    # The engine computes every page's numbers (round 23); one Paint for many pages (V64) draws them (root).
    rescue = fallback is not None and "root" in names
    refused = _computed(todo)
    failed = 0
    if "root" not in names:                                  # Paint says a refused page's why when it draws
        for name, why in refused.items():
            failed += 1
            say(f"plot: {name} failed: {why}")
    groups: dict[tuple, list[Page]] = {}                     # a set's pages: one folder each
    for page in todo:
        groups.setdefault((page.root, page.set), []).append(page)
    for root, _ in groups:
        for name in names:
            _clear(root / name)
    say.cleared.update(set_ or "" for _, set_ in groups)     # half drawn until this returns (a stop names them)
    _with_statistics(todo)                                   # V160: a legend's numbers, before any backend draws
    if "root" in names:
        say.step("plot (root)", len(todo), "page")
    warned: list[str] = []
    outcomes = _paint(paint, [p.config for p in todo], [], sets={str(p.config): p.set for p in todo},
                      counted=lambda n: say.count("plot (root)", n), warned=warned) if "root" in names else {}
    rescued: list[Page] = []
    for page in todo if "root" in names else ():
        ok, why = outcomes[str(page.config)]
        if page.computed is not None:
            _written(page)                                   # Paint writes its stats.json as it draws: the engine's stay
        if not ok:
            failed += 1
            say(f"plot: {page.name} failed: {why}")
            read = rescue and page.computed is not None
            if read:
                rescued.append(page)
            else:
                page.ranges = {}                             # not drawn by the others either, as before
            if rescue:
                fallback.append((page.set, page.rel, FELL_BACK if read else "Paint did not read it"))
    if "root" in names:
        for line in dict.fromkeys(warned):                  # a page drawn, with what Paint warned of
            say(f"plot (root): {line}")
        where = Path(os.path.commonpath([str(p.config.parent) for p in todo]))  # the documents' folder
        say.end("plot (root)", f"plot (root): {len(todo) - failed} of {len(todo)} page(s) drawn; configs in {where}")
    if "root" in names:
        for (root, set_), pages_ in groups.items():             # V70: the ROOT pages' own index, a set's
            drawn = [(p.cell, p.rel, p.output) for p in pages_ if outcomes[str(p.config)][0]]
            if drawn:
                write_index(root / "root", f"{title} · {set_}" if set_ else title, drawn)
    if others and failed:
        todo = [p for p in todo if p.ranges]                 # a page Paint could not read has no ranges
    for name in others:
        cells: dict[str, list[Page]] = {}                    # a page set: one folder of pages (a cell's, or a merged figure's in it)
        for page in todo:
            cells.setdefault(page.name.rpartition("/")[0], []).append(for_backend(page, name))
        module = backend(name)
        say.step(f"plot ({name})", sum(len(c) for c in cells.values()), "page")
        failed += module.draw(cells, errand.plot, say)
        say.end(f"plot ({name})")                            # its last line, its own
        if getattr(module, "INDEX", False):                  # a backend without its own index.html (V71)
            for (root, set_), pages_ in groups.items():
                drawn = [for_backend(p, name) for p in pages_ if p in todo]
                drawn = [p for p in drawn if any(p.output.with_name(f"{p.output.name}.{f}").is_file() for f in FORMATS)]
                if drawn:
                    write_index(root / name, f"{title} · {set_}" if set_ else title, [(p.cell, p.rel, p.output) for p in drawn])
    if rescued and FALLBACK not in others:                 # G6: a report's page Paint read, by mpl alone
        cells = {}
        for page in rescued:
            cells.setdefault(page.name.rpartition("/")[0], []).append(for_backend(page, FALLBACK))
        say.step(f"plot ({FALLBACK})", len(rescued), "page")
        failed += backend(FALLBACK).draw(cells, errand.plot, say)
        say.end(f"plot ({FALLBACK})")
    for root in {root.parent for root, set_ in groups if set_ and root is not None}:
        write_sets_index(root, title)                      # V164: plots/index.html, every set drawn there
    say.cleared.difference_update(set_ or "" for _, set_ in groups)
    return failed
