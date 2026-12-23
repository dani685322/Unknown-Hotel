"""The Girandole (file girandole.glb, node key: ambush). An original resident of this hotel, from Door 012.

A tall old ballroom mirror in a frame of worn silver and gilt leaves, with nobody in it: no face, no figure, not even a
reflection. Its glass is broken. Some of it still sits in the rebate, the rest hangs from the frame on short wires and
chimes; behind it there is nothing but dark. Two scrolled arms on each side carry four candles. What frightens is that the
frame is empty, and that all its pieces of glass turn towards you at once.

    blender --background --factory-startup --threads 3 --python blender/girandole.py

candle_1 to candle_4 are the four burning flames (1 and 2 above, 3 and 4 below; odd ones at -x). Hide one and that candle
is out: its wax and wick stay on the arm, which belongs to the frame. `jaw` is only an old name the game asks for; here it
is the cut-glass drop that swings under the lower edge.
Pictures and checks: guest_preview.py. The creature that had this file name before lies in girandole_before_silver.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guest_kit import *
from plaster_tools import leaf

begin(23)
R = random.Random(23)
METAL = white('metal', 0.33, 0.50)
GLASS = white('silver-glass', 0.10, 0.40)
PLAIN = white('plain', 0.80)
VOID = material('void', '#000000', 1.0, 1.0)      # a black metal gives back no light at all
FIRE = material('glow-candle', '#ffb45a', 0.6, emit='#ffb45a')

SILVER, SILVER_LIGHT, BLACKENED = srgb('#aeb3b8'), srgb('#f3f5f6'), srgb('#1d1e21')
GILT, GILT_LIGHT, BOLE = srgb('#c29a4c'), srgb('#f2d592'), srgb('#4a2c18')
MIRROR, MIRROR_LIGHT, MIRROR_DEEP, SPOT = srgb('#a9b8c6'), srgb('#ffffff'), srgb('#64727f'), srgb('#0d0e10')
WAX, WAX_DEEP, WICK, BOARD = srgb('#efe2c4'), srgb('#a98d62'), srgb('#120d0a'), srgb('#2a1c12')


def silver(k, p):
    c = mix(BLACKENED, SILVER, ease(k + 0.30 * noise.fractal(p * 21, 1, 2, 3), -0.12, 0.55))
    return mix(c, SILVER_LIGHT, ease(k, 0.75, 1.1))


def gilt(k, p):
    c = mix(BOLE, GILT, ease(k + 0.7 * noise.fractal(p * 8 + Vector((4, 0, 0)), 1, 2, 3), 0.05, 0.6))
    return mix(c, GILT_LIGHT, 0.8 * ease(k, 0.75, 1.1))


# ================================================================ the opening: upright, with an arch
WIDE, LOW, SPRING, ARCH = 0.47, -1.17, 0.70, 0.50
dense = [(x, LOW) for x in (lerp(-WIDE + 0.09, WIDE - 0.09, i / 30) for i in range(31))]
dense += [(WIDE - 0.09 + 0.09 * sin(a), LOW + 0.09 - 0.09 * cos(a)) for a in (math.radians(i * 9) for i in range(1, 10))]
dense += [(WIDE, z) for z in (lerp(LOW + 0.09, SPRING, i / 40) for i in range(1, 41))]
dense += [(WIDE * cos(a), SPRING + ARCH * sin(a)) for a in (math.radians(i * 3) for i in range(1, 60))]
dense += [(-WIDE, z) for z in (lerp(SPRING, LOW + 0.09, i / 40) for i in range(0, 40))]
dense += [(-WIDE + 0.09 - 0.09 * cos(a), LOW + 0.09 - 0.09 * sin(a)) for a in (math.radians(i * 9) for i in range(0, 10))]


def resample(points, n):
    pts = [Vector((x, 0, z)) for x, z in points]
    pts.append(pts[0])
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(n):
        d = walk[-1] * k / n
        while walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], (d - walk[i]) / max(1e-9, walk[i + 1] - walk[i])))
    return out


N = 104
EDGE = resample(dense, N)
NORMAL = []
for i_ in range(N):
    along_ = (EDGE[(i_ + 1) % N] - EDGE[i_ - 1]).normalized()
    NORMAL.append(Vector((along_.z, 0, -along_.x)))  # away from the opening


def at_edge(k, out=0.0, front=0.0):
    """A place on the frame: k counts round the opening from its lower left corner, `out` metres away from it."""
    i, f = int(k) % N, k % 1.0
    p, n = EDGE[i].lerp(EDGE[(i + 1) % N], f), NORMAL[i].lerp(NORMAL[(i + 1) % N], f).normalized()
    return p + n * out + Vector((0, -front, 0))


def nearest(x, z):
    return min(range(N), key=lambda i: (EDGE[i] - Vector((x, 0, z))).length)


# ---- the moulding: a row of beads inside, a hollow, a round back with leaves cut into it, a step
PROFILE = [(-0.016, -0.006, 'g', 0.1), (-0.016, 0.026, 'g', 0.6), (-0.004, 0.040, 'g', 1.0), (0.012, 0.036, 'g', 0.6), (0.020, 0.018, 's', 0.0), (0.048, 0.026, 's', 0.4), (0.078, 0.058, 's', 0.7), (0.108, 0.078, 's', 1.0), (0.136, 0.068, 's', 0.75),
           (0.150, 0.038, 's', 0.05), (0.166, 0.040, 'g', 0.9), (0.180, 0.024, 'g', 0.6), (0.180, -0.050, 's', 0.1), (0.120, -0.060, 's', 0.0)]
rows, tints = [], []
for d, f, kind, k in PROFILE:
    row, tint = [], []
    for i in range(N):
        ridge = 1 if i % 2 else -1
        q = f + (0.0065 * ridge if d in (0.078, 0.108) else 0.005 * ridge if d == -0.004 else 0)
        p = at_edge(i, d, q)
        row.append(p)
        tint.append((gilt if kind == 'g' else silver)(k + 0.16 * ridge * (0 < k < 1 or d == 0.108), p))
    rows.append(row)
    tints.append(tint)
moulding = skin('moulding', METAL, rows, tints, True, None)
if sum(f.normal.y * f.area for f in moulding.data.polygons) > 0:
    moulding.data.flip_normals()
head = [moulding]

# ---- behind it: dark; and behind the dark some old boards
deep = [[at_edge(i, d, -y) for i in range(N)] for d, y in ((-0.014, 0.004), (-0.010, 0.060), (-0.030, 0.170), (-0.200, 0.176))]
hole = skin('void', VOID, deep, [[(1, 1, 1)] * N] * 4, True, None, (False, True))
if sum(f.normal.y * f.area for f in hole.data.polygons) > 0:
    hole.data.flip_normals()
head.append(hole)
back = [[at_edge(i, d, -y) for i in range(0, N, 2)] for d, y in ((0.124, 0.056), (0.110, 0.080), (0.020, 0.190), (-0.200, 0.194))]
wood = skin('boards', PLAIN, back, [[dim(BOARD, 0.7 + 0.5 * noise.noise(Vector((p.x * 9, 0, p.z * 1.2)))) for p in row] for row in back], True, None, (False, True))
if sum(f.normal.y * f.area for f in wood.data.polygons) < 0:
    wood.data.flip_normals()
plain = [wood]


# ================================================================ gilt leaves
def leaves(items):
    for (x, z, front), (dx, dz), long, wide, curl_, rise, faces in items:
        o = leaf(METAL, (x, -front, z), (dx, 0, dz), long, wide, curl=curl_, rise=rise, sway=R.uniform(-0.05, 0.05), faces=faces)
        root = Vector((x, -front, z))
        paint(o, lambda co, n: gilt(0.25 + 0.75 * clamp(-n.y) * ease((co - root).length / long, 0.0, 0.5), co))
        head.append(o)


TOP = SPRING + ARCH
crest = [((0.0, TOP + 0.10, 0.070), (0.03, 1), 0.44, 0.26, 1.1, 0.42, 210)]
for s in (-1, 1):
    crest += [((s * 0.055, TOP + 0.09, 0.066), (s * 0.55, 1), 0.36, 0.21, 1.3, 0.45, 170), ((s * 0.11, TOP + 0.07, 0.064), (s * 1.3, 0.75), 0.32, 0.19, 1.4, 0.45, 150), ((s * 0.17, TOP + 0.045, 0.066), (s * 1.0, 0.05), 0.30, 0.16, 1.4, 0.40, 130)]
    if s > 0:  # one leaf has broken off
        crest.pop(-2)
leaves(crest)
for s in (-1, 1):
    k = nearest(s * WIDE, SPRING + 0.02)     # where the arch begins
    p = at_edge(k, 0.10)
    leaves([((p.x, p.z, 0.070), (s * 0.45, 1), 0.27, 0.16, 1.3, 0.40, 130), ((p.x, p.z, 0.070), (s * 0.45, -1), 0.27, 0.16, 1.3, 0.40, 130)])
    p = at_edge(nearest(s * WIDE, LOW), 0.11)      # and the lower corners
    leaves([((p.x, p.z, 0.072), (s * 0.12, 1), 0.34, 0.19, 1.3, 0.42, 160), ((p.x, p.z, 0.072), (-s, 0.02), 0.32, 0.18, 1.3, 0.42, 150), ((p.x, p.z, 0.070), (s * 0.9, -0.9), 0.20, 0.17, 1.6, 0.50, 120)])
leaves([((0.0, LOW - 0.10, 0.070), (-1, -0.34), 0.25, 0.15, 1.4, 0.4, 120), ((0.0, LOW - 0.10, 0.070), (1, -0.34), 0.25, 0.15, 1.4, 0.4, 120), ((0.0, LOW - 0.09, 0.076), (0, -1), 0.20, 0.17, 1.5, 0.45, 130)])


# ================================================================ the glass
BANDS = [(0.00, 0), (0.090, 2), (0.112, 1), (0.215, 0), (0.300, 2), (0.375, 1)]  # where a band begins, and which tone it has
PERIOD = 0.47


def plate(points, thick=0.006, seed=0, shift=None):
    """A piece of old mirror. What makes it glass are hard slanting bands of light and dark, a white broken edge, and a few
    blind spots where the silver has gone; its back is black. points: [(x, z)] seen from the front."""
    shift = seed * 0.137 if shift is None else shift
    slant = Vector((0.80, 0, 0.60))
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, 0, z)) for x, z in points])
    bmesh.ops.triangulate(bm, faces=[face])
    low = min(slant.x * x + slant.z * z for x, z in points) + shift
    high = max(slant.x * x + slant.z * z for x, z in points) + shift
    marks = []
    for turn_ in range(math.floor(low / PERIOD) - 1, math.ceil(high / PERIOD) + 1):
        marks += [(turn_ * PERIOD + b, kind) for b, kind in BANDS]
    for b, _ in marks:
        if low < b < high:
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=slant * (b - shift), plane_no=slant)
    bm.verts.index_update()
    pieces = []
    for f in bm.faces:
        at = slant.dot(f.calc_center_median()) + shift
        kind = next(k for b, k in reversed(marks) if b <= at)
        pieces.append(([v.co.copy() for v in f.verts], (MIRROR, MIRROR_DEEP, MIRROR_LIGHT)[kind]))
    bm.free()
    out, tones = bmesh.new(), []

    def flat(corners, tone, way):
        fresh = [out.verts.new(c) for c in corners]
        f = out.faces.new(fresh)
        f.normal_update()
        if f.normal.dot(way) < 0:
            f.normal_flip()
        tones.extend([tone] * len(fresh))
    for corners, tone in pieces:
        flat(corners, tone, Vector((0, -1, 0)))
    n = len(points)
    middle = Vector((sum(x for x, _ in points) / n, 0, sum(z for _, z in points) / n))
    for i in range(n):  # the broken edge
        a, b = (Vector((x, 0, z)) for x, z in (points[i], points[(i + 1) % n]))
        way = Vector(((b - a).z, 0, -(b - a).x))
        flat([a, b, b + Vector((0, thick, 0)), a + Vector((0, thick, 0))], MIRROR_LIGHT, way if way.dot(a.lerp(b, 0.5) - middle) > 0 else -way)
    back_ = bmesh.new()
    face = back_.faces.new([back_.verts.new((x, thick, z)) for x, z in points])
    bmesh.ops.triangulate(back_, faces=[face])
    for f in back_.faces:
        flat([v.co.copy() for v in f.verts], SPOT, Vector((0, 1, 0)))
    back_.free()
    rng = random.Random(int(seed * 10) + 3)
    for _ in range(2):  # blind spots, mostly near the edge
        x, z = points[rng.randrange(n)]
        c = Vector((x, 0, z)).lerp(middle, rng.uniform(0.18, 0.55)) + Vector((0, -0.0008, 0))
        r, sides = rng.uniform(0.003, 0.007), 6
        flat([c + Vector((cos(a) * r * rng.uniform(0.7, 1.2), 0, sin(a) * r * rng.uniform(0.7, 1.2))) for a in (k / sides * TAU for k in range(sides))], SPOT, Vector((0, -1, 0)))
    return colored('plate', out, GLASS, tones, False)

def pane(k0, k1, depths, seed):
    """What still sits in the frame: along the edge from k0 to k1, broken off inside in long flat curves."""
    n = max(3, round((k1 - k0) / 2.2))
    outer = [at_edge(lerp(k0, k1, i / n), 0.002) for i in range(n + 1)]
    m = len(depths)
    inner = [at_edge(lerp(k0, k1, (i + 0.5) / m), -d) for i, d in enumerate(depths)]
    o = plate([(p.x, p.z) for p in outer] + [(p.x, p.z) for p in reversed(inner)], seed=seed, shift=0.0)
    return move([o], Matrix.Translation((0, 0.010, 0)))[0]


left_low, right_low = nearest(-WIDE, LOW), nearest(WIDE, LOW)
glass = [pane(right_low - 7, right_low + 13, (0.05, 0.13, 0.27, 0.24, 0.11, 0.045), 3.0),
         pane(nearest(WIDE, 0.35), nearest(WIDE * 0.62, SPRING + ARCH * 0.79), (0.035, 0.09, 0.15, 0.13, 0.17, 0.06), 7.0),
         pane(nearest(-0.10, TOP), nearest(-WIDE, 0.52), (0.05, 0.12, 0.10, 0.16, 0.19, 0.08, 0.03), 11.0),
         pane(nearest(-WIDE, 0.05), nearest(-WIDE, -0.52), (0.02, 0.055, 0.085, 0.06, 0.03), 13.0)]
head += glass

# the pieces that hang: long splinters and broad ones, no two alike. (x, z of the wire, length of the wire, turn, shape, size)
FORMS = [
    [(-0.050, 0.010), (0.070, -0.020), (0.105, -0.210), (0.020, -0.455), (-0.070, -0.250)],
    [(-0.115, -0.015), (0.040, 0.012), (0.095, -0.150), (-0.020, -0.330), (-0.085, -0.190)],
    [(-0.030, 0.012), (0.046, -0.010), (0.062, -0.300), (0.012, -0.610), (-0.040, -0.330)],
    [(-0.080, -0.030), (0.055, 0.010), (0.150, -0.120), (0.030, -0.215)],
    [(-0.060, 0.008), (0.045, 0.000), (0.120, -0.265), (-0.010, -0.390), (-0.050, -0.180)],
]
HANGS = [(-0.300, 1.045, 0.06, 24, 0, 1.0), (0.215, 1.105, 0.10, -30, 1, 1.05), (-0.060, 1.185, 0.05, -14, 3, 1.0), (0.375, 0.900, 0.11, 38, 2, 1.0), (-0.425, 0.620, 0.06, -40, 4, 1.10),
         (0.405, 0.170, 0.04, -26, 4, 0.95), (-0.400, 0.060, 0.05, 32, 2, 0.90), (0.405, -0.420, 0.04, 20, 3, 1.0), (-0.405, -0.590, 0.04, -24, 1, 1.10)]
shards = []
for i_, (x_, z_, wire_, turn_, form_, size_) in enumerate(HANGS):
    flip_ = -1 if i_ % 2 else 1
    o_ = plate([(flip_ * a * size_, b * size_) for a, b in FORMS[form_]], seed=i_ * 5.0)
    move([o_], Matrix.Translation((0, 0, -wire_)))
    wire = dye(tube('wire', GLASS, [(0, 0, 0.012), (0.004, 0, -wire_ * 0.5), (0, -0.003, -wire_ - 0.012), (0, 0.006, -wire_ - 0.016)], 0.0035, 4), GILT)
    clip_ = dye(ball('clip', GLASS, (0, -0.004, -wire_ - 0.012), (0.007, 0.006, 0.009), 1), GILT_LIGHT)
    place_ = Vector((x_, -0.026 - 0.012 * (i_ % 3), z_))
    # a small hook on the frame, so that nothing hangs from the air
    k_ = nearest(x_, z_)
    from_ = at_edge(k_, 0.004, 0.030)
    if (from_ - place_).length > 0.02:
        head.append(paint(tube('hook', METAL, curve([from_, from_.lerp(place_, 0.6) + Vector((0, -0.012, 0.012)), place_ + Vector((0, 0, 0.006))], 3), 0.0055, 5), lambda co, n: gilt(0.7, co)))
    move([o_, wire, clip_], Matrix.Translation(place_))
    shards.append((place_, [o_, wire, clip_], turn_))


# ================================================================ arms, pans, candles
def candle_arm(s, start_, out, high, forward, stub, number):
    """A scrolled arm from the frame to its pan. Gives where the flame stands."""
    a = Vector((s * start_[0], -0.045, start_[1]))
    b = Vector((s * out, -forward, high))
    path = curve([a, a + Vector((s * 0.10, -0.05, -0.075)), a.lerp(b, 0.55) + Vector((s * 0.03, -0.045, -0.115)), b + Vector((s * 0.055, -0.004, -0.115)), b + Vector((s * 0.022, 0, -0.030)), b], 5)
    head.append(paint(tube('arm', METAL, path, lambda t: 0.0215 - 0.009 * t + 0.010 * bell(t, 0.05), 8), lambda co, n: gilt(0.55 + 0.45 * n.z, co)))
    head.append(paint(ball('boss', METAL, a, (0.040, 0.022, 0.050), 2), lambda co, n: gilt(0.8, co)))
    # a curl that leaves the arm in its middle, a leaf on its back
    c, pts = a.lerp(b, 0.42) + Vector((s * 0.01, -0.040, -0.045)), []
    for i in range(13):
        t = i / 12
        w, r = t * 1.25 * TAU, 0.052 * (1 - t) ** 0.8 + 0.006
        pts.append(c + Vector((s * (-cos(w) * r * 0.9), 0, sin(w) * r)))
    head.append(paint(tube('curl', METAL, pts, lambda t: 0.0105 - 0.004 * t, 6), lambda co, n: gilt(0.75, co)))
    leaves([((a.x + s * 0.10, a.z - 0.068, 0.095), (s * 1.0, -0.30), 0.19, 0.10, 1.2, 0.35, 90)])
    pan = [(0.0001, -0.052), (0.013, -0.046), (0.020, -0.030), (0.012, -0.014), (0.045, -0.004), (0.078, 0.012), (0.083, 0.021), (0.076, 0.020), (0.036, 0.007), (0.033, 0.034), (0.038, 0.042), (0.030, 0.043), (0.0001, 0.036)]
    head.append(paint(outward(lathe('pan', METAL, pan, 14, b)), lambda co, n: gilt(0.45 + 0.5 * n.z, co)))
    foot = b + Vector((0, 0, 0.036))
    rows, tints = [], []
    for z, r in ((0.0, 0.0265), (0.25, 0.0262), (0.5, 0.0258), (0.75, 0.0252), (0.93, 0.0262), (1.0, 0.0225), (0.965, 0.011)):
        row, tint = [], []
        for i in range(11):
            w = i / 11 * TAU
            run = max(0, noise.noise(Vector((cos(w) * 1.6 + number * 3, sin(w) * 1.6, z * 1.1)))) * (1 - 0.3 * z)
            row.append(foot + Vector((cos(w), sin(w), 0)) * (r + 0.013 * run) + Vector((0, 0, stub * z - (0.012 * run if z > 0.9 else 0))))
            tint.append(mix(WAX_DEEP, WAX, 0.35 + 0.65 * z))
        rows.append(row)
        tints.append(tint)
    plain.append(skin('wax', PLAIN, rows, tints, True, tuple(foot), (False, True)))
    top = foot + Vector((0, 0, stub * 0.965))
    plain.append(dye(tube('wick', PLAIN, [top, top + Vector((0, 0, 0.022)), top + Vector((0.003, 0.004, 0.034))], 0.0032, 4), WICK))
    return top + Vector((0, 0, 0.020))


def candle_flame(at, high):
    steps = [(-0.05, 0.05), (0.06, 0.125), (0.20, 0.180), (0.36, 0.170), (0.56, 0.115), (0.78, 0.052), (1.0, 0.006)]
    pts = [[at + Vector((cos(a) * r, sin(a) * r * 0.85, z)) * high for a in (k / 9 * TAU for k in range(9))] for z, r in steps]
    return skin('flame', FIRE, pts, [[(1, 1, 1)] * 9] * len(pts), True, None, (True, True))


CANDLES = {}
for number_, s_, start_, out_, high_, forward_, stub_, tall_ in ((1, -1, (0.625, 0.335), 0.905, 0.560, 0.215, 0.165, 0.150), (2, 1, (0.625, 0.335), 0.905, 0.560, 0.215, 0.110, 0.140), (3, -1, (0.630, -0.640), 1.060, -0.330, 0.255, 0.125, 0.150), (4, 1, (0.630, -0.640), 1.060, -0.350, 0.255, 0.190, 0.160)):
    at_ = candle_arm(s_, start_, out_, high_, forward_, stub_, number_)
    CANDLES[number_] = at_, candle_flame(at_, tall_)

# ---- the drop under the lower edge
HANG = Vector((0, -0.045, LOW - 0.245))
drop = []
for x, z, size in ((0, -0.030, 0.150), (-0.052, 0.012, 0.095), (0.052, 0.012, 0.095)):
    o = lathe('drop', GLASS, [(0.0001, -size), (size * 0.20, -size * 0.66), (size * 0.12, -size * 0.16), (0.0001, 0)], 6, HANG + Vector((x, 0, z)))
    sharpen(o, 8)
    o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    drop.append(paint(o, lambda co, n: mix(MIRROR_LIGHT, MIRROR, 0.4 + 0.8 * n.x)))
    drop.append(dye(tube('wire', GLASS, [HANG + Vector((x * 0.3, 0, 0.055)), HANG + Vector((x, 0, z - 0.005))], 0.0035, 4), GILT))
drop.append(dye(ball('knob', GLASS, HANG + Vector((0, 0, 0.050)), (0.026, 0.020, 0.020), 2), GILT))

# ---- it has hung too long: the whole frame has settled a little out of true
for o in head + plain:
    for v in o.data.vertices:
        v.co.x += 0.016 * (v.co.z + 0.2) * (1 if v.co.z > 0 else 0.4)
    o.data.update()

bake_ao([o for o in head if o is not hole and o not in glass] + plain, 16, 0.16, 0.34, 1.0)
for o in glass:  # the glass in the rebate must stay bright
    pass
print('PARTS', count(head), 'frame', count(plain), 'wax and boards', [count(p) for _, p, _ in shards], 'pieces of glass')
node('root', (0, 0, 0), [])
node('head', (0, 0, 0), head + plain, 'root')
node('jaw', HANG + Vector((0, 0, 0.055)), drop, 'head')
node('shards', (0, 0, 0), [], 'head')
for i_, (place_, parts_, turn_) in enumerate(shards):
    node(f'shard_{i_ + 1}', place_ + Vector((0, 0, 0.006)), parts_, 'shards')
for number_, (at_, light_) in CANDLES.items():
    node(f'candle_{number_}', at_, [light_], 'head')


# ================================================================ movement
AWAY = [turn_ for _, _, turn_ in shards]    # how far each piece looks past you


def frame_at(l=(0, 0, 0), r=(0, 0, 0), size=1.0):
    return {'root': {'l': l, 'r': r, 's': (size,) * 3}}


def girandole(stage):
    # ---- crossing the hall: it leans into its way, the glass streams behind and knocks together
    def fly(a):
        out = frame_at((0.030 * sin(2 * a), 0, 0.045 * sin(3 * a + 1)), (9 + 1.8 * sin(3 * a), 3.2 * sin(2 * a) + 0.8 * sin(7 * a), 5.0 * sin(a)))
        for i, away in enumerate(AWAY):
            m, k = 3 + i % 4, 5 + (i * 3) % 5
            out[f'shard_{i + 1}'] = {'r': (17 + 9 * sin(m * a + i * 1.7) + 4 * sin(k * a + i), 6 * sin((m + 1) * a + i * 2.1), away * (1.0 + 0.55 * sin((2 + i % 3) * a + i * 2.6)) + 10 * sin(k * a + i * 0.7))}
        for n in CANDLES:
            k = 4 + n
            out[f'candle_{n}'] = {'r': (-46 - 9 * sin(k * a + n) - 5 * sin(11 * a + 2 * n), 7 * sin((k + 2) * a), 0), 's': (1 + 0.10 * sin(9 * a + n), 1 + 0.10 * sin(9 * a + n), 1.12 + 0.16 * sin((k + 3) * a + n * 2))}
        out['jaw'] = {'r': (24 + 12 * sin(4 * a), 13 * sin(3 * a + 1), 0)}
        return out
    play(stage, 'fly', 2.0, lambda t, g: fly(t / 2 * TAU), True)

    # ---- scream: the nail gives way. The camera stands 2.5 m before it, at the height of its middle, and looks at it.
    tip = between([
        (0.00, dict(y=(0,), z=(0,), tilt=(4,), roll=(0,), yaw=(0,), size=(1,))),
        (0.09, dict(z=(0.02,), tilt=(-5,), roll=(0,), y=(0.10,))),
        (0.17, dict(z=(-0.13,), tilt=(-2,), roll=(7.5,), y=(0.06,))),             # it drops on one side
        (0.27, dict(z=(-0.11,), tilt=(2,), roll=(5.5,), y=(0.0,), size=(1,))),    # and hangs there. Every piece of glass turns to you
        (0.44, dict(z=(-0.36,), tilt=(36,), roll=(2,), y=(-1.02,), size=(1.05,))),  # then it comes over
        (0.58, dict(z=(-0.16,), tilt=(19,), roll=(-1.5,), y=(-1.52,), size=(1.10,))),
        (0.76, dict(z=(-0.05,), tilt=(7,), roll=(0.5,), y=(-1.80,), size=(1.14,))),   # you are inside the frame
        (0.90, dict(z=(0.0,), tilt=(0,), roll=(0,), y=(-2.27,), size=(1.22,)))])

    def scream(t, g):
        v = {k: q[0] for k, q in tip(t).items()}
        # around the middle, the frame turns about its lower edge first
        out = frame_at((0, v['y'], v['z']), (v['tilt'], v['roll'], v['yaw']), v['size'])
        see = ease(t, 0.15, 0.25)                      # away from you, then all at once at you
        knock = 1.0 * math.exp(-abs(t - 0.19) * 9) + 0.55 * bell(t - 0.60, 0.10)
        for i, away in enumerate(AWAY):
            p = shards[i][0]
            face = math.degrees(math.atan2(p.x, 2.3)) * -1
            late = ease(t, 0.15 + 0.006 * i, 0.235 + 0.006 * i)
            out[f'shard_{i + 1}'] = {'r': (-v['tilt'] * 0.75 + 24 * knock * sin(t * 44 + i * 1.3) * (1 - 0.4 * see), 15 * knock * sin(t * 37 + i * 2.2) - v['roll'] * 0.8, lerp(away * 1.5, face, late) + 6 * knock * sin(t * 60 + i))}
        for n in CANDLES:
            back = -52 * bell(t - 0.44, 0.13) - v['tilt'] * 0.6
            out[f'candle_{n}'] = {'r': (back, 10 * sin(t * 40 + n * 2) - v['roll'], 0), 's': (1 + 0.12 * sin(t * 50 + n),) * 2 + (1.05 + 0.30 * bell(t - 0.25, 0.08) + 0.14 * sin(t * 43 + n * 2),)}
        out['jaw'] = {'r': (-v['tilt'] * 0.8 + 26 * knock * sin(t * 30), 18 * knock * cos(t * 26), 0)}
        return out
    play(stage, 'scream', 0.9, scream)

    # ---- no mirror left: one candle after the other goes out, the glass falls, the frame turns its edge to you and is gone
    end = between([
        (0.00, dict(y=(0,), z=(0,), tilt=(6,), roll=(0,), yaw=(0,), size=(1,))), (0.10, dict(tilt=(-9,), roll=(3,), z=(0.04,), y=(0.10,))), (0.24, dict(tilt=(4,), roll=(-4,), z=(0.0,), y=(0.14,), yaw=(-8,))),
        (0.40, dict(tilt=(-2,), roll=(3,), yaw=(6,), size=(1,), y=(0.14,), z=(0,))), (0.66, dict(yaw=(74,), roll=(6,), tilt=(0,), size=(0.96,), z=(-0.05,))),
        (0.82, dict(yaw=(90,), roll=(10,), size=(0.70,), z=(-0.22,))), (1.00, dict(yaw=(96,), roll=(16,), size=(0.01,), z=(-0.60,), y=(0.14,), tilt=(0,)))])

    def banish(t, g):
        v = {k: q[0] for k, q in end(t).items()}
        out = frame_at((0, v['y'], v['z']), (v['tilt'], v['roll'], v['yaw']), v['size'])
        for i, away in enumerate(AWAY):
            begins = 0.14 + 0.035 * ((i * 4) % 9)
            f = max(0.0, t - begins)
            low = shards[i][0].z + 1.72                      # as far as the floor
            down = min(4.9 * f * f * 2.2, low)
            shake = 16 * (1 - ease(t, begins, begins + 0.05))
            out[f'shard_{i + 1}'] = {'r': (shake * sin(t * 50 + i) + 150 * clamp(f / 0.5) * (1 if i % 2 else -1), shake * cos(t * 44 + i * 2) + 60 * clamp(f / 0.5) * sin(i * 2.0), away + 200 * clamp(f / 0.5) * cos(i)), 'l': (0.10 * sin(i * 1.9) * clamp(f / 0.4), -0.16 * clamp(f / 0.4), -down), 's': (1 - ease(down / low, 0.80, 1.0) * 0.98,) * 3}
        for n in CANDLES:
            gone = 1 - ease(t, 0.06 + 0.10 * n, 0.13 + 0.10 * n)
            out[f'candle_{n}'] = {'r': (-v['tilt'] * 2 - 20 * (1 - gone), 14 * sin(t * 36 + n), 0), 's': (max(0.01, gone),) * 2 + (max(0.01, gone * (1.1 + 0.2 * sin(t * 47 + n))),)}
        out['jaw'] = {'r': (24 * sin(t * 24), 16 * sin(t * 21 + 1), 0)}
        return out
    play(stage, 'banish', 1.0, banish)


if __name__ == '__main__':
    export('girandole', girandole)
