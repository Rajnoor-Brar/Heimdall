# P3 The grand queue

A separate, opt-in queue, joined by `--queue`, that runs its jobs first in, first out, up to K at once. Queues can be merged into one another (gate 1). Spellings and K are in gate 2 (Q5–Q8).

## Context (read 2026-12-01)

- Today every queue is a chain of runs, each waiting behind exactly one other (`queued_to`). Its id is its head's (`queue`) ([the run queue](../../../docs/stable/internals/run-queue.md)). A waiter polls its predecessor's entry every 5 s (`jobqueue.wait_turn`, `jobqueue.py:127`) and starts when that run's state word gives its turn (`runs.GIVES_TURN`). That makes one live run per queue at a time, by construction.
- Asks to a waiter (`dispatch`, `cancel`, `hold`, `behind`) are written under `runs.queue_lock()` to `runs/<id>.queue.json`, one writer per entry (`jobqueue.ask`).
- Related issues: **I-143** (move a queued run within or between queues), **I-176** (queueing as a policy, "after whatever runs"), **I-140** (one ask channel). The grand queue is I-176's policy made explicit and opt-in, and its merge is I-143 made whole-queue.

## Design

**The grand queue is not a chain.** Its waiters do not wait behind one run each. Each waits for a *slot*:

- `runs/grand.json` (gate 2 Q8): `{"slots": K}`, written by the command under the queue lock. A waiter in the grand queue has `queue: "grand"`, `queued: true` and `joined` (the time it joined, its FIFO order), and no `queued_to`.
- **A waiter's turn:** under the queue lock, it counts the grand queue's running jobs (entries with `queue: "grand"` that began and are live). If that count is below K, *and* it is the oldest waiter by `joined` (not held), it writes `began` and starts. Taking the lock for both the count and the write means two waiters never take one slot.
- **FIFO:** order is by `joined`. `--prioritise` gives a waiter a `joined` just before the oldest waiter's. `--dispatch` starts it at once, outside the slot count (said so). `--cancel` and `hold` work as for any queued run.
- **Several live jobs:** K slots. `heimdall runs --queue-slots K` changes K live. Raising it starts the next waiters within one poll. Lowering it stops none (as `--jobs` does).
- **Merge** (gate 2 Q7): `heimdall runs --merge Q1 Q2`. Q1's waiting runs, in order, go after Q2's last, each by a `behind` ask under the lock. When Q2 is the grand queue, each instead gets a `join` ask, which sets `queue: "grand"` and a `joined` after the grand queue's last waiter. Q1's running head stays where it is.
- **Listing:** the grand queue's members show `grand k of n` in place of `queue …tail k of n`, and the current list's heading says `grand queue: R running of K slots, W waiting`.
- **A reboot:** `--resume-queue` on a grand member relaunches the lost waiters with their `joined` kept, so the order survives.

## Not yet specified

- Can a run be in both a chain and the grand queue (a chain's head is a grand member and its followers chain behind it)? Recommended: yes. A chain behind a grand member starts when that member ends, outside the slot count, as today. Only grand members take slots.
- A sweep with `--queue`: does each configuration join the grand queue, or does the sweep join as one chain? Recommended: as one chain, its head a grand member.

## Phases (for the round)

1. `runs/grand.json`, `--queue` on `heimdall run`, and slot-taking in the waiter, under the lock.
2. `--queue-slots`, and the listing.
3. `--merge`, with the `join` ask.
4. `--resume-queue` and sweeps.

## Checks

- Three grand waiters with K=1, then K=2: they start in `joined` order, never more than K at once. The test uses real waiter processes, so the lock is proven and not faked.
- Two waiters polling at once never take one slot: a stress test of 10 waiters at K=3, which asserts that at most 3 entries are begun and not ended at any poll.
