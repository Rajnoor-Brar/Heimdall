"""The documents engine's fixture (round 43 P3, P4): the summary preset filled with made-up data a block of each kind
holds, its view figures small files written under a folder, and a Scale in stats' look. Read by the documents tests and
the P3.4 and P6.3 milestones."""

from __future__ import annotations

import zlib
from pathlib import Path

from documents import build, model

#: The views the fixture draws, each its pages.
VIEWS = {"leaderboard": 1, "marginals": 1, "strata": 12, "pareto": 1}


def png(path: Path, rgb=(40, 90, 160)) -> None:
    """A 4×3 PNG of one colour."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")
    raw = b"".join(b"\x00" + bytes(rgb) * 4 for _ in range(3))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", (4).to_bytes(4, "big") + (3).to_bytes(4, "big") + b"\x08\x02\x00\x00\x00")
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def pdf(path: Path, pages: int = 1) -> None:
    """A PDF of `pages` blank pages, a small rectangle on each, which pdflatex and lualatex include."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Kids [" + " ".join(f"{3 + 2 * k} 0 R" for k in range(pages)) + f"] /Count {pages} >>"]
    for k in range(pages):
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 120] /Contents {4 + 2 * k} 0 R >>")
        stream = f"0.2 0.4 0.7 rg 10 10 {20 + 10 * k} 50 re f"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    out, offsets = "%PDF-1.4\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{n} 0 obj\n{body}\nendobj\n"
    start = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))


def figures(folder: Path) -> dict[str, model.Images]:
    """Each view's figures under `folder`/views/<view>/: a PNG and an SVG a page, one PDF of pages, a CSV."""
    out = {}
    for view, pages in VIEWS.items():
        where = folder / "views" / view
        where.mkdir(parents=True, exist_ok=True)
        pdf(where / f"{view}.pdf", pages)
        (where / f"{view}.csv").write_text(f"# pages: {list(range(1, pages + 1))}\na,b\n1,2\n", encoding="utf-8")
        files, printed = [], []
        for n in range(1, pages + 1):
            stem = where / f"{view}_{n:02d}"
            png(stem.with_suffix(".png"))
            stem.with_suffix(".svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="4" height="3"/>',
                                                encoding="utf-8")
            rel = stem.relative_to(folder).with_suffix(".png").as_posix()
            files.append((rel, f"{view} page {n}", (where / f"{view}.csv").relative_to(folder).as_posix(), n > 1))
            printed.append((str(where / f"{view}.pdf"), f"{view} page {n}", n))
        out[view] = model.Images(f"view-{view}", f"The {view} view", files, only="", printed=printed)
    return out


def scale():
    """A Scale in stats' look (plot/figures/scale.Scale; the engine is handed one)."""
    from painter.figures import scale as scales
    from plots.plot_style import stats_look
    return scales.Scale(stats_look())


def leaderboard() -> list:
    rows = [model.Row("point_a", [model.Cell("1"), model.Cell("0.42")]),
            model.Row("point_b & co", [model.Cell("2"), model.Cell("1.3", fill=model.Paint("map", 0.6))]),
            model.Row("mean", [model.Cell(""), model.Cell("0.86")], pinned=True)]
    table = model.Table("leaderboard", "Leaderboard", ["rank", "loss ↓0"], rows, subtitle="shaded by cost", notes=("legend",))
    ranking = model.Ranking("category-trend-ranking", "Trend: each point's cost", ["point_a", "point_b"], [0.2, 41.0],
                            notes=("legend",))
    return [table, ranking]


def filled(folder: Path, document: model.Document | None = None) -> tuple[model.Document, model.Filled]:
    """The summary preset filled with the fixture's data: every non-round-57 kind once at least."""
    document = document or build.build("summary")
    views = figures(folder)
    data = {"title": {"title": "Statistics", "subtitle": "fixture / errand / Run", "kicker": "Heimdall statistics"},
            "contents": True,
            "overview.1": {"tiles": [(2, "points"), (12, "observables")], "facts": ["2 points, each a run of the generator."]},
            "overview.3": [views["leaderboard"]], "overview.4": leaderboard()[:1],
            "marginals.1": [views["marginals"]],
            "strata.1": [views["strata"]],
            "tradeoffs.1": [views["pareto"]],
            "category-trend.1": [leaderboard()[1]],
            "method.1": [model.Text("method-cost", "Cost", [("", "Each metric's value made comparable (the registry).",
                                                              "", False, (r"c = \min(1, z)", "c = min(1, z)"))]),
                         model.Text("method-order", "Order", [("", "By loss, lower first.", "", False)])]}
    fields = {"overview": {}, "marginals": {}}
    notes = {"legend": "↓0 Lower the Better, and never below 0.", "unused": "never named"}
    meta = {"crumbs": [("work dir", ""), ("fixture", ""), ("all", "")], "links": [("plots", "../plots/index.html")],
            "version": "0.0-test", "date": "2026-12-12", "stamp": "3:abc123", "colours": {}}
    return document, model.Filled(data, notes, fields, meta)
