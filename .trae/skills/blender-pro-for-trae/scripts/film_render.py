"""Render supervisor. No web services, generated code, shell command strings or app credentials."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib

HERE = Path(__file__).resolve().parent
F = runpy.run_path(str(HERE/'film.py'))
D, require, record = F['D'], F['require'], F['record']


def executable(value, command, *fallbacks):
    for name in ([value] if value else [command, *fallbacks]):
        path = shutil.which(name)
        if path:
            return str(Path(path).absolute())
    raise ValueError(f'找不到 {command}，请在 render 传入 --{command} 的安装路径')


def blender_path(args):
    return executable(args.blender or os.environ.get('BLENDER_BIN'), 'blender',
                      '/Applications/Blender.app/Contents/MacOS/Blender')


def inspect_asset(root, args):
    """Give the model two views and bounded geometry hints before it pitches."""
    if not (root/'asset-info.json').exists():
        try:
            blender = blender_path(args)
        except ValueError:
            if args.blender:
                raise
            print('未找到 Blender。为 start 加 --blender 可先核对素材。')
            return
        with tempfile.NamedTemporaryFile(dir=str(root), prefix='inspect-', suffix='.log', delete=False) as log:
            code = subprocess.call([blender, '-b', '--factory-startup', '--disable-autoexec',
                                    '-t', '4', str(root/'asset.blend'), '--python-exit-code', '1',
                                    '-P', str(HERE/'film_blender.py'), '--', str(root), '', 'inspect'],
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            require(code == 0, f'素材检查失败，请查看 {Path(log.name).name} 的末尾')
    info = D['read'](root/'asset-info.json')
    print(f"hero 宽深高 {info['size']}，{len(info['centers'])} 个网格。先看 view-minus-y.png、view-plus-y.png。"
          "特写按名称查 asset-info.json 的 centers，坐标已换算到舞台。")


def tools(args):
    blender = blender_path(args)
    ffmpeg = executable(args.ffmpeg, 'ffmpeg', '/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg')
    probe = Path(ffmpeg).with_name('ffprobe'+Path(ffmpeg).suffix)
    require(probe.is_file(), '需要与 ffmpeg 同目录的 ffprobe')
    font = str(Path(args.font).resolve(strict=True)) if args.font else ''
    return [blender, ffmpeg, str(probe), font]


def identity(root, plan):
    job = D['read'](root/'job.json')
    if job['asset']:
        path = root/'asset.blend'
        require(not path.is_symlink() and F['digest'](path) == job['asset'], '素材副本已变动')
    payload = json.dumps([job, plan], sort_keys=True, allow_nan=False).encode()
    return dict(version=1, input=hashlib.sha256(payload).hexdigest())


@contextlib.contextmanager
def lock(path):
    """OS releases the lock after a crash. Never infer liveness from a stale pid."""
    require(not path.is_symlink(), '不能使用链接锁')
    with path.open('a+b') as handle:
        try:
            if os.name == 'nt':
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError):
            yield False
        else:
            yield True


def child_lock(out, supervisor_idle):
    # An orphaned Blender can still be finishing frames after the supervisor died.
    # A live supervisor owns the job. Don't contend with its child during status polling.
    return lock(out/'blender.lock') if supervisor_idle else contextlib.nullcontext(False)


def valid_png(path, size):
    if not path.is_file() or path.is_symlink():
        return False
    with path.open('rb') as f:
        if f.read(8) != b'\x89PNG\r\n\x1a\n':
            return False
        seen = header_seen = False
        while True:
            header = f.read(8)
            if len(header) != 8:
                return False
            n, kind = struct.unpack('>I4s', header)
            if n > 64*1024**2:
                return False
            data = f.read(n)
            if len(data) != n or f.read(4) != struct.pack('>I', zlib.crc32(kind+data)):
                return False
            if not header_seen:
                if kind != b'IHDR' or n != 13 or data[:8] != struct.pack('>II', *size):
                    return False
                header_seen = True
            if kind == b'IDAT':
                seen = True
            if kind == b'IEND':
                return seen and not f.read(1)


def inspect_video(probe, path, plan):
    result = subprocess.run([probe, '-v', 'error', '-count_frames',
                             '-show_entries', 'stream=codec_type,codec_name,width,height,nb_read_frames,duration,r_frame_rate',
                             '-of', 'json', str(path)], text=True, capture_output=True, check=True)
    streams = json.loads(result.stdout)['streams']
    require(len(streams) == 1 and streams[0].get('codec_type') == 'video',
            '静音成片必须只有一条视频轨，不能包含音轨或字幕轨')
    track = streams[0]
    require(track['codec_name'] == 'h264' and [track['width'], track['height']] == plan['size'] and
            int(track['nb_read_frames']) == plan['frames'] and track['r_frame_rate'] == f"{plan['fps']}/1"
            and abs(float(track['duration']) - plan['frames']/plan['fps']) < 0.001, '影片复核失败')
    return track


def publish(src, dest):
    # Never replace an existing user file. Source and output live on one volume.
    os.link(str(src), str(dest))
    src.unlink()


def overview(out, plan, ffmpeg):
    """One bounded contact sheet for visual review instead of dozens of tool calls."""
    dest = out/'overview.png'
    if dest.exists():
        return
    width, height = plan['size']
    factor = min(1, 360/width, 200/height)
    w, h = max(1, round(width*factor)), max(1, round(height*factor))
    with tempfile.TemporaryDirectory(dir=str(out)) as scratch:
        tmp = Path(scratch)
        for index, shot in enumerate(plan['shots']):
            for col, t in enumerate((.15, .5, .9)):
                f = shot['start']+round(t*(shot['end']-shot['start']))
                os.link(str(out/'frames'/f'f{f:06}.png'), str(tmp/f'{index*3+col:03}.png'))
        layout = f"scale={w}:{h},tile=3x{len(plan['shots'])}:margin=4:padding=4:color=0x0c0f18"
        file = tmp/'sheet.png'
        subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-start_number', '0', '-i', str(tmp/'%03d.png'),
                        '-vf', layout, '-frames:v', '1', '-update', '1', str(file)], check=True)
        publish(file, dest)


def produce(root, blender, ffmpeg, probe, font):
    step, data = F['state'](root)
    require(step == 'render', '镜头不完整')
    plan = F['plan'](data)
    out = root/'output'
    key = identity(root, plan)
    require(D['read'](out/'source.json') == key, '创作记录已改变，保留上次输出')
    frames = out/'frames'
    require(not frames.is_symlink(), '帧目录不能是链接')
    frames.mkdir(exist_ok=True)
    cmd = [blender, '-b', '--factory-startup', '--disable-autoexec', '-t', str(min(8, os.cpu_count() or 4))]
    if data['job']['asset']:
        cmd.append(str(root/'asset.blend'))
    cmd += ['--python-exit-code', '1', '-P', str(HERE/'film_blender.py'), '--', str(root), font]
    for attempt in range(2):
        result = subprocess.run(cmd)
        if not result.returncode:
            break
        if result.returncode == 1 or attempt:
            raise RuntimeError(f'Blender 退出码 {result.returncode}，详情见日志')
        print('Blender 异常中止，按已核实的帧接续一次。', flush=True)
    require((out/'film.blend').is_file() and (frames/'index.html').is_file(), '工程或审片页不完整')
    for k in range(1, plan['frames']+1):
        require(valid_png(frames/f'f{k:06}.png', plan['size']), f'第 {k} 帧未通过校验')
    overview(out, plan, ffmpeg)
    movie = out/'film.mp4'
    require(not movie.is_symlink(), '拒绝链接输出')
    if not movie.exists():
        with tempfile.TemporaryDirectory(dir=str(out)) as tmp:
            temp_movie = Path(tmp)/'film.mp4'
            subprocess.run([ffmpeg, '-nostdin', '-hide_banner', '-loglevel', 'error', '-xerror',
                            '-framerate', str(plan['fps']), '-start_number', '1', '-i', str(frames/'f%06d.png'),
                            '-frames:v', str(plan['frames']), '-an', '-c:v', 'libx264', '-crf', '16',
                            '-preset', 'fast', '-threads', '4', '-vf', 'scale=out_color_matrix=bt709,format=yuv420p',
                            '-color_primaries', 'bt709', '-colorspace', 'bt709', '-color_trc', 'bt709',
                            '-movflags', '+faststart', '-metadata', 'title='+plan['title'], str(temp_movie)], check=True)
            info = inspect_video(probe, temp_movie, plan)
            publish(temp_movie, movie)
    else:
        info = inspect_video(probe, movie, plan)
    samples = D['read'](frames/'framing.json')
    require([s['frame'] for s in samples] == list(range(1,plan['frames']+1)), '缺少取景记录')
    outside = [s['frame'] for s in samples if not s['in_frame']]
    record(out/'done.json', dict(source=key, video=info, movie=F['digest'](movie),
                                  blend=F['digest'](out/'film.blend'), outside=outside))
    print('DONE', movie, flush=True)


def stage(root, plan):
    out = root/'output'
    key = identity(root, plan)
    require(not out.is_symlink(), '输出目录不能是链接')
    if not out.exists():
        out.mkdir(exist_ok=True)
        record(out/'source.json', key)
    require(D['read'](out/'source.json') == key, '创作记录已改变，不能混用两次的帧')
    return out


def request(root, plan, args):
    out = root/'output'
    if not out.exists() and args.step.lower() == 'status':
        print(F['hint'](root))
        return
    out = stage(root, plan)
    done = out/'done.json'
    launched = False
    if args.step.lower() == 'render' and not done.exists():
        with lock(out/'worker.lock') as obtained, child_lock(out, obtained) as idle:
            if obtained and idle and not done.exists():
                command = [sys.executable, str(Path(__file__).resolve()), str(root), *tools(args)]
                flags = ({'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS}
                         if os.name == 'nt' else {'start_new_session': True})
                with tempfile.NamedTemporaryFile(dir=str(out), prefix='render-', suffix='.log',
                                                 delete=False) as log:
                    # Worker acquires its own lock below after the launcher's lock is released.
                    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                            stderr=subprocess.STDOUT, **flags)
                    launched = True
                    print(f'已启动后台制作 {proc.pid}，日志 {Path(log.name).name}', flush=True)
    deadline = time.monotonic() + min(max(args.wait, 0), 180)
    if launched:
        time.sleep(0.35)
    while not done.is_file():
        with lock(out/'worker.lock') as free, child_lock(out, free) as idle:
            if free and idle:
                if done.is_file():
                    break
                if launched and proc.poll() is None:
                    pass
                else:
                    logs = sorted(out.glob('render-*.log'), key=lambda p: p.stat().st_mtime_ns)
                    last = ''
                    if logs and not logs[-1].is_symlink():
                        with logs[-1].open('rb') as f:
                            f.seek(max(0, f.seek(0, 2)-320))
                            last = f.read().decode(errors='replace').strip()
                    raise RuntimeError('制作未完成。检查最后日志，修复后用同目录 render 接续。'+last)
        if time.monotonic() >= deadline:
            print(f"制作中 {sum(1 for _ in (out/'frames').glob('f*.png'))}/{plan['frames']}，用 status --wait 90 等待。")
            return
        time.sleep(1)
    receipt = D['read'](done)
    require(receipt['source'] == D['read'](out/'source.json') and
            F['digest'](out/'film.mp4') == receipt['movie'] and
            F['digest'](out/'film.blend') == receipt['blend'], '交付文件缺失或已改变，保留现场')
    print(f"完成《{plan['title']}》{len(plan['shots'])} 镜 {plan['frames']} 帧。{out}/film.mp4、film.blend、frames/index.html。请查看 overview.png，每行一镜。")
    outside = receipt.get('outside', [])
    if outside:
        print(f'有 {len(outside)} 帧焦点转轴在画外。先复看 {outside[:5]}，详情见 frames/framing.json。')


if __name__ == '__main__':
    job_dir = Path(sys.argv[1])
    # Another watcher may hold a momentary read lock. Only one worker renders.
    for retry in range(10):
        with lock(job_dir/'output/worker.lock') as available:
            if available:
                if not (job_dir/'output/done.json').exists():
                    produce(job_dir, *sys.argv[2:])
                break
        time.sleep(0.1)
