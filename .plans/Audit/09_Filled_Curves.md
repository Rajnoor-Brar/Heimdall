# 09 · Shaded or area-filled curves

Source: `Prompt.md` item 9: "Shading may be area filling to axis, or zero axis, or bin uncertainty."

**This item repeats item 4's second bullet.** It is designed once, in [04 · Label placement and filled curves](04_Labels_Fills.md), section 4b. Nothing is left here to plan.

What item 9 adds to item 4's wording, and where 4b answers it:

| Item 9 says | In 4b |
|---|---|
| fill to the axis | `fill = "axis"`: to the frame's bottom |
| fill to the zero axis | `fill = "zero"`: to the line y = 0; refused on a log axis, naming `"axis"` (Q4.5) |
| the bin uncertainty | exists today as `curves.errors = "band"`; it gains a configurable alpha, one default for both backends (Q4.3, Q4.4) |

Item 4 adds what item 9 leaves out: a fill between two curves, and a configurable colour.

**For the ledger:** when a round is planned, item 9 maps to the same steps as item 4's second bullet.
