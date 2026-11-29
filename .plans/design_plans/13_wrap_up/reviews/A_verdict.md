# Review A: verdict (rounds 03, 05, 10)

Stage 4, by a session that implemented none of these rounds. Reviewed at `8e43556`, 2026-11-29. Brief: [A_removals.md](A_removals.md).

**Verdict: not sound.** Four defects are proven at medium grade and five at low. None loses data; the worst two make a look (`--plan`) change state, against V434.

## The commit map

| Round | Commits |
|---|---|
| 03 scorched earth | `3bf4995` P2.1 · `5e1d0c7` P2.2 · `64ecc76`, `4e834e9` P2.3 · `79e97ac`, `5f3d702` P3.1 · `0dc41ce` P3.2 · `4902015`, `4177d6d` P3.3 · `7a8667f` P4.1 · `5f268cb` P4.2 · `a1c9913` P4 (swept) · `e858fd3` P5, P6 |
| 05 CLI shape | `1c8ee7b` P1.1–2 · `0f5cd8a` P1.3 · `a3e4f11` P2 · `c1d00f5` P3.1 · `d976ee4` P3.2 · `c719c96` P3.2's fix · `df8410a` P4 · `0cce997` P5.1 · `ce73b83` P5.2 · `f8dc51f` P5.3 · `5d413a4` P5.4 · `54b773c` P6 |
| 10 vocabulary | `1c3abf7` P2.1 · `65c84b8` P2.2, P3 · `a88af08` issues |
| later, on these rounds' ground | `5e983e4` (round 12 F5: the `MOVED` table of `doctor` and `make` deleted) · `9f98c16` (round 11: the parser cut into `cli_parse.py`) |

How each was read:
- in full: `65c84b8`'s `record.py` and `plotdoc.py` (old records' marks), and `forge/rewrites/03/rewrite.py`;
- by its behaviour at `HEAD`: every other commit, through each phase's claim. Each claim was probed on scratch (below) or grepped in `framework/`, `gjallarhorn.sh` and the docs. Their diffs were not read line by line.

## The suites, at `8e43556`

Each ran alone, under `taskset -c 0-5 nice -n 10`, with the stack loaded:

| Suite | Result | Time |
|---|---|---|
| `python -m pytest -q tests/runner -m 'not slow'` | 2908 passed, 11 skipped | 6 m 26 s |
| `python -m pytest -q tests/integration -m 'not slow'` | 206 passed, 182 deselected | 15 m 31 s |
| `python -m pytest -q -m slow` | 182 passed, 3125 deselected | 48 m 36 s |

**What else ran:**
- A user's run in a real study's work dir: 24 points ongoing, load 47–52 on 24 cores, 2–3 GB free.
- `heimdall runs` finds live jobs through their sockets (`/proc/net/unix`), not only through `$HEIMDALL_RUNS`. A probe with an empty scratch registry still listed that job, so a test that lists live runs could see it. Every such test passed.
- Another session wrote probes in `forge/scratch/review_B/` between 17:22 and 17:26, and left `B_verdict.md` untracked in the tree. It ran no pytest while these suites did (`ps`, checked before each).

## Proven defects

### D1 · medium · `cluster --plan` writes a Run folder, and moves the next run's number
- **Where:** `cluster.submit` (`framework/runner/cluster.py:250-319`). `--plan` makes `records/<A>/<E>/<R>/cluster/<stamp>/` with `logs/`, `points.txt` and the `.sbatch` scripts, then prints the sbatch lines. The help says so ("write the job scripts and print the sbatch lines"), and so does V434: "`--plan` writes nothing".
- **Proof:** on a scratch copy of the built fixture (`forge/scratch/reviewA/built`), a copy of `Demo/jets` with no `serial`:
  - `heimdall run Demo/jprobe pdf --plan` printed `note: folder 01: the first`;
  - `heimdall cluster Demo/jprobe pdf --plan -D 'cluster.time="01:00:00"'` created `records/Demo/jprobe/01_pdf/cluster/20261129-120417/`;
  - `heimdall run Demo/jprobe pdf --plan` then printed `note: folder 02: new, by append_last` and `serial: 01_pdf has no recorded baseline: run it again`.
- Each further `cluster --plan` adds another stamped folder (`strace` of the same command on `Demo/jets`: the six paths it created).
- **Overlaps:** I-183 ("a dry run calls no command whose `--plan` writes"). Round 05 kept the old `--dry-run`'s behaviour on purpose ("no behaviour changes"). V434 (round 12 H2) then promised that no `--plan` writes, and checked only `run`'s.

### D2 · medium · A Run marked before round 10 loses its mark and labels, with nothing said
- **Where:** `record_snapshot.read_labels` (`framework/runner/record_snapshot.py:220`). It reads only `records/<A>/<E>/<R>/mark`, and the `tag` file before it is never looked for. Scorched earth says an old form is refused, not ignored.
- **Proof:** in scratch, `run_mark` and `run_labels` of record folders holding the old files:
  - a one-line `tag` file holding `nlo`: `None`, `{}`;
  - the TOML `tag` file (`[labels] tag = "nlo"`, `shower = "dire"`): `None`, `{}`.

  The next drawing writes no `[source].mark` and no `[source].labels`. An across page loses its `@mark` and `@shower` axes, and nothing says why.
- Round 10's log says the rewrite's dry run found no such file in the three work dirs. This review did not check that (no real work dir is read). A record made elsewhere, such as a copied `records/` or a cluster's, is not covered.
- **Overlaps:** none.

### D3 · medium · Every run of an errand file with across sets names a flag `plot` refuses
- **Where:** `stages.run_plot` (`framework/runner/stages.py:168-169`) prints `heimdall plot <config> --across draws this Run with the others of <E>`. `plot` takes no CONFIG and has no `--across`: the target is `<A>/<E>/across` (`cli_parse.py:33`, `AE_HELP`).
- **Proof:** `cli_parse.parse(["plot", "Demo/x", "--across"])` exits with `heimdall plot: error: unrecognized arguments: --across`. The line is printed whenever `plotdoc.write_across` returns a document (`plotdoc.py:734-753`), which is on every run of a file with `[plot.across]`. No test checks the text: `grep -rn "across draws" tests/` prints nothing.
- **Overlaps:** none. Round 05 P6's sweep looked for removed spellings only in `docs/stable/`, and this hint splits its command across two f-strings.

### D4 · medium · `report --init --plan` writes the recipe
- **Where:** `cmd_report` (`framework/runner/cli_plot.py:56-67`). The `--init` branch runs before `args.plan` is read.
- **Proof:** in the built scratch, `heimdall report Demo/weekly.toml --init Demo/merged/01_one --plan` exited 0 and printed `report: wrote …/configs/Demo/weekly.toml`. `strace` shows the file opened `O_CREAT`. This is against V434.
- **Overlaps:** I-183.

### D5 · low · `clean --plan --yes` is taken, not refused
- **Where:** `cmd_clean` (`framework/runner/cli_house.py:156`) returns at `--plan` and never checks `--yes`. `cmd_library` refuses the pair (`:183`). Round 05's decision log reads "`--plan` with `--yes` is refused".
- **Proof:** `heimdall clean Demo/seed_sweep --plan --yes` exits 0.
- **Overlaps:** none.

### D6 · low · A mark file's `[labels].tag` is taken as a label named `tag`
- **Where:** `read_labels` (`record_snapshot.py:220`). `tag` passes `check_label_key` and is not in `RESERVED_LABELS`.
- **Proof:** a `mark` file holding `[labels] tag = "nlo"` gives `run_mark` → `None` and `run_labels` → `{'tag': 'nlo'}`. That is an `@tag` axis on an across page, made from the very file shape round 10's rewrite moved. It is not refused.
- **Overlaps:** none.

### D7 · low · An unknown key given by `-D` is placed in the file
- **Proof:** `heimdall check Demo/seed_sweep -D errand.tag=x` says `unknown key 'tag'`, `where: …/configs/Demo/seed_sweep.toml: [errand]`. The file has no such key: the command line gave it.
- **Overlaps:** none.

### D8 · low · Stale texts that name removed forms
Each line was checked against `cli_parse.parser()` by a script over every `heimdall <command> …` text in `framework/runner`, `stats` and `plot`:
- `plot_style.py:270`: "`heimdall plot --style`". `plot` has no `--style`; `overlay` has.
- `tools_folders.py:3`: "`heimdall tool new`". The command is `tools`.
- `cli_plot.py:52`, `cmd_report`'s docstring: "`--list` says them". It is `--plan` since `a3e4f11`.
- `docs/stable/internals/data-model.md:12`: `Configuration`'s fields list `tag`. Since `65c84b8` it is `mark` (`config_model.py:305`).

### D9 · low · Round 03's rewrite script cannot run, and its text pass does not refuse an unreadable file
- **Where:** `forge/rewrites/03/rewrite.py`. It is the part-2 version; `rewrite.py.p1` is gone. Rounds 05's and 10's scripts are gone from `forge/rewrites/`.
- **Proof:**
  - at `HEAD` it stops at import: `ImportError: cannot import name 'migrate' from 'runner'`;
  - `part2_text` was run alone, cut out of the file with `ast`:
    - it is idempotent: a second pass leaves the first's output as it is;
    - it rewrote a file of merge-conflict markers, which no TOML parser reads (both `run =` lines became `configuration =`);
    - it rewrote `run = this is prose` inside a `"""` string.
  - Round 03's P2.4 log says the write took "work dir 3's errand file that P1 could not read" under the developer's word.
- **Overlaps:** I-180 (work dir 2's conflicts, its old work dir 3).

## The brief's claims

1. **An old key or command is refused, not taken silently.** Held for every form tried.
   - On the command line: `--dry-run`, `--set`, `--tag`, `--stats-only`, `--plot-points`, `--only`, `rank --across`, `rank --set`, `report --list`, `clean --apply`, `status --stack` and `setup --project` are each argparse's unrecognised argument. `tag`, `score`, `deck`, `migrate`, `records`, `doctor` and `make` are each `no command '<x>'`.
   - In an errand file: `[run]`, `[static]`, `[score]`, `[master]`, `[plot.overlay]`, `[file] schema`, `[errand] run`, `[errand] tag`, `[cfgs.<c>] tag`, `swept`, `event_count` and `backend = "yoda"` are each the schema's unknown key or table, or a choices error. Through `-D`, so are `errand.tag`, `errand.run`, `cfgs.default.tag` and `file.schema`. The exceptions are D2 and D6.
   - **A contradiction in the brief:** it asks that a refusal "names the new form". Q6.1 and `docs/rules/code.md` say a refusal names no replacement. `5e983e4` deleted the last such table (`MOVED`), so `doctor`'s hint is `did you mean 'docs'?` and `make`'s is `did you mean 'mark' or 'image'?`. The code follows the rule, and the brief's wording is the stale side.
2. **Nothing still reads a removed name.** Held, but for D3 and D8.
   - None of these occurs in `framework/runner`, `framework/stats`, `framework/plot`, `framework/schema`, `framework/tools` or `gjallarhorn.sh`: `migrate`, `records upgrade`, `"score"`, `deck`, `dry_run`, `"--apply"`, `LENIENT`, `strict=`, `formerly`, `EXPORT`, `HEKIT`, `{repo}`, `page_points`, `"--set"`, `status --stack`, `heimdall doctor`, `heimdall make`, `heimdall tag`, `TAG_FILE`, `run_tag`, `UNTAGGED` or `"@tag"`.
   - The `--dry-run` left is the stack builder's own (`cli.py:162`), passed on.
   - `plot_points` stands. It is I-41's, in round 14.
3. **`--plan` writes nothing.** Broken by D1 and D4.
   - Each command was run under `strace -f -e trace=openat,rename,renameat2,unlink,unlinkat,mkdir` on the built scratch: `run Demo/jets --plan`, `plot Demo/derived/01_one --plan`, `stats Demo/merged/01_one --plan`, `report Demo/merged/01_one --plan`, `clean Demo/jets --plan`, `library prune --plan` and `build --plan`.
   - None of those seven wrote outside `/tmp`, whose card-check files they removed.
   - `cluster` and `report --init` write.
4. **The rewrite scripts are idempotent, and refuse a file they cannot read.** The text pass is idempotent. It does not refuse such a file (D9), and the converter half cannot be run (D9).
5. **`mark` keeps old records drawable.** False.
   - A plot document with `[source].tag` is refused, `unknown key 'tag'` with the known-keys hint (`plotdoc.check_source`, `plotdoc.py:169`). That is scorched earth, and its Run draws again after a run rewrites it.
   - A record's `tag` file is ignored (D2).
   - No live doc claims otherwise: the crystallised V429 says only that the family moved.

## The sweeps (I-138), over the files these rounds touched

**Dead:**
- `Configuration.swept` is always true, because `swept` is an unknown key (`a1c9913`):
  - `config.py:388` reads `table.get("swept", True)`;
  - the check at `config.py:446` (`not any(c.swept …)`) is never reached;
  - `config_model.py:368`'s filter keeps every configuration;
  - `session.py:256` records `"swept": True` always.

  Round 03's notes left it for round 06, which kept it. This is brief B's ground.
- `serial_auto` is still read (`serials.py`, `session_plan.py`, `results.py`, `plotdoc.py`, `house_clean.py`). It is not dead. It is listed only because round 03's notes expected round 06 to drop it.

**Duplicated:**
- The keep words are written three times:
  - `cli_parse.KEEPS` (`cli_parse.py:65`), which command owns each word;
  - `paths.KEEP_WORDS` (`paths.py:76`), what each means;
  - `cli_parse.KEEP_HELP` (`cli_parse.py:69`), a hand-written sentence of both.

  A word added to one is missed by the others.
- `library`'s actions are both `choices` and its help's text (`cli_parse.py:353`).
- `setup --git`'s help names `new` and not `yes`.
- `bifrost --shell` and `image`'s choices are named in no help.
- No two flags mean the same, beyond the standing `--logs`/`--journal` and `-D`/`--define`.

**Design:**
- `plotdoc.write_across` (`plotdoc.py:752`) writes `results/<A>/<E>/plot.toml` in place, not through a `.partial` as the other document writers do (`:479`, `:500`, `:521`). It never rewrites a document that exists, so one cut off mid-write stays cut off.
- `stats/table.py:134` and `:139` write `statistics.csv` and its sidecar in place, one after the other. A kill between them leaves a csv with no sidecar, which `table.sidecar` refuses as format 1 until the set is measured again.
- `cluster.py:269,280,286` write the scripts in place, into a new stamped folder (`points.txt` goes through `write_atomic`).
- Keys read then ignored: `swept`, above. No silent fallback was found in the parser walk.

## Unproven

- Whether any real work dir holds a pre-round-10 `tag` file (D2): no real work dir was read. `find <work dir>/records -mindepth 4 -maxdepth 4 -name tag` would say.
- Round 03's P1 dry run: its converters went with `migrate.py`, so the identities it compared can be re-checked only at a checkout before `e858fd3`.
- Rounds 05 and 10 rewrite scripts: gone from `forge/rewrites/`, so only their logs stand.
- `cluster` on a real Slurm (I-87). `cluster --plan` without `-D` stops at `[cluster] time`, before any write, in the fixture.
- The diffs not read line by line (the commit map's second group): only their behaviour at `HEAD` was probed.
