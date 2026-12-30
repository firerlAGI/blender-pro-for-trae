"""Film planning and isolated Blender previs. The plan is data, never Python.
Run with plain Python for plan validation and cues, or runpy in Blender for staging.
Frame numbers are absolute, one-based and inclusive. Z up, angles in degrees.
"""
import argparse
import json
import math
import re
import unicodedata
from copy import deepcopy
from itertools import combinations
from pathlib import Path

FORMAT = "blender-pro-director-1"
STORY_FORMAT = "blender-pro-stories-1"
DIRECTED_FORMAT = "blender-pro-director-2"
BEATS = ("setup", "turn", "payoff")
CRITERIA = ("fit", "cause", "memory", "feasibility")
TEXT = ("beat", "evidence", "entry", "action", "exit", "cut", "sound", "review")
ZERO = [0, 0, 0]


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _object(items):
    result = {}
    for key, value in items:
        _require(key not in result, f"Duplicate field: {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_object)


def _fields(obj, required, optional, where):
    _require(isinstance(obj, dict), f"{where}: object required")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    _require(not missing and not extra, f"{where}: missing {sorted(missing)}, unknown {sorted(extra)}")


def _id(key):
    _require(isinstance(key, str) and re.fullmatch(r"[\w-]+", key) and
             len(key.encode()) <= 42, f"Invalid ID: {key!r}")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _int(n, low, high):
    return type(n) is int and low <= n <= high


def _number(n):
    return type(n) in (int, float) and -1e7 < n < 1e7


def _vector(v, label, positive=False):
    _require(isinstance(v, list) and len(v) == 3 and
             all(_number(n) and (not positive or n > 0) for n in v), f"{label}: invalid XYZ")


def _names(values, label):
    _require(isinstance(values, list) and values and all(map(_text, values))
             and len(values) == len(set(values)), f"{label}: expected unique names")


def _plain(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def _similar(a, b):
    """Catch cosmetic edits. The director must still check meaning by swapping turns."""
    if a == b:
        return True
    if min(len(a), len(b)) < 6:
        return False
    left, right = (set(zip(s, s[1:])) for s in (a, b))
    return 2 * len(left & right) >= 0.8 * (len(left) + len(right))


def check_options(stories):
    """Check the pitches first, without any shot list, ballot or preselected winner."""
    _fields(stories, ["format", "intent", "constraints", "fps", "frames", "options"],
            ["count", "contrasts", "ranking"], "stories")
    _require(stories["format"] == STORY_FORMAT, "Story format")
    _require(_text(stories["intent"]) and _text(stories["constraints"]), "Missing brief")
    _require(_int(stories["fps"], 1, 240) and _int(stories["frames"], 1, 1048574), "Invalid clock")
    options = stories["options"]
    count = stories.get("count", 3)
    _require(_int(count, 2, 999) and isinstance(options, list) and len(options) == count,
             f"Expected {count} distinct story options")
    fields = ("title", "engine", *BEATS, "risk")
    normalized = {}
    for option in options:
        _fields(option, ("id", *fields), [], "story option")
        key = option["id"]
        _id(key)
        _require(key not in normalized, f"Duplicate story ID: {key}")
        _require(all(_text(option[k]) and _plain(option[k]) for k in fields), f"{key}: empty pitch")
        normalized[key] = {k: _plain(option[k]) for k in fields}
    pairs = list(combinations(normalized, 2))
    for a, b in pairs:
        left, right = normalized[a], normalized[b]
        for field in ("title", "engine"):
            _require(left[field] != right[field], f"{a}/{b}: same {field}, rethink the conflict")
        _require(not _similar(left["turn"], right["turn"]),
                 f"{a}/{b}: similar turn, replace the decisive action")
        _require(not (_similar(left["setup"], right["setup"]) and
                      _similar(left["payoff"], right["payoff"])),
                 f"{a}/{b}: same setup and payoff, rewrite a story")
    return pairs


def choose(stories):
    """Rank the model's viable pitches by equal-weight rank sum, then brief-first ties."""
    pairs = check_options(stories)
    missing = {frozenset(pair) for pair in pairs}
    contrasts = stories.get("contrasts")
    _require(isinstance(contrasts, list), "Compare each pair before choosing")
    seen = set()
    for row in contrasts:
        _fields(row, ["a", "b", "difference"], [], "contrast")
        _id(row["a"])
        _id(row["b"])
        pair = frozenset((row["a"], row["b"]))
        _require(pair in missing, "Unknown or repeated story pair")
        missing.remove(pair)
        reason = row["difference"]
        _require(_text(reason) and _plain(reason) and _plain(reason) not in seen,
                 "Give each pair its own concrete difference")
        seen.add(_plain(reason))
    _require(not missing, "Missing story contrasts: " +
             ", ".join(f"{a}/{b}" for a, b in pairs if frozenset((a, b)) in missing))
    ranking = stories.get("ranking")
    _fields(ranking, CRITERIA, [], "ranking")
    positions = {option["id"]: [] for option in stories["options"]}
    for criterion in CRITERIA:
        row = ranking[criterion]
        _fields(row, ["order", "why"], [], criterion)
        _names(row["order"], criterion)
        _require(set(row["order"]) == positions.keys(), f"{criterion}: rank every story once")
        _require(_text(row["why"]) and _plain(row["why"]), f"{criterion}: missing evidence")
        for rank, key in enumerate(row["order"], 1):
            positions[key].append(rank)
    totals = {key: sum(ranks) for key, ranks in positions.items()}
    order = sorted(positions, key=lambda key: (totals[key], positions[key]))
    return {"selected": order[0], "order": order, "rank_sums": totals}


def ballot(candidates):
    """Build a blank comparison sheet, with no default vote or storyboard."""
    _require(isinstance(candidates, dict) and not {"contrasts", "ranking"}.intersection(candidates),
             "Start with unranked candidates")
    pairs = check_options(candidates)
    return dict(contrasts=[dict(a=a, b=b, difference="") for a, b in pairs],
                ranking={k: dict(order=[], why="") for k in CRITERIA})


def assess(candidates, votes):
    """Resume from the original pitches. A ballot cannot replace the options or brief."""
    _fields(votes, ("contrasts", "ranking"), [], "ballot")
    _require(isinstance(candidates, dict) and not {"contrasts", "ranking"}.intersection(candidates),
             "Start with unranked candidates")
    stories = {**candidates, **votes}
    choose(stories)
    return stories


def new_plan(stories):
    """Produce only the story header. Block the first storyboard until selection succeeds."""
    key = choose(stories)["selected"]
    winner = next(o for o in stories["options"] if o["id"] == key)
    return dict(format=DIRECTED_FORMAT, revision=1, stories=deepcopy(stories), selected=key,
                fps=stories["fps"], frames=stories["frames"], intent=stories["intent"],
                title=winner["title"], story=" → ".join(winner[k] for k in BEATS))


def storyboard(stories, staging):
    """Attach only shot data to an evaluated story without rewriting its header."""
    plan = new_plan(stories)
    _fields(staging, ["actors", "shots", "priority", "beats"], ["size"], "staging")
    plan.update(staging)
    return validate(plan)


def _actor(key, actor):
    _id(key)
    if isinstance(actor, dict) and actor.get("shape") == "asset":
        _fields(actor, ["shape", "meshes", "pivot"], ["at", "rotation"], key)
        _names(actor["meshes"], key)
        _vector(actor["pivot"], key)
    else:
        _fields(actor, ["shape", "size"], ["color", "glow", "at", "rotation"], key)
        _require(actor["shape"] in ("box", "sphere", "cylinder", "cone"), f"{key}: shape")
        _vector(actor["size"], key, True)
        color = actor.get("color", "#b1bac6")
        _require(isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color), f"{key}: color")
        glow = actor.get("glow", 0)
        _require(_number(glow) and 0 <= glow <= 1000, f"{key}: glow")
    for attr in ("at", "rotation"):
        _vector(actor.get(attr, ZERO), key)


def _track(keys, shot, label, camera=False):
    start, end = shot["start"], shot["end"]
    _require(isinstance(keys, list) and keys, f"{label}: empty track")
    last = start - 1
    for key in keys:
        _require(isinstance(key, list) and len(key) in ((4,) if camera else (2, 3))
                 and _int(key[0], last+1, end), f"{label}: invalid key or frame order")
        last = key[0]
        _vector(key[1], label)
        if len(key) > 2:
            _vector(key[2], label)
        if camera:
            _require(_number(key[3]) and 1 <= key[3] <= 1000 and
                     math.dist(key[1], key[2]) > 1e-5, f"{label}: lens or aim")
    _require(keys[0][0] == start and (len(keys) == 1 or last == end),
             f"{label}: use the first frame for a hold, or span both shot boundaries")


def _cast(plan, shot):
    return shot.get("cast", list(plan["actors"]))


def validate(plan):
    """Check the complete timeline before touching Blender or the filesystem."""
    directed = isinstance(plan, dict) and plan.get("format") == DIRECTED_FORMAT
    story_fields = ["stories", "selected", "beats"] if directed else []
    _fields(plan, ["format", "revision", "title", "intent", "story", "fps", "frames",
                   "priority", "actors", "shots", *story_fields], ["size"], "director")
    _require((directed or plan["format"] == FORMAT) and _int(plan["revision"], 1, 999999),
             "Format or revision")
    if directed:
        header = new_plan(plan["stories"])
        for field in ("selected", "title", "story", "intent", "fps", "frames"):
            _require(plan[field] == header[field], f"Story selection mismatch: {field}")
    for key in ("title", "intent", "story", "priority"):
        _require(_text(plan[key]), f"Missing {key}")
    _require(_int(plan["fps"], 1, 240) and _int(plan["frames"], 1, 1048574), "Invalid clock")
    size = plan.get("size", [480, 270])
    _require(isinstance(size, list) and len(size) == 2 and
             all(_int(x, 16, 4096) for x in size), "Invalid preview size")
    actors = plan["actors"]
    _require(isinstance(actors, dict) and actors, "Actors required")
    for key, actor in actors.items():
        _actor(key, actor)
    _require(isinstance(plan["shots"], list) and plan["shots"], "Shots required")
    ids, cursor = set(), 1
    for shot in plan["shots"]:
        _fields(shot, ("id", "start", "end", "camera", "focus", *TEXT),
                ("locked", "moves", "cast", "voice", "side", "title", "sub"), f"shot at {cursor}")
        sid = shot["id"]
        _id(sid)
        _require(sid not in ids, f"Duplicate shot {sid}")
        ids.add(sid)
        _require(_int(shot["start"], cursor, cursor) and _int(shot["end"], cursor, plan["frames"]),
                 f"{sid}: expected contiguous frames starting at {cursor}")
        cursor = shot["end"] + 1
        for key in TEXT:
            _require(_text(shot[key]), f"{sid}: missing {key}")
        for key in ("title", "sub", "voice"):
            _require(isinstance(shot.get(key, ""), str), f"{sid}: invalid {key}")
        _require(type(shot.get("locked", False)) is bool, f"{sid}: locked must be boolean")
        _require(shot.get("side", "none") in ("none", "left", "right", "center"), f"{sid}: side")
        cast = _cast(plan, shot)
        _names(cast, sid)
        _require(set(cast) <= actors.keys() and shot["focus"] in cast, f"{sid}: cast or focus")
        _track(shot["camera"], shot, f"{sid}.camera", True)
        moves = shot.get("moves", {})
        _require(isinstance(moves, dict) and moves.keys() <= set(cast), f"{sid}: moves outside cast")
        for key, track in moves.items():
            _track(track, shot, f"{sid}.{key}")
    _require(cursor == plan["frames"] + 1, "Timeline does not cover the frame budget")
    _require(plan["priority"] in ids, "Unknown priority shot")
    if directed:
        beats = plan["beats"]
        _fields(beats, BEATS, [], "beats")
        starts = {s["id"]: s["start"] for s in plan["shots"]}
        _require(all(_text(v) and v in starts for v in beats.values()), "Unknown beat shot")
        sequence = [starts[beats[k]] for k in BEATS]
        _require(sequence == sorted(sequence), "Beat shots out of story order")
    return plan


def changes(plan, previous=None):
    """Compare against the last accepted plan, including dependencies of locked shots."""
    validate(plan)
    now = {s["id"]: s for s in plan["shots"]}
    if previous is None:
        _require(plan["revision"] == 1, "Pass the previous plan for revisions")
        return {"added": list(now), "changed": [], "removed": []}
    validate(previous)
    _require(plan["revision"] == previous["revision"] + 1, "Stale revision")
    if previous["format"] == DIRECTED_FORMAT:
        _require(plan.get("stories") == previous["stories"], "Story changed: start a new draft")
    old = {s["id"]: s for s in previous["shots"]}
    changed = []
    for sid, shot in old.items():
        same = sid in now and now[sid] == shot
        if same:
            cast = _cast(previous, shot)
            same = (plan["fps"] == previous["fps"] and plan.get("size") == previous.get("size")
                    and set(_cast(plan, shot)) == set(cast)
                    and all(plan["actors"].get(a) == previous["actors"][a] for a in cast))
        _require(same or not shot.get("locked"), f"{sid}: locked shot or shared actor changed")
        if not same and sid in now:
            changed.append(sid)
    return {"added": [s for s in now if s not in old], "changed": changed,
            "removed": [s for s in old if s not in now]}


def cues(plan):
    validate(plan)
    return [dict(start=s["start"], end=s["end"], shot=s["action"], side=s.get("side", "none"),
                 **{k: s.get(k, "") for k in ("title", "sub", "voice")}) for s in plan["shots"]]


def frames(plan, mode="key"):
    """Selected cuts include both boundary frames. Only motion/full imply real-time playback."""
    shots = validate(plan)["shots"]
    key = next(s for s in shots if s["id"] == plan["priority"])
    lo, hi = max(1, key["start"]-1), min(plan["frames"], key["end"]+1)
    if mode == "motion":
        # Leave half a second of context to judge the timing on each side of the cut.
        pad = max(1, round(plan["fps"]/2))
        return list(range(max(1, key["start"]-pad), min(plan["frames"], key["end"]+pad)+1))
    if mode == "full":
        return list(range(1, plan["frames"]+1))
    if mode == "key":
        return sorted({lo, key["start"], (key["start"]+key["end"])//2, key["end"], hi})
    _require(mode == "board", "Expected key, board, motion or full")
    return sorted({f for s in shots for f in (s["start"], (s["start"]+s["end"])//2, s["end"])})


def _dump(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def _export(plan, folder, delta):
    dest = Path(folder)
    dest.mkdir(parents=True, exist_ok=False)
    _dump(dest/"director.json", plan)
    if "stories" in plan:
        _dump(dest/"stories.json", plan["stories"])
        _dump(dest/"choice.json", choose(plan["stories"]))
    _dump(dest/"cues.json", cues(plan))
    _dump(dest/"changes.json", delta)
    return dest


def export(plan, folder, previous=None):
    return _export(plan, folder, changes(plan, previous))


def review(plan, notes):
    """Only a human or a model which actually saw the frames may supply observations."""
    shots = {s["id"]: s for s in validate(plan)["shots"]}
    _require(isinstance(notes, list), "Expected review notes")
    seen, revise = set(), set()
    for row in notes:
        _fields(row, ["id", "frame", "decision", "observation"], ["change"], "review")
        sid = row["id"]
        _require(_text(sid) and sid in shots and
                 _int(row["frame"], shots[sid]["start"], shots[sid]["end"]), "Review shot/frame")
        _require(row["decision"] in ("keep", "trim", "restage", "cut", "unseen"), "Unknown decision")
        if row["decision"] != "unseen":
            _require(_text(row["observation"]), f"{sid}: visual evidence required")
            seen.add(sid)
        if row["decision"] in ("trim", "restage", "cut"):
            _require(_text(row.get("change")), f"{sid}: give a concrete edit")
            revise.add(sid)
    report = {"unseen": sorted(shots.keys()-seen), "revise": sorted(revise),
              "locked_conflicts": sorted(sid for sid in revise if shots[sid].get("locked"))}
    if "beats" in plan:
        report["unseen_beats"] = [k for k in BEATS if plan["beats"][k] not in seen]
        report["revise_beats"] = [k for k in BEATS if plan["beats"][k] in revise]
    return report


# Blender is only imported by the staging and render functions.
def _look(eye, target):
    from mathutils import Vector
    return (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y")


def _studio(scene):
    import bpy
    scene.world = bpy.data.worlds.new("Previs world")
    scene.world.color = (0.045, 0.058, 0.09)
    for i, (eye, energy) in enumerate([((-3, -4, 5), 2.4), ((4, -1, 2), 1.0), ((1, 3, 3), 2.1)]):
        light = bpy.data.lights.new(f"Previs sun {i}", "SUN")
        light.energy = energy
        light.angle = 0.3
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.rotation_euler = _look(eye, ZERO).to_euler()


def _proxy(name, spec):
    import bmesh
    import bpy
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    shape = spec["shape"]
    try:
        if shape == "box":
            bmesh.ops.create_cube(bm, size=1)
        elif shape == "sphere":
            bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.5,
                                  radius2=0 if shape == "cone" else 0.5, depth=1)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    color = bytes.fromhex(spec.get("color", "#b1bac6")[1:])
    rgba = tuple((v/255)**2.2 for v in color) + (1,)
    material = bpy.data.materials.new(name)
    material.diffuse_color = rgba
    material.use_nodes = True
    inputs = material.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value = rgba
    inputs["Emission Color"].default_value = rgba
    inputs["Emission Strength"].default_value = spec.get("glow", 0)
    mesh.materials.append(material)
    if shape == "sphere":
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.scale = spec["size"]
    return obj


def _actors(scene, plan, sources):
    import bpy
    from mathutils import Matrix, Vector
    actors = {}
    for key, spec in plan["actors"].items():
        pivot = bpy.data.objects.new("DIR_"+key, None)
        pivot["director_actor"] = key
        scene.collection.objects.link(pivot)
        if spec["shape"] == "asset":
            parts = []
            offset = Matrix.Translation(-Vector(spec["pivot"]))
            for name in spec["meshes"]:
                src = sources[name]
                mesh = bpy.data.meshes.new_from_object(src)
                obj = bpy.data.objects.new(key+"_"+name, mesh)
                mesh.transform(offset @ src.matrix_world)
                parts.append(obj)
        else:
            parts = [_proxy(key, spec)]
        for part in parts:
            scene.collection.objects.link(part)
            part.parent = pivot
        actors[key] = (pivot, parts)
    return actors


def _pose(obj, frame, position, angles):
    obj.location = position
    obj.rotation_euler = angles
    for attr in ("location", "rotation_euler"):
        obj.keyframe_insert(data_path=attr, frame=frame)


def _isolate_cuts(pivot, boundaries):
    # Blender's automatic handles normally use keys from the preceding/following shot.
    # Give each side of a cut its own flat tangent so a retake cannot bend a locked move.
    anim = pivot.animation_data
    for layer in anim.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(anim.action_slot)
            if not bag:
                continue
            for curve in bag.fcurves:
                points = curve.keyframe_points
                for i, key in enumerate(points):
                    x, y = key.co
                    if x not in boundaries:
                        continue
                    left = x - points[i-1].co.x if i else 1
                    right = points[i+1].co.x - x if i+1 < len(points) else 1
                    key.handle_left_type = key.handle_right_type = "FREE"
                    key.handle_left = (x-left/3, y)
                    key.handle_right = (x+right/3, y)
                curve.update()


def _stage(scene, plan, actors):
    import bpy
    from mathutils import Euler
    for shot in plan["shots"]:
        first, end = shot["start"], shot["end"]
        name = "DIR_CAM_"+shot["id"]
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        cam.data.clip_start, cam.data.clip_end = 0.0001, 10000
        scene.collection.objects.link(cam)
        angles = Euler()
        for frame, eye, target, lens in shot["camera"]:
            angles = _look(eye, target).to_euler("XYZ", angles)
            _pose(cam, frame, eye, angles)
            cam.data.lens = lens
            cam.data.keyframe_insert(data_path="lens", frame=frame)
        scene.timeline_markers.new(shot["id"], frame=first).camera = cam
        if first == 1:
            scene.camera = cam
        cast = _cast(plan, shot)
        for key, (pivot, parts) in actors.items():
            for part in parts:
                for prop in ("hide_render", "hide_viewport"):
                    setattr(part, prop, key not in cast)
                    part.keyframe_insert(data_path=prop, frame=first)
            spec = plan["actors"][key]
            track = shot.get("moves", {}).get(key, [[first, spec.get("at", ZERO)]])
            if len(track) == 1 and first < end:
                track = [track[0], [end, *track[0][1:]]]
            for pose in track:
                rotation = pose[2] if len(pose) == 3 else spec.get("rotation", ZERO)
                _pose(pivot, pose[0], pose[1], tuple(map(math.radians, rotation)))
    boundaries = {f for shot in plan["shots"] for f in (shot["start"], shot["end"])}
    for pivot, _ in actors.values():
        _isolate_cuts(pivot, boundaries)
    scene.frame_set(1)


def build(plan, previous=None):
    """Build in a separate scene, snapshotting only named, evaluated source meshes."""
    import bpy
    delta = changes(plan, previous)
    source = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    sources = {}
    for actor in plan["actors"].values():
        for name in actor.get("meshes", []):
            obj = source.objects.get(name)
            _require(obj and obj.type == "MESH" and not obj.hide_render and
                     obj.name in bpy.context.view_layer.objects, f"Unavailable source mesh: {name}")
            sources[name] = obj.evaluated_get(deps)
    scene = bpy.data.scenes.new(f"Director r{plan['revision']} · {plan['title']}")
    try:
        scene["director_json"] = json.dumps(plan, ensure_ascii=False)
        scene["director_changes"] = json.dumps(delta, ensure_ascii=False)
        scene.frame_start, scene.frame_end = 1, plan["frames"]
        scene.render.fps = plan["fps"]
        scene.render.resolution_x, scene.render.resolution_y = plan.get("size", [480, 270])
        scene.render.resolution_percentage = 100
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 2
        scene.cycles.max_bounces = 3
        scene.cycles.use_denoising = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        _studio(scene)
        _stage(scene, plan, _actors(scene, plan, sources))
        return scene
    except Exception:
        bpy.data.scenes.remove(scene)
        raise


def _sample(scene, shot, frame):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    scene.frame_set(frame)
    deps = bpy.context.evaluated_depsgraph_get()
    camera = scene.timeline_markers[shot["id"]].camera
    _require(scene.camera == camera, f"Camera mismatch at frame {frame}")
    camera = camera.evaluated_get(deps)
    actor = next(o for o in scene.objects if o.get("director_actor") == shot["focus"])
    point = world_to_camera_view(scene, camera, actor.evaluated_get(deps).matrix_world.translation)
    return {"id": shot["id"], "frame": frame, "camera": camera.name, "focus": shot["focus"],
            "xy": [round(point.x, 4), round(point.y, 4)],
            "in_frame": 0 <= point.x <= 1 and 0 <= point.y <= 1 and
                        camera.data.clip_start < point.z < camera.data.clip_end}


def preview(scene, folder, mode="key"):
    """Render a new draft. No blend save, original scene switch or overwrite."""
    import bpy
    # Blender's still operator takes the time from the context, even with scene= set.
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        return _render(scene, folder, mode)


def _render(scene, folder, mode):
    import bpy
    plan = validate(json.loads(scene["director_json"]))
    selection = frames(plan, mode)
    out = _export(plan, Path(folder).resolve(), json.loads(scene["director_changes"]))
    prior = scene.frame_current, scene.render.filepath
    samples = []
    try:
        for f in selection:
            shot = next(s for s in plan["shots"] if s["start"] <= f <= s["end"])
            point = _sample(scene, shot, f)
            if samples and samples[-1]["id"] != shot["id"]:
                point["cut_distance"] = round(math.dist(samples[-1]["xy"], point["xy"]), 4)
            samples.append(point)
            frame_path = out/f"f{f:06d}.png"
            scene.render.filepath = str(frame_path)
            result = bpy.ops.render.render(scene=scene.name, write_still=True)
            if "FINISHED" not in result or not frame_path.is_file():
                raise RuntimeError(f"Incomplete preview at frame {f}")
        _dump(out/"framing.json", samples)
        _review_page(out, plan, selection, mode, samples)
    finally:
        scene.frame_set(prior[0])
        scene.render.filepath = prior[1]
    return {"scene": scene.name, "frames": len(selection), "page": str(out/"index.html"),
            "outside": [p["frame"] for p in samples if not p["in_frame"]]}


def _review_page(out, plan, selection, mode, samples):
    template = Path(__file__).with_name("director_review.html").read_text(encoding="utf-8")
    choice = choose(plan["stories"]) if "stories" in plan else None
    data = json.dumps(dict(plan=plan, choice=choice, frames=selection, mode=mode, samples=samples),
                      ensure_ascii=False)
    with (out/"index.html").open("x", encoding="utf-8") as f:
        f.write(template.replace("__DIRECTOR_DATA__", data.replace("<", "\\u003c")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare stories.json or validate director.json")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--ballot", type=Path, help="Compare the original candidates using a completed ballot")
    parser.add_argument("--staging", type=Path, help="Combine ranked stories with the winner's shots")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    draft = read(args.plan)
    if isinstance(draft, dict) and draft.get("format") == STORY_FORMAT:
        if args.previous or args.review:
            parser.error("--previous and --review require a storyboard")
        if args.ballot:
            draft = assess(draft, read(args.ballot))
        if args.staging:
            plan = storyboard(draft, read(args.staging))
            report = {"selected": plan["selected"], "beats": plan["beats"],
                      "shots": len(plan["shots"])}
            if args.out:
                export(plan, args.out)
        elif "ranking" not in draft and "contrasts" not in draft:
            report = {"compare": check_options(draft)}
            if args.out:
                args.out.mkdir(parents=True, exist_ok=False)
                _dump(args.out/"candidates.json", draft)
                _dump(args.out/"ballot.json", ballot(draft))
        else:
            report = choose(draft)
            if args.out:
                args.out.mkdir(parents=True, exist_ok=False)
                _dump(args.out/"stories.json", draft)
                _dump(args.out/"choice.json", report)
                _dump(args.out/"story-base.json", new_plan(draft))
        print(json.dumps(report, ensure_ascii=False))
        raise SystemExit
    if args.ballot or args.staging:
        parser.error("--ballot and --staging require story candidates")
    before = read(args.previous) if args.previous else None
    report = changes(draft, before)
    if args.review:
        report["review"] = review(draft, read(args.review))
    if args.out:
        export(draft, args.out, before)
    print(json.dumps(report, ensure_ascii=False))
