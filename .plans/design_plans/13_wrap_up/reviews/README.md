# Reviews of rounds 01–12 (stage 4)

The restructure rounds 01–11 (I-179) and round 12 were closed without stage 4. Five reviews cover them, each in a fresh session that did not implement. Each review also runs I-138's sweeps over the files its rounds touched (the design plan's Q3). Run them **one at a time, in this order**, riskiest first:

| Brief | Rounds | Why that order |
|---|---|---|
| [A](A_removals.md) | 03 scorched earth, 05 CLI shape, 10 vocabulary | 03 removed v2 and rewrote three work dirs |
| [B](B_model.md) | 06 v3 model, 07 schema walk | the configuration model every run reads |
| [C](C_plotting.md) | 08 mpl backend, 09 plot tree | 09 rewrote 426 work-dir files |
| [D](D_structure.md) | 11 code health, 04 stages | every runner file cut; the stage contract |
| [E](E_runs.md) | 01 queue and jobs, 02 live view, 12 resolve | the queue, the view, the last round |

**Starting one.** Open a new session in this checkout, and say: `Review brief .plans/design_plans/13_wrap_up/reviews/<A–E>_*.md`.

## Rules for every review

- **Read first:** `AGENTS.md`, `docs/rules/invariants.md`, then `docs/rules/work.md`'s stage 4.
- **The round's plan and logs:**
  - rounds 01–11 are in git at `b0459bc`: `git show b0459bc:.plans/implementation/<NN_slug>/<file>`;
  - their index is `b0459bc:.plans/implementation/00_Index.md`;
  - round 12's are at `10f8c39`: `.plans/implementation/12_resolve/00_Plan.md`.
- **The round's commits:**
  - `git log --oneline --since=2026-11-22 b0459bc --grep="round NN"` lists the tagged ones;
  - the untagged ones are named in the round's phase logs, or found with `git log b0459bc -- <its files>`;
  - map every commit to its round before you read diffs, and list the mapping in your verdict.
- **Order of reading:** `Implementation_Notes.md`, `Implementation_Issues.md`, `Postponed.md`, the phase logs, then every code commit's diff, riskiest first.
- **The suites.**
  - Review A runs the fast suite and then the slow suite, each alone, at `HEAD`, with the stack loaded. Run pytest directly, never `make test`:
    - `source gjallarhorn.sh && taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
    - `… python -m pytest -q -m slow`
    - `… python -m pytest -q tests/integration -m 'not slow'`
  - Each later review at the same `HEAD` cites A's counts, and runs only the tests it probes.
  - If code has moved since A, run the suites again.
  - Say what else ran on the machine meanwhile (`heimdall runs`, `uptime`).
- **Probe what tests cannot show**, on the fixture work dir under `forge/scratch/` (the `HEIMDALL_*` roots of `tests/conftest.py`): a command, or an input the round's tests did not try.
  - Never a real work dir, and never Himinbjorg's live state.
  - A test that fakes the thing it claims leaves that thing unproven: say so.
- **A finding is kept only when the code or a run proves it,** with `file:line` or the output. Grade each: high, medium or low.
- **A review changes no code, no docs and no issue.** Its one output is its verdict file beside this README, `<letter>_verdict.md`:
  - the commit map;
  - the suites' counts;
  - each proven defect: where, the proof, its grade, and the issue it overlaps if any;
  - the sweeps' findings;
  - what stays unproven;
  - the verdict: sound, or the defect list.
  Commit it alone (`git add <that file>`), and never push.
- **I-138's sweeps,** over the files the brief's rounds touched:
  - **Dead:** single-use helpers, unreached branches and keywords, flags nothing reads.
  - **Duplicated:** copied bodies, flags that mean the same, choices listed both in help and in code.
  - **Design:** keys read then ignored, silent fallbacks, writes that bypass `write_atomic`.
  - Each brief names its extra sweeps.
  - A sweep that finds nothing says so.
