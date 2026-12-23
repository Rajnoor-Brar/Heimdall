#pragma once
// src/PythiaRecord.hh — Pythia's event record made fit for HepMC, before and after Pythia's own converter
// (doc:live-pythia-record). Two questions App_Pythia asks of every event:
//
//   repair    before: does each particle keep a parent once converted? Vincia's 2 → 3 branchings do not.
//   readable  after: can HepMC's own text reader take the event back?
//
// Why. Vincia gives the middle daughter of a branching a b → 1 2 3 both parents (mothers a and b), its outer ones
// one each. In HepMC a particle ends in one vertex only. Pythia8ToHepMC makes vertices as it meets daughters: with 1
// it makes b → 1; at 2, whose first mother a has no vertex yet, it makes a b → 2, and adding b there takes it out of
// b → 1. Daughter 1 is left in a vertex with no parent. Written, that is a particle hanging from the event's root,
// and Rivet says "ReaderAscii: not enough implicit vertices" (77-91 % of Vincia's direct-photoproduction events); if
// the vertex also has a position, its line is "V -72 0 [] @ …", which the reader refuses, and it reads no event after
// it (3 in 900,000, but the shard is lost). Measured 2026-12-23, Pythia 8.319, HepMC3 3.3.1.
// requires: pythia8 hepmc3

#include "HepMC3/GenEvent.h"
#include "HepMC3/GenVertex.h"
#include "Pythia8/Event.h"

#include <algorithm>
#include <vector>

namespace PythiaRecord {

    // Walks the record as the converter will. Where a particle's vertex would take a mother out of a vertex already
    // made, the particle keeps only its mothers that have none yet (above: 2 becomes a's, and 1 stays b's). Returns
    // how many particles it changed; a record the converter can take is not touched, so its output is bit for bit
    // what it was. No momentum, status or identity changes, only which of its two parents a daughter is listed under.
    inline int repair(Pythia8::Event& event) {
        int changed = 0;
        std::vector<char> ended(event.size(), 0);                    // has this particle an end vertex yet?
        std::vector<int> mothers, unused;
        for (int i = 1; i < event.size(); ++i) {
            event[i].motherList(mothers);
            mothers.erase(std::remove(mothers.begin(), mothers.end(), 0), mothers.end());
            std::sort(mothers.begin(), mothers.end());               // the converter's order: the first one decides
            if (mothers.empty() || ended[mothers.front()]) continue; // a beam, or it joins a vertex that is there
            unused.clear();
            for (int m : mothers)
                if (!ended[m]) unused.push_back(m);
            // Two mothers are all a particle can name one by one (a string's are a range): so one is left here.
            if (unused.size() < mothers.size() && mothers.size() == 2) {
                event[i].mothers(unused.front(), 0);
                ++changed;
                mothers = unused;
            }
            for (int m : mothers) ended[m] = 1;
        }
        return changed;
    }

    // False when a vertex has no incoming particle and something to say of its own (a position or a status): the
    // writer then gives it a line with an empty list, on which the reader fails for good.
    inline bool readable(const HepMC3::GenEvent& event) {
        for (const auto& vertex : event.vertices())
            if (vertex->particles_in().empty() && (vertex->has_set_position() || vertex->status() != 0)) return false;
        return true;
    }

}  // namespace PythiaRecord
