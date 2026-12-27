"""Independently compare the saved day and dusk scenes, including material settings."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parent

def vec(item):
    return tuple(item) if hasattr(item, '__iter__') or hasattr(item, 'to_tuple') else item

def field(items, key, width, dtype):
    a=np.zeros(len(items)*width, dtype=dtype)
    items.foreach_get(key, a)
    assert np.isfinite(a).all()
    return hashlib.sha256(a.tobytes()).hexdigest()

def settings(mat):
    nodes = {}
    for n in mat.node_tree.nodes:
        sockets = []
        for name, group in [('input', n.inputs),('output', n.outputs)]:
            for i,socket in enumerate(group):
                if socket.type in {'RGBA','VECTOR','VALUE','INT','BOOLEAN'}:
                    sockets.append((name,i,vec(socket.default_value)))
        nodes[n.name] = (n.bl_idname, getattr(n,'layer_name',''), sockets)
    wires = sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name,
                    l.to_socket.identifier) for l in mat.node_tree.links)
    return (nodes, wires)

def read(filename):
    bpy.ops.wm.open_mainfile(filepath=str(root / filename), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    objects, lights, cameras, materials, sections = {}, {}, {}, {}, {}
    for o in scene.objects:
        d=o.data
        transform = tuple(tuple(row) for row in o.matrix_world)
        if o.type=='MESH':
            assert o.name not in objects
            layers = [
                field(d.vertices,'co',3,np.float32),
                field(d.loops,'vertex_index',1,np.int32),
                field(d.polygons,'loop_start',1,np.int32),
                field(d.polygons,'material_index',1,np.int32),
                field(d.vertices,'normal',3,np.float32),
            ]
            layers.extend((l.name,field(l.data,'uv',2,np.float32)) for l in d.uv_layers)
            layers.extend((l.name,field(l.data,'color',4,np.float32)) for l in d.color_attributes)
            objects[o.name]=(transform,layers,[m.name for m in d.materials],o.hide_render)
            for m in d.materials:
                materials[m.name]=settings(m)
            if 'section' in o:
                assert o['section'] not in sections
                sections[o['section']]=len(d.loop_triangles)
        if o.type=='CAMERA':
            cameras[o.name]=(transform,d.type,d.lens,d.sensor_width,d.sensor_height,d.sensor_fit,
                             d.clip_start,d.clip_end,d.shift_x,d.shift_y,d.dof.use_dof)
        if o.type=='LIGHT':
            lights[o.name]=(transform,d.type,d.energy,tuple(d.color),o.hide_render)
    render=scene.render
    vs=scene.view_settings
    settings_common=(vs.view_transform,vs.look,vs.exposure,vs.gamma,render.pixel_aspect_x,
                     render.pixel_aspect_y,render.resolution_x/render.resolution_y,render.engine)
    return (objects, cameras, materials, sections, settings_common), lights

day, before=read('Day.blend')
dusk, after=read('Dusk.blend')
for name, initial, changed in zip(('meshes','cameras','materials','sections','display'),day,dusk):
    if initial!=changed:
        raise RuntimeError(name+' differs')
assert day[3]=={0:976,1:8076,2:34533}
assert {'Clock','Fountain','Arrival'}==set(day[1])
assert len(day[0])==9
assert before.keys() <= after.keys()
assert all(before[k]==after[k] for k in before if k!='Afternoon sun')
assert before['Afternoon sun'][:2]==after['Afternoon sun'][:2]
extra=sorted(after.keys()-before.keys())
assert len(extra)==9 and all(after[k][2]>0 for k in extra)
report={
    'meshes_equal_including_context':len(day[0]),
    'section_triangles_equal':day[3],
    'names_of_equal_cameras':sorted(day[1]),
    'equal_material_graphs_and_socket_defaults':len(day[2]),
    'color_management_and_aspect_equal':True,
    'preserved_original_local_lights':len(before)-1,
    'proposed_lights':extra,
}
(root/'verify.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
