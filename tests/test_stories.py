"""Story selection before storyboard, with no Blender or model dependency."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

skill = Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae'
script = skill/'scripts/director.py'
api = runpy.run_path(str(script))
fixture = api['read'](skill/'references/stories.example.json')
board = api['read'](skill/'references/director.example.json')


def staged(stories):
    plan = api['new_plan'](stories)
    plan.update(beats=dict(setup='stop', turn='gap', payoff='together'),
                **{k: deepcopy(board[k]) for k in ('priority', 'actors', 'shots', 'size')})
    return plan


class Selection(unittest.TestCase):
    def setUp(self):
        self.s = deepcopy(fixture)
        self.a, self.b, self.c = self.s['options']

    def test_two_stages_no_default_winner(self):
        self.s.pop('ranking')
        self.s.pop('contrasts')
        self.assertEqual(api['check_options'](self.s),
                         [('pace', 'place'), ('pace', 'rhythm'), ('place', 'rhythm')])
        with self.assertRaises(ValueError):
            api['new_plan'](self.s)
        for extra in [dict(selected='pace'), dict(shots=[]), dict(options=[self.a, self.b]),
                      dict(frames=True), dict(fps=0), dict(constraints=' '), dict(count=1)]:
            with self.assertRaises(ValueError):
                api['check_options'](dict(self.s, **extra))
        self.assertEqual(api['check_options'](dict(self.s, count=2, options=[self.a, self.b])),
                         [('pace', 'place')])

    def test_cosmetic_variants_are_rejected(self):
        self.a.update(title='雾散见青', engine='遮挡揭晓', setup='暗处只有一束光。',
                      turn='蓝雾散去，手机背面的双镜头逐渐显现。', payoff='机身出现。')
        self.b.update(title='青雾见光', engine='悬念揭开', setup='光把舞台照亮。',
                      turn='青雾散去，手机背面的双镜头逐渐显现！', payoff='产品亮相。')
        with self.assertRaisesRegex(ValueError, 'pace/place: similar turn'):
            api['choose'](self.s)
        self.b.update(turn='完全不同的动作。', setup='暗处只有一束光！', payoff='机身 出现')
        with self.assertRaisesRegex(ValueError, 'same setup and payoff'):
            api['choose'](self.s)
        self.b['engine'] = '遮挡 · 揭晓'
        with self.assertRaisesRegex(ValueError, 'same engine'):
            api['choose'](self.s)

    def test_resume_from_pitches_with_an_empty_ballot(self):
        votes = {k: self.s.pop(k) for k in ('contrasts', 'ranking')}
        sheet = api['ballot'](self.s)
        self.assertEqual(len(sheet['contrasts']), 3)
        self.assertTrue(all(row['order'] == [] for row in sheet['ranking'].values()))
        with self.assertRaises(ValueError):
            api['assess'](self.s, sheet)
        with self.assertRaises(ValueError):
            api['assess'](self.s, dict(votes, options=[]))
        self.assertEqual(api['assess'](self.s, votes), fixture)
        self.assertNotIn('ranking', self.s)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            draft, chosen = path/'构思', path/'选稿'
            (path/'pitches.json').write_text(json.dumps(self.s))
            cmd = [sys.executable, str(script)]
            subprocess.check_output([*cmd, path/'pitches.json', '--out', draft])
            self.assertEqual(api['read'](draft/'candidates.json'), self.s)
            self.assertEqual(api['read'](draft/'ballot.json'), sheet)
            self.assertFalse((draft/'story-base.json').exists())
            (path/'votes.json').write_text(json.dumps(votes))
            subprocess.check_output([*cmd, draft/'candidates.json', '--ballot',
                                     path/'votes.json', '--out', chosen])
            self.assertEqual(api['read'](chosen/'stories.json'), fixture)
            self.assertEqual(api['read'](chosen/'choice.json')['selected'], 'place')
            self.assertNotIn('shots', api['read'](chosen/'story-base.json'))
            plan = staged(fixture)
            staging = {k: plan[k] for k in ('priority', 'actors', 'shots', 'beats', 'size')}
            (path/'staging.json').write_text(json.dumps(staging))
            subprocess.check_output([*cmd, chosen/'stories.json', '--staging',
                                     path/'staging.json', '--out', path/'拍摄'])
            self.assertEqual(api['read'](path/'拍摄/director.json'), plan)
            with self.assertRaises(ValueError):
                api['storyboard'](fixture, dict(staging, selected='pace'))
            with self.assertRaises(ValueError):
                api['storyboard'](self.s, staging)

    def test_blank_template_has_no_winner_or_example_suggestions(self):
        data = api['read'](skill/'references/stories.blank.json')
        self.assertNotIn('ranking', data)
        self.assertEqual(len(data['options']), 3)
        for opt, ref in zip(data['options'], fixture['options']):
            self.assertEqual(set(opt), set(ref))
            self.assertFalse(any(opt[k] for k in opt if k != 'id'))
        with self.assertRaises(ValueError):
            api['check_options'](data)

    def test_bad_pitches_and_ballots(self):
        for edit in [
                lambda s: s['options'][0].update(id='pace/1'),
                lambda s: s['options'][0].update(id='place'),
                lambda s: s['options'][1].update(risk='…'),
                lambda s: s['options'][2].update(shots=[]),
                lambda s: s['contrasts'].pop(),
                lambda s: s['contrasts'][0].update(a='rhythm', b='pace'),
                lambda s: s['contrasts'][0].update(difference=''),
                lambda s: s['contrasts'][0].update(difference=s['contrasts'][1]['difference']),
                lambda s: s['ranking'].pop('memory'),
                lambda s: s['ranking']['fit'].update(why='  '),
                lambda s: s['ranking']['cause'].update(order=['pace', 'pace', 'place']),
                lambda s: s['ranking']['memory'].update(order=['pace', 'place']),
                lambda s: s['ranking']['feasibility'].update(order=['extra', 'place', 'pace'])]:
            bad = deepcopy(self.s)
            edit(bad)
            with self.assertRaises(ValueError):
                api['new_plan'](bad)

    def test_independent_of_input_order_and_fair_tiebreak(self):
        expected = dict(selected='place', order=['place', 'pace', 'rhythm'],
                        rank_sums=dict(pace=8, place=5, rhythm=11))
        self.assertEqual(api['choose'](self.s), expected)
        self.s['options'].reverse()
        self.assertEqual(api['choose'](self.s), expected)
        self.s['ranking']['fit']['order'] = ['rhythm', 'pace', 'place']
        self.s['ranking']['cause']['order'] = ['rhythm', 'pace', 'place']
        self.s['ranking']['memory']['order'] = ['place', 'pace', 'rhythm']
        self.assertEqual(api['choose'](self.s)['rank_sums'], dict(rhythm=8, place=8, pace=8))
        self.assertEqual(api['new_plan'](self.s)['selected'], 'rhythm')

    def test_selection_must_survive_storyboarding(self):
        header = api['new_plan'](self.s)
        self.assertNotIn('shots', header)
        self.assertNotIn('actors', header)
        self.assertEqual(header['title'], self.b['title'])
        self.assertEqual(header['story'], ' → '.join(self.b[k] for k in ('setup', 'turn', 'payoff')))
        plan = staged(self.s)
        self.a['risk'] = 'changed'
        self.assertEqual(plan['stories'], fixture)
        self.assertEqual(api['cues'](plan), api['cues'](board))
        for extra in [dict(selected='pace'), dict(fps=25), dict(frames=119), dict(story='换故事'),
                      dict(title='换片名'), dict(intent='换目标'), dict(beats={}),
                      dict(beats=dict(setup='stop', turn='unknown', payoff='together')),
                      dict(beats=dict(setup='gap', turn='stop', payoff='together'))]:
            with self.assertRaises(ValueError):
                api['validate'](dict(plan, **extra))
        rev = deepcopy(plan)
        rev['revision'] += 1
        rev['shots'][1]['review'] = '看得清空位吗？'
        self.assertEqual(api['changes'](rev, plan)['changed'], ['gap'])
        rev['stories']['ranking']['fit']['why'] = '悄悄改选稿'
        with self.assertRaisesRegex(ValueError, 'Story changed'):
            api['changes'](rev, plan)
        with self.assertRaisesRegex(ValueError, 'Story changed'):
            api['changes'](dict(board, revision=2), plan)

    def test_cli_and_offline_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'候选.json'
            out = Path(tmp)/'选择'
            source.write_text(json.dumps({k:v for k,v in self.s.items() if k not in ('ranking', 'contrasts')}))
            cmd = [sys.executable, str(script), str(source)]
            self.assertEqual(len(json.loads(subprocess.check_output(cmd))['compare']), 3)
            self.a['risk'] = '</script><script>alert(1)</script>'
            source.write_text(json.dumps(self.s))
            cmd.extend(['--out', str(out)])
            result = json.loads(subprocess.check_output(cmd))
            self.assertEqual(result, api['choose'](self.s))
            self.assertEqual(api['read'](out/'choice.json'), result)
            self.assertEqual(api['read'](out/'story-base.json'), api['new_plan'](self.s))
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            plan = staged(self.s)
            dest = api['export'](plan, Path(tmp)/'分镜')
            self.assertEqual(api['read'](dest/'stories.json'), self.s)
            self.assertEqual(api['read'](dest/'choice.json'), result)
            api['_review_page'](dest, plan, [1], 'key', [{'in_frame': True}])
            html = (dest/'index.html').read_text(encoding='utf8')
            self.assertNotIn(self.a['risk'], html)
            data = json.loads(html.split('id="data">')[1].split('</script>')[0])
            self.assertEqual(data['choice'], result)
            self.assertEqual(data['plan'], plan)

    def test_review_flags_story_events_at_risk(self):
        plan = staged(self.s)
        note = dict(id='gap', frame=38, decision='restage', observation='空位被遮挡', change='抬高机位')
        report = api['review'](plan, [note])
        self.assertEqual(report['unseen_beats'], ['setup', 'payoff'])
        self.assertEqual(report['revise_beats'], ['turn'])
        plan['beats']['payoff'] = 'gap'
        self.assertEqual(api['review'](plan, [note])['revise_beats'], ['turn', 'payoff'])
