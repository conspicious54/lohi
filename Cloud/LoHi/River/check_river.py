"""Run river checks on disposable copies so no local work is overwritten."""
import subprocess,sys,shutil,tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def run(cwd,*cmd):
    subprocess.run(cmd,cwd=cwd,check=True)
def py(cwd,script,*args):
    run(cwd,sys.executable,'-B',script,*args)
if not __debug__: raise SystemExit('Python assertions must be enabled')
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    ramp=d/'Ramp19'
    shutil.copytree(ROOT/'Ramp19',ramp)
    py(ramp,'check.py')
    py(ramp,'test_check.py')
    run(ramp,'c++','-std=c++17','-Wall','-Wextra','-Werror','test_aim.cpp','-o','test_aim')
    run(ramp,'./test_aim')
    py(ROOT/'North','check.py')
    for f in ['bake-a','bake-b']:
        py(ROOT/'Spur421','bake.py',d/f)
    assert (d/'bake-a/Spur421.hall').read_bytes()==(d/'bake-b/Spur421.hall').read_bytes()
    hall=ROOT.parent/'Pipeline'/'hall.py'
    py(d,hall,'--strict',d/'bake-a/Spur421.hall')
    checks=json.loads((ROOT/'Commons'/'Checks.json').read_text())
    assert checks['paths']==25 and checks['junctions']==15 and checks['trees']==271
    if (ROOT/'Commons'/'Commons.glb').is_file():
        py(ROOT/'Commons','verify.py')
    print('PASS riverfront geometry and replay checks. Unreal testing remains separate.')
