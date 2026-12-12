"""A report's `Plan` as the documents engine's tree and inputs (rank 4; round 57 P1–P2, R43 § The report on the engine,
V600): each section's figures copied into the report's folder (and their data), its tools' files written, its sets'
summaries read, all stamped so that a rebuild copies and renders only what changed; then the tree (`fill`): the report
preset's parts, each section of the plan in the part its kind goes in, a summary's sections once a set, and the
`blocks.Inputs` they are filled from. The engine renders it (documents/html.py, tex.py); report.py builds it.

**The parts** (PARTS, D22): Overview (what was run: tiles, the sources' table, the flags), then the plan's sections in
their order, each in its part (report_plan.part_of): Results, Pages, Compare and Tools, the method record and your files
in appendices. **The ids:** a plan section's `s<NN>`, its blocks `s<NN>.<kind>…`; a summary's section shown for a set
`s<NN>p<K>-<its id>`, its tables and views `s<NN>p<K>/<name>` (documents/build.rebased).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import tomllib
from datetime import datetime
from pathlib import Path

from documents import blocks
from documents import build as dbuild
from documents import model as dm

from . import plot_data, plotdoc, record, statstable
from .errors import HeimdallError
from .paths import heimdall_root
from .report_plan import (
    STRATA, Drawing, Figure, Given, Part, Plan, Section, _key, _view_grids, slug, views_only)
from .report_sources import _dotted, _value

FIGURES, STATS, TOOLS, STAMPS = "figures", "stats", "tools", ".stamps.json"

#: The report's parts, in the report preset's order, their titles; the appendices after them (D22).
PARTS = {"overview": "Overview", "results": "Results", "pages": "Pages", "compare": "Compare", "tools": "Tools"}
APPENDICES = {"method": "Method", "files": "Files"}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _stat(path: Path | None) -> str:
    try:
        info = path.stat()
        return f"{info.st_size}:{info.st_mtime_ns}"
    except (AttributeError, OSError):
        return "-"


class Books:
    """A build's books: the stamps read and written, the files the report holds and their sha256, what was copied and
    what drawn. A stamp, `.stamps.json`, says what a file was made from, so a rebuild makes only what changed."""

    def __init__(self, out: Path):
        self.out = out
        try:
            self.old = json.loads((out / STAMPS).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.old = {}
        self.new: dict = {}
        self.shas: dict[str, str] = {}
        self.copied = self.drawn = self.data = 0
        self.sheets: dict = {}                          # (a section's folder, a view's one PDF) → its copy there

    def rel(self, path: Path) -> str:
        return path.relative_to(self.out).as_posix()

    def copy(self, source: Path, target: Path) -> str:
        """`source` copied to `target`, unless it holds the same bytes already; its sha256."""
        sha = _sha(source)
        if not target.is_file() or _sha(target) != sha:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            self.copied += 1
        self.shas[self.rel(target)] = sha
        return sha

    def stamped(self, first: Path, key: str, make) -> list[Path]:
        """The files `make()` makes (a list, `first` first), unless `first`'s stamp says they were made from `key`
        and each is still there; those files."""
        stamp = self.old.get(self.rel(first))
        files = [self.out / f for f in stamp["files"]] if stamp and stamp.get("key") == key else []
        if not files or not all(f.is_file() for f in files):
            files = make()
            self.drawn += 1
        self.new[self.rel(first)] = {"key": key, "files": [self.rel(f) for f in files]}
        for f in files:
            self.shas[self.rel(f)] = _sha(f)
        return files

    def write(self, target: Path, text: str) -> Path:
        """`text` into `target`, unless it holds it already."""
        data = text.encode("utf-8")
        if not target.is_file() or target.read_bytes() != data:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            self.copied += 1
        self.shas[self.rel(target)] = hashlib.sha256(data).hexdigest()
        return target

    def prune(self) -> None:
        """What no section holds any more, removed from figures/, stats/ and tools/ (and their empty folders)."""
        for top in (FIGURES, STATS, TOOLS):
            root = self.out / top
            if not root.is_dir():
                continue
            for path in sorted(root.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                if path.is_file() and self.rel(path) not in self.shas:
                    path.unlink()
                elif path.is_dir() and not any(path.iterdir()):
                    path.rmdir()

    def save(self) -> None:
        (self.out / STAMPS).write_text(json.dumps(self.new, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _layout():
    from . import plugins
    return plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "layout.py", "layout")


def _figure(books: Books, figure: Figure, folder: Path, stem: str) -> tuple[Path, Path]:
    """A figure into the report's folder: its PDF (else its PNG) copied, and its PNG copied, or rendered from the PDF
    when it has none (none either without pdftoppm); a page of a view's one PDF, that PDF once (named by its first page
    and its view) and the page's PNG. (What the PDF sets, what the web page shows.)"""
    given = figure.file
    if figure.sheet:
        pdf = books.sheets.setdefault((folder, given), folder / f"{stem}_{slug(given.stem)}.pdf")
        png = folder / f"{stem}.png"
        books.copy(given, pdf)
        books.copy(figure.png, png)
        return pdf, png
    if given.suffix.lower() != ".pdf":
        shown = folder / f"{stem}{given.suffix.lower()}"
        books.copy(given, shown)
        return shown, shown
    pdf, png = folder / f"{stem}.pdf", folder / f"{stem}.png"
    sha = books.copy(given, pdf)
    if given.with_suffix(".png").is_file():
        books.copy(given.with_suffix(".png"), png)
        return pdf, png

    def render() -> list[Path]:
        _layout().png(pdf, png, dpi=150)
        return [png]
    try:
        books.stamped(png, sha, render)
    except ValueError:
        return pdf, pdf
    return pdf, png


#: A figure's data: each curve's bins as the run made them (before the page's normalisation), and the data's.
FIGURE_COLUMNS = ("curve", "label", "xlow", "xhigh", "y", "err_down", "err_up")


def _page_document(figure: Figure, drawings: list[Drawing]) -> Path | None:
    """A figure's page document: in its drawing's work/ when it was drawn for the report, else in its source's cache
    (.cache/<A>/plots/<E>/<R>/<set>/<page>.toml); None when there is none."""
    source = figure.source
    if source is None or figure.file is None:
        return None
    drawn = next((d for d in drawings if d.results is not None and figure.file.is_relative_to(d.results)), None)
    work = drawn.folder / "work" if drawn else plotdoc._folders(source.folder, source.assignment).cache
    path = work / figure.set / f"{figure.page}.toml"
    return path if path.is_file() else None


class _Yodas:
    """The YODA files a build reads figures' data from, each read once per analysis; none without YODA's Python."""

    def __init__(self):
        try:
            import yoda
        except ImportError:
            yoda = None
        self.yoda = yoda
        self.read: dict[tuple[str, str], dict] = {}

    def points(self, path: Path, name: str) -> list[tuple] | None:
        """An object's points, (xlow, xhigh, y, err_down, err_up) each; None when it is not there."""
        prefix = "/".join(name.split("/")[:3 if name.startswith("/REF/") else 2]) + "/"
        key = (str(path), prefix)
        if key not in self.read:
            try:
                self.read[key] = self.yoda.read(str(path), patterns=["^" + re.escape(prefix)])
            except Exception:                                        # a file YODA cannot read: no data from it
                self.read[key] = {}
        found = self.read[key].get(name)
        if found is None:
            return None
        try:
            shown = found.mkScatter()
        except Exception:
            return None
        return [(p.x() - p.xErrs()[0], p.x() + p.xErrs()[1], p.y(), p.yErrs()[0], p.yErrs()[1]) for p in shown.points()]


def _figure_data(books: Books, figure: Figure, document: Path, target: Path, yodas: _Yodas) -> Path | None:
    """figures/<section>/<stem>.csv: each curve of the figure's page document, a row a bin (FIGURE_COLUMNS), its member's
    YODA read; the page's data as curve `data`. Made again only when the page document or a YODA it names changed."""
    source = figure.source
    members = {m.point.name: m for m in source.members}
    page = tomllib.loads(document.read_text(encoding="utf-8"))
    wanted = []
    for curve in page.get("curve", []):
        member = str(curve.get("point") or str(curve.get("object", "")).partition("/")[0])
        found = members.get(member)
        if found is not None and found.yoda is not None and found.yoda.is_file() and curve.get("path"):
            wanted.append((member, str(curve.get("label", member)), found.yoda, str(curve["path"])))
    data = page.get("data")
    if isinstance(data, dict) and data.get("path") and data.get("yoda") and Path(str(data["yoda"])).is_file():
        wanted.append(("data", str(data.get("label", "data")), Path(str(data["yoda"])), str(data["path"])))
    elif isinstance(data, dict) and data.get("path") and ((source.doc.plot or {}).get("data") or {}).get("file"):
        try:
            file = plot_data.data_source(str(source.doc.plot["data"].get("file", "")), source.doc)
            wanted.append(("data", str(data.get("label", "data")), file, str(data["path"])))
        except HeimdallError:
            pass
    if not wanted:
        return None

    def make() -> list[Path]:
        buffer = io.StringIO()
        out = csv.writer(buffer, lineterminator="\n")
        out.writerow(FIGURE_COLUMNS)
        for curve, label, path, name in wanted:
            out.writerows([curve, label, *(f"{v:.10g}" for v in point)] for point in yodas.points(path, name) or [])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(buffer.getvalue(), encoding="utf-8")
        return [target]
    key = _key(_sha(document), *(f"{c}:{n}:{_stat(p)}" for c, _, p, n in wanted))
    return books.stamped(target, key, make)[0]


def _card(books: Books, item: Given, folder: Path, key: str) -> dm.Card:
    """What a tool was given as the report shows it (A9, V210): a model.Card, its baseline written as a card
    (tools/…/<tag>.baseline<ext>) and what varied as a CSV (<tag>.varied.csv: a row a point, a column a key; else a row
    a line), each written when it changed."""
    files = {}
    if item.ext and item.baseline:
        files["baseline"] = books.rel(books.write(folder / f"{item.tag}.baseline{item.ext}", "\n".join(item.baseline) + "\n"))
    table = item.table()
    if any(lines for _, _, lines in item.varied):
        buffer = io.StringIO()
        out = csv.writer(buffer, lineterminator="\n")
        if table is not None:
            out.writerow(["point", "label", *table[0]])
            out.writerows([point, label, *(row.get(k, "") for k in table[0])] for (point, label, _), row in zip(item.varied, table[1]))
        else:
            out.writerow(["point", "label", "line"])
            out.writerows([point, label, line] for point, label, lines in item.varied for line in lines)
        files["varied"] = books.rel(books.write(folder / f"{item.tag}.varied.csv", buffer.getvalue()))
    varied = any(lines for _, _, lines in item.varied)
    keys, rows = (table if table is not None and varied else ([], []))
    return dm.Card(key, item.tag, f"{item.source.address} · {item.points()} complete point(s)", list(item.notes),
                   [f"{k} = {_value(v)}" for k, v in item.options.items()], list(item.baseline) if item.ext else [],
                   list(keys), [(label, row) for (_, label, _), row in zip(item.varied, rows)],
                   [(label, own) for _, label, own in item.varied] if varied and table is None else [], files)


def _ranked(csv_path: Path, rows: list[dict]):
    """A statistics.csv's rows ranked as its statistics.json says (its settings, `page_weights`, each point's `values`)."""
    from stats import ranking
    side = statstable.sidecar(csv_path) or {}
    st = ranking.settings_of(side.get("ranking"), statstable.FLAGS.get(), side.get("ranking_sources"))
    shown = [r for r in rows if not str(r.get("object", "")).startswith("/overlay/")]
    return ranking.rank(shown, st, side.get("page_weights"), dict(side.get("values") or {}))


def detail_of(keys: list[str]) -> list[str]:
    """The metrics a section's keys name (`chi2_sigma`, `chi2_sigma:crossed`): their own tables are made for it."""
    from stats import metrics
    return [m for k in keys if (m := k.partition(":")[0]) in metrics.REGISTRY]


def items_of(tables: dict, key: str) -> list:
    """A section's `stats` key as the summary's items (round 57: the summary's tables by id): `leaderboard`, `marginals`,
    `baseline`, `head-to-head`, `category:<name>` a category's, a metric (`chi2_ndf`: its ranking, crossed and table;
    `:ranking`, `:crossed`, `:table` one), each with its "Made by"."""
    statistic, _, part = key.partition(":")
    if statistic == "category":
        return list(tables.get(f"category-{part}", []))
    if statistic in tables and not part:
        return list(tables[statistic])
    wanted = {statistic, f"{statistic}-ranking", f"{statistic}-crossed"} if not part else \
        {statistic} if part == "table" else {f"{statistic}-{part}"}
    wanted |= {f"{k}-made" for k in wanted}
    return [i for items in tables.values() for i in items if i.key in wanted]


def _view_entries(books: Books, part: Part, keys: list[str], folder: Path, stem: str, prefix: str, say) -> list[dict]:
    """The views `keys` names of a part's set, as drawn under its statistics/<set>/views/, copied into `folder`: each
    figure an entry as documents/blocks/view.py reads them, its view `<prefix>/<view>`."""
    from stats import views as catalogue
    titles = {k: v.title for k, v in catalogue.catalogue().items()}
    out = []
    for grid in _view_grids(part.source, part.set, keys, part.csv, "", optional=True):
        view = grid.caption.rsplit(" · ", 1)[-1]
        for k, figure in enumerate(grid.figures, 1):
            pdf, png = _figure(books, figure, folder, f"{stem}_{slug(view)}_{k:03d}")
            out.append({"view": f"{prefix}/{view}", "title": titles.get(view, view), "path": books.rel(png),
                        "caption": figure.label, "csv": "", "where": "S",
                        "printed": books.rel(pdf) if pdf.suffix.lower() in (".pdf", ".png") else "", "page": figure.sheet or 1})
    return out


def _summary(books: Books, part: Part, folder: Path, stem: str, prefix: str, views: list[str], say) -> blocks.Inputs | None:
    """A part's set as the summary fills its sections (summary_engine.summary_inputs), its numbers copied beside the
    report (stats/<section>/<stem>__<set>.csv), its views' figures copied; None when its rows give nothing."""
    drawer = statstable.summary()
    rows = statstable.read(part.csv)
    heading = statstable.heading_of(part.csv.parent) if part.csv.is_relative_to(part.source.folder) else \
        f"{part.source.address} · {part.set} · as this report measures it"
    books.copy(part.csv, folder.parent.parent / STATS / folder.name / f"{stem}__{slug(part.set)}.csv")
    entries = _view_entries(books, part, views, folder, stem, prefix, say) if views else []
    return drawer.engine.summary_inputs(rows, heading, _ranked(part.csv, rows), detail_of(part.keys),
                                        views=entries, root=books.out)


def _merge(into: blocks.Inputs, given: blocks.Inputs, prefix: str, first: bool) -> None:
    """A set's inputs into the report's, under `prefix`: its tables and views `<prefix>/<name>`, its fields by its
    sections' ids `<prefix>-<id>`, its notes (the first's text kept), its method record (the first set's keys as they
    are, each other's under its prefix)."""
    into.tables.update({f"{prefix}/{k}": v for k, v in given.tables.items()})
    into.views += [{**e, "view": e["view"] if e["view"].startswith(f"{prefix}/") else f"{prefix}/{e['view']}"} for e in given.views]
    into.fields.update({f"{prefix}-{k}": v for k, v in given.fields.items()})
    into.notes.update({k: v for k, v in given.notes.items() if k not in into.notes})
    heading = given.title.get("subtitle", "")
    for text in given.record:
        into.record.append(text if first else dm.Text(f"{prefix}-{text.key}", f"{heading}: {text.title}", text.lines))


def _overview(plan: Plan, figures: int) -> tuple[list, list, dm.Table]:
    """What was run: the tiles (sources, points, figures), the flags (points not complete, points newer than their pages,
    what was drawn for the report) and the sources' table."""
    rows, flags, points = [], [], 0
    for number, source in enumerate(plan.sources, 1):
        f = source.facts()
        points += f["complete"]
        drawn = " · ".join(x for x in (f["written"][:16].replace("T", " "), f"Heimdall {f['heimdall']}" if f["heimdall"] else "") if x)
        rows.append(dm.Row(str(number), [dm.Cell(f["address"] + (f" ({drawn})" if drawn else ""), align="left"),
                                         dm.Cell((f["configuration"] or source.doc.name) + (f" [{f['mark']}]" if f["mark"] else ""),
                                                 align="left"),
                                         dm.Cell(f"{f['complete']}/{f['points']}"), dm.Cell(f["events"] or "?"),
                                         dm.Cell(f["against"], align="left")]))
        if f["incomplete"]:
            shown = ", ".join(f["incomplete"][:6]) + (" …" if len(f["incomplete"]) > 6 else "")
            flags.append(f"{f['address']}: {len(f['incomplete'])} of {f['points']} point(s) not complete ({shown}); its pages "
                         "show the complete ones.")
        copied = any(fig.source is not None and fig.source.folder == source.folder and fig.file is not None
                     and fig.file.is_relative_to(source.folder) for s in plan.sections for g in s.grids for fig in g.figures)
        if f["stale"] and copied:
            flags.append(f"{f['address']}: its points are newer than its pages; heimdall plot {f['address']} redraws them.")
    flags += [f"Drawn for this report, into its cache: {d.describe()}" for d in plan.drawings]
    flags.insert(0, f"Made by heimdall u-res report {plan.name}.")
    tiles = [(len(plan.sources), "sources" if len(plan.sources) != 1 else "source"), (points, "complete points"),
             (figures, "figures")]
    table = dm.Table("sources", "Sources", ["Source", "Configuration", "Points", "Events", "Compared against"], rows)
    return tiles, flags, table


def _grid(books: Books, plan: Plan, section: Section, grid, key: str, name: str, count: list, yodas: _Yodas, say) -> dm.Grid:
    """A plan's grid copied into figures/<name>/, each figure with its data (a CSV, from its page document's YODAs)."""
    figures = []
    for figure in grid.figures:
        count[0] += 1
        stem = f"{count[0]:03d}_{slug(figure.source.folder.name)}_{slug(figure.page)}" if figure.source else \
            f"{count[0]:03d}_{slug(figure.page)}"
        shown, png = _figure(books, figure, books.out / FIGURES / name, stem)
        document = _page_document(figure, plan.drawings) if yodas.yoda is not None else None
        data = _figure_data(books, figure, document, shown.with_suffix(".csv"), yodas) if document is not None else None
        books.data += bool(data)
        figures.append((books.rel(shown), books.rel(png), figure.label, figure.sheet, books.rel(data) if data else ""))
        count[1] += 1
        if hasattr(say, "count"):
            say.count("report", count[1])
    columns = grid.columns or (1 if len(figures) == 1 else plan.look.columns)
    caption = grid.batch if "pages" in section.spec else "" if "files" in section.spec else grid.caption
    head = grid.head
    return dm.Grid(key, caption, figures, columns, f"{head.set} · {head.address}" if head else "",
                   list(head.facts) if head else [])


def fill(books: Books, plan: Plan, say) -> tuple[dm.Document, blocks.Inputs]:
    """The report as the engine's tree and inputs (see the module's doc): every figure copied, every set's summary read."""
    from documents.build import holds
    yodas = _Yodas()
    figures = sum(1 for s in plan.sections for g in s.grids for f in g.figures if f.source is not None)
    if figures and yodas.yoda is None:
        say("report: no YODA module here, so no figure's data beside it (figures/…/<page>.csv)")
    revision = record.git_state(heimdall_root()).get("revision", "")[:12]
    inputs = blocks.Inputs(title={"title": plan.title, "subtitle": plan.subtitle, "kicker": "Heimdall report"},
                           meta={"crumbs": [(p, "") for p in plan.name.split("/") if p], "links": [("PDF", "report.pdf")],
                                 "version": revision, "date": datetime.now().strftime("%Y-%m-%d"), "stamp": ""},
                           root=books.out)
    tiles, flags, sources = _overview(plan, sum(len(g.figures) for s in plan.sections for g in s.grids))
    inputs.tiles, inputs.facts, inputs.tables["sources"] = tiles, flags, [sources]
    parts: dict[str, list] = {"overview": [dm.Section("report-overview", "What was run",
                                                      (dm.Tiles("report-overview.tiles"),
                                                       dm.TableBlock("report-overview.sources", table="sources")))]}
    count, first = [0, 0], True
    for number, section in enumerate(plan.sections, 1):
        ident, name = f"s{number:02d}", f"{number:02d}_{slug(section.title)}"
        made, own, count[0] = [], [], 0                                  # a section's figures numbered from 1
        if section.grids:
            kind = "files" if "files" in section.spec else "compare" if "compare" in section.spec else \
                "pages" if "pages" in section.spec else "view"
            kind = "pages" if kind == "view" else kind                 # a stats or bars section's views, as grids
            block = {"pages": dm.Pages, "compare": dm.Compare, "files": dm.Files}[kind](id=f"{ident}.{kind}")
            inputs.grids[block.id] = [_grid(books, plan, section, g, f"{ident}-{k}", name, count, yodas, say)
                                      for k, g in enumerate(section.grids, 1)]
            own.append(block)
        for k, part in enumerate(section.parts, 1):
            prefix = f"{ident}p{k}"
            shown = [dbuild.section(i) for i in part.keys] if part.include else []
            views = list(dict.fromkeys(b.view for s in shown for b in s.blocks if b.KIND == "view"))   # a stats section's: its grids
            given = _summary(books, part, books.out / FIGURES / name, f"{k:02d}_{slug(part.source.folder.name)}",
                             prefix, views, say)
            if given is None:
                continue
            _merge(inputs, given, prefix, first)
            first = False
            several = len(section.parts) > 1 or len([s for s in plan.sections if s.parts]) > 1
            tail = f" · {given.title.get('subtitle', '')}" if several else ""
            if part.include:
                for sec in shown:
                    if not holds(sec.when, given.facts_of_set):
                        continue
                    kept = dm.Section(sec.id, sec.title + tail, tuple(b for b in sec.blocks if holds(b.when, given.facts_of_set)
                                                                     and b.KIND != "tiles"), sec.ask, sec.only)
                    made.append(dbuild.rebased(kept, prefix))
                continue
            missing = []
            for key in part.keys:
                if views_only(key) or key == STRATA:                # its figures are the section's grids
                    continue
                items = items_of(given.tables, key)
                if items:
                    inputs.tables[f"{prefix}/{key}"] = items
                    own.append(dm.TableBlock(id=f"{prefix}.table-{slug(key)}", table=f"{prefix}/{key}"))
                elif not (part.optional and (key.startswith("category:") or key in ("marginals", "baseline", "head-to-head"))):
                    missing.append(key)
            if missing:
                say(f"report: {given.title.get('subtitle', '')} has no {', '.join(missing)} (too few curves or strata for them)")
        if section.given:
            sources_ = list(dict.fromkeys(g.source.address for g in section.given))
            block = dm.Tools(id=f"{ident}.tools")
            inputs.cards[block.id] = [_card(books, item, books.out / TOOLS / name /
                                            f"{sources_.index(item.source.address) + 1:02d}_{slug(item.source.folder.name)}",
                                            f"{ident}-tool-{n}") for n, item in enumerate(section.given, 1)]
            own.append(block)
        note = section.note
        if section.plot and any(p.look for p in section.parts):            # its numbers measured with its plot keys
            lens = ", ".join(f"{k} = {_value(v)}" for k, v in _dotted(section.plot))
            note = " ".join(x for x in (note, f"Its numbers as this report measures them: {lens} over the source's [plot].") if x)
        if own:
            made.insert(0, dm.Section(ident, section.title, tuple(own), note=note))
        elif made and note:
            made[0] = dm.Section(made[0].id, made[0].title, made[0].blocks, made[0].ask, made[0].only, note=note)
        parts.setdefault(section.part, []).extend(made)
    if inputs.record and plan.method:
        parts.setdefault("method", []).append(dm.Section("report-method", "How the numbers are made",
                                                         (dm.Record("report-method.record"),)))
    order = [*dict.fromkeys(["overview", *(s.part for s in plan.sections)])]
    titles = {**PARTS, **APPENDICES}
    built = [dm.Part(p, titles.get(p, p.title()), tuple(parts[p]), p in APPENDICES) for p in order if parts.get(p)]
    built += [dm.Part(p, t, tuple(parts[p]), True) for p, t in APPENDICES.items() if parts.get(p) and p not in order]
    built.sort(key=lambda p: p.appendix)
    look = plan.look                                                    # [report]'s look keys
    layout = dbuild.build("report", {"layout": {"font": look.font, "size": float(look.size), "density": look.density,
                                                "contents_depth": 2 if look.contents else 0}}).layout
    tree = dm.Document("report", plan.title, (dm.Title(id="title"), dm.Contents(id="contents")), tuple(built), layout)
    return tree, inputs
