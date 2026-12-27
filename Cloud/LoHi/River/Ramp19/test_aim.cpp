// C++17 stand-in for the replay course. Coordinate transforms are identity here.
#include <cassert>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#define TEXT(x) x
using int32=int;
struct FVector {double X,Y,Z;};
namespace FMath { double Abs(double V){return std::abs(V);} }
namespace Commons {
    FVector Local(FVector P){return P;}
    FVector World(double X,double Y,double Z){return {X,Y,Z};}
}
namespace FCommandLine {const char* Get(){return "";}}
namespace FParse {
    bool Enabled=false, NoSave=false;
    bool Param(const char*,const char* Name) {
        if(!std::strcmp(Name,"LoHi19InsideAim"))return Enabled;
        if(!std::strcmp(Name,"LoHiNoSave"))return NoSave;
        return false;
    }
}
struct Mock : std::vector<FVector>{
    using std::vector<FVector>::vector;
    int Num() const{return int(size());}
};
static void Trial(Mock& Course){
    #include "ShiftAim.inl"
}
int main(){
    for(bool Reverse:{true,false}) for(bool Active:{true,false}) for(bool Safe:{true,false})
    for(int Site=0;Site<4;++Site) {
        FParse::Enabled=Active;FParse::NoSave=Safe;
        Mock Course={{283.5,194.45,-14.878},{289.,194.45,-14.878},{289.,197.,-14.875}};
        if(Site==1)Course[1].Z=-17.83;
        if(Site==2)Course[0].Y=195.;
        if(Site==3)Course[1].X=287.;
        if(Reverse)std::reverse(Course.begin(),Course.end());
        Mock Initial=Course;
        Trial(Course);Trial(Course);
        assert(Course.size()==3);
        for(int I=0;I<3;++I){
            bool Changed=Active && Safe && Site==0 && I==1;
            assert(Course[I].Z==Initial[I].Z);
            assert(Course[I].X==(Changed?288.82:Initial[I].X));
            assert(Course[I].Y==(Changed?194.63:Initial[I].Y));
        }
    }
}
