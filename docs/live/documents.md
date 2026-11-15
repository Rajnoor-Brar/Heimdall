---
id: live-documents
summary: the statistics summary typeset by LaTeX in the report's preamble, its summary.tex in the set's cache folder, its pages as PNG or SVG from the PDF
affects: plots-statistics, reports, settings-report
---

**Now holds:** a set's summary is typeset by pdflatex, in the preamble every typeset document shares (`typeset.PREAMBLE`, filled by `typeset.preamble`, the report's own). `bars.summary_of` writes `summary.html` as before, then `summary.tex` (`typeset.summary`: a front page with the title "Statistics" and the set's heading, the contents when more than one section has items, then the facts, the reading key, the record of how the numbers were made, each section and the notes), and runs pdflatex on it three times, so the contents' page numbers and the footer's "page N of M" are right. The PDF is A4 portrait, its title "Statistics: <heading>", its contents linked to the sections. Each section starts a page; a page's header names its section.

`summary.tex`, its `.log` and its `.pdf` stay in the set's working folder, `summary/` in the folder that holds the set's page configs (under the cache's `plots/`), so a TeX error can be read there. `summary.pdf` is copied beside `statistics.csv` when `pdf` is one of the formats; with `png` each page is `summary/summary_NN.png` (pdftoppm, at 150 dpi, as the matplotlib pages were), with `svg` `summary/summary_NN.svg` (pdftocairo), numbered in the PDF's order, the old pages removed first. Without `pdftoppm` (or `pdftocairo`), the drawing says `stats: summary PNG pages not made: pdftoppm is not on PATH` (`SVG`, `pdftocairo`), makes the rest and does not fail. A set whose numbers fill no section still has its facts typeset, and no `summary.html`, as before.

The text is set as the report's is: a character pdflatex cannot set is declared and shown as `?`, Greek letters and the arrows, ceilings, floors and `○` as math (`typeset.SAFE`, `typeset.MATH`, `typeset.unicode`, moved from the report).

Without `pdflatex` on `PATH`, a set's `summary.html` is written and no PDF, PNG or SVG of the summary, and the drawing says `stats: summary.pdf not made: pdflatex is not on PATH (summary.html is)` and does not fail. When pdflatex fails on a summary (a label it cannot set, say), the drawing says `stats: <set>: summary.pdf failed: <the log's first error line> (log: <path>)`, the `.log` kept beside `summary.tex` in the set's working folder; the set's `statistics.csv`, its sidecar, its bar graphs and `summary.html` are kept, it is not stamped, so the next drawing makes its numbers again, and the drawing's exit is 1, as for a failed page.

**Density:** both documents are set at one of five levels, `[report] density` for a report and `[stats.summary] density` for a set's summary (`[stats.summary]` takes that key alone; `[stats]` is in no identity, and the summary is made again when it changes, as the set's stamp holds `[stats]`). `normal` is the default and sets both as before. Each level's lengths are in `framework/schema/latex.toml`'s `[density.<level>]`:

| Level | Body (pt) | Table text (pt) | Body's line | Paragraph gap (pt) | Around display math (pt) | Report's figure columns |
|---|---|---|---|---|---|---|
| `compact` | 8 | 7 | 1.25× | 0 | 3 | 3 |
| `dense` | 9 | 7.5 | 1.35× | 0 | 4.5 | 3 |
| `normal` | 9.5 | 8 | 1.42× | 0 | 6 | 2 |
| `roomy` | 10.5 | 8 | 1.5× | 0 | 8 | 2 |
| `spacious` | 11.5 | 8.5 | 1.55× | 2 | 10 | 2 |

A table's line is 10.5/8 of its text at every level, its rows spaced as before; its columns are measured at the level's table text. Titles, headers, captions and labels keep their sizes. A report's `size` and `columns`, when given, each win over its density for itself: `density = "compact"` with `size = 10` sets a 10 pt body on compact's other lengths. On a real study's Run, its report was 92 pages at compact, 97 dense, 147 normal, 151 roomy and 158 spacious, and its summary 31 to 40.

**No longer holds:** the summary's A4 pages drawn by matplotlib, page by page, with their own fonts and layout.
