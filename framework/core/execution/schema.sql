PRAGMA application_id = 0x48454D33;              -- 'HEM3'
PRAGMA user_version   = 3;                       -- the schema's format; a newer one is refused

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
  name        TEXT    NOT NULL UNIQUE,           -- 'pth08', 'pth08/prepare/sherpa', 'pth08/shards/s03', 'pth08/merge', 'post'
  stage       TEXT    NOT NULL CHECK (stage IN ('pre','prepare','points','combine','post','stats','plot','report','pack','sync')),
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
  rule  TEXT    NOT NULL DEFAULT 'done' CHECK (rule IN ('done','quorum','ended')),
                                                 -- done: it is done; quorum: with its fellows, as many done as the
                                                 -- point's quorum; ended: however it ended (workdb.unmet)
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
