"""Read the sampled horizontal rings of the enhanced mesh before and after detailing."""
from pathlib import Path
import numpy as np,json
here=Path(__file__).resolve().parent
def rings(file):
    v=np.load(here/file)['Nailong_Body.v']
    z,c=np.unique(v[:,2],return_counts=True)
    # Ignore poles and new vertices added by the mouth cut, retaining the main rings.
    a=np.array([(h,np.ptp(v[v[:,2]==h,0])) for h in z[c>=85]])
    assert len(a)==120
    return a
a,b=rings('B-first.npz'),rings('B.npz')
assert np.array_equal(a[:,0],b[:,0])
mask=(a[:,0]>=425)&(a[:,0]<=1600)
change=abs(a[:,1]-b[:,1])
print('checked rings, unchanged widths and largest change in mm',mask.sum(),(change[mask]==0).sum(),change[mask].max())
points=[]
for lo,hi,fn in [(1100,1450,np.argmax),(700,1050,np.argmin),(280,550,np.argmax)]:
    s=b[(b[:,0]>lo)&(b[:,0]<hi)]
    points.append(s[fn(s[:,1])].tolist())
print(points)
(here/'sections.json').write_text(json.dumps(dict(points=points,rings_mm=[[round(h,4),round(w,5),round(v,5)] for (h,w),(_,v) in zip(a,b)]),indent=1))
