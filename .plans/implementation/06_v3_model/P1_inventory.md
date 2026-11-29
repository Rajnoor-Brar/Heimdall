# P1: the inventory

Verified when the name table holds every v2-named field the code has at pickup, and the golden test is green at the round's first commit.

## P1.1 Measure, and check the table · XS (⏸ only if the table is wrong)
- **Acceptance:**
  - a script at `$HEIMDALL/forge/scratch/v3_inventory.py`, kept out of git, prints for each of `Errand`, `Configuration`, `Tool` and `Quantity` (an `ast` walk of `framework/runner/config.py`):
    - every field;
    - whether `v3.py`'s rename tables, as they stand then, name it;
    - the count of `.<field>` reads in `framework/runner/` and `tests/`, by `grep -rEc "\.<field>\b"`.

    Its output goes into the round's `Implementation_Notes.md`;
  - every field the rename tables name is in [the name table](00_Plan.md#the-name-table), with the same v3 name;
  - every reader of `errand.raw` is listed (`grep -rn "\.raw\b" framework/runner/`), with which v2 table it reads;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_library_key.py` passes on the round's starting commit. If it fails there, the round does not start (the stop rule).
- **Files:** none in git.
- **Check:** the script's output in the notes. Every renamed field in it is in the table.
- **⏸:** if a field the rename tables name is missing from the name table, or has another v3 name, stop and write it to `Implementation_Issues.md`. The table is the plan's decision.
- **Seam:** the script on two known fields, checked by hand once with the grep:
  - the name table's first row: printed with its rename table's name and a count above 0;
  - a field no rename table names: printed with `-` in that column.
- **Blocked by:** round 05's close.
- **Log:** script at forge/scratch/v3_inventory.py, output in Implementation_Notes.md. Every renamed field is in the name table with the same v3 name: no ⏸. Found: the table's Quantity.static names no field; Errand.configuration is a method (Implementation_Issues.md, settled in P2.3). Golden and library-key tests: 8 passed at 54b773c.
