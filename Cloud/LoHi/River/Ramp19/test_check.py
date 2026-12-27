import unittest
import check

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game=check.load('game19.json')
        cls.report=check.calculate()

    def test_source(self):
        p=self.report['game_reference']
        self.assertEqual(p['pedestrian_anchor_count'],47)
        self.assertEqual(p['pivot_uvz'],[289,194.45,-14.878])
        self.assertAlmostEqual(p['surface_height_difference_m'],2.96,2)
        self.assertEqual(p['reported_static_margins_m']['lateral_m'],.014)
        self.assertEqual(p['turn_deg'],90)

    def test_map(self):
        m=self.report['city_map']
        self.assertEqual(m['pedestrian_bridge_id'],393)
        self.assertAlmostEqual(m['endpoint_separation_m'],9.366,3)
        self.assertIsNone(m['grade_pct'])
        self.assertGreater(m['game_to_city_ramp_toe_offset_m'],160)
        self.assertAlmostEqual(check.xy(232,217.888)[0],318.52,2)

    def test_mirrored_misses(self):
        for reverse,u,v in [(False,-.12,-.18),(True,.18,.12)]:
            for stride in [.001,.03,.06,.12]:
                a=check.attempt(self.game,reverse,u,v,stride)
                self.assertTrue(a['arrival_inside'])
                self.assertLess(a['front_distance_m'],.64)
                self.assertEqual(a['restart_inside'],stride==.12)
                self.assertTrue(check.attempt(self.game,reverse,0,0,stride)['restart_inside'])
                if stride==.03:self.assertAlmostEqual(a['rear_distance_m'],.690,3)

    def test_grid(self):
        for r in self.report['trial_grid']:
            self.assertEqual((r['inner_10cm_positions'],r['inner_10cm_outside']),(317,0))
            self.assertGreater(r['restart_outside'],0)
            if r['stride_m']==.03:self.assertEqual(r['restart_outside'],284)

    def test_shifted_aim(self):
        for test in self.report['shifted_sweeps']:
            for row in test['rows']:
                self.assertEqual(row['arriving_inside'],2109)
                self.assertEqual(row['restart_outside'],0)
        for reverse in (False,True):
            for stride in (.001,.03,.06,.12):
                p=check.attempt(self.game,reverse,.18,-.18,stride,(-.18,.18))
                self.assertTrue(p['restart_inside'])
    def test_bounds(self):
        with self.assertRaises(ValueError):check.attempt(self.game,False,0,.26,.04)
        with self.assertRaises(ValueError):check.attempt(self.game,False,0,.01,.121)

if __name__=='__main__':unittest.main()
