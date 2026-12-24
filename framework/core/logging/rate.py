"""Rate and ETA (rank 3, round 62 P8b; design 31 · 04 § Rate, § ETA): each value with its `method`.

- **Rate**: the time-aware bias-corrected EMA (BEMA) of a count's rate, `α_t = 1 − (1 − α)^{Δt/Δ_0}` with
  `α = [runs] rate_alpha` and `Δ_0 = beat_max`, corrected by `1 − Π (1 − α_i)`: at regular beats it is the plain
  bias-corrected EMA, and a burst of beats inside one `Δ_0` weighs as one. Below `[runs] rate_min_samples` there is
  no rate.
- **A task's ETA**: what its count has left over its rate; unknown without a total or a rate.
- **The run's ETA**, tail-aware: `max(W_left / R, the slowest running task's ETA)`, `basis` `fleet` or `tail` by the
  term that won, `unknown` when the fleet's term is. Its method names the term, the foremen counted and pending, and
  the later stages not estimated.

`Rate` and `Eta` are 02's structs; P6c's `.state` takes them from here."""

from __future__ import annotations

import msgspec


class Rate(msgspec.Struct, frozen=True, kw_only=True):
    value: float | None                             # per second; None: no rate yet
    unit: str = "ev/s"
    method: str = ""


class Eta(msgspec.Struct, frozen=True, kw_only=True):
    seconds: float | None                           # None: unknown
    finish_ms: int | None = None
    method: str = ""
    basis: str = "unknown"                          # fleet | tail | none (no point left) | unknown


class Bema:
    """One count's rate: `add(t, x)` at each beat (`t` monotonic seconds, `x` the count so far), `rate()` its value.
    `alpha`: `[runs] rate_alpha`; `beat`: `beat_max`, the Δ_0 one regular beat is; `min_samples`:
    `[runs] rate_min_samples`."""

    def __init__(self, alpha: float = 0.1, beat: float = 5.0, min_samples: int = 3, unit: str = "ev/s"):
        if not 0 < alpha <= 1 or beat <= 0:
            raise ValueError(f"rate_alpha in (0, 1] and beat_max > 0, not {alpha}, {beat}")
        self.alpha, self.beat, self.min_samples, self.unit = alpha, beat, min_samples, unit
        self.m = 0.0
        self.keep = 1.0                              # Π (1 − α_i): what bias correction divides by, as 1 − it
        self.samples = 0
        self.last: tuple[float, float] | None = None

    def add(self, t: float, x: float) -> None:
        """A sample: the count `x` at monotonic `t`. The first only sets the origin; a sample no later than the last
        changes nothing. A count that went back is another's (a stage's next step): the rate starts again from it."""
        if self.last is not None and x < self.last[1] and t > self.last[0]:
            self.m, self.keep, self.samples, self.last = 0.0, 1.0, 0, None
        if self.last is None:
            self.last = (t, x)
            return
        dt = t - self.last[0]
        if dt <= 0:
            return
        r = (x - self.last[1]) / dt
        a = 1 - (1 - self.alpha) ** (dt / self.beat)
        self.m = a * r + (1 - a) * self.m
        self.keep *= 1 - a
        self.samples += 1
        self.last = (t, x)

    @property
    def value(self) -> float | None:
        if self.samples < self.min_samples or self.keep >= 1:
            return None
        return self.m / (1 - self.keep)

    def rate(self) -> Rate:
        method = f"BEMA α={self.alpha:.2f} over {self.beat:.1f} s beats, {self.samples} samples"
        if self.samples < self.min_samples:
            method += f" (no rate below {self.min_samples})"
        return Rate(value=self.value, unit=self.unit, method=method)


def summed(rates: list[Rate], *, what: str = "workers") -> Rate:
    """A foreman's rate from its computing workers', the fleet's from its foremen's (04): the sum of those known."""
    known = [r.value for r in rates if r.value is not None]
    unit = rates[0].unit if rates else "ev/s"
    if not known:
        return Rate(value=None, unit=unit, method=f"no rate yet from {len(rates)} {what}")
    return Rate(value=sum(known), unit=unit, method=f"sum of {len(known)} of {len(rates)} {what}")


# ── ETA ────────────────────────────────────────────────────────────────────────────────────────────────────

def duration(seconds: float) -> str:
    """`3h17m`, `2m05s`, `41s`."""
    s = int(round(seconds))
    if s >= 3600:
        return f"{s // 3600}h{s % 3600 // 60:02d}m"
    if s >= 60:
        return f"{s // 60}m{s % 60:02d}s"
    return f"{s}s"


def per_second(value: float, unit: str = "ev/s") -> str:
    """`14.4k ev/s`."""
    for scale, suffix in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if abs(value) >= scale:
            return f"{value / scale:.1f}{suffix} {unit}"
    return f"{value:.1f} {unit}"


def task_eta(done: float, total: float | None, rate: Rate, *, now_ms: int | None = None) -> Eta:
    """A task's η (04): its count left over its rate; nothing for wrap."""
    if not total:
        return Eta(seconds=None, method="no total")
    if rate.value is None or rate.value <= 0:
        return Eta(seconds=None, method="no rate" + (f" ({rate.method})" if rate.method else ""))
    seconds = max(total - done, 0) / rate.value
    return Eta(seconds=seconds, finish_ms=None if now_ms is None else now_ms + int(seconds * 1000), basis="fleet",
               method=f"{max(total - done, 0):g} left at {per_second(rate.value, rate.unit)}")


def run_eta(left: float, fleet: Rate, running: dict[str, Eta], *, foremen: int, pending: int = 0,
            later: tuple[str, ...] = (), now_ms: int | None = None, prepares: int = 0) -> Eta:
    """The run's tail-aware η (04): `max(left / R, max over running tasks' η)`. `left`: the points stage's work left
    (Σ e_j (1 − P_j)); `fleet`: R; `running`: each running task's η by name; `foremen`, `pending`: the foremen the
    rate came from and those still pending (not counted); `later`: the stages not yet estimated; `prepares`: those not made yet, which points wait for."""
    after = f"; {', '.join(later)} after" if later else ""
    counted = f"from {foremen} foremen" + (f", {pending} pending" if pending else "")
    waits = f"waits for {prepares} prepare{'s' * (prepares != 1)}; " if prepares else ""
    if left <= 0 and not any(eta.seconds is not None for eta in running.values()):
        return Eta(seconds=None, basis="none", method=f"no point left to run{after}")
    if left <= 0:
        drain = 0.0
    elif fleet.value is None or fleet.value <= 0:
        return Eta(seconds=None, basis="unknown", method=f"points ETA unknown: {waits}no fleet rate yet {counted}{after}")
    else:
        drain = left / fleet.value
    known = {name: eta.seconds for name, eta in running.items() if eta.seconds is not None}
    slowest = max(known, key=lambda n: (known[n], n)) if known else None
    if slowest is not None and known[slowest] > drain:
        seconds, basis, term = known[slowest], "tail", f"tail: slowest running {slowest}"
    else:
        seconds, basis, term = drain, "fleet", "fleet: work left over the fleet's rate"
    rate = f"fleet {per_second(fleet.value, fleet.unit)}" if fleet.value is not None else "fleet idle"
    return Eta(seconds=seconds, finish_ms=None if now_ms is None else now_ms + int(seconds * 1000), basis=basis,
               method=f"points ETA {duration(seconds)} ({term}); {rate} {counted}{after}")
