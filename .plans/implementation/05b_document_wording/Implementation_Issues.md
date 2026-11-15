# Implementation issues

Each finding left open: its output and what it blocks.
- **2026-11-15 · 5.4 · `heimdall rank`'s marginal table passes 80 characters whatever its headers.** Its effect cells carry the robustness mark (`×0.23 (n = 2: not robust)`, 25 characters), so the fixture's line is 120 wide with the short headers (and was over 80 before, with `× vs strata`). R3's 80 is met by the leaderboard; SHORT shortens the marginal's long forms too, but no header choice brings it under 80. Blocks nothing; a terminal layout (the mark as a footnote, or wrapped) would.
