# Review D: structure (rounds 11, 04)

Rules: [README](README.md). Cite review A's suite counts.

## Rounds

- **11 code health** (`11_code_health`):
  - every runner file one job; `identity.py` apart;
  - caches;
  - the rank check reading dotted names.
  - Its commits are untagged. They are the "one job a file" cuts (`4cbbf52`, `471c902`, `4002087`, `c5d40e5`, `4d72a52`, `db5f3fc`, `b715213`, `0d1d5f3`, `d85f604`, `fe47f27`, `43e8634`, `9f98c16`, `3d219db`, `79feede`, `3a7e66b`, `642d2f7`, `6cc8b8a`, `e8d4f6b`, and their neighbours).
- **04 stages** (`04_stages`):
  - the stage contract; one `stages` key and `--stages`;
  - `plot` on a Run;
  - compare figures as their own stage.

## Riskiest claims, to prove or break

1. **A cut moved code and changed no behaviour.**
   - For each cut, diff the moved functions' bodies between the old and the new file: `git show <c>^:<old> | …` against the new.
   - Anything but imports and names changed is a finding.
2. **The caches of P3 are invalidated** when what they cache changes within one process. For a style file parsed once a text (`79feede`): edit it between two reads in one process.
3. **`identity.py` hashes exactly what `record.py` hashed before it** (`db5f3fc`). The golden file is the test; read it for what it does not cover.
4. **The stage contract:**
   - each stage of `pre, points, combine, post, plot, stats, report` runs only when listed;
   - `[errand] stages` and `--stages` agree;
   - `runs --again` keeps the recorded stages.
   - Probe it on the fixture work dir.

## Extra sweeps

- The import graph: cycles, and a module importing above its layer (`test_imports`' rules against the real graph). Also the cohesion of `tools.py` and `plot.py`.
- Test mutation by hand on a scratch copy: break `wait_turn`, `library.key` and `library.link` one at a time, and see whether a test fails.
- Loosened asserts in the cuts' moved tests, and fakes whose type is not the real one.
- `--durations=25` on the fast suite: the slowest tests.
