"""HM08 edge loops. All offsets below are in mm before conversion to dm."""
import numpy as np
from collections import defaultdict
from fit import IDS, FACES, BASE
neighbors=defaultdict(set)
for face in FACES:
    for a,b in zip(face,np.roll(face,1)):
        neighbors[a].add(b)
        neighbors[b].add(a)
def loop(start,size):
    a=int(np.searchsorted(IDS,start))
    b=max(neighbors[a],key=lambda j:abs(BASE[0,j,0]))
    seq=[a,b]
    while len(seq)<size:
        candidates=neighbors[b]-set(FACES[(FACES==a).any(1)&(FACES==b).any(1)].ravel())
        if len(candidates)!=1:raise ValueError('Check HM08 topology')
        a,b=b,next(iter(candidates))
        seq.append(b)
    if seq[0] not in neighbors[b]:raise ValueError('Open facial loop')
    return np.array(seq)
LIPS=[loop(i,38) for i in (455,466,467,509,468,474,520,537)]
EYES=[[loop(i,28) for i in side] for side in (
    (7748,13352,6785,11465,6787,6789,11515,6874,6930,6947),
    (1056,6756,1,4847,3,5,4897,90,152,171))]
def sculpts(base):
    X,Y,Z=base.T*100
    X=abs(X)
    shapes={}
    for name in ['lid_open','lid_crease','lip_seal','smile','jaw_line','cheek_pad','lip_volume','temple']:
        shapes[name]=np.zeros_like(base)
    for rings in EYES:
        for r,k,t in zip(rings,[1,1,1,1,.94,.84,.6,.36,.18,.08],[0,0,0,.1,.25,.05,-.35,-1,.1,.4]):
            u=np.arange(28)
            upper=np.clip(np.cos((u-.2)*np.pi/14),0,1)**1.2
            lower=np.clip(np.cos((u-15)*np.pi/14),0,1)**1.4
            shapes['lid_open'][r,1]=k*(2.2*upper-.76*lower)
            shapes['lid_open'][r,2]=k*(-.48*upper-.12*lower)
            shapes['lid_crease'][r,2]=t*upper*1.48
    for i,(r,t) in enumerate(zip(LIPS,[.07,.37,.72,1.08,1.28,1,.37,0])):
        u=np.minimum(np.arange(38),38-np.arange(38))
        closed=np.clip((11.7-u)/4.2,-1,1)
        shapes['lip_seal'][r,1]=t*np.where(closed>0,-1.15*closed,-1.07*closed)
        shapes['lip_seal'][r,2]=t*.65
        shapes['lip_volume'][r,2]=[.2,1,1.7,1.6,1.1,.7,.4,.12][i]*np.minimum(1.0,abs(closed)+.16)
    def g(a,b,c,rx,ry,rz):
        return np.exp(-((X-a)/rx)**2-((Y-b)/ry)**2-((Z-c)/rz)**2)
    side=np.sign(base[:,0])
    sm=g(23,-64,18,14,15,17)
    shapes['smile'][:,1]=5*sm
    shapes['smile'][:,0]=2.6*side*sm
    shapes['smile'][:,2]=-1.25*sm
    shapes['cheek_pad'][:,2]=4*g(39,-32,6,23,21,18)
    shapes['jaw_line'][:,0]=side*7*g(47,-74,-5,24,24,44)
    shapes['temple'][:,0]=side*4*g(62,15,-21,20,35,32)
    for delta in shapes.values():
        delta[-2:]=0
        delta*=.01
    return shapes
def calc(cfg):
    import fit
    recipe={k:v for k,v in cfg.items() if k in ('edit','reference','mix')}
    base,w,v,r=fit.design(recipe)
    shapes=sculpts(base)
    extra=cfg.get('sculpt',{})
    if not isinstance(extra,dict) or set(extra)-set(shapes):raise ValueError('Unknown sculpt')
    names=fit.KEYS+list(shapes)
    values=np.array([float(extra.get(k,0)) for k in shapes])
    if not np.isfinite(values).all() or abs(values).max()>1:raise ValueError('Sculpt out of range')
    weights=np.r_[w,values]
    ds=np.concatenate([fit.DELTAS,np.array(list(shapes.values()))])
    v=base+np.einsum('i,ijk->jk',weights,ds)
    r['weights']=dict(zip(names,weights.tolist()))
    r['metrics']=dict(zip(fit.LABELS,fit.measure(v).tolist()))
    if 'ratio_rmse' in r:
        r['ratio_rmse']['after']=float(np.sqrt(np.mean((fit.measure(v)-recipe['reference'])**2)))
    r['control_cage_mm']={'lip_gap':float((v[np.searchsorted(IDS,474),1]-v[np.searchsorted(IDS,493),1])*100),
        'lid_gap':[float((v[rings[2][0],1]-v[rings[2][15],1])*100) for rings in EYES]}
    return base,weights,v,r,names,ds
