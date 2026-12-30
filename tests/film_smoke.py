"""Real Blender/FFmpeg integration test. Use python3, not Blender, to start this file."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap

from test_film import cards

repo = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--skill', type=Path, default=repo/'.trae/skills/blender-pro-for-trae')
parser.add_argument('--blender', default='blender')
parser.add_argument('--ffmpeg', default='ffmpeg')
args = parser.parse_args()
script = args.skill.resolve()/'scripts/film.py'
blender = shutil.which(args.blender)
assert blender, 'Set --blender to a Blender 4.5 executable'


def command(step, *extra, raw=''):
    reply = subprocess.run([sys.executable, str(script), str(job), step, *extra],
                           input=raw, capture_output=True, text=True, timeout=150)
    if reply.returncode:
        raise RuntimeError(reply.stderr)
    return reply.stdout.strip()


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    job = root/'local film'
    output = job/'output'
    command('start', '--brief', 'A door opens', '--size', '320x180', '--seconds', '2', '--fps', '12')
    for step, card in cards[:-1]:
        if step == 'board':
            card = '1|S|Approach|Blocked|Wait\n2|T|Knock|Opening\n1|P|Pass|Home|Home|Together|right'
        command(step, raw=card)
    assert 'shot3' in command('status')
    executable = blender
    if os.name == 'posix':
        # This wrapper owns the Blender child it stops. No global process lookup or signals.
        wrapper = root/'stop-once'
        wrapper.write_text('#!'+sys.executable+'\n'+textwrap.dedent(f'''\
            from pathlib import Path
            import json,sys,time,subprocess
            output = Path({str(output)!r})
            saved = output/'interrupted.json'
            process = subprocess.Popen([{blender!r},*sys.argv[1:]])
            while not saved.exists() and process.poll() is None:
                images = sorted((output/'frames').glob('f*.png'))
                if len(images)>=4:
                    saved.write_text(json.dumps({{p.name:p.stat().st_mtime_ns for p in images}}))
                    process.terminate()
                    process.wait()
                    sys.exit(72)
                time.sleep(.03)
            sys.exit(process.wait())
            '''), encoding='utf-8')
        wrapper.chmod(0o700)
        executable = str(wrapper)
    flags = ['--blender', executable, '--ffmpeg', args.ffmpeg, '--wait', '120']
    print(command('shot3', '--finish', *flags, raw=cards[-1][1]))
    video = json.loads((output/'done.json').read_text())['video']
    assert video['nb_read_frames'] == '24' and float(video['duration']) == 2
    assert (output/'overview.png').stat().st_size > 300
    assert len(list((output/'frames').glob('f*.png'))) == 24
    if os.name == 'posix':
        saved = json.loads((output/'interrupted.json').read_text())
        assert saved and all((output/'frames'/name).stat().st_mtime_ns == stamp for name,stamp in saved.items())
    stamp = (output/'film.mp4').stat().st_mtime_ns
    assert '完成' in command('render', *flags)
    assert (output/'film.mp4').stat().st_mtime_ns == stamp
    assert len(list(output.glob('render-*.log'))) == 1
    reopened = root/'reloaded.png'
    subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec', str(output/'film.blend'),
                    '--python-exit-code', '1', '--python-expr',
                    'import bpy; s=bpy.context.scene; assert s.frame_end==24 and len(s.timeline_markers)==3; '
                    f's.frame_set(4); s.render.filepath={str(reopened)!r}; bpy.ops.render.render(write_still=True)'],
                   check=True, timeout=60, stdout=subprocess.DEVNULL)
    from PIL import Image, ImageChops, ImageStat
    with Image.open(reopened) as a, Image.open(output/'frames/f000004.png') as b:
        # Multi-threaded Cycles can round a handful of pixels differently on reload.
        delta = ImageStat.Stat(ImageChops.difference(a,b))
        assert max(delta.mean) < .1 and max(delta.rms) < 1., (delta.mean, delta.rms)
    job = root/'new asset job'
    print(command('start','--brief','Reuse the model','--asset',str(output/'film.blend'),
                  '--exclude','door','--blender',blender))
    info = json.loads((job/'asset-info.json').read_text())
    assert set(info['centers']) == {'orb'} and info['size'][2] == 2
    for name in ('view-minus-y.png','view-plus-y.png'):
        with Image.open(job/name) as asset_view:
            assert asset_view.size == (320,320)
    job = root/'visual only'
    output = job/'output'
    command('start', '--brief', '纯画面', '--visual-only', '--size', '320x180', '--seconds', '1', '--fps', '12')
    for step, card in cards[:-1]:
        command(step, raw=card)
    print(command('shot3', '--finish', '--blender', blender, '--ffmpeg', args.ffmpeg, '--wait', '90', raw=cards[-1][1]))
    assert json.loads((output/'done.json').read_text())['video']['codec_type'] == 'video'
    cues = json.loads((output/'cues.json').read_text())
    assert len(cues) == 3 and all(c['side']=='none' and not (c['title'] or c['sub'] or c['voice']) for c in cues)
    subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec', str(output/'film.blend'),
                    '--python-exit-code', '1', '--python-expr',
                    'import bpy; assert not bpy.context.scene.use_nodes; '
                    'assert not any(im.filepath.startswith("//titles/") for im in bpy.data.images)'],
                   check=True, timeout=60, stdout=subprocess.DEVNULL)
    print('PASS recovery, video, repeated render, reload, reference stills, coordinates and visual-only export')
