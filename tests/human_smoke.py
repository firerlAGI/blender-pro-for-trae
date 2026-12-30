# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the character checks with Blender's bundled Python or launch them from a shell."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUMAN = ROOT / '.trae/skills/blender-pro-for-trae/scripts/human'


def check_parameters():
    sys.path.insert(0, str(HUMAN))
    import character
    import collection16
    import anatomy

    parser = argparse.ArgumentParser()
    parser.set_defaults(recipe=None)
    character.options(parser)
    def resolve(args):
        settings = json.loads((HUMAN / 'studio.json').read_bytes())
        settings.pop('style', None)
        return character.resolve(parser.parse_args(args), settings)
    for face in collection16.FACES:
        base = None
        for frame in character.FRAMES:
            report = anatomy.calc(resolve(['--face', face, '--frame', frame]))[3]
            if base is None:
                base = report['metrics']
            if base != report['metrics'] or report['control_cage_mm']['lip_gap'] <= 0:
                raise ValueError((face, frame))
    print('Checked face/frame pairs:', len(collection16.FACES) * len(character.FRAMES))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', default='blender')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--only', help='Render just one named look')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    cmd = [args.blender, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P']
    subprocess.run(cmd + [str(Path(__file__).resolve()), '--', 'parameters'], check=True)
    sys.path.insert(0, str(HUMAN))
    from collection16 import LOOKS
    names = [*LOOKS, 'studio', 'field', 'city']
    if args.only and args.only not in names:
        parser.error('Unknown character')
    variants = [(k, ['--look', k]) for k in names if not args.only or args.only == k]
    if not args.only:
        variants.append(('alternate', ['--look', 'lilac', '--style', 'braids', '--skin', 'freckles',
                                      '--outfit', 'hoodie', '--color', 'pine', '--pants', 'straight',
                                      '--viewport', 'lite']))
    reports = {}
    for key, options in variants:
        f = out / (key + '.blend')
        subprocess.run(cmd + [str(HUMAN / 'figure.py'), '--', '--out', str(f)] + options, check=True)
        report = json.loads(f.with_suffix('.audit.json').read_bytes())
        if report['audit'] != report['reopened'] or report['audit']['bones'] != 49 or report['audit']['controls'] != 20:
            raise ValueError(key)
        for view in ('face', 'full', 'rear', 'angle'):
            if not (out / (key + '-' + view + '.png')).is_file():
                raise ValueError((key, view))
        reports[key] = report
    if not args.only:
        for field in ('weights', 'metrics'):
            if reports['alternate'][field] != reports['lilac'][field]:
                raise ValueError('Identity changed after restyling')
    print('Verified', len(reports), 'projects')


if __name__ == '__main__':
    if sys.argv[-2:] == ['--', 'parameters']:
        check_parameters()
    else:
        main()
