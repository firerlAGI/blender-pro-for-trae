from copy import deepcopy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

skill = Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae'
api = runpy.run_path(str(skill/'scripts/director.py'))
example = api['read'](skill/'references/director.example.json')


class FilmPlan(unittest.TestCase):
    def setUp(self):
        self.p = deepcopy(example)
        self.first, self.key, self.end = self.p['shots']

    def test_sampling_and_cues(self):
        self.assertEqual(api['frames'](self.p), [36, 37, 60, 84, 85])
        self.assertEqual(api['frames'](self.p, 'motion'), list(range(25, 97)))
        self.assertEqual(len(api['frames'](self.p, 'board')), 9)
        self.assertEqual(len(api['frames'](self.p, 'full')), 120)
        self.p['priority'] = self.first['id']
        self.assertEqual(api['frames'](self.p)[0], 1)
        self.p['priority'] = self.end['id']
        self.assertEqual(api['frames'](self.p)[-1], 120)
        self.first.update(title='测试', side='left', voice='安静')
        cue = api['cues'](self.p)[0]
        self.assertEqual(cue, dict(start=1, end=36, shot=self.first['action'],
                                   title='测试', side='left', voice='安静', sub=''))

    def test_invalid_plans(self):
        bad = [
            lambda s: s.update(id='gap'), lambda s: s.update(start=True),
            lambda s: s.update(end=37), lambda s: s.update(review=' '),
            lambda s: s.update(focus='gone'), lambda s: s.update(cast=['red','red']),
            lambda s: s.update(moves={'unknown': []}), lambda s: s.update(side='wrong'),
            lambda s: s.update(camra=[]), lambda s: s.update(locked=1),
            lambda s: s['camera'][0].__setitem__(3, float('nan')),
            lambda s: s['camera'][0].__setitem__(1, s['camera'][0][2]),
            lambda s: s['moves']['red'][1].__setitem__(0, 40),
            lambda s: s['moves']['red'][-1].__setitem__(0, 35)
        ]
        for change in bad:
            with self.subTest(change=change):
                p = deepcopy(example)
                change(p['shots'][0])
                with self.assertRaises(ValueError):
                    api['validate'](p)
        for field, value in [('frames',121),('fps',0),('size',[0,720]),('priority','none')]:
            with self.assertRaises(ValueError):
                api['validate'](dict(self.p, **{field:value}))
        self.p['actors']['red']['size'][0] = 0
        with self.assertRaises(ValueError):
            api['validate'](self.p)

    def test_changes_and_locks(self):
        self.p['revision'] = 2
        self.first['camera'][0][3] = 45
        self.assertEqual(api['changes'](self.p,example)['changed'], ['stop'])
        with self.assertRaises(ValueError):
            api['changes'](self.p)
        with self.assertRaises(ValueError):
            api['changes'](self.p, self.p)
        for edit in [lambda p: p['shots'][-1].update(locked=False),
                     lambda p: p['shots'][-1].update(sound='重写'),
                     lambda p: p['actors']['red'].update(color='#fff000'),
                     lambda p: p.update(fps=25),
                     lambda p: p.update(shots=p['shots'][:-1], frames=84)]:
            q = deepcopy(self.p)
            edit(q)
            with self.assertRaisesRegex(ValueError,'locked'):
                api['changes'](q, example)
        self.key['cast'] = list(self.p['actors'])
        self.end['cast'] = list(self.p['actors'])
        base = deepcopy(self.p)
        self.p['revision'] += 1
        self.p['actors']['extra'] = dict(shape='box', size=[1,1,1])
        self.assertEqual(api['changes'](self.p,base)['changed'], ['stop'])

    def test_review_does_not_claim_unseen_shots(self):
        note = dict(id='gap',frame=37,decision='restage',observation='被遮挡',change='抬高相机')
        r = api['review'](self.p,[note])
        self.assertEqual(r,dict(revise=['gap'],unseen=['stop','together'],locked_conflicts=[]))
        r = api['review'](self.p,[dict(note,id='together', frame=96)])
        self.assertEqual(r['locked_conflicts'],['together'])
        for edit in [dict(frame=36),dict(change=' '),dict(observation=''),dict(decision='great')]:
            with self.assertRaises(ValueError):
                api['review'](self.p,[dict(note,**edit)])

    def test_export_is_exclusive_and_page_treats_brief_as_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'预演'
            self.p['title']='</script><script>alert(1)</script>'
            api['export'](self.p,output)
            self.assertEqual(api['read'](output/'director.json'),self.p)
            self.assertEqual(api['read'](output/'cues.json'),api['cues'](self.p))
            with self.assertRaises(FileExistsError):
                api['export'](self.p,output)
            api['_review_page'](output,self.p,[1],'key',[{'in_frame':True}])
            html=(output/'index.html').read_text(encoding='utf8')
            self.assertNotIn(self.p['title'],html)
            data=html.split('id="data">')[1].split('</script>')[0]
            self.assertEqual(json.loads(data)['plan'],self.p)
            bad=output/'duplicate.json'
            bad.write_text('{"fps":24,"fps":18}')
            with self.assertRaises(ValueError):
                api['read'](bad)
