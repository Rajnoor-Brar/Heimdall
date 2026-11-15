# 07 · A Heimdall daemon (design only)

Source: `Prompt.md` item 7. A design and a discussion. Nothing is built, and nothing here is an order to build.
Read: `environment`, `decisions-architecture`, `live-runs`, `run-flow`, `docs-system`, Issues (I-35, I-50, I-75, I-138, I-139).

## Verdict first

**Do not build it yet.** The cost it would remove has not been measured, most of that cost can be removed without a second process, and a daemon's characteristic failure (old code answering a new question) is the worst kind for a tool whose job is to decide what reruns. Measure, do the four cheap things in "Cheaper first", and decide again with numbers.

## What a call costs today

The premise needs a correction. The shell's environment is loaded once per shell already, by `gjallarhorn.sh`; a call does not load it. What every `heimdall <command>` pays is:

1. the interpreter's start, and `site`'s scan of the base's packages;
2. imports: `cli.py` imports most of the runner at its top (`cli.py:30`), whatever the command;
3. reading the schema TOMLs and the tool folders;
4. the command's own work.

Only 1 to 3 are a daemon's to save. **Not measured here** (no stack on this machine). On the lab PC:
```bash
python -X importtime "$HEIMDALL/framework/bin/heimdall" where 2> import.log
for c in "where" "ls" "runs" "status Demo/jets" "__complete heimdall run "; do time heimdall $c > /dev/null; done
```
If `heimdall where` is under about 150 ms, there is little to win. TAB completion (`heimdall __complete`) is where a delay is felt most.

## The design

**One daemon per user, checkout and stack.** It is a zygote: it imports the runner once, then forks a child for each call. The child is the call.

**Finding and starting.**
- A Unix socket at `$XDG_RUNTIME_DIR/heimdall/<key>.sock`, else `<Himinbjorg>/runs/daemon/<key>.sock`. `<key>` is a short hash of the checkout's path, the stack's stamp and the Python's path. (A socket path is limited to about 100 bytes, so the key is short.)
- The client connects. If nothing answers, it takes a lock file, starts the daemon as a detached process (as `runs.spawn` starts a worker), waits up to two seconds for the socket, and otherwise runs the command itself.
- The daemon exits after 30 idle minutes. `heimdall daemon status|stop`; `heimdall quit` and `heimdall refresh` stop it.

**IPC.** One connection a call. The client sends: its argv, its working directory, its whole environment, and its three file descriptors (stdin, stdout, stderr) by `SCM_RIGHTS` (`socket.send_fds`). The daemon answers with the child's pid, and at the end its exit status.

**Isolation per call.** The forked child, before anything of the runner runs:
- `chdir` to the client's directory;
- replaces `os.environ` with the client's;
- `dup2`s the client's three descriptors onto 0, 1 and 2;
- restores default signal handlers, sets `sys.argv`, calls `cli.main`.

Nothing is shared after the fork, so a call cannot leak into the next.

**Streaming and exit codes.** Nothing is streamed. The child writes to the client's own terminal through the passed descriptors, so `isatty`, colour, the live view and its raw keys (`d`, `p`) work as in-process. The daemon waits for the child and sends its status; the client exits with it. The client forwards SIGINT, SIGTERM, SIGHUP and SIGWINCH to the child's pid, since the child is not in the terminal's foreground group.

**Code and config changes.**
- Configs, cards and plot documents are read in the child, at every call. The daemon caches none, so none can be stale.
- Code is the risk. The daemon records a fingerprint at start: the checkout's `HEAD`, the path, size and mtime of every loaded module and schema file, and the stack's stamp. The client sends the same, computed cheaply. On any difference the daemon exits and the client runs the call itself, then a fresh daemon starts.
- The key holds the stack, so `bifrost` and a rebuild start another daemon.

**Concurrent calls.** Each is its own child process: as independent as two commands in two terminals today. The daemon's loop is single-threaded: accept, fork, reap. Locks stay where they are (`flock` on points, entries, caches).

**Without the daemon.** `HEIMDALL_DAEMON=never`, or any failure to connect, handshake or match the fingerprint: the command runs in-process, exactly as today. Never used by: a worker (`--worker`), a cluster job (`HEIMDALL_CLUSTER_JOB`), cron, an image, or the tests (`conftest` sets `never`).

**Safety.** The socket is mode 0600 in a 0700 folder, and the daemon checks the peer's uid. It runs only what the same user could run.

## What makes it hard

1. **Import-time state.** Anything a module computes from the environment or the working directory when it is imported is frozen in the zygote and wrong for the next call. The issues already name such state: `os.environ` mutated for a record's configs and eight root variables (I-75), stale module caches (I-138), `complete.NAMES` rewritten per call (I-139). Every module would need auditing, and a test that holds it. I-75 (a `WorkDir` value passed down) is a prerequisite, not a nicety.
2. **Fork safety.** Forking a process that has started threads is unsafe. numpy, matplotlib and YODA may start them, so the zygote can preload only the pure-Python runner, and the heavy imports stay in the child, unsaved. On macOS, fork without exec is discouraged outright.
3. **The fingerprint costs what it saves.** Stat-ing every module per call is a few milliseconds; skipping it is how old code runs.
4. **Two paths.** Every behaviour would exist with and without the daemon, and every bug report would start with "which?". The suite would have to run both ways.

## Is it a good idea?

**For it.**
- Shorter calls for the cheap, frequent commands (`runs`, `status`, `where`, completion).
- A place for warm caches later (parsed schema, the run registry).

**Against it.**
- **Staleness is the dangerous failure.** A planner one commit old can compute another identity, and then skip a point that should rerun or rerun a week of generation. The fingerprint prevents it only while it is complete and correct.
- **It restarts exactly when the code changes,** which in this repository is constantly. Developers and agents would get little from it; only a driver on a stable checkout would.
- **Several checkouts and worktrees** each get a daemon. Sessions on the lab PC already leave detached processes (workers, waiters); this adds idle ones holding memory.
- **It goes against the architecture's grain.** V1: the runner is small and standard-library only. V2: no in-process event loop, every tool a process. V134: one command line, the shell script only finds Python.
- **Debugging is worse:** a traceback from a forked child, `pdb` across passed descriptors, and "restart the daemon" as a new first answer.
- **User experience.** A first call slower than today (it starts the daemon). A process the user did not ask for and must know about when something is odd. An ssh session without `XDG_RUNTIME_DIR` behaves differently from a desktop one.

**How good or bad.** If a call's fixed cost is 300 ms and the daemon removes 250 ms, a driver saves a quarter of a second per command, and notices it only in completion. Against that: a new class of bug that silently affects what reruns. On the numbers likely here, the trade is poor.

## Cheaper first

Each removes part of the same cost with no second process:

1. **Lazy imports in `cli.py`**: a command imports what it uses. This is I-50's direction already ("only numpy, yoda, matplotlib and stats import lazily"). `-X importtime` says which imports to move.
2. **Skip `site`** for the runner's interpreter where the base allows (`-I`, or `-S` with an explicit path): no scan of the base's packages.
3. **Cache the parsed schema** in the forge, keyed by the files' mtimes: no TOML parse of the schema per call.
4. **Completion from a cache** of candidates, refreshed when `configs/` or `records/` change.

Revisit the daemon only if, after these, a trivial call still costs more than about 300 ms.

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q7.1 | The daemon is not built now; the measurement and "Cheaper first" become an issue? | Yes |
| Q7.2 | This design is kept as a decision note ("considered, not built, and why"), not as a plan? | Yes |

**Answered (2026-11-13).** **Q7.1: yes.** Not built now. The measurement and the four cheaper steps become an issue at the close. **Q7.2: yes.** At the close this design becomes one decision note among the architecture's: considered, not built, why, and when to look again.

**Assumptions.** Linux first; macOS never uses it. The tests never use it.
