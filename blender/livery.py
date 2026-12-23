"""The Livery (file and node key: livery). An original creature: ten servants' uniforms that nobody ever handed back.

Five pairs, buttoned to each other, marching in step. Nobody is in them: collars stand round a hole, cuffs end empty,
the shoes walk under the trousers by themselves. Brass call bells of the servants' board nod where heads should be, and
in the largest one the clapper glows. The outer sleeves of the front pair are sewn on, coat after coat; the game
stretches them to the walls (nodes sleeve_left and sleeve_right, scale x; no clip ever touches those two).

    blender --background --factory-startup --threads 3 --python blender/livery.py

Pictures and the portrait are made by livery_preview.py from the finished .glb.
How it moves: feet, hips and backs are set by hand; aprons, tails, arms, sleeves and bells are pendulums that are worked
out from what the coats do, so that everything that hangs comes late, as cloth does.
"""
import json
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from small_ones import *

NAME = 'livery'
begin(77)
rng = random.Random(77)

CLOTH = white('cloth', 0.92)
CLOTH.use_backface_culling = False  # aprons, tails and collars are single sheets
LEATHER = white('leather', 0.42)
BRASS = white('brass', 0.30, 0.55)
GLOW = material('glow-clapper', '#ff6a1c', 0.6, emit='#ff4a0c')

# ================================================================ measures
ROW = [0.0, 1.2, 2.4, 3.6, 4.8]         # y of each pair (in the game: -z)
HIP, KNEE, ANKLE = 1.08, (-0.27, 0.60), (0.0, 0.115)  # y and z of the joints
SHOE_BACK, SHOE_BALL, SHOE_TIP = Vector((0, 0.085, -0.115)), Vector((0, -0.135, -0.115)), Vector((0, -0.222, -0.101))
SHOULDER = {-1: Vector((-1.0, 0.0, 1.45)), 1: Vector((1.0, 0.0, 1.45))}


class Coat:
    def __init__(self, key, row, x, y, high, wide, kind, fine, seed, legs='black'):
        self.key, self.row, self.x, self.y, self.H, self.w, self.kind, self.fine, self.seed, self.legs = key, row, x, ROW[row] + y, high, wide, kind, fine, seed, legs
        self.k = (high - HIP) / 0.80     # how long the back is
        self.deep = 0.55 + 0.45 * wide / 0.30
        self.cloth, self.brass, self.front, self.tail, self.arms, self.link = [], [], [], [], [], []

    def waist(self):
        return self.H - 0.66 * self.k


COATS = {c.key: c for c in (
    Coat('a', 0, -0.45, 0.03, 1.95, 0.345, 'tails', 2, 1.0),
    Coat('b', 0, 0.54, 0.02, 1.68, 0.285, 'page', 2, 2.3, 'wine'),
    Coat('c', 1, -0.53, 0.00, 1.80, 0.290, 'apron', 1, 3.1),
    Coat('d', 1, 0.24, 0.02, 1.90, 0.315, 'cook', 1, 4.7, 'check'),
    Coat('e', 2, -0.20, 0.00, 1.98, 0.300, 'tails', 0, 5.2),
    Coat('f', 2, 0.53, 0.00, 1.90, 0.290, 'apron', 0, 6.9),
    Coat('g', 3, -0.53, 0.00, 1.93, 0.290, 'apron', 0, 7.4),
    Coat('h', 3, 0.12, 0.00, 2.03, 0.300, 'tails', 0, 8.8),
    Coat('i', 4, -0.28, 0.00, 2.05, 0.300, 'tails', 0, 9.5),
    Coat('j', 4, 0.50, 0.00, 1.99, 0.300, 'apron', 0, 10.6),
)}
A, B, C, D = (COATS[k] for k in 'abcd')

# ================================================================ colours: valley, cloth, crest
TONES = {
    'black': [srgb(c) for c in ('#030305', '#191922', '#4c4c60')],
    'satin': [srgb(c) for c in ('#0a0a10', '#33333f', '#74748a')],
    'white': [srgb(c) for c in ('#5e574a', '#c9c1ae', '#fbf5e6')],
    'cream': [srgb(c) for c in ('#5c4526', '#c2a672', '#f0dcac')],
    'wine': [srgb(c) for c in ('#120206', '#520f1b', '#96283a')],
    'check': [srgb(c) for c in ('#17171b', '#55555c', '#8c8a88')],
    'braid': [srgb(c) for c in ('#4a2c0c', '#b07a2a', '#f0c060')],
}
INK, SOOT, RUSTY = srgb('#020203'), srgb('#1a1310'), srgb('#7a5a34')
GOLD, OLD, PALE, GREEN = srgb('#e2a840'), srgb('#5e3c16'), srgb('#ffe2a0'), srgb('#4c6a54')
HIDE, HIDE_LIGHT = srgb('#0e0b0b'), srgb('#6a5648')


def cloth(tone, k, p, dirt=0.0):
    """k from 0, the bottom of a fold, to 1, its ridge."""
    low, mid, high = TONES[tone]
    k = clamp((k - 0.5) * 1.35 + 0.47 + 0.30 * noise.fractal(Vector(p) * 7, 1, 2, 2))
    c = mix(low, mid, k * 2) if k < 0.5 else mix(mid, high, k * 2 - 1)
    if tone == 'check' and (math.floor(p[0] * 34) + math.floor(p[2] * 34)) % 2:
        c = dim(c, 0.35)
    return mix(c, SOOT, dirt)


def crest(x):
    """A fold: round on top, sharp in the valley."""
    return abs(sin(x)) ** 0.75


def three(rows, x):
    if x <= rows[0][0]:
        return rows[0][1:]
    for lo, hi in zip(rows, rows[1:]):
        if x <= hi[0]:
            t = (x - lo[0]) / (hi[0] - lo[0])
            return tuple(lerp(a, b, t) for a, b in zip(lo[1:], hi[1:]))
    return rows[-1][1:]


# ================================================================ meshes
def grid(rows, tints, wrap=False, inside=None, mat=None, cap=False, smooth=True):
    """A skin through rows of points with a colour each. `inside`: a point it turns its back to (z None: an upright axis)."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(rows[0])
    for a, b in zip(verts, verts[1:]):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if cap:
        bm.faces.new(verts[-1])
    bm.normal_update()
    if inside is not None:
        total = 0
        for f in bm.faces:
            m = f.calc_center_median()
            total += f.normal.dot(m - Vector((inside[0], inside[1], m.z if inside[2] is None else inside[2]))) * f.calc_area()
        if total < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return colored('cloth', bm, mat or CLOTH, [c for row in tints for c in row], smooth)


def pipe(rings, sides, mat=None, cap=False, inside=None):
    """rings: [(centre, side, up, rx, ry, colour or colour(a, p))]; may turn back into itself, for cuffs and hems."""
    rows, tints = [], []
    for c, side, up, rx, ry, color in rings:
        row = [Vector(c) + side * (cos(a) * rx) + up * (sin(a) * ry) for a in (k / sides * TAU for k in range(sides))]
        rows.append(row)
        tints.append([color(k / sides * TAU, p) if callable(color) else color for k, p in enumerate(row)])
    o = grid(rows, tints, True, None, mat, cap)
    if inside is not None:
        return o
    return o


def frame_at(way, ref=(1, 0, 0)):
    way = Vector(way).normalized()
    side = Vector(ref)
    side = (side - way * side.dot(way)).normalized()
    return way, side, way.cross(side)


def hole(end, way, rx, ry, tone, sides, long=0.05, deep=0.10, ref=(1, 0, 0)):
    """The empty end of a sleeve or trouser leg: a hem that turns in, and then nothing."""
    way, side, up = frame_at(way, ref)
    end = Vector(end)
    steps = [(-0.4, 0.97, 0.65), (0.45, 1.04, 0.75), (1.0, 1.10, 1.0), (0.96, 0.98, 0.35)] if sides > 9 else [(-0.4, 0.97, 0.6), (1.0, 1.10, 1.0)]
    rings = [(end + way * long * t, side, up, rx * s, ry * s, (lambda a, p, k=k: cloth(tone, k * (0.75 + 0.35 * crest(a * 2 + 1)), p))) for t, s, k in steps]
    if sides > 9:
        rings.append((end + way * (long * 0.6), side, up, rx * 0.90, ry * 0.88, INK))
    rings.append((end - way * deep, side, up, rx * 0.70, ry * 0.66, INK))
    return pipe(rings, sides, cap=True)


def button(at, way, size, mat=None, tint=None, sides=6):
    o = lathe('button', mat or BRASS, [(size, -0.002), (size * 0.80, size * 0.42), (0, size * 0.56)], sides)
    aim(o, at, way)
    return paint(o, lambda co, n: tint or mix(GOLD, OLD, 0.15 + 0.5 * noise.noise(co * 50)))


# ================================================================ the back of a coat: nobody inside, but it remembers
BACK = [  # down from the collar: half width, half depth, how far forward its middle is
    (0.00, 0.100, 0.090, -0.055), (0.045, 0.118, 0.098, -0.050), (0.09, 0.172, 0.110, -0.042), (0.135, 0.236, 0.122, -0.034), (0.18, 0.280, 0.134, -0.026),
    (0.25, 0.300, 0.150, -0.012), (0.38, 0.272, 0.162, 0.000), (0.52, 0.238, 0.146, 0.010), (0.66, 0.205, 0.128, 0.010), (0.80, 0.226, 0.146, 0.004), (0.95, 0.250, 0.166, 0.0)]


def folds(c, a, d):
    """How far the cloth stands out at angle a (0 = front) and depth d below the collar, and how light it is there."""
    q, s = c.seed, abs(sin(a))
    wander = noise.noise(Vector((a * 1.3 + q, d * 3, q))) * 1.6
    hang = crest(a * 3.5 + q + d * 1.4 + wander)
    drag = crest((d - 0.42 * s) * 21 + q + wander * 0.8 + 0.5 * sin(a + q))     # pulled from both shoulders to the buttons
    crush = crest(d * 34 + 1.7 * sin(2 * a + q) + wander)
    w1, w2, w3 = ease(d, 0.45, 0.95), ease(d, 0.10, 0.20) * (1 - ease(d, 0.45, 0.62)) * (0.35 + 0.65 * ease(s, 0.1, 0.6)), bell(d - 0.63, 0.10)
    out = 0.036 * w1 * (hang - 0.65) + 0.040 * w2 * (drag - 0.7) + 0.030 * w3 * (crush - 0.7)
    whole = w1 + w2 + w3 + 0.35
    return out, (w1 * hang + w2 * drag + w3 * crush + 0.35 * 0.55) / whole


def skin(c, a, d, out=0.0, fold=1.0):
    """A point of the coat. d counts from the collar down in lengths of a common back."""
    a = (a + math.pi) % TAU - math.pi
    rx, ry, fwd = three(BACK, d)
    rx, ry = rx * (c.w / 0.30 if d > 0.05 else 0.5 + 0.5 * c.w / 0.30), ry * c.deep
    s, q = sin(a), cos(a)
    x, y = math.copysign(abs(s) ** 0.86, s) * rx, -math.copysign(abs(q) ** 0.86, q) * ry
    n = Vector((x / (rx * rx), y / (ry * ry), 0)).normalized()
    f, k = folds(c, a, d)
    sunk = -0.062 * bell(a, 0.70) * ease(d, 0.10, 0.26) * (1 - ease(d, 0.40, 0.62)) - 0.030 * bell(a, 0.6) * bell(d - 0.74, 0.12) - 0.020 * bell(s - 1, 0.35) * bell(d - 0.50, 0.14)
    low = 0.052 * (0.5 + 0.5 * q) * (1 - ease(d, 0.0, 0.16))
    slope = 0.030 * math.sin(c.seed * 3) * s * ease(d, 0.06, 0.2) * (1 - ease(d, 0.3, 0.6))  # one shoulder lower than the other
    return Vector((c.x + x, c.y + fwd + y, c.H - d * c.k - low + slope)) + n * (f * fold + sunk + out), k


def out_of(c, a, d):
    p, q = skin(c, a, d), skin(c, a, d, 0.1)
    return (q[0] - p[0]).normalized()


def patch(c, rows, tone, out=0.010, fold=1.0, shade=None, mat=None, lift=None):
    """A piece of cloth that lies on the coat. rows: [[(a, d), ...], ...]"""
    pts, tints = [], []
    for i, row in enumerate(rows):
        line, tint = [], []
        for j, (a, d) in enumerate(row):
            p, k = skin(c, a, d, out + (lift(i, j) if lift else 0.0), fold)
            line.append(p)
            tint.append(cloth(tone, k + (shade(i, j) if shade else 0.0), p))
        pts.append(line)
        tints.append(tint)
    return grid(pts, tints, False, (c.x, c.y, None), mat)


def drawn_back(c, a, d):
    """How far the coat draws back where something else lies on it, so that it does not come through."""
    a = (a + math.pi) % TAU - math.pi
    s = abs(a)
    if c.kind == 'tails':
        k = max(ease(lerp(0.98, 0.30, clamp(d / 0.52)) - s, 0.0, 0.16) * (d < 0.56), ease(0.60 - s, 0.0, 0.2) * ease(d, 0.40, 0.46) * (1 - ease(d, 0.78, 0.84)))
    elif c.kind == 'apron':
        k = max(ease(1.12 - s, 0.0, 0.2) * ease(d, 0.15, 0.22) * (1 - ease(d, 0.66, 0.74)), ease(0.95 - s, 0.0, 0.2) * (d < 0.24))
    elif c.kind == 'cook':
        k = ease(0.80 - s, 0.0, 0.2) * (1 - ease(d, 0.64, 0.72))
    else:
        k = ease(0.30 - s, 0.0, 0.2) * (1 - ease(d, 0.74, 0.82))
    return -0.030 * k


def torso(c):
    n, levels = ((30, 17), (20, 12), (13, 8))[2 - c.fine]
    tone = {'tails': 'black', 'apron': 'black', 'page': 'wine', 'cook': 'cream'}[c.kind]
    under = {'black': 'black', 'wine': 'wine', 'check': 'check'}[c.legs]
    end = 0.93 if c.kind == 'tails' else 0.80
    down = [0.0, 0.045, 0.09, 0.135, 0.18] + [lerp(0.18, end, (i + 1) / (levels - 5)) for i in range(levels - 5)]
    if c.fine == 0:
        down = [0.0, 0.05, 0.135, 0.20] + [lerp(0.20, end, (i + 1) / (levels - 4)) for i in range(levels - 4)]
    rows, tints = [], []
    for d, r in ((0.17, 0.0), (0.12, 0.82)):  # the hole in the collar
        ring = [skin(c, k / n * TAU, 0.0, 0, 0)[0] for k in range(n)]
        mid = sum(ring, Vector()) / n
        rows.append([mid + (p - mid) * max(r, 0.02) - Vector((0, 0, d)) for p in ring])
        tints.append([INK] * n)
    for d in down:
        ring = [skin(c, k / n * TAU, d, drawn_back(c, k / n * TAU, d)) for k in range(n)]
        rows.append([p for p, _ in ring])
        t = under if c.kind == 'tails' and d > 0.78 else tone
        tints.append([cloth(t, k, p) for p, k in ring])
    mid = Vector((c.x, c.y, rows[-1][0].z))  # and the one at the bottom
    rows.append([mid + (p - mid) * 0.86 + Vector((0, 0, 0.05)) for p in rows[-1]])
    tints.append([INK] * n)
    c.cloth.append(grid(rows, tints, True, (c.x, c.y, None)))


def stiff_collar(c, high, gap, tone, wings=True):
    """Starched, open in front: you look through it at the inside of its own back."""
    n = (22, 14, 10)[2 - c.fine]
    rows, tints = [], []
    for i, (h, out, k) in enumerate(((-0.03, 0.004, 0.35), (0.45, 0.006, 0.8), (1.0, 0.016, 1.0), (1.0, 0.004, 0.9), (0.3, -0.010, 0.10), (-0.10, -0.012, 0.0))):
        row, tint = [], []
        for j in range(n + 1):
            a = lerp(gap, TAU - gap, j / n)
            p, _ = skin(c, a, 0.0, out, 0)
            up = high * h * (0.80 - 0.20 * cos(a))
            edge = min(j, n - j)
            if wings and h == 1.0 and edge < 2:  # the two corners bent over
                p += out_of(c, a, 0.0) * 0.035 * (2 - edge) / 2 + Vector((0, 0, -0.030 * (2 - edge) / 2))
            row.append(p + Vector((0, 0, up)))
            tint.append(mix(INK, cloth(tone, k, p), clamp(k * 3)))
        rows.append(row)
        tints.append(tint)
    c.cloth.append(grid(rows, tints, False, None))


def lapels(c, tone, deep=0.50, wide=1.0):
    n = (11, 7, 5)[2 - c.fine]
    for s in (-1, 1):
        rows = []
        for i in range(n):
            t = i / (n - 1)
            inner = lerp(0.70, 0.05, t ** 0.85)
            broad = three([(0, 0.35), (0.22, 0.66), (0.34, 0.86), (0.42, 0.66), (0.7, 0.42), (1, 0.03)], t)[0] * wide
            d = lerp(0.015, deep, t)
            rows.append([(s * (inner + broad * u), d + 0.05 * u * (0.3 if t < 0.3 else -0.35)) for u in (-0.04, 0.12, 0.6, 1.0)])
        c.cloth.append(patch(c, rows, tone, 0.012, 0.6, lambda i, j: (0.45, 0.55, 0.12, -0.35)[j], lift=lambda i, j: (0.0, 0.022, 0.020, 0.002)[j]))


def shirt(c, deep=0.50):
    """A starched front with nobody's chest behind it."""
    n, m = ((10, 7), (7, 5), (4, 3))[2 - c.fine]
    rows = []
    for i in range(n):
        t = i / (n - 1)
        wide = lerp(0.86, 0.12, t ** 0.85)
        rows.append([(lerp(-wide, wide, j / (m - 1)), lerp(0.0, deep, t)) for j in range(m)])
    c.cloth.append(patch(c, rows, 'white', 0.004, 0.45, lambda i, j: 0.42 - 0.55 * bell(j - (m - 1) / 2, 0.6) * (0.4 + 0.6 * (i % 2)), lift=lambda i, j: 0.010 if j == (m - 1) // 2 else 0.0))


def waistcoat(c):
    n = (7, 5, 3)[2 - c.fine]
    for s in (-1, 1):
        rows = []
        for i in range(n):
            t = i / (n - 1)
            d = lerp(0.42, 0.80, t)
            wide = three([(0, 0.16), (0.5, 0.42), (1, 0.62)], t)[0]
            rows.append([(s * lerp(0.0, wide, u), d + (0.075 * (1 - abs(u - 0.35) * 1.4) if i == n - 1 else 0)) for u in (0, 0.35, 0.7, 1)])
        c.cloth.append(patch(c, rows, 'white', 0.010, 0.8, lambda i, j: (-0.10, 0.22, 0.18, -0.25)[j], lift=lambda i, j: (0.006, 0.010, 0.006, 0)[j]))


def bow(c):
    """Tied neatly round nothing."""
    at, _ = skin(c, 0.0, 0.0, 0.020, 0)
    at += Vector((0, 0, -0.004))
    for s in (-1, 1):
        rows = [[at + Vector((s * x, -0.012 - 0.018 * b, z * h - 0.03 * x)) for z, b in ((-1, 0), (-0.4, 1), (0.2, 0.3), (0.6, 1), (1, 0))] for x, h in ((0.0, 0.010), (0.035, 0.024), (0.085, 0.036), (0.098, 0.030))]
        c.cloth.append(grid(rows, [[cloth('white', (0.2, 0.8, 1.0, 0.8)[i] - (0.5 if j == 2 else 0), p) for j, p in enumerate(row)] for i, row in enumerate(rows)], False, (at.x, at.y + 0.2, at.z)))
    c.cloth.append(dye(ball('knot', CLOTH, at + Vector((0, -0.022, 0)), (0.015, 0.014, 0.017), 1), TONES['white'][2], 0.3))


def hem_cloth(c, a0, a1, d0, long, n, m, tone, flare=0.35, wave=5, deep=0.040, ragged=0.02, out=0.014, taper=None, dirt=0.25, edge=None, drop=None):
    """Cloth that hangs from the waist: apron, tails, skirts. Its folds open towards the hem."""
    rows, tints = [], []
    for i in range(n):
        v = i / (n - 1)
        row, tint = [], []
        for j in range(m):
            u = j / (m - 1)
            a = lerp(a0, a1, u)
            if taper:
                a = lerp((a0 + a1) / 2, a, taper(v)) if not isinstance(taper(v), tuple) else lerp(*[lerp(a0, a1, q) for q in taper(v)], u)
            p, k0 = skin(c, a, d0, out, 0.6)
            n_ = out_of(c, a, d0)
            q = a * wave + c.seed * 2 + 1.1 * sin(v * 2.0 + c.seed) * v + 0.7 * noise.noise(Vector((a * 2, v * 2, c.seed)))
            f = crest(q)
            p = p + n_ * (flare * long * v ** 1.25 * 0.5 + deep * v ** 0.7 * (f - 0.5)) + Vector((0, 0, -long * v))
            p.z += ragged * noise.noise(Vector((a * 5, c.seed, 3))) * v * 2 - (drop(u) * v if drop else 0)
            row.append(p)
            k = lerp(k0, f, ease(v, 0.0, 0.3)) + (0.30 if i == n - 1 else 0) * (tone != 'white')
            tint.append(cloth(edge if edge and i >= n - 1 else tone, k, p, dirt * ease(v + 0.25 * noise.noise(p * 5), 0.62, 1.05)))
        rows.append(row)
        tints.append(tint)
    return grid(rows, tints, False, (c.x, c.y, None))


def bib(c):
    """The upper part of an apron, its straps and its band."""
    n, m = ((8, 8), (7, 7), (4, 5))[2 - c.fine]
    rows = [[(lerp(-1, 1, j / (m - 1)) * lerp(0.62, 1.0, t), lerp(0.235, 0.66, t)) for j in range(m)] for t in (i / (n - 1) for i in range(n))]
    c.cloth.append(patch(c, rows, 'white', 0.013, 0.9, lambda i, j: 0.12))
    for s in (-1, 1):
        c.cloth.append(patch(c, [[(s * lerp(0.50, 1.35, t), lerp(0.245, 0.06, t)), (s * lerp(0.70, 1.62, t), lerp(0.255, 0.085, t))] for t in (i / 4 for i in range(5))], 'white', 0.026, 0.3, lambda i, j: 0.35))
    band = 12 if c.fine else 7
    c.cloth.append(patch(c, [[(lerp(-1.5, 1.5, j / band), 0.655 + dz) for j in range(band + 1)] for dz in (-0.028, 0.0, 0.03)], 'white', 0.020, 0.5, lambda i, j: (0.1, 0.5, -0.3)[i]))


def arm(c, s, pts, r0, r1, tone, cuff='white', sides=None, n=None, bent=True, whole=None):
    """An empty sleeve: flat where nobody fills it, broken at the elbow, open at the end."""
    sides, n = sides or (12, 9, 7)[2 - c.fine], n or (13, 9, 6)[2 - c.fine]
    path = even(pts, n)

    def size(t, a):
        r = lerp(r0, r1, ease(t, 0, 0.8)) * (1 + 0.24 * (crest(t * 13 + 1.6 * sin(a + c.seed) + s) - 0.6))
        return r, r * (0.56 + 0.12 * sin(t * 9 + c.seed))

    def tint(t, a, p):
        return cloth(tone, 0.05 + 0.90 * crest(t * 13 + 1.6 * sin(a + c.seed) + s) - (0.4 if t < 0.05 else 0), p)
    out = [limb('arm', CLOTH, path, size, tint, sides, caps=(True, False))]
    way = path[-1] - path[-2]
    way_, side, up = frame_at(way)
    if cuff:
        rings = [(path[-1] + way_ * d, side, up, r1 * k, r1 * k * 0.80, (lambda a, p, q=q: cloth(tone, q, p))) for d, k, q in ((-0.075, 1.02, 0.1), (-0.070, 1.20, 1.0), (0.004, 1.26, 0.8), (0.006, 1.10, 0.1), (-0.03, 0.95, 0.0))]
        if c.fine:
            out.append(pipe(rings, sides))
        out.append(hole(path[-1], way, r1 * 0.98, r1 * 0.78, cuff, sides, 0.050, 0.10))
    else:
        out.append(hole(path[-1], way, r1 * 1.05, r1 * 0.85, tone, sides, 0.02, 0.10))
    return out


# ================================================================ trousers and shoes that walk by themselves
def leg(c, s):
    """Gives thigh, shin and shoe of one leg."""
    x, y = c.x + s * 0.115 * c.w / 0.30, ROW[c.row]
    hip, knee, ankle = Vector((x, y + c.y - ROW[c.row], HIP)), Vector((x, y + KNEE[0], KNEE[1])), Vector((x, y + ANKLE[0], ANKLE[1]))
    sides, n = ((10, 8), (8, 6), (7, 5))[2 - c.fine]
    tone = c.legs

    def size(r0, r1, q):
        def f(t, a):
            r = lerp(r0, r1, t) * (1 + 0.24 * (crest(t * q + 1.5 * sin(a) + c.seed + s) - 0.6))
            return r * (0.92 - 0.10 * abs(sin(a)) ** 3), r * (0.74 + 0.30 * abs(sin(a)) ** 5)    # pressed: a sharp crease in front, nothing behind it
        return f

    def tint(q):
        def f(t, a, p):
            stripe = c.legs == 'wine' and abs(cos(a)) > 0.93
            return cloth('braid' if stripe else tone, 0.02 + 0.85 * crest(t * q + 1.5 * sin(a) + c.seed + s) + 0.35 * bell(abs(sin(a)) - 1, 0.12), p)
        return f
    thigh = limb('thigh', CLOTH, [hip.lerp(knee, t) for t in (lerp(-0.12, 1.05, i / (n - 1)) for i in range(n))], size(0.108, 0.086, 7), tint(7), sides, caps=(True, True))
    end = 0.79
    shin = [limb('shin', CLOTH, [knee.lerp(ankle, t) for t in (lerp(-0.07, end, i / (n - 1)) for i in range(n))], size(0.086, 0.082, 11), tint(11), sides, caps=(True, False)),
            hole(knee.lerp(ankle, end), ankle - knee, 0.080, 0.082, tone, sides, 0.02, 0.12)]
    # the shoe: laced to nobody
    cuts = [(0.085, 0.026, 0.050, 0.004), (0.070, 0.040, 0.082, 0.0), (0.015, 0.043, 0.092, 0.0), (-0.050, 0.043, 0.082, 0.010), (-0.105, 0.053, 0.064, 0.0), (-0.165, 0.051, 0.052, 0.002), (-0.205, 0.036, 0.042, 0.008), (-0.222, 0.014, 0.030, 0.014)]
    if c.fine < 2:
        cuts = [cuts[i] for i in (0, 1, 3, 4, 6, 7)]
    base = Vector((x, ankle.y, 0))
    rows, tints = [], []
    for dy, w, h, z in cuts:
        ring = [(-0.94, 0), (-1.0, 0.28), (-0.72, 0.84), (0, 1.0), (0.72, 0.84), (1.0, 0.28), (0.94, 0)]
        rows.append([base + Vector((u * w, dy, z + v * (h - z))) for u, v in ring])
        tints.append([mix(INK, HIDE, 0.6) if v < 0.3 else mix(HIDE, HIDE_LIGHT, (0.75 if abs(u) < 0.8 else 0.18) * (0.6 + 0.8 * abs(noise.noise(Vector((dy * 20, u * 3, c.seed + s)))))) for u, v in ring])
    shoe = [grid(rows, tints, True, tuple(base + Vector((0, -0.06, 0.04))), LEATHER, True)]
    flat, long = Vector((1, 0, 0)), Vector((0, 1, 0))
    at = base + Vector((0, 0.030, 0))
    shoe.append(pipe([(at + Vector((0, 0, z)), flat, long, rx, ry, q) for z, rx, ry, q in ((0.060, 0.042, 0.058, HIDE), (0.108, 0.039, 0.055, HIDE_LIGHT), (0.104, 0.031, 0.046, INK), (0.050, 0.026, 0.040, INK))], (10, 8, 6)[2 - c.fine], LEATHER, True))
    return [thigh], shin, shoe


# ================================================================ bells
def call_bell(size, tilt, high, sides, turns, wire, seed, clapper=True, lean=0.0):
    """A call bell of the servants' board on its coiled spring. Built with the collar at the origin; gives parts, the
    crown (where the clapper hangs) and the way its mouth looks."""
    form = [(0.0, 0.03), (0.13, 0.02), (0.20, -0.02), (0.34, -0.05), (0.47, -0.16), (0.54, -0.33), (0.565, -0.36), (0.575, -0.40), (0.60, -0.62), (0.67, -0.88), (0.79, -1.10), (0.93, -1.25), (1.0, -1.31), (1.015, -1.36), (0.985, -1.40),
            (0.93, -1.37), (0.80, -1.18), (0.66, -0.98), (0.56, -0.62), (0.46, -0.26), (0.0, -0.16)]
    if sides < 16:
        form = [form[i] for i in ((0, 3, 4, 5, 8, 10, 12, 13, 15, 17, 20) if sides > 12 else (0, 3, 4, 8, 10, 13, 15, 17, 20))]
    way = Vector((sin(math.radians(lean)), -sin(math.radians(tilt)), -cos(math.radians(tilt)))).normalized()
    crown = Vector((0, 0.030 * size / 0.24, high))
    o = lathe('bell', BRASS, [(r * size, z * size) for r, z in form], sides)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    for v in o.data.vertices:  # knocked about for a hundred years
        a = math.atan2(v.co.y, v.co.x)
        v.co *= 1 + 0.018 * noise.noise(Vector((cos(a) * 1.7, sin(a) * 1.7, v.co.z / size + seed)))
    inner = {i for i, v in enumerate(o.data.vertices) if False}

    def shade(co, n):
        r, z = math.hypot(co.x, co.y) / size, co.z / size
        within = n.x * co.x + n.y * co.y < 0 and z < -0.15 and r < 0.97
        if within:
            return mix(srgb('#050302'), srgb('#4a2008'), ease(-z, 0.7, 1.35) * 0.7) if clapper is not None else srgb('#050302')
        c = mix(GOLD, OLD, 0.30 + 0.9 * noise.fractal(co * 3.2 / size * 0.5 + Vector((seed, 0, 0)), 1, 2, 3))
        c = mix(c, GREEN, 0.55 * ease(noise.noise(co * 1.6 / size + Vector((0, seed, 0))), 0.12, 0.5))
        c = mix(c, PALE, 0.75 * bell(z + 1.33, 0.06) + 0.45 * bell(z + 0.37, 0.035))
        return dim(c, 0.72) if abs(z + 0.44) < 0.05 else c
    paint(o, shade)
    aim_ = way.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    o.data.transform(Matrix.Translation(crown) @ aim_)
    o.data.update()
    parts = [o]
    r = size * 0.20
    back = 0.085 * size / 0.24
    top = high * 0.60
    steps = max(9, int(turns * (8 if sides > 16 else 6)))
    coil = [Vector((0, back * 0.6, -0.10))]
    coil += [Vector((cos(a) * r, back + sin(a) * r, lerp(-0.045, top, t))) for t, a in ((i / steps, i / steps * turns * TAU + 1.2) for i in range(steps + 1))]
    coil += [Vector((0, back + r * 0.9, top + (high - top) * 0.55)), Vector((0, back + r * 0.55, high + size * 0.17)), Vector((0, crown.y + size * 0.02, high + size * 0.235)), crown - way * size * 0.11, crown]
    spring = tube('spring', BRASS, coil if sides < 16 else curve(coil, 2), wire, 5 if sides > 16 else 4 if sides > 12 else 3)
    parts.append(paint(spring, lambda co, n: mix(srgb('#c08a44'), srgb('#2c1c10'), 0.35 + 0.8 * noise.noise(co * 30))))
    parts.append(paint(ball('eye', BRASS, crown - way * size * 0.05, size * 0.11, 1), lambda co, n: GOLD))
    if clapper:
        rod = tube('rod', BRASS, [crown + way * size * 0.2, crown + way * size * 1.25], size * 0.04, 4)
        parts += [paint(rod, lambda co, n: OLD), paint(ball('tongue', BRASS, crown + way * size * 1.24, size * 0.17, 1), lambda co, n: dim(OLD, 1.5))]
    return parts, crown, way


# ================================================================ sleeves for the walls: coat after coat, sewn together
def wall_sleeve(s, tones, seed):
    """Exactly 1 m long from its shoulder (the origin). Every measure along x is meant to be stretched two to nine times:
    eight sleeves pushed into one another, buttons as narrow as threads, folds that run lengthwise."""
    N, sides = len(tones), 10
    rows, tints, flat = [], [], []
    front, up = Vector((0, -1, 0)), Vector((0, 0, 1))

    def middle(x):
        return Vector((s * x, 0.0, -0.115 * sin(math.pi * x ** 0.75) + 0.016 * sin(x * 25 + seed) * ease(x, 0, 0.1) * (1 - ease(x, 0.9, 1)) + 0.10 * x ** 3))  # it hangs, and lifts its cuff to the wall

    def ring(x, r, k, tone, sag=0.0, dark=0.0, f=None):
        row, tint = [], []
        for j in range(sides):
            a = j / sides * TAU
            fold = crest(a * 2.5 + x * 9 + seed) if f is None else f
            q = r * (1 + 0.16 * (fold - 0.55))
            p = middle(x) + front * (cos(a) * q * 0.78) + up * (sin(a) * q * 1.08)
            if sin(a) < 0:
                p.z += sin(a) * sag
            row.append(p)
            tint.append(mix(cloth(tone, clamp(k * (0.30 + 0.75 * fold)), p * 1.0), INK, dark))
        rows.append(row)
        tints.append(tint)
    ring(0.0, 0.098, 0.4, tones[0])
    for i, tone in enumerate(tones):
        x0, long = i / N, 1 / N
        if i:
            ring(x0 + long * 0.02, 0.066, 0.2, tone, 0, 0.5)
        for t, r, k, sag in ((0.14, 0.074, 0.75, 0.012), (0.34, 0.084, 1.0, 0.050), (0.60, 0.085, 0.95, 0.056), (0.81, 0.080, 0.5, 0.012)):
            ring(x0 + long * t, r, k, tone, sag)
        band = 'white' if i % 3 == 1 else ('braid' if tone == 'wine' else tone)
        ring(x0 + long * 0.835, 0.099, 1.1, band, 0, 0, 0.8)    # its cuff, turned back
        ring(x0 + long * 0.965, 0.103, 1.2, band, 0, 0, 0.9)
        if i < N - 1:
            ring(x0 + long * 0.975, 0.088, 0.1, band, 0, 0.7, 0.5)
    ring(1.0, 0.108, 1.0, 'white', 0, 0, 0.9)
    ring(0.992, 0.094, 0.2, 'white', 0, 0.6, 0.5)
    ring(0.93, 0.074, 0.0, 'black', 0, 1.0)
    parts = [grid(rows, tints, True, None, cap=True)]
    if sum(f.normal.z * f.area for f in parts[0].data.polygons if f.center.z > middle(abs(f.center.x)).z + 0.02) < 0:
        parts[0].data.flip_normals()
    # what is left of the coats these sleeves came from hangs under the seams
    for i, (x, wide, long) in enumerate(((0.08, 0.110, 0.50), (0.215, 0.090, 0.34), (0.355, 0.125, 0.62), (0.51, 0.100, 0.40), (0.645, 0.120, 0.56), (0.785, 0.080, 0.28), (0.90, 0.085, 0.42))):
        tone = tones[min(N - 1, int(x * N))]
        m = 6
        sheet_, tint = [], []
        for r in range(5):
            v = r / 4
            row, line = [], []
            for j in range(m):
                u = j / (m - 1) - 0.5
                f = crest(u * 7 + seed + i * 2 + v)
                p = middle(x + u * wide * (1 - 0.45 * v ** 2)) + Vector((0, -0.02 + 0.050 * (f - 0.5) * (0.3 + v), -0.055 - long * v * (1 + 0.16 * noise.noise(Vector((u * 5, i, seed)))) + 0.10 * u * v * (-1) ** i))
                row.append(p)
                line.append(cloth(tone, f * (0.55 + 0.4 * v), p, 0.35 * ease(v, 0.6, 1)))
            sheet_.append(row)
            tint.append(line)
        parts.append(grid(sheet_, tint, False, (s * x, 0.4, None)))
    studs = []
    for i in range(N):
        x0, long = i / N, 1 / N
        for t in (0.87, 0.93):
            for z in (0.030, -0.030):
                b = lathe('button', BRASS, [(0.013, -0.002), (0, 0.011)], 6)
                aim(b, middle(x0 + long * t) + Vector((0, -0.080, z)), (0, -1, z * 3))
                for v in b.data.vertices:
                    v.co.x = s * (x0 + long * t) + (v.co.x - s * (x0 + long * t)) * 0.30
                studs.append(paint(b, lambda co, n: mix(GOLD, OLD, 0.2 + 0.5 * noise.noise(co * 40))))
    for o in parts + studs:  # exactly one metre
        for v in o.data.vertices:
            v.co.x = s * clamp(s * v.co.x, 0.0, 1.0)
        o.data.update()
    return parts, studs


# ================================================================ building all ten
def dress(c):
    tone = {'tails': 'black', 'apron': 'black', 'page': 'wine', 'cook': 'cream'}[c.kind]
    torso(c)
    f = c.fine
    if c.kind == 'tails':
        shirt(c)
        waistcoat(c)
        lapels(c, 'satin')
        stiff_collar(c, 0.115 if f == 2 else 0.095, 0.42, 'white')
        bow(c)
        if f:
            for d in (0.20, 0.32):
                c.brass.append(button(skin(c, 0, d, 0.018, 0.45)[0], out_of(c, 0, d), 0.011))
            for d in (0.50, 0.575, 0.65, 0.725):
                c.brass.append(button(skin(c, 0.05, d, 0.022, 0.8)[0], out_of(c, 0, d), 0.011))
            for s in (-1, 1):
                for d in (0.44, 0.53, 0.62):
                    c.brass.append(button(skin(c, s * 0.80, d, 0.012)[0], out_of(c, s * 0.80, d), 0.018, sides=8))
        for s in (-1, 1):
            mid = math.pi - s * 0.52
            c.tail.append(hem_cloth(c, mid - 0.50, mid + 0.50, 0.64, 0.66 if f else 0.60, (9, 6, 5)[2 - f], (8, 6, 5)[2 - f], 'black', 0.10, 4, 0.045, 0.02, taper=lambda v: 1 - 0.45 * v ** 1.5, edge='satin'))
            c.cloth.append(patch(c, [[(s * lerp(0.50 + 0.42 * t, 1.9, u), lerp(0.60, 0.80, t) - 0.02 * u) for u in (0, 0.25, 0.6, 1)] for t in (0, 0.5, 1)], 'black', 0.024, 0.7, lambda i, j: 0.35 if j == 0 else 0.0))
    elif c.kind == 'apron':
        shirt(c, 0.22)
        stiff_collar(c, 0.075, 0.30, 'white', False)
        bib(c)
        c.front.append(hem_cloth(c, -1.12, 1.12, 0.66, 0.60, (10, 9, 6)[2 - f], (15, 13, 9)[2 - f], 'white', 0.26, 4.2, 0.050, 0.05))
        c.tail.append(hem_cloth(c, 1.15, TAU - 1.15, 0.66, 0.46, (7, 5, 4)[2 - f], (13, 11, 8)[2 - f], 'black', 0.22, 4, 0.045, 0.03))
        for s in (-1, 1):  # the strings, tied behind, one end loose
            c.tail.append(hem_cloth(c, math.pi + s * 0.12, math.pi + s * 0.34, 0.66, 0.42 + 0.1 * s, 4, 2, 'white', 0.35, 3, 0.02, 0))
    elif c.kind == 'page':
        stiff_collar(c, 0.085, 0.20, 'wine', False)
        ring = [skin(c, a, 0.0, 0.020, 0)[0] + Vector((0, 0, 0.085 * (0.80 - 0.20 * cos(a)))) for a in (lerp(0.20, TAU - 0.20, i / 16) for i in range(17))]
        c.brass.append(paint(tube('braid', BRASS, ring, 0.0065, 4), lambda co, n: GOLD))
        c.cloth.append(patch(c, [[(0.03 + 0.10 * u, d) for u in (0, 0.5, 1)] for d in (lerp(0.03, 0.80, i / 12) for i in range(13))], 'wine', 0.010, 0.8, lambda i, j: (0.6, 0.2, -0.4)[j]))  # buttoned over
        for i in range(8):
            d = lerp(0.10, 0.74, i / 7)
            wide = three([(0.10, 0.62), (0.25, 0.88), (0.66, 0.55), (0.8, 0.52)], d)[0]
            c.brass.append(button(skin(c, 0.03, d, 0.016, 0.8)[0], out_of(c, 0.03, d), 0.0165, sides=7))
            for s in (-1, 1):
                c.brass.append(button(skin(c, s * wide, d - 0.02, 0.010)[0], out_of(c, s * wide, d), 0.0155, sides=5))
                c.cloth.append(patch(c, [[(s * lerp(0.09, wide - 0.05, u), d - 0.02 * u + q + 0.012 * sin(u * math.pi)) for u in (0, 0.33, 0.66, 1)] for q in (-0.0075, 0.0, 0.0075)], 'braid', 0.008, 0.9, lambda i, j: (-0.2, 0.5, -0.2)[i], lift=lambda i, j: 0.006 if i == 1 else 0))
        for s in (-1, 1):  # epaulettes with a short fringe
            path = [(s * lerp(1.25, 1.52, t), lerp(0.075, 0.205, t)) for t in (0, 0.33, 0.66, 1)]
            c.cloth.append(patch(c, [[(a + s * 0.0, d) for a, d in path], [(a + 0.24, d) for a, d in path], [(a - 0.24, d) for a, d in path]][1:] and [[(a + q, d) for a, d in path] for q in (-0.26, -0.13, 0, 0.13, 0.26)], 'braid', 0.018, 0.4, lambda i, j: 0.2 if i % 2 else 0.45))
            end = skin(c, s * 1.54, 0.21, 0.020)[0]
            fringe = [(end + Vector((s * 0.006 * abs(cos(q)), lerp(-0.055, 0.055, i / 8), 0.004)), Vector((s * 0.014, 0, -0.052 - 0.008 * (i % 2))), 0.0085) for i, q in ((i, i * 0.7) for i in range(9))]
            c.cloth.append(spikes('fringe', CLOTH, fringe, TONES['braid'][2], TONES['braid'][0]))
        for i, s in enumerate((-1, 1)):
            c.front.append(hem_cloth(c, s * 0.03, s * 1.42, 0.70, 0.44, 8, 9, 'wine', 0.36, 3.6, 0.045, 0.02, drop=lambda u: 0.05 * u, edge='braid'))
        c.cloth.append(hem_cloth(c, 1.40, TAU - 1.40, 0.70, 0.44, 7, 13, 'wine', 0.36, 3.6, 0.045, 0.02, edge='braid'))
    elif c.kind == 'cook':
        stiff_collar(c, 0.060, 0.36, 'cream', True)
        c.cloth.append(patch(c, [[(lerp(-0.72, 0.40, u) + 0.12 * (1 - t), lerp(0.03, 0.66, t)) for u in (0, 0.03, 0.35, 0.7, 1)] for t in (i / 9 for i in range(10))], 'cream', 0.012, 0.9, lambda i, j: (-0.7, 0.5, 0.12, 0.1, -0.3)[j], lift=lambda i, j: (-0.010, 0.010, 0.006, 0.004, -0.006)[j]))
        for i in range(5):
            for a in (-0.52, 0.30):
                d = lerp(0.13, 0.60, i / 4)
                c.cloth.append(button(skin(c, a, d, 0.020, 0.9)[0], out_of(c, a, d), 0.0165, CLOTH, srgb('#1c1410')))
        rag = [[(lerp(-0.95, 0.95, j / 8), 0.0 + (0.20 * (1 - abs(j / 4 - 1)) ** 1.3 + 0.012) * v) for j in range(9)] for v in (0, 0.5, 1)]
        c.cloth.append(patch(c, rag, 'wine', 0.020, 0.5, lambda i, j: 0.35 * (-1) ** (i + j), lift=lambda i, j: (0, 0.022, 0.004)[i]))
        c.front.append(hem_cloth(c, -1.05, 1.05, 0.67, 0.56, 8, 12, 'white', 0.24, 4.4, 0.048, 0.05, dirt=0.75))
        c.cloth.append(patch(c, [[(lerp(-1.6, 1.6, j / 12), 0.660 + dz) for j in range(13)] for dz in (-0.022, 0.0, 0.028)], 'white', 0.020, 0.6, lambda i, j: (0.1, 0.5, -0.3)[i]))
        c.tail.append(hem_cloth(c, 1.0, TAU - 1.0, 0.70, 0.24, 4, 12, 'cream', 0.25, 4, 0.035, 0.02))
    # arms
    for s in (-1, 1):
        joint = skin(c, s * math.pi / 2, 0.215, -0.045, 0)[0]
        c.joint = getattr(c, 'joint', {})
        c.joint[s] = joint
        outer = s == (-1 if c.x < COATS[pair_of(c)].x else 1)
        r = 0.098 * c.w / 0.30
        if c.row == 0 and outer:  # the stump that the long sleeve is sewn to
            end = SHOULDER[s]
            pts = [joint + Vector((-s * 0.05, 0, 0.0)), joint.lerp(end, 0.45) + Vector((0, 0, 0.022)), end - Vector((s * 0.004, 0, 0))]
            path = even(pts, 8)
            c.cloth.append(limb('stump', CLOTH, path, lambda t, a: tuple(q * (1 + 0.12 * (crest(t * 11 + sin(a)) - 0.5)) for q in (lerp(r * 1.08, 0.100, t), lerp(r * 0.92, 0.092, t))), lambda t, a, p: cloth(tone, 0.15 + 0.7 * crest(t * 11 + sin(a)), p), 12, ref=(0, 0, 1), caps=(True, False)))
            for v in c.cloth[-1].data.vertices:  # the long sleeve takes over at exactly one metre
                v.co.x = clamp(v.co.x, -1.0, 1.0)
        elif c.row == 0 or outer:
            down = 0.66 * c.k ** 0.5
            pts = [joint + Vector((-s * 0.03, 0, 0.03)), joint + Vector((s * 0.030, 0.0, -0.07)), joint + Vector((s * 0.040, 0.035, -down * 0.5)), joint + Vector((s * 0.010, -0.175, -down * 0.82))]
            if c.key == 'a':  # two parts, so that the lower half comes later still
                upper_, spare_ = arm(c, s, [pts[0], pts[1], pts[2]], r, r * 0.80, tone, None, n=9)
                bpy.data.objects.remove(spare_)
                c.arms.append(upper_)
                c.fore = arm(c, s, [pts[2] + Vector((0, 0.0, 0.03)), pts[2].lerp(pts[3], 0.5) + Vector((s * 0.006, 0.018, -0.018)), pts[3]], r * 0.83, r * 0.72, tone, 'white', n=9)
                c.elbow = pts[2]
                for i in range(3):
                    c.fore.append(button(pts[3] + Vector((-0.074 + 0.0 * i, -0.02 + 0.026 * i - 0.02, 0.035)), (-1, -0.5, 0), 0.010))
            else:
                c.arms += arm(c, s, pts, r, r * 0.74, tone, 'braid' if c.kind == 'page' else 'white')
    if c.row:  # the other arm is buttoned to the neighbour's
        mate = COATS[pair_of(c)]
        s = 1 if c.x < mate.x else -1
        if s > 0:
            c.linked = mate


def pair_of(c):
    return next(k for k, o in COATS.items() if o.row == c.row and o is not c)


def garland(left, right):
    """The inner sleeves of a pair, cuff buttoned to cuff, hanging between them."""
    a, b = left.joint[1], right.joint[-1]
    mid = a.lerp(b, 0.5) + Vector((0, -0.10, -0.40))
    out = []
    for c, p, s in ((left, a, 1), (right, b, -1)):
        tone = {'cook': 'cream', 'page': 'wine'}.get(c.kind, 'black')
        end = mid + Vector((-s * 0.035, 0, 0.01))
        out += arm(c, s, [p + Vector((-s * 0.03, 0, 0.02)), p + Vector((s * 0.03, -0.03, -0.13)), p.lerp(end, 0.55) + Vector((-s * 0.02, -0.02, -0.12)), end], 0.094, 0.066, tone, 'white', n=(11, 7, 5)[2 - c.fine])
    out.append(button(mid + Vector((0, -0.060, 0.0)), (0, -1, 0.1), 0.016, CLOTH, GOLD))
    return out


for c_ in COATS.values():
    dress(c_)
for l, r in (('c', 'd'), ('e', 'f'), ('g', 'h'), ('i', 'j')):
    COATS[l].link = garland(COATS[l], COATS[r])
# the front pair: a strip of button band holds the butler to the page
p0, p1 = skin(A, 0.98, 0.56, 0.012)[0], skin(B, -0.95, 0.50, 0.012)[0]
rows_, tints_ = [], []
for q_ in (-0.030, -0.010, 0.010, 0.030):
    line_ = [p0.lerp(p1, t) + Vector((0, -0.055 * sin(math.pi * t), -0.085 * sin(math.pi * t) + q_ * (1 + 0.3 * sin(t * 9)))) for t in (i / 10 for i in range(11))]
    rows_.append(line_)
    tints_.append([cloth('wine' if i > 4 else 'satin', 0.35 + 0.5 * crest(i * 0.9 + q_ * 30), p) for i, p in enumerate(line_)])
A.link = [grid(rows_, tints_, False, (0.05, 0.5, None))]
for t_ in (0.10, 0.30, 0.50, 0.70, 0.90):
    A.link.append(button(p0.lerp(p1, t_) + Vector((0, -0.055 * sin(math.pi * t_) - 0.006, -0.085 * sin(math.pi * t_))), (0, -1, 0), 0.0150, CLOTH, GOLD))

LEGS = {}
for r_ in range(5):
    for s_, side_ in ((-1, 'l'), (1, 'r')):
        got = [leg(c_, s_) for c_ in COATS.values() if c_.row == r_]
        LEGS[r_, side_] = [sum((g[i] for g in got), []) for i in range(3)]

BELLS = {}
big, CROWN, WAY = call_bell(0.235, 47, 0.405, 28, 3.2, 0.0105, 1.0, clapper=False, lean=5)
for key_, size_, tilt_, high_, lean_ in (('b', 0.128, 52, 0.250, -9), ('c', 0.140, 44, 0.300, 12), ('d', 0.132, 55, 0.270, -6), ('e', 0.140, 48, 0.290, 8), ('f', 0.125, 56, 0.300, -14), ('g', 0.135, 46, 0.310, 10), ('h', 0.140, 52, 0.260, -8), ('i', 0.130, 50, 0.250, 6), ('j', 0.140, 45, 0.290, -10)):
    BELLS[key_] = call_bell(size_, tilt_, high_, 14 if key_ in 'bcd' else 9, 2.6 if key_ in 'bcd' else 2.1, 0.0085, COATS[key_].seed, True, lean_)[0]
for key_, parts_ in {**BELLS, 'a': big}.items():
    c_ = COATS[key_]
    move(parts_, Matrix.Translation((c_.x, c_.y - 0.050, c_.H)))
HEAD = Vector((A.x, A.y - 0.050, A.H))
HANG = HEAD + CROWN + WAY * 0.045
# the clapper: an ember with a burnt crust
rod_ = paint(tube('rod', BRASS, [HANG, HANG + WAY * 0.215], 0.0085, 6), lambda co, n: mix(srgb('#2a1a10'), srgb('#a04812'), ease((co - HANG).dot(WAY), 0.08, 0.2)))
EMBER = HANG + WAY * 0.245
ember = ball('ember', GLOW, EMBER, (0.047, 0.047, 0.052), 2)
crust = ball('crust', BRASS, EMBER, (0.052, 0.052, 0.057), 2)
bm_ = bmesh.new()
bm_.from_mesh(crust.data)
bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if noise.noise((f.calc_center_median() - EMBER) * 34 + Vector((5, 1, 2))) < 0.13], context='FACES')
bm_.to_mesh(crust.data)
bm_.free()
dye(crust, srgb('#0c0605'))
loop_ = paint(tube('loop', BRASS, [HANG + Vector((0.012 * cos(a), 0, 0.012 * sin(a))) for a in (k / 7 * TAU for k in range(7))], 0.004, 4, closed=True), lambda co, n: OLD)

long_l, studs_l = wall_sleeve(-1, ['black', 'black', 'cream', 'black', 'black', 'wine', 'black'], 1.0)
long_r, studs_r = wall_sleeve(1, ['wine', 'black', 'black', 'black', 'cream', 'black', 'black'], 4.0)
for s_, parts_ in ((-1, long_l + studs_l), (1, long_r + studs_r)):
    bake_ao(parts_, 12, 0.10, 0.45, 1.0)
    move(parts_, Matrix.Translation(SHOULDER[s_]))

# ---------------------------------------------------------------- shadows in the folds
for c_ in COATS.values():
    own = c_.cloth + c_.brass + c_.front + c_.tail + c_.arms + getattr(c_, 'fore', []) + (big if c_ is A else BELLS[c_.key])
    bake_ao(own, (20, 16, 12)[2 - c_.fine], 0.20, 0.30, 1.1)
for c_ in COATS.values():
    if c_.link:
        bake_ao(c_.link, 12, 0.12, 0.4, 1.0)
for parts_ in LEGS.values():
    bake_ao(parts_[0] + parts_[1] + parts_[2], 12, 0.16, 0.35, 1.0)
bake_ao([rod_, crust, loop_, ember], 8, 0.02, 0.8, 1.0)

# ================================================================ nodes: everything lies directly in `body`
"""A unit is what stands up and falls down as one: butler, page, two in the second pair, then whole pairs."""
UNITS = {'a': [A], 'b': [B], 'c': [C], 'd': [D], '3': [COATS['e'], COATS['f']], '4': [COATS['g'], COATS['h']], '5': [COATS['i'], COATS['j']]}
ROW_OF = {'a': 0, 'b': 0, 'c': 1, 'd': 1, '3': 2, '4': 3, '5': 4}
WHERE, PARTS_OF = {}, {}


def middle_of(points):
    return sum((Vector(p) for p in points), Vector()) / len(points)


node('body', (0, 0, 0), [])
for u_, coats_ in UNITS.items():
    if u_ in '345':  # only their fronts are ever seen: tails stay with the coats, garlands swing with the arms
        for c_ in coats_:
            c_.cloth, c_.tail, c_.arms, c_.link = c_.cloth + c_.tail, [], c_.arms + c_.link, []
    WHERE[u_] = Vector((middle_of([(c.x, 0, 0) for c in coats_]).x, coats_[0].y, HIP))
    node(f'cloth_{u_}', WHERE[u_], sum((c.cloth + c.brass for c in coats_), []), 'body')
    hang_ = PARTS_OF[u_] = {}

    def part(name, at, objs, kind):
        node(name, at, objs, 'body')
        hang_[name] = Vector(at), kind
    waist_ = middle_of([(c.x, c.y, c.waist()) for c in coats_])
    if u_ == 'b':
        for s_, o_ in zip((-1, 1), B.front):
            part('front_b_' + ('l' if s_ < 0 else 'r'), (B.x + s_ * 0.13, B.y - 0.10, B.waist() - 0.02), [o_], 'front_' + ('l' if s_ < 0 else 'r'))
    elif any(c.front for c in coats_):
        part(f'front_{u_}', waist_ + Vector((0, -0.12, 0)), sum((c.front for c in coats_), []), 'front')
    if any(c.tail for c in coats_):
        part(f'tail_{u_}', waist_ + Vector((0, 0.12, 0)), sum((c.tail for c in coats_), []), 'tail')
    if u_ in 'abcd':
        s_ = 1 if u_ == 'a' else -1 if u_ in 'bc' else 1
        part(f'arm_{u_}', coats_[0].joint[s_], coats_[0].arms, 'arm')
    else:
        l_, r_ = coats_
        part(f'arm_{u_}', middle_of([l_.joint[-1], r_.joint[1]]), l_.arms + r_.arms, 'arm')
    if coats_[0].link:
        l_ = coats_[0]
        r_ = COATS[pair_of(l_)]
        at_ = middle_of([p0, p1]) if u_ == 'a' else middle_of([l_.joint[1], r_.joint[-1]])
        part(f'link_{u_}', at_, l_.link, 'link')
node('fore_a', A.elbow, A.fore, 'body')
PARTS_OF['a']['fore_a'] = A.elbow, 'fore'
RINGS = {}  # bell node: (unit, pivot)
node('head', HEAD, big, 'body')
RINGS['head'] = 'a', HEAD
node('clapper', HANG, [rod_, loop_, crust, ember], 'head')
for key_, parts_ in BELLS.items():
    c_ = COATS[key_]
    at_ = Vector((c_.x, c_.y - 0.050, c_.H))
    node(f'bell_{key_}', at_, parts_, 'body')
    RINGS[f'bell_{key_}'] = next(u for u, cs in UNITS.items() if c_ in cs), at_
for s_, side_, parts_ in ((-1, 'left', long_l + studs_l), (1, 'right', long_r + studs_r)):
    node(f'arm_{side_}', SHOULDER[s_], [], 'body')          # moves
    node(f'sleeve_{side_}', SHOULDER[s_], parts_, f'arm_{side_}')  # belongs to the game
for (r_, side_), (thigh_, shin_, shoe_) in LEGS.items():
    y_ = ROW[r_]
    node(f'thigh_{r_ + 1}{side_}', (0, y_, HIP), thigh_, 'body')
    node(f'shin_{r_ + 1}{side_}', (0, y_ + KNEE[0], KNEE[1]), shin_, f'thigh_{r_ + 1}{side_}')
    node(f'foot_{r_ + 1}{side_}', (0, y_ + ANKLE[0], ANKLE[1]), shoe_, f'shin_{r_ + 1}{side_}')
POINTS = {}
for o_ in bpy.data.objects:
    if o_.type == 'MESH':
        co_ = np.empty(len(o_.data.vertices) * 3, np.float32)
        o_.data.vertices.foreach_get('co', co_)
        POINTS[o_.parent.name] = co_.reshape(-1, 3)

# ================================================================ movement
L1, L2 = math.hypot(KNEE[0], HIP - KNEE[1]), math.hypot(KNEE[0] - ANKLE[0], KNEE[1] - ANKLE[1])
F1, F2 = math.atan2(KNEE[1] - HIP, KNEE[0]), math.atan2(ANKLE[1] - KNEE[1], ANKLE[0] - KNEE[0])
STRIDE, SECONDS, STAND = 5.2, 0.8, 0.25  # six of the 24 pictures: both ends of a step fall on a key
short, LENGTH = {}, {}


def spin(p, deg):
    a = math.radians(deg)
    return p[0] * cos(a) - p[1] * sin(a), p[0] * sin(a) + p[1] * cos(a)


ROLL = math.degrees(math.atan2(SHOE_TIP.z - SHOE_BALL.z, SHOE_BALL.y - SHOE_TIP.y))


def on_floor(y, pitch):
    """Ankle (y, z) of a shoe whose flat place is y, rolled back on its heel (pitch < 0) or forward over its toe."""
    e = SHOE_BACK if pitch < 0 else SHOE_BALL
    q = spin((e.y, e.z), min(pitch, ROLL))
    y, z = y + e.y - q[0], -q[1]
    if pitch > ROLL:
        a, b = spin((SHOE_TIP.y, SHOE_TIP.z), ROLL), spin((SHOE_TIP.y, SHOE_TIP.z), pitch)
        y, z = y + a[0] - b[0], z + a[1] - b[1]
    return y, z, pitch


def stride(phase, first=-0.60, lift=0.15, strike=20, push=52):
    """One shoe of the march. While it stands, the floor carries it back at exactly the speed of the game."""
    phase %= 1.0

    def standing(u):
        pitch = -strike * max(0.0, 1 - u / 0.16) if u < 0.16 else push * ((u - 0.42) / 0.58) ** 1.4 if u > 0.42 else 0.0
        return on_floor(first + STRIDE * STAND * u, pitch)
    if phase <= STAND:
        return standing(phase / STAND)
    k = (phase - STAND) / (1 - STAND)
    (py, pz, a), (qy, qz, b) = standing(1.0), standing(0.0)
    drift = STRIDE * (1 - STAND) * 0.55
    h = (2 * k ** 3 - 3 * k * k + 1, k ** 3 - 2 * k * k + k, 3 * k * k - 2 * k ** 3, k ** 3 - k * k)
    y = h[0] * py + h[1] * drift + h[2] * qy + h[3] * drift
    pitch = lerp(a, b, ease(k, 0.0, 0.80)) + 10 * sin(math.pi * k) * (1 - k)
    z = lerp(pz, qz, ease(k)) + lift * sin(math.pi * k ** 0.80) ** 1.2 + 0.05 * bell(k - 0.80, 0.11)
    lowest = min(z + spin((e.y, e.z), pitch)[1] for e in (SHOE_BACK, SHOE_BALL, SHOE_TIP))
    return y, z + max(0, 0.035 * sin(math.pi * k) ** 0.5 - lowest), pitch


def bend(hip, foot, label=''):
    """Angles of thigh, shin and shoe about x. hip and foot are offsets from the row (y, z)."""
    dy, dz = foot[0] - hip[0], foot[1] - hip[1]
    far = math.hypot(dy, dz)
    top = (L1 + L2) * 0.9995
    if far > top:
        short[label] = max(short.get(label, 0), far - top)
    d = clamp(far, abs(L1 - L2) * 1.02 + 1e-4, top)
    way = math.atan2(dz, dy)
    a = math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
    one = way - a                                 # the knee goes forward, which is -y
    ky, kz = hip[0] + L1 * cos(one), hip[1] + L1 * sin(one)
    ey, ez = hip[0] + d * cos(way), hip[1] + d * sin(way)
    two = math.atan2(ez - kz, ey - ky)
    t1, t2 = math.degrees(one - F1), math.degrees(two - F2)
    t1, t2 = (t1 + 180) % 360 - 180, (t2 + 180) % 360 - 180
    return t1, t2


STILL = dict(o=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1), lie=(0,))
STANDS = (ANKLE[0], ANKLE[1], 0.0)


def rest():
    """Everybody at attention."""
    return {'body': Vector((0, 0, 0)), 'units': {u: dict(STILL) for u in UNITS}, 'rows': [dict(o=(0, 0, 0), l=STANDS, r=STANDS) for _ in ROW], 'long': {s: dict(o=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1)) for s in (-1, 1)}}


def matrix(u, state):
    q = state['units'][u]
    return Matrix.Translation(WHERE[u] + Vector(q['o'])) @ turned(q['r']).to_4x4() @ Matrix.Diagonal((*q['s'], 1))


HZ = 240
SWING = {  # hanging things: length, damping, how far the wind of the march presses them back
    'arm': (0.50, 0.20, 9), 'fore': (0.26, 0.16, 6), 'tail': (0.55, 0.24, 13), 'front': (0.42, 0.26, 7), 'front_l': (0.36, 0.26, 7), 'front_r': (0.40, 0.24, 7), 'link': (0.40, 0.15, 10)}
NOD = {n: (w, z) for n, w, z in (('head', 11.5, 0.17), ('bell_b', 16.5, 0.13), ('bell_c', 14.0, 0.15), ('bell_d', 15.2, 0.12), ('bell_e', 13.4, 0.14), ('bell_f', 17.0, 0.13), ('bell_g', 14.6, 0.12), ('bell_h', 13.8, 0.15), ('bell_i', 16.0, 0.14), ('bell_j', 14.3, 0.12))}


def follow(prim, seconds, loop, wind=0.0, kicks=(), nod=1.0, start=None):
    """Runs the pendulums. Gives for every picture {name: (angle about x, angle about y)}.

    kicks: [(bell, seconds, push about x, push about y)], in degrees per second."""
    count, step = round(seconds * HZ), 1 / HZ
    track = {u: [] for u in UNITS}
    wide = 6
    for i in range(-wide, count + wide + 1):
        t = i * step
        state = prim(t % seconds if loop else clamp(t, 0, seconds))
        for u in UNITS:
            track[u].append(np.array(state['body'] + (matrix(u, state) @ Vector((0, 0, 0.55)))))
    push = {}
    for u, line in track.items():
        line = np.array(line)
        push[u] = (line[2 * wide:] - 2 * line[wide:-wide] + line[:-2 * wide]) / (wide * step) ** 2
    frames = round(seconds * moves.FPS)
    out = [dict() for _ in range(frames + 1)]
    shots = {round(k * count / frames): k for k in range(frames + 1)}
    jobs = [(n, u, kind, None) for u, parts in PARTS_OF.items() for n, (_, kind) in parts.items()] + [(n, u, 'bell', NOD[n]) for n, (u, _) in RINGS.items()] + [('clapper', 'a', 'clapper', None)]
    for name, u, kind, tune in jobs:
        x = y = vx = vy = 0.0
        if start and name in start:
            x, y = (math.radians(v) for v in start[name])
        hits = [(round(t * HZ), math.radians(a), math.radians(b)) for n, t, a, b in kicks if n == name]
        if kind not in ('bell', 'clapper'):
            long, damp, blown = SWING[kind]
            long *= 1 + 0.10 * sin(hash_(name))
            blown = math.radians(blown) * wind
        for lap in range(7 if loop else 1):
            for i in range(count + 1):
                if i in shots and (not loop or lap == 6):
                    out[shots[i]][name] = math.degrees(x), math.degrees(y)
                if i == count:
                    break
                ax, ay, az = push[u][i]
                for when, a, b in hits:
                    if when == i:
                        vx, vy = vx + a, vy + b
                if kind == 'bell':
                    w, z = tune
                    fx = -w * w * x - 2 * z * w * vx + nod * (0.55 * clamp(az, -14, 26) + 0.30 * clamp(-ay, -14, 14)) * -1 * -1
                    fy = -w * w * y - 2 * z * w * vy + nod * 1.6 * ax
                elif kind == 'clapper':
                    g = max(1.5, 9.81 + 0.5 * az) / 0.17
                    fx = -g * sin(x) - 2 * 0.10 * 7.6 * vx - 1.6 * clamp(ay, -12, 12) + 0.8 * clamp(az, -12, 20)
                    fy = -g * sin(y) - 2 * 0.10 * 7.6 * vy + 5.0 * ax
                else:
                    g = max(0.6, 9.81 + az * 0.6)
                    w = math.sqrt(9.81 / long)
                    fx = -(g * sin(x - blown) + 0.8 * clamp(ay, -16, 16) * cos(x)) / long - 2 * damp * w * vx
                    fy = -(g * sin(y) - ax * cos(y)) / long - 2 * damp * w * vy
                    if az < -4:  # falling: the air gets under it
                        fx += (22 if kind == 'tail' else -22) * clamp(-(az + 4) / 6)
                vx, vy = vx + fx * step, vy + fy * step
                x, y = x + vx * step, y + vy * step
                x, y = clamp(x, -1.5, 1.5), clamp(y, -0.8, 0.8)
    return out


def hash_(name):
    return sum(ord(ch) * (i + 3) for i, ch in enumerate(name)) % 97


# how each thing lies when nobody holds it up: turn about x, y, z
LIES = {'front': (-83, 0, 8), 'front_l': (-80, 0, 24), 'front_r': (-78, 0, -20), 'tail': (80, 0, -10), 'arm': (-72, 0, 28), 'fore': (-60, 0, 40), 'link': (-76, 0, 0)}
TUMBLED = {'head': (58, 26, 20), 'bell_b': (70, -60, -40), 'bell_c': (64, 50, 60), 'bell_d': (80, -30, 10), 'bell_e': (60, -56, 30), 'bell_f': (75, 40, -50), 'bell_g': (66, 62, 20), 'bell_h': (84, -20, -30), 'bell_i': (60, -48, 60), 'bell_j': (78, 44, 0)}


def settle(name, at, turn, size=(1, 1, 1), floor=0.006):
    """Lifts a thing until none of it is in the floor."""
    p = (POINTS[name] * np.array(size)) @ np.array(turned(turn)).T
    return Vector((at.x, at.y, max(at.z, floor - float(p[:, 2].min()))))


def pose(state, swing, angles, ground=False, over=None):
    """One picture: settings and pendulums to node poses."""
    out = {'body': {'l': tuple(state['body'])}}
    over = over or {}
    thigh = []
    for r, q in enumerate(state['rows']):
        pair = []
        for side in 'lr':
            foot = q[side]
            hip = q['o'][1], HIP + q['o'][2]
            t1, t2 = bend(hip, (foot[0] - state['body'].y, foot[1] - state['body'].z), f'{r + 1}{side}')
            out[f'thigh_{r + 1}{side}'] = {'r': (t1, 0, 0), 'l': tuple(q['o'])}
            out[f'shin_{r + 1}{side}'] = {'r': (t2 - t1, 0, 0)}
            out[f'foot_{r + 1}{side}'] = {'r': (foot[2] - t2, 0, 0)}
            pair.append(math.degrees(math.atan2(-(hip[0] + L1 * cos(math.radians(t1) + F1)) + hip[0], -L1 * sin(math.radians(t1) + F1))))  # how far forward the thigh points
        thigh.append(pair)
    for u, coats in UNITS.items():
        q, m = state['units'][u], matrix(u, state)
        turn = turned(q['r'])
        lie, s = q['lie'][0], q['s']
        sag = swing.get('slump_' + u, 0.0)
        size = (s[0] * (1 + 0.5 * sag), s[1] * (1 + 0.5 * sag), s[2] * (1 - sag))
        at = WHERE[u] + Vector(q['o'])
        if ground:
            at = settle(f'cloth_{u}', at, q['r'], size)
        out[f'cloth_{u}'] = {'l': tuple(at - WHERE[u]), 'r': q['r'], 's': size}
        l, r = thigh[ROW_OF[u]]
        wide = lerp(1, 0.85 + 0.15 * s[0], 1)
        for name, (pivot_, kind) in PARTS_OF[u].items():
            x, y = swing[name]
            if kind.startswith('front'):
                ahead = max(l, r) if kind == 'front' else l if kind == 'front_l' else r
                lift = 8 * math.log(1 + math.exp(clamp((ahead - 6) / 8, -8, 9)))     # the knee throws it up
                x = min(x, -0.82 * lift) - 1.5 * math.log(1 + math.exp(-abs(x + 0.82 * lift) / 3))
            elif kind == 'tail':
                behind = max(0, -min(l, r) - 8)
                x = max(x, 0.55 * behind)
            place = m @ (pivot_ - WHERE[u]) if not ground else Matrix.Translation(at) @ turn.to_4x4() @ Matrix.Diagonal((*size, 1)) @ (pivot_ - WHERE[u])
            if name == 'fore_a':
                up = out['arm_a']
                place = PARTS_OF['a']['arm_a'][0] + Vector(up['l']) + turned(up['r']) @ (A.elbow - PARTS_OF['a']['arm_a'][0])
            a = LIES[kind]
            t = tuple(lerp(v, w, lie) for v, w in zip((x, y, q['r'][2]), (a[0], a[1], a[2] + 14 * sin(hash_(name)))))
            sz = (wide, 1, 1)
            if ground:
                place = settle(name, place, t, sz)
            out[name] = {'l': tuple(place - pivot_), 'r': t, 's': sz}
    for name, (u, pivot_) in RINGS.items():
        q = state['units'][u]
        lie = q['lie'][0]
        m = out[f'cloth_{u}']
        place = Matrix.Translation(WHERE[u] + Vector(m['l'])) @ turned(m['r']).to_4x4() @ Matrix.Diagonal((*m['s'], 1)) @ (pivot_ - WHERE[u])
        x, y = swing[name]
        t = angles(name, turned(q['r']) @ turned((x, y, 0)))
        if lie:
            t = tuple(lerp(v, w, ease(lie)) for v, w in zip(t, TUMBLED[name]))
        if ground:
            place = settle(name, place, t)
        out[name] = {'l': tuple(place - pivot_), 'r': t}
    x, y = swing['clapper']
    out['clapper'] = {'r': (x, y, 0)}
    for s, side, u in ((-1, 'left', 'a'), (1, 'right', 'b')):
        q = state['long'][s]
        m = out[f'cloth_{u}']
        place = Matrix.Translation(WHERE[u] + Vector(m['l'])) @ turned(m['r']).to_4x4() @ Matrix.Diagonal((*m['s'], 1)) @ (SHOULDER[s] - WHERE[u])
        out[f'arm_{side}'] = {'l': tuple(place - SHOULDER[s] + Vector(q['o'])), 'r': q['r'], 's': q['s']}
    for name, change in over.items():
        out[name] = {**out.get(name, {}), **change}
    return out


def slump(prim, seconds, loop, count, power=0.0016):
    """The coats themselves sink a little after every hard step, and come back."""
    n, step, x, v, line = round(seconds * HZ), 1 / HZ, 0.0, 0.0, []
    z = [prim(((i * step) % seconds) if loop else clamp(i * step, 0, seconds))['body'].z for i in range(-6, n + 7)]
    a = [(z[i + 12] - 2 * z[i + 6] + z[i]) / (6 * step) ** 2 for i in range(n + 1)]
    shots = {round(k * n / count) for k in range(count + 1)}
    for lap in range(6 if loop else 1):
        for i in range(n + 1):
            if i in shots and (not loop or lap == 5):
                line.append(x)
            if i < n:
                v += (-17 ** 2 * x - 2 * 0.28 * 17 * v + 17 ** 2 * power * clamp(a[i], -12, 25)) * step
                x += v * step
    return line


def make(stage, name, seconds, prim, loop=False, wind=0.0, kicks=(), nod=1.0, ground=False, over=None, start=None, fit=None):
    short.clear()
    frames = round(seconds * moves.FPS)
    swing = follow(prim, seconds, loop, wind, kicks, nod, start)
    sag = slump(prim, seconds, loop, frames)
    for i, s in enumerate(swing):
        for u in UNITS:
            s['slump_' + u] = sag[i] * (1 + 0.25 * sin(hash_(u + 'x')))
        if fit:
            fit(i / frames * seconds, s)
    if loop:
        for k in swing[0]:
            swing[-1][k] = swing[0][k]
    angles = Angles()
    # 0.85 s is twenty-five and a half pictures: it is made of 26, and slim() gives every clip its exact length
    LENGTH[name] = seconds
    times = [i / frames * seconds for i in range(frames + 1)]
    stage.clip(name, [(i / moves.FPS, pose(prim(t % seconds if loop else t), swing[i], angles, ground, over(t) if over else None)) for i, t in enumerate(times)])
    tops = {n: round(max(abs(s[n][0]) for s in swing)) for n in ('head', 'bell_b', 'bell_e', 'arm_a', 'fore_a', 'tail_a', 'front_c', 'link_c', 'clapper')}
    print('CLIP', name, f'{seconds} s', 'widest swings', tops, 'out of reach', {k: f'{v * 100:.1f} cm' for k, v in short.items()})


def bob(u, deep=0.060):
    """The height of the hips in one step (u from 0 to 1, the shoe comes down at 0): it drops hard and climbs slowly."""
    a = TAU * (u - 0.17)
    return -deep * (cos(a) + 0.34 * cos(2 * a + 0.35) + 0.10 * cos(3 * a + 0.6))


def march(t):
    p = t / SECONDS
    a, u = p * TAU, (2 * p) % 1.0
    out = rest()
    z = bob(u) - 0.050
    out['body'] = Vector((-0.030 * cos(a - 0.65), 0.020 * sin(TAU * (u - 0.05)), z))
    l, r = stride(p), stride(p + 0.5)
    for q in out['rows']:
        q['l'], q['r'] = l, r
    for i, (n, q) in enumerate(out['units'].items()):
        k = sin(hash_(n))
        late = 0.35 + 0.15 * k
        q['r'] = (7.0 + 3.2 * cos(2 * (a - late) - 0.9) + 1.2 * k, 2.6 * cos(a - 0.5 - late) + 1.5 * k, -(6.5 + k) * sin(a - 0.35 - 0.4 * late))
    for s, q in out['long'].items():
        q['r'] = (5 * sin(2 * a - 1.2 + s), s * (1.0 + 1.5 * sin(2 * a - 1.9)), s * -1.0 * (1.2 * sin(2 * a - 0.7) - 2.5))
    return out


def on_the_spot(t):
    """Four steps in front of a shut door; left hand, right hand, both. Then it waits for an answer."""
    p = t / SECONDS
    a, u = p * TAU, (2 * p) % 1.0
    out = rest()
    out['body'] = Vector((-0.022 * cos(a - 0.65), 0.0, bob(u, 0.036) - 0.034))
    for q in out['rows']:
        for side, shift in (('l', 0.0), ('r', 0.5)):
            k = (p + shift) % 1.0
            up = 0.0 if k < 0.50 else sin(math.pi * ((k - 0.50) / 0.50) ** 1.35)
            q[side] = (ANKLE[0] - 0.10 * up, ANKLE[1] + 0.200 * up, 16 * up * (1 - 0.6 * ease(k, 0.8, 1.0)))
    hit = lambda when, wide=0.075: bell((t - when + 0.8) % 1.6 - 0.8, wide)
    lean = 5 * hit(0.22) + 5 * hit(0.62) + 11 * hit(1.04)
    for n, q in out['units'].items():
        k = sin(hash_(n))
        front = {0: 1.0, 1: 0.55}.get(ROW_OF[n], 0.25)
        turn = (-9 * hit(0.22) + 9 * hit(0.62)) * front
        q['r'] = (3.5 + 1.5 * cos(2 * a - 1.4) + k + lean * front, 1.6 * cos(a - 0.7) + k, turn - 3 * sin(a - 0.4))
        q['o'] = (0, -0.05 * lean / 11 * front, 0)
    for s, q in out['long'].items():
        mine = 0.22 if s < 0 else 0.62
        blow = max(hit(mine, 0.060), hit(1.04, 0.060))
        back = max(bell((t - mine + 0.15 + 0.8) % 1.6 - 0.8, 0.10), bell((t - 1.04 + 0.19 + 0.8) % 1.6 - 0.8, 0.12))
        yaw = 46 - 26 * back * (1 - blow) + 34 * blow
        q['r'] = (0, s * (4 * sin(a) + 16 * back * (1 - blow) - 5 * blow), -s * yaw)
    return out


# ---------------------------------------------------------------- up from the floor, and down again
HEAP = {'o': (0, 0.30, -0.915), 's': (1.22, 1.62, 0.145), 'lie': (1.0,)}
RISE = between([
    (0.00, {**HEAP, 'tilt': (0,)}),
    (0.16, {'o': (0, 0.29, -0.905), 's': (1.14, 1.50, 0.20), 'lie': (0.97,), 'tilt': (0.4,)}),   # something takes it by the collar
    (0.42, {'o': (0, 0.20, -0.66), 's': (0.74, 0.92, 0.74), 'lie': (0.42,), 'tilt': (1.0,)}),
    (0.62, {'o': (0, 0.06, -0.14), 's': (0.60, 0.70, 1.05), 'lie': (0.02,), 'tilt': (0.35,)}),   # it hangs like a coat on a hook
    (0.74, {'o': (0, 0.00, 0.010), 's': (0.62, 0.70, 1.03), 'lie': (0.0,), 'tilt': (-0.15,)}),
    (0.86, {'o': (0, 0.00, -0.010), 's': (1.09, 1.16, 0.985), 'lie': (0.0,), 'tilt': (0.10,)}),  # and then nobody puts it on
    (1.00, {'o': (0, 0, 0), 's': (1, 1, 1), 'lie': (0.0,), 'tilt': (0.0,)})])
FALL = between([
    (0.00, {'o': (0, 0, 0), 's': (1, 1, 1), 'lie': (0.0,), 'tilt': (0.0,)}),
    (0.16, {'o': (0, 0.0, -0.03), 's': (0.84, 0.70, 0.99), 'lie': (0.0,), 'tilt': (0.2,)}),      # whoever it was has gone
    (0.45, {'o': (0, 0.08, -0.33), 's': (0.88, 0.90, 0.84), 'lie': (0.05,), 'tilt': (0.7,)}),
    (0.72, {'o': (0, 0.24, -0.84), 's': (1.12, 1.35, 0.36), 'lie': (0.55,), 'tilt': (1.0,)}),
    (0.84, {'o': (0, 0.30, -0.93), 's': (1.30, 1.70, 0.105), 'lie': (0.95,), 'tilt': (0.3,)}),
    (1.00, {'o': (0, 0.30, -0.915), 's': (1.24, 1.64, 0.140), 'lie': (1.0,), 'tilt': (0.0,)})])
BEGIN = {'5': 0.30, '4': 0.54, '3': 0.80, 'c': 1.06, 'd': 1.14, 'b': 1.36, 'a': 1.46}
LAST = 0.98
STAMP = 2.56


def fallen(out, amounts):
    """Fills in the pairs whose coats are partly down. amounts: {unit: settings}"""
    for u, q in amounts.items():
        k = sin(hash_(u) * 1.7)
        o, down = Vector(q['o']), q['lie'][0]
        q['r'] = ((14 + 6 * k) * q['tilt'][0] + 5 * down, 7 * k * q['tilt'][0] + 4 * k * down, 24 * k * down + 9 * k * q['tilt'][0])
        out['units'][u] = {'o': (0.05 * k * down, o.y, o.z), 'r': q['r'], 's': q['s'], 'lie': q['lie']}
    for i, row in enumerate(out['rows']):
        own = [amounts[u] for u in amounts if ROW_OF[u] == i]
        y, z = (sum(q['o'][j] for q in own) / len(own) for j in (1, 2))
        row['o'] = (0, y, z)
        down = clamp(-z / 0.915)
        for side, k in (('l', 0.0), ('r', 1.0)):  # the trousers lie stretched out in front, shoes on their heels
            fold = ease(down, 0.06, 1.0)
            reach_ = 0.70 - 0.13 * k
            foot = on_floor(-reach_ * fold, -(50 - 16 * k) * fold)
            row[side] = foot
    return out


def ring(t):
    out = rest()
    up = {}
    for u, begin_ in BEGIN.items():
        up[u] = dict(RISE(clamp((t - begin_) / LAST)))
        early = begin_ - 0.02
        if t < early:  # a twitch under the cloth before it goes
            q = bell(t - (early - 0.12), 0.05)
            up[u]['s'] = (up[u]['s'][0], up[u]['s'][1], up[u]['s'][2] * (1 + 0.5 * q))
    out = fallen(out, up)
    # all of them lift one foot and bring it down together
    knee = ease(t, STAMP - 0.30, STAMP - 0.12) * (1 - ease(t, STAMP - 0.075, STAMP))
    for row in out['rows']:
        if knee > 0:
            row['l'] = (row['l'][0] - 0.16 * knee, row['l'][1] + 0.27 * knee, 12 * knee)
    after = t - STAMP
    drop = -0.075 * math.exp(-after * 9) * sin(after * 14) if after > 0 else 0.018 * ease(t, STAMP - 0.3, STAMP - 0.1) * (1 - ease(t, STAMP - 0.08, STAMP))
    out['body'] = Vector((0, 0, min(drop, 0.02)))
    for s, q in out['long'].items():
        far = ease(t, 2.02, 2.50)
        over = 0.10 * bell(t - 2.50, 0.07) if t > 2.36 else 0
        q['s'] = (max(0.04, far + over), lerp(0.75, 1, far), lerp(0.75, 1, far))
        q['r'] = (86 * (1 - ease(t, 1.75, 2.35)), s * (26 * (1 - far) * ease(t, 1.9, 2.02) - 5 * bell(t - 2.55, 0.09)), -s * 20 * (1 - far))
        q['o'] = (0, 0, 0)
    return out


def ring_kicks():
    """Quiet twitches in the heap; then every bell swings as soon as its coat hangs."""
    out = []
    order = ['bell_i', 'bell_j', 'bell_g', 'bell_h', 'bell_e', 'bell_f', 'bell_c', 'bell_d', 'bell_b', 'head']
    for i, n in enumerate(order):
        t = BEGIN[RINGS[n][0]] + LAST * 0.66 + 0.09 * (i % 2)
        s = (-1) ** i
        out += [(n, t, 260, s * 300), (n, t + 0.27, -120, -s * 170), (n, t + 0.55, 120, s * 150)]
    out += [('clapper', 1.46 + 0.66, 420, 300), ('clapper', 2.50, -300, -260)]
    return out


DOWN = {'a': 0.16, 'b': 0.20, 'c': 0.35, 'd': 0.39, '3': 0.55, '4': 0.72, '5': 0.88}


def banish(t):
    """Silence. Then pair after pair is only cloth again, from the front to the back, so that you see each one go."""
    out = fallen(rest(), {u: dict(FALL(clamp((t - begin_) / 0.46))) for u, begin_ in DOWN.items()})
    start_ = 0.022 * bell(t - 0.09, 0.045)
    out['body'] = Vector((0, 0, start_ if t < 0.16 else start_ * 0.5))
    for u, q in out['units'].items():
        q['r'] = (q['r'][0] - 5 * bell(t - 0.09, 0.05), q['r'][1], q['r'][2])
    for s, q in out['long'].items():
        gone = clamp((t - (0.16 if s < 0 else 0.20)) / 0.40)
        q['s'] = (lerp(1, 0.86, ease(gone)), lerp(1, 0.55, ease(gone, 0.6, 1)), 1)
        q['r'] = (89 * ease(gone, 0.10, 0.95), s * 3 * sin(math.pi * gone), s * 6 * ease(gone))  # the rags under them come to lie flat
        q['o'] = (0, 0, 0)
    return out


# ---------------------------------------------------------------- grab: the camera stands at y -1.7, 1.95 m high
SNATCH = between([
    (0.00, {'o': (0, 0, 0), 'r': (4, 0, 0), 'head': (0, 0, 0), 'turn': (0, 0, 0), 'size': (1,), 'other': (0,), 'step': (0,), 'arms': (0,)}),
    (0.13, {'o': (0.03, 0.10, -0.07), 'r': (-17, 5, 8), 'head': (0, 0.05, 0.0), 'turn': (-34, 10, 0), 'size': (1.0,), 'other': (-0.4,), 'step': (0.1,), 'arms': (-0.35,)}),
    (0.29, {'o': (0.28, -0.24, 0.00), 'r': (24, 0, -8), 'head': (0.02, -0.10, 0.06), 'turn': (-26, -5, 0), 'size': (1.12,), 'other': (0.8,), 'step': (1,), 'arms': (0.75,)}),
    (0.40, {'o': (0.42, -0.24, -0.02), 'r': (27, 0, -4), 'head': (0.0, -0.20, 0.10), 'turn': (-45, 0, 0), 'size': (1.56,), 'other': (1.0,), 'step': (1,), 'arms': (1.0,)}),
    (0.52, {'o': (0.44, -0.25, -0.02), 'r': (27, 0, -4), 'head': (0.0, -0.22, 0.13), 'turn': (-44, -4, 0), 'size': (1.62,), 'other': (1.0,), 'step': (1,), 'arms': (1.05,)}),
    (0.57, {'o': (0.44, -0.22, -0.02), 'r': (24, 0, -3), 'head': (0.0, -0.19, 0.13), 'turn': (-39, 7, 0), 'size': (1.62,), 'other': (1.0,), 'step': (1,), 'arms': (1.1,)}),
    (0.66, {'o': (0.44, -0.26, -0.02), 'r': (28, 0, -4), 'head': (0.0, -0.24, 0.13), 'turn': (-47, -5, 0), 'size': (1.66,), 'other': (1.0,), 'step': (1,), 'arms': (1.1,)}),
    (0.85, {'o': (0.44, -0.30, -0.02), 'r': (30, 0, -4), 'head': (0.0, -0.33, 0.12), 'turn': (-45, 0, 0), 'size': (1.74,), 'other': (1.05,), 'step': (1,), 'arms': (1.2,)})])
FACE = Vector((0.03, -1.33, 1.99))   # where the middle of the mouth should be when it closes


def grab(t):
    v = SNATCH(t)
    out = rest()
    k = v['other'][0]
    out['units']['a'] = {**STILL, 'o': v['o'], 'r': v['r'], 's': (1, 1, 1 + 0.10 * clamp(k))}
    out['units']['b'] = {**STILL, 'o': (0.04 * k, -0.26 * k, -0.03 * k), 'r': (20 * k, 0, 10 * k)}
    for u in ('c', 'd'):
        out['units'][u] = {**STILL, 'o': (0, -0.16 * k, -0.02 * k), 'r': (14 * k, 0, (5 if u == 'c' else -5) * k)}
    for u in '345':
        out['units'][u] = {**STILL, 'o': (0, -0.08 * k, 0), 'r': (9 * k, 0, 0)}
    s = v['step'][0]
    for i, row in enumerate(out['rows']):
        row['o'] = (0, (-0.24, -0.16, -0.08, -0.08, -0.08)[i] * max(0, k), (-0.13 if i == 0 else -0.02) * max(0, k) + (v['o'][2] if k < 0 else 0))
        if i == 0:
            row['l'] = on_floor(-0.58 * ease(s), 0) if s in (0, 1) else (-0.58 * ease(s), ANKLE[1] + 0.10 * sin(math.pi * ease(s)), -14 * sin(math.pi * ease(s)))
            row['r'] = on_floor(0.06, 40 * ease(s))
    b = v['arms'][0]
    for q_s, q in out['long'].items():  # both walls let go and close behind you
        q['r'] = (0, q_s * (-10 * b), -q_s * 62 * b)
    return out


def grab_over(t):
    """The bell leaves the collar as far as its spring allows, and turns its mouth to the camera."""
    v = SNATCH(t)
    size = v['size'][0]
    turn = turned(v['turn'])
    q = matrix('a', grab(t)) @ (HEAD - WHERE['a'])
    want = q + Vector(v['head'])
    mouth = CROWN + WAY * 0.235 * 1.30
    close = ease(t, 0.24, 0.40)
    aim_at = FACE + Vector((0.012 * sin(t * 70) * ease(t, 0.55, 0.57) * (1 - ease(t, 0.6, 0.85)), -0.13 * ease(t, 0.42, 0.85), 0)) - turn @ (mouth * size)
    want = want.lerp(aim_at, close)
    swing = lerp(0, 26, ease(t, 0.30, 0.42)) - 62 * ease(t, 0.44, 0.55) + 46 * ease(t, 0.55, 0.66) - 16 * ease(t, 0.68, 0.80)
    return {'head': {'l': tuple(want - HEAD), 'r': v['turn'], 's': (size,) * 3}, 'clapper': {'r': (0.3 * swing, swing, 0)}}


def livery(stage):
    def nod_fit(t, s):  # as deep as a nod may be, whatever the pendulum says
        for n in NOD:
            x, y = s[n]
            s[n] = 24 * math.tanh(x / 24), 13 * math.tanh(y / 13)
        s['clapper'] = tuple(26 * math.tanh(v / 26) for v in s['clapper'])
    make(stage, 'march', SECONDS, march, True, 1.0, nod=4.2, fit=nod_fit)

    def ring_fit(t, s):
        for n in NOD:
            x, y = s[n]
            s[n] = 34 * math.tanh(x / 34), 38 * math.tanh(y / 38)
        s['clapper'] = tuple(30 * math.tanh(v / 30) for v in s['clapper'])
    make(stage, 'ring', 3.0, ring, kicks=ring_kicks(), nod=2.2, ground=True, fit=ring_fit)
    make(stage, 'knock', 1.6, on_the_spot, True, 0.1, nod=4.5, fit=nod_fit)
    make(stage, 'grab', 0.85, grab, wind=0.3, over=grab_over, fit=nod_fit)
    make(stage, 'banish', 1.4, banish, nod=0.5, ground=True, fit=nod_fit)


# ================================================================ out of the door, then through the file once more
def slim(path):
    """Takes out keys that lie on a straight line between their neighbours, stores equal data once, turns as 16 bits."""
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack_from('<I', data, 12)[0]
    doc, blob = json.loads(data[20:20 + size]), data[28 + size:]
    kinds = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32, 5122: np.int16}
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        n = width[a['type']]
        assert 'byteStride' not in v or v['byteStride'] == n * np.dtype(kinds[a['componentType']]).itemsize
        return np.frombuffer(blob, kinds[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
    accessors, views, chunks, seen, at = [], [], [], {}, 0

    def store(values, kind, extra=None, target=None):
        nonlocal at
        raw = values.tobytes()
        key = raw, kind, str(values.dtype), target
        if key in seen:
            return seen[key]
        pad = b'\0' * (-len(raw) % 4)
        views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(raw), **({'target': target} if target else {})})
        accessors.append({'bufferView': len(views) - 1, 'componentType': {v: k for k, v in kinds.items()}[values.dtype.type], 'count': len(values), 'type': kind, **(extra or {})})
        chunks.append(raw + pad)
        at += len(raw) + len(pad)
        seen[key] = len(accessors) - 1
        return seen[key]
    lines = {}  # all keys of one kind lie in one view

    def keep_line(values, kind, extra=None):
        raw = values.tobytes()
        line = lines.setdefault((kind, values.dtype.type), [bytearray(), {}, []])
        if raw not in line[1]:
            accessors.append({'bufferView': None, 'byteOffset': len(line[0]), 'componentType': {v: k for k, v in kinds.items()}[values.dtype.type], 'count': len(values), 'type': kind, **(extra or {})})
            line[1][raw] = len(accessors) - 1
            line[2].append(accessors[-1])
            line[0].extend(raw)
        return line[1][raw]
    for m in doc['meshes']:
        for p in m['primitives']:
            for name, i in p['attributes'].items():
                a = doc['accessors'][i]
                p['attributes'][name] = store(read(i), a['type'], {k: a[k] for k in ('min', 'max', 'normalized') if k in a}, 34962)
            v = read(p['indices'])
            p['indices'] = store(v.astype(np.uint16) if v.max() < 65535 else v, 'SCALAR', None, 34963)
    before = after = 0
    for anim in doc['animations']:
        longest = max(float(read(s['input']).max()) for s in anim['samplers'])
        need = []
        for c in anim['channels']:  # what stays at its resting place all the time needs no line
            v, path_ = read(anim['samplers'][c['sampler']]['output']), c['target']['path']
            still = np.array(doc['nodes'][c['target']['node']].get(path_, {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}[path_]))
            if min(np.abs(v - still).max(), np.abs(v + still).max() if path_ == 'rotation' else 9) > 0.0004:
                need.append(c)
        samplers = [dict(anim['samplers'][c['sampler']]) for c in need]
        for i, c in enumerate(need):
            c['sampler'] = i
        anim['channels'], anim['samplers'] = need, samplers
        together = {}
        for c in need:
            together.setdefault(c['target']['node'], []).append(samplers[c['sampler']])
        for owner, group in together.items():
            t, lanes, keep = None, [], set()
            for s in group:
                t, v = read(s['input'])[:, 0].astype(np.float64), read(s['output']).astype(np.float64)
                if len(t) == 2 and len(t) < max(len(read(q['input'])) for q in group):  # a value that stands still
                    lanes.append((s, None, v))
                    continue
                t = t * LENGTH[anim['name']] / longest
                turn = v.shape[1] == 4
                if turn:
                    for i in range(1, len(v)):
                        if v[i] @ v[i - 1] < 0:
                            v[i] = -v[i]
                name_ = doc['nodes'][owner]['name']
                exact = anim['name'] in ('march', 'knock') and name_.startswith(('thigh', 'shin', 'foot', 'body'))  # shoes must not slide
                stack, limit = [(0, len(t) - 1)], 0.0009 if exact else 0.0040 if turn else 0.0030
                keep |= {0, len(t) - 1}
                while stack:
                    a, b = stack.pop()
                    if b - a < 2:
                        continue
                    k = ((t[a:b + 1] - t[a]) / (t[b] - t[a]))[:, None]
                    gap = np.abs(v[a:b + 1] - (v[a] * (1 - k) + v[b] * k)).max(1)
                    m = int(gap.argmax())
                    if gap[m] > limit:
                        keep.add(a + m)
                        stack += [(a, a + m), (a + m, b)]
                before += len(t)
                lanes.append((s, t, v))
            order = sorted(keep)
            for s, t, v in lanes:
                t, v = (np.array([0.0, LENGTH[anim['name']]]), v) if t is None else (t[order], v[order])
                after += len(t)
                s.pop('interpolation', None)  # straight lines are what a reader expects anyway
                s['input'] = keep_line(t.astype(np.float32)[:, None], 'SCALAR', {'min': [0], 'max': [round(float(t.max()), 6)]})
                s['output'] = keep_line(np.round(np.clip(v, -1, 1) * 32767).astype(np.int16), 'VEC4', {'normalized': True}) if v.shape[1] == 4 else keep_line(v.astype(np.float32), 'VEC3')
    for raw, _, users in lines.values():
        views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(raw)})
        for a in users:
            a['bufferView'] = len(views) - 1
        chunks.append(bytes(raw) + b'\0' * (-len(raw) % 4))
        at += len(chunks[-1])
    doc['accessors'], doc['bufferViews'], doc['buffers'] = accessors, views, [{'byteLength': at}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    blob = b''.join(chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'SLIM {before} keys to {after}, {len(data) // 1024} KB to {os.path.getsize(path) // 1024} KB (text {len(text) // 1024} KB)')


if __name__ == '__main__':
    everything = [o for o in bpy.data.objects if o.type == 'MESH']
    print('COUNT', {k: count([o for o in everything if o.name.startswith(k)]) for k in ('cloth', 'front', 'tail', 'arm', 'fore', 'link', 'head', 'clapper', 'bell', 'sleeve', 'thigh', 'shin', 'foot')})
    export(NAME, livery)
    slim(os.path.join(MODELS, f'{NAME}.glb'))
    bpy.context.preferences.filepaths.save_version = 0
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{NAME}.blend'), compress=True)
