"""A set's summary on the documents engine (round 43 P5, V599): `summary_inputs` fills the summary preset from the
set's rows and ranking, with summary_model.py's table builders; `summary_files` renders it (one web page, a TeX
project in the set's working folder); `summary_jobs` typesets it by latexmk, then its pages; `summary_typeset` reads
what that made; `summary_of` does all of it at once. Cut from summary_model.py (round 43 P5.5); summary.py loads it.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

from documents import model as dm
from core.primitives import plugins
from stats import metrics as M
from stats import ranking as S

model = plugins.load(Path(__file__).with_name("summary_model.py"), "summary_model")
scales = plugins.load(Path(__file__).parents[2] / "painter" / "figures" / "scale.py", "scale")       # the look painted and measured (round 57)


class Typesetting(ValueError):
    """latexmk failed on a summary: `line`, the log's first error; `log`, the log kept in its project."""

    def __init__(self, line: str, log: Path):
        super().__init__(f"{line} (log: {log})")
        self.line, self.log = line, log


#: What a summary says when it cannot be typeset (Functional §1): the drawing goes on.
NO_TEX = ("stats: summary.pdf not made: its TeX is not all here (heimdall u-env stack doctor says what is missing); "
          "summary.html is")
#: What a summary says when the default engine cannot run here and pdflatex can (round 43): typeset by pdflatex. An
#: engine the recipe names ([stats.summary.layout] engine) is never swapped.
FALLBACK = ("stats: summary.pdf typeset by pdflatex: lualatex, the default engine, lacks its LuaTeX here (heimdall u-env "
            "stack doctor says what)")


# ── the summary on the documents engine (round 43 P5, V599) ──────────────────────────────────────────────────────────

def _record(rows: list[dict], names: list[str], st, ranked) -> list:
    """The method record (round 43 P5.1): where each choice comes from, then a documents.model Text a stage keyed
    `method-<stage>` (the prose's number links' targets), the cost's with one row worked through."""
    out = [dm.Text("method-sources", "Where each choice comes from", [("", S.SOURCES, "", False)])]
    for stage in S.Method.STAGES:
        choices = getattr(ranked.method, stage)
        if not choices:
            continue
        lines = [("", S.Method.line(c), "", c.lead or False, (c.formula, c.formula_text) if c.formula else ()) for c in choices]
        if stage == "cost" and (worked := model._worked(model.rows_of(rows), names, st, ranked)):
            lines.append(("", worked, "", False))
        out.append(dm.Text(f"method-{stage}", S.Method.TITLES[stage], lines))
    return out


def summary_inputs(rows: list[dict], heading: str = "", ranking=None, detail=(), best_n: int = 5, views=(), labels=None,
                   meta: dict | None = None, root: Path | None = None):
    """What the documents engine fills the summary preset from (round 43 P5.1: documents.blocks.Inputs), made by this
    module's builders from the set's rows and ranking: its tables by the preset's ids (`leaderboard`, `marginals`,
    `best-by-value`, `pages`, `category-<id>`, `detail`, `baseline`, `head-to-head`), its views' figures (none without a
    leaderboard), the method record a stage, the findings' fields (documents/findings.py), the tiles and facts, the
    notes, `meta` (the web page's) and the set's facts for `when` (documents/build.WHEN). None without rows. The
    arguments are summary_model's."""
    from documents import blocks, findings
    if not rows:
        return None
    ranked = ranking or S.rank(model.rows_of(rows))
    st, notes, tables, record, fields = ranked.settings, {}, {}, [], {}
    names = model.metrics_on(model.rows_of(rows), st)
    points = model.point_labels(model.rows_of(rows))
    if names:
        notes["legend"] = model.LEGEND
        tables["leaderboard"] = model._leaderboard(rows, names, st, notes, ranked)
        for part in (model._marginals(rows, st, notes, ranked, names), model._best_by_value(rows, ranked, best_n, labels),
                     model._pages(rows, ranked, best_n)):
            tables.update({section.key: section.items for section in part})
        for section in model._category_sections(rows, names, st, notes, ranked, set(detail)):
            if section.key.startswith("category-"):
                tables[section.key] = section.items
            else:                                           # a metric's own: the appendix, each metric's in turn
                tables.setdefault("detail", []).extend(section.items)
        others = [k for k in dict.fromkeys(detail) if k not in names and k in M.REGISTRY]
        for k in others:
            if any(model.number_or_none(r.get(k)) is not None for r in model.rows_of(rows)) and (d := model._detail(rows, k, notes, st, ranked)):
                tables.setdefault("detail", []).extend(d.items)
        for section in (*model._baseline(rows, st, notes, ranked), *model._matches(rows, st, notes, ranked)):
            tables[section.key] = section.items
        record = _record(rows, names, st, ranked)
        fields = findings.fields(ranked, points, [model.LEGEND, *ranked.method.made_by("key")])
    tables = {k: v for k, v in tables.items() if v}
    objects = {r["object"] for r in model.rows_of(rows)}
    pages = {r["page"] for r in model.rows_of(rows)}
    varied = len(S.varied(ranked.values)) if ranked.values else 0
    categories = {M.REGISTRY[n].category for n in names}
    facts = {"points": len(points), "varied": varied, "categories": len(categories), "observables": len(objects),
             "detail": "detail" in tables, "baseline": "baseline" in tables, "head_to_head": "head-to-head" in tables,
             **{f"category_{c}": True for c in categories}}
    tiles = [(len(points), "points"), (len(objects), "observables"), (len(pages), "pages")]
    tiles += [(varied, "varied quantities")] if varied else []
    return blocks.Inputs(title={"title": "Statistics", "subtitle": heading, "kicker": "Heimdall statistics"},
                         tiles=tiles, facts=model.facts_of(rows), tables=tables,
                         views=list(views) if tables.get("leaderboard") else [], record=record, fields=fields,
                         notes=notes, meta=dict(meta or {}), root=root, facts_of_set=facts)


@dataclass
class Summary:
    """A summary written but not yet typeset (round 41; round 43 P5.3 on the engine): its files so far (the web page),
    its `source` (its project's main.tex in the set's working folder; None without its TeX), and where its PDF and pages go."""
    written: list
    source: Path | None
    target: Path
    formats: list
    look: dict
    follows: tuple = ()                             # the view jobs whose figures it shows (round 44 P5.3; the web page's too, round 43)
    drawn: tuple = ()                               # the printed ones' stamps, in its own: the PDF's figures
    printed: dict = field(default_factory=dict)     # a view job → the figures of it the PDF sets
    retex: Callable[[set], str] | None = None       # the project again, these figures said not drawn (round 50 P0.1): its hash
    engine: str = "pdflatex"                        # [layout] engine
    epoch: int | None = None                        # SOURCE_DATE_EPOCH: the set's measuring day
    project_hash: str = ""                          # the project's files, notes too: the typesetting's stamp holds it
    rerender: Callable | None = None                # the web page again, its sections linked to their PDF pages


def _day(folder: Path) -> tuple[int, str]:
    """The set's measuring day, from its statistics.csv (today when there is none): (its midnight, UTC, as an epoch;
    its ISO date). The PDF's date, so the same set gives the same bytes that day and after."""
    import datetime as dt
    found = sorted(folder.glob("**/statistics.csv"))
    when = dt.datetime.fromtimestamp(found[0].stat().st_mtime if found else dt.datetime.now().timestamp(), dt.timezone.utc)
    day = dt.datetime(when.year, when.month, when.day, tzinfo=dt.timezone.utc)
    return int(day.timestamp()), day.date().isoformat()


def _project_hash(folder: Path, listed: list[str]) -> str:
    import hashlib
    digest = hashlib.sha256()
    for name in listed:
        path = folder / name
        if path.is_file() and not path.is_symlink():
            digest.update(name.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def summary_files(rows: list[dict], target: Path, formats: list[str], heading: str = "", ranking=None,
                  work: Path | None = None, say=print, best_n: int = 5, views=(), labels=None, *,
                  look: dict, recipe: dict | None = None, stamp: str = "") -> Summary | None:
    """The summary on the documents engine (round 43 P5, V599), what is written in this process: the summary preset
    with the errand's `recipe` ([stats.summary]) laid over it, kept for the set's facts and filled (summary_inputs);
    `target`.html the tree as one page in the shell, whatever the formats; then its TeX project in `work` (the
    set's working folder; a folder of its own when none is given), the work dir's notes copied in, its figures linked.
    Without its engine's TeX, the web page alone, and `say` says NO_TEX. None when the rows give nothing to say. The PDF's
    views are typeset once their jobs have settled (Summary.follows; one failed, its figures said not drawn)."""
    from documents import blocks, build
    from documents import html as dhtml
    from documents import project as dproject
    from documents import tex as dtex
    from documents import typeset as dtypeset
    from core.tools import record
    from plots import stats_pages
    from core.primitives.paths import find_work, heimdall_root
    epoch, date = _day(target.parent)
    revision = record.git_state(heimdall_root()).get("revision", "")[:12]
    numbers = target.parent / "numbers"                          # round 57: the set's pages and explorer (V601)
    links = stats_pages.set_links(numbers, "summary.html") if numbers.is_dir() else []
    meta = {"crumbs": [(part, "") for part in heading.split(" · ")] if heading else [], "links": links,
            "version": revision, "date": date, "stamp": stamp.partition(":")[2][:12] if stamp else "",
            "colours": look["colours"]}
    work_dir = find_work()
    inputs = summary_inputs(rows, heading, ranking, (), best_n, views, labels, meta, work_dir)
    if inputs is None:
        return None
    recipe = dict(recipe or {})
    if (look.get("summary") or {}).get("density") and "density" not in recipe.get("layout", {}):
        recipe["density"] = look["summary"]["density"]           # the look's, resolved: the house's, then the errand's
    tree = build.keep(build.build("summary", recipe), inputs.facts_of_set)
    filled = blocks.fill(tree, inputs)
    shown = dm.shown(tree, filled)
    scale = scales.Scale(look)
    images = [i for _, b in shown.blocks() if b.KIND == "view" and b.id in filled.data for i in filled.data[b.id]]
    printed = {path for item in images for path, *_ in item.printed}
    used = [e for e in views if e.get("printed") in printed]
    # The typesetting follows every view the summary shows, the web page's own too: once it is done its page is written
    # again (summary_jobs' after) with every view settled, so its figures' links are the same however the pass ran.
    on_page = {path for item in images for path, *_ in item.files}
    shown_views = [e for e in views if e["path"] in on_page]
    made = Summary([], None, target, list(formats), look, tuple(dict.fromkeys(e["job"] for e in shown_views)),
                   tuple(dict.fromkeys(e["stamp"] for e in used)), engine=shown.layout["engine"], epoch=epoch)
    for e in used:
        if e["printed"] not in made.printed.get(e["job"], []):      # a view's PDF once, however many of its pages
            made.printed.setdefault(e["job"], []).append(e["printed"])
    if not shown.parts:
        return made
    if inputs.tables:                                              # the facts alone make no web page, only a PDF
        target.parent.mkdir(parents=True, exist_ok=True)
        page_ = target.with_suffix(".html")

        def rerender(pages: dict | None = None, pdf: str = "") -> None:
            page_.write_text(dhtml.render(shown, filled, scale, target.parent, pages, pdf), encoding="utf-8")
        rerender()
        made.written.append(page_)
        made.rerender = rerender
    chosen = ((recipe or {}).get("layout") or {}).get("engine")
    if dtypeset.missing(made.engine) and not chosen and made.engine != "pdflatex" and not dtypeset.missing("pdflatex"):
        say(FALLBACK)
        made.engine = "pdflatex"
    if dtypeset.missing(made.engine):
        say(NO_TEX)
        return made
    work = Path(work) if work is not None else Path(tempfile.mkdtemp(prefix="heimdall-summary-"))
    folder, views_folder = work, target.parent / "views"            # the set's summary working folder: the project
    notes = work_dir / "notes" / "summary" if work_dir is not None else None

    def retex(missing: set) -> str:
        for item in images:
            item.missing = {path for path, *_ in item.printed if path in missing}
        files = dtex.project(shown, filled, scale, made.engine, views=views_folder)
        listed = dproject.write(folder, files, notes=notes, views=views_folder)
        made.project_hash = _project_hash(folder, listed)
        return made.project_hash
    made.retex = retex
    retex(set())
    made.source = folder / "main.tex"
    return made


#: The look's sections the summary reads (round 41 P5.2, V545): written into its TeX in the parent, kept beside its stamp.
USES = ("colours", "page", "summary")


def summary_jobs(summary: Summary | None, group: str, say=print, stamped: dict | None = None) -> list:
    """The summary's typesetting as a drawing job (round 41, draw.graph; round 43 P5.3): latexmk with its engine in its
    project's folder (documents/typeset.py), then the PDF copied to `target`.pdf when "pdf" is a format. Once it is done
    (or kept), in this process, its web page is written again, each section linked to its PDF page, and a job is added a
    page and format: a PNG (pdftoppm, at the look's last resolution) or an SVG (pdftocairo), <target name>_<NN>.<fmt> in
    the folder `target`, in the PDF's order, and any other page file there removed; without pdftoppm or pdftocairo, `say`
    says so and those pages are not made. `stamped`: what every stamp holds (draw.stamps, V545): the typesetting's, the
    project's files (its notes too), the engine and the documents' code; a page's, the PDF's bytes, its format and
    resolution. No job without a project."""
    import hashlib

    from documents import typeset as dtypeset
    from painter.draw.graph import Job
    from painter.draw.stamps import sliced, stamp_of
    from plots.statstable import DOCUMENT_CODE, code_hash
    if summary is None or summary.source is None:
        return []
    folder, target, formats = summary.source.parent, summary.target, summary.formats
    pdf, latex = folder / "main.pdf", dtypeset.argv(summary.engine, "main.tex", summary.epoch)
    copied = [(["cp", str(pdf), str(target.with_suffix(".pdf"))], None)] if "pdf" in formats else []
    typeset_id = f"{group}:summary"
    dpi = summary.look["page"]["dpis"][-1]

    def pages(_result) -> list:
        if summary.rerender is not None:
            summary.rerender(dtypeset.pages(folder), "summary.pdf" if "pdf" in formats else "")
        tools = [(fmt, tool) for fmt, tool in (("png", ["pdftoppm", "-r", str(dpi), "-png"]),
                                                ("svg", ["pdftocairo", "-svg"])) if fmt in formats]
        for fmt, tool in tools:
            if not shutil.which(tool[0]):
                say(f"stats: summary {fmt.upper()} pages not made: {tool[0]} is not on PATH")
        tools = [(fmt, tool) for fmt, tool in tools if shutil.which(tool[0])]
        count = _page_count(pdf) if tools else 0
        made = hashlib.sha256(pdf.read_bytes()).hexdigest() if stamped and tools else ""
        listed = []
        for fmt, tool in tools:
            for n in range(1, count + 1):
                path = target / f"{target.name}_{n:02d}.{fmt}"
                out = [str(path)] if fmt == "svg" else ["-singlefile", str(path.with_suffix(""))]
                listed.append(Job(f"{group}:summary:{fmt}:{n:02d}", "cmd",
                                  (([*tool, "-f", str(n), "-l", str(n), str(pdf), *out], None),), needs=(typeset_id,),
                                  writes=(path,), group=group, label="summary page", look={"page": {"dpis": [dpi]}},
                                  stamp=stamp_of(code=stamped["code"], pdf=made, format=fmt, dpi=dpi, page=n) if stamped else ""))
        wanted = {job.writes[0] for job in listed}
        for old in target.glob(f"{target.name}_*.*") if target.is_dir() else []:
            if old not in wanted:                      # a page beyond the new count, or of a format no longer made
                old.unlink()
        return listed

    def stamp(missing=()) -> str:
        return (stamp_of(**stamped, document=code_hash(DOCUMENT_CODE), project=summary.project_hash,
                         engine=summary.engine, pdf="pdf" in formats, what="summary",
                         **({"views": list(summary.drawn)} if summary.drawn else {}),
                         **({"missing": list(missing)} if missing else {})) if stamped else "")

    def prepare(outcome) -> Job:
        """Its views settled: those not drawn this pass (failed, skipped, stopped) said `(not drawn)` in its project and
        named in its stamp, so the pass that draws them typesets it again (round 50 P0.1)."""
        missing = [job for job in summary.follows if job not in outcome.done]
        if missing and summary.retex is not None:
            summary.retex({p for job in missing for p in summary.printed.get(job, ())})
        return replace(typesetting, stamp=stamp(missing))
    typesetting = Job(typeset_id, "cmd", tuple([(latex, str(folder))] + copied),
                      writes=(pdf, *([target.with_suffix(".pdf")] if copied else [])), group=group, label="summary",
                      follows=summary.follows, cost=1e9, after=pages, look=sliced(summary.look, USES), stamp=stamp(),
                      prepare=prepare if summary.follows else None)   # first in its set: the longest
    return [typesetting]


def summary_typeset(summary: Summary | None, outcome, group: str) -> list[Path]:
    """The summary's files once its pass is over: the web page, the PDF and the pages its jobs made. Its typesetting
    failed: Typesetting, with the log's first error and the log left in its project."""
    from documents import typeset as dtypeset
    if summary is None:
        return []
    written = list(summary.written)
    why = outcome.failed.get(f"{group}:summary")
    if why is not None:
        log = summary.source.with_name("main.log")
        raise Typesetting(dtypeset.failure(log, why[0]), log)
    if f"{group}:summary" in outcome.done:
        written += [summary.target.with_suffix(".pdf")] if "pdf" in summary.formats else []
        written += sorted(p for job, p in _page_files(summary, group) if job in outcome.done)
    return written


def _page_files(summary: Summary, group: str) -> list[tuple[str, Path]]:
    target = summary.target
    return [(f"{group}:summary:{p.suffix[1:]}:{p.stem.rsplit('_', 1)[1]}", p)
            for p in (target.glob(f"{target.name}_*.*") if target.is_dir() else [])]


def _page_count(pdf: Path) -> int:
    return int(re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, check=True)
                         .stdout.decode("utf-8", "replace"), re.M).group(1))


def summary_of(rows: list[dict], target: Path, formats: list[str], heading: str = "", ranking=None,
               work: Path | None = None, say=print, best_n: int = 5, views=(), labels=None, *,
               look: dict, workers: int = 1, recipe: dict | None = None) -> list[Path]:
    """The summary (V174, V196), in `look`, as one pass of its own (summary_files, summary_jobs, summary_typeset): the
    files written. A TeX error is Typesetting, its project and log left in `work`."""
    from painter.draw import pool
    from painter.draw.graph import Graph
    made = summary_files(rows, target, formats, heading, ranking, work, say, best_n, views, labels, look=look, recipe=recipe)
    jobs = summary_jobs(made, "summary", say)
    outcome = pool.run(Graph(jobs), workers=workers) if jobs else None
    return summary_typeset(made, outcome, "summary") if outcome else (made.written if made else [])
