import unittest, tempfile, subprocess
from pathlib import Path
import make_patch, replay

class Review(unittest.TestCase):
    def test_fixture(self):
        rows=[replay.read((replay.HERE/f'evidence/BYield{hz}.txt').read_text())['rows'] for hz in [30,60]]
        self.assertEqual(rows[0],rows[1])
        self.assertEqual([w['loops'] for w in rows[0]],[[[0,8]],[[1,10]]])
        self.assertEqual(replay.cycles([1,2,3,4,1,2,3,5]),[])
    def test_raw(self):
        summary='YieldSummary hz=60 walks=20 stops=3 releases=3 early=0 overlap=0 waiting=0'
        data=''.join(f'[0]LogTemp: Display: UmatillaStop id={490+i} spot={j} stay=20.0 visits={n+1}\n'
                    for i in range(2) for n,j in enumerate([1,3,2,4,1,3,2,4]))+summary
        self.assertEqual(replay.read(data)['rows'][0]['loops'],[[0,8]])
        for bad in (data.replace('visits=1','visits=2'),data.replace('spot=4','spot=12'),data+'\nYieldCheck Walkers FAIL'):
            with self.assertRaises(ValueError): replay.read(bad)
    def test_diff(self):
        with tempfile.TemporaryDirectory(dir=replay.HERE) as tmp:
            src=Path(tmp)/make_patch.BASE
            src.mkdir(parents=True)
            (src/'UmatillaStops.h').write_bytes((replay.HERE/'evidence/UmatillaStops.h.txt').read_bytes())
            (src/'StreetLife.h').write_text('    int WalkArm=-1,WalkStops=0,WalkTurns=0,WalkVenue=-1,LastErrand=-1;\n')
            (src/'StreetNetwork.cpp').write_text('''#include "UmatillaStops.h"
void AStreetLife::UmatillaStop(FStreetAgent& A,int Id)
{
    const int Here=Identify(East?A.Path[0]:A.Path.Last());
    const int Last=Identify(East?A.Path.Last():A.Path[0]);
    const unsigned Seed=Id*313u+883u*++A.WalkStops;
    const int Chosen=Choose(East,Last,VisitHour(),Seed+71,[&](Stop TargetStop){
        return true;
    });
    if(Chosen<0){
        A.Wait=7+Seed%6;--A.WalkStops;
    }
}
bool AStreetLife::ContinueJourney
''')
            patch=make_patch.prepare(Path(tmp))
            subprocess.run(['git','apply','--check','-'],input=patch,text=True,cwd=tmp,check=True)
            (src/'UmatillaStops.h').write_text('New revision')
            with self.assertRaises(ValueError): make_patch.prepare(tmp)

if __name__=='__main__': unittest.main()
