"""Resolve only bundled helpers or their source checkout counterparts."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXTENSION = HERE.parent
if (HERE / 'check_assembly.py').is_file():
    TOOLS = HERE
    SKILLS = EXTENSION / 'skills'
else:
    TOOLS = EXTENSION.parent / 'tools'
    SKILLS = EXTENSION.parent / '.trae' / 'skills'
SCRIPTS = SKILLS / 'blender-pro-for-trae' / 'scripts'
