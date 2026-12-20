"""A document's prose (round 43 P2, R43 § Prose, D13): the Markdown subset to TeX and to HTML, each output's specials
escaped, anything else text; Jinja2 strict, a missing field refused naming it; terms linked at their first use;
maths written twice."""

from __future__ import annotations

import pytest

from documents import prose
from core.primitives.errors import HeimdallError


@pytest.mark.parametrize("text, tex, html", [
    ("**bold**", r"\textbf{bold}", "<p><strong>bold</strong></p>"),
    ("*italic*", r"\emph{italic}", "<p><em>italic</em></p>"),
    ("`co_de`", r"\texttt{co\_de}", "<p><code>co_de</code></p>"),
    ("[the docs](https://x.org/a#b)", r"\href{https://x.org/a\#b}{the docs}", '<p><a href="https://x.org/a#b">the docs</a></p>'),
    ("**a *b* c**", r"\textbf{a \emph{b} c}", "<p><strong>a <em>b</em> c</strong></p>"),
])
def test_each_mark_both_ways(text, tex, html):
    assert prose.markup(text, "tex") == tex
    assert prose.markup(text, "html") == html


def test_each_special_escaped_both_ways():
    text = r"a\b {c} $5 & #1 ^2 x_y 50% ~ <i> \"q\" 'r'"
    tex = prose.markup(text, "tex")
    for raw, escaped in (("\\", r"\textbackslash{}"), ("{", r"\{"), ("$", r"\$"), ("&", r"\&"), ("#", r"\#"),
                         ("^", r"\textasciicircum{}"), ("_", r"\_"), ("%", r"\%"), ("~", r"\textasciitilde{}")):
        assert escaped in tex, raw
    assert "<i>" in tex
    html = prose.markup(text, "html")
    assert "&lt;i&gt;" in html and "&amp;" in html and "&quot;" in html and "&#x27;" in html and "<i>" not in html


@pytest.mark.parametrize("text", ["**open", "*open", "`open", "[text](no close", "# not a heading", "> not a quote"])
def test_a_mark_left_open_or_outside_the_subset_is_text(text):
    assert prose.markup(text, "html") == f"<p>{prose.escape(text, 'html')}</p>"
    assert prose.markup(text, "tex") == prose.escape(text, "tex")


def test_paragraphs_and_lists():
    text = "One line\nand its next.\n\n- first\n- second, **bold**\n  continued\n\nAfter."
    assert prose.markup(text, "html") == ("<p>One line and its next.</p>\n<ul><li>first</li><li>second, <strong>bold"
                                          "</strong> continued</li></ul>\n<p>After.</p>")
    assert prose.markup(text, "tex") == ("One line and its next.\n\n\\begin{itemize}\n\\item first\n\\item second, "
                                         "\\textbf{bold} continued\n\\end{itemize}\n\nAfter.")


@pytest.fixture
def templates(tmp_path, monkeypatch):
    """A templates folder of the test's own, the environment read from it."""
    monkeypatch.setattr(prose, "TEMPLATES", tmp_path)
    prose.environment.cache_clear()
    yield tmp_path
    prose.environment.cache_clear()


def _write(root, name, text):
    path = root / f"{name.replace('.', '/', 1)}.j2"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_a_template_renders_to_both_outputs(templates):
    _write(templates, "s.finding", "{% for q in qs %}\n- `{{ q.name }}`: best **{{ q.best | num }}** of {{ q.n }}\n{% endfor %}")
    fields = {"qs": [{"name": "pdf_set", "best": 1234.5, "n": 3}, {"name": "mpi", "best": 0.01234, "n": 2}]}
    assert prose.Prose("html").render("s.finding", fields) == \
        "<ul><li><code>pdf_set</code>: best <strong>1,234</strong> of 3</li><li><code>mpi</code>: best <strong>0.0123</strong> of 2</li></ul>"
    assert prose.Prose("tex").render("s.finding", fields) == \
        "\\begin{itemize}\n\\item \\texttt{pdf\\_set}: best \\textbf{1,234} of 3\n\\item \\texttt{mpi}: best \\textbf{0.0123} of 2\n\\end{itemize}"


def test_a_missing_field_is_refused_naming_the_template_and_the_field(templates):
    _write(templates, "s.ask", "Which {{ thing }}?")
    with pytest.raises(HeimdallError) as caught:
        prose.Prose("tex").render("s.ask", {"other": 1})
    assert "s.ask" in str(caught.value) and "'thing' is undefined" in str(caught.value) and "other" in caught.value.hint


def test_a_missing_template_is_refused(templates):
    with pytest.raises(HeimdallError, match="no template 's.none'"):
        prose.Prose("html").render("s.none", {})


def test_a_terms_first_use_links_and_later_ones_do_not(templates):
    _write(templates, "s.a", "The {{ term('loss') }} and the {{ term('peer_group') }}; again the {{ term('loss') }}.")
    html = prose.Prose("html")
    said = html.render("s.a", {})
    assert said == ('<p>The <a class="term" href="#term-loss">loss</a> and the <a class="term" '
                    'href="#term-peer_group">peer group</a>; again the loss.</p>')
    assert [d[0] for d in html.definitions()] == ["term-loss", "term-peer_group"]
    tex = prose.Prose("tex").render("s.a", {})
    assert tex.count(r"\hyperlink{term-loss}{loss}") == 1 and tex.endswith("again the loss.")


def test_an_unknown_term_is_refused(templates):
    _write(templates, "s.a", "{{ term('los') }}")
    with pytest.raises(HeimdallError, match="no term 'los'"):
        prose.Prose("html").render("s.a", {})


def test_maths_is_written_twice_and_the_markup_leaves_it_alone(templates):
    _write(templates, "s.a", "Its {{ math('\\\\chi^2/N_{\\\\rm dof}', 'χ²/N') }} is *small*.")
    assert prose.Prose("tex").render("s.a", {}) == "Its $\\chi^2/N_{\\rm dof}$ is \\emph{small}."
    assert prose.Prose("html").render("s.a", {}) == '<p>Its <span class="math">χ²/N</span> is <em>small</em>.</p>'


def test_a_number_links_to_its_method_line(templates):
    _write(templates, "s.a", "loss {{ method(0.5 | num, 'cost') }}")
    assert prose.Prose("html").render("s.a", {}) == '<p>loss <a href="#method-cost">0.5</a></p>'
    assert prose.Prose("tex").render("s.a", {}) == r"loss \hyperlink{method-cost}{0.5}"


def test_every_shipped_term_has_a_text():
    assert all(entry.get("text") for entry in prose.terms().values())
