"""Synthetic readback geometry. Run with python3 -B -m unittest -v."""
import unittest

import numpy as np

from surface import audit


class SurfaceTests(unittest.TestCase):
    def test_height_difference_crosses_edge_intersection(self):
        # Same four samples, different diagonals. All four corners appear safe.
        base=np.array([[0.,0.,0.],[1,0,1],[1,1,0],[0,1,1]])
        pavement=base+[0,0,.04]
        terrain=base[[[0,1,3],[1,2,3]]]
        walk=pavement[[[0,1,2],[0,2,3]]]
        result=audit(terrain,walk)
        self.assertEqual(result['worstST'],[.5,.5])
        self.assertAlmostEqual(result['minimumSeparationMM'],-960.)
        self.assertAlmostEqual(result['soilAboveM2'],.96**2)
        self.assertEqual(result['conflictCount'],1)

    def test_partial_triangle(self):
        floor=np.array([[[0.,0.,0.],[1,0,0],[0,1,0]]])
        earth=floor.copy()
        earth[0,:,2]=[1.,-1.,-1.]
        self.assertAlmostEqual(audit(earth,floor)['soilAboveM2'],.125)

    def test_clear_and_touching(self):
        base=np.array([[[0.,0.,0.],[1,0,0],[0,1,0]]])
        for rise in [0.,.015]:
            result=audit(base,base+[0,0,rise])
            self.assertEqual(result['minimumSeparationMM'],rise*1000)
            self.assertEqual(result['soilAboveM2'],0.)
            self.assertEqual(result['conflictCount'],0)

    def test_partial_coverage_fails(self):
        floor=np.array([[[0.,0.,0.],[1,0,0],[0,1,0]]])
        with self.assertRaises(AssertionError):
            audit(floor,floor+[.01,0,.04])


if __name__=='__main__':
    unittest.main()
