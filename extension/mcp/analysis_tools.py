"""Numerical checks on evaluated world geometry and registered alpha masks."""
from pathlib import Path
import sys

import numpy as np

from paths import SCRIPTS, TOOLS

sys.path[:0] = [str(SCRIPTS), str(TOOLS)]
import check_assembly
import fit_masks


def geometry(parts, tolerance=None):
    for name, (vertices, faces) in parts.items():
        if not np.isfinite(vertices).all():
            raise ValueError(f'Non-finite coordinate in {name}')
    if tolerance is not None:
        return check_assembly.inspect(parts, tolerance)
    import trimesh
    records = {}
    for name, (vertices, faces) in parts.items():
        mesh = trimesh.Trimesh(vertices, faces, process=False)
        lo, hi = vertices.min(axis=0), vertices.max(axis=0)
        degenerate = int(np.count_nonzero(mesh.area_faces <= np.max(hi-lo)**2 * 1e-12))
        records[name] = dict(bounds=[lo.tolist(), hi.tolist()], size=(hi-lo).tolist(),
                             vertices=len(vertices), triangles=len(faces), degenerate=degenerate,
                             watertight=bool(mesh.is_watertight),
                             winding_consistent=bool(mesh.is_winding_consistent),
                             signed_volume=float(mesh.volume) if mesh.is_watertight and
                             mesh.is_winding_consistent else None)
    bounds = np.asarray([r['bounds'] for r in records.values()])
    lo, hi = bounds[:, 0].min(axis=0), bounds[:, 1].max(axis=0)
    return dict(bounds=[lo.tolist(), hi.tolist()], size=(hi-lo).tolist(), parts=records,
                review=[k for k, v in records.items() if v['degenerate'] or not v['watertight']
                        or not v['winding_consistent'] or v['signed_volume'] <= 0])


def compare(reference: Path, candidate: Path, destination: Path):
    import cv2
    from PIL import Image
    for path in (reference, candidate):
        with Image.open(path, formats=['PNG']) as im:
            if im.width * im.height > 16000000:
                raise ValueError('PNG exceeds 16 megapixels')
    a, b = fit_masks.mask(reference), fit_masks.mask(candidate)
    report = fit_masks.compare(a, b)
    ref, actual = np.asarray(a), np.asarray(b)

    def edge(mask):
        return cv2.subtract(mask, cv2.erode(mask, np.ones((3, 3), np.uint8),
                                            borderType=cv2.BORDER_CONSTANT, borderValue=0))

    def distances(source, target):
        field = cv2.distanceTransform(cv2.bitwise_not(target), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        return field[source > 0]

    left, right = edge(ref), edge(actual)
    errors = np.concatenate([distances(left, right), distances(right, left)])
    report.update(edge_mean_px=float(errors.mean()), edge_p95_px=float(np.percentile(errors, 95)))
    overlay = np.full((*ref.shape, 3), (30, 34, 42), dtype=np.uint8)
    overlay[(ref > 0) & (actual > 0)] = (205, 211, 217)
    overlay[ref > actual] = (255, 112, 77)
    overlay[actual > ref] = (51, 201, 228)
    Image.fromarray(overlay).save(destination)
    report['legend'] = 'orange: missing, cyan: excess, grey: overlap'
    return report
