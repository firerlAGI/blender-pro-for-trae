# SPDX-License-Identifier: GPL-3.0-or-later
"""Check offline inputs and face controls without requiring Blender."""
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / '.trae/skills/blender-pro-for-trae'
HUMAN = SKILL / 'scripts/human'


class HumanLibrary(unittest.TestCase):
    def test_asset_manifest(self):
        data = json.loads((HUMAN / 'provenance.json').read_bytes())
        for filename, digest in data['derived_sha256'].items():
            self.assertEqual(hashlib.sha256((HUMAN / filename).read_bytes()).hexdigest(), digest)
        entries = data['files']
        shapes = {r['path'] for r in entries if r['type'] == 'morph'}
        self.assertEqual(shapes, set(json.loads((HUMAN / 'sources.json').read_bytes()).values()))
        for item in entries:
            self.assertRegex(item['git_blob_sha1'], r'^[0-9a-f]{40}$')
            if item['type'] in ('base', 'morph'):
                self.assertEqual(item['license'], 'CC0-1.0')
        for name, repo in [('MakeHuman-ASSETS.md', 'makehumancommunity/makehuman'),
                           ('MediaPipe-Apache-2.0.txt', 'google-ai-edge/mediapipe')]:
            raw = (SKILL / 'licenses' / name).read_bytes().replace(b'\r\n', b'\n')
            blob = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
            self.assertIn(blob, [r['git_blob_sha1'] for r in entries if r['repo'] == repo])

    def test_named_faces_and_frames(self):
        # The generator uses sibling imports, isolate it from other test modules.
        subprocess.run([sys.executable, '-B', '-c', """
import json
from pathlib import Path
import anatomy
import collection16 as library
ref = json.loads(Path('studio.json').read_bytes())['reference']
assert len(library.FACES) == 17
assert len(library.LOOKS) + 3 == 20
for name, (mix, edits, sculpt) in library.FACES.items():
    report = anatomy.calc(dict(mix=mix, edit=edits, sculpt=sculpt, reference=ref))[3]
    assert len(report['weights']) == 20, name
    assert report['control_cage_mm']['lip_gap'] > 0, name
    assert min(report['control_cage_mm']['lid_gap']) > 0, name
"""], cwd=HUMAN, check=True)


if __name__ == '__main__':
    unittest.main()
