"""A report's `Plan` placed (rank 4): each figure, statistics part and table copied or drawn into the report's folder,
stamped so that a rebuild makes only what changed, and laid out on its pages.
"""

from __future__ import annotations

import csv
import dataclasses
import hashlib
import html
import io
import json
import re
import shutil
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import plot_data, plotdoc, plugins, statstable
from .errors import HeimdallError
from .paths import heimdall_root
from .report_plan import (
    Drawing, Figure, Given, Part, Plan, Section, SetHead, _key, _typeset, slug)


# ── the build ──────────────────────────────────────────────────────────────────────────────────

FIGURES, STATS, TOOLS, STAMPS = "figures", "stats", "tools", ".stamps.json"


#: A varied table's key columns on an A4 page; more are carried on in a further table, the points again.
KEYS_PER_TABLE = 5


#: The page, in bp: A4, 18 mm left and right, 22 mm top (the running header 8 mm over the body), 20 mm
#: bottom (the footer 11 mm under it). A grid is placed a row of panels at a time, each at most ROW_MOST high, so a
#: page breaks between rows; GAP between panels, LABEL a panel's label over it.
MM = 72 / 25.4


A4_BP = (595.28, 841.89)


SIDE, TOP, BOTTOM = 18 * MM, 22 * MM, 20 * MM


TEXT_W, TEXT_H = A4_BP[0] - 2 * SIDE, A4_BP[1] - TOP - BOTTOM


ROW_MOST = 0.55 * TEXT_H


GAP, LABEL = 6.0, 12.0


#: What pdflatex leaves beside report.tex, removed once report.pdf is made.
LEFTOVERS = (".aux", ".log", ".out", ".toc", ".fls", ".fdb_latexmk")


BUILT = "\0built\0"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _layout():
    return plugins.load(heimdall_root() / "framework" / "plot" / "figures" / "layout.py", "layout")


@dataclass
class Placed:
    """A grid as the report shows it: its files in the report's folder, their labels and \\includegraphics keys
    (`page=2`), their PNGs for index.html (else the file itself), its columns and its first file's aspect."""
    caption: str
    files: list[Path]
    labels: list[str]
    options: list[str]
    pngs: list[Path]
    columns: int
    aspect: float
    label: float = LABEL
    head: SetHead | None = None   # the set's sub-header over it
    toc: str = ""                 # its line in the contents ("": none)
    title: str = ""               # index.html's block title


class _Build:
    """A build's books: the stamps read and written, the files the report holds and their sha256, what was copied
    and what drawn. A stamp, `.stamps.json`, says what a file was made from, so a rebuild makes only what changed."""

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


def _aspect(path: Path, default: float = 4 / 3) -> float:
    try:
        w, h = _layout().size_of(path)
        return w / h if h else default
    except ValueError:
        return default


def _figure(build: _Build, figure: Figure, folder: Path, stem: str) -> tuple[Path, Path]:
    """A figure into the report's folder: its PDF (else its PNG) copied, and its PNG copied, or rendered from the
    PDF when it has none (none either without pdftoppm); a page of a view's one PDF, that PDF once (named by its first page and its view)
    and the page's PNG; (what report.tex shows, what index.html shows)."""
    given = figure.file
    if figure.sheet:                                    # a page of a view's one PDF: the PDF once, the page's PNG
        pdf = build.sheets.setdefault((folder, given), folder / f"{stem}_{slug(given.stem)}.pdf")   # named by its first page
        png = folder / f"{stem}.png"
        build.copy(given, pdf)
        build.copy(figure.png, png)
        return pdf, png
    if given.suffix.lower() != ".pdf":
        shown = folder / f"{stem}{given.suffix.lower()}"
        build.copy(given, shown)
        return shown, shown
    pdf, png = folder / f"{stem}.pdf", folder / f"{stem}.png"
    sha = build.copy(given, pdf)
    if given.with_suffix(".png").is_file():
        build.copy(given.with_suffix(".png"), png)
        return pdf, png

    def render() -> list[Path]:
        _layout().png(pdf, png, dpi=150)
        return [png]
    try:
        build.stamped(png, sha, render)
    except ValueError:
        return pdf, pdf
    return pdf, png


def detail_of(keys: list[str]) -> list[str]:
    """The metrics a report's section keys name (`chi2_sigma`, `chi2_sigma:crossed`): their own sections are drawn for it,
    whatever `[ranking].detail` says."""
    from stats import metrics
    return [m for k in keys if (m := k.partition(":")[0]) in metrics.REGISTRY]


def chosen(document, keys: list[str]):
    """The summary's sections that `keys` name, in their order: `leaderboard`, `head-to-head`, `category:<name>` (a whole
    category's section), or a metric (`chi2_ndf`: its ranking, strata against curves and table; `:ranking`, `:crossed`,
    `:table` for one). Its facts and notes stay (only the notes its items name are numbered). (The document, the keys it has
    no part for.)"""
    by_key = {s.key: s for s in document.sections}
    kept, missing = [], []
    for key in keys:
        statistic, _, part = key.partition(":")
        if statistic == "category":
            section, wanted = by_key.get(f"category-{part}"), None
        elif statistic in by_key and not part:
            section, wanted = by_key[statistic], None
        else:
            wanted = {statistic, f"{statistic}-ranking", f"{statistic}-crossed"} if not part else \
                {statistic} if part == "table" else {f"{statistic}-{part}"}
            section = next((s for s in document.sections if any(i.key in wanted for i in s.items)), None)
        wanted = wanted if wanted is None else wanted | {f"{k}-made" for k in wanted}      # an item and its "Made by"
        items = [] if section is None else [i for i in section.items if wanted is None or i.key in wanted]
        if items:
            kept.append(dataclasses.replace(section, items=items))
        else:
            missing.append(key)
    return dataclasses.replace(document, sections=kept), missing


@dataclass
class Typeset:
    """Statistics typeset in the report: a source's part of its summary, or its pages' bar tables, as
    LaTeX in the report's own fonts (figures/typeset.py), the numbers they are made from beside them (R6)."""
    title: str                   # its block's title, its line in the contents
    tagline: str
    lines: list[str]
    data: list[Path]             # the CSVs beside it
    page: Path | None = None     # the same document as one HTML page, for index.html
    toc: str = ""                # its line in the contents, when not its title
    notes: dict = field(default_factory=dict)    # the notes its items name, every one (key → text)
    refer: bool = False          # its definitions are How the numbers are made's, not its own
    record: tuple = ()           # its ranking's record, (title or "", sentence, formula) a line, when it shows the leaderboard;
                                 # a formula is (LaTeX, plain) or ()


#: The notes How the numbers are made gives: each statistic's definition (stat-<key>), how a page is compared and how
#: points play their matches; a statistics part then leaves them out. How points are ranked is the record's.
METHOD_NOTES = ("compared", "h2h")


def _method_note(key: str) -> bool:
    return key.startswith(("stat-", "category-")) or key in METHOD_NOTES


def _measuring():
    """Matplotlib, headless: document.py measures text with it."""
    import matplotlib
    matplotlib.use("Agg")


def _settings(csv_path: Path):
    """The settings a statistics.csv was ranked with: its statistics.json's `ranking` (and its sources), the defaults for a
    csv without."""
    from stats import ranking
    side = statstable.sidecar(csv_path) or {}
    return ranking.settings_of(side.get("ranking"), statstable.FLAGS.get(), side.get("ranking_sources"))


def _ranked(csv_path: Path, rows: list[dict]):
    """A statistics.csv's rows ranked as its statistics.json says (its settings, `page_weights`, and each point's
    `values`)."""
    from stats import ranking
    side = statstable.sidecar(csv_path) or {}
    st = _settings(csv_path)
    shown = [r for r in rows if not str(r.get("object", "")).startswith("/overlay/")]
    return ranking.rank(shown, st, side.get("page_weights"), dict(side.get("values") or {}))


def _part(build: _Build, drawer, part: Part, folder: Path, stem: str, say, method: bool = False,
          density: str = "normal") -> Typeset | None:
    """A source's statistics, the sections chosen, typeset (its facts, its items, its notes numbered at its end;
    `method`: those How the numbers are made gives left out); beside it its numbers, stats/<section>/<stem>__<set>.csv
    (the statistics.csv they were read from), and the same document, every note kept, as one HTML page."""
    heading = statstable.heading_of(part.csv.parent) if part.csv.is_relative_to(part.source.folder) else \
        f"{part.source.address} · {part.set}" + (" · as this report measures it" if part.look else "")
    _measuring()
    rows = statstable.read(part.csv)
    document, gone = chosen(drawer.summary_model(rows, heading, _ranked(part.csv, rows), detail_of(part.keys)), part.keys)
    gone = [k for k in gone if not (part.optional and (k.startswith("category:") or k in ("marginals", "baseline", "head-to-head")))]
    if gone:
        say(f"report: {heading} has no {', '.join(gone)} (too few curves or strata for them)")
    if not document.sections:
        return None
    numbers = drawer.document.note_numbers(document)
    target = folder / f"{stem}__{slug(part.set)}"
    data = target.with_suffix(".csv")
    build.copy(part.csv, data)
    page = build.write(target.with_suffix(".html"), drawer.webpage.render(document, numbers, _scale(drawer)))
    summary = statstable.summary_folder(part.csv.parent) / "summary.html"
    if summary.is_file():
        build.copy(summary, build.out / STATS / "summaries" / f"{slug(part.source.address)}__{slug(part.set)}.html")
    made = next((f for f in document.front if f.key == "front-method"), None)
    record = tuple((line[1] if line[3] is True else "", "" if line[3] is True else line[1], tuple(line[4]) if len(line) > 4 else ())
                   for line in made.lines) \
        if made is not None and any(s.key == "leaderboard" for s in document.sections) else ()
    shown = dataclasses.replace(document, notes={k: v for k, v in document.notes.items() if not _method_note(k)},
                                front=[f for f in document.front if f.key != "front-method"]) if method else document
    lines = _typeset().document(shown, drawer.document.note_numbers(shown), _typeset().measured(_scale(drawer), density),
                                _layout().tex, TEXT_W)
    return Typeset(heading, "statistics" + (" · as this report measures it" if part.look and "measures" not in heading else ""),
                   lines, [data], page, notes={k: document.notes[k] for k in numbers}, refer=method, record=record)


def _scale(drawer):
    """The report's statistics' look (W8), a document.Scale: stats' defaults (framework/stats/style.toml), their colours
    and maps the report's own, palettes.toml's [report], as before round 41."""
    from . import look
    from .palettes import load as load_palettes
    report, base = load_palettes().report, look.defaults("stats")
    colours = {key: report["grid" if key == "gridline" else key] for key in base["colours"]}
    maps = {"map": report["scale"], "ratio_map": report["ratio"]}
    return drawer.document.Scale({**base, "colours": colours, "summary": {**base["summary"], **maps}})


#: A figure's data: each curve's bins as the run made them (before the page's normalisation), and the
#: data's, read from the YODAs its page document names.
FIGURE_COLUMNS = ("curve", "label", "xlow", "xhigh", "y", "err_down", "err_up")


def _page_document(figure: Figure, drawings: list[Drawing]) -> Path | None:
    """A figure's page document: in its drawing's work/ when it was drawn for the report, else in its source's
    cache (.cache/<A>/plots/<E>/<R>/<set>/<page>.toml); None when there is none."""
    source = figure.source
    if source is None or figure.file is None:
        return None
    drawn = next((d for d in drawings if d.results is not None and figure.file.is_relative_to(d.results)), None)
    work = drawn.folder / "work" if drawn else plotdoc._folders(source.folder, source.assignment).cache
    path = work / figure.set / f"{figure.page}.toml"
    return path if path.is_file() else None


class _Yodas:
    """The YODA files a build reads figures' data from, each read once per analysis (YODA's Python, the stack's);
    none without it."""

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


def _figure_data(build: _Build, figure: Figure, document: Path, target: Path, yodas: _Yodas) -> Path | None:
    """figures/<section>/<stem>.csv: each curve of the figure's page document, a row a bin (FIGURE_COLUMNS), its
    member's YODA read; the page's data as curve `data`. Made again only when the page document or a YODA it names
    changed."""
    source = figure.source
    members = {m.point.name: m for m in source.members}
    page = tomllib.loads(document.read_text(encoding="utf-8"))
    wanted = []
    for curve in page.get("curve", []):                 # round 24: its point and YODA path; before, Paint's ROOT name
        member = str(curve.get("point") or str(curve.get("object", "")).partition("/")[0])
        found = members.get(member)
        if found is not None and found.yoda is not None and found.yoda.is_file() and curve.get("path"):
            wanted.append((member, str(curve.get("label", member)), found.yoda, str(curve["path"])))
    data = page.get("data")
    if isinstance(data, dict) and data.get("path") and data.get("yoda") and Path(str(data["yoda"])).is_file():
        wanted.append(("data", str(data.get("label", "data")), Path(str(data["yoda"])), str(data["path"])))   # its own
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
    return build.stamped(target, key, make)[0]


@dataclass
class Configs:
    """What a tool was given as the report shows it (A9): the Given, its baseline as a card and its varied lines
    as a CSV, in tools/<NN>_<section>/<MM>_<source>/."""
    given: Given
    baseline: Path | None
    varied: Path | None


def _configs(build: _Build, item: Given, folder: Path) -> Configs:
    """tools/…/<tag>.baseline<ext> (the lines every point had, as the card has them) and <tag>.varied.csv (a row a
    point, a column a key; else a row a line), each written when it changed."""
    baseline = build.write(folder / f"{item.tag}.baseline{item.ext}", "\n".join(item.baseline) + "\n") \
        if item.ext and item.baseline else None
    varied = None
    if any(lines for _, _, lines in item.varied):
        buffer = io.StringIO()
        out = csv.writer(buffer, lineterminator="\n")
        table = item.table()
        if table is not None:
            out.writerow(["point", "label", *table[0]])
            out.writerows([point, label, *(row.get(k, "") for k in table[0])] for (point, label, _), row in zip(item.varied, table[1]))
        else:
            out.writerow(["point", "label", "line"])
            out.writerows([point, label, line] for point, label, lines in item.varied for line in lines)
        varied = build.write(folder / f"{item.tag}.varied.csv", buffer.getvalue())
    return Configs(item, baseline, varied)


def _place(build: _Build, plan: Plan, say) -> tuple[list[tuple[Section, list]], "Prose | None"]:
    """Every section's figures copied into figures/<NN>_<section>/, each with its data (a CSV, from its page
    document's YODAs), its statistics and bar tables typeset, their numbers into stats/<NN>_<section>/; each grid
    and part as the report shows it; and How the numbers are made, for the statistics shown."""
    drawer = statstable.summary()                        # the summary module: its model, document and web page
    method = plan.method and plan.shows_numbers()
    yodas = _Yodas()
    figures = sum(1 for s in plan.sections for g in s.grids for f in g.figures if f.source is not None)
    if figures and yodas.yoda is None:
        say("report: no YODA module here, so no figure's data beside it (figures/…/<page>.csv)")
    data, done = 0, 0
    placed = []
    for number, section in enumerate(plan.sections, 1):
        name = f"{number:02d}_{slug(section.title)}"
        grids: list[Placed] = []
        count = 0
        for grid in section.grids:
            files, pngs = [], []
            for figure in grid.figures:
                count += 1
                stem = f"{count:03d}_{slug(figure.source.folder.name)}_{slug(figure.page)}" if figure.source else \
                    f"{count:03d}_{slug(figure.page)}"
                shown, png = _figure(build, figure, build.out / FIGURES / name, stem)
                files.append(shown)
                pngs.append(png)
                document = _page_document(figure, plan.drawings) if yodas.yoda is not None else None
                if document is not None and _figure_data(build, figure, document, shown.with_suffix(".csv"), yodas):
                    data += 1
                done += 1
                if hasattr(say, "count"):                    # a progress.Reporter: the figure placed
                    say.count("report", done)
            columns = grid.columns or (1 if len(files) == 1 else plan.look.columns)
            caption = grid.batch if "pages" in section.spec else "" if "files" in section.spec else grid.caption
            head, set_ = grid.head, grid.figures[0].set if "pages" in section.spec else ""
            grids.append(Placed(caption, files, [f.label for f in grid.figures],
                                [f"page={f.sheet}" if f.sheet else "" for f in grid.figures], pngs,
                                columns, _aspect(grid.figures[0].file), head=head,
                                toc=(head.set if len(plan.sources) == 1 else f"{head.set} · {head.address}") if head else
                                caption if "compare" in section.spec else "",
                                title=" · ".join(part for part in (set_, caption) if part) or section.title))
        for k, part in enumerate(section.parts, 1):
            shown = _part(build, drawer, part, build.out / STATS / name, f"{k:02d}_{slug(part.source.folder.name)}", say, method,
                           plan.look.density)
            if shown is not None:
                shown.toc = f"{part.set} · statistics" if len(plan.sources) == 1 and not part.look else ""
                grids.append(shown)
        sources = list(dict.fromkeys(g.source.address for g in section.given))
        for item in section.given:
            mm = sources.index(item.source.address) + 1
            grids.append(_configs(build, item, build.out / TOOLS / name / f"{mm:02d}_{slug(item.source.folder.name)}"))
        placed.append((section, grids))
    build.data = data
    shown = [g for _, grids in placed for g in grids if isinstance(g, Typeset)]
    return placed, _method(drawer, shown, plan) if method and shown else None


@dataclass
class Prose:
    """How the numbers are made, as report.tex and index.html show it."""
    lines: list[str]
    html: str


def _sentence(text: str) -> str:
    """`text` as a sentence: a Latin first letter upper-cased; a symbol (χ², Δ) stays as it is, a capital Χ being another letter."""
    return text[:1].upper() + text[1:] if text[:1].isascii() else text


def _ended(text: str) -> str:
    """A sentence to run on with others: with its full stop, which a note may leave out."""
    return text if text.rstrip().endswith((".", "?", "!", ".)")) else text.rstrip() + "."


def _method(drawer, shown: list[Typeset], plan: Plan) -> Prose:
    """How the numbers are made, from the notes of the statistics shown: how a page is compared; each statistic
    shown, in the summary's order, its name, its formula set as display math and what it sums over and means, a
    paragraph each; how points are ranked, each leaderboard's record (a paragraph a stage, once for records alike); and how
    they play their matches."""
    typeset, tex, esc = _typeset(), _layout().tex, html.escape
    notes: dict = {}
    for item in shown:
        notes.update({k: v for k, v in item.notes.items() if k not in notes})
    records = list(dict.fromkeys(item.record for item in shown if item.record))
    registry = drawer.M.REGISTRY
    used = sorted((k[5:] for k in notes if k.startswith("stat-") and k[5:] in registry),
                  key=lambda n: (list(drawer.M.CATEGORIES).index(registry[n].category), list(registry).index(n)))
    asked = [p for p in drawer.M.CATEGORIES if f"category-{p}" in notes]
    where = "below" if plan.context == "first" else "above"
    lines = [rf"\hdNote{{What each number in the statistics {where} is: how a page is compared with its "
             r"reference, each metric's formula and what it says, and how points are ranked.}"]
    page = [f"<p>What each number in the statistics {where} is.</p>"]

    def heading(title: str) -> None:
        lines.extend([r"\hdKeep{110bp}\phantomsection\addcontentsline{toc}{subsection}{" + tex(title) + "}",
                      rf"\hdStatSection{{{tex(title)}}}"])
        page.append(f"<h3>{esc(title)}</h3>")

    def paragraphs(texts: list[str]) -> None:
        lines.extend(typeset.paragraph(_sentence(text), tex) for text in texts)
        page.extend(f"<p>{esc(_sentence(text))}</p>" for text in texts)
    if "compared" in notes:
        heading("How a page is compared")
        paragraphs([drawer.COMPARED])
    if asked:
        heading("What each category asks")
        paragraphs([notes[f"category-{p}"] for p in asked])
    if used:
        heading("The metrics")
        for key in used:
            title = drawer.M.title_of(key)
            rest = notes[f"stat-{key}"].removeprefix(f"{title}: ")
            formula = drawer.M.FORMULAS.get(key)
            if formula:
                lines.extend(typeset.definition(title, formula, _sentence(rest), tex))
                page.append(f"<p><strong>{esc(title)}</strong>: {esc(_sentence(rest))}</p>")
            else:
                paragraphs([f"{title}: {rest}"])
    if records:
        heading("How points are ranked")
        for k, record in enumerate(records):
            stages: list[tuple[list[str], list]] = []        # a stage's sentences, and its formulas, set after them
            for title, line, formula in record:
                if title:
                    stages.append(([f"{title}."], []))
                elif stages:
                    stages[-1][0].append(line)
                    if formula:
                        stages[-1][1].append(formula)
                else:                                            # before the first stage: where the choices come from
                    stages.append(([line], []))
            if len(records) > 1:
                paragraphs([f"Leaderboard {k + 1} of {len(records)}, ranked as follows."])
            for texts, formulas in stages:
                if len(texts) > 1 and texts[1].startswith(texts[0][:-1] + ":"):     # "Gates." before "Gates: off …": once
                    texts = texts[1:]
                paragraphs([" ".join(_ended(text) for text in texts)])
                lines.extend(typeset.display(latex) for latex, _ in formulas)
                page.extend(drawer.webpage.formula(plain) for _, plain in formulas)
    if "h2h" in notes:
        heading("Head to head")
        paragraphs([notes["h2h"]])
    return Prose(lines, "\n".join(page))


def _breakable(text: str) -> str:
    """Text for LaTeX that may break after a / or an _ (an address, a folder's name)."""
    return _layout().tex(text).replace("/", "/\\allowbreak{}").replace("\\_", "\\_\\allowbreak{}")


def _rows(placed: Placed) -> tuple[float, float, list[tuple[int, int]]]:
    """A grid as rows of panels, a picture each, so that a page breaks between them: (cell width, cell height,
    each row's first and last figure)."""
    columns = placed.columns
    cw = (TEXT_W - (columns - 1) * GAP) / columns
    ch = min(cw / placed.aspect, ROW_MOST - placed.label)
    return cw, ch, [(start, min(len(placed.files), start + columns)) for start in range(0, len(placed.files), columns)]


def _stat(path: Path | None) -> str:
    try:
        info = path.stat()
        return f"{info.st_size}:{info.st_mtime_ns}"
    except (AttributeError, OSError):
        return "-"
