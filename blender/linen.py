"""Linen: what is left of a chambermaid, crawling along the ceiling like a great pale spider made of wrung-out bed sheets.
An original character of this hotel. The origin is on the FLOOR below her; the ceiling is at 4.8 m and she hangs under it,
back up, face (a stretched, damp sheet with a cold light behind the mouth) turned down and forward to -Y.

Rest pose = clinging to the ceiling. Limbs are solved with two-bone IK for every frame, so planted gloves never slide.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
import moves

start(23)
R = random.Random(23)
CEILING = 4.8

linen = material('linen', '#ffffff', 0.88)
linen.use_backface_culling = False  # single-layer cloth, seen from both sides
damp = material('damp', '#ffffff', 0.42)
damp.use_backface_culling = False
wire = material('wire', '#ffffff', 0.34, 0.75)
glow = material('glow-within', '#dfe9ff', 0.6, emit='#c9dcff')
glow.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.999  # exported as BLEND; the fading is in the vertex alpha
glow.surface_render_method = 'BLENDED'

SHEET, AGED, STAIN, CREASE = srgb('#efe8d6'), srgb('#d3c199'), srgb('#8a6c42'), srgb('#5a4a38')
STRIPE, STARCH, GLOVE, GRIME = srgb('#9c4a42'), srgb('#f4f1ea'), srgb('#f6f4f0'), srgb('#6a6258')
VEIL, WET, WOOD, STEEL, BLACK = srgb('#f1eadb'), srgb('#857c72'), srgb('#c08a4e'), srgb('#b9b4ac'), srgb('#1c181b')


# ------------------------------------------------------------------ small helpers
def tint(color, k=1.0):
    return tuple(c * k for c in color)


def blend(a, b, t):
    t = min(1, max(0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def ramp(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bump(d, width):
    return math.exp(-(d / width) ** 2)


def dye(obj, colours):
    paint(obj)
    for entry, c in zip(obj.data.color_attributes['Col'].data, colours):
        entry.color = (*c, 1)
    return obj


def stained(co, k=1.0, base=SHEET):
    """Old bed linen: yellowed in clouds, with a few brown tide marks."""
    cloud = 0.5 + 0.6 * noise.fractal(co * 3.1, 1, 2, 3)
    mark = max(0, noise.noise(co * 6.3 + Vector((9, 2, 4)))) * 1.3
    return tint(blend(blend(base, AGED, 0.1 + 0.8 * cloud), STAIN, 0.6 * mark), k)


def grid(name, rows, mat=linen, wrap=False):
    """A sheet through rows of points."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(rows[0])
    for low, high in zip(verts, verts[1:]):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            bm.faces.new((low[j], low[k], high[k], high[j]))
    return add(name, bm, mat)


def rope(points, radius, rings, lobes=3, turns=1.6, deep=0.34, squash=(1, 1), wind=None, stripe=0.62, base=SHEET, shade=1.0):
    """Cloth wrung into a rope: `lobes` fat folds with sharp creases, spiralling. One woven stripe shows the twist."""
    pts = curve(points, max(1, math.ceil((rings - 1) / (len(points) - 1))))
    count, sides = len(pts), lobes * 4
    seed, side = R.random() * 40, None
    bm, loops, colours = bmesh.new(), [], []
    for i, p in enumerate(pts):
        t = i / (count - 1)
        along = (pts[min(count - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if side is None:
            side = Vector((1, 0, 0)) if abs(along.x) < 0.8 else Vector((0, 1, 0))
        side = (side - along * side.dot(along)).normalized()
        up = along.cross(side)
        spin = (wind(t) if wind else t * turns) * math.tau
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            fold = abs(math.sin(lobes * a / 2))
            fat = 1 + 0.16 * noise.noise(Vector((t * 5, k // 4 * 3.7, seed)))
            r = radius(t) * (1 - deep * (1 - fold)) * fat
            ring.append(bm.verts.new(p + side * math.cos(a + spin) * r * squash[0] + up * math.sin(a + spin) * r * squash[1]))
            c = blend(CREASE, stained(p * 1.0 + Vector((0, 0, k * 0.05)), shade, base), 0.35 + 0.65 * fold)
            if stripe and k in (2, 3):
                c = blend(c, STRIPE, stripe if k == 2 else stripe * 0.35)
            colours.append(c)
        loops.append(ring)
    for low, high in zip(loops, loops[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[j], high[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return dye(add('rope', bm, linen), colours)


def knot(at, along, size, base=SHEET, steps=15):
    """A real knot: a fat trefoil pulled tight round the rope."""
    turn = Vector(along).normalized().to_track_quat('Z', 'X').to_matrix() @ Matrix.Rotation(R.uniform(0, 6), 3, 'Z')
    k = size / 3.55
    ring = []
    for i in range(steps):
        a = i / steps * math.tau
        ring.append(Vector(at) + turn @ (Vector(((2 + math.cos(3 * a)) * math.cos(2 * a), (2 + math.cos(3 * a)) * math.sin(2 * a), 1.05 * math.sin(3 * a))) * k))
    obj = tube('knot', linen, ring, 0.98 * k, 5, closed=True)
    middle = Vector(at)
    return paint(obj, lambda co, n: blend(tint(CREASE, 1.2), stained(co, 1.0, base), ramp(0.35, 0.95, (co - middle).length / size)))


def rag(at, aim, length, width, droop=0.4, base=SHEET):
    """The short torn end that sticks out of a knot."""
    aim = Vector(aim).normalized()
    right = aim.cross(Vector((0, 0, 1)))
    right = (right if right.length > 0.1 else Vector((1, 0, 0))).normalized()
    front = right.cross(aim)
    rows, seed = [], R.uniform(0, 6)
    for i in range(4):
        v = i / 3
        w = width * (0.25 + 0.75 * v ** 0.7)
        rows.append([Vector(at) + aim * length * v * (1 + (R.uniform(-0.35, 0.15) if i == 3 else 0)) + right * u * w / 2 + front * 0.25 * w * math.sin(2.6 * u + seed + v * 2) + Vector((0, 0, -droop * length * v * v)) for u in (-1, -0.33, 0.33, 1)])
    return paint(grid('rag', rows), lambda co, n: stained(co, 0.92, base))


def drape(top, length, w0, w1, folds, deep, cols, rows, right=(1, 0, 0), down=(0, 0, -1), torn=0.2, base=SHEET, stripe=True, dirt=0.6, bend=0.0, shift=0.0, hem=False):
    """A hanging sheet: gathered at the top, falling in deepening folds to a torn (or ruffled) end."""
    right, down, top = Vector(right).normalized(), Vector(down).normalized(), Vector(top)
    front = right.cross(down).normalized()
    phase = R.uniform(0, 6)
    ends = [R.uniform(-1, 0.25) if j % 2 else R.uniform(-0.2, 0.5) for j in range(cols)]
    points, colours = [], []
    for i in range(rows):
        v = i / (rows - 1)
        w = w0 + (w1 - w0) * v ** 0.65
        row = []
        for j in range(cols):
            u = j / (cols - 1) * 2 - 1
            wave = math.sin(folds * math.pi * u + phase + 0.9 * v)
            fall = length * v * (1 + torn * ends[j] * v ** 3)
            p = top + right * (u * w / 2 + shift * v + 0.10 * deep * math.cos(folds * math.pi * 2 * u + phase)) + down * fall + front * (deep * (0.35 + 0.65 * v) * wave + bend * v * v)
            if hem and i >= rows - 2:
                p += front * (0.022 if i == rows - 1 else -0.004) * (1 if j % 2 else -1)
            row.append(p)
            c = stained(p, 0.80 + 0.20 * wave, base)
            if stripe and j in (1, cols - 2):
                c = blend(c, STRIPE, 0.6)
            colours.append(blend(c, GRIME, dirt * ramp(0.62, 1.05, v + 0.12 * noise.noise(p * 9))))
        points.append(row)
    return dye(grid('drape', points), colours)


# ------------------------------------------------------------------ where the joints are (metres, she faces -Y)
def basis(ahead, normal):
    x = Vector(ahead).normalized()
    y = (Vector(normal) - x * x.dot(Vector(normal))).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def solve(shoulder, hand, pole, l1, l2):
    """Two bones: gives (elbow, hand). The hand comes back if it was out of reach."""
    way = hand - shoulder
    d = way.length
    reach = (l1 + l2) * 0.9985
    if d > reach:
        hand, d = shoulder + way * (reach / d), reach
    d = max(d, abs(l1 - l2) + 0.02)
    way = (hand - shoulder).normalized()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    out = (pole - way * way.dot(pole)).normalized()
    return shoulder + way * a + out * math.sqrt(max(0, l1 * l1 - a * a)), hand


NECK, HIP, MIDDLE = Vector((0, -0.66, 4.46)), Vector((0, 0.52, 4.47)), Vector((0, -0.05, 4.47))
GRIP = 4.737  # height of the wrist when the glove lies on the ceiling


class Limb:
    def __init__(self, names, side, shoulder, hand, l1, l2, pole, yaw=None):
        self.names, self.side, self.l1, self.l2, self.yaw = names, side, l1, l2, yaw
        self.s0, self.pole = Vector(shoulder), Vector(pole)
        self.e0, self.w0 = solve(self.s0, Vector(hand), self.pole, l1, l2)

    def bend(self):
        return (self.w0 - self.s0).cross(self.pole)


LIMBS = {}
for side, word in ((1, 'left'), (-1, 'right')):
    LIMBS[word + 'Front'] = Limb((word + 'Arm', word + 'Forearm', word + 'Hand'), side, (0.15 * side, -0.46, 4.47), (1.14 * side, -1.24, GRIP), 0.80, 0.88, (0.35 * side, 0.25, -1), 40 * side)
    LIMBS[word + 'Mid'] = Limb((word + 'MidArm', word + 'MidForearm', word + 'MidHand'), side, (0.13 * side, 0.10, 4.46), (1.32 * side, 0.42, GRIP), 0.80, 0.88, (0.25 * side, 0.10, -1), 98 * side)
    LIMBS[word + 'Trail'] = Limb((word + 'Trail', word + 'TrailEnd'), side, (0.08 * side, 0.49, 4.46), (0.46 * side, 2.32, 4.30), 0.95, 1.05, (0.8 * side, 0, -1))


# ------------------------------------------------------------------ gloves: palm to the ceiling (+Z), fingers to -Y, wrist at the origin
def glove(side):
    parts = [ball('g', linen, (0, -0.066, 0.016), (0.044, 0.072, 0.021), 3), ball('g', linen, (0, -0.012, 0.004), (0.031, 0.045, 0.024), 2)]
    fingers = ((-0.034, -25, 0.150), (-0.012, -8, 0.186), (0.012, 9, 0.192), (0.034, 27, 0.160))
    for x, spread, length in fingers:
        a = math.radians(spread)
        out = Vector((math.sin(a), -math.cos(a), 0))
        base = Vector((x, -0.118, 0.010))
        path = curve([base - out * 0.03, base, base + out * length * 0.42 + Vector((0, 0, -0.030)), base + out * length * 0.78 + Vector((0, 0, -0.004)), base + out * length + Vector((0, 0, 0.034))], 4)
        parts.append(tube('g', linen, path, lambda t: 0.0135 - 0.0030 * t + 0.0022 * bump(t - 0.50, 0.07) + 0.0016 * bump(t - 0.76, 0.06), 8))
    a = math.radians(-68 * side)
    out = Vector((math.sin(a), -math.cos(a), 0))
    base = Vector((-0.030 * side, -0.040, 0.012))
    parts.append(tube('g', linen, curve([base, base + out * 0.055 + Vector((0, 0, -0.020)), base + out * 0.098 + Vector((0, 0, 0.004)), base + out * 0.122 + Vector((0, 0, 0.032))], 4), lambda t: 0.0165 - 0.0045 * t, 8))
    hand = fuse(parts, 'glove', 0.0062, 3, 500)
    paint(hand, lambda co, n: blend(blend(GLOVE, AGED, 0.25 * ramp(-0.05, 0.02, co.y)), GRIME, 0.75 * ramp(0.022, 0.040, co.z) + 0.55 * ramp(-0.22, -0.31, co.y)))
    extra = []
    for x, lean in ((-0.020, -0.012), (0, 0), (0.020, 0.012)):  # the three stitched darts on the back of a white glove
        line = tube('dart', linen, [(x * 0.8, -0.035, -0.0065), (x, -0.066, -0.0080), (x + lean, -0.104, -0.0050)], 0.0024, 4)
        extra.append(paint(line, lambda co, n: tint(GRIME, 0.55)))
    cuff = lathe('cuff', linen, [(0.031, -0.018), (0.036, 0.004), (0.046, 0.050), (0.0475, 0.056), (0.043, 0.056), (0.034, 0.010)], 13, (0, 0.004, 0.004), (-90, 0, 0))
    extra.append(paint(cuff, lambda co, n: tint(GLOVE, 0.92)))
    extra.append(paint(ball('button', linen, (0, 0.022, -0.0385), (0.0085, 0.0085, 0.005), 1), lambda co, n: tint(STAIN, 1.2)))
    return [hand, *extra]


# ------------------------------------------------------------------ limbs
def limb_parts(limb, spec):
    """`spec` is one entry per bone: (radius at the start, at the end, knots along it, turns)."""
    bones = [(limb.s0, limb.e0), (limb.e0, limb.w0)]
    out = []
    for (a, b), (r0, r1, knots, turns, rings) in zip(bones, spec):
        way = b - a
        bow = Vector((0, 0, -0.035)) + way.normalized().cross(Vector((0, 0, 1))) * R.uniform(-0.03, 0.03)

        def radius(t):
            r = r0 + (r1 - r0) * t
            for k, _ in knots:
                r *= 1 - 0.36 * bump(t - k, 0.055)
            return r * (1 + 0.10 * math.sin(math.pi * t))
        parts = [rope([a + way * t + bow * 4 * t * (1 - t) for t in (0, 0.25, 0.5, 0.75, 1)], radius, rings, 3, turns * limb.side)]
        for k, size in knots:
            spot = a + way * k + bow * 4 * k * (1 - k)
            parts.append(knot(spot, way + Vector((R.uniform(-0.12, 0.12), 0, R.uniform(-0.12, 0.12))), size))
            for _ in range(2 if size > 0.08 else 1):
                aim = Vector((R.uniform(-1, 1), R.uniform(-0.6, 1), R.uniform(-1.1, -0.2)))
                parts.append(rag(spot, aim, R.uniform(0.11, 0.20), R.uniform(0.05, 0.085)))
        out.append(parts)
    return out


pieces = {}
for key, limb in LIMBS.items():
    if limb.yaw is not None:
        thick = 1.0 if 'Front' in key else 0.92
        upper, fore = limb_parts(limb, (
            (0.060 * thick, 0.046 * thick, ((0.03, 0.098), (0.52, 0.074)), 1.7, 13),
            (0.050 * thick, 0.034 * thick, ((0.0, 0.092), (0.37, 0.068), (0.72, 0.058)), 2.0, 13)))
        hand = glove(limb.side)
        for part in hand:
            place(part, limb.w0, (0, 0, limb.yaw))
        pieces[limb.names[0]], pieces[limb.names[1]], pieces[limb.names[2]] = upper, fore, hand
    else:
        upper, tail = limb_parts(limb, ((0.064, 0.050, ((0.03, 0.100), (0.55, 0.078)), 1.7, 13), (0.052, 0.040, ((0.0, 0.092), (0.42, 0.080)), 1.2, 13)))
        way = (limb.w0 - limb.e0).normalized()
        right = way.cross(Vector((0, 0, 1))).normalized()
        # past the last knot the rope opens into a torn sheet
        tail.append(drape(limb.e0 + (limb.w0 - limb.e0) * 0.45, 0.62, 0.07, 0.42, 1.6, 0.045, 11, 7, right, way, torn=0.42, bend=-0.05))
        tail.append(drape(limb.e0 + (limb.w0 - limb.e0) * 0.45, 0.44, 0.06, 0.24, 1.2, 0.040, 6, 5, right + Vector((0, 0, 0.7)), way + Vector((0, 0, -0.25)), torn=0.5, stripe=False))
        pieces[limb.names[0]], pieces[limb.names[1]] = upper, tail


# ------------------------------------------------------------------ the body: washing being wrung out
def body_radius(t):
    r = 0.052 + 0.092 * bump(t - 0.24, 0.17) + 0.058 * bump(t - 0.88, 0.10) - 0.006 * bump(t - 0.64, 0.12)
    return r * (1 - 0.55 * ramp(0.94, 1.0, t))


SPINE = [NECK, Vector((0, -0.42, 4.50)), Vector((0, -0.08, 4.48)), Vector((0, 0.24, 4.455)), HIP + Vector((0, 0.06, 0))]
torso = rope(SPINE, body_radius, 29, 6, squash=(1.18, 0.92), wind=lambda t: 0.55 * t + 0.75 * ramp(0.35, 0.85, t), deep=0.36, stripe=0.5)
spine_path = curve(SPINE, 10)


def on_spine(t):
    i = min(len(spine_path) - 2, int(t * (len(spine_path) - 1)))
    f = t * (len(spine_path) - 1) - i
    return spine_path[i].lerp(spine_path[i + 1], f)


body = [torso, knot(on_spine(0.63), (0.15, 1, 0.1), 0.100), knot(on_spine(0.985), (0, 1, 0), 0.100)]
for t, aim in ((0.63, (0.8, 0.2, -0.7)), (0.63, (-0.9, -0.1, -0.5)), (0.985, (0.2, 1, -0.5)), (0.985, (-0.3, 0.9, -0.2))):
    body.append(rag(on_spine(t), aim, 0.21, 0.09))
# two sheets bound across the shoulders, so the arms grow out of something
for s in (-1, 1):
    body.append(rope([on_spine(0.40) + Vector((0.09 * s, 0, 0.05)), Vector((0.135 * s, -0.33, 4.55)), Vector((0.165 * s, -0.47, 4.50)), Vector((0.10 * s, -0.55, 4.40)), Vector((-0.02 * s, -0.47, 4.365))], lambda t: 0.038 * (0.5 + 0.7 * math.sin(math.pi * (0.1 + 0.8 * t))), 9, 3, 1.2 * s, base=STARCH, stripe=0))

# clothes pegs, one per vertebra, their round heads standing up
for i in range(10):
    t = 0.10 + 0.088 * i
    at = on_spine(t) + Vector((0, 0, body_radius(t) * 0.60))
    tall = 0.112 - 0.0035 * abs(i - 3)
    peg = [lathe('peg', linen, [(0.0125, 0.0), (0.0125, tall * 0.55), (0.0085, tall * 0.68), (0.0150, tall * 0.82), (0.0125, tall * 0.95), (0.0, tall)], 6)]
    for leg in (-1, 1):
        peg.append(cone('peg', linen, 0.006, 0.0105, 0.075, (0.014 * leg, 0, -0.030), (0, -13 * leg, 0), 4))
    seed = Vector((i * 3.1, 0, 0))
    peg = paint(join(peg, 'peg'), lambda co, n: tint(blend(WOOD, STAIN, 0.45 + 0.8 * noise.noise(co * 30 + seed)), 1.0))
    body.append(place(peg, at, (R.uniform(-13, 5), (9 if i % 2 else -9) + R.uniform(-5, 5), R.uniform(-25, 25))))


def hanger(t, wide, deep, lean, twist):
    """A wire coat hanger bent into a pair of ribs: hook at the spine, shoulders round the body, broken ends curling in below."""
    c = on_spine(t)
    top = body_radius(t) * 0.92 + 0.018
    w = wide
    side_path = lambda s, k: [(0.35 * w * s, 0, top + 0.004), (0.86 * w * s, 0.01, top - 0.075 * k), (1.0 * w * s, 0.018, top - 0.125 * k), (0.97 * w * s, 0.022, top - 0.17 * k), (0.72 * w * s, 0.012, top - deep * 0.86 * k), (0.40 * w * s, -0.004, top - deep * k), (0.16 * w * s, -0.03, top - deep * 0.93 * k)]
    left, right = side_path(-1, R.uniform(0.9, 1.05)), side_path(1, R.uniform(0.9, 1.05))
    frame = tube('hanger', wire, curve(left[::-1] + [(0, 0, top + 0.030)] + right, 2), 0.0062, 3)
    hook = [(0, 0, top + 0.024), (0, 0.002, top + 0.060), (0.004, 0.016, top + 0.082), (0.002, 0.038, top + 0.088), (0, 0.056, top + 0.074), (-0.002, 0.058, top + 0.054)]
    obj = join([frame, tube('hanger', wire, curve(hook, 2), 0.0050, 4)], 'hanger')
    paint(obj, lambda co, n: blend(STEEL, STAIN, 0.35 + 1.0 * noise.noise(co * 24 + Vector((t * 50, 0, 0)))))
    return place(obj, c, (lean, 0, twist))


ribs = [hanger(0.27, 0.200, 0.270, 8, 5), hanger(0.36, 0.215, 0.285, 4, -4), hanger(0.45, 0.200, 0.265, 0, 6), hanger(0.54, 0.172, 0.225, -6, -7), hanger(0.79, 0.150, 0.200, -10, 9)]


# ------------------------------------------------------------------ the head, built upright round the origin, face to -Y
TILT, ROLL = 38, 7
HEAD_N = Vector((0, 0.092, -0.158))  # the neck joint in the head's own space


def look(tilt, roll=0.0, yaw=0.0):
    """Orientation of the head in the world. tilt 0 looks at the horizon, 90 straight down; roll turns the face like a clock."""
    return Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(tilt), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y')


HEAD_R = look(TILT, ROLL)
HEAD_C = NECK - HEAD_R @ HEAD_N
MOUTH_Z, MOUTH_A, MOUTH_B, EYE_X, EYE_Z = -0.116, 0.049, 0.040, 0.051, 0.024


def mouth_s(x, z):
    return math.hypot(x / MOUTH_A, (z - MOUTH_Z) / MOUTH_B)


def eye_s(x, z):
    return math.hypot((abs(x) - EYE_X) / 0.036, (z - EYE_Z - 0.05 * (0.05 - abs(x))) / 0.030)


def skin(d):
    """A sheet pulled tight over a face: brow, sockets with the eyes pressing out, a blunt nose, a mouth breathing the cloth in."""
    x, y, z = d
    rx = 0.130 * (1 - 0.27 * max(0, -z) ** 1.7)
    v = Vector((x * rx, y * 0.150, z * (0.200 if z > 0 else 0.246)))
    if y < 0:
        v.y = -0.146 * (-y) ** 0.78
        front = ramp(0.05, 0.45, -y)
        push = 0.013 * bump(v.z - 0.066, 0.026) * bump(v.x, 0.085)
        push += 0.019 * bump(v.x, 0.013 + 0.10 * max(0, 0.03 - v.z)) * ramp(0.062, -0.012, v.z) * ramp(-0.054, -0.030, v.z)
        push += 0.012 * bump(math.hypot(abs(v.x) - 0.078, v.z + 0.022), 0.034)
        push += 0.016 * bump(math.hypot(v.x, v.z + 0.208), 0.036)
        push -= 0.013 * bump(math.hypot(abs(v.x) - 0.080, v.z + 0.100), 0.040)
        e = eye_s(v.x, v.z)
        push -= 0.037 * bump(e, 0.95)
        push += 0.020 * bump(math.hypot(abs(v.x) - EYE_X, v.z - EYE_Z), 0.0150)
        m = mouth_s(v.x, v.z)
        push -= 0.036 * max(0, 1 - (m / 1.02) ** 2) ** 1.3
        push += 0.008 * bump(m - 1.18, 0.26)
        # the cloth is taut: folds run out from the mouth and up into the cap
        a = math.atan2(v.z - MOUTH_Z, v.x)
        push += 0.0058 * math.cos(11 * a + 0.8) * ramp(1.25, 2.3, m) * ramp(5.2, 3.0, m) * ramp(0.6, 1.4, e)
        push += 0.0030 * math.cos(v.x * 150 + 0.5) * ramp(0.085, 0.13, v.z)
        v.y -= push * front
    return v


def under_edge(v):
    """Positive below the hem that runs under the nose and round to the ears: there the second, damp sheet shows."""
    wave = 0.004 * math.sin(v.x * 60 + 1)
    return min(-0.040 + 0.46 * abs(v.x) + wave - v.z, 0.050 - v.y)


def band_height(x, y):
    """Where the cap sits: high on the brow, low at the back."""
    a = math.atan2(x, -y)
    return 0.050 + 0.072 * math.cos(a)


def shell(name, mat, keep, shape, faces):
    obj = ball(name, mat, detail=6)
    places = [skin(v.co) for v in obj.data.vertices]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    gone = [f for f in bm.faces if not all(keep(places[v.index]) for v in f.verts)]
    for v in bm.verts:
        v.co = shape(places[v.index])
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return reduce(obj, faces)


def veil_shape(v):
    e = under_edge(v)
    return v * (1 + 0.030 * bump(e, 0.007))


def lower_shape(v):
    return v * (1 - 0.10 * ramp(0.006, -0.026, under_edge(v)))


veil = shell('veil', linen, lambda v: under_edge(v) < 0 and v.z < band_height(v.x, v.y) + 0.018, veil_shape, 1480)
lower = shell('lower', damp, lambda v: under_edge(v) > -0.028, lower_shape, 1200)


def face_colour(co, normal):
    x, y, z = co
    c = blend(VEIL, AGED, 0.18 + 0.45 * noise.fractal(co * 9, 1, 2, 3))
    if y < 0:
        e, m = eye_s(x, z), mouth_s(x, z)
        # tears and breath: soaked in the middle, with a brown tide line where it dried
        tear = bump(abs(x) - EYE_X - 0.008 + 0.006 * math.sin(z * 90), 0.010) * ramp(0.02, -0.01, z) * ramp(-0.13, -0.05, z + 0.02 * math.sin(x * 40))
        rough = 0.35 * noise.noise(co * 26)
        c = blend(c, STAIN, 0.65 * bump(e + rough - 1.55, 0.24) + 0.55 * bump(m * 0.8 + rough - 1.75, 0.22))
        c = blend(c, tint(WET, 0.62), 0.94 * ramp(1.5, 0.75, e + rough) + 0.7 * tear)
        c = blend(c, WET, 0.80 * ramp(2.1, 1.0, m + rough))
        c = blend(c, BLACK, 0.55 * ramp(1.0, 0.1, m) + 0.40 * bump(e - 0.62, 0.24))
    e = under_edge(co)
    return blend(c, STAIN, 0.65 * bump(e, 0.005))


paint(veil, face_colour)
paint(lower, face_colour)

# the light behind the cloth: a soft round of it lying on the mouth, and a bright heart that stays behind the cloth until she breathes in
LIP = -0.158
FACE_TREE = BVHTree.FromPolygons([v.co.copy() for v in lower.data.vertices], [list(p.vertices) for p in lower.data.polygons])


def light(steps, lift, alpha, shrink, spokes=20, over=(1,)):
    """`over`: also stay in front of the cloth at these fractions of the radius, so the lips never cut into a small light."""
    rows, fades = [], []
    for s in steps:
        row = []
        for k in range(spokes):
            a = (k + 0.5) / spokes * math.tau
            x, z = math.cos(a) * MOUTH_A * s, MOUTH_Z + math.sin(a) * MOUTH_B * s
            hit = FACE_TREE.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))[0]
            near = [FACE_TREE.ray_cast(Vector((x * k_, -0.5, MOUTH_Z + (z - MOUTH_Z) * k_)), Vector((0, 1, 0)))[0] for k_ in over]
            row.append((x * shrink, min([h.y for h in near if h], default=-0.10) - lift, MOUTH_Z + (z - MOUTH_Z) * shrink))
            fades.append(alpha(s, a, k) if hit else 0.0)
        rows.append(row)
    obj = grid('light', [r[::-1] for r in rows], glow, wrap=True)
    paint(obj)
    fades = [f for i in range(len(steps)) for f in fades[i * spokes:(i + 1) * spokes][::-1]]
    for entry, f in zip(obj.data.color_attributes['Col'].data, fades):
        entry.color = (1, 1, 1, f)
    return obj


def halo(s, a, k):
    return 0.0 if s > 2.2 else 0.26 * math.exp(-(s / 1.05) ** 2) * (1 + 0.30 * math.sin(11 * a) * ramp(0.8, 1.5, s)) * ramp(2.3, 1.5, s)


def heart(s, a, k):
    """Bright, with a row of teeth standing dark against it from inside, above and below."""
    tooth = k % 3 != 0 and abs(math.sin(a)) > 0.30
    if s > 0.98:
        return 0.0
    if s > 0.52 and tooth:
        return 0.05
    return 0.62 * (1 - 0.45 * s) if s < 0.9 else 0.22


lights = [light((0.02, 0.35, 0.7, 1.0, 1.3, 1.65, 2.0, 2.25), 0.005, halo, 0.66, 20, (1, 0.9, 0.8, 0.7, 0.6)), light((0.02, 0.46, 0.55, 0.88, 0.94, 1.0), -0.019, heart, 0.86, 39)]

# the starched cap
def band(a, up=0.0, out=0.0):
    z = 0.050 + 0.072 * math.cos(a) + up
    ring = math.sqrt(max(0.05, 1 - (z / (0.200 if z > 0 else 0.246)) ** 2))
    front = 1.0 if math.cos(a) < 0 else 1 + 0.02 * math.cos(a)
    return Vector((math.sin(a) * (0.130 * ring + 0.004 + out), -math.cos(a) * (0.150 * ring * front + 0.004 + out), z))


def frill(pleats, per, tall, lean, swing, rows=3, down=False):
    cols, out = pleats * per, []
    for i in range(rows):
        v = i / (rows - 1)
        row = []
        for j in range(cols):
            a = j / cols * math.tau
            high = tall * (0.62 + 0.38 * math.cos(a)) * (1 - 0.13 * (0.5 - 0.5 * math.cos(math.tau * j / per)) * (v == 1))
            wave = math.sin(math.tau * j / per) * swing * (0.25 + 0.75 * v)
            row.append(band(a) + (band(a, 0, 1) - band(a)).normalized() * (0.006 + lean * high * v + wave) + Vector((0, 0, (-1 if down else 1) * high * v)))
        out.append(row)
    obj = grid('frill', out, linen, wrap=True)
    shade = [tint(blend(STARCH, AGED, 0.10 + 0.35 * (i == 0)), 0.86 + 0.14 * math.sin(math.tau * j / per)) for i in range(rows) for j in range(cols)]
    return dye(obj, shade)


cap = [frill(29, 3, 0.108, 0.40, 0.0095), frill(24, 2, 0.030, 0.75, 0.0060, 2, True)]
puff = ball('puff', linen, detail=4)
for v in puff.data.vertices:
    d = v.co.copy()
    a = math.atan2(d.x, -d.y)
    base = band(a)
    lift = max(0, d.z)
    flat = math.sqrt(max(0, 1 - lift * lift))
    gather = 1 + 0.045 * math.cos(13 * a) * flat * lift * 2
    v.co = Vector((base.x * flat * gather * (1 + 0.24 * lift), base.y * flat * gather * (1 + 0.24 * lift) + 0.02 * lift, base.z + 0.128 * lift - 0.004 + (0.05 - base.z) * (1 - flat) * 0.9))
bm = bmesh.new()
bm.from_mesh(puff.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs((v.co - band(math.atan2(v.co.x, -v.co.y))).length) < 0.006 for v in f.verts)], context='FACES')
bm.to_mesh(puff.data)
bm.free()
cap.append(paint(reduce(puff, 340), lambda co, n: tint(blend(STARCH, AGED, 0.12 + 0.3 * noise.noise(co * 14)), 0.95)))
belt = grid('belt', [[band(j / 34 * math.tau, up, out) for j in range(34)] for up, out in ((-0.005, 0.008), (0.008, 0.0125), (0.020, 0.008))], linen, wrap=True)
cap.append(paint(belt, lambda co, n: tint(BLACK, 1.6)))

# the neck, cinched like a laundry bag
collar = []
cols = 34
out = []
for i, (r, along) in enumerate(((0.040, 0.004), (0.066, 0.030), (0.112, 0.062))):
    out.append([HEAD_N + Vector((math.cos(j / cols * math.tau) * r * (1 + 0.16 * i * 0.5 * math.sin(j * math.pi / 2 * 1.0 + 0.4)), math.sin(j / cols * math.tau) * r * (1 + 0.16 * i * 0.5 * math.sin(j * math.pi / 2 + 0.4)) + along * 0.75, -along * (1 + 0.25 * (j % 2) * (i == 2)))) for j in range(cols)])
collar.append(paint(grid('collar', out, linen, wrap=True), lambda co, n: stained(co, 0.95, VEIL)))
collar.append(rope([HEAD_N + Vector((0, 0.012, -0.012)), HEAD_N + Vector((0, -0.012, 0.030)), HEAD_N + Vector((0, -0.050, 0.075))], lambda t: 0.044 + 0.030 * t, 7, 4, 0.4, stripe=0))
collar.append(knot(HEAD_N + Vector((0, 0.004, -0.004)), (0, 0.6, -0.8), 0.074, VEIL))

# the ribbons: a bow at the back of the cap and two long tails, hanging straight down in the world
BOW = Vector((0, 0.158, -0.010))
bow = []
for s in (-1, 1):
    loop = [BOW + Vector((s * (0.012 + 0.085 * math.sin(k / 8 * math.pi) ** 0.8), 0.012 + 0.018 * math.sin(k / 8 * math.tau), 0.036 * math.cos(k / 8 * math.pi) * math.sin(k / 8 * math.pi) ** 0.4 + 0.012 * s)) for k in range(9)]
    bow.append(grid('bow', [[p + Vector((0, -0.016, 0)) for p in loop], [p + Vector((0, 0.020, 0)) for p in loop]], linen))
bow.append(ball('bow', linen, BOW + Vector((0, 0.010, 0)), (0.017, 0.015, 0.019), 1))

head_objs, mouth_objs = [veil, *cap, *collar], [lower]
HEAD_M = Matrix.Translation(HEAD_C) @ HEAD_R.to_4x4()
for obj in head_objs + mouth_objs + lights + bow:
    obj.data.transform(HEAD_M)
    obj.data.update()
bow_at = HEAD_M @ BOW
ribbon_dark = srgb('#2b2127')
for s in (-1, 1):
    rows = []
    for i in range(12):
        v = i / 11
        middle = bow_at + Vector((s * (0.02 + 0.13 * ramp(0, 0.35, v) + 0.015 * math.sin(v * 9 + s)), 0.030 * math.sin(v * 7 + 1.2 * s) + 0.03, -0.70 * v * (1.0 if s > 0 else 0.86)))
        turn = 0.7 * math.sin(v * 6 + s)
        across = Vector((math.cos(turn), math.sin(turn), 0)) * 0.021
        notch = Vector((0, 0, 0.035 if i == 11 else 0))
        rows.append([middle - across, middle + notch, middle + across])
    bow.append(grid('ribbon', rows, linen))
for obj in bow:
    paint(obj, lambda co, n: blend(ribbon_dark, GRIME, 0.3 + 0.5 * noise.noise(co * 20)))


# ------------------------------------------------------------------ what hangs down
APRON_AT, SHEETS_AT = Vector((0, 0.20, 4.39)), Vector((0, -0.08, 4.43))
apron = [drape(APRON_AT + Vector((0, 0, 0.02)), 1.06, 0.17, 0.50, 2.6, 0.040, 19, 10, base=STARCH, stripe=False, torn=0.10, dirt=0.8, hem=True)]
apron.append(rope([APRON_AT + Vector((x, y, z)) for x, y, z in ((-0.115, 0.05, 0.06), (-0.075, -0.045, 0.015), (0, -0.065, 0.0), (0.075, -0.045, 0.015), (0.115, 0.05, 0.06))], lambda t: 0.020, 9, 3, 1.5, base=STARCH, stripe=0))
pocket = [[APRON_AT + Vector((x, -0.052 - 0.012 * (i == 0), -0.40 - 0.13 * i / 2)) for x in (-0.055, 0.0, 0.055)] for i in range(3)]
apron.append(paint(grid('pocket', pocket), lambda co, n: stained(co, 0.72, STARCH)))
sheets = [
    drape((0.125, -0.36, 4.42), 1.02, 0.05, 0.26, 1.5, 0.042, 9, 9, (0.8, 0.6, 0), torn=0.45, shift=0.05),
    drape((-0.135, -0.28, 4.42), 0.80, 0.05, 0.22, 1.3, 0.040, 8, 8, (0.8, -0.6, 0), torn=0.5, shift=-0.04),
    drape((-0.10, 0.34, 4.42), 1.18, 0.05, 0.30, 1.7, 0.045, 10, 9, (0.9, 0.4, 0), torn=0.45, shift=-0.07),
    drape((0.10, 0.30, 4.41), 0.86, 0.04, 0.18, 1.2, 0.035, 7, 8, (0.7, -0.7, 0), torn=0.5, shift=0.08),
    drape((0.15, 0.04, 4.42), 0.66, 0.03, 0.10, 0.8, 0.025, 5, 7, (1, 0.3, 0), torn=0.6, stripe=False),
]

# ------------------------------------------------------------------ shadows, joints
everything = body + ribs + head_objs + mouth_objs + bow + apron + sheets + [o for group in pieces.values() for o in group]
for label, group in (('body', body), ('ribs', ribs), ('head', head_objs), ('mouth', mouth_objs), ('ribbons', bow), ('apron', apron), ('sheets', sheets), *pieces.items()):
    print('PART', label, sum(len(p.vertices) - 2 for o in group for p in o.data.polygons))
bake_ao(everything, 18, 0.15, 0.38, 0.85)

body_node = pivot('body', MIDDLE, body + ribs)
head_node = pivot('head', NECK, head_objs, body_node)
mouth_at = HEAD_M @ Vector((0, LIP, -0.022))
flare_at = HEAD_M @ Vector((0, LIP + 0.01, MOUTH_Z))
mouth_node = pivot('mouth', mouth_at, mouth_objs, head_node)
pivot('flare', flare_at, lights, mouth_node)
pivot('ribbons', bow_at, bow, head_node)
pivot('apron', APRON_AT, apron, body_node)
pivot('sheets', SHEETS_AT, sheets, body_node)
for limb in LIMBS.values():
    up = body_node
    for name, at in zip(limb.names, (limb.s0, limb.e0, limb.w0)):
        up = pivot(name, at, pieces[name], up)
# The mouth stretches and hollows along the head's own axes, and the head is modelled tilted: so turn those two nodes with it.
for name in ('mouth', 'flare'):
    node = bpy.data.objects[name]
    mesh = next(c for c in node.children if c.type == 'MESH')
    mesh.data.transform(HEAD_R.inverted().to_4x4())
    mesh.data.update()
mouth_node.delta_rotation_euler = HEAD_R.to_euler()
bpy.data.objects['flare'].location = HEAD_R.transposed() @ (flare_at - mouth_at)
FACE = Vector((0, -0.165, -0.01))  # the middle of the face, in head space


# ------------------------------------------------------------------ movement
def turn_of(pitch=0.0, roll=0.0, yaw=0.0):
    """World turn of the body. Pitch 90 hangs her head down."""
    return look(pitch, roll, yaw)


def track(keys, f):
    """Value at frame f. keys: (frame, value, ease) with ease s(mooth), i(n: starts slow), o(ut: ends slow), l(inear)."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (fa, a, *_), (fb, b, *how) in zip(keys, keys[1:]):
        if f <= fb:
            u = (f - fa) / (fb - fa)
            ease = how[0] if how else 's'
            u = {'s': u * u * (3 - 2 * u), 'i': u * u, 'o': 1 - (1 - u) ** 2, 'l': u}[ease]
            if isinstance(a, (int, float)):
                return a + (b - a) * u
            return tuple(p + (q - p) * u for p, q in zip(a, b))
    return keys[-1][1]


def angles(turn):
    return tuple(math.degrees(a) for a in turn.to_euler('XYZ'))


class Pose:
    """Where the body, face and hands are in the world; `nodes()` turns that into joint angles."""

    def __init__(self):
        self.at, self.turn, self.size = MIDDLE.copy(), Matrix.Identity(3), (1, 1, 1)
        self.head = HEAD_R.copy()
        self.hands, self.poles, self.spin = {}, {}, {}
        self.apron = self.sheets = self.ribbons = Matrix.Identity(3)
        self.wide = 1.0                      # sheets spread sideways
        self.mouth, self.drop = (1, 1, 1), 0.0
        self.flare, self.out = 1.0, 0.0      # size of the light, and how far its bright heart has come through the cloth
        self.root = {}

    def neck(self):
        return self.at + self.turn @ (NECK - MIDDLE)

    def face_to(self, spot):
        """Moves the whole body so that the middle of the face is at `spot`."""
        face = self.neck() + self.head @ (FACE - HEAD_N)
        self.at += Vector(spot) - face

    def nodes(self):
        back = self.turn.transposed()
        head = self.head @ HEAD_R.transposed()
        out = {
            'root': self.root,
            'body': {'l': tuple(self.at - MIDDLE), 'r': angles(self.turn), 's': self.size},
            'head': {'r': angles(back @ head)},
            'mouth': {'s': self.mouth, 'l': tuple(HEAD_R @ Vector((0, 0, -self.drop)))},
            'flare': {'s': (self.flare, 1, self.flare), 'l': (0, -self.out, 0)},
            'ribbons': {'r': angles(head.transposed() @ self.ribbons)},
            'apron': {'r': angles(back @ self.apron)},
            'sheets': {'r': angles(back @ self.sheets), 's': (self.wide, 1, 1)},
        }
        for key, (spot, hand_turn) in self.hands.items():
            limb = LIMBS[key]
            pole = Vector(self.poles.get(key, limb.pole))
            shoulder = self.at + self.turn @ (limb.s0 - MIDDLE)
            elbow, wrist = solve(shoulder, Vector(spot), pole, limb.l1, limb.l2)
            while elbow.z < 0.13 and pole.z < 3:  # lying on the floor, not in it
                pole = pole + Vector((0, 0, 0.12))
                elbow, wrist = solve(shoulder, Vector(spot), pole, limb.l1, limb.l2)
            slip = (wrist - Vector(spot)).length
            if slip > 0.01:
                REACH.setdefault(key, []).append(round(slip, 3))
            was, now = limb.bend(), (wrist - shoulder).cross(pole)
            twirl = math.radians(self.spin.get(key, 0))
            upper = basis(elbow - shoulder, now) @ basis(limb.e0 - limb.s0, was).transposed()
            fore = basis(wrist - elbow, now) @ basis(limb.w0 - limb.e0, was).transposed()
            if twirl:
                upper = Matrix.Rotation(twirl, 3, elbow - shoulder) @ upper
                fore = Matrix.Rotation(twirl * 1.7, 3, wrist - elbow) @ fore
            out[limb.names[0]] = {'r': angles(back @ upper)}
            out[limb.names[1]] = {'r': angles(upper.transposed() @ fore)}
            if limb.yaw is not None:
                out[limb.names[2]] = {'r': angles(fore.transposed() @ hand_turn)}
        return out


REACH = {}


def flat_hand(key, yaw=0.0, droop=0.0):
    """Glove turned `yaw` degrees from rest about the vertical; `droop` lets the fingers hang down (minus: they reach up)."""
    limb = LIMBS[key]
    z = lambda a: Matrix.Rotation(math.radians(a), 3, 'Z')
    return z(limb.yaw + yaw) @ Matrix.Rotation(math.radians(droop), 3, 'X') @ z(-limb.yaw)


def aimed_hand(key, fingers, palm):
    """Glove with its fingers along one direction and its palm facing another."""
    a = math.radians(LIMBS[key].yaw)
    return basis(fingers, palm) @ basis((math.sin(a), -math.cos(a), 0), (0, 0, 1)).transposed()


def mirror(v, side):
    return Vector((v[0] * side, v[1], v[2]))


SPEED, STEP = 2.2, 1.6
STRIDE, HOLD = SPEED * STEP, 0.60
START = {'leftFront': 0.0, 'rightMid': 0.13, 'rightFront': 0.5, 'leftMid': 0.63}
LANE = {'Front': (0.98, -0.62), 'Mid': (1.10, 0.27)}  # sideways and lengthwise middle of each hand's stroke


def crawl(p):
    """p from 0 to 1. A planted glove moves back exactly as fast as the game moves her forward."""
    a = p * math.tau
    s = Pose()
    s.at = MIDDLE + Vector((0.075 * math.sin(a + 0.5), 0.05 * math.sin(2 * a + 0.4), -0.075 - 0.050 * math.cos(2 * a - 0.5)))
    s.turn = turn_of(3 + 4 * math.sin(2 * a + 0.3), -9 * math.sin(a + 0.5), 10 * math.sin(a + 0.15))
    tick = 7 * bump((p - 0.30 + 0.5) % 1 - 0.5, 0.035) - 9 * bump((p - 0.72 + 0.5) % 1 - 0.5, 0.03)
    s.head = look(TILT + 6 * math.sin(2 * a + 1.5), ROLL + 9 * math.sin(a - 0.7) + tick, 13 * math.sin(a - 0.9))
    for key, begin in START.items():
        limb = LIMBS[key]
        x, y = LANE['Front' if 'Front' in key else 'Mid']
        u = (p - begin) % 1.0
        if u < HOLD:
            spot, droop = Vector((x, y + STRIDE * (u - HOLD / 2), GRIP)), 0.0
        else:
            w = (u - HOLD) / (1 - HOLD)
            y0, y1, slope = y + STRIDE * HOLD / 2, y - STRIDE * HOLD / 2, STRIDE * (1 - HOLD)
            h = 2 * w ** 3 - 3 * w ** 2 + 1
            along = h * y0 + (w ** 3 - 2 * w ** 2 + w) * slope + (1 - h) * y1 + (w ** 3 - w ** 2) * slope
            lift = math.sin(math.pi * w ** 0.85)
            spot = Vector((x + 0.10 * lift, along, GRIP - 0.33 * lift ** 1.2))
            droop = track([(0, 0), (0.18, -20), (0.45, 58), (0.72, 20), (0.90, -13), (1, 0)], w)
        s.hands[key] = (mirror(spot, limb.side), flat_hand(key, 0, droop))
        s.poles[key] = mirror((0.30, 0.18 if 'Front' in key else 0.02, -1), limb.side)
    for side, key in ((1, 'leftTrail'), (-1, 'rightTrail')):
        lag = a - 1.1 + (0.5 if side < 0 else 0)
        s.hands[key] = (LIMBS[key].w0 + Vector((0.15 * math.sin(lag), 0.03 * math.cos(2 * lag), 0.07 * math.sin(2 * lag) - 0.02)), None)
        s.poles[key] = Vector((0.8 * side + 0.9 * math.sin(lag + 0.9), 0, -1))
    s.apron = look(17 + 7 * math.sin(2 * a - 1.2), 6 * math.sin(a - 0.9), 5 * math.sin(a - 0.6))
    s.sheets = look(21 + 9 * math.sin(2 * a - 1.7), 8 * math.sin(a - 1.4), 8 * math.sin(a - 1.0))
    s.ribbons = look(24 + 12 * math.sin(2 * a - 2.0), 10 * math.sin(a - 1.8), 10 * math.sin(a - 1.2))
    breath = math.sin(2 * a)
    s.mouth = (1, 1 + 0.16 * breath, 1 + 0.03 * breath)
    s.flare = 0.95 + 0.10 * breath
    return s


# The pose she freezes in: all four gloves on the ceiling.
STILL = {'leftFront': (0.92, -1.36, 0), 'rightFront': (1.02, -0.72, 0), 'leftMid': (1.22, 0.62, 0), 'rightMid': (1.10, 0.06, 0)}
STUCK = {'leftTrail': (0.50, 1.66, 4.69), 'rightTrail': (-0.44, 1.78, 4.69)}


def frozen(s):
    for key, (x, y, yaw) in STILL.items():
        s.hands[key] = (mirror((x, y, GRIP), LIMBS[key].side), flat_hand(key, yaw))
        s.poles[key] = mirror((0.30, 0.16, -1), LIMBS[key].side)
    return s


def listen(f):
    t = f / 30
    s = frozen(Pose())
    ring = math.exp(-5.5 * t)
    s.at = MIDDLE + Vector((0.02, 0.03 - 0.09 * ring * math.sin(13 * t), -0.07 - track([(0, 0), (9, 0.015), (18, 0.10), (27, 0.115)], f)))
    s.turn = turn_of(3 - 5 * ring * math.sin(13 * t), track([(0, -4), (6, -4), (18, 6), (27, 7)], f), 6)
    shiver = track([(17, 0), (19, 1), (27, 0.5)], f) * math.sin(f * 2.4)
    # tick, tick, tick: further each time, and past where a neck would stop
    roll = track([(0, ROLL), (4, ROLL - 9, 'o'), (7, 48, 'o'), (10, 44), (13, 96, 'o'), (15, 92), (18, 146, 'o'), (27, 152)], f) + 1.6 * shiver
    tilt = track([(0, TILT), (4, TILT - 5, 'o'), (7, 48, 'o'), (10, 48), (13, 60, 'o'), (15, 60), (18, 71, 'o'), (27, 74)], f)
    s.head = look(tilt, roll, track([(0, 0), (4, 4), (18, -9), (27, -11)], f))
    for side, key in ((1, 'leftTrail'), (-1, 'rightTrail')):
        begin = 7 if side > 0 else 10
        s.hands[key] = (track([(0, tuple(LIMBS[key].w0)), (begin, tuple(LIMBS[key].w0 + Vector((0, 0, -0.03)))), (begin + 6, STUCK[key], 'i')], f), None)
        s.poles[key] = Vector((0.9 * side, 0, -1))
    sway = lambda size, speed, lag: size * math.exp(-3.2 * max(0, t - lag)) * math.cos(speed * max(0, t - lag))
    s.apron = look(sway(17, 11, 0.02), 2, 0)
    s.sheets = look(sway(21, 10, 0.05), -3 + sway(5, 8, 0.1), 0)
    s.ribbons = look(sway(26, 13, 0.06), track([(0, 0), (18, 8), (27, 4)], f), 0)
    suck = track([(0, 0), (11, -0.15), (14, 0.1), (20, 1, 'o'), (27, 0.9)], f)
    s.mouth = (1 - 0.05 * suck, 1 + 0.80 * suck, 1 + 0.10 * suck)
    s.flare, s.out = 1 + 0.42 * max(0, suck), 0.026 * max(0, suck)
    return s


HUNG = (0, -0.06, 1.80)  # where her face ends, straight below the origin
WIDE = {  # hand, fingers, palm (for the left side)
    'Front': ((1.26, -0.52, 2.28), (0.35, -0.80, 0.25), (-0.75, -0.55, -0.25)),
    'Mid': ((1.06, -0.30, 3.06), (0.55, -0.62, 0.45), (-0.55, -0.70, -0.30)),
}


def hung_body(s, face, tilt, roll, yaw, lean, swing=0.0, twist=0.0):
    s.turn = turn_of(lean, swing, twist)
    s.head = look(tilt, roll, yaw)
    s.face_to(face)


def reach_out(s, kind, side, spot, fingers, palm, pole=(0.7, 0.55, 0.3)):
    key = ('left' if side > 0 else 'right') + kind
    s.hands[key] = (mirror(spot, side), aimed_hand(key, mirror(fingers, side), mirror(palm, side)))
    s.poles[key] = mirror(pole, side)


DROP = 16


def drop(f):
    first = listen(27)
    last = Pose()
    hung_body(last, HUNG, 4, 9, 0, 80)
    s = Pose()
    way = track([(0, 0), (3, -0.05, 'o'), (5, 0.02, 'i'), (11, 1.06, 'i'), (13, 0.965, 's'), (16, 1.0, 's')], f)
    s.at = first.at.lerp(last.at, way)
    s.at.y += -0.55 * math.sin(math.pi * min(1, max(0, way))) * (way > 0)  # the arc of the swing
    lean = track([(0, 3), (3, -5, 'o'), (5, 6, 'i'), (11, 93, 'l'), (13, 74), (16, 80)], f)
    s.turn = turn_of(lean, track([(0, 7), (6, 3), (11, -6), (16, 0)], f), track([(0, 6), (11, 0)], f))
    s.head = look(track([(0, 74), (4, 80), (11, -9), (13, 10), (16, 4)], f), track([(0, 152), (4, 156), (11, 22), (13, 4), (16, 9)], f), track([(0, -11), (11, 0)], f))
    if f >= 11:  # from here the face is what must be in the right place
        s.face_to(Vector(HUNG) + Vector(track([(11, (0.02, 0.05, -0.16)), (13, (0, -0.03, 0.07)), (16, (0, 0, 0))], f)))
    for side, word in ((1, 'left'), (-1, 'right')):
        for kind, let_go in (('Front', 3), ('Mid', 5)):
            key = word + kind
            spot0, turn0 = first.hands[key]
            goal, fingers, palm = WIDE[kind]
            u = track([(let_go, 0), (12, 1.0, 's'), (14, 1.06), (16, 1)], f)
            arc = math.sin(math.pi * min(1, u))
            spot = Vector(spot0).lerp(mirror(goal, side), u) + Vector((0.30 * side * arc, -0.35 * arc, 0.35 * arc))
            q = turn0.to_quaternion().slerp(aimed_hand(key, mirror(fingers, side), mirror(palm, side)).to_quaternion(), min(1, u))
            s.hands[key] = (spot, q.to_matrix())
            s.poles[key] = Vector(first.poles[key]).lerp(mirror((0.7, 0.55, 0.3), side), min(1, u))
        key = word + 'Trail'
        s.hands[key] = (track([(0, STUCK[key]), (3, STUCK[key]), (7, (0.30 * side, 0.72, 4.69), 's')], f), None)
        s.poles[key] = Vector(track([(0, (0.9 * side, 0, -1)), (9, (0.9 * side, 0.6, 0))], f))
    # cloth is late: it stays up while she falls, then snaps past
    s.apron = look(track([(0, 0), (4, 3), (10, 88), (13, 30), (16, 12)], f), 3, 0)
    s.sheets = look(track([(0, 0), (4, 4), (10, 104), (13, 24), (16, 8)], f), -4, 0)
    s.ribbons = look(track([(0, 0), (4, 4), (11, 120), (13, 40), (16, 14)], f), track([(0, 4), (10, 30), (16, 0)], f), 0)
    s.wide = track([(4, 1), (12, 1.5), (16, 1.35)], f)
    suck = track([(0, 0.9), (4, 1.1), (9, 0.2), (16, 0.35)], f)
    s.mouth = (1, 1 + 0.80 * suck, 1 + 0.10 * suck + track([(5, 0), (12, 0.38), (16, 0.26)], f))
    s.flare, s.out = track([(0, 1.38), (9, 1.2), (13, 1.45), (16, 1.35)], f), 0.026
    return s


CLOSE = {
    'Front': ((0.43, -0.92, 2.00), (-0.42, -0.90, -0.05), (-0.88, 0.40, -0.12)),
    'Mid': ((0.44, -0.84, 1.45), (-0.45, -0.85, 0.25), (-0.80, 0.42, 0.42)),
}


def grab(f):
    s = Pose()
    shake = track([(5, 0), (7, 1), (27, 0.75)], f)
    face = Vector(HUNG) + Vector(track([(0, (0, 0, 0)), (3, (0, 0.17, 0.06), 'o'), (6, (0, -0.44, -0.01), 'i'), (8, (0, -0.36, 0)), (27, (0, -0.47, 0))], f))
    face += Vector((0.020 * math.sin(f * 2.3), 0.012 * math.sin(f * 3.1), 0.014 * math.sin(f * 2.7 + 1))) * shake
    hung_body(s, face, track([(0, 4), (3, -14, 'o'), (6, 12, 'i'), (9, 2), (27, 5)], f) + 3 * shake * math.sin(f * 2.1),
              track([(0, 9), (3, -5), (6, 14), (12, -13), (19, 15), (27, -9)], f) + 3 * shake * math.sin(f * 2.9), 5 * shake * math.sin(f * 1.7),
              track([(0, 80), (3, 86), (6, 66), (27, 63)], f), 5 * shake * math.sin(f * 0.9), 0)
    for side, word in ((1, 'left'), (-1, 'right')):
        for kind, shut, late in (('Front', 6, 0), ('Mid', 9, 2)):
            key = word + kind
            begin = 3 + late + (1 if side < 0 else 0)
            u = track([(begin, 0), (shut + 1, 1, 'i'), (shut + 3, 0.93), (27, 1.04)], f)
            back = track([(0, 0), (3 + late, 1, 'o'), (shut + 1, 0)], f)
            (a, fa, pa), (b, fb, pb) = WIDE[kind], CLOSE[kind]
            spot = Vector(a).lerp(Vector(b), u) + Vector((0.16 * back + 0.10 * math.sin(math.pi * min(1, max(0, u))), 0.20 * back - 0.34 * math.sin(math.pi * min(1, max(0, u))), 0.05 * back))
            spot += Vector((0.012 * math.sin(f * 2.6 + side), 0, 0.016 * math.sin(f * 2.2 + 2 * side + late))) * shake
            q = aimed_hand(key, mirror(fa, side), mirror(pa, side)).to_quaternion().slerp(aimed_hand(key, mirror(fb, side), mirror(pb, side)).to_quaternion(), min(1, max(0, u)))
            s.hands[key] = (mirror(spot, side), q.to_matrix())
            s.poles[key] = mirror(tuple(p + (q_ - p) * min(1, max(0, u)) for p, q_ in zip((0.7, 0.55, 0.3), (1, 0.1, 0.35 if kind == 'Front' else -0.3))), side)
        key = word + 'Trail'
        s.hands[key] = (track([(0, (0.30 * side, 0.72, 4.69)), (3, (0.30 * side, 0.72, 4.69)), (7, (0.27 * side, 0.40, 4.69))], f), None)
        s.poles[key] = Vector((0.9 * side, 0.6, 0))
    s.apron = look(track([(0, 12), (3, 26), (8, -14), (12, 9), (27, 4)], f) + 4 * shake * math.sin(f * 1.3), 3, 0)
    s.sheets = look(track([(0, 8), (3, 30), (8, -72, 's'), (12, -56), (27, -64)], f) + 4 * shake * math.sin(f * 1.5), -4 * math.cos(f), 0)
    s.ribbons = look(track([(0, 14), (3, 34), (7, -50), (11, 24), (27, 10)], f) + 7 * shake * math.sin(f * 1.9), 8 * shake * math.sin(f * 1.4), 0)
    s.wide = track([(0, 1.35), (3, 1.7), (8, 2.5), (27, 2.0)], f)
    scream = track([(0, 0), (3, -0.25), (6, 1.08, 'i'), (9, 0.95), (27, 1.0)], f) + 0.05 * shake * math.sin(f * 2.8)
    s.mouth = (1 + 0.09 * scream, 1.28 + 0.34 * scream, 1.295 + 0.62 * scream)
    s.drop = 0.004 * scream
    s.flare, s.out = track([(0, 1.35), (3, 0.9), (6, 1.55), (27, 1.45)], f), 0.026 + 0.004 * max(0, scream)
    return s


HEAP = {'leftFront': (0.52, -0.98, 50), 'rightFront': (0.86, -0.30, -65), 'leftMid': (0.78, 0.62, 80), 'rightMid': (0.30, 0.86, 120)}


def banish(f):
    s = frozen(Pose())
    jolt = track([(0, 0), (2, 1, 'o'), (9, 0.35), (13, 0)], f)
    height = track([(0, 4.40), (2, 4.43, 'o'), (6, 4.34), (9, 4.24, 'i'), (23, 0.24, 'i'), (25, 0.30, 'o'), (28, 0.17)], f)
    s.at = Vector((0.05 * jolt * math.sin(f * 2.5), -0.05 + 0.05 * math.sin(f * 0.5), height))
    s.turn = turn_of(track([(0, 3), (2, -4), (9, 6), (16, 17), (23, -7), (27, 0)], f) + 5 * jolt * math.sin(f * 2.2), track([(0, 0), (9, 9), (17, -18), (25, 5), (28, 0)], f) + 12 * jolt * math.sin(f * 2.0), track([(9, 4), (28, 24)], f))
    s.head = look(track([(0, TILT), (2, 24, 'o'), (6, 34), (10, 74), (17, 42), (23, 86), (28, 82)], f), track([(0, ROLL), (2, -26, 'o'), (5, 30), (10, -14), (28, 60)], f), track([(9, 0), (28, 26)], f))
    for i, key in enumerate(STILL):
        limb = LIMBS[key]
        spot0, turn0 = s.hands[key]
        let_go = 4 + (i * 2) % 5  # one glove after another loses its grip
        shoulder = s.at + s.turn @ (limb.s0 - MIDDLE)
        up = Vector((0.62 * limb.side, 0.35 * (limb.s0.y + 0.2), track([(let_go, 0.1), (12, -0.9), (17, 0.75), (22, 1.05), (27, 0)], f)))
        free = shoulder + up + Vector((0.12 * math.sin(f * 0.7 + i), 0.12 * math.cos(f * 0.6 + i * 2), 0))
        spot = Vector(spot0).lerp(free, track([(let_go, 0), (let_go + 6, 1, 'i')], f))
        x, y, yaw = HEAP[key]
        down = Vector((x * limb.side, y, 0.075))
        settle = track([(20, 0), (27, 1)], f)
        spot = spot.lerp(down, settle)
        spot.z = max(spot.z, 0.085)
        limp = flat_hand(key, 0, track([(let_go, 0), (let_go + 5, 70), (18, -60), (27, 0)], f))
        s.hands[key] = (spot, limp.to_quaternion().slerp((Matrix.Rotation(math.pi, 3, Vector((1, 0.2, 0))) @ flat_hand(key, yaw)).to_quaternion(), settle).to_matrix() if settle else limp)
        s.poles[key] = Vector(s.poles[key]).lerp(Vector((0.5 * limb.side, 0.3, 0.6)), track([(12, 0), (20, 1)], f)).lerp(Vector((1.0 * limb.side, -0.9 if i % 3 else 0.9, 0.06)), settle)
        s.spin[key] = track([(let_go, 0), (let_go + 7, 200, 'i'), (24, 560, 'o')], f) * limb.side  # the wringing runs back out of them
    for side, key in ((1, 'leftTrail'), (-1, 'rightTrail')):
        limb = LIMBS[key]
        hip = s.at + s.turn @ (limb.s0 - MIDDLE)
        free = hip + Vector((0.35 * side, 0.95, track([(6, -0.5), (12, -0.15), (16, 0.7), (21, 1.35), (28, 0)], f)))
        spot = Vector(limb.w0).lerp(free, track([(4, 0), (12, 1)], f)).lerp(Vector((0.85 * side, 1.62, 0.07)), track([(20, 0), (28, 1)], f))
        s.hands[key] = (spot, None)
        s.poles[key] = Vector((0.8 * side, 0, -1)).lerp(Vector((0.9 * side, 0, 0.45)), track([(10, 0), (18, 1)], f))
        s.spin[key] = track([(5, 0), (13, 180, 'i'), (24, 420, 'o')], f) * side
    fly = track([(0, 6), (9, 0), (15, 128), (21, 158), (28, 97)], f)
    s.apron = look(fly, 10 * math.sin(f * 0.8), 0)
    s.sheets = look(-track([(0, 4), (9, 0), (15, 122), (21, 152), (25, 128), (29, 97)], f), 12 * math.sin(f * 0.7 + 1), 0)
    s.ribbons = look(track([(0, 8), (9, 0), (15, 130), (21, 160), (28, 92)], f), 0, 0)
    s.wide = track([(9, 1), (28, 2.9)], f)
    s.size = track([(4, (1, 1, 1)), (12, (1.18, 1.0, 0.92)), (24, (1.25, 1.05, 0.85)), (29, (1.45, 1.1, 0.5))], f)
    gasp = track([(0, 0), (2, 1.0, 'o'), (6, 0.9), (13, 0)], f)
    s.mouth = (1, 1 + 0.5 * gasp, 1 + 0.75 * gasp)
    s.flare, s.out = track([(0, 1), (2, 1.6, 'o'), (6, 1.5), (15, 0.6), (24, 0.05)], f), track([(0, 0), (2, 0.028), (8, 0.026), (13, 0)], f)
    s.root = {'s': track([(22, (1, 1, 1)), (25, (1.04, 1.04, 0.62)), (30, (1.12, 1.12, 0.10), 'o'), (33, (1.12, 1.12, 0.05)), (39, (0.012, 0.012, 0.004), 'i')], f)}
    return s


def linen_moves(stage):
    def play(frames, pose):
        REACH.clear()
        poses = [(f / 30, pose(f).nodes()) for f in range(frames + 1)]
        print('REACH', getattr(pose, '__name__', '?'), {k: (len(v), max(v)) for k, v in REACH.items()} or 'never short')
        return poses
    stage.clip('crawl', play(48, lambda f: crawl((f % 48) / 48)))
    stage.clip('listen', play(27, listen))
    stage.clip('drop', play(DROP, drop))
    stage.clip('grab', play(27, grab))
    stage.clip('banish', play(39, banish))


moves.CREATURES['linen'] = (linen_moves, 'float')
finish('linen', previews=())


# ------------------------------------------------------------------ the saved scene: a stretch of corridor to look at her in
def dress():
    for mat in bpy.data.materials:  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        col = nodes.new('ShaderNodeVertexColor')
        col.layer_name = 'Col'
        if mat is glow:
            links.new(col.outputs['Alpha'], shader.inputs['Alpha'])
            shader.inputs['Emission Strength'].default_value = 2.4
        else:
            links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, floor = material('room-wall', '#47332c', 0.9), material('room-floor', '#3a1d1c', 0.95)
    white, wood = material('room-ceiling', '#4d453c', 0.95), material('room-wood', '#3a2114', 0.5)
    room = [box('room floor', floor, (5, 14, 0.1), (0, 0, -0.05)), box('room ceiling', white, (5, 14, 0.1), (0, 0, CEILING + 0.05))]
    for s in (-1, 1):
        room += [box('room wall', wall, (0.1, 14, CEILING), (2.5 * s, 0, CEILING / 2)), box('room panel', wood, (0.06, 14, 1.2), (2.43 * s, 0, 0.6))]
    for y in (-4.4, 1.75, 4.85):
        room.append(box('room beam', wood, (5, 0.22, 0.35), (0, y, CEILING - 0.175)))
    scene = bpy.context.scene

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        scene.collection.objects.link(obj)
    lamp((1.9, -3.4, 2.3), '#ffcf9c', 330, 0.15)
    lamp((-1.9, 1.2, 2.3), '#ffc48a', 190, 0.15)
    lamp((-1.7, -4.4, 1.4), '#ffd9ae', 190, 0.2)
    lamp((0.6, 4.4, 3.4), '#7f96ff', 80, 0.3)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.010, 0.008, 0.009, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.lens = 32
    camera.location = (1.5, -4.6, 1.65)
    camera.rotation_euler = (Vector((0, 0, 4.1)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = 'AgX'
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'linen.blend'), compress=True)


dress()