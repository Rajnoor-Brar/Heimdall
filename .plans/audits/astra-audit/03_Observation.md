# Monitoring and log correctness

## A12 — A global timestamp cursor drops late-arriving staff records

**P1 · confirmed with real Avro files and the real log reader · overlap: related to [I-220](../../Issues.md); not dependent on clock skew.**

Watch requests records since the newest displayed timestamp plus one (`screens/watch.py:286`). `staff_logs` applies that one threshold to every staff file (`watcher/logs.py:38`, `logging/read.py:103`). A second writer can flush an older record after the first writer's newer record is already visible. Even synchronized clocks cannot prevent that ordering. Equal timestamps have the same problem.

The probe first exposed a record at timestamp 200, then another file with a record at 100. A full read found both; the incremental read from 201 found nothing. The late record is skipped until the user resets the view/filter or opens it anew. Losing an error in a monitoring interface is a correctness defect, not merely an ordering preference.

**Improve:** keep per-file consumption positions or stable record identities. Handle file creation, append, rotation and torn-block recovery explicitly. Timestamps order the presentation; they must not decide whether a newly visible record has been consumed.

**Closes when:** records arriving out of timestamp order across files, at equal timestamps, after a torn block completes, and from a new staff file appear exactly once. Include a newer record already visible before the delayed error arrives.

## A13 — Watching another attempt of the same Run retains the old log history

**P2 · confirmed by reading · overlap: none identified.**

`watch_record` clears lines when the record path changes, but returns directly to `tick` when that path is unchanged (`screens/watch.py:247`). `tick` replaces `self.now` without detecting an attempt change, then calculates `since` from `self.lines` (`:270`). Those lines may belong to the previous attempt. The header can say attempt 2 while the log count, error color and displayed messages include attempt 1.

**Improve:** identify an observation session by workspace, record and attempt. On attempt change, either reset its log cursor/history or deliberately show grouped attempt history with labels. Never silently merge them. The same identity should govern pending actions and stale-state messages.

**Closes when:** restart a synthetic Run while its Watch view stays open. The new header, log count, failure indicator and log rows consistently refer to the selected attempt; prior attempts are accessible as labeled history.

## A14 — Missing state can leave an old live view displayed indefinitely

**P2 · confirmed by reading; duration under real filesystem transitions not measured · overlap: none identified.**

When `view.watch` returns `None` after a successful read, `WatchPage.tick` returns immediately (`screens/watch.py:280`). Keeping the last snapshot briefly avoids flicker during file movement. However, there is no bound or separate “last successful read” status in that branch. If the state never comes back, the previous values and action context stay on screen without a new unavailable indication from this path.

**Improve:** retain the last good snapshot with a visible stale/unavailable state and age. Allow a short transition grace period, then explain that current state cannot be read. Separate “Run was running when last observed” from “Run is running now”. Do not erase useful historical data.

**Closes when:** remove all readable state from a fixture while Watch stays open. It keeps the last useful snapshot but visibly marks loss of freshness within a defined bound; restoring files recovers without changing the selected Run.

## A15 — Task logs open as an unlabelled frozen snapshot

**P2 · confirmed by reading and headless file-append probe · overlap: adjacent to [I-288](../../Issues.md), not the same tool-output proposal.**

`TaskLogScreen` loads on mount and on criticality changes only (`screens/logs.py:43`). It has no refresh timer, follow toggle or reload key. Appending a new line to a scratch task log left the screen unchanged; calling `load()` made it appear. Users entering logs from a running worker are likely to wait there for new output without being told it is frozen.

**Improve:** offer Follow/Pause and an explicit refresh indicator. Preserve a user's scroll position when they inspect old output; resume following only by an explicit action or returning to the end. Add search and copy/save controls appropriate to large logs.

**Closes when:** appended records appear while following, remain stable while paused, and can be refreshed deliberately. Loading or unread-file errors are visible. The viewer states which Run, attempt and task it follows.

## A16 — Log truncation is silent, and several tool logs lack visible provenance

**P2 · confirmed by reading · overlap: related to [I-288](../../Issues.md).**

Task logs keep at most the last 2,000 rendered lines on screen, but the title reports `len(found)` and does not announce the displayed limit (`screens/logs.py:51`). `logs.render` emits criticality and text only (`watcher/logs.py:63`), dropping time, staff/task context and the originating tool file from the rendered line. Tool messages can interleave without enough information to distinguish them. Read-error strings are appended after records, so the title count and visible row count can also differ.

**Improve:** identify source/tool and time where available, label truncation (“showing newest N of M”), and separate reader errors from log records. Support source filtering and full export instead of pretending the tail is the whole history. A compact default with an inspect-details action can preserve density.

**Closes when:** a log with more than 2,000 records, two tools with identical messages, and one unreadable file explains its displayed range and source accurately. Full export includes all available records and reader warnings without confusing them with tool output.
