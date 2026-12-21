"""The matching orthographic 45 degree camera keeps horizontal coordinates independent of elevation."""
from pathlib import Path
import numpy as np,sys,json
base=Path(__file__).resolve().parent
for key in sys.argv[1:]:
    f=base/(key+'-measure.json')
    data=json.loads(f.read_text())
    a=np.load(base/(key+'.npz'))
    def surface(name):
        return a[name+'.v'][np.unique(a[name+'.f'])]
    body=surface(data['body'])
    heads=[k[:-2] for k in a.files if k.endswith('.v') and any(x in k for x in ('羊首','Ram_Heads'))]
    if not heads:raise ValueError(a.files)
    vs=np.vstack([surface(k) for k in heads])
    # Only the outer ends of the side muzzles affect this measurement.
    axis=np.array([1,1,0])/np.sqrt(2)
    lip=body[body[:,2]>body[:,2].max()-.04*data['body_mm']]
    sw=np.ptp(vs@axis)
    lw=np.ptp(lip@axis)
    data.update(ram_width_45_mm=sw,lip_width_45_mm=lw,apparent_width_ratio=100*sw/lw)
    print(key,heads,sw,lw,100*sw/lw)
    f.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
