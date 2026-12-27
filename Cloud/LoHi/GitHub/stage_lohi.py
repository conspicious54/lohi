#!/usr/bin/env python3
"""Inspect LoHiAvanti locally. Copy only reviewed source categories into a new folder."""
from __future__ import annotations

import argparse
import ctypes
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata

PROJECT = 'LoHiAvanti.uproject'
DEP = 'Saved/Browser/lohi-streets'
LOCK = {'package.json', 'package-lock.json'}
META = LOCK | {'pyproject.toml', 'requirements.txt', 'requirements-dev.txt', 'uv.lock',
               'poetry.lock', 'tsconfig.json', 'pnpm-lock.yaml', 'yarn.lock'}
SOURCE = set('.h .hpp .hxx .c .cc .cpp .cxx .cs .inl .inc .mm .m .swift .ispc .usf .ush'.split())
GENERATORS = SOURCE | set('.py .mjs .cjs .js .ts .tsx .jsx .sh .zsh .command .html .css .glsl .json .geojson'.split())
ROOT = {PROJECT, 'Play LoHi.command'} | META
TREES = {'Source','Config','Tools','Plugins','Shaders','Scripts','Content'}
PRUNE = set('node_modules __pycache__ venv vendor binaries deriveddatacache intermediate saved savegames logs backup backups temp tmp cache dist build review browser personal privatekeys credentials secrets thirdparty'.split())
PRIVATE = re.compile(r'(^|[._ -])(auth|secrets?|credentials?|passwords?|cookies?|tokens?|sessions?|account|private[-_ ]?keys?|keychain|id_rsa|certificates?|userdata|payroll|tax|resume|personal|contacts?|bookmarks?|history|profile|gusto|oauth|wallet|passwd|savegames?)([._ -]|$)|^defaultcrypto|^user(settings)?[.]|^.*\.bak\.',re.I)
TOKEN = re.compile(r'''(?ix)
 -----BEGIN[ A-Z0-9_-]*PRIVATE[ ]KEY-----
 |(?:gh[pousr]_|github_pat_|xox[baprs]-|sk-(?:proj-)?|AIza|npm_|glpat-|ya29\.)[a-z0-9_.-]{16,}
 |\b(?:AKIA|ASIA)[A-Z0-9]{16}\b
 |\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}
 |(?:https?|git|ssh|ftp)://[^\s/"'@]+:[^\s/"'@]+@
 |(?:https?|git|ftp)://[^\s/"'@]+@
 |\b(?:bearer|basic)\s+[a-z0-9_/+.=-]{12,}
 |(?:[?&](?:sig|signature|key|x-amz-signature|access_token|token)=)[^\s&"']{4,}
''')
ASSIGN = re.compile(r'''(?ix)(?:password|passwd|secret|api[-_]?key|access[-_]?key|private[-_]?key|signing[-_]?key|encryption[-_]?key|auth[-_]?token|access[-_]?token|refresh[-_]?token|token|authorization|client[-_]?secret|cookie)["']?\s*[:=]\s*(?:TEXT\s*\(\s*)?["']?([^\s"'\],;)}]{3,})''')
MAX = 32*1024**2
LARGE = 5*1024**2
ODIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

class Stop(Exception):
    pass

def mark(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode, st.st_nlink

def suspect(text):
    if TOKEN.search(text):
        return True
    for match in ASSIGN.finditer(text):
        value=match[1]
        if value.lower() not in {'null', 'none', 'false', 'true', 'nullptr', 'undefined'} and not value.startswith(('${','getenv(', 'os.environ','process.env.')):
            return True
    return False

def role(path, is_dir):
    """Allowlist only project code and explicitly named metadata."""
    parts=path.split('/')
    top,name=parts[0],parts[-1]
    low=name.lower()
    if low.startswith('.') or (low in PRUNE and top!='Saved') or PRIVATE.search(name):
        return None
    if any(ord(c)<32 or c in '\\:=' for c in name) or TOKEN.search(name):
        return None
    if top=='Saved':
        if is_dir and path in {'Saved','Saved/Browser',DEP}: return 'metadata'
        if not is_dir and path in {DEP+'/'+n for n in LOCK}: return 'metadata'
        return None
    if len(parts)==1:
        if is_dir: return 'asset' if name=='Content' else 'tree' if name in TREES else None
        return 'project' if name in ROOT else None
    if top not in TREES: return None
    if top=='Content' or (top=='Plugins' and 'Content' in parts): return 'asset'
    if is_dir: return 'tree'
    ext=Path(name).suffix.lower()
    if top=='Plugins':
        if ext=='.uplugin': return 'plugin'
        top=next((s for s in parts[1:-1] if s in {'Config','Source','Shaders'}), '')
    if top in {'Source','Shaders'} and ext in SOURCE: return 'source'
    if top=='Config' and ext=='.ini' and not low.startswith(('editorperprojectusersettings','gameusersettings','defaulteditorperprojectusersettings')):
        return 'config'
    if top in {'Tools','Scripts'}:
        if name in META: return 'metadata'
        if ext in GENERATORS: return 'tools'
    return None

def read_file(fd, name, stamp):
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
    with os.fdopen(os.open(name,flags,dir_fd=fd),'rb') as f:
        if mark(os.fstat(f.fileno()))!=stamp: raise Stop('Input changed during open')
        data=f.read(MAX+1)
        if len(data)!=stamp[2] or mark(os.fstat(f.fileno()))!=stamp:
            raise Stop('Input changed during read')
    return data

def scan(root, out=None):
    records={}
    paths=set()
    totals=defaultdict(Counter)
    skipped=Counter()
    warnings=[]
    large=[]
    def add(group,n):
        totals[group].update(files=1,bytes=n,over_100_MiB=int(n>=100*1024**2))
    def visit(fd, parent='', assets=False):
        fixed={'Saved':{'Browser'},'Saved/Browser':{'lohi-streets'},DEP:LOCK}
        names=fixed[parent] if parent in fixed else os.listdir(fd)
        for name in sorted(names):
            path=f'{parent}/{name}' if parent else name
            if not parent and name not in ROOT|TREES|{'Saved'}: continue
            if parent in ('Saved','Saved/Browser',DEP) and path not in {'Saved/Browser', DEP, DEP+'/package.json', DEP+'/package-lock.json'}: continue
            try:
                st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            except FileNotFoundError:
                if parent in fixed: continue
                raise
            if stat.S_ISLNK(st.st_mode):
                skipped['symbolic links']+=1
                continue
            directory=stat.S_ISDIR(st.st_mode)
            group='asset' if assets else role(path,directory)
            if not group:
                private_name=PRIVATE.search(name) or TOKEN.search(name) or name.lower().startswith(('.env','.npmrc','.netrc'))
                skipped['sensitive or private name' if private_name else 'outside allowlist']+=1
                if stat.S_ISREG(st.st_mode): add('other excluded files',st.st_size)
                continue
            if directory:
                sub=os.open(name,ODIR,dir_fd=fd)
                try:
                    if os.fstat(sub).st_ino!=st.st_ino or os.fstat(sub).st_dev!=st.st_dev: raise Stop('Directory changed during scan')
                    visit(sub,path,group=='asset')
                finally:
                    os.close(sub)
                continue
            if not stat.S_ISREG(st.st_mode):
                skipped['special files']+=1
                continue
            if group=='asset':
                ext=Path(name).suffix.lower()
                kind='Unreal' if ext in {'.uasset','.umap','.uexp','.ubulk'} else 'geometry' if ext in {'.hall','.blend','.fbx','.glb','.obj','.gltf'} else 'images' if ext in {'.png','.jpg','.jpeg','.tga','.exr','.webp'} else 'other'
                add('excluded assets / '+kind,st.st_size)
                continue
            if st.st_nlink!=1:
                skipped['hard links']+=1
                continue
            if st.st_size>MAX:
                add('oversize candidates',st.st_size)
                warnings.append(dict(path=path,reason='over 32 MiB'))
                continue
            key=unicodedata.normalize('NFC',path).casefold()
            if key in paths: raise Stop('Ambiguous file names')
            paths.add(key)
            stamp=mark(st)
            data=read_file(fd,name,stamp)
            try: text=data.decode('utf-8-sig')
            except UnicodeDecodeError: text='\x00'
            if '\x00' in text or suspect(text):
                warnings.append(dict(path=path,reason='non-UTF8 or binary' if '\x00' in text else 'possible credential'))
                continue
            if path==PROJECT:
                try: desc=json.loads(text)
                except ValueError: raise Stop('Invalid project descriptor') from None
                if not isinstance(desc,dict) or not isinstance(desc.get('FileVersion'),int):
                    raise Stop('Invalid project descriptor')
            if st.st_size>=LARGE: large.append(dict(path=path,bytes=st.st_size))
            records[path]=(stamp,hashlib.sha256(data).hexdigest())
            add('source / '+group,st.st_size)
            if out:
                target=out/path
                target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                with target.open('xb') as f: f.write(data)
                target.chmod(0o700 if st.st_mode&0o111 else 0o600)
    fd=os.open(root,ODIR)
    try: visit(fd)
    finally: os.close(fd)
    if PROJECT not in records: warnings.append(dict(path=PROJECT,reason='required project descriptor missing or excluded'))
    if not any(p.startswith('Source/LoHiAvanti/') and p.endswith('.cpp') for p in records):
        warnings.append(dict(path='Source/LoHiAvanti',reason='no module implementation'))
    summary=dict(included_files=len(records), included_bytes=sum(v[0][2] for v in records.values()),
                 groups=totals,skips=skipped,review_required=warnings,large_candidates=large,
                 missing_lohi_streets_manifests=sorted({DEP+'/'+n for n in LOCK}-records.keys()),
                 dependency_manifests=[p for p in records if p.startswith('Saved/') or p.split('/')[-1] in META])
    return records,summary

def publish(src,dst):
    # Exclusive atomic directory move on local Mac and Linux filesystems.
    # If the call or filesystem is unsupported, decline to publish.
    libc=ctypes.CDLL(None,use_errno=True)
    a,b=os.fsencode(src),os.fsencode(dst)
    if sys.platform=='darwin' and hasattr(libc,'renamex_np'):
        status=libc.renamex_np(a,b,4)  # RENAME_EXCL
    elif sys.platform.startswith('linux') and hasattr(libc,'renameat2'):
        status=libc.renameat2(-100,a,-100,b,1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise Stop('Exclusive directory move unavailable')
    if status: raise Stop('Exclusive directory move failed. Choose a new local destination')

def stage(root,dest=None):
    root=Path(root).expanduser()
    if root.is_symlink(): raise Stop('Project must be a real directory')
    root=root.resolve(strict=True)
    if not os.path.lexists(root/PROJECT):
        return {'mode':'scan','review_required':[{'reason':'Missing LoHiAvanti.uproject'}]}
    if dest is not None:
        dest=Path(dest).expanduser()
        if dest.name in {'','.','..'} or dest.name.startswith('.'): raise Stop('Choose a new visible folder')
        dest=dest.parent.resolve(strict=True)/dest.name
        if set(dest.parts)&{'.git','.ssh','.gnupg','.aws'}: raise Stop('Use an ordinary local folder')
        if dest.is_relative_to(root) or any(os.path.samefile(p,root) for p in dest.parents) or os.path.lexists(dest): raise Stop('Destination must be new and outside the project')
    initial,report=scan(root)
    report['mode']='scan'
    if dest is None or report['review_required']: return report
    with tempfile.TemporaryDirectory(prefix='.lohi-',dir=dest.parent) as temp:
        copied,second=scan(root,Path(temp))
        if copied!=initial or second['review_required']:
            raise Stop('Source changed during staging. Retry after edits settle')
        for rel,(_,digest) in copied.items():
            if hashlib.sha256((Path(temp)/rel).read_bytes()).hexdigest()!=digest:
                raise Stop('Snapshot verification failed')
        final,third=scan(root)
        if final!=initial or third['review_required']: raise Stop('Source changed during verification')
        publish(temp,dest)
    report['mode']='snapshot'
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--snapshot',type=Path,help='new local directory outside LoHiAvanti')
    args=parser.parse_args()
    try:
        report=stage(args.project,args.snapshot)
    except Stop as e:
        print(json.dumps({'error':str(e)}))
        return 2
    except (OSError, RuntimeError, ValueError) as e:
        print(json.dumps({'error':'Local filesystem or data error','type':type(e).__name__}))
        return 2
    print(json.dumps(report,ensure_ascii=True,sort_keys=True,indent=2))
    return 2 if report['review_required'] else 0

if __name__=='__main__':
    sys.exit(main())
