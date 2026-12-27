"""Fast offline checks using only committed records and synthetic clipping cases."""
from collections import Counter
import json
import unittest

import numpy as np
import shapely as sh

from inventory import HERE, indexed, inventory
from verify import low_hull, paths


class CanopyTests(unittest.TestCase):
    def test_scope(self):
        records = inventory()
        stems = json.loads((HERE / "stems.json").read_text())
        self.assertEqual(len(records), 271)
        self.assertEqual(len({r["species"] for r in records.values()}), 29)
        self.assertEqual(Counter(r["date"][:4] for r in records.values()), stems["survey_years"])
        self.assertEqual(len(records) - len(stems["multistem"]), stems["single_stem"])
        self.assertLessEqual(stems["multistem"].keys(), records.keys())
        self.assertEqual(sum(stems["multistem"].values()) + stems["single_stem"], 366)
        self.assertEqual(stems["multistem"]["11883"], 9)
        with self.assertRaises(ValueError):
            indexed([dict(id="a"), dict(id="a")], "id")

    def test_route_baseline(self):
        walk = sh.union_all(list(paths().values()))
        # Published route lines were clipped before buffering. The original mesh
        # buffered before clipping and snapped to a 2 mm grid.
        self.assertAlmostEqual(walk.area, 4031.713, delta=.002)
        roots = sh.points([(r["u"], r["v"]) for r in inventory().values()])
        self.assertAlmostEqual(min(sh.distance(roots, walk)), 2.031, delta=.003)
        self.assertTrue(walk.covers(sh.Point(182, 312)))
        self.assertFalse(walk.covers(sh.Point(180, 306)))

    def test_low_branch_intersections(self):
        # Two rising edges cross the study plane. A vertex-only test misses both.
        tri = np.array([[[0., 0., 0.], [4., 4., 0.], [0., 4., 4.]]])
        low = low_hull(tri, 2)
        self.assertEqual(low.bounds, (0., 0., 2., 2.))
        self.assertAlmostEqual(low.area, 2)
        self.assertTrue(low.intersects(sh.box(.8, .8, 1, 1)))
        self.assertFalse(low.intersects(sh.box(2.1, 0, 3, 1)))
        with self.assertRaises(ValueError):
            low_hull(tri, -1)

    def test_saved_screens(self):
        audit = json.loads((HERE / "audit.json").read_text())
        old, first, new = (audit[k] for k in ("original", "first_pass", "replacement"))
        self.assertEqual(sum(new["forms"].values()), 271)
        self.assertEqual((new["roots_checked"], new["triangles"]), (366, 400972))
        self.assertEqual([r["low_hull_touches"] for r in (old, first, new)], [1, 1, 0])
        self.assertEqual([len(r["within_1m"]) for r in (old, first, new)], [3, 8, 5])
        self.assertEqual([len(r["projected_overlaps"]) for r in (old, new)], [31, 18])
        self.assertEqual(first["projected_overlaps"], new["projected_overlaps"])
        self.assertEqual(set(first["within_1m"])-set(new["within_1m"]), {"11692", "12134", "12140"})


if __name__ == "__main__":
    unittest.main()
