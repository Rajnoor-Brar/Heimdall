#pragma once
// src/Apps/Paint/Transform.hh — what makes a page readable, as pure functions over bins.
//
// The rules are v1's (plot/transform.py, itself a port of the legacy ydmrg), written again here:
//   * void   — a bin that is zero in every curve (void_empty), or that fewer than min_entries raw
//              entries went into in any curve, is blanked in ALL curves. It is decided across the
//              page, never per curve, or the curves would disagree about which bins exist.
//   * align  — reference data is trimmed to its longest run of bins whose edges are all MC edges,
//              or dropped (never rebinned past the end).
//   * range  — x is clipped to the bins that carry content, in curves and data, widened by
//              range_pad whole bins. Order: void, then align, then range (L18).
//   * gutter — y_gutter = g puts the top of the y axis at (1 + g) × the largest drawn value; x_gutter = g
//              widens x by g of its span (0: no headroom, V55). "default" sets nothing: the range is ROOT's own choice.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <limits>
#include <optional>
#include <string>
#include <vector>

namespace Paint {

    struct Series {
        std::string label;
        std::vector<double> lo, hi, y, err, raw;   // raw: per-bin entry counts when known
        std::vector<double> errUp;                 // its errors above, when they differ (a transformed axis); empty: err
        std::vector<double> bandLo, bandHi;        // V69: the envelope of a band curve's members; empty: none
        bool data = false;
        size_t size() const { return y.size(); }
    };

    inline bool close(double a, double b) { return std::fabs(a - b) <= 1e-9 * std::max({1.0, std::fabs(a), std::fabs(b)}); }

    inline bool sameBinning(const Series& a, const Series& b) {
        if (a.size() != b.size()) return false;
        for (size_t i = 0; i < a.size(); ++i)
            if (!close(a.lo[i], b.lo[i]) || !close(a.hi[i], b.hi[i])) return false;
        return true;
    }

    // The void mask of a page's curves; empty when the curves do not share one binning.
    inline std::vector<bool> voidMask(const std::vector<Series>& curves, bool voidEmpty, int minEntries) {
        if (curves.empty() || (!voidEmpty && minEntries <= 0)) return {};
        for (const auto& c : curves)
            if (!sameBinning(c, curves.front())) return {};
        const size_t n = curves.front().size();
        std::vector<bool> mask(n, false);
        for (size_t i = 0; i < n; ++i) {
            bool zeroEverywhere = voidEmpty;
            bool sparse = false;
            for (const auto& c : curves) {
                if (!(c.y[i] == 0.0)) zeroEverywhere = false;
                if (minEntries > 0 && c.raw.size() == n && c.raw[i] < minEntries) sparse = true;
            }
            mask[i] = zeroEverywhere || sparse;
        }
        return mask;
    }

    inline void applyVoid(std::vector<Series>& curves, const std::vector<bool>& mask) {
        for (auto& c : curves)
            if (c.size() == mask.size())
                for (size_t i = 0; i < mask.size(); ++i)
                    if (mask[i]) c.y[i] = std::numeric_limits<double>::quiet_NaN(), c.err[i] = 0.0;
    }

    // V68: scale to unit area, Σ y·Δx over the finite bins (the bins drawn); nothing to scale is left as is.
    inline void normalise(Series& s) {
        double area = 0;
        for (size_t i = 0; i < s.size(); ++i)
            if (std::isfinite(s.y[i])) area += s.y[i] * (s.hi[i] - s.lo[i]);
        if (!(area > 0) || !std::isfinite(area)) return;
        for (size_t i = 0; i < s.size(); ++i) s.y[i] /= area, s.err[i] /= area;
    }

    // V69: the min–max envelope, per bin, of a curve and its band's members (a bin not finite in any is
    // not finite in the band). false: a member's binning differs, and there is no band.
    inline bool envelope(Series& central, const std::vector<Series>& members) {
        for (const Series& m : members)
            if (!sameBinning(central, m)) return false;
        central.bandLo = central.y, central.bandHi = central.y;
        for (const Series& m : members)
            for (size_t i = 0; i < central.size(); ++i) {
                if (!std::isfinite(m.y[i]) || !std::isfinite(central.bandLo[i])) {
                    central.bandLo[i] = central.bandHi[i] = std::numeric_limits<double>::quiet_NaN();
                    continue;
                }
                central.bandLo[i] = std::min(central.bandLo[i], m.y[i]);
                central.bandHi[i] = std::max(central.bandHi[i], m.y[i]);
            }
        return true;
    }

    // Trim data to its longest run of consecutive bins whose edges are MC edges. false = drop it.
    inline bool alignTo(Series& data, const Series& mc) {
        std::vector<double> edges(mc.lo);
        if (!mc.hi.empty()) edges.push_back(mc.hi.back());
        auto isEdge = [&](double x) {
            return std::any_of(edges.begin(), edges.end(), [&](double e) { return close(e, x); });
        };
        size_t bestStart = 0, bestLength = 0, start = 0, length = 0;
        for (size_t j = 0; j < data.size(); ++j) {
            const bool ok = isEdge(data.lo[j]) && isEdge(data.hi[j]);
            const bool continues = ok && length > 0 && close(data.lo[j], data.hi[j - 1]);
            if (ok && (length == 0 || continues)) {
                if (length == 0) start = j;
                ++length;
            } else if (ok) {
                start = j, length = 1;
            } else {
                length = 0;
            }
            if (length > bestLength) bestStart = start, bestLength = length;
        }
        if (bestLength == 0) return false;
        auto cut = [&](std::vector<double>& v) {
            if (v.size() == data.size())
                v = std::vector<double>(v.begin() + bestStart, v.begin() + bestStart + bestLength);
        };
        const size_t n = data.size();
        cut(data.lo), cut(data.hi), cut(data.err);
        if (data.raw.size() == n) cut(data.raw);
        data.y = std::vector<double>(data.y.begin() + bestStart, data.y.begin() + bestStart + bestLength);
        return true;
    }

    struct Range {
        double lo, hi;
    };

    // The x span of the filled bins over every series, padded by whole bins of each series.
    inline Range autoRange(const std::vector<const Series*>& all, int pad) {
        Range out{std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity()};
        for (const Series* s : all) {
            std::vector<size_t> filled;
            for (size_t i = 0; i < s->size(); ++i)
                if (std::isfinite(s->y[i]) && s->y[i] != 0.0) filled.push_back(i);
            if (filled.empty()) continue;
            const size_t first = filled.front() >= static_cast<size_t>(pad) ? filled.front() - pad : 0;
            const size_t last = std::min(filled.back() + pad, s->size() - 1);
            out.lo = std::min(out.lo, s->lo[first]);
            out.hi = std::max(out.hi, s->hi[last]);
        }
        return out;
    }

    inline Range fullRange(const std::vector<const Series*>& all) {
        Range out{std::numeric_limits<double>::infinity(), -std::numeric_limits<double>::infinity()};
        for (const Series* s : all)
            if (s->size()) out.lo = std::min(out.lo, s->lo.front()), out.hi = std::max(out.hi, s->hi.back());
        return out;
    }

    // x_gutter = g widens x symmetrically: the span becomes (1 + g) × itself, in decades on a log
    // axis. None ("default") keeps the range the bins give, as ROOT draws a histogram.
    inline Range xWithGutter(Range x, std::optional<double> gutter, bool logx) {
        if (!gutter) return x;
        if (logx && x.lo > 0) {
            const double l = std::log10(x.lo), h = std::log10(x.hi), extra = (h - l) * *gutter / 2;
            return {std::pow(10, l - extra), std::pow(10, h + extra)};
        }
        const double extra = (x.hi - x.lo) * *gutter / 2;
        return {x.lo - extra, x.hi + extra};
    }

    struct YRange {
        double lo, hi, largest;
        bool tool = false;                 // ROOT's own choice (no gutter): another backend may choose its own
    };

    // ROOT's choice for a histogram drawn alone (THistPainter::PaintInit, HIST, gStyle's 5% top margin),
    // taken over every value on the page: what "let the tool decide" means for Paint.
    inline YRange rootRange(double smallest, double largest, bool logy) {
        constexpr double margin = 0.05;
        double lo = smallest, hi = largest;
        if (logy) {
            if (lo <= 0) lo = hi >= 1 ? std::max(0.005, hi * 1e-10) : 0.001 * hi;
            if (hi <= 0) return {0.01, 10.0, largest, true};
            if (lo >= hi) lo = 0.001 * hi;
            return {lo * 0.5, hi * 2 * (0.9 / 0.95), largest, true};
        }
        if (lo >= hi) {
            if (lo > 0) lo = 0, hi *= 2;
            else if (lo < 0) hi = 0, lo *= 2;
            else lo = 0, hi = 1;
        }
        const double below = margin * (hi - lo);
        lo = (lo >= 0 && lo - below <= 0) ? 0.0 : lo - below;
        hi += margin * (hi - lo);
        return {lo, hi, largest, true};
    }

    // y: 0 (or the smallest value) to (1 + y_gutter) × the largest drawn value, within the x range. On a
    // log axis the gutter is the same fraction of the decades shown. No gutter: ROOT's own choice.
    inline YRange yRange(const std::vector<const Series*>& all, Range x, std::optional<double> gutter, bool logy) {
        double largest = -std::numeric_limits<double>::infinity(), smallest = std::numeric_limits<double>::infinity();
        double smallestPositive = std::numeric_limits<double>::infinity();
        for (const Series* s : all)
            for (size_t i = 0; i < s->size(); ++i) {
                if (!std::isfinite(s->y[i]) || s->hi[i] <= x.lo || s->lo[i] >= x.hi) continue;
                largest = std::max(largest, s->y[i]);
                smallest = std::min(smallest, s->y[i]);
                if (s->y[i] > 0) smallestPositive = std::min(smallestPositive, s->y[i]);
            }
        if (!std::isfinite(largest)) return {0.0, 1.0, 0.0, !gutter};
        if (!gutter) return rootRange(smallest, largest, logy);
        const double g = 1.0 + *gutter;
        if (logy) {
            const double low = std::isfinite(smallestPositive) ? smallestPositive / 2 : largest / 1e3;
            const double decades = std::log10(largest) - std::log10(low);
            return {low, largest * std::pow(10, decades * *gutter), largest};
        }
        const double low = smallest >= 0 ? 0.0 : smallest * g;
        return {low, largest > 0 ? largest * g : 1.0, largest};
    }

    // A density rebinned onto [lo, hi) from the bins it covers (bin-width weighted, errors in
    // quadrature). NaN when a covered bin is void or the span is not covered exactly.
    inline std::pair<double, double> rebinned(const Series& s, double lo, double hi) {
        double sum = 0, var = 0, covered = 0;
        for (size_t i = 0; i < s.size(); ++i) {
            if (s.lo[i] < lo - 1e-9 * std::fabs(lo) - 1e-12 || s.hi[i] > hi + 1e-9 * std::fabs(hi) + 1e-12) continue;
            if (!std::isfinite(s.y[i])) return {std::numeric_limits<double>::quiet_NaN(), 0};
            const double w = s.hi[i] - s.lo[i];
            sum += s.y[i] * w, var += std::pow(s.err[i] * w, 2), covered += w;
        }
        if (!close(covered, hi - lo)) return {std::numeric_limits<double>::quiet_NaN(), 0};
        return {sum / covered, std::sqrt(var) / covered};
    }

    // A curve on one reference bin [lo, hi) for the ratio pad (round 08): the mean of the bins it covers, each weighted by
    // the inverse of its relative variance (err/y)² (mkhtml's rule, each bin once; a bin without an error, or at
    // zero, weighs 1), and that mean's error, sqrt(Σ (w·err)²) / Σ w. `values`, when given, are averaged with the
    // same weights in place of y (a band's ends). NaN when a covered bin is void or the span is not covered exactly;
    // one bin on one bin is that bin. The plot backend mpl computes the same (backend.on_bins).
    inline std::pair<double, double> weighted(const Series& s, double lo, double hi, const std::vector<double>* values = nullptr) {
        double sum = 0, var = 0, weights = 0, covered = 0;
        for (size_t i = 0; i < s.size(); ++i) {
            if (s.lo[i] < lo - 1e-9 * std::fabs(lo) - 1e-12 || s.hi[i] > hi + 1e-9 * std::fabs(hi) + 1e-12) continue;
            const double v = values ? (*values)[i] : s.y[i];
            if (!std::isfinite(s.y[i]) || !std::isfinite(v)) return {std::numeric_limits<double>::quiet_NaN(), 0};
            const double relative = s.y[i] != 0 ? std::pow(s.err[i] / s.y[i], 2) : 0.0;
            const double w = relative > 0 ? 1.0 / relative : 1.0;
            sum += w * v, var += std::pow(w * s.err[i], 2), weights += w, covered += s.hi[i] - s.lo[i];
        }
        if (!close(covered, hi - lo)) return {std::numeric_limits<double>::quiet_NaN(), 0};
        return {sum / weights, std::sqrt(var) / weights};
    }

    // legend.position = "auto" (round 08): rivet-mkhtml's rule (YODA's plotting.utils.legendDefaults) over the reference
    // (the data, or the first curve) on the drawn axes, as one of nine places: top-, middle-, bottom- × left, center,
    // right ("center" alone in the middle). One point: top-right, or bottom-right above the y axis's middle; two:
    // bottom-right when one is above the middle, else top-left when the last is, else top-right. More: the x axis in
    // thirds, each third's points' mean ± standard deviation against the y axis in thirds marks which of the 3 × 3
    // patches are empty, smoothed by [0.5, 1, 0.5] along rows and columns; the emptiest, the first in reading order.
    // A void bin is left out (mkhtml would carry its NaN).
    inline std::string autoLegend(const Series& ref, Range x, Range y, bool logx, bool logy) {
        static const char* names[9] = {"top-left", "top-center", "top-right", "middle-left", "center", "middle-right",
                                       "bottom-left", "bottom-center", "bottom-right"};
        auto split = [](double lo, double hi, int n, bool log, int idx) {
            const double l = log ? std::log10(lo) : lo, h = log ? std::log10(hi) : hi;
            const double d = ((n - 1 - idx) * l + (1 + idx) * h) / n;
            return log ? std::pow(10.0, d) : d;
        };
        std::vector<double> xs, ys;
        for (size_t i = 0; i < ref.size(); ++i)
            if (std::isfinite(ref.y[i])) xs.push_back(0.5 * (ref.lo[i] + ref.hi[i])), ys.push_back(ref.y[i]);
        const double ymid = split(y.lo, y.hi, 2, logy, 0);
        if (ys.empty()) return "top-right";
        if (ys.size() == 1) return ys[0] > ymid ? "bottom-right" : "top-right";
        if (ys.size() == 2) {
            if ((ys[0] > ymid) + (ys[1] > ymid) == 1) return "bottom-right";
            return ys[1] > ymid ? "top-left" : "top-right";
        }
        const double xlo = split(x.lo, x.hi, 3, logx, 0), xhi = split(x.lo, x.hi, 3, logx, 1);
        std::array<std::vector<double>, 3> seg;
        for (size_t i = 0; i < ys.size(); ++i) {
            if (xs[i] < xlo) seg[0].push_back(ys[i]);
            else if (xlo < xs[i] && xs[i] < xhi) seg[1].push_back(ys[i]);
            else if (xhi < xs[i]) seg[2].push_back(ys[i]);
        }
        if (seg[0].empty()) seg[0].push_back(ys.front());
        if (seg[1].empty()) {
            const double xmid = split(x.lo, x.hi, 2, logx, 0);
            size_t best = 0;
            for (size_t i = 1; i < xs.size(); ++i)
                if (std::fabs(xs[i] - xmid) < std::fabs(xs[best] - xmid)) best = i;
            seg[1].push_back(ys[best]);
        }
        if (seg[2].empty()) seg[2].push_back(ys.back());
        const double ylo = split(y.lo, y.hi, 3, logy, 0), yhi = split(y.lo, y.hi, 3, logy, 1);
        double free[3][3];
        for (int c = 0; c < 3; ++c) {
            double mean = 0, var = 0;
            for (double v : seg[c]) mean += v;
            mean /= double(seg[c].size());
            for (double v : seg[c]) var += (v - mean) * (v - mean);
            const double sd = std::sqrt(var / double(seg[c].size()));
            free[0][c] = mean + sd < yhi;
            free[1][c] = mean + sd < ylo || yhi < mean - sd;
            free[2][c] = ylo < mean - sd;
        }
        auto at = [&](int r, int c) { return r < 0 || r > 2 || c < 0 || c > 2 ? 0.0 : free[r][c]; };
        int loc = 0;
        double most = -1;
        for (int r = 0; r < 3; ++r)
            for (int c = 0; c < 3; ++c) {
                const double v = 0.5 * at(r - 1, c) + at(r, c) + 0.5 * at(r + 1, c) + 0.5 * at(r, c - 1) + at(r, c) + 0.5 * at(r, c + 1);
                if (v > most) most = v, loc = 3 * r + c;
            }
        return names[loc];
    }

    // A curve over the reference on the reference's bins, as the ratio pad draws it: each bin `weighted` / the
    // reference's, its error the weighted error / |the reference's|; NaN where either is void or the reference is 0.
    // A band curve's envelope is laid on the bins with the curve's own weights (V69). `Paint.exe --dump-ratio`.
    inline Series ratioOf(const Series& curve, const Series& reference) {
        Series ratio = reference;
        ratio.bandLo.clear(), ratio.bandHi.clear();     // the reference's band is not this curve's
        for (size_t i = 0; i < reference.size(); ++i) {
            const auto [value, error] = weighted(curve, reference.lo[i], reference.hi[i]);
            const bool ok = std::isfinite(value) && std::isfinite(reference.y[i]) && reference.y[i] != 0.0;
            ratio.y[i] = ok ? value / reference.y[i] : std::numeric_limits<double>::quiet_NaN();
            ratio.err[i] = ok ? error / std::fabs(reference.y[i]) : 0.0;
        }
        if (!curve.bandLo.empty()) {                    // the band over the reference too (V69)
            ratio.bandLo.assign(reference.size(), std::numeric_limits<double>::quiet_NaN());
            ratio.bandHi = ratio.bandLo;
            for (size_t i = 0; i < reference.size(); ++i) {
                if (!std::isfinite(reference.y[i]) || reference.y[i] == 0.0) continue;
                ratio.bandLo[i] = weighted(curve, reference.lo[i], reference.hi[i], &curve.bandLo).first / reference.y[i];
                ratio.bandHi[i] = weighted(curve, reference.lo[i], reference.hi[i], &curve.bandHi).first / reference.y[i];
                if (ratio.bandLo[i] > ratio.bandHi[i]) std::swap(ratio.bandLo[i], ratio.bandHi[i]);
            }
        }
        return ratio;
    }

    // V160: a curve's numbers as it is drawn (after void, align, normalise), over the page's x span (auto-range
    // and gutters; x_range and y_range only show, and narrow nothing here): its area
    // (Σ y·Δx over its finite bins inside the range) and that area's error; against a reference (the data, or
    // the page's first curve), on the reference's bins inside the range where the curve covers them exactly
    // (rebinned), the reference's area, the curve's area on those bins (V175), Σ |y − y_ref|·Δx, and
    // χ² = Σ (y − y_ref)² / (σ² + σ_ref²) over the bins with a nonzero error, ndf their number. V175: the ratio
    // pad's area about its line at one, Σ |y/y_ref − 1|·Δx over those bins with y_ref ≠ 0, the ratio's own
    // Σ y/y_ref·Δx, and their width Σ Δx, Δx in log10 x on a log-x page (as the pad draws it). `measured` is those
    // compared bins themselves, in x order: (lo, hi, curve y, curve err, reference y, reference err), the curve
    // rebinned onto the reference's edges, so a later statistic works on exactly what these sums did.
    struct Statistics {
        size_t bins = 0;
        double area = 0, areaErr = 0, refArea = 0, cmpArea = 0, absArea = 0, chi2 = 0;
        double ratioArea = 0, ratioSum = 0, ratioWidth = 0;
        size_t ndf = 0, compared = 0;
        std::vector<std::array<double, 6>> measured;
    };

    inline bool inside(double lo, double hi, double from, double to) {
        const double eps = 1e-9 * std::max({1.0, std::fabs(from), std::fabs(to)});
        return lo >= from - eps && hi <= to + eps;
    }

    inline Statistics statistics(const Series& s, const Series& ref, double from, double to, bool logx = false) {
        Statistics out;
        double var = 0;
        for (size_t i = 0; i < s.size(); ++i) {
            if (!std::isfinite(s.y[i]) || !inside(s.lo[i], s.hi[i], from, to)) continue;
            const double w = s.hi[i] - s.lo[i];
            out.area += s.y[i] * w, var += std::pow(s.err[i] * w, 2), ++out.bins;
        }
        out.areaErr = std::sqrt(var);
        for (size_t j = 0; j < ref.size(); ++j) {
            if (!std::isfinite(ref.y[j]) || !inside(ref.lo[j], ref.hi[j], from, to)) continue;
            const auto [value, error] = rebinned(s, ref.lo[j], ref.hi[j]);
            if (!std::isfinite(value)) continue;
            const double w = ref.hi[j] - ref.lo[j], d = value - ref.y[j];
            out.refArea += ref.y[j] * w, out.cmpArea += value * w, out.absArea += std::fabs(d) * w, ++out.compared;
            out.measured.push_back({ref.lo[j], ref.hi[j], value, error, ref.y[j], ref.err[j]});
            const double drawn = logx ? (ref.lo[j] > 0 ? std::log10(ref.hi[j] / ref.lo[j]) : 0.0) : w;
            if (ref.y[j] != 0 && drawn > 0) {
                const double r = value / ref.y[j];
                out.ratioArea += std::fabs(r - 1) * drawn, out.ratioSum += r * drawn, out.ratioWidth += drawn;
            }
            const double sigma2 = error * error + ref.err[j] * ref.err[j];
            if (sigma2 > 0) out.chi2 += d * d / sigma2, ++out.ndf;
        }
        return out;
    }

    // ── axes.<axis>.scale's symlog and logit (round 08 P3.3) ───────────────────────────────────────────
    //
    // Paint draws a symlog or logit axis in its transformed coordinates, as matplotlib's own transforms put them: base
    // 10; symlog linear within ±t (axes.symlog_linear) at linscale 1, logarithmic beyond; logit log10(v / (1 − v)).
    // Linear and log stay ROOT's own axes.

    inline double symlog(double v, double t) {
        constexpr double c = 1 / (1 - 0.1);                   // matplotlib's linscale 1, over base 10
        const double a = std::fabs(v);
        return a <= t ? v * c : std::copysign(t * (c + std::log10(a / t)), v);
    }
    inline double symexp(double u, double t) {
        constexpr double c = 1 / (1 - 0.1);
        const double a = std::fabs(u);
        return a <= t * c ? u / c : std::copysign(t * std::pow(10.0, a / t - c), u);
    }
    inline double logit(double v) { return std::log10(v / (1 - v)); }
    inline double expit(double u) { return 1 / (1 + std::pow(10.0, -u)); }

    // One axis's scale: linear, log, symlog (with its linear half-width) or logit.
    struct Scale {
        std::string kind = "linear";
        double linear = 1;
        bool transformed() const { return kind == "symlog" || kind == "logit"; }
        double to(double v) const {
            if (kind == "symlog") return symlog(v, linear);
            if (kind == "logit") return logit(std::clamp(v, 1e-15, 1 - 1e-15));   // past (0, 1): the frame's edge
            return v;
        }
        double from(double u) const { return kind == "symlog" ? symexp(u, linear) : kind == "logit" ? expit(u) : u; }
        bool holds(double v) const { return kind != "logit" || (v > 0 && v < 1); }
    };

    // A series in transformed coordinates: x its edges, y its values and band; each error the distance each way
    // (err below, errUp above). A logit value outside (0, 1) is void.
    inline Series scaled(Series s, const Scale& x, const Scale& y) {
        if (x.transformed()) {
            for (double& v : s.lo) v = x.to(v);
            for (double& v : s.hi) v = x.to(v);
        }
        if (!y.transformed()) return s;
        s.errUp.assign(s.size(), 0.0);
        for (size_t i = 0; i < s.size(); ++i) {
            const double v = s.y[i], e = std::isfinite(s.err[i]) ? s.err[i] : 0.0;
            if (!std::isfinite(v) || !y.holds(v)) {
                s.y[i] = std::numeric_limits<double>::quiet_NaN();
                continue;
            }
            const double at = y.to(v);
            s.y[i] = at, s.err[i] = at - y.to(v - e), s.errUp[i] = y.to(v + e) - at;
            if (!s.bandLo.empty()) s.bandLo[i] = y.to(s.bandLo[i]), s.bandHi[i] = y.to(s.bandHi[i]);
        }
        return s;
    }

    // The labelled values of a transformed axis within [lo, hi], and its minor ones: symlog 0 and ±10^k from the
    // linear region out (every few decades over many), minor 2 to 9 × 10^k beyond it; logit 10^-k, 1/2 and 1 − 10^-k.
    struct Ticks {
        std::vector<double> major, minor;
    };
    inline Ticks ticksOf(const Scale& s, double lo, double hi) {
        Ticks out;
        auto inside = [&](double v) { return v >= lo - 1e-12 * std::fabs(v) && v <= hi + 1e-12 * std::fabs(v); };
        if (s.kind == "logit") {
            for (int k = 15; k >= 1; --k)
                if (const double v = std::pow(10.0, -k); inside(v)) out.major.push_back(v);
            if (inside(0.5)) out.major.push_back(0.5);
            for (int k = 1; k <= 15; ++k)
                if (const double v = 1 - std::pow(10.0, -k); inside(v)) out.major.push_back(v);
            return out;
        }
        if (s.kind != "symlog") return out;
        const int first = static_cast<int>(std::ceil(std::log10(s.linear) - 1e-9));
        const double reach = std::max(std::fabs(lo), std::fabs(hi));
        const int last = reach > 0 ? static_cast<int>(std::floor(std::log10(reach) + 1e-9)) : first;
        const int step = std::max(1, (last - first + 1 + 5) / 6);       // at most about six decades each way
        if (inside(0.0)) out.major.push_back(0.0);
        for (int k = first; k <= last; ++k)
            for (double sign : {-1.0, 1.0}) {
                const double v = sign * std::pow(10.0, k);
                if (!inside(v)) continue;
                ((k - first) % step == 0 ? out.major : out.minor).push_back(v);
                if (step == 1)
                    for (int m = 2; m <= 9; ++m)
                        if (inside(sign * m * std::pow(10.0, k))) out.minor.push_back(sign * m * std::pow(10.0, k));
            }
        std::sort(out.major.begin(), out.major.end()), std::sort(out.minor.begin(), out.minor.end());
        return out;
    }

    // A tick's label, in ROOT's TLatex: symlog "0" and "#minus10^{k}"; logit as the number, shortest.
    inline std::string tickLabel(const Scale& s, double v) {
        if (s.kind == "symlog") {
            if (v == 0) return "0";
            const int k = static_cast<int>(std::lround(std::log10(std::fabs(v))));
            return std::string(v < 0 ? "#minus" : "") + "10^{" + std::to_string(k) + "}";
        }
        char text[32];
        std::snprintf(text, sizeof text, "%.15g", v);
        return text;
    }

    // A logit axis's range within (0, 1): an end at or past 0 or 1 moves to half the way from the series' nearest value
    // (values for y, bin edges for x) to it, so the drawn bins and points are on the axis.
    inline Range insideLogit(Range r, const std::vector<const Series*>& all, bool y) {
        double least = 1, most = 0;
        for (const Series* s : all)
            for (size_t i = 0; i < s->size(); ++i)
                for (double v : y ? std::vector<double>{s->y[i]} : std::vector<double>{s->lo[i], s->hi[i]})
                    if (std::isfinite(v) && v > 0 && v < 1) least = std::min(least, v), most = std::max(most, v);
        if (least > most) least = 0.01, most = 0.99;
        if (!(r.lo > 0)) r.lo = 0.5 * least;
        if (!(r.hi < 1)) r.hi = 1 - 0.5 * (1 - most);
        return r;
    }

}  // namespace Paint
