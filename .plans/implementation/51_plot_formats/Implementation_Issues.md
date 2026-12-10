# Implementation issues · round 51

Each finding left open: its output, what it blocks.

## I1 · `test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps` fails before the round (found at P1.2)
Fails alike at `b07beab` (a worktree, its own `framework/` imported) and after P1.2: `At index 5 diff: '-' != '--'` (the sixth curve's dash, when the palette wraps). Not this round's: blocks nothing here.

## I2 · HEPData answers Python's urllib with 403 (found at P3.4)
`fetch_hepdata`'s first real call: `urllib.error.HTTPError: HTTP Error 403: Forbidden` on `https://www.hepdata.net/record/ins1116258?format=yaml`, where curl gets 200 (the same URL, redirected to `/download/submission/62400/1/yaml`). Likely urllib's default User-Agent. Blocks `heimdall utils hepdata` in use, and `heimdall utils setup` fetching a HEPData entry of datasets.toml. Not worked around: sending a User-Agent of Heimdall's own is the developer's call (the session's probe of one was refused).

## I3 · A record's objects are named by the record, HEPData's export by the analysis (found at P3.4)
R4 names them `/REF/<record>/…`; HEPData's YODA export of the same record names them `/REF/ZEUS_2012_I1116258/…`. Drawing works either way (a `hepdata:` value reads its record's names). Open: whether a record whose metadata names a Rivet analysis should name its objects so, matching Rivet's own reference files.

## I4 · A new tool needs a stable page, and stable docs change only at a crystallise (found at P4.2)
`test_every_tool_folder_has_its_page` fails: `no page in stable/tools/: ['rt2yd']`. docs/rules/work.md: live docs are `live-<slug>`; AGENTS.md: never edit stable docs unless ordered. The tool is described in `docs/live/formats.md` meanwhile. Blocks the fast suite's green; the developer's call: write `docs/stable/tools/rt2yd.md` now, or let the gate accept a live doc naming the tool.
