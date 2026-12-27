"""Render the actual three GLBs from a matched camera on path 420."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sightline import EYE, TARGET, HEIGHT, LENS, WIDTH, choose


def point(u, v, z):
    return Vector((u-220, 335-v, z))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commons", type=Path)
    parser.add_argument("near", type=Path)
    parser.add_argument("levels", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--mixed-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    destination = args.output.resolve()
    destination.mkdir(exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.commons.resolve()), load_ui=False, use_scripts=False)
    proxies = bpy.data.collections["03 • Screened trees"]
    proxies.hide_render = True
    reference = {o["id"]: o for o in proxies.objects}
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 48 if args.draft else 100
    scene.cycles.samples = 2 if args.draft else 12
    camera = scene.camera
    camera.data.type = "PERSP"
    camera.data.lens = LENS
    camera.data.clip_start = .05
    camera.location = point(*EYE)
    camera.rotation_euler = (point(*TARGET)-camera.location).to_track_quat("-Z", "Y").to_euler()
    # Warm light comes from the camera side so lower branches stay legible.
    bpy.data.objects["Low sun"].rotation_euler = Vector((-.48, .87, -1.05)).to_track_quat("-Z", "Y").to_euler()
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.57, .804, 1.0, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.08
    metadata, by_tier = {}, {}
    for name, path in [("Near", args.near), ("Middle", args.levels/"Middle.glb"), ("Far", args.levels/"Far.glb")]:
        before = set(scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
        imported = set(scene.objects) - before
        if len(imported) != 271 or {obj["id"] for obj in imported} != set(reference):
            raise ValueError(f"Wrong tree layer for {name}")
        if any((ob.location-reference[ob["id"]].location).length > .00002 for ob in imported):
            raise ValueError("Tree origin moved")
        metadata[name] = sum(len(p.vertices)-2 for ob in imported for p in ob.data.polygons)
        by_tier[name] = imported
        if not args.mixed_only:
            scene.render.filepath = str(destination/(name+".png"))
            bpy.ops.render.render(write_still=True)
        for obj in imported:
            obj.hide_render = True
    selected, metadata["view"] = choose(args.near, args.levels)
    for name, imported in by_tier.items():
        for obj in imported:
            obj.hide_render = selected[obj["id"]] != name
    scene.render.filepath = str(destination/"Mixed.png")
    bpy.ops.render.render(write_still=True)
    (destination/"reload.json").write_text(json.dumps(metadata, indent=2)+"\n")


if __name__ == "__main__":
    main()
