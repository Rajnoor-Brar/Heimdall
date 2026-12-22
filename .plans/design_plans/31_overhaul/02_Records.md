# 31 · 02 · Records

`records/<AER>/` file by file, then every stored value. Written for G3 a, G4 a, G5 a, G14 a, G15 a; `<AER>` is `<A>/<E>/<R>` (A2).

## The tree

```
records/<A>/<E>/<R>/
  mark                              as today (TOML; provenance.md)
  configs/                          INPUTS ONLY, written by the initiator, never run in; two Runs compare by diff -r
    errand/                         the errand file and its imports, as given (today's config/ snapshot)
    baseline.toml  <tag>.base.<ext> as today
    <point>/                        point.toml, each tool's final card and config  (today's config/<point>/)
      cards/                        <tag>.<ext>, <tag>.json (where each value came from), <tag>.point.<ext>
      <shard>/                      the same, a shard's (shards/<tag>/ below a merged point)
    pre/  post/                     the stages' own
  points/                           {out}: one folder a point, working while it runs, its outcome after (G14 a)
    <point>/                        the inside is byte-for-byte today's working folder (identity: finding 8)
      .complete identity.json provenance.json merge.json      outcome, written last-to-first as today
      cards/ config/ context.toml commands.sh <FIFOs> <scratch>
      shards/<tag>/                 a shard, the same shape
    pre/  post/
  live/                             only while a launch runs (and work.db after)
    work.db                         the published copy (G3 a)
    endpoint                        the overseer's addresses and public key
    overseer.lock                   flock: one overseer a Run on one host (across hosts: Slurm's singleton, R1)
    overseer.state                  run-level state, msgpack
    foremen/f<NN>.state             a foreman's state, msgpack
    asks/<n>-<verb>.ask             asks waiting; asks/done/, asks/refused/
  logs/
    attempts.jsonl                  one line a launch event (begin, submitted, end)
    <attempt>/                      001, 002, … (A3)
      staff/
        overseer.<seq>.avro  overseer.std
        f<NN>/foreman.avro  f<NN>/w_<NN>_<MMM>.avro      ids: 01 § Names
        slurm/<jobid>.out           each Slurm job's own stdout and stderr
      points/<point>/[<shard>/]<tool>.<fence>.avro  <tool>.<fence>.log      (Q2; .log.zst under packaging: 03)
      points/<point>.parquet        ARCHIVE only: the point's logs packed (03 § Packaging)
      staff.parquet                 ARCHIVE only: the staff's logs packed at the launch's end
      state/                        the last .state files, moved here at the launch's end
  run/
    overseer.sbatch  foreman-<size>.sbatch  successor.sbatch
    keys/                           server.key server.key_secret client.key client.key_secret  (0600)
```

Gone from today's tree: `points.json` (its content is a view of `work.db` and the point folders: `heimdall show` and the plot stage read it through one reader, `core/primitives/manifest.py`, which still writes a `points.json` for post tools that are handed one), `status.jsonl` and `log/` (the logstreams), `launches/` (attempts and `run/`), `points.lock`, `.lock.holder`, `live.json`, `state.json`, `events.jsonl`.

`points.json` stays as a *file* post tools read (V15, "handed a points manifest"): written by the overseer before the post stage, read by nothing of Heimdall's own.

Directory sizes: `points/` and `logs/<attempt>/points/` hold one entry a point; a point's `shards/` one a shard. Thousands of entries a folder at most, inside the research's 1,000–10,000 comfort range for Lustre and NFS; no hashing into buckets.

## `work.db`

SQLite ≥ 3.45 through APSW (it bundles its own SQLite, so the version is ours, not the OS's). Opened by the initiator (to create or extend) and by the overseer (its working copy) only. Pragmas on the working copy: `journal_mode=WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=0` (one process: busy means a bug). Every write transaction is `BEGIN IMMEDIATE`; the overseer batches all writes of one loop turn into one transaction (a group commit).

```sql
PRAGMA application_id = 0x48454D33;              -- 'HEM3'
PRAGMA user_version   = 2;                       -- the schema's format; a newer one is refused

CREATE TABLE meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
) STRICT;
-- keys: run (uuid4), aer, created (ISO UTC), heimdall (commit), format ("1"),
--       id_widths (JSON {"foreman": 2, "worker": 3}, of the newest attempt: 01 § Names)

CREATE TABLE launches (
  launch    INTEGER PRIMARY KEY,                 -- the <attempt> number
  scheduler TEXT    NOT NULL CHECK (scheduler IN ('direct','slurm')),
  argv      TEXT    NOT NULL,                    -- JSON array, as typed
  intensity INTEGER NOT NULL CHECK (intensity BETWEEN 0 AND 5),
  packaging TEXT    NOT NULL CHECK (packaging IN ('throughput','normal','archive')),   -- 03 § Packaging
  began     INTEGER NOT NULL,                    -- epoch ms, the initiator's clock
  ended     INTEGER,
  verdict   TEXT CHECK (verdict IN ('done','failed','stopped','paused','lost')),
  CHECK ((ended IS NULL) = (verdict IS NULL))
) STRICT;

CREATE TABLE points (
  point         TEXT    PRIMARY KEY,             -- the point's name; 'pre', 'post' are not points
  identity      TEXT    NOT NULL,                -- sha256 hex
  events        INTEGER NOT NULL CHECK (events >= 0),
  quorum        INTEGER NOT NULL DEFAULT 1 CHECK (quorum >= 1),      -- shards needed
  shards        INTEGER NOT NULL DEFAULT 1 CHECK (shards >= quorum), -- needed + spares
  shards_done   INTEGER NOT NULL DEFAULT 0 CHECK (shards_done BETWEEN 0 AND shards),
  library       TEXT,                            -- key16 when pooled
  state         TEXT    NOT NULL CHECK (state IN
                  ('open','merging','complete','failed','absent','held')),
  launch        INTEGER NOT NULL REFERENCES launches
) STRICT;

CREATE TABLE tasks (
  task        INTEGER PRIMARY KEY,
  name        TEXT    NOT NULL UNIQUE,           -- 'pth08', 'pth08/shards/s03', 'pth08/merge', 'post', 'plot'
  stage       TEXT    NOT NULL CHECK (stage IN ('pre','points','combine','post','stats','plot','report','pack','sync')),
  kind        TEXT    NOT NULL CHECK (kind IN ('chain','internal')),   -- tools, or a `heimdall stage` subprocess (R6)
  point       TEXT    REFERENCES points,         -- NULL for a run-level stage
  shard       TEXT,                              -- the shard's tag, NULL otherwise
  launch      INTEGER NOT NULL REFERENCES launches,   -- the launch that enqueued it
  cores       INTEGER NOT NULL CHECK (cores >= 1),
  events      INTEGER NOT NULL DEFAULT 0 CHECK (events >= 0),
  cost        REAL    NOT NULL CHECK (cost > 0), -- expected relative cost: ordering and weights
  place       TEXT    NOT NULL DEFAULT 'foremen' CHECK (place IN ('overseer','foremen','stage')),
                                                 -- 'overseer': f00; 'stage': a stage foreman (Q3)
  priority    INTEGER NOT NULL DEFAULT 0,        -- higher first, before cost; a merge 1, so a point closes early
  not_before  INTEGER,                           -- epoch ms, the overseer's clock: Busy's wait (R5)
  spare       INTEGER NOT NULL DEFAULT 0 CHECK (spare IN (0, 1)),
                                                 -- 1: a shard past its point's quorum, until it steps in (quorum.step_in)
  state       TEXT    NOT NULL CHECK (state IN
                ('blocked','ready','leased','running','committing','done',
                 'failed','spared','cancelled','suspect')),
  fence       INTEGER NOT NULL DEFAULT 0 CHECK (fence >= 0),
  holder      TEXT,                              -- a worker id, 'w_03_017'
  lease_until INTEGER,                           -- epoch ms, the overseer's clock
  tries       INTEGER NOT NULL DEFAULT 0,        -- the task's own failures (R4)
  max_tries   INTEGER NOT NULL CHECK (max_tries >= 1),
  requeues    INTEGER NOT NULL DEFAULT 0,        -- tries ended by the staff: worker, requeued, lost, busy not counted
  max_requeues INTEGER NOT NULL CHECK (max_requeues >= 0),
  spec        BLOB    NOT NULL,                  -- msgpack TaskSpec (below)
  outcome     BLOB,                              -- msgpack Outcome of the last try
  CHECK ((state IN ('leased','running','committing','suspect')) = (holder IS NOT NULL)),
  CHECK ((state IN ('leased','running','committing','suspect')) = (lease_until IS NOT NULL)),
  CHECK ((shard IS NULL) OR (point IS NOT NULL)),
  CHECK ((kind = 'internal') = (stage IN ('stats','plot','report','pack','sync'))),
  CHECK ((not_before IS NULL) OR (state = 'ready'))
) STRICT;
CREATE INDEX tasks_ready ON tasks(place, priority DESC, cost DESC) WHERE state = 'ready';
CREATE INDEX tasks_point ON tasks(point, state);
CREATE INDEX tasks_spare ON tasks(point) WHERE spare = 1;
CREATE INDEX tasks_held  ON tasks(holder) WHERE holder IS NOT NULL;

CREATE TABLE deps (
  task  INTEGER NOT NULL REFERENCES tasks,
  needs INTEGER NOT NULL REFERENCES tasks,
  PRIMARY KEY (task, needs),
  CHECK (task <> needs)
) STRICT, WITHOUT ROWID;
CREATE INDEX deps_needs ON deps(needs);

CREATE TABLE tries (                             -- every try of every task: today's attempts.jsonl
  task     INTEGER NOT NULL REFERENCES tasks,
  fence    INTEGER NOT NULL,
  launch   INTEGER NOT NULL REFERENCES launches,
  holder   TEXT    NOT NULL,
  host     TEXT    NOT NULL,
  began    INTEGER NOT NULL,
  ended    INTEGER,
  verdict  TEXT CHECK (verdict IN ('done','failed','cancelled','requeued','denied','lost','busy')),
  cause    TEXT,                                 -- the task's: failed, stalled, timeout, count, missing, card, changed, oom,
                                                 --   upstream, prelim, requeues; the staff's: worker, requeued, lost, busy
  blamed   TEXT,                                 -- a tool's tag
  outcome  BLOB,                                 -- msgpack Outcome
  PRIMARY KEY (task, fence)
) STRICT, WITHOUT ROWID;

CREATE TABLE staff (
  staff     TEXT    NOT NULL,                    -- 'overseer', 'f00', 'f03' (numbers are per attempt: 01 § Names)
  launch    INTEGER NOT NULL REFERENCES launches,
  kind      TEXT    NOT NULL CHECK (kind IN ('overseer','foreman','stage')),
  seq       INTEGER,                             -- the overseer's endpoint seq; NULL for a foreman
  job       TEXT,                                -- Slurm job id, with its restart count: '4812345' or '4812345+1'
  size      INTEGER,                             -- CPUs asked
  host      TEXT,
  pid       INTEGER,
  slots     INTEGER,
  state     TEXT    NOT NULL CHECK (state IN ('submitted','up','draining','gone','lost','failed')),
  submitted INTEGER, began INTEGER, ended INTEGER, last_heard INTEGER,
  slurm     TEXT,                                -- Slurm's last word: PENDING (Resources), TIMEOUT, NODE_FAIL …
  reason    TEXT,
  PRIMARY KEY (launch, staff)
) STRICT, WITHOUT ROWID;

CREATE TABLE asks (
  ask     INTEGER PRIMARY KEY,
  file    TEXT    NOT NULL UNIQUE,               -- its name under live/asks/
  verb    TEXT    NOT NULL CHECK (verb IN ('stop','pause','resume','kill','cancel','foremen')),
  args    TEXT    NOT NULL DEFAULT '{}',         -- JSON
  by_uid  INTEGER NOT NULL,
  at      INTEGER NOT NULL,
  applied INTEGER,
  result  TEXT
) STRICT;
```

### Invariants

Enforced by the schema where it can (the `CHECK`s above), else by one function, `workdb.transition(task, to, fence)`, the only code that writes `tasks.state`, tested by a property test over random sequences (hypothesis' stateful testing):

- The state machine, forward only (`suspect → ready` with `fence + 1` is the one way back):
  `blocked → ready` (every `needs` done; a merge at its point's quorum) · `ready → leased` (fence + 1; `not_before` passed, then cleared) · `leased → running` (`Started`) · `leased|running → ready` with `not_before` (`Busy`; neither count moves) · `running → committing` (`Commit` with the current fence) · `committing → done` (`Committed`) · `leased|running|committing → suspect` (lease expired) · `suspect → ready` (holder proven gone; `requeues + 1`) · `running|committing → failed` (the task's own failure, last try; or `requeues` past `max_requeues`) or `→ ready` (tries left; `tries + 1`) · `leased|running|committing → ready` (the staff's: worker died, foreman lost, walltime; `requeues + 1`) · `blocked|ready → spared` (quorum reached) · `leased|running → cancelled` (a stop, a spare) · `cancelled → ready` (the next launch).
- `tries` counts only the task's own failures (its tool, its count, an OOM kill); `requeues` counts only the staff's. A verdict `busy` counts in neither (R4, R5).
- `points.shards_done` equals the count of that point's `points`-stage tasks in `done`, updated in the transaction that makes one `done`.
- A `ready` task has no `needs` that is not `done`, but a merge, which is ready at its point's quorum.
- At most one fence is live a task: a message with any other fence changes nothing.

### TaskSpec and Outcome (msgpack, msgspec Structs)

```
TaskSpec:  format=1, kind ('chain'|'internal'), name, stage, point, shard, out (records-relative), res (results-relative),
           cores, threads, events, chain: [[Step]] (a chain task), argv (an internal task: its `heimdall stage …`),
           prelim: [argv], prepare: [Prepare],
           weights: {prep, compute, wrap}, group_weights: [float], counts: {tag: total},
           stall_after, timeout, identity, env: {k: v}
Step:      tag, tool, argv, env, cwd, status ("standard"|"filters"|"none"), filters (inline from filters.toml),
           flash_fast, display
Outcome:   format=1, verdict, cause, blamed, message, seconds, per tool {exit, signal, seconds, count, sigma,
           warnings: [(first line, count)], errors: [(first line, count)], oom: bool},
           counts {tag: n}, peak_rss_mb
```

Everything a worker needs to run the chain is in the spec. The cards and configs it writes into `{out}` it copies from the Run's `configs/<point>/` (immutable while a launch runs: the initiator writes it before the first task exists). It never reads the work dir's `configs/`, the errand files, which may change under a running Run (R3).

## Recovery: a successor overseer, or a resume

On start the overseer reconciles, in one transaction:

1. Every task `done` whose point's `.complete` is missing or holds another identity → `ready`, fence + 1, a Warning `task.unmarked`.
2. Every task not `done` whose point's (or shard's) `.complete` holds its identity → `done` (a commit lost in the publish window, or a Run completed by another means), Notice `task.found_done`.
3. Every task `leased|running|committing|suspect`: `suspect`, waiting for its holder's `Hello` (keep) or proof it is gone (§ Leases, 01).
4. `points.shards_done` recounted; a point at its quorum without its merge → its merge `ready`.

So `work.db` can be lost entirely: `heimdall runs --rebuild <AER>` replans from `configs/` and reruns step 1–4 on an empty table.

## Publishing `work.db` (R2)

The overseer's working copy is node-local (G3 a). Every `[runs] publish_every` (10 s), and at the end, it publishes when its write counter moved since the last publish:

1. `VACUUM INTO '<records>/live/work.db.<pid>.tmp'`: a whole, consistent copy, written as a new file (no reader ever opens it half-made);
2. `fsync` the file, rename it over `live/work.db`, `fsync` the folder.

A reader (`heimdall show`, `runs`, the watcher's detail panes, `kill`) opens `live/work.db` read-only with `immutable=1` (no `-wal`, no locks: safe on NFS) and sees one publish whole. SQLite's backup API is not used: it writes its destination in place, page by page. A 5,000-task `work.db` is a few MB, so each publish costs a few tens of ms of the overseer's time. The overseer measures it, and `.state` carries `publish_ms`.

## `live/endpoint`

TOML, written whole and renamed in by the overseer:

```toml
format   = 1
run      = "<uuid>"
host     = "n118"
pid      = 41412
job      = "4812345"         # absent on a direct run
desk     = "tcp://10.1.4.18:39211"   # the advertised address (01 § The overseer, R12)
beats    = "tcp://10.1.4.18:39212"
key      = "<Z85 server public key>"
began    = "2026-12-19T10:52:04Z"
seq      = 3                 # +1 at each successor; names its log, staff/overseer.3.avro
id_widths = { foreman = 2, worker = 3 }
```

## `.state` snapshots

msgpack of msgspec Structs, `array_like=False` (keyed, so an older watcher reads a newer file as far as it understands), written to `<name>.<pid>.tmp`, `fsync`ed, renamed in. A reader compares `seq` with the last it read and skips an unchanged file. Every number shown is here, computed by the writer (04). The one thing a watcher measures is how long since it saw a file's `seq` move, on its own monotonic clock (R7, 06): `written_ms` is shown as a time, never subtracted from another host's clock.

```
OverseerState:
  format=1, seq, written_ms, run (uuid), aer, attempt, scheduler, host, pid, job,
  phase: 'starting'|'pre'|'running'|'draining'|'ended', verdict (null until ended),
  began_ms, elapsed_s, publish_ms (the last publish's cost), id_widths,
  stages: [StageRow]                          # in stage order, absent stages left out
  totals: {points: Count, shards: Count, tasks: Count, events: {done, total}},
  progress: Fraction, rate: Rate, eta: Eta,
  foremen: [ForemanRow],
  slurm: {pending, running, ended, asked_ms}  # Slurm's word, asked at most once a minute
  points: [PointRow]                          # every point; shards folded into their point
  alerts: [LogRow]                            # the last [ui] alerts (20) records ≥ Warning, any staff
  asks: [{verb, at_ms, applied_ms, result}]

Count:     done, failed, running, queued, spared, held, total
Fraction:  value (0..1), method (text: "events-weighted over 3 stages; stage weights pre .05 points .85 …")
Rate:      value (events/s), unit, method ("BEMA α=0.10 over 2.0 s beats, 41 samples")
Eta:       seconds (null = unknown), finish_ms, method ("tail-aware: max(work left / fleet rate = 2h10m,
           slowest running = 3h17m)"), basis: 'fleet'|'tail'|'unknown'
StageRow:  stage, weight, progress: Fraction, state: 'waiting'|'running'|'done'|'failed'|'skipped', Count
PointRow:  point, state, progress, events {done, total}, shards {done, quorum, total, running, spared},
           rate, eta_s, cause (when failed), holder (when one task runs it)
ForemanRow:foreman, job, host, size, slots, busy, state, heard_age_s (the overseer's monotonic clock), health: 'ok'|'slow'|'unheard'|'lost',
           done, failed, rate, progress, worker_rss_mb (mean of its workers': R9)
LogRow:    ts_ms, crit, code, staff, task, args      # rendered by the watcher with schemas/logs.toml

ForemanState:
  format=1, seq, written_ms, foreman, job, host, pid, cores, slots, state: 'joining'|'working'|'draining'|'ended',
  walltime_left_s, overseer_heard_age_s,
  totals: Count, rate: Rate, progress: Fraction,
  workers: [WorkerRow]

WorkerRow: worker, pid (the foreman's own when inline), rss_mb, state: 'idle'|'prep'|'compute'|'wrap'|'committing'|'dead',
           task, point, shard, fence, began_ms, elapsed_s,
           progress: Fraction, rate: Rate, eta: Eta,
           tools: [ToolRow]

ToolRow:   tag, group, phase (the tool's own word: 'generating', 'analysing'), state: 'queued'|'running'|'done'|'failed',
           count, total (null = no count: a spinner), rate, eta_s, last_line_age_s
```

`WorkerBeat` (worker → foreman) is a `WorkerRow` plus `seq`; `ForemanBeat` (foreman → overseer) is a `ForemanState` without `workers`' `tools`, plus `running: [(task, fence, progress, events_done)]` (renews leases and feeds the run's progress).

## `logs/attempts.jsonl`

One JSON line an event, appended by `fileio.append_line` (one `write`, `flock`ed); the initiator writes `begin` and `submitted`, the overseer `end`. Never two writers at once: the overseer starts after `submitted`.

```json
{"format":1,"kind":"begin","attempt":3,"at":"2026-12-19T10:52:01Z","scheduler":"slurm",
 "argv":["run","Demo/jets","energy_pdf","--with","slurm"],"intensity":2,"packaging":"normal",
 "id_widths":{"foreman":2,"worker":3},
 "heimdall":{"commit":"273667c9","dirty":false},"work":{"commit":"…","dirty":true},
 "host":"login1","user":"…","tasks":{"enqueued":64,"skipped_complete":12},"configs_sha256":"…"}
{"format":1,"kind":"submitted","attempt":3,"at":"…","overseer":{"job":"4812345"}}
{"format":1,"kind":"end","attempt":3,"at":"…","verdict":"done","points":{"complete":21,"failed":0},
 "elapsed_s":11873,"by":"overseer"}
```

A launch with a `begin` and no `end` whose overseer is gone is `lost`: `heimdall runs` says so, and the next launch writes `{"kind":"end","verdict":"lost","by":"initiator"}` for it first.

## Asks

`heimdall runs -s <AER>` (and pause, resume, kill, cancel, `--jobs N`; a `--jobs` past what the attempt's foreman ids hold is capped there, 01 § Names) writes `live/asks/<ms>-<verb>.ask` (TOML: `verb`, `args`, `at`), made with `O_CREAT|O_EXCL`, then renamed from a `.tmp`. The overseer applies it within `state_every` and records it in `asks`. `kill` (a second `-s`, or `--force`) is the one ask the CLI also acts on itself: it `scancel`s every job in `staff` it can read from the published `work.db`, so a dead overseer cannot block a kill.

## Old Runs (G15 a)

`forge/rewrites/records_v3.py <work dir> [--dry-run] [--verify <record>]`, outside the package, by work.md's rewrite rules. Per Run: `config/` → `configs/` (with `config/<point>/` → `configs/<point>/`); `points/<p>/` (outcome) and `logs/<p>/` (today's `{out}`: cards, config, FIFOs, shards; `docs/stable/guide/outputs.md`) merged into `points/<p>/` with `{out}`'s inner layout kept (so `{out}`'s inside is unchanged, identities equal; the script asserts each moved `identity.json`'s hash equals a replan's); `attempts.jsonl` a point → `tries` rows of a fresh `work.db` (launch 0, "imported"); `launches/` and `cluster/` → `logs/000-imported/` as they are (text, read by no new code but `heimdall log --old`). The new readers find an old Run by its `config/` folder and refuse: `<AER> is a Heimdall 2 Run: forge/rewrites/records_v3.py <work dir> --dry-run`.
