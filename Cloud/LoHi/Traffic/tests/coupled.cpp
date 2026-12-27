// Synthetic event simulation for the Umatilla chooser. No engine or files.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
#include "UmatillaVariation.h"
#ifdef NDEBUG
#error Reservation invariants require assertions
#endif
using namespace LoHiUmatilla;

namespace {
constexpr int Horizon=1800, Drain=600, Guest=2;
enum Mode { Quiet, Visitors, Closures };
struct Totals {
    int PeakStart=0, PeakEast=0, PeakClosed=0, PeakFull=0;
    int Trips=0, Retries=0, Delayed=0, Long=0, Worst=0, Wait=0;
    int Fallback=0, Retained=0, Windows=0, Repeats=0, BlockedByPeer=0;
    int BlockedByGuest=0, BlockedByClosure=0, Ties=0;
    int VisitorRequests=0, VisitorServed=0, Occupied=0, Closed=0, Drained=0;
};
struct Walker {
    int ClosureSkips=0, FullSkips=0;
    int Here=-1, Target=-1, Last[2]={-1,-1}, Due=0, Departure=-1, FirstTry=0;
    std::vector<int> Stops;
    FRecentStops Memory;
};
struct StopState {
    int Owner=-1, Release=-1;
};
struct Demand {
    int Clock, Site, Stay;
};
struct Lockout {
    int From, End;
    bool East;
};
bool Open(int G,int Hour) {
    if (G==Alma) return Hour>=11 && Hour<22;
    if (G==Shops) return Hour>=8 && Hour<23;
    return true;
}
int Seconds(int ID,int Here,int Goal) {
    auto meters=[&](int G) {
        Point Prev={G>=Corner?-20838.:-22122.,ID?21401.:21497.};
        double Distance=0;
        Route(Stop(G),[&](Point Q){Distance+=std::hypot(Prev.X-Q.X,Prev.Y-Q.Y);Prev=Q;});
        return Distance*.01;
    };
    return 6+int(std::ceil((meters(Here)+12.84+meters(Goal))/(ID?1.49:1.32)));
}
struct Scenario {
    int Hour;
    unsigned Priority;
    std::array<std::array<unsigned,100>,2> Seeds{}, StaySeeds{};
    std::vector<Demand> Guests;
    std::vector<Lockout> Work;
    Scenario(unsigned S,Mode M):Hour(int(S%24)),Priority((S/24)%2) {
        std::mt19937 R(S+853);
        for(auto& Row:Seeds) for(auto& Key:Row) Key=R();
        for(auto& Row:StaySeeds) for(auto& Key:Row) Key=R();
        if(M>=Visitors) for(int T=0;T<Horizon;T+=17) {
            const int K=int(R()%Count);
            Guests.push_back({T,K,25+int(R()%48)});
            if(T%85==0) Guests.push_back({T,K,30}); // simultaneous competing claim
        }
        if(M==Closures) for(int T=130;T<1700;T+=310)
            Work.push_back({T,T+66+int(R()%45),bool(R()%2)});
    }
    int HourAt(int T) const {return (Hour+T/120)%24;}
    bool Shut(int T,int G) const {
        for(auto W:Work) if(T>=W.From && T<W.End && W.East==(G>=Corner)) return true;
        return false;
    }
};
Totals run(const Scenario& S,bool Varied) {
    Walker W[2];
    StopState Slots[Count];
    Totals M;
    // Start on the same side so both agents request east at the first tick.
    W[0].Here=Planters;
    W[1].Here=West29;
    for(int I:{0,1}) {
        W[I].Last[0]=W[I].Here;
        Slots[W[I].Here].Owner=I;
    }
    std::size_t GuestIndex=0;
    int Settled=0;
    for(int T=0;T<Horizon+Drain;++T) {
        const int Hour=S.HourAt(T);
        // Expiring visits and departures release before new claims.
        for(auto& Site:Slots) if(Site.Owner==Guest && Site.Release==T) Site={};
        for(int I:{0,1}) {
            auto& P=W[I];
            if(P.Departure==T) {
                assert(P.Here>=0 && Slots[P.Here].Owner==I);
                Slots[P.Here]={}; P.Here=-1; P.Departure=-1;
            }
            if(P.Due==T && P.Target>=0) {
                assert(P.Here<0 && Slots[P.Target].Owner==I);
                P.Here=P.Target; P.Target=-1;
                P.Last[P.Here>=Corner]=P.Here;
                P.Stops.push_back(P.Here);
                const int N=int(P.Stops.size());
                if(N>=8) {
                    ++M.Windows;
                    M.Repeats+=std::equal(P.Stops.end()-8,P.Stops.end()-4,P.Stops.end()-4);
                }
                P.FirstTry=T;
                if(T>=Horizon) {
                    // No new trips in drain. Finish this visitor and release the slot.
                    Slots[P.Here]={}; P.Here=-1; P.Due=-1; ++Settled;
                }
            }
        }
        while(GuestIndex<S.Guests.size() && S.Guests[GuestIndex].Clock==T) {
            const auto D=S.Guests[GuestIndex++];
            auto& Site=Slots[D.Site];
            ++M.VisitorRequests;
            if(Site.Owner!=-1) ++M.Occupied;
            else if(!Open(D.Site,Hour)||S.Shut(T,D.Site)) ++M.Closed;
            else {
                Site={Guest,T+D.Stay};
                ++M.VisitorServed;
            }
        }
        if(W[0].Due==T && W[1].Due==T) ++M.Ties;
        const int First=(S.Priority+T)%2;
        for(int I:{First,1-First}) {
            Walker& P=W[I];
            if(P.Due!=T) continue;
            assert(P.Here>=0 && P.Target<0 && Slots[P.Here].Owner==I && P.FirstTry<Horizon);
            const bool East=P.Here<Corner;
            const int Last=P.Last[East];
            const unsigned Seed=S.Seeds[I].at(P.Stops.size());
            const unsigned Initial=P.Memory.Packed;
            FRecentStops Attempt=P.Memory;
            Attempt.Arrived(P.Here);
            int Accepted=-1, Seen=0, Free=0;
            for(int G=0;G<Count;++G)
                if((G>=Corner)==East && Slots[G].Owner<0 && !S.Shut(T,G) && Open(G,Hour)) Free|=1<<G;
            auto Claim=[&](Stop G) {
                assert((G>=Corner)==East && Open(G,Hour) && Accepted<0 && !(Seen&(1<<G)));
                Seen|=1<<G;
                auto& Site=Slots[G];
                if(S.Shut(T,G)) {++M.BlockedByClosure; return false;}
                if(Site.Owner!=-1) {
                    assert(Site.Owner!=I);
                    if(Site.Owner==Guest) ++M.BlockedByGuest;
                    else ++M.BlockedByPeer;
                    return false;
                }
                assert(Free&(1<<G));
                Site.Owner=I; Accepted=G;
                return true;
            };
            int Goal=Varied?ChooseVaried(East,Last,Hour,Seed,Attempt,Claim):Choose(East,Last,Hour,Seed,Claim);
            assert(Goal==Accepted && (Goal<0)==(Free==0));
            if(Goal<0) {
                ++M.Retries;
                if(S.Shut(T,East?Corner:West29)) ++P.ClosureSkips;
                else ++P.FullSkips;
                P.Due=T+7+int(Seed%6);
                assert(P.Memory.Packed==Initial && P.Target==-1);
                continue;
            }
            if(Goal==Last) {assert(Free==(1<<Goal)); ++M.Fallback;}
            if(Goal==Attempt.Predicted()) ++M.Retained;
            int Wait=T-P.FirstTry;
            M.Wait+=Wait; M.Delayed+=Wait>0; M.Long+=Wait>=60;
            assert((P.ClosureSkips+P.FullSkips)*(7+int(Seed%6))==Wait);
            if(Wait>M.Worst) {
                M.Worst=Wait; M.PeakStart=P.FirstTry; M.PeakEast=int(East);
                M.PeakClosed=P.ClosureSkips; M.PeakFull=P.FullSkips;
            }
            P.ClosureSkips=0; P.FullSkips=0;
            M.Drained+=T>=Horizon;
            ++M.Trips;
            P.Target=Goal;
            P.Memory=Attempt;
            P.Departure=T+int(Stay(Stop(P.Here),S.StaySeeds[I].at(P.Stops.size())));
            P.Due=P.Departure+Seconds(I,P.Here,Goal);
        }
        for(int I:{0,1}) {
            const auto& P=W[I];
            if(P.Here>=0) assert(Slots[P.Here].Owner==I);
            if(P.Target>=0) assert(Slots[P.Target].Owner==I);
            if(P.Here>=0 && P.Target>=0) assert((P.Here>=Corner)!=(P.Target>=Corner));
            assert(P.Due<0 || P.Due>T);
        }
        for(int G=0;G<Count;++G) {
            const int I=Slots[G].Owner;
            if(I==0||I==1) assert(W[I].Here==G || W[I].Target==G);
        }
        if(Settled==2 && std::none_of(std::begin(Slots),std::end(Slots),[](StopState Q){return Q.Owner>=0;})) break;
    }
    assert(Settled==2 && GuestIndex==S.Guests.size());
    for(auto Seat:Slots) assert(Seat.Owner==-1);
    assert(M.Trips==int(W[0].Stops.size()+W[1].Stops.size()));
    assert(M.VisitorRequests==M.VisitorServed+M.Occupied+M.Closed);
    return M;
}
}
int main() {
    std::puts("scenario,seed,policy,trips,retries,delayed,wait_60s,worst_s,total_wait_s,last_fallback,predicted_reused,windows,repeats,peer_denials,guest_denials,closure_denials,ties,guest_requests,guest_served,guest_occupied,guest_closed,drain_commits,peak_start_s,peak_east,peak_closed,peak_full");
    for(Mode M:{Quiet,Visitors,Closures}) for(unsigned Seed=0;Seed<24*128;++Seed) {
        const Scenario S(Seed,M);
        for(bool Varied:{false,true}) {
            Totals R=run(S,Varied);
            std::printf("%d,%u,%d",int(M),Seed,int(Varied));
            for(int n:{R.Trips,R.Retries,R.Delayed,R.Long,R.Worst,R.Wait,R.Fallback,R.Retained,
                       R.Windows,R.Repeats,R.BlockedByPeer,R.BlockedByGuest,R.BlockedByClosure,
                       R.Ties,R.VisitorRequests,R.VisitorServed,R.Occupied,R.Closed,R.Drained,R.PeakStart,R.PeakEast,R.PeakClosed,R.PeakFull})
                std::printf(",%d",n);
            std::puts("");
        }
    }
}
