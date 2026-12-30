"""Replay the bundled five-second pitch exercise in a background Blender process."""
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parents[2]
skill = root/'.trae/skills/blender-pro-for-trae'
d = runpy.run_path(str(skill/'scripts/director.py'))
args = sys.argv[sys.argv.index('--') + 1:]
folder = Path(args[0]).resolve()
mode = args[1] if len(args) > 1 else 'key'

# This fixture supplies the director's judgments so each run is reproducible.
candidates = d['read'](skill/'references/stories.example.json')
votes = {k: candidates.pop(k) for k in ('contrasts', 'ranking')}
print('Compare', d['check_options'](candidates))
stories = d['assess'](candidates, votes)
print('Choice', d['choose'](stories))
plan = d['new_plan'](stories)

# Only the winning story has a storyboard in this example.
board = d['read'](skill/'references/director.example.json')
if plan['title'] != board['title']:
    raise ValueError('Write a new storyboard for the new winner')
plan.update(actors=board['actors'], shots=board['shots'], size=[800, 450],
            priority='gap', beats=dict(setup='stop', turn='gap', payoff='together'))
scene = d['build'](plan)
scene.cycles.samples = 4
print(d['preview'](scene, folder, mode))
