"""Prepare an optional Umatilla experiment diff on stdout. No game writes."""
import difflib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = 'Source/LoHiAvanti/'

def prepare(root):
    src = Path(root)/BASE
    if (src/'UmatillaVariation.h').exists():
        raise ValueError('Existing variation header, inspect before proceeding')
    if (src/'UmatillaStops.h').read_text().strip() != (HERE/'evidence/UmatillaStops.h.txt').read_text().strip():
        raise ValueError('Stop selector has changed, review manually')
    schema = (src/'StreetLife.h').read_text()
    logic = (src/'StreetNetwork.cpp').read_text()
    if 'UmatillaRecent' in schema + logic:
        raise ValueError('History already present')
    def once(s, old, new):
        if s.count(old)!=1:
            raise ValueError(f'Missing or duplicate anchor {old!r}')
        return s.replace(old,new)
    field = '    int WalkArm=-1,WalkStops=0,WalkTurns=0,WalkVenue=-1,LastErrand=-1;'
    updated = once(schema,field,field+'\n    unsigned UmatillaRecent=0;')
    edited = once(logic,'#include "UmatillaStops.h"','#include "UmatillaVariation.h"')
    begin = edited.index('void AStreetLife::UmatillaStop(')
    finish = edited.index('bool AStreetLife::ContinueJourney',begin)
    body = edited[begin:finish]
    for token in ('const int Here=Identify(', '++A.WalkStops', '--A.WalkStops', 'const int Last=Identify('):
        if body.count(token)!=1:
            raise ValueError(f'Review updated retry logic at {token}')
    body = once(body,'    const int Chosen=Choose(East,Last,VisitHour(),Seed+71,[&](Stop TargetStop){',
                '''    LoHiUmatilla::FRecentStops Recent;
    if(A.WalkStops>1)Recent.Packed=A.UmatillaRecent;
    Recent.Arrived(Here);
    const int Chosen=LoHiUmatilla::ChooseVaried(East,Last,VisitHour(),Seed+71,Recent,[&](Stop TargetStop){''')
    body = once(body,'    if(Chosen<0){','''    if(Chosen>=0)A.UmatillaRecent=Recent.Packed;
    if(Chosen<0){''')
    modified = edited[:begin] + body + edited[finish:]
    out = []
    for f,old,new in [('StreetLife.h',schema,updated),('StreetNetwork.cpp',logic,modified),
                      ('UmatillaVariation.h','',(HERE/'UmatillaVariation.h').read_text())]:
        path=BASE+f
        out.append('diff --git a/'+path+' b/'+path+'\n')
        if not old: out.append('new file mode 100644\n')
        out.extend(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
                                        'a/'+path if old else '/dev/null','b/'+path))
    return ''.join(out)

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Usage: python3 make_patch.py /path/to/LoHiAvanti')
    print(prepare(sys.argv[1]),end='')
