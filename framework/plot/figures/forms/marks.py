"""The marks every view keeps (R42 § Rules every view keeps): the best point ★, the top `best_n` ringed, vetoed ×,
flagged ◆. A row's marks are its encoding's `marks` column (default "marks"): a word, words apart by spaces or commas,
or a list. On axes `place` draws them at (x, y); in text `glyphs` prefixes them."""

from __future__ import annotations

MARKS = ("best", "top", "vetoed", "flagged")
GLYPHS = {"best": "★", "top": "○", "vetoed": "×", "flagged": "◆"}


def of(row: dict, encoding: dict) -> tuple[str, ...]:
    """A row's marks, in MARKS' order."""
    value = row.get(encoding.get("marks", "marks"))
    if not value:
        return ()
    words = value if isinstance(value, (list, tuple, set)) else str(value).replace(",", " ").split()
    return tuple(m for m in MARKS if m in words)


def glyphs(marks: tuple[str, ...]) -> str:
    return "".join(GLYPHS[m] for m in marks)


def text(value: str, marks: tuple[str, ...]) -> str:
    """`value` with its marks' glyphs before it."""
    return f"{glyphs(marks)} {value}" if marks else value


#: Each mark's name in a legend.
NAMES = {"best": "the best point", "top": "a top point", "vetoed": "vetoed", "flagged": "flagged"}


def place(ax, at: list[tuple[float, float, tuple[str, ...]]], look: dict, keys: list | None = None,
          scale: float = 1.0) -> tuple[list, dict]:
    """Each (x, y, marks) marked on `ax`, `scale` times each mark's area: the artists (each labelled by NAMES), and
    {mark: the keys (`keys`, else the indices) it went to}."""
    ink, muted, surface = (look["colours"][k] for k in ("ink", "muted", "surface"))
    size, edge = look["layout"]["marker"], look["layout"]["line"]["edge"]     # a mark's width across, pt: its area squared
    style = {"best": dict(marker="*", s=size["best"] ** 2, color=surface, edgecolors=ink, linewidths=edge, zorder=6),
             "top": dict(marker="o", s=size["top_point"] ** 2, facecolors="none", edgecolors=ink, linewidths=edge, zorder=5),
             "vetoed": dict(marker="x", s=size["vetoed"] ** 2, color=muted, linewidths=look["layout"]["line"]["rule"], zorder=4),
             "flagged": dict(marker="D", s=size["flagged"] ** 2, facecolors="none", edgecolors=ink, linewidths=edge, zorder=5)}
    artists, went = [], {}
    keys = list(range(len(at))) if keys is None else keys
    for m in MARKS:
        here = [(x, y, k) for (x, y, ms), k in zip(at, keys) if m in ms]
        if here:
            artists.append(ax.scatter([h[0] for h in here], [h[1] for h in here], label=NAMES[m],
                                      **{**style[m], "s": style[m]["s"] * scale}))
            went[m] = [h[2] for h in here]
    return artists, went
