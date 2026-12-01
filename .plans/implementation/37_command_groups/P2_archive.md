# P2 `archive` and `reinstate`

Design: [design 18 P2](../../design_plans/18_command_groups/P2_archive.md).

**P2.1 `archive.py`** (rank 3: it reads `library`): `plan(work, A, with_logs)`, which gives the folders that go in, the ones cleared, their sizes and the archive's path; `pack(plan)`, which writes `.partial` with `MANIFEST.json` first, then renames it; `check(path, manifest)`, which reads every member back against its sha256; `clear(plan)`. Also `read_manifest(path)`, `safe_members(tar, A)`, and `unpack(path, work)`.

**P2.2 The commands** (`cli_house.cmd_archive`, `cmd_reinstate`; `u-lib archive A [--plan] [--with-logs] [--keep] [--yes]`, `u-lib reinstate FILE [--into WORKDIR] [--plan] [--yes]`). Each refused while a job of the work dir runs (`house_status.runs_here`). Each prints its plan, then asks for its word (`archive`, `reinstate`) unless `--yes`.

- Check: `tests/runner/test_archive.py`: archive, clear, reinstate into a second scratch work dir, all sha256s equal and links resolving; a truncated archive clears nothing; a crafted archive (`../x`, an absolute path, an outward link) is refused before anything is written; a non-empty target is refused.
