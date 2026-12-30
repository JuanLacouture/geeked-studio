"""Runs inside Blender: renders the shots of a timeline.json.

blender -b --factory-startup -P render.py -- --timeline T.json --out DIR
        [--shots 0,3,5] [--percent 50] [--stills] [--save-blend FILE]
"""
import argparse
import importlib.util
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit  # noqa: E402
import stage  # noqa: E402
from characters import Character, lerp, smooth  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))


class Context:
    def __init__(self, project):
        self.project = project
        self.font = os.path.join(ROOT, "assets", "fonts", "Poppins-Bold.ttf")

    def path(self, p):
        for base in (self.project, ROOT):
            full = os.path.join(base, p)
            if os.path.exists(full):
                return full
        raise FileNotFoundError(f"image not found: {p}")


def setup(percent, samples, fps):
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
    sc.eevee.use_raytracing = False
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
        c = Character(a["id"] + (f"_{len(chars)}" if a["id"] in positions else ""), spec)
        chars.append((c, a))
        scale, sit = spec.get("scale", 1.0), "sit" in str(a.get("pose", ""))

        def where(t, a=a, scale=scale, dur=shot["dur"], sit=sit):
            p, to = a.get("at", [0, 0]), a.get("to")
            q = smooth(t / (dur * a.get("travel", 1.0))) if to else 0
            z = p[2] if len(p) > 2 else 0
            return (lerp(p[0], to[0], q) if to else p[0], lerp(p[1], to[1], q) if to else p[1],
                    (2.05 + (a.get("seat", 0) if sit else 0)) * scale + z)
        positions[a["id"]] = where
    props = []
    for o in shot.get("props", []):
        parent = None
        if "hold" in o:                                   # "hero.R": parented to that hand
            who, side = o["hold"].split(".")
            parent = next(c for c, a in chars if a["id"] == who).hands[side]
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
            speaking = a["id"] == shot.get("speaker")
            c.pose(a, t, dur, v if speaking else 0, gt, bpm)
        for g, o in props:
            if "to" in o:
                q = smooth(t / (dur * o.get("travel", 1.0)))
                g.location = [lerp(p, r, q) for p, r in zip(list(o.get("at", [0, 0, 0]))[:3], o["to"])]
            if "spin" in o:
                g.rotation_euler[2] = t * o["spin"]
        if set_up:
            set_up(t, dur, gt)
        for f in fx:
            f(t, dur)
        light_up(t, dur, gt, bpm)
        cam_up(t, dur, gt, bpm)
    return update


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default="")
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--stills", action="store_true", help="one frame per shot")
    ap.add_argument("--at", type=float, default=.6, help="moment of the still, 0..1")
    ap.add_argument("--save-blend", default="")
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
        sc = setup(args.percent, args.samples, tl["fps"])
        update = build(shot, tl, ctx)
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
