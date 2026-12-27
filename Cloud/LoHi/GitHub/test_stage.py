"""Only synthetic, disposable fixtures. No network, real user data, or Git required."""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import stage_lohi as tool

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.project=Path(self.tmp.name)/'LoHiAvanti'
        self.dest=self.project.parent/'source'
        self.good={tool.PROJECT:'{"FileVersion": 3}', 'Source/LoHiAvanti/Game.cpp':'int main(){}',
                   'Source/LoHiAvanti/Private/Game.h':'#pragma once','Source/LoHiAvanti.Build.cs':'// module',
                   'Config/DefaultGame.ini':'[game]\nname=example','Tools/Build.py':'print("ok")',
                   'Tools/RidgeGrade.json':'[1,2]','Tools/Model.mjs':'export {}','Play LoHi.command':'echo demo',
                   'Plugins/One/One.uplugin':'{}','Plugins/One/Source/Module.cpp':'// Example',
                   tool.DEP+'/package.json':'{}',tool.DEP+'/package-lock.json':'{}'}
        for f,data in self.good.items(): self.write(f,data)
    def write(self,f,s):
        path=self.project/f
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(s if isinstance(s,bytes) else s.encode())
        return path
    def test_default_readonly_and_scope(self):
        for path in ['Saved/SaveGames/LoHiProgressV1.sav', 'Saved/Browser/session.json',tool.DEP+'/.npmrc',
                     tool.DEP+'/node_modules/pkg/index.js','Source/.env','Tools/.git/config','Tools/credentials.json',
                     'Tools/node_modules/app/index.js','Tools/personal/profile.json','Config/DefaultCrypto.ini',
                     'Tools/keys.pem','Source/ThirdParty/T.cpp','Review/LoHi/Photos.py','Plugins/Test/Binaries/cache.cpp',
                     'Unrelated.py','Binaries/One/Game.cpp']:
            self.write(path,'DO_NOT_INCLUDE')
        self.write('Content/Buildings/a.uasset','x'*8)
        self.write('Content/Tools/Sneaky.py','x'*6)
        self.write('Plugins/One/Content/c.hall','m'*3)
        self.write('Content/Maps/b.umap','').open('wb').close()
        with (self.project/'Content/Maps/b.umap').open('wb') as f: f.truncate(105*1024**2)
        (self.project/'Play LoHi.command').chmod(0o755)
        out=subprocess.run([sys.executable,'-B',str(Path(tool.__file__)),str(self.project)],capture_output=True,text=True,check=True)
        r=json.loads(out.stdout)
        self.assertEqual(r['included_files'],len(self.good))
        self.assertEqual(r['groups']['excluded assets / Unreal']['over_100_MiB'],1)
        self.assertEqual(r['groups']['excluded assets / geometry']['bytes'],3)
        self.assertNotIn('DO_NOT_INCLUDE',out.stdout+out.stderr)
        self.assertEqual(r['mode'],'scan')
        self.assertEqual(list(self.project.parent.iterdir()),[self.project])
        self.assertEqual(tool.stage(self.project,self.dest)['mode'],'snapshot')
        result={p.relative_to(self.dest).as_posix():p.read_text() for p in self.dest.rglob('*') if p.is_file()}
        self.assertEqual(self.good,result)
        self.assertTrue(os.access(self.dest/'Play LoHi.command',os.X_OK))
    def test_secrets_and_binary_block_without_output_values(self):
        demo='ghp_'+'Example12345678'*3
        for i,value in enumerate(['api_key="EXAMPLE_PRIVATE_VALUE"',demo,'https://user:example@host/',
                                   '-----BEGIN PRIVATE KEY-----','{"access_token":"private_fixture"}',b'abc\0xyz']):
            self.write('Tools/Model%d.py'%i,value)
        report=tool.stage(self.project,self.dest)
        self.assertEqual(len(report['review_required']),6)
        self.assertFalse(self.dest.exists())
        self.assertNotIn('private_fixture',json.dumps(report))
        self.assertNotIn(demo,json.dumps(report))
    def test_never_overwrite_or_write_under_project(self):
        self.dest.mkdir()
        (self.dest/'existing').write_text('keep')
        for dest in [self.dest,self.project/'new',self.project]:
            with self.assertRaises(tool.Stop):tool.stage(self.project,dest)
        self.assertEqual((self.dest/'existing').read_text(),'keep')
    def test_links(self):
        target=self.write('Review/Secrets/key.py','do not include')
        (self.project/'Tools/link.py').symlink_to(target)
        (self.project/'Source/linked').symlink_to(target.parent)
        os.link(target,self.project/'Tools/linked.py')
        r=tool.stage(self.project,self.dest)
        self.assertEqual(r['skips']['symbolic links'],2)
        self.assertEqual(r['skips']['hard links'],1)
        self.assertEqual(r['included_files'],len(self.good))
        self.assertFalse(any(p.is_symlink() for p in self.dest.rglob('*')))
    def test_race(self):
        original=tool.scan
        for mutation in ['add','modify','remove','symlink']:
            def checked(path,out=None):
                result=original(path,out)
                if out:
                    p=self.project/'Tools/Build.py'
                    if mutation=='add': self.write('Tools/Extra.py','new')
                    if mutation=='modify': p.write_text('other')
                    if mutation in ['remove','symlink']: p.unlink()
                    if mutation=='symlink': p.symlink_to(self.project/'Tools/Model.mjs')
                return result
            with patch.object(tool,'scan',checked),self.assertRaises(tool.Stop):
                tool.stage(self.project,self.dest)
            self.assertFalse(self.dest.exists())
            self.assertEqual(list(self.project.parent.iterdir()),[self.project])
            path=self.project/'Tools/Build.py'
            if path.is_symlink(): path.unlink()
            self.write('Tools/Build.py','initial')
    def test_late_destination(self):
        publish=tool.publish
        def guarded(src,dest):
            dest.mkdir()
            publish(src,dest)
        with patch.object(tool,'publish',guarded),self.assertRaises(tool.Stop):
            tool.stage(self.project,self.dest)
        self.assertEqual(list(self.dest.iterdir()),[])
    def test_wrong_project(self):
        (self.project/tool.PROJECT).unlink()
        self.assertTrue(tool.stage(self.project,self.dest)['review_required'])
        self.assertFalse(self.dest.exists())
    def test_oversize(self):
        with self.write('Tools/Large.json','').open('wb') as f:f.truncate(tool.MAX+1)
        self.assertTrue(tool.stage(self.project,self.dest)['review_required'])
        self.assertFalse(self.dest.exists())

if __name__=='__main__':unittest.main()
