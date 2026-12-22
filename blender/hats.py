"""Hats for the explorer: twelve that players buy with their gold, to put where the cap is.

    blender --background --factory-startup --python blender/hats.py                      builds src/assets/creatures/hats.glb
    blender --background --factory-startup --python blender/hats.py -- sheet             pictures/hats-sheet.png and scenes/hats.blend
    blender --background --factory-startup --python blender/hats.py -- icons             src/assets/icons/hats/*.webp
    ... -- sheet tophat,chef                                                             only these, larger: pictures/hats-look.png

`explorer_gestures.py` comes first: it builds the head these hats are fitted to (scenes/explorer.blend).

In explorer.glb the cap is the node `cap` (root > pelvis > spine > head > cap). Every hat is a top-level node of hats.glb
in the space of that same `head` node, at rest at its origin: hang it under `head`, hide `cap`, done.

A hat is modelled round its own band: origin in the middle of the band, Z up, the face at -Y, the head 0.2 wide on
either side. `SEAT` then puts it on the head, tipped like the cap. Colours are in the vertices; the materials are the explorer's.
"""
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hotel_kit
from hotel_kit import *

ROOT = os.path.normpath(os.path.join(HERE, '..'))
PICTURES = os.path.join(ROOT, 'pictures')
ICONS = os.path.join(ROOT, 'src', 'assets', 'icons', 'hats')
GLB = os.path.join(MODELS, 'hats.glb')
SCENE = os.path.join(HERE, 'scenes', 'explorer.blend')
words = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
sin, cos, TAU = math.sin, math.cos, math.tau

# The numbers of explorer.py: how the head is enlarged about the neck, and where the band of the cap sits.
BIG, NECK, BAND_AT, BAND_TIP = 1.12, Vector((0, 0, 1.395)), Vector((0.0, 0.004, 1.672)), (-5, 3)
O = Vector((0, -0.009, -0.077))                       # the middle of the head, seen from the band


def seat(tall):
    """From the space of the band to the space of the explorer's `head` node."""
    return (Matrix.Translation(-NECK * tall) @ Matrix.Scale(tall, 4) @ Matrix.Translation(NECK * (1 - BIG)) @ Matrix.Scale(BIG, 4)
            @ Matrix.Translation(BAND_AT) @ Matrix.Rotation(math.radians(BAND_TIP[1]), 4, 'Y') @ Matrix.Rotation(math.radians(BAND_TIP[0]), 4, 'X'))


# ================================================================ tools
def lerp(a, b, t):
    return a + (b - a) * t


def ease(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bell(x, wide):
    return math.exp(-(x / wide) ** 2)


def turned(a, b):
    """The difference of two angles, at most half a turn."""
    return math.remainder(a - b, TAU)


def rgb(c):
    return srgb(c) if isinstance(c, str) else (c,) * 3 if isinstance(c, (int, float)) else tuple(c)


def mix(a, b, t):
    t = min(1, max(0, t))
    return tuple(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def coloured(name, bm, mat, colours, smooth=True):
    """Mesh plus one colour per vertex, in the order the vertices were made."""
    obj = add(name, bm, mat, smooth)
    it = iter(colours)
    return paint(obj, lambda p, n: next(it))


def dye(obj, colour, vary=0.0, scale=14):
    c = rgb(colour)
    return paint(obj, lambda p, n: tuple(v * (1 + vary * noise.noise(p * scale)) for v in c))


def carry(objs, *moves):
    """Moves the meshes; the last of `moves` is done first, like in a product of matrices."""
    m = Matrix()
    for x in moves:
        m = m @ x
    for o in objs:
        o.data.transform(m)
        o.data.update()
    return objs


at = lambda x, y, z: Matrix.Translation((x, y, z))
turn = lambda axis, degrees: Matrix.Rotation(math.radians(degrees), 4, axis)


def spin(name, mat, rows, sides=28, bend=None, start=0.0):
    """
    Spins rows [(radius, z, colour)] round Z. Angle 0 is the front and grows towards +X. The surface looks outwards where the
    rows go up, down where they go outwards. A row that comes twice makes a crease, and room for another colour.
    `colour` is '#rrggbb' or colour(a, p); bend(p, a, r, z) moves a point.
    """
    bm, rings, tones, before = bmesh.new(), [], [], None
    for r, z, tone in rows:
        ring = []
        for k in range(sides if r > 1e-5 else 1):
            a = start + k / sides * TAU
            p = Vector((r * sin(a), -r * cos(a), z))
            if bend:
                p = Vector(bend(p, math.remainder(a, TAU), r, z))
            ring.append(bm.verts.new(p))
            tones.append(rgb(tone(math.remainder(a, TAU), p)) if callable(tone) else rgb(tone))
        rings.append(ring)
    for (r0, z0, _), (r1, z1, _), low, high in zip(rows, rows[1:], rings, rings[1:]):
        if abs(r0 - r1) + abs(z0 - z1) < 1e-7:
            continue
        for i in range(sides):
            j = (i + 1) % sides
            if len(high) == 1:
                bm.faces.new((low[i], low[j], high[0]))
            elif len(low) == 1:
                bm.faces.new((low[0], high[j], high[i]))
            else:
                bm.faces.new((low[i], low[j], high[j], high[i]))
    return coloured(name, bm, mat, tones)


def sweep(name, mat, pts, w, h, up, colour, sides=6, square=1.0, closed=False, caps=True):
    """An oval (or ribbon, square < 1) along points. w is across, h along `up` (a vector or up(i)); colour is one colour or colour(t, a, p)."""
    pts = [Vector(p) for p in pts]
    n, bm, rings, tones = len(pts), bmesh.new(), [], []
    for i, p in enumerate(pts):
        ahead = pts[(i + 1) % n] if closed or i < n - 1 else p
        behind = pts[i - 1] if closed or i else p
        along = (ahead - behind).normalized()
        u = Vector(up(i) if callable(up) else up)
        u = (u - along * u.dot(along)).normalized()
        side = along.cross(u)
        t = i / (n if closed else n - 1)
        rw, rh = (w(t) if callable(w) else w), (h(t) if callable(h) else h)
        ring = []
        for k in range(sides):
            a = (k + 0.5) / sides * TAU
            c, s = cos(a), sin(a)
            q = p + side * math.copysign(abs(c) ** square, c) * rw + u * math.copysign(abs(s) ** square, s) * rh
            ring.append(bm.verts.new(q))
            tones.append(rgb(colour(t, a, q)) if callable(colour) else rgb(colour))
        rings.append(ring)
    for low, high in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[j], high[k]))
    if caps and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured(name, bm, mat, tones)


def rope(name, mat, pts, radius, colour, sides=5, closed=False):
    """A round tube in one colour, or colour(p)."""
    obj = tube(name, mat, pts, radius, sides, closed)
    return paint(obj, lambda p, n: rgb(colour(p)) if callable(colour) else rgb(colour))


def hoop(name, mat, radius, thick, colour, z=0.0, sides=28, tube_sides=5, bend=None):
    pts = [Vector((radius * sin(a), -radius * cos(a), z)) for a in (k / sides * TAU for k in range(sides))]
    return rope(name, mat, [bend(p, 0, radius, z) for p in pts] if bend else pts, thick, colour, tube_sides, True)


def lump(name, mat, loc, scale, colour, detail=1, rot=(0, 0, 0), vary=0.0):
    return dye(ball(name, mat, loc, scale, detail, rot), colour, vary)


def disc(name, mat, loc, way, radius, high, colour, sides=8):
    """A little dome or button looking towards `way`."""
    obj = lathe(name, mat, [(radius, -high * 0.4), (radius * 0.86, high * 0.7), (0, high)], sides)
    obj.data.transform(Matrix.Translation(loc) @ Vector(way).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return dye(obj, colour)


def blade(name, mat, pts, width, facing, colour, thick=0.004):
    """A flat thing with a rib and two sides, seen from both: feathers, ribbons, leaves. width(t) is a number or (left, right)."""
    bm, tones, sheets = bmesh.new(), [], []
    pts = [Vector(p) for p in pts]
    for flip in (1, -1):
        rows = []
        for i, p in enumerate(pts):
            t = i / (len(pts) - 1)
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
            f = Vector(facing(t) if callable(facing) else facing)
            f = (f - along * f.dot(along)).normalized()
            side = along.cross(f)
            w = width(t)
            left, right = w if isinstance(w, tuple) else (w, w)
            row = []
            for v, q in ((-1, p - side * left), (0, p + f * thick * flip), (1, p + side * right)):
                row.append(bm.verts.new(q))
                tones.append(rgb(colour(t, v)) if callable(colour) else rgb(colour))
            rows.append(row)
        sheets.append(rows)
    for flip, rows in zip((1, -1), sheets):
        for a, b in zip(rows, rows[1:]):
            for j in (0, 1):
                quad = (a[j], b[j], b[j + 1], a[j + 1])
                bm.faces.new(quad)
        bm.normal_update()
        faces = [f for f in bm.faces if any(v in f.verts for v in rows[len(rows) // 2])]
        want = Vector(facing(0.5) if callable(facing) else facing) * flip
        if sum((f.normal.dot(want) * f.calc_area() for f in faces), 0.0) < 0:
            bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.verts[0] in {v for r in rows for v in r}])
    return coloured(name, bm, mat, tones)


# ================================================================ the head they sit on
def fetch_head():
    """The bare head of the explorer (no cap) in the space of the band, for fitting and for the shade it casts."""
    with bpy.data.libraries.load(SCENE) as (there, here):
        here.objects = [n for n in there.objects if n in ('head_mesh', 'head', 'spine', 'pelvis', 'root')]
    objs = {o.name: o for o in here.objects}
    high, node = 0.0, objs['head']
    while node:
        high += node.delta_location.z + node.location.z
        node = node.parent
    mesh = objs['head_mesh'].data.copy()
    tall = high / NECK.z
    for o in here.objects:
        bpy.data.objects.remove(o)
    for mat in list(bpy.data.materials):              # the hats get clean materials of the same names
        bpy.data.materials.remove(mat)
    mesh.materials.clear()
    mesh.transform(seat(tall).inverted())
    head = bpy.data.objects.new('bare_head', mesh)
    bpy.context.scene.collection.objects.link(head)
    return head, tall


def surf(az, el, off=0.0):
    """Point on the outside of the hair or face, in degrees: az 0 is the front, + towards +X. Also the way out."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((sin(a) * cos(e), -cos(a) * cos(e), sin(e)))
    p = TREE.ray_cast(O + d * 0.9, -d)[0]
    return p + d * off, d


def materials():
    global matte, leather, brass, glow
    matte = material('matte', '#ffffff', 0.8)
    leather = material('leather', '#ffffff', 0.42)    # anything with a shine: silk, wax, china, gilding
    brass = material('brass', '#d9a441', 0.32, 0.85)
    glow = material('glow-lantern', '#ffc766', 0.4, emit='#ffb347')


GOLD, OLD_GOLD, CREAM, RED = '#e3a93f', '#a06c22', '#efe2c4', '#d1352f'


# ================================================================ the hats
def tophat():
    """A silk hat that somebody has sat on, with a green feather."""
    silk, deep, lining, ribbon = '#7a4f86', '#553360', '#3a2342', '#e8b040'

    def shape(p, a, r, z):
        k = max(0.0, (r - 0.212) / 0.088)
        p = p.copy()
        p.z += k ** 1.4 * (0.052 * sin(a) ** 2 - 0.022 * cos(a) ** 2)
        if z > 0.06:
            dent = 0.60 * bell(turned(a, 0.55), 0.62) * bell(z - 0.222, 0.050) + 0.16 * bell(turned(a, -2.2), 0.8) * bell(z - 0.17, 0.045)
            p.x, p.y = p.x * (1 - dent), p.y * (1 - dent)
            t = ease(0.17, 0.33, z)
            p.z -= 0.24 * t * (p.x * sin(0.75) - p.y * cos(0.75)) + 0.012 * t
            p.x += 0.050 * t
            p.y -= 0.022 * t
        return p
    crown = lambda a, p: mix(silk, deep, 0.8 * bell(turned(a, 0.62), 0.5) * bell(p.z - 0.215, 0.035) + 0.25 * bell(turned(a, 2.6), 0.9))
    rows = [(0.170, 0.004, lining), (0.220, 0.002, lining), (0.262, 0.004, lining), (0.298, 0.012, lining), (0.306, 0.018, ribbon), (0.303, 0.026, ribbon), (0.294, 0.024, silk), (0.262, 0.014, silk), (0.221, 0.013, deep),
            (0.212, 0.018, deep), (0.212, 0.018, ribbon), (0.206, 0.075, ribbon), (0.206, 0.075, deep), (0.193, 0.105, crown), (0.181, 0.145, crown), (0.177, 0.180, crown), (0.177, 0.205, crown), (0.178, 0.228, crown),
            (0.180, 0.255, crown), (0.185, 0.295, crown), (0.193, 0.340, crown), (0.193, 0.340, silk), (0.186, 0.347, silk), (0.120, 0.338, deep), (0, 0.330, deep)]
    parts = [spin('silk', leather, rows, 28, shape)]
    # the feather: stuck in the ribbon, over the top and back
    path = curve([(0.202, -0.055, 0.045), (0.238, -0.040, 0.150), (0.262, 0.005, 0.250), (0.270, 0.075, 0.335), (0.250, 0.165, 0.385), (0.215, 0.235, 0.375)], 3)
    notch = lambda t, k: 0.72 if k in (int(t * 15) % 5, ) else 1.0
    wide = lambda t: 0.052 * min(1, 5 * max(0.02, t - 0.10)) ** 0.6 * max(0.05, 1 - t ** 3.5)
    parts.append(blade('feather', matte, path, lambda t: (wide(t) * notch(t, 2), wide(t) * notch(t, 4)), (0.45, -1, 0.10), lambda t, v: mix('#22a044', '#8ff07c', 0.10 + 0.7 * t) if v else '#dcf7b4', 0.007))
    parts.append(disc('stud', leather, (0.209, -0.056, 0.047), (1, -0.25, 0), 0.021, 0.012, GOLD, 8))
    return parts


def bellhop():
    """The page's pillbox: red felt, gold cord, and a strap under the chin."""
    wine = '#8d1a20'
    tip = at(0.020, 0.012, 0.066) @ turn('Y', 9) @ turn('X', 4)
    rows = [(0.120, 0.004, wine), (0.176, 0.0, wine), (0.179, 0.010, RED), (0.177, 0.060, RED), (0.181, 0.118, RED), (0.175, 0.130, RED), (0.175, 0.130, RED), (0.160, 0.137, '#dd4038'), (0.090, 0.142, '#dd4038'), (0.0, 0.143, RED)]
    parts = carry([spin('felt', matte, rows, 28)], tip)
    gilt = [hoop('cord', brass, 0.182, 0.0105, 1.0, 0.012, 28, 4), hoop('cord', brass, 0.183, 0.0095, 1.0, 0.122, 28, 4), disc('button', brass, (0, 0, 0.143), (0, 0, 1), 0.026, 0.018, 1.0, 9)]
    # the house's mark on the front: a little key
    gilt += [torus('bow', brass, 0.019, 0.0062, (0, -0.184, 0.092), (90, 0, 0), 10, 4), rope('stem', brass, [(0, -0.184, 0.075), (0, -0.184, 0.034)], 0.0060, 1.0, 5), box('bit', brass, (0.020, 0.008, 0.011), (0.010, -0.184, 0.040))]
    parts += carry(gilt, tip)
    line = []
    for az, el in ((-86, 24), (-80, 6), (-71, -14), (-58, -32), (-38, -45), (-14, -51), (14, -51), (38, -45), (58, -32), (71, -14), (80, 6), (86, 24)):
        line.append(surf(az, el))
    away = [(p - O).length for p, d in line]          # bridges the hollows between the locks
    away = [max(r, 0.5 * (away[max(0, i - 1)] + away[min(len(away) - 1, i + 1)])) + 0.007 for i, r in enumerate(away)]
    pts = curve([O + d * r for (p, d), r in zip(line, away)], 2)
    ways = [(p - O).normalized() for p in pts]
    parts.append(sweep('strap', matte, pts, 0.0135, 0.0050, lambda i: ways[i], '#4a2618', 4, 0.8))
    for s in (3, len(pts) - 4):
        parts.append(disc('strap button', brass, pts[s] + ways[s] * 0.004, ways[s], 0.015, 0.008, 1.0, 7))
    return parts


def nightcap():
    """Stripes, and a pompom that reaches the shoulder."""
    blue, night = '#3b86b4', '#2b6388'
    spine = curve([(0, 0.004, 0.030), (-0.002, 0.004, 0.095), (0.0, 0.006, 0.158), (0.030, 0.014, 0.222), (0.098, 0.022, 0.264), (0.182, 0.030, 0.248), (0.246, 0.034, 0.170), (0.277, 0.032, 0.062), (0.288, 0.026, -0.056), (0.290, 0.018, -0.172)], 12)
    girth = [(0.0, 0.207), (0.08, 0.202), (0.16, 0.186), (0.25, 0.158), (0.33, 0.130), (0.43, 0.102), (0.54, 0.080), (0.66, 0.066), (0.78, 0.053), (0.90, 0.040), (1.0, 0.024)]
    walk = [0.0]
    for a, b in zip(spine, spine[1:]):
        walk.append(walk[-1] + (b - a).length)

    def spot(t):
        d = t * walk[-1]
        i = min(len(spine) - 2, sum(1 for w in walk if w <= d) - 1)
        return spine[i].lerp(spine[i + 1], (d - walk[i]) / (walk[i + 1] - walk[i]))

    def size(t):
        i = max(0, min(len(girth) - 2, sum(1 for g in girth if g[0] <= t) - 1))
        return lerp(girth[i][1], girth[i + 1][1], ease(0, 1, (t - girth[i][0]) / (girth[i + 1][0] - girth[i][0])) * 0.35 + 0.65 * (t - girth[i][0]) / (girth[i + 1][0] - girth[i][0]))
    stripes, ts, tones = 9, [], []
    for k in range(stripes):                          # two rings close together where one colour meets the next
        for f in (0.0, 0.5, 0.985):
            ts.append((k + f) / stripes)
            tones.append(blue if k % 2 else CREAM)
    ts.append(1.0)
    tones.append(CREAM)
    bm, rings, cols, side, n = bmesh.new(), [], [], Vector((0, 1, 0)), 18
    for t, tone in zip(ts, tones):
        p, along = spot(t), (spot(min(1, t + 0.02)) - spot(max(0, t - 0.02))).normalized()
        side = (side - along * side.dot(along)).normalized()
        up = along.cross(side)
        ring = []
        for k in range(n):
            a = k / n * TAU
            fold = 1 + 0.055 * sin(3 * a + 11 * t) * ease(0.12, 0.35, t) + 0.030 * sin(5 * a - 17 * t) * ease(0.1, 0.3, t)
            r = size(t) * fold
            ring.append(bm.verts.new(p + (side * cos(a) + up * sin(a)) * r))
            cols.append(mix(tone, night if tone == blue else '#cdb98f', 0.35 * (1 - fold) / 0.085))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [coloured('knit', bm, matte, cols)]
    rib = lambda a, p: mix(CREAM, '#c9b58c', 0.5 + 0.5 * cos(a * 12))
    puff = lambda p, a, r, z: p + Vector((0, 0, 0.004 * sin(3 * a)))
    parts.append(spin('cuff', matte, [(0.186, -0.006, rib), (0.207, -0.014, rib), (0.221, 0.004, rib), (0.224, 0.026, rib), (0.216, 0.048, rib), (0.198, 0.056, rib), (0.180, 0.050, rib)], 24, puff))
    pom = ball('pompom', matte, detail=2)
    for v in pom.data.vertices:
        v.co *= 0.058 * (1 + 0.16 * noise.noise(v.co * 5.1))
    paint(pom, lambda p, n: mix(CREAM, '#ffffff', 0.5 + noise.noise(p * 60)))
    parts += carry([pom], at(0.290, 0.016, -0.212))
    return parts


def lampshade():
    """Straight off the bedside lamp, and still on."""
    amber, pale, trim = '#dd8f3e', '#ffdc92', '#a3272c'
    panels = 8

    def shape(p, a, r, z):
        f = abs(sin(a * panels / 2))                  # 0 on a rib, 1 in the middle of a panel: scallops and a waist between the ribs
        low = 1 - ease(0.03, 0.12, z)
        k = 1 + 0.030 * (f - 0.5)
        return Vector((p.x * k, p.y * k, p.z - 0.020 * f * low))

    def silk(a, p):
        f = abs(sin(a * panels / 2))
        c = mix(pale, amber, ease(0.03, 0.25, p.z) * 0.85 + 0.12)
        return mix(c, '#8a4a22', 0.55 * (1 - ease(0.0, 0.22, f)))
    n = panels * 4
    outside = [(0.288, 0.030, trim), (0.291, 0.036, trim), (0.286, 0.052, trim), (0.286, 0.052, silk), (0.262, 0.085, silk), (0.232, 0.130, silk), (0.203, 0.180, silk), (0.180, 0.235, silk), (0.170, 0.272, silk), (0.170, 0.272, trim), (0.174, 0.280, trim), (0.169, 0.294, trim), (0.161, 0.292, trim), (0.159, 0.276, trim)]
    parts = [spin('silk', matte, outside, n, shape)]
    warm = '#ffffff'
    parts.append(spin('light', glow, [(0, 0.262, warm), (0.100, 0.264, warm), (0.159, 0.270, warm)][::-1], 16))
    parts.append(spin('light', glow, [(0.158, 0.262, warm), (0.190, 0.180, warm), (0.246, 0.085, warm), (0.281, 0.026, warm)], n, shape))    # looks in
    parts.append(spin('light', glow, [(0.279, 0.016, warm), (0.2815, 0.030, warm)], n, shape))                                              # a line of light behind the fringe
    for k in range(40):
        a = (k + 0.5) / 40 * TAU
        foot = shape(Vector((0.2885 * sin(a), -0.2885 * cos(a), 0.034)), a, 0.2885, 0.034)
        out = Vector((sin(a), -cos(a), 0))
        long = 0.034 + 0.005 * sin(k * 2.7)
        parts.append(rope('fringe', matte, [foot, foot + out * 0.002 + Vector((0, 0, -long))], lambda t: 0.0050 + 0.0035 * t, lambda p: mix(GOLD, '#fff0b8', ease(0.02, -0.01, p.z)), 3))
    parts += [rope('spider', matte, [(-0.162, 0, 0.284), (0, 0, 0.288), (0.162, 0, 0.284)], 0.0055, OLD_GOLD, 4), rope('spider', matte, [(0, -0.162, 0.284), (0, 0, 0.288), (0, 0.162, 0.284)], 0.0055, OLD_GOLD, 4)]
    parts.append(spin('finial', matte, [(0.010, 0.284, OLD_GOLD), (0.012, 0.300, GOLD), (0.024, 0.312, GOLD), (0.026, 0.326, GOLD), (0.012, 0.342, GOLD), (0.0, 0.352, GOLD)], 9))
    return carry(parts, turn('Y', -4), turn('X', 3))


def chef():
    """A toque that has had a long day: pleated, tall, and coming down on one side."""
    white, crease = '#fbf6ea', '#bfb6a6'
    pleats = 14

    def shape(p, a, r, z):
        p = p.copy()
        up = ease(0.105, 0.17, z)
        f = abs(sin(a * pleats / 2)) ** 0.7
        k = 1 + up * (0.105 * f - 0.05) * (1 - 0.6 * ease(0.33, 0.40, z)) + 0.05 * up * sin(2 * a + 1)
        p.x, p.y = p.x * k, p.y * k
        t = ease(0.16, 0.40, z)
        lean = p.x * 0.80 - p.y * 0.60                # towards the front right: that side has given up
        p.z -= 0.50 * t * (lean + 0.10) * (0.55 + 0.45 * ease(-0.1, 0.2, lean)) - 0.030 * t
        p.x += 0.088 * t
        p.y -= 0.050 * t
        dent = bell(turned(a, 0.8), 0.7) * bell(z - 0.20, 0.050) * 0.04
        p.x, p.y = p.x * (1 - dent), p.y * (1 - dent)
        return p

    def linen(a, p):
        return mix(crease, white, 0.25 + 0.95 * abs(sin(a * pleats / 2)) ** 0.6)
    rows = [(0.180, -0.004, crease), (0.209, -0.004, white), (0.215, 0.004, white), (0.211, 0.093, white), (0.198, 0.103, crease), (0.198, 0.103, linen), (0.199, 0.135, linen), (0.205, 0.175, linen), (0.216, 0.215, linen),
            (0.238, 0.255, linen), (0.262, 0.295, linen), (0.266, 0.335, linen), (0.238, 0.372, linen), (0.170, 0.396, linen), (0.085, 0.400, linen), (0.0, 0.392, crease)]
    return [spin('linen', matte, rows, pleats * 3, shape)]


def fez():
    felt, deep = '#a3182f', '#6d0f20'
    tip = at(-0.012, 0.010, 0.052) @ turn('Y', -7) @ turn('X', -4)
    body = lambda a, p: mix(felt, deep, 0.35 * ease(0.06, 0.0, p.z))
    rows = [(0.130, 0.004, deep), (0.187, 0.0, deep), (0.190, 0.008, body), (0.182, 0.055, body), (0.170, 0.120, body), (0.158, 0.185, body), (0.150, 0.222, felt), (0.143, 0.230, felt), (0.143, 0.230, '#b8243c'), (0.080, 0.233, '#b8243c'), (0.0, 0.234, '#b8243c')]
    parts = [spin('felt', matte, rows, 26)]
    parts.append(disc('button', matte, (0, 0, 0.234), (0, 0, 1), 0.020, 0.016, GOLD, 9))
    # the cord runs over the edge at the front right and the tassel swings below it
    path = curve([(0, 0, 0.244), (0.060, -0.045, 0.246), (0.118, -0.090, 0.243), (0.140, -0.108, 0.212), (0.148, -0.120, 0.170), (0.158, -0.128, 0.140)], 3)
    parts.append(rope('cord', matte, path, 0.0085, GOLD, 5))
    end = Vector(path[-1])
    skirt = lambda a, p: mix(GOLD, OLD_GOLD, 0.5 + 0.5 * cos(a * 9))
    tassel = [spin('tassel', matte, [(0.0, 0.016, GOLD), (0.017, 0.010, GOLD), (0.022, -0.004, GOLD), (0.015, -0.018, OLD_GOLD), (0.015, -0.024, OLD_GOLD), (0.023, -0.040, skirt), (0.031, -0.080, skirt), (0.036, -0.122, skirt), (0.0, -0.112, OLD_GOLD)][::-1], 18, lambda p, a, r, z: p + Vector((0, 0, 0.007 * cos(a * 9) * (z < -0.11))))]
    parts += carry(tassel, Matrix.Translation(end), turn('Y', -6))
    return carry(parts, tip)


def boater():
    """Stiff straw, a striped ribbon and a bow."""
    straw, shade = '#edcf7c', '#bd8d3c'

    def weave(k):
        return lambda a, p: mix(straw, shade, 0.40 * (k % 2) + 0.10 * ((round(a / TAU * 26) + k) % 2))
    navy, cream, red = '#28497f', '#f4ead0', '#cc3a34'
    rows = [(0.165, 0.020, shade), (0.230, 0.015, weave(0)), (0.285, 0.015, weave(1)), (0.330, 0.016, weave(0)), (0.336, 0.022, shade), (0.330, 0.029, shade),
            (0.330, 0.029, weave(1)), (0.300, 0.030, weave(0)), (0.270, 0.030, weave(1)), (0.238, 0.030, weave(0)), (0.212, 0.031, shade)]
    rows += [(0.212, 0.031, navy), (0.211, 0.056, navy), (0.211, 0.056, cream), (0.210, 0.072, cream), (0.210, 0.072, red), (0.208, 0.092, red), (0.208, 0.092, cream), (0.206, 0.106, cream)]
    rows += [(0.201, 0.107, shade), (0.199, 0.130, weave(0)), (0.196, 0.152, weave(1)), (0.194, 0.172, weave(0)), (0.186, 0.181, straw), (0.186, 0.181, weave(1)), (0.130, 0.184, weave(0)), (0.070, 0.185, weave(1)), (0.0, 0.185, shade)]
    parts = [spin('straw', matte, rows, 26)]
    # the bow, on the side that the ribbon ends
    side = math.radians(62)
    base = Vector((sin(side), -cos(side), 0)) * 0.217 + Vector((0, 0, 0.066))
    out, across = Vector((sin(side), -cos(side), 0)), Vector((cos(side), sin(side), 0))
    for s in (-1, 1):
        ends = curve([base, base + across * s * 0.040 + out * 0.020 + Vector((0, 0, 0.016)), base + across * s * 0.086 + out * 0.012 + Vector((0, 0, 0.012))], 2)
        parts.append(blade('bow', matte, ends, lambda t: 0.012 + 0.024 * ease(0, 0.9, t), out, lambda t, v: cream if v == 0 else red, 0.010))
        tail = curve([base, base + across * s * 0.030 + out * 0.022 + Vector((0, 0, -0.026)), base + across * s * 0.052 + out * 0.060 + Vector((0, 0, -0.030)), base + across * s * 0.066 + out * 0.098 + Vector((0, 0, -0.027))], 2)
        parts.append(blade('tail', matte, tail, lambda t: 0.012 + 0.010 * t, out * 0.4 + Vector((0, 0, 1)), lambda t, v: cream if v == 0 else navy, 0.005))
    parts.append(lump('knot', matte, base + out * 0.010, (0.018, 0.018, 0.020), red, 1))
    return carry(parts, at(0, 0, 0.004), turn('Y', 7), turn('X', -3))


def key_of(high, kind, seed):
    """An old key standing on its bit, bow up: middle at the origin, flat against the XZ plane. Thicker than real keys: it must read from afar."""
    top, tone = high / 2, 0.93 + 0.07 * sin(seed * 2.3)
    parts = []
    if kind == 'clover':
        for a in (90, 210, 330):
            parts.append(torus('bow', brass, 0.0225, 0.0098, (cos(math.radians(a)) * 0.031, 0, top - 0.050 + sin(math.radians(a)) * 0.031), (90, 0, 0), 8, 3))
    elif kind == 'heart':
        pts = [(0, 0, top - 0.092), (0.036, 0, top - 0.058), (0.046, 0, top - 0.028), (0.026, 0, top - 0.010), (0, 0, top - 0.032), (-0.026, 0, top - 0.010), (-0.046, 0, top - 0.028), (-0.036, 0, top - 0.058)]
        parts.append(sweep('bow', brass, pts, 0.0105, 0.0105, (0, 1, 0), 1.0, 4, 1.0, True))
    else:
        parts.append(torus('bow', brass, 0.0385, 0.0115, (0, 0, top - 0.046), (90, 0, 0), 12, 4))
    parts.append(lathe('stem', brass, [(0.0120, top - 0.086), (0.0215, top - 0.098), (0.0115, top - 0.112), (0.0115, -top), (0, -top)][::-1], 6))
    for z, w in ((-top + 0.016, 0.043), (-top + 0.050, 0.032)):
        parts.append(box('bit', brass, (w, 0.0120, 0.021), (w / 2 + 0.002, 0, z), smooth=True))
    for p in parts:
        paint(p, lambda q, n: mix((tone, tone, tone), (0.46, 0.36, 0.26), 0.7 * noise.noise(q * 30 + Vector((seed, 0, 0)))))
    return parts

def keycrown():
    """Room keys on a ring, bows up. Nobody asked for them back."""
    parts, count = [], 8
    kinds = ('clover', 'ring', 'heart')
    ring = lambda a: Vector((0.219 * sin(a), -0.222 * cos(a), 0.040 + 0.006 * sin(2 * a)))
    parts.append(rope('hoop', brass, [ring(k / 24 * TAU) for k in range(24)], 0.0085, 0.8, 4, True))
    parts.append(rope('hoop', brass, [ring(k / 24 * TAU) + Vector((0, 0, 0.034)) for k in range(24)], 0.0060, 0.65, 3, True))
    for k in range(count):
        a = k / count * TAU
        high = (0.290, 0.235, 0.262)[k % 3] if k else 0.312
        key = key_of(high, kinds[k % 3], k)
        flare, roll = 9 + 3 * sin(k * 2.1), (0, 7, -9, 5, -6, 10, -4, 8, -8)[k]
        parts += carry(key, Matrix.Translation(ring(a) + Vector((sin(a), -cos(a), 0)) * 0.012), turn('Z', math.degrees(a)), turn('X', flare), turn('Y', roll), at(0, 0, high / 2 - 0.066))
    # one still has its tag
    a = 1 / count * TAU + 0.26
    spot = ring(a) + Vector((sin(a), -cos(a), 0)) * 0.024
    tag = [box('tag', leather, (0.056, 0.008, 0.080), (0, 0, -0.052))]
    dye(tag[0], RED)
    tag += [dye(box('label', leather, (0.034, 0.003, 0.032), (0, -0.0040, -0.054)), '#f6ead0'), rope('thread', leather, [(0, 0, 0.012), (0, -0.002, -0.018)], 0.003, '#f6ead0', 4)]
    parts += carry(tag, Matrix.Translation(spot), turn('Z', math.degrees(a)), turn('X', 6), turn('Y', 12))
    return carry(parts, turn('X', -2))


def flame(at_, high, lean=0.0):
    """One tongue of fire."""
    rows = [(0.0, 0.0), (0.62, 0.09), (1.0, 0.28), (0.88, 0.50), (0.48, 0.76), (0.0, 1.0)]
    fire = spin('flame', glow, [(r * high * 0.235, z * high, '#ffffff' if z < 0.75 else '#ffd9a0') for r, z in rows], 8, lambda p, a, r, z: p + Vector((lean * (z / high) ** 2, 0.4 * lean * sin(5 * z / high), 0)))
    return carry([fire], Matrix.Translation(at_))


def candles():
    """A small chandelier, lit. Mind the ceiling."""
    wax, gilt, dark = '#f3e4c0', '#d9a03c', '#80521c'
    metal = lambda p: mix(gilt, dark, 0.35 + 0.9 * noise.noise(p * 24))
    R = 0.226
    parts = [spin('ring', leather, [(R - 0.010, 0.032, dark), (R + 0.006, 0.028, gilt), (R + 0.013, 0.042, gilt), (R + 0.004, 0.051, gilt), (R + 0.009, 0.066, gilt), (R - 0.012, 0.070, dark), (R - 0.010, 0.032, dark)], 26)]
    for k, (deg, high) in enumerate(((0, 0.128), (120, 0.098), (240, 0.112))):
        a = math.radians(deg + 4)
        out = Vector((sin(a), -cos(a), 0))
        arm = curve([out * R + Vector((0, 0, 0.050)), out * (R + 0.044) + Vector((0, 0, 0.030)), out * (R + 0.066) + Vector((0, 0, 0.062)), out * (R + 0.046) + Vector((0, 0, 0.098))], 2)
        parts.append(rope('arm', leather, arm, lambda t: 0.0125 - 0.003 * t, metal, 5))
        foot = out * (R + 0.046) + Vector((0, 0, 0.094))
        pan = [spin('pan', leather, [(0.012, 0.0, dark), (0.050, 0.012, gilt), (0.056, 0.022, gilt), (0.028, 0.012, dark), (0.029, 0.032, gilt), (0.022, 0.032, dark)], 11)]
        top = 0.026 + high
        drip = lambda p, a_, r, z, q=k: p + Vector((sin(a_), -cos(a_), 0)) * (0.0060 * max(0.0, sin(3 * a_ + q * 2)) * (0.05 < z < top) * (z > 0.05 + 0.03 * sin(a_ + q)))
        pan.append(spin('wax', leather, [(0.0245, 0.026, wax), (0.0242, 0.030 + high * 0.45, wax), (0.0245, top - 0.016, wax), (0.0262, top - 0.003, '#fff3cf'), (0.0215, top, '#ffe2a0'), (0.0, top - 0.008, '#ffcf7a')], 11, drip))
        pan.append(rope('wick', leather, [(0, 0, top - 0.010), (0.001, 0, top + 0.014)], 0.0030, '#2a1a12', 3))
        for j in range(1):                            # a run of wax over the edge
            b = 1.1 + j * 2.6 + k
            r = Vector((sin(b), -cos(b), 0))
            pan.append(rope('drip', leather, [r * 0.026 + Vector((0, 0, top - 0.010)), r * 0.029 + Vector((0, 0, top - 0.034 - 0.012 * j)), r * 0.030 + Vector((0, 0, top - 0.052 - 0.018 * j))], lambda t: 0.0046 + 0.0032 * t, wax, 5))
        pan += flame((0.001, 0, top + 0.002), 0.088 + 0.008 * sin(k * 2), 0.010 * (-1) ** k)
        parts += carry(pan, Matrix.Translation(foot))
    # drops of glass, and a string of beads from arm to arm
    for k in range(3):
        for f in (0.22, 0.5, 0.78):
            a = math.radians(4 + 120 * (k + f))
            low = 0.034 - 0.030 * sin(math.pi * f)
            p = Vector((sin(a) * (R + 0.010), -cos(a) * (R + 0.010), low))
            parts += carry([spin('drop', leather, [(0.0, -0.046, '#ffffff'), (0.0115, -0.026, '#cfe4f2'), (0.0070, -0.008, '#ffffff'), (0.0, 0.002, '#ffffff')], 5)], Matrix.Translation(p))
        a0, a1 = (math.radians(4 + 120 * (k + f)) for f in (0, 1))
        line = [Vector((sin(a) * (R + 0.011), -cos(a) * (R + 0.011), 0.040 - 0.034 * sin(math.pi * f))) for f in (i / 8 for i in range(9)) for a in (lerp(a0, a1, f),)]
        parts.append(rope('beads', leather, line, lambda t: 0.0042, gilt, 3))
    return parts


def leaf(base, out, up, length, width, curl, broken=1.0, seed=0.0):
    """An acanthus leaf of plaster, like those round Rush's face: a rib, notched lobes and a tip that curls."""
    base, out, up = Vector(base), Vector(out).normalized(), Vector(up)
    up = (up - out * up.dot(out)).normalized()
    side = out.cross(up)
    rows = [(0.0, 0.50), (0.24, 1.0), (0.35, 0.70), (0.52, 0.96), (0.63, 0.62), (0.80, 0.62), (1.0, 0.05)]
    rows = [r for r in rows if r[0] <= broken]
    bm, tones, tops, unders = bmesh.new(), [], [], []
    for t, w in rows:
        lift = 0.35 * t * length - curl * length * t ** 2.4
        half = width / 2 * w
        row, below = [], []
        for v, relief, tone in ((-1, -0.10, 0.90), (-0.5, 0.02, 0.72), (0, 0.13, 1.0), (0.5, 0.02, 0.72), (1, -0.10, 0.90)):
            swept = t * length + 0.16 * abs(v) * width * (1 - 0.5 * t)
            p = base + out * swept + side * (v * half + 0.10 * width * sin(seed + 2 * t)) + up * (lift + relief * width * (1 - 0.5 * t))
            row.append(bm.verts.new(p))
            tones.append(mix('#f6ecd8', '#a8906c', 1.6 * (1 - tone)))
            if v in (-1, 0, 1):
                below.append(bm.verts.new(p - up * (0.022 if v == 0 else 0.005)))
                tones.append(rgb('#cbbb9d'))
        tops.append(row)
        unders.append(below)
    for a, b, c, d in zip(tops, tops[1:], unders, unders[1:]):
        for j in range(4):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        for j in range(2):
            bm.faces.new((c[j], d[j], d[j + 1], c[j + 1]))
        bm.faces.new((a[0], b[0], d[0], c[0]))
        bm.faces.new((a[4], c[2], d[2], b[4]))
    a, c = tops[-1], unders[-1]
    bm.faces.new((a[0], a[1], a[2], a[3], a[4], c[2], c[1], c[0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return coloured('leaf', bm, matte, tones)


def rosette():
    """A ceiling rose that came along, floating a hand above the hair. The embers are Rush's."""
    plaster, old = '#f4e9d2', '#bba684'
    parts = []
    lit = lambda a, p: mix(plaster, old, 0.5 + noise.noise(p * 26))
    rows = [(0.112, 0.004, old), (0.122, -0.014, old), (0.166, -0.010, old), (0.173, 0.006, lit), (0.162, 0.018, plaster), (0.150, 0.013, old), (0.138, 0.024, plaster), (0.112, 0.004, old)]
    parts.append(spin('moulding', matte, rows, 24))
    count = 10
    for k in range(count):
        a = (k + 0.5) / count * TAU
        out = Vector((sin(a), -cos(a), 0))
        snapped = {4: 0.60}.get(k, 1.0)
        parts.append(leaf(out * 0.150 + Vector((0, 0, 0.004)), out, (0, 0, 1), 0.140 * (1 + 0.09 * sin(k * 2.4)), 0.124, 0.16 + 0.14 * sin(k * 1.7), snapped, k))
        if snapped < 1:                               # its tip follows a little way off
            tip = lump('chip', matte, out * 0.290 + Vector((0.01, 0, 0.030)), (0.016, 0.020, 0.009), plaster, 1, (20, 30, 50), 0.4)
            parts.append(sharpen(tip, 20))
    # embers in the cracks, and a thread of fire on the inside of the ring
    parts.append(spin('ember', glow, [(0.122, 0.018, '#ffffff'), (0.1085, 0.014, '#ffffff'), (0.1085, 0.000, '#ffffff'), (0.118, -0.012, '#ffffff')], 24, lambda p, a, r, z: p * (1 - 0.02 * sin(7 * a) - 0.02 * sin(11 * a + 1))))
    for a0 in (0.42, 1.9, 3.3, 5.4):
        pts = [Vector((sin(a0 + da) * r, -cos(a0 + da) * r, z)) for r, da, z in ((0.114, 0.0, 0.016), (0.136, 0.06, 0.0265), (0.151, -0.05, 0.0165), (0.176, 0.03, 0.0110))]
        parts.append(sweep('crack', glow, pts, lambda t: 0.0062 * (1 - t) + 0.0012, 0.0030, (0, 0, 1), '#ffffff', 4))
    # low in front, high at the back, so that it is an oval and not a line to somebody of the same height
    return carry(parts, at(0, 0.020, 0.318), turn('Y', -5), turn('X', 30))


def teacup():
    """Afternoon tea, afterwards."""
    china, shade, blue = '#fbf5e8', '#d9d0be', '#2f5fa8'
    lean = lambda p, a, r, z: p + Vector((0, 0, 0.010 * max(0, (r - 0.23) / 0.09) * sin(2 * a)))
    saucer = [(0.180, 0.016, shade), (0.226, 0.010, shade), (0.280, 0.022, china), (0.322, 0.044, china), (0.328, 0.050, GOLD), (0.322, 0.056, GOLD), (0.322, 0.056, china), (0.302, 0.046, china), (0.302, 0.046, blue), (0.284, 0.037, blue), (0.284, 0.037, china), (0.250, 0.029, china), (0.205, 0.029, shade)]
    parts = [spin('saucer', leather, saucer, 26, lean)]
    cup = [(0.200, 0.030, shade), (0.222, 0.030, GOLD), (0.225, 0.037, GOLD), (0.221, 0.044, GOLD), (0.221, 0.044, china), (0.219, 0.056, china), (0.219, 0.056, blue), (0.217, 0.066, blue), (0.217, 0.066, china), (0.212, 0.105, china), (0.200, 0.145, china), (0.178, 0.182, china), (0.146, 0.210, china), (0.112, 0.224, china),
           (0.112, 0.250, china), (0.105, 0.257, GOLD), (0.094, 0.234, shade), (0.0, 0.230, shade)]
    body = [spin('cup', leather, cup, 24)]
    ear = curve([(0.212, 0, 0.176), (0.262, 0, 0.196), (0.300, 0, 0.170), (0.296, 0, 0.120), (0.256, 0, 0.084), (0.210, 0, 0.082)], 2)
    body.append(sweep('ear', leather, ear, 0.0165, 0.0115, (0, 1, 0), lambda t, a, p: china if 0.12 < t < 0.9 else shade, 6, 0.9))
    for k in range(8):                                # painted roses, turned over like the cup
        a = (k + 0.5) / 8 * TAU
        r = 0.2115
        out = Vector((sin(a), -cos(a), 0.22)).normalized()
        p = Vector((sin(a) * r, -cos(a) * r, 0.112 + 0.010 * (-1) ** k))
        flower = disc('rose', leather, p, out, 0.0215, 0.006, '#d8485a', 6)
        body.append(flower)
        body.append(disc('heart', leather, p + out * 0.005, out, 0.0090, 0.004, '#ffd36a', 4))
        q = p + Vector((cos(a), sin(a), 0)) * 0.031 + Vector((0, 0, -0.012)) - out * 0.0010
        body.append(disc('sprig', leather, q, out, 0.0105, 0.004, '#4f9a5a', 4))
    parts += carry(body, at(-0.004, 0, 0.0), turn('Y', 5))
    # the bag is still in there: its string hangs over the edge, with the label
    a = math.radians(-58)
    out = Vector((sin(a), -cos(a), 0))
    line = curve([out * 0.222 + Vector((0, 0, 0.034)), out * 0.280 + Vector((0, 0, 0.042)), out * 0.334 + Vector((0, 0, 0.054)), out * 0.340 + Vector((0, 0, 0.010)), out * 0.336 + Vector((0, 0, -0.030))], 2)
    parts.append(rope('string', leather, line, 0.0032, '#fffaf0', 4))
    tag = [dye(box('label', leather, (0.058, 0.004, 0.062), (0, 0, -0.030)), '#f8edd2'), dye(box('print', leather, (0.040, 0.0052, 0.030), (0, 0, -0.034)), '#c8362f')]
    parts += carry(tag, Matrix.Translation(line[-1]), turn('Z', -58), turn('Y', 9))
    return carry(parts, turn('Y', 3), turn('X', -2))


def spider():
    """Timothy, who has decided that this is a very good chair."""
    fur, ink, fawn = '#7a4d5e', '#3d2430', '#d2a47c'
    hide = lambda p, k=0.0: mix(ink, fur, 0.75 + k + 0.9 * noise.fractal(p * 26, 1, 2, 2))
    parts = []
    belly = ball('belly', matte, (0, 0.082, 0.228), (0.092, 0.112, 0.080), 2, (14, 0, 0))
    paint(belly, lambda p, n: mix(hide(p), fawn, 0.55 * ease(0.2, 0.8, sin((p.y - 0.8 * abs(p.x)) * 105)) * ease(0.235, 0.275, p.z) * ease(0.012, 0.03, abs(p.x))))
    chest = ball('chest', matte, (0, -0.030, 0.200), (0.066, 0.070, 0.046), 1)
    paint(chest, lambda p, n: hide(p, 0.1))
    H, S = Vector((0, -0.118, 0.222)), Vector((0.073, 0.064, 0.062))
    face = ball('face', matte, H, S, 2)
    parts += [belly, chest, paint(face, lambda p, n: mix(hide(p, 0.15), fawn, 0.65 * bell(p.z - 0.197, 0.020) * ease(-0.12, -0.16, p.y)))]
    # his mark: the bow of a brass key
    for a in (90, 210, 330):
        x, y = cos(math.radians(a)) * 0.025, sin(math.radians(a)) * 0.025
        parts.append(dye(torus('mark', matte, 0.0185, 0.0065, (x, 0.098 + y, 0.3075 - 9 * x * x - 5 * (y - 0.003) ** 2 + 0.25 * y), (14, 0, 0), 7, 3), GOLD))

    def on_face(az, el, off=0.0):
        a, b = math.radians(az), math.radians(el)
        n = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
        return H + Vector((n.x * S.x, n.y * S.y, n.z * S.z)) + n * off, n
    for az, el, r in ((-23, 4, 0.0285), (24, 5, 0.0260), (-58, 22, 0.0125), (59, 24, 0.0120), (-40, 42, 0.0090), (42, 43, 0.0090)):
        p, n = on_face(az, el, -r * 0.30)
        big = r > 0.02
        eye = lathe('eye', glow, [(r, 0), (r * 0.72, r * 0.70), (0, r)] if big else [(r, 0), (0, r * 0.8)], 12 if big else 6)
        eye.data.transform(Matrix.Translation(p) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
        parts.append(dye(eye, '#ffffff'))
        if big:                                       # looking up at you
            look = (n + Vector((-0.45 * n.x, 0, 0.10))).normalized()
            parts.append(disc('pupil', matte, p + look * r * 0.93, look, r * 0.46, r * 0.22, '#150a0c', 8))
    smile = [on_face(az, el, 0.0015)[0] for az, el in ((-30, -28), (-15, -38), (0, -41), (15, -38), (30, -28))]
    parts.append(rope('smile', matte, smile, lambda t: 0.0042 * (0.5 + sin(math.pi * t)), '#1d0d10', 4))
    for s in (-1, 1):                                 # two harmless little teeth
        p, n = on_face(s * 9, -43, 0.002)
        parts.append(dye(cone('tooth', matte, 0.0055, 0.0008, 0.017, p + Vector((0, 0, -0.007)), (180, 0, 0), 4), '#fff6dc'))
    # the pillbox, worn a little to one side
    cap = [spin('pillbox', matte, [(0.046, -0.008, '#8d1a20'), (0.048, 0.0, GOLD), (0.050, 0.008, GOLD), (0.048, 0.010, RED), (0.048, 0.036, RED), (0.051, 0.038, GOLD), (0.050, 0.046, GOLD), (0.046, 0.048, RED), (0.0, 0.051, RED)], 14), disc('button', matte, (0, 0, 0.050), (0, 0, 1), 0.011, 0.011, GOLD, 6)]
    parts += carry(cap, at(0.012, -0.108, 0.279), turn('Y', 13), turn('X', 7))
    # legs over the hair, a gold cuff at every knee
    for s in (-1, 1):
        for az, el, rise, hip in ((27, 24, 0.060, -0.068), (63, 13, 0.074, -0.042), (104, 8, 0.076, -0.016), (145, 6, 0.070, 0.006)):
            foot, _ = surf(s * az, el, 0.004)
            shin, d1 = surf(s * az, el + 17, 0.030)
            knee, d2 = surf(s * (az + 4), el + 36, rise)
            root = Vector((s * 0.048, hip, 0.200))
            path = curve([root, root.lerp(knee, 0.55) + Vector((0, 0, 0.022)), knee, shin, foot], 2)
            parts.append(sweep('leg', matte, path, lambda t: 0.0155 - 0.0100 * t ** 1.5, lambda t: 0.0155 - 0.0100 * t ** 1.5, (d2.cross(Vector((0, 0, 1)))), lambda t, a, p: mix(hide(p, 0.1), fawn, 0.8 * ease(0.62, 1.0, t)), 5))
            cuff = [path[4] + (path[4] - path[3]).normalized() * -0.008, path[4], path[4] + (path[5] - path[4]).normalized() * 0.010]
            parts.append(rope('cuff', matte, cuff, 0.0185, GOLD, 5))
    return parts


HATS = {f.__name__: f for f in (tophat, bellhop, nightcap, lampshade, chef, fez, boater, keycrown, candles, rosette, teacup, spider)}


# ================================================================ building
def triangles(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def build():
    global TREE
    start(31)
    head, tall = fetch_head()
    TREE = BVHTree.FromPolygons([v.co.copy() for v in head.data.vertices], [list(p.vertices) for p in head.data.polygons])
    print('HATS hair reaches (height above the band: front, sides, back):', '; '.join(
        f'{z / 100:.2f}: ' + ' '.join(f'{max([math.hypot(v.co.x, v.co.y) for v in head.data.vertices if abs(v.co.z - z / 100) < 0.012 and test(math.degrees(abs(math.atan2(v.co.x, -v.co.y))))] or [0]):.3f}' for test in (lambda a: a < 50, lambda a: 50 <= a < 120, lambda a: a >= 120))
        for z in (-4, -2, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18)))
    materials()
    place_ = seat(tall)
    print('HATS seat (band to head node):', [[round(v, 5) for v in row] for row in place_[:3]])
    head.data.transform(place_)
    head.data.materials.append(glow)                  # bake_ao does not repaint glowing things, but they do cast shade
    made = []
    for name, make in HATS.items():
        random.seed(4)
        noise.seed_set(31)
        parts = carry(make(), place_)
        for p in parts:
            p.data.update()
        bright = [p for p in parts if p.data.materials[0] is glow]
        bake_ao([p for p in parts if p not in bright] + [head], rays=28, reach=0.26, floor=0.34, power=1.05)
        made.append((name, parts))
    bpy.data.objects.remove(head)
    for name, parts in made:
        for p in parts:
            paint(p)
        # glow last, so that every hat lists its plain material first
        parts.sort(key=lambda o: o.data.materials[0].name.startswith('glow'))
        pivot(name, (0, 0, 0), parts)
        mesh = bpy.data.objects[f'{name}_mesh']
        mesh.data.name = f'{name}_mesh'
        slots, keep = [m.name for m in mesh.data.materials], []
        bm = bmesh.new()                              # one slot per material
        bm.from_mesh(mesh.data)
        for m in slots:
            if m not in keep:
                keep.append(m)
        for f in bm.faces:
            f.material_index = keep.index(slots[f.material_index])
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
        mesh.data.materials.clear()                   # this sets every face to the first slot, so the faces come after it
        for m in keep:
            mesh.data.materials.append(bpy.data.materials[m])
        bm.to_mesh(mesh.data)
        bm.free()
    finish('hats', None)
    report()


def read_glb(path):
    data = open(path, 'rb').read()
    size = struct.unpack('<I', data[12:16])[0]
    return len(data), json.loads(data[20:20 + size])


def report():
    """What is in the file itself."""
    size, doc = read_glb(GLB)
    print(f'HATS file {size} bytes', 'ok' if size < 450_000 else 'TOO LARGE', '| materials:', ', '.join(m['name'] for m in doc['materials']))
    names = [doc['nodes'][i]['name'] for i in doc['scenes'][0]['nodes']]
    print('HATS top-level nodes:', 'ok' if sorted(names) == sorted(HATS) else 'WRONG', ', '.join(names))
    for i in doc['scenes'][0]['nodes']:
        node = doc['nodes'][i]
        prims, lo, hi, tris, verts = [], [9] * 3, [-9] * 3, 0, 0
        for c in node['children']:
            for p in doc['meshes'][doc['nodes'][c]['mesh']]['primitives']:
                a = doc['accessors'][p['attributes']['POSITION']]
                lo, hi = [min(x, y) for x, y in zip(lo, a['min'])], [max(x, y) for x, y in zip(hi, a['max'])]
                tris += doc['accessors'][p['indices']]['count'] // 3
                verts += a['count']
                prims.append(doc['materials'][p['material']]['name'])
                assert 'COLOR_0' in p['attributes'] and 'NORMAL' in p['attributes']
        good = 400 <= tris <= 1800 and len(prims) <= 2 and 'translation' not in node and 'rotation' not in node
        print(f'HATS {"ok  " if good else "FAIL"} {node["name"]:10} {tris:5} triangles {verts:5} vertices  {" + ".join(prims):24} width {hi[0] - lo[0]:.2f} depth {hi[2] - lo[2]:.2f}  from {1.346 + lo[1]:.2f} to {1.346 + hi[1]:.2f} m above the floor')


# ================================================================ pictures
def picture_materials():
    """Materials that show the vertex colours."""
    out = {}
    for name, colour, rough, metal, emit in (('matte', '#ffffff', 0.8, 0, None), ('leather', '#ffffff', 0.42, 0, None), ('brass', '#d9a441', 0.32, 0.6, None), ('glow-lantern', '#ffc766', 0.4, 0, '#ffb347'), ('accent', '#b98a58', 0.85, 0, None)):
        mat = bpy.data.materials.new('shown ' + name)
        mat.use_nodes, mat.use_backface_culling = True, True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader, mixer, col = nodes['Principled BSDF'], nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mixer.data_type, mixer.blend_type = 'RGBA', 'MULTIPLY'
        mixer.inputs['Factor'].default_value, mixer.inputs[6].default_value, col.layer_name = 1, (*srgb(colour), 1), 'Col'
        links.new(col.outputs['Color'], mixer.inputs[7])
        links.new(mixer.outputs[2], shader.inputs['Base Color'])
        shader.inputs['Roughness'].default_value, shader.inputs['Metallic'].default_value = rough, metal
        if emit:
            shader.inputs['Emission Color'].default_value, shader.inputs['Emission Strength'].default_value = (*srgb(emit), 1), 2.4
        out[name] = mat
    return out


def bring_hats(shown):
    """The hats as they are in the finished file: {name: node}."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == 'MESH':
            o.data.color_attributes[0].name = 'Col'
            for i, m in enumerate(o.data.materials):
                o.data.materials[i] = shown[m.name.split('.')[0]]
    return {o.name.split('.')[0]: o for o in new if o.parent is None}


def pixels_of(scene, size, name='_hat_tile.png'):
    path = os.path.join(PICTURES, name)
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path, check_existing=False)
    px = np.empty(size[0] * size[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    os.remove(path)
    return px.reshape(size[1], size[0], 4)


def save(name, sheet):
    out = bpy.data.images.new(name, sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.astype(np.float32).ravel())
    out.filepath_raw, out.file_format = os.path.join(PICTURES, name + '.png'), 'PNG'
    out.save()
    print('PICTURE', out.filepath_raw)


def aim(camera, middle, turn_, tilt, away):
    a, b = math.radians(turn_), math.radians(tilt)
    way = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
    camera.location = Vector(middle) + way * away
    camera.rotation_euler = (-way).to_track_quat('-Z', 'Y').to_euler()


def lamp(loc, colour, energy, size=0.2):
    data = bpy.data.lights.new('lamp', 'POINT')
    data.color, data.energy, data.shadow_soft_size = srgb(colour), energy, size
    obj = bpy.data.objects.new('lamp', data)
    obj.location = loc
    bpy.context.scene.collection.objects.link(obj)
    return obj


def sheet(only=None):
    bpy.ops.wm.open_mainfile(filepath=SCENE)
    scene, objs = bpy.context.scene, bpy.data.objects
    for o in [o for o in objs if o.type in ('LIGHT', 'CAMERA')]:
        objs.remove(o)
    shown = picture_materials()
    for o in objs:
        if o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                o.data.materials[i] = shown[m.name.split('.')[0]]
    hats = bring_hats(shown)
    for node in hats.values():
        node.parent = objs['head']
    marks = {m.name: m.frame for m in scene.timeline_markers}
    camera = objs.new('camera', bpy.data.cameras.new('camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background'].inputs[0]
    sky.default_value = (0.055, 0.045, 0.048, 1)
    scene.world = world
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 8
    scene.view_settings.view_transform = 'AgX'
    lamp((0.9, -2.6, 2.2), '#ffbe82', 150)
    lamp((-1.4, -1.6, 3.4), '#ffd2a0', 130, 0.3)
    lamp((-1.6, 1.9, 2.3), '#7f9cff', 130, 0.3)

    def wear(name):
        objs['cap_mesh'].hide_render = objs['cap_mesh'].hide_viewport = name != 'cap'
        for k, node in hats.items():
            for o in node.children:
                o.hide_render = o.hide_viewport = k != name
    names = only or list(HATS)
    size, turns = ((380, 410), (0, 38, 160)) if only else ((300, 330), (0, 38))
    camera.data.lens = 85
    scene.frame_set(marks['idle'])
    tiles = []
    for name in names:
        wear(name)
        row = []
        for t in turns:
            aim(camera, (0.01, 0, 1.67), t, 5, 2.75 if only else 2.95)
            row.append(pixels_of(scene, size))
        tiles.append(np.concatenate(row, axis=1))
    if only:
        save('hats-look', np.concatenate(tiles[::-1], axis=0))         # 'cap' and 'none' are names too
        return
    rows = [np.concatenate(tiles[i:i + 3], axis=1) for i in range(0, len(tiles), 3)]
    # the nightcap through one dance
    wear('nightcap')
    camera.data.lens, strip = 62, []
    for i in range(8):
        scene.frame_set(marks['dance'] + round(96 * (i + 0.35) / 8))
        aim(camera, (0, -0.05, 1.12), 14, 5, 5.0)
        strip.append(pixels_of(scene, (225, 300)))
    rows.append(np.concatenate(strip, axis=1))
    save('hats-sheet', np.concatenate(rows[::-1], axis=0))
    party(scene, hats, camera, marks, wear)


def party(scene, hats, camera, marks, wear):
    """The scene to walk round in: the dancer in front, and behind it a copy of the explorer for every hat."""
    objs = bpy.data.objects
    scene.frame_set(marks['idle'])
    bpy.context.view_layer.update()
    still = [(o.data, o.matrix_world.copy()) for o in objs if o.type == 'MESH' and o.name in {n + '_mesh' for n in ('body', 'head', 'leftArm', 'rightArm', 'lantern', 'leftLeg', 'rightLeg')}]
    group = bpy.data.collections.new('every hat')
    scene.collection.children.link(group)
    head = objs['head'].matrix_world.copy()
    for k, name in enumerate(HATS):
        spot = Matrix.Translation(((k % 6 - 2.75 + 0.5 * (k // 6)) * 1.15, 1.6 + 1.5 * (k // 6), 0))
        for data, m in still + [(objs[name + '_mesh'].data, head)]:
            o = objs.new(f'{name} (copy)', data)
            o.matrix_world = spot @ m
            group.objects.link(o)
        lamp(spot @ Vector((0.3, -0.9, 2.3)), '#ffc890', 30)
    wear('nightcap')
    aim(camera, (0, 1.2, 1.1), 0, 9, 8.6)
    camera.data.lens = 40
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'hats.blend'), compress=True)


def icons():
    """One picture per hat for the shop, all from the same place, each as large as the frame allows."""
    start(3)
    os.makedirs(ICONS, exist_ok=True)
    shown = picture_materials()
    shown['brass'].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.45     # nothing here to mirror
    things = {k: v.children[0] for k, v in bring_hats(shown).items()}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, 'explorer.glb'))
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.name == 'cap_mesh':
            o.data.color_attributes[0].name = 'Col'
            o.data.materials[0] = shown['accent']
            cap = o.data
        o.animation_data_clear()
        o.hide_render = True
    things['cap'] = bpy.data.objects.new('cap picture', cap)
    bpy.context.scene.collection.objects.link(things['cap'])
    scene = bpy.context.scene
    view = turn('X', 15) @ turn('Z', -34)             # a little from above, a little from its left
    for name, o in things.items():
        o.parent = None
        o.matrix_world = Matrix()
        o.data.transform(view)
        pts = np.array([v.co for v in o.data.vertices])
        lo, hi = pts.min(0), pts.max(0)
        k = 1 / max(hi[0] - lo[0], hi[2] - lo[2])
        o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((lo + hi) / 2)))
        o.hide_render = True
    lamp((-1.5, -2.2, 1.9), '#ffc987', 300, 0.5)
    lamp((1.3, -2.4, -0.5), '#ffb878', 90, 0.5)
    lamp((1.9, 1.0, 0.9), '#8fb0ff', 170, 0.3)
    lamp((-1.6, 1.4, -0.4), '#8fb0ff', 70, 0.3)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.23, 0.175, 0.14, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 1.06
    camera.location, camera.rotation_euler = (0, -4, 0), (math.pi / 2, 0, 0)
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces = 'CPU', 40, True, 3
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 192
    scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    tiles = []
    for name in ['cap', *HATS]:
        o = things[name]
        o.hide_render = False
        path = os.path.join(ICONS, name + '.webp')
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = 'WEBP', 'RGBA'
        scene.render.filepath = path
        bpy.ops.render.render(write_still=False)
        for quality in (94, 88, 80, 70, 60):
            scene.render.image_settings.quality = quality
            bpy.data.images['Render Result'].save_render(path)
            if os.path.getsize(path) < 11_500:
                break
        o.hide_render = True
        image = bpy.data.images.load(path, check_existing=False)
        px = np.empty(192 * 192 * 4, dtype=np.float32)
        image.pixels.foreach_get(px)
        px = px.reshape(192, 192, 4)
        clear, edge = float((px[..., 3] < 0.02).mean()), float(max(px[0, :, 3].max(), px[-1, :, 3].max(), px[:, 0, 3].max(), px[:, -1, 3].max()))
        print(f'ICON {name}: {tuple(image.size)}, {os.path.getsize(path)} bytes, quality {quality}, {clear:.0%} clear, edge {edge:.2f}')
        back = np.ones((192, 192, 4), dtype=np.float32) * (0.10, 0.075, 0.065, 1)
        back[..., :3] = px[..., :3] * px[..., 3:] + back[..., :3] * (1 - px[..., 3:])
        tiles.append(back)
    tiles.append(np.ones((192, 192, 4), dtype=np.float32) * (0.10, 0.075, 0.065, 1))
    save('hats-icons', np.concatenate([np.concatenate(tiles[7:], axis=1), np.concatenate(tiles[:7], axis=1)], axis=0))


if __name__ == '__main__':
    if 'sheet' in words:
        chosen = [w for w in words[words.index('sheet') + 1].split(',')] if len(words) > words.index('sheet') + 1 else None
        sheet(chosen)
    elif 'icons' in words:
        icons()
    else:
        build()
