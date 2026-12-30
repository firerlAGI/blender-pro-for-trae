# SPDX-License-Identifier: GPL-3.0-or-later
# Modified 2026-12-31 for Blender Pro 0.16 RC1, see NOTICE.md.
"""Mix adult head samples and warp the body, clothing and armature in rest space."""
import numpy as np
import bpy
from mathutils import Vector

LOOKS={
    'studio':dict(frame='classic',style='bun',color='teal',outfit='jacket',hair='espresso'),
    'field':dict(frame='broad',style='crop',color='navy',outfit='jacket',hair='black'),
    'city':dict(frame='slim',style='bob',color='wine',outfit='knit',hair='chestnut')}
HAIR={'espresso':(.021,.009,.005),'black':(.009,.007,.006),'chestnut':(.112,.032,.012),'silver':(.30,.28,.25)}
COLORS={
    'teal':[(.025,.215,.245),(.021,.032,.054),(.008,.017,.027),(.98,.255,.033),(.76,.76,.69)],
    'navy':[(.018,.052,.14),(.036,.048,.075),(.006,.013,.035),(.19,.58,.94),(.63,.72,.79)],
    'wine':[(.273,.024,.043),(.029,.021,.026),(.11,.009,.022),(.91,.58,.23),(.83,.74,.57)],
    'sage':[(.104,.242,.16),(.036,.055,.049),(.021,.049,.036),(.78,.71,.49),(.78,.76,.72)],
    'sand':[(.52,.37,.21),(.056,.045,.035),(.125,.07,.039),(.88,.57,.238),(.85,.78,.68)],
    'black':[(.018,.019,.024),(.012,.013,.017),(.005,.006,.008),(.55,.55,.55),(.72,.72,.72)]}
FRAMES={'classic':[.14,.13,.46,.27],'broad':[.47,.49,.025,.015],'slim':[.015,.015,.23,.74]}
import collection16 as lib
LOOKS.update(lib.LOOKS)
FRAMES.update(lib.FRAMES)
HAIR.update(lib.HAIR)
COLORS.update(lib.COLORS)
def options(ap):
    for field,choices in lib.EXTRA.items():
        ap.add_argument('--'+field,choices=choices)
    ap.add_argument('--look',choices=LOOKS,default='studio')
    for key,values in [('style',lib.STYLES),('frame',FRAMES),('hair',HAIR),
        ('outfit',lib.OUTFITS),('color',COLORS),('viewport',['full','lite'])]:
        ap.add_argument('--'+key,choices=values)

def resolve(args,cfg):
    defaults=LOOKS[args.look]
    if not isinstance(cfg,dict):raise ValueError('Expected recipe object')
    if set(cfg)-{'edit','sculpt','reference','finish','style','gaze','frame','color','hair','outfit','viewport','mix',*lib.EXTRA}:raise ValueError('Unknown human parameter')
    for k,v in dict(dict(viewport='full',skin='natural',pants='fitted',face='auto',tone='sienna',eyes='brown',glasses='none'),**defaults).items():
        cfg[k]=getattr(args,k) or cfg.get(k,v)
    if cfg.get('finish','skin')!='skin' or cfg['style'] not in lib.STYLES or cfg['outfit'] not in lib.OUTFITS or cfg['viewport'] not in ('full','lite'):
        raise ValueError('Unsupported character option')
    if cfg['hair'] not in HAIR or cfg['color'] not in COLORS or cfg['frame'] not in FRAMES:raise ValueError('Unknown preset')
    cfg['mix']=FRAMES[cfg['frame']]
    for key,choices in lib.EXTRA.items():
        if cfg[key] not in choices:raise ValueError('Invalid '+key)
    if cfg['face']!='auto':
        mix,ed,sc=lib.FACES[cfg['face']]
        cfg['mix']=mix
        cfg['edit']={**ed,**(cfg.get('edit',{}) if args.recipe else {})}
        cfg['sculpt']={**sc,**(cfg.get('sculpt',{}) if args.recipe else {})}
    elif not args.recipe:
        if cfg['frame']=='tall':
            # The default tall head has a narrower gap before the lip seal.
            cfg['sculpt']['lip_seal']=.68
        if cfg['frame']=='broad':
            cfg['edit'].update(chin_width=.52,chin_length=.26,chin_forward=.32,bridge=.48,tip_up=-.12,nose_width=.22,lip_width=.27,brow_up=-.22)
            cfg['sculpt'].update(jaw_line=.83,temple=.48,lip_volume=.02,cheek_pad=.13,lid_open=-.24,smile=.18,lip_seal=.67)
        elif cfg['frame']=='slim':
            cfg['edit'].update(chin_width=-.48,chin_length=-.1,bridge=.21,nose_width=-.35,tip_up=.32,lip_width=.08,brow_up=.34)
            cfg['sculpt'].update(jaw_line=-.25,cheek_pad=.36,lip_volume=.48,smile=.78,lid_open=.47,lip_seal=.70)
    return cfg

def warp(coords,frame):
    if frame=='classic':return coords
    # Deformation is identity at the skull and soles. Smooth profiles are shared by all layers.
    p=np.array(coords,dtype=float,copy=True)
    x,y,z=p.T.copy()
    h=z+.6550345
    a=abs(x)
    def gate(x):
        t=np.clip(x,0,1)
        return t*t*(3-2*t)
    if frame in lib.FRAMES:return lib.adjust(p,frame,gate)
    torso=gate((.56-h)/.12)*gate((h+.12)/.22)
    hip=gate((.21-h)/.22)*gate((h+.65)/.48)
    shoulder=gate((h-.14)/.27)*gate((.57-h)/.11)
    arm=gate((a-.19)/.12)
    wide=frame=='broad'
    delta=(.115*torso+.12*shoulder-.072*hip if wide else -.122*torso-.058*hip)
    shift=.055 if wide else -.023
    p[:,0]=x*(1+(1-arm)*delta)+arm*np.sign(x)*shift
    p[:,1]+=(y-.086)*((.115*torso+.03*hip if wide else -.111*torso-.062*hip)*(1-arm))
    if wide:
        leg=gate((.05-h)/.18)*gate((h+.71)/.21)
        p[:,0]+=(x-np.sign(x)*(.107-.080*h))*.14*gate(a/.083)*leg*(1-arm)
        p[:,1]+=(y-.084)*.15*leg*(1-arm)
        p[:,1]+=.018*np.exp(-((h-.357)/.074)**2-((a-.07)/.068)**2)*gate((.09-y)/.07)
    # Lengthen lower body without moving feet relative to ankle or narrowing the shoe.
    p[:,2]-=(.149 if wide else .073)*gate((.53-h)/1.16)
    return p
def reshape(frame,rig,xyz):
    if frame=='classic':return
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.parent_type=='BONE':continue
        mesh=ob.data
        def change(data):
            pts=np.empty(len(data)*3,dtype='f')
            data.foreach_get('co',pts)
            data.foreach_set('co',np.ascontiguousarray(warp(pts.reshape(-1,3),frame),dtype='f').ravel())
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:change(key.data)
        change(mesh.vertices)
        mesh.update()
    bpy.context.view_layer.update()
def joints(frame,J,xyz):
    return {k:(warp(xyz([v]),frame)[0][[0,2,1]]*[10,10,-10]).tolist() for k,v in J.items()}
def extra(frame):
    return lib.HEIGHT[frame]
def display(cfg):
    rig=bpy.data.objects['Human FK']
    rig['Character']=cfg['frame']+' / '+cfg['style']+' / '+cfg['outfit']+' / '+cfg['color']
    rig['Viewport']=cfg['viewport']
    if cfg['viewport']=='lite':
        for ob in bpy.context.scene.objects:
            if ob.type=='CURVE' and ob.name in {'Chignon','Crop','Bob','Eyelashes'}:
                ob.hide_viewport=True
                ob.hide_render=False
        # Keep the scalp and garment surfaces visible. Renders still include all strands.
        bpy.context.view_layer.update()
