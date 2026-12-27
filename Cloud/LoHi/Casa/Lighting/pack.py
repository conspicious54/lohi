"""Build the portable HTML review from the study frames and luma checks."""
from pathlib import Path
from base64 import b64encode
import json

root = Path(__file__).resolve().parent
frames = {}
for camera in ['Entrance', 'Fountain']:
    for phase in ['Day', 'Ambient', 'Dusk']:
        stem = camera + phase
        frames[stem] = 'data:image/png;base64,' + b64encode((root / (stem+'RT.png')).read_bytes()).decode()
html = (root / 'study.html').read_text()
html = html.replace('__IMAGES__', json.dumps(frames))
html = html.replace('__METRICS__', (root / 'readings.json').read_text())
(root / 'LightStudy.html').write_text(html)
