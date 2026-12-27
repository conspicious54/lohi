"""Offline regression tests. Run directly from a checkout with the sibling Review folder."""
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from block import HERE, select
from plan import plan
from verify import PREVIOUS, audit, geometry, source_triangles


class NorthFrontage(unittest.TestCase):
    def test_metrics(self):
        expected = json.loads((HERE / "audit.json").read_text())
        self.assertEqual(audit(PREVIOUS), expected)
        self.assertEqual(sum(row["corners"] for row in expected["buildings"]), 203)

    def test_map(self):
        svg = plan(PREVIOUS)
        self.assertEqual(svg, (HERE / "Plan.svg").read_text())
        root = ElementTree.fromstring(svg)
        self.assertEqual(len(root.findall(".//{*}polygon")), 38)
        self.assertEqual(len(root.findall(".//{*}circle")), 13)

    def test_prior_changes_rejected(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            fixture = Path(temp) / "prior.json"
            for kind in ("duplicate", "unreviewed", "changed"):
                old = json.loads(PREVIOUS.read_text())
                records = old["outlines"]["records"]
                if kind == "duplicate":
                    records.append(records[0])
                elif kind == "unreviewed":
                    records[0]["BUILDING_I"] = 51673
                else:
                    records[0]["BLDG_HEIGH"] += 1
                fixture.write_text(json.dumps(old))
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    select(fixture)

    def test_bad_shells_rejected(self):
        row = select(PREVIOUS)[0][3]  # Curved bay.
        tri = source_triangles(row)
        reversed_face = tri.copy()
        reversed_face[0] = tri[0, ::-1]
        for name, problem in [("missing", tri[1:]), ("reversed", reversed_face),
                              ("height", tri + [0, .05, 0]), ("footprint", tri + [.03, 0, 0])]:
            with self.subTest(case=name), self.assertRaises(ValueError):
                geometry(row, problem)


if __name__ == "__main__":
    unittest.main()
