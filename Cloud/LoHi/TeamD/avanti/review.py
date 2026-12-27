"""Blender 4.3 background build. Private review context never enters the GLB."""

import argparse
import json
import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import avanti
from forms import Parts
from survey import HEIGHT_FT, ORIGIN, OUTLINE, YAW, local

# Positions, targets, 36 mm sensor focal lengths. Y points north.
VIEWS = {
    "Pecos": ((-12.42, -6.9, 0.67), (4.48, 8.37, 3.12), 28),
    "Threshold": ((-5.7, 6.34, 1.02), (0.1, 12.33, 1.68), 22),
    "Terraces": ((27.25, -17.54, -1.16), (19.95, 6.52, 2.84), 21),
    "Above": ((28.5, -28.5, 30.8), (18.2, 10.14, 2.3), 34),
}


def group(name, scene):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def context(c):
    p = Parts()
    p.use("Illustrative grade | exclude")

    def plane(mat, pts):
        p.solid(mat, pts, (0, 0, 0.32))

    # Split cross slope at the door and patio. All pavement is review context.
    X = [-140, -9.77, -4.3, -3.49, 0, 16.4, 38.0, 140]
    Y = [-160, -3.88, -2.4, 0, 10.5, 13.06, 23, 150]
    H = [-0.96, -0.96, -0.96, -0.96, -0.32, -0.32, 0.005, 0.005]
    for i, (x, X1) in enumerate(zip(X, X[1:])):
        for j, (y, Y1) in enumerate(zip(Y, Y[1:])):

            def pt(u, k):
                t = min(1.0, max(0.0, u / 16.4))
                grade = H[k] * (1 - t) + avanti.PATIO * t
                return (u, Y[k], grade - 0.326)

            m = "base"
            if i < 2 or j == 0:
                m = "road"
            elif i == 2 or j == 1:
                m = "lawn"
            elif i == 3 or j == 2:
                m = "paving"
            plane(m, [pt(x, j), pt(X1, j), pt(X1, j + 1), pt(x, j + 1)])
    for y in range(0, 24, 2):
        h = (
            min(0.0, -0.96 + 0.061 * y)
            if y < 11
            else min(0.0, -0.32 + 0.032 * max(0.0, y - 13.06))
        )
        p.bar("joint", (-3.49, y, h), (-0.01, y, h), 0.014)
    p.use("Distant masses | illustrative")
    for x, X1, y, Y1, z in [
        (-56, -19, 1, 25, 5.8),
        (42, 72, 0, 7, 10.6),
        (47, 55, 15, 22, 1.3),
        (-36, 16, -47, -24, 5.0),
        (-15, 34, 39, 58, 7.0),
        (35, 72, 60, 78, 10.8),
    ]:
        p.box("block", x, X1, y, Y1, -3.5, z)
        p.box("paper", x - 0.13, X1 + 0.13, y - 0.12, Y1 + 0.12, z, z + 0.26)
    return p.finish(c)


def studio(sc, c, width, samples):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = width
    sc.render.resolution_y = round(width * 0.625)
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.36
    w = bpy.data.worlds.new("Clear sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.52, 0.71, 1.0, 1.0)
    bg.inputs["Strength"].default_value = 0.86
    data = bpy.data.lights.new("Afternoon", "SUN")
    data.energy = 4.35
    data.angle = radians(4)
    data.color = (1.0, 0.885, 0.739)
    sun = bpy.data.objects.new("Afternoon", data)
    c.objects.link(sun)
    sun.rotation_euler = Vector((0.72, 0.76, -1.01)).to_track_quat("-Z", "Y").to_euler()
    cameras = {}
    for name, (origin, target, lens) in VIEWS.items():
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_end = 480
        cam = bpy.data.objects.new(name, data)
        c.objects.link(cam)
        cam.location = origin
        cam.rotation_euler = (
            (Vector(target) - Vector(origin)).to_track_quat("-Z", "Y").to_euler()
        )
        cameras[name] = cam
    return cameras


def stats(objects):
    import numpy as np

    totals = {}
    for obj in objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        v = np.empty(len(mesh.vertices) * 3, dtype="f")
        mesh.vertices.foreach_get("co", v)
        idx = np.empty(len(mesh.loop_triangles) * 3, dtype="i")
        mesh.loop_triangles.foreach_get("vertices", idx)
        a, b, c = v.reshape(-1, 3)[idx.reshape(-1, 3)].transpose(1, 0, 2)
        assert (
            np.isfinite(v).all()
            and np.linalg.norm(np.cross(b - a, c - a), axis=1).min() > 1e-8
        ), obj.name
        totals[obj.name] = len(a)
    return totals


def run():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("out", type=Path)
    arg.add_argument("--width", type=int, default=1200)
    arg.add_argument("--samples", type=int, default=16)
    arg.add_argument("--views", nargs="*", choices=VIEWS, default=list(VIEWS))
    arg.add_argument("--after-only", action="store_true")
    opts = arg.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = opts.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    model = group("45520 | Avanti", sc)
    objects = avanti.build(model)
    counts = stats(objects)
    glb = out / "Avanti.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", export_yup=True)
    proxy = group("Before | outline proxy", sc)
    p = Parts()
    p.slab(
        "block",
        [local(x, y) for x, y in OUTLINE],
        -3.44,
        5207 * 0.3048 - 1590 + HEIGHT_FT * 0.3048,
    )
    p.finish(proxy)
    context(group("Context only", sc))
    cameras = studio(sc, group("Review", sc), opts.width, opts.samples)
    sc.camera = cameras["Pecos"]
    proxy.hide_render = True
    proxy.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Avanti.blend"))
    for name in opts.views:
        sc.camera = cameras[name]
        for after in [True] if opts.after_only else [False, True]:
            model.hide_render = not after
            proxy.hide_viewport = proxy.hide_render = after
            sc.render.filepath = str(
                out / (name + ("-after.png" if after else "-before.png"))
            )
            bpy.ops.render.render(write_still=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    loaded = list(bpy.context.scene.objects)
    assert all(o.type == "MESH" for o in loaded)
    assert stats(loaded) == counts
    from verify import check

    audit = check(loaded, out)
    data = {
        "BUILDING_I": 45520,
        "east_north": ORIGIN,
        "yaw": YAW,
        "views": VIEWS,
        "reloaded_triangles": sum(counts.values()),
        "mesh_groups": counts,
        **audit,
    }
    (out / "audit.json").write_text(json.dumps(data, indent=2))
    print(data)


if __name__ == "__main__":
    run()
