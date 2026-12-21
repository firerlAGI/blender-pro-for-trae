"""Render the saved camera, scene lights, and aspect ratio without saving any changes."""
import bpy,sys
from pathlib import Path
key=sys.argv[-1]
s=bpy.context.scene
assert bpy.app.background and s.camera
p=Path(__file__).resolve().parents[2]/'dist/qinghua-061'/key
p.mkdir(exist_ok=True)
s.render.filepath=str(p/'original.png')
s.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)
