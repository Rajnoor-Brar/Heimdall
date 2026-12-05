"""`heimdall u-res report`: a quick, informal report of one or more runs' pages and numbers, for colleagues or a
supervisor, made only when asked (rank 4). This module builds it; its sources and recipes are report_sources', the
plan report_plan's, the placing report_place's, and its LaTeX and HTML report_tex's and report_html's.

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
from datetime import datetime
from pathlib import Path

from . import measure, plotdoc, progress, record
from . import plot as plotting
from . import plot_checks
from .errors import HeimdallError
from .paths import heimdall_root, results_root
from .sweep_sets import TOTALITY, named_sets, totality
from .tools_point import RunFolders
from .report_sources import looked
from .report_plan import Plan, _drawing_name, _key, _section, drawings_root
from .report_place import BUILT, LEFTOVERS, _Build, _place, _sha, _stat
from .report_tex import _tex
from .report_html import _index


def _drawing_code() -> list[str]:
    """What a drawing is drawn by: the plot stage's code, the engine's and mpl's (round 24: no program), stats' code and
    style, the pool's, and the look's schema (round 42 P0.3)."""
    framework = heimdall_root() / "framework"
    files = [framework / "runner" / "plot.py", framework / "runner" / "labels.py",
             *sorted((framework / "plot").rglob("*.py")), *sorted((framework / "plot").rglob("*.toml")),
             *sorted((framework / "stats").rglob("*.py")), *sorted((framework / "stats").rglob("*.toml")),
             *sorted((framework / "draw").glob("*.py")), framework / "schema" / "look.toml"]
    return [_sha(f) for f in files if f.is_file()]


def _drawing_key(drawing, doc, settings: dict, members: list, code: list[str]) -> str:
    """A drawing's stamp (drawn.key): its document, its [plot] and [stats] as drawn, the sets wanted, its points' YODAs,
    the resolved looks, stats' and the house's plot style (round 42 P0.3: a house style.toml, its [stats] branch, or
    stats/style.toml moves it), and the drawing's code."""
    from . import plot_style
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
    from draw.graph import Pass

    from . import plot_data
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
                   if not isinstance(t, dict) or t.get("class") not in ("compare", "sheet", "metric")}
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
                plot_checks.check_figures(measure.measured(doc, list(drawing.measured)), configuration)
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
        elif cut:                                     # a drawing said failed above (a bar graph, a landscape)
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


def _typeset(source: Path, phase) -> None:
    """report.tex made into its PDF as drawing jobs (round 41 P4.4, W1): pdflatex twice in its folder (the contents'
    pages), a `cmd` job a pass, the second needing the first, in a pass of their own through the command's pool;
    `phase(n)` as pass n begins. A failure is a ValueError with the log's first error, as layout.pdflatex says it."""
    from draw import pool
    from draw.graph import Graph, Job
    latex = ((["pdflatex", "-interaction=batchmode", "-halt-on-error", source.name], str(source.parent)),)
    jobs = [Job("report:typeset:1", "cmd", latex, group="report", label="report"),
            Job("report:typeset:2", "cmd", latex, needs=("report:typeset:1",), writes=(source.with_suffix(".pdf"),),
                group="report", label="report")]
    phase(1)
    outcome = pool.run(Graph(jobs), workers=1,
                       say_done=lambda job, state: job.id == "report:typeset:1" and state == "done" and phase(2))
    why = next((outcome.failed[job.id] for job in jobs if job.id in outcome.failed), None)
    if why is not None:
        log = source.with_suffix(".log")
        text = log.read_text(errors="replace", encoding="utf-8") if log.is_file() else why[1]
        errors = [line for line in text.splitlines() if line.startswith("!")]
        raise ValueError(f"pdflatex could not lay out the report: {errors[0] if errors else why[0]}")


def build(plan: Plan, say=print, should_stop=None) -> list[Path]:
    """The report, into plan.out (P6): first what it draws for itself, into its cache (_draw_for); then
    figures/ (each figure copied as drawn, its PNG beside it), stats/ (the chosen statistics and bar graphs, drawn
    from each source's statistics.csv, or the numbers measured for it), report.tex (A4, naming only files in the
    folder), report.pdf (pdflatex, twice: the contents) and index.html. Only what changed is copied or drawn again
    (`.stamps.json`, a drawing's drawn.key), and what no section holds any more is removed. The files made; none when
    `should_stop` (a run's stop) cut its drawing, which the next build draws again."""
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
    books = _Build(out)
    say = progress.of(say)
    say.step("report", sum(len(g.figures) for s in plan.sections for g in s.grids), "figure")
    placed, method = _place(books, plan, say)
    books.prune()
    figures = sum(len(g.figures) for s in plan.sections for g in s.grids)
    tools = sum(len(s.given) for s in plan.sections)
    say(f"report: {figures} figure(s)" + (f" ({books.data} with their data, a CSV each)" if books.data else "")
        + f", {books.copied} file(s) copied or written; "
        f"{sum(len(s.parts) + len(s.bars) for s in plan.sections)} statistics part(s), {books.drawn} drawn"
        + (f"; {tools} tool configuration(s)" if tools else ""))
    text = _tex(plan, placed, method, out)
    key = _key(text, *(f"{rel}:{sha}" for rel, sha in sorted(books.shas.items())))
    source, pdf = out / "report.tex", out / "report.pdf"
    made = [source, out / "index.html"]
    stamp = books.old.get("report.pdf")
    revision = record.git_state(heimdall_root()).get("revision", "")[:12]
    when = f"on {datetime.now().strftime('%Y-%m-%d %H:%M')}" + (f", Heimdall {revision}" if revision else "")
    if stamp and stamp.get("key") == key and pdf.is_file() and source.is_file():
        books.new["report.pdf"] = stamp
        say(f"report: report.pdf unchanged ({_pages_of(pdf)} pages)")
        made.insert(0, pdf)
    else:
        source.write_text(text.replace(BUILT, when), encoding="utf-8")
        if shutil.which("pdflatex"):
            try:
                _typeset(source, lambda number: say.count("report", figures, phase=f"pass {number} of 2"))
            except ValueError as error:
                raise HeimdallError(str(error), where=str(source), hint=f"pdflatex's log: {source.with_suffix('.log')}") from None
            for suffix in LEFTOVERS:
                source.with_suffix(suffix).unlink(missing_ok=True)
            books.new["report.pdf"] = {"key": key}
            say(f"report: report.pdf, {_pages_of(pdf)} A4 page(s)")
            made.insert(0, pdf)
        else:
            say("report: no pdflatex on PATH, so no report.pdf: report.tex compiles anywhere else as it is (Overleaf)")
    _index(plan, placed, method, out)
    books.save()
    for why in plan.left:
        say(f"report: left out: {why}")
    say.end("report", f"report: {', '.join(p.name for p in made)} in {out}")
    return made
