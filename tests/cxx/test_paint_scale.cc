// tests/cxx/test_paint_scale.cc — src/Apps/Paint/Transform.hh's symlog and logit (round 08 P3.3): each and its inverse
// round-trip, as matplotlib's transforms put them, and the ticks a transformed axis labels.
// requires: none

#include "Apps/Paint/Transform.hh"

#include <cmath>
#include <cstdio>

static int failures = 0;
#define CHECK(cond)                                                                   \
    do {                                                                              \
        if (!(cond)) {                                                                \
            std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);      \
            ++failures;                                                               \
        }                                                                             \
    } while (0)

static bool near(double a, double b, double tolerance = 1e-12) {
    return std::fabs(a - b) <= tolerance * std::max(1.0, std::fabs(b));
}

int main() {
    for (double v = -1e6; v <= 1e6; v += v == 0 ? 1e-3 : std::fabs(v) * 0.37 + 0.01)
        CHECK(near(Paint::symexp(Paint::symlog(v, 1.0), 1.0), v));
    for (double v : {-5.0, -1.0, -0.5, 0.0, 0.25, 1.0, 3.0, 1e3})
        CHECK(near(Paint::symexp(Paint::symlog(v, 2.5), 2.5), v));
    CHECK(near(Paint::symlog(1.0, 1.0), 1 / 0.9));                       // the edge of the linear region, continuous
    CHECK(near(Paint::symlog(10.0, 1.0), 1 / 0.9 + 1));                  // a decade beyond it is one unit on
    CHECK(near(Paint::symlog(-100.0, 1.0), -(1 / 0.9 + 2)));
    for (double v = 1e-6; v < 1 - 1e-6; v = v < 0.5 ? v * 1.7 : 1 - (1 - v) / 1.7)
        CHECK(near(Paint::expit(Paint::logit(v)), v, 1e-9));
    CHECK(near(Paint::logit(0.5), 0.0) && near(Paint::logit(0.9), std::log10(9.0)));

    const Paint::Scale symlog{"symlog", 1.0}, logit{"logit", 1.0};
    const Paint::Ticks s = Paint::ticksOf(symlog, -50.0, 2000.0);
    CHECK((s.major == std::vector<double>{-10, -1, 0, 1, 10, 100, 1000}));
    CHECK(!s.minor.empty() && s.minor.front() == -50.0 && s.minor.back() == 2000.0);
    CHECK(Paint::tickLabel(symlog, -10) == "#minus10^{1}" && Paint::tickLabel(symlog, 0) == "0");
    const Paint::Ticks l = Paint::ticksOf(logit, 0.005, 0.995);
    CHECK((l.major == std::vector<double>{0.01, 0.1, 0.5, 0.9, 0.99}));
    CHECK(Paint::tickLabel(logit, 0.99) == "0.99");

    Paint::Series one;
    one.lo = {0}, one.hi = {1}, one.y = {100}, one.err = {10};
    const Paint::Series t = Paint::scaled(one, Paint::Scale{}, symlog);
    CHECK(near(t.y[0], Paint::symlog(100, 1)) && near(t.err[0], t.y[0] - Paint::symlog(90, 1)) &&
          near(t.errUp[0], Paint::symlog(110, 1) - t.y[0]));
    one.y = {1.5};
    CHECK(std::isnan(Paint::scaled(one, Paint::Scale{}, logit).y[0]));     // outside (0, 1): void

    if (failures) std::fprintf(stderr, "%d failed\n", failures);
    return failures ? 1 : 0;
}
