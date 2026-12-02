# Implementation Issues

Each finding left open: its output, its step, and what it blocks.

- 2026-12-02, the round's suite: `tests/integration/test_plot_stage.py::test_the_runs_together_by_their_marks` is flaky, not round 27's: run alone it failed once and passed twice at `0295540` (round 26's end) and at `9abeb93`. Its failure: `assert drawn() == never` with differing hashes for the same page documents (`plain/em_20_nlo/d13-x01-y01.toml`, `plain/em_10_unmarked/d05-x01-y01.toml`, …): the documents' bytes differ between two drawings of the same Runs. Not chased: something in a page document varies between runs of the test. It blocks nothing.
