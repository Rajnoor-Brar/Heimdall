"""The job queue's rules (rank 3; doc:run-queue): a queued run's worker waiting its turn, and the asks that another
process writes to it. A waiting run's entry has one writer, its worker: `heimdall runs --dispatch` and `--cancel`
write an ask file (runs.queue_file) that the worker reads every runs.QUEUE_POLL seconds. The commands that resolve
a JOB and print stay in cli (queue_run, queue_sweep, dispatch_run, cancel_run)."""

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
    if not runs.ask_queue(entry.id, "cancel"):
        raise HeimdallError(f"{runs.queue_file(entry.id)} cannot be written")


def ask_hold(entry: runs.RunEntry) -> None:
    """A queued run asked to wait until it is dispatched, whatever its predecessor does (wait_turn applies it)."""
    if not runs.ask_queue(entry.id, "hold"):
        raise HeimdallError(f"{runs.queue_file(entry.id)} cannot be written")


def followers_of(job_id: str) -> list[runs.RunEntry]:
    """The queued or held runs waiting directly for `job_id` (their `queued_to`)."""
    return [e for e in runs.entries() if e.queued_to == job_id and runs.state_of(e).word in ("queued", "held")]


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


def prioritise(entry: runs.RunEntry) -> list[str]:
    """`entry`, queued or held, moved next after its queue's head: under runs.queue_lock, three behind asks (wait_turn
    applies each): it behind the head, its old follower behind its old predecessor, the head's old follower behind it.
    Returns the queue's order once the asks are applied. Refused for the head, for the run already next, and while an
    ask in the queue is not yet applied (each move reads the entries as the last one left them)."""
    with runs.queue_lock():
        live = [e for e in runs.queue_of(runs.entries(), entry.queue_id or entry.id) if _live(e)]
        ids = [e.id for e in live]
        if entry.id not in ids or ids[0] == entry.id:
            raise HeimdallError(f"{entry.id} heads its queue: it is next already")
        if ids[1] == entry.id:
            raise HeimdallError(f"{entry.id} is already first, behind its head {ids[0]}")
        moving = [e.id for e in live if runs.queue_asked(e.id)]
        if moving:
            raise HeimdallError(f"the queue is still taking an ask ({', '.join(moving)})",
                                hint=f"try again in {runs.QUEUE_POLL:g} s")
        head = ids[0]
        to = {e.id: e.queued_to for e in live}
        asks = [(entry.id, head)] + [(i, entry.id) for i in ids if to[i] == head and i != entry.id] \
            + [(i, to[entry.id]) for i in ids if to[i] == entry.id]
        for who, there in asks:
            if not runs.ask_queue(who, "behind", to=there):
                raise HeimdallError(f"{runs.queue_file(who)} cannot be written")
    to.update(asks)
    return _order(head, to, ids)


def _order(head: str, to: dict[str, str | None], ids: list[str]) -> list[str]:
    """A queue's ids from its head, each followed by those waiting for it (in `ids`' order), as runs.queue_of walks."""
    out: list[str] = []

    def walk(at: str) -> None:
        out.append(at)
        for i in ids:
            if to.get(i) == at and i not in out:
                walk(i)

    walk(head)
    return out + [i for i in ids if i not in out]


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


def _cancelled(run_id: str, to: str, why: str) -> dict:
    """A waiting run ended unrun: `cancelled`, out of its queue (`left_queue`), so the run after it waits for `to`."""
    say(f"{why}: it leaves the queue unrun; the job behind it is now behind {to}")
    runs.finish(run_id, 2, "cancelled", left_queue=True, queued=False)
    return {"verdict": "cancelled", "code": 2}


def wait_turn(run_id: str, queued_to: str, fields: dict) -> dict:
    """A queued run's worker: its entry written as queued (`queue`, `queued_to`, `queued`), then its turn waited
    for, its predecessor's entry read every runs.QUEUE_POLL seconds. Done, failed, stopped, not run or lost: its turn.
    A `hold` ask (`heimdall stop --hold` on its predecessor) holds it (`held`), until dispatched. Paused: it waits, and follows a resume to the run that resumed it. Forgotten in its
    queue (`left_queue`): it is queued to that run's own predecessor. Its queue is its predecessor's, so a split goes down
    the chain. `heimdall runs --dispatch` starts it now, heading a queue of its own; `--cancel`, or a SIGINT, ends it unrun
    (`cancelled`, `left_queue`), the run after it then waiting for its predecessor; a `behind` ask makes it wait for
    another run (in that run's queue, held no more). Returns the fields its run's entry keeps (or a verdict: it ends)."""
    queued_at = round(time.time(), 3)
    to = queued_to
    before = runs.entry(to)
    queue = (before.queue_id if before else None) or to
    runs.take_over(run_id, {**fields, "queue": queue, "queued_to": to, "queued": True})
    ahead = runs.queue_of(runs.entries(), queue)
    say(f"queued behind {to} (queue {queue}, place {len(ahead)} of {len(ahead)})")
    held = asked_hold = False
    try:
        while True:
            asked = runs.queue_asked(run_id) or {}
            if asked.get("ask") == "behind" and isinstance(asked.get("to"), str) and asked["to"] != to:
                to = asked["to"]
                other = runs.entry(to)
                fresh = {"queued_to": to, **({"queue": other.queue_id or to} if other else {}), "held": False}
                queue, held, asked_hold = fresh.get("queue", queue), False, False  # a hold was its old predecessor's
                runs.update(run_id, **fresh)
                runs.used_up(run_id, asked)
                say(f"now behind {to} (queue {queue})")
                continue
            if asked.get("ask") == "behind":                    # already behind it, or not a run's id
                runs.used_up(run_id, asked)
                asked = {}
            if asked.get("ask") == "hold":
                runs.used_up(run_id, asked)
                if not asked_hold:
                    held = asked_hold = True
                    runs.update(run_id, held=True)
                    say(f"held: it waits, whatever {to} does, until heimdall runs --dispatch {run_id}")
                asked = {}
            if asked.get("ask") == "dispatch":
                say(f"dispatched before its turn: it starts now, heading a queue of its own (was behind {to})")
                return {"queue": run_id, "queued_to": None, "dispatched_from": to, "queued": False, "held": False,
                        "began": round(time.time(), 3), "started": queued_at}
            if asked.get("ask") == "cancel":
                return _cancelled(run_id, to, "cancelled")
            if asked_hold:
                time.sleep(runs.QUEUE_POLL)
                continue
            other = runs.entry(to)
            if other is None:
                say(f"{to}'s entry is gone: its turn")
                break
            if (other.queue_id or to) != queue and other.queue_id:
                queue = other.queue_id
                runs.update(run_id, queue=queue)
                say(f"its queue is now {queue}")
            if other.resumed_by:
                was, to = to, other.resumed_by
                runs.update(run_id, queued_to=to)
                say(f"{was} was resumed as {to}: it is behind that")
                continue
            if other.left_queue:
                if not other.queued_to:
                    say(f"{to} left the queue and was its head: its turn")
                    break
                was, to = to, other.queued_to
                runs.update(run_id, queued_to=to)
                say(f"{was} left the queue: it is behind {to}")
                continue
            there = runs.state_of(other)
            if there.gives_turn:
                say(f"{to} ended {there.shown or there.word}: its turn")
                break
            if there.holds and not held:
                held = True
                runs.update(run_id, held=True)
                say(f"{to} was paused and forgotten: held until heimdall runs --dispatch {run_id}")
            time.sleep(runs.QUEUE_POLL)
    except KeyboardInterrupt:
        return _cancelled(run_id, to, "interrupted while queued, so cancelled")
    return {"queue": queue, "queued_to": to, "queued": False, "held": False, "began": round(time.time(), 3),
            "started": queued_at}
