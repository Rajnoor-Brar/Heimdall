#pragma once
// src/Apps/Paint/Style.hh — a page's style: base.toml, with the page's [style] merged over it.
//
// base.toml (beside this file) is the one place a default lives. Paint finds it under $HEIMDALL
// (Heimdall's checkout, which gjallarhorn.sh exports and the runner passes on). The fallback from its own
// executable on Linux only finds it when the apps sit in the checkout (the layout before the machine
// root, ~/Himinbjorg/apps). A page's
// [style] names only what it changes, in base.toml's tables; a key base.toml does not have, or a
// value of another type, is an error. `legend.position` is "auto" (mkhtml's rule, Transform.hh autoLegend), a
// corner name, "best", [x, y], or outside the frame (V185): "out-right", "out-left", "out-top", "out-bottom".

#include <toml++/toml.hpp>

#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace Paint {

    struct Style {
        double width = 0, height = 0;                    // [output], inches; height 0 until fitHeight, for size's "auto"
        int dpi = 0;
        std::string font;
        std::string background;                          // "#rrggbb", "#rrggbbaa" or "none"
        double aspect = 0;                               // the main frame's height over its width; 0: "auto"
        int ticksX = 0, ticksY = 0;                      // [axes.x], [axes.y] ticks: at most N labelled ticks; 0: "auto"
        std::string grid;                                // none | major | both
        std::string scaleX, scaleY, scaleZ;              // [axes.x], [axes.y], [axes.z] scale: auto (the .plot's) | linear | log | symlog | logit
        double symlogLinear = 1;                         // axes.symlog_linear: symlog's linear region, ± this
        double left = 0, right = 0, top = 0, bottom = 0;  // [output.margins], fractions of the page
        double title = 0, labels = 0, legend = 0, header = 0, pageTitle = 0, cornerTitle = 0, side = 0;   // [text], points
        std::vector<std::string> palette;                // [curves], its name resolved (palettes.toml)
        std::string paletteName;                         // the name it was given, or "" for a list
        std::vector<std::string> lines;                  // solid | dashed | dashdot | dotted, the next as the palette wraps
        double lineWidth = 0;
        bool curveXBars = true;                          // a curve's error bars span its bin
        std::string errors, fill;                       // fill: none | zero | axis
        double bandAlpha = 0, fillAlpha = 0, curveAlpha = 1;   // 0 to 1
        std::string dataColour;                          // [data]
        int marker = 20;
        double markerSize = 0, dataAlpha = 1;
        bool xBars = true;
        double tick = 0, titleOffsetX = 0, titleOffsetY = 0, labelOffset = 0, frameWidth = 0;   // [axes]
        bool allSides = true, atEnds = true;
        std::string corner;                              // [legend]: a corner, or placed at [x, y]
        bool placed = false;
        double atX = 0, atY = 0, insetX = 0, insetY = 0, spacing = 0, symbol = 0, gap = 0;
        double mainHeight = 0, ratioHeight = 0, rangeLo = 0, rangeHi = 0, limitLo = 0, limitHi = 0;   // [ratio]
        double ratioGap = 0;                             // points between the main frame and the ratio frame (V185)
        int divisions = 0;
        bool decimals = true;
        std::string heatMap;                             // [heat]: viridis | cividis
        toml::table merged;                              // what --dump-style prints
        toml::table given;                               // the page's own [style]: what the layers above base.toml set

        // Whether a layer above base.toml sets `path` (an explicit alpha there beats a colour's own, Alpha in Draw.hh).
        bool sets(const std::string& path) const { return static_cast<bool>(given.at_path(path)); }

        double px() const { return dpi / 72.0; }         // pixels per point
        bool outside() const { return corner.rfind("out-", 0) == 0; }   // a legend beside the frame (V185)
        int pixelsWide() const { return static_cast<int>(std::lround(width * dpi)); }
        int pixelsHigh() const { return static_cast<int>(std::lround(height * dpi)); }

        // output.aspect, with output.size's height "auto": the page as tall as a main frame `aspect` times its width needs,
        // with the margins, and with a ratio pad (ratio.heights, ratio.gap points apart) when the page has one.
        void fitHeight(bool ratio) {
            if (aspect <= 0) return;
            const double frame = aspect * width * (1 - left - right);
            height = ((ratio ? frame * (mainHeight + ratioHeight) / mainHeight + ratioGap / 72.0 : frame)) / (1 - top - bottom);
        }
        int fontCode() const { return font == "sans" ? 43 : font == "mono" ? 83 : 133; }   // precision 3: pixels;
                                                                                           // palatino is serif's slot, refilled (Font.hh)
    };

    namespace detail {

        inline bool numeric(const toml::node& n) { return n.is_integer() || n.is_floating_point(); }

        inline void merge(toml::table& base, const toml::table& over, const std::string& where) {
            for (auto&& [key, value] : over) {
                const std::string name = where.empty() ? std::string(key.str()) : where + "." + std::string(key.str());
                toml::node* mine = base.get(key);
                if (!mine) throw std::runtime_error("[style] has no key '" + name + "' (src/Apps/Paint/base.toml lists them)");
                if (mine->is_table() && value.is_table()) {
                    merge(*mine->as_table(), *value.as_table(), name);
                    continue;
                }
                const bool same = !mine->is_table() && !value.is_table() &&
                                  (mine->type() == value.type() || (numeric(*mine) && numeric(value)) ||
                                   (name == "legend.position" && (value.is_string() || value.is_array())) ||
                                   (name == "curves.palette" && (value.is_string() || value.is_array())) ||
                                   (name == "output.aspect" && (value.is_string() || numeric(value))) ||
                                   ((name == "axes.x.ticks" || name == "axes.y.ticks") && (value.is_string() || value.is_integer())));
                if (!same) throw std::runtime_error("[style]." + name + " is not of the type base.toml gives it");
                value.visit([&](auto&& v) { base.insert_or_assign(key, v); });
            }
        }

        inline const toml::node& at(const toml::table& t, const std::string& path) {
            const toml::node* n = t.at_path(path).node();
            if (!n) throw std::runtime_error("the style has no " + path + " (base.toml is incomplete)");
            return *n;
        }
        inline double number(const toml::table& t, const std::string& path) {
            const auto v = at(t, path).value<double>();
            if (!v) throw std::runtime_error("[style]." + path + " must be a number");
            return *v;
        }
        inline std::string text(const toml::table& t, const std::string& path) {
            const auto v = at(t, path).value<std::string>();
            if (!v) throw std::runtime_error("[style]." + path + " must be a string");
            return *v;
        }
        inline bool flag(const toml::table& t, const std::string& path) {
            const auto v = at(t, path).value<bool>();
            if (!v) throw std::runtime_error("[style]." + path + " must be true or false");
            return *v;
        }
        inline std::pair<double, double> pair(const toml::node& n, const std::string& path) {
            const auto* a = n.as_array();
            if (!a || a->size() != 2 || !(*a)[0].value<double>() || !(*a)[1].value<double>())
                throw std::runtime_error("[style]." + path + " must be two numbers");
            return {*(*a)[0].value<double>(), *(*a)[1].value<double>()};
        }
        inline void oneOf(const std::string& value, const std::vector<std::string>& allowed, const std::string& path) {
            for (const auto& a : allowed)
                if (value == a) return;
            std::string list;
            for (const auto& a : allowed) list += (list.empty() ? "" : ", ") + a;
            throw std::runtime_error("[style]." + path + " must be one of " + list + ", not '" + value + "'");
        }

    }  // namespace detail

    inline std::filesystem::path basePath() {
        namespace fs = std::filesystem;
        const fs::path rel = fs::path("src") / "Apps" / "Paint" / "base.toml";
        if (const char* root = std::getenv("HEIMDALL"); root && fs::exists(fs::path(root) / rel)) return fs::path(root) / rel;
        std::error_code ec;
        const fs::path exe = fs::canonical("/proc/self/exe", ec);      // Linux only; $HEIMDALL is the portable way
        if (!ec) {
            const fs::path apps = exe.parent_path();
            for (const fs::path& root : {apps.parent_path().parent_path(), apps.parent_path().parent_path().parent_path()})
                if (fs::exists(root / rel)) return root / rel;
        }
        throw std::runtime_error("cannot find src/Apps/Paint/base.toml: set $HEIMDALL to Heimdall's folder (gjallarhorn.sh does)");
    }

    // data.marker's name as ROOT's marker style, from markers.toml beside base.toml (the runner and mpl read it too).
    inline int markerStyle(const std::string& name) {
        const std::filesystem::path path = basePath().parent_path() / "markers.toml";
        toml::table markers;
        try {
            markers = toml::parse_file(path.string());
        } catch (const toml::parse_error& e) {
            throw std::runtime_error(path.string() + ": " + std::string(e.description()));
        }
        const auto root = markers[name]["root"].value<int64_t>();
        if (!root) throw std::runtime_error("[style].data.marker '" + name + "' is not a marker (" + path.string() + " names them)");
        return static_cast<int>(*root);
    }

    // framework/plot/palettes.toml in the checkout, read once (the runner, the report and mpl read it too).
    inline std::filesystem::path palettesPath() {
        return basePath().parent_path().parent_path().parent_path().parent_path() / "framework" / "plot" / "palettes.toml";
    }

    inline const toml::table& palettesFile() {
        static const toml::table file = []() -> toml::table {
            const std::string path = palettesPath().string();
            try {
                return toml::parse_file(path);
            } catch (const toml::parse_error& e) {
                throw std::runtime_error(path + ": " + std::string(e.description()));
            }
        }();
        return file;
    }

    // axes.grid's colour, "major" or "minor" ([grid]).
    inline const std::string& gridColour(const std::string& which) {
        static const std::string major = palettesFile()["grid"]["major"].value_or(std::string{});
        static const std::string minor = palettesFile()["grid"]["minor"].value_or(std::string{});
        const std::string& c = which == "major" ? major : minor;
        if (c.empty()) throw std::runtime_error(palettesPath().string() + " has no grid." + which);
        return c;
    }

    // A palette's colours by name ([palettes]).
    inline std::vector<std::string> paletteNamed(const std::string& name) {
        const std::string path = palettesPath().string();
        std::vector<std::string> out;
        if (const auto* colours = palettesFile()["palettes"][name].as_array())
            for (const auto& c : *colours)
                if (auto colour = c.value<std::string>()) out.push_back(*colour);
        if (out.empty()) throw std::runtime_error("[style].curves.palette '" + name + "' is not a palette (" + path + " names them)");
        return out;
    }

    inline Style readStyle(const toml::table* over) {
        using namespace detail;
        const std::string path = basePath().string();
        toml::table t;
        try {
            t = toml::parse_file(path);
        } catch (const toml::parse_error& error) {
            throw std::runtime_error("cannot parse " + path + ": " + std::string(error.description()));
        }
        if (over) merge(t, *over, "");
        Style s;
        s.merged = t;
        if (over) s.given = *over;
        const auto* size = at(t, "output.size").as_array();
        const bool fitted = size && size->size() == 2 && (*size)[0].value<double>() &&
                            (*size)[1].value<std::string>() == std::string("auto");
        if (fitted) s.width = *(*size)[0].value<double>();
        else std::tie(s.width, s.height) = pair(at(t, "output.size"), "output.size");
        if (const auto a = at(t, "output.aspect").value<double>()) {
            s.aspect = *a;
            if (s.aspect <= 0) throw std::runtime_error("[style].output.aspect must be positive, or \"auto\"");
        } else if (at(t, "output.aspect").value<std::string>() != std::string("auto")) {
            throw std::runtime_error("[style].output.aspect must be a number or \"auto\"");
        }
        if ((s.aspect > 0) != fitted)
            throw std::runtime_error(fitted ? "[style].output.size's \"auto\" height needs a number output.aspect"
                                            : "[style].output.aspect needs output.size = [width, \"auto\"]");
        s.background = text(t, "output.background");
        const bool hex = (s.background.size() == 7 || s.background.size() == 9) && s.background[0] == '#' &&
                         s.background.find_first_not_of("0123456789abcdefABCDEF", 1) == std::string::npos;
        if (!hex && s.background != "none")
            throw std::runtime_error("[style].output.background must be \"#rrggbb\", \"#rrggbbaa\" or \"none\", not '" + s.background + "'");
        s.dpi = static_cast<int>(number(t, "output.dpi"));
        s.font = text(t, "output.font");
        oneOf(s.font, {"palatino", "serif", "sans", "mono"}, "output.font");
        s.left = number(t, "output.margins.left"), s.right = number(t, "output.margins.right");
        s.top = number(t, "output.margins.top"), s.bottom = number(t, "output.margins.bottom");
        s.title = number(t, "text.title"), s.labels = number(t, "text.labels");
        s.legend = number(t, "text.legend"), s.header = number(t, "text.header");
        s.pageTitle = number(t, "text.page_title"), s.cornerTitle = number(t, "text.corner"), s.side = number(t, "text.side");
        if (auto named = at(t, "curves.palette").value<std::string>()) s.paletteName = *named, s.palette = paletteNamed(*named);
        else if (const auto* palette = at(t, "curves.palette").as_array())
            for (const auto& c : *palette) {
                if (auto name = c.value<std::string>()) s.palette.push_back(*name);
                else if (auto number = c.value<int64_t>()) s.palette.push_back(std::to_string(*number));
            }
        if (s.palette.empty()) throw std::runtime_error("[style].curves.palette must name at least one colour");
        if (const auto* lines = at(t, "curves.lines").as_array())
            for (const auto& l : *lines) {
                const auto name = l.value<std::string>();
                if (!name) throw std::runtime_error("[style].curves.lines must be line styles");
                oneOf(*name, {"solid", "dashed", "dashdot", "dotted"}, "curves.lines");
                s.lines.push_back(*name);
            }
        if (s.lines.empty()) throw std::runtime_error("[style].curves.lines must name at least one line style");
        s.lineWidth = number(t, "curves.width");
        s.curveXBars = flag(t, "curves.x_bars");
        s.errors = text(t, "curves.errors");
        oneOf(s.errors, {"bars", "band", "none"}, "curves.errors");
        s.fill = text(t, "curves.fill");
        oneOf(s.fill, {"none", "zero", "axis"}, "curves.fill");
        s.bandAlpha = number(t, "curves.band_alpha"), s.fillAlpha = number(t, "curves.fill_alpha");
        s.curveAlpha = number(t, "curves.alpha"), s.dataAlpha = number(t, "data.alpha");
        for (const auto& [value, key] : {std::pair{s.bandAlpha, "curves.band_alpha"}, std::pair{s.fillAlpha, "curves.fill_alpha"},
                                         std::pair{s.curveAlpha, "curves.alpha"}, std::pair{s.dataAlpha, "data.alpha"}})
            if (!(value >= 0 && value <= 1)) throw std::runtime_error(std::string("[style].") + key + " must be from 0 to 1");
        s.dataColour = text(t, "data.colour");
        s.marker = markerStyle(text(t, "data.marker"));
        s.markerSize = number(t, "data.marker_size");
        s.xBars = flag(t, "data.x_bars");
        s.tick = number(t, "axes.tick_length");
        s.allSides = flag(t, "axes.ticks_all_sides");
        s.atEnds = flag(t, "axes.titles_at_ends");
        std::tie(s.titleOffsetX, s.titleOffsetY) = pair(at(t, "axes.title_offset"), "axes.title_offset");
        s.labelOffset = number(t, "axes.label_offset");
        s.frameWidth = number(t, "axes.frame_width");
        if (!(s.frameWidth > 0)) throw std::runtime_error("[style].axes.frame_width must be above 0");
        const toml::node& position = at(t, "legend.position");
        if (position.is_array()) {
            std::tie(s.atX, s.atY) = pair(position, "legend.position");
            s.placed = true, s.corner = "top-right";
        } else {
            s.corner = text(t, "legend.position");
            oneOf(s.corner, {"auto", "top-right", "top-left", "bottom-right", "bottom-left", "best",
                             "out-right", "out-left", "out-top", "out-bottom"}, "legend.position");
        }
        std::tie(s.insetX, s.insetY) = pair(at(t, "legend.inset"), "legend.inset");
        s.spacing = number(t, "legend.spacing"), s.symbol = number(t, "legend.symbol"), s.gap = number(t, "legend.gap");
        std::tie(s.mainHeight, s.ratioHeight) = pair(at(t, "ratio.heights"), "ratio.heights");
        std::tie(s.rangeLo, s.rangeHi) = pair(at(t, "ratio.range"), "ratio.range");
        std::tie(s.limitLo, s.limitHi) = pair(at(t, "ratio.limits"), "ratio.limits");
        s.divisions = static_cast<int>(number(t, "ratio.divisions"));
        s.decimals = flag(t, "ratio.decimals");
        s.ratioGap = number(t, "ratio.gap");
        for (auto [key, n] : {std::pair<const char*, int*>{"axes.x.ticks", &s.ticksX}, {"axes.y.ticks", &s.ticksY}}) {
            const toml::node& v = at(t, key);
            if (const auto i = v.value<int64_t>(); i && v.is_integer() && *i >= 1 && *i <= 99) *n = static_cast<int>(*i);
            else if (v.value<std::string>() != std::string("auto"))
                throw std::runtime_error(std::string("[style].") + key + " must be \"auto\" or a whole number from 1 to 99");
        }
        s.scaleX = text(t, "axes.x.scale"), s.scaleY = text(t, "axes.y.scale"), s.scaleZ = text(t, "axes.z.scale");
        oneOf(s.scaleX, {"auto", "linear", "log", "symlog", "logit"}, "axes.x.scale");
        oneOf(s.scaleY, {"auto", "linear", "log", "symlog", "logit"}, "axes.y.scale");
        oneOf(s.scaleZ, {"auto", "linear", "log"}, "axes.z.scale");
        s.symlogLinear = number(t, "axes.symlog_linear");
        if (!(s.symlogLinear > 0)) throw std::runtime_error("[style].axes.symlog_linear must be positive");
        s.grid = text(t, "axes.grid");
        oneOf(s.grid, {"none", "major", "both"}, "axes.grid");
        s.heatMap = text(t, "heat.map");
        oneOf(s.heatMap, {"viridis", "cividis"}, "heat.map");
        if (s.dpi <= 0 || s.width <= 0 || (s.height <= 0 && !fitted)) throw std::runtime_error("[style].page: size and dpi must be positive");
        if (s.mainHeight <= 0 || s.ratioHeight <= 0) throw std::runtime_error("[style].ratio.heights must be positive");
        if (s.ratioGap < 0) throw std::runtime_error("[style].ratio.gap must be 0 or more (points)");
        return s;
    }

}  // namespace Paint
