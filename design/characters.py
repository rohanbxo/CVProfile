"""Three designs for the desktop's companion, rendered like the icons (see icons.py).

    bl/bin/python design/characters.py OUT_DIR [dew|pip|honey ...] [--size 512] [--samples 96]

Each is rendered in three moods: hello, happy and asleep. Rohan chose Pip, who moves on the site in
separate layers (assets/pip/): add --parts to render those instead.
"""
import math
import sys
from math import cos, pi, radians, sin

import bpy
from mathutils import Vector

import icons as I
from icons import M, ball, group, lathe, mat, path, plate, ring

D = bpy.data


def gel(color, glass=0.8, ior=1.22, glow=0.12):
    """See-through and glossy, with a little light of its own so it never goes muddy."""
    return mat(color, 0.03, glass=glass, ior=ior, coat=1, emit=glow)


def on_front(shape, x, z):
    """The y of the body's surface at (x, z), looking from the front."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = shape.evaluated_get(dg)
    inv = ev.matrix_world.inverted()
    o, d = inv @ Vector((x, -5, z)), inv.to_3x3() @ Vector((0, 1, 0))
    hit, loc, _, _ = ev.ray_cast(o, d)
    return (ev.matrix_world @ loc).y if hit else 0


def face(body, mood, z, gap, size, parent, cheek='ff8f6b'):
    """Simple eyes, a small mouth and warm cheeks, laid on the front of the body."""
    ink = mat('10273d', 0.08, coat=1)
    shine = mat('ffffff', 0.2, emit=0.9)
    for s in (-1, 1):
        x = s * gap
        y = on_front(body, x, z) - 0.015
        if mood == 'hello':
            ball(ink, size, (x, y, z), (0.8, 0.4, 1.12), parent)
            ball(shine, size * 0.3, (x - size * 0.22, y - size * 0.38, z + size * 0.42), (1, 0.4, 1), parent)
            ball(shine, size * 0.13, (x + size * 0.28, y - size * 0.4, z - size * 0.32), (1, 0.4, 1), parent)
        else:
            up = 1 if mood == 'happy' else -0.7
            pts = [(x + size * 0.95 * cos(radians(a)), y - 0.01, z + up * size * (0.85 * sin(radians(a)) - 0.4)) for a in range(0, 181, 20)]
            path(ink, pts, size * 0.2, parent=parent)
        cx, cz = x + s * size * 1.15, z - size * 1.35
        ball(mat(cheek, 0.5, emit=0.25), size * 0.5, (cx, on_front(body, cx, cz) + 0.012, cz), (1.2, 0.25, 0.7), parent)
    mz = z - size * 1.25
    y = on_front(body, 0, mz) - 0.015
    if mood == 'happy':
        lip = [(size * 0.62 * cos(radians(a)), size * 0.75 * sin(radians(a))) for a in range(180, 361, 12)]
        plate(mat('8a1f2b', 0.3, coat=1), [lip], 0.05, 0.015, (0, y, mz + size * 0.3), parent=parent)
        ball(mat('ff7d7d', 0.3, coat=1), size * 0.3, (0, y - 0.02, mz - size * 0.18), (1.1, 0.4, 0.6), parent)
    elif mood == 'hello':
        path(ink, [(size * 0.5 * cos(radians(a)), y, mz + size * 0.4 * sin(radians(a)) + size * 0.2) for a in range(200, 341, 20)], size * 0.13, parent=parent)
    else:
        ball(ink, size * 0.17, (0, y, mz), (1, 0.5, 0.8), parent)


def bubbles(spots, parent):
    for x, y, z, r in spots:
        ball(mat('ffffff', 0.0, glass=0.9, ior=1.1, coat=1, emit=0.12), r, (x, y, z), parent=parent)


def bend(o, start, amount):
    """Curl everything above `start` to one side."""
    for v in o.data.vertices:
        if v.co.z > start:
            v.co.x += amount * (v.co.z - start) ** 2


def dew(mood):
    """A drop of water on two small feet, with a curl at the tip."""
    squash = {'hello': 1, 'happy': 1.05, 'asleep': 0.86}[mood]
    g = group((0, {'hello': 0, 'happy': -6, 'asleep': 0}[mood], -8), (0, 0, -0.08 + (0.1 if mood == 'happy' else 0) - (0.1 if mood == 'asleep' else 0)))
    skin = gel('38b8f5', 0.72, glow=0.2)
    prof = []
    for i in range(41):
        t = i / 40 * pi
        r = 0.74 * sin(t) * (sin(t / 2) ** 1.25 if t < pi else 1)
        prof.append((max(r, 0), 0.22 + 0.86 * cos(t)))
    prof = [(r * 1.12, z if z < 0.25 else z * 1.02) for r, z in prof]
    body = lathe(skin, prof, parent=g, sub=1)
    bend(body, 0.42, 0.62 if mood != 'asleep' else 1.15)
    body.scale = (1 / squash ** 0.5, 1 / squash ** 0.5, squash)
    # Deeper water at the foot of the drop, seen through its skin.
    core = ball(mat('0a7fd6', 0.25, emit=0.25), 0.5, (0, 0.12, -0.2 * squash), (1.05, 0.75, 0.62), g)
    core.visible_shadow = False
    bubbles([(-0.36, -0.2, 0.18, 0.055), (0.4, -0.2, -0.3, 0.07), (0.3, -0.12, 0.3, 0.04), (-0.44, -0.25, -0.34, 0.035)], g)
    for s in (-1, 1):
        ball(gel('1f9be6', 0.4, glow=0.2), 0.17, (s * 0.27, -0.12, -0.68 * squash - (0.02 if mood != 'happy' else -0.03)), (1.15, 1.35, 0.72), g)
        a = {'hello': (0.72, 0.0, 0), 'happy': (0.72, 0.24, 0), 'asleep': (0.66, -0.28, 0)}[mood]
        up = 0.3 if mood == 'hello' and s == 1 else 0
        ball(skin, 0.13, (s * (a[0] + up * 0.15), -0.12, a[1] - 0.12 + up), (0.85, 0.85, 1.25), g)
    face(body, mood, -0.1 * squash, 0.24, 0.115, g)
    return g


def leaf(m, length, width, turn, parent):
    """A leaf growing from the origin along +X, with a pale vein; turn swings it up or down."""
    g = group((65, turn, 0), (0, 0, 1.0))
    g.parent = parent
    n = 24
    top = [(length * i / n, width * sin(pi * (i / n) ** 0.8)) for i in range(n + 1)]
    low = [(x, -y) for x, y in reversed(top[1:-1])]
    plate(m, [top + low], 0.045, 0.02, rot=(0, 0, 0), parent=g)
    path(mat('e3ffb0', 0.4), [(0.05, 0, 0.026), (length * 0.85, 0, 0.026)], 0.012, smooth=False, parent=g)


def pip(mood):
    """A floating glass orb with a small garden inside and a sprout on top."""
    lift = {'hello': 0.0, 'happy': 0.08, 'asleep': -0.12}[mood]
    g = group((0, {'hello': 5, 'happy': -7, 'asleep': 9}[mood], 0), (0, 0, -0.18 + lift))
    shell = ball(mat('eafcff', 0.0, glass=1, ior=1.09, coat=1), 0.8, parent=g)
    # The garden: a hill filling the lower part of the orb.
    prof = [(0, -0.72)] + [(0.735 * cos(radians(a)), 0.735 * sin(radians(a))) for a in range(-80, -14, 6)]
    prof += [(0.71, -0.16), (0.6, -0.1), (0.4, -0.03), (0.2, 0.0), (0, 0.01)]
    lathe(mat('6fd62c', 0.35, coat=0.8, bump=('noise', 14, 0.3), emit=0.28), prof, parent=g, sub=1)
    glow = ball(mat('fff3b8', 0.5, emit=0.75), 0.17, (0.3, 0.25, 0.3), parent=g)
    glow.visible_shadow = False
    bubbles([(-0.4, 0.0, 0.3, 0.05), (-0.25, 0.1, 0.48, 0.03), (0.05, 0.1, 0.5, 0.04)], g)
    ring('chrome', 0.13, 0.035, (0, 0, 0.79), (0, 0, 0), g)
    droop = 38 if mood == 'asleep' else 0
    path(mat('4fae1e', 0.3, coat=1), [(0, 0, 0.76), (0.02, 0, 0.92), (0.0 + droop * 0.002, 0, 1.03)], 0.035, parent=g)
    green = mat('6ad321', 0.15, coat=1, emit=0.1)
    leaf(green, 0.52, 0.16, -28 + droop * 1.5, g)
    leaf(green, 0.42, 0.14, 208 - droop * 1.5, g)
    for x, y, z in ((-0.5, -0.2, -0.03), (0.02, -0.12, 0.05), (0.5, -0.3, -0.04)):  # daisies
        for k in range(6):
            ball(mat('ffffff', 0.4, emit=0.3), 0.034, (x + 0.043 * cos(k * pi / 3), y, z + 0.043 * sin(k * pi / 3)), (1, 0.5, 1), g)
        ball(mat('ffc02e', 0.4, emit=0.3), 0.028, (x, y - 0.015, z), parent=g)
    for s in (-1, 1):
        up = {'hello': 0.32 if s == 1 else 0, 'happy': 0.36, 'asleep': -0.14}[mood]
        ball(mat('f4fdff', 0.05, coat=1, glass=0.35, emit=0.1), 0.12, (s * 0.97, -0.15, -0.12 + up), (0.9, 0.9, 1.15), g)
    face(shell, mood, -0.12, 0.25, 0.125, g)
    return g


def honey(mood):
    """A gumdrop of golden gel full of bubbles, with a tuft of bubbles on top."""
    squash = {'hello': 1, 'happy': 1.1, 'asleep': 0.74}[mood]
    g = group((0, 0, 8), (0, 0, -0.1 if mood != 'happy' else 0.02))
    skin = gel('ffb30a', 0.45, glow=0.3)
    mb = D.metaballs.new('b')
    mb.resolution = mb.render_resolution = 0.045
    mb.threshold = 0.12
    w = 1 / squash ** 0.5
    parts = [(0, 0, -0.12, 1.12), (0, 0, -0.36, 1.12), (-0.3, 0, -0.42, 0.8), (0.3, 0, -0.42, 0.8), (-0.32, -0.3, -0.76, 0.36), (0.32, -0.3, -0.76, 0.36)]
    arms = {'hello': [(-0.9, -0.1, -0.35), (0.92, -0.1, 0.06)], 'happy': [(-0.88, -0.1, 0.1), (0.88, -0.1, 0.1)], 'asleep': [(-0.84, -0.2, -0.6), (0.84, -0.2, -0.6)]}[mood]
    for x, y, z, r in parts + [(*a, 0.33) for a in arms]:
        e = mb.elements.new()
        e.co, e.radius = (x * w, y, z * squash), r
    mo = D.objects.new('b', mb)
    bpy.context.collection.objects.link(mo)
    bpy.context.view_layer.update()
    me = D.meshes.new_from_object(mo.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    D.objects.remove(mo)
    body = D.objects.new('body', me)
    bpy.context.collection.objects.link(body)
    me.materials.clear()
    sm = body.modifiers.new('s', 'SMOOTH')
    sm.iterations = 12
    body.modifiers.new('u', 'SUBSURF').render_levels = 2
    I.finish(body, skin, g)
    core = ball(mat('fff07a', 0.4, emit=0.6), 0.38, (0, 0.15, -0.35 * squash), (1.3 * w, 0.8, 0.9 * squash), g)
    core.visible_shadow = False
    bubbles([(-0.42, -0.22, 0.02, 0.06), (0.46, -0.24, -0.5 * squash, 0.075), (0.36, -0.2, 0.2 * squash, 0.045), (-0.5, -0.2, -0.48 * squash, 0.05), (-0.12, -0.1, 0.36 * squash, 0.04), (0.18, -0.3, -0.62 * squash, 0.035)], g)
    crown = on_front(body, 0, 0) and max((body.matrix_world @ v.co).z for v in body.data.vertices) - g.location.z
    foam = gel('fff0b8', 0.5, glow=0.3)
    for x, z, r in ((-0.22, -0.02, 0.17), (0.08, 0.06, 0.24), (0.33, -0.06, 0.13)):
        ball(foam, r, (x, 0, crown + z), parent=g)
    if mood != 'asleep':
        bubbles([(0.36, 0, crown + 0.3, 0.07), (0.2, 0, crown + 0.46, 0.045), (0.46, 0, crown + 0.46, 0.03)], g)
    face(body, mood, -0.04 * squash, 0.25, 0.115, g, cheek='ff6a3a')
    return g


CAST = {'dew': dew, 'pip': pip, 'honey': honey}


# Pip's layers: file name -> (mood, what to show). Faces and hands move on their own in pip.js.
PARTS = {'body': ('hello', 'body'), 'body-asleep': ('asleep', 'body'), 'face': ('hello', 'face'), 'face-happy': ('happy', 'face'),
         'face-asleep': ('asleep', 'face'), 'hand': ('hello', 'hand')}


def part_of(o):
    """Which layer a piece of Pip belongs to, by where it sits: hands beside the orb, the face just in front of it."""
    if o.type == 'EMPTY':
        return None
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    x, y = (sum(p[i] for p in pts) / 8 for i in (0, 1))
    return 'hand' if abs(x) > 0.85 else 'face' if y < -0.5 else 'body'


def render_parts(out):
    for name, (mood, show) in PARTS.items():
        g = stage('pip', mood)
        g.rotation_euler, g.location = (0, 0, 0), (0, 0, -0.18)
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE'):
                right = (o.matrix_world @ Vector(o.bound_box[0])).x > 0
                o.hide_render = part_of(o) != show or (show == 'hand' and not right)
        bpy.context.scene.render.filepath = f'{out}/{name}.png'
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[1:]
    parts = '--parts' in args
    args = [a for a in args if a != '--parts']
    opts = {'--size': 512, '--samples': 96}
    for k in opts:
        if k in args:
            i = args.index(k)
            opts[k] = int(args[i + 1])
            del args[i:i + 2]
    global stage

    def stage(name, mood):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        I.materials()
        I.studio(opts['--size'], opts['--samples'], True)
        cam = bpy.context.scene.camera
        cam.location = (0, -10, 1.4)
        cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = 2.7
        return CAST[name](mood)

    if parts:
        return render_parts(args[0])
    for name in args[1:] or CAST:
        for mood in ('hello', 'happy', 'asleep'):
            stage(name, mood)
            bpy.context.scene.render.filepath = f'{args[0]}/{name}-{mood}.png'
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
