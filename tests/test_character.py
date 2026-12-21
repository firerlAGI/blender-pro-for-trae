"""Generic contour fixtures. No named character, external mesh or per-model exceptions."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae/scripts'))
import character_guard as guard
from fit_views import measure


def plan():
    return dict(objects=['Hull'], facing='-Y', checks=[
        dict(name='waist', source='fixture front', metric='width', at=[.25,.5,.75], max=-.06),
        dict(name='recess', source='fixture right', metric='forward', at=[.25,.5,.75], max=-.03)])


def shape(width=.35, depth=.35):
    # Unit high with square ends. No vertices at the two outer probes.
    vertices, faces = [], []
    for z,w,d in ((0,.5,.5),(.5,width,depth),(1,.5,.5)):
        vertices.extend([(sx*w, sy*d, z) for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1))])
    for lo in (0,4):
        for i in range(4):
            a,b = lo+i,lo+(i+1)%4
            faces += [[a,b,b+4],[b+4,a+4,a]]
    vertices.append((90,90,80))  # no faces reference the outlier
    return {'Hull':(vertices,faces)}


class Profile(unittest.TestCase):
    def test_cylinder_and_repair(self):
        p=plan()
        straight=guard.inspect(shape(.5,.5),p)
        self.assertEqual(straight['failed'], ['waist','recess'])
        again=guard.inspect(shape(.5,.5),p,straight)
        self.assertTrue(again['checks']['waist']['unchanged'])
        half=guard.inspect(shape(.35,.5),p,again)
        self.assertEqual(half['failed'], ['recess'])
        self.assertAlmostEqual(half['checks']['waist']['value'], -.15)
        repaired=guard.inspect(shape(),p,half)
        self.assertEqual(repaired['decision'], 'review')
        self.assertTrue(guard.inspect(shape(.5,.5),p,repaired)['checks']['waist']['regressed'])
        p['checks'][0]['max']=.01
        with self.assertRaises(ValueError):
            guard.inspect(shape(),p,repaired)

    def test_straight_reference_and_scaled_model(self):
        p=plan()
        for r in p['checks']:
            r.update(min=-.005,max=.005)
        self.assertEqual(guard.inspect(shape(.5,.5),p)['decision'],'review')
        self.assertEqual(guard.inspect(shape(),p)['decision'],'rework')
        v,f=shape()['Hull']
        rotated={'Hull': ([(10-y*3,x*3-5,z*3+40) for x,y,z in v], f)}
        self.assertAlmostEqual(guard.inspect(rotated,dict(plan(),facing='+X'))['checks']['recess']['value'],-.075)

    def test_no_pass_without_two_views_or_evidence(self):
        p=plan()
        self.assertEqual(guard.inspect({},p)['decision'],'unverified')
        p['checks'][1]['source']=' '
        self.assertEqual(guard.inspect(shape(),p)['decision'],'unverified')
        p['checks'].pop()
        self.assertEqual(guard.inspect(shape(),p)['missing'],['side'])
        p['checks'][0]['at']=[.25,.25,.75]
        with self.assertRaises(ValueError):guard.inspect(shape(),p)
        p=plan()
        p['checks'][0]['min']=float('nan')
        with self.assertRaises(ValueError):guard.inspect(shape(),p)
        p=plan()
        p['checks'][0]['at']=[.5]
        p['checks'][0].update(min=.69,max=.71)
        self.assertEqual(guard.inspect(shape(),p)['decision'],'unverified')

    def test_flat_card_and_sub_tolerance_shift(self):
        v, f = shape()['Hull']
        flat = {'Hull': ([(x,0,z) for x,y,z in v], f)}
        self.assertEqual(guard.inspect(flat,plan())['decision'],'unverified')
        from fit_masks import local_edges
        from PIL import ImageDraw
        a=Image.new('L',(120,120))
        ImageDraw.Draw(a).ellipse((8,10,105,105),fill=255)
        b=Image.new('L',a.size)
        b.paste(a,(0,1))
        self.assertFalse(local_edges(a,b,1))
        self.assertTrue(local_edges(a,b,0))

    def test_local_mask(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            ref=Image.new('RGBA',(256,256))
            ref.paste('white',(28,10,228,246))
            plain=ref.copy()
            ref.paste((0,0,0,0),(28,116,43,120))
            ref.save(root/'ref.png')
            plain.save(root/'actual.png')
            job=dict(tolerance_px=2,views=dict(front=dict(registered=True,reference='ref.png',render='actual.png')))
            r=measure(job,root)
            self.assertEqual(r['decision'],'rework')
            self.assertGreater(r['views']['front']['iou'],.998)
            self.assertEqual(r['views']['front']['box_edge_delta_px'], [0]*4)
            self.assertEqual(r['views']['front']['local_edges'][0]['worst']['error_px'],15)
            job['views']['front']['render']='ref.png'
            self.assertEqual(measure(job,root)['decision'],'review')
            json.dumps(r,allow_nan=False)


if __name__=='__main__':unittest.main()
