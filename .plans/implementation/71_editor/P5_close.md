# P5 · Hand-over

### P5.1 The docs · S
- `docs/live/editor.md` read whole against the code: the binding, `check --json`, what the editor checks and what it does not, the sidebar, installing, the settings. Live docs do not enter the stable guide: that waits for a crystallise.
- `heimdall docs` makes the reference pages again. If `docs/MAP.md` and `docs/html/pages.js` still hold another session's changes, they are left, and an entry says so.
- **Check:** `python -m pytest -q tests/test_docs.py`
- **Log:**

### P5.2 The suites · S
- The fast suite, then the slow one, each alone, at the last commit. The counts go here and in Progress, beside round 70's.
- **Log:**

### P5.3 ⏸ The developer uses it · –
The round's one report says what was built, the two suites' counts, what is blocked, and how to try it:
1. `heimdall recognise --bind` in a loaded shell in one work dir: it adds the table to that work dir's `heimdall.toml`. Each checkout that reads the work dir must hold this round first.
2. `editor/build.py --install`, and the files it names for the window's own machine.
3. What only the developer can see: over Remote-SSH, whether the live numbers keep up; a light, a dark and a high-contrast theme; a screen reader over both trees.

Then the review, by another session.
