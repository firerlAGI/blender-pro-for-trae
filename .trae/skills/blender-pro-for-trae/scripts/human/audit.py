# SPDX-License-Identifier: GPL-3.0-or-later
# 2026-12-31: check hem and motion at the actual cut length.
"""Check the actual saved project. Also probe a small FK movement without resaving."""
import bpy,bmesh,sys,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree

def verify():
    sc=bpy.context.scene
    body=sc.objects['Human'];rig=sc.objects['Human FK']
    def check(ok,reason):
        if not ok:raise ValueError(reason)
    bm=bmesh.new();bm.from_mesh(body.data)
    check(len(bm.faces)==13378 and all(len(f.verts)==4 for f in bm.faces),'body topology')
    check(all(e.is_manifold and e.calc_length()>1e-7 for e in bm.edges),'body edges')
    check(all(f.calc_area()>1e-12 for f in bm.faces),'body faces')
    stack=[next(iter(bm.verts))]
    while stack:
        v=stack.pop()
        if v.tag:continue
        v.tag=True
        stack.extend(e.other_vert(v) for e in v.link_edges if not e.other_vert(v).tag)
    check(all(v.tag for v in bm.verts),'body is disconnected')
    bm.free()
    check(len(body.data.uv_layers)>0,'missing UV')
    keys=body.data.shape_keys.key_blocks
    check(len(keys)==21,'missing face controls')
    check(len(rig.data.bones)==49,'missing bones')
    for ob in sc.objects:
        if ob.type!='MESH' or ob.parent_type=='BONE':continue
        check(ob.find_armature()==rig,ob.name+' binding')
        check(all(abs(sum(g.weight for g in v.groups)-1)<1e-4 for v in ob.data.vertices),ob.name+' weights')
    dg=bpy.context.evaluated_depsgraph_get()
    trees={n:BVHTree.FromObject(sc.objects[n],dg) for n in ['Human','Track jacket','Trousers','Trainer.L','Trainer.R']}
    contacts={n:len(trees[n].overlap(trees['Human'])) for n in trees if n!='Human'}
    boots=[bool(trees['Trainer.'+s].overlap(trees['Trousers'])) for s in 'LR']
    print('FABRIC',contacts,boots)
    short=sc.objects['Trousers'].get('Cut')=='shorts'
    tee=sc.objects['Track jacket'].get('Cut') in ('tee','polo')
    if short:
        check(not any(boots),'shorts touch footwear')
        hem=min(v.co.z for v in sc.objects['Trousers'].data.vertices)
        check(rig.data.bones['thigh.L'].tail_local.z<hem<rig.data.bones['thigh.L'].head_local.z,'invalid shorts length')
    else:
        check(all(boots),'trouser to shoe gap')
    check(not any(contacts.values()),'body crosses garment at rest')
    def point(ob,idx):
        bpy.context.view_layer.update()
        o=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return o.matrix_world@o.data.vertices[idx].co
    motion={}
    sleeve='upper_arm.L' if tee else 'forearm.L'
    pants='thigh.R' if short else 'shin.R'
    for bone,part in [('forearm.L','Human'),(sleeve,'Track jacket'),('index1.R','Human'),(pants,'Trousers')]:
        ob=sc.objects[part]
        idx=ob.vertex_groups[bone].index
        ids=[v.index for v in ob.data.vertices if any(g.group==idx and g.weight>.5 for g in v.groups)]
        check(len(ids)>0,bone+' unbound')
        at=ids[len(ids)//2];before=point(ob,at)
        pb=rig.pose.bones[bone];old=pb.matrix_basis.copy();mode=pb.rotation_mode
        pb.rotation_mode='XYZ';pb.rotation_euler.x=.15
        mm=(point(ob,at)-before).length*1000
        pb.rotation_mode=mode;pb.matrix_basis=old
        bpy.context.view_layer.update()
        motion[bone+' '+part]=round(mm,3)
        check(mm>.01,'no deformation '+bone)
    from probes import probe
    details=probe(sc)
    check(all(not any(c.values()) for _,_,c in details['poses']),'body crosses garment in pose')
    check(details['lite']<details['full'],'light viewport ineffective')
    return dict(probes=details,continuous_body=True,base_quads=len(body.data.polygons),body_vertices=len(body.data.vertices),
        controls=len(keys)-1,bones=len(rig.data.bones),skin_cloth_intersections=contacts,
        trouser_shoe_contact=boots,pose_probe_mm=motion)

if __name__=='__main__':
    if not bpy.app.background:raise RuntimeError('background only')
    print('AUDIT',json.dumps(verify(),ensure_ascii=False))
