"""Clatter: a runaway luggage truck of the hotel.

An iron station trolley on four flanged wheels, with a high back and far too much on it: trunks, a wardrobe trunk, a
suitcase, hat boxes and a birdcage, held by belts. The lids clap by themselves, a drawer shoots in and out, one wheel
wobbles and the porter's handbell on the back rings itself. Nobody pushes it. No face, no mouth, no eyes.

    blender --background --factory-startup --threads 2 --python blender/clatter.py -- [views] [moves]

Origin: on the rails (z = 0 is the top of the rail), in the middle of the truck, which runs towards -y (the game's +z).
The rails lie 1.0 m apart, middle to middle; the flanges run inside them and reach 2.5 cm below their top.
The studio for the pictures and the last steps (Set, store) are in truck_tools.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from truck_tools import *

NAME = 'clatter'
RADIUS, GAUGE = 0.19, 0.50
AXLES = {'wheel_1': (-1, -0.62), 'wheel_2': (1, -0.62), 'wheel_3': (-1, 0.62), 'wheel_4': (1, 0.62)}
WOBBLY = 'wheel_2'
DECK = 0.50
TURNS = 10          # turns of a wheel in the two seconds of `fly`: right for 6 m/s
STACK, TOP = Vector((0, -0.62, 1.03)), Vector((0.02, -0.30, 1.55))
HINGE_1, HINGE_2 = Vector((-0.375, -0.22, 1.455)), Vector((0.215, 0.37, 2.435))
TRAY, BELL = Vector((0.12, 0.50, 1.46)), Vector((-0.52, 0.88, 2.41))
CLOTHES = Vector((-0.02, -0.22, 1.36))

TONE = {k: srgb(v) for k, v in dict(iron='#4b4a4c', rust='#8a4a2c', steel='#d8d2c6', green='#3f5f49', oxblood='#7d3029', tan='#a8743f', navy='#33476a', black='#2b2624', cream='#ddcda4', rose='#a8505a', wood='#a3713e', pale='#caa06a',
                                    brass='#d8a444', old='#7a5522', leather='#5e371f', belt='#3a2216', lining='#d9c7a8', stripe='#8b4a4a', paper='#e9dfc4', ink='#1d1712', linen='#efe8d8', shade='#a89a86').items()}


# ================================================================ small tools
def worn(tone, edge=0.35, dirt=0.4, scale=5.0, seed=0.0):
    """A colour that has been thrown into luggage vans for forty years."""
    c = TONE[tone] if isinstance(tone, str) else tone

    def shade(p, n):
        k = noise.fractal(p * scale + Vector((seed, 0, seed)), 1, 2, 3)
        q = mix(c, dim(c, 0.45), dirt * clamp(0.5 + k * 1.3))
        scuff = clamp((noise.noise(p * 23 + Vector((0, seed, 0))) - 0.30) * 2.4)
        return mix(q, mix(c, TONE['pale'], 0.6), edge * scuff)
    return shade


def slabbed(name, mat, size, at=(0, 0, 0), tone='wood', cuts=0, rot=(0, 0, 0), **how):
    """A box, its sides divided so that shadows and dirt have something to lie on."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    o = place(add(name, bm, mat, False), at, rot)
    split = bmesh.new()
    split.from_mesh(o.data)
    bmesh.ops.split_edges(split, edges=[e for e in split.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6])
    split.to_mesh(o.data)
    split.free()
    o.data.update()
    return paint(o, worn(tone, seed=at[0] * 7 + at[2] * 3, **how))


def crate(mat, w, d, h, t, tone, lining, cuts=3, closed=False):
    """A case standing on z = 0, open above: outside in its own colour, inside papered."""
    if closed:
        return [slabbed('case', mat, (w, d, h), (0, 0, h / 2), tone, cuts)]
    out = [slabbed('case', mat, (w, t, h), (0, s * (d - t) / 2, h / 2), tone, cuts) for s in (-1, 1)] + [slabbed('case', mat, (t, d - 2 * t, h), (s * (w - t) / 2, 0, h / 2), tone, cuts) for s in (-1, 1)]
    out.append(slabbed('floor', mat, (w - 0.01, d - 0.01, t), (0, 0, t / 2), tone))
    e = t + 0.004
    for s in (-1, 1):  # the paper on the inside
        for along, across, turn in ((w, d, False), (d, w, True)):
            n = 7
            rows = [[(lerp(-along / 2 + t, along / 2 - t, i / n), s * (across / 2 - e), z) for i in range(n + 1)] for z in (t, h * 0.5, h - 0.004)]
            rows = [[(y, x, z) for x, y, z in row] for row in rows] if turn else rows
            face_ = (0, -s, 0) if not turn else (-s, 0, 0)
            out.append(sheet('paper', mat, rows, lambda i, j, p: dim(TONE['stripe'] if j % 2 else TONE[lining], (0.30, 0.7, 1.0)[i]), face_))
    return out


def trims(mat, w, d, h, wood='wood', slats=(0.0,), brass=True, top=True):
    """Leather along the edges, wooden slats round the case, caps on its corners, nails."""
    out, e = [], 0.030
    for x in (-1, 1):
        for y in (-1, 1):
            out.append(slabbed('edge', mat, (e, e, h), (x * (w / 2 - e / 2 + 0.006), y * (d / 2 - e / 2 + 0.006), h / 2), 'leather'))
        for z in (0, 1) if top else (0,):
            out.append(slabbed('edge', mat, (e, d, e), (x * (w / 2 - e / 2 + 0.006), 0, z * h + (0.5 - z) * e), 'leather'))
    for y in (-1, 1):
        for z in (0, 1):
            out.append(slabbed('edge', mat, (w, e, e), (0, y * (d / 2 - e / 2 + 0.006), z * h + (0.5 - z) * e), 'leather'))
    for z in slats:
        out.append(slabbed('slat', mat, (w + 0.034, d + 0.034, 0.055), (0, 0, h * 0.5 + z * h), wood, 1))
    c = 0.070
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (0, 1):
                out.append(slabbed('cap', mat, (c, c, c), (x * (w / 2 - c / 2 + 0.013), y * (d / 2 - c / 2 + 0.013), z * h + (0.5 - z) * c + (z - 0.5) * 0.020), 'brass' if brass else 'iron', edge=0.6))
    return out


def handle(mat, at, along, out, long=0.20, tone='leather'):
    at, along, out = Vector(at), Vector(along).normalized(), Vector(out).normalized()
    pts = [at - along * long / 2, at - along * long * 0.42 + out * 0.040, at + out * 0.058 - Vector((0, 0, 0.012)), at + along * long * 0.42 + out * 0.040, at + along * long / 2]
    parts = [paint(tube('handle', mat, curve(pts, 3), lambda t: 0.010 + 0.006 * sin(math.pi * t), 5), worn(tone))]
    for s in (-1, 1):
        parts.append(paint(ball('ring', mat, at + along * s * long / 2 + out * 0.006, 0.020, 1), worn('brass')))
    return parts


def plate(mat, at, out, size, tone='brass', up=(0, 0, 1), thick=0.010):
    """A small flat thing lying on a side of a case: lock, label, buckle."""
    out, up = Vector(out).normalized(), Vector(up)
    side = up.cross(out).normalized()
    up = out.cross(side)
    o = slabbed('plate', mat, (size[0], size[1], thick), (0, 0, 0), tone, edge=0.5)
    o.data.transform(Matrix.Translation(Vector(at) + out * thick * 0.35) @ Matrix((side, up, out)).transposed().to_4x4())
    o.data.update()
    return o


def label(mat, at, out, size, kind, turn=0):
    """A sticker of some other hotel."""
    out = Vector(out).normalized()
    up = Matrix.Rotation(math.radians(turn), 3, out) @ Vector((0, 0, 1) if abs(out.z) < 0.9 else (0, 1, 0))
    side = up.cross(out).normalized()
    up = out.cross(side)
    n = {'round': 14, 'diamond': 4, 'card': 4}[kind]
    a0 = {'round': 0, 'diamond': 0, 'card': math.pi / 4}[kind]
    parts = []
    for k, (r, tone) in enumerate(((1.0, 'paper'), (0.82, {'round': 'green', 'diamond': 'rose', 'card': 'navy'}[kind]), (0.56, 'paper'))):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(Vector(at) + (side * cos(a) * size * (1.35 if kind == 'card' else 1) + up * sin(a) * size) * r + out * (0.004 + 0.0022 * k)) for a in (a0 + i / n * TAU for i in range(n))])
        parts.append(paint(add('label', bm, mat, False), worn(tone, dirt=0.5)))
    # two lines of writing
    return parts + [plate(mat, Vector(at) + out * 0.0082 + up * size * h, out, (size * w, size * 0.10), 'ink', up, 0.002) for h, w in ((0.14, 0.60), (-0.12, 0.42))]


def by_face(o, tone):
    """Hard borders between colours: every face has corners of its own."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.split_edges(bm, edges=bm.edges[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    colours = {}
    for f in o.data.polygons:
        for v in f.vertices:
            colours[v] = tone(f.center)
    it = iter(range(len(o.data.vertices)))
    return paint(o, lambda p, n: dim(colours[next(it)], 0.88 + 0.25 * noise.noise(p * 9)))


def belt(mat, points, normal_from, wide=0.046, tone='belt', buckle=None, along=(0, 1, 0), closed=False):
    """A strap through points; it lies flat, its breadth along `along`."""
    along, c = Vector(along), Vector(normal_from)
    rows = []
    for p in points:
        p = Vector(p)
        out = (p - c)
        out = (out - along * out.dot(along)).normalized()
        rows.append([p - along * wide / 2, p - along * wide / 2 + out * 0.008, p + along * wide / 2 + out * 0.008, p + along * wide / 2])
    if closed:
        rows.append(rows[0])
    bm = bmesh.new()
    verts = [[bm.verts.new(q) for q in row] for row in rows]
    for a, b in zip(verts, verts[1:]):
        for j in range(3):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    bm.normal_update()
    if sum(f.normal.dot(f.calc_center_median() - c) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    out = [paint(add('belt', bm, mat, False), worn(tone, edge=0.5, scale=9))]
    if buckle:
        at, n = Vector(buckle[0]), Vector(buckle[1]).normalized()
        out += [plate(mat, at + n * 0.010, n, (wide * 1.7, wide * 1.35), 'brass', buckle[2]), plate(mat, at + n * 0.018, n, (wide * 1.05, wide * 0.75), 'belt', buckle[2], 0.006), plate(mat, at + n * 0.022, n, (0.008, wide * 1.2), 'brass', buckle[2], 0.006)]
    return out


def tail(mat, at, way, long, wide=0.042, sag=0.12, tone='belt', side=(1, 0, 0)):
    """The loose end of a strap, with holes in it, flying behind."""
    at, way, side = Vector(at), Vector(way).normalized(), Vector(side)
    rows = [[at + way * long * t + Vector((0, 0, -sag * t * t + 0.035 * sin(t * 7))) + side * (u * wide * 0.5 * (1 if t < 0.93 else 0.3)) for u in (-1, 1)] for t in (i / 6 for i in range(7))]
    up = [[p + Vector((0, 0, 0.005)) for p in row] for row in rows]
    return [sheet('tail', mat, up, lambda i, j, p: dim(TONE[tone], 1.2 if i % 2 else 0.9), (0, 0, 1)), sheet('tail', mat, rows, lambda i, j, p: dim(TONE[tone], 0.7), (0, 0, -1))]


def bar(mat, points, r, tone='iron', sides=6, smooth_=0):
    return paint(tube('bar', mat, curve(points, smooth_) if smooth_ else points, r, sides), worn(tone, edge=0.25, scale=7))


# ================================================================ the truck
def wheel_(iron, side):
    """Its axle along x, its flange towards the middle of the track, five spokes."""
    s = -side  # towards the middle
    r = RADIUS
    section = [(r * 0.80, 0.036), (r, 0.036), (r, -0.026), (r + 0.025, -0.034), (r + 0.025, -0.048), (r * 0.80, -0.044)]
    bm, n = bmesh.new(), 22
    rings = [[bm.verts.new((-s * x, cos(a) * q, sin(a) * q)) for q, x in section] for a in (k / n * TAU for k in range(n))]
    for k in range(n):
        a, b = rings[k], rings[(k + 1) % n]
        for i in range(len(section)):
            j = (i + 1) % len(section)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rim_ = paint(sharpen(add('rim', bm, iron), 30), lambda p, q: mix(mix(TONE['iron'], TONE['rust'], 0.5 + 0.8 * noise.noise(p * 14)), TONE['steel'], 0.85 * bell(math.hypot(p.y, p.z) - r, 0.006)))
    parts = [rim_, paint(sharpen(lathe('hub', iron, [(0, 0.085), (0.034, 0.085), (0.044, 0.060), (0.060, 0.040), (0.060, -0.044), (0, -0.05)], 9, rot=(0, 90 * side, 0)), 35), worn('oxblood', edge=0.2))]
    for k in range(5):
        a = k / 5 * TAU + 0.3
        path = [(0.0, cos(a + b) * q, sin(a + b) * q) for q, b in ((0.045, 0.0), (r * 0.5, 0.16), (r * 0.86, 0.06))]
        parts.append(limb('spoke', iron, path, lambda t, q: (0.018, 0.026), lambda t, q, p: mix(TONE['oxblood'], TONE['black'], 0.3 + 0.5 * noise.noise(p * 20)), 4))
    return parts


def truck(iron, mat):
    """Deck, springs and the high back."""
    parts, things = [], []
    for s in (-1, 1):
        parts.append(slabbed('beam', iron, (0.055, 2.04, 0.085), (s * 0.545, 0, DECK - 0.045), 'iron', 2))
        parts.append(slabbed('sill', iron, (0.05, 1.70, 0.05), (s * 0.36, 0, DECK - 0.115), 'iron', 1))
    for y in (-1.0, -0.62, 0.62, 1.0):
        parts.append(slabbed('beam', iron, (1.14, 0.055, 0.075), (0, y, DECK - 0.05), 'iron', 1))
    for k in range(9):  # planks across, one is missing
        if k != 6:
            things.append(slabbed('plank', mat, (1.02, 0.195, 0.030), (rnd.uniform(-0.008, 0.008), -0.88 + k * 0.22, DECK + 0.004), 'wood', 1, (0, 0, rnd.uniform(-1, 1)), dirt=0.8))
    for name, (s, y) in AXLES.items():  # springs of flat leaves over the axle boxes
        x = s * 0.36
        for k, half in enumerate((0.24, 0.17, 0.10)):
            z = 0.345 - 0.017 * k
            parts.append(bar(iron, [(x, y - half, z + 0.060 * (half / 0.24) ** 2), (x, y - half * 0.5, z + 0.015 * (half / 0.24) ** 2), (x, y, z), (x, y + half * 0.5, z + 0.015 * (half / 0.24) ** 2), (x, y + half, z + 0.060 * (half / 0.24) ** 2)], 0.011, 'steel' if k == 0 else 'iron', 4))
        parts.append(slabbed('box', iron, (0.085, 0.13, 0.13), (x, y, 0.235), 'rust', 1))
    for y in (-0.62, 0.62):
        parts.append(bar(iron, [(-0.47, y, RADIUS), (0.47, y, RADIUS)], 0.022, 'steel'))
    # bumper and drawbar in front, thrown up
    parts.append(bar(iron, [(-0.50, -1.00, DECK - 0.05), (-0.47, -1.10, DECK - 0.03), (0, -1.15, DECK - 0.02), (0.47, -1.10, DECK - 0.03), (0.50, -1.00, DECK - 0.05)], 0.022, 'iron', 6, 3))
    parts.append(bar(iron, [(-0.30, -1.05, 0.40), (-0.24, -1.16, 0.62), (-0.23, -1.13, 0.90), (-0.12, -1.12, 0.98), (0.02, -1.13, 0.96), (0.05, -1.14, 0.84), (-0.10, -1.16, 0.60), (-0.16, -1.05, 0.40)], 0.017, 'steel', 6, 3))
    # the high back: a hoop, three rails, a scroll; it leans a little backwards and is bent on one side
    y0, y1 = 0.99, 1.07
    parts.append(bar(iron, [(-0.52, y0, DECK - 0.06), (-0.53, y0 + 0.02, 1.2), (-0.52, y1, 1.95), (-0.40, y1 + 0.01, 2.26), (-0.02, y1 + 0.02, 2.38), (0.36, y1 + 0.01, 2.27), (0.49, y1, 1.95), (0.53, y0 + 0.02, 1.2), (0.52, y0, DECK - 0.06)], 0.026, 'iron', 8, 4))
    for z, w in ((0.92, 0.525), (1.45, 0.525), (1.95, 0.51)):
        parts.append(bar(iron, [(-w, lerp(y0, y1, (z - 0.5) / 1.5), z), (0, lerp(y0, y1, (z - 0.5) / 1.5) + 0.01, z - 0.02), (w, lerp(y0, y1, (z - 0.5) / 1.5), z)], 0.017, 'iron', 6))
    for x in (-0.30, -0.10, 0.10, 0.30):
        parts.append(bar(iron, [(x, y0, DECK - 0.03), (x, y0 + 0.03, 1.3), (x * 1.02, y1 + 0.01, 2.30 - 0.6 * x * x)], 0.011, 'iron', 5))
    for s in (-1, 1):
        parts.append(bar(iron, [(s * 0.02 + s * 0.14 * (1 - t) * cos(t * 7), y1 + 0.02, 2.45 + 0.055 * (1 - t) * sin(t * 7) + 0.02 * t) for t in (i / 12 for i in range(13))], 0.012, 'steel', 5))
        parts.append(bar(iron, [(s * 0.52, y0 + 0.02, 1.02), (s * 0.55, 0.62, DECK)], 0.014, 'iron', 5))  # stays
    things.append(plate(mat, (0, y1 - 0.02, 2.13), (0, -1, 0), (0.52, 0.15), 'oxblood', thick=0.012))
    things.append(plate(mat, (0, y1 - 0.03, 2.13), (0, -1, 0), (0.44, 0.018), 'brass', thick=0.008))
    # the arm the bell hangs from, beside the load, where you see it from the front
    parts.append(bar(iron, [(-0.45, y1, 2.16), (-0.50, 1.02, 2.42), (-0.52, 0.94, 2.49), (-0.52, 0.88, 2.47), (-0.52, 0.88, 2.42)], 0.013, 'steel', 6, 3))
    return parts, things


# ================================================================ the load
def lower_load(mat):
    """Two heavy trunks that hardly move: they belong to the truck."""
    a = crate(mat, 1.00, 0.86, 0.50, 0.02, 'green', 'lining', 4, True) + trims(mat, 1.00, 0.86, 0.50, 'wood', (-0.16, 0.22))
    a += [plate(mat, (0.10, -0.430, 0.425), (0, -1, 0), (0.12, 0.13)), plate(mat, (0.10, -0.440, 0.40), (0, -1, 0), (0.025, 0.05), 'ink')]
    a += handle(mat, (0.500, 0, 0.30), (0, 1, 0), (1, 0, 0)) + handle(mat, (-0.500, 0, 0.30), (0, 1, 0), (-1, 0, 0))
    a += label(mat, (-0.30, -0.431, 0.28), (0, -1, 0), 0.080, 'card', -9) + label(mat, (0.501, -0.20, 0.36), (1, 0, 0), 0.062, 'diamond', 14)
    for x, z in ((-0.13, 0.34), (0.27, 0.12)):
        a += belt(mat, [(x, -0.448, 0.0), (x, -0.450, 0.25), (x, -0.448, 0.512), (x, 0.0, 0.530), (x, 0.448, 0.512), (x, 0.448, 0.0)], (x, 0, 0.25), along=(1, 0, 0), buckle=((x, -0.452, z), (0, -1, 0), (0, 0, 1)))
    move(a, Matrix.Translation((-0.015, -0.50, DECK + 0.020)) @ Matrix.Rotation(math.radians(2.5), 4, 'Z'))
    b = crate(mat, 0.92, 0.78, 0.44, 0.02, 'oxblood', 'lining', 3, True) + trims(mat, 0.92, 0.78, 0.44, 'pale', (0.0,), False)
    b += handle(mat, (0.460, 0, 0.30), (0, 1, 0), (1, 0, 0)) + handle(mat, (-0.460, 0, 0.30), (0, 1, 0), (-1, 0, 0)) + label(mat, (0.461, 0.2, 0.13), (1, 0, 0), 0.07, 'round', 10)
    move(b, Matrix.Translation((0.02, 0.44, DECK + 0.020)) @ Matrix.Rotation(math.radians(-3), 4, 'Z'))
    return a + b


def barrel(mat, w, d, rise, tone, lining, t=0.018, n=9, m=6):
    """A domed lid. Its hinge runs along y through the origin, it covers x from 0 to w; papered inside."""
    def arc(k, off):
        a = math.pi * k / n
        return w / 2 - (w / 2 - off) * cos(a), 0.05 + (rise - off) * sin(a) ** 0.85
    rows, inner = [], []
    for j in range(m + 1):
        y = lerp(-d / 2, d / 2, j / m)
        rows.append([(0, y, 0)] + [(*(q := arc(k, 0.0))[:1], y, q[1]) for k in range(n + 1)] + [(w, y, 0)])
        e = clamp(y, -d / 2 + t, d / 2 - t)
        inner.append([(t, e, 0)] + [(*(q := arc(k, t))[:1], e, q[1]) for k in range(n + 1)] + [(w - t, e, 0)])
    look = worn(tone)
    out = [sheet('lid', mat, rows, lambda i, j, p: look(p, None), (0, 0, 1)), sheet('lining', mat, inner, lambda i, j, p: dim(TONE['stripe'] if i % 2 else TONE[lining], 0.55 + 0.35 * abs(j / (n + 2) - 0.5)), (0, 0, -1))]
    for s, row, ins in ((-1, rows[0], inner[0]), (1, rows[-1], inner[-1])):  # its two ends, and the rim between outside and inside
        mid = (w / 2, s * d / 2, 0.02)
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new(p) for p in row])
        f.normal_update()
        if f.normal.y * s < 0:
            f.normal_flip()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        out.append(paint(add('end', bm, mat, False), look))
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((p[0], s * (d / 2 - t), p[2])) for p in ins])
        f.normal_update()
        if f.normal.y * s > 0:
            f.normal_flip()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        out.append(paint(add('end', bm, mat, False), lambda p, n_: dim(TONE[lining], 0.6)))
    for x in (0, w):
        out.append(slabbed('rim', mat, (0.030, d + 0.012, 0.045), (x + (0.010 if x == 0 else -0.010), 0, 0.020), 'leather'))
    for s in (-1, 1):
        out.append(slabbed('rim', mat, (w, 0.026, 0.045), (w / 2, s * (d / 2 - 0.007), 0.020), 'leather'))
    for y in (-d * 0.44, -d * 0.16, d * 0.16, d * 0.44):  # slats over the dome
        pts = [arc(k, -0.008) for k in range(n + 1)]
        out += belt(mat, [(x, y, z) for x, z in pts], (w / 2, y, 0), 0.050, 'wood')
    return out


def garments(cloth):
    """What people pack. Everything lies round the middle, so that one scale from small to large lets it fly apart."""
    out = []

    def piece(rows, tone, seed, way, far, turn, trim=None):
        """A flat piece of clothing (rows of (x, z)) with folds, thrown in the direction `way`."""
        way = Vector(way).normalized()
        place_ = Matrix.Translation(way * far) @ Matrix.Rotation(math.radians(turn), 4, way.cross((0.2, 0.3, 1)).normalized()) @ Matrix.Rotation(math.radians(turn * 1.7), 4, 'Z')
        pts = [[place_ @ Vector((x, 0.045 * sin(x * 21 + z * 9 + seed) + 0.10 * sin(z * 5 + seed * 2) + 0.06 * noise.noise(Vector((x * 5, z * 5, seed))), z)) for x, z in row] for row in rows]
        c = TONE[tone]
        out.append(sheet('cloth', cloth, pts, lambda i, j, p: dim(TONE[trim] if trim and (i % 2 if trim != 'ink' else i in (0, len(rows) - 1)) else c, 0.80 + 0.35 * noise.noise(p * 9) + 0.12 * (j % 2)), (0, -1, 0)))
    span = lambda half, n: [lerp(-half, half, i / n) for i in range(n + 1)]
    # a dress shirt: body, two long empty sleeves
    piece([[(x, z) for x in span(w, 6)] for z, w in ((0.30, 0.09), (0.27, 0.19), (0.12, 0.17), (-0.05, 0.16), (-0.22, 0.18), (-0.34, 0.19))], 'linen', 1.0, (-0.3, -0.8, 0.7), 0.42, 25)
    for s in (-1, 1):
        piece([[(s * lerp(0.16, 0.66, t) + 0.0, lerp(0.22, 0.02 + 0.16 * (s > 0), t) + u * lerp(0.075, 0.045, t)) for u in (-1, 0, 1)] for t in (i / 6 for i in range(7))], 'linen', 2.0 + s, (-0.3, -0.8, 0.7), 0.42, 25)
    # a petticoat, wide and light
    piece([[(x * (1 + 0.1 * sin(x * 30)), z) for x in span(w, 9)] for z, w in ((0.26, 0.10), (0.15, 0.17), (0.0, 0.25), (-0.16, 0.33), (-0.27, 0.38))], 'cream', 4.0, (0.8, -0.35, 0.65), 0.52, -40, 'rose')
    # long underwear, legs flying
    piece([[(x, z) for x in span(0.13, 4)] for z in (0.28, 0.18, 0.06)], 'rose', 5.0, (-0.75, 0.1, 0.8), 0.55, 60)
    for s in (-1, 1):
        piece([[(s * 0.07 + s * 0.10 * t + u * lerp(0.062, 0.038, t), lerp(0.07, -0.42, t)) for u in (-1, 0, 1)] for t in (i / 5 for i in range(6))], 'rose', 6.0 + s, (-0.75, 0.1, 0.8), 0.55, 60)
    # a striped waistcoat, a scarf, stockings, a tie, towels
    piece([[(x, z) for x in span(w, 4)] for z, w in ((0.17, 0.10), (0.05, 0.13), (-0.08, 0.12), (-0.17, 0.08))], 'navy', 7.5, (0.35, -0.9, 0.35), 0.46, -30, 'cream')
    piece([[(lerp(-0.55, 0.55, t), 0.10 * sin(t * 6) + u * 0.060) for u in (-1, 0, 1)] for t in (i / 10 for i in range(11))], 'oxblood', 8.0, (0.1, -0.3, 1.0), 0.60, 35, 'cream')
    for k, way in enumerate(((0.9, -0.5, 0.15), (-0.95, -0.4, 0.2))):
        piece([[(0.10 * t * t + u * lerp(0.045, 0.030, t), lerp(0.26, -0.26, t)) for u in (-1, 0, 1)] for t in (i / 6 for i in range(7))], 'black', 9.0 + k, way, 0.55, 80 - 150 * k, 'cream' if k else None)
    piece([[(x, z) for x in span(0.16, 4)] for z in (0.22, 0.07, -0.08, -0.22)], 'linen', 11.0, (0.55, 0.35, 0.8), 0.55, 70)
    piece([[(x, z) for x in span(0.13, 3)] for z in (0.13, 0.0, -0.13)], 'cream', 12.0, (-0.45, -0.85, -0.05), 0.48, -70)
    return out


def load(mat, cloth):
    """Everything above the two heavy trunks. Gives the parts of `stack`, `top`, both lids, the tray and the clothes."""
    # ---- an open trunk; its lid opens to the right-hand side
    W, D, H = 0.70, 0.84, 0.40
    box_ = crate(mat, W, D, H, 0.018, 'tan', 'lining', 3) + trims(mat, W, D, H, 'wood', (-0.08,), True)
    box_ += [plate(mat, (0.355, -0.05, 0.315), (1, 0, 0), (0.10, 0.11))]
    box_ += handle(mat, (0.0, -D / 2, 0.24), (1, 0, 0), (0, -1, 0)) + label(mat, (W / 2 + 0.001, 0.24, 0.30), (1, 0, 0), 0.050, 'round', 8) + belt(mat, [(-0.19, -D / 2 - 0.018, 0.01), (-0.19, -D / 2 - 0.018, 0.395)], (-0.19, 0, 0.2), along=(1, 0, 0)) + label(mat, (W / 2 + 0.001, 0.22, 0.10), (1, 0, 0), 0.055, 'card', -14)
    n = 7  # folded things lying in it, and a sleeve that hangs out
    rows = [[(lerp(-W / 2 + 0.03, W / 2 - 0.03, i / n), lerp(-D / 2 + 0.03, D / 2 - 0.03, j / n), 0.29 + 0.055 * noise.noise(Vector((i * 0.9, j * 0.9, 4)))) for i in range(n + 1)] for j in range(n + 1)]
    box_.append(sheet('folded', mat, rows, lambda i, j, p: dim(TONE[('linen', 'rose', 'cream', 'navy')[(i // 2 + 2 * (j // 3)) % 4]], 0.65 + 0.4 * noise.noise(p * 13)), (0, 0, 1)))
    for y, long, tone, seed in ((-0.24, 0.34, 'linen', 1.0), (0.14, 0.26, 'rose', 2.4)):
        pts = [(W / 2 - 0.08, y, H - 0.03), (W / 2 + 0.012, y + 0.01, H + 0.012), (W / 2 + 0.045, y + 0.03, H - 0.07), (W / 2 + 0.055, y + 0.07, H - long * 0.6), (W / 2 + 0.05, y + 0.12, H - long)]
        box_.append(limb('sleeve', mat, even(pts, 9), lambda t, a: (0.052 + 0.012 * sin(t * 15 + seed), 0.017), lambda t, a, p: dim(TONE[tone], 0.75 + 0.3 * abs(sin(t * 15 + a))), 6, ref=(0, 1, 0), caps=(True, True)))
    HERE_1 = Matrix.Translation((-0.025, -0.22, 1.055)) @ Matrix.Rotation(math.radians(-6), 4, 'Z')
    move(box_, HERE_1)
    lid_1 = barrel(mat, W, D, 0.17, 'tan', 'lining')
    move(lid_1, HERE_1 @ Matrix.Translation((-W / 2, 0, H)))
    # ---- behind it the wardrobe trunk, on end; one of its drawers will not stay in
    w, d, h = 0.74, 0.46, 0.98
    tall = [slabbed('case', mat, (w, 0.02, h), (0, s * (d / 2 - 0.01), h / 2), 'navy', 3) for s in (-1, 1)] + [slabbed('case', mat, (0.02, d - 0.04, h), (-w / 2 + 0.01, 0, h / 2), 'navy', 3), slabbed('case', mat, (w, d, 0.02), (0, 0, h - 0.01), 'navy', 2), slabbed('case', mat, (w, d, 0.02), (0, 0, 0.01), 'navy')]
    tall += trims(mat, w, d, h, 'pale', (), True)
    for k, z in enumerate((0.13, 0.33, 0.53, 0.75)):
        if k != 2:
            tall += [slabbed('drawer', mat, (0.02, d - 0.05, 0.185 if k < 3 else 0.23), (w / 2 - 0.022, 0, z), 'cream', 2), plate(mat, (w / 2 - 0.012, 0, z), (1, 0, 0), (0.09, 0.025))]
    tall += [slabbed('shelf', mat, (w - 0.05, d - 0.04, 0.012), (0, 0, z), 'wood', dirt=0.9) for z in (0.43, 0.632)] + [slabbed('dark', mat, (0.01, d - 0.05, 0.2), (-w / 2 + 0.03, 0, 0.53), 'ink')]
    tall += label(mat, (0.15, -d / 2 - 0.001, 0.66), (0, -1, 0), 0.08, 'diamond', 12)
    HERE_2 = Matrix.Translation((0.06, 0.53, 0.985)) @ Matrix.Rotation(math.radians(4), 4, 'Z')
    move(tall, HERE_2)
    tray = [slabbed('drawer', mat, (0.02, d - 0.05, 0.185), (w / 2 - 0.022, 0, 0), 'cream', 2), plate(mat, (w / 2 - 0.012, 0, 0), (1, 0, 0), (0.09, 0.025)), slabbed('bottom', mat, (w - 0.08, d - 0.07, 0.012), (-0.02, 0, -0.085), 'pale', 1), slabbed('end', mat, (0.014, d - 0.07, 0.15), (-w / 2 + 0.06, 0, -0.01), 'pale')]
    tray += [slabbed('side', mat, (w - 0.08, 0.014, 0.15), (-0.02, s * (d / 2 - 0.040), -0.01), 'pale', 1) for s in (-1, 1)] + [slabbed('wall', mat, (0.010, d - 0.08, 0.13), (0.10, 0, -0.02), 'pale')]
    rows = [[(lerp(-0.29, 0.08, i / 5), lerp(-0.17, 0.17, j / 4), 0.035 + 0.03 * noise.noise(Vector((i, j, 2)))) for i in range(6)] for j in range(5)]
    tray.append(sheet('gloves', mat, rows, lambda i, j, p: dim(TONE['linen' if j % 3 else 'shade'], 0.8 + 0.3 * noise.noise(p * 15)), (0, 0, 1)))
    for x, y, hgt, tone in ((0.17, -0.10, 0.15, 'green'), (0.24, -0.02, 0.12, 'brass'), (0.18, 0.09, 0.14, 'oxblood')):  # bottles
        tray.append(paint(lathe('bottle', mat, [(0.026, -0.08), (0.030, -0.07), (0.030, hgt * 0.35), (0.012, hgt * 0.55), (0.012, hgt * 0.75), (0.018, hgt * 0.77), (0, hgt * 0.86)], 7, (x, y, 0)), worn(tone, dirt=0.2)))
    move(tray, HERE_2 @ Matrix.Translation((0, 0, 0.53)))
    stack = box_ + tall
    stack += belt(mat, [(-0.40, -0.30, 1.05), (-0.405, -0.30, 1.40)], (0, -0.30, 1.2)) + tail(mat, (-0.405, -0.28, 1.36), (-0.35, 1, 0.1), 0.50, side=(0, 0.2, 1), sag=0.2)
    for z in (1.20, 1.78):  # belts round the wardrobe trunk
        q = [HERE_2 @ Vector((x * (w / 2 + 0.010), y * (d / 2 + 0.010), z - 0.985)) for x, y in ((-1, -1), (0, -1), (1, -1), (1, 1), (-1, 1))]
        stack += belt(mat, q, HERE_2 @ Vector((0, 0, z - 0.985)), along=(0, 0, 1), closed=True, buckle=(HERE_2 @ Vector((-0.24 if z < 1.5 else 0.21, -d / 2 - 0.012, z - 0.985)), (0, -1, 0), (1, 0, 0)))
    # ---- the top: a suitcase across the open trunk's back half, hat boxes, the cage
    top = crate(mat, 0.80, 0.50, 0.20, 0.02, 'black', 'lining', 3, True) + trims(mat, 0.80, 0.50, 0.20, 'wood', (), True)
    top += handle(mat, (0.05, -0.25, 0.10), (1, 0, 0), (0, -1, 0)) + label(mat, (-0.27, -0.251, 0.10), (0, -1, 0), 0.055, 'card', -10)
    move(top, Matrix.Translation((0.03, 0.42, 1.975)) @ Matrix.Rotation(math.radians(9), 4, 'Z') @ Matrix.Rotation(math.radians(-3), 4, 'X'))
    return stack, top, lid_1, tray, garments(cloth), HERE_1


def hatbox(mat, r, h, a, b, stripes=16):
    """Round, papered in stripes; open above. Its lid is made with the same measures."""
    look = lambda p: mix(TONE[a], TONE[b], 1.0 if int((math.atan2(p.y, p.x) / TAU + 1) * stripes * 2) % 2 else 0.0)
    n = stripes * 2
    case = lathe('hatbox', mat, [(r, 0.0), (r, h), (r - 0.012, h), (r - 0.012, h * 0.4), (0, h * 0.4)], n)
    by_face(case, lambda p: dim(look(p), 0.35 if math.hypot(p.x, p.y) < r * 0.955 else 1.0))
    cap = lathe('cap', mat, [(r - 0.004, 0.0), (r + 0.014, 0.0), (r + 0.016, 0.070), (r + 0.006, 0.082), (0, 0.090)], n)
    sharpen(cap, 35)
    paint(cap, lambda p, q: dim(TONE[b] if p.z < 0.078 else TONE[a], 0.85 + 0.3 * noise.noise(p * 9)))
    inside = paint(lathe('inside', mat, [(0, 0.074), (r - 0.008, 0.070), (r - 0.004, 0.0)], 16), lambda p, q: dim(TONE['lining'], 0.5))
    ribbon = belt(mat, [(-r - 0.017, 0, 0.0), (-r - 0.017, 0, 0.075), (0, 0, 0.094), (r + 0.017, 0, 0.075), (r + 0.017, 0, 0.0)], (0, 0, -0.1), 0.040, 'navy')
    for s in (-1, 1):
        ribbon += [paint(torus('bow', mat, 0.042, 0.011, (s * 0.046, 0, 0.112), (75, 0, s * 18), 9, 4, (1, 0.7, 1)), worn('navy'))]
    return [case], [cap, inside, *ribbon]


def birdcage(brass, mat, r, h):
    """A dome of wires on a dish; the door hangs open. Nobody at home."""
    parts = [paint(lathe('dish', brass, [(0, 0.0), (r * 0.9, 0.0), (r * 1.06, 0.018), (r * 1.06, 0.050), (r * 0.99, 0.052), (r * 0.98, 0.022), (0, 0.022)], 18), worn('brass'))]
    n = 16
    for k in range(n):
        a = k / n * TAU
        pts = [(r, 0.05), (r, h * 0.30), (r, h * 0.58), (r * 0.90, h * 0.76), (r * 0.60, h * 0.91), (r * 0.16, h)]
        parts.append(paint(tube('wire', brass, [(cos(a) * q, sin(a) * q, z) for q, z in (pts if k not in (11, 12) else pts[2:])], 0.0052, 3, cap=False), worn('brass', dirt=0.3)))
    for z, q in ((h * 0.30, r), (h * 0.58, r), (h * 0.80, r * 0.84)):
        parts.append(paint(torus('hoop', brass, q, 0.0062, (0, 0, z), sides=18, tube_sides=3), worn('brass', dirt=0.3)))
    parts.append(paint(lathe('knob', brass, [(0.030, h - 0.02), (0.036, h), (0.014, h + 0.025), (0, h + 0.03)], 8), worn('brass')))
    parts.append(paint(torus('ring', brass, 0.040, 0.008, (0, 0, h + 0.062), (90, 0, 30), 10, 4), worn('brass')))
    for s in (-1, 1):
        parts.append(paint(tube('cord', brass, [(0, s * 0.055, h * 0.40), (0, s * 0.012, h * 0.93)], 0.003, 3), worn('brass')))
    parts.append(paint(tube('perch', mat, [(0, -0.07, h * 0.40), (0, 0.07, h * 0.40)], 0.008, 5), worn('wood')))
    a = 11.5 / n * TAU  # the little door
    at, side = Vector((cos(a - 0.2) * r, sin(a - 0.2) * r, 0)), Vector((cos(a - 1.2), sin(a - 1.2), 0))
    for u in (0.0, 0.05, 0.10, 0.15):
        parts.append(paint(tube('door', brass, [at + side * u + Vector((0, 0, z)) for z in (0.06, h * 0.56)], 0.0045, 3), worn('brass')))
    for z in (0.06, h * 0.31, h * 0.56):
        parts.append(paint(tube('door', brass, [at + Vector((0, 0, z)), at + side * 0.15 + Vector((0, 0, z))], 0.0052, 3), worn('brass')))
    return parts


# ================================================================ the whole thing
def build():
    begin(41)
    global rnd
    rnd = random.Random(41)
    iron, mat = white('iron', 0.50, 0.35), white('luggage', 0.66)
    cloth = white('cloth', 0.92)
    cloth.use_backface_culling = False
    spark = material('glow-sparks', '#ffb050', 0.6, emit='#ff8a22')
    frame, things = truck(iron, mat)
    things += lower_load(mat)
    stack, top, lid_1, tray, clothes, _ = load(mat, cloth)
    big, big_lid = hatbox(mat, 0.225, 0.26, 'cream', 'rose')
    HAT = Matrix.Translation((HINGE_2.x, HINGE_2.y + 0.0, HINGE_2.z - 0.26)) @ Matrix.Rotation(math.radians(20), 4, 'Z')
    small, small_lid = hatbox(mat, 0.150, 0.17, 'green', 'brass', 11)
    # both hat boxes and the cage stand on the suitcase, which is too small for them; a folded rug lies on the deck
    rug = [paint(tube('rug', mat, [(-0.44, 0.60, 2.03), (-0.45, 0.42, 2.025), (-0.44, 0.22, 2.03)], 0.062, 9), lambda p, n: TONE['oxblood'] if abs(p.y - 0.42) < 0.11 else TONE['cream'])]
    ON = Matrix.Translation((0.0, 0.60, 2.17)) @ Matrix.Rotation(math.radians(-5), 4, 'Y')
    top += rug + move(big, HAT) + move(small, ON) + move(small_lid, ON @ Matrix.Translation((0, 0, 0.165)))
    cage = move(birdcage(mat, mat, 0.185, 0.46), Matrix.Translation((-0.215, 0.36, 2.175)) @ Matrix.Rotation(math.radians(-8), 4, 'Y') @ Matrix.Rotation(math.radians(6), 4, 'X') @ Matrix.Rotation(math.radians(50), 4, 'Z'))
    top += cage
    # a strap from the suitcase round the hat box, its end loose
    top += belt(mat, [HAT @ Vector((cos(a) * 0.236, sin(a) * 0.236, 0.12)) for a in (k / 14 * TAU for k in range(14))], HAT @ Vector((0, 0, 0.12)), along=(0, 0, 1), closed=True) + tail(mat, HAT @ Vector((-0.20, 0.12, 0.12)), (-0.5, 1, 0.35), 0.55, side=(0, 0.3, 1), sag=0.10)
    lid_2 = move(big_lid, HAT @ Matrix.Translation((0, 0, 0.255)))
    # the bell: a porter's handbell, hung up by its handle
    bell_ = [paint(sharpen(lathe('bell', mat, [(0, -0.115), (0.030, -0.118), (0.052, -0.135), (0.066, -0.175), (0.074, -0.230), (0.094, -0.275), (0.108, -0.292), (0.102, -0.298), (0.084, -0.270), (0.060, -0.200), (0.030, -0.140), (0, -0.135)], 16), 40), lambda p, n: mix(TONE['brass'], TONE['old'], 0.35 + 0.8 * noise.noise(p * 12)) if n.x * p.x + n.y * p.y > -0.02 else dim(TONE['old'], 0.35)),
             paint(lathe('grip', mat, [(0.010, 0.0), (0.020, -0.012), (0.016, -0.050), (0.021, -0.085), (0.013, -0.112), (0.018, -0.118)], 8), worn('black')), paint(torus('eye', mat, 0.018, 0.005, (0, 0, 0.012), (90, 0, 0), 8, 4), worn('brass')),
             bar(mat, [(0, 0, -0.13), (0.004, 0, -0.26)], 0.006, 'iron', 4), paint(ball('tongue', mat, (0.004, 0, -0.275), 0.022, 1), worn('iron'))]
    move(bell_, Matrix.Translation(BELL))
    # sparks: streaks from the four places where a wheel stands on its rail
    bm = bmesh.new()
    for s, y in AXLES.values():
        for _ in range(26):
            at = Vector((s * GAUGE + rnd.uniform(-0.02, 0.02), y + rnd.uniform(0.0, 0.05), 0.008))
            way = Vector((s * rnd.uniform(-0.25, 0.7), rnd.uniform(0.5, 1.4), rnd.uniform(0.03, 0.75))).normalized()
            far, long, thick = rnd.uniform(0.02, 0.42) , rnd.uniform(0.06, 0.24), rnd.uniform(0.003, 0.007)
            p, q = at + way * far, at + way * (far + long)
            q.z -= 0.35 * (far + long) ** 2
            q.z = max(q.z, 0.004)
            u = way.orthogonal().normalized() * thick
            v = way.cross(u).normalized() * thick
            a = [bm.verts.new(p + w) for w in (u, -u * 0.5 + v, -u * 0.5 - v)] + [bm.verts.new(q), bm.verts.new(p - way * long * 0.35)]
            for i in range(3):
                bm.faces.new((a[i], a[(i + 1) % 3], a[3]))
                bm.faces.new((a[(i + 1) % 3], a[i], a[4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sparks = [paint(add('sparks', bm, spark, False))]
    wheels = {name: wheel_(iron, s) for name, (s, y) in AXLES.items()}

    still = frame + things + stack + top + lid_1 + lid_2 + tray
    bake_ao(still, 18, 0.24, 0.24, 1.1)
    bake_ao(bell_, 12, 0.06, 0.45, 1.0)
    for parts in wheels.values():
        bake_ao(parts, 12, 0.08, 0.40, 1.0)
    for what, group in (('truck', frame), ('lower', things), ('stack', stack), ('top', top), ('lids', lid_1 + lid_2), ('tray', tray), ('bell', bell_), ('clothes', clothes), ('sparks', sparks), ('wheels', sum(wheels.values(), []))):
        print('COUNT', what, count(group))
    move(clothes, Matrix.Translation(CLOTHES))
    node('body', (0, 0, 0.40), frame + things)
    node('stack', STACK, stack, 'body')
    node('lid_1', HINGE_1, lid_1, 'stack')
    node('tray', TRAY, tray, 'stack')
    node('clothes', CLOTHES, clothes, 'stack')
    node('top', TOP, top, 'body')
    node('lid_2', HINGE_2, lid_2, 'top')
    node('bell', BELL, bell_, 'body')
    for name, (s, y) in AXLES.items():
        at = Vector((s * GAUGE, y, RADIUS))
        node(name, at, move(wheels[name], Matrix.Translation(at)))
    node('sparks', (0, 0, 0), sparks)
    return clips


# ================================================================ movement
HID = (0.001,) * 3
LIES_CLOSED = {'lid_1': Matrix.Rotation(math.radians(-6), 3, 'Z')}


def knock(x):
    """Wheels over a joint in the rails: ta-tack, then quiet. x counts joints."""
    x %= 1.0
    hit = lambda d, k: math.exp(-12 * d) * cos(d * 24) * k if d >= 0 else 0.0
    return hit(x, 1.0) + hit(x - 0.30, 0.7)


def clap(x, high=1.0):
    """A lid: thrown up by the jolt, hangs for a moment, falls shut, jumps once more. x from 0 to 1."""
    x %= 1.0
    return high * (ease(x, 0.02, 0.20) * (1 - ease(x, 0.34, 0.56) ** 1.6) + 0.26 * sin(math.pi * clamp((x - 0.56) / 0.22)) + 0.08 * sin(math.pi * clamp((x - 0.78) / 0.14)))


def lid_turn(deg, chatter=0.0):
    """The domed lid opens about its hinge, which lies a little askew on the truck."""
    z = Matrix.Rotation(math.radians(-6), 3, 'Z')
    return z @ Matrix.Rotation(math.radians(-deg), 3, 'Y') @ Matrix.Rotation(math.radians(chatter), 3, 'X') @ z.transposed()


def wheel_turn(name, deg, tilt=7.0):
    out = Matrix.Rotation(math.radians(deg), 3, 'X')
    return out @ Matrix.Rotation(math.radians(tilt), 3, 'Z') if name == WOBBLY else out


def clips(stage):
    def fly(u, t, angles):
        a, k = TAU * u, knock(u * 8)
        late = lambda d: knock(u * 8 - d)
        pose = {
            'root': {'l': (0.012 * sin(2 * a), 0, 0), 'r': (0, 0, 0.8 * sin(2 * a + 1))},
            'body': {'l': (0.008 * sin(5 * a), 0, 0.024 * k + 0.008 * sin(3 * a)), 'r': (1.7 * k + 1.2 * sin(2 * a), 2.4 * sin(3 * a) + 1.0 * late(0.3), 0)},
            'stack': {'l': (0, 0, 0.012 * max(0, late(0.10))), 'r': (-1.8 * late(0.12) - 1.6 * sin(2 * a - 0.9), 3.2 * sin(3 * a - 0.8), 1.8 * sin(3 * a - 0.5))},
            'top': {'l': (0.030 * sin(3 * a - 1.3), -0.012 * late(0.2), 0.030 * max(0, late(0.16))), 'r': (-3.0 * late(0.22) - 3.0 * sin(2 * a - 1.5) + 2.0, 6.0 * sin(3 * a - 1.4), 3.0 * sin(2 * a - 1))},
            'lid_1': {'r': angles('lid_1', lid_turn(clap(u * 4 - 0.05, (56, 34, 64, 40)[int((u * 4 - 0.05) % 4)]), 1.5 * sin(16 * a)))},
            'lid_2': {'l': (0.015 * sin(6 * a), 0, clap(u * 5 - 0.35, 0.115)), 'r': (-clap(u * 5 - 0.35, 17), clap(u * 5 - 0.30, 9), 10 * sin(5 * a))},
            'tray': {'l': (0.40 * (ease(sin(3 * a + 0.4), -0.55, 0.75)) + 0.010 * k, 0, 0), 'r': (0, 2.5 * ease(sin(3 * a + 0.4), -0.2, 0.9), 0)},
            'clothes': {'s': (0.30,) * 3, 'l': (0.03, 0, -0.12 + 0.05 * clap(u * 4 - 0.1))},
            'bell': {'r': (46 * sin(6 * a - 0.4) + 6 * k, 24 * sin(4 * a), 0)},
        }
        for name, (s, y) in AXLES.items():
            deg = 360 * TURNS * u + 40 * (y > 0) + 20 * s
            lift = 0.014 * max(0.0, knock(u * 8 - (0.0 if y < 0 else 0.30))) + (0.012 * (1 + sin(10 * a)) if name == WOBBLY else 0)
            pose[name] = {'r': angles(name, wheel_turn(name, deg)), 'l': (0, 0, lift)}
        f = u * 8 % 1.0  # a few sparks at every joint of the rails
        on = f < 0.10 or 0.30 <= f < 0.38
        pose['sparks'] = {'s': (1, 0.75, 0.6) if on else HID}
        return pose
    play(stage, 'fly', 60, fly)

    # ---- it brakes, stands up on its hind wheels, and everything on it comes over.
    HIND = Vector((0, 0.62, RADIUS))
    rear = between([
        (0.00, {'pitch': (0,), 'push': (0,), 'dip': (0,), 'stack': (0, 0, 0), 'top': (0, 0, 0), 'lid': (6,), 'hat': (0, 0, 0), 'tray': (0.05,), 'cloth': (0.30, 0, 0), 'bell': (0,)}),
        (0.10, {'pitch': (0,), 'push': (-0.06,), 'dip': (6,), 'stack': (5, 0, 0), 'top': (9, 0, 0), 'lid': (0,), 'hat': (0, 0, 0), 'tray': (0.0,), 'cloth': (0.30, 0, 0), 'bell': (40,)}),
        (0.28, {'pitch': (-40,), 'push': (0.12,), 'dip': (-5,), 'stack': (-7, 0, 0), 'top': (-13, 0, 0.03), 'lid': (58,), 'hat': (0.02, 0.02, 0.16), 'tray': (0.42,), 'cloth': (0.42, 0, 0.10), 'bell': (-60,)}),
        (0.38, {'pitch': (-44,), 'push': (0.18,), 'dip': (0,), 'stack': (4, 0, 0), 'top': (2, 0, 0.05), 'lid': (44,), 'hat': (0.03, -0.04, 0.22), 'tray': (0.30,), 'cloth': (0.45, 0, 0.12), 'bell': (35,)}),
        (0.55, {'pitch': (-40,), 'push': (0.24,), 'dip': (0,), 'stack': (46, 0.08, 0.05), 'top': (56, 0.16, 0.10), 'lid': (96,), 'hat': (0.10, -0.10, 0.45), 'tray': (0.46,), 'cloth': (0.62, 0, 0.20), 'bell': (-30,)}),
        (0.74, {'pitch': (-31,), 'push': (0.30,), 'dip': (0,), 'stack': (100, 0.46, 0.02), 'top': (118, 0.74, 0.02), 'lid': (124,), 'hat': (0.30, -0.10, 0.55), 'tray': (0.52,), 'cloth': (0.82, 0, 0.30), 'bell': (20,)}),
        (0.90, {'pitch': (-24,), 'push': (0.32,), 'dip': (0,), 'stack': (114, 0.92, -0.46), 'top': (142, 1.28, -0.42), 'lid': (140,), 'hat': (0.45, -0.05, 0.60), 'tray': (0.52,), 'cloth': (0.92, 0, 0.30), 'bell': (-8,)})])

    def scream(u, t, angles):
        q = rear(t)
        rage = ease(t, 0.16, 0.28) * (1 - 0.6 * ease(t, 0.55, 0.85))
        shake = rage * sin(t * 70)
        turn = Matrix.Rotation(math.radians(q['pitch'][0]), 3, 'X')
        l = HIND - turn @ HIND
        pose = {
            'root': {'l': (0.012 * shake, l.y - q['push'][0], l.z), 'r': (q['pitch'][0], 1.6 * rage * sin(t * 47), 1.4 * shake)},
            'body': {'r': (q['dip'][0] + 1.2 * shake, 1.5 * rage * sin(t * 53), 0)},
            'stack': {'r': (q['stack'][0], 3.0 * shake, 2 * rage * sin(t * 41)), 'l': (0, -q['stack'][1], q['stack'][2])},
            'top': {'r': (q['top'][0], 5 * rage * sin(t * 45), 9 * ease(t, 0.4, 0.9)), 'l': (0.02 * shake, -q['top'][1], q['top'][2])},
            'lid_1': {'r': angles('lid_1', lid_turn(q['lid'][0] + 8 * shake))},
            'lid_2': {'l': (-q['hat'][0], q['hat'][1], q['hat'][2]), 'r': (-60 * q['hat'][2], 30 * q['hat'][2], 200 * q['hat'][0])},
            'tray': {'l': (q['tray'][0], 0, 0), 'r': (0, 10 * q['tray'][0], 0)},
            'clothes': {'s': (q['cloth'][0],) * 3, 'l': (0.03, q['cloth'][1], q['cloth'][2]), 'r': (0, 0, 30 * t)},
            'bell': {'r': (q['bell'][0] + 12 * shake, 20 * rage * sin(t * 33), 0)}, 'sparks': {'s': HID}}
        for i, (name, (s, y)) in enumerate(AXLES.items()):
            free = y < 0
            pose[name] = {'r': angles(name, wheel_turn(name, 20 * s + 1500 * (t if free else min(t, 0.12) + 0.10 * max(0, t - 0.12))))}
        k = (1 - ease(t, 0.06, 0.24))
        pose['sparks'] = {'s': (1, 1, 1) if k > 0.05 and int(t * 30) % 2 == 0 else HID}
        return pose
    play(stage, 'scream', 27, scream)

    # ---- the sign at the door: brakes, sparks, and the load goes on without the truck.
    G, BURST = 11.0, 0.34
    luck = random.Random(8)
    rests = {'stack': STACK, 'top': TOP, 'lid_1': HINGE_1, 'lid_2': HINGE_2, 'tray': TRAY, 'bell': BELL, **{n: Vector((s * GAUGE, y, RADIUS)) for n, (s, y) in AXLES.items()}}
    LOW = {'stack': 0.42, 'top': 0.30, 'lid_1': 0.12, 'lid_2': 0.10, 'tray': 0.12, 'bell': 0.12}
    throw = {'stack': (0.36, (0.10, -1.5, 1.5), (120, 14, 20)), 'top': (0.32, (-0.50, -2.0, 2.4), (190, 50, 60)), 'lid_1': (0.34, (-1.7, -0.3, 2.9), (90, -330, 60)), 'lid_2': (0.30, (0.7, -2.2, 3.4), (-420, 60, 300)),
             'tray': (0.35, (2.4, -0.6, 1.6), (60, 250, 90)), 'bell': (0.42, (1.0, -1.1, 1.9), (300, 120, 0))}
    BODY = Vector((0, 0, 0.40))

    def banish(u, t, angles):
        slide = -0.55 * (1 - (1 - clamp(t / 0.36)) ** 2)                 # how far it still slides
        hold = ease(t, 0.0, 0.10) * (1 - ease(t, 0.34, 0.50))
        nose = 11 * hold + 1.5 * hold * sin(t * 80)                      # its nose goes down
        drop = ease(t, 0.46, 0.60)                                       # and then the wheels leave it
        flat_ = 1 - 0.97 * ease(t, 0.90, 1.0)                           # what lies there sinks into the floor
        front = Vector((0, -0.62, RADIUS))
        tip = Matrix.Translation(front) @ Matrix.Rotation(math.radians(nose), 4, 'X') @ Matrix.Translation(-front)
        root = Matrix.Translation((0.010 * hold * sin(t * 90), slide, 0)) @ tip
        body = root @ Matrix.Translation(BODY + Vector((0, 0, -0.26 * drop + 0.05 * sin(math.pi * clamp((t - 0.60) / 0.14))))) @ Matrix.Rotation(math.radians(4.5 * drop + 1.5 * hold * sin(t * 66)), 4, 'X') @ Matrix.Rotation(math.radians(-5 * drop), 4, 'Y')
        tilt = {'root': root, 'body': body}
        local = root.inverted() @ body
        pose = {'root': {'l': tuple(root.to_translation()), 'r': angles('root', root.to_3x3()), 's': (1, 1, flat_)}, 'body': {'l': tuple(local.to_translation() - BODY), 'r': angles('body', local.to_3x3())}}

        def set_(name, world, parent, base):
            """The place in the world, as a place under its parent."""
            m = tilt[parent].inverted() @ world
            pose[name] = {'l': tuple(m.to_translation() - (rests[name] - base)), 'r': angles(name, m.to_3x3().normalized())}
            tilt[name] = world
        for name, (start_, v, w) in throw.items():
            parent = {'lid_1': 'stack', 'tray': 'stack', 'lid_2': 'top'}.get(name, 'body')
            base = {'stack': STACK, 'top': TOP, 'body': BODY}[parent]
            lean = {'stack': 9, 'top': 16}.get(name, 0) * ease(t, 0.04, start_)
            held = tilt[parent] @ Matrix.Translation(rests[name] - base + Vector((0, -0.10 * lean / 9, 0))) @ Matrix.Rotation(math.radians(lean), 4, 'X')
            if name == 'lid_1':
                held = held @ lid_turn(18 * ease(t, 0.05, start_)).to_4x4()
            s = max(0.0, t - start_)
            if s > 0:
                p0 = held.to_translation()
                if name not in thrown:
                    thrown[name] = p0.copy(), held.to_3x3().copy()
                p0, m0 = thrown[name]
                p = p0 + Vector(v) * s + Vector((0, 0, -G / 2 * s * s))
                p.z = max(p.z, LOW[name])
                held = Matrix.Translation(p) @ (Euler([math.radians(x * s) for x in w]).to_matrix() @ m0).to_4x4()
            set_(name, held, parent, base)
        for name, (s, y) in AXLES.items():
            away = ease(t, 0.46, 1.0)
            here = root @ Matrix.Translation(rests[name]) @ wheel_turn(name, 20 * s + 300 * min(t, 0.05) + 20 * hold * sin(t * 50)).to_4x4()
            if t > 0.46:
                k = t - 0.46
                p = here.to_translation() + Vector((s * 1.5 * k, (1.0 if y > 0 else -1.3) * k, 0))
                fall = ease(t, 0.55, 0.90) * 78
                p.z = RADIUS * cos(math.radians(fall)) + 0.05
                here = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-s * fall), 4, 'Y') @ Matrix.Rotation(math.radians(400 * k), 4, 'X')
            set_(name, here, 'root', Vector((0, 0, 0)))
        b = max(0.0, t - BURST)
        spread = lerp(0.30, 1.75, 1 - (1 - clamp(b / 0.5)) ** 2.2)
        cloud = Matrix.Translation(Vector((0, slide - 0.35 - 1.1 * b, 1.45 + 1.9 * b - 2.9 * b * b))) @ Matrix.Rotation(math.radians(70 * b), 4, 'Z') @ Matrix.Rotation(math.radians(25 * b), 4, 'X') if b > 0 else tilt['stack'] @ Matrix.Translation(CLOTHES - STACK)
        m = tilt['stack'].inverted() @ cloud
        pose['clothes'] = {'l': tuple(m.to_translation() - (CLOTHES - STACK)), 'r': angles('clothes', m.to_3x3().normalized()), 's': (spread,) * 3}
        big = ease(t, 0.0, 0.07) * (1 - ease(t, 0.36, 0.52))
        i = round(t * 30)
        pose['sparks'] = {'s': (1 + 0.25 * (i % 3), max(0.001, big * (1.5 + 0.5 * (i % 2))), max(0.001, big * (1.3 + 0.7 * ((i * 2) % 3) / 2))) if big > 0.02 else HID}
        return pose
    thrown = {}
    play(stage, 'banish', 30, banish)


# ================================================================ pictures
def pictures_(wanted):
    frights.show_colours()
    st = Set((0.010, 0.008, 0.009))
    st.label = NAME
    scene = st.scene
    mark = {m.name: m.frame for m in scene.timeline_markers}
    wall, ground = st.paint('wall', '#5a4636', 0.9), st.paint('ground', '#4a4038', 0.8)
    rails = [box('rail', st.paint('rail', '#6a6a70', 0.35), (0.06, 40, 0.05), (s * GAUGE, 10, -0.025)) for s in (-1, 1)]
    hall = [box('floor', ground, (10, 40, 0.1), (0, 10, -0.10)), box('wall', wall, (0.2, 40, 5), (-4, 10, 2.4)), box('wall', wall, (0.2, 40, 5), (4, 10, 2.4))]
    key = st.lamp((1.9, -3.6, 2.9), '#ffb870', 330, 0.12)
    over = st.lamp((-2.8, -0.6, 3.6), '#ffc98a', 300, 0.2)
    cold = st.lamp((2.2, 3.4, 3.2), '#8fa6ff', 260, 0.3)
    near = st.lamp((0.5, -2.2, 2.2), '#ffd2a8', 0, 0.05)
    scene.cycles.max_bounces = 2
    lens = 18 / math.tan(math.radians(36))
    if 'views' in wanted:
        scene.frame_set(mark['fly'] + 5)
        a = st.shot((0.35, -5.0, 1.65), (0, 0, 1.22), 46, 560, 560, 8)
        b = st.shot((3.3, -3.6, 1.9), (0, 0, 1.22), 46, 560, 560, 8)
        c = st.shot((-3.75, -0.8, 1.6), (0, 0.05, 1.20), 34, 560, 560, 8)
        scene.frame_set(mark['fly'] + 20)
        d = st.shot((0.9, -2.1, 1.75), (0, 0, 1.55), 34, 560, 560, 8)
        st.save([[a, b], [c, d]], 'views')
        e = st.shot((0.7, -13, 1.7), (0, 0, 1.3), 40, 560, 320, 6)
        for o in (key, over, cold):
            o.data.energy *= 0.04
        f = st.shot((0.7, -13, 1.7), (0, 0, 1.3), 40, 560, 320, 6)
        for o in (key, over, cold):
            o.data.energy /= 0.04
        st.save([[e, f]], 'far')
    if 'last' in wanted:
        near.data.energy = 60
        scene.cycles.use_denoising = False
        st.strip('scream', 27, 'scream', ((0, -2.4, EYE), (0, 0, EYE), lens), (240, 240))
    if 'moves' in wanted:
        view = ((2.3, -4.4, 1.7), (0, -0.1, 1.15), 36)
        st.strip('fly', (0, 7, 13, 22, 30, 38, 46, 53), 'fly', view, (300, 300), True)
        st.strip('banish', (0, 5, 9, 12, 15, 19, 23, 27), 'banish', ((3.0, -5.6, 1.7), (0, -0.6, 1.1), 32), (300, 300))
        near.data.energy = 60
        st.strip('scream', 27, 'scream', ((0, -2.4, EYE), (0, 0, EYE), lens), (320, 320))
        near.data.energy = 0
        st.strip('scream', 27, 'scream-side', ((-3.8, -1.2, 1.5), (0, -0.7, 1.4), 26), (300, 300))
    scene.frame_set(1)


EYE = 1.45   # how high the camera stands when it comes for you
if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    export(NAME, build())
    import slim_glb
    slim_glb.slim(os.path.join(MODELS, NAME + '.glb'), ('wheel',))
    slim_glb.look(os.path.join(MODELS, NAME + '.glb'), ('fly',))
    bounds(NAME)
    if set(asked) & {'views', 'moves', 'last'}:
        pictures_(asked)
    store(NAME)
