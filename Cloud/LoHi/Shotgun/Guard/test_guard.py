"""Synthetic HALL fixtures only. No project files required."""
import contextlib,hashlib,io,json,os,struct,tempfile,unittest
from pathlib import Path
from guard import main

def sha(data):
    return hashlib.sha256(data).hexdigest()

def triangle(k):
    verts=b''.join(struct.pack('<8f3B',x+k,y,0,0,0,1,x,y,10,k,30)
                   for x,y in [(0,0),(0,1),(1,0)])
    return verts

def section(*keys):
    verts=b''.join(map(triangle,keys))
    count=len(keys)*3
    return struct.pack('<II',count,count)+verts+struct.pack('<'+'I'*count,*range(count))

def hall(*groups):
    return struct.pack('<I',len(groups))+b''.join(groups)

class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a,self.b,self.r=[Path(tmp.name)/s for s in ['original','candidate','private']]
        self.parts=[section(8),section(1),section(9,2,10),section(3)]
        self.base=hall(*self.parts)
        self.a.write_bytes(self.base)
        self.b.write_bytes(self.base)
        self.rows=[]
        for j,k in [(1,0),(2,3),(3,0)]:
            self.rows.append(dict(section=j,scope='slice' if k else 'whole',vertices=[35*k,105],
                                  indices=[4*k,12],sha256=sha(triangle(j)+struct.pack('<3I',k,k+1,k+2))))
        self.info=dict(baseline_sha256=sha(self.base),streams=self.rows)
    def check(self,expected,raw=None):
        self.r.write_text(json.dumps(self.info) if raw is None else raw)
        data=[f.read_bytes() for f in (self.a,self.b,self.r)]
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([self.a,self.b,self.r]),expected)
        self.assertEqual(data,[f.read_bytes() for f in (self.a,self.b,self.r)])
        self.assertNotIn(str(self.a.parent),out.getvalue())
        self.assertNotIn(self.info['baseline_sha256'],out.getvalue())
    def test_unchanged_or_unrelated_growth(self):
        self.check(0)
        self.b.write_bytes(hall(section(21,22),section(1),section(12,2,11,13),section(3)))
        self.check(0)
    def test_geometry_and_indices(self):
        for j in (1,2,3):
            parts=self.parts.copy();parts[j]=section(9,7,10) if j==2 else section(7)
            self.b.write_bytes(hall(*parts));self.check(1)
        self.b.write_bytes(self.base[:-12]+struct.pack('<3I',0,2,1));self.check(1)
    def test_wrong_baseline_or_digest(self):
        self.a.write_bytes(hall(section(23),*self.parts[1:]));self.check(2)
        self.a.write_bytes(self.base);self.rows[0]['sha256']='0'*64;self.check(2)
    def test_missing_or_invalid_map(self):
        for k,v in [('scope','unknown'),('section',2),('section',True),('section',5),
                    ('vertices',[1,105]),('indices',[0,8]),('indices',[0,0]),
                    ('vertices',[-35,105]),('vertices',[0,70])]:
            old=self.rows[0][k];self.rows[0][k]=v;self.check(2);self.rows[0][k]=old
        self.check(2,'{"streams":[],"streams":[]}');self.rows.pop();self.check(2)
    def test_bad_candidate(self):
        for bad in [self.base[:-1],self.base+b'!',hall(*self.parts[:-1]),
                    hall(section(8),section(1,5),*self.parts[2:]),
                    self.base[:-4]+struct.pack('<I',8),
                    self.base[:12]+struct.pack('<f',float('inf'))+self.base[16:],
                    struct.pack('<III',1,2**32-1,3)]:
            self.b.write_bytes(bad);self.check(2)
    def test_untrusted_index_slice(self):
        self.rows[1]['indices']=[0,12]
        self.rows[1]['sha256']=sha(triangle(2)+struct.pack('<3I',0,1,2))
        self.check(2)
    def test_alias_and_special_files(self):
        self.r.write_text(json.dumps(self.info))
        link=self.a.parent/'pointer';link.symlink_to(self.b)
        pipe=self.a.parent/'pipe';os.mkfifo(pipe)
        with contextlib.redirect_stdout(io.StringIO()):
            for bad in (self.a,self.r,link,pipe,self.a.parent,self.a.parent/'missing'):
                self.assertEqual(main([self.a,bad,self.r]),2)

if __name__=='__main__':unittest.main()
