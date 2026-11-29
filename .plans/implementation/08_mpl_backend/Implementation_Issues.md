# Round 08: implementation issues

## 2026-11-23, P1.4: Paint's PDF cannot name Palatino by itself

The spike is in `forge/scratch/08/P1.4/font/` (`spike.C`, `align.C`, and what they drew).

**What works.** ROOT 6.40 reads its font table from `gEnv`: `Root.TTFont.13` is the file behind font 13x (Paint's `serif`). Before drawing, Paint can set it to `/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrepagella-regular.otf` (and `Root.TTFont.1` to the italic). This needs no change to ROOT and no download.
- PNG is drawn in Pagella (`spike.png`). The Greek letters still come from ROOT's Symbol slot.
- ROOT lays out the PDF's text with the slot's widths: a right-aligned string starts at x = 90.7 pt with Pagella in the slot, against 138.3 pt with Times (`align_pag.pdf`, `align_times.pdf`).

**What does not.** TPDF, TSVG and TPostScript write the 14 standard PDF fonts by name, unembedded. `pdffonts spike.pdf` lists Times-Roman and Times-Italic; the SVG says `font-family="Times"`; the EPS uses `/Times-Roman findfont`. A viewer draws Times, so text laid out for Palatino would be drawn in Times.

**One route that works.** Two steps after ROOT writes the PDF:
1. Rename `/BaseFont /Times-Roman` (and Italic, Bold, BoldItalic) to `/Palatino-Roman` and its family.
2. Run `gs -sDEVICE=pdfwrite -dAutoRotatePages=/None -dEmbedAllFonts=true`. Ghostscript's Fontmap maps Palatino-Roman to the installed URW P052, so it embeds it: `pdffonts embedded.pdf` lists Palatino-Roman and Palatino-Italic, embedded and subset, and the text is drawn in Palatino (`embedded-1.png`).

The ROOT PDF is a portrait page turned 90°; Ghostscript writes a landscape page turned 0°. Both show the same way.

**Options:**
- (a) **Recommended.** Paint draws Pagella through `Root.TTFont.*`. For PDF it renames the font and embeds P052 with `gs`. EPS goes the same way (`ps2pdf`'s sibling `-sDEVICE=eps2write`). SVG names the family `"TeX Gyre Pagella", Palatino, serif` for the viewer to find. This costs one `gs` run per PDF and EPS, and needs Ghostscript on the machine (it is here). Without `gs`, Paint warns once and keeps Times.
- (b) Palatino in Paint's PNG only; PDF, EPS and SVG stay Times. The docs say so.
- (c) Paint stays `serif` (Times) everywhere, and `palatino` is mpl's only.

**Answered 2026-11-23: (a).** Paint renames and embeds with gs; P1.4 goes on.
- **2026-11-25, `test_the_runs_together_by_their_tags` fails now and then in a combined run** (2 of 5 runs of `test_plot_stage.py` with another file; never alone or in its own file). The failing line is the last, `assert drawn() == never`: the page documents after the tag is cleared differ from the never-tagged ones. Seen before round 08's P4 (with P3.3's changes), so not the palettes. Not chased: a candidate is a page document left from the `by_tag` set or something time-dependent in a document. A check: rerun the pair until it fails and diff the two dicts.
- **2026-11-25, P5.1: `heimdall plot RUN --plan` writes into a work dir.** `cli.documents_of` writes a record's missing plot document and recipe (`write_documents`) before `--plan` is read, though the help says `--plan` draws nothing and P5.1 called it read-only. The rewrite's dry run, recording every Run's plan, so wrote 42 new files (21 `plot.toml`, 21 `report.toml`) under work dir 1's `results/` for Runs from before plot documents; nothing there was overwritten (212 TOMLs, then 254). Kept, on the developer's word (2026-11-25). Open: whether `--plan` should say "would write" and write nothing.
