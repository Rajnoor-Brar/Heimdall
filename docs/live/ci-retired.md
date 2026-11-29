---
id: live-ci-retired
summary: The hand-started CI workflow and its Dockerfile are retired; heimdall image's Apptainer recipe stays.
affects: verify, images
issue: I-123
---

# The CI workflow and its Dockerfile retired (live)

## Now holds

- Heimdall has no CI workflow and no Dockerfile. A second machine checks the stack the way any machine does: `heimdall stack doctor`, then the fast tests, run by hand. A machine's image is still Apptainer's: `heimdall image build` from `recipes/platforms/container/heimdall.def`.

## No longer holds

- `.github/workflows/stack.yml`, started by hand, built the container on a clean Ubuntu and ran `heimdall doctor --quick` and the fast tests in it. It never ran. `recipes/platforms/container/Dockerfile` and its `.dockerignore` were its own.

## Decisions

- **V440** The CI workflow is retired with its Dockerfile, not run once: a core build takes hours of a hosted runner, nothing started it in a month, and it called `heimdall doctor`, gone since `stack doctor`.

## Stable pages need

- `verify` (`setup/verify.md:18`): the CI bullet out. Its `code:` line no longer names the workflow (changed with the deletion, which the docs test needs).
- `images` (`setup/images.md:9`): "the Dockerfile beside `heimdall.def` is only the CI workflow's" out.
