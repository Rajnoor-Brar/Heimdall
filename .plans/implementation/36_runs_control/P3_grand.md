# P3 The grand queue

Design: [design 17 P3](../../design_plans/17_runs_control/P3_grand_queue.md).

## Steps

**P3.1 The registry** (`runs.py`). `GRAND = "grand"`; `Queue.joined`; `grand_file()`, `grand_slots()` (default 1), `set_grand_slots(K)` under `queue_lock`. `queue_of(entries, GRAND)` orders by `joined`. `QUEUE_ASKS` gains `join` (`at=`) and `first`.
- Check: `tests/runner/test_grand.py -k registry`.

**P3.2 The waiter** (`jobqueue.wait_slot(run_id, fields)`). The entry is written `queue: grand, queued: true, joined`. Each poll applies an ask: `dispatch` starts it outside the count; `cancel` ends it; `first` sets `joined` before the oldest waiter's; `behind` leaves for that run's chain (`wait_turn`). Then, under the queue lock: when the running members number fewer than K, it is the oldest waiter that is not held, and its entry is live, it writes `began` and `queued: false`, and starts. `wait_turn` applies `join` by switching to `wait_slot`.
- Check: `tests/runner/test_grand.py`, with real waiter processes. 3 waiters at K=1 start in `joined` order, one at a time. 10 waiters at K=3 never have more than 3 begun and unended at once.

**P3.3 The command** (`heimdall run CFG --queue`; `session.py`, `session_queue.queue_run`). Refused beside `--queued-to`. A sweep goes as one chain whose head joins the grand queue.
- Check: `tests/runner/test_grand.py -k run_queue`.

**P3.4 `--queue-slots K` and `--merge Q1 Q2`** (`cli_runs`). `--merge`: Q1's waiting runs in their order. Into a standard queue: the first goes behind Q2's last live run, and each next behind the one before it, where it is not already. Into `grand`: each gets `join` with increasing `at` after the grand queue's last waiter. From `grand` into Q2: the waiters chain behind Q2's last by `behind` asks. Refused while an ask is pending, and for Q1 = Q2.
- Check: `tests/runner/test_grand.py -k merge`.

**P3.5 The listing.** The current list's heading gains `grand queue: R running of K slots, W waiting` when it has members. `--prioritise` on a grand member asks `first`.
- Check: `tests/runner/test_grand.py -k listing`.
