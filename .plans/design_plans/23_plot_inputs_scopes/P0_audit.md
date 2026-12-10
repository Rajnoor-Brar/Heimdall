# P0 · Audit: every place a point's one YODA, pre, post or the stages are meant

## The work

Read, with `file:line`, into `.plans/audits/plot_inputs_scopes/`:

- **One YODA per point:**
  - every caller of `plot_data.yoda_of`, `point_yodas`, `Member.yoda`, and a plot document's `yoda` key, written and read (`plotdoc.py:347-371`, `771-807`);
  - in `measure.py`, `plot_pages.py`, `report*.py`, `results.py`, `complete.py`, `overlay.py`, `cli_plot.py`, `derive.py`;
  - what treats "complete" as the one file existing (`plotdoc.py:361`).
- **What two Rivets of one point write:** each file's `/_XSEC`, `/_EVTCOUNT` and `/RAW/` objects, read from a fixture run of `[["pythia", ["rivet_a", "rivet_b"]]]`; and what the assembled file must hold so the engine's normalisation and the measures are right.
- **pre and post:**
  - every reader of `configuration.pre` and `configuration.post`, and of the `pre`/`post` keys in `schema/run.toml`;
  - the docs that spell them: `chains`, `scale`, `stages`, `programs`, `tools-merge`, `cluster`;
  - the fixtures under `tests/fixtures/work/configs/` using them;
  - which `@q` and `input` forms appear in them.
- **The stages:** where the default `stages` is read; every doc line saying how to leave plot or stats out.
- **`plot -o`:** every path the plot stage writes from a document's folder (`RunFolders.pages`, `plots/`, `statistics/`, stamps, locks), and whether one root redirects them all.

## Checks

The audit file names each touch point with `file:line`, and says where the plan's context is wrong, if anywhere.

Blocked by: nothing.
