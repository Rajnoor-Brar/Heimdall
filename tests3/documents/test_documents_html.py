"""A document as one web page in the shell (round 43 P3.1–P3.2, R43 § The web pages, D15, D17, D20): the fixture's page
holds every section in the tree's order; every id unique; every internal link resolves; the contents' anchors are the
sections' ids; self-contained but for its figures; SVG unless past svg_max_kb; the moved items unchanged."""

from __future__ import annotations

import re
from html.parser import HTMLParser

import documents_fixture as fx
import pytest

from documents import html as page
from documents import model


class Read(HTMLParser):
    """Every id, every href, every src, the sidebar's links, and the sections in order."""

    def __init__(self):
        super().__init__()
        self.ids, self.hrefs, self.srcs, self.sections, self.toc, self.scripts = [], [], [], [], [], []
        self._in_toc = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "nav" and "data-toc" in a:
            self._in_toc = 1
        if tag == "a" and "href" in a:
            self.hrefs.append(a["href"])
            if self._in_toc:
                self.toc.append(a["href"])
        if "src" in a:
            self.srcs.append(a["src"])
        if tag == "section" and "data-section" in a:
            self.sections.append(a["id"])
        if tag == "script":
            self.scripts.append(a)

    def handle_endtag(self, tag):
        if tag == "nav" and self._in_toc:
            self._in_toc = 0


@pytest.fixture
def rendered(tmp_path):
    document, filled = fx.filled(tmp_path)
    shown = model.shown(document, filled)
    text = page.render(shown, filled, fx.scale(), tmp_path, pages={"overview": 3, "strata": 7}, pdf="summary.pdf")
    (tmp_path / "summary.html").write_text(text, encoding="utf-8")
    read = Read()
    read.feed(text)
    return shown, filled, text, read, tmp_path


def test_the_page_holds_every_shown_section_in_the_trees_order(rendered):
    shown, _, _, read, _ = rendered
    assert read.sections == [s.id for _, s in shown.sections()]
    assert read.sections == ["overview", "marginals", "strata", "tradeoffs", "category-trend", "method"]


def test_a_section_with_nothing_to_show_is_left_out_and_the_numbers_close_up(rendered):
    shown, _, text, _, _ = rendered
    assert "best-by-value" not in text and "category-accuracy" not in text
    assert model.numbered(shown)["category-trend"] == "5.1" and model.numbered(shown)["method"] == "6.1"


def test_every_id_is_unique(rendered):
    ids = rendered[3].ids
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})


def test_every_internal_link_resolves_and_every_file_is_there(rendered):
    _, _, _, read, folder = rendered
    for href in read.hrefs:
        if href.startswith("#"):
            assert href[1:] in read.ids, href
        elif not href.startswith(("summary.pdf#page=", "../plots/")):
            assert (folder / href).is_file(), href
    for src in read.srcs:
        assert (folder / src).is_file(), src


def test_the_contents_anchors_are_the_sections_ids_and_link_their_pdf_pages(rendered):
    shown, _, text, read, _ = rendered
    anchors = [h[1:] for h in read.toc if h.startswith("#")]
    assert anchors == [x for p in shown.parts for x in (model.anchor(p), *(s.id for s in p.sections))]
    assert 'href="summary.pdf#page=3"' in text and 'href="summary.pdf#page=7"' in text


def test_the_page_is_self_contained_but_for_its_figures(rendered):
    _, _, text, read, _ = rendered
    assert not [s for s in read.scripts if "src" in s] and "<link" not in text
    assert "function sortRows" in text and "--surface" in text
    assert all(src.startswith("views/") for src in read.srcs)


def test_a_figure_is_its_svg_and_its_png_past_the_cap(rendered, tmp_path):
    _, _, text, _, folder = rendered
    assert 'src="views/leaderboard/leaderboard_01.svg"' in text
    big = folder / "views" / "pareto" / "pareto_01.svg"
    big.write_text("x" * 3000, encoding="utf-8")
    assert page.web_file("views/pareto/pareto_01.png", folder, max_kb=2) == "views/pareto/pareto_01.png"
    assert page.web_file("views/pareto/pareto_01.png", folder) == "views/pareto/pareto_01.svg"
    assert rendered[0].layout["web"]["svg_max_kb"] == page.SVG_MAX_KB == 400


def test_a_figure_links_its_pdf_svg_png_and_csv(rendered):
    text = rendered[2]
    assert re.search(r'<span class="formats"><a href="views/strata/strata_01.svg">SVG</a> · <a href="views/strata/'
                     r'strata_01.png">PNG</a> · <a href="views/strata/strata.csv">CSV</a>', text)


def test_a_views_cut_is_said_on_the_page_which_holds_every_figure(rendered):
    text = rendered[2]
    assert "The PDF holds the first 10 of these 12; this page holds every one." in text
    assert text.count('alt="strata page') == 12


def test_the_shell_has_its_crumbs_footer_and_theme(rendered):
    text = rendered[2]
    assert '<html lang="en" data-shell="document">' in text and '<button type="button" data-theme' in text
    assert "work dir</span> › <span>fixture" in text and "Heimdall 0.0-test · 2026-12-12 · stamp <code>3:abc123</code>" in text
    assert "prefers-color-scheme: dark" in text


def test_a_note_named_is_numbered_and_one_not_named_is_not_listed(rendered):
    _, filled, text, _, _ = rendered
    assert '<li id="note-1" value="1">' in text and "never named" not in text


def test_the_record_stages_are_the_method_anchors(rendered):
    read = rendered[3]
    assert "method-cost" in read.ids and "method-order" in read.ids


def test_a_web_page_alone_block_and_a_pdf_alone_one(tmp_path):
    document, filled = fx.filled(tmp_path)
    section = model.Section("s", "S", (model.Raw("s.1", only="html", text="<b>web</b>"),
                                       model.Raw("s.2", only="pdf", text="\\textbf{pdf}"),
                                       model.TableBlock("s.3", table="x")))
    document = model.Document("d", "D", (), (model.Part("p", "P", (section,)),), document.layout)
    filled.data.update({"s.1": "<b>web</b>", "s.2": "\\textbf{pdf}", "s.3": fx.leaderboard()[:1]})
    text = page.render(document, filled, fx.scale(), tmp_path)
    assert "<b>web</b>" in text and "textbf" not in text


def test_a_table_is_sortable_and_its_pinned_row_stays_last():
    table = fx.leaderboard()[0]
    lines = page._table(table, {"legend": 1}, fx.scale())
    assert '<table class="sortable" data-sort>' in "".join(lines) and '<tr data-i="2" class="pin">' in "".join(lines)


# ── round 57 P7: the explorer ─────────────────────────────────────────────────────────────────────

def explorer_page(scratch, table=None, max_kb=2000, rename=None):
    """A stat set's explorer from a ranked cube (test_chain's), with one drawn view; (page, its text, its data)."""
    import json
    from documents import explorer as dexplorer
    from stats import chain, explorer, ranking
    from test_chain import cube_rows
    rows, values = cube_rows()
    if rename:
        for row in rows:
            row["point"] = rename.get(row["point"], row["point"])
        values = {rename.get(p, p): v for p, v in values.items()}
    folder = scratch / "statistics" / "s"
    numbers = folder / "numbers"
    numbers.mkdir(parents=True)
    explorer.write(numbers, chain.rank(rows, ranking.settings_of(table or {}), None, values),
                   {"pair": ["ana/d01-x01-y01", "ana/d02-x01-y01"]})
    (folder / "views" / "leaderboard").mkdir(parents=True)
    (folder / "views" / "leaderboard" / "leaderboard.png").write_bytes(b"x")
    views = [{"view": "leaderboard", "title": "Leaderboard", "path": "views/leaderboard/leaderboard.png", "caption": "all",
              "csv": ""}, {"view": "gone", "title": "Gone", "path": "views/gone/gone.png", "caption": "", "csv": ""}]
    data = dexplorer.payload(numbers, "s", "run · s", values, {"pdf": "PDF"}, views, max_kb)
    page = dexplorer.write(folder, data, {"crumbs": [("run", ""), ("s", "")], "links": [("summary", "summary.html")],
                                          "version": "0", "date": "2026-12-12", "stamp": ""})
    return page, page.read_text(encoding="utf-8"), json.loads((folder / dexplorer.DATA).read_text(encoding="utf-8"))


def test_the_explorer_is_one_page_its_data_embedded_and_beside_it(scratch):
    """P7.1, P7.2: the shell's explorer kind; a slider a category, a group, an observable in no group; the live views;
    the snippet; each drawn view recorded (one not drawn left out); the JSON embedded parses to the one beside it."""
    import json
    page, text, data = explorer_page(scratch)
    assert 'data-shell="explorer"' in text and data["live"] and not data["recorded"]
    embedded = re.search(r'<script type="application/json" id="explorer-data">(.*?)</script>', text, re.S).group(1)
    assert json.loads(embedded) == data
    assert text.count('data-weight="category"') == len(data["categories"]) and text.count('data-weight="group"') == 1
    assert text.count('data-weight="observable"') == len(data["observables"]) - 2          # the pair's two by their group
    assert all(f'data-live="{v}"' in text for v in ("leaderboard", "parallel", "duet", "observables"))
    assert [q["name"] for q in data["quantities"]] == ["generator", "pdf", "tune"] and data["quantities"][1]["label"] == "PDF"
    assert [v["view"] for v in data["views"]] == ["leaderboard"] and "<span class=\"sub\">recorded</span>" in text
    ids = re.findall(r'\bid="([^"]+)"', text)
    assert len(ids) == len(set(ids)) and all(f'id="{h[1:]}"' in text for h in re.findall(r'href="(#[^"]+)"', text))
    for h in re.findall(r'(?:href|src)="([^"#]+)"', text):
        assert h == "summary.html" or (page.parent / h).is_file(), h


def test_the_explorer_is_recorded_naming_why(scratch):
    """P7.3, U3: a chain the page cannot follow, or costs past explorer_max_kb: no sliders, no costs, the reason at the top."""
    _, text, data = explorer_page(scratch / "a", {"aggregate": "fisher"})
    assert not data["live"] and not data["costs"] and "<input" not in text and " data-explorer>" not in text
    assert 'id="recorded-mode"' in text and '[ranking].aggregate is "fisher"' in text.replace("&quot;", '"')
    _, text, data = explorer_page(scratch / "b", max_kb=1)
    assert not data["live"] and any("past [web] explorer_max_kb (1)" in why for why in data["recorded"])


def test_no_point_closes_the_explorers_script(scratch):
    """D16: the embedded JSON has no `</`; a point named so is still read back whole."""
    import json
    _, text, data = explorer_page(scratch, rename={"py8_a_t1": "</script><b>x"})
    embedded = re.search(r'<script type="application/json" id="explorer-data">(.*?)</script>', text, re.S).group(1)
    assert "</" not in embedded and "</script><b>x" in json.loads(embedded)["points"]
