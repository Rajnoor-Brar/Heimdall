---
id: live-documents
summary: the statistics summary typeset by LaTeX in the report's preamble, its summary.tex in the set's cache folder, its pages as PNG or SVG from the PDF
affects: plots-statistics, reports, settings-report
---

**Now holds:** a set's summary is typeset by pdflatex, in the preamble every typeset document shares (`typeset.PREAMBLE`, filled by `typeset.preamble`, the report's own). `bars.summary_of` writes `summary.html` as before, then `summary.tex` (`typeset.summary`: a front page with the title "Statistics" and the set's heading, the contents when more than one section has items, then the facts, the reading key, the record of how the numbers were made, each section and the notes), and runs pdflatex on it three times, so the contents' page numbers and the footer's "page N of M" are right. The PDF is A4 portrait, its title "Statistics: <heading>", its contents linked to the sections. Each section starts a page; a page's header names its section.

`summary.tex`, its `.log` and its `.pdf` stay in the set's working folder, `summary/` in the folder that holds the set's page configs (under the cache's `plots/`), so a TeX error can be read there. `summary.pdf` is copied beside `statistics.csv` when `pdf` is one of the formats; with `png` each page is `summary/summary_NN.png` (pdftoppm, at 150 dpi, as the matplotlib pages were), with `svg` `summary/summary_NN.svg` (pdftocairo), numbered in the PDF's order, the old pages removed first. A set whose numbers fill no section still has its facts typeset, and no `summary.html`, as before.

The text is set as the report's is: a character pdflatex cannot set is declared and shown as `?`, Greek letters and the arrows, ceilings, floors and `○` as math (`typeset.SAFE`, `typeset.MATH`, `typeset.unicode`, moved from the report).

**No longer holds:** the summary's A4 pages drawn by matplotlib, page by page, with their own fonts and layout.
