---
id: live-quantity-labels
summary: a quantity's label, LaTeX shown wherever a reader sees the quantity; the vocabulary's labels; an axis's unit
affects: errand-file, plots-sets, plots-style
issue: none
---

# Quantity labels (live)

## Now holds

- **`[quantities.<q>] label`** (round 40): what a reader sees for the quantity, in LaTeX, checked as a point's label is (TLatex refused, its LaTeX the hint). A compound quantity's label is its first field's; its later fields have none.
- **The vocabulary's labels:** `framework/schema/quantities.toml` gives each of its words a `label`: `energies` `$E$`, `sqrts` `$\sqrt{s}$`, `beam_a` `beam A`, `beam_b` `beam B`, `beams`, `PDF`, `events`, `threads`. A tool folder's declared word may give one too (`quantities.DECLARING`).
- **The one reader:** `quantities.quantity_label(quantity, axis=False)`: the errand's label, else the vocabulary's, else the name. With `axis=True`, `label [unit]` when the vocabulary gives a unit that the label does not already hold. A pseudo-quantity (`@run`, `@mark`, …) is its name.
- **The Run's plot document** carries a quantity's label in its `[quantities.<q>]`, written only when set, so the plot stage draws it.
- **Never a label:** an identity (a label reruns nothing), a folder or file name, a tag, a config key, a CSV cell, the terminal, `--plan`. Those keep the name a user types.

## Decisions

- **V539** A quantity's label is LaTeX, shown wherever a reader sees the quantity and never where a user types it; it is in no identity (`identity.identity_parts` never reads the quantity table) and rides in the Run's plot document only when set.
- **V540** The vocabulary gives default labels, and an axis title adds the vocabulary's unit, `label [unit]`. `quantity_label` lives in `quantities` (rank 1), the vocabulary's reader: `values`, which `quantities` imports, cannot read it without a cycle.

## Stable pages need

- `errand-file`: `[quantities.<q>] label`; the vocabulary's `label`.
- `plots-sets`, `plots-style`: where a quantity is shown by its label.
