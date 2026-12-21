"""Measure the exported meshes in mm and draw a cross section without repairs."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
import trimesh

here = Path(__file__).resolve().parent
out = here.parents[1]/'dist/dragon-061'
k = sys.argv[1]
src = np.load(here/(k+'.npz'))
assert str(src['sha']) == hashlib.sha256((out/(k+'.blend')).read_bytes()).hexdigest()
meshes = [trimesh.Trimesh(src[n],src[n[:-1]+'f'],process=False) for n in src.files if n.endswith('.v')]
lo = np.min([m.bounds[0] for m in meshes],axis=0)
hi = np.max([m.bounds[1] for m in meshes],axis=0)
center = (lo+hi)/2
h = hi[2]-lo[2]
width = hi[0]-lo[0]
unit = min(840/width,740/h)
body = max(meshes, key=lambda m: m.extents[2])
count = np.bincount(body.edges_unique_inverse.reshape(-1))
stats = dict(sha256=str(src['sha']), height_mm=h, width_mm=width, depth_mm=hi[1]-lo[1],
             body_triangles=len(body.faces), objects=len(meshes), boundary_edges=int(np.sum(count==1)),
             multi_face_edges=int(np.sum(count>2)), zero_area=int((body.area_faces<1e-10).sum()),
             consistent_winding=bool(body.is_winding_consistent), volume_mm3=float(body.volume))
def section_crossings(seg):
    """Proper crossings in the XZ slice only. Ignore adjacent endpoints."""
    pts = seg[:, :, [0, 2]]
    def det(a,b):
        return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    low, high = pts.min(axis=1), pts.max(axis=1)
    starts = pts[:,0]
    step = pts[:,1]-starts
    found = []
    for i in range(len(pts)):
        ids = np.where(((low[:i]<=high[i]) & (high[:i]>=low[i])).all(axis=1))[0]
        if not ids.size:continue
        d = det(step[i],step[ids])
        mask = np.abs(d) > 1e-10
        ids, d = ids[mask], d[mask]
        delta = starts[ids]-starts[i]
        t = det(delta,step[ids])/d
        u = det(delta,step[i])/d
        for f in t[(t>1e-6)&(t<1-1e-6)&(u>1e-6)&(u<1-1e-6)]:
            found.append((starts[i]+f*step[i]).round(4).tolist())
    return found

lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="864" viewBox="0 0 1000 864">']
for i in range(-5,6):
    x=500+i*unit*h/10
    y=432+i*unit*h/10
    lines.append(f'<path d="M{x} 42V822 M50 {y}H950" stroke="#dee5ef" stroke-width="1"/>')
closeup=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="864" viewBox="0 0 1000 864">']
for i in range(-10,11):
    x=500+50*i
    y=432+50*i
    closeup.append(f'<path d="M{x} 0V864 M0 {y}H1000" stroke="#dee5ef" stroke-width="1.5"/>')
for m in meshes:
    seg = trimesh.intersections.mesh_plane(m,[0,1,0],center+[0,h*.000037,0])
    if not len(seg):continue
    if m is body:
        stats["crossings_xz_mm"] = section_crossings(seg)
        # Probe just beside the revolution axis to avoid coincident mesh poles.
        dx = seg[:,:,0]-center[0]-h*.000061
        mask = (dx[:,0]>0)!=(dx[:,1]>0)
        x0,x1=dx[mask].T
        z0,z1=seg[mask,:,2].T
        axial_hits=np.sort((x0*z1-x1*z0)/(x0-x1))
        if len(axial_hits):
            stats['axial_depth_mm']=float(hi[2]-axial_hits[-1])
        z = seg[:,:,2]-center[2]
        hits = seg[(z[:,0]>0)!=(z[:,1]>0)]
        x = hits[:,:,0]-center[0]
        z = hits[:,:,2]-center[2]
        r = np.sort(((x[:,0]*z[:,1]-x[:,1]*z[:,0])/(z[:,1]-z[:,0])))
        print('Mid section',r[:12])
        if len(r)==4: stats['middle_wall_mm']=float(r[-1]-r[-2])
    pts = (seg-center)[:,:,[0,2]]*[unit,-unit]+[500,432]
    path = ' '.join('M%.3f %.3fL%.3f %.3f'%tuple(q.ravel()) for q in pts)
    color='#17417b' if m is body else '#b66330'
    lines.append(f'<path d="{path}" stroke="{color}" stroke-linecap="round" stroke-width="2" fill="none"/>')
    if m is body:
        tip=seg.reshape(-1,3)
        rim=tip[tip[:,0]>center[0]]
        tip=rim[rim[:,2].argmax()]
        origin=np.array([tip[0],tip[2]-6.5])
        zoom=(seg[:,:,[0,2]]-origin)*[50,-50]+[500,432]
        zoom=zoom[(zoom.max(axis=1)>-5).all(axis=1)&(zoom.min(axis=1)<[1005,869]).all(axis=1)]
        path=' '.join('M%.2f %.2fL%.2f %.2f'%tuple(q.ravel()) for q in zoom)
        closeup.append(f'<path d="{path}" stroke="#17417b" stroke-linecap="round" stroke-width="3.5" fill="none"/>')
        for crossing in stats['crossings_xz_mm']:
            x,y=(np.array(crossing)-origin)*[50,-50]+[500,432]
            closeup.append(f'<circle cx="{x}" cy="{y}" r="21" fill="none" stroke="#c75721" stroke-width="4"/>')
closeup.append('</svg>')
lines.append('</svg>')
(out/k).mkdir(exist_ok=True)
(out/k/'lip.svg').write_text(''.join(closeup))
(out/k/'section.svg').write_text(''.join(lines))
(here/(k+'-measure.json')).write_text(json.dumps(stats,indent=2,default=float)+'\n')
print(stats)
