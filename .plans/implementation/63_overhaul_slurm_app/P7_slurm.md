# Round 63 · P7 · Slurm

Design 01 (§ The initiator 6–7, § The overseer's binds, stages and foremen, § The foreman's walltime, § Leases' reassignment, § Failure modes, § Authorisation), 02 (`staff`, `attempts.jsonl`'s `submitted`), 07 P7a–c. Nothing here runs on a cluster: Slurm is emulated on this PC (P7e), and the real cluster is round 64's drills (L3 a). Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P7a · Submission (M)

Today's `runner/cluster.py` keeps the rules a job is sized by: `settings` and `job_settings` (the `[slurm]` layers, `cluster.py:77-100`), `directives` and `script` (`:101-171`), `cpus`, `slots`, `max_jobs`, `mix`, `spread` (`:250-363`), `seconds` (`:364`), and the walltime signal `--signal=B:USR1@<stop_before>` (`:481`). The new code copies those (`COPIED.toml`, golden: the scripts they write), and writes new scripts with them.

- **Acceptance:**
  - `framework3/core/execution/slurm.py` writes, from the merged `[slurm]`:
    - `run/overseer.sbatch`: `--job-name=heimdall-<run uuid8>`, `--dependency=singleton`, `--requeue`, `--cpus-per-task` = `[slurm.overseer] cpus`, its own `time` and resource keys (`[slurm.overseer]` over `[slurm]`), running `heimdall staff overseer <AER> --attempt N`;
    - `run/foreman.<size>.sbatch`: a foreman job of a `[slurm] sizes` entry, running `heimdall staff foreman <AER> --job $SLURM_JOB_ID --cores <size>`, with the walltime signal when `stop_before` is set (F3);
    - `run/stage.<stage>.sbatch`: a stage foreman by `[slurm.pre]` or `[slurm.finish]`, as today's pre and finish jobs are sized.
    Each script equals a fixture in `tests3/core/execution/fixtures/slurm/` for three settings (sizes unset, two sizes with a `max_jobs` table, `spread`).
  - `env/heimdall3 run` takes `--with slurm` (today's spelling, `cli_parse.py`), which makes the launch a Slurm one: the merged `[slurm]` given to `initiate`, `scheduler = "slurm"`.
  - **Step 7, Slurm** (`initiator.start`): `sbatch` the overseer's script and append `{"kind":"submitted","overseer":{"job":…}}`. A failed `sbatch` is a Failure `slurm.submit` with its stderr, and the attempt is closed `failed`.
  - **The overseer submits** (`slurm.Submitter`, called from its turn, never blocking it: `sbatch` runs in a thread): foremen once `pre` is done, `n = min(max_jobs, ⌈ready work ÷ a job's slots⌉)` by the mix; a stage foreman when a run-level task does not fit `f00`; nothing once no work for foremen remains. A failed `sbatch` is retried at 1, 4 and 16 minutes, then a Failure of that size (01). Each job is a `staff` row (`job`, `kind`, `state = 'submitted'`).
  - A task larger than every `[slurm] sizes` entry is refused at planning, naming the task, its cores and the sizes (Q2 a).
  - `framework3/core/offices/probe.py` (today's `cluster_probe.py`, copied, extended): `sbatch --test-only` from a node, a TCP connection from one node to another on the advertised address, and `zmq.has("curve")`. Tested here with fakes; run on `hpc` in round 64 (A19).
- **Check:** `$T3 tests3/core/execution/test_slurm_scripts.py tests3/core/execution/test_submitter.py tests3/core/offices/test_probe.py`.
- **Files:** `framework3/core/execution/slurm.py`, `initiator.py`, `overseer.py`, `framework3/core/offices/probe.py`, `COPIED.toml`, the tests and fixtures.
- **Seam:** the scripts written; `sbatch` a fake on `PATH` that records its argv.
- **Blocked by:** P0.
- **Log:** 2026-12-20 · `cd4a7dae` (overhaul; P7a–c one commit) · checked 2026-12-20: scripts 15, submitter and probe 12 passed; fixtures written and read (`53736899`); the Submitter tended as serve tends it; log calls' arguments ordered for the catalogue check (`d711b818`). Off the plan: `[slurm] image` refused, `spread` sized to a `sizes` entry, `--who` as the script's argument.

### P7b · Keys, bind, advertise (S)

The keys exist since round 61 (`initiator.write_keys`, `run/keys/`, 0600). Nothing uses them yet.

- **Acceptance:**
  - On a Slurm launch the overseer binds `tcp://*:<port>` (`[slurm] port`, or an ephemeral one) for its desk and beats, as a CurveZMQ server with `run/keys/server.key_secret`. A `zmq.auth.asyncio.AsyncioAuthenticator` admits only `run/keys/client.key`. A foreman connects as that client.
  - `live/endpoint` names the address its hostname resolves to, or `[slurm] advertise` (an address, or an interface name read through `ip -j addr`).
  - A peer without the client key is refused by ZAP, and the overseer logs a Warning `wire.refused` with the peer's address. No key's text is in any `.avro`, `.state`, `.std` or `endpoint` (a test reads them all for both keys' text).
  - A direct launch binds no TCP port (RD5).
  - `[slurm] port` and `advertise` are keys in `run.toml`, each with its line in `added_keys.toml`.
- **Check:** `$T3 tests3/core/execution/test_wire_auth.py`.
- **Files:** `framework3/core/execution/keys.py`, `wire.py`, `overseer.py`, `foreman.py`, `framework3/schemas/run.toml`, `run.schema.json`, `added_keys.toml`, the test.
- **Seam:** real sockets on `tcp://127.0.0.1`.
- **Blocked by:** P7a.
- **Log:** 2026-12-20 · `cd4a7dae` · checked 2026-12-20: 4 passed (`acfb7279`), after the test took the lab PC down (Implementation_Notes): the gate now refuses to start off a running loop. `staff.binds` is a seam of the test.

### P7c · A lost foreman, its replacement, walltime (M)

- **Acceptance:**
  - **Proof a holder is gone** (01 § Leases): a suspect task whose holder is a Slurm foreman goes back to `ready` (`fence + 1`, cause `requeued`, no try) only once `sacct` says that foreman's job has ended (asked at most once a minute a job, in a thread). A job Slurm says is running but unheard past `lost_after` is `scancel`led first, and its tasks wait for Slurm's word that it ended. The foreman's row is `lost`, with Slurm's state and reason, in an Error `foreman.lost`.
  - **Replacement**: a foreman lost while work remains is replaced, at most `[slurm] replace` times (default 3), then a Failure `slurm.replace` of that size.
  - **Walltime** (F3): on `SIGUSR1`, or when `SLURM_JOB_END_TIME − now < stop_before`, the foreman wants no more. A running task whose own ETA fits the time left runs on. One that does not is cancelled with cause `requeued`, which costs no try. Then the foreman says `Bye` and exits 0.
  - A task requeued past `[runs] requeues` fails with cause `requeues`.
  - `[slurm] replace` is a key in `run.toml`, with its `added_keys.toml` line.
- **Check:** `$T3 tests3/core/execution/test_slurm_faults.py`.
- **Files:** `framework3/core/execution/overseer.py`, `foreman.py`, `slurm.py`, the test; fakes for `squeue`, `sacct` and `scancel` in `tests3/fake_slurm.py`.
- **Seam:** the overseer with fake foremen on `inproc://`, as round 62's `test_overseer.py`; Slurm's commands faked on `PATH`.
- **Blocked by:** P7a.
- **Log:** 2026-12-20 · `cd4a7dae` · checked 2026-12-20: 5 passed with `test_overseer.py` (`8cd2ca62`: a live holder's requeue keeps the fence). Design 01's walltime signal corrected to USR1 (`d25786ed`, main).

### P7e · Slurm emulated, end to end (M)

Round 62's P6d, on an emulated Slurm: `sbatch` runs each script as a detached process group on this PC, `squeue`, `sacct` and `scancel` read and act on those groups, and `singleton` holds a second job of the same name until the first has ended.

- **Acceptance:**
  - `env/heimdall3 run Demo/jets single --with slurm -D errand.events=2000 --wait`, with `[slurm] sizes = [2]` and `max_jobs = 2`, ends `done`: an overseer job, two foreman jobs over `tcp://127.0.0.1` with Curve, each point's identity and seed equal `main`'s and its products equal `main`'s run of the same (`tests3/products.py`).
  - A foreman job killed (`kill -9` of its group) mid-run: its tasks are requeued without a try, a replacement is submitted, and the run ends `done`.
  - A second overseer job of the Run waits (`singleton`) until the first has ended, then reconciles and finds nothing to do.
  - Every emulated job is gone at the end, and no `<rundir>` is left.
- **Check:** `$T3 -m slow tests3/integration/test_slurm_emulated.py`.
- **Files:** `tests3/integration/test_slurm_emulated.py`, `tests3/fake_slurm.py`.
- **Seam:** the whole staff, real tools, the fixture work, Slurm's commands emulated.
- **Blocked by:** P7b, P7c.
- **Log:** 2026-12-20 · `bf1bd954` · checked 2026-12-20: 3 passed (slow, 60 s), after an ended Run was kept ended (`b4eeef30`), one thread a point at `sizes = [6]`, and today's run keyed by its `-D` keys (`38a41a8e`).

**Phase end:** `$T3 tests3` whole (with `-m slow` once, alone); `lint-imports`; `git diff --stat d35d41a8 -- framework tests recipes` empty but for a merge from `main`.
