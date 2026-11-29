# 03 · The queue: priority, prioritise, and what `runs` shows

Source: `Prompt.md`: "`--priority` flag to go with `--queued-to`: instead of last place, queue to just after currently live; along with dispatch, also have 'prioritise' to move up to first in queue"; "queue <id> <n> of <N> be in top machine line, instead of status line (4)". Stage 1, read at `fc70439`.

## What holds today

- `run … --queued-to RUN` queues the new run behind **the run named**, not behind the queue's last (`cli.queue_run`, `cli.py:1276-1311`: `queued_to = target.id`). Its queue is that run's (`_queued_fields`).
- A waiting worker waits for its own predecessor only (`cli.wait_turn`, `cli.py:1438-1500`): when that one ends done, failed, not run or lost, it starts.
- `heimdall runs` shows a queue by walking it from its head (`runs.queue_of`, `runs.py:597-617`), and puts `queue <id> <n> of <N>` on the block's fourth line, the state line (`house.py:766-768`). The first line is `[N] host | work | config`.
- `--dispatch` starts a queued run now, heading a queue of its own with those queued to it (`cli.dispatch_run`, `cli.py:3101-3114`).

## Findings

### 3.1 Two runs queued to the same run start together, while `runs` shows them in a line · high · confirmed by running · closed 01/P1.2
Proven by calling `runs.queue_of` on three entries built with `runs.RunEntry.parse` (a throwaway script, not kept): head A, then B and C each `--queued-to A`. `queue_of` gives `A 1 of 3, B 2 of 3, C 3 of 3`, but C's `queued_to` is A, not B, and `wait_turn` starts C when A ends, beside B. So `--queued-to 1` typed twice runs two jobs at once behind [1], where the view promises one after the other. No test covers two runs queued to one (`tests/runner/test_queue.py` has none). **Check:** a test queues B and C to A and asserts C waits for B, or that `runs` shows the fork as a fork.
**Proposed (gate Q3.1):** `--queued-to RUN` means "into RUN's queue, last": the new run's predecessor is the queue's tail at acceptance. Then "last place" is what the prompt says it is today, and 3.2 is its opposite.

### 3.2 `--priority`: into the queue just after the live run · new · designed here · closed 01/P2.1
With 3.1's rule: `--queued-to RUN --priority` makes the new run's predecessor the queue's live run (its head), and the run that waited for the head now waits for the new one. One entry is rewritten (the old second's `queued_to`); its worker reads `queued_to` every `QUEUE_POLL` (5 s) already, and follows a changed one as it follows a resume (`wait_turn`'s `resumed_by` branch), so a rewrite by another process needs an ask file like `--dispatch`'s (`runs.ask_queue`), not an entry write: an entry has one writer (`runs.py:576-580`). **Rules it needs:** refused with no live head (the queue's head ended: it would start at once); in a file as `[heimdall.run] priority = true` only beside `queued-to`, under the rules for `queued-to` in a file (the previous audit's file 10, in git at `953121c`). **Check:** a test queues B, C, then D `--priority`; the order is A, D, B, C, and B's worker waits for D.

### 3.3 `prioritise`: a queued run moved up to first · new · designed here · closed 01/P2.2
`heimdall runs RUN prioritise` (or `--prioritise RUN`, with today's flag form): the run named moves to just after its queue's live head; the runs either side of its old place close up. Three predecessors change: its own, its old follower's (to its old predecessor, as `--forget`'s `left_queue` does today), and the head's old follower's (to it). Each change is an ask to that run's waiting worker. Refused for a run that is not queued or held, and for the head itself. **Check:** A, B, C, D; prioritise D gives A, D, B, C; prioritise C then gives A, C, D, B; each worker's `queued_to` matches.

### 3.4 The queue's place sits on the state line · low · confirmed by reading · closed 01/P5.1
`house.py:768` appends `queue <id> <n> of <N>` to `parts`, the fourth line. The prompt wants it on the first: `[2] host | work | config · queue 7f3a 2 of 4`. A one-line move; the width cut (`_cut`, `house.py:731`) must keep it, so it goes before the config, which is the part to cut. **Check:** `test_runs_lists_a_queue_with_its_places_and_what_each_waits_for` asserts it on the first line.

### 3.5 The queue's words · medium · confirmed by reading · closed 01/P5.2
One thing, several words: a run "queued to", "queued after", "after" (`house.py:765`), "waits for", "its predecessor"; a stopped predecessor's follower is "held"; `--dispatch` "heads a queue of its own"; a run "leaves the queue" (`--forget`) or "left_queue". The state line says `queued` and `held`, and the first line will say `queue … n of N`. **Proposed:** a queue has a *head* (running) and *places* 1…N; a run is *queued* (waiting its place) or *held* (its predecessor stopped); verbs `queue`, `dispatch` (start now, out of the queue), `prioritise` (to place 2), `forget` (out, unrun). "after", "predecessor" and "queued to" in messages become "behind <run>". With file 08. **Check:** `grep -n "queued after\|predecessor" runner/*.py` in user-facing strings finds none.

### 3.6 `stop` on a queued run is offered and does nothing · high · confirmed by running · closed 01/P3.2
`heimdall runs -i N` offers `s stop` for a queued or held run (`cli.offered`, `cli.py:2981`), and `running_at` hands back its waiting worker's pid (`cli.py:2789-2791`). But `cmd_stop` then looks the pid up among the watch sockets only (`house.live_runs`, `house.py:410-426`), and a queued worker opens its socket after its turn comes (`wait_turn` at `cli.py:1146`, the `Hub` at `cli.py:1155`). Run against a scratch registry (`HEIMDALL_RUNS` in the session's scratchpad, `os.kill` stubbed, a throwaway script): a queued entry whose pid is a live process gives `heimdall: no running job to stop with pid <N>`. The test `test_the_prompt_offers_dispatch_stop_and_forget_for_a_queued_run_and_watch_waits_its_turn` checks `running_at` and never calls `cmd_stop`. So for a queued run only `forget` and `dispatch` act. **Check:** a test stops a queued run's waiter through `cmd_stop` and finds the entry `stopped` and its follower held (or 3.7's verb).

### 3.7 Which verb acts on which run: one verb, one effect · high · confirmed by reading (the developer's word: a vocabulary issue) · closed 01/P3.3
What each action does today, by the run's state (`cli.offered`, `cmd_stop`, `forget_run`, `dispatch_run`, `resume_run`, `again_run`):

| State | `stop` | `forget` | `dispatch` | `resume` | `again` | `watch` | `--jobs` |
|---|---|---|---|---|---|---|---|
| running | ends it cleanly; its followers **held** | refused | refused | – | refused | yes | yes |
| queued, held | offered, refused (3.6); meant: ends it unrun, its followers **held** | ends it unrun, its followers **move up** | starts it now, out of its queue | – | – | refused | – |
| paused | refused | out of the current list, entry kept | – | yes | – | refused | – |
| failed, stopped, lost | – | – | – | – | yes | – | – |

So `forget` means two things (leave a queue unrun; leave the list), and for a queued run `stop` and `forget` differ only in what happens to the runs behind it, which neither word says. **Proposed (gate Q3.2):** a verb per effect, the same in every state where it applies:
- `stop`: a running run ends cleanly. Its followers start in turn, as after a failure; `--hold` keeps them waiting.
- `cancel`: a queued or held run ends unrun; its followers move up. Replaces `forget` and `stop` for a queued run.
- `forget`: an entry leaves the current list (a paused run, an ended one), its entry kept. Nothing else.
- `pause`, `resume`, `again`, `dispatch`, `prioritise`, `watch`, `jobs`: as today and 3.3.
Every verb offered for a state works in it, and a test walks the table: each state, each verb, done or refused as the table says.
