# Events · ripe to clear

## K4 · File-writing bus subscribers run on the emitting thread, under the bus lock · P3 · confirmed by reading; impact plausible · score 12 · closed P4.1

`Bus.emit` calls every subscriber in turn while holding the bus's one lock (`events.py:141-149`). The module's own rule is "a subscriber is called on the emitting thread and must not block" (`events.py:40`). The hub keeps it (`put_nowait`), and the views keep it (a screen thread prints, `watch.py:209`). Two subscribers write files inline instead:
- **The Recorder** rewrites the run's registry entry at most every 2 s and at each run's start and end, by reading the entry fresh and writing it whole (`runs_recorder.py:83-120`). The entry is in `<Himinbjorg>/runs/`, which is NFS on a site's nodes.
- **The Journal** writes and flushes every event (`events.py:191-195`).

Every tool's reader thread emits through the bus (`status.py:163`). While a write is slow, every reader of every running point waits on the lock, and a waiting reader does not drain its tool's pipe:
- the tool's writes to stdout block once the pipe buffer (64 KB) fills;
- `last_activity` is set only when the reader reads (`status.py:185`), so a hang longer than `stall_after` (300 s by default) would mark healthy tools stalled and stop their points.

A few milliseconds per write cost nothing. A hung NFS server is what turns this into failures.

**Closed when:** the two file writers take events from a queue on a thread of their own, as the views do, so `emit` never touches a file. A test with a subscriber that sleeps 2 s shows a tool's reader still draining.
