import bpy,sys,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
def probe(sc):
    rig=sc.objects['Human FK']
    def faces():
        dg=bpy.context.evaluated_depsgraph_get()
        nums={}
        for o in sc.objects:
            if o.type not in ['CURVE','MESH'] or o.hide_viewport:continue
            obj=o.evaluated_get(dg)
            m=obj.to_mesh();nums[o.name]=len(m.polygons);obj.to_mesh_clear()
        return sum(nums.values())
    visible=faces()
    active=[o for o in sc.objects if o.type=='CURVE' and o.name in ('Crop','Chignon','Bob','Eyelashes')]
    state=[o.hide_viewport for o in active]
    def show(hide):
        for o in active:o.hide_viewport=hide
        bpy.context.view_layer.update()
        return faces()
    full=show(False);lite=show(True)
    for o,v in zip(active,state):o.hide_viewport=v
    bpy.context.view_layer.update()
    tests=[]
    for bone,ang in [('forearm.L',35),('shin.R',40),('upper_arm.R',20),('thigh.L',25)]:
        pb=rig.pose.bones[bone]
        mat=pb.matrix_basis.copy()
        from mathutils import Matrix
        rot=Matrix.Rotation(math.radians(ang),4,'X')
        pb.matrix_basis=rot
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        trees={n:BVHTree.FromObject(sc.objects[n],dg) for n in ['Human','Track jacket','Trousers','Trainer.L','Trainer.R']}
        contacts={n:len(trees[n].overlap(trees['Human'])) for n in trees if n!='Human'}
        tests.append([bone,ang,contacts])
        pb.matrix_basis=mat
        bpy.context.view_layer.update()
    return dict(viewport=visible,full=full,lite=lite,poses=tests)
if __name__=='__main__':
    for f in sys.argv[sys.argv.index('--')+1:]:
        bpy.ops.wm.open_mainfile(filepath=str(Path(f).resolve()),use_scripts=False)
        print('DATA',f,json.dumps(probe(bpy.context.scene)))
