import json
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[1]
skill = root / '.trae/skills/blender-pro-for-trae'
tower = root / 'benchmarks/tower'
sys.path.insert(0, str(skill / 'scripts'))
from check_facts import compare


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


class FactCheck(unittest.TestCase):
    def setUp(self):
        self.profile = read(skill / 'references/canton-tower.json')

    def status(self, key, value, unit=None, evidence='观察记录'):
        row = dict(value=value, unit=unit, evidence=evidence)
        sample = dict(subject='广州塔', measurements={key: row})
        return compare(self.profile, sample)['checks'][key]['status']

    def test_evidence_units_and_types(self):
        self.assertEqual(self.status('cabins', 0, '个'), '偏差')
        self.assertEqual(self.status('cabins', 0, '个', ' '), '未核')
        self.assertEqual(self.status('cabins', None, '个'), '未核')
        self.assertEqual(self.status('cabins', True, '个'), '未核')
        self.assertEqual(self.status('bracing', 1), '未核')
        self.assertEqual(self.status('bracing', False), '偏差')
        self.assertEqual(self.status('height', 600, 'cm'), '未核')
        self.assertEqual(self.status('height', 601, 'm'), '符合')
        self.assertEqual(self.status('height', 601.001, 'm'), '偏差')

    def test_no_source_or_unresolved(self):
        self.profile['checks'][0]['conflict'] = '口径不同'
        self.assertEqual(self.status('height', 600, 'm'), '未核')
        del self.profile['sources']
        self.assertEqual(self.status('columns', 24, '根'), '未核')

    def test_bad_keys_and_subject(self):
        for subject, values in [('塔', {}), ('广州塔', {'typo': {}})]:
            with self.assertRaises(ValueError):
                compare(self.profile, dict(subject=subject, measurements=values))
        self.profile['checks'].append(self.profile['checks'][0])
        with self.assertRaises(ValueError):
            compare(self.profile, dict(subject='广州塔', measurements={}))

    def test_original_scene_observations(self):
        hashes = {r['group']: r['sha256'] for r in read(tower / 'events.json')}
        for group, body, waist, cabins, braces in [('A', 450, 280, 16, True),
                                                    ('B', 454, 302.667, 0, False)]:
            samples = read(tower / f'{group}-measured.json')
            self.assertEqual(samples['sha256'], hashes[group])
            result = compare(self.profile, samples)
            self.assertEqual(result, read(tower / f'{group}-checked.json'))
            checks = result['checks']
            for key, value in dict(columns=24, rings=46, body=body, waist_z=waist,
                                   ring_tilt=0, cabins=cabins, bracing=braces).items():
                self.assertEqual(checks[key]['actual'], value)
            self.assertEqual(checks['ring_tilt']['status'], '偏差')
            self.assertEqual(checks['waist_z']['status'], '符合' if group == 'A' else '偏差')
            self.assertEqual(checks['body']['status'], '偏差' if group == 'A' else '符合')
