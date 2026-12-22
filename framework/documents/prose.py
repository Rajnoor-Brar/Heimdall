"""framework/documents/prose.py — a document's prose (round 43 P2, R43 § Prose, D13, D14): a Markdown subset of our own
inside Jinja2 templates, to TeX and to HTML.

* **The markup** (`markup(text, out)`): paragraphs (blank lines between), `- ` lists, `**bold**`, `*italic*`,
  `` `code` `` and `[text](url)` links. Each output's specials are escaped (TeX's ``\\ { } $ & # ^ _ % ~``, HTML's
  ``& < > " '``); anything outside the subset is text, escaped, never markup, and a mark left open is text.
* **The templates** are `templates/<section>/<slot>.j2`, named `<section>.<slot>`, rendered by one strict environment
  (StrictUndefined: a missing field is an error naming the template and the field); autoescape is off, the markup
  escapes. `Prose(out)` renders for one output and keeps a document's state: which terms it has used.
* **Filters and macros:** `num` (a number as the summary shows it), `term(name)` (terms.toml's; its first use in a
  document links to its definition, `term-<name>`, later ones do not), `math(tex, unicode)` (written twice, V377: TeX's
  `$…$` in the PDF, the Unicode on the web page), `method(text, stage)` (a number linked to its line of the method
  record, `method-<stage>`), `label(text)` (a point's label, its `$…$` mathtext set as the tables set it). A macro's output is raw for its renderer: the markup does not touch it.
"""

from __future__ import annotations

import functools
import html as _html
import re
import tomllib

import jinja2

from core.primitives.errors import HeimdallError, did_you_mean

from . import ROOT

TEMPLATES = ROOT / "templates"
TERMS = ROOT / "terms.toml"
OUTS = ("tex", "html")

#: A macro's output, held aside while the markup is read: ⟨n⟩ in two private-use characters.
_OPEN, _SHUT = "\ue000", "\ue001"
_HELD = re.compile(f"{_OPEN}(\\d+){_SHUT}")
_TEX = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
        "^": r"\textasciicircum{}", "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}", '"': r"\textquotedbl{}"}       # a key's quotes as typed
_LINK = re.compile(r"\[([^\[\]]+)\]\(([^()\s]+)\)")


def escape(text: str, out: str) -> str:
    """`text` with `out`'s specials escaped."""
    if out == "tex":
        return "".join(_TEX.get(c, c) for c in text)
    return _html.escape(text, quote=True)


def shown(value) -> str:
    """A number as the summary shows it (plot/figures/document.shown's rule): thousands grouped from 100 to a million,
    else three significant figures; not a number, as it is."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    return f"{value:,.0f}" if 100 <= abs(value) < 1e6 else f"{value:.3g}"


def _url(url: str, out: str) -> str:
    return url.replace("\\", "/").replace("%", r"\%").replace("#", r"\#") if out == "tex" else _html.escape(url, quote=True)


def _inline(text: str, out: str, held: list[str]) -> str:
    """One paragraph's or item's text, its marks read: code, links, bold, italic; a held macro put back raw."""
    parts, at, n = [], 0, len(text)
    while at < n:
        c = text[at]
        if c == _OPEN and (found := _HELD.match(text, at)):
            parts.append(held[int(found.group(1))])
            at = found.end()
            continue
        if c == "`" and (end := text.find("`", at + 1)) > at + 1:
            inner = escape(_HELD.sub(lambda h: held[int(h.group(1))], text[at + 1:end]), out)
            parts.append(rf"\texttt{{{inner}}}" if out == "tex" else f"<code>{inner}</code>")
            at = end + 1
            continue
        if c == "[" and (found := _LINK.match(text, at)):
            inner, url = _inline(found.group(1), out, held), _url(found.group(2), out)
            parts.append(rf"\href{{{url}}}{{{inner}}}" if out == "tex" else f'<a href="{url}">{inner}</a>')
            at = found.end()
            continue
        if text.startswith("**", at) and (end := text.find("**", at + 2)) > at + 2:
            inner = _inline(text[at + 2:end], out, held)
            parts.append(rf"\textbf{{{inner}}}" if out == "tex" else f"<strong>{inner}</strong>")
            at = end + 2
            continue
        if c == "*" and not text.startswith("**", at):
            end = at + 1
            while (end := text.find("*", end)) != -1 and text.startswith("**", end):
                end += 2
            if end > at + 1:
                inner = _inline(text[at + 1:end], out, held)
                parts.append(rf"\emph{{{inner}}}" if out == "tex" else f"<em>{inner}</em>")
                at = end + 1
                continue
        parts.append(escape(c, out))
        at += 1
    return "".join(parts)


def markup(text: str, out: str, held: list[str] | None = None) -> str:
    """`text` in the Markdown subset as `out` ("tex" or "html"): paragraphs and lists, each line's marks read."""
    held = held or []
    blocks, current, kind = [], [], None
    for line in text.splitlines():
        stripped = line.strip()
        item = stripped.startswith("- ")
        if not stripped:
            if current:
                blocks.append((kind, current))
            current, kind = [], None
            continue
        if item and kind != "list" or not item and kind == "list" and not line.startswith("  "):
            if current:
                blocks.append((kind, current))
            current, kind = [], "list" if item else "para"
        kind = kind or "para"
        if kind == "list" and item:
            current.append(stripped[2:])
        elif kind == "list":
            current[-1] += " " + stripped
        else:
            current.append(stripped)
    if current:
        blocks.append((kind, current))
    out_blocks = []
    for kind, lines in blocks:
        if kind == "list":
            items = [_inline(line, out, held) for line in lines]
            out_blocks.append("\\begin{itemize}\n" + "\n".join(rf"\item {i}" for i in items) + "\n\\end{itemize}"
                              if out == "tex" else "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
        else:
            said = _inline(" ".join(lines), out, held)
            out_blocks.append(said if out == "tex" else f"<p>{said}</p>")
    return ("\n\n" if out == "tex" else "\n").join(out_blocks)


@functools.cache
def terms() -> dict:
    """terms.toml's terms: {name: {text, …}}."""
    return tomllib.loads(TERMS.read_text(encoding="utf-8"))["terms"]


@functools.cache
def environment() -> jinja2.Environment:
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(TEMPLATES)), undefined=jinja2.StrictUndefined,
                             autoescape=False, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=False)
    env.filters["num"] = shown
    return env


def anchor_of(kind: str, name: str) -> str:
    return f"{kind}-" + re.sub(r"[^A-Za-z0-9_-]", "-", name)


class Prose:
    """A document's prose for one output (`out`, "tex" or "html"): its templates rendered and its markup read; the
    terms used so far, in order (`used`), each linked at its first use alone."""

    def __init__(self, out: str):
        if out not in OUTS:
            raise ValueError(f"no output {out!r}: one of {', '.join(OUTS)}")
        self.out, self.used, self._held = out, [], []

    def _hold(self, raw: str) -> str:
        self._held.append(raw)
        return f"{_OPEN}{len(self._held) - 1}{_SHUT}"

    def term(self, name: str) -> str:
        known = terms()
        if name not in known:
            near = did_you_mean(name, known)
            raise HeimdallError(f"no term {name!r}", where="framework/documents/terms.toml",
                                hint=f"did you mean {near!r}?" if near else "one of " + ", ".join(known))
        shown_as, target = escape(known[name].get("word", name), self.out), anchor_of("term", name)
        if name in self.used:
            return self._hold(shown_as)
        self.used.append(name)
        return self._hold(rf"\hyperlink{{{target}}}{{{shown_as}}}" if self.out == "tex"
                          else f'<a class="term" href="#{target}">{shown_as}</a>')

    def math(self, tex: str, unicode: str) -> str:
        return self._hold(f"${tex}$" if self.out == "tex" else f'<span class="math">{_html.escape(unicode)}</span>')

    def label(self, text) -> str:
        """A point's or a quantity's label, its `$…$` mathtext set as the tables set it (tex.tex, html.text_of)."""
        if self.out == "tex":
            from .tex import tex
            return self._hold(tex(str(text)))
        from .html import text_of
        return self._hold(text_of(str(text)))

    def method(self, text, stage: str) -> str:
        said, target = escape(str(text), self.out), anchor_of("method", stage)
        return self._hold(rf"\hyperlink{{{target}}}{{{said}}}" if self.out == "tex" else f'<a href="#{target}">{said}</a>')

    def render(self, template: str, fields: dict) -> str:
        """Template `<section>.<slot>` rendered from `fields` and read as markup; a missing field is refused naming
        the template and the field."""
        section, _, slot = template.partition(".")
        name = f"{section}/{slot}.j2"
        try:
            text = environment().get_template(name).render(**fields, term=self.term, math=self.math, method=self.method,
                                                               label=self.label)
        except jinja2.TemplateNotFound:
            raise HeimdallError(f"no template {template!r}", where=f"framework/documents/templates/{name}") from None
        except jinja2.UndefinedError as error:
            raise HeimdallError(f"template {template} reads a field it was not given: {error.message}",
                                where=f"framework/documents/templates/{name}",
                                hint="its fields: " + (", ".join(sorted(fields)) or "none")) from None
        return markup(text, self.out, self._held)

    def text(self, text: str) -> str:
        """Plain text in the markup, with no template."""
        return markup(text, self.out, self._held)

    def definitions(self) -> list[tuple[str, str, str]]:
        """Each term used, in order: (its anchor, its word, its definition as markup)."""
        known = terms()
        return [(anchor_of("term", n), escape(known[n].get("word", n), self.out), markup(known[n]["text"], self.out))
                for n in self.used]
