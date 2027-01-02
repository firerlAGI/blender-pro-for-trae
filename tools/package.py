"""Build the IDE extension and an independent Agent-format archive from one skill."""
import base64, gzip, json, os, re, shutil, tempfile, subprocess, zipfile, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
skill = root/'.trae/skills/blender-pro-for-trae'
out = root/'dist'
out.mkdir(exist_ok=True)
vsce = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else 'vsce'
ignore = shutil.ignore_patterns('agents', '__pycache__', '*.pyc', '.venv', '.DS_Store',
                                '.env', '.env.*', 'node_modules', '.git')
with tempfile.TemporaryDirectory() as tmp:
    build = Path(tmp)/'build'
    shutil.copytree(root/'extension',build, ignore=ignore)
    shutil.copyfile(root/'LICENSE', build/'LICENSE')
    shutil.copyfile(root/'tools/check_assembly.py',build/'mcp/check_assembly.py')
    pkg = json.loads((build/'package.json').read_text())
    version = pkg['version']
    base = pkg['name']+'-'+version
    bundled = build/'skills'/skill.name
    shutil.copytree(skill, bundled, ignore=ignore)
    # Project activation copies just the skill, so it needs its own license.
    shutil.copyfile(root/'LICENSE', bundled/'LICENSE')
    # The hot-update payload carries regular files only, with no archive link semantics.
    release = os.environ.get('BLENDER_PRO_SKILLS_VERSION', version)
    if not re.fullmatch(r'(0|[1-9][0-9]{0,7})(\.(0|[1-9][0-9]{0,7})){2}', release):
        raise ValueError('Expected X.Y.Z for the skill version')
    payload = dict(name=pkg['name'], api=1, version=release, files=[
        [f.relative_to(bundled).as_posix(), base64.b64encode(f.read_bytes()).decode('ascii')]
        for f in sorted(bundled.rglob('*')) if f.is_file()])
    compressed = gzip.compress(json.dumps(payload, separators=(',', ':')).encode(), mtime=0)
    (out/f'blender-pro-skills-api1-{release}.json.gz').write_bytes(compressed)
    if 'BLENDER_PRO_SKILLS_VERSION' in os.environ:
        sys.exit(0)
    subprocess.run([vsce, 'package', '--no-dependencies', '--allow-missing-repository',
                    '-o',str(out/(base+'.vsix'))],check=True,cwd=build)
    shutil.copyfile(skill/'scripts/blender_pro_live.py',out/'blender_pro_live.py')
    with zipfile.ZipFile(out/('blender-pro-live-'+version+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'blender_pro_live.py','blender_pro_live.py')
        z.write(root/'LICENSE','LICENSE')
    # Agent-format companion uses the already installed Blender provider, no duplicate TCP bridge.
    meta = dict(name=pkg['name'],version=version,description=pkg['description'],
                author={'name':'firerlAGI'},skills='./skills/',
                interface=dict(displayName=pkg['displayName'],shortDescription='Blender 人物建模、影视编导与美术验收',
                               longDescription='支持本地生成可编辑人物，内置 20 套造型。配合 TRAE 官方 Blender 插件使用。提供一键成片、断点续渲、多套故事构思、自主选稿、分镜、三维预演、审片改稿、美术设计、产品和角色造型、实物事实核查、参考校准、材质灯光、动作与多视图评审。',
                               developerName='firerlAGI', category='Design Tools',
                               defaultPrompt=['使用 /blender-pro-for-trae 检查白模的轮廓与装配关系。']))
    with zipfile.ZipFile(out/(base+'-agent.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        z.write(root/'LICENSE','LICENSE')
        z.writestr('.trae-plugin/plugin.json',json.dumps(meta,ensure_ascii=False,indent=2))
        for f in sorted((build/'skills').rglob('*')):
            if f.is_file() and f.name != 'canton-tower.json':
                z.write(f,f.relative_to(build))
