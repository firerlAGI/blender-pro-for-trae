"""Remove absolute file-browser defaults from Blender's stored workspace UI."""
import bpy


def save_library(path):
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    # The directory is a fixed-length field; clear any old path suffix.
                    space.params.directory=b'/'*max(256,len(space.params.directory))
                    space.params.directory=b'//'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
