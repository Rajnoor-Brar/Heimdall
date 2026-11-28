#pragma once
// src/Apps/Paint/Font.hh — output.font = "palatino" (rivet-mkhtml's Palatino), drawn by ROOT.
//
// ROOT reads its font table from gEnv (Root.TTFont.<n>), so a page in palatino refills the serif slots (13 regular,
// 1 italic, 2 bold, 3 bold italic: font 133 and #it, #bf) with TeX Gyre Pagella before it draws, and a page in another
// font puts ROOT's own back: one process draws many pages. PNG is drawn in Pagella, and ROOT lays out every format's
// text with its widths. ROOT's PDF and EPS writers name only the standard Times, unembedded, so `embed` renames
// them Palatino and has Ghostscript embed the machine's Palatino (URW P052, which its Fontmap names); an SVG names
// Pagella's family for its viewer. Without Pagella, or without gs, the page keeps Times, with one warning each.
// Round 08 P1.4: forge/scratch/08/P1.4/font/ holds the spike that found this.

#include "Style.hh"

#include <TEnv.h>

#include <array>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <optional>
#include <sstream>
#include <string>
#include <csignal>
#include <sys/wait.h>
#include <unistd.h>
#include <utility>
#include <vector>

namespace Paint {

    namespace font {

        // (slot, ROOT's own file, Pagella's)
        inline const std::array<std::array<const char*, 3>, 4> slots{{
            {"13", "FreeSerif.otf", "texgyrepagella-regular.otf"},
            {"1", "FreeSerifItalic.otf", "texgyrepagella-italic.otf"},
            {"2", "FreeSerifBold.otf", "texgyrepagella-bold.otf"},
            {"3", "FreeSerifBoldItalic.otf", "texgyrepagella-bolditalic.otf"},
        }};

        inline void warnOnce(bool& said, const std::string& message) {
            if (!said) std::cerr << "Paint: warning: " << message << "\n";
            said = true;
        }

        inline std::optional<std::filesystem::path> pagella() {
            namespace fs = std::filesystem;
            for (const char* dir : {"/usr/share/texmf/fonts/opentype/public/tex-gyre", "/usr/share/fonts/opentype/tex-gyre",
                                    "/usr/share/texlive/texmf-dist/fonts/opentype/public/tex-gyre",
                                    "/usr/local/share/fonts/tex-gyre"})
                if (fs::exists(fs::path(dir) / "texgyrepagella-regular.otf")) return fs::path(dir);
            return std::nullopt;
        }

        // Runs a program without a shell; true when it exits 0. ROOT's own SIGCHLD handler would reap the child
        // first, so the default is put back while it runs.
        inline bool run(const std::vector<std::string>& argv) {
            std::vector<char*> args;
            for (const auto& a : argv) args.push_back(const_cast<char*>(a.c_str()));
            args.push_back(nullptr);
            struct sigaction plain {}, root {};
            plain.sa_handler = SIG_DFL;
            sigemptyset(&plain.sa_mask);
            sigaction(SIGCHLD, &plain, &root);
            const pid_t pid = fork();
            if (pid == 0) {
                std::freopen("/dev/null", "w", stdout), std::freopen("/dev/null", "w", stderr);
                execvp(args[0], args.data());
                _exit(127);
            }
            int status = 0;
            const bool ok = pid > 0 && waitpid(pid, &status, 0) == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0;
            sigaction(SIGCHLD, &root, nullptr);
            return ok;
        }

        inline std::string slurp(const std::string& path) {
            std::ifstream in(path, std::ios::binary);
            return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
        }

        inline void replaceAll(std::string& s, const std::string& from, const std::string& to) {
            for (size_t at = s.find(from); at != std::string::npos; at = s.find(from, at + to.size())) s.replace(at, from.size(), to);
        }

    }  // namespace font

    // Whether the page is drawn in Palatino: its slots are filled, or ROOT's own put back.
    inline bool fontSlots(const Style& s) {
        static bool said = false;
        const auto dir = s.font == "palatino" ? font::pagella() : std::nullopt;
        if (s.font == "palatino" && !dir)
            font::warnOnce(said, "output.font = \"palatino\": TeX Gyre Pagella is not installed; drawn in serif (Times)");
        for (const auto& [slot, own, pagella] : font::slots)
            gEnv->SetValue((std::string("Root.TTFont.") + slot).c_str(), dir ? (*dir / pagella).c_str() : own);
        return dir.has_value();
    }

    // A saved page in Palatino: PDF and EPS renamed and embedded by gs, SVG's family named. PNG needs nothing.
    inline void embed(const std::string& path, const std::string& format) {
        static bool said = false;
        if (format == "png") return;
        std::string text = font::slurp(path);
        if (format == "svg") {
            font::replaceAll(text, "font-family=\"Times\"", "font-family=\"'TeX Gyre Pagella', Palatino, P052, serif\"");
            std::ofstream(path, std::ios::binary) << text;
            return;
        }
        for (const auto& [times, palatino] : {std::pair{"/Times-BoldItalic", "/Palatino-BoldItalic"},
                                              std::pair{"/Times-Bold", "/Palatino-Bold"},
                                              std::pair{"/Times-Italic", "/Palatino-Italic"},
                                              std::pair{"/Times-Roman", "/Palatino-Roman"}})
            font::replaceAll(text, times, palatino);
        // the format's own extension last: this machine's gs profile writes nothing else
        const std::string renamed = path + ".palatino." + format, embedded = path + ".embedded." + format;
        std::ofstream(renamed, std::ios::binary) << text;
        const bool ok = font::run({"gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-dUseCropBox", "-dAutoRotatePages=/None", "-dEmbedAllFonts=true",
                                   format == "pdf" ? "-sDEVICE=pdfwrite" : "-sDEVICE=eps2write", "-o", embedded, renamed});
        std::error_code ec;
        std::filesystem::remove(renamed, ec);
        if (ok) {
            std::filesystem::rename(embedded, path);
            return;
        }
        std::filesystem::remove(embedded, ec);
        font::warnOnce(said, "output.font = \"palatino\": Ghostscript (gs) did not embed Palatino; the " + format + " keeps Times");
    }

}  // namespace Paint
