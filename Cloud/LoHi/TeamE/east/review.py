"""Compare district GLBs against the same Denver building envelopes at three fixed eyes."""
import argparse
import json
from pathlib import Path
import numpy as np
import shapely
import trimesh
from embreex import mesh_construction, rtcore_scene
from PIL import Image
from scene import CAMERAS, EAST, SITES, grade

# Cylindrical projection. Vertical extent is in tangent-plane units at a one-metre radius.
LEFT, SPAN, TOP, BOTTOM = -12, 126, .27, -.07


def footprint(row):
    # GIS XY rings are already in the district frame. Preserve courtyards.
    polygon = shapely.Polygon(row['rings'][0], row['rings'][1:])
    if not polygon.is_valid:
        polygon = shapely.make_valid(polygon)
    return polygon


def solid(row, polygon):
    for part in shapely.get_parts(polygon):
        if part.area <= 0:
            continue
        xy, faces = trimesh.creation.triangulate_polygon(part, engine='earcut')
        bottom = grade(row['GROUND_ELE'])
        top = bottom + row['BLDG_HEIGH'] * .3048
        # Continue walls below the local grade to close gaps between neighbouring pads.
        roof = np.column_stack((xy, np.full(len(xy), top)))[faces]
        yield roof
        for ring in (part.exterior, *part.interiors):
            xy = np.array(ring.coords)
            upper = np.column_stack((xy, np.full(len(xy), top)))
            lower = upper.copy()
            lower[:, 2] = min(bottom, -8)
            yield np.stack((lower[:-1], lower[1:], upper[1:]), 1)
            yield np.stack((lower[:-1], upper[1:], upper[:-1]), 1)


def district(rows, names, outlines):
    owners = {oid: name for name in names for oid in SITES[name][1]}
    assert len(owners) == sum(len(SITES[name][1]) for name in names)
    found = set()
    parts = {name: [] for name in ('context', *names)}
    for row, polygon in zip(rows, outlines.geometries, strict=True):
        if row['BLDG_HEIGH'] <= 0:
            continue
        oid = row['OBJECTID']
        name = owners.get(oid, 'context')
        if name in names:
            assert SITES[name][0] == row['BUILDING_I'] and oid not in found, row
            found.add(oid)
        parts[name].extend(solid(row, polygon))
    assert found == set(owners), 'Survey changed, review missing roof IDs'
    return {name: np.concatenate(items).astype('f') for name, items in parts.items()}


def scene(groups):
    world = rtcore_scene.EmbreeScene()
    for triangles in groups:
        mesh_construction.TriangleMesh(world, np.ascontiguousarray(triangles, 'f'))
    return world


def rays(eye, density):
    w = SPAN * density
    scale = density * 180 / np.pi
    h = round((TOP - BOTTOM) * scale)
    angle = np.radians(LEFT + (np.arange(w) + .5) / density)
    horizontal = np.column_stack((np.cos(angle), np.sin(angle)))
    for j in range(0, h, 32):
        rows = np.arange(j, min(j+32, h))
        d = np.empty((len(rows), w, 3), 'f')
        d[:, :, :2] = horizontal
        d[:, :, 2] = TOP - (rows[:, None] + .5) / scale
        d = d.reshape(-1, 3)
        yield np.full_like(d, eye), d


def read_model(path):
    # glTF Y-up -> district (east, south, up). Respect node transforms.
    model = trimesh.load_scene(path, process=False)
    triangles, colors = [], []
    for node in model.graph.nodes_geometry:
        matrix, key = model.graph[node]
        mesh = model.geometry[key].copy().apply_transform(matrix)
        assert np.isfinite(mesh.vertices).all() and mesh.area_faces.min() > 1e-7
        triangles.append(mesh.triangles[:, :, [0, 2, 1]])
        mat = mesh.visual.material
        assert mat.alphaMode in ('OPAQUE', None) and mat.baseColorTexture is None
        colors.append(np.tile(mat.baseColorFactor[:3] / 255, (len(mesh.faces), 1)))
    tris = np.concatenate(triangles).astype('f')
    # Match unordered triangles, including reversed copies, to a millimetre.
    faces = {tuple(sorted(map(tuple, t))) for t in np.round(tris*1000).astype(int)}
    assert len(faces) == len(tris), f'Duplicated triangle in {path}'
    return tris, np.concatenate(colors).astype('f'), len(colors)


def audit(rows, outlines, name, tris, lod):
    building, ids, height = SITES[name]
    base, = {grade(r['GROUND_ELE']) for r in rows if r['OBJECTID'] in ids}
    assert len(tris) <= (5000 if lod == 'near' else 600)
    assert abs(float(tris[:, :, 2].min()) - base) < .01
    assert abs(float(tris[:, :, 2].max()) - base - height) < .01
    polygons = shapely.polygons(tris[:, :, :2].astype('d'))
    plan = shapely.union_all(polygons[shapely.area(polygons) > 1e-7])
    target, collisions = [], {}
    for index in outlines.query(plan):
        row, shape = rows[index], outlines.geometries[index]
        if row['OBJECTID'] in ids:
            target.append(shape)
        elif plan.intersects(shape):
            overlap = plan.intersection(shape).area
            if overlap > .1:
                collisions[row['OBJECTID']] = round(overlap, 3)
    assert len(target) == len(ids)
    city = shapely.union_all(target)
    score = plan.intersection(city).area / plan.union(city).area
    assert score > .90, (building, score)
    assert not collisions, (name, collisions)
    return plan, dict(triangles=len(tris), plan_iou=round(score, 5), height_m=round(height, 3),
                base_m=round(base, 4), records=ids)


def draw(world, eye, directions, materials):
    """Opaque first hit, hard afternoon shadows, cool ambient light and distance haze."""
    hit = world.run(eye, directions, output=1)
    ids, prim = hit['geomID'], hit['primID']
    keep = ids >= 0
    sky = np.clip(directions[:, 2:3]*3.3, 0, 1)
    rgb = np.array([1., .901, .748], 'f') + sky * np.array([-.65, -.345, -.016], 'f')
    rgb[directions[:, 2] < 0] = (.22, .28, .29)
    if not keep.any():
        return ids, rgb
    depth = hit['tfar'][keep, None]
    xyz = eye[keep] + directions[keep]*depth
    normals = hit['Ng'][keep]
    normals /= np.maximum(1e-8, np.linalg.norm(normals, axis=1, keepdims=True))
    normals[(normals*directions[keep]).sum(axis=1) > 0] *= -1
    sun = np.array([-.83, .33, .45], 'f')
    light = np.maximum(0, (normals*sun).sum(axis=1))
    facing = light > 0
    if facing.any():
        lit = xyz[facing] + .025*normals[facing]
        light[facing] *= world.run(lit, np.full_like(lit, sun)) == -1
    base = np.empty_like(normals)
    for i, palette in enumerate(materials):
        mask = ids[keep] == i
        base[mask] = palette if palette.ndim == 1 else palette[prim[keep][mask]]
    ambient = (.35 + .17*normals[:, 2:3]) * np.array([.71, .88, 1.14], 'f')
    direct = light[:, None] * np.array([1.32, 1.08, .83], 'f')
    haze = 1-np.exp(-depth/8600)
    rgb[keep] = base*(ambient+direct)*(1-haze) + haze*np.array([.71, .794, .85], 'f')
    return ids, rgb


def render(groups, materials, density, folder, tag):
    world = scene(groups.values())
    names = list(groups)[1:]
    palette = np.array([.425, .478, .51], 'f')
    colors = [palette] + [materials.get(n, palette) for n in names]
    result = {}
    for camera, eye in CAMERAS.items():
        pixels, hits = [], []
        for origins, directions in rays(eye, density):
            ids, rgb = draw(world, origins, directions, colors)
            hits.append(ids)
            pixels.append(np.uint8(255*np.clip(rgb, 0, 1)**(1/2.2)+.5))
        image = np.concatenate(pixels).reshape(-1, SPAN*density, 3)
        Image.fromarray(image).save(folder / f'{camera}-{tag}.png')
        labels = np.concatenate(hits).reshape(image.shape[:2])
        stats = {}
        for i, name in enumerate(names, 1):
            y, x = np.where(labels == i)
            stats[name] = dict(pixels=len(x))
            if len(x):
                stats[name]['bounds'] = list(map(int, (x.min(), y.min(), x.max()+1, y.max()+1)))
        result[camera] = stats
        print(tag, camera, {n: s['pixels'] for n, s in stats.items()}, flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('models', nargs='+', type=Path)
    parser.add_argument('--combined', action='store_true', help='Require all four Team E bakes')
    parser.add_argument('--density', type=int, default=48, choices=(24, 48, 96))
    args = parser.parse_args()
    names = list(SITES) if args.combined else list(EAST)
    rows = json.loads(args.survey.read_text())
    outlines = shapely.STRtree([footprint(row) for row in rows])
    groups = district(rows, names, outlines)
    output = args.destination
    output.mkdir(parents=True, exist_ok=False)
    report = dict(cameras=CAMERAS, px_per_degree=args.density, survey_records=len(rows),
                  context_triangles=len(groups['context']), models={}, views={})
    report['views']['before'] = render(groups, {}, args.density, output, 'before')
    for lod in ('near', 'far'):
        colors, stats, plans = {}, {}, {}
        for name in names:
            paths = [d / f'{name}_{lod}.glb' for d in args.models]
            path, = [p for p in paths if p.is_file()]
            groups[name], colors[name], slots = read_model(path)
            plan, stats[name] = audit(rows, outlines, name, groups[name], lod)
            assert all(plan.disjoint(p) for p in plans.values()), 'Landmark overlaps another site'
            plans[name] = plan
            stats[name]['primitives'] = slots
            stats[name]['glb_bytes'] = path.stat().st_size
            print(name, lod, stats[name]['triangles'], stats[name]['plan_iou'], flush=True)
        report['models'][lod] = stats
        report['views'][lod] = render(groups, colors, args.density, output, lod)
    (output / 'counts.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
