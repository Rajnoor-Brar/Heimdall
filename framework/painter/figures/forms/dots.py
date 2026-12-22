"""`dots`: every value of a row as a dot. Encoding: `row` (a slot each, in the order they come), `value`, `class`
(a marker per class); options `spread` ("swarm", the default: dots within a dot's width of each other stepped apart
across the slot; "jitter": a fixed pattern across it, the same each time), `summary` ("median": a tick, the default;
"box": the quartiles' box and the median; "none"). Horizontal: the rows down, the values across."""

from __future__ import annotations

from painter.figures.forms import Drawn, label, marks, number, ordered

WIDTH = 0.36                                         # half a slot's room
MARKERS = ("o", "s", "^", "D", "v", "P")
GOLDEN = 0.6180339887498949


def offsets(values: list[float], spread: str, near: float) -> list[float]:
    """Each value's offset across its slot: a swarm steps apart values nearer than `near`, alternating either side;
    jitter places the k-th at the golden ratio's fractional steps."""
    if spread == "jitter":
        return [((k * GOLDEN) % 1.0 - 0.5) * 2 * WIDTH for k in range(len(values))]
    order = sorted(range(len(values)), key=lambda k: values[k])
    out, run = [0.0] * len(values), []
    for k in order:
        run = [j for j in run if values[k] - values[j] < near]
        step = len(run)
        out[k] = min(WIDTH, (step + 1) // 2 * WIDTH / 4) * (1 if step % 2 else -1) if step else 0.0
        run.append(k)
    return out


def draw(ax, rows, encoding, look, scale=None) -> Drawn:
    import numpy as np
    from matplotlib.patches import Rectangle
    rk, vk, ck = encoding["row"], encoding["value"], encoding.get("class")
    names = list(dict.fromkeys(r.get(rk) for r in rows))
    classes = ordered([r.get(ck) for r in rows]) if ck else [None]
    have = [number(r.get(vk)) for r in rows if number(r.get(vk)) is not None]
    near = (max(have) - min(have)) / 60 if len(have) > 1 and max(have) > min(have) else 1.0
    ink, muted = look["colours"]["ink"], look["colours"]["muted"]
    artists, csv, counts, at, keys = [], [], {}, [], []
    for i, name in enumerate(names):
        mine = [r for r in rows if r.get(rk) == name and number(r.get(vk)) is not None]
        values = [number(r[vk]) for r in mine]
        counts[name] = len(values)
        for r, v, d in zip(mine, values, offsets(values, encoding.get("spread", "swarm"), near)):
            marker = MARKERS[classes.index(r.get(ck)) % len(MARKERS)] if ck else "o"
            artists.append(ax.scatter([v], [i + d], s=look["layout"]["marker"]["dot"] ** 2, marker=marker, color=look["colours"]["series"], linewidths=0))
            at.append((v, i + d, marks.of(r, encoding)))
            keys.append(name)
            csv.append({rk: name, vk: v, **({ck: r.get(ck)} if ck else {}), "offset": d})
        summary = encoding.get("summary", "median")
        if values and summary == "median":
            artists += ax.plot([float(np.median(values))] * 2, [i - WIDTH, i + WIDTH], color=ink, linewidth=look["layout"]["line_width"])
        elif values and summary == "box":
            q1, q2, q3 = np.percentile(values, (25, 50, 75))
            artists.append(ax.add_patch(Rectangle((q1, i - WIDTH / 2), q3 - q1, WIDTH, fill=False, edgecolor=muted,
                                                  linewidth=look["layout"]["line"]["rule"])))
            artists += ax.plot([q2, q2], [i - WIDTH / 2, i + WIDTH / 2], color=ink, linewidth=look["layout"]["line_width"])
    placed, went = marks.place(ax, [a for a in at if a[2]], look, [k for k, a in zip(keys, at) if a[2]])
    artists += placed
    ax.set_yticks(range(len(names)), [label(encoding, str(n)) for n in names])
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xlabel(label(encoding, vk))
    return Drawn(artists, went, (rk, vk, *((ck,) if ck else ()), "offset"), csv, None, None, [], {"counts": counts})
