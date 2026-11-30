# Streams and logs

## R8 A cut status line takes the next one with it, and nobody hears · low · plausible

**What:** `Status::Reporter::send` writes a line with one non-blocking `write` and counts a short write in `dropped_` (`src/Status.hh:110-112`).
- **A short write** of a line longer than PIPE_BUF (4096 bytes on Linux) happens when the pipe is nearly full, and it puts the line's first part into the pipe with no newline.
- **The reader** splits only at newlines (`status.py:173-178`). The cut part joins the next line, the joined text fails `json.loads`, and both lines are passed over.
- **`dropped()`** is never sent or read, so neither the run, the log nor the attempt says that lines were lost.

The likely line is a `log` or a `summary` carrying a long message, such as an exception's text or a list of outputs.

**Ask first:** fixing `Status.hh` rebuilds App_Pythia and App_yd2rt, which changes their binaries' hashes and so every identity that ran them (`docs/rules/invariants.md`). A reader-only fix does not. A line that fails to parse is cut again at its last `{"t": `, and that tail is tried as a line; this recovers the second line. A count of the lines passed over goes into the tool's result.

**Check that closes it:** a test feeds the reader a cut line followed by a whole one. The whole one is read, and the attempt's tool result says `status_lines_lost: 1`.

## R9 One event, three encoders · low · plausible

**What:** an event is turned into JSON in three places:
- `Journal`: `json.dumps(event)` (`events.py:146`);
- `RunLog`: `json.dumps(event, default=str)` (`:193`);
- the Hub: `json.dumps(event)` (`:401`, `:413`).

A value JSON cannot hold, such as a `Path` or a set, affects each differently:
- `RunLog` writes it as text;
- the Hub's serving thread ends on the `TypeError`, since it catches only `OSError`, so that watcher stops hearing;
- with `--journal`, the `TypeError` goes up through `Bus.emit` into whichever thread emitted, which can be the executor's.

Today every emitter turns its own paths into strings (`execute.py:723`), so this is plausible, not seen.

**Check that closes it:** one `events.encode(event)`, used by all three, and a test that emits a `Path`, which every listener reads as text.

## R10 `status.jsonl` is still appended run after run · low · confirmed by reading · is I-184

I-184 holds at `5867e92`. The design plan builds it with the run log's window (`RunLog`'s `kept_before`).

## Not a finding: the logs keep a digest

A tool's output is kept as a digest: its first 100 lines, its last 200, and every line a rule matched with its number (`status.py:34-36`). The whole output is kept only with `--logs`. This is the right trade for generators that print millions of lines, and its numbers are named constants.

The worker's own stdout (`runs/<id>.log`) is whole, and is pruned after 30 days with its entry.
