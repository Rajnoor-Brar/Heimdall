# Round 02: postponed

Each item was read and is not built in this round. The close moves each one to `Issues.md`.

| Item | Why not here | Goes to |
|---|---|---|
| The audit's 4.3: `setup --example`'s first build runs without a count | it is a build of the stack's, and its progress is the build's own log (`make`'s lines). A count would need a total that the build does not know before it starts | a new issue at the close: "`setup --example`'s first build: a count, or a line naming the log to follow" |
| `status.jsonl` (`--journal`) is still appended run after run, and `watch --file` still scans it for its last run (`events.last_run`) | it is opt-in, and about ten test files read it as it is; P6 gives `run.jsonl`, which every run writes, the window | a new issue at the close: "`status.jsonl`: one file a run, as `run.jsonl` (round 02's P6)" |
