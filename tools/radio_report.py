"""Build an offline comparison and editable sample pack from two reviewed trials."""
import argparse
from base64 import b64encode
import hashlib
import json
from pathlib import Path
import zipfile


def load_sample(folder, label, archive, name, replayed=False):
    review = folder/('replayed-review' if replayed else 'review')
    filename = 'replayed.blend' if replayed else 'result.blend'
    metrics = (review/'metrics.json').read_bytes()
    m = json.loads(metrics)
    blend = (folder/filename).read_bytes()
    if hashlib.sha256(blend).hexdigest() != m['sha256']:
        raise ValueError('The reviewed file has changed')
    archive.writestr(name+'/'+filename, blend)
    archive.writestr(name+'/metrics.json', metrics)
    images = {}
    for angle in ('front', 'hero', 'back', 'side', 'silhouette'):
        png = (review/(angle+'.png')).read_bytes()
        images[angle] = 'data:image/png;base64,' + b64encode(png).decode()
        archive.writestr(name+'/'+angle+'.png', png)
    q = m['qa']
    stats = {
        '可见网格对象': m['mesh_count'],
        '另列非网格对象': len(m['excluded_from_mesh_audit']),
        '三角面': format(sum(v['tris'] for v in q['objects'].values()), ','),
        '退化面': sum(v['degenerate_faces'] for v in q['objects'].values()),
        '非流形边': sum(v['nonmanifold_edges'] for v in q['objects'].values()),
        '共面冲突对象对': len(q['zfighting']),
        '网格检查': '通过' if q['pass'] else '未通过',
    }
    return dict(label=label, images=images, stats=stats)


def main():
    parser = argparse.ArgumentParser()
    for arg in ('official', 'pro', 'record', 'out'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    notes = json.loads((args.record/'observations.json').read_text())
    prompt = (args.record/'plugin-prompt.txt').read_text()
    with zipfile.ZipFile(args.out/'radio-models.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        items = [load_sample(args.official, 'A　官方 Blender', archive, 'A-Official'),
                 load_sample(args.pro, 'B　官方 + Pro', archive, 'B-Pro')]
        for name in ['plugin-prompt.txt', 'skill-v2.md', 'events.json', 'observations.json']:
            archive.write(args.record/name, name)
    rows = [[key] + [i['stats'][key] for i in items] for key in items[0]['stats']]
    payload = dict(prompt=prompt, items=items, rows=rows, **notes)
    template = Path(__file__).with_name('compare.html').read_text()
    data = json.dumps(payload, ensure_ascii=False).replace('<', r'\u003c')
    (args.out/'radio.html').write_text(template.replace('__PAYLOAD__', data))


if __name__ == '__main__':
    main()
