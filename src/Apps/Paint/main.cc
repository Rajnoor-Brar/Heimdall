// src/Apps/Paint/main.cc — the ROOT plotting app (doc:paint).
// requires: root toml pkg:libpng
//
//     Paint.exe PAGE.toml [PAGE.toml …] [--ranges | --ranges-only]
//     Paint.exe PAGE.toml --dump-ranges
//     Paint.exe PAGE.toml --dump-ratio
//     Paint.exe [PAGE.toml] --dump-style
//
// Each page in the order v1 found load-bearing: load → void → align data → normalise (V68) →
// auto-range → gutters → x_range → y range → y_range → draw → save. Many pages are drawn in one
// process (V64: ROOT starts once, not once per page), and with more than one page every page's
// outcome is a JSON line on stdout, {"page": …, "ok": …, "error": …}, so one bad page does not stop
// the rest. `--ranges` also writes each page's final
// ranges and voided bins (and, for legend.position = "auto", where mkhtml's rule put the legend) beside its
// config, <PAGE>.ranges.json, for the other backends; `--ranges-only`
// writes them and draws nothing (a run whose only backend is yoda).
// `--dump-ranges` prints one page's ranges as JSON and draws nothing, which is how the arithmetic is
// tested without looking at pixels. `--dump-ratio` prints the ratio pad's numbers the same way: each curve over
// the reference on its bins, {"ratio": [[y, …], …], "error": [[e, …], …]} (null for a void bin).
// Every page read (drawn or not) gets <PAGE>.stats.json: each curve's area,
// and its area and χ² against the reference (V160), over the x span before x_range (which only shows).
// `--dump-style` prints the page's style — src/Apps/Paint/base.toml with the page's [style] over it — as
// TOML; with no page, base.toml's.
// Exit codes: src/Kit.hh's one table (V73): 0 ok, 1 page config, 2 usage, 4 input, 5 output (with
// several pages: 1 when any failed).

#include "Kit.hh"
#include "Status.hh"

#include "Draw.hh"
#include "Page.hh"
#include "Transform.hh"

#include <cstdio>
#include <fstream>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace {

    struct Outcome {
        int code = 0;
        std::string error;
    };

    std::string rangesJson(const Paint::Page& page, const std::vector<bool>& mask, const Paint::Range& x,
                           const Paint::YRange& y, bool haveData, const Paint::Series& data, const std::string& legendAt) {
        std::string voided;
        for (size_t i = 0; i < mask.size(); ++i)
            if (mask[i]) voided += (voided.empty() ? "" : ", ") + std::to_string(i + 1);
        // x_tool / y_tool: the range is the drawing tool's own choice, which another backend may make itself
        // (never on a logit axis: its ends are Paint's, inside (0, 1))
        const bool xTool = !page.xRangeMin && !page.xRangeMax && !page.xGutter && !page.autoRange && page.scaleX.kind != "logit";
        const bool yTool = !page.yRangeMin && !page.yRangeMax && y.tool && page.scaleY.kind != "logit";
        char buffer[512];
        std::snprintf(buffer, sizeof buffer,
                      "{\"x\": [%.10g, %.10g], \"y\": [%.10g, %.10g], \"largest\": %.10g, \"voided\": [%s], "
                      "\"data_bins\": %zu, \"data_x\": [%.10g, %.10g], \"x_tool\": %s, \"y_tool\": %s, \"legend\": \"%s\"}",
                      x.lo, x.hi, y.lo, y.hi, y.largest, voided.c_str(), haveData ? data.size() : 0,
                      haveData ? data.lo.front() : 0.0, haveData ? data.hi.back() : 0.0, xTool ? "true" : "false",
                      yTool ? "true" : "false", legendAt.c_str());
        return buffer;
    }

    // An axis's explicit limits (x_range, y_range) over the calculated ones; false when they leave no
    // increasing range, or set a lower limit <= 0 on a log axis. An axis with no explicit limit is not
    // checked: an empty log-y page, or log x from a 0 edge, is drawn as it always was.
    template <class R>
    bool limited(R& range, std::optional<double> lo, std::optional<double> hi, bool log) {
        if (!lo && !hi) return true;
        range.lo = lo.value_or(range.lo), range.hi = hi.value_or(range.hi);
        return range.lo < range.hi && !(log && lo && *lo <= 0);
    }

    std::string number(double v) {
        if (!std::isfinite(v)) return "null";
        char buffer[40];
        std::snprintf(buffer, sizeof buffer, "%.10g", v);
        return buffer;
    }

    // A number to the digit: the measured bins are the input of later statistics, so they are written whole
    // (%.17g reads back as the same double); null for NaN and inf.
    std::string exact(double v) {
        if (!std::isfinite(v)) return "null";
        char buffer[40];
        std::snprintf(buffer, sizeof buffer, "%.17g", v);
        return buffer;
    }

    std::string measuredJson(const Paint::Statistics& s) {
        std::string out = "[";
        for (size_t i = 0; i < s.measured.size(); ++i) {
            out += std::string(i ? ", " : "") + "[";
            for (size_t k = 0; k < 6; ++k) out += std::string(k ? ", " : "") + exact(s.measured[i][k]);
            out += "]";
        }
        return out + "]";
    }

    // V160: every curve's statistics against the page's reference (the data, else its first curve), as JSON.
    std::string statisticsJson(const Paint::Page& page, const std::vector<Paint::Series>& curves, bool haveData,
                               const Paint::Series& data, const Paint::Range& x) {
        const Paint::Series& ref = haveData ? data : curves.front();
        std::string out = "{\"page\": " + Status::quote(page.name) + ", \"reference\": \"" + (haveData ? "data" : "first")
                          + "\", \"x\": [" + number(x.lo) + ", " + number(x.hi) + "], \"curves\": [";
        for (size_t c = 0; c < curves.size(); ++c) {
            const Paint::Statistics s = Paint::statistics(curves[c], ref, x.lo, x.hi, page.logx);
            const bool self = !haveData && c == 0;
            out += std::string(c ? ", " : "") + "{\"bins\": " + std::to_string(s.bins) + ", \"area\": " + number(s.area)
                   + ", \"area_err\": " + number(s.areaErr) + ", \"ref_area\": " + number(s.refArea)
                   + ", \"cmp_area\": " + number(s.cmpArea) + ", \"ratio_area\": " + number(s.ratioArea)
                   + ", \"ratio_sum\": " + number(s.ratioSum) + ", \"ratio_width\": " + number(s.ratioWidth)
                   + ", \"abs_area\": " + number(s.absArea) + ", \"compared\": " + std::to_string(s.compared)
                   + ", \"chi2\": " + number(s.chi2) + ", \"ndf\": " + std::to_string(s.ndf)
                   + ", \"measured\": " + measuredJson(s)
                   + ", \"reference\": " + (self ? "true" : "false") + "}";
        }
        return out + "]}";
    }

    // One page: its ranges printed (dump), written beside it (ranges) and/or the page drawn; its curves'
    // statistics written beside it whenever it is read (V160).
    Outcome one(const std::string& pagePath, bool dump, bool ranges, bool drawIt, Status::Reporter& status,
                bool dumpRatio = false) {
        Paint::Page page;
        try {
            page = Paint::readPage(pagePath);
        } catch (const std::exception& error) {
            return {Kit::Config, error.what()};
        }
        if (page.heatmap) {                                   // V87: one 2D object; no ranges for another backend
            if (dump) {
                std::printf("{\"heatmap\": true}\n");
                return {};
            }
            if (ranges) {
                std::ofstream out(pagePath + ".ranges.json");
                out << "{\"heatmap\": true}\n";
                if (!out) return {Kit::Output, "cannot write " + pagePath + ".ranges.json"};
            }
            if (!drawIt) return {};
            std::unique_ptr<TH2> histogram;
            try {
                histogram = Paint::heatmapHistogram(page);
            } catch (const std::exception& error) {
                return {Kit::Input, error.what()};
            }
            if (const std::string refused = Paint::heatmapRefusal(page, *histogram); !refused.empty())
                return {Kit::Config, refused};
            try {
                Paint::heatmap(page, std::move(histogram));
            } catch (const std::exception& error) {
                return {Kit::Output, error.what()};
            }
            status.summary("\"page\": " + Status::quote(page.name) + ", \"formats\": " + std::to_string(page.formats.size()));
            return {};
        }
        std::vector<Paint::Series> curves;
        std::vector<std::vector<Paint::Series>> members;      // V69: each curve's band members
        Paint::Series data;
        bool haveData = false;
        try {
            for (const auto& source : page.curves) {
                curves.push_back(Paint::load(source, false));
                members.emplace_back();
                for (const auto& member : source.band) members.back().push_back(Paint::load(member, false));
            }
            if (page.hasData) data = Paint::load(page.data, true), haveData = true;
        } catch (const std::exception& error) {
            return {Kit::Input, error.what()};
        }

        {                                                          // the palette served again from its start: said
            size_t plain = 0;
            for (const auto& source : page.curves) plain += source.colour.empty();
            if (plain > page.style.palette.size())
                status.log("warn", page.name + ": " + std::to_string(plain) + " curves take the palette " +
                                       (page.style.paletteName.empty() ? "given" : "'" + page.style.paletteName + "'") +
                                       ", which holds " + std::to_string(page.style.palette.size()) +
                                       ": served again from its start");
        }

        // void, across the page
        const std::vector<bool> mask = Paint::voidMask(curves, page.voidEmpty, page.minEntries);
        if ((page.voidEmpty || page.minEntries > 0) && mask.empty() && curves.size() > 1)
            status.log("warn", page.name + ": curves differ in binning; nothing voided");
        Paint::applyVoid(curves, mask);
        for (auto& band : members) Paint::applyVoid(band, mask);

        // align the reference data to the MC edges, or drop it
        if (haveData && !Paint::alignTo(data, curves.front())) {
            status.log("warn", page.name + ": no reference bin lines up with the MC binning; data dropped");
            haveData = false;
        }

        // normalise (V68): after the void and the alignment, so the area is the drawn bins'
        if (page.normalise) {
            for (auto& c : curves) Paint::normalise(c);
            for (auto& band : members)
                for (auto& m : band) Paint::normalise(m);
            if (haveData) Paint::normalise(data);
        }
        for (size_t c = 0; c < curves.size(); ++c)                 // the envelope of what is drawn (V69)
            if (!members[c].empty() && !Paint::envelope(curves[c], members[c]))
                status.log("warn", page.name + ": a band member's binning differs from its curve's; no band");

        // ranges
        std::vector<const Paint::Series*> all;
        for (const auto& c : curves) all.push_back(&c);
        for (size_t c = 0; c < curves.size(); ++c)                 // a band's extremes are drawn too
            if (!curves[c].bandLo.empty())
                for (const auto& m : members[c]) all.push_back(&m);
        if (haveData) all.push_back(&data);
        Paint::Range x = page.autoRange ? Paint::autoRange(all, page.rangePad) : Paint::fullRange(all);
        if (!std::isfinite(x.lo) || !std::isfinite(x.hi)) x = Paint::fullRange(all);
        x = Paint::xWithGutter(x, page.xGutter, page.logx);
        const Paint::Range span = x;                               // the statistics' span: the ranges only show
        if (!limited(x, page.xRangeMin, page.xRangeMax, page.logx))
            return {Kit::Config, "[page].x_range must leave an increasing range (positive on log x)"};
        if (page.scaleX.kind == "logit") x = Paint::insideLogit(x, all, false);
        Paint::YRange y = Paint::yRange(all, x, page.yGutter, page.logy);
        if (!limited(y, page.yRangeMin, page.yRangeMax, page.logy))
            return {Kit::Config, "[page].y_range must leave an increasing range (positive on log y)"};
        if (page.scaleY.kind == "logit") {
            const Paint::Range inside = Paint::insideLogit({y.lo, y.hi}, all, true);
            y.lo = inside.lo, y.hi = inside.hi;
        }

        // legend.position "auto" (mkhtml's rule over the reference) or "best" (the corner over the fewest points), on
        // these axes, handed to the other backends too
        // (a symlog or logit axis: in its drawn coordinates)
        std::string legendAt;
        {
            const Paint::Scale& sx = page.scaleX;
            const Paint::Scale& sy = page.scaleY;
            auto shown = [&](const Paint::Series& s) { return Paint::scaled(s, sx, sy); };
            const Paint::Range dx{sx.to(x.lo), sx.to(x.hi)}, dy{sy.to(y.lo), sy.to(y.hi)};
            std::vector<Paint::Series> seen;
            if (haveData) seen.push_back(shown(data));
            for (const auto& c : curves) seen.push_back(shown(c));
            if (page.style.corner == "auto" && !seen.empty())
                legendAt = Paint::autoLegend(seen.front(), dx, dy, page.logx, page.logy);
            if (page.style.corner == "best") {
                std::vector<const Paint::Series*> drawn;
                std::vector<std::string> labels;
                for (const auto& s : seen) drawn.push_back(&s);
                if (haveData) labels.push_back(data.label);
                for (const auto& c : curves) labels.push_back(c.label);
                for (const auto& b : page.between)
                    if (!b.label.empty()) labels.push_back(b.label);
                legendAt = Paint::bestLegend(drawn, dx, dy, page.logx, page.logy, page.style, page.legendHeader, labels,
                                             page.ratio);
            }
        }
        const std::string json = rangesJson(page, mask, x, y, haveData, data, legendAt);
        if (dump) {
            std::printf("%s\n", json.c_str());
            return {};
        }
        if (dumpRatio) {
            std::string values, errors;
            for (const auto& c : curves) {
                const Paint::Series r = Paint::ratioOf(c, haveData ? data : curves.front());
                std::string v, e;
                for (size_t i = 0; i < r.size(); ++i)
                    v += (i ? ", " : "") + exact(r.y[i]), e += (i ? ", " : "") + exact(std::isfinite(r.y[i]) ? r.err[i] : NAN);
                values += (values.empty() ? "[" : ", [") + v + "]", errors += (errors.empty() ? "[" : ", [") + e + "]";
            }
            std::printf("{\"ratio\": [%s], \"error\": [%s]}\n", values.c_str(), errors.c_str());
            return {};
        }
        if (!curves.empty()) {
            std::ofstream stats(pagePath + ".stats.json");
            stats << statisticsJson(page, curves, haveData, data, span) << "\n";
            if (!stats) return {Kit::Output, "cannot write " + pagePath + ".stats.json"};
        }
        if (ranges) {
            std::ofstream out(pagePath + ".ranges.json");
            out << json << "\n";
            if (!out) return {Kit::Output, "cannot write " + pagePath + ".ranges.json"};
        }
        if (!drawIt) return {};
        try {
            Paint::draw(page, curves, haveData ? &data : nullptr, x, y, legendAt);
        } catch (const std::exception& error) {
            return {Kit::Output, error.what()};
        }
        status.summary("\"page\": " + Status::quote(page.name) + ", \"formats\": " + std::to_string(page.formats.size()));
        return {};
    }

}  // namespace

int main(int argc, char** argv) {
    const Kit::Args args(argc, argv, {}, {"dump-ranges", "dump-ratio", "dump-style", "ranges", "ranges-only"});
    const std::vector<std::string>& pages = args.positional();
    const bool dump = args.has("dump-ranges"), dumpRatio = args.has("dump-ratio"), dumpStyle = args.has("dump-style");
    const bool ranges = args.has("ranges") || args.has("ranges-only"), drawIt = !args.has("ranges-only");
    if (!args.ok() || (pages.empty() && !dumpStyle) || ((dump || dumpRatio || dumpStyle) && pages.size() > 1)) {
        if (!args.error().empty()) std::fprintf(stderr, "Paint: %s\n", args.error().c_str());
        std::fputs("usage: Paint.exe PAGE.toml [PAGE.toml …] [--ranges | --ranges-only]  |  Paint.exe PAGE.toml --dump-ranges | --dump-ratio"
                   "  |  Paint.exe [PAGE.toml] --dump-style\n", stderr);
        return Kit::Usage;
    }
    if (dumpStyle) {
        try {
            toml::table doc;
            if (!pages.empty()) doc = toml::parse_file(pages.front());
            std::cout << Paint::readStyle(doc["style"].as_table()).merged << "\n";
        } catch (const std::exception& error) {
            std::fprintf(stderr, "%s\n", error.what());
            return Kit::Config;
        }
        return Kit::Ok;
    }
    Status::Reporter status(0);
    if (pages.size() == 1) {                                  // one page: its exit code says how it went
        const Outcome outcome = one(pages.front(), dump, ranges && !dumpRatio, drawIt && !dumpRatio, status, dumpRatio);
        if (outcome.code) status.log("error", outcome.error);
        return outcome.code;
    }
    int failed = 0;
    for (const auto& page : pages) {
        const Outcome outcome = one(page, false, ranges, drawIt, status);
        std::printf("{\"page\": %s, \"ok\": %s, \"error\": %s}\n", Status::quote(page).c_str(),
                    outcome.code ? "false" : "true", Status::quote(outcome.error).c_str());
        std::fflush(stdout);
        failed += outcome.code != 0;
    }
    return failed ? Kit::Config : Kit::Ok;
}
