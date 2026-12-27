"""Read the six Cycles frames at matched film positions before RT denoising."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

out = Path(__file__).resolve().parent
# Rectangles in pixels, top-left inclusive, bottom-right exclusive.
areas = {
    'Entrance': {'Lettering and clock': [68, 304, 662, 442],
                 'Left door jamb': [196, 567, 277, 751],
                 'Threshold': [206, 771, 520, 813]},
    'Fountain': {'Upper bowl': [294, 256, 446, 351],
                 'Lower cascade': [237, 431, 514, 566],
                 'Front coping': [229, 582, 515, 620]},
}

report = {}
for view, regions in areas.items():
    report[view] = {}
    for treatment in ['Day', 'Ambient', 'Dusk']:
        with Image.open(out / f'{view}{treatment}.png') as im:
            assert im.size == (740, 851) and im.mode == 'RGB'
            pixels = np.asarray(im)
        values = {}
        for name, (x, y, r, b) in regions.items():
            roi = pixels[y:b, x:r]
            luma = roi @ np.array([.2126, .7152, .0722])
            values[name] = {
                'bounds': [x, y, r, b],
                'mean_luma_8bit': round(float(luma.mean()), 2),
                'all_channels_255_percent': round(float((roi == 255).all(axis=2).mean()*100), 4),
            }
        report[view][treatment] = values
    for name in regions:
        summary = [report[view][k][name]['mean_luma_8bit'] for k in ['Day','Ambient','Dusk']]
        print(view, name, summary)
        assert summary[1] < summary[2], name
        assert report[view]['Dusk'][name]['all_channels_255_percent'] < 1
(out / 'readings.json').write_text(json.dumps(report, indent=2)+'\n')
