#include <initializer_list>
#include <cmath>
#include <cassert>
#include <cstdio>
#include "UmatillaVariation.h"
using namespace LoHiUmatilla;

static bool Eligible(int G, bool East, float Hour) {
    if ((G >= Corner) != East) return false;
    if (G == Alma) return Hour >= 11 && Hour < 22;
    if (G == Shops) return Hour >= 8 && Hour < 23;
    return true;
}
static FRecentStops Predict(int G) {
    FRecentStops R;
    if (G == -1) return R;
    const int A = G >= Corner ? West29 : Corner;
    const int B = G >= Corner ? (G == Front ? Corner : Front) : (G == Bend ? West29 : Bend);
    const int C = G >= Corner ? Planters : Alma;
    const int Prior[] = {A, B, C, G, A, B, C};
    for (int StopId : Prior) {
        assert(R.Predicted() == -1);
        R.Arrived(StopId);
    }
    assert(R.Predicted() == G);
    return R;
}
int main() {
    static_assert(Count == 7, "Recheck the Umatilla stop list");
    FRecentStops R;
    for (int I : {4, 2, 6, 0, 4, 2, 6}) R.Arrived(I);
    assert(R.Predicted() == West29);
    const auto Free = [](Stop) { return true; };
    assert(ChooseVaried(false, Bend, 12, 100, R, Free) == Planters);
    assert(ChooseVaried(false, Bend, 12, 100, R, [](Stop G){return G!=Planters;}) == West29);
    assert(ChooseVaried(false, Bend, 12, 100, R, [](Stop G){return G==Bend;}) == Bend);
    R.Arrived(-1);
    assert(R.Predicted() == -1);
    for (int I : {0, 5, 1, 3, 2, 5, 1, 3}) R.Arrived(I);
    assert(R.Predicted() == Bend);
    assert(ChooseVaried(false, Planters, 12, 0, R, Free) == West29);
    long long N=0, Changed=0, Fallback=0;
    // Mix is the identity in the test fixture. Cover all 600 possible
    // remainders that control the choice function, once per clock regime.
    for (int Time : {0,8,11,14,17,21,22,23}) for (bool East : {false,true})
    for (int Last=-1;Last<Count;++Last) for (unsigned Seed=0;Seed<600;++Seed) {
        int Order[Count]{}, Size=0, Legal=0;
        for (int G=0;G<Count;++G) if (Eligible(G, East, Time)) Legal |= 1<<G;
        int None=Choose(East,Last,Time,Seed,[&](Stop G) {
            assert(Size<Count && (Legal&(1<<G)));
            Order[Size++]=G;
            return false;
        });
        assert(None==-1);
        // Every availability pattern for legal stops. Closed/wrong-side
        // candidates must never invoke the reservation callback.
        for (int Mask=Legal;;Mask=(Mask-1)&Legal) {
            const int Baseline=Choose(East,Last,Time,Seed,[&](Stop G) { return (Mask&(1<<G))!=0; });
            assert((Baseline==-1)==(Mask==0));
            for (int D=-1; D<Count;++D) {
                FRecentStops Recent=Predict(D);
                int Want=Baseline, Seen=0, Reserved=-1;
                if (D>=0 && D==Baseline && D!=Last) {
                    for (int I=0;I<Size;++I) {
                        int G=Order[I];
                        if (G!=D && G!=Last && (Mask&(1<<G))) { Want=G; break; }
                    }
                    if (Want==D) ++Fallback;
                }
                const int Got=ChooseVaried(East,Last,Time,Seed,Recent,[&](Stop G) {
                    assert(Reserved==-1 && (Legal&(1<<G)) && !(Seen&(1<<G)));
                    Seen |= 1<<G;
                    if (!(Mask&(1<<G))) return false;
                    Reserved=G;
                    return true;
                });
                assert(Got==Want && Got==Reserved);
                Changed += Got!=Baseline;
                ++N;
            }
            if (!Mask) break;
        }
    }
    std::printf("%lld combinations checked, %lld choices varied, %lld predicted stops retained when needed.\n",N,Changed,Fallback);
}
