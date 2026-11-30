---
id: live-library-modes
summary: library takes true, false, "fill_only" (the old "only") and "existing_only", which links what the library holds and generates nothing; a point it lacks is recorded absent
affects: identity, outputs, run-flow
issue: I-201
---

# The library's four modes (live)

## Now holds

- `[errand]` and `[cfgs.*]` `library` take `true` (the default), `false`, `"fill_only"` and `"existing_only"`. `"fill_only"` is the former `"only"`: it runs what is missing into the library and leaves no Run (no points folders, manifest or plot stage). `"only"` is an unknown choice, refused by the schema with the four listed.
- `"existing_only"` makes a Run of the points the library already holds, and generates nothing:
  - a point is **present** when it is complete for its plan, or its library entry's `.complete` holds its key (`library.present`);
  - a point the library lacks is planned with `absent = "not in the library"` (`library.ABSENT`): it stays in the configuration's points, leaves those to run, and its state is `absent` (`record.state_of`), written in points.json with that cause;
  - no `pre` stage runs or is required; the `points` stage links the present points; `combine`, `post`, `plot` and `stats` take the present points; plots skip an absent point as they skip a failed one;
  - `--plan` and the run say `library: 2 of 4 in the library; 2 not in it, not run (existing_only: nothing is generated)`; `heimdall status` counts `absent` and gives the cause on the point's line;
  - refused at planning: `--rerun` ("would generate"; hint `library = true`), and a configuration none of whose points the library holds (hint `library = true runs them into the library`).

## No longer holds

- `library = "only"`.

## Decisions

- **V449** `existing_only` plans an absent point and never runs it: the sweep keeps its shape for sets, marginals and the plot document, and a later `library = true` run fills exactly those points.
- **V450** `existing_only` generates nothing, a pre stage included: it is the mode for drawing what is already made, and a run that would make anything is refused rather than quietly turned into `true`.

## Stable pages need

- `scale`: the library paragraph names the four modes.
- `outputs`: the points library; an `existing_only` Run's points.json with `absent` points.
- `identity`: the library key section names `present`.
