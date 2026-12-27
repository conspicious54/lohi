"""Small synthetic and recorded checks. No large assets required."""
import json
import unittest
import numpy as np

from reduce import HERE, components, shell
from sightline import EYE, TARGET, gltf, project
from validate import root_faces


class LevelTests(unittest.TestCase):
    def test_support_extrema_and_winding(self):
        points = np.random.default_rng(5).normal(size=(93, 3))
        for far in (True, False):
            tri = shell(points, far)
            xyz = tri.reshape(-1, 3)
            self.assertTrue(np.array_equal(points.min(axis=0), xyz.min(axis=0)))
            self.assertTrue(np.array_equal(points.max(axis=0), xyz.max(axis=0)))
            normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
            self.assertTrue(np.all(np.sum((tri[:, 0]-xyz.mean(axis=0))*normals, axis=1) > 0))
            self.assertEqual(len(components(np.concatenate([tri, tri+100]))), 2)

    def test_disks(self):
        disks = np.array([[[1., 0., 1.], [2., 0., 1.], [0., 0., 0.]],
                          [[2., 0., 3.], [1., 0., 1.], [1., 0., 4.]]])
        self.assertEqual(root_faces(disks), root_faces(disks[::-1]))
        self.assertNotEqual(root_faces(disks), root_faces(disks + [.01, 0, 0]))

    def test_projection(self):
        front = gltf(TARGET)
        behind = 2*gltf(EYE)-front
        corners = np.array([[0, -2., 0], [0, 2., 0]])
        self.assertTrue(project(front+corners)[0])
        self.assertFalse(project(behind+corners)[0])
        self.assertGreater(project(front+corners)[1], project(2*front-gltf(EYE)+corners)[1])

    def test_reference(self):
        report = json.loads((HERE/"audit.json").read_text())
        near = report["near"]
        for level, limit, median in [("middle", .40, .95), ("far", .12, .88)]:
            row = report[level]
            self.assertEqual((row["sites"], row["roots"]), (271, 366))
            self.assertEqual((row["materials"], row["primitives"]), (1, 271))
            self.assertLess(row["triangles"], near["triangles"]*limit)
            self.assertGreater(row["silhouettes"]["median"], median)
            self.assertEqual(row["silhouettes"]["count"], 4*271)
            for key in ("within_1m", "low_touches"):
                self.assertEqual(row[key], near[key])
            # A shortened high cottonwood branch loses its projection at Far.
            lost = {"12233"} if level == "far" else set()
            self.assertEqual(set(row["overhangs"]), set(near["overhangs"]) - lost)
        view = report["view"]
        counts = view["candidates"]
        self.assertEqual(view["detailed_primitives"], 5*sum(counts.values()))
        self.assertEqual(view["mixed_primitives"], 4*counts["Near"] + sum(counts.values()))


if __name__ == "__main__":
    unittest.main()
