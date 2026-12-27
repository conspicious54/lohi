"""Studio base and lighting for the isolated entrance study only."""
from math import atan,pi
def build(env):
    globals().update(env)
    sc.render.resolution_y=round(args.width*1.15)
    sc.view_settings.exposure=.15
    sun.rotation_euler=Vector((.74,.85,-1.12)).to_track_quat('-Z','Y').to_euler()
    sun.data.color=(1,.84,.70)
    sun.data.energy=4.25
    sun.data.angle=.12
    bg.inputs['Strength'].default_value=.82
    co=wt.nodes.new('ShaderNodeTexCoord')
    sep=wt.nodes.new('ShaderNodeSeparateXYZ')
    curve=wt.nodes.new('ShaderNodeMapRange')
    curve.inputs[1].default_value=.08
    curve.inputs[2].default_value=-.55
    ramp=wt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(1.16,1.4,1.75,1)
    ramp.color_ramp.elements[1].color=(.15,.42,.77,1)
    wt.links.new(co.outputs['Normal'],sep.inputs[0])
    wt.links.new(sep.outputs['Z'],curve.inputs[0])
    wt.links.new(curve.outputs['Result'],ramp.inputs[0])
    wt.links.new(ramp.outputs[0],bg.inputs['Color'])
    stucco=material('Plaster',(.84,.21,.22))
    ochre=material('Deep bronze',(.038,.016,.01))
    ground=material('Limestone',(.48,.34,.24))
    tile=material('Paver',(.74,.53,.37))
    noise_bump(tile,9,.008,.4)
    def box(name,x,y,z,w,d,h,mat):
        p=[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        faces=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
        return mesh(name,p,faces,mat)
    box('Studio plinth',0,-6,-.685,44,27,.58,ground)
    box('Studio floor',0,0,-.748,420,420,.24,ground)
    box('Interior shade',0,2.6,1.91,8,.12,5,ochre)
    for s in (-1,1):box('Side return',s*12.72,3.05,4.33,.52,6,9.32,stucco)
    pts=[];faces=[]
    for x in range(-19,19):
        for y in range(-16,5):
            i=len(pts)
            pts.extend([(1.12*x+dx,1.12*y+dy,-.388) for dx,dy in [(0,0),(1.11,0),(1.11,1.11),(0,1.11)]])
            faces.append((i,i+1,i+2,i+3))
    mesh('Square pavers',pts,faces,tile)
    for x,y,z,energy in [(0,-.65,3.6,80),(0,1.95,14,280),(-3,-1.5,2.94,32),(3,-1.5,2.94,32)]:
        l=bpy.data.lights.new('Gold wash','POINT');l.energy=energy;l.color=(1,.56,.24);l.shadow_soft_size=.7
        o=link('Warm wash',l,studio);o.location=(x,y,z)
    return [camera('Arrival',(3.6,-39.9,6.75),(0,0,11.85),43),
            camera('Clock',(-.65,-13.1,2.55),(0,-1.1,6.42),26),
            camera('Fountain',(10.78,-4.84,1.24),(8.56,-.51,1.32),32)]
