# Rounds 22–35: what every round shares

These are the rules for rounds 22 to 35, the implementation of [design plan 16](../design_plans/16_mpl_only/00_Plan.md). Each round's `00_Plan.md` links here, and holds only its own gate, findings, map, ledger and progress. **A round is built only on the developer's order.**

## How a step is done

1. Re-read the step's files at their current lines. Line numbers in a step are from the commit its round was written against, and earlier rounds move them. The *named function* is the anchor; the line is a hint.
2. Write the test at the step's seam and see it fail on the old code. Say how it failed in the step's log.
3. Change the code, then run the step's check: the exact command in its file, from the repo's root.
4. Write or update the round's live doc in the same commit, in `docs/rules/work.md`'s format. A decision note takes the next free V id (V468 was free when these rounds were written; check with `grep -rhoE '\bV[0-9]{3}\b' docs framework .plans | sort -u | tail -1`).
5. A key's type, default or text changes only in `framework/schema/` (or `framework/plot/style/base.toml` for a look key, `src/Apps/Paint/base.toml` until round 24 moves it), and `heimdall build --framework docs` regenerates `docs/reference/`.
6. One concern a commit, staged by path, ending with the trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never push.
7. Write the step's log line: its date, its commit, what the check printed, and what was found.

Every pytest runs with the stack loaded and light, one session at a time (`pgrep -af pytest` empty first):

```
source gjallarhorn.sh >/dev/null 2>&1; taskset -c 0-5 nice -n 10 python -m pytest -q -p no:cacheprovider …
```

`PYT` in a step means exactly that prefix. Lint and types run at each phase's end: `~/Himinbjorg/devtools/bin/ruff check framework` and `~/Himinbjorg/devtools/bin/mypy`.

**A round's end:**
- the fast suite, `PYT -m 'not slow'`;
- then the slow suite, `PYT -m slow`, alone;
- both counts in its Progress, and the round's one report.

I-202 (a slow test timing out under load) is older than these rounds and is not a stop.

## The stop rule

When a check fails outside its step's scope, or a step cannot meet its acceptance:
- write an entry in the round's `Implementation_Issues.md`: the output, the step, and what it blocks;
- mark the step `blocked` in its log and in Progress;
- go on with the next step that does not depend on it.

Restore nothing after a failed or interrupted test run. Never weaken a test to pass. A decision the plan did not foresee is made by the round's assumptions where they reach. Where they do not, it goes in `Implementation_Notes.md` with its reason, if it changes nothing a reader relies on; otherwise the step is blocked.

**A byte-parity check that fails** (a page that should be byte-identical is not) is never "fixed" by regenerating the expected hashes. The difference is found, said in `Implementation_Issues.md` with the page and the first differing artist or number, and the step is blocked.

## The copy

A copy of one real Run, for parity and timing: `~/Himinbjorg/forge/scratch/mpl-only/copy/` (round 23's P0.4 makes it). It is scratch: written freely, never committed, and never named in the repo or its history. Scripts that read it live in `~/Himinbjorg/forge/scratch/mpl-only/` and are not committed. Times are logged with `uptime`'s load average beside them.

## Always / Never, in every round

- **Always:**
  - a test that fails on the old code first;
  - the live doc in the same commit;
  - stage by path;
  - one pytest at a time, light;
  - an old Run's results read and drawn as before, unless the round's gate says otherwise.
- **Never:**
  - change what an identity or a seed hashes (`identity_parts`, `seed_basis`, a tool folder's parts, a stage's argv);
  - rebuild App_Pythia, App_yd2rt, a module program or a Rivet plugin;
  - write a work dir (round 24's P3.7 alone, by its script, after a dry run and the developer's word);
  - change `tests/reference/` or `tests/golden/paint/` once round 23 has committed it;
  - edit a stable doc (live docs only);
  - name a real study;
  - push, `git add -A`, `git commit -a`, or `make test`.
