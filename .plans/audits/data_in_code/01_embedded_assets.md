# Embedded assets: a file written as a Python string

A string that is really a `.css`, `.js`, `.tex`, `.sh` or `.toml` file loses its syntax highlighting, its linter, and its own diff; and it is read by every importer of the module.

<a id="a1"></a>
## A1 · LaTeX preamble, fonts and symbol tables in `typeset.py` · P2 · confirmed

- `framework/plot/figures/typeset.py:81`: a 120-line `PREAMBLE` (`\documentclass` … `\newcommand\hdB` …), filled by `preamble()` (`:210`) with a font, an accent, a size, a title and a density.
- `:202` `FONTS` (two TeX font blocks), `:398` `PROSE_MATH` (five plain-text → math pairs), `:459` `MATH` (about 65 Unicode → LaTeX commands, `SAFE` `:458` beside it).
- `webpage.py:23` `SYMBOLS` (about 60 TeX command → Unicode) is the **inverse** of `MATH`: the same Greek and relation vocabulary written twice, in opposite directions, in two files.

**Move to:** `framework/plot/figures/report.tex` (placeholders `@FONT@`, `@ACCENT@`…, or `string.Template`), `fonts.toml`, and one `symbols.toml` (`[tex] alpha = "α"`) from which both directions are built.
**Stays:** `preamble()`'s filling logic, `density_of`, escaping.
**Closes when:** `grep -c '\\\\newcommand' framework/plot/figures/typeset.py` is 0; one symbol table is read by `typeset` and `webpage`; the report's `.tex` for a fixed fixture is byte-identical before and after (the golden the tests already hold, if any; otherwise add one first).

<a id="a2"></a>
## A2 · The report web page: CSS and JS as strings, CSS copying `palettes.toml` · P2 · confirmed

- `framework/plot/figures/webpage.py:34` `CSS`, 45 lines; `:80` `SCRIPT`, a 41-line JS block (reads a cell's value by column, `value(row, col)`).
- `:35` hard-codes `--ink: #0b0b0b; --muted: #52514e; --grid: #e4e3df; --surface: #fcfcfb`. `palettes.toml [report]` (lines 96-99) holds exactly these four. `webpage.py:30` already reads two of them (`INK`, `SURFACE`) from `load_palettes()`, so the module is half-way: **a change to `[report] muted` or `grid` moves the PDF's colours and not the web page's.** `--band` and `--link` (`:35-36`) have no palette key at all.
- `viewer.py:28` is a second web page with its own colours (A3).

**Move to:** `webpage.css` and `webpage.js` beside `webpage.py`, read once; the CSS takes `--ink`, `--muted`, `--grid`, `--surface` from the palette at write time (a `:root{}` line built from `load_palettes().report`), and `band` and `link` join `[report]`.
**Closes when:** changing `[report] grid` in a scratch `palettes.toml` changes the page's `--grid` (a test); no `#rrggbb` literal remains in `webpage.py`.

<a id="a3"></a>
## A3 · The run viewer: CSS, JS and HTML as strings · P3 · confirmed

`framework/runner/viewer.py:28` (52 lines of CSS with a light palette `:29-31`, a dark `:32-33`, and a `[data-theme="dark"]` copy of the dark values `:34-35`: three copies of the dark colours), `:81` (46 lines of JS), `:161` (an HTML fragment).
**Move to:** `viewer.css`, `viewer.js`, `viewer.html`; the dark palette written once (the `@media` rule and the `data-theme` rule share it through a custom-property block, or CSS `light-dark()`).
**Closes when:** the dark colours appear once in the CSS; `report_html.py` output unchanged for a fixture.

<a id="a4"></a>
## A4 · Templates written inline · P3 · confirmed

- `recipes/build_stack.py:132` `STACK_SETUP` and `:140` `MACHINE`: shell files written with `str.format`. Move to `recipes/templates/gjallarhorn.sh.in`; `build_stack.py` is stdlib-only and a file beside it costs nothing.
- `framework/runner/report_plan.py:796`: a report recipe's starter text, a list of commented-TOML lines (`# accent = "#2a78d6"` …) built in code. `framework/templates/work/starter/run.toml` is the precedent: put it in `framework/templates/` and read it.

**Closes when:** the written files are byte-identical for a fixed `stack` and `size`.
