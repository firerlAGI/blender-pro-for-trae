import bpy,runpy,sys
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[1]/'dist/phone-fit'
assert bpy.app.background
bpy.ops.wm.read_factory_settings(use_empty=True)
runpy.run_path(str(here/'recipe/build.py'))
sc=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'iPhone18ProMax.blend'),compress=True)
