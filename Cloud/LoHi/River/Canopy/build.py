"""Build just the new trees. Optionally render both versions from the same two cameras."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from forms import Tree

SOURCE = HERE.parent / "Commons"
SITES = json.loads((SOURCE / "Trees.json").read_text())
STEMS = json.loads((HERE / "stems.json").read_text())["multistem"]
CAMERAS = {"Meadow": (141, 417, 60, (-.91, -.74, .75)),
           "Bank": (133, 327, 62, (.48, -1, .63))}


def make_layer(out, adjust):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = bpy.data.collections.new("Commons canopy")
    bpy.context.scene.collection.children.link(collection)
    palette = {}
    if len(SITES) != 271 or len({t["id"] for t in SITES}) != 271:
        raise ValueError("Review changed Commons inventory")
    for t in SITES:
        stems = STEMS.get(t["id"], 1)
        tree = Tree(t, stems, adjust)
        name = "Tree " + t["id"] + " • " + t["species"]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(tree.xyz, [], tree.tris)
        for tone in tree.colors:
            if tone not in palette:
                material = bpy.data.materials.new("Canopy " + tone)
                material.diffuse_color = tuple((int(tone[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)) + (1,)
                material.use_nodes = True
                surface = material.node_tree.nodes.get("Principled BSDF")
                surface.inputs["Base Color"].default_value = material.diffuse_color
                surface.inputs["Roughness"].default_value = .89
                palette[tone] = material
            mesh.materials.append(palette[tone])
        mesh.polygons.foreach_set("material_index", tree.tones)
        mesh.update()
        if mesh.validate():
            raise ValueError("Bad mesh " + name)
        ob = bpy.data.objects.new(name, mesh)
        collection.objects.link(ob)
        ob.location = (t["u"]-220, 335-t["v"], 0)
        for field in ("id", "u", "v", "species", "diameter", "date"):
            ob[field] = t[field]
        ob["form"] = tree.kind
        ob["stems"] = stems
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"Canopy.glb"), use_selection=True, export_extras=True)
    # Store only scene dependencies, excluding local browser and workspace state.
    scene = bpy.context.scene
    scene.render.filepath = "//CanopyPreview.png"
    bpy.data.libraries.write(str(out/"Canopy.blend"), {scene}, fake_user=True, compress=True)


def matched(out, draft, after_only):
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE/"Commons.blend"), load_ui=False, use_scripts=False)
    original = bpy.data.collections["03 • Screened trees"]
    if {o["id"] for o in original.objects} != {t["id"] for t in SITES}:
        raise ValueError("Unmatched original scene")
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(out/"Canopy.blend"), link=False) as (_, data):
        data.collections = ["Commons canopy"]
    new = data.collections[0]
    scene.collection.children.link(new)
    by_id = {o["id"]: o for o in original.objects}
    if any((o.location - by_id[o["id"]].location).length > .00002 for o in new.objects):
        raise ValueError("Changed placement")
    scene.render.resolution_x, scene.render.resolution_y = 1800, 1070
    scene.render.resolution_percentage = 48 if draft else 100
    scene.cycles.samples = 3 if draft else 14
    for view, (u, v, span, direction) in CAMERAS.items():
        camera = scene.camera
        vector = Vector(direction).normalized()
        camera.location = Vector((u-220, 335-v, 5)) + vector*150
        camera.rotation_euler = (-vector).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = span
        for phase in (("After",) if after_only else ("Before", "After")):
            original.hide_render = phase == "After"
            new.hide_render = phase == "Before"
            scene.render.filepath = str(out/(view+phase+".png"))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare", action="store_true", help="Render pairs using the sibling Commons.blend")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--no-lift", action="store_true", help="Reproduce the first design for screening")
    parser.add_argument("--after-only", action="store_true", help="Reuse unchanged baseline frames")
    parser.add_argument("--reuse", action="store_true", help="Re-render the existing Canopy.blend")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    output = args.output.resolve()
    output.mkdir(exist_ok=True, parents=True)
    if not args.reuse:
        make_layer(output, not args.no_lift)
    if args.compare:
        matched(output, args.draft, args.after_only)
