"""Durable TRAE film cards. Exercise the public CLI with a fresh process per turn."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

scripts = Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae/scripts'
film = runpy.run_path(str(scripts/'film.py'))
supervisor = runpy.run_path(str(scripts/'film_render.py'))

ideas = """等一等|追赶|球离队|蓝球回头|一起出发|太快
开门|堵路|门是封闭的|小球敲门|门向两侧打开|缺少门的轮廓
老师|谁领舞|小球跳错了|众人模仿|集体换拍|缺少反应时间"""
vote = """折返能接同伴但打不开门
等待改变位置，模仿改变了节奏
门缝需要实体，小球不能用舞步穿过门板
BCA|门最贴合场景
BAC|敲门后开门，因果直接
CBA|领舞最难忘
ABC|只需改变速度"""
board = """1|S|小球靠近门|路被挡住|去哪里
2|T|球敲门|门开了
1|P|球通过|抵达另一侧|到家了|抵达|right"""
cast = """orb|sphere|0.6 0.6 0.6|#ee6611
door|box|0.2 0.5 2|4477ff|0"""
still = """cam|0 -7 2 0 0 0 50
orb|-1 0 0
door|0 0 0"""
move = """cam|0 -7 2 0 0 0 50 > 0 -6 1 0 0 0 50
orb|-1 0 0 > -0.4 0 0 > 1 0 0
door|0 0 0 > 0 0 0 > 0 1 0"""
cards = [('ideas', ideas), ('vote', vote), ('board', board), ('cast', cast),
         ('shot1', still), ('shot2', move), ('shot3', 'cam|0 -6 1 0 0 0 50\norb|1 0 0')]


class Film(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'动画 项目'
        self.args = ['--brief','开门','--fps','24','--seconds','3.25','--size','320x180']
        self.cli('start', '', *self.args)

    def cli(self, step, raw='', *extra, error=False):
        proc = subprocess.run([sys.executable, str(scripts/'film.py'), str(self.root), step, *extra],
                              text=True, capture_output=True, input=raw, timeout=10)
        self.assertEqual(proc.returncode, int(error), proc.stderr or proc.stdout)
        self.assertNotIn('Traceback', proc.stderr)
        return (proc.stderr if error else proc.stdout).strip()

    def fill(self, n=7):
        for step, value in cards[:n]:
            film['submit'](self.root, step, value)

    def test_short_calls_and_uneven_clock(self):
        for i, (step, raw) in enumerate(cards):
            reply = self.cli(step, raw)
            self.assertLess(len(reply), 401)
            self.assertIn(cards[i+1][0] if i+1<len(cards) else 'render', reply)
            if step=='vote':
                self.assertIn('B《开门》', reply)
        self.assertIn('render', self.cli('status'))
        self.assertFalse((self.root/'output').exists())
        step, data = film['state'](self.root)
        plan = film['plan'](data)
        self.assertEqual(step, 'render')
        self.assertEqual(plan['selected'], 'B')
        self.assertEqual(plan['beats'], dict(setup='s01',turn='s02',payoff='s03'))
        self.assertEqual(plan['frames'], 78)
        self.assertEqual([(s['start'],s['end']) for s in plan['shots']], [(1,20),(21,58),(59,78)])
        self.assertEqual([k[0] for k in plan['shots'][1]['moves']['orb']], [21,39,58])
        self.assertEqual(plan['shots'][-1]['sub'], '抵达')

    def test_disconnected_before_shot_and_lost_ack(self):
        self.fill(4)
        self.cli('shot1', 'cam|0 -6 1', error=True)
        self.assertFalse((self.root/'shot1.json').exists())
        self.cli('shot2', move, error=True)
        self.assertIn('shot1', self.cli('status'))
        self.cli('shot1', still)
        first = self.root/'shot1.json'
        stamp = first.stat().st_mtime_ns
        self.assertIn('shot2', self.cli('shot1', still))
        self.assertIn('保留', self.cli('shot1', move, error=True))
        self.assertEqual(first.stat().st_mtime_ns, stamp)
        self.cli('render', error=True)
        self.assertFalse((self.root/'output').exists())
        self.assertIn('shot2', self.cli('start', '', *self.args))
        self.cli('start', '', '--brief', '换一部', error=True)

    def test_visual_only_persists_and_removes_even_accidental_titles(self):
        self.root = self.root/'纯画面'
        self.assertIn('纯画面', self.cli('start', '', *self.args, '--visual-only'))
        self.fill(2)
        self.assertNotIn('标题', self.cli('status'))
        self.fill(4)
        self.assertIn('无需给文字留空', self.cli('status'))
        self.cli('start', '', *self.args, error=True)
        self.cli('render', '', '--visual-only', error=True)
        self.fill()
        plan = film['plan'](film['state'](self.root)[1])
        for cue in film['D']['cues'](plan):
            self.assertEqual(cue['side'], 'none')
            self.assertFalse(cue['title'] or cue['sub'] or cue['voice'])
        self.assertEqual(plan['shots'][-1]['evidence'], '抵达另一侧')
        path = self.root/'shot1.json'
        path.write_text(json.dumps(dict(json.loads(path.read_text()), voice='旁白')))
        self.assertIn('纯画面', self.cli('status', error=True))

    def test_inspect_rejects_extra_streams(self):
        track = dict(codec_type='video', codec_name='h264', width=320, height=180,
                     r_frame_rate='24/1', nb_read_frames='78', duration='3.25')
        for extra in ['audio', 'subtitle', 'video']:
            output = json.dumps(dict(streams=[track, dict(codec_type=extra)]))
            with patch.object(subprocess,'run') as run:
                run.return_value.stdout = output
                with self.assertRaisesRegex(ValueError, '只有一条视频轨'):
                    supervisor['inspect_video']('ffprobe','file.mp4',dict(size=[320,180],frames=78,fps=24))
                self.assertNotIn('-select_streams', run.call_args.args[0])

    def test_reject_bad_tables_before_publication(self):
        self.cli('ideas', ideas+'x'*1600, error=True)
        self.cli('ideas', ideas.replace('小球敲门','蓝球回头'), error=True)
        superficial = ideas.replace('小球敲门|门向两侧打开','相机沿小路推到门锁特写|门锁占满画面')
        self.assertIn('放大', self.cli('ideas', superficial, error=True))
        self.fill(1)
        self.cli('vote', vote.replace('BAC','BBB'), error=True)
        self.fill(2)
        for bad in ['P','-','T转折']:
            self.cli('board', board.replace('|T|',f'|{bad}|'), error=True)
        self.fill(3)
        self.cli('cast', cast.replace('sphere','asset'), error=True)
        self.cli('cast', cast.replace('orb','cam'), error=True)
        self.fill(4)
        for bad in [still.replace('orb','missing'), still.replace('50','nan'), 'orb|1 0 0',
                    move.replace('1 0 0 0 50','1 0 0 0 87')]:
            self.cli('shot1', bad, error=True)
        self.assertIn('shot1', self.cli('status'))

    def test_reject_still_or_unused_cast(self):
        self.fill(4)
        self.cli('shot1', still)
        self.cli('shot2', still)
        self.cli('shot3', still, error=True)
        self.cli('shot3', move)
        self.assertIn('render', self.cli('status'))

    def test_last_shot_stays_saved_if_encoder_missing(self):
        self.fill(5)
        self.cli('shot2', move, '--finish', error=True)
        self.fill(6)
        self.cli('shot3', cards[6][1], '--finish', '--blender',
                 str(self.root/'no-such-install'), error=True)
        self.assertTrue((self.root/'shot3.json').exists())
        self.assertEqual(film['state'](self.root)[0], 'render')
        self.assertFalse((self.root/'output/done.json').exists())

    def test_partial_copy_can_resume_but_cannot_replace_user_files(self):
        root = self.root/'take'
        asset = self.root/'source.blend'
        asset.write_bytes(b'packed assembly')
        import argparse
        args = argparse.Namespace(size='320x180', fps=24, seconds=2, asset=asset, exclude=[], brief='Test')
        film['start'](root,args)
        copy = root/'asset.blend'
        copy.unlink()  # simulate a disconnect after the job.json commit
        with self.assertRaisesRegex(ValueError,'重试 start'):
            film['state'](root)
        film['start'](root,args)
        self.assertEqual(copy.read_bytes(), asset.read_bytes())
        copy.write_bytes(b'custom')
        with self.assertRaisesRegex(ValueError,'保留原件'):
            film['start'](root,args)
        self.assertEqual(copy.read_bytes(), b'custom')

    def test_reject_changed_selection_or_cut(self):
        self.fill()
        for filename, field in [('vote.json','intent'),('shot2.json','action')]:
            path = self.root/filename
            valid = path.read_bytes()
            obj = json.loads(valid)
            obj[field] = 'unexpected change'
            path.write_text(json.dumps(obj))
            self.cli('status', error=True)
            path.write_bytes(valid)
        self.assertIn('render', self.cli('status'))

    def test_private_source_and_separate_interrupted_jobs(self):
        self.fill()
        plan = film['plan'](film['state'](self.root)[1])
        out = supervisor['stage'](self.root, plan)
        changed = deepcopy(plan)
        changed['shots'][0]['action'] = '换镜头'
        with self.assertRaisesRegex(ValueError,'不能混用'):
            supervisor['stage'](self.root, changed)
        with supervisor['lock'](out/'worker.lock') as acquired:
            self.assertTrue(acquired)
            self.assertIn('制作中', self.cli('render'))
            self.assertIn('制作中', self.cli('status'))
        with supervisor['lock'](out/'blender.lock') as acquired:
            self.assertTrue(acquired)
            self.assertIn('制作中', self.cli('render'))
        self.assertIn('未完成', self.cli('status',error=True))
        self.assertFalse((out/'done.json').exists())

    def test_incomplete_png_or_wrong_size(self):
        path = self.root/'frame.png'
        Image.new('RGB', (90,80)).save(path)
        self.assertTrue(supervisor['valid_png'](path,[90,80]))
        self.assertFalse(supervisor['valid_png'](path,[92,80]))
        buf = path.read_bytes()
        for bad in [buf[:65], buf[:-1], buf[:20]+b'X'+buf[21:]]:
            path.write_bytes(bad)
            self.assertFalse(supervisor['valid_png'](path,[90,80]))


if __name__ == '__main__':
    unittest.main()
