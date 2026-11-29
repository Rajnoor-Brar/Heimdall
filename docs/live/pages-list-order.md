---
id: live-pages-list-order
summary: On a list of pages with curves left out, a page's curves sort by the values of the axes that label them.
affects: plots-sets
issue: I-171
---

# A list of pages orders its curves by value (live)

## Now holds

- A set whose `pages` is a list of filters, one filter or several, and that leaves out `curves` sorts each page's curves by the axes that label them (`sweep_sets.set_cells(by_value=)`, `value_order`). An axis whose values are all numbers sorts by value, ascending: `E_e` 5, 9, 10, 18. Any other axis sorts by its values' order in the quantity. A curve without the axis comes last, and ties keep point order. `reference` then moves its curve first, as before.
- A set with `pages` as one filter (not a list), or with `curves`, keeps its order: point order, or its curve filters' order.

## No longer holds

- On a list of pages, a page's curves came in the points' order (`E_e` 9, 5, 10, 18 from a listed sweep's rows). On a page without data, the first curve is the reference, so that order chose it.

## Decisions

- **V439** A list of pages without `curves` orders a page's curves by the values that label them, not by point order: the list replaces explicit sets that named their curves, and a page's first curve is its reference when there is no data. A single filter of pages keeps point order, so no other set's reference moves.

## Stable pages need

- `plots-sets` § Pages (`plots-sets.md:38`): with `curves` left out, a list of pages sorts each cell's curves by the values of the axes that label them.
