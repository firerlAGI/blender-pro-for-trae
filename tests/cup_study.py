"""Offline integration study, independent of the TRAE A/B benchmark. Units in millimetres."""
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector
from math import cos, sin, pi

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae/scripts/vendor'))
import lathe_mesh, camera_frame, build_pbr_material

assert bpy.app.background and not bpy.data.filepath
out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=False)
clay = '--clay' in sys.argv
scene = bpy.context.scene
for ob in list(scene.objects):
    bpy.data.objects.remove(ob,do_unlink=True)
scene.unit_settings.scale_length = .001
scene.unit_settings.length_unit = 'MILLIMETERS'
scene.render.engine = 'CYCLES'
scene.cycles.samples = 6 if clay else 32
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 960
scene.render.resolution_percentage = 50 if clay else 100
scene.render.image_settings.file_format='PNG'
scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.34,.34,.34,1)
scene.view_settings.look = 'AgX - Medium High Contrast'

def finish(name, color, roughness, preset='ceramic'):
    result = build_pbr_material.run(name=name,preset=preset,color=color)
    mat = bpy.data.materials[result['material']]
    shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = roughness
    return mat

grey = finish('Porcelain test',(.64,.64,.64),.56)
green = finish('Petrol glaze',(.06,.31,.31),.23)
ivory = finish('Warm slip',(.96,.897,.767),.24)
biscuit = finish('Exposed stoneware',(.72,.48,.30),.64)
brass = finish('Honey lustre',(.97,.73,.39),.29,'brass')

def mesh(name, vertices, faces, materials):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    assert not data.validate()
    ob = bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    for mat in materials:
        data.materials.append(grey if clay else mat)
    for face in data.polygons:
        face.use_smooth=True
    return ob

def revolve(name, profile, materials, bands):
    n = 192
    verts, faces = lathe_mesh.lathe_mesh(profile,n)
    ob = mesh(name,verts,faces,materials)
    for edge, slot in bands.items():
        for i in range(edge*n,(edge+1)*n):
            ob.data.polygons[i].material_index=slot
    return ob

dish = [(0,2.5),(41,2.5),(42,2.3),(43,.4),(43.5,0),(46.5,0),(47,.35),(47.5,2.1),
        (49,2.6),(55,3.2),(62,4.4),(69,6.5),(75,9.2),(78,11.2),(78.5,12.3),
        (78.3,13.3),(77.6,14),(76.7,14.15),(76,13.94),(75.4,13.7),(74.4,13.15),
        (73.8,12.8),(73.1,12.45),(69,10.5),(63,8.2),(57,7.1),(51,6.6),(43,6.3),
        (37,6.2),(35,6.1),(33.8,5.5),(32.6,5.0),(31,4.9),(0,4.9)]
saucer = revolve('Saucer',dish,[ivory,green,brass,biscuit],{3:3,4:3,5:3,14:1,15:1,16:1,17:1,18:1,19:1,21:2})
profile = [(0,3),(23.7,3),(24.7,2.6),(25.3,.4),(26,0),(29,0),(29.5,.5),(29.8,2.8),
           (30,4),(30.6,4.8),(32,5.6),(34,7),(36,9),(38.4,12),(40.6,16),
           (42.4,21),(43.6,27),(44.3,34),(44.7,41),(45.1,49),(45.7,56),(46.3,60),
           (46.7,61.8),(46.9,62.7),(46.65,63.4),(46,63.9),(45.3,64),(44.5,63.8),
           (44,63.2),(43.3,60),(42.7,56),(42.1,49),(41.7,41),(41.2,34),(40.3,27),
           (38.8,21),(36.1,16),(32.6,12.5),(28.3,10.3),(23,9),(16,8.4),(0,8.4)]
cup = revolve('Cup',profile,[green,ivory,biscuit,brass],{**{i:1 for i in range(25,len(profile)-1)},3:2,4:2,5:2,6:2,22:3,23:3,24:3})
cup.location.z=4.9
# Curved tapered grip, end faces terminate inside the wall.
verts, faces = [], []
a,b,c,d = [Vector(v) for v in [(44.3,0,50),(84,0,62),(79,0,21),(39.5,0,19)]]
n,m = 64,32
for i in range(n+1):
    t=i/n
    u=1-t
    center=u**3*a+3*t*u*u*b+3*t*t*u*c+t**3*d
    tangent=(u*u*(b-a)+2*t*u*(c-b)+t*t*(d-c)).normalized()
    normal=Vector((-tangent.z,0,tangent.x))
    flare=1+.4*(2*t-1)**6
    for j in range(m):
        angle=2*pi*j/m
        v=center+normal*(4.25*flare*cos(angle))+Vector((0,6*flare*sin(angle),0))
        # Fit both terminal rings to a socket within the revolved wall.
        radius=next(r+(s-r)*(v.z-z)/(h-z) for (r,z),(s,h) in zip(profile[9:24],profile[10:25])
                    if z<=v.z<h)
        wall=(radius**2-v.y**2)**.5
        if i in (0,n):
            v.x=wall-1.55
        elif min(i,n-i) < 4:
            v.x=max(v.x,wall-1.55+1.0*min(i,n-i))
        verts.append(v)
        if i:
            k=(i-1)*m+j
            l=(i-1)*m+(j+1)%m
            faces.append((k,k+m,l+m,l))
faces.extend([tuple(range(m)), tuple(reversed(range(n*m,(n+1)*m)))])
grip=mesh('Ear',verts,faces,[green])
grip.location.z=4.9
bpy.ops.mesh.primitive_plane_add(size=3000)
floor=bpy.context.object
floor.name='Ground'
floor.data.materials.append(finish('Sand',(.79,.695,.57),.88))

def panel(name, loc, power, width, height, color):
    data=bpy.data.lights.new(name,'AREA')
    data.shape='RECTANGLE'
    data.size, data.size_y = width, height
    data.energy, data.color = power, color
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=loc
    ob.rotation_euler=(Vector((0,0,28))-ob.location).to_track_quat('-Z','Y').to_euler()
panel('Softbox',(-160,-145,222),1150000,120,220,(1,.89,.78))
panel('Edge',(45,155,181),850000,200,68,(1,.93,.80))
panel('Strip',(165,-145,62),320000,50,185,(.76,.89,1))
frame=camera_frame.run(objects=[cup.name,grip.name,saucer.name],create='Studio',activate=True,
                       azimuth=11,elevation=21,lens=72,vertices=True,safe=(.11,.10,.89,.90))
assert frame['pass'],frame
(out/'framing.json').write_text(json.dumps(frame,indent=2))
scene.camera.data.clip_end=5000
scene.render.filepath='//cup.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'cup.blend'))
bpy.ops.render.render(write_still=True)
