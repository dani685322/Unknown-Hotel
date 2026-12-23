"""The explorer: how players see each other. A young hotel guest in a big cap and coat, with a satchel and a lantern."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

start(11)
accent = material('accent', '#ffffff', 0.85)          # coat and cap only: the game recolours this one
matte = material('matte', '#ffffff', 0.8)             # skin, hair, wool, trousers: the colour is in the vertices
leather = material('leather', '#ffffff', 0.42)        # boots, satchel, eyes
brass = material('brass', '#d9a441', 0.32, 0.85)
glow = material('glow-lantern', '#ffc766', 0.4, emit='#ffb347')

SKIN, BLUSH, HAIR = '#eab694', '#e08470', '#8f522c'
WOOL, STRIPE = '#e9dcc0', '#2f6f73'
TROUSER, BOOT, SOLE, BAG = '#6a6258', '#8a5230', '#3a2c24', '#9a5f34'


# ---------------------------------------------------------------- helpers
kit_paint = paint


def paint(obj, shade=None):
    """The kit's paint, which also takes a plain number."""
    return kit_paint(obj, (lambda p, n: shade) if isinstance(shade, (int, float)) else shade)


def tint(obj, color, vary=0.06, scale=9):
    c = srgb(color)
    return paint(obj, lambda p, n: tuple(v * (1 + vary * noise.noise(p * scale)) for v in c))


def lerp(a, b, t):
    return a + (b - a) * t


def ease(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def profile(keys, x):
    """Smooth value through [(x, value...), ...] (Catmull-Rom)."""
    i = 0
    while i < len(keys) - 2 and x > keys[i + 1][0]:
        i += 1
    p = [keys[max(0, i - 1)], keys[i], keys[i + 1], keys[min(len(keys) - 1, i + 2)]]
    t = min(1, max(0, (x - p[1][0]) / (p[2][0] - p[1][0])))
    out = []
    for k in range(1, len(keys[0])):
        a, b, c, d = (q[k] for q in p)
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def loft(name, mat, rings, wrap=True, ends=(True, True), closed=False):
    """Skins a list of point rings."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(vs[0])
    for low, high in list(zip(vs, vs[1:])) + ([(vs[-1], vs[0])] if closed else []):
        for i in range(n if wrap else n - 1):
            j = (i + 1) % n
            bm.faces.new((low[i], low[j], high[j], high[i]))
    if wrap and not closed:
        if ends[0]:
            bm.faces.new(list(reversed(vs[0])))
        if ends[1]:
            bm.faces.new(vs[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add(name, bm, mat)


def sweep(name, mat, pts, w, h, up, sides=8, square=1.0, bump=None, closed=False):
    """An oval (or ribbon, square < 1) swept along points. w is across, h is along `up` (a vector or up(i))."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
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
            a = (k + 0.5) / sides * math.tau
            c, s = math.cos(a), math.sin(a)
            f = 1 + (bump(t, a) if bump else 0)
            ring.append(p + side * math.copysign(abs(c) ** square, c) * rw * f + u * math.copysign(abs(s) ** square, s) * rh * f)
        rings.append(ring)
    return loft(name, mat, rings, closed=closed)


def slab(name, mat, surface, nx, nz, thick, lip=0.12, sink=0.006):
    """A pillowy applique lying on a surface: surface(s, t) gives (point, normal) for s, t in 0..1."""
    def steps(n):
        e = lip / n
        return [0, e] + [lerp(e, 1 - e, i / n) for i in range(1, n)] + [1 - e, 1]
    S, T = steps(nx), steps(nz)
    grid = []
    for j, t in enumerate(T):
        row = []
        for i, s in enumerate(S):
            p, n = surface(s, t)
            edge = i in (0, len(S) - 1) or j in (0, len(T) - 1)
            row.append(p + n * (-sink if edge else thick))
        grid.append(row)
    obj = loft(name, mat, grid, wrap=False)
    p, n = surface(0.5, 0.5)                          # an open sheet: make sure it faces outwards
    face = min(obj.data.polygons, key=lambda f: (f.center - p).length)
    if face.normal.dot(n) < 0:
        obj.data.flip_normals()
    return obj


# ---------------------------------------------------------------- coat
COAT = [(0.62, 0.288, 0.240), (0.70, 0.278, 0.226), (0.84, 0.252, 0.200), (0.98, 0.226, 0.180), (1.10, 0.226, 0.178),
        (1.20, 0.234, 0.174), (1.27, 0.226, 0.160), (1.32, 0.186, 0.140), (1.355, 0.140, 0.122), (1.39, 0.108, 0.108), (1.42, 0.095, 0.095)]


def folds(a, z):
    low = 1 - ease(0.66, 1.02, z)
    wave = math.sin(7 * a + 0.6 + 0.5 * math.sin(2 * a)) * 0.65 + math.sin(4 * a + 2.1) * 0.35
    calm = 0.35 + 0.65 * ease(0.5, 1.0, abs(math.remainder(a, math.tau)))   # the front panel stays flat
    pull = 0.004 * math.sin(26 * z + 3 * math.sin(a)) * ease(0.86, 0.96, z) * (1 - ease(1.04, 1.16, z))
    return wave * 0.016 * low * calm + pull * calm


def coat_at(a, z, off=0.0, fold=True):
    """Point on the coat. a = 0 is the front (-Y), growing towards +X."""
    rx, ry = profile(COAT, z)
    s, c = math.sin(a), math.cos(a)
    q = 0.88
    r = (folds(a, z) if fold else 0) + off
    return Vector(((rx + r) * math.copysign(abs(s) ** q, s), -(ry + r) * math.copysign(abs(c) ** q, c), z - 0.010 * s * ease(1.0, 1.25, z)))


def coat_normal(a, z):
    da = coat_at(a + 0.05, z, 0, False) - coat_at(a - 0.05, z, 0, False)
    dz = coat_at(a, z + 0.01, 0, False) - coat_at(a, z - 0.01, 0, False)
    n = da.cross(dz).normalized()
    return n if n.dot(Vector((math.sin(a), -math.cos(a), 0.3))) > 0 else -n


def on_coat(mapping):
    def surface(s, t):
        a, z = mapping(s, t)
        return coat_at(a, z), coat_normal(a, z)
    return surface


SIDES = 36
heights = [0.622, 0.636, 0.68, 0.74, 0.80, 0.86, 0.91, 0.95, 0.99, 1.03, 1.09, 1.16, 1.22, 1.265, 1.30, 1.33, 1.36, 1.39]
turns = [i / SIDES * math.tau for i in range(SIDES)]
rings = [[coat_at(a, 0.76, -0.05) for a in turns], [coat_at(a, 0.64, -0.022) for a in turns], [coat_at(a, 0.622, -0.008) for a in turns]]
rings += [[coat_at(a, z, -0.003 if z == 0.622 else 0) for a in turns] for z in heights[1:]]
coat = loft('coat', accent, rings)


def coat_shade(p, n):
    a = math.atan2(p.x, -p.y)
    v = 0.80 + 16 * folds(a, p.z)
    v *= lerp(0.74, 1.0, ease(0.62, 0.95, p.z))
    return max(0.3, min(1, v))


paint(coat, coat_shade)
trim = []                                             # accent pieces on the coat
panel = slab('panel', accent, on_coat(lambda s, t: (lerp(-0.60, 0.50, s) * lerp(1.0, 0.86, t), lerp(0.628, 1.35, t))), 6, 9, 0.010, 0.10)
trim.append(paint(panel, lambda p, n: 0.92 * lerp(0.80, 1.0, ease(0.62, 0.95, p.z))))


def collar_map(s, t):
    a = lerp(0.20, math.tau - 0.20, s)
    f = abs(math.remainder(a, math.tau))
    low = 1.30 - 0.120 * math.exp(-((f - 0.52) / 0.30) ** 2) + 0.030 * math.exp(-((f - 1.57) / 0.45) ** 2) - 0.02 * ease(2.0, 3.1, f)
    top = 1.385
    return a + (0.16 if s < 0.5 else -0.16) * (1 - t) * math.exp(-(f / 0.5) ** 2) * -1, lerp(low, top, t)


collar = slab('collar', accent, on_coat(collar_map), 24, 2, 0.025, 0.25)
trim.append(paint(collar, lambda p, n: 1.0))
for side in (-1, 1):
    pocket = slab('pocket', accent, on_coat(lambda s, t: (side * 0.98 + lerp(-0.27, 0.27, s) * lerp(0.86, 1, t), lerp(0.70, 0.84, t))), 4, 3, 0.012, 0.3)
    flap = slab('flap', accent, on_coat(lambda s, t: (side * 0.98 + lerp(-0.31, 0.31, s), lerp(0.812 + 0.02 * abs(2 * s - 1) ** 2, 0.872, t))), 4, 2, 0.024, 0.25)
    trim += [paint(pocket, 0.82), paint(flap, 1.0)]

metal = []


def button(p, n, r):
    b = lathe('button', brass, [(r, -0.004), (r, 0.004), (r * 0.78, 0.009), (r * 0.60, 0.005), (0.0001, 0.007)], 8)
    b.data.transform(Matrix.Translation(p) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    return b


for z in (0.985, 0.855, 0.725):
    for a in (-0.36, 0.30):
        metal.append(button(coat_at(a, z, 0.012), coat_normal(a, z), 0.0185))

# Scarf: two loose wraps and a tail with stripes and a fringe.
def stripes(obj, sides, band):
    """Colours whole rings of a sweep: band(ring number) says whether it is a stripe."""
    mesh, wool, stripe = paint(obj).data, srgb(WOOL), srgb(STRIPE)
    for i, entry in enumerate(mesh.color_attributes['Col'].data):
        entry.color = (*(stripe if band(i // sides) else wool), 1)
    return obj


def wrap(name, rx, ry, z, tilt, thick, phase, start):
    turns, band, count = [], (lambda i: i % 5 in (3, 4)), 7
    for k in range(count):                            # wool, wool, wool, wool, stripe, stripe with hard edges
        turns += [k + f for f in (0.0, 0.35, 0.70, 0.705, 0.995)]
    pts = [(rx * math.sin(a), -ry * math.cos(a) - 0.004, z - tilt * math.cos(a) + 0.006 * math.sin(2 * a + phase)) for a in (start + t / count * math.tau for t in turns)]
    ridge = lambda t, a: 0.10 * math.sin(3 * a + 9 * t * math.tau / 3 + phase)
    return stripes(sweep(name, matte, pts, thick * 1.05, thick, lambda i: (0, 0, 1), 7, 0.9, ridge, True), 7, band)


scarf = [wrap('wrap1', 0.118, 0.112, 1.402, 0.006, 0.040, 0, 0.2), wrap('wrap2', 0.148, 0.144, 1.364, 0.026, 0.042, 2, 0.55)]
tail_t = [0, 0.12, 0.25, 0.255, 0.40, 0.405, 0.53, 0.66, 0.665, 0.80, 0.805, 0.90, 1.0]
tail_pts = []
for t in tail_t:
    z = lerp(1.335, 1.035, t)
    a = lerp(-0.50, -0.78, t) + 0.05 * math.sin(4 * t)
    tail_pts.append((coat_at(a, z, 0.034 + 0.022 * (1 - ease(0, 0.4, t)), False), coat_normal(a, z)))
tail = sweep('tail', matte, [p for p, n in tail_pts], lambda t: 0.036 + 0.020 * t, lambda t: 0.021 - 0.008 * t, lambda i: tail_pts[i][1], 8, 0.6)
knot = ball('knot', matte, coat_at(-0.47, 1.318, 0.040, False), (0.047, 0.034, 0.038), 2, (0, 25, -20))
tint(knot, WOOL)
stripes(tail, 8, lambda i: i in (3, 4, 8, 9))
end, out = tail_pts[-1]
across = (tail_pts[-1][0] - tail_pts[-2][0]).cross(out).normalized()
fringe = []
for k in range(5):
    root = end + across * (k - 2) * 0.021
    drop = 0.040 + 0.010 * ((k * 7) % 3)
    fringe.append(tint(sweep('fringe', matte, [root + Vector((0, 0, 0.012)), root + Vector((0, 0, -drop * 0.6)), root + Vector((0.004 * (k - 2), 0, -drop))],
                             lambda t: 0.0095 - 0.003 * t, lambda t: 0.0095 - 0.003 * t, out, 5), WOOL))
scarf += [tail, knot, *fringe]

# Satchel strap: where a slanted plane meets the coat, from the -X shoulder to the +X hip. It never goes below the waist:
# there the skirt swings and widens by itself, and a strap that hangs on the upper coat would be cut to pieces by it.
def strap_z(a):
    lo, hi = 0.80, 1.385
    height = lambda z: (lambda p: p.z + 1.20 * p.x - 1.185)(coat_at(a, z, 0, False))
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if height(mid) < 0 else (lo, mid)
    return (lo + 1.062 + math.sqrt((lo - 1.062) ** 2 + 0.040 ** 2)) / 2      # a soft lower edge: it runs along the hip


loop = [(i / 28 * math.tau) for i in range(28)]
loop = [(coat_at(a, strap_z(a), lerp(0.013, 0.002, ease(1.25, 1.30, strap_z(a)))), coat_normal(a, strap_z(a))) for a in loop]
strap = tint(sweep('strap', leather, [p for p, n in loop], 0.0235, 0.007, lambda i: loop[i][1], 6, 0.55, None, True), BAG, 0.12)

# The bag itself, modelled around its own middle with +Y pointing away from the back.
bag = box('bag', leather, (0.30, 0.095, 0.215), (0, 0, 0), bevel=0.028, segments=2, smooth=True)
for v in bag.data.vertices:                           # belly sags
    v.co.y += 0.022 * max(0, v.co.y / 0.048) * math.cos(v.co.x * 9) * (1 - abs(v.co.z + 0.02) / 0.12)
tint(bag, '#7d4a28', 0.12)
over = curve([(0, -0.044, 0.098), (0, -0.01, 0.119), (0, 0.045, 0.112), (0, 0.073, 0.07), (0, 0.082, 0.0), (0, 0.078, -0.045)], 2)
mid = Vector((0, 0.0, 0.0))
flap = tint(sweep('bagflap', leather, over, lambda t: 0.157 - 0.022 * max(0, t - 0.75) ** 2 * 16, 0.008, lambda i: (0, over[i].y + 0.03, over[i].z), 8, 0.5), BAG, 0.12)
bag_parts, bag_metal = [bag, flap], []
for x in (-0.085, 0.085):
    line = [p + Vector((x, 0, 0)) + Vector((0, p.y + 0.03, p.z)).normalized() * 0.009 for p in over[4:]] + [Vector((x, 0.088, -0.068)), Vector((x, 0.080, -0.088))]
    bag_parts.append(tint(sweep('bagstrap', leather, line, 0.014, 0.006, (0, 1, 0.25), 6, 0.55), '#6a3c20'))
    bag_metal.append(torus('buckle', brass, 0.021, 0.0045, (x, 0.097, -0.030), (90, 45, 0), 4, 5))
roll = tube('map', matte, [(-0.205, 0.0, 0.150), (-0.2, 0.0, 0.150), (0.2, 0.0, 0.150), (0.205, 0.0, 0.150)], lambda t: 0.030 if 0.1 < t < 0.9 else 0.024, 12)
paint(roll, lambda p, n: tuple(c * (0.35 if abs(p.x) > 0.203 else 1.0) for c in srgb('#d8c08c')))
bands = [tint(torus('band', leather, 0.030, 0.006, (x, 0.0, 0.150), (0, 90, 0), 10, 3), '#6a3c20') for x in (-0.085, 0.085)]
bag_parts += [roll, *bands]
for part in bag_parts + bag_metal:
    place(part, (0.015, 0.243, 0.945), (-6, 7, 180 - 180))
body = [coat, *trim, *metal, *scarf, strap, *bag_parts, *bag_metal]

# ---------------------------------------------------------------- head
C = Vector((0, -0.005, 1.595))
skull = fuse([ball('skull', matte, C + Vector((0, 0.012, 0.03)), (0.182, 0.180, 0.170), 4), ball('jaw', matte, C + Vector((0, -0.012, -0.058)), (0.158, 0.150, 0.128), 4),
              ball('nose', matte, C + Vector((0.002, -0.166, -0.040)), (0.023, 0.022, 0.019), 3),
              *[ball('ear', matte, C + Vector((s * 0.178, 0.004, -0.046)), (0.021, 0.029, 0.038), 3, (0, 0, s * -20)) for s in (-1, 1)]], 'skull', 0.011, 5, 9000)
tree = BVHTree.FromPolygons([v.co.copy() for v in skull.data.vertices], [list(p.vertices) for p in skull.data.polygons])


def on_head(az, el, off=0.0):
    """Point on the face for angles in degrees. az 0 is the front, + towards +X."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    p = tree.ray_cast(C + d * 0.6, -d)[0]
    return p + d * off, d


def on_scalp(az, el, off=0.0):
    """Like on_head, but ignoring ears and nose, so the hair flows straight past them."""
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    far = 0
    for centre, r in ((Vector((0, 0.012, 0.03)), (0.182, 0.180, 0.170)), (Vector((0, -0.012, -0.058)), (0.158, 0.150, 0.128))):
        q, o = Vector([d[i] / r[i] for i in range(3)]), Vector([-centre[i] / r[i] for i in range(3)])
        b, c = q.dot(o), o.dot(o) - 1
        far = max(far, (-b + math.sqrt(max(0, b * b - q.dot(q) * c))) / q.dot(q))
    return C + d * (far + off), d


bm = bmesh.new()
bm.from_mesh(skull.data)
gone = [f for f in bm.faces for d in [(f.calc_center_median() - C).normalized()] if d.z > 0.66 or (d.y > 0.25 and d.z > -0.36)]
bmesh.ops.delete(bm, geom=gone, context='FACES')
bm.to_mesh(skull.data)
bm.free()
reduce(skull, 880)
skin, blush = srgb(SKIN), srgb(BLUSH)


def face_color(p, n):
    cheek = max(math.exp(-((p - on_cheek) / 0.040).length_squared) for on_cheek in cheeks) * 0.55
    tip = math.exp(-((p - nose_tip) / 0.028).length_squared) * 0.35
    f = min(1, cheek + tip)
    return tuple(lerp(a, b, f) for a, b in zip(skin, blush))


cheeks, nose_tip = [on_head(s * 36, -17)[0] for s in (-1, 1)], C + Vector((0, -0.205, -0.040))
paint(skull, face_color)
neck = tint(cone('neck', matte, 0.075, 0.070, 0.14, (0, 0.01, 1.425), sides=14), SKIN)
face = [skull, neck]
eyes = []
for s, el, wide in ((-1, 0.0, 1.0), (1, 0.4, 1.04)):
    p, d = on_head(s * 23, el, -0.002)
    turn = d.to_track_quat('Y', 'Z').to_matrix().to_4x4()
    eye = lathe('eye', leather, [(1, 0), (0.93, 0.36), (0.62, 0.79), (0.0001, 1)], 18, rot=(90, 0, 0))
    place(eye, scale=(0.0250 * wide, 0.011, 0.0385 * wide), rot=(0, 0, 0))
    place(eye, rot=(0, 0, 180))
    eye.data.transform(Matrix.Translation(p) @ turn)
    eyes.append(tint(eye, '#17100f', 0))
    for dx, dz, r in ((0.0075, 0.0145, 0.0078),):
        spark = ball('spark', matte, scale=(r, r * 0.5, r * 1.15), detail=1)
        spark.data.transform(Matrix.Translation(p + d * 0.0098 + turn.to_3x3() @ Vector((-dx, 0, dz))) @ turn)
        face.append(spark)
    line = [on_head(s * az, h, 0.004) for az, h in ((13, 18.0 + s), (19, 21.0 + s), (26, 21.0 + s), (33, 17.0 + s))]
    pts = curve([p for p, d in line], 2)
    face.append(tint(sweep('brow', matte, pts, lambda t: 0.0095 * (1 - 0.65 * t) * min(1, 0.55 + 4 * t), 0.006, d, 5), '#5e3018'))
smile = [on_head(az, el, 0.0008)[0] for az, el in ((-15.5, -24.2), (-12, -27.2), (-6, -29.4), (0, -30.0), (6, -28.9), (12, -25.8), (16.5, -21.6))]
smile = curve(smile, 2)
face.append(tint(sweep('smile', matte, smile, lambda t: 0.0050 * (0.45 + 0.75 * math.sin(math.pi * t)), 0.004, (0, -1, 0), 4), '#5a221c', 0))

# Hair: a close shell at the back and chunky locks that escape from the cap.
hair = []


def hair_shell(s, t):
    az = lerp(101, 259, s)
    low = -30 - 16 * math.sin(math.pi * s)
    p, d = on_scalp(az, lerp(low, 45, t))
    return p, d


hair.append(slab('shell', matte, hair_shell, 10, 4, 0.022, 0.4))


def lock(points, width, thick=0.021, steps=2):
    line = [on_scalp(az, el, off) for az, el, off in points]
    pts = curve([p for p, d in line], steps)
    ups = [(p - C).normalized() for p in pts]
    return sweep('lock', matte, pts, lambda t: width * (0.75 + 0.5 * t if t < 0.45 else 0.975 * max(0.08, 1 - ((t - 0.45) / 0.55) ** 1.8)), lambda t: thick * max(0.15, 1 - 0.8 * t ** 2), lambda i: ups[i], 6, 0.85)


for points, width in (
        # a fringe swept across the forehead
        (((34, 36, 0.006), (22, 31, 0.010), (6, 26, 0.012), (-10, 19, 0.008)), 0.036),
        (((20, 38, 0.006), (4, 34, 0.012), (-15, 28, 0.013), (-33, 16, 0.008)), 0.036),
        (((-12, 38, 0.006), (-28, 32, 0.012), (-43, 22, 0.013), (-55, 7, 0.008)), 0.038),
        (((28, 36, 0.006), (38, 30, 0.010), (48, 20, 0.012), (55, 6, 0.008)), 0.036),
        # in front of the ears
        (((64, 30, 0.004), (68, 14, 0.010), (69, -6, 0.012), (63, -25, 0.006)), 0.040),
        (((-64, 30, 0.004), (-68, 14, 0.010), (-69, -8, 0.012), (-62, -29, 0.006)), 0.042),
        # over the ears and round the back, each tip leaving the head a little
        (((98, 28, 0.004), (102, 8, 0.016), (107, -12, 0.024), (110, -36, 0.022)), 0.046),
        (((-98, 28, 0.004), (-102, 8, 0.016), (-108, -14, 0.024), (-111, -40, 0.022)), 0.046),
        (((118, 24, 0.008), (120, 2, 0.022), (122, -18, 0.026), (126, -43, 0.030)), 0.052),
        (((-118, 24, 0.008), (-120, 2, 0.022), (-123, -20, 0.026), (-128, -46, 0.026)), 0.052),
        (((146, 24, 0.008), (147, 0, 0.024), (148, -22, 0.026), (143, -47, 0.036)), 0.054),
        (((-146, 24, 0.008), (-147, 0, 0.024), (-149, -20, 0.026), (-155, -44, 0.034)), 0.054),
        (((174, 24, 0.008), (175, 0, 0.026), (176, -22, 0.028), (170, -49, 0.034)), 0.056)):
    hair.append(lock(points, width))


# The top of the hair, which only shows when the cap is off (or another hat is on, see hats.py): locks that fall from a
# whorl at the back of the crown and run out just above the roots of the locks below. It stays inside the cap.
CLUMPS, PLY, WHORL = 13, 3, (math.radians(196), math.radians(66))


def mop():
    axis = Vector((math.sin(WHORL[0]) * math.cos(WHORL[1]), -math.cos(WHORL[0]) * math.cos(WHORL[1]), math.sin(WHORL[1])))
    u = axis.cross(Vector((0, 0, 1))).normalized()
    v = axis.cross(u)
    level = lambda d: d.z - (0.47 - 0.0725 * (1 + d.y) - 0.03 * abs(d.x))   # 0 at the lower edge: el 28 in front, 19 at the back

    def way(phi, theta):
        return axis * math.cos(theta) + (u * math.cos(phi) + v * math.sin(phi)) * math.sin(theta)
    rings, tones = [], []
    steps = (0.10, 0.30, 0.52, 0.72, 0.88, 1.0)
    for t in steps:
        ring = []
        for k in range(CLUMPS * PLY):
            clump, part = divmod(k, PLY)
            phi = (k + 0.35 * math.sin(clump * 2.4)) / (CLUMPS * PLY) * math.tau
            lo, hi = 0.0, 2.6
            for _ in range(18):                       # where this lock reaches the edge
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if level(way(phi + 0.42 * mid, mid)) > 0 else (lo, mid)
            ridge = (0.0, 1.0, 0.72)[part]
            theta = lo * t * (1 - 0.09 * (1 - ridge) * ease(0.75, 1, t) - 0.03 * ((clump * 5) % 3) * ease(0.75, 1, t))
            d = way(phi + 0.42 * theta, theta)
            edge = lerp(0.010, 0.027, ease(-0.45, 0.05, d.y))        # under the fringe in front, over the roots of the locks at the back
            high = lerp(lerp(0.022, 0.034, ease(0, 0.45, t)), edge, ease(0.55, 1.0, t))
            high += (0.0125 * ridge - 0.004) * ease(0.05, 0.45, t) * (1 - 0.6 * ease(0.8, 1, t)) + 0.004 * math.sin(clump * 1.9) * ease(0.1, 0.5, t) * (1 - ease(0.8, 1, t))
            az, el = math.degrees(math.atan2(d.x, -d.y)), math.degrees(math.asin(max(-1, min(1, d.z))))
            ring.append(on_scalp(az, el, high)[0])
            tones.append((0.92, 1.1, 1.0, 1.18, 0.96)[clump % 5] * (0.70 + 0.34 * ridge) * (1 - 0.18 * ease(0.8, 1, t)))
        rings.append(ring)
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    top = bm.verts.new(on_scalp(math.degrees(WHORL[0]), math.degrees(WHORL[1]), 0.021)[0])
    n = len(vs[0])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top, vs[0][i], vs[0][j]))
        for a, b in zip(vs, vs[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = add('mop', bm, matte)
    it = iter(tones + [0.8])
    return paint(obj, lambda p, n: next(it))


mop = mop()
tone = srgb(HAIR)
paint(mop, lambda p, n: tuple(c * (1 + 0.25 * noise.noise(Vector((p.x * 30, p.y * 30, p.z * 5)))) for c in tone))
for i, piece in enumerate(hair):
    k = (0.72, 1.0, 1.18, 0.9, 1.08)[i % 5 if i else 0]
    paint(piece, lambda p, n: tuple(c * k * (1 + 0.25 * noise.noise(Vector((p.x * 30, p.y * 30, p.z * 5)))) for c in tone))

# Cap: eight puffy panels, a band, a covered button and a curved peak. Built around its own band, then tipped.
PANELS, PER = 8, 5
CROWN = [(0.150, 0.000), (0.192, -0.004), (0.198, 0.010), (0.200, 0.030), (0.228, 0.034), (0.252, 0.050), (0.265, 0.074), (0.264, 0.100), (0.247, 0.126), (0.212, 0.147), (0.158, 0.163), (0.090, 0.173), (0.022, 0.176)]
rings, shades = [], []
for r, z in CROWN:
    puff = ease(0.03, 0.09, z)
    ring = []
    for i in range(PANELS * PER):
        a = (i / PER) / PANELS * math.tau + 0.2
        f = abs(math.sin((i / PER) * math.pi))        # 0 on a seam, 1 in the middle of a panel
        rr = r * (1 + puff * (0.055 * f ** 0.6 - 0.02))
        rr *= 1 + puff * 0.05 * math.sin(a * 2 + 1.0)
        ring.append(Vector((rr * math.sin(a) + 0.020 * puff, -rr * 1.03 * math.cos(a) + 0.014 * puff, z + 0.010 * puff * math.sin(a * 3) * (r > 0.1) - 0.018 * puff * math.sin(a) * r / 0.25)))
    rings.append(ring)
crown = loft('crown', accent, rings)


def crown_shade(p, n):
    if p.z < 0.034:
        return 0.62
    a = math.atan2(p.x - 0.02, -(p.y - 0.014)) - 0.2
    f = abs(math.sin(a * PANELS / 2))
    return lerp(0.42, 1.0, min(1, f * 1.7))


paint(crown, crown_shade)
top = lathe('top', accent, [(0.026, -0.006), (0.024, 0.006), (0.013, 0.012), (0.0001, 0.013)], 9, (0.020, 0.014, 0.176))
rings = []
for i in range(15):
    s = i / 14 * 2 - 1
    a = math.radians(66 * s)
    inner = Vector((0.186 * math.sin(a), -0.192 * math.cos(a), 0.012))
    out = Vector((math.sin(a) * 0.75, -math.cos(a) - 0.25, 0)).normalized()
    reach = 0.128 * max(0, 1 - s * s) ** 0.55 + 0.012
    droop = lambda u: Vector((0, 0, -0.052 * u ** 1.4 - 0.034 * s * s))
    line = [inner + out * reach * u + droop(u) for u in (0, 0.35, 0.7, 0.93, 1.0)]
    thick = Vector((0, 0, 0.007))
    rings.append([p + thick * k for p, k in zip(line, (1, 1, 1, 0.9, 0))] + [p - thick * k for p, k in zip(reversed(line[:-1]), (0.9, 1, 1, 1))])
peak = loft('peak', accent, rings)
paint(peak, lambda p, n: 0.92 if n.z > 0 else 0.5)
paint(top, 0.85)
cap = [crown, top, peak]
BAND = ((0.0, 0.004, 1.672), (-5, 3, 0))              # where a hat's band sits on the head; hats.py uses the same place
for part in cap:
    place(part, *BAND)
head = [*face, *eyes, *hair, *cap]
BIG, NECK = 1.12, Vector((0, 0, 1.395))
for part in [*head, mop]:
    place(part, NECK * (1 - BIG), scale=BIG)

# ---------------------------------------------------------------- arms
SHOULDER, HAND = Vector((0.232, 0.0, 1.245)), {}


def arm_parts(s, reach):
    """s = -1 or 1. `reach` is how far the hand is held away from the side."""
    shoulder = Vector((s * SHOULDER.x, 0, SHOULDER.z))
    path = [shoulder + Vector((s * -0.058, 0, 0.022)), shoulder + Vector((s * 0.002, 0, 0.002)), shoulder + Vector((s * (0.045 + reach * 0.3), 0.012, -0.10)),
            shoulder + Vector((s * (0.070 + reach * 0.65), 0.018, -0.215)), shoulder + Vector((s * (0.088 + reach * 0.9), 0.002, -0.32)), shoulder + Vector((s * (0.098 + reach), -0.018, -0.415))]
    pts = curve(path, 3)
    width = [(0, 0.045), (0.09, 0.069), (0.2, 0.079), (0.42, 0.076), (0.6, 0.071), (0.8, 0.071), (1, 0.074)]
    crease = lambda t, a: 0.055 * math.sin(34 * t + 1.5 * math.sin(a + s)) * ease(0.38, 0.5, t) * (1 - ease(0.72, 0.85, t))
    size = lambda t: profile(width, t)[0]
    sleeve = sweep('sleeve', accent, pts, size, lambda t: size(t) * 1.04, (0, 1, 0), 12, 1, crease)
    paint(sleeve, lambda p, n: 0.92)
    a, b = pts[-3], pts[-1]
    along = (b - a).normalized()
    ring = [a - along * 0.012, a - along * 0.006, b + along * 0.004, b + along * 0.012, b + along * 0.006, b - along * 0.02]
    sizes = [0.070, 0.084, 0.088, 0.080, 0.064, 0.055]
    cuff = sweep('cuff', accent, ring, lambda t: sizes[round(t * 5)], lambda t: sizes[round(t * 5)] * 1.02, (0, 1, 0), 12)
    paint(cuff, 0.8)
    return [sleeve, cuff], b, along


left, wrist, along = arm_parts(-1, 0.0)
# A relaxed hand: palm, three chunky fingers and a thumb, fused into one skin.
bits = [ball('palm', matte, wrist + along * 0.052, (0.032, 0.046, 0.052), 3), tube('wrist', matte, [wrist - along * 0.04, wrist + along * 0.05], 0.034, 12)]
for k, (y, long) in enumerate(((-0.031, 0.060), (0.0, 0.068), (0.030, 0.058))):
    root = wrist + along * 0.082 + Vector((0, y, 0))
    bits.append(tube('finger', matte, curve([root, root + along * long * 0.55 + Vector((0.004, y * 0.12, 0)), root + along * long + Vector((0.020, y * 0.12, 0))], 5), lambda t: 0.0185 * math.sqrt(max(0.05, 1 - max(0, t - 0.75) ** 2 * 12)), 10))
root = wrist + along * 0.035 + Vector((0.012, -0.034, 0))
bits.append(tube('thumb', matte, curve([root, root + Vector((0.010, -0.026, -0.024)), root + Vector((0.016, -0.030, -0.056))], 5), lambda t: 0.018 * math.sqrt(max(0.05, 1 - max(0, t - 0.75) ** 2 * 12)), 10))
left.append(tint(fuse(bits, 'hand', 0.0075, 3, 420), SKIN))

right, wrist, along = arm_parts(1, 0.045)
# The other hand is a fist around the lantern's grip, which runs front to back.
grip = wrist + Vector((0.004, -0.008, -0.078))
bits = [ball('palm', matte, wrist + Vector((0.014, -0.006, -0.040)), (0.036, 0.050, 0.044), 3), tube('wrist', matte, [wrist - along * 0.04, wrist + along * 0.03], 0.034, 12)]
for y in (-0.040, -0.0135, 0.0135, 0.039):
    o = grip + Vector((0, y, 0))
    bits.append(tube('finger', matte, curve([o + Vector((0.030, 0, 0.030)), o + Vector((0.034, 0, -0.006)), o + Vector((0.012, 0, -0.030)), o + Vector((-0.018, 0, -0.024)), o + Vector((-0.026, 0, 0.000))], 4), 0.0155, 8))
bits.append(tube('thumb', matte, curve([grip + Vector((0.006, -0.044, 0.036)), grip + Vector((-0.022, -0.046, 0.022)), grip + Vector((-0.036, -0.030, -0.004)), grip + Vector((-0.034, -0.006, -0.014))], 4), 0.0165, 8))
right.append(tint(fuse(bits, 'fist', 0.0075, 2, 490), SKIN))

# ---------------------------------------------------------------- lantern (hangs from the grip)
L = grip
lamp = []
lamp.append(lathe('tank', brass, [(0.0001, -0.352), (0.066, -0.352), (0.074, -0.346), (0.074, -0.336), (0.068, -0.330), (0.070, -0.300), (0.060, -0.288), (0.036, -0.280), (0.034, -0.268), (0.044, -0.262), (0.044, -0.254), (0.0001, -0.254)], 13))
lamp.append(lathe('hood', brass, [(0.0001, -0.150), (0.050, -0.150), (0.054, -0.144), (0.040, -0.132), (0.034, -0.116), (0.044, -0.110), (0.042, -0.100), (0.020, -0.088), (0.0001, -0.085)], 13))
globe = lathe('globe', glow, [(0.030, -0.256), (0.044, -0.246), (0.056, -0.226), (0.058, -0.206), (0.050, -0.180), (0.038, -0.160), (0.034, -0.148)], 14)
paint(globe, lambda p, n: (1, lerp(0.45, 1, ease(-0.262, -0.215, p.z)) * lerp(1, 0.6, ease(-0.19, -0.148, p.z)), lerp(0.15, 1, ease(-0.262, -0.205, p.z)) * lerp(1, 0.3, ease(-0.19, -0.148, p.z))))
for s in (-1, 1):                                     # the hollow side frame
    lamp.append(tube('frame', brass, curve([(s * 0.060, 0, -0.318), (s * 0.086, 0, -0.296), (s * 0.088, 0, -0.210), (s * 0.080, 0, -0.140), (s * 0.034, 0, -0.112)], 3), 0.0074, 5))
for a in (45, 135, 225, 315):                         # guard wires over the glass
    c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
    lamp.append(tube('wire', brass, [(c * r, d * r, z) for r, z in ((0.046, -0.258), (0.062, -0.226), (0.062, -0.200), (0.050, -0.166), (0.044, -0.146))], 0.0030, 3))
lamp.append(torus('guard', brass, 0.0635, 0.0030, (0, 0, -0.212), sides=14, tube_sides=3))
lamp.append(tube('bail', brass, curve([(0, -0.050, -0.128), (0, -0.074, -0.085), (0, -0.070, -0.025), (0, -0.050, 0.0), (0, 0.050, 0.0), (0, 0.070, -0.025), (0, 0.074, -0.085), (0, 0.050, -0.128)], 2), 0.0044, 5))
for s in (-1, 1):
    lamp.append(ball('lug', brass, (0, s * 0.048, -0.128), (0.010, 0.012, 0.010), 1))
lantern = lamp + [globe]
for part in lantern:
    place(part, L)

# ---------------------------------------------------------------- legs
HIP = Vector((0.108, 0.0, 0.745))


def leg_parts(s):
    hip = Vector((s * HIP.x, 0, HIP.z))
    pts = curve([hip + Vector((s * -0.004, 0.0, 0.030)), hip + Vector((0, 0, -0.02)), hip + Vector((s * 0.008, -0.010, -0.20)), hip + Vector((s * 0.012, -0.002, -0.36)), hip + Vector((s * 0.014, 0.004, -0.495))], 3)
    width = [(0, 0.040), (0.06, 0.066), (0.14, 0.084), (0.32, 0.094),   # short above the hip: a raised thigh must not come out at the back
             (0.55, 0.082), (0.8, 0.083), (0.93, 0.088), (1, 0.080)]
    crease = lambda t, a: 0.05 * math.sin(38 * t + 1.8 * math.sin(a + s * 0.7)) * ease(0.62, 0.8, t) * (1 - ease(0.94, 1.0, t)) + 0.03 * math.sin(30 * t + a) * math.exp(-((t - 0.5) / 0.08) ** 2)
    size = lambda t: profile(width, t)[0]
    leg = tint(sweep('trouser', matte, pts, size, lambda t: size(t) * 1.05, (0, 1, 0), 12, 1, crease), TROUSER, 0.15)
    b = pts[-1]
    ring = [b + Vector((0, 0, z)) for z in (0.045, 0.038, -0.010, -0.020, -0.014, 0.012)]
    sizes = [0.082, 0.095, 0.097, 0.090, 0.076, 0.066]
    hem = tint(sweep('hem', matte, ring, lambda t: sizes[round(t * 5)], lambda t: sizes[round(t * 5)] * 1.05, (0, 1, 0), 12), '#857a6c', 0.1)

    # Boot, standing at the origin and pointing to -Y, then turned out a little. Rings: z, half width, front, back.
    def outline(z, w, front, back, n=16):
        out = []
        for i in range(n):
            a = i / n * math.tau
            x, y = math.sin(a), -math.cos(a)
            y0 = (back - front) / 2
            taper = 1 + 0.12 * -y - 0.10 * (1 - y * y)   # broad toes, narrow waist
            out.append(Vector((w * math.copysign(abs(x) ** 0.85, x) * taper, y0 + y * (front + back) / 2, z)))
        return out
    upper = loft('boot', leather, [outline(*r) for r in ((0.030, 0.078, 0.178, 0.092), (0.050, 0.085, 0.188, 0.096), (0.078, 0.084, 0.184, 0.094), (0.103, 0.077, 0.162, 0.090), (0.122, 0.068, 0.122, 0.087),
                                                          (0.142, 0.064, 0.092, 0.084), (0.185, 0.064, 0.077, 0.083), (0.250, 0.068, 0.076, 0.086))])
    boot, dark = srgb(BOOT), srgb('#6b3b20')
    paint(upper, lambda p, n: tuple(c * (1 + 0.15 * noise.noise(p * 14)) for c in (dark if p.y < -0.125 or (p.y > 0.055 and p.z < 0.13) else boot)))
    sole = loft('sole', leather, [outline(*r) for r in ((0.0, 0.080, 0.182, 0.094), (0.004, 0.088, 0.194, 0.100), (0.030, 0.089, 0.196, 0.101), (0.037, 0.084, 0.190, 0.097))])
    tint(sole, SOLE)
    laces = []
    for z, y, w in ((0.120, -0.133, 0.037), (0.143, -0.101, 0.034), (0.170, -0.087, 0.033)):
        laces.append(tint(sweep('lace', matte, [(-w, y + 0.022, z - 0.006), (-w * 0.5, y + 0.002, z), (w * 0.5, y + 0.002, z), (w, y + 0.022, z - 0.006)], 0.0066, 0.0060, (0, -1, 0.6), 4), WOOL))
    for part in (upper, sole, *laces):
        place(part, (b.x, 0.012, 0), (0, 0, s * 9))
    return [leg, hem, upper, sole, *laces]


legs = {-1: leg_parts(-1), 1: leg_parts(1)}

# ---------------------------------------------------------------- finish
everything = [*body, *head, *left, *right, *lantern, *legs[-1], *legs[1]]
tall = 1.85 / max(v.co.z for o in cap for v in o.data.vertices)
for part in [*everything, mop]:
    place(part, scale=tall)
grip, NECK, SHOULDER, HIP = grip * tall, NECK * tall, SHOULDER * tall, HIP * tall
counts = {}
for o in everything:
    counts[o.name.split('.')[0]] = counts.get(o.name.split('.')[0], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print('MODEL counts', counts)
AO = dict(rays=28, reach=0.32, floor=0.22, power=1.15)
under = [*face, *eyes, *hair]                         # what the cap darkens
colours = lambda o: [tuple(e.color) for e in o.data.color_attributes['Col'].data]
plain = {o: colours(paint(o)) for o in under}
bake_ao(everything, **AO)
shaded = {o: colours(o) for o in under}
for o in under:
    for e, c in zip(o.data.color_attributes['Col'].data, plain[o]):
        e.color = c
others = [o for o in everything if o not in head]
own = [o.data.materials[0] for o in others]
for o in others:                                      # bake_ao only lets glowing things cast shade; they keep their colours
    o.data.materials[0] = glow
bake_ao([*under, mop, *others], **AO)
for o, mat in zip(others, own):
    o.data.materials[0] = mat
# Below the band the head keeps the shade of its cap (every hat has a brim of sorts); above it, the open sky.
seat = Matrix.Scale(tall, 4) @ Matrix.Translation(NECK / tall * (1 - BIG)) @ Matrix.Scale(BIG, 4) @ Matrix.Translation(BAND[0]) @ Matrix.Rotation(math.radians(BAND[1][1]), 4, 'Y') @ Matrix.Rotation(math.radians(BAND[1][0]), 4, 'X')
unseat = seat.inverted()
for o in under:
    for v, e, c in zip(o.data.vertices, o.data.color_attributes['Col'].data, shaded[o]):
        w = ease(0.005, -0.055, (unseat @ v.co).z)
        e.color = [lerp(a, b, w) for a, b in zip(e.color, c)]
head = [*under, mop]


# ---------------------------------------------------------------- joints
# Knees, ankles, elbows and the waist seam of the coat: a finished (and shaded) tube is cut at one of its rings and both
# ends get a dome around the middle of that ring, so that they turn in each other like a ball in its socket.
def joint(obj, sides, ring, deep, names, domes=(32, 62), tip=True, mat=None, lip=None):
    """Cuts a loft of `sides` corners per ring. Returns (first part, second part, hinge). `deep`: half height of the dome.
    `lip`: rows of their own for the first part instead of its dome, [(width as a share of the ring's, metres along, shade)];
    the first of them takes the place of the ring, and the edge after it stays sharp."""
    mesh = obj.data
    spots = [v.co.copy() for v in mesh.vertices]
    tones = [tuple(e.color) for e in mesh.color_attributes['Col'].data]
    rows = [(spots[i:i + sides], tones[i:i + sides]) for i in range(0, len(spots), sides)]
    middle = lambda row: sum(row, Vector()) / len(row)
    hinge = middle(rows[ring][0])
    step = (middle(rows[ring + 1][0]) - middle(rows[ring - 1][0])).normalized()
    out = []
    for name, part, way in ((names[0], rows[:ring + 1], step), (names[1], rows[ring:][::-1], -step)):
        last, tone = part[-1]
        sharp = None
        if lip and not out:
            own = [([hinge + (p - hinge) * wide + way * up for p in last], [(c[0] * k, c[1] * k, c[2] * k, c[3]) for c in tone]) for wide, up, k in lip]
            sharp = len(part) - 1
            part = part[:-1] + own
        else:
            part = part + [([hinge + (p - hinge) * math.cos(math.radians(a)) + way * deep * math.sin(math.radians(a)) for p in last], tone) for a in domes]
        bm = bmesh.new()
        vs = [[bm.verts.new(p) for p in row] for row, _ in part]
        colors = [c for _, row in part for c in row]
        for low, high in zip(vs, vs[1:]):
            for i in range(sides):
                bm.faces.new((low[i], low[(i + 1) % sides], high[(i + 1) % sides], high[i]))
        bm.faces.new(list(reversed(vs[0])))
        if tip:
            top = bm.verts.new(hinge + way * deep)
            colors.append(tuple(sum(c[k] for c in tone) / len(tone) for k in range(4)))
            for i in range(sides):
                bm.faces.new((vs[-1][i], vs[-1][(i + 1) % sides], top))
        else:
            bm.faces.new(vs[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        piece = paint(add(name, bm, mat or obj.data.materials[0]))
        for entry, c in zip(piece.data.color_attributes['Col'].data, colors):
            entry.color = c
        if sharp is not None:                           # the seam's edge keeps its corner instead of being rounded off
            first = range(sharp * sides, (sharp + 1) * sides)
            for edge in piece.data.edges:
                if all(v in first for v in edge.vertices):
                    edge.use_edge_sharp = True
        out.append(piece)
    bpy.data.objects.remove(obj)
    return out[0], out[1], hinge


def ring_at(obj, sides, z):
    """The number of the ring whose middle is nearest to a height."""
    count = len(obj.data.vertices) // sides
    height = lambda i: sum(v.co.z for v in obj.data.vertices[i * sides:(i + 1) * sides]) / sides
    return min(range(1, count - 1), key=lambda i: abs(height(i) - z))


def in_matte(obj):
    obj.data.materials[0] = matte
    return obj


def in_leather(obj):
    obj.data.materials[0] = leather
    return obj


JOINTS, limbs = {}, {}
for s, side in ((-1, 'left'), (1, 'right')):
    trouser, hem, boot, sole, lace_low, lace_mid, lace_high = legs[s]
    thigh, shin, knee = joint(trouser, 12, ring_at(trouser, 12, 0.43 * tall), 0.085 * tall, ('thigh', 'shin'))
    low, shaft, ankle = joint(boot, 16, 5, 0.086 * tall, ('boot', 'shaft'), domes=(35, 65))
    in_matte(shaft)                                   # the few centimetres under the trouser leg: no material of their own
    limbs[side] = [thigh], [shin, hem, shaft, lace_high], [low, sole, in_leather(lace_low), in_leather(lace_mid)]
    sleeve, cuff, hand = left if s < 0 else right
    upper, fore, elbow = joint(sleeve, 12, ring_at(sleeve, 12, 1.035 * tall), 0.074 * tall, ('sleeve', 'forearm'))
    limbs[side] += [upper], [fore, cuff, hand]
    JOINTS[side] = knee, ankle, elbow
# The skirt of the coat swings by itself, with its pockets and the four lower buttons. The front panel is an open sheet.
# The upper coat fits into it like a ball. The skirt's own top is a flat ledge and then stays well inside: when it widens or
# leans, the seam is one clean edge instead of two round skins crossing in teeth.
WAIST_LIP = [(1.014, 0.0, 1.0), (0.862, 0.006 * tall, 0.80), (0.79, 0.060 * tall, 0.90), (0.62, 0.118 * tall, 1.0)]
skirt, bodice, waist = joint(coat, SIDES, 3 + heights[1:].index(0.99), 0.180 * tall, ('skirt', 'coat'), domes=(22, 46), tip=False, lip=WAIST_LIP)
waist = Vector((0, 0, waist.z))
WIDE = 6 + 3                                          # corners per row of the panel (see slab)
sheet_, shades_ = [v.co.copy() for v in panel.data.vertices], [tuple(e.color) for e in panel.data.color_attributes['Col'].data]
rows = [(sheet_[i:i + WIDE], shades_[i:i + WIDE]) for i in range(0, len(sheet_), WIDE)]
cut = min(range(len(rows)), key=lambda i: abs(rows[i][0][4].z - waist.z))


def tucked(row, down):
    """One more row, bent into the coat, so that no gap shows at the seam. The lower one goes further in: the skirt it
    belongs to can be a seventh deeper than the upper coat, and it must not come out of that again."""
    wide, deep = (0.93, 0.90) if down else (0.84, 0.76)
    return [Vector((p.x * wide, p.y * deep, p.z + (-0.035 if down else 0.030))) for p in row[0]], row[1]


sheets = []
for name, part in (('panel', [tucked(rows[cut], True)] + rows[cut:]), ('panel_low', rows[:cut + 1] + [tucked(rows[cut], False)])):
    piece = paint(loft(name, accent, [row for row, _ in part], wrap=False))
    outwards = sum(f.normal.y * f.area for f in piece.data.polygons)      # an open sheet: make sure all of it faces the front
    if outwards > 0:
        piece.data.flip_normals()
    print('MODEL sheet', name, round(outwards, 4), round(sum(f.normal.y * f.area for f in piece.data.polygons), 4))
    for entry, c in zip(piece.data.color_attributes['Col'].data, [c for _, row in part for c in row]):
        entry.color = c
    sheets.append(piece)
bpy.data.objects.remove(panel)
low_metal = [b for b in metal if sum(v.co.z for v in b.data.vertices) / len(b.data.vertices) < 0.90 * tall]
body = [bodice, sheets[0], collar, *[b for b in metal if b not in low_metal], *scarf, strap, *bag_parts, *bag_metal]
skirt_parts = [skirt, sheets[1], *trim[2:], *low_metal]

body_node = pivot('body', (0, 0, 0), body)
pivot('skirt', waist, skirt_parts, body_node)
head_node = pivot('head', NECK, head)
pivot('cap', NECK, cap, head_node)                        # its own part, so that the game can put another hat there (hats.glb)
for side, s in (('left', -1), ('right', 1)):
    knee, ankle, elbow = JOINTS[side]
    thigh, shin, foot, upper, fore = limbs[side]
    arm = pivot(f'{side}Arm', (s * SHOULDER.x, 0, SHOULDER.z), upper)
    pivot(f'{side}Forearm', elbow, fore, arm)
    if s > 0:
        pivot('lantern', grip, lantern, arm)
    leg = pivot(f'{side}Leg', (s * HIP.x, 0, HIP.z), thigh)
    pivot(f'{side}Foot', ankle, foot, pivot(f'{side}Shin', knee, shin, leg))
print('MODEL hinges', [tuple(round(v, 3) for v in h) for h in (NECK, SHOULDER, grip, HIP, waist, *JOINTS['left'], *JOINTS['right'])])
for o in bpy.data.objects:
    if o.type == 'MESH':
        print('MODEL part', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [m.name for m in o.data.materials])
finish('explorer', (('front', 0, 4), ('three-quarter', 38, 8), ('side', 90, 4), ('back', 205, 8)) if '--back' in sys.argv else (('front', 0, 4), ('three-quarter', 38, 8), ('side', 90, 4)), 900)
