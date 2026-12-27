#pragma once
#include "UmatillaStops.h"

// Optional, per walker, transient. Pass only completed Umatilla stop IDs.
// A B C D A B C -> defer D if a different valid same-side stop is free.
namespace LoHiUmatilla {
struct FRecentStops {
    // Seven 3-bit stop IDs. Zero indicates empty, otherwise Stop + 1.
    unsigned Packed = 0;
    static_assert(Count <= 7, "Review packed stop width");
    void Arrived(int Goal) {
        Packed = Goal < 0 || Goal >= Count ? 0u
                : ((Packed << 3u) | unsigned(Goal + 1)) & 0x1fffffu;
    }
    int Predicted() const {
        return (Packed >> 18u) && (Packed >> 12u) == (Packed & 511u)
               ? int((Packed >> 9u) & 7u) - 1 : -1;
    }
};

// Keep the project's existing schedule, side filters and seeded priorities.
// Try may reserve on success. It must leave no reservation on failure.
// Defer a predicted repeat behind other new stops, ahead of Last.
template<class Open>
int ChooseVaried(bool East, int Last, float Hour, unsigned Seed,
                 const FRecentStops& Recent, Open Try) {
    const int Defer = Recent.Predicted();
    if (Defer < 0 || Defer == Last || (Defer >= Corner) != East)
        return Choose(East, Last, Hour, Seed, Try);
    bool Held = false, HeldLast = false;
    const int Found = Choose(East, Last, Hour, Seed, [&](Stop Goal) {
        if (Goal == Defer) { Held = true; return false; }
        if (Held && Goal == Last) { HeldLast = true; return false; }
        return Try(Goal);
    });
    if (Found >= 0) return Found;
    if (Held && Try(static_cast<Stop>(Defer))) return Defer;
    if (HeldLast && Try(static_cast<Stop>(Last))) return Last;
    return -1;
}
}
