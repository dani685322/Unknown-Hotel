"""The Concierge (file and node key: concierge). An original creature: he lives in a very long corridor and shows you out.
Two bells, one on top of the other: a black tailcoat that widens to the floor and touches nothing, and for a head a brass
reception bell with a sleeping face pressed into it from within. There is a second face at the back, and shirt, lapels
and keys are there twice as well, so nobody can tell which way he is going. Only the lantern knows.

    blender --background --factory-startup --threads 4 --python blender/concierge.py -- [pictures]

`pictures` is any of: views face stills mist moves quick (plain grey movement pictures), the name of a clip, or none (default: views face stills mist moves).
He hovers over the origin and faces -Y.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler
import moves

NAME = 'concierge'
start(26)
rnd = random.Random(26)
TAU, PI = math.tau, math.pi
sin, cos = math.sin, math.cos
HINGE = {}

CLOTH = material('cloth', '#ffffff', 0.90)       # white: all colour comes from the vertices
SATIN = material('satin', '#ffffff', 0.34)       # silk of lapels and bow tie
BRASS = material('brass', '#ffffff', 0.29, 0.45)
FLAME = material('glow-blue', '#3a78c8', 0.4, emit='#6fb4ff')
SOFT = material('glow-soft', '#0f2a55', 0.5, emit='#1c4a94')


# ================================================================ tools
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low=0.0, high=1.0):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def bell(d, wide):
    return math.exp(-(d / wide) ** 2)


def mix(a, b, t):
    t = clamp(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def dim(c, k):
    return tuple(x * k for x in c)


def table(rows, x):
    """Smooth-ish look-up in [(x, a, b, ...)]."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for low, high in zip(rows, rows[1:]):
        if x <= high[0]:
            t = (x - low[0]) / (high[0] - low[0])
            t = lerp(t, t * t * (3 - 2 * t), 0.4)
            return tuple(lerp(a, b, t) for a, b in zip(low[1:], high[1:]))
    return rows[-1][1:]


def even(points, count_, steps=8):
    """`count_` points at even distances along a smooth curve."""
    pts = curve(points, steps)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count_):
        d = walk[-1] * k / (count_ - 1)
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], clamp((d - walk[i]) / max(1e-9, walk[i + 1] - walk[i]))))
    return out


def colored(name, bm, mat, colors, smooth=True):
    obj = add(name, bm, mat, smooth)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def limb(name, mat, pts, radius, color, sides=8, ref=(1, 0, 0), caps=(False, False)):
    """A skin round a path. radius(t, a) is a number or (width, depth); color(t, a, co) an (r, g, b); a = 0 lies along `ref`."""
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    rings, colors, side = [], [], None
    for i, c in enumerate(pts):
        t = i / (len(pts) - 1)
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector(ref) if side is None else side
        side = side - along * side.dot(along)
        side = side.normalized() if side.length > 1e-4 else along.orthogonal().normalized()
        up = along.cross(side)
        ring = []
        for k in range(sides):
            a = k / sides * TAU
            r = radius(t, a)
            rx, ry = r if isinstance(r, tuple) else (r, r)
            p = c + side * (cos(a) * rx) + up * (sin(a) * ry)
            ring.append(bm.verts.new(p))
            colors.append(color(t, a, p))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[j], high[k]))
    if caps[0]:
        bm.faces.new(list(reversed(rings[0])))
    if caps[1]:
        bm.faces.new(rings[-1])
    return colored(name, bm, mat, colors)


def sheet(name, mat, rows, color, out, wrap=False, thick=0.0, back=None):
    """Cloth through rows of points; its front looks towards `out` (a direction, or a function of the place). `thick` gives it a back and an edge."""
    away = out if callable(out) else (lambda p: Vector(out))
    bm = bmesh.new()
    n, m = len(rows[0]), len(rows)
    grid = [[Vector(p) for p in row] for row in rows]
    colors = []

    def quads(verts, flip):
        for a, b in zip(verts, verts[1:]):
            for j in range(n if wrap else n - 1):
                k = (j + 1) % n
                q = (a[j], a[k], b[k], b[j])
                bm.faces.new(q[::-1] if flip else q)
    test = 0.0
    for i in range(m - 1):
        for j in range(n - 1):
            a, b, c = grid[i][j], grid[i][j + 1], grid[i + 1][j]
            test += (b - a).cross(c - b).dot(away(a))
    flip = test < 0
    if not thick:
        verts = [[bm.verts.new(p) for p in row] for row in grid]
        colors = [color(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
        quads(verts, flip)
        return colored(name, bm, mat, colors)
    normals = []
    for i in range(m):
        row = []
        for j in range(n):
            u = grid[i][(j + 1) % n if wrap else min(j + 1, n - 1)] - grid[i][j - 1 if wrap else max(j - 1, 0)]
            v = grid[min(i + 1, m - 1)][j] - grid[max(i - 1, 0)][j]
            w = u.cross(v)
            w = w.normalized() if w.length > 1e-12 else away(grid[i][j]).normalized()
            row.append(-w if flip else w)
        normals.append(row)
    front = [[bm.verts.new(p + w * thick / 2) for p, w in zip(r, q)] for r, q in zip(grid, normals)]
    colors += [color(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
    rear = [[bm.verts.new(p - w * thick / 2) for p, w in zip(r, q)] for r, q in zip(grid, normals)]
    colors += [(back or color)(i, j, p) for i, row in enumerate(grid) for j, p in enumerate(row)]
    quads(front, flip)
    quads(rear, not flip)
    rim = []
    if wrap:
        rim = [[(0, j) for j in range(n)] + [(0, 0)], [(m - 1, j) for j in range(n)][::-1] + [(m - 1, n - 1)]]
    else:
        rim = [[(0, j) for j in range(n)] + [(i, n - 1) for i in range(1, m)] + [(m - 1, j) for j in range(n - 2, -1, -1)] + [(i, 0) for i in range(m - 2, -1, -1)]]
    for line in rim:
        for (a, b), (c, d) in zip(line, line[1:]):
            q = (front[c][d], front[a][b], rear[a][b], rear[c][d])
            bm.faces.new(q[::-1] if flip else q)
    return colored(name, bm, mat, colors)


def spun(name, mat, profile, sides, color, warp=None):
    """A hat: rings of (radius, height), from the inner edge underneath, round the brim, up to the crown. color(i, a, p), warp(p, r, a)."""
    bm = bmesh.new()
    rings, colors = [], []
    for i, (r, z) in enumerate(profile):
        ring = []
        for k in range(1 if r == 0 else sides):
            a = k / sides * TAU
            p = Vector((r * cos(a), r * sin(a), z))
            p = warp(p, r, a) if warp else p
            ring.append(bm.verts.new(p))
            colors.append(color(i, a, p))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            if len(high) == 1:
                bm.faces.new((low[k], low[j], high[0]))
            elif len(low) == 1:
                bm.faces.new((low[0], high[j], high[k]))
            else:
                bm.faces.new((low[k], low[j], high[j], high[k]))
    return colored(name, bm, mat, colors)


def dye(obj, color, vary=0.0, scale=14):
    return paint(obj, lambda co, n: tuple(x * (1 - vary * (0.5 + noise.noise(co * scale))) for x in color))


def move(objs, matrix):
    for o in objs:
        o.data.transform(matrix)
        if matrix.determinant() < 0:
            o.data.flip_normals()
        o.data.update()
    return objs


def node(name, at, objs, parent=None):
    HINGE[name] = (Vector(at), parent)
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


def count(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def wool(color, dark, k=0.32, vary=0.9, scale=10):
    """Cloth: darker in its folds, never quite one colour."""
    return lambda p: mix(color, dark, k + vary * noise.fractal(Vector((p.x * scale, p.y * scale, p.z * scale * 0.5)), 1, 2, 3))


def around(a):
    """An angle between minus and plus half a turn."""
    return (a + PI) % TAU - PI


def rings(name, mat, rows, colors, smooth=True):
    """A closed skin of rings, from the inside underneath, round the edge, to the top. A ring of one point is a pole."""
    bm = bmesh.new()
    lines = [[bm.verts.new(p) for p in row] for row in rows]
    for low, high in zip(lines, lines[1:]):
        n = max(len(low), len(high))
        for k in range(n):
            j = (k + 1) % n
            if len(high) == 1:
                bm.faces.new((low[k], low[j], high[0]))
            elif len(low) == 1:
                bm.faces.new((low[0], high[j], high[k]))
            else:
                bm.faces.new((low[k], low[j], high[j], high[k]))
    return colored(name, bm, mat, [c for row in colors for c in row], smooth)


# ---------------------------------------------------------------- colours
COAL, COAL2, WORN = srgb('#3a4058'), srgb('#0f111b'), srgb('#76809c')
LINING, LINING2 = srgb('#2c4a86'), srgb('#0e1730')
SILK, SILK2 = srgb('#2b3046'), srgb('#0d0f18')
WHITE, WHITE2 = srgb('#f4f0e6'), srgb('#8d92a6')
GOLD, OLD, SHINE, SOOT = srgb('#eeb655'), srgb('#7a4e1c'), srgb('#ffe3a4'), srgb('#1a0f08')
STEEL, DARK = srgb('#eadfc6'), srgb('#06070c')
coal, silk, white = wool(COAL, COAL2, 0.42, 0.9, 9), wool(SILK, SILK2, 0.4, 0.8, 12), wool(WHITE, WHITE2, 0.12, 0.7, 14)


def brassy(p, k=0.32, vary=0.8, scale=16):
    return mix(GOLD, OLD, k + vary * noise.fractal(Vector(p) * scale, 1, 2, 3))


def gild(obj, k=0.25, scale=30):
    return paint(obj, lambda co, n: mix(brassy(co, k, 0.7, scale), SHINE, 0.35 * max(0, n.z)))


# ================================================================ where things are
WAIST = Vector((0, 0, 1.420))   # he bows here, and the coat hangs from here
NECK = Vector((0, 0, 2.195))    # the head tilts here
BELL = Vector((0, 0, 2.298))    # the middle of the open underside of the bell
R, H, LIP, SLOT = 0.202, 0.292, 0.046, 0.082
CROWN = BELL + Vector((0, 0, H))


# ================================================================ the bell
def dome_r(z):
    if z < LIP:
        return R + 0.027 * (1 - max(0, z) / LIP) ** 1.9
    return R * max(0.0, 1 - clamp((z - LIP) / (H - LIP)) ** 2.6) ** (1 / 2.6)


def relief(phi, z):
    """How far the sleeping face underneath has pushed the brass out. The one at the back is almost the same."""
    back = abs(around(phi)) > PI / 2
    x = R * around(phi - (PI if back else 0))
    if back:
        z += 0.06 * x
        x += 0.003 * sin(z * 55)
    a = abs(x)
    d = 0.013 * bell(a - 0.048, 0.034) * bell(z - (0.2130 - 3.4 * (a - 0.034) ** 2), 0.0105)      # brows
    d -= 0.024 * bell(a - 0.050, 0.026) * bell(z - 0.180, 0.020)                                  # sockets
    d += 0.0210 * bell(a - 0.050, 0.0190) * bell(z - 0.1745, 0.0125)                              # eyes, shut
    long_ = ease(z, 0.119, 0.128) * (1 - ease(z, 0.190, 0.232))
    d += long_ * (0.011 + 0.027 * ease(0.208 - z, 0, 0.078)) * bell(x, 0.0095 + 0.0045 * ease(0.150 - z, 0, 0.03))  # a long nose
    d += 0.006 * bell(a - 0.0135, 0.0065) * bell(z - 0.1275, 0.0065)
    d += 0.0030 * bell(a - 0.094, 0.034) * bell(z - 0.158, 0.018)                                 # cheekbones
    d -= 0.0085 * bell(a - 0.078, 0.036) * bell(z - 0.122, 0.034)                                 # hollow cheeks
    d += 0.008 * bell(x, 0.024) * bell(z - 0.040, 0.013)                                          # chin
    return d


DENTS = [(-0.72, 0.240, 0.016, 0.046), (1.35, 0.165, 0.012, 0.050), (-1.75, 0.130, 0.010, 0.042), (2.35, 0.225, 0.014, 0.045), (-2.55, 0.258, 0.009, 0.035), (0.62, 0.262, 0.007, 0.030)]
DENTS = [(Vector((sin(f) * dome_r(z), -cos(f) * dome_r(z), z)), deep, wide) for f, z, deep, wide in DENTS]
#        middle, half as wide, corners up or down, half the gap
MOUTHS = [(0.0, 0.62, 0.0062, 0.0046), (PI, 0.66, -0.0065, 0.0040)]


def mouth(phi):
    """Middle and half height of the gap between the two halves of the bell; at the sides it is a hair."""
    mid, half = SLOT, 0.0004
    for m, wide, smile, gap in MOUTHS:
        q = abs(around(phi - m)) / wide
        mid += smile * (q * q if q < 1 else math.exp(-((q - 1) / 0.34) ** 2))
        if q < 1:
            half += gap * (1 - q * q) ** 0.6
    return mid, half


def lips(phi):
    return max(1 - ease(abs(around(phi - m)) / wide, 0.75, 1.15) for m, wide, _, _ in MOUTHS)


def on_bell(phi, z, out=0.0, off=1.0):
    """A place on the skin of the bell, seen from the middle of its underside. `off` is the distance to the gap."""
    r = dome_r(z)
    base = Vector((sin(phi) * r, -cos(phi) * r, z))
    d = relief(phi, z) + 0.0060 * lips(phi) * bell(off - 0.005, 0.0055) + out + 0.0016 * noise.noise(base * 22)
    for at, deep, wide in DENTS:
        d -= deep * math.exp(-((base - at).length / wide) ** 2)
    return Vector((sin(phi) * (r + d), -cos(phi) * (r + d), z)), d


def bell_color(phi, z, d, off):
    x = R * around(phi - (PI if abs(around(phi)) > PI / 2 else 0))
    a = abs(x)
    p = Vector((sin(phi), -cos(phi), z * 5)) * R
    c = mix(GOLD, OLD, 0.20 + 0.85 * noise.fractal(p * 15, 1, 2, 3))
    c = mix(c, SHINE, clamp(d * 32, 0, 0.70))
    c = mix(c, SOOT, clamp(-d * 62, 0, 0.84))
    c = mix(c, SOOT, 0.72 * bell(a - 0.0510 - 0.004 * sin(z * 90), 0.0050) * ease(0.166 - z, 0, 0.012) * ease(z, 0.066, 0.125))   # it has wept, once, and tarnished
    c = mix(c, SOOT, 0.60 * lips(phi) * bell(off, 0.0042))
    return mix(c, SOOT, 0.35 * ease(noise.noise(p * 34 + Vector((5, 0, 0))), 0.28, 0.5))


COLS = 60
PHI = [u - 0.36 * sin(2 * u) for u in (k / COLS * TAU for k in range(COLS))]
GLIM = srgb('#5f8fd0')

# the upper half, with the face: outside, edge, and a dark inside
rows, colors = [[Vector((0, 0, H - 0.020))]], [[GLIM]]
for z, inset, c in ((0.245, 0.028, 0.60), (0.175, 0.032, 0.36), (0.108, 0.020, 0.16)):
    rows.append([Vector((sin(f) * (dome_r(z) - inset), -cos(f) * (dome_r(z) - inset), z)) for f in PHI])
    colors.append([mix(DARK, GLIM, c)] * COLS)
for off in (-1, 0, 0.0040, 0.012, 0.024, 0.035, 0.044, 0.054, 0.065, 0.075, 0.084, 0.092, 0.101, 0.112, 0.127, 0.148, 0.172, 0.194, 0.204):
    row, tint = [], []
    for f in PHI:
        mid, half = mouth(f)
        shift = (mid + half - SLOT) * math.exp(-(max(0, off) / 0.030) ** 2)
        z = SLOT + max(0, off) + shift
        p, d = on_bell(f, z, -0.010 if off < 0 else 0.0, max(0, off))
        row.append(p)
        tint.append(mix(SOOT, OLD, 0.3) if off < 0 else bell_color(f, z, d, max(0, off)))
    rows.append(row)
    colors.append(tint)
rows.append([Vector((0, 0, H))])
colors.append([GOLD])
dome = [rings('dome', BRASS, rows, colors)]

# the lower half: lip, chin, edge and floor
rows, colors = [[Vector((sin(f) * 0.204, -cos(f) * 0.204, -0.002)) for f in PHI]], [[SOOT] * COLS]
rows.append([Vector((sin(f) * 0.222, -cos(f) * 0.222, -0.0045)) for f in PHI])
colors.append([OLD] * COLS)
for off in (1, 0.88, 0.70, 0.52, 0.34, 0.12, 0, -1):
    row, tint = [], []
    for f in PHI:
        mid, half = mouth(f)
        z = (mid - half) * (1 - max(0, off)) + 0.0015 * max(0, off)
        gap = (mid - half) * max(0, off)
        p, d = on_bell(f, z, -0.010 if off < 0 else 0.0022 if off == 1 else 0.0, gap)
        row.append(p)
        tint.append(mix(SOOT, OLD, 0.3) if off < 0 else mix(bell_color(f, z, d, gap), SHINE, 0.5 * (off in (1, 0.88))))
    rows.append(row)
    colors.append(tint)
for r, z, c in ((0.182, 0.040, 0.30), (0.176, 0.003, 0.45)):
    rows.append([Vector((sin(f) * r, -cos(f) * r, z)) for f in PHI])
    colors.append([mix(DARK, GLIM, c)] * COLS)
head = [rings('jaw', BRASS, rows, colors), spun('throat', BRASS, [(0.058, -0.030), (0.064, -0.004), (0.078, 0.004), (0.112, 0.004), (0.182, 0.004)], 20, lambda i, a, p: mix(DARK, GLIM, (0, 0.1, 0.8, 0.95, 0.45)[i]))]
for o in head[1:]:
    o.data.flip_normals()


def tines(name, count_, spread, root, r, long_, down):
    """The comb of a musical box, for teeth: hidden while the bell is shut."""
    out = []
    for k in range(count_):
        f = lerp(-spread, spread, k / (count_ - 1)) + rnd.uniform(-0.012, 0.012)
        l = long_ * (0.72 + 0.28 * cos(f * 0.62)) * rnd.uniform(0.80, 1.0)
        o = cone(name, BRASS, 0.0078, 0, l, (0, 0, l / 2), sides=4, smooth=False)
        o.data.transform(Matrix.Diagonal((0.85, 0.60, 1, 1)) @ Matrix.Rotation(PI / 4, 4, 'Z'))
        z = root(f)
        lean = math.radians(-38 if down else -13) + rnd.uniform(-0.06, 0.06)   # inwards, towards the throat
        m = Matrix.Translation((sin(f) * r, -cos(f) * r, z)) @ Matrix.Rotation(f, 4, 'Z') @ Matrix.Rotation(rnd.uniform(-0.05, 0.05), 4, 'Y')
        o.data.transform(m @ (Matrix.Rotation(PI - lean, 4, 'X') if down else Matrix.Rotation(lean, 4, 'X')))
        base = m.translation.copy()
        out.append(paint(o, lambda co, n: mix(STEEL, OLD, 0.75 * (1 - ease((co - base).length, l * 0.08, l * 0.60)))))
    return out


dome += tines('tine', 38, 2.35, lambda f: sum(mouth(f)) + 0.010, 0.1800, 0.092, True)
head += tines('tine', 32, 2.25, lambda f: 0.010, 0.1700, 0.118, False)


def thread(pts, r, color, mat=BRASS, sides=3):
    return dye(tube('thread', mat, pts, r, sides), color)


for m, bow_ in ((0.0, 1), (PI, -1)):   # the line where the lids meet: one face sleeps, the other seems to enjoy it
    for s in (-1, 1):
        pts = []
        for k in range(9):
            q = k / 4 - 1
            f, z = m + (s * 0.0500 + q * 0.0235) / R, 0.1725 - bow_ * 0.0085 * (1 - q * q) + 0.004 * (bow_ < 0) - 0.0025 * s * q
            pts.append(on_bell(f, z, 0.0004)[0])
        dome.append(thread(pts, lambda t: 0.0008 + 0.0014 * sin(PI * clamp(t, 0.05, 0.95)), SOOT))
# a fine crack in the one at the back
line = [(0.60, 0.272), (0.47, 0.260), (0.50, 0.246), (0.39, 0.233), (0.41, 0.222), (0.33, 0.208), (0.345, 0.198), (0.27, 0.186)]
dome.append(thread([on_bell(PI + f, z, 0.0002)[0] for f, z in line], lambda t: 0.0020 - 0.0008 * t, DARK))
dome.append(thread([on_bell(PI + f, z, 0.0002)[0] for f, z in ((0.41, 0.222), (0.48, 0.212), (0.51, 0.196), (0.58, 0.186))], lambda t: 0.0015 - 0.0010 * t, DARK))
dome.append(thread([on_bell(PI + f, z, 0.0002)[0] for f, z in ((0.27, 0.158), (0.32, 0.146), (0.29, 0.132), (0.35, 0.116), (0.33, 0.102))], lambda t: 0.0017 - 0.0010 * t, DARK))
# a collar round the button
dome.append(paint(spun('escutcheon', BRASS, [(0.052, H - 0.012), (0.050, H + 0.001), (0.040, H + 0.004), (0.030, H + 0.0035), (0.026, H - 0.004)], 18, lambda i, a, p: (OLD, GOLD, SHINE, OLD, SOOT)[i])))
button = [spun('button', BRASS, [(0.013, H - 0.022), (0.013, H + 0.022), (0.036, H + 0.021), (0.041, H + 0.026), (0.040, H + 0.034), (0.030, H + 0.044), (0.015, H + 0.049), (0, H + 0.050)], 16, lambda i, a, p: (OLD, SOOT, OLD, GOLD, SHINE, SHINE, GOLD, OLD)[i])]
TOP = Vector((0, 0, H + 0.050))

# under the bell: a lacquered foot and a thin brass spindle for a neck
head.append(dye(torus('burner', BRASS, 0.098, 0.0065, (0, 0, 0.005), sides=20, tube_sides=4), OLD, 0.4))
head.append(spun('foot', BRASS, [(0.030, -0.036), (0.080, -0.037), (0.168, -0.034), (0.198, -0.027), (0.2065, -0.018), (0.2065, -0.012), (0.200, -0.006), (0.120, -0.005)], 26, lambda i, a, p: (OLD, SILK2, SILK2, SILK2, GOLD, GOLD, SILK2, DARK)[i]))
head.append(spun('spindle', BRASS, [(0.024, -0.170), (0.024, -0.130), (0.035, -0.122), (0.035, -0.112), (0.021, -0.104), (0.021, -0.082), (0.046, -0.070), (0.046, -0.062), (0.028, -0.056), (0.034, -0.046), (0.062, -0.0365)], 12, lambda i, a, p: (SOOT, OLD, SHINE, GOLD, OLD, OLD, GOLD, SHINE, OLD, GOLD, OLD)[i]))


glimmer = [rings('halo', FLAME, [[Vector((sin(f) * r, -cos(f) * r, z)) for f in PHI] for r, z in ((0.2085, -0.0078), (0.2175, -0.0088))], [[(1, 1, 1)] * COLS] * 2)]
for k in range(14):   # inside the bell burns a ring of gas
    a = (k + 0.5) / 14 * TAU
    tall, sway = rnd.uniform(0.072, 0.108), rnd.uniform(-0.012, 0.012)
    pts = [Vector((sin(a + q) * r, -cos(a + q) * r, z)) for q, r, z in ((0, 0.098, 0.004), (sway * 2, 0.101, tall * 0.30), (sway * 6, 0.094, tall * 0.68), (sway * 9, 0.088, tall))]
    size = (0.0060, 0.0110, 0.0058, 0.0006)
    glimmer.append(limb('gas', FLAME, pts, lambda t, a: size[round(t * 3)], lambda t, a, p: (1, 1, 1), 5))
move([*dome, *head, *button, *glimmer], Matrix.Translation(BELL))


# ================================================================ the coat, the same in front and behind
#        z     half width  half depth
TORSO = [(1.400, 0.104, 0.090), (1.460, 0.121, 0.103), (1.520, 0.120, 0.100), (1.620, 0.133, 0.104), (1.740, 0.156, 0.114), (1.860, 0.180, 0.121), (1.950, 0.193, 0.119), (2.020, 0.190, 0.110), (2.065, 0.160, 0.097), (2.100, 0.112, 0.082), (2.130, 0.074, 0.068)]


def skin(z, f, out=0.0):
    """The surface of the coat; f is the angle from the middle of the front, positive towards +X."""
    rx, ry = table(TORSO, z)
    s, c = sin(f), cos(f)
    lump = 1 + 0.030 * noise.noise(Vector((s * 2.2, c * 2.2, z * 7))) + 0.018 * sin(7 * f + z * 19) * bell(z - 1.53, 0.10)
    return Vector((s * (rx * lump + out), -c * (ry * lump + out), z))


def outward(p):
    return Vector((p.x, p.y, 0))


def stick(z, f, out=0.004, roll=0.0):
    """Where a flat thing, made upright and facing -Y, sits on the coat."""
    p = skin(z, f, out)
    n = (skin(z, f + 0.05, out) - skin(z, f - 0.05, out)).normalized().cross(Vector((0, 0, 1)))
    slope = (skin(z + 0.03, f, out) - skin(z - 0.03, f, out)).normalized()
    y = -(n - slope * n.dot(slope)).normalized()
    turn = Matrix((y.cross(slope), y, slope)).transposed().to_4x4()
    return Matrix.Translation(p) @ turn @ Matrix.Rotation(math.radians(roll), 4, 'Y')


def vee(z):
    """Half the opening of the coat, which shows the shirt."""
    return table([(1.545, 0.015), (1.62, 0.13), (1.74, 0.27), (1.86, 0.40), (1.96, 0.55), (2.04, 0.78), (2.10, 1.10)], z)[0]


body, metal, silks = [], [], []
COLS = 24
zs = [1.400, 1.440, 1.480, 1.520, 1.570, 1.630, 1.700, 1.770, 1.840, 1.910, 1.970, 2.020, 2.060, 2.095, 2.130]
body.append(sheet('coat', CLOTH, [[skin(z, j / COLS * TAU) for j in range(COLS)] for z in zs], lambda i, j, p: mix(coal(p), WORN, 0.10 + 0.5 * bell(p.z - 2.045, 0.03)), outward, wrap=True))
body.append(spun('hips', CLOTH, [(0, -0.100), (0.060, -0.080), (0.092, -0.045), (0.102, 0.0), (0.096, 0.035)], 16, lambda i, a, p: COAL2, lambda p, r, a: WAIST + Vector((p.x * 1.15, p.y, p.z))))
# a sash of silk over the hinge: part of a ball, so that it stays shut when he bows
band = [(-0.040, 0.0), (-0.034, 0.004), (-0.012, 0.0045), (0.012, 0.0035), (0.036, 0.0045), (0.060, 0.004), (0.066, -0.002)]
silks.append(sheet('sash', SATIN, [[WAIST + Vector((sin(f) * (0.133 * math.sqrt(1 - (z / 0.19) ** 2) + o), -cos(f) * (0.116 * math.sqrt(1 - (z / 0.17) ** 2) + o), z + 0.004 * sin(2 * f))) for f in (k / 28 * TAU for k in range(28))] for z, o in band], lambda i, j, p: mix(silk(p), srgb('#5a6488'), 0.55 * (i in (2, 4))), outward, wrap=True))
for z in (-0.036, 0.062):
    metal.append(gild(tube('cord', BRASS, [WAIST + Vector((sin(f) * (0.133 * math.sqrt(1 - (z / 0.19) ** 2) + 0.004), -cos(f) * (0.116 * math.sqrt(1 - (z / 0.17) ** 2) + 0.004), z + 0.004 * sin(2 * f))) for f in (k / 20 * TAU for k in range(20))], 0.0034, 3, closed=True)))
for back in (0, 1):
    m = PI * back
    # the shirt, starched in narrow pleats, and its studs
    rows = [[skin(z, m + q * (vee(z) * 1.10 + 0.02), 0.0065) for q in (-1, -0.72, -0.5, -0.28, -0.05, 0.05, 0.28, 0.5, 0.72, 1)] for z in (1.545, 1.62, 1.70, 1.78, 1.86, 1.94, 2.01, 2.06, 2.105)]
    body.append(sheet('shirt', CLOTH, rows, lambda i, j, p: mix(white(p), WHITE2, 0.50 * (j in (1, 3, 6, 8))), outward))
    for z in (1.690, 1.795, 1.900):
        metal += move([spun('stud', BRASS, [(0.0095, 0), (0.0095, 0.004), (0, 0.0075)], 7, lambda i, a, p: (OLD, SHINE, SHINE)[i])], stick(z, m, 0.008) @ Matrix.Rotation(PI / 2, 4, 'X'))
    for s in (-1, 1):
        # lapels of silk, with a line of braid along the edge
        rows, edge_ = [], []
        for z, w in ((1.550, 0.05), (1.61, 0.17), (1.69, 0.32), (1.77, 0.46), (1.850, 0.60), (1.905, 0.74), (1.918, 0.50), (1.965, 0.50), (2.02, 0.46), (2.07, 0.40)):
            v = vee(z)
            rows.append([skin(z, m + s * (v + w * q), 0.011 + 0.016 * sin(PI * min(1, q * 1.4)) - 0.006 * q) for q in (0, 0.30, 0.66, 1)])
            edge_.append(skin(z, m + s * (v + w), 0.0085))
        silks.append(sheet('lapel', SATIN, rows, lambda i, j, p: mix(silk(p), srgb('#5a6488'), 0.45 * (j == 0) + 0.25 * (j == 2)), outward, thick=0.007))
        metal.append(gild(limb('braid', BRASS, edge_, lambda t, a: 0.0030, lambda t, a, p: (1, 1, 1), 3)))
        # buttons of the coat, one of them gone at the back
        for k, (z, f) in enumerate(((1.515, 0.36), (1.590, 0.54), (1.670, 0.75))):
            if (back, s, k) != (1, 1, 1):
                metal += move([spun('button', BRASS, [(0.0150, 0), (0.0150, 0.005), (0.0105, 0.0095), (0, 0.0115)], 7, lambda i, a, p: (OLD, GOLD, SHINE, GOLD)[i])], stick(z, m + s * f, 0.003) @ Matrix.Rotation(PI / 2, 4, 'X'))
    # a bow tie; the one at the back hangs a little
    knot = Matrix.Translation(skin(2.095, m, 0.030)) @ Matrix.Rotation(m, 4, 'Z') @ Matrix.Rotation(math.radians(-13 * back), 4, 'Y')
    for s in (-1, 1):
        wing = [[(s * lerp(0.008, 0.074, t), -0.010 * sin(PI * t) + 0.006 * t + 0.004 * q * q, (0.010 + 0.022 * t ** 0.8) * q) for q in (-1, -0.4, 0.4, 1)] for t in (0, 0.35, 0.7, 1)]
        silks += move([sheet('wing', SATIN, wing, lambda i, j, p: mix(silk(p), srgb('#5a6488'), 0.25 * (i == 1)), (0, -1, 0), thick=0.009)], knot)
    silks.append(dye(move([ball('knot', SATIN, (0, -0.007, 0), (0.0135, 0.011, 0.0145), 1)], knot)[0], SILK))
    # a chain across the waist
    line = [skin(1.665, m - 0.74, 0.010), skin(1.590, m - 0.46, 0.016), skin(1.548, m - 0.05, 0.018), skin(1.560, m + 0.32, 0.016), skin(1.580, m + 0.52, 0.012)]
    metal.append(gild(limb('chain', BRASS, even(line, 15), lambda t, a: 0.0030 + 0.0014 * (round(t * 14) % 2), lambda t, a, p: (1, 1, 1), 3)))


def key(size=1.0):
    """A hotel key lying flat, its middle at the origin."""
    out = [torus('bow', BRASS, 0.0165, 0.0040, (0, 0, 0.050), (90, 0, 0), sides=8, tube_sides=3), limb('shaft', BRASS, [(0, 0, 0.034), (0, 0, -0.064)], lambda t, a: 0.0042, lambda t, a, p: (1, 1, 1), 4, caps=(True, True))]
    for z, w in ((-0.057, 0.019), (-0.043, 0.015)):
        out.append(box('bit', BRASS, (w, 0.0045, 0.0075), (w / 2, 0, z)))
    out.append(box('collar', BRASS, (0.0125, 0.0105, 0.006), (0, 0, 0.026)))
    return move([gild(o, 0.15) for o in out], Matrix.Diagonal((size, size, size, 1)))


for back in (0, 1):   # crossed keys on the lapels: those at the back stand on their heads
    for s in (-1, 1):
        for q in (-1, 1):
            at = stick(1.835, PI * back + s * (vee(1.835) + 0.32), 0.0290 + 0.0045 * (q > 0), 180 * back + s * -6)
            metal += move(key(0.84), at @ Matrix.Rotation(math.radians(38 * q), 4, 'Y') @ (Matrix.Identity(4) if q > 0 else Matrix.Diagonal((-1, 1, 1, 1))))

# the collar: white, high and stiff, with folded corners before and behind
rows = [[Vector((sin(f) * r, -cos(f) * r, z + 0.006 * cos(2 * f))) for f in (k / 20 * TAU for k in range(20))] for z, r in ((2.090, 0.078), (2.135, 0.073), (2.192, 0.070))]
body.append(sheet('collar', CLOTH, rows, lambda i, j, p: mix(WHITE, WHITE2, 0.35 * (i == 0)), outward, wrap=True, thick=0.006, back=lambda i, j, p: mix(WHITE2, DARK, 0.4 + 0.4 * (i < 2))))
body.append(sheet('dark', CLOTH, [[Vector((sin(f) * r, -cos(f) * r, 2.165)) for f in (k / 12 * TAU for k in range(12))] for r in (0.070, 0.010)], lambda i, j, p: DARK, (0, 0, 1), wrap=True))
for back in (0, 1):
    for s in (-1, 1):
        a, b, c = [Vector((sin(f) * r, -cos(f) * r, z)) for f, r, z in ((PI * back + s * 0.07, 0.076, 2.194), (PI * back + s * 0.62, 0.075, 2.188), (PI * back + s * 0.20, 0.090, 2.140))]
        body.append(sheet('corner', CLOTH, [[a, a.lerp(b, 0.5), b], [a.lerp(c, 0.55), a.lerp(b, 0.5).lerp(c, 0.55), b.lerp(c, 0.55)], [c + (a - c) * 0.02, c, c + (b - c) * 0.02]], lambda i, j, p: WHITE, outward, thick=0.004))

SHOULDER = {-1: Vector((-0.205, 0, 2.012)), 1: Vector((0.205, 0, 2.012))}
for s in (-1, 1):   # epaulettes, bells once more
    turn = Matrix.Translation(SHOULDER[s] + Vector((0.006 * s, 0, 0.068))) @ Matrix.Rotation(math.radians(15 * s), 4, 'Y')
    parts = [spun('epaulette', BRASS, [(0.050, -0.012), (0.074, -0.008), (0.077, 0.000), (0.070, 0.008), (0.046, 0.018), (0.020, 0.023), (0, 0.024)], 16, lambda i, a, p: (SOOT, OLD, GOLD, SHINE, GOLD, SHINE, GOLD)[i])]
    for k in range(17):
        a = k / 17 * TAU
        if rnd.random() < 0.12:
            continue
        p = Vector((cos(a) * 0.069, sin(a) * 0.069, -0.004))
        parts.append(tube('fringe', BRASS, [p, p + Vector((cos(a) * 0.012, sin(a) * 0.012, -0.024)), p + Vector((cos(a) * 0.013, sin(a) * 0.013, -rnd.uniform(0.052, 0.070)))], lambda t: 0.0088 * (1 - 0.30 * t), 3, cap=False))
        gild(parts[-1], 0.30)
    metal += move(parts, turn)


# ---------------------------------------------------------------- the skirts: a second bell, and it stands on nothing
FALL = [(0.08, 0.560, 0.545), (0.20, 0.500, 0.485), (0.34, 0.432, 0.418), (0.52, 0.362, 0.348), (0.72, 0.302, 0.288), (0.92, 0.252, 0.238), (1.10, 0.208, 0.194), (1.26, 0.166, 0.150), (1.38, 0.136, 0.118), (1.47, 0.124, 0.107)]


def fall(z, f, in_=0.0, folds=1.0):
    rx, ry = table(FALL, z)
    k = ease(1.46 - z, 0, 0.85) * folds
    w = sin(9 * f + 0.7 * sin(2 * f + 1))
    fold = 1 + k * (0.085 * (abs(w) ** 0.75 * (1 if w > 0 else -1)) + 0.030 * sin(17 * f + 2))
    return Vector((sin(f) * (rx * fold - in_), -cos(f) * (ry * fold - in_), z)), fold - 1


def opening(z):
    return 0.012 + 0.34 * ease(1.30 - z, 0, 1.15)


skirt = []
QS = [0, 0.014, 0.045] + [lerp(0.045, 0.955, k / 19) for k in range(1, 19)] + [0.955, 0.986, 1]
for s in (-1, 1):
    hems = [0.262 + 0.060 * noise.noise(Vector((j * 0.55, s * 3, 1))) + (0.034 if j % 2 else -0.020) + 0.030 * (j in (0, 1, len(QS) - 2, len(QS) - 1)) for j in range(len(QS))]
    rows, high = [], []
    for i in range(12):
        t = i / 11
        row, up = [], []
        for j, q in enumerate(QS):
            z = lerp(1.455, hems[j], t ** 0.93)
            f = s * lerp(opening(z), PI - opening(z), q)
            p, w = fall(z, f)
            curl_ = ease(1.2 - z, 0, 1) * bell(min(q, 1 - q), 0.030)      # the edges turn over and show the lining
            p += Vector((sin(f), -cos(f), 0)) * (0.050 * curl_) + Vector((0.030 * s * curl_, 0, 0))
            row.append(p)
            up.append(w)
        rows.append(row)
        high.append(up)

    def tone(i, j, p):
        c = mix(coal(p), WORN, clamp(high[i][j] * 5.0, 0, 0.50))
        c = mix(c, COAL2, clamp(-high[i][j] * 9, 0, 0.85))
        c = mix(c, WORN, 0.40 * (i == 11) + 0.22 * ease(noise.noise(p * 13 + Vector((9, 0, 0))), 0.30, 0.55))
        return mix(brassy(p, 0.45), OLD, 0.3) if j in (0, len(QS) - 1) else c
    skirt.append(sheet('skirt', CLOTH, rows, tone, outward, thick=0.009, back=lambda i, j, p: mix(LINING, LINING2, 0.35 + 0.5 * (i / 11) + 0.6 * noise.noise(p * 12))))

veils = {1: [], 2: []}
for i in range(26):   # torn strips that come out below
    f0, which = (i + 0.5) / 26 * TAU + rnd.uniform(-0.05, 0.05), 1 + i % 2
    low, wide, wave = (0.180 if which == 1 else 0.208) + rnd.uniform(0, 0.085), rnd.uniform(0.030, 0.050), rnd.uniform(0, 6)
    rows = []
    for k in range(6):
        t = k / 5
        z = lerp(0.86, low, t ** 0.9)
        f = f0 + 0.10 * sin(t * 4.5 + wave) * t
        r = table(FALL, z)[0] - 0.036 - 0.016 * which + 0.024 * sin(t * 6 + wave * 2) * t
        w = wide * (1 - 0.15 * sin(t * 9 + wave)) * (1 if t < 0.72 else (1 - (t - 0.72) / 0.28) ** 0.8) + 0.0016
        rows.append([Vector((sin(f + q * w / r) * (r - 0.012 * abs(q)), -cos(f + q * w / r) * (r - 0.012 * abs(q)), z + 0.02 * q * sin(wave) * t)) for q in (-1, 0, 1)])
    veils[which].append(sheet('strip', CLOTH, rows, lambda k, j, p: mix(mix(COAL2, LINING, 0.12 + 0.80 * (k / 5) ** 1.3), WORN, 0.30 * (k == 5) + 0.10 * (j != 1)), outward, thick=0.006))


# ================================================================ arms, gloves, lantern
def hand_frame(way, palm):
    """A hand is made with its fingers along -Y and its palm down."""
    d = Vector(way).normalized()
    n = Vector(palm)
    n = (n - d * n.dot(d)).normalized()
    return Matrix(((-d).cross(-n), -d, -n)).transposed()


def bend(S, W, l1, l2, pole):
    way = W - S
    d = min(way.length, (l1 + l2) * 0.999)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    return S + way * l1 * k + pole * l1 * math.sqrt(max(0, 1 - k * k))


L1, L2, HIDDEN = 0.49, 0.50, 0.43
#        wrist, fingers, palm, elbow goes towards
ARM = {-1: ((-0.440, -0.440, 1.885), (-0.20, -1, -0.06), (0.10, 0, -1), (-0.75, 0.55, -1.0)),
       1: ((0.170, 0.168, 1.560), (-1, 0.10, 0.16), (0.05, 1, 0.12), (1, 0.45, -0.10))}
SIDE = {-1: 'left', 1: 'right'}
JOINTS = (0.066, 0.054, 0.046, 0.038, 0.030)   # five where there should be three


def bony(pts, r, tip=0.55):
    """A glove finger through these joints, thick at each of them."""
    path, size = [], []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k = lerp(1.0, tip, i / (len(pts) - 1))
        path += [a, a.lerp(b, 0.5)]
        size += [r * k * 1.22, r * k * 0.86]
    k = r * tip
    path += [pts[-1] - (pts[-1] - pts[-2]) * 0.16, pts[-1]]
    size += [k * 1.02, k * 0.42]
    n = len(path) - 1
    return limb('finger', CLOTH, path, lambda t, a: size[round(t * n)], lambda t, a, p: mix(white(p), WHITE2, 0.62 * (round(t * n) % 2 == 0 and 0 < round(t * n) < n - 1)), 6, caps=(False, True))


def finger(q, t, curl_, long_, r=0.0112):
    """q: place in the row, -1 to 1. Gives the finger and its tip."""
    p = Vector((q * 0.0335, -0.098 + 0.009 * q * q, 0.002))
    pts, spread = [p], q * 0.10
    for angle, size in zip(curl_, JOINTS):
        a = math.radians(angle)
        p = p + Vector((sin(spread) * cos(a), -cos(spread) * cos(a), -sin(a))) * size * long_
        pts.append(p)
    return bony(pts, r), p


def palm_(t):
    parts = [tube('wrist', CLOTH, [(0, 0.022, 0), (0, 0, 0), (0, -0.03, 0)], lambda k: 0.0205 + 0.004 * k, 9), ball('palm', CLOTH, (0, -0.062, 0), (0.0385, 0.054, 0.0155), 3), ball('heel', CLOTH, (0.004 * t, -0.032, -0.003), (0.031, 0.034, 0.0185), 2)]
    for q in (-1, -0.34, 0.34, 1):
        parts.append(tube('root', CLOTH, [(q * 0.020, -0.045, 0.004), (q * 0.030, -0.080, 0.006), (q * 0.0335, -0.102 + 0.009 * q * q, 0.002)], lambda k: lerp(0.0090, 0.0125, k), 7))
    parts.append(tube('root', CLOTH, [(0.016 * t, -0.022, -0.004), (0.042 * t, -0.048, -0.012)], 0.0145, 8))
    obj = fuse(parts, 'palm', 0.0056, 2, 385)
    out = [paint(obj, lambda co, n: mix(white(co), WHITE2, 0.30 * bell(co.y + 0.012, 0.012)))]
    out.append(bony([Vector(p) for p in ((0.040 * t, -0.046, -0.011), (0.060 * t, -0.078, -0.020), (0.067 * t, -0.112, -0.030), (0.064 * t, -0.142, -0.043), (0.055 * t, -0.164, -0.058))], 0.0128, 0.62))
    for x in (-0.017, 0.0, 0.017):
        out.append(dye(tube('dart', CLOTH, [(x * 0.8, -0.036, 0.0168), (x, -0.062, 0.0172), (x * 1.15, -0.088, 0.0150)], 0.0021, 3), srgb('#5b6076')))
    return out


hands, fingers, LIMB = {}, {}, {}
curls = {-1: ((20, 36, 54, 70, 84), (24, 46, 70, 96, 118), (28, 52, 80, 106, 128), (30, 54, 82, 108, 130)),   # little finger first; the last two carry the chain
         1: ((30, 50, 66, 80, 92), (24, 42, 57, 70, 80), (17, 32, 45, 57, 66), (6, 13, 20, 27, 33))}
LONG = (0.82, 1.0, 1.08, 1.03)
for s in (-1, 1):
    t = -s
    hands[s], fingers[s] = palm_(t), []
    for i, q in enumerate((-1.0, -0.34, 0.34, 1.0)):
        k = i if t > 0 else 3 - i
        f, tip = finger(q, t, curls[s][k], LONG[k])
        fingers[s].append(f)
        if s > 0 and k == 3:
            TIP = tip
KNUCKLE = Vector((0, -0.096, 0.002))
HOOK = Vector((0.020, -0.172, -0.052))   # where the ring of the chain hangs, in the left hand

arms = {}
for s in (-1, 1):
    W, way, palm, pole = ARM[s]
    S, W = SHOULDER[s], Vector(W)
    E = bend(S, W, L1, L2, pole)
    LIMB[s] = S, E, W, Matrix.Translation(W) @ hand_frame(way, palm).to_4x4()
    u, d = (E - S).normalized(), (W - E).normalized()

    def crease(t, a, n, knee):
        near_ = bell(t - knee, 0.20)
        return (0.35 + 0.9 * near_) * cos(PI * t * n + 1.3 * sin(a + s)) + 0.55 * (1 - near_) * sin(3 * a + 5 * t + s)

    def sleeve(path, rows_, knee, caps):
        n = len(path) - 1

        def tone(t, a, p):
            w = crease(t, a, n, knee)
            return mix(coal(p), COAL2, clamp(-0.55 * w)) if w < 0 else mix(coal(p), WORN, 0.24 * w)
        return limb('sleeve', CLOTH, path, lambda t, a: table(rows_, t)[0] * (1 + 0.055 * crease(t, a, n, knee) * (0.03 < t < 0.97)), tone, 11, ref=(0, 1, 0), caps=caps)
    r1, r2 = 0.058, 0.041
    path = [S - u * 0.040] + [S + u * L1 * k / 9 for k in range(10)] + [E + u * 0.022, E + u * 0.036]
    upper = [sleeve(path, [(0, r1 * 0.60), (0.10, r1 * 1.0), (0.3, r1 * 0.95), (0.72, r2 * 1.02), (0.86, r2 * 1.05), (0.93, r2 * 0.90), (1, r2 * 0.40)], 0.84, (True, True))]
    end = L2 - 0.035
    path = [E - d * 0.036, E - d * 0.022] + [E + d * end * k / 9 for k in range(10)]
    lower = [sleeve(path, [(0, r2 * 0.40), (0.08, r2 * 0.90), (0.17, r2 * 1.05), (0.45, r2 * 0.92), (0.8, r2 * 0.90), (1, r2 * 1.06)], 0.16, (True, False))]
    side = d.orthogonal().normalized()
    up_ = d.cross(side)

    def round_(at, r, n=12):
        return [E + d * at + (side * cos(a) + up_ * sin(a)) * r for a in (k / n * TAU for k in range(n))]
    away = lambda p: (p - E) - d * (p - E).dot(d)
    lower.append(sheet('turnback', CLOTH, [round_(end - 0.070, r2 * 1.02), round_(end - 0.066, r2 * 1.22), round_(end - 0.060, r2 * 1.23), round_(end - 0.054, r2 * 1.23), round_(end + 0.002, r2 * 1.26)], lambda i, j, p: brassy(p, 0.3) if i in (1, 2) else mix(coal(p), WORN, 0.35 * (i == 4)), away, wrap=True, thick=0.004, back=lambda i, j, p: DARK))
    lower.append(sheet('cuff', CLOTH, [round_(end - 0.030, 0.0375), round_(end + 0.022, 0.0385)], lambda i, j, p: mix(WHITE, WHITE2, 0.35 * (i == 0)), away, wrap=True, thick=0.004, back=lambda i, j, p: mix(WHITE2, DARK, 0.5)))
    side_ = side * cos(2.2 * s) + up_ * sin(2.2 * s)
    for k in range(3):
        lower.append(move([spun('button', CLOTH, [(0.0072, -0.003), (0.0066, 0.002), (0, 0.0048)], 6, lambda i, a, p: GOLD)], Matrix.Translation(E + d * (end - 0.010 - 0.018 * k) + side_ * r2 * 1.26) @ side_.to_track_quat('Z', 'Y').to_matrix().to_4x4())[0])
    # inside the sleeve waits a second forearm in a white glove, much too long, with elbows of its own
    ats = [(0.012, 0.0205), (-0.010, 0.0225), (-0.030, 0.0190), (-0.075, 0.0185), (-0.125, 0.0195), (-0.145, 0.0262), (-0.165, 0.0195), (-0.225, 0.0190), (-0.275, 0.0200), (-0.295, 0.0275), (-0.315, 0.0205), (-0.37, 0.020), (-HIDDEN, 0.021)]
    n = len(ats) - 1
    reach_ = [limb('reach', CLOTH, [W + d * a for a, _ in ats], lambda t, a: ats[round(t * n)][1], lambda t, a, p: mix(white(p), WHITE2, 0.55 * (round(t * n) in (2, 4, 6, 8, 10)) + 0.2 * noise.noise(p * 50)), 8, caps=(True, True))]
    move(hands[s] + fingers[s], LIMB[s][3])
    arms[s] = upper, lower, reach_
TIP_WORLD = TIP

# ---- the lantern: a third bell, with a cold flame under it
GRIP = LIMB[-1][3] @ HOOK
HANGS = GRIP - Vector((0, 0, 0.190))
chain = []
for k in range(9):
    o = torus('link', BRASS, 0.0100, 0.0027, (0, 0, 0), (90, 0, 90 * (k % 2)), sides=7, tube_sides=3, scale=(0.75, 1.45, 1))
    chain.append(gild(place(o, GRIP - Vector((0, 0, 0.004 + 0.0222 * k))), 0.2))
chain.append(gild(place(torus('ring', BRASS, 0.0180, 0.0030, (0, 0, 0), (90, 0, 20), sides=12, tube_sides=4), GRIP + Vector((0, 0, 0.012))), 0.2))

frame = [torus('ring', BRASS, 0.0170, 0.0036, (0, 0, -0.012), (90, 0, 0), sides=12, tube_sides=4),
         spun('cap', BRASS, [(0.052, -0.122), (0.096, -0.128), (0.101, -0.121), (0.090, -0.106), (0.081, -0.086), (0.060, -0.062), (0.034, -0.052), (0.013, -0.048), (0.011, -0.038), (0.019, -0.033), (0.012, -0.024), (0, -0.023)], 15, lambda i, a, p: (SOOT, OLD, SHINE, GOLD, GOLD, OLD, GOLD, OLD, SOOT, SHINE, GOLD, GOLD)[i]),
         spun('foot', BRASS, [(0, -0.392), (0.012, -0.384), (0.013, -0.372), (0.007, -0.364), (0.026, -0.352), (0.070, -0.345), (0.096, -0.334), (0.097, -0.323), (0.076, -0.314), (0, -0.314)], 15, lambda i, a, p: (GOLD, SHINE, OLD, SOOT, OLD, OLD, GOLD, SHINE, OLD, DARK)[i])]
paint(frame[0], lambda co, n: GOLD)
for k in range(6):
    a = (k + 0.5) / 6 * TAU
    frame.append(dye(tube('bar', BRASS, [(cos(a) * r, sin(a) * r, z) for r, z in ((0.080, -0.318), (0.0862, -0.22), (0.079, -0.122))], 0.0052, 4), OLD, 0.4))
for z in (-0.300, -0.138):
    frame.append(dye(torus('hoop', BRASS, 0.0800, 0.0036, (0, 0, z), sides=15, tube_sides=3), GOLD, 0.4))
glass = [spun('glass', SOFT, [(0.070, -0.318), (0.0765, -0.27), (0.0785, -0.22), (0.0765, -0.17), (0.069, -0.120)], 18, lambda i, a, p: (1, 1, 1))]
flames = []
for k in range(6):   # on every pane the flame behind it
    a0, lean = k / 6 * TAU, 0.05 * (-1) ** k
    rows = []
    for t, w in ((0, 0.12), (0.07, 0.27), (0.19, 0.35), (0.34, 0.33), (0.52, 0.21), (0.74, 0.09), (1, 0.010)):
        z = lerp(-0.303, -0.150, t)
        r = table([(-0.318, 0.070), (-0.27, 0.0765), (-0.22, 0.0785), (-0.17, 0.0765), (-0.120, 0.069)], z)[0] + 0.0020
        rows.append([Vector((cos(a) * r, sin(a) * r, z)) for a in (a0 + q * w + lean * sin(t * 5) * t for q in (-1, 0, 1))])
    flames.append(sheet('flame', FLAME, rows, lambda i, j, p: (1, 1, 1), outward))
bake_ao(frame, rays=12, reach=0.05, floor=0.5)
lantern = move([*frame, *glass, *flames], Matrix.Translation(HANGS)) + chain
LIGHT = HANGS + Vector((0, 0, -0.225))

# ---------------------------------------------------------------- light and shadow, then the nodes
groups = {'dome': dome, 'button': button, 'head': head, 'glimmer': glimmer, 'torso': body + metal + silks, 'skirt': skirt, 'veil_1': veils[1], 'veil_2': veils[2], 'lantern': lantern,
          **{f'{SIDE[s]}Arm': arms[s][0] for s in arms}, **{f'{SIDE[s]}Forearm': arms[s][1] for s in arms}, **{f'{SIDE[s]}Reach': arms[s][2] for s in arms}, **{f'{SIDE[s]}Hand': hands[s] for s in arms}, **{f'{SIDE[s]}Fingers': fingers[s] for s in arms}}
print('TRIANGLES', {k: count(v) for k, v in groups.items()}, sum(count(v) for v in groups.values()))
bake_ao(dome + head + button + glimmer, rays=20, reach=0.09, floor=0.34, power=1.0)
bake_ao(body + metal + silks, rays=18, reach=0.12, floor=0.30, power=1.05)
bake_ao(skirt + veils[1] + veils[2], rays=18, reach=0.26, floor=0.26, power=1.05)
for s in arms:
    bake_ao(arms[s][0], rays=10, reach=0.10, floor=0.4)
    bake_ao(arms[s][1], rays=12, reach=0.06, floor=0.4)
    bake_ao(hands[s] + fingers[s], rays=16, reach=0.035, floor=0.42, power=1.0)
    paint(arms[s][2][0], lambda co, n: 0.92)
blue = srgb('#9fc4ff')
for o in head:   # the light that comes out from under the bell
    paint(o, lambda co, n: mix((1, 1, 1), blue, 0.6 * clamp(-n.z)))
if any(o.name.startswith('coat') for o in body):
    for o in body + silks:
        paint(o, lambda co, n: mix((1, 1, 1), (0.95, 1.12, 1.45), ease(co.z, 1.98, 2.12) * clamp(n.z + 0.5)))


def node(name, at, objs, parent=None):
    HINGE[name] = (Vector(at), parent)
    return pivot(name, at, objs, bpy.data.objects[parent] if parent else None)


node('hover', WAIST, [])
node('skirt', WAIST, skirt, 'hover')
node('veil_1', WAIST, veils[1], 'hover')
node('veil_2', WAIST, veils[2], 'hover')
node('spine', WAIST, body + metal + silks, 'hover')
node('head', NECK, head, 'spine')
JAW = BELL + Vector((0, 0.196, SLOT))
node('dome', JAW, dome, 'head')
node('button', CROWN, button, 'dome')
node('glimmer', BELL, glimmer, 'head')
for s, side in SIDE.items():
    S, E, W, M = LIMB[s]
    node(f'{side}Arm', S, arms[s][0], 'spine')
    node(f'{side}Forearm', E, arms[s][1], f'{side}Arm')
    node(f'{side}Reach', W, arms[s][2], f'{side}Forearm')
    node(f'{side}Hand', W, hands[s], f'{side}Reach')
    node(f'{side}Fingers', M @ KNUCKLE, fingers[s], f'{side}Hand')
node('lantern', GRIP, lantern, 'leftHand')


# ================================================================ movement
"""
Every picture is worked out from plain settings: how he leans, and where each hand is, which way its fingers point and
its palm looks. The lantern always hangs straight down, whatever the hand does, except for the swing it is given.
"""
REST = {'hover.l': (0, 0, 0), 'hover.r': (0, 0, 0), 'spine.r': (0, 0, 0), 'head.l': (0, 0, 0), 'head.r': (0, 0, 0), 'dome.r': (0, 0, 0), 'button.l': (0, 0, 0), 'glimmer.s': (1, 1, 1),
        'skirt.r': (0, 0, 0), 'skirt.s': (1, 1, 1), 'veil_1.r': (0, 0, 0), 'veil_1.s': (1, 1, 1), 'veil_2.r': (0, 0, 0), 'veil_2.s': (1, 1, 1),
        'chain.w': (0, 0, 0), 'lantern.w': (0, 0, 0), 'tap': (0,), 'up': (0,)}
for s, side in SIDE.items():
    W, way, palm, pole = ARM[s]
    REST.update({f'{side}.at': W, f'{side}.way': tuple(Vector(way).normalized()), f'{side}.palm': tuple(Vector(palm).normalized()), f'{side}.pole': tuple(Vector(pole).normalized()),
                 f'{side}.ext': (0,), f'{side}.body': (1,), f'{side}.sh': (0, 0, 0), f'{side}.fingers': (0, 0, 0)})
# the right hand above the bell, the tip of its first finger on the button (seen from the head)
TAP_TURN = hand_frame((-0.30, -0.06, -1), (-1, 0.10, 0.30))
TAP = Matrix.Translation(BELL + TOP - TAP_TURN @ TIP) @ TAP_TURN.to_4x4()
missed = {}


def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


class Angles:
    """Keeps angles running on from picture to picture, so nothing flips."""

    def __init__(self):
        self.before = {}

    def __call__(self, name, matrix):
        angles = matrix.to_euler('XYZ', self.before[name]) if name in self.before else matrix.to_euler('XYZ')
        self.before[name] = angles
        return tuple(math.degrees(x) for x in angles)


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def blend(a, b, t):
    """Between two placings."""
    if t <= 0:
        return a
    if t >= 1:
        return b
    return Matrix.Translation(a.translation.lerp(b.translation, t)) @ a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix().to_4x4()


def solve(v, angles):
    pose, world = {}, {None: Matrix.Identity(4)}

    def put(name, l=(0, 0, 0), r=(0, 0, 0), s=None):
        at, up = HINGE[name]
        base = HINGE[up][0] if up else Vector()
        world[name] = world[up] @ Matrix.Translation(at - base + Vector(l)) @ turned(r).to_4x4()
        pose[name] = {'l': tuple(l), 'r': tuple(r), **({'s': tuple(s)} if s else {})}
    put('hover', v['hover.l'], v['hover.r'])
    for k in ('skirt', 'veil_1', 'veil_2'):
        put(k, r=v[f'{k}.r'], s=v[f'{k}.s'])
    put('spine', r=v['spine.r'])
    put('head', v['head.l'], v['head.r'])
    put('dome', r=v['dome.r'])
    put('button', v['button.l'])
    put('glimmer', s=v['glimmer.s'])
    carried, cap = world['spine'] @ Matrix.Translation(-HINGE['spine'][0]), world['dome'] @ Matrix.Translation(-HINGE['dome'][0])
    for s, side in SIDE.items():
        S, E, W, M = LIMB[s]
        ext = v[f'{side}.ext'][0]
        l2 = L2 + ext
        want = Matrix.Translation(v[f'{side}.at']) @ hand_frame(v[f'{side}.way'], v[f'{side}.palm']).to_4x4()
        want = blend(want, carried @ want, clamp(v[f'{side}.body'][0]))
        if s > 0:
            want = blend(want, cap @ Matrix.Translation((0, 0, v['up'][0])) @ TAP, clamp(v['tap'][0]))
        shoulder = world['spine'] @ (S - HINGE['spine'][0] + Vector(v[f'{side}.sh']))
        way = want.translation - shoulder
        if way.length > (L1 + l2) * 0.999:
            missed[side] = max(missed.get(side, 0), way.length - (L1 + l2) * 0.999)
        d = clamp(way.length, abs(L1 - l2) + 0.02, (L1 + l2) * 0.999)
        way.normalize()
        pole = carried.to_3x3() @ Vector(v[f'{side}.pole'])
        pole = (pole - way * pole.dot(way)).normalized()
        k = clamp((L1 * L1 + d * d - l2 * l2) / (2 * L1 * d), -1, 1)
        bone1 = way * L1 * k + pole * L1 * math.sqrt(1 - k * k)
        bone2 = way * d - bone1
        normal, rest = bone1.cross(bone2), (E - S).cross(W - E)
        r1, r2 = axes(bone1, normal) @ axes(E - S, rest).transposed(), axes(bone2, normal) @ axes(W - E, rest).transposed()
        r3 = want.to_3x3() @ M.to_3x3().transposed()
        pose[f'{side}Arm'] = {'l': v[f'{side}.sh'], 'r': angles(f'{side}Arm', world['spine'].to_3x3().transposed() @ r1)}
        pose[f'{side}Forearm'] = {'r': angles(f'{side}Forearm', r1.transposed() @ r2)}
        pose[f'{side}Reach'] = {'l': tuple((W - E).normalized() * ext)}
        pose[f'{side}Hand'] = {'r': angles(f'{side}Hand', r2.transposed() @ r3)}
        # fingers fold about the hand's own cross line
        across = M.to_3x3().col[0]
        pose[f'{side}Fingers'] = {'r': angles(f'{side}Fingers', Matrix.Rotation(math.radians(v[f'{side}.fingers'][0]), 3, across) @ Matrix.Rotation(math.radians(v[f'{side}.fingers'][2]), 3, M.to_3x3().col[2]))}
        if s < 0:
            face = Matrix.Rotation(math.radians(v['hover.r'][2]), 3, 'Z')
            hang = [0.45 * p + 0.55 * q for p, q in zip(v['chain.w'], v['lantern.w'])]
            pose['lantern'] = {'r': angles('lantern', r3.transposed() @ face @ turned(hang))}
    return pose


def between(keys):
    """Smooth settings between key pictures [(seconds, settings)], without overshooting them. What a key does not name is as in IDLE."""
    keys = [(t, {**IDLE, **spec}) for t, spec in keys]
    times = [t for t, _ in keys]
    lines = {}
    for k in IDLE:
        rows = [spec[k] for _, spec in keys]
        slopes = []
        for i in range(len(rows)):
            if i in (0, len(rows) - 1):
                slopes.append((0,) * len(rows[0]))
                continue
            left = [(b - a) / (times[i] - times[i - 1]) for a, b in zip(rows[i - 1], rows[i])]
            right = [(b - a) / (times[i + 1] - times[i]) for a, b in zip(rows[i], rows[i + 1])]
            slopes.append(tuple(2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(left, right)))
        lines[k] = rows, slopes

    def at(t):
        i = max(0, min(len(times) - 2, sum(1 for x in times if x <= t + 1e-9) - 1))
        h = times[i + 1] - times[i]
        x = clamp((t - times[i]) / h)
        a, b, c, d = 2 * x ** 3 - 3 * x * x + 1, x ** 3 - 2 * x * x + x, -2 * x ** 3 + 3 * x * x, x ** 3 - x * x
        return {k: tuple(a * p + b * h * m + c * q + d * h * n for p, m, q, n in zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])) for k, (rows, slopes) in lines.items()}
    return at


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def quiver(t, at, fast, fade):
    """A knock at time `at` that dies away."""
    q = t - at
    return sin(TAU * fast * q) * math.exp(-q / fade) if q > 0 else 0.0


def glide(u):
    """He comes. Nothing walks, nothing swings in step: only the coat, the strips and the lantern are always a little late."""
    a = u * TAU
    v = dict(REST)
    v['hover.l'] = (0.012 * sin(a + 0.6), 0, 0.016 * cos(a))
    v['hover.r'] = (4.0 + 0.7 * sin(a), 0.9 * sin(a + 0.9), 0)
    v['spine.r'] = (3.0 + 0.8 * sin(a - 0.5), -1.0 * sin(a + 0.5), 1.4 * sin(a + 0.3))
    v['head.r'] = (4.0 + 0.8 * sin(a - 1.0), 3.4 * sin(a - 0.4), 2.0 * sin(a - 0.9))
    v['skirt.r'] = (6.3 + 1.9 * sin(a - 1.1), 1.6 * sin(a + 0.1), 2.2 * sin(a - 0.6))
    v['skirt.s'] = (1 + 0.012 * sin(2 * a), 1 + 0.012 * sin(2 * a + 1), 1)
    v['veil_1.r'] = (9.2 + 2.9 * sin(a - 1.9), 2.6 * sin(a - 0.8), 4.5 * sin(a - 1.5))
    v['veil_2.r'] = (8.2 + 2.8 * sin(a - 2.6), 2.8 * sin(a - 1.5), -4.5 * sin(a - 2.0))
    v['veil_1.s'] = (1 + 0.030 * sin(2 * a - 1), 1 + 0.030 * sin(2 * a), 1 + 0.018 * sin(2 * a + 1))
    v['veil_2.s'] = (1 + 0.030 * sin(2 * a + 1.5), 1 + 0.030 * sin(2 * a + 2.5), 1 + 0.018 * sin(2 * a - 1.2))
    v['chain.w'] = (9.0 + 4.0 * sin(a - 0.9), 4.6 * sin(a - 0.2), 0)
    v['lantern.w'] = (11.5 + 5.0 * sin(a - 1.4), 6.0 * sin(a - 0.7), 9 * sin(a - 1.2))
    v['left.at'] = plus(REST['left.at'], (0, 0.006 * sin(a - 0.8), 0.010 * sin(a - 1.0)))
    v['right.at'] = plus(REST['right.at'], (0, 0, 0.004 * sin(a - 1.0)))
    v['right.fingers'] = (4 * sin(2 * a - 0.5), 0, 0)
    k = 1 + 0.10 * sin(3 * a) + 0.06 * sin(7 * a + 1)
    v['glimmer.s'] = (1, 1, k)
    return v


IDLE = glide(0.0)


def play(stage, name, seconds, spec_at):
    n = round(seconds * moves.FPS)
    missed.clear()
    angles = Angles()
    stage.clip(name, [(i / moves.FPS, solve(spec_at(i / n), angles)) for i in range(n + 1)])
    print('CLIP', name, n, 'frames;', 'out of reach: ' + ', '.join(f'{k} {d * 100:.1f} cm' for k, d in missed.items()) if missed else 'all in reach')


def arm(side, at=None, way=None, palm=None, pole=None, ext=None, body_=None, sh=None, fold=None):
    out = {}
    for k, x in (('at', at), ('way', way), ('palm', palm), ('pole', pole), ('sh', sh)):
        if x is not None:
            out[f'{side}.{k}'] = tuple(Vector(x).normalized()) if k in ('way', 'palm', 'pole') else tuple(x)
    for k, x in (('ext', ext), ('body', body_)):
        if x is not None:
            out[f'{side}.{k}'] = (x,)
    if fold is not None:
        out[f'{side}.fingers'] = (fold, 0, 0)
    return out


def concierge(stage):
    play(stage, 'glide', 2.4, glide)

    # ---- ring: the polite hand comes out from behind him, taps twice on his own head, and he feels it
    over = {'tap': (1,), **arm('right', pole=(1, 0.25, 0.15), ext=0.06)}
    ring = between([
        (0.00, {}),
        (0.12, {'head.r': (4, -7, -4), 'spine.r': (1, -1, 2), **arm('right', (0.62, 0.05, 1.98), (0.25, -0.25, 1), (-1, 0, 0.2), (1, 0.6, -0.5), ext=0.03)}),
        (0.185, {'head.r': (4, 3, -2), 'spine.r': (1, 0, 0), **arm('right', (0.52, -0.02, 2.62), (-0.35, -0.25, 1), (-1, 0, -0.2), (1, 0.4, -0.2), ext=0.05)}),
        (0.245, {**over, 'up': (0.085,), 'head.r': (5, 5, 0), 'spine.r': (1, 0, 0), 'right.fingers': (-10, 0, 0)}),
        (0.30, {**over, 'up': (-0.012,), 'button.l': (0, 0, -0.012), 'head.r': (7, 4, 0), 'head.l': (0, 0, -0.006), 'glimmer.s': (1, 1, 1.35), 'right.fingers': (4, 0, 0)}),
        (0.37, {**over, 'up': (0.070,), 'head.r': (6, 4, 0), 'right.fingers': (-12, 0, 0)}),
        (0.43, {**over, 'up': (-0.013,), 'button.l': (0, 0, -0.013), 'head.r': (8, 4, 0), 'head.l': (0, 0, -0.008), 'glimmer.s': (1, 1, 1.45), 'right.fingers': (4, 0, 0)}),
        (0.50, {**over, 'up': (0.075,), 'head.r': (6, 2, 0), 'right.fingers': (-14, 0, 0)}),
        (0.57, {**over, 'up': (0.090,), 'head.r': (6, 0, 0), 'right.fingers': (-10, 0, 0)}),
        (0.645, {'head.r': (5, -1, 0), **arm('right', (0.55, 0.0, 2.58), (-0.15, -0.2, 1), (-1, 0.2, 0), (1, 0.4, -0.2), ext=0.05)}),
        (0.76, {'head.r': (4, -2, 0), **arm('right', (0.62, 0.10, 1.90), (0.35, 0.10, 0.8), (-0.4, 1, 0.2), (1, 0.6, -0.4), ext=0.02)}),
        (0.90, {})])

    def ringing(u):
        t = u * 0.9
        v = ring(t)
        shake = 5.5 * quiver(t, 0.30, 9.5, 0.075) + 8.5 * quiver(t, 0.43, 9.5, 0.120) * (1 - ease(t, 0.76, 0.88))
        v['head.r'] = plus(v['head.r'], (0.30 * shake, 0.55 * shake, shake))
        v['spine.r'] = plus(v['spine.r'], (0, -0.10 * shake, -0.16 * shake))
        late = 3.5 * quiver(t, 0.33, 7.0, 0.10) + 5.0 * quiver(t, 0.46, 7.0, 0.13) * (1 - ease(t, 0.76, 0.88))
        v['chain.w'] = plus(v['chain.w'], (0.4 * late, 0.7 * late, 0))
        v['lantern.w'] = plus(v['lantern.w'], (0.6 * late, 1.1 * late, 2 * late))
        return v
    play(stage, 'ring', 0.9, ringing)

    # ---- turn: once round, like a revolving door
    out_ = arm('left', (-0.70, -0.30, 1.93), (-1, -0.55, 0.05), (0.1, 0.1, -1), (-0.4, 0.9, -0.8))
    turn = between([
        (0.00, {}),
        (0.09, {'hover.r': (3, 0, -13), 'spine.r': (3, 0, -10), 'head.r': (7, 0, -9), 'skirt.r': (4, 0, 7), 'veil_1.r': (6, 0, 11), 'veil_2.r': (6, 0, 13), 'hover.l': (0, 0, 0.004)}),
        (0.24, {'hover.r': (0, 0, 118), 'spine.r': (0, 0, 13), 'head.r': (5, 0, 15), 'skirt.r': (0, 0, -20), 'veil_1.r': (0, 0, -34), 'veil_2.r': (0, 0, -42), 'hover.l': (0, 0, 0.040), 'skirt.s': (1.20, 1.20, 0.97), 'veil_1.s': (1.26, 1.26, 0.97), 'veil_2.s': (1.32, 1.32, 0.95), **out_, 'chain.w': (22, 34, 0), 'lantern.w': (30, 42, 30)}),
        (0.37, {'hover.r': (0, 0, 246), 'spine.r': (0, 0, 9), 'head.r': (5, 0, 8), 'skirt.r': (0, 0, -22), 'veil_1.r': (0, 0, -40), 'veil_2.r': (0, 0, -52), 'hover.l': (0, 0, 0.050), 'skirt.s': (1.34, 1.34, 0.93), 'veil_1.s': (1.42, 1.42, 0.93), 'veil_2.s': (1.50, 1.50, 0.90), **out_, 'chain.w': (24, 50, 0), 'lantern.w': (32, 60, 60)}),
        (0.51, {'hover.r': (3, 0, 352), 'spine.r': (2, 0, 4), 'head.r': (7, 0, 0), 'skirt.r': (3, 0, 4), 'veil_1.r': (5, 0, 0), 'veil_2.r': (5, 0, -6), 'hover.l': (0, 0, 0.022), 'skirt.s': (1.15, 1.15, 0.98), 'veil_1.s': (1.24, 1.24, 0.97), 'veil_2.s': (1.32, 1.32, 0.96), **arm('left', (-0.52, -0.42, 1.89), (-0.45, -1, 0)), 'chain.w': (0, 26, 0), 'lantern.w': (-4, 36, 30)}),
        (0.60, {'hover.r': (4, 0, 363), 'spine.r': (3, 0, -2), 'head.r': (7, 0, -1), 'skirt.r': (4.5, 0, 9), 'veil_1.r': (7, 0, 15), 'veil_2.r': (7, 0, 14), 'hover.l': (0, 0, 0.012), 'skirt.s': (1.03, 1.03, 1), 'veil_1.s': (1.07, 1.07, 1), 'veil_2.s': (1.10, 1.10, 1), 'chain.w': (4, -8, 0), 'lantern.w': (4, -10, 8)}),
        (0.70, {'hover.r': plus(IDLE['hover.r'], (0, 0, 360))})])
    play(stage, 'turn', 0.7, lambda u: turn(u * 0.7))

    # ---- bow: slow and exact; the light goes aside and shows the way, and from below he looks whether you are going
    aside = arm('left', (-0.97, -0.28, 1.600), (-1, -0.30, -0.04), (0.0, -0.35, -1), (-0.2, 0.9, -0.5), body_=0)
    deep = {'hover.l': (0.0, 0.17, -0.030), 'hover.r': (4, 0, 0), 'spine.r': (58, 0, 0), 'head.r': (15, 0, 0), 'skirt.r': (-4, 0, 0), 'veil_1.r': (-7, 0, 0), 'veil_2.r': (-6, 0, 0), **aside, 'chain.w': (0, 0, 0), 'lantern.w': (0, 0, 0)}
    bow = between([
        (0.00, {}),
        (0.26, {'hover.l': (0, 0.02, 0.034), 'hover.r': (1, 0, 0), 'spine.r': (-5, 0, 0), 'head.r': (0, 0, 0), 'skirt.r': (3, 0, 0), **arm('left', (-0.50, -0.42, 1.99), (-0.35, -1, 0.15)), 'chain.w': (3, 0, 0), 'lantern.w': (3, 0, 0)}),
        (0.62, {'hover.l': (0, 0.10, 0.004), 'hover.r': (3, 0, 0), 'spine.r': (29, 0, 0), 'head.r': (11, 0, 0), 'skirt.r': (-1, 0, 0), 'veil_1.r': (-1, 0, 0), 'veil_2.r': (0, 0, 0), **arm('left', (-0.84, -0.50, 1.80), (-0.9, -0.75, 0.05), (0, -0.2, -1), (-0.4, 0.8, -0.7), body_=0), 'chain.w': (4, -20, 0), 'lantern.w': (4, -26, -10)}),
        (0.98, {**deep, 'chain.w': (0, 9, 0), 'lantern.w': (0, 14, 6)}),
        (1.12, {**deep, 'chain.w': (0, -4, 0), 'lantern.w': (0, -7, -2)}),
        (1.27, {**deep, 'head.r': (-16, 9, 0), 'chain.w': (0, 1.5, 0), 'lantern.w': (0, 3, 0)}),
        (1.46, {**deep, 'head.r': (-17, 10, 0)}),
        (1.60, {**deep, 'spine.r': (55, 0, 0), 'head.r': (12, 1, 0)}),
        (1.92, {'hover.l': (0, 0.06, 0.006), 'hover.r': (4, 0, 0), 'spine.r': (22, 0, 0), 'head.r': (12, 0, 0), 'skirt.r': (6, 0, 0), 'veil_1.r': (10, 0, 0), 'veil_2.r': (9, 0, 0), **arm('left', (-0.70, -0.52, 1.80), (-0.6, -1, 0.05), body_=0.4), 'chain.w': (5, 18, 0), 'lantern.w': (6, 24, 8)}),
        (2.20, {})])
    play(stage, 'bow', 2.2, lambda u: bow(u * 2.2))

    # ---- grab: the manners come off
    def claws(x, y, z, way, palm, ext, fold, low=0.0):
        return {**arm('left', (-x, y, z), (-way[0], *way[1:]), (-palm[0], *palm[1:]), (-0.8, 0.5, -0.35), ext, 0, (0, 0, 0.02), fold), **arm('right', (x, y, z - low), way, palm, (0.8, 0.5, -0.35), ext, 0, (0, 0, 0.02), fold)}
    sunk = {'skirt.s': (1.34, 1.34, 0.735), 'veil_1.s': (1.42, 1.42, 0.74), 'veil_2.s': (1.46, 1.46, 0.73), 'skirt.r': (-2, 0, 0), 'veil_1.r': (-3, 0, 6), 'veil_2.r': (-3, 0, -6)}
    grab = between([
        (0.00, {}),
        (0.09, {'hover.l': (0, 0.05, 0.050), 'hover.r': (-3, 0, 0), 'spine.r': (-9, 0, 0), 'head.r': (-9, 22, 0), 'skirt.r': (8, 0, 0), **claws(0.60, 0.02, 2.02, (0.5, -0.2, 1), (-1, -0.3, 0), 0.08, 0), 'chain.w': (0, 10, 0), 'lantern.w': (0, 6, 0), 'dome.r': (-3, 0, 0)}),
        (0.23, {'hover.l': (0, 0.08, 0.040), 'hover.r': (-4, 0, 0), 'spine.r': (-7, 0, 0), 'head.r': (2, 25, 0), 'dome.r': (-14, 0, 0), 'skirt.s': (1.05, 1.05, 1), **claws(0.98, -0.30, 2.42, (0.35, -0.65, 1), (-0.6, -1, -0.2), 0.36, -26), 'chain.w': (-10, 30, 0), 'lantern.w': (-16, 44, 20), 'glimmer.s': (1, 1, 1.2)}),
        (0.31, {'hover.l': (0, 0.08, 0.030), 'hover.r': (-4, 0, 0), 'spine.r': (-6, 0, 0), 'head.r': (3, 23, 0), 'dome.r': (-20, 0, 0), 'skirt.s': (1.06, 1.06, 1), **claws(1.00, -0.36, 2.44, (0.30, -0.8, 0.9), (-0.6, -1, -0.3), 0.41, -32), 'chain.w': (-4, 34, 0), 'lantern.w': (-4, 46, 26), 'glimmer.s': (1, 1, 1.25)}),
        (0.45, {**sunk, 'hover.l': (0, 0.10, -0.290), 'hover.r': (5, 0, 0), 'spine.r': (36, 0, 0), 'head.r': (-6, -6, 0), 'dome.r': (-58, 0, 0), **claws(0.58, -0.76, 1.96, (-0.30, -1, 0.35), (-0.8, -0.4, -0.5), 0.42, -24, 0.14), 'chain.w': (-46, 6, 0), 'lantern.w': (-62, 8, 0), 'glimmer.s': (1, 1, 1.7)}),
        (0.53, {**sunk, 'hover.l': (0, 0.08, -0.300), 'hover.r': (5, 0, 0), 'spine.r': (39, 0, 0), 'head.r': (-4, 8, 0), 'dome.r': (-76, 0, 0), **claws(0.45, -0.80, 1.88, (-0.45, -1, 0.05), (-0.8, 0.0, -0.6), 0.42, -8, 0.20), 'chain.w': (-20, -10, 0), 'lantern.w': (-24, -14, 0), 'glimmer.s': (1, 1, 2.3)}),
        (0.66, {**sunk, 'hover.l': (0, 0.05, -0.305), 'hover.r': (5, 0, 0), 'spine.r': (41, 0, 0), 'head.r': (-2, -7, 0), 'dome.r': (-68, 0, 0), **claws(0.39, -0.80, 1.86, (-0.50, -1, 0.0), (-0.8, 0.2, -0.6), 0.42, 0, 0.24), 'chain.w': (14, 6, 0), 'lantern.w': (18, 8, 0), 'glimmer.s': (1, 1, 1.9)}),
        (0.80, {**sunk, 'hover.l': (0, 0.02, -0.300), 'hover.r': (5, 0, 0), 'spine.r': (43, 0, 0), 'head.r': (0, 0, 0), 'dome.r': (-80, 0, 0), **claws(0.35, -0.82, 1.84, (-0.55, -1, 0.0), (-0.8, 0.3, -0.6), 0.42, 8, 0.26), 'chain.w': (-6, 0, 0), 'lantern.w': (-8, 0, 0), 'glimmer.s': (1, 1, 2.5)})])

    def grabbing(u):
        t = u * 0.8
        v = grab(t)
        k = ease(t, 0.44, 0.52)
        v['head.r'] = plus(v['head.r'], (1.6 * k * sin(t * 88), 2.2 * k * sin(t * 71), 1.8 * k * sin(t * 80 + 1)))
        v['dome.r'] = plus(v['dome.r'], (3.0 * k * sin(t * 76 + 2), 0, 0))
        return v
    play(stage, 'grab', 0.8, grabbing)

    # ---- wait_2: he stands and waits. The light comes up to your face, then the bell tips over to listen: tick, tick, tick,
    # like a clock that is wound. Behind his back three fingers drum. Then everything goes back as if it had never moved.
    lit = arm('left', (-0.285, -0.690, 2.175), (0.02, -1, 0.16), (0.05, 0, -1), (-0.8, 0.5, -0.9))
    listen = between([
        (0.00, {}),
        (0.34, {'spine.r': (1.0, -1, 2), 'head.r': (5, 1, 3), 'hover.l': (0, 0.015, 0.004), **arm('left', (-0.470, -0.430, 1.850), (-0.24, -1, -0.12))}),
        (0.78, {'spine.r': (5.5, -1, -4), 'head.r': (3, 0, -4), 'hover.l': (0, -0.030, 0.012), **lit, 'chain.w': (22, 2, 0), 'lantern.w': (28, 2, -6)}),
        (0.94, {'spine.r': (6.5, -1, -5), 'head.r': (3, 0, -5), 'hover.l': (0, -0.036, 0.010), **lit, 'chain.w': (2, 4, 0), 'lantern.w': (0, 6, 0)}),
        (1.12, {'spine.r': (6.5, -1, -5), 'head.r': (3, 0, -5), **lit, 'chain.w': (12, 3, 0), 'lantern.w': (14, 3, 0)}),
        (1.155, {'spine.r': (6.5, -1, -5), 'head.r': (4, 9, -5), **lit}),
        (1.29, {'spine.r': (6.6, -1, -5), 'head.r': (4, 9, -5), **lit}),
        (1.325, {'spine.r': (6.8, -1, -5), 'head.r': (5, 18, -6), **lit, 'glimmer.s': (1, 1, 1.2)}),
        (1.53, {'spine.r': (6.8, -1, -5), 'head.r': (5, 18, -6), **lit, 'glimmer.s': (1, 1, 1.2)}),
        (1.57, {'spine.r': (8.0, 2, -6), 'head.r': (6, 29, -8), **lit, 'glimmer.s': (1, 1, 1.55)}),
        (2.24, {'spine.r': (9.0, 2.5, -6), 'head.r': (7, 30, -8), **lit, 'glimmer.s': (1, 1, 1.5)}),
        (2.29, {'spine.r': (6.8, -1, -5), 'head.r': (5, 13, -5), **lit, 'glimmer.s': (1, 1, 1.1)}),
        (2.42, {'spine.r': (6.2, -1, -4), 'head.r': (5, 13, -5), **arm('left', (-0.300, -0.670, 2.150), (0.00, -1, 0.13))}),
        (2.47, {'spine.r': (5.8, -1, -3), 'head.r': (4, 0, -3), **arm('left', (-0.320, -0.640, 2.110), (-0.03, -1, 0.09))}),
        (2.82, {'spine.r': (2.6, 0, 1), 'head.r': (4, -2, 0), 'hover.l': (0, 0.010, 0.012), **arm('left', (-0.446, -0.452, 1.872), (-0.21, -1, -0.09)), 'chain.w': (-2, 3, 0), 'lantern.w': (-4, 4, 0)}),
        (3.00, {'chain.w': (12, 1, 0), 'lantern.w': (15, 1, 0)}),
        (3.20, {})])

    def waiting(u):
        t, a = u * 3.2, u * TAU
        v, slow, first = listen(t), glide(u), glide(0.0)
        for k in ('skirt.r', 'skirt.s', 'veil_1.r', 'veil_2.r', 'veil_1.s', 'veil_2.s', 'hover.r', 'hover.l'):   # the cloth goes on breathing
            v[k] = tuple(x + (y - z) for x, y, z in zip(v[k], slow[k], first[k]))
        tick = 3.2 * quiver(t, 1.155, 11, 0.05) + 3.6 * quiver(t, 1.325, 11, 0.05) + 5.0 * quiver(t, 1.57, 11, 0.09) + 3.0 * quiver(t, 2.29, 11, 0.05) + 3.0 * quiver(t, 2.47, 11, 0.06)
        k = 1 - ease(t, 2.8, 3.1)
        v['head.r'] = plus(v['head.r'], (0.25 * tick * k, 0.6 * tick * k, 0.5 * tick * k))
        v['lantern.w'] = plus(v['lantern.w'], (0.5 * tick * k, 0.9 * tick * k, 0))
        drum = sum(math.exp(-((t - at) / 0.030) ** 2) for at in (1.80, 1.885, 1.97)) - 0.5 * math.exp(-((t - 1.70) / 0.06) ** 2)
        v['right.fingers'] = plus(v['right.fingers'], (17 * drum, 0, 0))
        v['glimmer.s'] = (1, 1, v['glimmer.s'][2] * (1 + 0.08 * sin(3 * a)))
        return v
    play(stage, 'wait_2', 3.2, waiting)


CLIPS = {'glide': 72, 'ring': 27, 'turn': 21, 'bow': 66, 'grab': 24, 'wait_2': 96}


# ================================================================ out of the door
def export():
    """The same GLB settings as hotel_kit.finish."""
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            paint(obj)
        if 'hinge' in obj:
            del obj['hinge']
    moves.CREATURES[NAME] = (concierge, 'float')
    made = moves.animate(NAME)
    for obj in bpy.data.objects:
        if obj.type == 'EMPTY':
            print('NODE', obj.name, '<', obj.parent.name if obj.parent else '-', [round(x, 3) for x in HINGE.get(obj.name, (Vector(), 0))[0]], [(count([c]), [m.name for m in c.data.materials]) for c in obj.children if c.type == 'MESH'])
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f'{NAME}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False,
                              export_morph=False, export_extras=False, export_cameras=False, export_lights=False,
                              export_optimize_animation_keep_anim_object=True)  # or a part that keeps still away from its resting place would jump back to it
    slim(path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    print(f'MODEL {NAME}: {count(meshes)} triangles, about {sum(len(o.data.materials) for o in meshes)} draw calls, {len({m.name for o in meshes for m in o.data.materials})} materials, {os.path.getsize(path) / 1024:.0f} KB, clips: {", ".join(made)}')


def slim(path):
    """Leaves out of the GLB every movement that never moves (a scale of 1 all through every clip) and data stored twice."""
    import json
    import struct
    raw = open(path, 'rb').read()
    n = struct.unpack_from('<I', raw, 12)[0]
    doc, data = json.loads(raw[20:20 + n]), raw[28 + n:]
    acc, views = doc['accessors'], doc['bufferViews']

    def chunk(i):
        v = views[acc[i]['bufferView']]
        at = v.get('byteOffset', 0) + acc[i].get('byteOffset', 0)
        if 'raw' in acc[i]:
            return acc[i]['raw']
        return data[at:at + v['byteLength'] - acc[i].get('byteOffset', 0)]

    def still(i, rest):
        k = {'VEC3': 3, 'VEC4': 4}[acc[i]['type']]
        values = np.frombuffer(chunk(i), dtype=np.float32)[:acc[i]['count'] * k].reshape(-1, k)
        return bool(np.abs(values - np.array(rest, dtype=np.float32)).max() < 2e-5)
    alive = set()
    default = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
    for clip in doc['animations']:
        for c in clip['channels']:
            t = c['target']
            if not still(clip['samplers'][c['sampler']]['output'], doc['nodes'][t['node']].get(t['path'], default[t['path']])):
                alive.add((t['node'], t['path']))
    before = sum(len(c['channels']) for c in doc['animations'])
    dropped = 0

    def fresh(like, values):
        """New data in the manner of accessor `like`."""
        k = values.shape[1]
        acc.append({**{q: w for q, w in acc[like].items() if q not in ('byteOffset', 'min', 'max')}, 'count': len(values), 'raw': values.astype(np.float32).tobytes(), **({'min': [float(values.min())], 'max': [float(values.max())]} if k == 1 else {})})
        return len(acc) - 1

    def thin(sampler, path_):
        """Leaves out pictures that lie on the straight line between their neighbours (within 0.045 degrees or 0.2 mm), where that saves room."""
        nonlocal dropped
        k = 4 if path_ == 'rotation' else 3
        times = np.frombuffer(chunk(sampler['input']), dtype=np.float32)[:acc[sampler['input']]['count']].astype(float)
        v = np.frombuffer(chunk(sampler['output']), dtype=np.float32)[:len(times) * k].reshape(-1, k).astype(float)
        if k == 4:
            v = v / np.linalg.norm(v, axis=1, keepdims=True)

        def straight(i, j):
            q = ((times[i + 1:j] - times[i]) / (times[j] - times[i]))[:, None]
            a, b, m = v[i], v[j], v[i + 1:j]
            if k == 3:
                return np.abs(a + (b - a) * q - m).max() < 0.0002
            guess = a + ((b if a.dot(b) >= 0 else -b) - a) * q
            guess /= np.linalg.norm(guess, axis=1, keepdims=True)
            return 2 * np.degrees(np.minimum(np.linalg.norm(guess - m, axis=1), np.linalg.norm(guess + m, axis=1))).max() < 0.045
        kept, i, last = [0], 0, len(times) - 1
        while i < last:
            j = i + 1
            while j < last and straight(i, j + 1):
                j += 1
            kept.append(j)
            i = j
        if len(kept) * (k * 4 + 4) + 150 < len(times) * k * 4:
            dropped += len(times) - len(kept)
            raw_ = np.frombuffer(chunk(sampler['output']), dtype=np.float32)[:len(times) * k].reshape(-1, k)
            sampler['output'] = fresh(sampler['output'], raw_[kept])
            sampler['input'] = fresh(sampler['input'], np.frombuffer(chunk(sampler['input']), dtype=np.float32)[:len(times), None][kept])
    for clip in doc['animations']:
        keep = [c for c in clip['channels'] if (c['target']['node'], c['target']['path']) in alive]
        clip['samplers'] = [clip['samplers'][c['sampler']] for c in keep]
        for k, c in enumerate(keep):
            c['sampler'] = k
            q = clip['samplers'][k] = dict(clip['samplers'][k])
            thin(q, c['target']['path'])
        clip['channels'] = keep
    known, new_acc, new_views, out, moving = {}, [], [], bytearray(), bytearray()

    def carry(i):
        a = {k: v for k, v in acc[i].items() if k not in ('bufferView', 'byteOffset', 'raw')}
        body_ = chunk(i)
        mark = json.dumps(a, sort_keys=True), body_
        if mark not in known:
            while len(out) % 4:
                out.append(0)
            view = {k: v for k, v in views[acc[i]['bufferView']].items() if k not in ('byteOffset', 'byteLength')}
            new_views.append({**view, 'buffer': 0, 'byteOffset': len(out), 'byteLength': len(body_)})
            out.extend(body_)
            new_acc.append({**a, 'bufferView': len(new_views) - 1})
            known[mark] = len(new_acc) - 1
        return known[mark]
    for m in doc['meshes']:
        for q in m['primitives']:
            q['attributes'] = {k: carry(i) for k, i in q['attributes'].items()}
            q['indices'] = carry(q['indices'])
    while len(out) % 4:
        out.append(0)
    new_views.append({'buffer': 0, 'byteOffset': len(out)})

    def carry_move(i):
        a, body_ = {k: v for k, v in acc[i].items() if k not in ('bufferView', 'byteOffset', 'raw')}, chunk(i)
        mark = json.dumps(a, sort_keys=True), body_
        if mark not in known:
            new_acc.append({**a, 'bufferView': len(new_views) - 1, 'byteOffset': len(moving)})
            moving.extend(body_)
            known[mark] = len(new_acc) - 1
        return known[mark]
    for clip in doc['animations']:
        for q in clip['samplers']:
            q['input'], q['output'] = carry_move(q['input']), carry_move(q['output'])
            q.pop('interpolation') if q.get('interpolation') == 'LINEAR' else None
    new_views[-1]['byteLength'] = len(moving)
    out.extend(moving)
    doc['accessors'], doc['bufferViews'], doc['buffers'] = new_acc, new_views, [{'byteLength': len(out)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
    print(f'SLIM {len(raw) / 1024:.0f} KB to {os.path.getsize(path) / 1024:.0f} KB, channels {before} to {sum(len(c["channels"]) for c in doc["animations"])}, movement {len(moving) / 1024:.0f} KB, pictures left out {dropped}')



def corners():
    """Every point of the model in the present picture, by part."""
    out = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent and o.name.endswith('_mesh'):
            p = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
            o.data.vertices.foreach_get('co', p)
            m = np.array(o.matrix_world)
            out[o.parent.name] = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    return out


def measure():
    """Every picture of every clip: how far above the floor, how high, how far forward?"""
    scene = bpy.context.scene
    marks = {m.name: m.frame for m in scene.timeline_markers}
    for clip, n in CLIPS.items():
        low, high, fore, wide, faces, lights = 9, 0, 0, 0, [], []
        for f in range(n + 1):
            scene.frame_set(marks[clip] + f)
            parts = corners()
            all_ = np.concatenate(list(parts.values()))
            low, high, fore, wide = min(low, all_[:, 2].min()), max(high, all_[:, 2].max()), max(fore, -all_[:, 1].min()), max(wide, np.abs(all_[:, 0]).max())
            faces.append(bpy.data.objects['head'].matrix_world @ (BELL + Vector((0, -0.2, 0.12)) - NECK))
            lights.append(bpy.data.objects['lantern'].matrix_world @ (LIGHT - GRIP))
        print(f'CHECK {clip}: lowest {low:.3f}, highest {high:.3f}, reaches forward {fore:.2f}, half width {wide:.2f}, face {tuple(round(x, 2) for x in faces[0])}, face height {min(p.z for p in faces):.2f}..{max(p.z for p in faces):.2f}, flame {tuple(round(x, 2) for x in lights[0])}, flame height {min(p.z for p in lights):.2f}..{max(p.z for p in lights):.2f}')
    scene.frame_set(marks['glide'])
    all_ = np.concatenate(list(corners().values()))
    print('BOUNDS first picture of glide', all_.min(0).round(3), all_.max(0).round(3))


# ================================================================ pictures
def pictures(wanted):
    scene = bpy.context.scene
    folder = os.environ.get('CONCIERGE_PICTURES') or os.path.normpath(os.path.join(HERE, '..', 'pictures'))
    for mat in list(bpy.data.materials):  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        mixer, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        mixer.data_type, mixer.blend_type = 'RGBA', 'MULTIPLY'
        mixer.inputs['Factor'].default_value = 1
        mixer.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], mixer.inputs[7])
        links.new(mixer.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow'):
            shader.inputs['Emission Strength'].default_value = 2.4  # as in the game
    lamps = []

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        scene.collection.objects.link(obj)
        lamps.append(obj)
        return obj
    lamp((1.7, -2.6, 2.7), '#ffbf85', 230, 0.12)
    lamp((-1.9, -1.4, 2.6), '#ffb878', 120, 0.12)
    lamp((1.2, 2.2, 3.0), '#ffc08a', 90, 0.2)
    lamp((-1.8, 2.6, 2.2), '#7f98ff', 90, 0.3)
    own = lamp((0, 0, 0), '#6fb4ff', 9, 0.06)   # the light the game hangs in his lantern

    def plain(name, color, rough=0.6):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(color), 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = rough
        return m
    room = [box('floor', plain('floor', '#3a2a26'), (14, 14, 0.02), (0, 0, -0.0105))]
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.clip_start = 0.02
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX'
    shot = os.path.join(folder, f'_{NAME}.png')

    def picture(eye, look, lens, wide, high, samples=12):
        own.location = bpy.data.objects['lantern'].matrix_world @ (LIGHT - GRIP + Vector((0, 0, -0.02)))
        camera.location, camera.data.lens = eye, lens
        camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.eevee.taa_render_samples = samples
        scene.render.filepath = shot
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(shot, check_existing=False)
        pixels = np.empty(wide * high * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        bpy.data.images.remove(image)
        os.remove(shot)
        return pixels.reshape(high, wide, 4)

    def save(tiles, name, across=None):
        across = across or len(tiles)
        lines = [np.concatenate(tiles[i:i + across], axis=1) for i in range(0, len(tiles), across)]
        image = np.concatenate(lines[::-1], axis=0)
        out = bpy.data.images.new(name, image.shape[1], image.shape[0])
        out.pixels.foreach_set(image.ravel())
        out.filepath_raw = os.path.join(folder, f'{NAME}-{name}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)
    marks = {m.name: m.frame for m in scene.timeline_markers}
    for o in bpy.data.objects:   # the glass must not shut in the light of its own lamp
        if o.type == 'MESH' and o.parent and o.parent.name == 'lantern':
            o.visible_shadow = False
    glows = [m for m in bpy.data.materials if m.name.startswith('glow')]
    if 'views' in wanted:
        scene.frame_set(marks['glide'])
        tiles = [picture(eye, (-0.03, 0, 1.32), 60, 460, 760, 12) for eye in ((0.1, -5.6, 1.6), (3.3, -4.4, 1.6), (5.6, 0.0, 1.6), (0.1, 5.6, 1.6))]
        power = [l.data.energy for l in lamps]
        for l in lamps:
            l.data.energy = 0
        sky.inputs[0].default_value = (0.0010, 0.0011, 0.0016, 1)
        tiles.append(picture((0.1, -5.6, 1.6), (-0.03, 0, 1.32), 60, 460, 760, 12))
        for l, e in zip(lamps, power):
            l.data.energy = e
        sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
        save(tiles, 'views')
    if 'face' in wanted:
        scene.frame_set(marks['glide'])
        save([picture((0.10, -1.30, 2.12), (0, 0, 2.36), 50, 620, 620, 16), picture((-0.10, 1.35, 2.12), (0, 0, 2.36), 50, 620, 620, 16), picture((0.75, -1.15, 1.70), (0, 0, 1.93), 38, 620, 620, 16),
              picture((-0.95, -1.35, 1.55), (-0.42, -0.45, 1.66), 42, 620, 620, 16), picture((0.65, 1.35, 1.60), (0.02, 0, 1.60), 42, 620, 620, 16), picture((0.5, -1.5, 0.75), (0, 0, 0.45), 28, 620, 620, 16)], 'face', 3)
    if 'stills' in wanted:
        tiles = []
        for clip, f, eye, look, lens in (('ring', 13, (0.35, -2.5, 1.65), (0.05, 0, 2.15), 45), ('turn', 9, (0.6, -4.6, 1.6), (0, 0, 1.30), 45), ('bow', 41, (0.3, -2.9, 1.62), (-0.25, 0, 1.35), 34), ('grab', 24, (0.0, -1.2, 1.62), (0, -0.3, 1.76), 17)):
            scene.frame_set(marks[clip] + f)
            tiles.append(picture(eye, look, lens, 620, 620, 14))
        save(tiles, 'stills', 2)
    if 'mist' in wanted:   # the corridor: far, blue and wet
        scene.frame_set(marks['glide'])
        for o in room:
            o.hide_render = True
        wall, carpet = plain('wall', '#3c4658', 0.8), plain('carpet', '#2a2f42', 0.9)
        hall = [box('wall', wall, (0.1, 60, 3.4), (x, 0, 1.7)) for x in (-1.6, 1.6)] + [box('floor', carpet, (3.2, 60, 0.05), (0, 0, -0.026)), box('ceiling', wall, (3.2, 60, 0.05), (0, 0, 3.4))]
        hall += [box('rib', wall, (0.18, 0.25, 3.4), (x * 1.5, y, 1.7)) for x in (-1, 1) for y in range(-26, 27, 4)]
        for o in hall:
            paint(o)
        fog = world.node_tree.nodes.new('ShaderNodeVolumeScatter')
        fog.inputs['Color'].default_value, fog.inputs['Density'].default_value = (0.45, 0.62, 0.95, 1), 0.045
        world.node_tree.links.new(fog.outputs[0], world.node_tree.nodes['World Output'].inputs['Volume'])
        power = [l.data.energy for l in lamps]
        for l in lamps:
            l.data.energy = 0
        own.data.energy = 90
        weak = [lamp((0, y, 3.1), '#8fb0e8', 60, 0.2) for y in (-16, -8, 4, 11)]
        sky.inputs[0].default_value = (0.004, 0.006, 0.012, 1)
        scene.eevee.volumetric_end = 40
        tiles = []
        for y in (-20, -8):
            tiles.append(picture((0.0, y, 1.62), (0, 0, 1.45), 45, 620, 620, 16))
        scene.objects['hover'].delta_rotation_euler = (0, 0, PI)
        tiles.append(picture((0.0, -8, 1.62), (0, 0, 1.45), 45, 620, 620, 16))
        scene.objects['hover'].delta_rotation_euler = (0, 0, 0)
        save(tiles, 'mist')
        for o in hall + weak:
            bpy.data.objects.remove(o)
        del lamps[-4:]
        for l, e in zip(lamps, power):
            l.data.energy = e
        world.node_tree.nodes.remove(fog)
        sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1)
        for o in room:
            o.hide_render = False
    quick = 'quick' in wanted
    if quick:
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.view_settings.view_transform = 'Standard'
        scene.display.shading.light, scene.display.shading.color_type, scene.display.shading.show_shadows = 'STUDIO', 'VERTEX', False
    looks = {'glide': ((3.6, -3.4, 1.6), (0, 0, 1.30), 46), 'ring': ((0.9, -4.6, 1.6), (0, 0, 1.55), 50), 'turn': ((0.6, -5.0, 1.6), (0, 0, 1.30), 46), 'bow': ((1.9, -4.6, 1.6), (-0.1, -0.2, 1.30), 46), 'grab': ((0.0, -1.2, 1.62), (0, -0.3, 1.76), 17)}
    for clip, n in CLIPS.items():
        if quick or 'moves' in wanted or clip in wanted:
            tiles = []
            eye, look, lens = looks[clip]
            for i in range(8):
                scene.frame_set(marks[clip] + round(n * (7 / 8 if clip == 'glide' else 1) * i / 7))
                tiles.append(picture(eye, look, lens, *((440, 300) if clip == 'grab' else (320, 400)), 6))
            save(tiles, f'quick-{clip}' if quick else clip, 4)
    if 'grab-side' in wanted:
        tiles = []
        for i in range(8):
            scene.frame_set(marks['grab'] + round(24 * i / 7))
            tiles.append(picture((4.6, -0.9, 1.5), (0, -0.3, 1.40), 42, 320, 400, 6))
        save(tiles, 'grab-side', 4)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX'
    scene.frame_set(1)
    own.location = bpy.data.objects['lantern'].matrix_world @ (LIGHT - GRIP)


if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    export()
    measure()
    if 'none' not in asked:
        pictures(asked or ['views', 'face', 'stills', 'mist', 'moves'])
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', f'{NAME}.blend'), compress=True)
