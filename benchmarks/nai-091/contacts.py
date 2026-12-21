"""Run in Blender, read the exported evaluated triangles. Test hand claw contact."""
import json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent
a=np.load(here/'B.npz')
names=[n[:-2] for n in a.files if n.endswith('.v')]
trees={n:BVHTree.FromPolygons(a[n+'.v'].tolist(),a[n+'.f'].tolist(),all_triangles=True) for n in names}
report={}
for n in names:
 if n.startswith('Claw_Hand_'):
  hits=[k for k in names if n!=k and trees[n].overlap(trees[k])]
  arm='Arm_'+n[-2]
  gap=min(trees[arm].find_nearest(v)[3] for v in a[n+'.v'])
  report[n]=dict(intersecting_meshes=hits,min_vertex_to_arm_mm=round(gap,3))
print(report)
(here/'contacts.json').write_text(json.dumps(report,indent=2)+'\n')
