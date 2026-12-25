# Round 70 · Decisions made off the plan

- **N1 · 2026-12-25 · P0.** The stack build had not finished, and `apps/` does not exist on this PC. Building the apps writes the live Himinbjorg, which nobody ordered, so planning was given placeholder executables in the session's scratch (`HEIMDALL_APPS`, and Sherpa, Whizard and MadGraph on `PATH`): files that exist and exit 97 if run. Nothing in the repo or in Himinbjorg knows them. They plan every fixture point as the golden file holds it.
- **N2 · 2026-12-25 · P1.2.** The plan's pattern for an open `{`, `^[^!]*\{[^}]*$`, also refuses a comment that Pythia skips by its first character (`# a set {`). It is `^\s*[A-Za-z0-9][^!]*\{[^}]*$`: Pythia reads only a line that begins with a letter or a digit.
- **N3 · 2026-12-25 · P2.2.** `Entry.gravity` is `None` until `merge` fills it, not 0 as P1.1 says: a quantity's own 0 must stand over the tool's, so "none given" has to be told from 0.
