#include <cassert>
#include <cmath>
#include <random>
#include <cstdio>
#include "UmatillaVariation.h"
using namespace LoHiUmatilla;
struct Person {
    int Side[2]; bool East;
    FRecentStops Recent;
    int Past[80]{}, Counted=0;
    double Clock=0;
};
struct Metrics { int Loops=0, Visits=0, Blocked=0, LastUsed=0; };
static void Simulate(unsigned Seed, int Hour, bool Vary, Metrics& M) {
    Person Pair[2] = {{{Planters, Front}, true, {}}, {{West29, Corner}, false, {}}};
    std::mt19937 Inputs(Seed);
    Pair[0].Clock=20; Pair[1].Clock=24;
    for (int Round=0; Round<80; ++Round) {
        const int ID=Pair[1].Clock<Pair[0].Clock;
        auto& P=Pair[ID];
        const auto& Other=Pair[1-ID];
        const unsigned OtherHistory=Other.Recent.Packed;
        bool To=!P.East;
        int Here=P.Side[P.East], Last=P.Side[To], Occupied=Other.Side[To];
        int Obstacle=(Inputs()%8 == 0) ? int(Inputs()%Count) : -1;
        unsigned R=Inputs();
        FRecentStops Attempt=P.Recent;
        Attempt.Arrived(Here);
        auto ChooseOne=[&] {
            auto Allowed=[&](Stop G) { return G!=Obstacle && G!=Occupied; };
            return Vary ? ChooseVaried(To, Last, Hour, R, Attempt, Allowed) :
                          Choose(To, Last, Hour, R, Allowed);
        };
        int Next=ChooseOne();
        if (Next<0) { // Retry the same visit with the temporary obstruction cleared.
            ++M.Blocked; Obstacle=-1; Next=ChooseOne();
        }
        assert(Next>=0 && Next!=Occupied && Next!=Obstacle && (Next>=Corner)==To);
        assert(Other.Recent.Packed==OtherHistory);
        if (Next==Last) ++M.LastUsed;
        P.Recent=Attempt;
        P.Side[To]=Next;
        P.East=To;
        P.Past[P.Counted++]=Here;
        bool Loop=P.Counted>=8;
        if (Loop) for (int K=1;K<=4;++K)
            Loop &= P.Past[P.Counted-K]==P.Past[P.Counted-K-4];
        auto Length=[&](int G) {
            Point Prev={G>=Corner?-20838.:-22122.,ID?21401.:21497.};
            double L=0;
            Route(Stop(G),[&](Point Q){ L+=std::hypot(Prev.X-Q.X,Prev.Y-Q.Y); Prev=Q; });
            return L;
        };
        P.Clock+=Stay(Stop(Here),Inputs())+(Length(Here)+1284.+Length(Next))/(ID?149.:132.)+6.;
        M.Loops+=Loop;
        ++M.Visits;
    }
}
int main() {
    Metrics Base, Trial;
    for (int Hour=0; Hour<24; ++Hour) for (unsigned I=0; I<1000; ++I) {
        Simulate(1000u*Hour+I,Hour,false,Base);
        Simulate(1000u*Hour+I,Hour,true,Trial);
    }
    assert(Base.Visits==Trial.Visits && Trial.Loops<Base.Loops && Trial.Blocked<=Base.Blocked);
    std::printf("Paired synthetic schedules: 24000 per policy, %d arrivals per policy.\n", Base.Visits);
    std::printf("Overlapping four-stop repeat windows: %d -> %d. Same-side last reused: %d -> %d. Retry counts: %d -> %d.\n",
                Base.Loops,Trial.Loops,Base.LastUsed,Trial.LastUsed,Base.Blocked,Trial.Blocked);
}
