# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- **2026-12-02, P7b.1, the keys' home.** The plan's Files name `run.toml` and base.toml. All three keys (`curves.colour_by`, `colour_by_after`, `colormap`) went into base.toml's `[curves]`, beside `curves.palette`, which they stand in for: they say how the curves look, not what is drawn. `colour_by` is checked in `plot_style` ("auto", a non-empty name, or false).
- **2026-12-02, P7b.1, who decides.** `plot_pages.sweep_of` decides at paging, where the run's quantities are known, and writes `page.sweep` only on a page it colours, so other pages keep their documents. The backend's `_sweep_of` reads the style again: `colour_by = false`, or an "auto" sweep with `colour_by_after` curves or fewer, draws the palette. That makes each key show in `test_style_read`, as `legend.quantities` does.
- **2026-12-02, P7b.1, a curve's own colour.** On a coloured page every curve takes the colour map's colour, even one whose quantity `styles` gives a colour: the bar must read true. Its own line and width still apply; else `curves.lines`' first style.
- **2026-12-02, P7b.1, values that are not numbers** (a PDF set's name) are coloured by their place in the quantity, and the bar ticks every value with its label.
- **2026-12-02, P7b.1, assumption 2.** `curves.colormap` takes any matplotlib colour map. The six perceptually even ones are known without matplotlib; any other name is looked up in `matplotlib.colormaps` inside `plot_style._colormap`, which imports matplotlib only then.
- **2026-12-02, P7b.2, the bar's title** is the quantity's name: a quantity has no title key (`description` is prose). Its ticks are at every value up to 12, else at every k-th value for words, else the locator's.
- **2026-12-02, P7b.2, `_right`** takes `beside` (the colour bar), so the right titles stand past it; found by drawing a page with `titles.right_middle`, where they overlapped.
