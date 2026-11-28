#pragma once
// src/Apps/Paint/Draw.hh — loading series from ROOT files, and drawing a page with ROOT.
//
// The look is the page's style (Style.hh; src/Apps/Paint/base.toml is rivet-mkhtml's). Curves are steps, drawn per run of non-void
// bins, so a voided bin is a gap rather than a drop to zero. Data are points with x bars. The
// optional ratio pad divides each curve by the reference: the data when there are any, otherwise
// the first curve. Curves are rebinned onto the reference bins, which the alignment guarantees are
// MC edges.

#include "Font.hh"
#include "Page.hh"
#include "Transform.hh"
#include <png.h>

#include "TCanvas.h"
#include "TColor.h"
#include "TFile.h"
#include "TGaxis.h"
#include "TGraph.h"
#include "TGraphAsymmErrors.h"
#include "TH1.h"
#include "TH1D.h"
#include "TH2.h"
#include "TImage.h"
#include "THLimitsFinder.h"
#include "TLatex.h"
#include "TMarker.h"
#include "TLine.h"
#include "TPad.h"
#include "TPave.h"
#include "TROOT.h"
#include "TStyle.h"
#include "TSystem.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace Paint {

    // ── loading ──────────────────────────────────────────────────────────────────────────────

    inline Series load(const Source& source, bool data) {
        std::unique_ptr<TFile> file(TFile::Open(source.file.c_str(), "READ"));
        if (!file || file->IsZombie()) throw std::runtime_error("cannot open " + source.file);
        TObject* object = file->Get(source.object.c_str());
        if (!object) throw std::runtime_error(source.file + " has no " + source.object);
        Series s;
        s.label = source.label;
        s.data = data;
        if (auto* h = dynamic_cast<TH1*>(object)) {
            for (int i = 1; i <= h->GetNbinsX(); ++i) {
                s.lo.push_back(h->GetXaxis()->GetBinLowEdge(i));
                s.hi.push_back(h->GetXaxis()->GetBinUpEdge(i));
                s.y.push_back(h->GetBinContent(i));
                s.err.push_back(h->GetBinError(i));
            }
        } else if (auto* g = dynamic_cast<TGraphAsymmErrors*>(object)) {
            for (int i = 0; i < g->GetN(); ++i) {
                s.lo.push_back(g->GetX()[i] - g->GetErrorXlow(i));
                s.hi.push_back(g->GetX()[i] + g->GetErrorXhigh(i));
                s.y.push_back(g->GetY()[i]);
                s.err.push_back(0.5 * (g->GetErrorYlow(i) + g->GetErrorYhigh(i)));
            }
        } else {
            throw std::runtime_error(source.object + " in " + source.file + " is neither a TH1 nor a TGraphAsymmErrors");
        }
        if (!source.raw.empty()) {                     // per-bin raw entries, for min_entries voiding
            auto* entries = dynamic_cast<TH1*>(file->Get((source.raw + "__entries").c_str()));
            if (!entries) throw std::runtime_error(source.file + " has no " + source.raw + "__entries (convert with --keep-raw)");
            for (int i = 1; i <= entries->GetNbinsX(); ++i) s.raw.push_back(entries->GetBinContent(i));
        }
        return s;
    }

    // ── style ────────────────────────────────────────────────────────────────────────────────

    // A drawn colour: "#rrggbb", or "#rrggbbaa" with an alpha (the runner refuses any other): its ROOT index and its
    // own alpha, aa / 255 (none without aa).
    struct Rgba {
        int index;
        std::optional<double> alpha;
    };
    inline Rgba rgba(const std::string& name) {
        const bool hex = (name.size() == 7 || name.size() == 9) && name[0] == '#' &&
                         name.find_first_not_of("0123456789abcdefABCDEF", 1) == std::string::npos;
        if (!hex) throw std::runtime_error("a colour is \"#rrggbb\" or \"#rrggbbaa\", not '" + name + "'");
        const int index = TColor::GetColor(name.substr(0, 7).c_str());
        if (name.size() == 9) return {index, std::stoi(name.substr(7), nullptr, 16) / 255.0};
        return {index, std::nullopt};
    }

    // One drawn thing's opacity: its own key (`own` >= 0) when one applies to it; else the style-wide `key` when a layer
    // above base.toml sets it; else its colour's aa; else base.toml's `fallback`. An explicit setting beats a colour's
    // alpha, which beats a default nobody set.
    inline double alphaOf(double own, const Style& st, const std::string& key, double styleValue, const Rgba& c,
                          double fallback) {
        if (own >= 0) return own;
        if (st.sets(key)) return styleValue;
        return c.alpha.value_or(fallback);
    }

    // `index` at `alpha`: itself when opaque, else ROOT's transparent copy of it (EPS draws it opaque).
    inline int tinted(int index, double alpha) { return alpha >= 1 ? index : TColor::GetColorTransparent(index, static_cast<float>(alpha)); }

    // ── drawing ──────────────────────────────────────────────────────────────────────────────

    struct Keep {                                      // what is drawn must outlive the saves; declared
                                                       // before the canvas, so it is freed after it
        std::vector<std::unique_ptr<TObject>> objects;
        template <class T>
        T* hold(T* object) {
            objects.emplace_back(object);
            return object;
        }
    };

    // The runs of finite, adjoining bins, [first, past the last): a voided bin is a gap.
    inline std::vector<std::pair<size_t, size_t>> runs(const Series& s) {
        std::vector<std::pair<size_t, size_t>> out;
        size_t i = 0;
        while (i < s.size()) {
            if (!std::isfinite(s.y[i])) { ++i; continue; }
            size_t j = i;
            while (j < s.size() && std::isfinite(s.y[j]) && (j == i || close(s.lo[j], s.hi[j - 1]))) ++j;
            out.emplace_back(i, j);
            i = j;
        }
        return out;
    }

    // One TH1D per run of finite bins.
    inline std::vector<TH1D*> segments(const Series& s, Keep& keep, const std::string& id) {
        std::vector<TH1D*> out;
        for (const auto [i, j] : runs(s)) {
            std::vector<double> edges(s.lo.begin() + i, s.lo.begin() + j);
            edges.push_back(s.hi[j - 1]);
            auto* h = keep.hold(new TH1D((id + "_" + std::to_string(i)).c_str(), "", static_cast<int>(edges.size()) - 1, edges.data()));
            h->SetDirectory(nullptr);
            for (size_t k = i; k < j; ++k) {
                h->SetBinContent(static_cast<int>(k - i + 1), s.y[k]);
                h->SetBinError(static_cast<int>(k - i + 1), s.err[k]);
            }
            out.push_back(h);
        }
        return out;
    }

    // Points at the bin centres, x bars optional; `per` divides by a series on the same bins.
    inline TGraphAsymmErrors* points(const Series& s, Keep& keep, bool xbars, const Series* per = nullptr) {
        auto* g = keep.hold(new TGraphAsymmErrors());
        int n = 0;
        for (size_t i = 0; i < s.size(); ++i) {
            double y = s.y[i], e = s.err[i], up = s.errUp.empty() ? s.err[i] : s.errUp[i];
            if (per) {
                if (!(per->y[i] != 0.0) || !std::isfinite(per->y[i])) continue;
                y /= per->y[i], e /= std::fabs(per->y[i]), up /= std::fabs(per->y[i]);
            }
            if (!std::isfinite(y)) continue;
            const double x = 0.5 * (s.lo[i] + s.hi[i]);
            g->SetPoint(n, x, y);
            g->SetPointError(n, xbars ? x - s.lo[i] : 0.0, xbars ? s.hi[i] - x : 0.0, e, up);
            ++n;
        }
        return g;
    }

    // What of each point, bar or box reaches into the current pad's frame though its centre is outside it (V233):
    // ROOT leaves such an element out whole, where the frame should only cut it, so this draws it, cut at the
    // frame's edges (its centre moved just inside). The axis ranges only show: the numbers, the ratios and the
    // statistics are the curve's own, and each pad cuts its own (the ratio pad its range, the main pad its).
    // `boxes`: a band's boxes, cut on both axes; else points: no marker, only the part of a bar that is inside
    // (the vertical bar when x is inside, the horizontal when y is). Nothing on a log axis at or below 0.
    inline void reaching(const TGraphAsymmErrors& g, Keep& keep, bool boxes, const char* option) {
        if (!gPad) return;
        const bool logx = gPad->GetLogx(), logy = gPad->GetLogy();
        struct Edge { double lo, hi; };
        auto edge = [](double a, double b, bool log) {                       // the frame, nudged inside
            const double in = 1e-6 * (b - a);
            return log ? Edge{std::pow(10.0, a + in), std::pow(10.0, b - in)} : Edge{a + in, b - in};
        };
        const Edge ex = edge(gPad->GetUxmin(), gPad->GetUxmax(), logx), ey = edge(gPad->GetUymin(), gPad->GetUymax(), logy);
        auto* out = keep.hold(new TGraphAsymmErrors());
        int n = 0;
        for (int i = 0; i < g.GetN(); ++i) {
            const double x = g.GetX()[i], y = g.GetY()[i];
            if ((logx && x <= 0) || (logy && y <= 0)) continue;
            const bool xIn = x >= ex.lo && x <= ex.hi, yIn = y >= ey.lo && y <= ey.hi;
            if (xIn && yIn) continue;                                        // ROOT draws it
            const double x0 = x - g.GetErrorXlow(i), x1 = x + g.GetErrorXhigh(i);
            const double y0 = y - g.GetErrorYlow(i), y1 = y + g.GetErrorYhigh(i);
            if (x1 < ex.lo || x0 > ex.hi || y1 < ey.lo || y0 > ey.hi) continue;   // wholly outside
            const double cx = std::clamp(x, ex.lo, ex.hi), cy = std::clamp(y, ey.lo, ey.hi);
            const double l = cx - std::max(x0, ex.lo), r = std::min(x1, ex.hi) - cx;
            const double d = cy - std::max(y0, ey.lo), u = std::min(y1, ey.hi) - cy;
            if (boxes) {
                if (l + r <= 0 || d + u <= 0) continue;
                out->SetPoint(n, cx, cy), out->SetPointError(n++, l, r, d, u);
            } else if (xIn && d + u > 0) {                                   // its vertical bar, cut
                out->SetPoint(n, cx, cy), out->SetPointError(n++, 0.0, 0.0, d, u);
            } else if (yIn && l + r > 0) {                                   // its horizontal bar, cut
                out->SetPoint(n, cx, cy), out->SetPointError(n++, l, r, 0.0, 0.0);
            }
        }
        if (!n) return;
        out->SetLineColor(g.GetLineColor()), out->SetLineWidth(g.GetLineWidth()), out->SetLineStyle(g.GetLineStyle());
        out->SetFillColor(g.GetFillColor()), out->SetFillStyle(g.GetFillStyle());
        out->SetMarkerSize(0), out->SetMarkerColor(g.GetLineColor());
        out->Draw(option);
    }

    // A histogram's error band (E2) as boxes, for `reaching`.
    inline TGraphAsymmErrors* boxesOf(const TH1D& h, Keep& keep) {
        auto* g = keep.hold(new TGraphAsymmErrors());
        int n = 0;
        for (int b = 1; b <= h.GetNbinsX(); ++b) {
            const double x = h.GetBinCenter(b), w = 0.5 * h.GetBinWidth(b), e = h.GetBinError(b);
            g->SetPoint(n, x, h.GetBinContent(b)), g->SetPointError(n++, w, w, e, e);
        }
        g->SetFillColor(h.GetFillColor()), g->SetFillStyle(h.GetFillStyle()), g->SetLineWidth(0);
        return g;
    }

    // ── the look: src/Apps/Paint/base.toml (rivet-mkhtml's), as merged for the page ─────────
    //
    // Sizes in the style are points of the page (size, in inches); here they become pixels at the
    // style's dpi. Text is sized in pixels (ROOT's precision 3), so both pads share one text size.

    // A width in points as ROOT's line width: whole pixels at the PNG's dpi, or, for PDF and EPS (`vector`),
    // tenths of a point, which `lineScale` makes ROOT's vector writers draw as points (they stroke 0.25 pt per
    // unit per unit of gStyle's LineScalePS). ROOT's widths are whole numbers, and above 99 a graph draws an
    // exclusion zone: a vector width is at most 9.9 pt.
    struct Look {
        static constexpr double tenth = 0.1;
        static constexpr float lineScale = static_cast<float>(4 * tenth);
        const Style& s;
        bool vector;
        double px, title, labels, legend, header, tick;   // pixels per point; the rest in pixels
        int width, frame, font;
        Look(const Style& style, bool vectorFormats)
            : s(style), vector(vectorFormats), px(style.px()), title(style.title * px), labels(style.labels * px),
              legend(style.legend * px), header(style.header * px), tick(style.tick * px), width(line(style.lineWidth)),
              frame(line(style.frameWidth)), font(style.fontCode()) {}
        int line(double points) const {
            const double units = vector ? points / tenth : points * px;
            return std::clamp(static_cast<int>(std::lround(units)), 1, vector ? 99 : 1000);
        }
        float marker() const { return static_cast<float>(s.markerSize * px / 8.0); }   // ROOT's size 1 is 8 px
    };

    struct Frame {                                        // a pad in pixels, its margins in NDC
        double w, h, l, r, b, t;
        double fw() const { return w * (1 - l - r); }
        double fh() const { return h * (1 - b - t); }
    };

    inline void style(TH1F* frame, const Look& look, const Frame& f, bool xText) {
        TAxis* ax = frame->GetXaxis();
        TAxis* ay = frame->GetYaxis();
        for (TAxis* a : {ax, ay}) {
            a->SetTitleFont(look.font), a->SetLabelFont(look.font);
            a->SetTitleSize(look.title), a->SetLabelSize(look.labels);
            a->CenterTitle(!look.s.atEnds);
        }
        ax->SetTickLength(look.tick / f.fh()), ay->SetTickLength(look.tick / f.fw());
        ax->SetLabelOffset(look.s.labelOffset * look.px / f.h), ay->SetLabelOffset(look.s.labelOffset * look.px / f.w);
        ax->SetTitleOffset(look.s.titleOffsetX), ay->SetTitleOffset(look.s.titleOffsetY);
        if (!xText) ax->SetLabelSize(0), ax->SetTitleSize(0);
        if (look.s.ticksX) ax->SetNdivisions(look.s.ticksX + 100 * 5);    // axes.x.ticks: at most N, 5 minor between
        if (look.s.ticksY) ay->SetNdivisions(look.s.ticksY + 100 * 5);
        for (TAxis* a : {ax, ay}) a->SetAxisColor(kBlack, 0.0);   // drawn by axesOver, at axes.frame_width
    }

    // axes.grid's colours (palettes.toml's [grid], mpl's too) and width: the major lines a light grey, the minor
    // lighter, at 0.5 pt.
    inline const char* gridMajor() { return gridColour("major").c_str(); }
    inline const char* gridMinor() { return gridColour("minor").c_str(); }
    constexpr double gridWidth = 0.5;

    // The minor ticks' places on one axis, as ROOT puts them: on a linear axis its divisions' N2 between the majors
    // THLimitsFinder lays (the majors left out), on a log axis 2 to 9 of each decade.
    inline std::vector<double> minorTicks(double lo, double hi, int divisions, bool log) {
        std::vector<double> out;
        if (log) {
            if (!(lo > 0)) return out;
            for (int e = static_cast<int>(std::floor(std::log10(lo))); e <= static_cast<int>(std::ceil(std::log10(hi))); ++e)
                for (int k = 2; k <= 9; ++k)
                    if (const double v = k * std::pow(10.0, e); v > lo && v < hi) out.push_back(v);
            return out;
        }
        const int n1 = std::abs(divisions) % 100, n2 = (std::abs(divisions) / 100) % 100;
        if (n1 <= 0 || n2 <= 1) return out;
        double low = 0, high = 0, width = 0;
        int n = 0;
        THLimitsFinder::Optimize(lo, hi, n1, low, high, n, width, "");
        const double step = width / n2;
        for (long k = static_cast<long>(std::floor((lo - low) / step)); low + k * step < hi; ++k)
            if (const double v = low + k * step; v > lo && k % n2 != 0) out.push_back(v);
        return out;
    }

    // axes.grid on one pad, under what is drawn after it: ROOT's own grid at the major ticks, and for "both" a line
    // at each minor tick.
    // On a symlog or logit axis (`sx`, `sy`; `x` and `y` the drawn, transformed ranges) the lines are at its own ticks.
    inline void grid(TPad* pad, TH1* frame, Range x, Range y, const Look& look, Keep& keep, const Scale& sx = {},
                     const Scale& sy = {}) {
        if (look.s.grid == "none") return;
        gStyle->SetGridColor(TColor::GetColor(gridMajor())), gStyle->SetGridStyle(1);
        gStyle->SetGridWidth(static_cast<Width_t>(look.line(gridWidth)));
        pad->SetGridx(!sx.transformed()), pad->SetGridy(!sy.transformed());
        auto across = [&](double ax, double ay, double bx, double by, const char* colour) {
            auto* l = keep.hold(new TLine(ax, ay, bx, by));
            l->SetLineColor(TColor::GetColor(colour)), l->SetLineWidth(static_cast<Width_t>(look.line(gridWidth)));
            l->Draw();
        };
        const bool both = look.s.grid == "both";
        for (const auto& [s, isX] : {std::pair<const Scale&, bool>{sx, true}, {sy, false}}) {
            const Range r = isX ? x : y;
            std::vector<std::pair<double, const char*>> at;
            if (s.transformed()) {
                const Ticks t = ticksOf(s, s.from(r.lo), s.from(r.hi));
                for (double v : t.major) at.emplace_back(s.to(v), gridMajor());
                if (both)
                    for (double v : t.minor) at.emplace_back(s.to(v), gridMinor());
            } else if (both) {
                TAxis* a = isX ? frame->GetXaxis() : frame->GetYaxis();
                for (double v : minorTicks(r.lo, r.hi, a->GetNdivisions(), isX ? pad->GetLogx() : pad->GetLogy()))
                    at.emplace_back(v, gridMinor());
            }
            for (const auto& [v, colour] : at)
                isX ? across(v, y.lo, v, y.hi, colour) : across(x.lo, v, x.hi, v, colour);
        }
    }

    // A symlog or logit axis (axes.<axis>.scale): the frame's own axis is linear in the transformed coordinates, so its labels
    // are hidden (unseen, they hold the title's place) and its ticks left out (axesOver's `bare`), and they are drawn
    // here at the transformed places of round values (ticksOf): inward, on the far side too with
    // axes.ticks_all_sides, labelled where `labelled` (a main pad over a ratio pad leaves x to the ratio pad).
    inline void scaledAxis(TVirtualPad* pad, TAxis* axis, bool isX, const Scale& s, const Frame& f, const Look& look,
                           Keep& keep, bool labelled) {
        axis->SetLabelColor(kBlack, 0.0);
        pad->cd();
        pad->Update();
        const bool logOther = isX ? pad->GetLogy() : pad->GetLogx();
        auto value = [](double u, bool log) { return log ? std::pow(10.0, u) : u; };
        const double u0 = isX ? pad->GetUxmin() : pad->GetUymin(), u1 = isX ? pad->GetUxmax() : pad->GetUymax();
        const double o0 = isX ? pad->GetUymin() : pad->GetUxmin(), o1 = isX ? pad->GetUymax() : pad->GetUxmax();
        const double across = isX ? f.fh() : f.fw();                    // the frame across the axis, in pixels
        const Ticks t = ticksOf(s, s.from(u0), s.from(u1));
        auto tick = [&](double v, double length) {
            const double u = s.to(v), frac = length / across;
            for (bool far : {false, true}) {
                if (far && !look.s.allSides) continue;
                const double a = far ? o1 : o0, b = far ? o1 - frac * (o1 - o0) : o0 + frac * (o1 - o0);
                auto* l = keep.hold(isX ? new TLine(u, value(a, logOther), u, value(b, logOther))
                                        : new TLine(value(a, logOther), u, value(b, logOther), u));
                l->SetLineColor(kBlack), l->SetLineWidth(static_cast<Width_t>(look.frame));
                l->Draw();
            }
        };
        for (double v : t.major) tick(v, look.tick);
        for (double v : t.minor) tick(v, 0.5 * look.tick);
        if (!labelled) return;
        for (double v : t.major) {
            const double at = (s.to(v) - u0) / (u1 - u0);
            const double nx = isX ? f.l + at * (1 - f.l - f.r) : f.l - look.s.labelOffset * look.px / f.w;
            const double ny = isX ? f.b - look.s.labelOffset * look.px / f.h : f.b + at * (1 - f.b - f.t);
            auto* l = keep.hold(new TLatex(nx, ny, tickLabel(s, v).c_str()));
            l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(look.labels), l->SetTextAlign(isX ? 23 : 32);
            l->Draw();
        }
    }

    // Whether the main pad's lowest y label stands within one label's height of a joined ratio pad, where the
    // ratio's top label is: its first decade on a log axis, its first tick of ROOT's own choice (510 divisions) else.
    inline bool atJoint(Range y, bool logy, const Look& look, const Frame& f) {
        double at = 0;
        if (logy) {
            if (!(y.lo > 0)) return false;
            at = (std::ceil(std::log10(y.lo) - 1e-9) - std::log10(y.lo)) / (std::log10(y.hi) - std::log10(y.lo));
        } else {
            double low = 0, high = 0, width = 0;
            int n = 0;
            THLimitsFinder::Optimize(y.lo, y.hi, 10, low, high, n, width, "");
            const double first = low < y.lo - 1e-9 * (y.hi - y.lo) ? low + width : low;
            at = (first - y.lo) / (y.hi - y.lo);
        }
        return at * f.fh() < look.labels;
    }

    // The pad's axis lines and ticks at axes.frame_width. ROOT draws an axis's line and ticks at width 1 whatever is
    // set (its TGaxis has no width of its own), so `style` hides them (alpha 0) and this draws them again over the
    // pad, unlabelled, from the frame's own axes: their divisions, tick lengths and log scales, inward on each side,
    // and on the top and right too with axes.ticks_all_sides. ROOT's labels and titles stay. Positions are values, as
    // a log pad takes them.
    inline void axesOver(TVirtualPad* pad, TH1* frame, const Look& look, Keep& keep, bool bareX = false, bool bareY = false) {
        pad->cd();
        pad->Update();
        const bool logx = pad->GetLogx(), logy = pad->GetLogy();
        auto value = [](double u, bool log) { return log ? std::pow(10.0, u) : u; };
        const double x0 = value(pad->GetUxmin(), logx), x1 = value(pad->GetUxmax(), logx);
        const double y0 = value(pad->GetUymin(), logy), y1 = value(pad->GetUymax(), logy);
        auto line = [&](double ax, double ay, double bx, double by, double w0, double w1, TAxis* a, std::string opt) {
            auto* g = keep.hold(new TGaxis(ax, ay, bx, by, w0, w1, a->GetNdivisions(), opt.c_str()));
            // not ImportAxisAttributes: it would share the axis's changed labels (ChangeLabel), freed by both
            g->SetTickSize(a->GetTickLength()), g->SetLabelSize(0), g->SetTitle("");
            g->SetLineColor(kBlack), g->SetLineWidth(static_cast<Width_t>(look.frame));
            g->Draw();
        };
        TAxis* ax = frame->GetXaxis();
        TAxis* ay = frame->GetYaxis();
        const std::string gx = logx ? "USG" : "US", gy = logy ? "USG" : "US";   // S: the ticks take the axis tick length
        if (!bareX) line(x0, y0, x1, y0, x0, x1, ax, gx);                 // bare: a symlog or logit axis (scaledAxis)
        if (!bareY) line(x0, y0, x0, y1, y0, y1, ay, gy);
        if (look.s.allSides && !bareX) line(x0, y1, x1, y1, x0, x1, ax, gx + "-");
        if (look.s.allSides && !bareY) line(x1, y0, x1, y1, y0, y1, ay, gy + "+");
    }

    // How one curve is drawn: its colour (at its line's alpha: its line, bars, markers and legend "+"), ROOT line style
    // and width in ROOT's unit; its fill and band.
    struct Pen {
        int colour, line, width;
        std::string fill = "none";                        // none | zero | axis
        int fillColour = 0;
        double fillAlpha = 0, bandAlpha = 0;
        Rgba own{0, std::nullopt};                         // its colour as written: a shading's from it takes its alpha
    };

    // Each curve's pen (V67): its own colour, line and width where its source gives them; the others
    // take the palette in turn, as mkhtml's curves without a LineColor take its colour cycle, and curves.lines'
    // style, the next each time the palette wraps (mkhtml's LineProperties: five curves solid, the sixth dashed).
    inline std::vector<Pen> pens(const std::vector<Source>& sources, const Look& look) {
        static const std::map<std::string, int> lines{{"", 1}, {"solid", 1}, {"dashed", 2}, {"dotted", 3}, {"dashdot", 4}};
        std::vector<Pen> out;
        size_t next = 0;
        const size_t n = look.s.palette.size();
        for (const Source& s : sources) {
            std::string line = look.s.lines.front();
            if (s.colour.empty()) line = look.s.lines[(next / n) % look.s.lines.size()];
            const Style& st = look.s;
            const Rgba c = rgba(s.colour.empty() ? st.palette[next++ % n] : s.colour);
            const Rgba f = s.fillColour.empty() ? c : rgba(s.fillColour);
            const int w = s.width > 0 ? look.line(s.width) : look.width;
            out.push_back({tinted(c.index, alphaOf(s.alpha, st, "curves.alpha", st.curveAlpha, c, 1.0)),
                           lines.at(s.line.empty() ? line : s.line), w, s.fill.empty() ? st.fill : s.fill, f.index,
                           alphaOf(s.fillAlpha, st, "curves.fill_alpha", st.fillAlpha, f, st.fillAlpha),
                           alphaOf(-1, st, "curves.band_alpha", st.bandAlpha, c, st.bandAlpha), c});
        }
        return out;
    }

    // The shading between two curves on the same bins: per run of bins finite in both, `a`'s steps and `b`'s back.
    // On a log axis a value below `floor` (the frame's bottom) is taken at it.
    inline void between(const Series& a, const Series& b, int colourIndex, double alpha, bool logy, double floor, Keep& keep) {
        if (!sameBinning(a, b)) throw std::runtime_error("a fill_between's two curves are binned differently");
        Series both = a;
        for (size_t i = 0; i < both.size(); ++i)
            if (!std::isfinite(b.y[i])) both.y[i] = std::numeric_limits<double>::quiet_NaN();
        auto at = [&](double v) { return logy ? std::max(v, floor) : v; };
        for (const auto [i, j] : runs(both)) {
            auto* g = keep.hold(new TGraph());
            for (size_t k = i; k < j; ++k) g->SetPoint(g->GetN(), a.lo[k], at(a.y[k])), g->SetPoint(g->GetN(), a.hi[k], at(a.y[k]));
            for (size_t k = j; k-- > i;) g->SetPoint(g->GetN(), b.hi[k], at(b.y[k])), g->SetPoint(g->GetN(), b.lo[k], at(b.y[k]));
            g->SetFillColorAlpha(colourIndex, alpha), g->SetLineWidth(0);
            g->Draw("F");
        }
    }

    // A curve's fill: per run of finite bins, its steps closed down to `base` (0, or the frame's bottom), in its
    // fill colour at its alpha. Drawn before every band and line; on a log axis a bin below the base fills nothing.
    inline void fill(const Series& s, const Pen& pen, double base, bool logy, Keep& keep) {
        for (const auto [i, j] : runs(s)) {
            auto* g = keep.hold(new TGraph());
            g->SetPoint(g->GetN(), s.lo[i], base);
            for (size_t k = i; k < j; ++k) {
                const double v = logy ? std::max(s.y[k], base) : s.y[k];
                g->SetPoint(g->GetN(), s.lo[k], v), g->SetPoint(g->GetN(), s.hi[k], v);
            }
            g->SetPoint(g->GetN(), s.hi[j - 1], base);
            g->SetFillColorAlpha(pen.fillColour, pen.fillAlpha), g->SetLineWidth(0);
            g->Draw("F");
        }
    }

    // Steps per run of finite bins, with their errors as bars at the centres, a band, or nothing; or
    // (markers, V86) a marker per bin at its centre with its error bar, in the curve's colour.
    inline void curve(const Series& s, const Pen& pen, const Look& look, Keep& keep, const std::string& id,
                      bool markers = false) {
        const int colourIndex = pen.colour;
        const bool band = !s.bandLo.empty();
        if (band) {                                     // V69: the members' envelope, shaded in the curve's colour
            auto* g = keep.hold(new TGraphAsymmErrors());
            int n = 0;
            for (size_t i = 0; i < s.size(); ++i) {
                if (!std::isfinite(s.y[i]) || !std::isfinite(s.bandLo[i]) || !std::isfinite(s.bandHi[i])) continue;
                const double x = 0.5 * (s.lo[i] + s.hi[i]);
                g->SetPoint(n, x, s.y[i]);
                g->SetPointError(n++, x - s.lo[i], s.hi[i] - x, s.y[i] - s.bandLo[i], s.bandHi[i] - s.y[i]);
            }
            g->SetFillColorAlpha(colourIndex, pen.bandAlpha), g->SetLineWidth(0), g->SetMarkerSize(0);
            if (n) g->Draw("2");
            reaching(*g, keep, true, "2");
        }
        if (markers) {
            auto* g = points(s, keep, false);
            g->SetLineColor(colourIndex), g->SetLineWidth(pen.width);
            g->SetMarkerStyle(look.s.marker), g->SetMarkerColor(colourIndex), g->SetMarkerSize(look.marker());
            g->Draw(look.s.errors == "none" ? "P" : "PZ");
            if (look.s.errors != "none") reaching(*g, keep, false, "PZ");
            return;
        }
        for (TH1D* h : segments(s, keep, id)) {
            h->SetLineColor(colourIndex), h->SetLineWidth(pen.width), h->SetLineStyle(pen.line);
            h->Draw("HIST ][ SAME");                    // ][: a run does not drop to the axis at its ends
            if (look.s.errors == "band" && !band && !s.errUp.empty()) continue;   // drawn below, each way its own
            if (look.s.errors == "band" && !band) {
                auto* band = static_cast<TH1D*>(keep.hold(h->Clone()));
                band->SetFillColorAlpha(colourIndex, pen.bandAlpha), band->SetLineWidth(0), band->SetMarkerSize(0);
                band->Draw("E2 SAME");
                reaching(*boxesOf(*band, keep), keep, true, "2");
            }
        }
        if (look.s.errors == "band" && !band && !s.errUp.empty()) {      // a transformed axis: up and down differ
            auto* boxes = points(s, keep, true);
            boxes->SetFillColorAlpha(colourIndex, pen.bandAlpha), boxes->SetLineWidth(0), boxes->SetMarkerSize(0);
            boxes->Draw("2");
            reaching(*boxes, keep, true, "2");
        }
        if (look.s.errors != "bars" || band) return;   // a band curve shows its envelope, not its own errors
        auto* bars = points(s, keep, look.s.curveXBars);
        bars->SetLineColor(colourIndex), bars->SetLineWidth(pen.width), bars->SetMarkerSize(0);
        bars->SetMarkerColor(colourIndex);              // ROOT's dot marker draws at any size: the bar's colour, on it
        bars->Draw("PZ");
        reaching(*bars, keep, false, "PZ");
    }

    // The reference data's colour at its alpha (data.alpha set above base.toml, else data.colour's aa, else opaque).
    inline int dataColour(const Style& st) {
        const Rgba c = rgba(st.dataColour);
        return tinted(c.index, alphaOf(-1, st, "data.alpha", st.dataAlpha, c, 1.0));
    }

    inline void dataPoints(const Series& s, const Look& look, Keep& keep, const Series* per = nullptr) {
        const int c = dataColour(look.s);
        auto* g = points(s, keep, look.s.xBars, per);
        g->SetLineColor(c), g->SetLineWidth(look.width);
        g->SetMarkerStyle(look.s.marker), g->SetMarkerColor(c), g->SetMarkerSize(look.marker());
        g->Draw("PZ");
        reaching(*g, keep, false, "PZ");
    }

    // ── overflow marks: a curve past an explicit y_range endpoint ─────────────────────────────
    //
    // A bin of a curve (or its band) beyond an explicit y limit gets a thin line in its pen, 2 px
    // outside that frame edge, over the part of the bin within x. Curves past the same limit in the same
    // bin (the split is per shared bin: curves of other binnings are grouped apart) share its width,
    // the nearest the limit first. Where the pad has less room beyond the edge than the mark needs (a
    // ratio pad joined to the frame, `ratio.gap = 0`), the mark is drawn 2 px inside the edge instead.
    // On a log axis a value <= 0 (an empty bin) is not marked. Only curves are marked, never the data.

    struct Overflow {
        double distance;
        Pen pen;
    };

    inline double axisPosition(double value, Range range, bool logarithmic) {
        const double low = logarithmic ? std::log10(range.lo) : range.lo;
        const double high = logarithmic ? std::log10(range.hi) : range.hi;
        const double at = logarithmic ? std::log10(value) : value;
        return (at - low) / (high - low);
    }

    inline int markWidth(const Pen& pen) { return std::max(1, static_cast<int>(std::lround(0.6 * pen.width))); }

    inline void overflowMarks(const std::vector<Series>& curves, const std::vector<Pen>& pens, Range x,
                              const Frame& frame, bool logx, bool logy, std::optional<double> lower,
                              std::optional<double> upper, Keep& keep) {
        constexpr double offset = 2.0;                       // pixels from the frame edge
        struct Group { double lo, hi; bool above; std::vector<Overflow> lines; };
        std::vector<Group> groups;
        for (size_t c = 0; c < curves.size(); ++c) {
            const Series& series = curves[c];
            for (size_t i = 0; i < series.size(); ++i) {
                if (!std::isfinite(series.y[i])) continue;
                double low = series.y[i], high = series.y[i];
                if (!series.bandLo.empty()) {
                    if (std::isfinite(series.bandLo[i]) && (!logy || series.bandLo[i] > 0))
                        low = std::min(low, series.bandLo[i]);                  // a log axis: positive edges only
                    if (std::isfinite(series.bandHi[i])) high = std::max(high, series.bandHi[i]);
                }
                for (const bool above : {false, true}) {
                    const std::optional<double> limit = above ? upper : lower;
                    const double edge = above ? high : low;
                    if (!limit || (above ? edge <= *limit : edge >= *limit) || (logy && edge <= 0)) continue;
                    auto group = std::find_if(groups.begin(), groups.end(), [&](const Group& candidate) {
                        return candidate.above == above && close(candidate.lo, series.lo[i]) &&
                               close(candidate.hi, series.hi[i]);
                    });
                    if (group == groups.end()) {
                        groups.push_back({series.lo[i], series.hi[i], above, {}});
                        group = std::prev(groups.end());
                    }
                    group->lines.push_back({above ? edge - *limit : *limit - edge, pens[c]});
                }
            }
        }

        if (logx && x.lo <= 0) return;                         // a log x from 0 has no place for a mark
        for (Group& group : groups) {
            const double lo = std::max(x.lo, group.lo), hi = std::min(x.hi, group.hi);
            if (!(lo < hi) || (logx && lo <= 0)) continue;
            std::stable_sort(group.lines.begin(), group.lines.end(),
                             [](const Overflow& a, const Overflow& b) { return a.distance < b.distance; });
            int widest = 1;
            for (const Overflow& o : group.lines) widest = std::max(widest, markWidth(o.pen));
            const double room = (group.above ? frame.t : frame.b) * frame.h;          // pixels beyond the edge
            const double step = (room >= offset + 0.5 * widest ? offset : -offset) / frame.h;
            const double edge = group.above ? 1 - frame.t + step : frame.b - step;
            const double x0 = frame.l + axisPosition(lo, x, logx) * (1 - frame.l - frame.r);
            const double x1 = frame.l + axisPosition(hi, x, logx) * (1 - frame.l - frame.r);
            for (size_t i = 0; i < group.lines.size(); ++i) {
                const double left = x0 + (x1 - x0) * double(i) / group.lines.size();
                const double right = x0 + (x1 - x0) * double(i + 1) / group.lines.size();
                const Pen& pen = group.lines[i].pen;
                auto* line = keep.hold(new TLine(left, edge, right, edge));
                line->SetNDC(), line->SetLineColor(pen.colour), line->SetLineStyle(pen.line);
                line->SetLineWidth(markWidth(pen));
                line->Draw();
            }
        }
    }

    struct Entry {
        std::string label;
        int colour;
        bool data, drawn;
        int line = 1, width = 0;                      // the curve's pen (0: the style's width)
        bool marker = false;                          // drawn as markers (V86): a marker beside it, as data's
        int fillColour = -1;                          // a filled curve: a box under its line; -1: none
        double fillAlpha = 0;
        bool box = false;                             // a fill_between's: its box alone
    };

    // mkhtml's legend: no frame, the title as its header, and a "+" beside each entry — on the right
    // of right-aligned text, on the left of left-aligned text. Data come first, as in mkhtml. A
    // corner is inset from the frame's; [x, y] places the top-right corner in fractions of the frame.
    struct Placed {
        std::string chosen;                              // legend.position "auto" or "best": where main.cc put it
    };

    // V185: a legend outside the frame. A text's width is guessed from its visible characters (TLatex's
    // #commands, braces, ^ and _ left out) at half the text size each, as "best" guesses it.
    inline size_t visible(const std::string& text) {
        size_t n = 0;
        for (size_t i = 0; i < text.size(); ++i) {
            if (text[i] == '#') {
                while (i + 1 < text.size() && std::isalpha(static_cast<unsigned char>(text[i + 1]))) ++i;
                continue;
            }
            if (text[i] == '{' || text[i] == '}' || text[i] == '^' || text[i] == '_') continue;
            if ((static_cast<unsigned char>(text[i]) & 0xC0) == 0x80) continue;          // a UTF-8 continuation byte
            ++n;
        }
        return n;
    }

    // legend.position = "best": of the four named corners, the one whose legend box covers the fewest drawn points
    // (each bin's centre at its value), ties to the first of top-right, top-left, bottom-right, bottom-left. Chosen
    // with the ranges, before the page is drawn, so the ranges hand it to the other backends as "auto"'s place is:
    // the box and the frame in points, the frame as the margins leave it (a ratio page's main pad by ratio.heights).
    // The box's width is a guess from the longest text, at half the legend's size a character.
    inline std::string bestLegend(const std::vector<const Series*>& drawn, Range x, Range y, bool logx, bool logy,
                                  const Style& s, const std::string& title, const std::vector<std::string>& labels,
                                  bool ratio) {
        const double fw = s.width * 72.0 * (1 - s.left - s.right);
        const double fh = s.height * 72.0 * (1 - s.top - s.bottom) * (ratio ? s.mainHeight / (s.mainHeight + s.ratioHeight) : 1.0);
        size_t longest = title.size();
        for (const auto& l : labels) longest = std::max(longest, l.size());
        const double width = (s.symbol + s.gap + 0.5 * double(longest) * s.legend) / fw;
        const double height = (double(labels.size()) + (title.empty() ? 0.0 : 1.0)) * s.spacing * s.legend / fh;
        const double ix = s.insetX / fw, iy = s.insetY / fh;
        auto at = [](double v, Range r, bool log) {
            return log ? (std::log10(v) - std::log10(r.lo)) / (std::log10(r.hi) - std::log10(r.lo)) : (v - r.lo) / (r.hi - r.lo);
        };
        std::vector<std::pair<double, double>> points;
        for (const Series* series : drawn)
            for (size_t i = 0; i < series->size(); ++i) {
                const double xc = 0.5 * (series->lo[i] + series->hi[i]), v = series->y[i];
                if (!std::isfinite(v) || (logy && v <= 0) || (logx && xc <= 0)) continue;
                points.push_back({at(xc, x, logx), at(v, y, logy)});
            }
        std::string chosen = "top-right";
        size_t fewest = std::numeric_limits<size_t>::max();
        for (const std::string option : {"top-right", "top-left", "bottom-right", "bottom-left"}) {
            const bool r = option.find("right") != std::string::npos, t = option.find("top") != std::string::npos;
            const double x1 = r ? 1 - ix : ix + width, x0 = x1 - width;
            const double y1 = t ? 1 - iy : iy + height, y0 = y1 - height;
            const size_t n = std::count_if(points.begin(), points.end(), [&](const auto& p) {
                return p.first >= x0 && p.first <= x1 && p.second >= y0 && p.second <= y1; });
            if (n < fewest) fewest = n, chosen = option;
        }
        return chosen;
    }

    struct LegendBox {                                   // pixels; its entries in columns, filled row by row
        double w = 0, h = 0, entry = 0, columnGap = 0;
        size_t columns = 1;
    };

    // The legend's box: one column beside the frame (out-left, out-right), or as many as fit `across` pixels
    // above or below it (out-top, out-bottom).
    inline LegendBox legendBox(const std::string& title, const std::vector<std::string>& labels, const Look& look,
                               double across = 0) {
        const Style& s = look.s;
        LegendBox box;
        size_t longest = 0;
        for (const auto& l : labels) longest = std::max(longest, visible(l));
        box.entry = (s.symbol + s.gap) * look.px + 0.5 * double(longest) * look.legend;
        box.columnGap = 1.5 * look.legend;
        const size_t n = std::max<size_t>(labels.size(), 1);
        if (across > 0)
            box.columns = std::clamp<size_t>(static_cast<size_t>((across + box.columnGap) / (box.entry + box.columnGap)), 1, n);
        const size_t rows = (n + box.columns - 1) / box.columns;
        const double header = title.empty() ? 0.0 : s.spacing * look.header;
        box.w = std::max(double(box.columns) * box.entry + double(box.columns - 1) * box.columnGap,
                         0.5 * double(visible(title)) * look.header);
        box.h = header + double(rows) * s.spacing * look.legend;
        return box;
    }

    inline void legend(const std::string& title, const std::vector<Entry>& entries, const Look& look, const Frame& f,
                       Keep& keep, const Placed& under = {}, const LegendBox* box = nullptr) {
        const Style& s = look.s;
        const std::string corner = s.corner == "auto" || s.corner == "best" ? under.chosen : s.corner;
        size_t longest = title.size();                // a guess at its width, from the longest text
        for (const auto& e : entries) longest = std::max(longest, e.label.size());
        const double width = (s.symbol + s.gap) * look.px / f.w + 0.5 * longest * look.legend / f.w;
        const bool outside = s.outside() && box != nullptr;      // V185: `f` is then the page, its margins the frame's
        const bool right = outside ? corner == "out-left" : corner.find("right") != std::string::npos;
        const bool top = corner.find("top") != std::string::npos;
        const double dy = s.spacing * look.legend / f.h, sw = s.symbol * look.px / f.w, gap = s.gap * look.px / f.w;
        const double ix = s.insetX * look.px / f.w, iy = s.insetY * look.px / f.h;
        size_t rows = 1;                                                                // #splitline{a}{b}: two
        for (auto at = title.find("#splitline"); at != std::string::npos; at = title.find("#splitline", at + 1)) ++rows;
        const double first = title.empty() ? 0.0 : rows * s.spacing * look.header / f.h;   // the header's pitch
        const double height = first + static_cast<double>(entries.size()) * dy;
        const size_t columns = outside ? box->columns : 1;
        const double step = outside ? (box->entry + box->columnGap) / f.w : 0.0;        // from a column to the next
        double x0, yTop;                                                                // the outer edge, the top
        if (outside) {
            if (corner == "out-right") x0 = 1 - f.r + ix, yTop = 1 - f.t;
            else if (corner == "out-left") x0 = ix + box->w / f.w, yTop = 1 - f.t;
            else if (corner == "out-top") x0 = f.l, yTop = 1 - f.t + iy + box->h / f.h;
            else x0 = f.l, yTop = iy + box->h / f.h;                                    // out-bottom
        } else if (s.placed) {
            x0 = f.l + s.atX * (1 - f.l - f.r), yTop = f.b + s.atY * (1 - f.b - f.t);
        } else {                                     // a corner, or (auto) the middle of an edge or the frame
            const bool across = corner == "top-center" || corner == "center" || corner == "bottom-center";
            const bool middle = corner == "middle-left" || corner == "center" || corner == "middle-right";
            size_t shown = visible(title);             // centred: its width from the characters drawn (TLatex's
            for (const auto& e : entries) shown = std::max(shown, visible(e.label));   // commands left out)
            const double drawnWidth = (s.symbol + s.gap) * look.px / f.w + 0.5 * double(shown) * look.legend / f.w;
            x0 = right ? 1 - f.r - ix : across ? f.l + 0.5 * (1 - f.l - f.r) - 0.5 * drawnWidth : f.l + ix;
            yTop = top ? 1 - f.t - iy : middle ? f.b + 0.5 * (1 - f.b - f.t) + 0.5 * height : f.b + iy + height;
        }
        auto text = [&](double x, double at, const std::string& t, int align, double size) {
            auto* l = keep.hold(new TLatex(x, at, t.c_str()));
            l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(size), l->SetTextAlign(align), l->Draw();
        };
        auto line = [&](double x1, double y1, double x2, double y2, int colourIndex, int style = 1, int width = 0) {
            auto* l = keep.hold(new TLine(x1, y1, x2, y2));
            l->SetNDC(), l->SetLineColor(colourIndex), l->SetLineWidth(width ? width : look.width), l->SetLineStyle(style);
            l->Draw();
        };
        if (!title.empty()) text(x0, yTop - 0.5 * first, title, right ? 32 : 12, look.header);
        for (size_t k = 0; k < entries.size(); ++k) {
            const Entry& e = entries[k];
            const size_t column = k % columns;
            const double y = yTop - first - (0.5 + double(k / columns)) * dy;          // its row's middle
            const double xe = x0 + double(column) * step;                               // this column's outer edge
            const double s1 = right ? xe - sw : xe, s2 = right ? xe : xe + sw, xc = 0.5 * (s1 + s2);
            if (e.box) {
                auto* b = keep.hold(new TPave(s1, y - 0.35 * dy, s2, y + 0.35 * dy, 0, "NDC"));
                b->SetFillColorAlpha(e.fillColour, e.fillAlpha), b->SetLineWidth(0), b->Draw();
            } else if (e.drawn) {
                if (e.fillColour >= 0) {
                    auto* b = keep.hold(new TPave(s1, y - 0.35 * dy, s2, y + 0.35 * dy, 0, "NDC"));
                    b->SetFillColorAlpha(e.fillColour, e.fillAlpha), b->SetLineWidth(0), b->Draw();
                }
                line(s1, y, s2, y, e.colour, e.line, e.width);   // the curve's line; the bar stays solid
                line(xc, y - 0.4 * dy, xc, y + 0.4 * dy, e.colour);
                if (e.data || e.marker) {
                    auto* m = keep.hold(new TMarker(xc, y, s.marker));
                    m->SetNDC(), m->SetMarkerColor(e.colour), m->SetMarkerSize(look.marker()), m->Draw();
                }
            }
            text(right ? s1 - gap : s2 + gap, y, e.label, right ? 32 : 12, look.legend);
        }
    }

    struct RatioRange {
        double lo, hi;
    };

    // The ratio pad shows at least the style's range, widened to the ratios drawn, within its limits:
    // a curve far from the reference (another beam energy against the data) is on the pad, one wild
    // bin cannot flatten it.
    inline RatioRange ratioRange(const std::vector<std::pair<size_t, Series>>& ratios, Range x, const Style& s) {
        double lo = s.rangeLo, hi = s.rangeHi;
        for (const auto& [c, r] : ratios)
            for (size_t i = 0; i < r.size(); ++i)
                if (std::isfinite(r.y[i]) && r.hi[i] > x.lo && r.lo[i] < x.hi)
                    lo = std::min(lo, 0.9 * (r.y[i] - r.err[i])), hi = std::max(hi, 1.1 * (r.y[i] + r.err[i]));
        return {std::max(lo, s.limitLo), std::min(hi, s.limitHi)};
    }

    // output.background: the canvas's fill, its alpha the colour's aa; "none" fills nothing. Pads and the frame are never
    // filled, so it shows through them.
    inline double backgroundAlpha(const Style& st) {
        return st.background == "none" ? 0.0 : rgba(st.background).alpha.value_or(1.0);
    }
    inline void background(TCanvas& canvas, const Style& st) {
        if (st.background == "none") return canvas.SetFillStyle(0);
        const Rgba c = rgba(st.background);
        canvas.SetFillStyle(1001), canvas.SetFillColorAlpha(c.index, c.alpha.value_or(1.0));
    }

    // An 8-bit RGBA PNG, rows top first.
    inline void writeRgba(const std::string& path, unsigned w, unsigned h, const std::vector<unsigned char>& rgba) {
        FILE* f = std::fopen(path.c_str(), "wb");
        if (!f) throw std::runtime_error("cannot write " + path);
        png_structp png = png_create_write_struct(PNG_LIBPNG_VER_STRING, nullptr, nullptr, nullptr);
        png_infop info = png ? png_create_info_struct(png) : nullptr;
        if (!info || setjmp(png_jmpbuf(png))) {
            png_destroy_write_struct(&png, info ? &info : nullptr), std::fclose(f);
            throw std::runtime_error("cannot write " + path + " (libpng)");
        }
        png_init_io(png, f);
        png_set_IHDR(png, info, w, h, 8, PNG_COLOR_TYPE_RGBA, PNG_INTERLACE_NONE, PNG_COMPRESSION_TYPE_DEFAULT,
                     PNG_FILTER_TYPE_DEFAULT);
        png_write_info(png, info);
        for (unsigned y = 0; y < h; ++y) png_write_row(png, rgba.data() + size_t(y) * w * 4);
        png_write_end(png, nullptr);
        png_destroy_write_struct(&png, &info), std::fclose(f);
    }

    // A PNG over a background that is not opaque: ROOT writes RGB only, so the page is drawn on white and on black,
    // and each pixel's ink is what differs (alpha 1 − (white − black) / 255, its colour black / alpha), laid over the
    // background at its alpha (none for "none").
    inline void savePngWithAlpha(TCanvas& canvas, const std::string& path, const Style& st) {
        std::unique_ptr<TImage> white(TImage::Create()), black(TImage::Create());     // ROOT's TASImage, as a plugin
        if (!white || !black) throw std::runtime_error("ROOT has no TImage to draw " + path + " with alpha");
        canvas.SetFillStyle(1001), canvas.SetFillColor(kWhite), canvas.Modified(), canvas.Update(), white->FromPad(&canvas);
        canvas.SetFillColor(kBlack), canvas.Modified(), canvas.Update(), black->FromPad(&canvas);
        background(canvas, st), canvas.Modified(), canvas.Update();
        const double under = backgroundAlpha(st);
        double bg[3] = {0, 0, 0};
        if (st.background != "none") {
            const TColor* c = gROOT->GetColor(rgba(st.background).index);
            bg[0] = 255 * c->GetRed(), bg[1] = 255 * c->GetGreen(), bg[2] = 255 * c->GetBlue();
        }
        const unsigned w = white->GetWidth(), h = white->GetHeight();
        const UInt_t* pw = white->GetArgbArray();
        const UInt_t* pk = black->GetArgbArray();
        std::vector<unsigned char> out(size_t(w) * h * 4);
        for (size_t i = 0; i < size_t(w) * h; ++i) {
            const double shift[3] = {16, 8, 0};
            double ink[3], spread = 0;
            for (int k = 0; k < 3; ++k) {
                const int s = static_cast<int>(shift[k]);
                const double on = (pw[i] >> s) & 255, off = (pk[i] >> s) & 255;
                ink[k] = off, spread += on - off;
            }
            const double a = std::clamp(1 - spread / (3 * 255.0), 0.0, 1.0);        // the ink's own alpha
            const double total = a + under * (1 - a);
            for (int k = 0; k < 3; ++k) {
                const double colour = total > 0 ? (ink[k] + bg[k] * under * (1 - a)) / total : 0;   // ink is premultiplied
                out[4 * i + k] = static_cast<unsigned char>(std::clamp(std::lround(colour), 0L, 255L));
            }
            out[4 * i + 3] = static_cast<unsigned char>(std::lround(255 * total));
        }
        writeRgba(path, w, h, out);
    }

    // One page into one format: a PNG over a background that is not opaque with its alpha, else ROOT's own writer.
    inline void save(TCanvas& canvas, const std::string& output, const std::string& format, const Style& st) {
        const std::string path = output + "." + format;
        if (format == "png" && backgroundAlpha(st) < 1) savePngWithAlpha(canvas, path, st);
        else canvas.SaveAs(path.c_str());
    }

    // A page's formats in two kinds, each drawn once with its line widths in its own unit (Look): PNG and SVG in
    // pixels (an SVG's strokes are in its canvas's pixels, and ROOT's SVG writer ignores the line scale), PDF and EPS
    // in tenths of a point. An unknown format is refused.
    inline std::pair<std::vector<std::string>, std::vector<std::string>> formatKinds(const Page& page) {
        std::vector<std::string> raster, vector;
        for (const auto& format : page.formats) {
            if (format != "pdf" && format != "png" && format != "svg" && format != "eps")
                throw std::runtime_error("format must be pdf, png, svg or eps, not '" + format + "'");
            (format == "png" || format == "svg" ? raster : vector).push_back(format);
        }
        return {raster, vector};
    }

    // ROOT's settings for one pass: its vector writers' line scale, and the frame's width for the frame, the axes and
    // their ticks (drawn with the frame histogram's width, gStyle's) and any line not given its own.
    inline void lineSettings(const Look& look) {
        gStyle->SetLineScalePS(look.vector ? Look::lineScale : 3.0f);
        const auto frame = static_cast<Width_t>(look.frame);
        gStyle->SetFrameLineWidth(frame), gStyle->SetLineWidth(frame), gStyle->SetHistLineWidth(frame);
    }

    // `curves`, `data`, `x` and `y` as drawn (on a symlog or logit axis, transformed); `plain` and `plainData` the same
    // on a transformed x only, for the ratio pad, whose values are the curves' own.
    inline void drawAs(const Page& page, std::vector<Series>& curves, Series* data, const std::vector<Series>& plain,
                       const Series* plainData, Range x, YRange y, const std::vector<std::string>& formats, bool vector,
                       const std::string& legendAt) {
        const Style& st = page.style;
        const bool palatino = fontSlots(st);            // before any text is measured
        gROOT->SetBatch(kTRUE);
        gStyle->SetOptStat(0), gStyle->SetOptTitle(0), gStyle->SetEndErrorSize(0);
        gStyle->SetPaperSize(static_cast<float>(st.width * 2.54), static_cast<float>(st.height * 2.54));   // cm
        const Look look(st, vector);
        lineSettings(look);
        Keep keep;
        const int W = st.pixelsWide(), H = st.pixelsHigh();
        gStyle->SetFrameFillStyle(0);                  // the background shows through the frame
        TCanvas canvas("paint", page.name.c_str(), W, H);
        canvas.SetCanvasSize(W, H);
        background(canvas, st);

        // titles above the frame (V51): the corner line, then the main title over it; the top margin
        // grows by what they need, so a page without them is unchanged
        const Titles& T = page.titles;
        const bool corners = !T.topLeft.empty() || !T.topRight.empty(), main = !T.topCenter.empty();
        const double cornerH = 1.5 * st.cornerTitle * look.px, mainH = 1.6 * st.pageTitle * look.px;
        const double topMargin = st.top + ((corners ? cornerH : 0.0) + (main ? mainH : 0.0)) / H;

        // V160: labels under the bins (a statistic figure's points), upright: the bottom margin grows to fit
        const bool named = !page.xLabels.empty() && !page.ratio;
        size_t longest = 0;
        for (const auto& l : page.xLabels) longest = std::max(longest, l.size());
        const double bottomMargin = st.bottom + (named ? 0.42 * double(longest) * look.labels / H : 0.0);

        // V185: a legend outside the frame takes its room from the frame's side of the page
        std::vector<std::string> labels;
        if (data) labels.push_back(data->label);
        for (const Series& c : curves) labels.push_back(c.label + (std::any_of(c.y.begin(), c.y.end(), [](double v) {
                                                                      return std::isfinite(v); }) ? "" : " (no entries)"));
        for (const Between& b : page.between)
            if (!b.label.empty()) labels.push_back(b.label);
        double left = st.left, right = st.right, high = topMargin, low = page.ratio ? st.bottom : bottomMargin;
        double beside = 0;                             // what an out-right legend takes past the frame's right edge
        LegendBox box;
        if (st.outside()) {
            const double ix = st.insetX * look.px, iy = st.insetY * look.px;
            if (st.corner == "out-right" || st.corner == "out-left") {
                box = legendBox(page.legendHeader, labels, look);
                (st.corner == "out-right" ? right : left) += (box.w + 2 * ix) / W;
                if (st.corner == "out-right") beside = (box.w + 2 * ix) / W;
            } else {
                box = legendBox(page.legendHeader, labels, look, W * (1 - left - right));
                (st.corner == "out-top" ? high : low) += (box.h + 2 * iy) / H;
            }
        }

        // the right titles, turned 270° in a column past the frame and an out-right legend: the right margin grows
        // by the column (half text.side, then its text), so a page without them is unchanged
        const bool sided = T.right(page.ratio);
        const double sideGap = 0.5 * st.side * look.px, sideRoom = sided ? (sideGap + 1.2 * st.side * look.px) / W : 0.0;
        right += sideRoom;

        // with a ratio, the axes between the margins split by ratio.heights, ratio.gap points apart (V185)
        Frame ft{double(W), double(H), left, right, low, high}, fb{};
        TPad* top = &canvas;
        TPad* bottom = nullptr;
        double gapped = 0, split = 0;
        if (page.ratio) {
            gapped = st.ratioGap * look.px / H;
            const double room = 1 - high - low - gapped;
            split = low + room * st.ratioHeight / (st.mainHeight + st.ratioHeight) + 0.5 * gapped;
            top = new TPad("top", "", 0, split, 1, 1);                         // the canvas owns its pads
            bottom = new TPad("bottom", "", 0, 0, 1, split);
            ft = {double(W), H * (1 - split), left, right, 0.5 * gapped / (1 - split), high / (1 - split)};
            fb = {double(W), H * split, left, right, low / split, 0.5 * gapped / split};
            bottom->SetMargin(fb.l, fb.r, fb.b, fb.t);
            for (TPad* p : {top, bottom}) p->SetFillStyle(0), p->SetBorderMode(0), p->Draw();
        }
        top->SetMargin(ft.l, ft.r, ft.b, ft.t);
        for (TPad* p : {top, bottom})
            if (p) p->SetTickx(st.allSides), p->SetTicky(st.allSides), p->SetLogx(page.logx);

        top->cd();
        top->SetLogy(page.logy);
        TH1F* frame = top->DrawFrame(x.lo, y.lo, x.hi, y.hi);
        style(frame, look, ft, !page.ratio);
        frame->GetYaxis()->SetTitle(page.yLabel.c_str());
        frame->GetXaxis()->SetTitle(page.ratio ? "" : page.xLabel.c_str());
        if (page.ratio && st.ratioGap == 0 && atJoint(Range{y.lo, y.hi}, page.logy, look, ft))
            frame->GetYaxis()->ChangeLabel(1, -1, 0);         // the label at the joint gives way to the ratio's
        if (named) {                                   // the axis's numbers give way to the points' names
            frame->GetXaxis()->SetLabelSize(0), frame->GetXaxis()->SetNdivisions(0), frame->GetXaxis()->SetTitle("");
            for (size_t i = 0; i < page.xLabels.size(); ++i) {
                const double at = ft.l + (double(i + 1) - x.lo) / (x.hi - x.lo) * (1 - ft.l - ft.r);
                auto* l = keep.hold(new TLatex(at, ft.b - 0.4 * look.labels / H, page.xLabels[i].c_str()));
                l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(look.labels), l->SetTextAngle(90), l->SetTextAlign(32);
                l->Draw();
            }
        }

        grid(top, frame, x, Range{y.lo, y.hi}, look, keep, page.scaleX, page.scaleY);

        std::vector<Entry> entries;
        const std::vector<Pen> pen = pens(page.curves, look);
        for (size_t c = 0; c < curves.size(); ++c)            // the fills, in curve order, under all else
            if (pen[c].fill != "none") fill(curves[c], pen[c], pen[c].fill == "zero" ? 0.0 : y.lo, page.logy, keep);
        auto own = [&](const Between& b) { return b.colour.empty() ? pen[b.from].own : rgba(b.colour); };
        auto shade = [&](const Between& b) { return own(b).index; };
        auto opacity = [&](const Between& b) { return alphaOf(b.alpha, st, "curves.fill_alpha", st.fillAlpha, own(b), st.fillAlpha); };
        for (const Between& b : page.between)                  // then the shadings between two curves
            between(curves[b.from], curves[b.to], shade(b), opacity(b), page.logy, y.lo, keep);
        if (data) {
            dataPoints(*data, look, keep);
            entries.push_back({data->label, dataColour(st), true, true});
        }
        for (size_t c = 0; c < curves.size(); ++c) {
            curve(curves[c], pen[c], look, keep, "c" + std::to_string(c), page.markers);
            const bool drawn = std::any_of(curves[c].y.begin(), curves[c].y.end(), [](double v) { return std::isfinite(v); });
            entries.push_back({drawn ? curves[c].label : curves[c].label + " (no entries)", pen[c].colour, false, drawn,
                               pen[c].line, pen[c].width, page.markers, pen[c].fill != "none" ? pen[c].fillColour : -1,
                               pen[c].fillAlpha});
        }
        for (const Between& b : page.between)
            if (!b.label.empty()) entries.push_back({b.label, shade(b), false, true, 1, 0, false, shade(b), opacity(b), true});
        if (st.outside()) {                            // on the page, beside the frames (V185)
            canvas.cd();
            legend(page.legendHeader, entries, look, Frame{double(W), double(H), left, right, low, high}, keep, {}, &box);
            top->cd();
        } else {
            const Placed under{legendAt.empty() ? "top-right" : legendAt};
            legend(page.legendHeader, entries, look, ft, keep, under);
        }
        overflowMarks(curves, pen, x, ft, page.logx, page.logy, page.yRangeMin, page.yRangeMax, keep);
        top->RedrawAxis();
        if (page.scaleX.transformed()) scaledAxis(top, frame->GetXaxis(), true, page.scaleX, ft, look, keep, !page.ratio);
        if (page.scaleY.transformed()) scaledAxis(top, frame->GetYaxis(), false, page.scaleY, ft, look, keep, true);
        axesOver(top, frame, look, keep, page.scaleX.transformed(), page.scaleY.transformed());

        if (bottom) {
            bottom->cd();
            const Series& reference = plainData ? *plainData : plain.front();
            std::vector<std::pair<size_t, Series>> ratios;     // each curve over the reference, on its bins (weighted)
            for (size_t c = 0; c < plain.size(); ++c) {
                ratios.emplace_back(c, ratioOf(plain[c], reference));
            }
            const RatioRange r = ratioRange(ratios, x, st);
            TH1F* rframe = bottom->DrawFrame(x.lo, r.lo, x.hi, r.hi - 5e-3 * (r.hi - r.lo));   // no label at the joint
            style(rframe, look, fb, true);
            rframe->GetXaxis()->SetTitle(page.xLabel.c_str());
            rframe->GetYaxis()->SetTitle(page.ratioLabel.c_str());
            rframe->GetYaxis()->CenterTitle(true);                // the ratio's title at its pad's middle, always
            rframe->GetYaxis()->SetNdivisions(st.divisions), rframe->GetYaxis()->SetDecimals(st.decimals);
            grid(bottom, rframe, x, Range{r.lo, r.hi - 5e-3 * (r.hi - r.lo)}, look, keep, page.scaleX);
            for (const Between& b : page.between) {            // the shadings, divided by the reference too
                const auto a = std::find_if(ratios.begin(), ratios.end(), [&](const auto& r) { return r.first == b.from; });
                const auto z = std::find_if(ratios.begin(), ratios.end(), [&](const auto& r) { return r.first == b.to; });
                between(a->second, z->second, shade(b), opacity(b), false, r.lo, keep);
            }
            if (data) dataPoints(reference, look, keep, &reference);          // the data at 1, with their errors
            for (auto& [c, ratio] : ratios)
                curve(ratio, pen[c], look, keep, "r" + std::to_string(c), page.markers);
            bottom->RedrawAxis();
            if (page.scaleX.transformed()) scaledAxis(bottom, rframe->GetXaxis(), true, page.scaleX, fb, look, keep, true);
            axesOver(bottom, rframe, look, keep, page.scaleX.transformed());
        }

        if (corners || main) {                       // in the canvas's NDC, over the frame's top edge
            canvas.cd();
            const double edge = 1 - topMargin, gap = 0.25 * st.cornerTitle * look.px / H;
            auto put = [&](double x, double y, const std::string& t, int align, double size) {
                auto* l = keep.hold(new TLatex(x, y, t.c_str()));
                l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(size), l->SetTextAlign(align), l->Draw();
            };
            // anchored to the frame's corners, past any room an outside legend or the right titles took
            if (!T.topLeft.empty()) put(left, edge + gap, T.topLeft, 11, st.cornerTitle * look.px);
            if (!T.topRight.empty()) put(1 - right, edge + gap, T.topRight, 31, st.cornerTitle * look.px);
            if (main) put(left + 0.5 * (1 - left - right), edge + (corners ? cornerH / H : 0.0) + gap,
                          T.topCenter, 21, st.pageTitle * look.px);
        }
        if (sided) {                                  // in the canvas's NDC; each hangs from its anchor, reading down
            canvas.cd();
            const double x0 = 1 - right + beside + sideGap / W, size = st.side * look.px;
            const double head = 1 - high, foot = page.ratio ? split + 0.5 * gapped : low;
            auto turned = [&](double y, const std::string& t, int align) {
                auto* l = keep.hold(new TLatex(x0, y, t.c_str()));
                l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(size), l->SetTextAngle(270), l->SetTextAlign(align);
                l->Draw();
            };
            if (!T.rightUp.empty()) turned(head, T.rightUp, 11);
            if (!T.rightMiddle.empty()) turned(0.5 * (head + foot), T.rightMiddle, 21);
            if (!T.rightBottom.empty()) turned(foot, T.rightBottom, 31);
            if (page.ratio && !T.rightRatio.empty()) turned(0.5 * (low + split - 0.5 * gapped), T.rightRatio, 21);
        }

        const std::string dir = gSystem->GetDirName(page.output.c_str()).Data();
        gSystem->mkdir(dir.c_str(), kTRUE);
        for (const auto& format : formats) {
            save(canvas, page.output, format, st);
            if (palatino) embed(page.output + "." + format, format);
        }
    }

    // A page drawn once per kind of format. On a symlog or logit axis (axes.<axis>.scale) the series and ranges are drawn in
    // its transformed coordinates; the ratio pad divides the curves' own values, on a transformed x.
    inline void draw(const Page& page, std::vector<Series>& curves, Series* data, Range x, YRange y,
                     const std::string& legendAt = "") {
        const auto [raster, vector] = formatKinds(page);
        const Scale& sx = page.scaleX;
        const Scale& sy = page.scaleY;
        std::vector<Series> shown, plain;
        for (const Series& c : curves) shown.push_back(scaled(c, sx, sy)), plain.push_back(scaled(c, sx, Scale{}));
        std::optional<Series> shownData, plainData;
        if (data) shownData = scaled(*data, sx, sy), plainData = scaled(*data, sx, Scale{});
        const Range sxr{sx.to(x.lo), sx.to(x.hi)};
        YRange syr = y;
        syr.lo = sy.to(y.lo), syr.hi = sy.to(y.hi);
        Page drawn = page;                                  // y_range's ends, for the overflow marks, where they are drawn
        if (drawn.yRangeMin) drawn.yRangeMin = sy.to(*drawn.yRangeMin);
        if (drawn.yRangeMax) drawn.yRangeMax = sy.to(*drawn.yRangeMax);
        Series* d = shownData ? &*shownData : nullptr;
        const Series* pd = plainData ? &*plainData : nullptr;
        if (!raster.empty()) drawAs(drawn, shown, d, plain, pd, sxr, syr, raster, false, legendAt);
        if (!vector.empty()) drawAs(drawn, shown, d, plain, pd, sxr, syr, vector, true, legendAt);
    }

    // A heat map's one 2D object (App_yd2rt's TH2D), out of its file.
    inline std::unique_ptr<TH2> heatmapHistogram(const Page& page) {
        std::unique_ptr<TFile> file(TFile::Open(page.curves[0].file.c_str(), "READ"));
        if (!file || file->IsZombie()) throw std::runtime_error("cannot open " + page.curves[0].file);
        auto* found = dynamic_cast<TH2*>(file->Get(page.curves[0].object.c_str()));
        if (!found) throw std::runtime_error(page.curves[0].file + " has no 2D " + page.curves[0].object);
        std::unique_ptr<TH2> h(static_cast<TH2*>(found->Clone("heatmap")));
        h->SetDirectory(nullptr);
        return h;
    }

    // A heat map's x_range or y_range on its axis: each explicit end over the histogram's own, within it.
    inline Range heatmapRange(const TAxis& axis, std::optional<double> min, std::optional<double> max) {
        return {std::max(min.value_or(axis.GetXmin()), axis.GetXmin()), std::min(max.value_or(axis.GetXmax()), axis.GetXmax())};
    }

    // Why a heat map's x_range or y_range cannot be drawn ("" when it can): it leaves no increasing range,
    // a lower end <= 0 on a log axis, or a range that misses the histogram.
    inline std::string heatmapRefusal(const Page& page, const TH2& h) {
        const auto one = [](const TAxis& axis, std::optional<double> min, std::optional<double> max, bool log,
                            const std::string& key) -> std::string {
            if (!min && !max) return "";
            const double lo = min.value_or(axis.GetXmin()), hi = max.value_or(axis.GetXmax());
            if (!(lo < hi) || (log && min && *min <= 0))
                return "[page]." + key + " must leave an increasing range (positive on a log axis)";
            if (hi > axis.GetXmin() && lo < axis.GetXmax()) return "";
            char text[160];
            std::snprintf(text, sizeof text, " [%g, %g] misses the heat map's %g to %g", lo, hi, axis.GetXmin(), axis.GetXmax());
            return "[page]." + key + text;
        };
        const std::string x = one(*h.GetXaxis(), page.xRangeMin, page.xRangeMax, page.logx, "x_range");
        return x.empty() ? one(*h.GetYaxis(), page.yRangeMin, page.yRangeMax, page.logy, "y_range") : x;
    }

    // V87: a heat map, the page's one 2D object coloured by value, its scale on the right; the frame, titles
    // and text sizes are the 1D pages' (base.toml), the right margin wider. Its x_range and y_range (its own
    // figure's: heatmapRefusal has checked them) are kept within the histogram, and ROOT widens each to
    // the whole bins holding its ends.
    inline void heatmapAs(const Page& page, std::unique_ptr<TH2> histogram, const std::vector<std::string>& formats,
                          bool vector) {
        const Style& st = page.style;
        const bool palatino = fontSlots(st);            // before any text is measured
        gROOT->SetBatch(kTRUE);
        gStyle->SetOptStat(0), gStyle->SetOptTitle(0);
        gStyle->SetPalette(st.heatMap == "cividis" ? kCividis : kViridis), gStyle->SetNumberContours(255);
        gStyle->SetPaperSize(static_cast<float>(st.width * 2.54), static_cast<float>(st.height * 2.54));
        const Look look(st, vector);
        lineSettings(look);
        Keep keep;
        TH2* h = keep.hold(histogram.release());
        const int W = st.pixelsWide(), H = st.pixelsHigh();
        gStyle->SetFrameFillStyle(0);                  // the background shows through the frame
        TCanvas canvas("paint", page.name.c_str(), W, H);
        canvas.SetCanvasSize(W, H);
        background(canvas, st);
        const Titles& T = page.titles;                          // the top three; a right one is refused (readPage)
        const bool corners = !T.topLeft.empty() || !T.topRight.empty(), main = !T.topCenter.empty();
        const double cornerH = 1.5 * st.cornerTitle * look.px, mainH = 1.6 * st.pageTitle * look.px;
        const double topMargin = st.top + ((corners ? cornerH : 0.0) + (main ? mainH : 0.0)) / H;
        const double right = st.right + 0.14;                   // the colour scale and its labels
        canvas.SetMargin(st.left, right, st.bottom, topMargin);
        canvas.SetLogx(page.logx), canvas.SetLogy(page.logy), canvas.SetLogz(page.logz);
        canvas.SetTickx(st.allSides), canvas.SetTicky(st.allSides);
        const Frame f{double(W), double(H), st.left, right, st.bottom, topMargin};
        TAxis* ax = h->GetXaxis();
        TAxis* ay = h->GetYaxis();
        TAxis* az = h->GetZaxis();
        if (page.xRangeMin || page.xRangeMax) {
            const Range r = heatmapRange(*ax, page.xRangeMin, page.xRangeMax);
            ax->SetRangeUser(r.lo, r.hi);
        }
        if (page.yRangeMin || page.yRangeMax) {
            const Range r = heatmapRange(*ay, page.yRangeMin, page.yRangeMax);
            ay->SetRangeUser(r.lo, r.hi);
        }
        for (TAxis* a : {ax, ay, az}) {
            a->SetTitleFont(look.font), a->SetLabelFont(look.font);
            a->SetTitleSize(look.title), a->SetLabelSize(look.labels);
            a->CenterTitle(!st.atEnds);
        }
        ax->SetTickLength(look.tick / f.fh()), ay->SetTickLength(look.tick / f.fw());
        ax->SetLabelOffset(st.labelOffset * look.px / f.h), ay->SetLabelOffset(st.labelOffset * look.px / f.w);
        ax->SetTitleOffset(st.titleOffsetX), ay->SetTitleOffset(st.titleOffsetY), az->SetTitleOffset(st.titleOffsetY);
        ax->SetTitle(page.xLabel.c_str()), ay->SetTitle(page.yLabel.c_str()), az->SetTitle(page.zLabel.c_str());
        if (st.ticksX) ax->SetNdivisions(st.ticksX + 100 * 5);
        if (st.ticksY) ay->SetNdivisions(st.ticksY + 100 * 5);
        h->Draw("COLZ");
        if (st.grid != "none") {                                // over the cells, as mpl's on a heat map
            canvas.Update();
            auto value = [](double u, bool log) { return log ? std::pow(10.0, u) : u; };
            grid(&canvas, h, Range{value(canvas.GetUxmin(), page.logx), value(canvas.GetUxmax(), page.logx)},
                 Range{value(canvas.GetUymin(), page.logy), value(canvas.GetUymax(), page.logy)}, look, keep);
        }
        const double edge = 1 - topMargin, gap = 0.25 * st.cornerTitle * look.px / H;
        auto put = [&](double x, double y, const std::string& t, int align, double size) {
            auto* l = keep.hold(new TLatex(x, y, t.c_str()));
            l->SetNDC(), l->SetTextFont(look.font), l->SetTextSize(size), l->SetTextAlign(align), l->Draw();
        };
        if (!T.topLeft.empty()) put(st.left, edge + gap, T.topLeft, 11, st.cornerTitle * look.px);
        if (!T.topRight.empty()) put(1 - right, edge + gap, T.topRight, 31, st.cornerTitle * look.px);
        if (main) put(st.left + 0.5 * (1 - st.left - right), edge + (corners ? cornerH / H : 0.0) + gap, T.topCenter, 21,
                      st.pageTitle * look.px);
        for (TAxis* a : {ax, ay}) a->SetAxisColor(kBlack, 0.0);
        canvas.RedrawAxis();
        axesOver(&canvas, h, look, keep);
        const std::string dir = gSystem->GetDirName(page.output.c_str()).Data();
        gSystem->mkdir(dir.c_str(), kTRUE);
        for (const auto& format : formats) {
            save(canvas, page.output, format, st);
            if (palatino) embed(page.output + "." + format, format);
        }
    }

    // The heat map drawn once per kind of format: `histogram` for the first, read again for a second.
    inline void heatmap(const Page& page, std::unique_ptr<TH2> histogram) {
        const auto [raster, vector] = formatKinds(page);
        if (!raster.empty()) heatmapAs(page, std::move(histogram), raster, false);
        if (!vector.empty()) heatmapAs(page, histogram ? std::move(histogram) : heatmapHistogram(page), vector, true);
    }

}  // namespace Paint
