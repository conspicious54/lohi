"""Recreate the cloud review meshes and run offline checks. Requires npm ci in Bridge/Source."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys, shutil, hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'Pipeline'))
from hall import inspect

def run(where,*args):
    subprocess.run(args,cwd=where,check=True)
def python(path,*args):
    run(path.parent,sys.executable,'-B',path.name,*args)
def main():
    if not __debug__:raise SystemExit('Assertions are needed. Run without Python optimization.')
    src=ROOT/'Bridge'/'Source'
    if not (src/'node_modules'/'three').is_dir():raise SystemExit('Run npm ci --ignore-scripts --prefix Bridge/Source first')
    for path in ['Pipeline/test_hall.py','GitHub/test_stage.py','Traffic/test_replay.py','Traffic/test_policy.py']:
        python(ROOT/path)
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        # Keep the reference separated from new bakes even in an Unreal checkout.
        for name in ('a','b'):
            work=folder/name
            work.mkdir()
            run(work,'node',src/'Generate.mjs')
            run(work,'node',ROOT/'Casa'/'Casa.mjs')
            for filename,counts in [('Road.hall',[4077]),('Span.hall',[27329,784,22426]),('ArrivalAligned.hall',[976,8076,34533])]:
                data=inspect(work/filename)
                assert [s['triangles'] for s in data]==counts
                assert not any(s['opposed_normals'] or s['degenerate'] for s in data)
                if name=='b':
                    payload=(work/filename).read_bytes()
                    assert payload==(folder/'a'/filename).read_bytes()
                    print(filename,hashlib.sha256(payload).hexdigest())
        project=folder/'MacFixture'
        tools=project/'Tools'/'CasaBonita'
        tools.mkdir(parents=True)
        # Reverse the one-file patch on a disposable copy, then bake the uncorrected geometry.
        # The relative imports of this cloud fixture are retained.
        original=tools/'Arrival.mjs'
        shutil.copyfile(ROOT/'Casa'/'Arrival.mjs',original)
        diff=ROOT/'Casa'/'lettering.patch'
        run(project,'git','apply','--reverse',diff)
        before=original.read_text().replace('../Bridge/Source/',src.as_uri()+'/')
        original.write_text(before)
        shim=(ROOT/'Casa'/'Casa.mjs').read_text().replace('../Bridge/Source/',src.as_uri()+'/').replace('ArrivalAligned.hall','Arrival.hall')
        (tools/'test.mjs').write_text(shim)
        run(folder,'node',tools/'test.mjs')
        python(ROOT/'Casa'/'check.py',folder/'Arrival.hall',folder/'b'/'ArrivalAligned.hall')
        run(project,'git','apply','--check',diff)
        run(project,'git','apply',diff)
        assert original.read_text()==(ROOT/'Casa'/'Arrival.mjs').read_text().replace('../Bridge/Source/',src.as_uri()+'/')
        # Recreate the study on the same flat datum with the compatible RoomKit subset.
        for f in ['RoomKit.mjs','StreetArt.mjs']:
            shutil.copyfile(src/f,project/'Tools'/f)
        (project/'Tools'/'node_modules').symlink_to(src/'node_modules',target_is_directory=True)
        for f in (ROOT/'Neighborhood'/'Tools').glob('*.mjs'):
            shutil.copyfile(f,project/'Tools'/f.name)
        run(project,'node','Tools/BakeWest34Infill.mjs','--study')
        files=sorted((project/'Review/West34Study').glob('*.hall'))
        parts=[s for file in files for s in inspect(file)]
        assert sum(p['triangles'] for p in parts)==19412
        assert all(not p['opposed_normals'] and not p['degenerate'] for p in parts)
        python(ROOT/'Neighborhood'/'Review'/'check_entries.py',project/'Review/West34Study')
    if (ROOT/'Survey'/'Source'/'Trees.geojson').exists():
        python(ROOT/'Survey'/'verify.py')
    print('PASS cloud review. Unreal runtime tests require the complete project.')
if __name__=='__main__':main()
