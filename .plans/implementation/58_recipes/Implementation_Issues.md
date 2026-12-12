# Round 58 · Implementation issues

Each finding left open: its output, and what it blocks.

- **`test_docs::test_every_tool_folder_has_its_page` fails at HEAD, before this round:** `AssertionError: no page in
  stable/tools/: ['rt2yd']`. The tool folder came with `98889dcd` (round 51 P4.2) without its page. Outside this round's
  scope (round 51's); it blocks nothing here. Every later `test_docs` run counts it as this one known failure.
