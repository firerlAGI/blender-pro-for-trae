"""Read-only texture study for a static asset in a disposable Blender process."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def uv_stats(ob):
    """Singular value ratio of the world to normalized UV map on each triangle."""
    mesh = ob.data
    layer = next((u for u in mesh.uv_layers if u.active_render), None)
    result = dict(object=ob.name, render_uv=layer.name if layer else None)
    if not layer:
        return result
    uv = layer.uv
    ratios = []
    slots = {}
    def summary(values):
        if not values:
            return dict(measured=0)
        values.sort()
        return dict(measured=len(values),stretch_p95=round(values[math.ceil(.95*len(values))-1],3),
                    stretch_max=round(values[-1],3))
    bad_surface = bad_uv = 0
    transform = ob.matrix_world.to_3x3()
    for tri in mesh.loop_triangles:
        slot = tri.material_index
        if slot not in slots:
            mat = ob.material_slots[slot].material if slot < len(ob.material_slots) else None
            slots[slot] = dict(material=mat.name if mat else None, triangles=0, ratios=[],
                               collapsed_or_invalid_uv=0, degenerate_geometry=0)
        group = slots[slot]
        group['triangles'] += 1
        a,b,c = (mesh.vertices[i].co for i in tri.vertices)
        e,f = transform @ (b-a), transform @ (c-a)
        area = e.cross(f).length
        if area <= 1e-12*max(e.length_squared,f.length_squared):
            bad_surface += 1
            group["degenerate_geometry"] += 1
            continue
        u,v,w = (uv[i].vector for i in tri.loops)
        x = (v.x-u.x, v.y-u.y)
        y = (w.x-u.x, w.y-u.y)
        det = abs(x[0]*y[1] - x[1]*y[0])
        if not math.isfinite(det) or det <= 1e-12*max(x[0]**2+x[1]**2,y[0]**2+y[1]**2):
            bad_uv += 1
            group["collapsed_or_invalid_uv"] += 1
            continue
        # With singular values s1 >= s2, t = s1/s2 + s2/s1.
        # Sum squared minors directly. Expanding into float32 dot products
        # causes catastrophic cancellation on long, narrow triangles.
        t = sum((x[k]*f[j]-y[k]*e[j])**2 for k in (0,1) for j in (0,1,2)) / (area*det)
        ratio = (t+math.sqrt(max(0,t*t-4)))/2
        if ratio > group.get('max_ratio',0):
            group['max_ratio'] = ratio
            group['worst_evaluated_face'] = tri.polygon_index
        group['ratios'].append(ratio)
        ratios.append(ratio)
    for group in slots.values():
        group.pop('max_ratio', None)
        group.update(summary(group.pop('ratios')))
    result.update(triangles=len(mesh.loop_triangles),degenerate_geometry=bad_surface,
                  collapsed_or_invalid_uv=bad_uv,by_slot=slots,**summary(ratios))
    return result


def study(folder, axis, audit_only):
    scene = bpy.context.scene
    layer = bpy.context.view_layer
    deps = bpy.context.evaluated_depsgraph_get()
    obs = [o.evaluated_get(deps) for o in layer.objects if not o.hide_render and o.visible_get()]
    meshes = [o for o in obs if o.type=='MESH' and len(o.data.polygons)]
    if not meshes:
        raise ValueError('No visible mesh. Realize collection instances on a working copy first.')
    report = dict(axis=axis, uv=[uv_stats(o) for o in meshes],
                  not_measured=[o.name for o in obs if o not in meshes and o.type not in ('LIGHT','CAMERA')])
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'texture.json').write_text(json.dumps(report,ensure_ascii=False,indent=2), encoding='utf-8')
    if audit_only:
        return
    points = [o.matrix_world@Vector(p) for o in meshes for p in o.bound_box]
    lo,hi = [Vector(fn(p[i] for p in points) for i in range(3)) for fn in (min,max)]
    center = (lo+hi)/2
    span = max(hi-lo)
    if span<=0:
        raise ValueError('Zero extent')
    for o in scene.objects:
        if o.type=='LIGHT':
            o.hide_render=True
    render = scene.render
    render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.seed=19
    render.use_compositing=render.use_sequencer=render.use_border=False
    for prop in dir(render):
        if prop.startswith("use_stamp"):
            setattr(render,prop,False)
    render.film_transparent=False
    render.image_settings.file_format='PNG'
    render.image_settings.color_mode='RGB'
    render.resolution_percentage=100
    render.pixel_aspect_x=render.pixel_aspect_y=1
    render.resolution_x=1200
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.world=bpy.data.worlds.new('Neutral')
    scene.world.color=(.27,)*3
    n,up = (Vector((0,0,1)),Vector((0,1,0))) if axis=='top' else (Vector((0,-1,0)),Vector((0,0,1)))
    right = Vector((1,0,0))
    def place(data):
        o=bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(o)
        return o
    cam=bpy.data.cameras.new('Texture review')
    camera=scene.camera=place(cam)
    cam.type='ORTHO'
    cam.clip_start=span*.001
    cam.clip_end=span*20
    area=bpy.data.lights.new('Raking light','AREA')
    light=place(area)
    area.energy=125*span**2
    area.size=.55*span
    clay=bpy.data.materials.new('Neutral surface')
    clay.use_nodes=True
    clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.64
    def aim(obj,direction):
        obj.location=center+direction*span
        obj.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    view=(n-.48*up).normalized()
    edge=(.14*n-up).normalized()
    w=(hi-lo).x
    h=max(2*max(abs((p-center).dot(direction.cross(right))) for p in points) for direction in (view,edge))
    cam.ortho_scale=max(w,h*1.15)*1.09
    render.resolution_y=max(300,math.ceil(1200*h*1.09/cam.ortho_scale))
    for name,side,dirn,override in [('left',-1,view,None),('right',1,view,None),
                                     ('clay',-1,view,clay),('edge',-1,edge,clay)]:
        aim(camera,dirn*4)
        aim(light,right*(side*1.9)+n*.75+up*.42)
        layer.material_override=override
        render.filepath=str(folder/(name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    if not bpy.app.background or not bpy.data.filepath:
        raise RuntimeError('Use a saved file in a separate background Blender process')
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--axis',choices=['top','front'],default='front')
    parser.add_argument('--audit-only',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    study(args.folder.resolve(),args.axis,args.audit_only)
