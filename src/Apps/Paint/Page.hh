#pragma once
// src/Apps/Paint/Page.hh — one page's config, as the runner writes it (doc:paint).
//
//     [page]    name, output (path without extension), formats, titles, x_label, y_label, logx, logy,
//               y_gutter, x_gutter, x_range, y_range, ratio, ratio_label, void_empty, min_entries,
//               auto_range, range_pad
//     [style]   what differs from src/Apps/Paint/base.toml, in its tables (Style.hh)
//     [[curve]] file, object, raw (optional: the /RAW twin, for min_entries), label
//     [data]    file, object, label                       (optional: reference data)

#include "Style.hh"
#include "Transform.hh"

#include <toml++/toml.hpp>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace Paint {

    struct Source {
        std::string file, object, raw, label;
        std::string colour, line;            // a curve's own (V67: a quantity value's style); "": the style's
        double width = 0;                    // points; 0: the style's
        std::string fill, fillColour;        // none | zero | axis, and its colour; "": the style's fill, the curve's colour
        double fillAlpha = -1;               // 0 to 1; below 0: the style's
        double alpha = -1;                   // its line, bars and markers, 0 to 1; below 0: as Alpha (Draw.hh) finds it
        std::vector<Source> band;            // V69: the members whose envelope is drawn around this curve
    };

    struct Titles {                          // [page.titles]: the seven slots around the frame; "": none
        std::string topLeft, topCenter, topRight;                  // above it: its corners, centred over them
        std::string rightUp, rightMiddle, rightBottom, rightRatio;  // beside it, turned 270°; right_ratio by the ratio pad
        bool right(bool ratio) const {
            return !rightUp.empty() || !rightMiddle.empty() || !rightBottom.empty() || (ratio && !rightRatio.empty());
        }
    };

    struct Between {                         // [[fill_between]]: the shading between two curves of the page
        size_t from = 0, to = 0;             // their indices among the page's curves
        std::string colour, label;           // "": the `from` curve's colour; no legend entry
        double alpha = -1;                   // 0 to 1; below 0: the style's curves.fill_alpha
    };

    struct Page {
        std::string name, output, xLabel, yLabel, ratioLabel = "Ratio";
        Titles titles;
        std::string legendHeader;                               // the legend's first line
        std::vector<std::string> formats{"pdf"};
        // A key the page leaves out is what ROOT does by itself (V55): no gutter, no auto range, no voiding.
        // The runner writes every key it sets (its defaults are framework/schema/run.toml's), so Paint keeps none.
        bool logx = false, logy = false, ratio = false, voidEmpty = false, autoRange = false;
        bool normalise = false;                                 // "area": unit area over the bins drawn (V68)
        bool markers = false;                                   // the curves as markers, as data (type Scatter2D, V86)
        bool heatmap = false, logz = false;                     // one 2D object, coloured (type HeatMap, V87)
        Scale scaleX, scaleY;                                   // each axis's, from axes.<axis>.scale over the .plot's log flags
        std::string zLabel;
        std::vector<std::string> xLabels;                       // V160: a label under each bin centre 1, 2, … (a statistic figure)
        std::optional<double> yGutter, xGutter;                 // none: ROOT's own range ("default")
        std::optional<double> xRangeMin, xRangeMax, yRangeMin, yRangeMax;
        int minEntries = 0, rangePad = 0;
        Style style;
        std::vector<Source> curves;
        std::vector<Between> between;
        bool hasData = false;
        Source data;
    };

    // y_gutter / x_gutter: a number ≥ 0 (0: the axis ends at the largest value, V55), or "default": none,
    // ROOT's own range.
    inline std::optional<double> gutter(toml::node_view<toml::node> node, const std::string& key,
                                        std::optional<double> fallback) {
        if (!node) return fallback;
        if (const auto text = node.value<std::string>()) {
            if (*text == "default") return std::nullopt;
        } else if (const auto value = node.value<double>(); value && *value >= 0) {
            return *value;
        }
        throw std::runtime_error("[page]." + key + " must be a number >= 0 or \"default\"");
    }

    inline std::optional<double> rangeEnd(const toml::node& node, const std::string& key) {
        if (const auto text = node.value<std::string>()) {
            if (*text == "default") return std::nullopt;
        } else if (const auto number = node.value<double>()) {
            if (std::isfinite(*number)) return *number;
        } else if (const auto integer = node.value<int64_t>()) {
            return static_cast<double>(*integer);
        }
        throw std::runtime_error("[page]." + key + " entries must be finite numbers or \"default\"");
    }

    inline void ranges(toml::node_view<toml::node> node, const std::string& key,
                       std::optional<double>& low, std::optional<double>& high) {
        if (!node) return;
        const auto* values = node.as_array();
        if (!values || values->size() != 2)
            throw std::runtime_error("[page]." + key + " must be [minimum, maximum]");
        low = rangeEnd((*values)[0], key);
        high = rangeEnd((*values)[1], key);
    }

    inline Page readPage(const std::string& path) {
        toml::table doc;
        try {
            doc = toml::parse_file(path);
        } catch (const toml::parse_error& error) {
            throw std::runtime_error("cannot parse " + path + ": " + std::string(error.description()));
        }
        Page page;
        const auto& p = doc["page"];
        page.name = p["name"].value_or(std::string("page"));
        page.output = p["output"].value_or(std::string(""));
        if (page.output.empty()) throw std::runtime_error(path + ": [page].output is required");
        if (auto* formats = p["formats"].as_array()) {
            page.formats.clear();
            for (auto& f : *formats) page.formats.push_back(f.value_or(std::string("pdf")));
        }
        if (const auto* t = p["titles"].as_table()) {
            static const std::vector<std::string> slots{"top_left", "top_center", "top_right", "right_up", "right_middle",
                                                        "right_bottom", "right_ratio"};
            for (const auto& [key, value] : *t)
                if (std::find(slots.begin(), slots.end(), std::string(key.str())) == slots.end() || !value.is_string())
                    throw std::runtime_error(path + ": [page.titles]." + std::string(key.str()) +
                                             " is not a slot: top_left, top_center, top_right, right_up, right_middle, "
                                             "right_bottom or right_ratio, each a string");
            auto slot = [&](const char* key) { return (*t)[key].value_or(std::string("")); };
            page.titles = {slot("top_left"), slot("top_center"), slot("top_right"), slot("right_up"), slot("right_middle"),
                           slot("right_bottom"), slot("right_ratio")};
        }
        page.legendHeader = p["legend_header"].value_or(std::string(""));
        page.xLabel = p["x_label"].value_or(std::string(""));
        page.yLabel = p["y_label"].value_or(std::string(""));
        page.ratioLabel = p["ratio_label"].value_or(page.ratioLabel);
        page.logx = p["logx"].value_or(false);
        page.logy = p["logy"].value_or(false);
        page.ratio = p["ratio"].value_or(false);
        page.voidEmpty = p["void_empty"].value_or(false);
        page.autoRange = p["auto_range"].value_or(false);
        page.markers = p["markers"].value_or(false);
        page.heatmap = p["heatmap"].value_or(false);
        page.logz = p["logz"].value_or(false);
        page.zLabel = p["z_label"].value_or(std::string(""));
        if (auto* labels = p["x_labels"].as_array())
            for (auto& l : *labels) page.xLabels.push_back(l.value_or(std::string("")));
        if (const auto node = p["normalise"]; node) {
            if (node.value<std::string>() == std::optional<std::string>("area")) page.normalise = true;
            else if (node.value<bool>() != std::optional<bool>(false))
                throw std::runtime_error(path + ": [page].normalise must be \"area\" or false");
        }
        page.yGutter = gutter(p["y_gutter"], "y_gutter", page.yGutter);
        page.xGutter = gutter(p["x_gutter"], "x_gutter", page.xGutter);
        ranges(p["x_range"], "x_range", page.xRangeMin, page.xRangeMax);
        ranges(p["y_range"], "y_range", page.yRangeMin, page.yRangeMax);
        page.minEntries = p["min_entries"].value_or(0);
        page.rangePad = p["range_pad"].value_or(0);
        page.style = readStyle(doc["style"].as_table());
        page.style.fitHeight(page.ratio);                // output.aspect: the height from the frame's width
        // axes.<axis>.scale: the style's, else the .plot's LogX, LogY, LogZ (logx, logy, logz); the log flags the effective log
        auto scaleOf = [&](const std::string& style, bool log) {
            return Scale{style == "auto" ? (log ? "log" : "linear") : style, page.style.symlogLinear};
        };
        page.scaleX = scaleOf(page.style.scaleX, page.logx), page.scaleY = scaleOf(page.style.scaleY, page.logy);
        page.logx = page.scaleX.kind == "log", page.logy = page.scaleY.kind == "log";
        page.logz = page.style.scaleZ == "auto" ? page.logz : page.style.scaleZ == "log";
        if (page.heatmap && (page.scaleX.transformed() || page.scaleY.transformed()))
            throw std::runtime_error(path + ": a heat map's axes are linear or log, not symlog or logit");
        if (auto* curves = doc["curve"].as_array()) {
            for (auto& node : *curves) {
                const auto& c = *node.as_table();
                Source source{c["file"].value_or(std::string("")), c["object"].value_or(std::string("")),
                              c["raw"].value_or(std::string("")), c["label"].value_or(std::string(""))};
                if (const auto* look = c["style"].as_table()) {
                    source.colour = (*look)["colour"].value_or(std::string(""));
                    source.line = (*look)["line"].value_or(std::string(""));
                    source.width = (*look)["width"].value_or(0.0);
                    if (!source.line.empty() && source.line != "solid" && source.line != "dashed" &&
                        source.line != "dotted" && source.line != "dashdot")
                        throw std::runtime_error(path + ": a curve's style.line must be solid, dashed, dotted or dashdot");
                    source.fill = (*look)["fill"].value_or(std::string(""));
                    source.fillColour = (*look)["fill_colour"].value_or(std::string(""));
                    source.fillAlpha = (*look)["fill_alpha"].value_or(-1.0);
                    source.alpha = (*look)["alpha"].value_or(-1.0);
                    if ((*look)["alpha"] && !(source.alpha >= 0 && source.alpha <= 1))
                        throw std::runtime_error(path + ": a curve's style.alpha must be from 0 to 1");
                    if (!source.fill.empty() && source.fill != "none" && source.fill != "zero" && source.fill != "axis")
                        throw std::runtime_error(path + ": a curve's style.fill must be none, zero or axis");
                    if ((*look)["fill_alpha"] && !(source.fillAlpha >= 0 && source.fillAlpha <= 1))
                        throw std::runtime_error(path + ": a curve's style.fill_alpha must be from 0 to 1");
                }
                if (const auto* members = c["band"].as_array())
                    for (const auto& m : *members)
                        if (const auto* t = m.as_table())
                            source.band.push_back({(*t)["file"].value_or(std::string("")), (*t)["object"].value_or(std::string("")),
                                                   (*t)["raw"].value_or(std::string("")), ""});
                page.curves.push_back(source);
            }
        }
        if (page.curves.empty()) throw std::runtime_error(path + ": a page needs at least one [[curve]]");
        if (page.heatmap && page.curves.size() != 1) throw std::runtime_error(path + ": a heat map page draws one [[curve]]");
        if (page.heatmap && page.titles.right(true))
            throw std::runtime_error(path + ": a heat map has no right titles: its colour scale is on the right");
        for (const Source& c : page.curves)
            if ((page.logy || page.scaleY.kind == "logit") && (c.fill.empty() ? page.style.fill : c.fill) == "zero")
                throw std::runtime_error(path + ": fill = \"zero\" needs a linear or symlog y axis: \"axis\" fills to the frame's bottom");
        if (auto* between = doc["fill_between"].as_array())
            for (const auto& node : *between) {
                const auto* b = node.as_table();
                if (!b) throw std::runtime_error(path + ": a [[fill_between]] is a table");
                const auto from = (*b)["from"].value<int64_t>(), to = (*b)["to"].value<int64_t>();
                const auto curves = static_cast<int64_t>(page.curves.size());
                if (!from || !to || *from < 0 || *to < 0 || *from >= curves || *to >= curves)
                    throw std::runtime_error(path + ": a [[fill_between]]'s from and to are indices of the page's curves");
                Between one{static_cast<size_t>(*from), static_cast<size_t>(*to), (*b)["colour"].value_or(std::string("")),
                            (*b)["label"].value_or(std::string("")), (*b)["alpha"].value_or(-1.0)};
                if ((*b)["alpha"] && !(one.alpha >= 0 && one.alpha <= 1))
                    throw std::runtime_error(path + ": a [[fill_between]]'s alpha must be from 0 to 1");
                page.between.push_back(one);
            }
        if (auto* data = doc["data"].as_table()) {
            page.hasData = true;
            page.data = {(*data)["file"].value_or(std::string("")), (*data)["object"].value_or(std::string("")), "",
                         (*data)["label"].value_or(std::string("Data"))};
        }
        return page;
    }

}  // namespace Paint
