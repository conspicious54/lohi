"""Prepare candidate references for existing Grove foliage. No tree geometry."""
import json

import numpy as np
import shapely as sh


def candidates(reach, bank, walk, out):
    sites = [r for r in reach.trees if reach.park.contains(sh.Point(r['x'], r['y']))]
    records = []
    xy = np.array([[t['x'], t['y']] for t in sites])
    xy = np.rint(xy * 100) / 100
    z, off = bank.sample(xy)
    _, gap = walk.sample(xy)
    structures = sh.union_all(list(reach.bridges.values()))
    with (out/'Cuernavaca.trees').open('x', encoding='utf-8') as f:
        count = 0
        for t, point, base, miss, dist in zip(sites, xy, z, off, gap):
            reasons = []
            if t['species'].split(',')[0] != 'Cottonwood':
                reasons.append('species')
            if miss > .001 or dist > 18:
                reasons.append('outside study')
            if dist < 3:
                reasons.append('path')
            if structures.distance(sh.Point(point)) < 5:
                reasons.append('structure')
            record = dict(t, hold=reasons)
            if not reasons:
                # Team C display scale by historic diameter bin. Height is illustrative.
                lower = int(t['diameter_class'].split()[0])
                scale = min(1.25, .65 + .025*lower)
                yaw = int(t['site_id'])*137 % 360
                x, y = np.rint(point*100).astype(int)
                f.write(f'{count%3},{x},{y},{round(base*100)},{scale:.3f},{yaw}\n')
                count += 1
                record['line'] = count
            records.append(record)
    with (out/'Cuernavaca-sites.json').open('x', encoding='utf-8') as f:
        json.dump(records, f, indent=2)
    print(f'{count} cottonwood candidates, {len(records)-count} held sites')


def check_grove(reach, bank, walk, out):
    sites = json.loads((out/'Cuernavaca-sites.json').read_bytes())
    eligible = [s for s in sites if not s['hold']]
    rows = np.loadtxt(out/'Cuernavaca.trees', delimiter=',', ndmin=2)
    assert rows.shape == (len(eligible), 6) and np.isfinite(rows).all()
    assert np.isin(rows[:, 0], [0, 1, 2]).all()
    assert ((.65 <= rows[:, 4]) & (rows[:, 4] <= 1.25)).all()
    assert ((0 <= rows[:, 5]) & (rows[:, 5] <= 360)).all()
    members = {t['site_id']: t for t in reach.trees if reach.park.contains(sh.Point(t['x'], t['y']))}
    assert len(sites) == len(members) == len({t['site_id'] for t in sites})
    for n, (t, row) in enumerate(zip(eligible, rows), start=1):
        src = members[t['site_id']]
        assert src['species'] == t['species'] and src['species'].split(',')[0] == 'Cottonwood'
        assert n == t['line'] and row[0] == (n-1)%3
        assert np.array_equal(np.rint(np.array([src['x'], src['y']])*100), row[1:3])
    xy = rows[:, 1:3]/100
    z, off = bank.sample(xy)
    assert off.max() < .001 and np.array_equal(np.rint(z*100), rows[:, 3])
    _, d = walk.sample(xy)
    clearance = d - .24*rows[:, 4]
    assert clearance.min() > 2
    print(f'{len(xy)} anchored Grove candidates, minimum modeled trunk margin {clearance.min():.3f} m')
