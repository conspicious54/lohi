"""Compile a private fixture. No game source, engine install or network required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, os

root = Path(__file__).resolve().parent
with TemporaryDirectory(dir=root) as tmp:
    work = Path(tmp)
    (work / 'UmatillaStops.h').write_bytes((root/'evidence/UmatillaStops.h.txt').read_bytes())
    (work / 'UmatillaVariation.h').write_bytes((root/'UmatillaVariation.h').read_bytes())
    # Replay the full range of post-mix residues instead of relying on random seeds.
    (work / 'VisitPlan.h').write_text('namespace LoHiVisit { inline unsigned Mix(unsigned x){return x;} }\n')
    for source in ["probe.cpp", "stress.cpp"]:
        exe = str(work / 'check')
        subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O2', '-Wall', '-Wextra',
                        '-Werror', '-pedantic', '-I', str(work), str(root/'tests'/source), '-o', exe], check=True)
        subprocess.run([exe], check=True)
