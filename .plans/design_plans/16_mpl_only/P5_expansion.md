# P5 · What matplotlib adds (goal 3)

Written after P0–P4, from the code and the two research files (`.plans/RootVmpl.md`, `.plans/Matplotlib.pdf`). The stack has matplotlib 3.11.2 and numpy 2.5; it has no scipy, mplhep or iminuit (checked with `import`, 2026-11-30). It has uproot (`recipes/settings.toml:35`), Rivet 4.1.4's Python module with `findAnalysisRefFile`, and YODA 2.5.4, whose `BinnedHisto1D` takes a string axis (`BinnedHisto<s>`) or an integer axis (`BinnedHisto<i>`) (probed 2026-11-30).

Each item goes through the engine (numbers) and then mpl (drawing), so every one also gets the ratio pad, statistics and a method record, as a figure class gets them for free (`extending.md`).

## From the research, what changes the plan

- **No pyplot in workers.** Use `Figure()` with `FigureCanvasAgg` directly. pyplot keeps a reference to every figure until closed: 63 MB retained for 100 unclosed figures against 3.8 MB for the object-oriented API (RootVmpl §5). P4's pool is built this way.
- **A reused figure** is about 14 % faster per PNG and holds a fifth of the memory (270 ms against 313 ms; 2.6 MB against 13.7 MB, §5). This confirms I-168's "one figure a layout".
- **`pdf.fonttype = 42`** (TrueType, editable in Illustrator and Inkscape, subset without gs). This replaces Paint's gs renaming (Q9). Note it would change a PDF's bytes; P4 makes that change on purpose, with the developer reading the result.
- **Heat maps:** a vector PDF of 100×100 bins takes 1.2 s; rasterizing the mesh alone at 300 dpi takes 0.23 s and gives a file a quarter of the size, with the axes and text kept as vectors (§5). Recommended as `heat.rasterize = true`.
- **Fixed legend places:** `loc="best"` is costly on dense pages (§3). Paint's `auto` and `best` are ported as rules that compute a fixed `loc` (Q7), so this is already avoided.
- **No `bbox_inches="tight"`** for pages of a set: it changes each page's size, so pages of one set stop lining up (Matplotlib.pdf, publishing). Today's mpl backend sizes pages itself; that stays.
- **No `TH1` round trip:** never route YODA through yoda2root only to plot (§7), which is what P2 ends. YODA 2 also carries asymmetric and named error sources, which a `TH1` cannot (§2, §6). The engine's `Series` keeps `err_lo` and `err_hi` from the start, so item 6 can use them.
- **Layout:** `layout="constrained"` and `subplot_mosaic` are matplotlib's tools for several pads (§3). Item 6's pads are laid out by them rather than by hand.

## ROOT's place in the stack (from RootVmpl §6–7)

ROOT keeps the jobs it does best: storing results in `.root` files, Delphes (detector simulation, `framework/tools/delphes/tool.toml:27`), and yd2rt and plotmerge as tools that make `.root` deliverables. It leaves every drawing.

The research's three cases where ROOT should stay in the final rendering step are:
- true 3-D volumes;
- standalone interactive HTML (6.42's `SaveAs(".html")`);
- a collaboration that requires `.C` or `.root` canvases.

None of these is Heimdall's today. An interactive HTML page of a set through JSROOT is an idea, not a step (Gate 2, Q10).

## The groups

Moved on 2026-11-30, each to its round, which owns its steps now:

- P5a: [round 27](../../implementation/27_axes/P5a.md)
- P5b: [round 28](../../implementation/28_legend/P5b.md)
- P5c: [round 29](../../implementation/29_sources/P5c.md)
- P5d: [round 30](../../implementation/30_pads/P5d.md)
- P5e: [round 31](../../implementation/31_fits/P5e.md)
