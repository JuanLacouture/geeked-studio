"""Runs inside Blender: renders the shots of a timeline.json.

blender -b --factory-startup -P render.py -- --timeline T.json --out DIR
        [--shots 0,3,5] [--percent 50] [--stills] [--save-blend FILE]
"""
import argparse
import importlib.util
import json
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
import stage  # noqa: E402
from characters import KINDS, Character, lerp, smooth, travel  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))


class Context:
    def __init__(self, project):
        self.project = project
        self.font = os.path.join(ROOT, "assets", "fonts", "Poppins-Bold.ttf")

    def path(self, p):
        if os.path.isabs(p) or os.path.splitdrive(p)[0] or p[:1] in "/\\" or ":" in p:
            raise ValueError(f"image must be a relative path: {p}")
        for base in (self.project, ROOT):
            base = os.path.realpath(base)
            full = os.path.realpath(os.path.join(base, p))
            if os.path.commonpath([base, full]) == base and os.path.exists(full):
                return full
        raise FileNotFoundError(f"image not found inside the project: {p}")


def setup(percent, samples, fps, gi=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kit.reset_cache()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = percent
    sc.render.fps = fps
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.eevee.taa_render_samples = samples
    # ambient occlusion and bounced light: corners and contacts get depth
    sc.eevee.use_raytracing = gi
    if gi:
        sc.eevee.ray_tracing_method = "SCREEN"
        sc.eevee.ray_tracing_options.trace_max_roughness = 0.0
        sc.eevee.fast_gi_method = "GLOBAL_ILLUMINATION"
        sc.eevee.fast_gi_distance = 1.2
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.exposure = .25
    return sc


def build(shot, tl, ctx):
    """Creates the shot's scene and returns f(t) that poses everything at second t."""
    P = kit.empty("set")
    name = shot.get("set", "room")
    set_up = stage.SETS[name](P, shot.get("set_options", {}), ctx)
    chars, positions = [], {}
    for a in shot.get("actors", []):
        a = {"id": a} if isinstance(a, str) else a
        spec = tl["cast"][a["id"]]
        c = KINDS.get(spec.get("kind"), Character)(a["id"] + (f"_{len(chars)}" if a["id"] in positions else ""), spec)
        chars.append((c, a))
        scale, sit = spec.get("scale", 1.0), "sit" in str(a.get("pose", ""))

        def where(t, a=a, scale=scale, dur=shot["dur"], sit=sit):
            p = travel(a, t, dur)[0]
            return (p.x, p.y, (2.05 + (a.get("seat", 0) if sit else 0)) * scale + p.z)
        positions[a["id"]] = where
    props = []
    for o in shot.get("props", []):
        parent = None
        if "hold" in o:                                   # "hero.R": parented to that hand
            who, side = o["hold"].split(".")
            holder = next(c for c, a in chars if a["id"] == who)
            parent = holder.hips if side == "chest" else holder.hands[side]
        g = stage.PROPS[o["type"]](parent, o, ctx)
        props.append((g, o))
    cam = shot.get("cam", {})
    cam = {"type": cam} if isinstance(cam, str) else cam
    ids = cam.get("on") or list(positions)
    ids = [ids] if isinstance(ids, str) else ids
    focus = positions[ids[0]](0)[:2] if ids and "at" not in cam else cam.get("at", [0, 0, 0])[:2]
    light_up = stage.lights(shot.get("mood", "normal"), (focus[0], focus[1], 0), shot.get("energy", 1.0))
    fx = stage.effects(shot.get("fx", []), focus, ctx)
    cam_up = stage.camera(cam, positions, ctx)
    env, fps, dur, bpm = shot.get("env", []), tl["fps"], shot["dur"], tl["bpm"]

    def update(t):
        gt = shot["start"] + t
        v = env[min(len(env) - 1, int(t * fps))] if env else 0
        for c, a in chars:
            speaking = a["_speaks"] = a["id"] == shot.get("speaker")
            c.pose(a, t, dur, v if speaking else 0, gt, bpm)
        for g, o in props:
            if "to" in o:
                q = smooth(t / (dur * o.get("travel", 1.0)))
                g.location = [lerp(p, r, q) for p, r in zip(list(o.get("at", [0, 0, 0]))[:3], o["to"])]
            if o.get("sway"):                       # props can be alive too
                at = list(o.get("at", [0, 0, 0])) + [0, 0, 0]
                w = o["sway"] * math.sin(gt * 2.6 + at[0] * 3)
                g.rotation_euler[1] = math.radians((o.get("rot") or [0, 0, 0])[1]) + .06 * w
                g.location.z = at[2] + .015 * o["sway"] * (.5 - .5 * math.cos(2 * math.pi * gt * bpm / 60))
            if "spin" in o:
                g.rotation_euler[2] = t * o["spin"]
        if set_up:
            set_up(t, dur, gt)
        for f in fx:
            f(t, dur)
        light_up(t, dur, gt, bpm)
        cam_up(t, dur, gt, bpm)
    update.scene = (chars, props)
    return update


# parts of a character that must never go through anything
SOLID = ("skull", "torso", "hem", "palmL", "palmR", "foreL", "foreR", "shoeL", "shoeR", "cap", "helmet")
# contacts that are fine: feet on the ground, sitting down
SOFT = ("floor", "krug", "bulb", "sofacush", "sofablank", "mag", "liftfloor", "seam", "dash", "road", "pave", "vf", "rug", "mat", "beamc", "cf", "ray",
        "sofaseat", "sofaback", "seat", "bk", "ceiling")


def audit(shot, chars, props, update, samples=9):
    """Real geometry test: which character parts go through walls, objects or people."""
    from mathutils.bvhtree import BVHTree
    owner, held = {}, set()
    for c, a in chars:
        for o in c.root.children_recursive:
            owner[o.name] = c.name
    for g, o in props:
        if "hold" in o or o.get("touch"):
            held |= {x.name for x in g.children_recursive}
    loose = {c.name for c, a in chars if a.get("touch")}
    cache, hits = {}, {}

    def shape(o):
        key = tuple(round(v, 4) for row in o.matrix_world for v in row)
        if cache.get(o.name, (None,))[0] != key:
            pts = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = [min(p[i] for p in pts) for i in range(3)]
            hi = [max(p[i] for p in pts) for i in range(3)]
            tree = BVHTree.FromPolygons(pts, [p.vertices[:] for p in o.data.polygons])
            cache[o.name] = (key, lo, hi, tree)
        return cache[o.name][1:]
    for k in range(samples):
        t = shot["dur"] * k / (samples - 1)
        update(t)
        bpy.context.view_layer.update()
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render]
        parts = [o for o in meshes if o.name in owner and o.name not in held
                 and o.name.split(".")[0].endswith(tuple("_" + s for s in SOLID))]
        for p in parts:
            lo, hi, tree = shape(p)
            for o in meshes:
                who = owner.get(o.name)
                if who == owner[p.name] or o.name in held or o.name.startswith(SOFT):
                    continue
                if who and (owner[p.name] in loose or who in loose or o.name < p.name):
                    continue
                lo2, hi2, tree2 = shape(o)
                if any(lo[i] > hi2[i] or hi[i] < lo2[i] for i in range(3)):
                    continue
                if len(tree.overlap(tree2)) > 4:
                    hits.setdefault((p.name, o.name.split(".")[0]), []).append(round(t, 2))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default="")
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--stills", action="store_true", help="one frame per shot")
    ap.add_argument("--at", type=float, default=.6, help="moment of the still, 0..1")
    ap.add_argument("--no-gi", action="store_true", help="faster, flatter light")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--audit", action="store_true", help="look for things going through each other")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

    with open(args.timeline, encoding="utf8") as f:
        tl = json.load(f)
    ctx = Context(tl["project_dir"])
    custom = os.path.join(tl["project_dir"], "custom.py")
    if os.path.exists(custom):
        spec = importlib.util.spec_from_file_location("custom", custom)
        spec.loader.exec_module(importlib.util.module_from_spec(spec))

    wanted = [int(x) for x in args.shots.split(",") if x] or range(len(tl["shots"]))
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)
    for i in wanted:
        shot, t0 = tl["shots"][i], time.time()
        sc = setup(args.percent, args.samples, tl["fps"], not args.no_gi)
        update = build(shot, tl, ctx)
        if args.audit:
            pairs = {}
            for (part, other), ts in audit(shot, *update.scene, update).items():
                who = part.rsplit("_", 1)[0]
                body = next((c.name for c, _ in update.scene[0] if other.startswith(c.name + "_")), other)
                p = pairs.setdefault((who, body), [set(), []])
                p[0].add(part.rsplit("_", 1)[1])
                p[1] += ts
            for (who, body), (what, ts) in pairs.items():
                print(f"HIT shot {i} (beat {shot['beat']}): {who} ({', '.join(sorted(what))}) goes through {body}, "
                      f"{min(ts)}-{max(ts)}s", flush=True)
            print(f"SHOT {i} audited", flush=True)
            continue
        if args.save_blend:
            update(shot["dur"] * args.at)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
            print(f"SAVED {args.save_blend}", flush=True)
            continue
        frames = [int(shot["frames"] * args.at)] if args.stills else range(shot["frames"])
        for f in frames:
            path = os.path.join(args.out, f"shot_{i:03d}.jpg" if args.stills
                                else f"{shot['first_frame'] + f:05d}.jpg")
            if not args.stills and os.path.exists(path):
                continue
            update(f / tl["fps"])
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
        print(f"SHOT {i} frames={len(frames)} {time.time() - t0:.1f}s", flush=True)


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    sys.stdout.flush()
    os._exit(1)                # Blender would otherwise exit with code 0
