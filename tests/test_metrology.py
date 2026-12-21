"""No one-off reference geometry or expected product dimensions enter activated skills."""
import math
import random
import sys
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'.trae/skills/blender-pro-for-trae/scripts'))
from measure_geometry import measurements
from check_facts import compare


class Metrology(unittest.TestCase):
    def test_signed_projection(self):
        rng=random.Random(73)
        for i in range(50):
            a=rng.uniform(-math.pi,math.pi)
            x,y=math.cos(a),math.sin(a)
            span,offset=rng.uniform(.001,3),rng.uniform(-1,1)
            cloud={'new':[(x*t,y*t,9) for t in (offset,offset+span)],'ref':[(0,0,89)]}
            common=dict(unit='cm',axis=[-3*x,-3*y,0])
            p=[dict(common,id='span',part=['new','span']),
               dict(common,id='from_ref',part=['new','high'],datum=['ref','low'])]
            m=measurements('shape',p,cloud.get)['measurements']
            self.assertAlmostEqual(m['span']['value'],span*100)
            self.assertAlmostEqual(m['from_ref']['value'],-offset*100)

    def test_missing_is_not_zero(self):
        p=dict(id='a',part=['not present','span'],unit='mm',axis=[0,0,1])
        profile=dict(subject='test',sources={'s':'synthetic'},
                     checks=[dict(id='a',source='s',label='height',unit='mm',expected=0,tolerance=.01)])
        m=measurements('test',[p],{}.get)
        self.assertEqual(compare(profile,m)['counts']['未核'],1)
        with self.assertRaises(ValueError):measurements('test',[p,p],{}.get)
        with self.assertRaises(ValueError):measurements('test',[dict(p,axis=[0,0,0])],{}.get)

    def test_skill_has_no_phone_recipe(self):
        folder=HERE/'.trae/skills/blender-pro-for-trae'
        for f in folder.rglob('*'):
            if not f.is_file() or '__pycache__' in f.parts:continue
            self.assertNotIn('iphone18',f.name.lower())
            if f.suffix in ['.json','.md','.py']:
                self.assertNotIn('iphone18promax',''.join(f.read_text().lower().split()))

    def test_translation_and_estimates(self):
        from measure_geometry import review
        data={'fixture':[(0,0,0),(1,1,1)],'one':[(.4,.1,0)],'two':[(.7,.1,0)]}
        spec=dict(subject='fixture',sources={'worksheet':'measured'},
                  layout=dict(frame='fixture',parts=['one','two'],axes=[[1,0,0]]),checks=[])
        probes=[]
        def add(key,parts,axis,expected,basis='dimension'):
            spec['checks'].append(dict(id=key,label=key,unit='mm',source='worksheet',
                                       basis=basis,expected=expected,tolerance=.03))
            probes.append(dict(id=key,part=[parts[0],'mid'],datum=[parts[1],parts[2]],
                               unit='mm',axis=axis))
        def check():return review(spec,probes,data.get)
        add('pitch',('two','one','mid'),[1,0,0],300)
        self.assertEqual(check()['checks']['pitch']['status'],'符合')
        self.assertEqual(check()['layout']['status'],'未核')
        add('first',('one','fixture','low'),[1,0,0],400)
        add('second',('two','fixture','high'),[-1,0,0],-700,'estimate')
        self.assertEqual(check()['checks']['second']['status'],'未核')
        self.assertEqual(check()['layout']['status'],'未核')
        spec['checks'][-1]['basis']='measurement'
        self.assertEqual(check()['layout']['status'],'符合')
        for key in ('one','two'):
            x,y,z=data[key][0];data[key]=[(x+.2,y,z)]
        report=check()
        self.assertEqual(report['layout']['status'],'偏差')
        self.assertEqual(report['checks']['pitch']['status'],'符合')
        self.assertEqual(report['counts']['偏差'],2)
