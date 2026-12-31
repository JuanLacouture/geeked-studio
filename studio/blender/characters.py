"""Toy characters built from primitives, plus the rig that animates them.

Characters face -Y (towards the camera), feet at z=0, about 2 units tall.
"""
import math
import random

from mathutils import Vector

from kit import (Dome, ball, box, capsule, clay, cyl, empty, glow, rad, sclera, set_tube,
                 torus, tube)

HEAD_R = (0.56, 0.52, 0.53)

# lid: 1 = fully open, 0 = half closed, -1 = shut. brow: + raises. tilt: + angry V.
FACES = {
    "geeked":     dict(lid=.22, brow=0, tilt=.05, smile=.5, open=0, look=(0, 0), pupil=1.0),
    "neutral":    dict(lid=.62, brow=0, tilt=0, smile=.15, open=0, look=(0, 0), pupil=1.1),
    "focus":      dict(lid=.12, brow=-.03, tilt=.3, smile=0, open=0, look=(0, 0), pupil=.95),
    "suspicious": dict(lid=.18, brow=.02, tilt=.12, smile=-.2, open=0, look=(.8, 0), pupil=.95,
                       brow_split=.07),
    "shock":      dict(lid=1, brow=.10, tilt=-.15, smile=0, open=.85, look=(0, 0), pupil=.8),
    "wide":       dict(lid=1, brow=.07, tilt=-.05, smile=0, open=0, look=(0, 0), pupil=1.15),
    "hype":       dict(lid=.9, brow=.08, tilt=0, smile=.9, open=.75, look=(0, .1), pupil=1.25),
    "happy":      dict(lid=.75, brow=.05, tilt=-.08, smile=1, open=0, look=(0, 0), pupil=1.2),
    "closed":     dict(lid=-1, brow=.02, tilt=-.05, smile=.6, open=0, look=(0, 0), pupil=1),
    "angry":      dict(lid=.35, brow=-.05, tilt=.5, smile=-.5, open=0, look=(0, 0), pupil=.95),
    "sad":        dict(lid=.55, brow=.04, tilt=-.45, smile=-.8, open=0, look=(0, -.4), pupil=1.2),
}

# shoulder (x, y, z) + elbow x, in degrees. y>0 lifts the arm outwards; x<0 swings forward.
_REST = dict(L=(0, 16, 0, -12), R=(0, 16, 0, -12), sit=False)
POSES = {
    "idle": _REST,
    "hands_up": dict(L=(0, 150, 0, -18), R=(0, 150, 0, -18)),
    "one_up": dict(R=(0, 152, 0, -10)),
    "point": dict(R=(-88, 6, 0, -4)),
    "hold": dict(L=(-52, 4, 0, -58), R=(-52, 4, 0, -58)),
    "hold_one": dict(R=(-46, 8, 0, -72)),
    "shush": dict(R=(-62, -4, 24, -104)),
    "think": dict(R=(-48, 0, 18, -118)),
    "shrug": dict(L=(-20, 48, 0, -70), R=(-20, 48, 0, -70)),
    "crossed": dict(L=(-48, -14, 0, -84), R=(-54, -14, 0, -84)),
    "wheel": dict(L=(-74, 8, 0, -22), R=(-74, 8, 0, -22)),
    "press": dict(R=(-78, 34, 0, -8)),
    "press_l": dict(L=(-78, 34, 0, -8)),
    "clap": dict(L=(-60, -10, 0, -50), R=(-60, -10, 0, -50)),
    "sit": dict(L=(-22, 12, 0, -46), R=(-22, 12, 0, -46), sit=True),
    "sit_hold": dict(L=(-52, 4, 0, -58), R=(-52, 4, 0, -58), sit=True),
}

SKINS = {"deep": "#5b3423", "brown": "#8a5233", "tan": "#c98a5c", "light": "#edb58c",
         "pale": "#f5cfae", "green": "#8fbf6a", "blue": "#7fa8d8"}


def smooth(x):
    """Quintic ease: starts and stops with no jerk."""
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def spring(t, length, over=.07):
    """Reaches 1 in about `length` seconds, passes it slightly and settles."""
    if t <= 0:
        return 0.0
    q = t / length
    return smooth(q / 1.15) + over * math.exp(-2.6 * max(0, q - .75)) * math.sin(
        math.pi * max(0, min(2, (q - .6) * 1.35))) * (q > .6)


def route(a):
    """Waypoints of an actor: `at`, then every point of `path` (or just `to`)."""
    pts = [list(a.get("at", [0, 0]))]
    pts += [list(p) for p in (a.get("path") or ([a["to"]] if a.get("to") else []))]
    return [(p + [0, 0, 0])[:3] for p in pts]


def travel(a, t, dur):
    """Position on the route at second t, distance walked, speed (0..1) and heading.
    Corners are rounded, so nobody turns on the spot or cuts through a door frame."""
    pts = [Vector(p) for p in route(a)]
    if len(pts) == 1:
        return pts[0], 0.0, 0.0, None
    seg = [(q - p).length for p, q in zip(pts, pts[1:])]
    total = sum(seg) or 1e-6
    t0, length = a.get("leave", 0) * dur, max(.01, dur * a.get("travel", 1.0))

    def on(d):
        d = max(0.0, min(total, d))
        for p, q, n in zip(pts, pts[1:], seg):
            if d <= n or q is pts[-1]:
                return p.lerp(q, d / n if n else 1)
            d -= n

    def place(k):
        d, r = k * total, min(.28, total * .2)
        return sum((on(d + r * i / 3) for i in (-2, -1, 0, 1, 2)), Vector()) / 5 if 0 < k < 1 else on(d)
    k = smooth((t - t0) / length)
    k1 = smooth((t - t0 + .05) / length)
    here, ahead = place(k), place(k1)
    # near the ends blend the rounding away
    e = min(1, min(k, 1 - k) * 8)
    here = on(k * total).lerp(here, e)
    step = ahead - here
    speed = min(1.0, (k1 - k) * total / .05 / 1.1)
    return here, k * total, speed, (math.atan2(step.x, -step.y) if step.length > 1e-4 else None)


def lerp(a, b, k):
    return a + (b - a) * k


KINDS = {}          # other bodies (an umbrella, a lift...): cast "kind" -> class, see custom.py


class Life:
    """Never-ending movement. Slow waves that do not repeat together, a soft groove on the
    beat and quick eye darts. It runs on global time, so it does not restart on every cut."""

    def __init__(self, phase, gt, bpm, amount=1.0):
        self.T, self.p, self.k = gt + phase * 3.1, phase, amount
        self.beat = gt * bpm / 60

    def wave(self, hz, shift=0.0):
        """Two mixed sines, about -1..1."""
        w = 2 * math.pi * hz * self.T
        return self.k * (.68 * math.sin(w + shift) + .32 * math.sin(w * 2.17 + shift * 1.7 + self.p))

    def groove(self, shift=0.0):
        """0..1..0 once per beat."""
        return self.k * (.5 - .5 * math.cos(2 * math.pi * self.beat + shift))

    def dart(self, every=.85):
        """Eye target that jumps to a new place now and then, in about 3 frames."""
        def spot(i):
            r = random.Random(f"{self.p:.3f}{i}")
            return r.uniform(-1, 1), r.uniform(-.7, .7)
        q = self.T / every
        i = math.floor(q)
        a, b, m = spot(i - 1), spot(i), smooth((q - i) * every / .11)
        return self.k * lerp(a[0], b[0], m), self.k * lerp(a[1], b[1], m)


class Character:
    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        rng = random.Random(name)
        self.phase = rng.random() * 10
        self.blink_offset = rng.random() * 3
        skin_hex = SKINS.get(spec.get("skin", "tan"), spec.get("skin", "tan"))
        self.skin = clay(skin_hex, .5)
        self.hair = clay(spec.get("hair_color", "#3a2226"), .6)
        self.top = clay(spec.get("top_color", "#22a39a"), .6)
        self.legs_mat = clay(spec.get("legs_color", "#3b3a63"), .65)
        self.shoe = clay(spec.get("shoe_color", "#f4f1ee"), .45)
        self.dark = clay("#2a1420", .5)
        self.white = clay("#fbf8f4", .4)
        self.red = spec.get("red", 0.0)
        self.root = empty(name)
        self.root.scale = (spec.get("scale", 1.0),) * 3
        self._body()
        self._head()
        self._hair()
        self._extras()

    # ------------------------------------------------------------ body
    def _body(self):
        n, wide = self.name, self.spec.get("width", 1.0)
        self.hips = empty(n + "_hips", (0, 0, .46), self.root)
        ball(n + "_torso", (.31 * wide, .26 * wide, .36), (0, 0, .24), self.top, self.hips)
        ball(n + "_hem", (.265 * wide, .235 * wide, .19), (0, 0, .06), self.top, self.hips)
        self.legs, self.knees = {}, {}
        self.shoulders, self.elbows, self.hands = {}, {}, {}
        for side, s in (("L", 1), ("R", -1)):
            hip = empty(f"{n}_hip{side}", (s * .14, 0, .02), self.hips)
            capsule(f"{n}_thigh{side}", .115, .17, mat=self.legs_mat, parent=hip)
            knee = empty(f"{n}_knee{side}", (0, 0, -.17), hip)
            capsule(f"{n}_shin{side}", .108, .16, mat=self.legs_mat, parent=knee)
            ball(f"{n}_shoe{side}", (.12, .18, .09), (0, -.055, -.225), self.shoe, knee)
            self.legs[side], self.knees[side] = hip, knee
            sh = empty(f"{n}_sh{side}", (s * .27 * wide, 0, .43), self.hips)
            sh.rotation_mode = "XYZ"
            capsule(f"{n}_arm{side}", .098, .21, mat=self.top, parent=sh, end=.088)
            el = empty(f"{n}_el{side}", (0, 0, -.21), sh)
            capsule(f"{n}_fore{side}", .086, .17, mat=self.top, parent=el, end=.08)
            hand = empty(f"{n}_hand{side}", (0, 0, -.27), el)
            ball(f"{n}_palm{side}", (.095, .085, .1), mat=self.skin, parent=hand)
            ball(f"{n}_thumb{side}", (.04, .04, .06), (-s * .075, -.045, .02), self.skin,
                 hand, rad(0, s * 30, 0))
            self.shoulders[side], self.elbows[side], self.hands[side] = sh, el, hand
        self.finger = capsule(n + "_finger", .036, .1, (0, -.02, -.06), self.skin,
                              self.hands["R"])

    # ------------------------------------------------------------ head
    def on_head(self, x, z, out=0.0):
        """Point on the front of the head and the rotation that faces outwards."""
        a, b, c = HEAD_R
        k = max(0.0, 1 - (x / a) ** 2 - (z / c) ** 2)
        y = -b * math.sqrt(k)
        nrm = Vector((x / a ** 2, y / b ** 2, z / c ** 2)).normalized()
        yaw = math.atan2(nrm.x, -nrm.y)
        pitch = math.asin(max(-1, min(1, nrm.z)))
        return Vector((x, y, z)) + nrm * out, (-pitch, 0, yaw)

    def _head(self):
        n = self.name
        self.neck = empty(n + "_neck", (0, 0, .53), self.hips)
        self.head = empty(n + "_head", (0, 0, .47), self.neck)
        ball(n + "_skull", HEAD_R, mat=self.skin, parent=self.head, seg=48)
        for s in (1, -1):
            ball(f"{n}_ear{s}", (.07, .06, .1), (s * .55, .02, -.03), self.skin, self.head)
        loc, rot = self.on_head(0, -.075, .02)
        nose = clay(self.spec.get("nose_color", "#e08a5e"), .4) \
            if "nose_color" in self.spec else self.skin
        ball(n + "_nose", (.08, .07, .062), loc, nose, self.head, rot)

        self.eyes = {}
        iris = clay(self.spec.get("iris_color", "#5a2f1f"), .25)
        pupil = clay("#160a18", .12, coat=.6)
        spark = glow("#ffffff", 2.2)
        big = self.spec.get("eye", 1.0)
        for side, s in (("L", 1), ("R", -1)):
            loc, rot = self.on_head(s * .225, .06)
            rot = (rot[0] * .6, 0, rot[2] * .75)
            eye = empty(f"{n}_eye{side}", loc, self.head, rot)
            eye.scale = (big,) * 3
            R = (.185, .075, .2)
            white = ball(f"{n}_sclera{side}", R, mat=sclera(f"{n}_sclera{side}"),
                         parent=eye, seg=48)
            white["red"] = float(self.red)
            look = empty(f"{n}_look{side}", (0, -.066, 0), eye)
            ball(f"{n}_iris{side}", (.102, .022, .132), mat=iris, parent=look)
            ball(f"{n}_pupil{side}", (.08, .022, .108), (0, -.007, 0), pupil, look)
            sparks = [((-.028 + .017 * math.cos(a), -.03, .042 + .017 * math.sin(a)), .0062)
                      for a in (math.pi / 2 + i * 2 * math.pi / 5 for i in range(5))]
            sparks.append(((.034, -.029, -.04), .0105))
            for i, (p, r) in enumerate(sparks):
                ball(f"{n}_spark{side}{i}", (r, r * .5, r), p, spark, look, seg=12)
            lid = Dome(f"{n}_lid{side}", (.196, .108, .211), (0, 0, 0), self.skin, eye, .3)
            shut = tube(f"{n}_shut{side}", [(-.16, -.098, -.01), (0, -.112, -.03),
                                            (.16, -.098, -.01)], .011, self.dark, eye)
            bl, br = self.on_head(s * .225, .315, .06)
            brow = empty(f"{n}_brow{side}", bl, self.head, (br[0] * .5, 0, br[2] * .8))
            tube(f"{n}_browm{side}", [(-.13, .012, -.018), (0, -.008, .02), (.13, .012, -.018)],
                 .034 * self.spec.get("brow", 1.0), self.hair, brow)
            self.eyes[side] = dict(eye=eye, white=white, look=look, lid=lid, shut=shut,
                                   brow=brow, brow_z=bl.z, s=s)

        loc, rot = self.on_head(0, -.255, .004)
        self.mouth = empty(n + "_mouth", loc, self.head, (rot[0] * .8, 0, 0))
        self.line = tube(n + "_line", [(-.09, 0, 0), (0, 0, 0), (.09, 0, 0)], .0095,
                         self.dark, self.mouth)
        self.gape = empty(n + "_gape", (0, 0, 0), self.mouth)
        ball(n + "_hole", (.1, .035, .085), mat=clay("#3b0d1e", .6), parent=self.gape)
        ball(n + "_teeth", (.068, .02, .022), (0, -.024, .052), self.white, self.gape)
        ball(n + "_tongue", (.058, .02, .03), (0, -.026, -.042), clay("#e2607a", .45), self.gape)
        self.tears = []
        for s in (1, -1):
            loc, _ = self.on_head(s * .25, -.13, .03)
            t = ball(f"{n}_tear{s}", (.03, .022, .045), loc, clay("#7fd4ff", .1, coat=1), self.head)
            self.tears.append((t, loc))

    # ------------------------------------------------------------ hair and outfit
    def _hair(self):
        n, h, style = self.name, self.head, self.spec.get("hair", "curls")
        rng = random.Random(n + style)
        R = (HEAD_R[0] * 1.035, HEAD_R[1] * 1.045, HEAD_R[2] * 1.045)

        def cap(mat, cut, tilt=-14, r=R):
            Dome(n + "_cap", r, (0, .012, .012), mat, h, cut, rad(tilt, 0, 0))

        def over(az, el, k=1.0):
            """Point over the scalp. az 0 = front, el 90 = crown."""
            a, e = math.radians(az), math.radians(el)
            return (R[0] * k * math.sin(a) * math.cos(e), -R[1] * k * math.cos(a) * math.cos(e),
                    R[2] * k * math.sin(e))

        if style == "curls":
            cap(self.hair, .42)
            for i in range(90):
                az, el = rng.uniform(-180, 180), rng.uniform(34, 88)
                if abs(az) < 60:
                    el = max(el, 47)
                elif abs(az) > 100:
                    el = rng.uniform(5, 85)
                ball(f"{n}_curl{i}", rng.uniform(.075, .115), over(az, el, 1.03), self.hair, h, seg=16)
        elif style == "locs":
            cap(self.hair, .45)
            for i in range(15):
                az = -168 + i * 24
                last = 34 if abs(az) < 50 else -12
                steps = 8 if last > 0 else 12
                for j in range(steps):
                    el = 86 + (last - 86) * j / (steps - 1)
                    ball(f"{n}_loc{i}_{j}", .062, over(az, el, 1.07 + .02 * math.sin(j)),
                         self.hair, h, seg=16)
        elif style == "crop":
            cap(self.hair, .5, -10)
            for i in range(9):
                ball(f"{n}_fr{i}", (.085, .075, .085), over(-68 + i * 17, 37, 1.02), self.hair, h, seg=20)
        elif style == "bun":
            cap(self.hair, .46, -12)
            for i in range(11):
                ball(f"{n}_wave{i}", .095, over(-90 + i * 18, 38, 1.02), self.hair, h, seg=20)
            ball(n + "_bun", .2, (0, .05, .66), self.hair, h)
        elif style == "spiky":
            cap(self.hair, .45)
            for i in range(26):
                az, el = rng.uniform(-150, 150), rng.uniform(42, 85)
                p = Vector(over(az, el, 1.0))
                o = cyl(f"{n}_spk{i}", .085, .26, p * 1.12, self.hair, h, top=.008, seg=16, bevel=0)
                o.rotation_euler = p.to_track_quat("Z", "Y").to_euler()
        elif style == "long":
            cap(self.hair, .42)
            for s in (1, -1):
                for j in range(6):
                    ball(f"{n}_lock{s}{j}", (.13, .14, .13), (s * .52, .1, .25 - j * .15), self.hair, h, seg=20)
        elif style == "beanie":
            m = clay(self.spec.get("hat_color", "#7b4bd1"), .75)
            cap(m, .55, -15, (R[0] * 1.01, R[1] * 1.02, R[2] * 1.12))
            o = torus(n + "_rim", .475, .062, (0, .02, .345), m, h, rad(-17, 0, 0))
            o.scale = (1.0, .95, 1)
            ball(n + "_pom", .11, (0, .16, .66), clay("#f6c945", .8), h)
            for s in (1, -1):
                for i in range(27):
                    az, el = 60 + (i % 9) * 14.5 + (i // 9) * 5, 24 - (i // 9) * 17
                    ball(f"{n}_curl{s}{i}", .085 + .012 * (i % 3), over(s * az, el, 1.02), self.hair, h, seg=16)

    def _extras(self):
        n, h, extras = self.name, self.head, self.spec.get("extras", [])
        outfit = self.spec.get("outfit", "hoodie")
        if outfit == "hoodie":
            t = torus(n + "_hood", .2, .085, (0, .06, .5), self.top, self.hips, rad(12, 0, 0))
            t.scale = (1.15, 1.1, 1)
            for s in (1, -1):
                tube(f"{n}_cord{s}", [(s * .06, -.215, .45), (s * .066, -.262, .34),
                                      (s * .07, -.274, .22)], .012, self.white, self.hips)
            ball(n + "_pocket", (.17, .06, .085), (0, -.225, .09), self.top, self.hips)
        elif outfit == "suit":
            ball(n + "_shirt", (.105, .05, .2), (0, -.222, .32), self.white, self.hips)
            box(n + "_tie", (.05, .02, .22), (0, -.278, .28),
                clay(self.spec.get("tie_color", "#d9344a"), .5), self.hips, rad(6, 0, 0), .012)
        elif outfit == "cardigan":
            for i in range(3):
                ball(f"{n}_btn{i}", (.022, .014, .022), (0, -.262 - .004 * i, .34 - i * .1),
                     clay("#f6c945", .4), self.hips, seg=12)
            torus(n + "_pearls", .16, .024, (0, -.02, .53), self.white, self.hips)
        if "glasses" in extras:
            m = clay(self.spec.get("glasses_color", "#2b1a30"), .3)
            for s in (1, -1):
                loc, rot = self.on_head(s * .225, .06, .13)
                torus(f"{n}_gl{s}", .215, .018, loc, m, h, (rot[0] * .6 + math.pi / 2, 0, rot[2] * .6))
            a = self.on_head(0, .06, .13)[0]
            tube(n + "_bridge", [(-.04, a.y, .07), (0, a.y - .01, .085), (.04, a.y, .07)], .016, m, h)
        if "moustache" in extras:
            for s in (1, -1):
                loc, rot = self.on_head(s * .075, -.185, .03)
                ball(f"{n}_mo{s}", (.095, .035, .04), loc, self.hair, h, (rot[0], s * .3, rot[2]))
        if "helmet" in extras:
            m = clay(self.spec.get("hat_color", "#e2364a"), .22, coat=.5)
            Dome(n + "_helmet", tuple(r * 1.16 for r in HEAD_R), (0, .03, .03), m, h, .36, rad(-13, 0, 0))
            t = torus(n + "_helmrim", .57, .035, (0, .06, .24), self.white, h, rad(-13, 0, 0))
            t.scale = (1, .95, 1)
            for s in (1, -1):
                tube(f"{n}_strap{s}", [(s * .55, .0, .1), (s * .5, -.12, -.25), (s * .2, -.2, -.5)], .018,
                     self.dark, h)
        if "cap" in extras:
            m = clay(self.spec.get("hat_color", "#d9344a"), .6)
            Dome(n + "_capd", tuple(r * 1.09 for r in HEAD_R), (0, 0, .03), m, h, .32, rad(-8, 0, 0))
            ball(n + "_peak", (.34, .3, .035), (0, -.52, .24), m, h, rad(8, 0, 0))

    # ------------------------------------------------------------ animation
    def pose(self, a, t, dur, voice, gt, bpm):
        """a: actor dict from the storyboard, t: seconds inside the shot, voice: 0..1
        loudness (only for the speaker), gt: global time (for dancing on the beat)."""
        def ramp(value, delay=0.0, length=None):
            """A number, or [from, to] eased over the shot."""
            if isinstance(value, (list, tuple)):
                length = length or max(.35, dur * .6)
                return lerp(value[0], value[1], smooth((t - delay) / length))
            return value

        life = Life(self.phase, gt, bpm, a.get("life", self.spec.get("life", 1.55)))
        # face, optionally [from, to]: the change happens at `turn` (0..1 of the shot)
        face = a.get("face", self.spec.get("face", "neutral"))
        turn_at = a.get("turn", .4) * dur
        if isinstance(face, list):
            k = spring(t - turn_at, .22, .10)
            fa, fb = FACES[face[0]], FACES[face[1]]
        else:
            k, fa = 1, FACES[face]
            fb = fa

        def F(key, default=0.0):
            return lerp(fa.get(key, default), fb.get(key, default), k)

        look = [lerp(fa["look"][i], fb["look"][i], k) for i in (0, 1)]
        if "look" in a:
            tgt = a["look"]
            if isinstance(tgt[0], (list, tuple)):
                q = smooth((t - turn_at + .1) / .14)
                tgt = [lerp(tgt[0][i], tgt[1][i], q) for i in (0, 1)]
            look = list(tgt)
        dart = life.dart()
        look = [look[0] + .16 * dart[0], look[1] + .13 * dart[1]]

        # ---- body placement
        anim = a.get("anim", "")
        anims = anim.split("+") if anim else []
        (x, y, z), dist, speed, heading = travel(a, t, dur)
        walk = speed if "slide" not in anims else 0.0
        turn = math.radians(ramp(a.get("yaw", 0)))
        if walk and heading is not None and a.get("turn_body", True):
            # face where you walk, coming back to the pose as you stop
            diff = (heading - turn + math.pi) % (2 * math.pi) - math.pi
            turn += diff * smooth(walk * 1.6) * .9
        roll = pitch = bob = 0.0
        ph = t * 2 * math.pi
        breathe = math.sin(t * 2.4 + self.phase)
        squash = 1 + .008 * breathe
        beat = gt * bpm / 60
        hop = .5 - .5 * math.cos(2 * math.pi * beat)      # smooth at the top and the bottom
        nod = shake = 0.0
        arms_extra = {"L": [0, 0, 0, 0], "R": [0, 0, 0, 0]}

        # talking moves the hands too
        chat = 1.0 if voice is not None and a.get("_speaks") else 0.0
        for side, sg in (("L", 1), ("R", -1)):
            arms_extra[side][0] += 6.5 * life.wave(.47, sg * 1.1) - chat * 9 * (.5 + .5 * life.wave(1.25, sg))
            arms_extra[side][1] += 4.5 * life.wave(.36, 2 + sg) + chat * 7 * life.wave(.9, sg * 2)
            arms_extra[side][3] += 9.0 * life.wave(.55, sg * .8) - chat * 20 * (.5 + .5 * life.wave(1.4, sg * 1.4))
        if walk or "walk" in anims:
            w = max(walk, 1.0 if "walk" in anims else 0.0)
            # the step follows the distance covered, so the feet do not skate
            stride = dist / .62 * math.pi if dist else ph * 1.6
            s, c = math.sin(stride), math.cos(stride)
            bob += .03 * w * (.5 - .5 * math.cos(2 * stride))
            roll += .045 * w * s
            pitch += .05 * w
            for side, sg in (("L", 1), ("R", -1)):
                self.legs[side].rotation_euler = (-sg * .62 * s * w, 0, 0)
                self.knees[side].rotation_euler = (w * .55 * (.5 + .5 * sg * c), 0, 0)
                arms_extra[side][0] = sg * 24 * s * w
        if "dance" in anims:
            sway = math.sin(math.pi * beat)
            bob += .06 * hop
            squash *= 1 + .035 * (hop - .5)
            x += .05 * sway
            roll += .07 * sway
            turn += .16 * math.sin(math.pi * beat / 2)
            nod += .08 * math.cos(2 * math.pi * beat - .7)
            for side, sg in (("L", 1), ("R", -1)):
                arms_extra[side][1] += 9 * math.sin(math.pi * beat - .5 + sg * .6)
                arms_extra[side][3] += 14 * math.sin(math.pi * beat - .9 + sg * .6)
        if "nod" in anims:
            nod += .20 * math.sin(math.pi * beat)
        if "shake" in anims:
            shake += .28 * math.sin(ph * 1.35) * smooth(t / .3)
        if "tremble" in anims:
            x += .008 * math.sin(ph * 17)
            roll += .012 * math.sin(ph * 13)
        if "jump" in anims:
            q = min(1, t / .45)
            bob += .32 * 4 * q * (1 - q)
        if "pop" in anims:
            q = min(1, t / .28)
            squash *= 1 + .22 * math.sin(q * math.pi * 2) * (1 - q)
        if "lie" in anims:
            pitch = -math.pi / 2
            z += .3
        if "float" in anims:
            z += .06 * math.sin(ph * .5) + .1
        if "wave" in anims:
            arms_extra["R"][1] = 16 * math.sin(ph * 2.2)
        if "clap" in anims:
            c = 16 * (0.5 + .5 * math.sin(ph * 3.4))
            arms_extra["L"][1] = arms_extra["R"][1] = c

        # ---- pose, optionally [from, to]
        pose = a.get("pose", "idle")
        pk = 1.0
        lag = {"L": 1.0, "R": 1.0}
        if isinstance(pose, list):
            pk = smooth((t - turn_at) / .5)
            lag = {"R": spring(t - turn_at, .42), "L": spring(t - turn_at - .05, .42)}
            pa, pb = POSES[pose[0]], POSES[pose[1]]
        else:
            pa = pb = POSES[pose]
        sit = lerp(float(pa.get("sit", False)), float(pb.get("sit", False)), pk)
        for side, sg in (("L", 1), ("R", -1)):
            A = pa.get(side, _REST[side])
            B = pb.get(side, _REST[side])
            k_arm = lag[side]
            # the forearm drags behind the shoulder
            k_el = spring(t - turn_at - (.08 if side == "R" else .13), .42) if isinstance(pose, list) else 1
            v = [lerp(A[i], B[i], k_el if i == 3 else k_arm) + arms_extra[side][i] for i in range(4)]
            sway = 1.5 * math.sin(t * 2.1 + self.phase + sg)
            self.shoulders[side].rotation_euler = rad(v[0] + sway, -sg * v[1], sg * v[2])
            self.elbows[side].rotation_euler = rad(v[3], 0, 0)
            if not (walk or "walk" in anims):
                self.legs[side].rotation_euler = rad(-86 * sit, 0, 0)
                self.knees[side].rotation_euler = rad(80 * sit, 0, 0)
        self.finger.hide_render = pose not in ("point", "shush", "press") and not (
            isinstance(pose, list) and pose[1] in ("point", "shush", "press"))

        self.root.location = (x, y, z + bob)
        self.root.rotation_euler = (pitch, roll, turn)
        # weight goes from one foot to the other: hips and torso travel, feet stay planted
        calm = (1 - .6 * walk) * (1 - .55 * sit)
        shift = .036 * calm * life.wave(.43)
        lean = .055 * calm * life.wave(.43, -.55) + .016 * life.wave(1.03)
        twist = .10 * calm * life.wave(.31, 1.2)
        dip = .020 * calm * life.groove()
        self.hips.location = (shift, .012 * life.wave(.38, .7), .46 + a.get("seat", .0) * sit - dip)
        self.hips.rotation_euler = (.022 * life.wave(.52, 2.1), lean, twist)
        self.hips.scale = (2 - squash, 2 - squash, squash)
        for side, sg in (("L", 1), ("R", -1)):
            leg = self.legs[side]
            leg.rotation_euler[1] = shift / .42 - lean
            leg.rotation_euler[2] = -twist
            leg.scale[2] = 1 - dip / .36
            if sit:                                       # dangling legs swing
                self.knees[side].rotation_euler[0] += sit * .20 * life.wave(.72, sg * 1.5)
            self.shoulders[side].location.z = .43 + .012 * life.wave(.62, sg * .5) + .01 * breathe

        # ---- head follows the eyes a moment later
        def eased(v):
            return lerp(v[0], v[1], spring(t - .08 - a.get("head_at", 0) * dur, .5, .05)) \
                if isinstance(v, (list, tuple)) else v
        hy, hp, hr = [math.radians(eased(v)) for v in a.get("head", [0, 0, 0])]
        idle_y = .025 * math.sin(t * 1.3 + self.phase)
        self.neck.rotation_euler = (
            -hp - nod + .015 * breathe - .06 * voice + .04 * life.wave(.41, .9) + .035 * life.groove(-.6),
            hr - lean * .55 + .075 * life.wave(.33, 2.4),
            hy + shake + idle_y - twist * .5 + .085 * life.wave(.37, .4))

        # ---- eyes
        red = ramp(a.get("red", self.red), 0, max(.4, dur * .75))
        lid = ramp(a.get("lid", F("lid")))
        if -.7 < lid < .97:
            lid += .055 * life.wave(.53, .3)
        cyc = (t + self.blink_offset) % 2.9
        if a.get("blink", True) and lid > -.5 and cyc < .13:
            lid = lerp(lid, -1, math.sin(cyc / .13 * math.pi))
        pupil = F("pupil", 1)
        for side, e in self.eyes.items():
            closed = lid < -.72
            e["white"].hide_render = closed
            for ch in e["look"].children:
                ch.hide_render = closed
            e["shut"].hide_render = not closed
            e["lid"].obj.hide_render = lid > .97
            e["lid"].cut(lid)
            lx, lz = look[0] * .062, look[1] * .055
            ly = -.066 * math.sqrt(max(.1, 1 - (lx / .185) ** 2 - (lz / .2) ** 2))
            e["look"].location = (lx, ly, lz - .012)
            e["look"].rotation_euler = (-lz * 1.6, 0, lx * 2.2)
            e["look"].scale = (pupil, 1, pupil)
            if abs(e["white"]["red"] - red) > .004:
                e["white"]["red"] = float(red)
                e["white"].update_tag()
            s = e["s"]
            split = F("brow_split") * (1 if side == "L" else -.3)
            e["brow"].location.z = e["brow_z"] + F("brow") + split + .02 * voice + .011 * life.wave(.58, s * .9)
            e["brow"].rotation_euler[1] = -s * (F("tilt") + .07 * life.wave(.44, s * 1.4))

        # ---- mouth
        talk = min(1, voice * 1.25)
        opening = max(F("open") * (.55 + .45 * talk if voice else 1), talk)
        smile = F("smile") + .16 * life.wave(.49, 1.9)
        show = opening > .12
        self.gape.scale = (.75 + .35 * abs(smile) + .1 * opening, 1, max(.12, opening))
        for ch in self.gape.children:
            ch.hide_render = not show
        self.line.hide_render = show
        c, w = .035 * smile, .085 + .02 * abs(smile)
        skew = .012 if smile > .2 and smile < .8 else 0
        set_tube(self.line.data, [(-w, .006, c - skew), (0, -.008, -c * .6), (w, .006, c + skew)])

        # ---- tears
        crying = a.get("tears", False)
        for i, (obj, loc) in enumerate(self.tears):
            obj.hide_render = not crying
            q = (t * 1.1 + i * .5) % 1
            obj.location = (loc.x, loc.y + .05 * q, loc.z - .26 * q)
