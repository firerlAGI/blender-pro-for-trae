"""Re-test the saved case study using the frozen drawing dimensions and a separate tool."""
import bpy,runpy,hashlib,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
assert bpy.app.background
filename=Path(bpy.data.filepath)
result=runpy.run_path(str(here/'recipe/audit.py'))['report']
result['sha256']=hashlib.sha256(filename.read_bytes()).hexdigest()
(here/'study-checked.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
