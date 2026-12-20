"""`heimdall u-res report`: a quick, informal report of one or more runs' pages and numbers, for colleagues or a
supervisor, made only when asked (rank 4). This module builds it; its sources and recipes are report_sources', the
plan report_plan's, its tree and inputs report_fill's, and the documents engine renders it (round 57, V600).

* **Drawn for itself** (V211): what a source has not drawn or measured (or drew as PNG alone), and every section
  with `plot = {…}`, is drawn by plot.draw and measure.measure from the source's plot document into the report's
  cache, .cache/<A>/reports/<its place>/.drawn/; the source's results/ and records/ are only read.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

from documents import typeset

from plots import measure
from plots import plotdoc
from plots import progress
from reports import report_fill
from plots import statstable
from plots import plot as plotting
from plots import plot_checks
from core.primitives.errors import HeimdallError
from core.primitives.paths import heimdall_root, results_root
from reports.report_fill import _sha, _stat
from reports.report_plan import Plan, _drawing_name, _key, _section, drawings_root
from reports.report_sources import looked
from core.errand.sweep_sets import TOTALITY, named_sets, totality
from core.tools.tools_point import RunFolders


def _drawing_code() -> list[str]:
    """What a drawing is drawn by: the plot stage's code, the engine's and mpl's (round 24: no program), stats' code and
    style, the pool's, and the look's schema (round 42 P0.3)."""
    framework = heimdall_root() / "framework3"
    style = framework / "schemas" / "style"
    files = [framework / "plots" / "plot.py", framework / "core" / "primitives" / "labels.py",
             *sorted((framework / "painter").rglob("*.py")), *sorted(style.glob("*.toml")),
             *sorted((framework / "stats").rglob("*.py")), *sorted((framework / "stats").rglob("*.toml")),
             framework / "schemas" / "look.toml"]
    return [_sha(f) for f in files if f.is_file()]


def _drawing_key(drawing, doc, settings: dict, members: list, code: list[str]) -> str:
    """A drawing's stamp (drawn.key): its document, its [plot] and [stats] as drawn, the sets wanted, its points' YODAs,
    the resolved looks, stats' and the house's plot style (round 42 P0.3: a house style.toml, its [stats] branch, or
    stats/style.toml moves it), and the drawing's code."""
    from plots import plot_style
    looks = json.dumps([plot_style.stats_look(doc.stats), plot_style.house_style()], sort_keys=True, default=str)
    return _key(_sha(drawing.source.folder / plotdoc.FILE), json.dumps([settings, doc.stats], sort_keys=True, default=str),
                looks, *drawing.sets, "|", *drawing.measured,
                *(f"{m.point.name}:{m.recorded}:{_stat(m.yoda)}" for m in members), *code)


def _draw_for(plan: Plan, say, should_stop=None) -> bool:
    """Each drawing the report asks for (P6): the source's plot document loaded with its outputs sent to the
    drawing's folders, its [plot] with the look over it, drawing only the sets wanted, in pdf and png, its compare,
    sheet and statistic figures left out (the report shows a run's compare pages as drawn); its pages listed
    (plot.listed, no numbers), then the sets' numbers computed and their drawing listed (measure.listed), a drawing
    after another; then every drawing's jobs drawn in one pass (plot.run_stages, round 41 P4.4), their groups
    `report:<drawing>:plot:<set>` and `…:stats:<set>`. Drawn again only when its document, its points' YODAs, the look,
    the sets or the drawing's code changed (its stamp, drawn.key, `_drawing_key`, written once every group of it is
    whole); a drawing no section asks for any more is removed. The source's results/ and records/ are only read.
    `should_stop`: a run's stop, which ends the pass (its drawings unstamped, drawn again by the next build). Whether
    it was stopped."""
    from painter.draw.graph import Pass

    from plots import plot_data
    say = progress.of(say)
    root = drawings_root(plan)
    code = _drawing_code() if plan.drawings else []
    stages, owners, keys, errand = [], [], {}, None
    for drawing in plan.drawings:
        source = drawing.source
        drawing.folder = folder = root / _drawing_name(drawing)
        folders = RunFolders(source.assignment, folder / "records", folder / "results", folder / "work")
        doc, configuration, members = plotdoc.load(source.folder / plotdoc.FILE, folders=folders)
        settings = looked(doc.plot or {}, drawing.look)
        wanted = [*drawing.sets, *drawing.measured]
        if "sets" in settings and TOTALITY in wanted and TOTALITY not in named_sets(settings["sets"]):
            settings["sets"] = {TOTALITY: totality(configuration, members), **named_sets(settings["sets"])}
        figures = {k: t for k, t in (settings.get("figures") or {}).items()
                   if not isinstance(t, dict) or t.get("class") not in ("compare", "sheet", "view")}
        settings = {**{k: v for k, v in settings.items() if k not in ("figures", "draw")}, **({"figures": figures} if figures else {})}
        settings["output"] = {**(settings.get("output") or {}), "formats": ["pdf", "png"]}
        doc.plot = settings
        doc.stats = {k: v for k, v in (doc.stats or {}).items() if k not in drawing.look}
        key = _drawing_key(drawing, doc, settings, members, code)
        stamp = folder / "drawn.key"
        if stamp.is_file() and stamp.read_text(encoding="utf-8") == key and drawing.results.is_dir():
            continue
        stamp.unlink(missing_ok=True)
        shutil.rmtree(drawing.results, ignore_errors=True)
        say(f"report: drawing {drawing.describe()}")
        plot_checks.validate(doc)
        group, logs = f"report:{folder.name}", plot_data.logs_of(members)
        token = plot_data._LOGS.set(logs)
        try:
            if drawing.sets:
                drawn = replace(doc, plot={**settings, "draw": list(drawing.sets)})
                plot_checks.check_figures(drawn, configuration)
                plot_checks.check_texts(drawn, members)
                plot_data.say_left(drawn, say)
                stages.append(replace(plotting.listed(drawn, configuration, members, say, group=f"{group}:plot"), logs=logs))
                owners.append(drawing)
            if drawing.measured:
                plot_checks.check_figures(doc, configuration)
                plot_data.say_left(doc, say)
                stages.append(replace(measure.listed(doc, configuration, members, say, picked=list(drawing.measured),
                                                     group=f"{group}:stats"), logs=logs))
                owners.append(drawing)
        finally:
            plot_data._LOGS.reset(token)
        drawing.failed, keys[folder.name], errand = 0, key, errand or doc
    seen = []                                         # the pass's outcome, for the groups left incomplete
    ran = plotting.run_stages([*stages, plotting.Stage([Pass([], lambda outcome: seen.append(outcome) or 0)])], errand,
                              say, should_stop) if stages else []
    for drawing, failed in zip(owners, ran):
        drawing.failed += failed
    for drawing in {id(d): d for d in owners}.values():
        cut = any(g.startswith(f"report:{drawing.folder.name}:") for g in seen[0].incomplete)
        if drawing.failed:
            say(f"report: {drawing.failed} page(s) of {drawing.source.address} could not be drawn for the report: {drawing.logs}")
        elif cut:                                     # a drawing said failed above (a page, a view)
            say(f"report: {drawing.source.address}: not all of its drawing was made; drawn again by the next build")
        else:
            (drawing.folder / "drawn.key").write_text(keys[drawing.folder.name], encoding="utf-8")
    names = {_drawing_name(d) for d in plan.drawings}
    for old in (p for p in root.iterdir() if p.is_dir() and p.name not in names) if root.is_dir() else ():
        shutil.rmtree(old)
    return bool(seen and seen[0].stopped)


def _settle(plan: Plan) -> None:
    """Once drawn (P6): each section that waited for a drawing resolved again from what was drawn, and one that is
    optional and came to nothing left out, and said."""
    base = plan.recipe.parent if plan.recipe else Path.cwd()
    kept = []
    for section in plan.sections:
        if section.waiting():
            section, why = _section(section.spec, section.found, section.at, base, plan.drawings)
            if section is None:
                plan.left.append(why)
                continue
        kept.append(section)
    plan.sections = kept


def _pages_of(pdf: Path) -> int:
    try:
        done = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return 0
    found = re.search(r"^Pages:\s+(\d+)", done.stdout, re.M)
    return int(found[1]) if found else 0


#: What a report says when its engine's TeX is not here and pdflatex's is (as the summary does, round 43).
FALLBACK = ("report: report.pdf typeset by pdflatex: lualatex, the default engine, lacks its LuaTeX here (heimdall u-env "
            "stack doctor says what)")


def _typeset(folder: Path, engine: str, pdf: Path, phase) -> None:
    """The report's TeX project (its folder's main.tex) typeset as a drawing job (round 41 P4.4, W1; round 57 P2.1):
    latexmk with `engine` in its folder (documents/typeset.py, the one typesetter), then its PDF copied to `pdf`, one
    `cmd` job in a pass of its own through the command's pool; `phase()` as it begins. A failure is a ValueError with the
    log's first error (typeset.failure)."""
    from painter.draw import pool
    from painter.draw.graph import Graph, Job
    job = Job("report:typeset", "cmd", ((typeset.argv(engine, "main.tex"), str(folder)),
                                        (["cp", str(folder / "main.pdf"), str(pdf)], None)),
              writes=(folder / "main.pdf", pdf), group="report", label="report")
    phase()
    outcome = pool.run(Graph([job]), workers=1)
    why = outcome.failed.get(job.id)
    if why is not None:
        raise ValueError(f"{engine} could not lay out the report: {typeset.failure(folder / 'main.log', why[0])}")


def _project_key(files: dict[str, str], date: str, shas: dict[str, str]) -> str:
    """What the report's PDF is made from: its project's files (the day it was built left out) and its files' sha256."""
    return _key(*(f"{name}:{text.replace(date, '') if date else text}" for name, text in sorted(files.items())),
                *(f"{rel}:{sha}" for rel, sha in sorted(shas.items())))


def report_look(accent: str) -> dict:
    """The report's statistics' look (W8): stats' defaults (framework/stats/style.toml), their colours and maps the
    report's own, palettes.toml's [report], its accent [report] accent's: as before round 57."""
    from plots import look
    from core.primitives.palettes import load as load_palettes
    report, base = load_palettes().report, look.defaults("stats")
    colours = {key: report["grid" if key == "gridline" else key] for key in base["colours"]}
    maps = {"map": report["scale"], "ratio_map": report["ratio"]}
    return {**base, "colours": {**colours, "accent": accent}, "summary": {**base["summary"], **maps}}


def build(plan: Plan, say=print, should_stop=None) -> list[Path]:
    """The report, into plan.out (P6; round 57 on the documents engine, V600): first what it draws for itself, into its
    cache (_draw_for); then its figures copied into figures/ (each with its PNG and its data), its sets' numbers into
    stats/, its tools' files into tools/ (report_fill), the tree filled; index.html, the tree as one page in the shell;
    tex/, its TeX project (documents/tex.py, its `figures` a link to figures/), typeset by latexmk into report.pdf.
    Only what changed is copied or drawn again (`.stamps.json`, a drawing's drawn.key), the PDF typeset again only when
    its project or a file it shows changed, and what no section holds any more is removed. The files made; none when
    `should_stop` (a run's stop) cut its drawing, which the next build draws again."""
    from documents import blocks
    from documents import html as dhtml
    from documents import model as dm
    from documents import project as dproject
    from documents import tex as dtex

    from core.primitives.paths import find_work
    out = plan.out
    for place in (results_root(), *(s.folder for s in plan.sources)):
        if out.resolve().is_relative_to(Path(place).resolve()):
            raise HeimdallError(f"a report is never built into results/: {out}", hint="leave -o out (reports/ mirrors results/), or name another folder")
    if _draw_for(plan, say, should_stop):
        say("report: stopped while drawing; the next build draws it again")
        return []
    _settle(plan)
    if plan.drawn():
        raise HeimdallError(f"{len(plan.drawn())} figure(s) or part(s) were not drawn for the report", where=str(drawings_root(plan)),
                       hint="the lines above say why")
    out.mkdir(parents=True, exist_ok=True)
    books = report_fill.Books(out)
    say = progress.of(say)
    figures = sum(len(g.figures) for s in plan.sections for g in s.grids)
    say.step("report", figures, "figure")
    tree, inputs = report_fill.fill(books, plan, say)
    books.prune()
    tools = sum(len(s.given) for s in plan.sections)
    say(f"report: {figures} figure(s)" + (f" ({books.data} with their data, a CSV each)" if books.data else "")
        + f", {books.copied} file(s) copied or written; "
        f"{sum(len(s.parts) for s in plan.sections)} statistics part(s), {books.drawn} drawn"
        + (f"; {tools} tool configuration(s)" if tools else ""))
    look = report_look(plan.look.accent)
    inputs.meta["colours"] = look["colours"]
    filled = blocks.fill(tree, inputs)
    shown = dm.shown(tree, filled)
    scale = statstable.summary().scale.Scale(look)
    engine = shown.layout["engine"]
    if typeset.missing(engine) and engine != "pdflatex" and not typeset.missing("pdflatex"):
        say(FALLBACK)
        engine = "pdflatex"
    folder, pdf = out / "tex", out / "report.pdf"
    (out / "report.tex").unlink(missing_ok=True)                    # the report's TeX before round 57
    made = [out / "index.html"]
    if typeset.missing(engine):
        say(f"report: no report.pdf: {', '.join(typeset.missing(engine))} not here for {engine} (heimdall u-env stack "
            "doctor says what); index.html is")
        pdf.unlink(missing_ok=True)
    else:
        files = dtex.project(shown, filled, scale, engine, views=out / report_fill.FIGURES)
        key = _project_key(files, inputs.meta["date"], books.shas) + engine
        stamp = books.old.get("report.pdf")
        if stamp and stamp.get("key") == key and pdf.is_file() and (folder / "main.tex").is_file():
            books.new["report.pdf"] = stamp
            say(f"report: report.pdf unchanged ({_pages_of(pdf)} pages)")
        else:
            work = find_work()
            dproject.write(folder, files, notes=work / "notes" / "report" if work is not None else None,
                           views=out / report_fill.FIGURES)
            try:
                _typeset(folder, engine, pdf, lambda: say.count("report", figures, phase="typesetting"))
            except ValueError as error:
                raise HeimdallError(str(error), where=str(folder / "main.tex"), hint=f"its log: {folder / 'main.log'}") from None
            books.new["report.pdf"] = {"key": key}
            say(f"report: report.pdf, {_pages_of(pdf)} page(s)")
        made.insert(0, pdf)
    page = dhtml.render(shown, filled, scale, out, typeset.pages(folder) if pdf.is_file() else {},
                        "report.pdf" if pdf.is_file() else "")
    (out / "index.html").write_text(page, encoding="utf-8")
    books.save()
    for why in plan.left:
        say(f"report: left out: {why}")
    say.end("report", f"report: {', '.join(p.name for p in made)} in {out}")
    return made
