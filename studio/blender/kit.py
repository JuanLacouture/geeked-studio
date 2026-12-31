"""Low-level building blocks: materials, primitives, parenting helpers.

Everything is made of rounded primitives (spheres, capsules, bevelled boxes) with
matte clay materials. That is what gives the format its toy look.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def hex_rgb(value):
    """'#rrggbb' (sRGB) -> linear RGBA."""
    if not isinstance(value, str):
        return tuple(value) + ((1.0,) if len(value) == 3 else ())
    value = value.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


# --------------------------------------------------------------- materials
def _principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _new_mat(name):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat


def clay(color, rough=0.55, metal=0.0, coat=0.0):
    key = f"clay_{color}_{rough}_{metal}_{coat}"
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = _new_mat(key)
    p = _principled(mat)
    p.inputs["Base Color"].default_value = hex_rgb(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    return mat


def surface(color, kind="plaster", scale=1.0):
    """Big surfaces (walls, floors): colour that varies a little and soft relief, so they do
    not read as a flat sheet. kind: plaster, wood or fabric."""
    key = f"surf_{color}_{kind}_{scale}"
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = _new_mat(key)
    nt, p = mat.node_tree, _principled(mat)
    n, l = nt.nodes, nt.links
    coord, mapping = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    stretch, freq, spread, relief = {"plaster": ((1, 1, 1), 1.3, .16, .10), "wood": ((7, .7, 7), 1.6, .30, .12),
                                     "fabric": ((1, 1, 1), 9, .12, .22)}[kind]
    mapping.inputs["Scale"].default_value = stretch
    l.new(coord.outputs["Object"], mapping.inputs["Vector"])
    big, fine = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = freq * scale
    big.inputs["Detail"].default_value = 3
    fine.inputs["Scale"].default_value = (60 if kind == "fabric" else 22) * scale
    ramp = n.new("ShaderNodeValToRGB")
    base = hex_rgb(color)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .7
    ramp.color_ramp.elements[0].color = (*(c * (1 - spread) for c in base[:3]), 1)
    ramp.color_ramp.elements[1].color = (*(min(1, c * (1 + spread)) for c in base[:3]), 1)
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = relief
    bump.inputs["Distance"].default_value = .03
    for t in (big, fine):
        l.new(mapping.outputs["Vector"], t.inputs["Vector"])
    noise = lambda t: next(o for o in t.outputs if o.type == "VALUE")  # noqa: E731
    l.new(noise(big), ramp.inputs[0])
    l.new(ramp.outputs[0], p.inputs["Base Color"])
    l.new(noise(fine), bump.inputs["Height"])
    l.new(bump.outputs[0], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = .62 if kind == "wood" else .85
    return mat


def glow(color, strength=4.0):
    key = f"glow_{color}_{strength}"
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = _new_mat(key)
    p = _principled(mat)
    p.inputs["Base Color"].default_value = (0, 0, 0, 1)
    p.inputs["Emission Color"].default_value = hex_rgb(color)
    p.inputs["Emission Strength"].default_value = strength
    return mat


def picture(path, emission=0.0):
    """Material showing an image file (AI backdrops, posters, screens)."""
    key = f"pic_{path}_{emission}"
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = _new_mat(key)
    nt, p = mat.node_tree, _principled(mat)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.8
    if emission:
        nt.links.new(tex.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emission
    return mat


def sclera(name):
    """Eye white with a radial white -> pink/red gradient.

    The redness is the 'red' custom property of the eye object (0..1), so it can
    be animated: this is the "eyes going red" effect.
    """
    mat = _new_mat(name)
    nt, p = mat.node_tree, _principled(mat)
    n, l = nt.nodes, nt.links
    coord = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    comb = n.new("ShaderNodeCombineXYZ")
    length = n.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.42
    ramp.inputs["From Max"].default_value = 1.0
    ramp.interpolation_type = "SMOOTHSTEP"
    attr = n.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = "red"
    # rim colour goes from white to deep pink-red, centre to pale pink
    rim = n.new("ShaderNodeMix"); rim.data_type = "RGBA"
    core = n.new("ShaderNodeMix"); core.data_type = "RGBA"
    out = n.new("ShaderNodeMix"); out.data_type = "RGBA"

    def rgba(node, which):
        return [s for s in node.inputs if s.type == "RGBA"][which]

    def fac(node):
        return next(s for s in node.inputs if s.enabled and s.type == "VALUE")

    def res(node):
        return next(s for s in node.outputs if s.type == "RGBA")

    rgba(rim, 0).default_value = hex_rgb("#f7f3f5")
    rgba(rim, 1).default_value = hex_rgb("#ef4f6b")
    rgba(core, 0).default_value = hex_rgb("#ffffff")
    rgba(core, 1).default_value = hex_rgb("#ffc4cf")
    l.new(coord.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["X"], comb.inputs["X"])
    l.new(sep.outputs["Z"], comb.inputs["Z"])
    l.new(comb.outputs[0], length.inputs[0])
    l.new(length.outputs["Value"], ramp.inputs["Value"])
    l.new(attr.outputs["Fac"], fac(rim))
    l.new(attr.outputs["Fac"], fac(core))
    l.new(ramp.outputs["Result"], fac(out))
    l.new(res(core), rgba(out, 0))
    l.new(res(rim), rgba(out, 1))
    l.new(res(out), p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.3
    return mat


# --------------------------------------------------------------- objects
def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    o.rotation_euler = rot
    return link(o, parent)


_MESHES = {}


def reset_cache():
    _MESHES.clear()


def _mesh(key, builder, smooth=True):
    me = _MESHES.get(key)
    if me is None:
        bm = bmesh.new()
        builder(bm)
        me = bpy.data.meshes.new(str(key))
        bm.to_mesh(me)
        bm.free()
        if smooth:
            me.shade_smooth()
        _MESHES[key] = me
    return me


def _obj(name, mesh, mat, loc, parent, scale=(1, 1, 1), rot=(0, 0, 0)):
    """Materials are linked to the object so that meshes stay shared."""
    o = bpy.data.objects.new(name, mesh)
    if not mesh.materials:
        mesh.materials.append(None)
    link(o, parent)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = mat
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    return o


def ball(name, radius, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0), seg=32):
    """Sphere / ellipsoid. radius: number or (x, y, z)."""
    r = (radius,) * 3 if isinstance(radius, (int, float)) else radius
    me = _mesh(("ball", seg), lambda bm: bmesh.ops.create_uvsphere(
        bm, u_segments=seg, v_segments=seg // 2, radius=1))
    return _obj(name, me, mat, loc, parent, r, rot)


def cyl(name, radius, depth, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0),
        top=None, seg=32, bevel=0.012):
    top = radius if top is None else top

    def build(bm):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=radius,
                              radius2=top, depth=depth)
        if bevel:
            rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
            bmesh.ops.bevel(bm, geom=rims, offset=min(bevel, radius * .3, depth * .3),
                            segments=3, affect="EDGES", profile=.5)
    return _obj(name, _mesh(("cyl", radius, top, depth, seg, bevel), build), mat, loc,
                parent, rot=rot)


def box(name, size, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0), bevel=0.03):
    def build(bm):
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector(a * b for a, b in zip(v.co, size))
        b = min(bevel, min(size) * .45)
        if b > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=4,
                            affect="EDGES", profile=.5)
    o = _obj(name, _mesh(("box", tuple(size), bevel), build), mat, loc, parent, rot=rot)
    return o


def plane(name, w, h, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0)):
    """Upright plane in XZ facing -Y, with UVs filling the image."""
    def build(bm):
        uv = bm.loops.layers.uv.new("UVMap")
        pts = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
        f = bm.faces.new([bm.verts.new((x * w, 0, z * h)) for x, z in pts])
        for loop, (x, z) in zip(f.loops, pts):
            loop[uv].uv = (x + .5, z + .5)
    return _obj(name, _mesh(("plane", w, h), build, smooth=False), mat, loc, parent, rot=rot)


def torus(name, major, minor, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0)):
    def build(bm):
        n, m = 40, 12
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring.append([bm.verts.new(((major + minor * math.cos(b)) * math.cos(a),
                                       (major + minor * math.cos(b)) * math.sin(a),
                                       minor * math.sin(b)))
                         for b in (2 * math.pi * j / m for j in range(m))])
        for i in range(n):
            for j in range(m):
                bm.faces.new((ring[i][j], ring[(i + 1) % n][j],
                              ring[(i + 1) % n][(j + 1) % m], ring[i][(j + 1) % m]))
    return _obj(name, _mesh(("torus", major, minor), build), mat, loc, parent, rot=rot)


def capsule(name, radius, length, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0),
            end=None):
    """Capsule hanging down from its origin: (0,0,0) -> (0,0,-length)."""
    end = radius if end is None else end

    def build(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
        for v in bm.verts:
            low = v.co.z < 1e-4
            r = end if low else radius
            v.co = Vector((v.co.x * r, v.co.y * r, v.co.z * r - (length if low else 0)))
    return _obj(name, _mesh(("caps", radius, length, end), build), mat, loc, parent, rot=rot)


def tube(name, points, radius, mat=None, parent=None):
    """Smooth tube through points (mouth lines, brows, strings, cables)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.resolution_u = 8
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    set_tube(cu, points)
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), parent)


def set_tube(curve, points):
    for bp, co in zip(curve.splines[0].bezier_points, points):
        bp.co = co
        bp.handle_left_type = bp.handle_right_type = "AUTO"


def text(name, body, size=0.2, loc=(0, 0, 0), mat=None, parent=None, font=None,
         rot=(math.pi / 2, 0, 0), extrude=0.004):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude = extrude
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(mat)
    o = link(bpy.data.objects.new(name, cu), parent)
    o.location, o.rotation_euler = loc, rot
    return o


class Dome:
    """Unit sphere cut by a horizontal plane at height h (-1..1). h can be changed
    every frame, which gives eyelids their characteristic straight cut."""

    def __init__(self, name, radius, loc, mat, parent, h=0.0, rot=(0, 0, 0)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        self.base = [v.co.copy() for v in me.vertices]
        self.mesh = me
        self.h = None
        self.obj = _obj(name, me, mat, loc, parent, radius, rot)
        self.cut(h)

    def cut(self, h):
        h = max(-.999, min(.999, h))
        if self.h is not None and abs(h - self.h) < 1e-4:
            return
        self.h = h
        ring = math.sqrt(1 - h * h)
        flat = []
        for co in self.base:
            if co.z >= h:
                flat += (co.x, co.y, co.z)
            else:
                flat += (co.x * ring, co.y * ring, h)
        self.mesh.vertices.foreach_set("co", flat)
        self.mesh.update()


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def rad(*deg):
    return tuple(math.radians(d) for d in deg)


__all__ = [n for n in dir() if not n.startswith("__")]
