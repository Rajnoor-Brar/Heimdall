// tests/cxx/test_pythia_record.cc — src/PythiaRecord.hh: a daughter two parents share, and what HepMC's reader takes.
// requires: pythia8 hepmc3

#include "PythiaRecord.hh"

#include "HepMC3/GenParticle.h"
#include "HepMC3/GenVertex.h"
#include "HepMC3/ReaderAscii.h"
#include "HepMC3/Setup.h"
#include "HepMC3/WriterAscii.h"
#include "Pythia8Plugins/HepMC3.h"

#include <cstdio>
#include <memory>
#include <sstream>

static int failures = 0;
#define CHECK(cond)                                                                   \
    do {                                                                              \
        if (!(cond)) {                                                                \
            std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);      \
            ++failures;                                                               \
        }                                                                             \
    } while (0)

static int parentless(const HepMC3::GenEvent& event) {
    int n = 0;
    for (const auto& vertex : event.vertices()) n += vertex->particles_in().empty();
    return n;
}

static bool readsBack(const HepMC3::GenEvent& event) {
    std::stringstream text;
    HepMC3::WriterAscii writer(text);
    writer.write_event(event);
    writer.close();
    HepMC3::ReaderAscii reader(text);
    HepMC3::GenEvent back;
    reader.read_event(back);
    return !reader.failed() && back.particles().size() == event.particles().size();
}

// Beams 1, 2; hard partons 3, 4; then the final-state antenna 3 4 → 5 6 7 as Vincia records it (`shared`: 6 has both
// parents), its daughters in the order seen in a real event: the later parent's own daughter first.
static void fill(Pythia8::Event& event, bool shared) {
    event.reset();
    event.append(2212, -12, 0, 0, 3, 4, 0, 0, 0., 0., 100., 100., 0.);
    event.append(2212, -12, 0, 0, 3, 4, 0, 0, 0., 0., -100., 100., 0.);
    event.append(21, -23, 1, 2, 6, 7, 101, 102, 50., 0., 0., 50., 0.);
    event.append(21, -23, 1, 2, 5, 6, 102, 101, -50., 0., 0., 50., 0.);
    event.append(21, 51, 4, 0, 0, 0, 102, 103, -45., 0., 0., 45., 0.);
    event.append(21, 51, 3, shared ? 4 : 0, 0, 0, 103, 104, 0., 10., 0., 10., 0.);
    event.append(21, 51, 3, 0, 0, 0, 104, 101, 45., -10., 0., 45., 0.);
}

int main() {
    HepMC3::Setup::set_print_errors(false);                          // the unreadable event below is meant
    HepMC3::Setup::set_print_warnings(false);
    Pythia8::Pythia pythia("", false);                               // its particle data: the converter asks colours
    Pythia8::Event event;
    event.init("", &pythia.particleData);
    HepMC3::Pythia8ToHepMC3 converter;
    converter.set_print_inconsistency(false);

    // ── a shared daughter: the converter alone leaves a vertex with no parent; repaired, none ──
    {
        fill(event, true);
        HepMC3::GenEvent before;
        converter.fill_next_event(event, before);
        CHECK(parentless(before) == 1);                              // Pythia's converter still needs this
        CHECK(PythiaRecord::repair(event) == 1);
        CHECK(event[5].mother1() == 4 && event[5].mother2() == 0);
        CHECK(event[6].mother1() == 3 && event[6].mother2() == 0);   // the parent whose vertex is still to be made
        CHECK(event[7].mother1() == 3 && event[7].mother2() == 0);
        HepMC3::GenEvent after;
        converter.fill_next_event(event, after);
        CHECK(parentless(after) == 0);
        CHECK(after.particles().size() == 7 && readsBack(after));
        CHECK(PythiaRecord::repair(event) == 0);                     // and once is enough
    }

    // ── a record the converter can take is left as it is ──
    {
        fill(event, false);
        CHECK(PythiaRecord::repair(event) == 0);
        CHECK(event[3].mother1() == 1 && event[3].mother2() == 2);   // two beams → two partons: one vertex
        CHECK(event[6].mother1() == 3 && event[6].mother2() == 0);
    }

    // ── readable() says what HepMC's own reader does: a parentless vertex is lost only once it has a position ──
    for (const bool placed : {false, true}) {
        fill(event, true);
        HepMC3::GenEvent converted;
        converter.fill_next_event(event, converted);
        for (const auto& vertex : converted.vertices())
            if (placed && vertex->particles_in().empty()) vertex->set_position({0.1, 0.2, 0.3, 0.4});
        CHECK(PythiaRecord::readable(converted) == !placed);
        CHECK(readsBack(converted) == !placed);
    }

    if (!failures) std::puts("test_pythia_record: ok");
    return failures ? 1 : 0;
}
