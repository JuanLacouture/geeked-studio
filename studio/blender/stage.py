"""Light moods, sets, props, effects and camera.

Sets are plain functions `def name(P, o, ctx)`: P is the parent empty, o the options
from the storyboard, ctx the shot context. Return a function f(t, dur, gt) to animate
the set, or None. Projects can add their own in projects/<name>/custom.py (see `register`).
"""
import math
import random

import bpy
from mathutils import Vector

from characters import lerp, smooth
from kit import (ball, box, capsule, clay, cyl, empty, glow, hex_rgb, look_at, picture, plane,
                 rad, surface, text, torus, tube)

SETS, PROPS = {}, {}


def register(kind, name=None):
    """Decorator: @register(SETS) or @register(PROPS)."""
    def deco(fn):
        kind[name or fn.__name__] = fn
        return fn
    return deco


def ramp(v, t, dur, length=None, delay=0.0):
    if isinstance(v, (list, tuple)):
        return lerp(v[0], v[1], smooth((t - delay) / (length or max(.35, dur * .7))))
    return v


# =================================================================== lights
# (colour, watts, position, size). Positions are relative to the subject.
MOODS = {
    "normal": dict(world="#4a3767", power=.55, lights=[
        ("#ffd0a0", 330, (-2.4, -3.8, 3.6), 2.2), ("#8f7dff", 130, (3.2, -2.6, 1.7), 2.6),
        ("#ff9a6b", 210, (1.2, 2.0, 3.4), 1.4)]),
    "day": dict(world="#8fc4ff", power=.85, sun=("#fff0d6", 3.0), lights=[
        ("#ffe2c0", 130, (-2.4, -4, 3.4), 2.5), ("#8a9bff", 70, (3, -2, 1.6), 2.5)]),
    "night": dict(world="#1c2460", power=.55, lights=[
        ("#6f8cff", 260, (2.6, -3.2, 3.8), 2.2), ("#ffb36b", 170, (-2.8, -1.8, 1.7), 1.2),
        ("#7bd0ff", 170, (.4, 2.2, 3.4), 1.6)]),
    "cold": dict(world="#4a5c80", power=.6, lights=[
        ("#e6f2ff", 300, (-1.4, -3.4, 3.8), 2.4), ("#8577ff", 130, (3, -2.4, 1.5), 2.4),
        ("#7fe0e0", 150, (1, 1.6, 3.2), 1.4)]),
    "sad": dict(world="#2a3555", power=.5, lights=[
        ("#9db8ff", 210, (-2, -3.4, 3.8), 2), ("#6f62c8", 80, (3, -2, 1.4), 2.4)]),
    "hype": dict(world="#241040", power=.5, hype=True, lights=[
        ("#1f6dff", 620, (-3.3, -2.2, 2.2), 2.0), ("#ff2350", 620, (3.3, -2.2, 2.2), 2.0),
        ("#d06bff", 170, (0, 2.2, 3.6), 1.6), ("#ffc7dd", 60, (0, -4.5, 2.4), 2.0)]),
}


def lights(mood, focus, energy=1.0):
    m = MOODS[mood]
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = hex_rgb(m["world"])
    bg.inputs["Strength"].default_value = m["power"]
    made = []
    for i, (col, watts, pos, size) in enumerate(m["lights"]):
        d = bpy.data.lights.new(f"key{i}", "AREA")
        d.shape, d.size, d.energy = "DISK", size, watts * energy
        d.color = hex_rgb(col)[:3]
        o = bpy.data.objects.new(d.name, d)
        bpy.context.scene.collection.objects.link(o)
        o.location = Vector(focus) + Vector(pos)
        look_at(o, (focus[0], focus[1], 1.1))
        made.append((d, watts * energy))
    if "sun" in m:
        d = bpy.data.lights.new("sun", "SUN")
        d.color, d.energy, d.angle = hex_rgb(m["sun"][0])[:3], m["sun"][1], .12
        o = bpy.data.objects.new("sun", d)
        bpy.context.scene.collection.objects.link(o)
        o.rotation_euler = rad(48, 8, -34)

    beams = []
    if m.get("hype"):
        for i in range(9):
            col = ("#ff3d8b", "#35c9ff", "#ff5a3d")[i % 3]
            p = empty(f"beam{i}", (focus[0] - 2.6 + i * .65, focus[1] + 2.1, 4.1))
            cyl(f"beamc{i}", .017, 5, (0, 0, -2.5), glow(col, 6), p, bevel=0)
            beams.append(p)

    def update(t, dur, gt, bpm):
        if not m.get("hype"):
            return
        beat = gt * bpm / 60
        flash = 1 - (beat % 1)
        for i, (d, w) in enumerate(made):
            d.energy = w * (.65 + .55 * flash ** 2)
        for i, p in enumerate(beams):
            p.rotation_euler = (.15 * math.sin(beat * 1.1 + i),
                                .75 * math.sin(beat * math.pi / 4 + i * 1.7), 0)
    return update


# =================================================================== sets
def _shell(P, wall, floor, w=7.0, depth=2.6, h=4.2, sides=True, planks=True, trim="#f3e3c4", panels=True):
    """Room with volume: skirting, cornice, panelled lower wall, beams and single boards."""
    low, m, t = surface(_shade(wall, .74)), surface(wall), clay(trim, .55)
    box("wall", (w, .2, h), (0, depth, h / 2), m, P)
    y = depth - .1
    box("skirting", (w, .07, .2), (0, y - .02, .1), t, P, bevel=.02)
    box("cornice", (w, .16, .16), (0, y - .05, h - .1), t, P, bevel=.04)
    if panels:
        box("dado", (w, .05, .95), (0, y, .62), low, P, bevel=.01)
        box("dadorail", (w, .1, .08), (0, y - .02, 1.12), t, P, bevel=.025)
        n = int(w / .95)
        for i in range(n):
            box(f"dadop{i}", (.72, .04, .62), ((i - (n - 1) / 2) * .95, y - .035, .64), m, P, bevel=.025)
    if sides:
        for s in (1, -1):
            box(f"side{s}", (.2, 6, h), (s * w / 2, depth - 3, h / 2), m, P)
            box(f"sideskirt{s}", (.07, 6, .2), (s * (w / 2 - .12), depth - 3, .1), t, P, bevel=.02)
            box(f"siderail{s}", (.1, 6, .08), (s * (w / 2 - .12), depth - 3, 1.12), t, P, bevel=.025)
        for i in range(3):
            box(f"beam{i}", (w, .22, .24), (0, depth - .9 - i * 1.5, h + .02), surface("#5a3326", "wood"), P, bevel=.04)
    if planks:
        rng = random.Random(4)
        box("floorsub", (w + 4, 14, .2), (0, depth - 5, -.16), clay(_shade(floor, .45), .9), P)
        for i in range(-9, 10):
            shift = rng.uniform(0, 2.4)
            for j in range(6):
                tone = _shade(floor, rng.choice((.84, .92, 1.0, 1.06)))
                box(f"floor{i}_{j}", (.57, 2.56, .1), (i * .6, depth - 1.0 - j * 2.6 + shift - 1.2, -.05),
                    surface(tone, "wood"), P, bevel=.018)
    else:
        box("floor", (w + 4, 14, .2), (0, depth - 5, -.1), surface(floor), P)


def _bulb(P, loc, color="#ffb469", watts=26, size=.16):
    """Real light at a lamp, so it paints the wall around it."""
    d = bpy.data.lights.new("bulbl", "POINT")
    d.energy, d.color, d.shadow_soft_size = watts, hex_rgb(color)[:3], size
    o = bpy.data.objects.new("bulbl", d)
    bpy.context.scene.collection.objects.link(o)
    o.parent, o.location = P, loc
    return o


def _picture(P, x, z, w, h, y, seed=0, tilt=0):
    """Framed abstract painting."""
    rng = random.Random(seed)
    cols = ["#f6c945", "#d9574a", "#2f7f9c", "#e58ac0", "#3aa66a", "#7a4fa8"]
    g = empty("pic", (x, y, z), P, rad(0, tilt, 0))
    box("picf", (w + .14, .08, h + .14), (0, 0, 0), clay(rng.choice(("#8a4a2c", "#f3e3c4", "#3a2440")), .45), g, bevel=.02)
    box("picb", (w, .03, h), (0, -.035, 0), clay(rng.choice(cols), .8), g, bevel=.004)
    for i in range(4):
        r = rng.uniform(.1, .26) * min(w, h)
        ball(f"pics{i}", (r, .012, r), (rng.uniform(-.3, .3) * w, -.052, rng.uniform(-.3, .3) * h), clay(rng.choice(cols), .8), g, seg=20)


def _tall_plant(P, x, y, s=1.0, n=9):
    g = empty("tplant", (x, y, 0), P)
    g.scale = (s,) * 3
    cyl("tpot", .2, .36, (0, 0, .18), clay("#e2a04e", .6), g, top=.27, bevel=.03)
    cyl("tsoil", .24, .03, (0, 0, .35), clay("#4a2a24", .95), g)
    for i in range(n):
        a, up = i * 2.4, .75 + .13 * (i % 4)
        tip = Vector((.42 * math.cos(a), .42 * math.sin(a), up))
        tube(f"stem{i}", [(0, 0, .35), (tip.x * .4, tip.y * .4, up * .8), tuple(tip)], .014, clay("#2f7a4a", .7), g)
        leaf = ball(f"leaf{i}", (.1, .03, .23), tip, clay(("#3aa66a", "#2f8f5a", "#58bd72")[i % 3], .55), g, seg=20)
        leaf.rotation_euler = (0, .9 * math.cos(a), a)


def _shade(hexa, k):
    hexa = hexa.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, int(int(hexa[i:i+2], 16) * k))):02x}" for i in (0, 2, 4))


def _lamp(P, x, y, z=3.2, color="#e08a3c"):
    cyl("cord", .012, 1.4, (x, y, z + .75), clay("#2a1a2e"), P, bevel=0)
    cyl("shade", .36, .2, (x, y, z), clay(color, .5), P, top=.16)
    ball("bulb", (.24, .24, .05), (x, y, z - .1), glow("#ffdf9a", 5), P)
    _bulb(P, (x, y, z - .3), watts=22)


def _string_lights(P, y, z=3.3, w=6.0, n=16):
    cols = ["#ffd86b", "#ff8a5c", "#7fe0e0", "#ff7fb0"]
    for i in range(n):
        q = i / (n - 1)
        ball(f"fairy{i}", .045, (-w / 2 + q * w, y, z - .28 * math.sin(q * math.pi * 3) ** 2),
             glow(cols[i % 4], 5), P, seg=12)


@register(SETS)
def room(P, o, ctx):
    """Generic room. Options: wall, floor, image (AI backdrop), lamps, lights, posters."""
    _shell(P, o.get("wall", "#2c7a78"), o.get("floor", "#c4653f"))
    if o.get("image"):
        h = o.get("image_h", 5.2)
        plane("backdrop", h * o.get("ratio", 9 / 16), h, (0, 2.45, o.get("image_z", h / 2 - .9)),
              picture(ctx.path(o["image"]), .35), P)
    for x in o.get("lamps", [-1.3, 1.3]):
        _lamp(P, x, 1.2)
    if o.get("lights", True):
        _string_lights(P, 2.3)


@register(SETS)
def kitchen(P, o, ctx):
    _shell(P, "#e9a15c", "#b5563c", depth=2.8)
    teal, wood, cream = clay("#1f7f80", .5), clay("#d98a4f", .55), clay("#fbeedb", .5)
    for i in range(-4, 5):
        for j in range(3):
            if (i + j) % 2:
                box(f"tile{i}{j}", (.5, .04, .36), (i * .54, 2.69, 1.35 + j * .4), clay("#d9783f", .4), P)
    box("counter", (6.6, .8, .12), (0, 2.35, 1.12), wood, P)
    for i in range(-3, 4):
        box(f"cab{i}", (.86, .7, 1.0), (i * .92, 2.4, .54), teal, P, bevel=.05)
        ball(f"knob{i}", .045, (i * .92 + .28, 2.02, .8), clay("#f6c945", .3), P)
    for s in (1, -1):
        for k in (0, 1):
            box(f"top{s}{k}", (.95, .5, 1.05), (s * (1.75 + k), 2.5, 3.0), teal, P, bevel=.05)
            ball(f"tk{s}{k}", .045, (s * (1.75 + k) - .3, 2.22, 2.7), clay("#f6c945", .3), P)
    cyl("window", .72, .08, (0, 2.68, 2.75), glow("#ffe2a0", 2.6), P, rad(90, 0, 0))
    torus("frame", .74, .09, (0, 2.62, 2.75), cream, P, rad(90, 0, 0))
    box("bar1", (1.4, .06, .06), (0, 2.6, 2.75), cream, P)
    box("bar2", (.06, .06, 1.4), (0, 2.6, 2.75), cream, P)
    ball("kettle", (.2, .2, .19), (1.2, 2.2, 1.36), clay("#d9344a", .25), P)
    for i, c in enumerate(("#f6c945", "#ff7fa0", "#7fe0e0")):
        cyl(f"jar{i}", .11, .28, (-1.7 + i * .3, 2.25, 1.32), clay(c, .4), P)
    box("fridge", (.95, .8, 2.3), (-2.75, 2.05, 1.15), clay("#8fd6c8", .3, coat=.4), P, bevel=.12)
    box("fridgel", (.9, .02, .025), (-2.75, 1.64, 1.55), clay("#4f9c90", .5), P, bevel=.004)
    for z in (1.85, 1.2):
        cyl(f"fridgeh{z}", .025, .32, (-2.4, 1.6, z), clay("#f3e3c4", .3, .6), P)
    for i, c in enumerate(("#d9344a", "#f6c945", "#7a4fa8", "#fbf8f4")):
        box(f"magnet{i}", (.13, .02, .1 + .08 * (i == 3)), (-2.95 + (i % 2) * .22, 1.635, 1.8 + (i // 2) * .2), clay(c, .5), P, rad(0, i * 7 - 9, 0), .01)
    cyl("hangbar", .02, 1.8, (1.5, 2.1, 2.42), clay("#3a2440", .4, .5), P, rad(0, 90, 0))
    for i, c in enumerate(("#d98a4f", "#2f9c96", "#d9344a")):
        cyl(f"pan{i}", .17, .06, (1.0 + i * .46, 2.1, 1.98), clay(c, .25, .3), P, rad(90, 0, 0))
        cyl(f"panh{i}", .02, .26, (1.0 + i * .46, 2.1, 2.28), clay("#3a2440", .5), P)
    box("cooker", (.86, .06, .8), (1.84, 1.99, .56), clay("#f3e3c4", .35), P, bevel=.04)
    box("ovenw", (.6, .03, .36), (1.84, 1.95, .52), glow("#ffa040", .8), P, bevel=.03)
    for i in range(4):
        cyl(f"ovenk{i}", .04, .05, (1.56 + i * .19, 1.94, .87), clay("#3a2440", .4), P, rad(90, 0, 0))
    box("chop", (.5, .34, .04), (-.55, 2.15, 1.2), surface("#e2a868", "wood"), P)
    ball("bread", (.2, .12, .1), (-.55, 2.15, 1.3), surface("#c9803c", "plaster"), P)
    _tall_plant(P, 3.0, 1.6, .95)
    _bulb(P, (0, 2.2, 2.7), "#ffd890", 34)
    ball("krug", (1.3, .8, .02), (0, .3, .012), surface("#2f9c96", "fabric"), P, seg=64)
    ball("krug2", (1.05, .62, .02), (0, .3, .022), surface("#f3e3c4", "fabric"), P, seg=64)
    _lamp(P, 0, 1.0, 3.55, "#d9344a")


@register(SETS)
def office(P, o, ctx):
    _shell(P, "#6a4aa8", "#4a4576", depth=3.0)
    for s in (1, -1):
        box(f"win{s}", (1.5, .06, 1.5), (s * 1.6, 2.88, 2.6), glow("#9fd2ff", 1.3), P)
        box(f"winb{s}", (.06, .1, 1.5), (s * 1.6, 2.84, 2.6), clay("#e9e2f5"), P)
        _picture(P, s * .42, 2.55, .5, .62, 2.86, 40 + s, 2)
        box(f"desk{s}", (1.7, .8, .12), (s * 1.9, 1.9, .95), clay("#f0a35c", .5), P)
        for k in (1, -1):
            box(f"leg{s}{k}", (.12, .6, .9), (s * 1.9 + k * .7, 1.9, .45), clay("#33305a"), P)
        box(f"mon{s}", (.75, .08, .5), (s * 1.9, 2.0, 1.45), clay("#2a2440", .4), P)
        box(f"scr{s}", (.66, .02, .41), (s * 1.9, 1.95, 1.45), glow("#7fe0e0", 1.6), P)
        cyl(f"st{s}", .05, .25, (s * 1.9, 2.0, 1.13), clay("#2a2440"), P)
    if o.get("party", False):
        cols = ["#ff5c8a", "#f6c945", "#35c9ff", "#8ee06b"]
        for r in range(2):
            for i in range(13):
                q = i / 12
                f = cyl(f"flag{r}{i}", .15, .02, (-3 + q * 6, 2.5 - r * .7, 3.75 - .35 * math.sin(q * math.pi)),
                        clay(cols[(i + r) % 4]), P, rad(90, 180, 0), seg=3, bevel=0)
        for i in range(10):
            balloon(P, dict(at=[(-1) ** i * (1.5 + .18 * i), 1.7 + .1 * (i % 3), 2.0 + .23 * (i % 4)],
                            color=cols[i % 4]), ctx)
    if o.get("banner"):
        box("banner", (3.3, .04, .7), (0, 2.45, 3.0), clay("#f6c945", .6), P)
        text("bannert", o["banner"], .3, (0, 2.41, 3.0), clay("#3a1a4a"), P, ctx.font)


@register(SETS)
def lift(P, o, ctx):
    """Lift seen from inside, doors at the back. Options: door 0..1 or [0,1], floor (text),
    beyond (another set behind the doors), beyond_options."""
    steel, dark = clay("#8b93b8", .32, .55), clay("#4a4f78", .4, .4)
    y = 1.05
    for s in (1, -1):
        box(f"back{s}", (1.1, .16, 3.4), (s * 1.42, y, 1.7), steel, P)
        box(f"side{s}", (.16, 6, 3.4), (s * 1.95, y - 3, 1.7), clay("#a3673f", .5), P)
        for k in range(4):
            box(f"panel{s}{k}", (.05, .95, 2.5), (s * 1.85, y - .65 - k * 1.05, 1.75), clay("#c07c4a", .45), P)
        cyl(f"rail{s}", .045, 5, (s * 1.72, y - 2.6, 1.05), clay("#f6c945", .25, .7), P, rad(90, 0, 0))
        box(f"jamb{s}", (.1, .24, 2.5), (s * .9, y - .02, 1.25), clay("#f6c945", .3, .6), P)
    box("lintel", (3.9, .16, 1.0), (0, y, 2.98), steel, P)
    box("lintel2", (1.9, .24, .1), (0, y - .02, 2.5), clay("#f6c945", .3, .6), P)
    box("liftfloor", (3.9, 8, .1), (0, y - 3.95, -.05), clay("#7a2f4a", .8), P)
    box("ceiling", (3.9, 6, .1), (0, y - 3, 3.42), dark, P)
    for i in range(3):
        box(f"strip{i}", (2.4, .3, .05), (0, y - .7 - i * 1.3, 3.35), glow("#fff0d0", 3.2), P)
    box("display", (1.25, .06, .42), (0, y - .12, 2.93), clay("#160f24", .3), P)
    label = o.get("floor", "3")
    text("displayt", label, .3 if len(label) < 6 else .22, (0, y - .16, 2.92),
         glow(o.get("floor_color", "#ffb52e"), 4), P, ctx.font)
    box("panelb", (.42, .06, 1.2), (1.38, y - .11, 1.45), clay("#d8dcf0", .3, .4), P)
    names = o.get("buttons", ["1", "2", "3", "4", "5", "THU"])
    for i, b in enumerate(names):
        bx, bz = 1.28 + (i % 2) * .2, 1.85 - (i // 2) * .32
        lit = b == o.get("lit")
        cyl(f"btn{i}", .078, .05, (bx, y - .16, bz), glow("#ffb52e", 3) if lit else clay("#fbf8f4", .4),
            P, rad(90, 0, 0), seg=24)
        text(f"btnt{i}", b, .09 if len(b) < 3 else .052, (bx, y - .195, bz),
             clay("#2a1420"), P, ctx.font)
    doors = [box(f"door{s}", (.86, .08, 2.46), (s * .43, y + .06, 1.23), clay("#b9c0e0", .3, .5), P)
             for s in (1, -1)]
    for ob in P.children:                     # let the key light through ceiling and walls
        if ob.name.startswith(("ceiling", "strip", "side", "panel", "rail")):
            ob.visible_shadow = False
    if o.get("beyond"):
        B = empty("beyond", (0, y + 1.6, 0), P)
        SETS[o["beyond"]](B, o.get("beyond_options", {}), ctx)
        d = bpy.data.lights.new("beyondlight", "AREA")
        d.size, d.energy, d.color = 2, 160, hex_rgb("#ffd9a8")[:3]
        lo = bpy.data.objects.new("beyondlight", d)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (0, y + 1.0, 3.2)
        look_at(lo, (0, y + 3.2, 1.0))

    def update(t, dur, gt):
        k = ramp(o.get("door", 0), t, dur, .7, o.get("door_delay", .1))
        for s, d in zip((1, -1), doors):
            d.location.x = s * (.43 + .84 * k)
    return update


@register(SETS)
def classroom(P, o, ctx):
    _shell(P, "#2a7f86", "#5a5f96", depth=3.0)
    box("board", (3.6, .08, 1.4), (0, 2.86, 2.55), clay("#1d4a4a", .8), P)
    text("boardt", o.get("board", "FINAL EXAM"), .34, (0, 2.8, 2.7), clay("#fdf6d8"), P, ctx.font)
    for r in range(2):
        for i in range(-2, 3):
            desk(P, dict(at=[i * 1.35, 1.9 - r * 1.2]), ctx) if abs(i) > 0 or r == 0 else None
    y = 2.84
    box("boardf", (3.76, .06, 1.56), (0, y + .06, 2.55), surface("#8a4a2c", "wood"), P)
    box("tray", (2.6, .14, .05), (0, y - .06, 1.8), surface("#8a4a2c", "wood"), P)
    for i, c in enumerate(("#fbf8f4", "#f6c945", "#ff9ab8")):
        cyl(f"chalk{i}", .018, .14, (-.5 + i * .3, y - .08, 1.85), clay(c, .8), P, rad(0, 90, 0), bevel=0)
    for i, ln in enumerate(("2 + 2 = ?", "a² + b²")):
        text(f"chalkt{i}", ln, .17, (-1.1 + i * 2.2, y - .05, 2.15), clay("#cfe8dc"), P, ctx.font, extrude=.001)
    _clock(P, (0, y, 3.62), o.get("clock", "2:59"), ctx.font)
    for i, (px, pz) in enumerate(((-2.45, 2.75), (2.45, 2.75), (-2.5, 1.85), (2.5, 1.85))):
        _picture(P, px, pz, .62, .72 if i < 2 else .5, y + .02, 20 + i, (-3, 2, 2, -2)[i])
    box("tdesk", (1.7, .6, .85), (0, 2.25, .43), surface("#a9633a", "wood"), P, bevel=.03)
    ball("globe", .19, (.55, 2.2, 1.14), clay("#3f9fd0", .35), P)
    for i in range(4):
        ball(f"land{i}", (.09, .05, .08), (.55 + .12 * math.cos(i * 1.7), 2.05, 1.12 + .09 * math.sin(i * 1.7)), clay("#58bd72", .6), P)
    cyl("globeb", .1, .05, (.55, 2.2, .9), clay("#8a4a2c", .5), P)
    for i, c in enumerate(("#d9344a", "#f6c945", "#2f9c96")):
        box(f"tbook{i}", (.42, .3, .07), (-.5, 2.2, .9 + i * .072), clay(c, .6), P, rad(0, 0, i * 9 - 8), .012)
    ball("apple", .075, (-.05, 2.1, .93), clay("#e2364a", .25), P)
    for i in (-2, -1, 1, 2):
        for r in range(2):
            box(f"paper{i}{r}", (.3, .22, .008), (i * 1.35, 1.88 - r * 1.2, .822), clay("#fbf8f4", .8), P, rad(0, 0, i * 7), .002)
            cyl(f"pencil{i}{r}", .014, .22, (i * 1.35 + .24, 1.85 - r * 1.2, .832), clay("#f6c945", .5), P, rad(90, 0, 30), bevel=0)
    _tall_plant(P, -3.0, 2.3, 1.1)
    for i in range(5):
        box(f"tube{i}", (.07, 5, .04), (-2.4 + i * 1.2, .5, 4.0), glow("#eaf4ff", 3), P)


@register(SETS)
def bar(P, o, ctx):
    _shell(P, "#1d5c5c", "#b5563c", depth=2.8)
    wood = clay("#8a4a2c", .5)
    box("barc", (6.4, .7, 1.15), (0, 1.9, .57), wood, P, bevel=.05)
    box("bart", (6.6, .9, .1), (0, 1.9, 1.2), clay("#d98a4f", .4), P)
    cols = ["#7fe0c0", "#ff9a5c", "#5fc0d0", "#f6c945"]
    for r in range(3):
        box(f"shelf{r}", (6.2, .3, .06), (0, 2.6, 1.75 + r * .55), wood, P)
        for i in range(22):
            cyl(f"bt{r}{i}", .055, .27, (-2.95 + i * .28, 2.58, 1.92 + r * .55), clay(cols[(i * 7 + r) % 4], .2), P,
                top=.035, seg=12, bevel=0)
    for i in range(7):                                     # panels, stools, taps, glasses
        box(f"barp{i}", (.74, .05, .78), (-2.7 + i * .9, 1.53, .6), surface("#a35a34", "wood"), P, bevel=.03)
    cyl("barrail", .035, 6.2, (0, 1.42, .2), clay("#f6c945", .25, .7), P, rad(0, 90, 0))
    for i, x in enumerate((-2.3, -1.45, 1.45, 2.3)):
        cyl(f"stool{i}", .24, .1, (x, 1.08, .82), surface("#d9344a", "fabric"), P, bevel=.04)
        cyl(f"stooll{i}", .035, .78, (x, 1.08, .39), clay("#d8dcf0", .3, .6), P)
        cyl(f"stoolb{i}", .2, .04, (x, 1.08, .02), clay("#d8dcf0", .3, .6), P)
    for i, c in enumerate(("#d9344a", "#f6c945", "#2f9c96")):
        cyl(f"tap{i}", .035, .34, (-.32 + i * .32, 1.95, 1.42), clay("#e6c060", .22, .8), P)
        box(f"taph{i}", (.09, .06, .24), (-.32 + i * .32, 1.93, 1.68), clay(c, .3), P, bevel=.025)
    for i, x in enumerate((-1.9, -1.2, 1.15, 1.8, 2.5)):
        cyl(f"pint{i}", .075, .24, (x, 1.75, 1.37), clay("#f0a830", .12), P, top=.09)
        cyl(f"foam{i}", .092, .06, (x, 1.75, 1.51), clay("#fff8e8", .8), P)
    text("neon", o.get("neon", "OPEN"), .36, (-2.0, 2.44, 3.5), glow("#ff4f8b", 5), P, ctx.font)
    _bulb(P, (-2.0, 2.2, 3.5), "#ff4f8b", 30)
    _picture(P, 2.35, 3.5, .7, .42, 2.66, 31, 2)
    for x in (-1.6, 0, 1.6):
        _lamp(P, x, .9, 3.3)
    _string_lights(P, 2.4, 3.75)


@register(SETS)
def street(P, o, ctx):
    """Road with houses and trees. Option speed: metres per second of scenery travel."""
    box("road", (5.2, 60, .1), (0, 15, -.05), clay("#4c4668", .8), P, bevel=0)
    for s in (1, -1):
        box(f"pave{s}", (4, 60, .24), (s * 4.6, 15, -.02), clay("#d9b48f", .8), P)
    mover = empty("scenery", (0, 0, 0), P)
    for i in range(14):
        box(f"dash{i}", (.14, 1.3, .02), (0, -4 + i * 3, .01), clay("#fbf8f4"), mover)
    cols = ["#ff9a7a", "#f6c945", "#7fc8e0", "#e58ac0"]
    for i in range(10):
        s = 1 if i % 2 else -1
        yy = 2 + (i // 2) * 6
        box(f"house{i}", (3.2, 4.2, 4.4 + i % 3), (s * 5.6, yy, 2.2 + (i % 3) / 2), clay(cols[i % 4], .8), mover, bevel=.1)
        for k in range(4):
            box(f"hw{i}{k}", (.06, .7, .8), (s * 3.98, yy - 1 + 2 * (k % 2), 1.5 + 1.6 * (k // 2)),
                clay("#8fd0ff", .2), mover)
        cyl(f"trunk{i}", .11, 1.3, (s * 3.1, yy + 3, .65), clay("#7a4a3a"), mover)
        ball(f"tree{i}", (.75, .75, .95), (s * 3.1, yy + 3, 1.95), clay("#2f9a72", .8), mover)
    for i in range(6):
        ball(f"cloud{i}", (2.6, 1, .5), (-9 + i * 3.8, 32, 9 + 1.5 * (i % 2)), glow("#ffffff", .9), P)

    def update(t, dur, gt):
        mover.location.y = -((t * o.get("speed", 0)) % 6)
    return update


def _clock(P, loc, label, font):
    cyl("clockb", .34, .07, loc, clay("#fbf1dc", .5), P, rad(90, 0, 0))
    torus("clockr", .34, .045, (loc[0], loc[1] - .03, loc[2]), clay("#d9344a", .4), P, rad(90, 0, 0))
    text("clockt", label, .2, (loc[0], loc[1] - .05, loc[2]), clay("#2a1a3e"), P, font)


def sofa(P, x=0, y=1.0, color="#d9574a", w=2.7):
    m, m2 = surface(color, "fabric"), surface(_shade(color, .82), "fabric")
    box("sofabase", (w, .95, .3), (x, y, .2), m2, P, bevel=.07)
    for s in (1, -1):
        box("sofaseat", (w / 2 - .01, .8, .2), (x + s * w / 4, y - .08, .4), m, P, bevel=.08)
        box("sofaback", (w / 2 - .01, .26, .75), (x + s * w / 4, y + .42, .8), m, P, rad(-7, 0, 0), .1)
        box("sofaarm", (.28, .98, .62), (x + s * (w / 2 + .1), y, .4), m2, P, bevel=.11)
        for k in (.38, -.38):
            cyl("sofaleg", .04, .1, (x + s * (w / 2 - .1), y + k, .05), clay("#3a2018", .5), P)
        box("sofacush", (.46, .17, .46), (x + s * (w / 2 - .34), y + .16, .72),
            surface("#f6c945" if s > 0 else "#2f9c96", "fabric"), P, rad(-16, s * 14, 0), .08)
    for i in range(3):
        box(f"sofablank{i}", (.5, .03 + .015 * i, .24), (x - w / 4, y - .5 + .012 * i, .4 - i * .1), surface("#f3e3c4", "fabric"), P, bevel=.012)


@register(SETS)
def flat(P, o, ctx):
    """Living room at night. Options: clock (text), sofa (y position or false), doorframe."""
    _shell(P, "#2f7f7c", "#a9573f", depth=3.4)
    for i, (r, c) in enumerate(((1.75, "#d9574a"), (1.5, "#f0b45c"), (1.05, "#f3e3c4"), (.8, "#f0b45c"))):
        ball(f"rug{i}", (r, r * .62, .012), (0, .1, .008 + i * .006), surface(c, "fabric"), P, seg=64)
    if o.get("sofa", 1.9):
        sofa(P, 0, o.get("sofa", 1.9))
    box("winf", (1.7, .1, 1.5), (-1.75, 3.27, 2.65), clay("#fbeedb", .5), P)
    box("wing", (1.5, .04, 1.3), (-1.75, 3.21, 2.65), clay("#24357c", .3), P)
    ball("moon", (.2, .03, .2), (-1.45, 3.18, 2.95), glow("#fff3c4", 3), P)
    box("winb", (.06, .06, 1.3), (-1.75, 3.17, 2.65), clay("#fbeedb", .5), P)
    for s in (1, -1):
        for k in range(4):
            cyl(f"curt{s}{k}", .075, 1.75, (-1.75 + s * (.74 + k * .115), 3.13 - .03 * (k % 2), 2.6), surface("#e58a4a", "fabric"), P, bevel=.02)
    cyl("currod", .03, 2.6, (-1.75, 3.1, 3.5), clay("#f6c945", .3, .5), P, rad(0, 90, 0))
    _clock(P, (0, 3.24, 3.15), o.get("clock", "9:47"), ctx.font)
    box("shelf", (1.4, .3, .07), (1.75, 3.15, 2.35), clay("#8a4a2c", .5), P)
    for i, (c, h) in enumerate((("#f6c945", .42), ("#d9344a", .5), ("#7fe0e0", .38), ("#e58ac0", .46))):
        box(f"book{i}", (.11, .2, h), (1.35 + i * .14, 3.12, 2.4 + h / 2), clay(c, .6), P, bevel=.015)
    cyl("pot", .13, .2, (2.15, 3.1, 2.49), clay("#d98a4f", .6), P, top=.16)
    ball("plant", (.24, .2, .26), (2.15, 3.1, 2.78), clay("#3aa66a", .7), P)
    cyl("lampst", .03, 1.6, (2.5, 2.4, .8), clay("#3a2440"), P)
    cyl("lampsh", .34, .4, (2.5, 2.4, 1.75), glow("#ffd08a", 2.2), P, top=.22)
    _bulb(P, (2.5, 2.2, 1.8), watts=48)
    _string_lights(P, 3.2, 3.95)
    _picture(P, -.72, 2.35, .42, .52, 3.26, 3, -3)
    _picture(P, .78, 2.62, .5, .4, 3.26, 5)
    _picture(P, .74, 2.02, .36, .36, 3.26, 8, 4)
    for i in range(7):                                   # radiator under the window
        box(f"radi{i}", (.13, .12, .62), (-2.2 + i * .15, 3.12, .72), clay("#f7f0e2", .35), P, bevel=.05)
    # side table with lamp, mug and magazines
    cyl("stab", .36, .05, (-2.05, 1.95, .62), surface("#b06a3c", "wood"), P)
    cyl("stabl", .035, .6, (-2.05, 1.95, .31), clay("#6a3a28", .5), P)
    cyl("stabb", .2, .03, (-2.05, 1.95, .02), clay("#6a3a28", .5), P)
    ball("tlampb", (.12, .12, .15), (-2.12, 2.02, .78), clay("#2f9c96", .3), P)
    cyl("tlamps", .2, .24, (-2.12, 2.02, 1.04), glow("#ffcf8a", 2.0), P, top=.13)
    _bulb(P, (-2.12, 1.8, 1.05), watts=20)
    cyl("smug", .06, .11, (-1.87, 1.82, .7), clay("#d9344a", .3), P)
    # record player on a low unit
    box("unit", (1.15, .5, .5), (2.3, 2.95, .32), surface("#8a4a2c", "wood"), P, bevel=.03)
    for s in (1, -1):
        box(f"unitd{s}", (.52, .03, .4), (2.3 + s * .28, 2.69, .32), surface("#b06a3c", "wood"), P, bevel=.02)
        ball(f"unitk{s}", .025, (2.3 + s * .07, 2.66, .32), clay("#f6c945", .3), P)
    cyl("deck", .2, .02, (2.15, 2.9, .6), clay("#1a1420", .25), P)
    cyl("deckl", .07, .022, (2.15, 2.9, .602), clay("#d9344a", .5), P)
    _tall_plant(P, -2.95, 2.75, 1.25)
    _tall_plant(P, 3.0, 1.55, 1.0)
    for i, (bx, r) in enumerate(((1.35, 8), (1.18, -14))):   # things left on the floor
        box(f"mag{i}", (.36, .27, .025), (bx, .75 + i * .16, .03 + i * .026), clay(("#7fe0e0", "#e58ac0")[i], .5), P, rad(0, 0, r), .006)
    ball("sock", (.12, .07, .04), (-.62, -1.05, .05), surface("#f6c945", "fabric"), P)
    if o.get("doorframe"):
        for s in (1, -1):
            box(f"frame{s}", (.2, .24, 3.2), (s * 1.5, -.75, 1.6), clay("#f3e3c4", .5), P)


@register(SETS)
def porch(P, o, ctx):
    """What you see from inside when you open your front door at night: frame, street, scooter."""
    y = .2
    m = clay("#2f7f7c", .8)
    for s in (1, -1):
        box(f"inwall{s}", (2.4, .22, 4.4), (s * 2.2, y, 2.2), m, P)
        box(f"frame{s}", (.16, .32, 2.75), (s * 1.0, y, 1.37), clay("#f3e3c4", .5), P)
    box("inwallt", (2.2, .22, 1.7), (0, y, 3.6), m, P)
    box("framet", (2.16, .32, .16), (0, y, 2.8), clay("#f3e3c4", .5), P)
    box("floorsub", (9, 5, .2), (0, y - 2.5, -.16), clay("#4a241c", .9), P)
    for i in range(-7, 8):
        for j in range(3):
            box(f"floor{i}_{j}", (.57, 2.3, .1), (i * .6, y - .9 - j * 2.34 + .55 * (i % 3) - .3, -.05),
                surface(_shade("#a9573f", (.86, .95, 1.04)[(i * 2 + j) % 3]), "wood"), P, bevel=.018)
    box("floorsill", (2.0, .4, .07), (0, y, .0), clay("#f3e3c4", .5), P)
    box("floorout", (16, 14, .2), (0, y + 7, -.12), clay("#5a5580", .85), P)
    ball("mat", (.75, .4, .03), (0, y + .95, .03), clay("#c98a4f", .95), P)
    box("sky", (30, .1, 16), (0, 14, 6), glow("#2b3f9e", .55), P, bevel=0)
    ball("moon", (.7, .1, .7), (-2.1, 13.7, 7.2), glow("#fff3c4", 3), P)
    cols = ["#b5563c", "#d98a4f", "#7a4fa8", "#b5563c"]
    for i in range(4):
        hx = -5.4 + i * 3.6
        box(f"hse{i}", (3.2, 2, 4.6 + i % 2), (hx, 11, 2.3 + (i % 2) / 2), clay(cols[i], .85), P, bevel=.08)
        for k in range(4):
            lit = (i * 3 + k) % 3 != 0
            box(f"hwn{i}{k}", (.7, .06, .8), (hx - .7 + 1.4 * (k % 2), 9.97, 1.5 + 1.7 * (k // 2)),
                glow("#ffcf7a", 2.2) if lit else clay("#2a3a7a", .3), P)
    rng = random.Random(9)
    for i in range(46):                                    # stars, cobbles, bushes
        ball(f"star{i}", rng.uniform(.02, .05), (rng.uniform(-9, 9), 13.8, rng.uniform(5.2, 12)), glow("#fff6d8", 3), P, seg=8)
    for i in range(12):
        for j in range(9):
            box(f"floorcob{i}_{j}", (.52, .4, .06), (-3 + i * .56 + .28 * (j % 2), 1.0 + j * .46, -.02),
                clay(("#6a6494", "#5d5788", "#777099")[rng.randrange(3)], .8), P, bevel=.02)
    for i in range(4):
        hx = -5.4 + i * 3.6
        cyl(f"roof{i}", 2.45, 1.5, (hx, 11, 5.3 + i % 2), surface(("#6a2f3a", "#4a3070")[i % 2], "wood"), P, rad(0, 0, 45), .35, 4, .05)
        box(f"hdoor{i}", (.62, .08, 1.25), (hx, 9.95, .62), clay(("#2f9c96", "#f6c945", "#d9574a", "#58bd72")[i], .5), P)
        box(f"chim{i}", (.35, .35, .9), (hx + .9, 11, 6.2 + i % 2), clay("#8a4a3a", .8), P)
        for k in range(4):
            box(f"sill{i}{k}", (.86, .16, .08), (hx - .7 + 1.4 * (k % 2), 9.93, 1.06 + 1.7 * (k // 2)), clay("#f3e3c4", .6), P)
    for i, bx in enumerate((-3.4, -2.5, 3.1, 4.0)):
        for k in range(5):
            ball(f"bush{i}{k}", .36, (bx + .28 * math.cos(k * 1.3), 6.2 + .2 * math.sin(k * 2), .3 + .16 * (k % 3)),
                 clay(("#2f8f5a", "#3aa66a")[k % 2], .8), P, seg=20)
    cyl("postl", .05, 3.4, (-1.9, 7.2, 1.7), clay("#2a2440", .5), P)
    ball("postb", .2, (-1.9, 7.2, 3.45), glow("#ffd890", 6), P)
    _bulb(P, (-1.9, 6.8, 3.3), watts=160)
    _tall_plant(P, -1.55, .75, .95)
    box("letter", (.42, .1, .3), (1.42, y - .15, 1.55), clay("#d9344a", .35), P, bevel=.03)
    text("number", "9", .26, (-1.42, y - .13, 2.05), clay("#f6c945", .25, .6), P, ctx.font)
    # the scooter
    sx, sy = 1.55, 4.0
    red, dark = clay("#e2364a", .25, coat=.5), clay("#2a2440", .5)
    for k in (-.55, .55):
        torus("wheel", .24, .09, (sx + k, sy, .3), dark, P, rad(90, 0, 0))
    ball("scbody", (.5, .2, .2), (sx + .3, sy, .62), red, P)
    box("scdeck", (.7, .26, .09), (sx - .1, sy, .36), red, P)
    box("scfront", (.12, .32, .75), (sx - .52, sy, .75), red, P, rad(0, -12, 0), .05)
    cyl("schandle", .03, .6, (sx - .6, sy, 1.18), dark, P, rad(90, 0, 0))
    ball("sclamp", .1, (sx - .68, sy, .98), glow("#fff0c0", 5), P)
    box("scbox", (.55, .5, .5), (sx + .42, sy, 1.05), clay("#f6c945", .5), P, bevel=.05)
    text("scboxt", "PIZZA", .15, (sx + .42, sy - .26, 1.05), clay("#d9344a"), P, ctx.font)
    ball("plamp", (.13, .13, .17), (1.35, y - .25, 2.35), glow("#ffd08a", 6), P)
    for ob in P.children:                       # the key light comes from inside the house
        if ob.name.startswith(("inwall", "frame")):
            ob.visible_shadow = False
    for name, col, watts, loc, aim in (("hall", "#ffc58a", 230, (-1.1, -2.6, 3.0), (0, 1.2, 1.2)),
                                       ("outside", "#8fa6ff", 900, (3.5, 5, 8), (0, 10, 2))):
        d = bpy.data.lights.new(name, "AREA")
        d.size, d.energy, d.color = 2.4, watts, hex_rgb(col)[:3]
        lo = bpy.data.objects.new(name, d)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = loc
        look_at(lo, aim)


@register(SETS)
def void(P, o, ctx):
    """Plain colour, for inserts of phones, notes and signs."""
    m = clay(o.get("color", "#3a2358"), .9)
    box("vb", (14, .1, 14), (0, 3.2, 2), m, P, bevel=0)
    box("vf", (14, 14, .1), (0, -2, -.05), m, P, bevel=0)


# =================================================================== props
def _group(P, o):
    at = list(o.get("at", [0, 0, 0])) + [0, 0, 0]
    e = empty("prop", at[:3], P, rad(*o.get("rot", [0, 0, 0])))
    e.scale = (o.get("scale", 1.0),) * 3
    return e


@register(PROPS)
def table(P, o, ctx):
    g = _group(P, o)
    w = o.get("w", 1.7)
    box("ttop", (w, .85, .1), (0, 0, .82), clay(o.get("color", "#d9783f"), .5), g, bevel=.04)
    for sx in (1, -1):
        for sy in (1, -1):
            box("tleg", (.11, .11, .8), (sx * (w / 2 - .12), sy * .32, .4), clay("#8a4a2c", .5), g)
    return g


@register(PROPS)
def desk(P, o, ctx):
    g = _group(P, o)
    box("dtop", (.95, .6, .07), (0, 0, .78), clay("#e9a56b", .5), g)
    for s in (1, -1):
        cyl("dleg", .035, .76, (s * .4, 0, .38), clay("#3b3a63"), g)
    return g


@register(PROPS)
def chair(P, o, ctx):
    g = _group(P, o)
    m = clay(o.get("color", "#2f6fd0"), .5)
    box("seat", (.6, .55, .08), (0, 0, .45), m, g)
    box("bk", (.6, .08, .55), (0, .28, .85), m, g, rad(-8, 0, 0))
    for sx in (1, -1):
        for sy in (1, -1):
            cyl("cleg", .03, .45, (sx * .24, sy * .2, .22), clay("#d8dcf0", .3, .5), g)
    return g


@register(PROPS)
def balloon(P, o, ctx):
    g = _group(P, o)
    ball("bal", (.24, .24, .3), (0, 0, 0), clay(o.get("color", "#ff5c8a"), .18, coat=.5), g)
    tube("bstr", [(0, 0, -.3), (.05, 0, -.8), (-.03, 0, -1.3)], .008, clay("#fbf8f4"), g)
    return g


@register(PROPS)
def cake(P, o, ctx):
    g = _group(P, o)
    for i, (r, c) in enumerate(((.42, "#ff9ab8"), (.31, "#fff3e0"), (.2, "#ff9ab8"))):
        cyl(f"ck{i}", r, .22, (0, 0, .11 + i * .22), clay(c, .5), g, bevel=.04)
    for i in range(5):
        a = i * 2 * math.pi / 5
        cyl(f"cd{i}", .015, .14, (.13 * math.cos(a), .13 * math.sin(a), .73), clay("#7fe0e0"), g)
        ball(f"fl{i}", (.02, .02, .035), (.13 * math.cos(a), .13 * math.sin(a), .83), glow("#ffc23d", 8), g, seg=12)
    return g


@register(PROPS)
def mug(P, o, ctx):
    g = _group(P, o)
    m = clay(o.get("color", "#fbf8f4"), .35)
    cyl("mg", .1, .2, (0, 0, .1), m, g)
    torus("mh", .06, .018, (.12, 0, .1), m, g, rad(90, 0, 0))
    cyl("tea", .085, .01, (0, 0, .2), clay("#a5603a", .2), g)
    return g


@register(PROPS)
def phone(P, o, ctx):
    """Options: image (screenshot or AI picture) or lines (list of texts)."""
    g = _group(P, o)
    box("ph", (.62, .06, 1.2), (0, 0, 0), clay(o.get("color", "#6a3fd0"), .3), g, bevel=.05)
    if o.get("image"):
        plane("phs", .55, 1.1, (0, -.034, 0), picture(ctx.path(o["image"]), 1.0), g)
    else:
        box("phs", (.55, .01, 1.1), (0, -.032, 0), glow("#fdf8f0", 1.0), g, bevel=.004)
        for i, ln in enumerate(o.get("lines", [])):
            text(f"phl{i}", ln, .09 if len(ln) > 8 else .13, (0, -.045, .35 - i * .22),
                 clay("#d9344a" if i == 0 else "#2a1a3e"), g, ctx.font)
    return g


@register(PROPS)
def sign(P, o, ctx):
    """Flat sign or note: lines, color, w, h, image."""
    g = _group(P, o)
    w, h = o.get("w", 1.5), o.get("h", 1.0)
    box("sg", (w, .06, h), (0, 0, 0), clay(o.get("color", "#fdf3dc"), .7), g, bevel=.02)
    if o.get("image"):
        plane("sgi", w * .94, h * .94, (0, -.035, 0), picture(ctx.path(o["image"]), .3), g)
    lines = o.get("lines", [])
    size = o.get("size", min(.3, w / max([len(x) for x in lines] + [1]) * 1.35))
    for i, ln in enumerate(lines):
        text(f"sgl{i}", ln, size, (0, -.045, ((len(lines) - 1) / 2 - i) * size * 1.3),
             clay(o.get("ink", "#3a1a4a")), g, ctx.font)
    return g


@register(PROPS)
def hand(P, o, ctx):
    """Close-up hand for inserts. Options: skin, sleeve, finger."""
    g = _group(P, o)
    sk = clay(o.get("skin", "#c98a5c"), .5)
    capsule("harm", .13, 1.6, (0, 0, -.16), clay(o.get("sleeve", "#22a39a"), .6), g)
    ball("hpalm", (.16, .13, .17), (0, 0, 0), sk, g)
    if o.get("finger", True):
        capsule("hfin", .05, .2, (0, 0, .3), sk, g)
    ball("hth", (.055, .06, .09), (.14, -.04, .05), sk, g, rad(0, 30, 0))
    return g


@register(PROPS)
def pizza_box(P, o, ctx):
    """Closed or open (open: 0..1). Hold it with "hold": "actor.chest", "at": [0, -0.62, 0.36]."""
    g = _group(P, o)
    c = clay("#e9c593", .8)
    box("pzb", (.78, .78, .1), (0, 0, 0), c, g, bevel=.012)
    lid = empty("pzl", (0, .39, .055), g, rad(105 * o.get("open", 0), 0, 0))
    box("pzlid", (.78, .78, .02), (0, -.39, 0), c, lid, bevel=.008)
    if o.get("open"):
        cyl("pzd", .35, .04, (0, 0, .06), clay("#e0a050", .7), g, bevel=.018)
        cyl("pzc", .31, .02, (0, 0, .083), clay("#f8cf5a", .45), g, bevel=.005)
        for i in range(9):
            a, r = i * 2.4, .06 + .024 * i
            cyl(f"pep{i}", .05, .014, (r * math.cos(a), r * math.sin(a), .096), clay("#c8362f", .5), g, bevel=.004)
    else:
        text("pzt", "PIZZA", .17, (0, -.05, .07), clay("#d9344a"), g, ctx.font, rot=(0, 0, 0))
        text("pzf", "PIZZA", .075, (0, -.395, 0), clay("#d9344a"), g, ctx.font)
    return g


@register(PROPS)
def mic(P, o, ctx):
    """Microphone. Use it with "hold": "actor.R"."""
    g = _group(P, o)
    cyl("mich", .035, .24, (0, -.03, -.08), clay("#2a2440", .4), g, top=.028)
    ball("micb", .075, (0, -.03, -.23), clay("#c9cfe8", .3, .6), g)
    return g


@register(PROPS)
def ball_prop(P, o, ctx):
    g = _group(P, o)
    ball("bp", o.get("r", .2), (0, 0, 0), clay(o.get("color", "#fbf8f4"), .3), g)
    return g


@register(PROPS)
def box_prop(P, o, ctx):
    g = _group(P, o)
    box("bx", o.get("size", [.5, .5, .5]), (0, 0, 0), clay(o.get("color", "#c98a4f"), .6), g)
    return g


# =================================================================== effects
def effects(names, focus, ctx):
    ups = []
    for spec in names:
        spec = {"type": spec} if isinstance(spec, str) else spec
        kind, at = spec["type"], spec.get("at", [focus[0], focus[1], 1.3])
        start = spec.get("start", 0.0)
        if kind == "confetti":
            rng = random.Random(7)
            cols = ["#ff5c8a", "#f6c945", "#35c9ff", "#8ee06b", "#fbf8f4"]
            bits = []
            for i in range(110):
                b = box(f"cf{i}", (.06, .008, .04), (0, 0, 0), clay(cols[i % 5]), bevel=0)
                bits.append((b, rng.uniform(-2.4, 2.4), rng.uniform(-1.8, 1.6), rng.uniform(0, 4.6),
                             rng.uniform(.8, 1.5), rng.uniform(0, 6)))

            def up(t, dur, bits=bits):
                for b, x, y, z, v, p in bits:
                    b.location = (focus[0] + x + .12 * math.sin(t * 3 + p), focus[1] + y, (z - v * t) % 4.6)
                    b.rotation_euler = (t * 5 + p, t * 3 + p, p)
        elif kind == "impact":
            e = empty("impact", at)
            rays = []
            for i in range(12):
                a = 2 * math.pi * i / 12
                r = empty(f"ray{i}", (0, 0, 0), e, (0, a, 0))
                rays.append(box(f"rayb{i}", (.03, .02, .22), (0, 0, 0),
                                glow("#ffffff" if i % 2 else "#ffd23d", 3), r))

            def up(t, dur, rays=rays, start=start, size=spec.get("size", .6)):
                q = (t - start) / .32
                for b in rays:
                    b.hide_render = not 0 <= q <= 1
                    b.location.z = size * (.5 + .8 * smooth(q))
                    b.scale = (1, 1, max(.05, 1 - q))
        elif kind == "smoke":
            puffs = [ball(f"puff{i}", .2, (0, 0, 0), clay("#e9e2f5", .9)) for i in range(9)]

            def up(t, dur, puffs=puffs, at=at):
                for i, p in enumerate(puffs):
                    q = (t * .9 + i / 9) % 1
                    p.location = (at[0] + .3 * math.sin(i * 2.3), at[1], at[2] + q * 1.1)
                    p.scale = (.22 * math.sin(q * math.pi) + .001,) * 3
        else:
            raise ValueError(f"unknown effect: {kind}")
        ups.append(up)
    return ups


# =================================================================== camera
# distance, aim height (fraction of the character), camera height, lens
SHOTS = {
    "wide":   (6.6, .52, 1.25, 40), "medium": (4.5, .62, 1.25, 40), "close": (3.1, .66, 1.2, 42),
    "xclose": (2.05, .74, 1.45, 42), "low": (3.6, .66, .35, 34), "top": (5.6, .4, 5.2, 38),
    "two":    (4.9, .60, 1.25, 40), "insert": (2.4, 0, 0, 42), "pov": (3.0, .7, 1.7, 32),
    "over":   (3.4, .68, 1.75, 38),
}


def camera(cam, positions, ctx):
    """positions: actor id -> function(t) returning (x, y, height)."""
    kind = cam.get("type", "medium")
    dist, aim, height, lens = SHOTS[kind]
    data = bpy.data.cameras.new("cam")
    obj = bpy.data.objects.new("cam", data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene.camera = obj
    data.lens = cam.get("lens", lens)
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 36
    data.clip_start = .05
    data.dof.use_dof = kind not in ("wide", "top")
    data.dof.aperture_fstop = cam.get("fstop", 1.1 if kind in ("xclose", "insert") else 1.6)
    dist = cam.get("dist", dist)
    on = cam.get("on")
    on = [on] if isinstance(on, str) else on

    def target(t):
        if "at" in cam:
            return Vector(cam["at"])
        ids = on or list(positions)
        if not ids:
            return Vector((0, 0, 1.2))
        pts = [positions[i](t) for i in ids]
        x = sum(p[0] for p in pts) / len(pts)
        y = min(p[1] for p in pts)
        h = max(p[2] for p in pts)
        return Vector((x, y, h * aim))

    def update(t, dur, gt, bpm):
        q = smooth(t / dur) if dur else 0
        # push eases out: fast at the cut, settling at the end
        out = 1 - (1 - min(1, t / max(.01, dur))) ** 2
        d = dist * (1 - cam.get("push", .10) * out)
        tgt = target(t)
        if "to" in cam:
            tgt = tgt.lerp(Vector(cam["to"]), q)
        ang = math.radians(ramp(cam.get("orbit", [0, 0]), t, dur, dur))
        h = height if "at" not in cam else tgt.z + cam.get("rise", .15)
        h = cam.get("height", h)
        drift = cam.get("drift", .10) * (out - .5)
        shake = cam.get("shake", 0) * math.exp(-max(0, t - cam.get("shake_at", 0)) * cam.get("decay", 5)) \
            * (t >= cam.get("shake_at", 0))
        if kind == "top":
            obj.location = (tgt.x + drift, tgt.y - d * .35, h * d / dist)
        else:
            obj.location = (tgt.x + math.sin(ang) * d + drift, tgt.y - math.cos(ang) * d, h)
        obj.location.x += shake * .09 * math.sin(t * 71)
        obj.location.z += shake * .09 * math.sin(t * 93 + 1)
        look_at(obj, tgt + Vector((cam.get("offset", 0), 0, 0)))
        obj.rotation_euler.rotate_axis("Z", math.radians(cam.get("tilt", 0)) + shake * .03 * math.sin(t * 60))
        data.dof.focus_distance = max(.3, (obj.location - tgt).length - (.45 if on or "at" not in cam else 0))
    return update
