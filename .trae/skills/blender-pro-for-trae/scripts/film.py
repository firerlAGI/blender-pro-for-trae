"""Short, durable directing turns for the selected TRAE model. No model API or chat automation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / 'director.py'))
require = D['_require']
FORMAT = 'blender-pro-film-1'
IDS = 'ABC'
ROLES = {'S': 'setup', 'T': 'turn', 'P': 'payoff'}
MAX_CARD = 1600


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def record(path, data):
    """Publish a complete checkpoint once. Concurrent identical submissions are harmless."""
    with tempfile.NamedTemporaryFile(dir=str(path.parent), delete=False, mode='w',
                                     encoding='utf-8') as temp:
        tmp = Path(temp.name)
        try:
            json.dump(data, temp, indent=2, ensure_ascii=False, allow_nan=False)
            temp.write('\n')
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            temp.close()
            tmp.unlink()
            raise
    try:
        os.link(str(tmp), str(path))
    except FileExistsError:
        require(not path.is_symlink() and path.is_file() and D['read'](path) == data,
                f'{path.name} 已保存且内容不同，已保留原件。用 status 查看下一步。')
    finally:
        tmp.unlink()


def start(root, args):
    width, height = map(int, args.size.lower().split('x'))
    require(64 <= width <= 4096 and 64 <= height <= 4096 and not (width % 2 or height % 2),
            '宽高须为 64 至 4096 的偶数')
    require(1 <= args.fps <= 120 and 9 <= args.seconds * args.fps <= 36000,
            '帧率 1–120，片长 9–36000 帧')
    require(0 < len(args.brief.strip()) <= 600, '--brief 需要 1–600 字的简报')
    job = dict(format=FORMAT, brief=args.brief.strip(), fps=args.fps, frames=round(args.seconds*args.fps),
               size=[width, height], exclude=args.exclude, asset=None)
    # Omit the default to keep previous jobs and their render identities resumable.
    if getattr(args, 'visual_only', False):
        job['visual_only'] = True
    if args.asset:
        src = Path(args.asset).resolve(strict=True)
        require(src.is_file() and src.suffix.lower() == '.blend', '--asset 需要可信的独立 .blend 文件')
        job['asset'] = digest(src)
    else:
        require(not args.exclude, '--exclude 仅用于 --asset')
    require(not root.is_symlink(), '工作目录不能是链接')
    if root.exists():
        require(not (root/'job.json').is_symlink() and (root/'job.json').is_file()
                and D['read'](root/'job.json') == job,
                '已有目录，请另取新名，续作使用原目录的 status')
    else:
        root.mkdir(parents=True, exist_ok=False)
        record(root/'job.json', job)
    # Bind the source first, then publish the snapshot in one operation. Retrying start
    # after a disconnect during a large copy is safe and won't overwrite a different asset.
    if args.asset:
        dest = root/'asset.blend'
        require(not dest.is_symlink(), '素材副本不能是链接')
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=str(root)) as tmp:
                part = Path(tmp)/'part'
                shutil.copyfile(src, part)
                require(digest(part) == job['asset'], '复制时源文件发生变化')
                os.link(str(part), str(dest))
        require(digest(dest) == job['asset'], '素材副本已改变，保留原件')


def lines(raw):
    require(0 < len(raw) <= MAX_CARD, '每次只提交当前一张短表，最多 1600 字')
    rows = [s.strip() for s in raw.replace('｜', '|').splitlines() if s.strip()]
    require(rows and all(len(s) <= 400 for s in rows), '每行 1 至 400 字')
    return rows


def cols(line, least, most=None):
    row = [s.strip() for s in line.split('|')]
    require(least <= len(row) <= (most or least) and all(row[:least]),
            f'每行需要 {least} 个非空列，检查竖线。出错行 {line[:45]}')
    return row


def ideas(job, rows):
    require(len(rows) == 3, '写三行，每案一行')
    keys = ['title', 'engine', 'setup', 'turn', 'payoff', 'risk']
    options = [dict(zip(keys, cols(line, 6)), id=key) for key, line in zip(IDS, rows)]
    candidates = dict(format=D['STORY_FORMAT'], intent=job['brief'],
                      constraints=f"{job['frames']} frames, {job['fps']} fps, {job['size']}",
                      frames=job['frames'], fps=job['fps'], options=options)
    D['check_options'](candidates)
    # Catch the narrow case where both the event and the outcome are just magnification.
    # A camera move that reveals a new fact (e.g. who owns an object) is still a valid turn.
    for option in options:
        move = re.search(r'(相机|镜头|摄影机|机位).{0,16}(推近|拉近|放大|特写|推进|推到)', option['turn'])
        larger = re.search(r'(看清|占满画面|放大|更清晰|清晰可见|看得清)', option['payoff'])
        require(not (move and larger and len(option['turn'].split('，')) == 1),
                f"{option['id']} 只靠放大看清。换成情境、关系或观众认知发生改变的事件，再提交三案。")
    return candidates


def vote(candidates, rows):
    require(len(rows) == 7, '逐对差异三行，排名四行')
    ballot = D['ballot'](candidates)
    for pair, row in zip(ballot['contrasts'], rows[:3]):
        pair['difference'] = re.sub(r'^[ABC]{2}\s*[:：|]\s*', '', row)
    for name, row in zip(D['CRITERIA'], rows[3:]):
        order, why = cols(row, 2)
        order = re.sub(r'[ >,，、]', '', order.upper())
        require(sorted(order) == list(IDS), f'{name} 须用 ABC 各一次，从优到次')
        ballot['ranking'][name] = dict(order=list(order), why=why)
    return D['assess'](candidates, ballot)


def board(job, rows):
    require(3 <= len(rows) <= 16, '短片分镜为 3–16 镜')
    cuts, marks, weights = [], {}, []
    for index, line in enumerate(rows, 1):
        weight, role, action, evidence, *titles = cols(line, 4, 7)
        role = role.upper()
        require(role == '-' or (role in ROLES and role not in marks), 'S T P 按顺序各一次，其余写 -')
        value = float(weight)
        require(0 < value <= 36000, '时长须为正数')
        weights.append(value)
        if job.get('visual_only'):
            titles = []
        title, sub, side = (titles + ['', '', ''])[:3]
        title, sub = ('' if s == '-' else s for s in (title, sub))
        side = 'none' if not (title or sub) else (side or 'left').lower()
        require(side in ('none', 'left', 'right', 'center'), '标题位置为 left / right / center / none')
        require(len(title) <= 32 and len(sub) <= 48, '缩短标题至 32 字内，副标题至 48 字内')
        cut = dict(id=f's{index:02}', action=action, evidence=evidence, title=title, sub=sub, side=side)
        cuts.append(cut)
        if role != '-':
            marks[role] = cut['id']
    require(list(marks) == list(ROLES), 'S 铺垫、T 转折、P 结果按顺序各出现一次')
    first = 1
    for index, cut in enumerate(cuts, 1):
        end = round(job['frames'] * sum(weights[:index]) / sum(weights))
        require(end >= first+1, f'第 {index} 镜过短')
        cut.update(start=first, end=end)
        first = end+1
    return dict(cuts=cuts, beats={ROLES[k]: v for k, v in marks.items()})


def numbers(s):
    return [float(n) for n in re.split(r'[,，\s]+', s.strip())]


def cast(job, rows):
    actors = {}
    if job['asset']:
        # Replaced with evaluated source geometry in the isolated Blender process.
        actors['hero'] = dict(shape='asset', meshes=['hero'], pivot=[0, 0, 0])
    if rows == ['hero'] and actors:
        return actors
    for row in rows:
        name, shape, size, color, *extra = cols(row, 4, 5)
        require(name not in actors and name != 'cam', f'重复或保留的名字 {name}')
        actor = dict(shape=shape.lower(), size=numbers(size), color='#'+color.lstrip('#'),
                     glow=float(extra[0] or '0') if extra else 0)
        D['_actor'](name, actor)
        actors[name] = actor
    require(0 < len(actors) <= 32, '道具过多，最多 32 个')
    return actors


def track(poses, cut, camera):
    samples = [numbers(s) for s in poses.replace('→', '>').split('>')]
    require(1 <= len(samples) <= 12, '每条轨迹 1–12 个姿势')
    keys = []
    for i, pose in enumerate(samples):
        frame = cut['start'] + round((cut['end']-cut['start'])*i/max(1, len(samples)-1))
        if camera:
            require(len(pose) in (6, 7), 'cam 每个姿势填 位置XYZ 目标XYZ 焦距毫米')
            keys.append([frame, pose[:3], pose[3:6], pose[6] if len(pose) == 7 else 48])
        else:
            require(len(pose) in (3, 6), '演员每个姿势填 XYZ 或 XYZ 转角XYZ')
            keys.append([frame, pose[:3], pose[3:] or [0, 0, 0]])
    D['_track'](keys, cut, 'cam' if camera else 'actor', camera)
    return keys


def shot(index, cuts, actors, rows):
    cut = cuts[index]
    tracks = {}
    for line in rows:
        name, poses = cols(line, 2)
        require((name == 'cam' or name in actors) and name not in tracks, f'未定义或重复 {name}')
        tracks[name] = track(poses, cut, name == 'cam')
    camera = tracks.pop('cam', None)
    require(camera and tracks, '每镜至少有 cam 和一个演员')
    require(len(set(k[3] for k in camera)) == 1, '同镜固定焦距，推拉用机位变化')
    return dict(cut, cast=list(tracks), focus=next(iter(tracks)), camera=camera, moves=tracks,
                beat=cut['evidence'], entry=cuts[index-1]['action'] if index else '开场',
                exit=cut['action'], cut=cuts[index+1]['action'] if index+1 < len(cuts) else '收束',
                sound='无声', review='画面是否能看出'+cut['evidence']+'？')


def state(root):
    require(not root.is_symlink(), '工作目录不能是链接')
    job = D['read'](root/'job.json')
    require(job['format'] == FORMAT, '不是成片工作目录')
    if job['asset']:
        require((root/'asset.blend').is_file() and not (root/'asset.blend').is_symlink(),
                '素材副本未就绪，按原参数重试 start')
    data = dict(job=job, shots=[])
    sequence = ['ideas', 'vote', 'board', 'cast']
    for step in sequence:
        path = root/(step+'.json')
        require(not path.is_symlink(), f'{step} 不能是链接')
        if not path.exists():
            return step, data
        data[step] = D['read'](path)
        if step == 'ideas':
            D['check_options'](data[step])
            for name in ('frames','fps','brief'):
                require(data[step]['intent' if name=='brief' else name] == job[name], '简报和候选不匹配')
        elif step == 'vote':
            assessed = D['assess'](data['ideas'], {k:data[step][k] for k in ('contrasts','ranking')})
            require(data[step] == assessed, '评选表修改了原候选')
        elif step == 'board':
            require(3 <= len(data[step]['cuts']) <= 16, '分镜长度错误')
            if job.get('visual_only'):
                require(all(not c['title'] and not c['sub'] and c['side'] == 'none'
                            for c in data[step]['cuts']), '纯画面分镜中发现字卡，请检查已保存的分镜')
            sequence.extend(f'shot{i+1}' for i in range(len(data[step]['cuts'])))
        elif step.startswith('shot'):
            row = data['board']['cuts'][len(data['shots'])]
            require(all(data[step].get(k)==v for k,v in row.items()), f'{step} 与分镜不匹配')
            if job.get('visual_only'):
                require(not data[step].get('voice') and data[step]['sound'] == '无声',
                        f'{step} 不符合纯画面要求')
            data['shots'].append(data[step])
    return 'render', data


def plan(data):
    staging = dict(actors=data['cast'], size=data['job']['size'], beats=data['board']['beats'],
                   shots=data['shots'], priority=data['board']['beats']['turn'])
    return D['storyboard'](data['vote'], staging)


def submit(root, step, raw):
    expected, data = state(root)
    rows = lines(raw)
    if step != expected:
        require(step in data and (root/(step+'.json')).is_file(), f'下一步是 {expected}')
    if step == 'ideas':
        item = ideas(data['job'], rows)
    elif step == 'vote':
        item = vote(data['ideas'], rows)
    elif step == 'board':
        item = board(data['job'], rows)
    elif step == 'cast':
        item = cast(data['job'], rows)
    else:
        require(re.fullmatch('shot[1-9][0-9]?', step), '未知步骤')
        i = int(step[4:])-1
        cuts = data['board']['cuts']
        require(i < len(cuts), '未知镜号')
        item = shot(i, cuts, data['cast'], rows)
        if i+1 == len(cuts):
            all_shots = data['shots'][:i] + [item]
            plan(dict(data, shots=all_shots))
            require(any(len({str(k[1:]) for k in tr}) > 1 for s in all_shots
                        for tr in [s['camera'], *s['moves'].values()]), '至少一镜需要实际运动，请补末镜轨迹')
            missing = set(data['cast'])-set().union(*(s['cast'] for s in all_shots))
            require(not missing, '仍有演员未入镜，请在末镜安排 '+str(sorted(missing)))
    record(root/(step+'.json'), item)


def hint(root):
    step, data = state(root)
    prefix = f'下一步 {step}。'
    visual = data['job'].get('visual_only')
    if visual:
        prefix += '纯画面，用动作讲清变化，不加字卡或声音。'
    if step == 'ideas':
        return prefix+'只交三行，依次为 A B C，各写 片名|冲突|铺垫|关键动作|直接结果|风险。去掉运镜和特效，三种结果必须不同。至少一案让主角一开始就可见，别都写揭幕。互换动作仍成立的先重写。'
    if step == 'vote':
        return prefix+'只交七行。前三行依次写 AB、AC、BC 互换关键动作后哪里不成立，每行一句。后四行依次切题、因果、记忆点、可拍性，格式如 BCA|具体比较依据（字母从优到次）。'
    if step == 'board':
        header = D['new_plan'](data['vote'])
        columns = '' if visual else '[|标题|副标题|left或right]'
        return (f"入选 {header['selected']}《{header['title']}》{header['story']}。"+prefix+
                f'只拍它。每镜一行  秒数|标记|可见动作|观众新发现{columns}。标记 S铺垫 T转折 P结果 按序各一次，其他镜用 -。秒数按总长缩放。')
    if step == 'cast':
        asset = '已带 hero（素材中心为原点，高2），勿重写。无需其他演员时只交 hero。' if data['job']['asset'] else ''
        return prefix+asset+'仅列会出镜的道具，每行 名字|sphere或box或cylinder或cone|宽 深 高|#RRGGBB|发光强度。Z向上，中心定位，默认悬空，无地面。'
    if step.startswith('shot'):
        i = len(data['shots'])
        cut = data['board']['cuts'][i]
        finish = '最后一镜在命令加 --finish 和渲染参数，提交后直接开拍。' if i+1 == len(data['board']['cuts']) else ''
        layout = '构图无需给文字留空。' if visual else f"字在 {cut['side']}。"
        return (prefix+finish+f"仅本镜 {cut['action']}。{cut['evidence']}。{layout}可用 {','.join(data['cast'])}。"+
                '第一行 cam|眼XYZ 目标XYZ 焦距mm，随后每行 名字|XYZ 转角XYZ(度，可省转角)。数字空格隔开，姿势用 > 连到下一姿势，均分镜长。同镜固定焦距。只列出镜者，首位为焦点。-Y看向原点，48mm距6约见宽4.5高2.53。')
    return prefix+'现在运行 render 制作动画，不要输出程序或全文。'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('step', nargs='?', default='status')
    p.add_argument('--brief')
    p.add_argument('--visual-only', action='store_true', help='纯画面，不生成字卡、字幕或音轨。在 start 时设定。')
    p.add_argument('--seconds', type=float, default=8)
    p.add_argument('--fps', type=int, default=24)
    p.add_argument('--size', default='960x540')
    p.add_argument('--asset')
    p.add_argument('--exclude', action='append', default=[])
    p.add_argument('--file', type=Path)
    p.add_argument('--finish', action='store_true', help='Start the render when submitting the final shot')
    p.add_argument('--blender')
    p.add_argument('--ffmpeg')
    p.add_argument('--font')
    p.add_argument('--wait', type=int, default=0)
    args = p.parse_args()
    root = args.folder.absolute()
    step = args.step.lower()
    require(not args.visual_only or step == 'start', '--visual-only 仅在 start 时设置，已有作品请保留原件')
    if args.finish:
        require(step.startswith('shot') and step == 'shot'+str(len(state(root)[1]['board']['cuts'])),
                '--finish 只用于最后一镜')
    if step == 'start':
        require(args.brief, 'start 需要 --brief')
        start(root, args)
        if args.asset and not (root/'ideas.json').exists():
            runpy.run_path(str(HERE/'film_render.py'))['inspect_asset'](root, args)
    elif step not in ('status', 'render'):
        if args.file:
            with args.file.open(encoding='utf-8-sig') as stream:
                raw = stream.read(MAX_CARD+1)
        else:
            require(not sys.stdin.isatty(), '请用标准输入或 --file 提交这一张表')
            raw = sys.stdin.read(MAX_CARD+1)
        submit(root, step, raw)
        if args.finish:
            args.step = step = 'render'
    next_step, data = state(root)
    if step == 'render' or (step == 'status' and next_step == 'render'):
        require(next_step == 'render', f'请先完成 {next_step}')
        runpy.run_path(str(HERE/'film_render.py'))['request'](root, plan(data), args)
    else:
        print(hint(root))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, OverflowError) as e:
        print('当前步骤未能确认。'+str(e)[:320], file=sys.stderr)
        sys.exit(1)
