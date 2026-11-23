"""The job queue's rules (rank 3; doc:run-queue): a queued run's worker waiting its turn, and the asks that another
process writes to it. A waiting run's entry has one writer, its worker: `heimdall runs --dispatch` and `--forget`
write an ask file (runs.queue_file) that the worker reads every runs.QUEUE_POLL seconds. The commands that resolve
a JOB and print stay in cli (queue_run, queue_sweep, dispatch_run, forget_run)."""

from __future__ import annotations

import time

from . import runs
from .errors import HeimdallError


def ask_dispatch(entry: runs.RunEntry) -> None:
    """A queued or held run asked to start now, heading a queue of its own (wait_turn applies it)."""
    if not runs.ask_queue(entry.id, "dispatch"):
        raise HeimdallError(f"{runs.queue_file(entry.id)} cannot be written")


def ask_cancel(entry: runs.RunEntry) -> None:
    """A queued or held run asked to leave its queue unrun (wait_turn applies it)."""
    if not runs.ask_queue(entry.id, "forget"):
        raise HeimdallError(f"{runs.queue_file(entry.id)} cannot be written")


def last_of(job_id: str) -> str:
    """The run that a job queued to `job_id` waits for: the last run of `job_id`'s queue still live (running, queued,
    held or paused), or `job_id` itself. Read under runs.queue_lock, with the new entry written before it is let go."""
    job = runs.entry(job_id)
    if job is None:
        return job_id
    live = [e for e in runs.queue_of(runs.entries(), job.queue_id or job.id) if _live(e)]
    return live[-1].id if live else job_id


def _live(entry: runs.RunEntry) -> bool:
    return entry.finished is None or runs.paused(entry)


def first_of(job_id: str) -> tuple[str | None, list[str]]:
    """`job_id`'s queue's live head, and the live runs waiting directly behind it: where a job queued with --priority
    goes, and who moves behind it. (None, []) when the queue has no live run."""
    job = runs.entry(job_id)
    if job is None:
        return None, []
    live = [e for e in runs.queue_of(runs.entries(), job.queue_id or job.id) if _live(e)]
    if not live:
        return None, []
    head = live[0]
    return head.id, [e.id for e in live[1:] if e.queued_to == head.id]


def place_last(job_id: str) -> dict:
    """A new job's queue fields, behind the last live run of `job_id`'s queue (last_of)."""
    return queued_fields(last_of(job_id))


def queued_fields(to: str) -> dict:
    """A queued run's entry as configuration begins it: queued to `to`, in `to`'s queue (as wait_turn writes it)."""
    before = runs.entry(to)
    return {"queue": (before.queue_id if before else None) or to, "queued_to": to, "queued": True}



def say(text: str) -> None:
    """A queued run's word on its wait, in its log (the worker's output) with the time."""
    print(f"{time.strftime('%H:%M:%S')}  queue: {text}", flush=True)


def wait_turn(run_id: str, queued_to: str, fields: dict) -> dict:
    """A queued run's worker: its entry written as queued (`queue`, `queued_to`, `queued`), then its turn waited
    for, its predecessor's entry read every runs.QUEUE_POLL seconds. Done, failed, not run or lost: its turn. Stopped:
    held (`held`), until dispatched. Paused: it waits, and follows a resume to the run that resumed it. Forgotten in its
    queue (`left_queue`): it is queued to that run's own predecessor. Its queue is its predecessor's, so a split goes down
    the chain. `heimdall runs --dispatch` starts it now, heading a queue of its own; `--forget` ends it unrun; a `behind` ask
    makes it wait for another run (in that run's queue, held no more); a stop
    (SIGINT) ends it stopped, holding its followers. Returns the fields its run's entry keeps (or a verdict: it ends)."""
    queued_at = round(time.time(), 3)
    to = queued_to
    before = runs.entry(to)
    queue = (before.queue_id if before else None) or to
    runs.take_over(run_id, {**fields, "queue": queue, "queued_to": to, "queued": True})
    ahead = runs.queue_of(runs.entries(), queue)
    say(f"queued after {to} (queue {queue}, {len(ahead)} of {len(ahead)})")
    held = False
    try:
        while True:
            asked = runs.queue_asked(run_id) or {}
            if asked.get("ask") == "behind" and isinstance(asked.get("to"), str) and asked["to"] != to:
                to = asked["to"]
                other = runs.entry(to)
                fresh = {"queued_to": to, **({"queue": other.queue_id or to} if other else {}), "held": False}
                queue, held = fresh.get("queue", queue), False      # a hold was its old predecessor's
                runs.update(run_id, **fresh)
                runs.used_up(run_id, asked)
                say(f"now behind {to} (queue {queue})")
                continue
            if asked.get("ask") == "behind":                    # already behind it, or not a run's id
                runs.used_up(run_id, asked)
                asked = {}
            if asked.get("ask") == "dispatch":
                say(f"dispatched before its turn: it starts now, heading a queue of its own (was after {to})")
                return {"queue": run_id, "queued_to": None, "dispatched_from": to, "queued": False, "held": False,
                        "began": round(time.time(), 3), "started": queued_at}
            if asked.get("ask") == "forget":
                say(f"forgotten: it leaves the queue unrun; the run after it waits for {to} instead")
                runs.finish(run_id, 2, "forgotten", left_queue=True, queued=False)
                return {"verdict": "forgotten", "code": 2}
            other = runs.entry(to)
            if other is None:
                say(f"{to}'s entry is gone: its turn")
                break
            if (other.queue_id or to) != queue and other.queue_id:
                queue = other.queue_id
                runs.update(run_id, queue=queue)
                say(f"its queue is now {queue}")
            if other.resumed_by:
                to = other.resumed_by
                runs.update(run_id, queued_to=to)
                say(f"its predecessor was resumed as {to}: it waits for that")
                continue
            if other.left_queue:
                if not other.queued_to:
                    say(f"{to} left the queue and was its head: its turn")
                    break
                to = other.queued_to
                runs.update(run_id, queued_to=to)
                say(f"its predecessor left the queue: it waits for {to}")
                continue
            there = runs.state_of(other)
            if there.gives_turn:
                say(f"{to} ended {there.shown or there.word}: its turn")
                break
            if there.holds and not held:
                held = True
                runs.update(run_id, held=True)
                say(f"{to} was {'stopped' if there.word == 'stopped' else 'paused and forgotten'}: held until "
                           f"heimdall runs --dispatch {run_id}")
            time.sleep(runs.QUEUE_POLL)
    except KeyboardInterrupt:
        say("stopped while queued: the runs after it are held")
        runs.finish(run_id, 6, queued=False)
        return {"verdict": "stopped", "code": 6}
    return {"queue": queue, "queued_to": to, "queued": False, "held": False, "began": round(time.time(), 3),
            "started": queued_at}
