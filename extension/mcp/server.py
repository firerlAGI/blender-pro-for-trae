"""Project-local stdio tools for saved Blender assets. Launch with Python -I."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Annotated

from mcp.server.fastmcp import FastMCP, Image
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import HERE, SCRIPTS
import analysis_tools
import check_facts
import character_guard

mcp = FastMCP('blender-pro', log_level='WARNING')
Length = Annotated[FiniteFloat, Field(ge=0.001, le=1e6)]
Offset = Annotated[FiniteFloat, Field(ge=-1e6, le=1e6)]
Names = Annotated[list[str], Field(min_length=1, max_length=2048)]


class Box(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=63)
    size_mm: tuple[Length, Length, Length]
    center_mm: tuple[Offset, Offset, Offset]
    radius_mm: FiniteFloat = Field(default=0, ge=0)
    segments: int = Field(default=4, ge=1, le=16)


def source(name, suffix):
    path = Path(name)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Use a project-relative path')
    file = (ROOT / path).resolve(strict=True)
    if not file.is_relative_to(ROOT) or file.suffix.lower() != suffix or not file.is_file():
        raise ValueError(f'Expected a {suffix} file inside the project')
    return file


def output(prefix):
    folder = ROOT / 'blender-pro-output'
    folder.mkdir(exist_ok=True)
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError('Output must be a regular project directory')
    return Path(tempfile.mkdtemp(prefix=prefix + '-', dir=folder))


def relative(file):
    return file.relative_to(ROOT).as_posix()


def read(file):
    return json.loads(file.read_text(encoding='utf-8'))


def save(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
    return relative(file)


def run_blender(script, arg, model=None, *, audit_only=False):
    command = [BLENDER, '-b', '--factory-startup', '--disable-autoexec']
    if model:
        command.append(str(model))
    command += ['--python-exit-code', '1', '-P', str(script), '--', str(arg)]
    if audit_only:
        command.append('--audit-only')
    # Keep stdout exclusively for MCP framing, never pass a model's text to a shell.
    with tempfile.TemporaryFile() as log:
        result = subprocess.run(command, cwd=HERE, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, timeout=180)
        if result.returncode:
            log.seek(max(0, log.tell()-1400))
            raise RuntimeError('Blender failed: ' + log.read().decode('utf-8', 'replace'))


def worker(folder, job, model=None):
    path = folder / 'job.json'
    path.write_text(json.dumps(job, allow_nan=False), encoding='utf-8')
    run_blender(HERE / 'worker.py', path, model)


def analyze(model, objects, tolerance=None):
    import numpy as np
    path = source(model, '.blend')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        worker(folder, dict(action='measure', objects=objects,
                            max_parts=256 if tolerance is not None else 2048), path)
        with np.load(folder / 'mesh.npz', allow_pickle=False) as data:
            meshes = {name: (data[f'v{i}'], data[f't{i}']) for i, name in enumerate(data['names'].tolist())}
        report = analysis_tools.geometry(meshes, tolerance)
        report['units'] = read(folder / 'units.json')
        report['model'] = relative(path)
        report['objects'] = len(meshes)
        return report


@mcp.tool()
def create_parts(parts: Annotated[list[Box], Field(min_length=1, max_length=64)]) -> dict:
    """Create a new editable .blend of independently named BMesh boxes with optional round edges.
    Use XYZ millimetres, Z up. Radius must be below half the shortest edge. Never edits an input."""
    names = set()
    for part in parts:
        if not part.name.strip() or len(part.name.encode()) > 63 or not part.name.isprintable():
            raise ValueError('Use printable names up to 63 UTF-8 bytes')
        if part.name in names or part.radius_mm * 2 >= min(part.size_mm):
            raise ValueError('Duplicate name or bevel too large')
        names.add(part.name)
    dest = output('parts')
    worker(dest, dict(action='build', parts=[p.model_dump() for p in parts]))
    file = dest / 'model.blend'
    if not file.is_file():
        raise RuntimeError('Missing Blender output')
    return dict(model=relative(file), recipe=relative(dest / 'job.json'), objects=len(parts))


@mcp.tool()
def inspect_model(model: str, objects: Names | None = None) -> dict:
    """Measure visible evaluated triangles in a project-relative .blend. Report XYZ bounds,
    watertightness, winding and degenerate triangles. Units are Blender units. Open shells may be intentional."""
    report = analyze(model, objects)
    path = save(output('geometry') / 'geometry.json', report)
    rows = report.pop('parts')
    report['review_count'] = len(report['review'])
    report['review'] = report['review'][:32]
    return dict(report, report=path, parts=dict(list(rows.items())[:24]))


@mcp.tool()
def check_assembly(model: str, objects: Names | None = None,
                   tolerance: Annotated[FiniteFloat, Field(ge=0, lt=1)] = 0.0005) -> dict:
    """Check FCL surface distances for 2–256 visible objects in a project-relative .blend.
    Tolerance is a fraction of longest dimension. Groups indicate possible gaps, not intended joints.
    Surface intersections count as zero distance. Does not test penetration depth."""
    report = analyze(model, objects, tolerance)
    path = save(output('assembly') / 'assembly.json', report)
    report.pop('nearest')
    return dict(report, report=path, group_sizes=list(map(len, report['groups'])))


@mcp.tool()
def inspect_character(model: str, profile: str, previous: str | None = None) -> dict:
    """Check the saved silhouette and connected mesh islands against the first profile for this model path.
    Provide project-relative character.md plan JSON and optionally a prior report JSON.
    A review decision still requires visual inspection. Does not save or edit the scene."""
    plan = read(source(profile, '.json'))
    character_guard.validate(plan)
    prior = read(source(previous, '.json')) if previous else None
    model_path = source(model, '.blend')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        worker(folder, dict(action='character', plan=plan, previous=prior), model_path)
        result = read(folder / 'character.json')
    # Legacy files have no embedded baseline. Preserve the first audit in the
    # project's output folder across restarts, even without a previous report.
    dest = output('character')
    key = hashlib.sha256(relative(model_path).encode()).hexdigest()
    baseline = dest.parent / ('character-plan-' + key + '.json')
    try:
        with baseline.open('x', encoding='utf-8') as handle:
            json.dump(plan, handle, ensure_ascii=False, sort_keys=True, allow_nan=False)
    except FileExistsError:
        if baseline.is_symlink() or not baseline.is_file() or read(baseline) != plan:
            raise ValueError('Character baseline changed. Restore the original profile for this model.')
    path = save(dest / 'character.json', result)
    return dict(result, report=path, baseline=relative(baseline))


@mcp.tool()
def verify_facts(profile: str, observations: str) -> dict:
    """Compare a project-relative check_facts JSON profile and measured observations JSON.
    Requires matching subject, unit and evidence. Does not make measurements or look up sources."""
    return check_facts.compare(read(source(profile, '.json')), read(source(observations, '.json')))


def preview(path):
    from PIL import Image as PILImage
    from io import BytesIO
    with PILImage.open(path) as im:
        im.thumbnail((640, 480))
        buf = BytesIO()
        im.save(buf, format='PNG')
        return Image(data=buf.getvalue(), format='png')


@mcp.tool(structured_output=False)
def compare_reference(reference: str, render: str, registered: bool):
    """Compare two registered, equal-size RGBA PNG masks relative to the project. Set registered
    true only for aligned cameras. Return IoU, edge drift and an orange/cyan difference image."""
    if not registered:
        raise ValueError('Align the views before comparison')
    a, b = source(reference, '.png'), source(render, '.png')
    dest = output('comparison')
    image = dest / 'difference.png'
    result = analysis_tools.compare(a, b, image)
    result.update(reference=relative(a), render=relative(b), difference=relative(image))
    save(dest / 'comparison.json', result)
    return [json.dumps(result, ensure_ascii=False), preview(image)]


@mcp.tool(structured_output=False)
def read_live_frame(frame: str):
    """Read a single explicitly requested Blender Pro Live SNAPSHOT from this project.
    Pass the exact returned frame path. The image may include viewport controls or unfinished samples."""
    from PIL import Image as PILImage
    path = source(frame, '.png')
    if (path.parent.parent != ROOT / 'blender-pro-output' or path.name != 'view.png'
            or not path.parent.name.startswith('live-')):
        raise ValueError('Expected a Live snapshot under blender-pro-output/live-*/view.png')
    meta = read(source(relative(path.with_name('frame.json')), '.json'))
    if meta.get('frame') != relative(path) or meta.get('shading') not in ('MATERIAL', 'RENDERED'):
        raise ValueError('Snapshot metadata mismatch')
    with PILImage.open(path, formats=['PNG']) as im:
        if im.width*im.height > 16000000:
            raise ValueError('Snapshot exceeds 16 megapixels')
        im.thumbnail((960, 720))
        if max(high-low for low,high in im.convert('RGB').getextrema()) < 8:
            raise ValueError('Blank view. Bring Blender forward and recapture after redraw.')
    meta['age_seconds'] = round(time.time()-meta['taken'], 2)
    return [json.dumps(meta, ensure_ascii=False), preview(path)]


@mcp.tool(structured_output=False)
def render_multiview(model: str, audit_only: bool = False):
    """Audit one static .blend asset relative to the project. Unless audit_only, render five
    neutral Cycles views and return the hero preview. Never writes to the source scene."""
    scene = source(model, '.blend')
    folder = output('review') / 'views'
    # review.py creates its own directory and refuses to reuse an existing one.
    run_blender(SCRIPTS / 'review.py', folder, scene, audit_only=audit_only)
    metrics = read(folder / 'metrics.json')
    qa = metrics['qa']
    result = dict(model=relative(scene), metrics=relative(folder / 'metrics.json'),
                  mesh_qa_pass=qa.get('pass', False), skipped=qa.get('skipped', []),
                  errors=qa.get('errors', [])[:15], warnings=qa.get('warnings', [])[:15],
                  excluded=metrics['excluded_from_mesh_audit'][:25],
                  images=[relative(p) for p in sorted(folder.glob('*.png'))])
    return [json.dumps(result, ensure_ascii=False)] + ([] if audit_only else [preview(folder / 'hero.png')])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    ROOT = args.root.resolve(strict=True)
    BLENDER = shutil.which(args.blender)
    if not ROOT.is_dir() or not BLENDER:
        parser.error('Specify an existing project directory and Blender executable')
    BLENDER = str(Path(BLENDER).absolute())
    mcp.run(transport='stdio')
