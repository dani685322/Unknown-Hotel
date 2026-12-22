"""The Listener (file and node key: figure). An original creature: a tallow-pale, starved butler whose head is a gramophone horn full of teeth."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

start(11)
rnd = random.Random(11)

# Candle-wax skin with wine-dark hollows. Pale on purpose: skin, tendon, bone and linen are all painted on this one material.
FLESH = material('flesh', '#ecdcc2', 0.55)
BONE = material('bone', '#efe2c4', 0.35)
BRASS = material('brass', '#e8b862', 0.34, 0.45)
CLOTH = material('cloth', '#5f606e', 0.95)
GLOW = material('glow-throat', '#4a0604', 0.5, emit='#980803')


# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low, high):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def tint(color, base):
    """What to multiply `base` by to get `color`."""
    return tuple(min(1, c / b) for c, b in zip(srgb(color), srgb(base)))


def table(rows, x):
    """Smooth lookup in rows of (x, a, b, ...)."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for low, high in zip(rows, rows[1:]):
        if x <= high[0]:
            t = (x - low[0]) / (high[0] - low[0])
            t = lerp(t, t * t * (3 - 2 * t), 0.5)
            return tuple(lerp(a, b, t) for a, b in zip(low[1:], high[1:]))
    return rows[-1][1:]


def strand(points, radii, steps=5, sides=8, mat=FLESH):
    """A muscle, tendon or bone: smooth path, thickness given at even steps along it."""
    last = len(radii) - 1

    def size(t):
        i = min(int(t * last), last - 1)
        f = t * last - i
        return lerp(radii[i], radii[i + 1], f * f * (3 - 2 * f))
    return tube('strand', mat, curve(points, steps), size, sides)


def loft(rows, sides=20, mat=FLESH):
    """Closed skin over ellipses (z, cx, cy, rx, ry)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((cx + rx * math.cos(a), cy + ry * math.sin(a), z)) for a in (i / sides * math.tau for i in range(sides))] for z, cx, cy, rx, ry in rows]
    for low, high in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((low[i], low[(i + 1) % sides], high[(i + 1) % sides], high[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add('loft', bm, mat)


def ridges(obj, passes=2):
    """How far each vertex stands out from its neighbours: positive on tendons and knuckles, negative in grooves."""
    mesh = obj.data
    near = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        a, b = e.vertices
        near[a].append(b)
        near[b].append(a)
    value = []
    for v in mesh.vertices:
        if not near[v.index]:
            value.append(0)
            continue
        middle = sum((mesh.vertices[i].co for i in near[v.index]), Vector()) / len(near[v.index])
        size = sum((mesh.vertices[i].co - v.co).length for i in near[v.index]) / len(near[v.index])
        value.append((v.co - middle).dot(v.normal) / max(size, 1e-5))
    for _ in range(passes):
        value = [0.5 * x + 0.5 * sum(value[i] for i in n) / max(1, len(n)) for x, n in zip(value, near)]
    return value


RAW, DEEP, SINEW, IVORY = (tint(c, '#ecdcc2') for c in ('#c6b69e', '#401b23', '#ded0b2', '#ece4cf'))


def flesh_paint(obj, bones=(), along=(6, 6, 1.6), gain=3.2, dark=0.42):
    """Raw muscle with fibres, pale tendons on the ridges, dark grooves, and bone near the `bones` points (point, radius)."""
    height = ridges(obj)
    spots = [(Vector(p), r) for p, r in bones]
    mesh = obj.data
    colors = []
    for v, h in zip(mesh.vertices, height):
        co = v.co
        fibre = noise.fractal(Vector((co.x * along[0] * 5, co.y * along[1] * 5, co.z * along[2] * 5)), 1, 2, 3)
        patch = noise.noise(co * 4.0)
        c = mix(RAW, DEEP, clamp(dark + 0.75 * fibre + 0.45 * patch))
        c = mix(c, SINEW, clamp(h * gain))
        c = mix(c, DEEP, clamp(-h * gain * 1.1))
        for p, r in spots:
            d = (co - p).length
            if d < r:
                c = mix(c, IVORY, (1 - ease(d, r * 0.45, r)) * clamp(0.75 + h * 2 + fibre * 0.4))
        colors.append(c)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def rag(name, grid, lengths, thick=0.007, holes=(), wrap=False):
    """
    Torn cloth. `grid[u][v]` are points, v runs downwards; strip u keeps `lengths[u]` rows and ends in a torn point.
    """
    bm = bmesh.new()
    columns, rows = len(grid), len(grid[0])
    verts = {}

    def at(u, v):
        key = (u % columns if wrap else u, v)
        if key not in verts:
            verts[key] = bm.verts.new(grid[key[0]][v])
        return verts[key]
    for u in range(columns if wrap else columns - 1):
        n = min(lengths[u % len(lengths)], rows - 1)
        for v in range(n):
            if (u, v) in holes:
                continue
            if v == n - 1:
                a, b = Vector(grid[u][v + 1]), Vector(grid[(u + 1) % columns][v + 1])
                tip = bm.verts.new(a.lerp(b, rnd.uniform(0.15, 0.85)) + Vector((0, 0, rnd.uniform(-0.03, 0.03))))
                bm.faces.new((at(u, v), tip, at(u + 1, v)))
            else:
                bm.faces.new((at(u, v), at(u, v + 1), at(u + 1, v + 1), at(u + 1, v)))
    obj = add(name, bm, CLOTH)
    solid = obj.modifiers.new('solid', 'SOLIDIFY')
    solid.thickness, solid.offset = thick, 0
    apply_modifiers(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def cloth_paint(obj, hem=1.0, top=2.3):
    """Dusty shoulders, threadbare grey folds, brown grime toward the hem."""
    height = iter(ridges(obj, 1))

    def shade(co, n):
        worn = noise.fractal(Vector((co.x * 9, co.y * 9, co.z * 2.5)), 1, 2, 3)
        k = clamp(0.58 + 0.45 * worn + 2.2 * next(height), 0.2, 1)
        c = mix((1, 0.78, 0.7), (0.95, 0.97, 1), ease(co.z, hem, top))
        return tuple(k * x for x in c)
    return paint(obj, shade)


# ---------------------------------------------------------------- torso
SECTION = [  # z, centre y, half width, half depth
    (1.40, 0.07, 0.10, 0.075), (1.50, 0.085, 0.150, 0.095), (1.60, 0.11, 0.105, 0.072), (1.72, 0.135, 0.066, 0.055),
    (1.82, 0.12, 0.105, 0.090), (1.92, 0.085, 0.180, 0.150), (2.04, 0.06, 0.222, 0.185), (2.16, 0.075, 0.225, 0.180),
    (2.27, 0.12, 0.185, 0.140), (2.38, 0.165, 0.105, 0.095), (2.46, 0.20, 0.075, 0.072)]
SHOULDER = {-1: Vector((-0.43, 0.07, 2.185)), 1: Vector((0.43, 0.04, 2.285))}
bones = []
HINGE_Y, HINGE_Z, HUNCH = 0.13, 1.72, math.radians(23)


def hunch(p):
    """Bends everything above the waist forward."""
    p = Vector(p)
    a = HUNCH * ease(p.z, 1.62, 2.0)
    y, z = p.y - HINGE_Y, p.z - HINGE_Z
    return Vector((p.x, HINGE_Y + y * math.cos(a) - z * math.sin(a), HINGE_Z + z * math.cos(a) + y * math.sin(a)))


def bend(obj):
    for v in obj.data.vertices:
        v.co = hunch(v.co)
    obj.data.update()
    return obj


def skin_at(z, a, out=0.0):
    """Point on the ribcage; a = 0 is the front (-Y), positive toward +X."""
    cy, rx, ry = table(SECTION, z)
    return Vector((math.sin(a) * (rx + out), cy - math.cos(a) * (ry + out), z))


parts = [loft([(z, 0, table(SECTION, z)[0], max(0.04, table(SECTION, z)[1] - ease(z, 1.75, 1.9) * 0.055), max(0.04, table(SECTION, z)[2] - ease(z, 1.75, 1.9) * 0.055))
               for z in (1.40 + i * 0.053 for i in range(21))])]
RIBS = 7
for s in (-1, 1):
    for i in range(RIBS):
        f = i / (RIBS - 1)
        back, drop = lerp(2.36, 1.98, f), lerp(0.09, 0.15, f)
        reach_front = lerp(0.16, 0.62, max(0, f - 0.45) / 0.55)
        path = []
        for k in range(9):
            t = k / 8
            a = lerp(math.pi, reach_front, t)
            z = back - drop * math.sin(t * math.pi * 0.62) + (0.045 * ease(t, 0.75, 1) if i < 5 else 0)
            z += s * 0.008 + rnd.uniform(-0.005, 0.005)
            p = skin_at(z, a * s, 0.006 + 0.022 * f * ease(t, 0.3, 0.8))
            path.append(p)
        parts.append(strand(path, [0.016, 0.020, 0.023, 0.022, 0.016], 3, 7))
        if i > 0:
            bones += [(p + (p - Vector((0, p.y, p.z))) * 0.02, 0.034) for p in curve(path[3:], 2)]
    # collar bones, shoulder blades and the ropes of the neck and flank
    sh = SHOULDER[s]
    parts += [
        strand([(0.02 * s, -0.075, 2.27), (0.16 * s, -0.10, 2.315), (0.30 * s, -0.03, sh.z + 0.035), sh + Vector((0, 0, 0.03))], [0.022, 0.018, 0.02, 0.038]),
        strand([(0.03 * s, 0.24, 2.44), (0.15 * s, 0.22, 2.385), (0.31 * s, 0.14, sh.z + 0.06), sh], [0.055, 0.052, 0.045, 0.05]),
        strand([(0.10 * s, 0.215, 2.05), (0.20 * s, 0.20, 2.18), (0.33 * s, 0.15, sh.z), sh], [0.03, 0.05, 0.055, 0.05]),
        strand([(0.04 * s, -0.12, 2.17), (0.17 * s, -0.11, 2.21), (0.31 * s, -0.02, sh.z - 0.035), sh], [0.012, 0.030, 0.042, 0.05]),
        strand([(0.21 * s, 0.08, 1.98), (0.29 * s, 0.09, 2.10), sh + Vector((-0.02 * s, 0, -0.03))], [0.015, 0.035, 0.05]),
        strand([(0.13 * s, 0.03, 1.90), (0.068 * s, 0.09, 1.74), (0.10 * s, 0.03, 1.56)], [0.012, 0.020, 0.02]),
        strand([(0.045 * s, -0.03, 1.86), (0.028 * s, 0.075, 1.73), (0.035 * s, 0.01, 1.54)], [0.012, 0.018, 0.02]),
        strand([(0.03 * s, -0.01, 1.50), (0.11 * s, -0.015, 1.545), (0.165 * s, 0.07, 1.60), (0.10 * s, 0.17, 1.61)], [0.014, 0.02, 0.028, 0.02]),
        ball('cap', FLESH, sh, (0.062, 0.066, 0.066), 2)]
    bones += [((0.165 * s, 0.05, 1.60), 0.06), (tuple(sh + Vector((0, -0.03, 0.06))), 0.06)]
    bones += [(p, 0.03) for p in curve([(0.05 * s, -0.09, 2.29), (0.16 * s, -0.115, 2.325), (0.30 * s, -0.045, sh.z + 0.05)], 5)]
parts.append(strand([(0, -0.095, 2.27), (0, -0.115, 2.14), (0, -0.118, 2.02), (0, -0.07, 1.93)], [0.026, 0.02, 0.024, 0.008]))
bones += [((0, -0.13, 2.25 - 0.045 * i), 0.034) for i in range(7)]
# hump and stump of the neck
parts.append(strand([(0, 0.20, 2.16), (0, 0.235, 2.32), (0, 0.235, 2.46)], [0.11, 0.105, 0.075]))
torso = fuse(parts, 'torso', 0.0125, 2, 3700)
flesh_paint(torso, bones, dark=0.62)
SKIN = BVHTree.FromPolygons([v.co.copy() for v in torso.data.vertices], [list(f.vertices) for f in torso.data.polygons])
bend(torso)


def over_skin(p, gap=0.024):
    """Lifts a cloth point off the body, so no bone pokes through."""
    middle = Vector((0, table(SECTION, p.z)[0], p.z))
    way = (p - middle).normalized()
    hit = SKIN.ray_cast(middle + way * 0.9, -way)[0]
    if hit and (hit - middle).length + gap > (p - middle).length:
        return hit + way * gap
    return p


# ---------------------------------------------------------------- tailcoat
def coat_point(a, z):
    out = 0.034 + 0.02 * ease(z, 1.95, 1.7) + 0.012 * math.sin(a * 5 + z * 9) * (1 - ease(z, 1.8, 2.2))
    p = skin_at(max(z, 1.60), a, out)
    if z > 2.12:  # up and over the shoulders
        side = abs(math.sin(a)) ** 1.5
        k = ease(z, 2.10, 2.26) * side
        p.x += math.copysign(0.13 * k, a)
    return p


COLUMNS, ROWS = 25, 13
grid = []
lapels = {-1: [], 1: []}
for u in range(COLUMNS):
    f = u / (COLUMNS - 1) * 2 - 1  # -1 left lapel .. 0 back .. 1 right lapel
    side = 1 if f >= 0 else -1
    column = []
    for v in range(ROWS):
        t = v / (ROWS - 1)
        z = lerp(2.40, 0.62, t ** 1.15)
        opening = lerp(0.80, 1.35, ease(z, 2.2, 1.75))  # the coat hangs open, further at the waist
        a = side * lerp(math.pi, opening, abs(f))
        if z > 1.60:
            p = coat_point(a, z)
            peel = ease(abs(f), 0.80, 1.0) * ease(z, 1.62, 1.9)
            p += Vector((side * 0.035, -0.012, 0)) * peel
            p += (p - Vector((0, table(SECTION, z)[0], z))).normalized() * 0.022 * math.sin(f * 21 + z * 4) * ease(z, 2.3, 1.7)
            p = over_skin(p, 0.034)
        else:  # tails: they fall from the waist, spread, and stay behind the legs
            fall = (1.60 - z) / 0.98
            start_p = coat_point(a, 1.60)
            p = Vector((start_p.x * (1 + 1.5 * fall) + side * fall * (0.05 + 0.16 * abs(f)), start_p.y + 0.13 * fall + 0.14 * ease(fall, 0, 0.4) * abs(f), z))
            p.y += 0.045 * math.sin(f * 21 + 1.6 * 4) * ease(fall, 0, 0.6) + 0.05 * math.sin(fall * 4) * fall
        p += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.005
        column.append(p)
    grid.append(column)
    if u in (0, COLUMNS - 1):  # lapels, turned back from the open front
        for v in range(1, 7):
            p, wide = column[v], (0.03, 0.075, 0.095, 0.080, 0.050, 0.02)[v - 1]
            back = coat_point(side * (abs(math.atan2(p.x, -(p.y - table(SECTION, p.z)[0]))) + wide / 0.2), p.z)
            lapels[side].append([p + Vector((0, -0.010, 0)), over_skin(p.lerp(back, 0.55), 0.052), over_skin(back, 0.046) + Vector((0, 0, 0.02))])
half = (COLUMNS - 1) // 2
lengths = []
for u in range(COLUMNS - 1):
    d = min(abs(u - half), abs(u + 1 - half))
    lengths.append([rnd.choice((9, 11)), 12, 12, 11, 12, 11, 12, 10, 11, 9, 8, 8][min(d, 11)] - rnd.choice((0, 0, 1)))
holes = {(half, v) for v in range(7, 12)} | {(4, 3), (17, 5), (18, 5), (6, 8), (15, 9)}
coat = rag('coat', grid, lengths, 0.009, holes)
cloth_paint(coat, 0.7, 2.3)
bend(coat)
folds = []
for s in (-1, 1):
    columns = [list(c) for c in zip(*lapels[s])]
    lapel = rag('lapel', columns, [9], 0.008)
    folds.append(bend(cloth_paint(lapel, 0, 1)))

# trousers top: a sagging torn waistband
ring = []
for u in range(16):
    a = u / 16 * math.tau
    ring.append([skin_at(z, a, out) + Vector((0, 0, 0.012 * math.sin(a * 2 + 1))) for z, out in ((1.625, 0.022), (1.585, 0.028), (1.50, 0.034), (1.42, 0.055), (1.35, 0.04))])
band = rag('band', ring, [4, 3, 4, 4, 3, 4], 0.008, wrap=True)
cloth_paint(band, 1.2, 1.7)

# brass: two surviving buttons and a broken watch chain swinging from the ribs to the waistband
brassy = [ball('button', BRASS, skin_at(z, a, 0.055), (0.017, 0.012, 0.017), 1) for z, a in ((2.04, 1.22), (1.93, 1.32), (2.04, -1.2))]
chain = curve([skin_at(1.95, -1.0, 0.05), (-0.10, -0.12, 1.76), (0.02, -0.10, 1.68), (0.10, -0.03, 1.60)], 8)
brassy.append(tube('chain', BRASS, chain, lambda t: 0.0055 + 0.0035 * (int(t * 24) % 2), 5))
brassy.append(lathe('watch', BRASS, [(0.001, -0.012), (0.034, -0.010), (0.042, 0), (0.034, 0.010), (0.001, 0.012)], 12, (0.10, -0.075, 1.50), (82, 0, 14)))
brassy.append(tube('fob', BRASS, [(0.10, -0.03, 1.60), (0.105, -0.07, 1.575), (0.10, -0.075, 1.54)], 0.006, 5))
for b in brassy:
    bend(b)
    paint(b, lambda co, n: 0.75 + 0.3 * noise.noise(co * 40))

# ---------------------------------------------------------------- head: neck, elbow and horn
NECK = hunch((0, 0.20, 2.40))
AXIS = curve([(0, 0.17, 2.80), (0, 0.075, 2.985), (0, -0.15, 3.00), (0, -0.46, 2.92), (0, -0.78, 2.815)], 24)
walk = [0.0]
for a, b in zip(AXIS, AXIS[1:]):
    walk.append(walk[-1] + (b - a).length)
LENGTH = walk[-1]
FLARE = [(0, 0.066), (0.30, 0.070), (0.45, 0.086), (0.58, 0.130), (0.69, 0.200), (0.79, 0.290), (0.88, 0.372), (0.95, 0.450), (1.0, 0.515)]


def axis(u):
    """Centre, forward and up of the horn at u (0 = where the neck ends, 1 = rim)."""
    d = u * LENGTH
    i = next((i for i in range(len(walk) - 1) if walk[i + 1] >= d), len(walk) - 2)
    t = (d - walk[i]) / (walk[i + 1] - walk[i])
    ahead = (AXIS[min(i + 2, len(AXIS) - 1)] - AXIS[max(i - 1, 0)]).normalized()
    return AXIS[i].lerp(AXIS[i + 1], t), ahead, ahead.cross(Vector((1, 0, 0))) * -1


PETALS = 11
SEG = 7
WIDE, TALL = 0.93, 1.09  # a mouth stretched by a scream, not a round flower
edges = [i / PETALS + rnd.uniform(-0.012, 0.012) for i in range(PETALS)]
edges.append(edges[0] + 1)
grow = [rnd.uniform(0.96, 1.04) for _ in range(PETALS)]
grow[5] = 0.80  # the crushed petal
lip = [rnd.uniform(-0.012, 0.014) for _ in range(PETALS)]


def horn_point(u, k, out=0.0, curl=0.0):
    petal, step = divmod(k, SEG)
    petal %= PETALS
    turn = lerp(edges[petal], edges[petal + 1], step / SEG) * math.tau
    bulge = math.sin(math.pi * step / SEG) ** 0.7
    open_ = ease(u, 0.5, 1.0)
    here = lerp(1, lerp(1, grow[petal], bulge), open_)
    c, ahead, up = axis(u)
    r = table(FLARE, u)[0] * here * (1 + open_ * 0.032 * (bulge - 0.55)) + out
    split = max(0, 1 - abs(k % (PETALS * SEG) - 3 * SEG) / 2.6) * ease(u, 0.80, 1.0)  # a seam that has burst
    r -= split * 0.17
    p = c + (Vector((1, 0, 0)) * math.cos(turn) * lerp(1, WIDE, open_) + up * math.sin(turn) * lerp(1, TALL, open_)) * r
    dent = noise.fractal((p - (p - c).normalized() * out) * 5.5, 1, 2, 2)  # same dent on both shells
    dent = dent * 0.050 * ease(u, 0.35, 0.9)
    p += ahead * (dent - curl + open_ ** 3 * (bulge * 0.004 + lip[petal] - 0.05))
    if petal == 5:
        p += ahead * (-0.10 * open_ ** 2 * bulge) + up * 0.02 * bulge * open_
    return p


COUNT = PETALS * SEG
bm = bmesh.new()
plan = [(u, 0.007, 0, 'out') for u in (0.0, 0.12, 0.24, 0.36, 0.50, 0.62, 0.72, 0.785, 0.85, 0.92, 0.985)]
plan += [(1.0, 0.014, 0.022, 'rim'), (1.0, 0.020, 0.004, 'rim'), (1.0, 0.008, -0.012, 'rim')]
plan += [(u, -0.006, 0, 'in') for u in (0.985, 0.92, 0.85, 0.785, 0.72, 0.64, 0.52)]
hue = {'aged': tint('#8a6a34', '#e8b862'), 'bright': tint('#f0c878', '#e8b862'), 'green': tint('#4f6a4c', '#e8b862'), 'dark': tint('#3a2413', '#e8b862'),
       'red': tint('#8a0c1c', '#e8b862'), 'wine': tint('#45070d', '#e8b862')}
rings, colors = [], []
for u, out, curl, kind in plan:
    row = []
    for k in range(COUNT):
        if u <= 0.24 and k % 7:  # the elbow needs few sides
            row.append(None)
            continue
        p = horn_point(u, k, out, curl)
        row.append(bm.verts.new(p))
        spot = noise.fractal(p * 8, 1, 2, 3)
        seam = 1 if k % SEG == 0 else 0
        if kind == 'in':
            c = mix(hue['wine'], hue['red'], clamp(ease(u, 0.74, 0.93) + 0.35 * spot))
            c = mix(c, hue['aged'], 0.7 * seam * ease(u, 0.74, 0.88))
            x, low = p.x * 9, clamp(-math.sin(k / COUNT * math.tau) * 1.6)  # what has run out over the lower lip
            c = mix(c, (0.03, 0.008, 0.008), clamp(low * (0.45 + 1.5 * noise.noise(Vector((x * 2.2, 3, 0)))) * (1.25 - ease(u, 0.8, 1.0) * 0.6)))
            c = mix((0.012, 0.004, 0.004), c, ease(u, 0.70, 0.83))
        elif kind == 'rim':
            c = mix(hue['bright'], hue['aged'], clamp(0.75 + 1.8 * spot))
        else:
            c = mix(hue['aged'], hue['dark'], clamp(0.18 + 0.9 * spot))
            c = mix(c, hue['green'], clamp(noise.noise(p * 13 + Vector((5, 0, 0))) * 1.6 - 0.25))
            c = mix(c, hue['bright'], 0.8 * seam * ease(u, 0.5, 0.7))
        colors.append(c)
    rings.append(row)
bm.verts.index_update()
dark_faces = []
for r, (low, high) in enumerate(zip(rings, rings[1:])):
    step_low = 7 if low[1] is None else 1
    step_high = 7 if high[1] is None else 1
    for k in range(0, COUNT, max(step_low, step_high)):
        n = max(step_low, step_high)
        j = (k + n) % COUNT
        if step_low == step_high:
            face = bm.faces.new((low[k], low[j], high[j], high[k]))
        else:
            face = bm.faces.new([low[k], low[j]] + [high[(k + i) % COUNT] for i in range(7, -1, -1)])
        if plan[r][3] == 'in' and plan[r + 1][0] < 0.75:
            dark_faces.append(face)
bm.faces.new([v for v in rings[0] if v])
back = bm.faces.new(rings[-1])
dark_faces.append(back)
for f in dark_faces:
    f.material_index = 1
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
horn = add('horn', bm, BRASS)
horn.data.materials.append(CLOTH)
it = iter(colors)
paint(horn, lambda co, n: next(it))

# collars where brass bites into the neck, and one halfway round the elbow
fittings = []
for u, r, thick in ((0.015, 0.078, 0.016), (0.075, 0.074, 0.008), (0.47, 0.098, 0.011)):
    c, ahead, up = axis(u)
    ring = [c + (Vector((1, 0, 0)) * math.cos(a) + up * math.sin(a)) * r for a in (i / 18 * math.tau for i in range(18))]
    fittings.append(tube('collar', BRASS, ring, thick, 6, closed=True))
for f in fittings:
    paint(f, lambda co, n: mix(hue['aged'], hue['bright'], clamp(0.5 + noise.noise(co * 14))))

# teeth: two crooked rows, rooted in torn gums
TOOTH_U = 0.765


def inside(u, turn, out=0.0):
    c, ahead, up = axis(u)
    open_ = ease(u, 0.5, 1.0)
    ray = Vector((1, 0, 0)) * math.cos(turn) * lerp(1, WIDE, open_) + up * math.sin(turn) * lerp(1, TALL, open_)
    return c + ray * (table(FLARE, u)[0] + out), ray, ahead


def tooth(u, turn, length, thick, lean):
    root, ray, ahead = inside(u, turn, 0.02)
    around = ahead.cross(ray)
    path = []
    for i in range(5):
        t = i / 4
        path.append(root - ray * length * t * (1 - 0.12 * t) + ahead * length * (0.62 * t - 0.42 * t * t) + around * lean * length * t * t)
    t_obj = tube('tooth', BONE, path, lambda t: thick * (1 - t) ** 0.72 * (1 + 0.25 * math.sin(t * 3)) + 0.0008, 6)
    dirt = rnd.uniform(0.75, 1.0)
    top = Vector(path[0])
    return paint(t_obj, lambda co, n: mix((0.36, 0.13, 0.08), (dirt, dirt * 0.95, dirt * 0.84), ease((co - top).length / length, 0.12, 0.38)))


teeth = []
turn = 0.1
while turn < math.tau - 0.05:
    big = abs(math.sin(turn)) ** 1.5  # longest above and below, like jaws
    length = lerp(0.12, 0.225, big) * rnd.choice((0.5, 0.8, 0.95, 1.05, 1.2, 1.32))
    thick = rnd.uniform(0.019, 0.026) * (0.8 + length * 1.9)
    if rnd.random() > 0.07:
        teeth.append(tooth(TOOTH_U + rnd.uniform(-0.012, 0.012), turn, length, thick, rnd.uniform(-0.35, 0.35)))
    turn += rnd.uniform(0.20, 0.33)
for i in range(9):
    teeth.append(tooth(0.665, i / 9 * math.tau + rnd.uniform(-0.2, 0.2), rnd.uniform(0.05, 0.09), 0.012, rnd.uniform(-0.3, 0.3)))
print('teeth', len(teeth))

gum_path = []
for i in range(28):
    p, ray, ahead = inside(TOOTH_U + 0.012 * math.sin(i * 1.9), i / 28 * math.tau, 0.012)
    gum_path.append(p)
gums = tube('gums', FLESH, gum_path, lambda t: 0.026 + 0.011 * noise.noise(Vector((math.cos(t * math.tau) * 6, math.sin(t * math.tau) * 6, 0))), 5, closed=True)
paint(gums, lambda co, n: mix(tint('#5e1013', '#ecdcc2'), tint('#2a0608', '#ecdcc2'), clamp(0.4 + noise.noise(co * 25))))

# the light far down the throat: the groove of a record, still playing
c, ahead, up = axis(0.60)
groove = []
for i in range(37):
    t = i / 36
    a = t * 2.6 * math.tau
    r = lerp(0.112, 0.012, t) * (1 + 0.05 * math.sin(a * 2.3))
    groove.append(c + (Vector((1, 0, 0)) * math.cos(a) + up * math.sin(a)) * r + ahead * 0.012 * math.sin(a))
glow = tube('glow', GLOW, groove, lambda t: 0.0056 * math.sin(math.pi * clamp(t * 0.96 + 0.02)) ** 0.5 + 0.0008, 4)

# the winding crank, still fixed to the elbow; it breaks the outline on one side
c, ahead, up = axis(0.16)
X = Vector((1, 0, 0))
crank = [lathe('box', BRASS, [(0.001, 0), (0.058, 0), (0.066, 0.010), (0.058, 0.022), (0.030, 0.030), (0.024, 0.042), (0.001, 0.044)], 14, c + X * 0.056, (0, 90, 0)),
         tube('arm', BRASS, curve([c + X * 0.09, c + X * 0.165, c + X * 0.195 - up * 0.02 - ahead * 0.02, c + X * 0.20 - up * 0.13 - ahead * 0.075], 4), 0.0115, 6),
         lathe('grip', BRASS, [(0.001, 0), (0.013, 0.004), (0.022, 0.035), (0.019, 0.075), (0.010, 0.095), (0.001, 0.098)], 8, c + X * 0.185 - up * 0.13 - ahead * 0.075, (0, 90, 0))]
for k in crank[:2]:
    paint(k, lambda co, n: mix(hue['aged'], hue['bright'], clamp(0.4 + noise.noise(co * 18))))
paint(crank[2], lambda co, n: tint('#3a1a14', '#e8b862'))
# neck: ropes of muscle that climb out of the hump and grip the brass elbow
spine = [NECK + Vector((0, 0.02, -0.04)), (0, 0.10, 2.52), (0, 0.185, 2.67), (0, 0.175, 2.81)]
neck = [strand(spine, [0.085, 0.066, 0.058, 0.068], 6, 12)]
for i in range(8):
    a = i / 8 * math.tau + 0.2
    ray = Vector((math.cos(a), math.sin(a), 0))
    twist = Vector((math.cos(a + 0.7), math.sin(a + 0.7), 0))
    path = [Vector(spine[0]) + ray * 0.082, Vector(spine[1]) + ray * 0.055, Vector(spine[2]) + twist * 0.052]
    end = rnd.uniform(0.10, 0.36)
    for u in (0.03, end * 0.55, end):
        c, ahead, up = axis(u)
        w = Vector((1, 0, 0)) * math.cos(a + 0.7) - up * math.sin(a + 0.7) * -1
        path.append(c + w.normalized() * (0.082 if u == 0.03 else 0.074))
    neck.append(strand(path, [0.026, 0.021, 0.018, 0.020, 0.013, 0.004], 5, 6))
knobs = []
for i, p in enumerate(curve(spine, 3)[1:9]):
    q = p + Vector((0, 0.062, 0.012))
    neck.append(ball('knob', FLESH, q, (0.02, 0.03, 0.017), 1, (-20, 0, 0)))
    knobs.append((tuple(q + Vector((0, 0.02, 0))), 0.034))
neck = fuse(neck, 'neck', 0.009, 1, 1180)
flesh_paint(neck, knobs)

# a dirty wing collar still buttoned round the neck
collar_grid = []
for u in range(15):
    a = lerp(0.35, math.tau - 0.35, u / 14)
    ray = Vector((math.sin(a), -math.cos(a), 0))
    collar_grid.append([Vector((0, 0.215, 2.44)) + ray * 0.112 + Vector((0, 0.03, 0.095 - 0.03 * math.cos(a))), Vector((0, 0.20, 2.44)) + ray * 0.122 + Vector((0, 0, 0.03)), Vector((0, 0.19, 2.44)) + ray * 0.135 + Vector((0, 0, -0.045))])
wing = rag('wing', collar_grid, [2], 0.008)
wing.data.materials.clear()
wing.data.materials.append(FLESH)
paint(wing, lambda co, n: mix(tint('#cbbd9c', '#ecdcc2'), tint('#6d4a33', '#ecdcc2'), clamp(0.3 + 1.1 * noise.fractal(co * 11, 1, 2, 3))))

bend(wing)
head = [horn, *fittings, *crank, *teeth, gums, glow, neck]
COCK = Matrix.Translation(NECK) @ Matrix.Rotation(math.radians(11), 4, 'Y') @ Matrix.Rotation(math.radians(-6), 4, 'Z') @ Matrix.Translation(-NECK)
for h in head:  # cocked to one side, listening
    h.data.transform(COCK)


# ---------------------------------------------------------------- arms
def arm(s):
    sh = hunch(SHOULDER[s])
    el = Vector((0.565 * s, sh.y + 0.075, 1.38 + (sh.z - 2.18)))
    wr = Vector((0.525 * s, sh.y - 0.10, 0.69 + (sh.z - 2.18) * 0.6))
    out = Vector((s, 0, 0))
    ahead = Vector((0, -1, 0))
    up_parts = [
        strand([sh, sh.lerp(el, 0.5), el], [0.036, 0.024, 0.032], 6),
        strand([sh + out * 0.02 + Vector((0, 0, 0.02)), sh.lerp(el, 0.18) + out * 0.024, sh.lerp(el, 0.42) + out * 0.010], [0.054, 0.040, 0.010]),
        strand([sh + ahead * 0.02, sh.lerp(el, 0.45) + ahead * 0.026, sh.lerp(el, 0.80) + ahead * 0.020, el + ahead * 0.02], [0.022, 0.032, 0.018, 0.010]),
        strand([sh - ahead * 0.02, sh.lerp(el, 0.40) - ahead * 0.034, sh.lerp(el, 0.80) - ahead * 0.022, el - ahead * 0.02], [0.028, 0.036, 0.016, 0.012]),
        ball('elbow', FLESH, el, (0.040, 0.044, 0.046), 2)]
    upper = fuse(up_parts, 'upper', 0.010, 1, 400)
    flesh_paint(upper, [(tuple(el), 0.06)])

    # sleeve, torn off above the elbow
    grid = []
    CAP = ((0.006, 0.096), (0.060, 0.086), (0.100, 0.034), (0.098, -0.06))
    for u in range(12):
        a = u / 12 * math.tau
        ray = Vector((math.cos(a), math.sin(a), 0))
        column = []
        for r, up in CAP:  # a sagging, puffed shoulder that slopes away from the neck
            slope = -0.35 * r * math.cos(a) * s
            column.append(sh + ray * r * (1 + 0.10 * math.sin(a * 3 + s)) + Vector((-0.022 * s, 0, up + slope)))
        for v in range(1, 7):
            t = 0.10 + v / 6 * 0.95
            c = sh.lerp(el, t)
            r = lerp(0.092, 0.066, ease(t, 0, 0.6)) + 0.013 * math.sin(a * 3 + 7 * t + s) + 0.028 * ease(t, 0.55, 1.05)
            column.append(c + ray * r + Vector((0, 0, rnd.uniform(-0.012, 0.012))))
        grid.append(column)
    sleeve = rag('sleeve', grid, [rnd.choice((6, 7, 8, 9, 9)) for _ in range(12)], 0.008, holes={(2, 5), (7, 4)} if s > 0 else {(9, 6), (3, 3)}, wrap=True)
    cloth_paint(sleeve, 1.4, 2.3)
    # forearm: two bones, long wrung muscles, then a hand as long as a face
    fore = [
        strand([el, el.lerp(wr, 0.5) + out * 0.014, wr + out * 0.020], [0.030, 0.017, 0.022], 6),
        strand([el - ahead * 0.015, el.lerp(wr, 0.5) - out * 0.012 - ahead * 0.008, wr - out * 0.020], [0.036, 0.016, 0.020], 6),
        strand([el + ahead * 0.012 + out * 0.012, el.lerp(wr, 0.22) + ahead * 0.026 + out * 0.028, el.lerp(wr, 0.60) + ahead * 0.014 + out * 0.012, wr + ahead * 0.012], [0.026, 0.037, 0.016, 0.008]),
        strand([el - out * 0.015, el.lerp(wr, 0.25) - out * 0.032, el.lerp(wr, 0.62) - out * 0.018, wr - out * 0.012], [0.022, 0.032, 0.014, 0.008]),
        ball('elbow', FLESH, el, (0.041, 0.045, 0.047), 2),
        ball('point', FLESH, el + Vector((0, 0.036, 0.004)), (0.022, 0.022, 0.030), 2)]
    pale = [(tuple(el + Vector((0, 0.045, 0))), 0.055), (tuple(wr + out * 0.03), 0.035), (tuple(wr - out * 0.03), 0.035)]
    nails = []
    palm = wr + Vector((0, -0.012, -0.10))
    for i in range(4):  # index finger is the one nearest the body
        across = (-1.45 + i * 0.97) * s
        knuckle = wr + Vector((across * 0.037, -0.030 + 0.008 * abs(i - 1.3), -0.165 + 0.014 * abs(i - 1.2)))
        long = (0.310, 0.355, 0.325, 0.265)[i] * rnd.uniform(0.95, 1.05)
        spread = across * 0.055 + rnd.uniform(-0.012, 0.012)
        curl = rnd.uniform(0.85, 1.25)
        joints = [knuckle,
                  knuckle + Vector((spread * 0.55, -0.045, -0.40 * long)),
                  knuckle + Vector((spread * 0.90, -0.040 + 0.02 * curl, -0.70 * long)),
                  knuckle + Vector((spread * 0.95, 0.010 + 0.035 * curl, -0.95 * long))]
        fore.append(strand([wr, palm + Vector((across * 0.026, 0, 0.02)), knuckle], [0.022, 0.019, 0.021], 5, 7))
        for a, b, r1, r2 in ((joints[0], joints[1], 0.0185, 0.0165), (joints[1], joints[2], 0.0160, 0.0145), (joints[2], joints[3], 0.0140, 0.0085)):
            fore.append(strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.70, r2], 4, 7))
        fore += [ball('k', FLESH, joints[0], 0.0215, 1), ball('k', FLESH, joints[1], 0.0185, 1), ball('k', FLESH, joints[2], 0.0160, 1)]
        pale += [(tuple(j + Vector((0, -0.012, 0))), 0.026) for j in joints[:3]]
        tip, way = joints[3], (joints[3] - joints[2]).normalized()
        nails.append(tube('nail', FLESH, [tip - way * 0.030 + Vector((0, -0.004, 0)), tip + way * 0.010, tip + way * 0.045 + Vector((0, 0.010, 0))], lambda t: 0.0105 * (1 - t) ** 0.6 + 0.001, 5))
    thumb = [wr + Vector((-0.030 * s, -0.01, -0.03)), wr + Vector((-0.082 * s, -0.040, -0.115)), wr + Vector((-0.112 * s, -0.060, -0.205)), wr + Vector((-0.108 * s, -0.050, -0.285))]
    for a, b, r1, r2 in ((thumb[0], thumb[1], 0.024, 0.021), (thumb[1], thumb[2], 0.0195, 0.0165), (thumb[2], thumb[3], 0.0155, 0.0095)):
        fore.append(strand([a, a.lerp(b, 0.5), b], [r1, r1 * 0.78, r2], 4, 7))
    pale += [(tuple(j), 0.028) for j in thumb[1:3]]
    way = (thumb[3] - thumb[2]).normalized()
    nails.append(tube('nail', FLESH, [thumb[3] - way * 0.03, thumb[3] + way * 0.01, thumb[3] + way * 0.04 + Vector((0, 0.008, 0))], lambda t: 0.011 * (1 - t) ** 0.6 + 0.001, 5))
    fore = fuse(fore, 'fore', 0.0068, 1, 1480)
    flesh_paint(fore, pale)
    for n in nails:
        paint(n, lambda co, m: tint('#2e2224', '#ecdcc2'))
    # a starched cuff that has outlived its shirt
    grid = []
    way = (wr - el).normalized()
    for u in range(10):
        a = u / 10 * math.tau
        ray = Vector((math.cos(a), math.sin(a), 0))
        grid.append([wr - way * 0.13 + ray * 0.047, wr - way * 0.075 + ray * 0.051, wr - way * (0.022 if u % 3 else 0.035) + ray * 0.056])
    cuff = rag('cuff', grid, [2], 0.007, holes={(3, 1)} if s < 0 else (), wrap=True)
    cuff.data.materials.clear()
    cuff.data.materials.append(FLESH)
    paint(cuff, lambda co, n: mix(tint('#cbbd9c', '#ecdcc2'), tint('#5c2f22', '#ecdcc2'), clamp(0.25 + 1.3 * noise.fractal(co * 12, 1, 2, 3))))
    return sh, el, [upper, sleeve], [fore, cuff, *nails]


# ---------------------------------------------------------------- legs
def leg(s):
    hip = Vector((0.105 * s, 0.085, 1.48))
    knee = Vector((0.185 * s, -0.085 + 0.012 * s, 0.82))
    ankle = Vector((0.185 * s + 0.01, 0.085, 0.115))
    out = Vector((s, 0, 0))
    ahead = Vector((0, -1, 0))
    thigh = fuse([
        strand([hip, hip.lerp(knee, 0.5), knee], [0.060, 0.034, 0.036], 6),
        strand([hip + ahead * 0.02, hip.lerp(knee, 0.4) + ahead * 0.026, hip.lerp(knee, 0.85) + ahead * 0.020, knee + ahead * 0.012], [0.035, 0.044, 0.026, 0.020]),
        strand([hip - ahead * 0.03, hip.lerp(knee, 0.4) - ahead * 0.034, knee - ahead * 0.02], [0.045, 0.042, 0.016]),
        strand([hip + out * 0.03, hip.lerp(knee, 0.45) + out * 0.032, knee + out * 0.018], [0.040, 0.040, 0.016]),
        ball('knee', FLESH, knee, (0.045, 0.048, 0.050), 2)], 'thigh', 0.012, 1, 330)
    flesh_paint(thigh, [(tuple(knee + ahead * 0.03), 0.07)])
    grid = []
    for u in range(12):
        a = u / 12 * math.tau
        column = []
        for v in range(8):
            t = v / 7
            c = hip.lerp(knee, t * 1.30 - 0.03)
            if t > 0.8:
                c.y += 0.045
            r = lerp(0.098, 0.074, ease(t, 0.1, 0.7)) + 0.013 * math.sin(a * 3 + 8 * t + s) * (0.4 + t) + 0.022 * ease(t, 0.7, 1)
            column.append(c + Vector((math.cos(a) * r, math.sin(a) * r, rnd.uniform(-0.01, 0.01))))
        grid.append(column)
    trouser = rag('trouser', grid, [rnd.choice((3, 5, 6, 7, 7)) for _ in range(12)], 0.008, holes={(8, 3), (9, 4)} if s > 0 else {(10, 4)}, wrap=True)
    cloth_paint(trouser, 0.6, 1.6)

    heel = Vector((ankle.x, 0.125, 0.035))
    shin = [
        strand([knee, knee.lerp(ankle, 0.5) + ahead * 0.012, ankle], [0.040, 0.023, 0.030], 6),
        strand([knee - ahead * 0.02, knee.lerp(ankle, 0.27) - ahead * 0.044, knee.lerp(ankle, 0.62) - ahead * 0.022, ankle - ahead * 0.030, heel], [0.022, 0.044, 0.018, 0.013, 0.022]),
        strand([knee + out * 0.02, knee.lerp(ankle, 0.30) + out * 0.026, knee.lerp(ankle, 0.75) + out * 0.014, ankle + out * 0.022], [0.018, 0.026, 0.012, 0.014]),
        strand([knee - out * 0.02, knee.lerp(ankle, 0.30) - out * 0.028, knee.lerp(ankle, 0.75) - out * 0.012, ankle - out * 0.022], [0.018, 0.026, 0.012, 0.014]),
        ball('knee', FLESH, knee, (0.046, 0.049, 0.051), 2),
        ball('kneecap', FLESH, knee + ahead * 0.028, (0.032, 0.018, 0.040), 2),
        ball('heel', FLESH, heel, (0.034, 0.040, 0.035), 2)]
    pale = [(tuple(knee + ahead * 0.05), 0.055), (tuple(ankle + out * 0.03), 0.035), (tuple(ankle - out * 0.03), 0.035)]
    pale += [(tuple(knee.lerp(ankle, t) + ahead * 0.034), 0.026) for t in (0.2, 0.3, 0.4, 0.5, 0.6)]
    nails = []
    for i in range(5):  # big toe inside
        across = (-0.062 + i * 0.031) * s
        ball_ = Vector((ankle.x + across, -0.105 + 0.016 * i, 0.030 - 0.002 * i))
        long = (0.115, 0.125, 0.110, 0.095, 0.075)[i]
        r = (0.023, 0.017, 0.0165, 0.016, 0.015)[i]
        bend = ball_ + Vector((across * 0.18, -long * 0.55, 0.016))
        tip = ball_ + Vector((across * 0.25, -long, r * 0.55 - ball_.z + 0.001))
        shin.append(strand([ankle + Vector((across * 0.3, -0.01, -0.01)), Vector((ankle.x + across * 0.75, -0.02, 0.066)), ball_], [0.028, 0.020, r * 1.05], 5, 7))
        shin.append(strand([ball_, bend, tip], [r * 1.05, r, r * 0.72], 4, 7))
        pale.append((tuple(bend + Vector((0, 0, 0.012))), 0.022))
        nails.append(tube('nail', FLESH, [tip + Vector((0, 0.012, r * 0.55)), tip + Vector((0, -0.014, r * 0.35)), tip + Vector((0, -0.032, -0.003))], lambda t, r=r: r * 0.62 * (1 - t) ** 0.5 + 0.001, 5))
    shin.append(strand([heel, (ankle.x + 0.02 * s, 0.02, 0.026), (ankle.x + 0.03 * s, -0.08, 0.024)], [0.030, 0.022, 0.022]))
    shin = fuse(shin, 'shin', 0.0085, 1, 960)
    flesh_paint(shin, pale)
    for n in nails:
        paint(n, lambda co, m: tint('#2e2224', '#ecdcc2'))
    for o in (shin, *nails):  # nothing below the floor
        for v in o.data.vertices:
            v.co.z = max(v.co.z, 0.0)
    return hip, knee, [thigh, trouser], [shin, *nails]


arms = {s: arm(s) for s in (-1, 1)}
legs = {s: leg(s) for s in (-1, 1)}
body = [torso, wing, coat, *folds, band, *brassy]

everything = body + head + [o for limb in (*arms.values(), *legs.values()) for part in limb[2:] for o in part]
for o in everything:
    print('PART', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)) if len(o.data.polygons) > 150 else None
bake_ao(everything, rays=20, reach=0.35, floor=0.16, power=1.2)

pivot('body', (0, 0, 0), body)
pivot('head', NECK, head)
for s, side in ((-1, 'left'), (1, 'right')):
    hinge, elbow, high, low = arms[s]
    top = pivot(f'{side}Arm', hinge, high)
    pivot(f'{side}Forearm', elbow, low, top)
    hip, knee, high, low = legs[s]
    top = pivot(f'{side}Leg', hip, high)
    pivot(f'{side}Shin', knee, low, top)
for o in bpy.data.objects:
    if 'hinge' in o:
        print('NODE', o.name, o.parent.name if o.parent else '-', [round(x, 3) for x in o['hinge']], [m.name for c in o.children if c.type == 'MESH' for m in c.data.materials])
finish('figure')

if '--close' in sys.argv:  # extra pictures for judging, saved outside the project
    where = sys.argv[sys.argv.index('--close') + 1]
    camera, scene = bpy.data.objects['camera'], bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 900
    for tag, eye, look, lens in (('hall', (0.3, -4.5, 1.6), (0, 0, 1.75), 42), ('face', (0.35, -3.2, 2.0), (0, -0.7, 2.82), 75), ('chest', (-1.2, -2.6, 1.9), (0, 0, 1.95), 60),
                                 ('hand', (1.0, -1.7, 0.7), (0.53, -0.2, 0.5), 60), ('back', (1.6, 3.6, 2.4), (0, 0, 1.8), 45), ('feet', (3.6, -3.4, 1.7), (0, -0.1, 1.7), 42)):
        if tag == 'feet':
            for n, a in (('leftArm', -45), ('leftForearm', -45), ('rightArm', 40), ('rightForearm', -30), ('leftLeg', 35), ('leftShin', 40), ('rightLeg', -40), ('rightShin', 45), ('head', 20)):
                bpy.data.objects[n].rotation_euler.x = math.radians(a)
        camera.location, camera.data.lens = eye, lens
        camera.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(where, f'{tag}.png')
        bpy.ops.render.render(write_still=True)