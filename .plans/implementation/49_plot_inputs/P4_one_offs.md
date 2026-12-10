# P4 · One-off plots

## P4.1 · plot <folder> -o DIR

- `heimdall plot <target> -o DIR`: one target, a folder or a Run's document; its document written into `DIR/plot.toml` with each member's (and shard's) file paths absolute, then `DIR` drawn as a folder (F3). `DIR` must be empty, or hold a document an earlier `-o` wrote (a `.exported` file naming its source).
- Refused: several targets, `--worker`, a target with no document.
- Check: `python -m pytest -q tests/runner/test_plot_inputs.py -k export tests/runner/test_cli_parse.py`.

## P4.2 · ROOT members

- `hepfiles.root_text(path)`: a ROOT file's TH1s and TGraphs as YODA Scatter2D text (overlay's reader, moved); App_yd2rt's file with one point read the same; several points refused (overlay draws those).
- `assembled` takes `.root` sources, converted into the assembled file.
- Overlay reads through the moved functions, unchanged.
- Check: `python -m pytest -q tests/runner/test_plot_inputs.py -k root tests/runner/test_overlay.py`.
