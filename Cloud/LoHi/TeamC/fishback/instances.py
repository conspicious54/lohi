"""Prepare private cottonwood candidates. Never emit replacement canopy geometry."""
import csv
import json

import numpy as np
import shapely as sh

from surface import hall


def ground_z(folder, xy):
    """Anchor to the actual exported ground triangle under each rounded stem."""
    (_, vertices, faces), = hall.sections(folder/'Ground.hall')
    tri = vertices['pos'][faces].astype(float)/100
    lo, hi = tri[:, :, :2].min(axis=1), tri[:, :, :2].max(axis=1)
    for p in xy:
        near = tri[((lo <= p) & (p <= hi)).all(axis=1)]
        heights = []
        for a, b, c in near:
            n = np.cross(c-a, b-a)
            if n[2] > 1e-8 and sh.Polygon([a[:2], b[:2], c[:2]]).covers(sh.Point(p)):
                heights.append(a[2] - (p-a[:2])@n[:2]/n[2])
        assert heights and np.ptp(heights) < .001, p
        yield round(100 * heights[0])


def candidates(site, folder, dry):
    grove = dry.difference(site.overhead.buffer(5)).difference(site.decks.buffer(5))
    grove = grove.difference(site.roads.buffer(6)).difference(site.gap.buffer(12))
    grove = grove.buffer(-3.65).intersection(site.area)
    sites, rows = [], []
    for t in site.trees:
        if not sh.contains_xy(grove, t['x'], t['y']):
            continue
        record = dict(t, row=None)
        sites.append(record)
        if not t['species'].startswith('Cottonwood'):
            continue
        record['row'] = len(rows)
        rows.append(record)

    xy = np.rint([[100*t['x'], 100*t['y']] for t in rows]).astype(int)
    with (folder/'Fishback.trees').open('x', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        for t, p, z in zip(rows, xy, ground_z(folder, xy/100)):
            # Illustrative size bands only. Preserve the inventory class for review.
            lower = int(t['diameter_class'].split()[0])
            scale = min(1.25, .65 + .025 * lower)
            writer.writerow([t['row'] % 3, *p, z, round(scale, 3), t['site_id']*137 % 360])
    with (folder/'Sites.json').open('x') as file:
        json.dump(sites, file, indent=2)
    print(f'{len(rows)} cottonwood candidates, {len(sites)-len(rows)} held for species matching')


def check_instances(site, folder, plan):
    with (folder/'Fishback.trees').open() as file:
        entries = np.array(list(csv.reader(file)), dtype=float)
    sites = json.loads((folder/'Sites.json').read_text())
    rows = [t for t in sites if t['row'] is not None]
    assert rows and entries.shape == (len(rows), 6)
    assert np.isfinite(entries).all() and len(set(t['site_id'] for t in sites)) == len(sites)
    inventory = {t['site_id']: t for t in site.trees}
    for t in sites:
        assert inventory[t['site_id']] == {k:v for k,v in t.items() if k != 'row'}
        assert (t['row'] is not None) == t['species'].startswith('Cottonwood')
    for i, (t, entry) in enumerate(zip(rows, entries)):
        k, x, y, z, scale, yaw = entry
        assert t['row'] == i and t['species'].startswith('Cottonwood') and k == i % 3
        assert np.linalg.norm([x/100-t['x'], y/100-t['y']]) < .0072
        assert .6 < scale <= 1.25 and 0 <= yaw < 360
    xy = entries[:, 1:3]/100
    assert np.array_equal(entries[:, 3], list(ground_z(folder, xy)))
    clear = sh.distance(sh.points(xy), plan) - .24*entries[:, 4]
    assert clear.min() > 3
    print(f'Candidate trunk envelope clearance {clear.min():.3f} m. Check actual Groves in Unreal.')
