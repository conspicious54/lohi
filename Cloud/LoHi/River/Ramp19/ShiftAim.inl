// Include inside CycleReachCheck's setup AFTER measuring the original course.
// Pilot target only. Keep the actual lane, floor tests and bicycle unchanged.
if (FParse::Param(FCommandLine::Get(), TEXT("LoHi19InsideAim")) &&
    FParse::Param(FCommandLine::Get(), TEXT("LoHiNoSave"))) {
    for (int32 J=1; J+1<Course.Num(); ++J) {
        const auto P19=Commons::Local(Course[J]);
        if (FMath::Abs(P19.X-289.)>.01 || FMath::Abs(P19.Y-194.45)>.01 ||
            FMath::Abs(P19.Z+14.878)>.20) continue;
        const auto A19=Commons::Local(Course[J-1]);
        const auto B19=Commons::Local(Course[J+1]);
        auto WestLeg19=[](const FVector& T) {
            return T.X<288. && FMath::Abs(T.Y-194.45)<.04;
        };
        auto DeckLeg19=[](const FVector& T) {
            return T.Y>195.45 && FMath::Abs(T.X-289.)<.04;
        };
        if ((WestLeg19(A19) && DeckLeg19(B19)) || (WestLeg19(B19) && DeckLeg19(A19)))
            Course[J]=Commons::World(288.82,194.63,P19.Z);
    }
}
