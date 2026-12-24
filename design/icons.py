"""Builds and renders the desktop's icons as real 3D objects (Blender, Cycles).

    uv venv -p 3.11 bl && uv pip install -p bl/bin/python bpy==4.5.18
    bl/bin/python design/icons.py OUT_DIR [name ...] [--size 256] [--samples 96]

Each function below builds one object, about 2 units tall, facing -Y.
"""
import math
import sys
from math import cos, pi, radians, sin

import bpy

C = bpy.context
D = bpy.data


# --- Materials ---------------------------------------------------------------
def srgb(h):
    return [((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]


def mat(color, rough=0.35, metal=0.0, coat=0.0, glass=0.0, ior=1.45, bump=None, emit=0, tint2=None, sheen=0):
    """bump = (kind, scale, strength); tint2 = a second colour for soft mottling."""
    m = D.materials.new('m')
    m.use_nodes = True
    m['glass'] = glass > 0.5
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    s = p.inputs
    s['Base Color'].default_value = srgb(color)
    s['Roughness'].default_value = rough
    s['Metallic'].default_value = metal
    s['Coat Weight'].default_value = coat
    s['Coat Roughness'].default_value = 0.04
    s['Transmission Weight'].default_value = glass
    s['IOR'].default_value = ior
    s['Sheen Weight'].default_value = sheen
    if emit:
        s['Emission Color'].default_value = srgb(color)
        s['Emission Strength'].default_value = emit
    if bump or tint2:
        co = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        nt.links.new(co.outputs['Object'], mp.inputs[0])
    if bump:
        kind, scale, strength = bump
        if kind == 'leather':
            t = nt.nodes.new('ShaderNodeTexVoronoi')
            t.feature = 'DISTANCE_TO_EDGE'
            out = t.outputs[0]
        else:
            t = nt.nodes.new('ShaderNodeTexNoise')
            t.inputs['Detail'].default_value = 6
            out = t.outputs[0]
            if kind == 'brushed':
                mp.inputs['Scale'].default_value = (0.03, 1, 1)
        t.inputs['Scale'].default_value = scale
        nt.links.new(mp.outputs[0], t.inputs['Vector'])
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = 0.02
        nt.links.new(out, b.inputs['Height'])
        nt.links.new(b.outputs[0], s['Normal'])
    if tint2:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 2.2
        r = nt.nodes.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.65
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = srgb(color), srgb(tint2)
        nt.links.new(mp.outputs[0], n.inputs['Vector'])
        nt.links.new(n.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], s['Base Color'])
    return m


M = {}


def materials():
    M.update(
        chrome=mat('e9eef2', 0.06, 1),
        steel=mat('b9c4cc', 0.26, 1, bump=('brushed', 60, 0.25)),
        dark_steel=mat('5d6a75', 0.3, 1),
        brass=mat('f0b545', 0.16, 1),
        gold=mat('ffbf3d', 0.25, 1),
        leather=mat('9a5320', 0.42, coat=0.25, bump=('leather', 26, 0.55), tint2='7c3e14'),
        leather_dark=mat('5b2b0e', 0.45, coat=0.25, bump=('leather', 26, 0.5)),
        thread=mat('f3d59a', 0.7),
        paper=mat('fbfaf4', 0.75, bump=('noise', 60, 0.12)),
        paper2=mat('f1ede0', 0.8, bump=('noise', 60, 0.15)),
        ink=mat('8ea4b4', 0.8),
        ink_dark=mat('35536b', 0.7),
        green_ink=mat('4cae2a', 0.7),
        red_ink=mat('ee7b2c', 0.7),
        blue=mat('0b72cf', 0.12, coat=1),
        blue_glass=mat('4db8ff', 0.03, glass=0.88, ior=1.4),
        aqua_glass=mat('a5e9ff', 0.02, glass=0.95, ior=1.35),
        clear=mat('f2fcff', 0.0, glass=1, ior=1.45),
        dome=mat('ffffff', 0.0, glass=1, ior=1.12, coat=1),
        green_glass=mat('58cf1c', 0.05, coat=1, glass=0.25),
        orange=mat('ff8a12', 0.12, coat=1, glass=0.15),
        orange_flat=mat('ff7a00', 0.35, coat=0.6),
        white=mat('fdfefe', 0.25, coat=0.8, emit=0.12),
        cloth=mat('163f85', 0.85, bump=('noise', 130, 0.45), sheen=0.6),
        face=mat('fdfefe', 0.5, emit=0.3),
        wax=mat('e8590c', 0.22, coat=0.7, bump=('noise', 5, 0.3)),
        rubber=mat('1f2a33', 0.4, coat=0.3),
        water=mat('19a9e6', 0.08, coat=1, bump=('noise', 9, 0.25)),
        sun=mat('ffc02e', 0.3, coat=1, emit=0.35),
    )


# --- Shapes ------------------------------------------------------------------
def finish(o, m, parent=None, smooth=True):
    if m:
        m = M[m] if isinstance(m, str) else m
        o.data.materials.append(m)
        o.visible_shadow = not m['glass']  # let light through, without slow caustics
    if smooth and o.type == 'MESH':
        for f in o.data.polygons:
            f.use_smooth = True
    if parent:
        o.parent = parent
    return o


def box(m, size, at=(0, 0, 0), r=0.05, rot=(0, 0, 0), parent=None, seg=5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=[radians(a) for a in rot])
    o = C.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if r:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.limit_method = r, seg, 'NONE'
    finish(o, m, parent)
    return o


def cyl(m, r, depth, at=(0, 0, 0), rot=(90, 0, 0), bevel=0.02, parent=None, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                    location=at, rotation=[radians(a) for a in rot])
    o = C.object
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width, b.segments, b.angle_limit = bevel, 4, radians(40)
    return finish(o, m, parent)


def ball(m, r, at=(0, 0, 0), scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=r, location=at)
    C.object.scale = scale
    return finish(C.object, m, parent)


def ring(m, r, thick, at=(0, 0, 0), rot=(90, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=128, minor_segments=24, major_radius=r, minor_radius=thick,
                                     location=at, rotation=[radians(a) for a in rot])
    return finish(C.object, m, parent)


def path(m, pts, thick, at=(0, 0, 0), rot=(0, 0, 0), closed=False, smooth=True, parent=None):
    """A wire or tube through 3D points."""
    cu = D.curves.new('p', 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', thick, 6, True
    s = cu.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        s.bezier_points.add(len(pts) - 1)
        for bp, p in zip(s.bezier_points, pts):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = 'AUTO'
    else:
        s.points.add(len(pts) - 1)
        for sp, p in zip(s.points, pts):
            sp.co = (*p, 1)
    s.use_cyclic_u = closed
    o = D.objects.new('p', cu)
    C.collection.objects.link(o)
    o.location, o.rotation_euler = at, [radians(a) for a in rot]
    return finish(o, m, parent)


def plate(m, outlines, depth, bevel=0.03, at=(0, 0, 0), rot=(90, 0, 0), parent=None):
    """A flat shape cut from outlines (the inner ones are holes), given some thickness."""
    cu = D.curves.new('s', 'CURVE')
    cu.dimensions, cu.fill_mode = '2D', 'BOTH'
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = max(depth / 2 - bevel, 0.001), bevel, 4
    for pts in outlines:
        s = cu.splines.new('POLY')
        s.points.add(len(pts) - 1)
        for sp, p in zip(s.points, pts):
            sp.co = (p[0], p[1], 0, 1)
        s.use_cyclic_u = True
    o = D.objects.new('s', cu)
    C.collection.objects.link(o)
    o.location, o.rotation_euler = at, [radians(a) for a in rot]
    return finish(o, m, parent)


def lathe(m, profile, at=(0, 0, 0), rot=(0, 0, 0), parent=None, sub=2):
    """Spin an (r, z) profile round the Z axis."""
    n = 96
    verts = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n) for r, z in profile]
    k = len(profile)
    faces = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)]
    me = D.meshes.new('l')
    me.from_pydata(verts, [], faces)
    o = D.objects.new('l', me)
    C.collection.objects.link(o)
    o.location, o.rotation_euler = at, [radians(a) for a in rot]
    if sub:
        o.modifiers.new('s', 'SUBSURF').render_levels = sub
    return finish(o, m, parent)


def text(m, s, size, at, depth=0.03, rot=(90, 0, 0), parent=None):
    cu = D.curves.new('t', 'FONT')
    cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.offset = s, size, depth, 0.008, 0.018
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    o = D.objects.new('t', cu)
    C.collection.objects.link(o)
    o.location, o.rotation_euler = at, [radians(a) for a in rot]
    return finish(o, m, parent)


def group(rot=(0, 0, 0), at=(0, 0, 0), scale=1):
    o = D.objects.new('g', None)
    C.collection.objects.link(o)
    o.location, o.rotation_euler, o.scale = at, [radians(a) for a in rot], (scale,) * 3
    return o


def circle(r, n=64, x=0, y=0):
    return [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n)) for i in range(n)]


def rounded(w, h, r, x=0, y=0):
    out = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (r - w / 2, h / 2 - r, 90), (r - w / 2, r - h / 2, 180), (w / 2 - r, r - h / 2, 270)):
        out += [(x + cx + r * cos(radians(a + t)), y + cy + r * sin(radians(a + t))) for t in range(0, 91, 10)]
    return out


def stitches(pts, parent, step=0.075, m='thread'):
    """Short raised threads along a closed line of (x, y, z) points."""
    acc = 0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        L = math.dist(a, b)
        while acc < L:
            t, u = acc / L, min(1, (acc + step * 0.6) / L)
            path(m, [tuple(p + (q - p) * k for p, q in zip(a, b)) for k in (t, u)], 0.011, smooth=False, parent=parent)
            acc += step
        acc -= L


def sheet(g, w, h, at, rot=(0, 0, 0), lines=(), m='paper', curl=0.0):
    """A sheet of paper; lines = (material, x, z, width) as parts of the page."""
    sg = group(rot, at)
    sg.parent = g
    box(m, (w, 0.025, h), r=0.012, parent=sg, seg=2)
    for lm, x, z, lw in lines:
        box(lm, (lw * w, 0.008, 0.045), (x * w + lw * w / 2 - w / 2, -0.016, z * h - h / 2), r=0, parent=sg)
    return sg


def check(m, at, size, parent, thick=0.055):
    path(m, [(-0.5 * size, 0, 0.02 * size), (-0.12 * size, 0, -0.36 * size), (0.55 * size, 0, 0.42 * size)], thick, at, smooth=False, parent=parent)


# --- The icons -----------------------------------------------------------------
def about():
    g = group((0, 0, 14), (0, 0, 0.0), 0.93)
    box('blue', (0.34, 0.03, 0.42), (0, 0.02, 0.94), r=0.012, parent=g)
    box('chrome', (0.46, 0.09, 0.15), (0, 0, 0.72), r=0.035, parent=g)
    ring('chrome', 0.1, 0.028, (0, 0, 0.6), parent=g)
    plate('white', [rounded(1.36, 1.56, 0.14, 0, -0.27), rounded(0.36, 0.09, 0.044, 0, 0.39)], 0.09, 0.03, parent=g)
    plate('blue', [rounded(1.36, 0.36, 0.13, 0, -0.87)], 0.1, 0.03, parent=g)
    plate(mat('8fd4fb', 0.3, coat=1), [rounded(0.88, 0.78, 0.08, 0, -0.12)], 0.11, 0.02, parent=g)
    ball(mat('0f66b8', 0.25, coat=1), 0.17, (0, -0.06, 0.04), (1, 0.45, 1.12), parent=g)
    pts = [(0.33 * cos(radians(a)), -0.47 + 0.3 * sin(radians(a))) for a in range(0, 181, 6)]
    plate(mat('0f66b8', 0.25, coat=1), [pts], 0.16, 0.045, (0, -0.02, 0), parent=g)
    for w, z in ((0.8, -0.82), (0.5, -0.94)):
        box('white', (w, 0.02, 0.05), (0, -0.056, z), r=0.01, parent=g)


def experience():
    g = group((0, 0, 20), (0, 0, -0.1))
    box('leather', (1.9, 0.56, 1.24), (0, 0, -0.1), r=0.12, parent=g, seg=8)
    # The flap over the front, with its stitching.
    flap = [(-0.91, 0.5), (0.91, 0.5), (0.91, 0.06), (0.83, -0.05), (0.3, -0.16), (-0.3, -0.16), (-0.83, -0.05), (-0.91, 0.06)]
    plate('leather', [flap], 0.09, 0.035, (0, -0.3, 0), parent=g)
    box('leather', (1.88, 0.62, 0.12), (0, -0.02, 0.5), r=0.055, parent=g)
    inner = [(-0.84, 0.41), (0.84, 0.41), (0.84, 0.08), (0.78, 0.01), (0.28, -0.09), (-0.28, -0.09), (-0.78, 0.01), (-0.84, 0.08)]
    stitches([(x, -0.35, z) for x, z in inner], g)
    stitches([(x, -0.287, z) for x, z in rounded(1.7, 1.04, 0.1, 0, -0.1)], g)
    for x in (-0.6, 0.6):
        box('leather_dark', (0.17, 0.05, 0.62), (x, -0.35, 0.05), r=0.02, parent=g)
        plate('brass', [rounded(0.26, 0.2, 0.04), rounded(0.15, 0.1, 0.02)], 0.06, 0.015, (x, -0.385, -0.06), parent=g)
        ring('brass', 0.075, 0.024, (x * 0.62, 0, 0.6), parent=g)
    box('brass', (0.36, 0.07, 0.26), (0, -0.37, -0.12), r=0.03, parent=g)
    cyl('dark_steel', 0.035, 0.08, (0, -0.375, -0.09), parent=g, bevel=0)
    box('dark_steel', (0.03, 0.08, 0.09), (0, -0.375, -0.14), r=0, parent=g)
    path('leather_dark', [(-0.38, 0, 0.6), (-0.33, 0, 0.84), (0, 0, 0.92), (0.33, 0, 0.84), (0.38, 0, 0.6)], 0.07, parent=g)


def projects():
    g = group((0, 0, 18), (0, 0, -0.05))
    glass = mat('58bcff', 0.05, glass=0.72, ior=1.25, coat=1)
    back = [(-1, -0.72), (1, -0.72), (1, 0.52), (0.93, 0.6), (0.02, 0.6), (-0.1, 0.76), (-0.92, 0.76), (-1, 0.68)]
    plate(mat('1a8be6', 0.12, coat=1), [back], 0.07, 0.03, (0, 0.2, 0), parent=g)
    sheet(g, 1.66, 1.2, (0.03, 0.12, 0.2), (0, 2.5, 0), [('ink', 0.08, 0.93, 0.5), ('ink', 0.08, 0.85, 0.8)])
    sheet(g, 1.66, 1.2, (-0.02, 0.05, 0.12), (0, -2, 0), [('ink_dark', 0.08, 0.93, 0.35), ('ink', 0.08, 0.85, 0.75)], 'paper2')
    sheet(g, 1.66, 1.16, (0.02, -0.02, 0.03), (0, 0.5, 0), [('ink', 0.08, 0.93, 0.6), ('ink', 0.08, 0.85, 0.8)])
    plate(glass, [rounded(2.06, 1.16, 0.09)], 0.08, 0.035, (0, -0.24, -0.16), (78, 0, 0), parent=g)
    box('white', (0.62, 0.02, 0.2), (-0.55, -0.375, 0.13), rot=(-12, 0, 0), r=0.02, parent=g)
    box('ink_dark', (0.4, 0.02, 0.035), (-0.55, -0.388, 0.13), rot=(-12, 0, 0), r=0, parent=g)


def gear(m, R, teeth, hole, depth, at, turn=0, parent=None):
    pts = []
    for i in range(teeth):
        a = 2 * pi * i / teeth + radians(turn)
        w = 2 * pi / teeth
        for f, r in ((-0.31, 0.8), (-0.19, 1), (0.19, 1), (0.31, 0.8)):
            pts.append((R * r * cos(a + f * w), R * r * sin(a + f * w)))
    return plate(m, [pts, circle(hole)], depth, 0.035, at, parent=parent)


def skills():
    g = group((0, 0, 20))
    gear('steel', 0.86, 12, 0.3, 0.32, (-0.18, 0, 0.14), 5, g)
    ring('chrome', 0.56, 0.035, (-0.18, -0.16, 0.14), parent=g)
    ring('chrome', 0.31, 0.05, (-0.18, -0.15, 0.14), parent=g)
    for i in range(6):
        a = radians(60 * i + 20)
        cyl('dark_steel', 0.045, 0.06, (-0.18 + 0.44 * cos(a), -0.16, 0.14 + 0.44 * sin(a)), parent=g, bevel=0.01)
    gear('green_glass', 0.5, 9, 0.15, 0.26, (0.6, -0.22, -0.56), 12, g)
    ring('chrome', 0.17, 0.035, (0.6, -0.35, -0.56), parent=g)
    cyl('chrome', 0.13, 0.36, (0.6, -0.22, -0.56), parent=g, bevel=0.03)


def education():
    g = group((0, 0, 28), (0, 0, 0.02))
    lathe('cloth', [(0.0, 0.1), (0.62, 0.08), (0.66, 0.0), (0.7, -0.52), (0.68, -0.58), (0.62, -0.56), (0.6, 0)], (0, 0, 0), parent=g)
    ring('gold', 0.69, 0.02, (0, 0, -0.5), (0, 0, 0), g)
    top = group((9, 0, 0), (0, 0, 0.18))
    top.parent = g
    box('cloth', (1.62, 1.62, 0.07), r=0.025, rot=(0, 0, 12), parent=top)
    stitches([(cos(radians(12)) * x - sin(radians(12)) * y, sin(radians(12)) * x + cos(radians(12)) * y, 0.038) for x, y in ((-0.74, -0.74), (0.74, -0.74), (0.74, 0.74), (-0.74, 0.74))], top, 0.09, 'gold')
    ball('gold', 0.085, (0, 0, 0.07), (1, 1, 0.6), top)
    path('gold', [(0, 0, 0.08), (0.35, -0.42, 0.075), (0.62, -0.78, 0.06), (0.68, -0.86, -0.06), (0.69, -0.87, -0.3)], 0.022, parent=top)
    t = group((0, 0, 0), (0.69, -0.87, -0.36))
    t.parent = top
    ball('gold', 0.075, (0, 0, 0), parent=t)
    for i in range(26):
        a, r = i * 2.4, 0.085 * math.sqrt(i / 26)
        path('gold', [(r * 0.5 * cos(a), r * 0.5 * sin(a), 0), (r * cos(a), r * sin(a), -0.2), (r * 1.35 * cos(a), r * 1.35 * sin(a), -0.44)], 0.016, parent=t)


def clip(g, at, rot=(0, 0, 0), s=1.0):
    pts = [(0.1, 0.05), (0.1, 0.52), (0, 0.62), (-0.1, 0.52), (-0.1, -0.1), (0.0, -0.21), (0.06, -0.12), (0.06, 0.42)]
    path('chrome', [(x * s, 0, z * s) for x, z in pts], 0.02 * s, at, rot, parent=g)


PAGE = [('ink_dark', 0.36, 0.91, 0.5), ('ink', 0.36, 0.85, 0.36), ('ink', 0.1, 0.72, 0.8), ('ink', 0.1, 0.66, 0.72), ('ink', 0.1, 0.60, 0.8)]


def cv():
    g = group((0, 0, 16))
    sheet(g, 1.4, 1.86, (0.06, 0.1, 0.0), (0, 5, 0), m='paper2')
    sheet(g, 1.4, 1.86, (0.02, 0.05, 0.0), (0, 2, 0), m='paper2')
    s = sheet(g, 1.4, 1.86, (0, 0, 0), (0, -1.5, 0), PAGE + [('ink', 0.1, 0.16, 0.8), ('ink', 0.1, 0.10, 0.6)])
    box(mat('8fd4fb', 0.3, coat=1), (0.27, 0.02, 0.3), (-0.42, -0.02, 0.72), r=0.01, parent=s)
    ball('blue', 0.06, (-0.42, -0.03, 0.77), (1, 0.4, 1), s)
    plate('blue', [[(0.1 * cos(radians(a)), 0.1 * sin(radians(a))) for a in range(0, 181, 10)]], 0.03, 0.01, (-0.42, -0.03, 0.59), parent=s)
    box('orange', (1.72, 0.16, 0.54), (0, -0.1, -0.24), r=0.07, parent=g, seg=8)
    text('white', 'CV', 0.52, (0, -0.19, -0.25), parent=g)
    clip(g, (0.42, -0.05, 0.62))


def contact():
    g = group((0, 0, 16), (0, 0, -0.02))
    env = mat('fffdf6', 0.7, bump=('noise', 45, 0.15))
    box(env, (2.0, 0.1, 1.34), r=0.03, parent=g)
    # Folds: the two sides and the bottom, then the flap on top.
    for pts, y in (([(-0.98, -0.65), (-0.98, 0.65), (0.02, -0.06)], 0.055), ([(0.98, -0.65), (0.98, 0.65), (-0.02, -0.06)], 0.055),
                   ([(-0.98, -0.66), (0.98, -0.66), (0.08, 0.06), (-0.08, 0.06)], 0.075)):
        plate(env, [pts], 0.03, 0.012, (0, -y, 0), parent=g)
    plate(env, [[(-0.99, 0.66), (0.99, 0.66), (0.1, -0.16), (0, -0.2), (-0.1, -0.16)]], 0.04, 0.016, (0, -0.105, 0), parent=g)
    blob = [((0.27 + 0.02 * sin(5 * a) + 0.012 * sin(9 * a + 1)) * cos(a), (0.27 + 0.02 * sin(5 * a) + 0.012 * sin(9 * a + 1)) * sin(a)) for a in [2 * pi * i / 90 for i in range(90)]]
    plate('wax', [blob], 0.12, 0.05, (0, -0.17, -0.12), parent=g)
    ring('wax', 0.19, 0.022, (0, -0.23, -0.12), parent=g)
    plate('wax', [[(0.085 * cos(radians(a)), 0.085 * sin(radians(a)) - 0.02) for a in range(0, 181, 10)]], 0.05, 0.015, (0, -0.235, -0.12), parent=g)
    for w, z in ((0.24, -0.18), (0.15, -0.225)):
        box('wax', (w, 0.05, 0.022), (0, -0.235, z), r=0.008, parent=g)
    for a in (30, 65, 90, 115, 150):
        path('wax', [(0.11 * cos(radians(a)), 0, 0.11 * sin(radians(a))), (0.15 * cos(radians(a)), 0, 0.15 * sin(radians(a)))], 0.012, (0, -0.235, -0.14), smooth=False, parent=g)


def crumple(at, r, seed, parent):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=r, location=at)
    o = C.object
    t = D.textures.new('c', 'VORONOI')
    t.noise_scale, t.distance_metric = 0.22, 'DISTANCE'
    d = o.modifiers.new('d', 'DISPLACE')
    d.texture, d.strength, d.mid_level, d.texture_coords = t, r * 1.1, 0.4, 'GLOBAL'
    o.rotation_euler = (seed, seed * 2, 0)
    return finish(o, 'paper', parent, smooth=False)


def recycle():
    g = group((0, 0, 0), (0, 0, -0.02))
    wall = mat('c9f1ff', 0.015, glass=1, ior=1.3)
    lathe(wall, [(0, -0.9), (0.55, -0.9), (0.6, -0.86), (0.78, 0.7), (0.74, 0.7), (0.565, -0.8), (0, -0.82)], parent=g, sub=1)
    ring('chrome', 0.78, 0.055, (0, 0, 0.72), (0, 0, 0), g)
    ring('chrome', 0.585, 0.04, (0, 0, -0.86), (0, 0, 0), g)
    for i in range(14):
        a = 2 * pi * i / 14 + 0.2
        path('aqua_glass', [(0.615 * cos(a), 0.615 * sin(a), -0.8), (0.785 * cos(a), 0.785 * sin(a), 0.66)], 0.022, smooth=False, parent=g)
    crumple((-0.22, -0.1, -0.52), 0.27, 1, g)
    crumple((0.25, 0.08, -0.45), 0.27, 2, g)
    crumple((0.02, -0.12, -0.05), 0.29, 3, g)
    crumple((0.28, 0.1, 0.62), 0.3, 4, g)
    crumple((-0.3, 0.12, 0.42), 0.29, 5, g)


def dial(g, at, R, bezel='chrome', face='face'):
    """A round instrument with a chrome rim, ready for marks and a glass dome."""
    d = group((0, 0, 0), at)
    d.parent = g
    cyl(bezel, R, 0.26, bevel=0.05, parent=d)
    ring(bezel, R * 0.93, R * 0.085, (0, -0.14, 0), parent=d)
    cyl(face, R * 0.88, 0.02, (0, -0.135, 0), bevel=0, parent=d)
    return d


def dome(d, R):
    ball('dome', R * 0.88, (0, -0.145, 0), (1, 0.2, 1), d)


def quick():
    g = group((0, 0, 12))
    sheet(g, 1.36, 1.86, (-0.22, 0.2, 0.02), (0, -3, 0), PAGE + [('ink', 0.1, 0.5, 0.7), ('ink', 0.1, 0.44, 0.8), ('ink', 0.1, 0.34, 0.5)])
    d = dial(g, (0.36, -0.12, -0.36), 0.6)
    for i in range(12):
        a = radians(30 * i)
        box('ink_dark', (0.032, 0.012, 0.1 if i % 3 == 0 else 0.06), (0.43 * sin(a), -0.15, 0.43 * cos(a)), r=0, rot=(0, math.degrees(a), 0), parent=d)
    pts = [(0, 0)] + [(0.33 * sin(radians(a)), 0.33 * cos(radians(a))) for a in range(0, 61, 5)]
    plate(mat('8ee04a', 0.5), [pts], 0.012, 0.002, (0, -0.152, 0), parent=d)
    path('orange_flat', [(-0.07, 0, -0.04), (0.34, 0, 0.2)], 0.022, (0, -0.18, 0), smooth=False, parent=d)
    cyl('chrome', 0.05, 0.07, (0, -0.18, 0), parent=d)
    cyl('chrome', 0.08, 0.16, (0, 0, 0.66), (0, 0, 0), parent=d)
    cyl('orange_flat', 0.13, 0.13, (0, 0, 0.77), (0, 0, 0), 0.03, d)
    dome(d, 0.6)


def review():
    g = group((0, 0, 14), (-0.1, 0, 0.03), 0.9)
    L = [('ink', 0.1, 0.9, 0.5), ('ink', 0.1, 0.82, 0.7), ('green_ink', 0.1, 0.72, 0.62), ('green_ink', 0.1, 0.64, 0.8), ('red_ink', 0.1, 0.54, 0.55),
         ('ink', 0.1, 0.44, 0.7), ('green_ink', 0.1, 0.34, 0.6), ('ink', 0.1, 0.24, 0.8), ('ink', 0.1, 0.14, 0.45)]
    sheet(g, 1.44, 1.86, (-0.16, 0.2, 0.02), (0, -3, 0), L)
    m = group((0, 0, 0), (0.18, -0.28, 0.0))
    m.parent = g
    ring('chrome', 0.56, 0.065, parent=m)
    ball(mat('f4fdff', 0, glass=1, ior=1.3), 0.54, (0, 0, 0), (1, 0.16, 1), m)
    h = group((0, 135, 0))
    h.parent = m
    cyl('chrome', 0.075, 0.2, (0, 0, 0.7), (0, 0, 0), parent=h)
    lathe(mat('6b2f12', 0.25, coat=1, tint2='8f4a1f'), [(0, 0.76), (0.085, 0.77), (0.1, 0.85), (0.115, 1.1), (0.1, 1.34), (0.07, 1.42), (0, 1.43)], parent=h)
    ring('brass', 0.095, 0.022, (0, 0, 0.8), (0, 0, 0), h)


def beta():
    g = group((0, 0, 0), (-0.08, 0, 0.04))
    b = group((8, 0, 0))
    b.parent = g
    lathe('brass', [(0, 0.78), (0.2, 0.76), (0.36, 0.66), (0.46, 0.45), (0.5, 0.1), (0.57, -0.25), (0.72, -0.5), (0.84, -0.62), (0.85, -0.68), (0.8, -0.7), (0.66, -0.55), (0.5, -0.3)], parent=b)
    ring('brass', 0.555, 0.02, (0, 0, -0.18), (0, 0, 0), b)
    ring('brass', 0.475, 0.016, (0, 0, 0.34), (0, 0, 0), b)
    ball('brass', 0.2, (0, 0, -0.78), parent=b)
    ring('brass', 0.12, 0.042, (0, 0, 0.88), parent=b)
    ball('green_glass', 0.42, (0.6, -0.72, -0.5), (1, 0.5, 1), g)
    ring('chrome', 0.42, 0.04, (0.6, -0.72, -0.5), parent=g)
    check('white', (0.58, -0.95, -0.5), 0.42, g)


def evaluation():
    g = group((0, 0, 10))
    d = dial(g, (0, 0, 0), 0.98)
    for a0, a1, m in ((-125, -45, 'red_ink'), (-41, 41, mat('ffd23f', 0.5)), (45, 125, 'green_ink')):
        arc = [(r * sin(radians(a)), r * cos(radians(a))) for r, seq in ((0.74, range(a0, a1 + 1, 4)), (0.6, range(a1, a0 - 1, -4))) for a in seq]
        plate(m, [arc], 0.014, 0.002, (0, -0.152, 0), parent=d)
    for i in range(11):
        a = radians(-125 + 25 * i)
        box('ink_dark', (0.03, 0.014, 0.11), (0.5 * sin(a), -0.152, 0.5 * cos(a)), r=0, rot=(0, math.degrees(a), 0), parent=d)
    n = group((0, 68, 0), (0, -0.19, 0))
    n.parent = d
    plate('orange_flat', [[(-0.055, -0.16), (0.055, -0.16), (0.012, 0.6), (-0.012, 0.6)]], 0.04, 0.01, parent=n)
    cyl('chrome', 0.11, 0.1, (0, -0.2, 0), bevel=0.04, parent=d)
    plate('dark_steel', [rounded(0.5, 0.17, 0.04)], 0.03, 0.01, (0, -0.15, -0.5), parent=d)
    dome(d, 0.98)


def daybreak():
    """The menu button: a sunrise under a glass dome, in a chrome ring."""
    g = group((0, 0, 0))
    cyl(mat('0b5fae', 0.2, coat=1), 0.96, 0.1, (0, 0.05, 0), parent=g)
    cyl(mat('2fa0ee', 0.35, emit=0.15), 0.88, 0.04, (0, -0.02, 0), bevel=0, parent=g)
    sun = [(0.36 * cos(radians(a)), 0.36 * sin(radians(a))) for a in range(0, 181, 5)]
    plate('sun', [sun], 0.12, 0.04, (0, -0.08, -0.1), parent=g)
    for a in (18, 54, 90, 126, 162):
        path('white', [(0.48 * cos(radians(a)), 0, 0.48 * sin(radians(a))), (0.64 * cos(radians(a)), 0, 0.64 * sin(radians(a)))], 0.045, (0, -0.08, -0.1), smooth=False, parent=g)
    top = [(x / 20 * 0.8, -0.14 + 0.05 * sin(x / 20 * pi * 2.0)) for x in range(-20, 21)]
    low = [(0.83 * cos(radians(a)), 0.83 * sin(radians(a))) for a in range(-12, -169, -6)]
    plate('white', [top + low], 0.1, 0.03, (0, -0.1, 0), parent=g)
    top2 = [(x / 20 * 0.76, -0.33 + 0.05 * sin(x / 20 * pi * 2.0 + 1)) for x in range(-20, 21)]
    low2 = [(0.8 * cos(radians(a)), 0.8 * sin(radians(a))) for a in range(-26, -155, -6)]
    plate('water', [top2 + low2], 0.1, 0.03, (0, -0.14, 0), parent=g)
    ring('chrome', 0.96, 0.075, (0, -0.02, 0), parent=g)
    ball('dome', 0.92, (0, -0.02, 0), (1, 0.42, 1), g)


ICONS = {'about': about, 'experience': experience, 'projects': projects, 'skills': skills, 'education': education, 'cv': cv, 'contact': contact,
         'bin': recycle, 'quick': quick, 'review': review, 'beta': beta, 'eval': evaluation, 'daybreak': daybreak}


# --- Studio ----------------------------------------------------------------------
def light(size, energy, at, color=(1, 1, 1), sy=None):
    bpy.ops.object.light_add(type='AREA', location=at)
    o = C.object
    o.data.shape, o.data.size, o.data.size_y, o.data.energy, o.data.color = 'RECTANGLE', size, sy or size, energy, color
    o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False


def studio(size, samples, flat):
    s = C.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising, s.cycles.seed = samples, True, 1
    s.cycles.transparent_max_bounces, s.cycles.max_bounces, s.cycles.transmission_bounces = 16, 14, 12
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.film_transparent = s.cycles.film_transparent_glass = True
    s.render.resolution_x = s.render.resolution_y = size
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform, s.view_settings.exposure = 'Standard', 0.14
    # A sky to reflect: white above, blue at the horizon, green ground.
    w = s.world = D.worlds.new('w')
    w.use_nodes = True
    nt = w.node_tree
    co, sep, ramp = (nt.nodes.new(n) for n in ('ShaderNodeTexCoord', 'ShaderNodeSeparateXYZ', 'ShaderNodeValToRGB'))
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs[1].default_value = -1
    nt.links.new(co.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], nt.nodes['Background'].inputs[0])
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = srgb('dfe9ee'), srgb('ffffff')
    for pos, c in ((0.42, '9db8c6'), (0.5, '1f5377'), (0.54, 'd8f1ff'), (0.72, 'a9dbfb')):
        e.new(pos).color = srgb(c)
    nt.nodes['Background'].inputs[1].default_value = 0.75
    light(5, 270, (-2.5, -5, 5.5), sy=3)
    light(1.2, 90, (5, -3, 1.5), (0.85, 0.95, 1), 5)
    light(1.0, 60, (-5.5, -2, 0.5), (1, 0.96, 0.88), 5)
    light(3, 120, (0, 5, 4))
    bpy.ops.object.camera_add(location=(0, -10, 0 if flat else 2.9))
    cam = C.object
    cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 2.12 if flat else 2.42
    s.camera = cam


def main():
    args = sys.argv[1:]
    opts = {'--size': 256, '--samples': 96}
    for k in opts:
        if k in args:
            i = args.index(k)
            opts[k] = int(args[i + 1])
            del args[i:i + 2]
    out, names = args[0], args[1:] or list(ICONS)
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        materials()
        studio(opts['--size'], opts['--samples'], name == 'daybreak')
        ICONS[name]()
        C.scene.render.filepath = f'{out}/{name}.png'
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
