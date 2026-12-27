// Mode -100 forces baseline. Mode 100 permits all variations.
// Prefer diversity unless an alternative would tie up capacity much longer.
bool Varied=Budget!=-100;
if(Varied && Budget!=100 && Attempt.Predicted()>=0) {
    // These queries only read the current free mask. Claim runs exactly once
    // through the existing chooser after the decision. No future state used.
    const auto Available=[&](Stop G) { return (Free&(1<<G))!=0; };
    const int Usual=Choose(East,Last,Hour,Seed,Available);
    const int Novel=ChooseVaried(East,Last,Hour,Seed,Attempt,Available);
    if(Usual!=Novel) {
        assert(Usual>=0 && Novel>=0);
        const auto Estimated=[&](int G) {
            // Destination dwell midpoint plus walking seconds. Current dwell
            // and signal delay cancel when comparing two alternatives.
            const double Mean=G==Alma?44.:G==Shops?34.:G==Planters?30.5:22.5;
            return Mean+Seconds(I,P.Here,G);
        };
        Varied=Estimated(Novel)-Estimated(Usual)<=Budget;
    }
}
