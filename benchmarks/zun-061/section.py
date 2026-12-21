"""Intersect evaluated triangles with y=0 near centre. Use one physical scale across both diagrams."""
from pathlib import Path
import json,numpy as np
p=Path(__file__).resolve().parent
out=p.parents[1]/'dist/zun-061'
measure=[json.loads((p/(k+'-measure.json')).read_text()) for k in 'AB']
unit=50.
maximum=max(max(d['height_mm']/0.83,d['width_mm']) for d in measure)
if maximum>1200:unit=100*round(maximum/1500+0.5)
scale=min(900/maximum,735/max(x['height_mm'] for x in measure))
def geometry(a):
    keys=[x[:-2] for x in a.files if x.endswith('.v')]
    v=np.vstack([a[key+'.v'] for key in keys])
    lo,hi=v.min(0),v.max(0)
    center=(lo+hi)/2
    center[2]=lo[2]
    center[1]+=0.00037
    for key in keys:
        v,f=a[key+'.v']-center,a[key+'.f']
        for j in range(0,len(f),50000):
            t=v[f[j:j+50000]]
            mask=t[:,:,1]>0
            t=t[mask.any(1)&~mask.all(1)]
            if not len(t):continue
            u=np.roll(t,1,axis=1)
            e=(t[:,:,1]>0)!=(u[:,:,1]>0)
            a1,b=t[e],u[e]
            pts=a1-(b-a1)*(a1[:,1]/(b[:,1]-a1[:,1]))[:,None]
            yield pts[:,::2].reshape((-1,2,2))
for k,meas in zip('AB',measure):
    with np.load(p/(k+'.npz')) as a:
        lines=np.vstack(list(geometry(a)))
    z0=790
    lines=lines*np.array([scale,-scale])+[500,z0]
    path=''.join('M%.2f %.2fL%.2f %.2f'%tuple(e.flatten()) for e in lines)
    step=unit*scale
    doc=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="864" viewBox="0 0 1000 864">
    <defs><pattern id="sq" patternUnits="userSpaceOnUse" x="500" y="790" width="{step}" height="{step}"><path d="M0 {step}V0H{step}" fill="none" stroke="#ccdad5" stroke-width="2"/></pattern></defs>
    <path fill="#fafcf8" d="M0 0H1000V864H0Z"/>
    <path fill="url(#sq)" d="M16 16H984V790H16Z"/>
    <path d="M500 30V790" stroke="#b48238" stroke-width="1.4" stroke-dasharray="10 8"/>
    <path d="M16 790H984" stroke="#9eafa5" stroke-width="2"/>
    <path d="{path}" stroke-linecap="round" stroke="#184c41" stroke-width="3.1" fill="none"/>
    <g font-family="PingFang SC,sans-serif" font-size="24" fill="#23463f">
    <text x="42" y="835">中线附近纵剖</text><text x="958" text-anchor="end" y="835">每格 {unit:g} mm</text></g></svg>'''
    (out/k/'section.svg').write_text(doc)
    print(k,len(lines),unit,len(doc))
