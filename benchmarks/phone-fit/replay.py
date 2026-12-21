"""Compare two versions of the measurement tool on the exact same generated scene."""
import bpy,sys,json,runpy
from pathlib import Path
assert bpy.app.background
here=Path(__file__).resolve().parent
a,b=[Path(p).resolve()/'scripts/measure_geometry.py' for p in sys.argv[sys.argv.index('--')+1:]]
job=json.loads((here/'session-probes.json').read_text())
report={}
for version,source in [('0.6.0',a),('0.6.1',b)]:
    check=runpy.run_path(str(source))['inspect_scene']
    if version=='0.6.1':
        # Label evidence manually. The generated measurement used an inner surface for thickness.
        for spec in job['profile']['checks']:
            spec['basis']='dimension' if spec['id'] in ('height','width','thickness') else 'estimate'
        job['profile']['layout']=dict(frame='Body_Frame',parts=['Lens_TL_Ring','Lens_MID_Ring','Lens_BL_Ring'],axes=[[-1,0,0],[0,0,-1]])
    r=check(**job)
    report[version]=r
    print(version,r['counts'],r.get('layout',{}).get('status'))
assert report['0.6.1']['layout']['status']=='未核'
assert report['0.6.1']['counts']['未核']==8
(here/'replay.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
