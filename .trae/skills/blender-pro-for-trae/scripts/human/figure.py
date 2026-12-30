# SPDX-License-Identifier: GPL-3.0-or-later
# Modified 2026-12-31 for Blender Pro 0.16 RC1, see NOTICE.md.
"""Build a clothed adult from the bundled HM08 cage. All modeling is offline."""
import sys, json, math, argparse, os, tempfile, shutil
from pathlib import Path
import bpy, numpy as np, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import collection16 as lib, wardrobe15, detail16, tailor16
import character, fit, anatomy, finish, fibers, hair
with np.load(ROOT/'figure.npz',allow_pickle=False) as d:
    BODY,FACES,UV,SUIT,SF,SU,ORIGIN=[d[k] for k in ('body','faces','uv','suit','suit_faces','suit_uv','origin')]
    JOINT=json.loads(str(d['joints']))

def xyz(v):
    return np.ascontiguousarray(np.asarray(v)[...,[0,2,1]]*[.1,-.1,.1],dtype='f')
def mesh(name,v,f,uv=None):
    data=bpy.data.meshes.new(name)
    data.from_pydata(v.tolist(),[],f.tolist())
    data.update()
    if data.validate(): raise ValueError(name+' invalid mesh')
    if uv is not None:
        layer=data.uv_layers.new(name='HM08')
        layer.data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').ravel())
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    for face in data.polygons:face.use_smooth=True
    return ob
def sub(ob):
    m=ob.modifiers.new('Surface','SUBSURF')
    m.levels=1;m.render_levels=2
def model(config):
    base,w,v,r,names,ds=anatomy.calc(config)
    if r['control_cage_mm']['lip_gap']<0:raise ValueError('lip overlap')
    n=len(fit.IDS)
    cage0=BODY.copy()
    # Ease the individual head into the common neck loops.
    influence=np.clip((BODY[:n,1]+.72)/.34,0,1)
    influence=influence*influence*(3-2*influence)
    cage0[:n]+=(base[:n]-cage0[:n])*influence[:,None]
    body=mesh('Human',xyz(cage0),FACES,UV)
    body.data.materials.append(finish.skin(body.data,np.vstack([cage0,v[-2:]]),lib.TONES[config['tone']]))
    detail16.complexion(body.data,body.data.materials[0],np.vstack([cage0,v[-2:]]),config['skin'])
    body.shape_key_add(name='Basis',from_mix=False)
    for name,delta,weight in zip(names,ds,w):
        key=body.shape_key_add(name=name,from_mix=False)
        cage=cage0.copy()
        cage[:n]+=delta[:n]
        key.data.foreach_set('co',xyz(cage).ravel())
        key.slider_max=.65 if name in fit.KEYS else 1
        key.slider_min=-key.slider_max
        key.value=float(weight)
    sub(body)
    for side,c in zip(['L','R'],xyz(v[-2:])):
        finish.eyeball(c,side,config.get('gaze',[0,0]),None,lib.EYES[config['eyes']]).parent=body
    fibers.groom(body,xyz(v),w[10])
    hair.gathered(body,config['style'],character.HAIR[config['hair']],config['outfit']=='hoodie')
    if config['glasses']=='round':wardrobe15.spectacles(body,line)
    return body,r

def fabric(name,color):
    mat,p=finish.material(name,color,.67)
    p.inputs['Sheen Weight'].default_value=.23
    n=mat.node_tree.nodes
    t=n.new('ShaderNodeTexNoise');t.location=(-630,-170)
    t.inputs['Scale'].default_value=690;t.inputs['Detail'].default_value=2
    b=n.new('ShaderNodeBump');b.location=(-325,-170)
    b.inputs['Distance'].default_value=.00014;b.inputs['Strength'].default_value=.22
    mat.node_tree.links.new(t.outputs['Fac'],b.inputs['Height'])
    mat.node_tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return mat
def cloth(top,materials,knit=False,kind="jacket",pants="fitted"):
    # Use the matching tailored helper. Expand along normals and relax the fabric.
    ob=mesh('Track jacket' if top else 'Trousers',xyz(SUIT),SF,SU)
    bm=bmesh.new();bm.from_mesh(ob.data);bm.normal_update()
    for v in bm.verts:
        x,y,z=v.co
        height=z*10+ORIGIN[1]
        radius=abs(x)
        room=(.017+.007*math.exp(-((height-1.8)/1.15)**2)) if top else .009
        if top and radius>.31:room=.010
        if height>4.85:room=.009
        if height< -5.9:room=.007
        if knit and top and .10<height<5.0:
            room+=.008*min(1,max(0,(4.98-height)*1.4))*min(1,max(0,(.40-radius)*10))
        v.co+=v.normal*room
    for _ in range(3):
        bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.34,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    def cut(p,no):
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=xyz(np.array(p)-ORIGIN),plane_no=no,dist=.000001,clear_outer=True)
    if top:
        cut([0,.61,0],(0,0,-1))
        cut([0,5.26,0],(0,0,1))
        for sign in (-1,1):
            cut([4.02*sign,1.73,1.36],(sign,-1.1,-1.09))
    else:
        cut([0,1.2,0],(0,0,1));cut([0,-7.43,0],(0,0,-1))
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if abs(v.co.x)>.27],context='VERTS')
    tailor16.pattern(ob,bm,top,kind,pants)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000015)
    for m in materials:ob.data.materials.append(m)
    for f in bm.faces:
        x,y,z=f.calc_center_median()
        a=abs(x); h=z+.6550345
        f.smooth=True
        if top:
            f.material_index=0

        else:
            f.material_index=1
    bm.to_mesh(ob.data);bm.free();ob.data.update()
    if top:
        # A continuous panel coordinate follows the cloth when the armature moves.
        field=ob.data.attributes.new(name='Panel',type='FLOAT',domain='POINT')
        for v in ob.data.vertices:
            x,y,z=v.co
            a=abs(x);h=z+.6550345
            if knit:
                field.data[v.index].value=min(h-.112, .505-h, .631-(a-.98*h-1.1*y+.126))
            else:
                field.data[v.index].value=min(.433-h-.12*a, h-.095, .681-(a-.98*h-1.1*y+.126))
        mat=materials[0].copy();mat.name='Jacket panels'
        ob.data.materials[0]=mat
        nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
        attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='Panel';attr.location=(-770,380)
        remap=nodes.new('ShaderNodeMapRange');remap.location=(-555,380)
        remap.inputs[1].default_value=-.01;remap.inputs[2].default_value=.01
        if knit:
            stripe=ob.data.attributes.new(name='Stripe',type='FLOAT',domain='POINT')
            for v in ob.data.vertices:
                stripe.data[v.index].value=v.co.z+.6550345-.397-.065*abs(v.co.x)
            line=nodes.new('ShaderNodeAttribute');line.attribute_name='Stripe';line.location=(-1300,720)
            ab=nodes.new('ShaderNodeMath');ab.operation='ABSOLUTE';ab.location=(-1100,720)
            subtr=nodes.new('ShaderNodeMath');subtr.operation='SUBTRACT';subtr.location=(-920,720)
            subtr.inputs[1].default_value=.021
            combine=nodes.new('ShaderNodeMath');combine.operation='MINIMUM';combine.location=(-745,720)
            link(line.outputs['Fac'],ab.inputs[0]);link(ab.outputs[0],subtr.inputs[0])
            link(attr.outputs['Fac'],combine.inputs[0]);link(subtr.outputs[0],combine.inputs[1])
            link(combine.outputs[0],remap.inputs[0])
        else:link(attr.outputs['Fac'],remap.inputs[0])
        ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-315,390)
        ramp.color_ramp.interpolation='CONSTANT'
        ramp.color_ramp.elements[0].color=materials[2].diffuse_color
        ramp.color_ramp.elements[1].position=.56;ramp.color_ramp.elements[1].color=materials[0].diffuse_color
        ramp.color_ramp.elements.new(.455).color=materials[3].diffuse_color
        if knit:
            ramp.color_ramp.elements.new(.24).color=materials[0].diffuse_color
            ramp.color_ramp.elements.new(.31).color=materials[2].diffuse_color
            tex=nodes.new('ShaderNodeTexWave');tex.bands_direction='X';tex.location=(-850,-400)
            tex.inputs['Scale'].default_value=94
            tex.inputs['Distortion'].default_value=1.3
            bump=next(n for n in nodes if n.type=='BUMP')
            link(tex.outputs[0],bump.inputs['Height'])
            bump.inputs['Distance'].default_value=.00045
        link(remap.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],nodes.get('Principled BSDF').inputs[0])
    sub(ob)
    m=ob.modifiers.new('Folded edges','SOLIDIFY');m.thickness=.0025;m.offset=0
    return ob

def line(name,paths,mat,radius):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=radius;cu.bevel_resolution=2
    cu.materials.append(mat)
    for pts in paths:
        sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,v in zip(sp.points,pts):p.co=(*v,1)
    ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob)
    return ob
def details(jacket,mats):
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(jacket,bpy.context.evaluated_depsgraph_get())
    def path(pts,off):
        out=[]
        for x,z in pts:
            hit=tree.ray_cast((x,-.36,z-.6550345),(0,1,0),.65)[0]
            if hit is None:raise ValueError('Unseated trim')
            out.append((x,hit.y-off,hit.z))
        return out
    line('Zipper',[path([(0,z) for z in np.linspace(.066,.517,245)],.001)],mats[2],.0046)
    line('Zip teeth',[path([(0,z) for z in np.linspace(.066,.515,245)],.006)],mats[4],.0015)
    line('Pocket seams',[path([(sign*(.073+.043*t),.115+.078*t) for t in np.linspace(0,1,38)],.001) for sign in [-1,1]],mats[2],.003)
    line('Flash',[path([(.06+.014*i+.012*t,.35+.024*t) for t in np.linspace(0,1,10)],.0015) for i in range(3)],mats[3],.0038)
    for ht,rad,material in [(.074,.002,3),(.083,.0012,4),(.502,.0021,3)]:
        arc=[]
        for t in np.linspace(0,math.tau,128):
            d=Vector((math.sin(t),math.cos(t),0))
            pos=Vector((0,.10,ht-.6550345))
            hit=tree.ray_cast(pos,d,.24)[0]
            if hit is not None:arc.append(hit+d*.0025)
        if len(arc)==128:line('Piping',[arc],mats[material],rad)
def shoes(mats):
    # Cross sections of a running shoe, from the outsole up to the ankle.
    for sign in [-1,1]:
        rows=[(-8.49,1.23,.56,.94),(-8.48,1.28,.58,.94),(-8.38,1.34,.61,.93),(-8.27,1.34,.61,.93),
              (-8.24,1.34,.61,.93),(-8.21,1.31,.60,.93),(-8.09,1.28,.59,.93),(-7.90,1.22,.58,.91),
              (-7.80,1.07,.55,.81),(-7.64,.76,.51,.55),(-7.45,.61,.475,.37),(-7.31,.60,.46,.32),
              (-7.225,.584,.46,.314),(-7.22,.516,.382,.31),(-7.36,.51,.36,.31)]
        n=40;verts=[];fs=[]
        for j,(h,length,width,center) in enumerate(rows):
            for k in range(n):
                phi=math.tau*k/n
                u=math.cos(phi);a=math.sin(phi)
                x=1.673+.027*(center+length*u)+width*math.copysign(abs(a)**.85,a)*(1+.085*u)
                z=h+.077*max(0,u)**5*(j<8)
                verts.append([sign*x,z,center+length*math.copysign(abs(u)**.85,u)])
                if j:
                    s=(j-1)*n+k;t=(j-1)*n+(k+1)%n
                    face=[s,t,t+n,s+n]
                    fs.append(face if sign>0 else face[::-1])
        ob=mesh('Trainer.L' if sign>0 else 'Trainer.R',xyz(np.array(verts)-ORIGIN),np.array(fs))
        for mat in mats:ob.data.materials.append(mat)
        for f in ob.data.polygons:
            j=f.index//n
            f.material_index=2 if j==0 else 4 if j<5 else 3 if j==5 else 2 if j in [6,11] else 0
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary and e.verts[0].co.z< -1.48])
        bm.to_mesh(ob.data);bm.free()
        sub(ob)

def build(cfg):
    body,report=model(cfg)
    colors=character.COLORS[cfg['color']]
    mats=[fabric(n,c) for n,c in zip(['Fabric','Trouser','Trim','Accent','Sole'],colors)]
    knit=cfg['outfit']=='knit'
    jacket=cloth(True,mats,knit,cfg['outfit'])
    pants=cloth(False,mats,pants=cfg['pants'])
    jacket['Garment']='Crew sweater' if knit else 'Track jacket'
    if cfg['outfit'] in ('polo','tee','puffer','hoodie'):
        tailor16.sew(jacket,mats,cfg['outfit'],line)
    elif cfg['outfit'] in ('sailor','utility','collegiate'):
        wardrobe15.panels(jacket,cfg['outfit'],mats,line)
        jacket['Garment']=cfg['outfit']
    elif not knit:details(jacket,mats)
    shoes(mats)
    import rig
    root=rig.bind(body,character.joints(cfg['frame'],JOINT,xyz),ORIGIN,xyz)
    character.reshape(cfg['frame'],root,xyz)
    character.display(cfg)
    return body,report

def studio(body):
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.max_bounces=4;s.cycles.use_denoising=True
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Studio');s.world.color=(.26,.31,.39)
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
    for pos,en,size,rgb in [((-2,-3,2),260,2.4,(1,.91,.82)),((2,-1.8,.5),110,2,(.76,.87,1)),((1.1,1.6,1),260,1.5,(1,.95,.86))]:
        bpy.ops.object.light_add(type='AREA',location=pos);a=bpy.context.object
        a.data.energy=en;a.data.size=size;a.data.color=rgb
        a.rotation_euler=(Vector((0,0,-.38))-a.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add();s.camera=bpy.context.object;s.camera.data.type='ORTHO'
    return s

def camera(s,face=False,deg=0):
    target=Vector((0,.047,-.012) if face else (0,.042,-.698-s['extra']/2))
    a=math.radians(deg)
    s.camera.location=target+Vector((4*math.sin(a),-4*math.cos(a),0))
    s.camera.rotation_euler=(target-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera.data.ortho_scale=.379 if face else 1.78+s['extra']
    s.render.resolution_x,s.render.resolution_y=(800,880) if face else (800,1100)
def main():
    if not bpy.app.background or '--factory-startup' not in sys.argv:raise RuntimeError('Use background Blender with --factory-startup')
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--recipe',type=Path)
    character.options(ap)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.out.resolve()
    if out.suffix!='.blend':raise ValueError('Provide a .blend destination')
    names=[out]+[out.with_name(out.stem+'-'+x+'.png') for x in ('full','face','angle','rear')]+[out.with_suffix('.audit.json')]
    for dest in names:
        if os.path.lexists(dest):raise FileExistsError(dest)
    cfg=json.loads((args.recipe or ROOT/'studio.json').read_text(encoding='utf-8-sig'))
    if not args.recipe:cfg.pop('style',None)
    cfg=character.resolve(args,cfg)
    gaze=np.array(cfg.get('gaze',[0,0]),float)
    if gaze.shape!=(2,) or not np.isfinite(gaze).all() or abs(gaze).max()>12:raise ValueError('Invalid gaze')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body,report=build(cfg)
    s=studio(body)
    s['extra']=character.extra(cfg['frame'])
    import audit
    report["audit"]=audit.verify()
    report["recipe"]=cfg
    report["look"]=args.look
    report["sources"]="scripts/human/provenance.json"
    report["release"]="0.16.0-rc.1"
    report["blender"]=bpy.app.version_string
    report["scope"]="Viewport meshes at rest plus four separate local X rotations. No cloth simulation."
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='figure-') as tmp:
        save(s,body,report,Path(tmp)/out.name)
        for dest in names[1:]+names[:1]:
            with (Path(tmp)/dest.name).open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src,dst)
    print("HUMAN_SAVED",out)

def save(s,body,report,out):
    for title,face,deg in [('full',False,0),('face',True,12),('angle',False,58),('rear',False,158)]:
        camera(s,face,deg);s.render.filepath=str(out.with_name(out.stem+'-'+title+'.png'))
        bpy.ops.render.render(write_still=True)
    camera(s);s.render.filepath='//render.png';s.cycles.samples=32
    # Put the sole on z=0 and frame the model in the editor.
    for ob in s.objects:
        if ob.parent is None:ob.location.z+=1.5040345+s['extra']
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True);bpy.context.view_layer.objects.active=body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
                sp.region_3d.view_perspective='ORTHO'
                sp.region_3d.view_location=(0,.04,.81+s['extra']/2)
                sp.region_3d.view_distance=2.15+s['extra']
                sp.overlay.show_overlays=False
                sp.shading.color_type='MATERIAL'
    bpy.data.texts.new('Sources.txt').write((ROOT/'credits.txt').read_text(encoding='utf8'))
    bpy.data.texts.new('Human.json').write(json.dumps(report,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out),use_scripts=False)
    import audit
    report['reopened']=audit.verify()
    if report['audit']!=report['reopened']:raise RuntimeError('Reopened checks differ')
    out.with_suffix('.audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if __name__=='__main__':main()
