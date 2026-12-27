"""Replay against exported float32 positions, including every park connection."""
import numpy as np
import shapely as sh
from shapely.ops import substring

from instances import check_instances
from reference import SEAM, ACROSS
from surface import hall, tangents


def load(folder, name):
    path = folder/(name+'.hall')
    stats, = hall.inspect(path)
    assert not stats['degenerate'] and not stats['opposed_normals']
    (_, v, f), = hall.sections(path)
    return v['pos'][f].astype(float)*.01


class Walk:
    def __init__(self, tri):
        self.tri = tri
        flat = tri.reshape(-1, 3)
        assert len(np.unique(flat[:, :2], axis=0)) == len(np.unique(flat, axis=0))
        a, b, c = tri.transpose(1,0,2)
        norm = np.cross(c-a, b-a)
        assert norm[:, 2].min() > 0
        self.grad = -norm[:, :2]/norm[:, 2:]
        faces = sh.polygons(tri[:, :, :2])
        self.tree = sh.STRtree(faces)
        self.plan = sh.coverage_union_all(faces)
        assert self.plan.is_valid and abs(self.plan.area - sh.area(faces).sum()) < .0001
        assert len(sh.get_parts(self.plan)) == 2
        sh.prepare(self.plan)

    def height(self, xy):
        ix, face = self.tree.query(sh.points(xy), predicate='intersects')
        assert len(np.unique(ix)) == len(xy), 'gap in walking mesh'
        a = self.tri[face, 0]
        z = np.zeros(len(xy))
        z[ix] = a[:, 2] + ((xy[ix]-a[:, :2])*self.grad[face]).sum(axis=1)
        return z

    def replay(self, line):
        d = np.linspace(.005, line.length-.005, int(np.ceil(line.length/.25))+1)
        xy = sh.get_coordinates(line.interpolate(d))
        z = self.height(xy)
        grade = np.diff(z)/np.linalg.norm(np.diff(xy, axis=0), axis=1)
        assert abs(grade).max() < .053 and abs(np.diff(z)).max() < .014
        return z, max(0, grade.max())


def transfers(site, walk):
    """Turn from each incident arm to every other, including both tees on 7418."""
    nodes = {xy for line in site.paths.values() for xy in [line.coords[0], line.coords[-1]]}
    junctions = turns = 0
    for xy in sorted(nodes):
        point = sh.Point(xy)
        arms = []
        for line in site.paths.values():
            if point.distance(line) >= .001:
                continue
            d = line.project(point)
            for end in (max(0, d-2), min(line.length, d+2)):
                if abs(end-d) > .01:
                    arms.append(substring(line, d, end))
        if len(arms) < 2:
            continue
        junctions += 1
        assert walk.plan.contains(point.buffer(.65))
        for a in arms:
            for b in arms:
                if a is not b:
                    walk.replay(sh.LineString([*a.coords[::-1], *b.coords[1:]]))
                    turns += 1
    assert (junctions, turns) == (35, 176)
    print(f'{turns} directed transfers at {junctions} confirmed junctions')


def check(site, folder):
    walk = Walk(load(folder, 'Walk'))
    plan = walk.plan
    assert plan.boundary.hausdorff_distance(site.walk.boundary) < .001
    assert sorted(len(g.interiors) for g in plan.geoms) == [3, 6]
    assert plan.disjoint(site.decks) and plan.disjoint(site.water)
    assert plan.intersection(site.roads).difference(site.overhead).is_empty
    assert plan.disjoint(site.held[4886]) and plan.disjoint(site.held[4888])
    assert plan.disjoint(substring(site.gap, .005, site.gap.length-.005))
    for side in np.linspace(-1, 1, 4):
        point = [*(SEAM + side*ACROSS*1.524), 0]
        assert np.linalg.norm(walk.tri - point, axis=2).min() < .0002
    v, _ = tangents(site, walk.tri.mean(axis=1)[:, :2])
    long = abs((v*walk.grad).sum(axis=1)).max()
    cross = abs((v[:, ::-1]*[-1,1]*walk.grad).sum(axis=1)).max()
    print(f'{len(walk.tri)} walk triangles. Longitudinal {long:.4%}, transverse {cross:.4%}')
    assert long < .05 and cross < .019

    count, length, widths = 0, 0, []
    for key, line in site.paths.items():
        assert line.difference(plan).length < .003
        # A circular gauge permits bends. Skip one radius at the open caps.
        r = site.widths[key]/2
        gauge = substring(line, r+.01, line.length-r-.01)
        width = 2*gauge.distance(plan.boundary)
        assert width >= 2*r - .018, (key, width, 2*r)
        z, up = walk.replay(line)
        back, down = walk.replay(line.reverse())
        assert np.allclose(z, back[::-1], atol=1e-5)
        count += 2*len(z)
        length += line.length
        widths.append(width)
        print(f'{key:6} {line.length:7.3f} m, width ≥ {width:.3f} m, uphill {up:.2%} / {down:.2%}')
    transfers(site, walk)
    print(f'{length:.3f} m, {count} probes, minimum width {min(widths):.3f} m')
    print(f'Outfall hold {site.gap.length:.3f} m. Water setback {plan.distance(site.water):.3f} m')

    check_instances(site, folder, plan)
    # Conservative clearance screen across all modeled heights.
    for name in ('Rails', 'Meadow', 'Ground', 'WaterReference'):
        tri = load(folder, name)
        hulls = sh.convex_hull(sh.multipoints(tri[:, :, :2]))
        table = sh.STRtree(hulls)
        if name == 'Ground':
            assert not len(table.query(plan.buffer(-.002), predicate='intersects'))
            continue
        nearest = table.nearest(plan)
        clearance = hulls[nearest].distance(plan)
        print(name, f'{clearance:.3f} m clear')
        assert clearance > .12
