"""Check generated HALL faces in both travel directions, independently of Unreal."""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely as sh

from grove import check_grove
from mesh import hall, overlap, read_top
from reach import Elevation, Reach


def sweep(walk, surface, reverse):
    coords = np.asarray(walk.line.coords)
    if reverse:
        coords = coords[::-1]
    line = sh.LineString(coords)
    xy = sh.get_coordinates(sh.segmentize(line, .5))
    z, gap = surface.sample(xy)
    assert gap.max() < .001, (walk.name, 'center gap', gap.max())
    grade = np.diff(z)/np.linalg.norm(np.diff(xy, axis=0), axis=1)
    assert np.max(np.abs(grade)) < .061, (walk.name, grade.min(), grade.max())
    # Check full-width support along each chord, including both normals at
    # every bend. Keep 25 mm per edge for curve simplification and precision.
    sections = []
    for a, b in zip(coords, coords[1:]):
        length = np.linalg.norm(b-a)
        points = np.linspace(a, b, 1+int(np.ceil(length/.5)))
        offset = (b-a)[::-1]*[1, -1]/length*(walk.width/2-.025)
        sections.append(np.stack([points+offset, points-offset], axis=1))
    edges = np.vstack(sections)
    _, miss = surface.sample(edges.reshape(-1, 2))
    assert miss.max() < .001, (walk.name, 'edge gap', miss.max())
    return z, grade


def connections(reach, solid):
    # Compare path components built from exact retained endpoints with the
    # geometric components of the reloaded triangle mesh. This catches both
    # missing transfers and a false join between disconnected pieces.
    by_point = defaultdict(set)
    for i, walk in enumerate(reach.walks):
        for xy in (walk.line.coords[0], walk.line.coords[-1]):
            by_point[xy].add(i)
    expected = [{i} for i in range(len(reach.walks))]
    joins = 0
    for xy, ids in by_point.items():
        if len(ids) < 2:
            continue
        joins += 1
        assert solid.contains(sh.Point(xy).buffer(1.15)), xy
        joined = set().union(*(part for part in expected if part & ids))
        expected = [part for part in expected if not part & ids] + [joined]
    actual = []
    for part in sh.get_parts(solid):
        actual.append({i for i, w in enumerate(reach.walks)
                       if part.contains(w.line.interpolate(.5, normalized=True))})
    assert {frozenset(c) for c in actual} == {frozenset(c) for c in expected}
    print(f'{joins} shared endpoint junctions across {len(actual)} separate pavement components')


def holds(reach, solid):
    assert solid.disjoint(reach.omit) and solid.disjoint(reach.water)
    assert len(sh.get_parts(solid)) == 9, 'Review any changed connections'
    assert solid.distance(reach.streets[339472]) > 1.5
    assert solid.distance(reach.streets[355467]) > 6
    for candidate in reach.ref['rockmont_review']:
        assert not candidate['enabled'] and solid.distance(sh.Point(candidate['at_xy'])) > 3
    for road in reach.streets.values():
        hit = road.intersection(solid)
        if not hit.is_empty:
            assert any(reach.bridges[i].covers(hit) for i in (604, 808, 843)), hit
    # Validate both transfers. At the projected overpass, only the underlying
    # east-bank path may be present. No transfer tip or deck surface is built.
    for xy in reach.ref['transfer_points']:
        ends = [w.name for w in reach.walks if w.line.boundary.distance(sh.Point(xy)) < .001]
        assert len(ends) == 3 and solid.contains(sh.Point(xy))
    below = sh.Point(reach.ref['excluded_junction_xy'])
    assert [w.name for w in reach.walks if w.line.distance(below) < 3] == ['2874b']
    assert solid.contains(below)
    for deck in (290, 397, 398):
        # No continuous paved route along the upper crossing.
        center = reach.bridges[deck].intersection(reach.water)
        assert not center.is_empty and solid.disjoint(center)
    for gap in (422, 1367, 1368):
        assert solid.disjoint(reach.bridges[gap])


def clearance(out, surface):
    _, dz = overlap(read_top(out / 'Bank.hall'), surface)
    assert dz.max() < -.01, 'Terrain penetrates the walk'
    print(f'Minimum pavement lift above overlapping terrain {-dz.max()*1000:.1f} mm')
    for key in ('Planting', 'Handrails'):
        (_, v, f), = hall.sections(out / (key + '.hall'))
        xyz = v['pos'][f].astype(float) / 100
        hull = sh.convex_hull(sh.multipoints(xyz[:, :, :2]))
        # Offset the whole projected triangle, including beam and post edges.
        assert not len(surface.index.query(hull, predicate='dwithin', distance=.2)[0]), key


def verify(reach, dem, out):
    for name in ('Bank', 'Water', 'Walk', 'Edges', 'Handrails', 'Planting'):
        rec, = hall.inspect(out/(name+'.hall'))
        assert not rec['opposed_normals'] and not rec['degenerate'], name
    s = read_top(out / 'Walk.hall')
    assert np.all(np.linalg.det(s.edges[:, :, :2]) < 0)
    assert sh.coverage_is_valid(s.tris)
    solid = sh.coverage_union_all(s.tris)
    assert solid.is_valid
    assert abs(solid.area-reach.paving.area) < .1
    assert solid.buffer(.001).covers(sh.union_all(reach.lines))
    connections(reach, solid)
    holds(reach, solid)
    clearance(out, s)
    check_grove(reach, read_top(out / 'Bank.hall'), s, out)
    a, b = reach.axes(s.xyz[s.faces, :2].mean(axis=1))
    longitudinal = np.max(abs((s.grad*a).sum(axis=1)))
    lateral = np.max(abs((s.grad*b).sum(axis=1)))
    assert longitudinal < .061 and lateral < .02
    print(f'{len(s.faces):,} faces, grade {longitudinal:.3%}, transverse {lateral:.3%}')
    delta = np.abs(s.xyz[:, 2] - dem(s.xyz[:, :2]))
    print(f'Maximum pavement vertex adjustment from DEM {delta.max():.3f} m')
    samples = 0
    slopes = []
    for walk in reach.walks:
        z, grade = sweep(walk, s, False)
        back, reverse = sweep(walk, s, True)
        assert np.allclose(z, back[::-1]) and np.allclose(grade, -reverse[::-1])
        samples += len(z)
        slopes.append(np.max(np.abs(grade)))
    width = min(w.width for w in reach.walks)-.05
    total = sum(w.line.length for w in reach.walks)
    print(f'{total:,.3f} m across {len(reach.walks)} pieces, {samples:,} center samples each way')
    print(f'Peak sampled grade {max(slopes):.3%}, narrowest tested band {width:.4f} m')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('survey', 'north', 'dem', 'out'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(Reach(args.survey, args.north), Elevation(args.dem), args.out)
