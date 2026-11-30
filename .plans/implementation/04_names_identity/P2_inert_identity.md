# P2: inert card keys, and `{prepared}` as a token (design P8, suggestion 7; I-135)

Live doc: `docs/live/inert-keys.md` (`affects: identity, tool-contract, cards`, `issue: I-201`). It holds what is inert, where it is declared, what the card and the sidecar keep, I-135's token, and the decision notes:

- "inert keys stay in the card and out of the identity";
- "a prepare step's `.cache/` path hashes as `{prepared}`".

## P2.1 ⏸ What moves, named first (XS)
- **Acceptance:**
  - `Implementation_Notes.md` lists each entry of `tests/golden/identity_parts.json` that P2.2 and P2.3 will move, and why: an inert line in its card, or `{prepared}` in its argv. It finds them by reading the file, not by running.
  - The round waits here for the developer's yes. Without it, P2.2 onward stay `not started`, and the round reports.
- **Files:** `Implementation_Notes.md`.
- **Check:** the list exists and names every entry holding `Init:`, `Next:`, `Print:`, `Stat:` or a `.cache/` path (`grep -c` over the golden file, written in the log).
- **Blocked by:** P1, and the developer's yes.
- **Log:**
- 2026-11-30: the list written (Implementation_Notes.md): 192 of 193 entries move (185 by inert lines, 8 by a prepare path, madgraph's by both); `Demo/whizard|single|point` stays. Counts by `grep -c`: `Init:` 154, `Next:` 185, `Print:` 29, `Stat:` 0, `{scratch}/cache/` 8. **⏸ Waiting for the developer's yes**, and for the probe's question; P2.2 onward not started.
- 2026-11-30: **done**: the developer said yes, and `{prepared:<tag>}` for another step's prepare dir (P2.3).

## P2.2 Inert keys (M)
- **Acceptance:**
  - `tools_folders.FOLDER_SECTIONS["card"]` gains `inert`: fnmatch patterns on the key. A folder of the render style declaring it is refused (assumption 7).
  - Pythia's `tool.toml` declares `inert = ["Init:*", "Next:*", "Print:*", "Stat:*"]`, beside `owned`. Each group is first checked against the stack's settings index (`~/Himinbjorg/stack/pythia8/share/Pythia8/xmldoc`, read only). The log lists any key in a group that changes events. If one does, the group is narrowed to exclude it, and the note says so.
  - In `tools_argv`, for the append style, the identity's card (`:126`) leaves out every entry whose key matches. The written card (`:416`) keeps them. The sidecar (`:420`) marks them `"inert": true`, and `--plan --card` shows them as such.
  - A key both `owned` and inert is refused when the folder loads.
- **Files:** `framework/runner/tools_folders.py`, `tools_argv.py`, `cards.py` (`sidecar`), `framework/tools/pythia/tool.toml`, the plan's card view (`grep -rn "\-\-card" framework/runner/cli*.py`); `tests/runner/test_cards*.py`, `test_identity*.py` except the golden test.
- **Check:** `python -m pytest -q $(ls tests/runner/test_cards*.py) tests/runner/test_tools_folders*.py -k "not golden"`.
- **Seam:** `tools.plan_point` over the Demo fixture:
  - two plans differing only in `Next:numberShowEvent` have one identity and one seed;
  - differing in `PhaseSpace:pTHatMin`, they have two;
  - the written card holds the inert line, and `tests/fixtures/expected_cards/pythia_ep.cmnd` is unchanged.
- **Blocked by:** P2.1.
- **Log:**
- 2026-11-30: **done**: `[card] inert` in `FOLDER_SECTIONS`; `tools_folders._check_inert` refuses it outside the append style and on an owned key. `cards.inert` (fnmatch on the normal key), `cards.identity_lines` (the identity's card, `tools_argv`), `cards.sidecar(merged, rules)` marks `"inert": true`, and `--plan --card` says `(inert: not in the identity)`. **The settings index (xmldoc/, read only):** every `Next:`, `Print:` and `Stat:` key prints, counts or resets statistics. `Init:plugins` (loads code) and `Init:reuse*` (stored MPI fits) change events, so Pythia's group is `Init:show*`, not `Init:*` (narrowed, as the step says): `inert = ["Init:show*", "Next:*", "Print:*", "Stat:*"]`. Seam: test_cards_tools (`Next:numberShowEvent` one identity and one seed, `PhaseSpace:pTHatMin` two; the card keeps the line; `pythia_ep.cmnd` unchanged, its test passes). Check (test_cards*, test_tool_path, as the named `test_tools_folders*` does not exist): 676 passed with test_docs. The golden file, compared read only: 185 entries moved, the note's, each by its inert lines alone; the 8 others unchanged. The live doc's `affects` names `tools-pythia`, not `cards`, which is no page.

## P2.3 `{prepared}` as a token (S)
- **Acceptance:**
  - `_portable_parts` (`tools.py:341`) writes the prepare step's `.cache/` path as `{prepared}`, as it does `{out}` and `{res}`.
  - Test: one Sherpa point planned in two work dirs (two scratch roots) has one identity.
- **Files:** `framework/runner/tools.py`; `tests/runner/test_identity*.py` (not the golden test).
- **Check:** `python -m pytest -q $(ls tests/runner/test_identity*.py) -k "not golden"`.
- **Seam:** `tools.plan_point` with two `HEIMDALL_*` work roots under `forge/scratch/`.
- **Blocked by:** P2.1.
- **Log:**
- 2026-11-30: **done**: `_portable_parts` takes the point's prepare dirs as tokens, longest first: `{prepared}` for the step's own, `{prepared:<tag>}` for another's (the developer's answer at P2.1). Test: test_identity_prepared (Sherpa's `single` and Herwig's `export` in two cache roots: one identity each; no cache path left; `{prepared}/Results`, `{prepared:herwig}/point.run`). Check: 5 passed. The golden file, compared read only: 192 entries moved, each by its inert lines and its prepare paths as tokens alone, and `Demo/whizard|single|point` unchanged: the note's list exactly.

## P2.4 The golden file (S)
- **Acceptance:**
  - `tests/golden/identity_parts.json` is regenerated by its test's own path.
  - The diff moves exactly the entries P2.1 named, each only by its inert lines or its `{prepared}` token.
  - Its commit says the points that generate again: those holding display keys, and Sherpa's, Herwig's and MadGraph's.
- **Files:** `tests/golden/identity_parts.json`.
- **Check:** `python -m pytest -q tests/runner/test_identity_golden.py`, then `git diff --stat tests/golden/`, the entries read one by one.
- **Blocked by:** P2.2, P2.3.
- **Log:**
- 2026-11-30: **done**: regenerated by the test file's own `write(GOLDEN)` (193 rows), run once from a throwaway test in the session (it needs the session's scratch roots), deleted after. `git diff --stat`: 192 lines changed, one an entry. Each entry read against the one before it: every new entry is the old one with its Pythia card's inert lines removed and its prepare paths as tokens, and nothing else (184 inert alone, 7 prepared alone, madgraph's both, whizard's the same); no `{scratch}/cache` and no inert line left. Check: test_identity_golden 6 passed.

## P2.5 The live doc, and I-135 (XS)
- **Acceptance:**
  - `docs/live/inert-keys.md` is complete. Its "Stable pages need" names `identity.md`'s card section, `tool-contract.md`'s `[card]` keys, and `cards.md`'s sidecar.
  - `Implementation_Notes.md` records that I-135 is done, for the close to delete.
- **Files:** `docs/live/inert-keys.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P2.4.
- **Log:**
- 2026-11-30: **done**: `docs/live/inert-keys.md` complete: what holds, V460–V461, and the stable pages it needs (`identity`'s card section, `tool-contract`'s `[card]` keys and the card sidecar, `tools-pythia`'s list). `cards.md` is no page (Implementation_Notes). I-135 recorded done there, for the close. Check: test_docs passed.
