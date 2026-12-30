"""Anatomical measurements, in eye-corner spans. Input axes X right, Y up, Z forward."""
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
with np.load(ROOT/'hm08.npz',allow_pickle=False) as f:
    BASE,KEYS,DELTAS,FACES,IDS,UV=[f[k] for k in ('base','keys','morph','faces','ids','uv')]
KEYS=KEYS.tolist()
LABELS=['alar_span','mouth_span','nose_drop','mouth_drop','chin_drop','tip_relief','chin_relief','lip_height']
# Outer canthus, lateral ala, commissure, subnasale, stomion, menton,
# nasal tip, pogonion, upper and lower vermilion, nasal root.
HM=[7806,7099,7187,317,474,780,297,5211,455,492,133]
MP=[263,327,291,2,13,152,1,199,0,17,6]
MP2=[33,98,61,2,14,152,1,199,0,17,6]
def features(a):
    eye,ala,corner,sub,lip,chin,tip,pog,upper,lower,root=a
    return np.array([2*ala[0],2*corner[0],eye[1]-sub[1],eye[1]-lip[1],
                     eye[1]-chin[1],tip[2]-root[2],pog[2]-root[2],upper[1]-lower[1]])/(2*eye[0])
def reference(points):
    p=np.asarray(points,float)
    if p.shape not in [(468,3),(478,3)] or not np.isfinite(p).all():
        raise ValueError('Expected 468 or 478 metric XYZ landmarks')
    x=p[263]-p[33]
    up=p[10]-p[152]
    z=np.cross(x,up)
    if min(np.linalg.norm(x),np.linalg.norm(z))<1e-8: raise ValueError('Degenerate landmarks')
    x/=np.linalg.norm(x)
    z/=np.linalg.norm(z)
    p=p@np.array([x,np.cross(z,x),z]).T
    a=(p[MP]+p[MP2])/2
    a[:,0]=abs(p[MP,0]-p[MP2,0])/2
    return features(a)
def measure(v):
    return features(v[np.searchsorted(IDS,HM)])
def solve(base,target):
    # Bounded ridge regression. Anchors and scale stay fixed during fitting.
    target=np.asarray(target,float)
    if target.shape!=(len(LABELS),) or not np.isfinite(target).all():
        raise ValueError('Invalid measurement vector')
    start=measure(base)
    A=np.stack([measure(base+d)-start for d in DELTAS],axis=1)
    H=A.T@A+np.eye(len(KEYS))*0.001
    rhs=A.T@(target-start)
    w=np.zeros(len(KEYS))
    for _ in range(120):
        w=np.clip(w+(rhs-H@w)/np.linalg.norm(H,2),-.55,.55)
    return w
def design(settings):
    if not isinstance(settings,dict) or set(settings)-{'mix','edit','reference'}:
        raise ValueError('Unknown recipe field')
    mix=np.array(settings.get('mix',[.14,.13,.46,.27]),float)
    if mix.shape!=(4,) or not np.isfinite(mix).all() or mix.min()<0 or mix.sum()<=0:
        raise ValueError('mix needs four nonnegative weights with nonzero sum')
    base=np.einsum('i,ijk->jk',mix/mix.sum(),BASE)
    edits=settings.get('edit',{})
    if not isinstance(edits,dict) or set(edits)-set(KEYS): raise ValueError('Unknown morph')
    target=settings.get('reference')
    w=np.zeros(len(KEYS)) if target is None else solve(base,target)
    for key,n in edits.items():
        if not np.isfinite(float(n)) or abs(float(n))>.65: raise ValueError('Limit each edit to +/-0.65')
        w[KEYS.index(key)]=float(n)
    edited=base+np.einsum('i,ijk->jk',w,DELTAS)
    report={'weights':dict(zip(KEYS,w.tolist())), 'metrics':dict(zip(LABELS,measure(edited).tolist()))}
    if target is not None:
        report['ratio_rmse']={k:float(np.sqrt(np.mean((measure(v)-target)**2))) for k,v in [('before',base),('after',edited)]}
    return base,w,edited,report
