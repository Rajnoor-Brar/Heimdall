# The documents engine's TeX, frozen

`tex_items.json`: the TeX that `plot/figures/typeset.py`'s `table`, `ranking` and `text` gave at commit `bac564a2`,
before round 43 P4.1 moved them into `framework/documents/tex.py`, for the documents fixture's leaderboard table, its
ranking and a text line (`tests/runner/test_documents_tex.py` says the inputs). The moved renderers give the same lines.

**Never regenerated:** a difference is a finding. The widths are measured in the look's fonts (`plot/figures/document.py`
`measure`), so a machine with other fonts may measure other widths: that is a finding too, said with the machine.
