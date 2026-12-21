"""End-to-end stdio tests, including real Blender renders and two recorded radio assets."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]


async def exercise(config, project):
    async with stdio_client(config) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = {item.name for item in (await client.list_tools()).tools}
        assert tools == {'create_parts', 'inspect_model', 'inspect_character', 'check_assembly', 'compare_reference',
                         'render_multiview', 'verify_facts', 'read_live_frame'}, tools

        async def call(name, *, error=False, image=False, **args):
            response = await client.call_tool(name, args)
            text = response.content[0].text
            print(name, 'expected error' if error else 'OK', text[:130], flush=True)
            assert bool(response.isError) == error, text
            if error:
                return
            if image:
                assert response.content[1].type == 'image'
            return json.loads(text)

        await call('read_live_frame', frame='other.png', error=True)
        frame = 'blender-pro-output/live-test/view.png'
        path = project / frame
        path.parent.mkdir(parents=True)
        import time
        path.with_name('frame.json').write_text(json.dumps(dict(frame=frame, shading='RENDERED', taken=time.time())))
        img = Image.new('RGB', (32,32))
        img.save(path)
        await call('read_live_frame', frame=frame, error=True)
        img.paste('white', (0,0,16,16))
        img.save(path)
        img.save(project / 'other.png')
        await call('read_live_frame', frame='other.png', error=True)
        await call('read_live_frame', frame=frame, image=True)
        part = dict(name='机身', size_mm=[80, 20, 40], center_mm=[0, 0, 20], radius_mm=3)
        await call('create_parts', parts=[dict(part, radius_mm=10)], error=True)
        await call('create_parts', parts=[part, part], error=True)
        await call('inspect_model', model='../radio.blend', error=True)
        await call('inspect_model', model='escape.blend', error=True)
        await call('inspect_model', model='radio.blend', objects=['missing'], error=True)
        model = (await call('create_parts', parts=[part, dict(name='top', size_mm=[10, 10, 5],
                                                             center_mm=[0, 0, 43.5])]))['model']
        plan = dict(objects=['机身'], facing='-Y', checks=[
            dict(name='pinch', metric='width', at=[.2,.5,.8], max=-.03, source='test front'),
            dict(name='flat', metric='forward', at=[.2,.5,.8], min=-.01, max=.01, source='test side')])
        (project / 'shape.json').write_text(json.dumps(plan))
        first = await call('inspect_character', model=model, profile='shape.json')
        assert first['decision']=='rework' and first['failed']==['pinch','detached/top']
        again = await call('inspect_character', model=model, profile='shape.json', previous=first['report'])
        assert again['checks']['pinch']['unchanged']
        assert first['contacts']['detached']==['top']
        assert first['baseline']==again['baseline']
        plan['checks'][0]['max']=.05
        (project / 'other-shape.json').write_text(json.dumps(plan))
        await call('inspect_character', model=model, profile='other-shape.json', error=True)
        await call('inspect_character', model=model, profile='../shape.json', error=True)
        report = await call('inspect_model', model=model)
        assert report['size'] == [80, 20, 46] and report['review_count'] == 0, report
        assert abs(report['units']['meters_per_unit'] - .001) < 1e-9
        one = await call('inspect_model', model=model, objects=['机身'])
        assert one['size'] == [80, 20, 40]
        gap = await call('check_assembly', model=model)
        assert gap['group_sizes'] == [1, 1] and gap['gaps_to_largest'][0]['gap'] == 1
        loose = await call('check_assembly', model=model, tolerance=.02)
        assert loose['group_sizes'] == [2]
        radio = await call('check_assembly', model='radio.blend')
        fixed = await call('check_assembly', model='fixed.blend')
        assert radio['group_sizes'] == [27, 5] and fixed['group_sizes'] == [32]
        check = await call('verify_facts', profile='profile.json', observations='measurements.json')
        assert check['counts'] == {'符合': 10, '偏差': 0, '未核': 0}
        audit = await call('render_multiview', model=model, audit_only=True)
        assert audit['images'] == []
        review = await call('render_multiview', model='radio.blend', image=True)
        assert len(review['images']) == 5
        front = next(p for p in review['images'] if p.endswith('/front.png'))
        with Image.open(project / front) as im:
            ImageChops.offset(im, 6, 0).save(project / 'shift.png')
        await call('compare_reference', reference=front, render='shift.png', registered=False, error=True)
        fit = await call('compare_reference', reference=front, render='shift.png', registered=True, image=True)
        assert 0 < fit['iou'] < 1 and fit['drift_pixels'] == [6, 0] and fit['edge_p95_px'] > 0
        assert (project / fit['difference']).is_file()
        print('PASS', radio['group_sizes'], fixed['group_sizes'], fit['drift_pixels'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--blender', default='blender')
    parser.add_argument('--extension', type=Path, default=ROOT / 'extension')
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp).resolve() / 'MCP 中文'
        project.mkdir()
        for src, dest in [('dist/radio-03/enhanced.blend', 'radio.blend'),
                          ('dist/open-check/V3B3-fit.blend', 'fixed.blend'),
                          ('.trae/skills/blender-pro-for-trae/references/canton-tower.json', 'profile.json'),
                          ('benchmarks/tower-04/B-measured.json', 'measurements.json')]:
            shutil.copyfile(ROOT / src, project / dest)
        before = hashlib.sha256((project / 'radio.blend').read_bytes()).digest()
        outside = project.parent / 'radio.blend'
        shutil.copyfile(project / 'radio.blend', outside)
        (project / 'escape.blend').symlink_to(outside)
        if args.config:
            settings = json.loads(args.config.read_text())['mcpServers']['blender-pro']
            argv = settings['args']
            argv[argv.index('--root')+1] = str(project)
            config = StdioServerParameters(**settings)
        else:
            config = StdioServerParameters(command=sys.executable, args=[
                '-I', str(args.extension.resolve() / 'mcp/server.py'), '--root', str(project),
                '--blender', args.blender])
        asyncio.run(exercise(config, project))
        assert before == hashlib.sha256((project / 'radio.blend').read_bytes()).digest()


if __name__ == '__main__':
    main()
