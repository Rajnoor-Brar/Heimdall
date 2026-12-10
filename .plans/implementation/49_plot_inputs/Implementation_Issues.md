# Round 49 · Implementation issues

Each finding left open: its output, what it blocks.

- **I49-1 · `test_plot.py::test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps` fails at HEAD.** Out of the round's scope, and it blocks nothing. It was found at P4 and checked on a clean checkout of `625e8b6`+. The cause is commit `f815a66`, the developer's mkhtml change: the palette now has six colours, while the test still says "five colours: the sixth wraps" and expects the dashed style from the sixth curve.

  ```
  assert [p["linestyle"] for p in pens] == ["-"] * 5 + ["--", "-", ":"]
  At index 5 diff: '-' != '--'
  ```

  Done when: the test counts the palette's colours from `palettes.toml` rather than assuming five (or the developer says which is meant).
- **I49-2 · the palette tests fail before this round** (checked at `512ead6`): `test_palettes` (distinct-12, distinct-8, rainbow-12, `test_every_palette_is_colours_and_distinct_is_the_default`), `test_mpl_drawing::test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said`, and I49-1's.
  - `palettes.toml`'s mkhtml has nine colours while the test pins Paint's five: `Left contains 4 more items, first extra item: '#00c896'`.
  - No round-49 commit touches `framework/plot/` or the palettes.
  - Done when the tests and `palettes.toml` agree, as the developer says.
- **I49-3 · `test_plot_stage::test_the_runs_together_by_their_marks` fails only inside the full fast suite** at `6392aef`. Two page documents' hashes differ (`plain/em_10_unmarked/d01-x01-y01.toml`, `by_mark/ep/d01-x01-y01.toml`). It passes alone, and in its file's 79 fast tests at HEAD, so it is order-dependent; `test_the_runs_of_a_run_toml_draw_together` (round 44's issue) fails before it in the same file. Done when the cause of the order dependence is found.
