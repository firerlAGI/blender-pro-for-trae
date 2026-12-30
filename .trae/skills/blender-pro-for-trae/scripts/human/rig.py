# SPDX-License-Identifier: GPL-3.0-or-later
# 2026-12-31: keep flared trouser panels in the leg weight regions.
"""Small FK rig. Bind in rest coordinates before subdivision."""
import bpy, numpy as np
from mathutils import Vector

def smooth(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)

def bind(body,J,origin,xyz):
    rig=bpy.data.armatures.new('Human FK')
    rig.display_type='STICK'
    root=bpy.data.objects.new('Human FK',rig)
    bpy.context.collection.objects.link(root)
    bpy.context.view_layer.objects.active=root
    root.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,a,b,parent=None):
        ob=rig.edit_bones.new(name)
        ob.head=xyz(J[a]);ob.tail=xyz(J[b])
        if parent:ob.parent=rig.edit_bones[parent]
        return name
    bone('hips','pelvis','spine-4')
    bone('spine','spine-4','spine-2','hips')
    bone('chest','spine-2','neck','spine')
    bone('neck','neck','head','chest')
    bone('head','head','head-2','neck')
    fingers={}
    for side,s in [('l-','.L'),('r-','.R')]:
        bone('thigh'+s,side+'upper-leg',side+'knee','hips')
        bone('shin'+s,side+'knee',side+'ankle','thigh'+s)
        bone('foot'+s,side+'ankle',side+'foot-2','shin'+s)
        bone('clavicle'+s,side+'clavicle',side+'shoulder','chest')
        bone('upper_arm'+s,side+'shoulder',side+'elbow','clavicle'+s)
        bone('forearm'+s,side+'elbow',side+'hand','upper_arm'+s)
        bone('hand'+s,side+'hand',side+'finger-3-1','forearm'+s)
        fingers[s]=[]
        for i,n in enumerate(['thumb','index','middle','ring','little'],1):
            parent='hand'+s
            for j in range(1,4):
                prefix=side+'finger-'+str(i)+'-'
                a,b=prefix+str(j),prefix+str(j+1)
                name=bone(n+str(j)+s,a,b,parent)
                start=Vector(xyz(J[a]));end=Vector(xyz(J[b]))
                fingers[s].append((start,end-start,name,parent))
                parent=name
    bpy.ops.object.mode_set(mode='OBJECT')
    def blend(a,b,t):
        t=smooth(t)
        return {a:1-t,b:t}
    def weights(co,lower=False):
        x,y,z=co
        s='.L' if x>0 else '.R'
        a=abs(x);h=z+.6550345
        # Evaluate the arm first, so the fingertips do not bind to the pelvis.
        if not lower and (a>.226 or (h>.265 and a>.102 and h<.54)):
            if a<.157:return blend('chest','clavicle'+s,(a-.102)/.055)
            if a<.214:return blend('clavicle'+s,'upper_arm'+s,(a-.157)/.057)
            if a<.386:return blend('upper_arm'+s,'forearm'+s,(a-h+.015)/.133)
            proj=(a-.424)-.95*(h-.145)-1.13*(y+.0503)
            if proj<.045:return blend('forearm'+s,'hand'+s,(proj+.043)/.086)
            nearest=(float('inf'),)
            for head,d,n,prev in fingers[s]:
                u=(co-head).dot(d)/d.length_squared
                dist=(co-head-max(0,min(1,u))*d).length_squared
                if dist<nearest[0]:nearest=(dist,u,n,prev)
            _,u,n,prev=nearest
            return blend(prev,n,(u+.22)/.47)
        if h<.052:
            if h>-.105:return blend('hips','thigh'+s,(.052-h)/.157)
            if h>-.62:return blend('thigh'+s,'shin'+s,(-h-.31)/.124)
            return blend('shin'+s,'foot'+s,(-h-.69)/.103)
        if h<.15:return blend('hips','spine',(h-.052)/.098)
        if h<.32:return blend('spine','chest',(h-.15)/.17)
        if h<.54:return blend('chest','neck',(h-.47)/.07)
        return blend('neck','head',(h-.54)/.036)
    bpy.context.view_layer.update()
    for ob in list(bpy.context.scene.objects):
        if ob==root:continue
        if ob.parent==body:
            world=ob.matrix_world.copy()
            ob.parent=root;ob.parent_type='BONE';ob.parent_bone='head'
            ob.matrix_world=world
            continue
        if ob.type=='CURVE':
            bpy.ops.object.select_all(action='DESELECT')
            ob.select_set(True);bpy.context.view_layer.objects.active=ob
            bpy.ops.object.convert(target='MESH')
            ob=bpy.context.object
        if ob.type!='MESH':continue
        ob.parent=root
        groups={}
        for v in ob.data.vertices:
            w=weights(v.co,ob.name=='Trousers')
            if ob.name.startswith('Trainer'):w={'foot'+ob.name[-2:]:1}
            for key,amount in w.items():
                if amount<=0:continue
                if key not in groups:groups[key]=ob.vertex_groups.new(name=key)
                groups[key].add([v.index],float(amount),'REPLACE')
        mod=ob.modifiers.new('FK','ARMATURE');mod.object=root;mod.use_deform_preserve_volume=True
        ob.modifiers.move(len(ob.modifiers)-1,0)
    bpy.context.view_layer.update()
    return root
