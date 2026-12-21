"""Check relative width on the central body mesh or separately modeled head.
Arms, tail, facial accessories, horns, feet, and studio objects are excluded."""
from pathlib import Path
import numpy as np,sys,json
base=Path(__file__).resolve().parent
for key in sys.argv[1:]:
 f=base/(key+'-measure.json')
 data=json.loads(f.read_text())
 with np.load(base/(key+'.npz')) as a:
  names=[k[:-2] for k in a.files if k.endswith('.v') and k[:-2].lower() in ['nailong_body','nailong_head']]
  if not names:raise ValueError(a.files)
  pts=np.vstack([a[n+'.v'][np.unique(a[n+'.f'])] for n in names])
  foot=min(a[n][:,2].min() for n in a.files if n.endswith('.v'))
  z=(pts[:,2]-foot)/data['height_mm']
  def width(lo,hi):return np.ptp(pts[(z>lo)&(z<hi),0])
  head,belly=width(.60,.89),width(.18,.375)
  print(key,names,head,belly,head/belly)
  data.update(profile_meshes=names,head_mm=head,belly_mm=belly,ratio=head/belly)
  f.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
