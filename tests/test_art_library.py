import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

from PIL import Image

root = Path(__file__).resolve().parents[1]
skill = root/'.trae/skills/blender-pro-for-trae'
sys.path.insert(0,str(skill/'scripts'))
from fit_views import measure


class ReadingLibrary(unittest.TestCase):
    def test_entry_and_links(self):
        self.assertEqual(list(skill.rglob('SKILL.md')), [skill/'SKILL.md'])
        lib = skill/'references/library'
        topics = json.loads((lib/'topics.json').read_text())
        self.assertEqual(len({t['id'] for t in topics}),165)
        self.assertEqual(len({t['group'] for t in topics}),13)
        self.assertEqual({lib/t['path'] for t in topics}, set(lib.rglob('guide.md')))
        for path in skill.rglob('*.md'):
            for link in re.findall(r'\]\(([^)\s]+)\)',path.read_text()):
                if not link.startswith(('https://','http://','#')):
                    self.assertTrue((path.parent/link.split('#')[0]).is_file(),(path,link))

    def test_source_notices(self):
        manifest = json.loads((root/'research/art-sources.json').read_text())
        notice = (skill/'NOTICE.md').read_text()
        for slug, sha, base in manifest['sources'].values():
            self.assertIn(f'{slug}/tree/{sha}', notice)
            license_file = skill/'licenses'/(slug.split('/')[0]+'.txt')
            self.assertIn('MIT License', license_file.read_text())
        for key in manifest['files']:
            if key.endswith('.md'):
                page = skill/'references/library'/key.replace('/SKILL.md','/guide.md')
                self.assertIn(manifest['sources'][key[0]][1], page.read_text())

    def test_vendor_origins(self):
        manifest = json.loads((root/'research/art-sources.json').read_text())
        vendor = skill/'scripts/vendor'
        attribution = (vendor/'README.md').read_text()
        for path in vendor.glob('*.py'):
            matches = [key for key in manifest['files'] if key.endswith('/'+path.name)
                       and key[2:] in attribution and len(key)>2]
            self.assertEqual(len(matches), 1, path.name)
            key = matches[0]
            slug, sha, base = manifest['sources'][key[0]]
            self.assertIn(f'{slug}/blob/{sha}/{base}/{key[2:]}', attribution)
            data = path.read_bytes()
            if path.name == 'build_pbr_material.py':
                patch = (b'    if mat.node_tree is None:  # TRAE compatibility for Blender 4.x\n'
                         b'        mat.use_nodes = True\n')
                self.assertEqual(data.count(patch), 1)
                data = data.replace(patch, b'')
            self.assertEqual(hashlib.sha256(data).hexdigest(), manifest['files'][key], path.name)

    @unittest.skipUnless((root/'dist/blender-art-sources.zip').is_file(),
                         'Optional upstream archive: run tools/extract_art.py to rebuild it')
    def test_frozen_sources(self):
        manifest = json.loads((root/'research/art-sources.json').read_text())
        with zipfile.ZipFile(root/'dist/blender-art-sources.zip') as archive:
            self.assertEqual(manifest,json.loads(archive.read('manifest.json')))
            for slug, _, _ in manifest['sources'].values():
                author = slug.split('/')[0]
                self.assertEqual(archive.read(author+'/LICENSE'), (skill/'licenses'/(author+'.txt')).read_bytes())
            for key, digest in manifest['files'].items():
                slug, sha, base = manifest['sources'][key[0]]
                author = slug.split('/')[0]
                content = archive.read(author+'/'+base+'/'+key[2:])
                self.assertEqual(hashlib.sha256(content).hexdigest(),digest)

    def test_packed_skill(self):
        pkg = json.loads((root/'extension/package.json').read_text())
        self.assertEqual(pkg['license'], 'GPL-3.0-or-later')
        license_text = (root/'LICENSE').read_bytes()
        prefix = pkg['name']+'-'+pkg['version']
        with zipfile.ZipFile(root/'dist'/('blender-pro-live-'+pkg['version']+'.zip')) as z:
            self.assertEqual(z.read('LICENSE'), license_text)
            self.assertEqual(z.read('blender_pro_live.py'), (skill/'scripts/blender_pro_live.py').read_bytes())
        for suffix,base in [('.vsix','extension/'),('-agent.zip','')]:
            with zipfile.ZipFile(root/'dist'/(prefix+suffix)) as z:
                self.assertEqual(z.read('extension/LICENSE.txt' if base else 'LICENSE'), license_text)
                self.assertEqual(z.read(base+'skills/'+skill.name+'/LICENSE'), license_text)
                for member in z.namelist():
                    self.assertTrue(set(Path(member).parts).isdisjoint(
                        {'agents', '.env', '.venv', '.git', '__pycache__', 'mcp.json', 'node_modules'}), member)
                for path in skill.rglob('*'):
                    if path.is_file() and not {'agents', '__pycache__'}.intersection(path.parts) and path.name!='.DS_Store':
                        name=base+'skills/'+path.relative_to(skill.parent).as_posix()
                        if not base and path.name=='canton-tower.json':
                            self.assertNotIn(name,z.namelist())
                        else:
                            self.assertEqual(z.read(name),path.read_bytes())


class Orthographic(unittest.TestCase):
    def test_conflict_and_anchor(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            for name,h in [('front',8),('side',5)]:
                im = Image.new('RGBA',(16,12))
                im.paste((255,255,255,255),(1,1,9,1+h))
                im.save(d/(name+'.png'))
            front = dict(reference='front.png',render='front.png',registered=True,
                         landmarks={'pivot':dict(reference=[3,5],render=[7,3]),'foot':dict(reference=[4,8])})
            side = dict(reference='side.png',render='side.png',registered=True)
            job = dict(views={'front':front,'right':side},tolerance_px=1,common_pixel_scale=True)
            r = measure(job,d)
            self.assertEqual(r['reference_conflicts'][0]['axis'],'Z')
            points = r['views']['front']['landmarks']
            self.assertEqual(points['pivot']['correction_px'],[-4,2])
            self.assertEqual(points['foot']['status'],'unverified')
            job['common_pixel_scale'] = False
            self.assertEqual(measure(job,d)['shared_axes_checked'],[])
            front['registered'] = False
            with self.assertRaises(ValueError):
                measure(job,d)
            front['registered'] = True
            front['landmarks']['pivot']['reference'][0] = float('nan')
            with self.assertRaises(ValueError):
                measure(job,d)
