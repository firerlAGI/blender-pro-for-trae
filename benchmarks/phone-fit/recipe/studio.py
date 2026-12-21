group('90   /   Studio')
sc.render.engine='CYCLES'
sc.cycles.samples=24
sc.cycles.max_bounces=6
sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Cool grey')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.79,.87,1,1)
bg.inputs[1].default_value=.36
def place(data,pos,target=(0,0,0)):
    ob=bpy.data.objects.new(data.name,data);col.objects.link(ob)
    ob.location=Vector(pos)
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
for s in [-1,1]:
    for pos,e,w,h,color in [((.122*s,.152*s,.164),.72,.115,.22,(1,.968,.93)),((-.18*s,.046*s,.04),.58,.043,.29,(.77,.89,1)),((.151*s,.065*s,-.123),.215,.13,.038,(.85,.94,1)),((.06*s,.046*s,.215),.51,.24,.045,(.94,.96,1))]:
        l=bpy.data.lights.new('Silk','AREA')
        l.energy=e;l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=color
        place(l,pos)
views={'angle':((.54,1,.18),0,.189,820,1380),'rear':((0,1,0),0,.18,770,1440),'front':((0,-1,0),0,.18,770,1440),'side':((1,0,0),0,.18,300,1440),'camera':((.25,1,.40),57,.093,1536,1050),'port':((.0,-.225,-1),-79,.091,1440,495),'volume':((-1,0,0),0,.18,300,1440)}
for key,(vec,z,scale,x,y) in views.items():
    c=bpy.data.cameras.new(key)
    c.type='ORTHO';c.ortho_scale=scale;c.clip_start=.001
    ob=place(c,Vector(vec).normalized()*.43+Vector((0,0,z*.001)),(0,0,z*.001))
    ob['size']=[x,y]
    if key=='angle':sc.camera=ob
sc.render.resolution_x,sc.render.resolution_y=sc.camera['size']
sc.render.film_transparent=True
