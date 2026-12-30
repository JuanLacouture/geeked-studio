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
                 rad, text, torus, tube)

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
def _shell(P, wall, floor, w=7.0, depth=2.6, h=4.2, sides=True, planks=True):
    m = clay(wall, .8)
    box("wall", (w, .2, h), (0, depth, h / 2), m, P)
    if sides:
        for s in (1, -1):
            box(f"side{s}", (.2, 6, h), (s * w / 2, depth - 3, h / 2), m, P)
    f = clay(floor, .7)
    box("floor", (w + 4, 14, .2), (0, depth - 5, -.1), f, P)
    if planks:
        dark = clay(_shade(floor, .78), .8)
        for i in range(-5, 6):
            box(f"seam{i}", (.025, 14, .01), (i * .95, depth - 5, .003), dark, P, bevel=0)


def _shade(hexa, k):
    hexa = hexa.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, int(int(hexa[i:i+2], 16) * k))):02x}" for i in (0, 2, 4))


def _lamp(P, x, y, z=3.2, color="#e08a3c"):
    cyl("cord", .012, 1.4, (x, y, z + .75), clay("#2a1a2e"), P, bevel=0)
    cyl("shade", .36, .2, (x, y, z), clay(color, .5), P, top=.16)
    ball("bulb", (.24, .24, .05), (x, y, z - .1), glow("#ffdf9a", 5), P)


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
    _lamp(P, 0, 1.0, 3.55, "#d9344a")


@register(SETS)
def office(P, o, ctx):
    _shell(P, "#6a4aa8", "#4a4576", depth=3.0)
    for s in (1, -1):
        box(f"win{s}", (1.5, .06, 1.5), (s * 1.6, 2.88, 2.6), glow("#9fd2ff", 1.3), P)
        box(f"winb{s}", (.06, .1, 1.5), (s * 1.6, 2.84, 2.6), clay("#e9e2f5"), P)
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
