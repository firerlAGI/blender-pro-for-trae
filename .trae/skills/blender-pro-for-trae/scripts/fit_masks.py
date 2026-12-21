"""Compare already registered alpha masks. Adapted from RobLe3, MIT (licenses/RobLe3.txt)."""
from argparse import ArgumentParser
from PIL import Image, ImageChops
import json


def mask(path):
    with Image.open(path) as im:
        if "A" not in im.getbands():
            raise ValueError(f"{path}: expected an alpha channel")
        m = im.getchannel("A").point(lambda x: 255 if x > 8 else 0)
    if m.getextrema() != (0, 255):
        raise ValueError(f"{path}: need both foreground and transparent background")
    return m


def center(m):
    x0, y0, x1, y1 = m.getbbox()
    sx = sy = total = 0
    for y in range(y0, y1):
        row = m.crop((x0, y, x1, y+1)).tobytes()
        n = row.count(255)
        total += n
        sy += y * n
        sx += x0*n + sum(x for x, v in enumerate(row) if v)
    return sx/total, sy/total


def compare(a, b):
    if a.size != b.size:
        raise ValueError("Different image sizes. Register views before comparing.")
    left, top, right, bottom = a.getbbox()
    dx, dy = (v-u for u, v in zip(center(a), center(b)))
    inter = ImageChops.darker(a, b).histogram()[255]
    union = ImageChops.lighter(a, b).histogram()[255]
    return dict(iou=inter/union, reference_box=a.getbbox(), render_box=b.getbbox(),
                drift_pixels=[dx, dy], drift_relative=[dx/(right-left), dy/(bottom-top)])


def local_edges(a, b, tolerance):
    """Compare aligned outer edges, including narrow details lost in global IoU."""
    if a.size != b.size:
        raise ValueError('Align the two masks first')
    worst = []
    for axis, ref, actual in [('row', a, b), ('column', a.transpose(Image.Transpose.TRANSPOSE),
                                               b.transpose(Image.Transpose.TRANSPOSE))]:
        def edges(image):
            return [image.crop((0,i,image.width,i+1)).getbbox() for i in range(image.height)]
        left, right = edges(ref), edges(actual)
        radius = min(int(tolerance), ref.height)
        def nearby(box, other, i):
            if not box:
                return True
            for j in range(max(0,i-radius), min(ref.height,i+radius+1)):
                alt = other[j]
                if alt and max(abs(box[k]-alt[k]) for k in (0,2)) <= tolerance:
                    return True
            return False
        rows = []
        for i,(x,y) in enumerate(zip(left,right)):
            if x == y or (nearby(x,right,i) and nearby(y,left,i)):
                continue
            if not x or not y:
                rows.append(dict(line=i, error_px=None, issue='missing' if x else 'extra'))
            else:
                shift = [x[j]-y[j] for j in (0,2)]
                error = max(map(abs,shift))
                if error > tolerance:
                    rows.append(dict(line=i, error_px=error, correction_px=shift))
        if rows:
            worst.append(dict(axis=axis, count=len(rows),
                              worst=max(rows, key=lambda r: r['error_px'] or ref.width)))
    return worst


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("render")
    args = p.parse_args()
    print(json.dumps(compare(mask(args.reference), mask(args.render)), indent=2))
