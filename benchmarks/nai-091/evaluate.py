"""Reapply the first in-session plan to the earlier and the newer evaluated geometry."""
from pathlib import Path
import ast, json,sys,numpy as np
path=Path(__file__).resolve().parent
base=path.parents[1]
sys.path.insert(0,str(base/'.trae/skills/blender-pro-for-trae/scripts'))
from character_guard import inspect

def literal(node):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='dict' and not node.args:
        return {x.arg:literal(x.value) for x in node.keywords}
    if isinstance(node,ast.List):
        return [literal(x) for x in node.elts]
    return ast.literal_eval(node)
if len(sys.argv)>1:
    code=ast.parse(Path(sys.argv[1]).read_text())
    plan=next(literal(x.value) for x in code.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='plan')
    (path/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
plan=json.loads((path/'plan.json').read_text())
runs={'old':(path.parent/'nai-061/B.npz',['Nailong_Body']),
      'new_first':(base/'work/nai091/draft/benchmarks/nai-091/B.npz',plan['objects']),
      'after_leg_fix':(base/'work/nai091/fix/benchmarks/nai-091/B.npz',plan['objects']),
      'after_rule_change':(base/'work/nai091/third/benchmarks/nai-091/B.npz',plan['objects']),
      'new_last':(path/'B.npz',plan['objects'])}
out={}
for key,(f,names) in runs.items():
    if not f.exists():continue
    with np.load(f) as data:
        parts={n:(data[n+'.v']/data['scale'],data[n+'.f']) for n in names if n+'.v' in data}
        rule=dict(plan,objects=names)
        r=inspect(parts,rule,out.get('new_first'))
        out[key]=r
        print(key,r['decision'],r['failed'],r['missing'])
        print({k:round(v['value'],4) for k,v in r['checks'].items() if 'value' in v})
(path/'checks.json').write_text(json.dumps(out,indent=2)+'\n')
