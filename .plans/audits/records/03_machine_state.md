# Machine state: the run registry and its neighbours

## R5 The Recorder writes back an entry it read once · low · confirmed by reading

**What:** `Recorder._write_locked` reads the entry once (`runs_recorder.py:108-109`), then on every write merges its progress into that cached copy and writes the whole copy (`:113-114`). If any other process changed the entry after that first read, the next progress write puts the old values back.

`runs.py`'s docstring promises one writer per entry at a time. Every call of `runs.update`, `finish` and `take_over` was checked (grep at `5867e92`). Each one writes either before the worker's Recorder starts (`jobqueue.wait_turn`, `take_over`), through the Recorder (`set_parallelism`), or after the worker has gone (`resumed_by`, `forgotten`, the client finishing an entry whose worker a signal killed). So nothing collides today. But the rule is kept by convention, and the next writer added to a live entry will lose its field without a word.

**Check that closes it:** either the Recorder merges into a fresh read, so its writes carry only its own keys, or `runs.update` refuses to write a live entry from any process but its pid. A test writes a field from outside while a Recorder runs, and the field survives the next tick.

## R6 `workdirs.toml` is read, changed and written with no lock · low · confirmed by reading

**What:** `workdirs.save` writes `workdirs.toml.tmp`, the same name from every process, then renames it (`workdirs.py:63-65`). Its callers read the file, change one entry and save the whole. Two `heimdall recognise` or `setup` runs at once can do two things:
- rename each other's half-written temporary file, which leaves a torn TOML that every shell rc then reads;
- or each write a whole file, so the second one drops the first one's entry.

This is rare (one person typing), but the file is live state that every checkout reads.

**Check that closes it:** the change is made under an flock, and the write goes through the one atomic writer (R13). A test runs two saves at once, and both entries are kept.

## R7 The registry's open items · low · confirmed by reading · is I-197

I-197 still holds at `5867e92`:
- `runs.queue_lock` is one `<runs>/.queue.lock`, owned by whichever user made it first (`runs.py:650-660`);
- `prune` takes no `.tmp` files left by a killed write (`:484`, `:497`);
- `_write` is `record.write_atomic`'s body written a second time;
- the Hub's greeting names `str(runs_folder())`, which is relative when `$HEIMDALL_RUNS` is (`events.py:316`).

The design plan builds I-197 together with R13.

## Not a finding: the asks are an inbox

`<id>.queue.json` and `<id>.control.json` work the way a database queue's inbox does:
- one pending ask at a time, written atomically, under a lock;
- applied by the one process that owns the entry;
- deleted once applied (`used_up`).

The control file is announced by SIGUSR2, so the worker does not poll it. The queue file is polled every 5 s. That is fine for a person's commands.

Each ask is idempotent: a dispatch, a cancel, a hold, a `behind`. So a worker that dies after applying an ask but before deleting it does no harm when the ask is applied again. This is the shape `database-queues` recommends: at-least-once delivery with an idempotent consumer.
