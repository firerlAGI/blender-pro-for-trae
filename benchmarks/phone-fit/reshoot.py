"""Reuse the exact lighting, camera and measurement basis of the previous trial."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
mode='vertices' if 'vertices' in sys.argv else 'render'
if mode=='vertices':
    sys.argv.remove('vertices')
src=here.parent/'phone-18'/(mode+'.py')
exec(compile(src.read_text(),str(src),'exec'),{'__file__':str(here/src.name),'__name__':'__main__'})
