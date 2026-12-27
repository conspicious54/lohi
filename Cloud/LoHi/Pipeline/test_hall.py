"""Tests for the LoHi native mesh reader. No engine needed."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from hall import sections, inspect, commons
import numpy as np
import struct

def data():
    vs=[(0,0,0),(100,0,0),(0,100,0)]
    return (struct.pack('<III',1,3,3)+
        b''.join(struct.pack('<8f3B',*v,0,0,1,0,0,255,255,255) for v in vs)+
        struct.pack('<III',0,2,1))

class Mesh(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'sample.hall'
    def test_positive_and_opposed(self):
        self.path.write_bytes(data())
        stats=inspect(self.path)[0]
        self.assertEqual((stats['triangles'],stats['opposed_normals'],stats['min_area_m2']),(1,0,.5))
        self.path.write_bytes(data()[:-12]+struct.pack('<III',0,1,2))
        self.assertEqual(inspect(self.path)[0]['opposed_normals'],1)
    def test_bad_content(self):
        d=data()
        for bad in [b'',d[:3],d[:-3],d+b'x',d[:-4]+struct.pack('<I',3),
                 d[:12]+struct.pack('<f',np.nan)+d[16:],struct.pack('<III',1,3,4294967295),
                 struct.pack('<I',0),struct.pack('<I',65),struct.pack('<III',1,0,0)]:
            self.path.write_bytes(bad)
            with self.assertRaises(ValueError):list(sections(self.path))
    def test_degenerate(self):
        self.path.write_bytes(data()[:-4]+struct.pack('<I',0))
        self.assertEqual(inspect(self.path)[0]['degenerate'],1)
    def test_coordinates(self):
        uvz=np.array([[0,0,3],[-146.85,345.74045,-19.20],[-20,158,-14.22]])
        u,v,z=uvz.T
        xyz=np.column_stack([.402+(u+v)/np.sqrt(2),205.975+(v-u)/np.sqrt(2),z])
        np.testing.assert_allclose(commons(xyz),uvz,atol=1e-9)
if __name__=='__main__':unittest.main()
