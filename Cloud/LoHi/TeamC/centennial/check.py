"""Read the emitted HALL triangles back and test the east bank walk."""
from collections import Counter
import json

import numpy as np
import shapely as sh
from shapely.geometry import Point
from shapely.ops import nearest_points, substring

from build import inputs
from east import East, load_dem, sample
from hall import inspect, sections


def triangles(folder, name):
    path = folder/(name+'.hall')
    report, = inspect(path)
    assert not report['degenerate'] and not report['opposed_normals']
    (_, vertices, faces), = sections(path)
    return vertices['pos'][faces].astype(float)*.01


def gradients(xyz):
    edges = xyz[:, 1:] - xyz[:, :1]
    return np.linalg.solve(edges[:, :, :2], edges[:, :, 2:])[:, :, 0]


def evaluate(xyz, slope, index, xy):
    anchor = xyz[index, 0]
    return anchor[:, 2] + np.sum((xy-anchor[:, :2])*slope[index], axis=1)


def check_groves(east, folder, plan, terrain, bank):
    records = json.loads((folder/'Centennial.sites.json').read_text())
    rows = np.loadtxt(folder/'Centennial.trees', delimiter=',', ndmin=2)
    assert rows.shape[1] == 6 and np.isfinite(rows).all()
    assert np.isin(rows[:, 0], [0, 1, 2]).all()
    assert ((rows[:, 4] >= .9) & (rows[:, 4] <= 1.4)).all()
    assert ((rows[:, 5] >= 0) & (rows[:, 5] < 360)).all()
    assert len({r['site_id'] for r in records}) == len(records)
    inventory = {r['site_id']: r for r in east.trees}
    seen = set()
    for item in records:
        source = inventory[item['site_id']]
        assert all(source[k] == item[k] for k in ('x', 'y', 'species'))
        if item['status'] == 'hold':
            assert item['reason'] and 'row' not in item
            continue
        assert item['status'] == 'candidate' and source['species'].startswith('Cottonwood')
        i = item['row']-1
        assert 0 <= i < len(rows) and i not in seen
        seen.add(i)
        assert np.allclose(rows[i, 1:3]*.01, [source['x'], source['y']], atol=.00001, rtol=0)
    assert len(seen) == len(rows)
    xy = rows[:, 1:3]*.01
    assert len(np.unique(xy, axis=0)) == len(rows)
    pts = sh.points(xy)
    hits, ids = sh.STRtree(terrain).query(pts, predicate='covered_by')
    assert len(np.unique(hits)) == len(rows)
    z = evaluate(bank, gradients(bank), ids, xy[hits])
    assert np.max(np.abs(z-rows[hits, 3]*.01)) < .001, 'Grove candidate root floats'
    margin = sh.distance(plan, pts) - rows[:, 4]*.24
    assert margin.min() >= 1.5
    return dict(candidates=len(rows), held=len(records)-len(rows), trunk_margin_m=round(margin.min(), 3))


def validate(east, dem, folder):
    slab = triangles(folder, 'Walk')
    links = Counter((tuple(a), tuple(b)) for face in slab for a, b in zip(face, face[[1, 2, 0]]))
    assert all(n == 1 and links[b, a] == 1 for (a, b), n in links.items())
    normals = np.cross(slab[:, 2]-slab[:, 0], slab[:, 1]-slab[:, 0])
    top = slab[normals[:, 2] > 0]
    mesh = sh.polygons(top[:, :, :2])
    index = sh.STRtree(mesh)
    plan = sh.coverage_union_all(mesh)
    assert plan.is_valid and plan.geom_type == 'Polygon'
    assert len(plan.interiors) == len(east.lines)-len(east.ends)+1 == 31
    assert abs(plan.area-sh.area(mesh).sum()) < .001
    assert plan.symmetric_difference(east.plan).area < .2
    assert plan.disjoint(east.water) and plan.distance(east.decks) > .3
    assert abs(plan.distance(east.bridges[707])-.42) < .01
    assert plan.distance(east.trails[912][1]) > 5
    assert plan.disjoint(east.trails[6524][1].difference(east.lines['6189a'].buffer(2)))
    endpoint = Point(east.lines['3542'].coords[-1])
    _, target = nearest_points(endpoint, east.roads[367113][1])
    assert abs(endpoint.distance(target)-4.257) < .001
    assert sh.shortest_line(endpoint, target).intersection(plan).length < .002
    for street_id, (_, line) in east.roads.items():
        overlap = line.intersection(plan)
        if not overlap.is_empty:
            assert sh.union_all([east.bridges[i] for i in (277, 278, 610)]).covers(overlap), street_id

    slope = gradients(top)
    worst = np.linalg.norm(slope, axis=1).max()
    assert worst < .02, 'study face gradient exceeded two percent'
    expanded = plan.buffer(.009)
    sh.prepare(expanded)
    for k, line in east.lines.items():
        assert expanded.covers(line.buffer(east.radius[k], cap_style='flat')), k

    # Raycast the actual top triangles at regular stations and all mapped junctions.
    # Direction reversal recomputes stations from the other end, including partial last steps.
    tests, forward, reverse = [], [], []
    for k, line in {**east.lines, **east.walks}.items():
        for direction in (1, -1):
            road = line if direction == 1 else line.reverse()
            start = .03 if east.ends[road.coords[0]] == 1 else 0
            stop = road.length - (.03 if east.ends[road.coords[-1]] == 1 else 0)
            dist = np.append(np.arange(start, stop-.001, .4), stop)
            xy = sh.get_coordinates(sh.line_interpolate_point(road, dist))
            probes, ids = index.query(sh.points(xy), predicate='covered_by')
            unique, loc = np.unique(probes, return_index=True)
            assert len(unique) == len(xy), (k, direction, 'gap')
            z = evaluate(top, slope, ids[loc], xy)
            grade = np.diff(z)/np.linalg.norm(np.diff(xy, axis=0), axis=1)
            assert np.max(np.abs(grade)) < .02
            tests.append((len(xy), np.abs(grade).max()))
            if k in east.lines:
                (forward if direction > 0 else reverse).extend(z-sample(dem, xy))
    # Measure station loss at each flat end for a 35 cm radius. This catches
    # the kink at 1699 whose safe turnback is earlier than a straight cut.
    setback_by_tip = {}
    inset = plan.buffer(-.35)
    for k, line in east.lines.items():
        loss = line.difference(inset)
        if loss.is_empty:
            continue
        assert loss.geom_type == 'LineString' and loss.length < .60, (k, loss)
        assert east.ends[line.coords[-1]] == 1 and loss.coords[-1] == line.coords[-1], k
        assert inset.covers(substring(line, 0, line.length-loss.length-.001)), k
        setback_by_tip[k] = round(loss.length, 3)
    assert set(setback_by_tip) == {'6189a', '3544f', '3542', '1699', '1705', '2056'}

    sh.prepare(plan)
    for name in ('Rail', 'Plants'):
        objects = triangles(folder, name)
        projected = sh.convex_hull(sh.multipoints(objects[:, :, :2]))
        assert not sh.intersects(plan, projected).any(), name
        assert not sh.intersects(east.decks, projected).any(), name
        if name == 'Rail':
            setback = sh.distance(plan, sh.union_all(projected)).item()
            assert setback > .14
    # Compare the piecewise linear elevations at every vertex of every overlapping
    # triangle pair. The difference has its extrema at the clipped polygon's vertices.
    bank = triangles(folder, 'Bank')
    ground = sh.polygons(bank[:, :, :2])
    assert not sh.intersects(east.decks, ground).any()
    terrain = sh.coverage_union_all(ground)
    assert terrain.is_valid and terrain.covers(plan), 'unsupported terrain seam'
    g, t = index.query(ground, predicate='intersects')
    shared = sh.intersection(ground[g], mesh[t])
    xy, parent = sh.get_coordinates(shared, return_index=True)
    clearance = (evaluate(top, slope, t[parent], xy)
                 - evaluate(bank, gradients(bank), g[parent], xy))
    assert clearance.min() > .01, clearance.min()
    assert clearance.max() < .16, clearance.max()

    return dict(pieces=len(east.lines), centre_metres=round(sum(g.length for g in east.lines.values()), 3),
                walks_m={k: round(v.length, 3) for k, v in east.walks.items()},
                paths_checked_each_way=len(tests)//2, probes=sum(n for n, _ in tests),
                top_triangles=len(top), area_m2=round(plan.area, 3),
                narrowest_m=round(min(east.radius.values())*2, 4), max_face_percent=round(100*worst, 4),
                max_probe_percent=round(100*max(s for _, s in tests), 4),
                dem_max_residual_m=round(np.abs(forward+reverse).max(), 3),
                dem_rms_residual_m=round(np.mean(np.square(forward+reverse))**.5, 3),
                turnback_m=setback_by_tip, rail_setback_m=round(setback, 3), min_ground_recess_m=round(clearance.min(), 3),
                grove=check_groves(east, folder, plan, ground, bank))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    args = inputs()
    print(json.dumps(validate(East(args.survey, args.south), load_dem(args.dem), args.out), indent=2))
