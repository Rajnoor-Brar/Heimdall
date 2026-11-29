"""`heimdall report`: a quick, informal report of one or more runs' pages and numbers, for colleagues or a
supervisor, made only when asked (rank 4). This module builds it; its sources and recipes are report_sources', the
plan report_plan's, the placing report_place's, and its LaTeX and HTML report_tex's and report_html's.

* **Drawn for itself** (V211): what a source has not drawn or measured (or drew as PNG alone), and every section
  with `plot = {…}`, is drawn by plot.draw and measure.measure from the source's plot document into the report's
  cache, .cache/<A>/reports/<its place>/.drawn/; the source's results/ and records/ are only read.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from . import measure, plotdoc, progress, record
from . import plot as plotting
from . import plot_checks, plot_figures
from .errors import HeimdallError
from .paths import apps_dir, heimdall_root, results_root
from .sweep_sets import TOTALITY, named_sets, totality
from .tools_point import RunFolders
from .report_sources import labels, looked
from .report_plan import FALLEN, Plan, _drawing_name, _fell, _key, _section, drawings_root
from .report_place import BUILT, LEFTOVERS, _Build, _layout, _place, _sha, _stat
from .report_tex import _tex
from .report_html import _index


def _drawing_code() -> list[str]:
    """What a drawing is drawn by: Paint as built, the plot stage's code and the backends'."""
    framework = heimdall_root() / "framework"
    files = [framework / "runner" / "plot.py", framework / "runner" / "labels.py",
             *sorted((framework / "plot").rglob("*.py")), *sorted((framework / "plot").rglob("*.toml"))]
    return [_stat(apps_dir() / "Paint.exe"), *(_sha(f) for f in files if f.is_file())]


def _draw_for(plan: Plan, say) -> None:
    """Each drawing the report asks for (P6): the source's plot document loaded with its outputs sent to the
    drawing's folders, its [plot] with the look over it, drawing only the sets wanted, in pdf and png, its compare,
    sheet and statistic figures left out (the report shows a run's compare pages as drawn); its pages drawn
    (plot.draw, no numbers), then the sets' numbers measured (measure.measure). Drawn again only when its document,
    its points' YODAs, the look, the sets or the drawing's code changed (its stamp, drawn.key); a drawing no section
    asks for any more is removed. The source's results/ and records/ are only read."""
    root = drawings_root(plan)
    code = _drawing_code() if plan.drawings else []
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
        if drawing.backends:
            settings["backend"] = list(dict.fromkeys([*plot_figures.backends(settings), *drawing.backends]))
        doc.plot = settings
        doc.stats = {k: v for k, v in (doc.stats or {}).items() if k not in drawing.look}
        key = _key(_sha(source.folder / plotdoc.FILE), json.dumps([settings, doc.stats], sort_keys=True, default=str),
                   *drawing.sets, "|", *drawing.measured,
                   *(f"{m.point.name}:{m.recorded}:{_stat(m.yoda)}" for m in members), *code)
        stamp = folder / "drawn.key"
        if stamp.is_file() and stamp.read_text(encoding="utf-8") == key and drawing.results.is_dir():
            continue
        stamp.unlink(missing_ok=True)
        shutil.rmtree(drawing.results, ignore_errors=True)
        drawing.fallen = []
        say(f"report: drawing {drawing.describe()}")
        plot_checks.validate(doc)
        failed = 0
        if drawing.sets:
            doc.plot = {**settings, "draw": list(drawing.sets)}
            plot_checks.check_figures(doc, configuration)
            plot_checks.check_texts(doc, members)
            failed += plotting.draw(doc, configuration, members, say, fallback=drawing.fallen)
        if drawing.measured:
            doc.plot = settings
            plot_checks.check_figures(measure.measured(doc, list(drawing.measured)), configuration)
            failed += measure.measure(doc, configuration, members, say, picked=list(drawing.measured))
        drawing.failed = failed
        (folder / FALLEN).write_text(json.dumps(drawing.fallen), encoding="utf-8")
        if failed:
            say(f"report: {failed} page(s) of {source.address} could not be drawn for the report: {drawing.logs}")
        else:
            stamp.write_text(key, encoding="utf-8")
    names = {_drawing_name(d) for d in plan.drawings}
    for old in (p for p in root.iterdir() if p.is_dir() and p.name not in names) if root.is_dir() else ():
        shutil.rmtree(old)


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


def build(plan: Plan, say=print) -> list[Path]:
    """The report, into plan.out (P6): first what it draws for itself, into its cache (_draw_for); then
    figures/ (each figure copied as drawn, its PNG beside it), stats/ (the chosen statistics and bar graphs, drawn
    from each source's statistics.csv, or the numbers measured for it), report.tex (A4, naming only files in the
    folder), report.pdf (pdflatex, twice: the contents) and index.html. Only what changed is copied or drawn again
    (`.stamps.json`, a drawing's drawn.key), and what no section holds any more is removed. The files made."""
    out = plan.out
    for place in (results_root(), *(s.folder for s in plan.sources)):
        if out.resolve().is_relative_to(Path(place).resolve()):
            raise HeimdallError(f"a report is never built into results/: {out}", hint="leave -o out (reports/ mirrors results/), or name another folder")
    _draw_for(plan, say)
    _settle(plan)
    _fell(plan)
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
                for number in (1, 2):                       # twice: the contents' pages
                    say.count("report", figures, phase=f"pass {number} of 2")
                    _layout().pdflatex(source, "the report", runs=1)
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
