"""The Latchling, the whisperer in dark rooms: an uprooted bulb of wet black roots hanging from its own hooked stalk, with
a cracked porcelain doll face in it whose far too wide grin is made of stolen hotel keys. The key rings pierce the lips,
the bits are the teeth. An original character of this hotel. Centred on the origin."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

start(11)
R = random.Random(11)

# One shiny white material carries porcelain, roots and the tag (vertex colours tell them apart): fewer draw calls.
glaze = material('glaze', '#ffffff', 0.27)
metal = material('keys', '#ffffff', 0.34, 0.45)
void = material('void', '#050405', 1.0)
glow = material('glow-eyes', '#ffdc6e', 0.4, emit='#ffbe32')

BONE, ROOT, BLACK = srgb('#fbf8f2'), srgb('#1f242d'), srgb('#0a0809')
BRASS, IRON, RUST = srgb('#f0c060'), srgb('#b4b2b0'), srgb('#8a4a26')


def tint(color, k=1.0):
    return tuple(c * k for c in color)


def blend(a, b, t):
    t = min(1, max(0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def bump(d, width):
    return math.exp(-(d / width) ** 2)


# ------------------------------------------------------------------ the face, built upright, tilted afterwards
TILT = Matrix.Translation((0.012, -0.05, -0.005)) @ Matrix.Rotation(math.radians(12), 4, 'Y') @ Matrix.Rotation(math.radians(4), 4, 'X')
BIG, SMALL = Vector((-0.082, 0, 0.088)), Vector((0.088, 0, 0.108))  # eye centres
BIG_R, SMALL_R = 0.066, 0.036
CORNER = 0.168
HINGE = Vector((0, 0.055, 0.035))


def lip_top(x):
    t = min(1.15, abs(x) / CORNER)
    return -0.058 + (0.115 if x < 0 else 0.085) * t ** 2.1


def lip_low(x):
    t = min(1.15, abs(x) / CORNER)
    return -0.212 + (0.268 if x < 0 else 0.238) * t ** 2.5


def skull(p):
    """Doll proportions: big brow, round cheeks, tiny nose and a jaw dropped far too low."""
    x, y, z = p
    rx = 0.205 + 0.012 * bump(z - 0.1, 0.12)
    if z < -0.02:
        rx *= 1 - 0.30 * min(1, (-0.02 - z)) ** 1.4  # narrows toward the chin
    v = Vector((x * rx, y * 0.165, z * (0.245 if z > 0 else 0.305)))
    if z < 0:
        v.x *= 1 - 0.22 * (-z) ** 2
    if v.y < 0:
        push = 0.0
        push += 0.030 * bump(math.hypot(v.x - 0.004, (v.z - 0.012) * 0.8), 0.024)            # button nose
        push += 0.010 * bump(v.x, 0.016) * bump(v.z - 0.05, 0.035)                           # bridge
        for s, k in ((-1, 1.0), (1, 0.85)):
            push += 0.020 * k * bump(math.hypot(v.x - s * 0.135, v.z - 0.012), 0.052)         # cheeks lifted by the grin
        push += 0.014 * bump(v.z - 0.165, 0.05) * bump(v.x, 0.14)                            # forehead
        push -= 0.026 * bump(math.hypot(v.x - BIG.x, v.z - BIG.z), 0.075)                    # sunken sockets
        push -= 0.018 * bump(math.hypot(v.x - SMALL.x, v.z - SMALL.z), 0.05)
        push += 0.020 * bump(math.hypot(v.x, v.z + 0.268), 0.045)                            # chin
        if abs(v.x) < CORNER:
            fade = 1 - (abs(v.x) / CORNER) ** 3  # lips, melting into the cheeks
            push += fade * (0.010 * bump(v.z - lip_top(v.x) - 0.008, 0.014) + 0.010 * bump(v.z - lip_low(v.x) + 0.010, 0.016))
        v.y -= push
    return v


def face_ball():
    obj = ball('face', glaze, detail=6)
    for v in obj.data.vertices:
        v.co = skull(v.co)
    obj.data.update()
    return obj


def prism(outline, y0, y1, mat=void):
    """Solid cutter or plate: an outline in X/Z pushed from y0 to y1."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in outline]
    back = [bm.verts.new((x, y1, z)) for x, z in outline]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(front)):
        j = (i + 1) % len(front)
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add('cut', bm, mat, False)


def split_materials(obj, angle=40):
    """Crisp borders between porcelain and black, and on broken edges."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0].material_index != e.link_faces[1].material_index or e.calc_face_angle(0) > math.radians(angle))]
    bmesh.ops.split_edges(bm, edges=edges)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


xs = [CORNER * (i / 14 - 1) for i in range(29)]
mask = face_ball()
under = [(-0.30, lip_top(-CORNER))] + [(x, lip_top(x)) for x in xs] + [(0.30, lip_top(CORNER)), (0.30, -0.5), (-0.30, -0.5)]
socket_big = ball('s', void, (BIG.x, -0.15, BIG.z), (BIG_R, 0.10, BIG_R * 1.06), 3)
socket_small = ball('s', void, (SMALL.x, -0.13, SMALL.z), (SMALL_R * 1.12, 0.09, SMALL_R), 3)
# a shard has fallen out of the brow, and a root is growing out of the hole
shard = [(0.030, 0.196), (0.062, 0.168), (0.078, 0.176), (0.118, 0.150), (0.150, 0.186), (0.128, 0.232), (0.075, 0.262), (0.045, 0.232)]
carve(mask, [prism(under, -0.4, 0.06), socket_big, socket_small, prism(shard, -0.4, -0.045)])
reduce(mask, 2050)
split_materials(mask)

jaw = face_ball()
over = [(-0.30, lip_low(-CORNER) - 0.004)] + [(x, lip_low(x)) for x in xs] + [(0.30, lip_low(CORNER) - 0.004), (0.30, 0.5), (-0.30, 0.5)]
# hollow behind the lip, so the jaw is a porcelain shell and not a solid lump
carve(jaw, [prism(over, -0.4, 0.4), box('c', void, (1, 1, 1), (0, 0.555, 0)), ball('c', void, (0, 0.03, -0.075), (0.155, 0.135, 0.165), 3)])
reduce(jaw, 800)
split_materials(jaw)


def porcelain(co, normal):
    big, small = math.hypot(co.x - BIG.x, co.z - BIG.z), math.hypot(co.x - SMALL.x, co.z - SMALL.z)
    color = blend(BONE, srgb('#cfc3ae'), 0.3 + 0.9 * noise.fractal(co * 9, 1, 2, 3))
    for s in (-1, 1):
        color = blend(color, srgb('#c4584e'), 0.5 * bump(math.hypot(co.x - s * 0.138, co.z - 0.008), 0.034))  # faded rouge
    color = blend(color, srgb('#2a2024'), 0.85 * bump(max(0, big - BIG_R), 0.020))                          # soot round the eyes
    color = blend(color, srgb('#2a2024'), 0.85 * bump(max(0, small - SMALL_R), 0.014))
    return blend(color, ROOT, (co.y - 0.0) / 0.05)


def paint_faces(obj, one_material=False):
    dark = {i for p in obj.data.polygons if obj.data.materials[p.material_index].name == 'void' for i in p.vertices}
    paint(obj)
    layer = obj.data.color_attributes['Col']
    for v, entry in zip(obj.data.vertices, layer.data):
        entry.color = (*((BLACK if one_material else (1, 1, 1)) if v.index in dark else porcelain(v.co, v.normal)), 1)
    if one_material:
        obj.data.polygons.foreach_set('material_index', [0] * len(obj.data.polygons))
        while len(obj.data.materials) > 1:
            obj.data.materials.pop()
    return obj


paint_faces(mask)
paint_faces(jaw, one_material=True)


def tree_of(obj):
    return BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices], [list(p.vertices) for p in obj.data.polygons])


MASK, JAW = tree_of(mask), tree_of(jaw)


def surface(tree, x, z):
    hit, normal = tree.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)))[:2]
    return (hit, normal) if hit else (None, None)


def crack(points, width, tree=MASK):
    """A thin, jagged black line lying on the porcelain, thick to thin."""
    path = []
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        for i in range(3):
            path.append((ax + (bx - ax) * i / 3, az + (bz - az) * i / 3))
    path.append(points[-1])
    bm, last = bmesh.new(), None
    for i, (x, z) in enumerate(path):
        hit, normal = surface(tree, x, z)
        if not hit or normal.y > -0.12:
            last = None
            continue
        ax, az = path[max(0, i - 1)]
        bx, bz = path[min(len(path) - 1, i + 1)]
        along = Vector((bx - ax, 0, bz - az)).normalized()
        side = along.cross(normal).normalized() * (width * (1 - i / (len(path) - 1)) ** 0.7 + 0.0004) * R.uniform(0.7, 1.25)
        pair = [bm.verts.new(hit + normal * 0.0016 + side), bm.verts.new(hit + normal * 0.0016 - side)]
        if last:
            bm.faces.new((last[0], last[1], pair[1], pair[0]))
        last = pair
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    return add('crack', bm, void, False)


cracks = [
    crack([(0.045, 0.200), (0.020, 0.172), (0.024, 0.140), (0.000, 0.112), (0.008, 0.080), (-0.004, 0.055)], 0.0036),
    crack([(0.024, 0.140), (-0.012, 0.150), (-0.034, 0.178), (-0.070, 0.186), (-0.090, 0.215)], 0.0026),
    crack([(0.118, 0.152), (0.106, 0.132)], 0.0034),
    crack([(-0.098, 0.030), (-0.088, 0.004), (-0.104, -0.016), (-0.098, -0.034)], 0.0038),
    crack([(-0.088, 0.004), (-0.062, -0.006), (-0.054, -0.024)], 0.0022),
    crack([(0.094, 0.074), (0.108, 0.050), (0.100, 0.030), (0.122, 0.008)], 0.0030),
    crack([(-0.138, 0.100), (-0.160, 0.118), (-0.168, 0.140)], 0.0026),
]


def dome(name, mat, loc, r, deep, sides, rings=3):
    """The front of an eyeball, facing -Y: perfectly round for few triangles."""
    profile = [(r * math.cos(a), deep * math.sin(a)) for a in (i / rings * math.pi / 2 for i in range(rings))] + [(0, deep)]
    return lathe(name, mat, profile, sides, loc, (90, 0, 0))


eyes = [dome('eye', glow, (BIG.x + 0.004, -0.098, BIG.z - 0.002), 0.043, 0.038, 26), dome('eye', glow, (SMALL.x - 0.002, -0.098, SMALL.z), 0.0185, 0.017, 16)]
pupils = [dome('pupil', void, (BIG.x + 0.009, -0.1358, BIG.z - 0.005), 0.0100, 0.003, 12, 1),
          dome('pupil', void, (SMALL.x - 0.003, -0.1135, SMALL.z), 0.0048, 0.003, 8, 1)]


# ------------------------------------------------------------------ the keys
def key(length, bow, shaft, bit, teeth, color, kind='ring', flip=1):
    """An old hotel key along +Z, flat in X/Z. The middle of its ring is at the origin."""
    parts = []
    if kind == 'ring':
        parts.append(torus('k', metal, bow, bow * 0.27, rot=(90, 0, 0), sides=14, tube_sides=4))
    elif kind == 'oval':
        parts.append(torus('k', metal, bow, bow * 0.25, rot=(90, 0, 0), sides=14, tube_sides=4, scale=(1.25, 1, 0.8)))
    else:  # trefoil
        for a in (90, 210, 330):
            parts.append(torus('k', metal, bow * 0.52, bow * 0.19, (math.cos(math.radians(a)) * bow * 0.62, 0, -math.sin(math.radians(a)) * bow * 0.62), (90, 0, 0), 9, 4))
    first = bow * 0.95
    parts.append(cone('k', metal, shaft * 1.1, shaft * 0.95, length - first, (0, 0, (length + first) / 2), sides=6))
    parts.append(cone('k', metal, shaft * 1.9, shaft * 1.5, shaft * 1.6, (0, 0, first + shaft * 1.6), sides=6))
    # the bit: a plate with teeth of different lengths
    high = length * 0.33
    base = length - high - shaft
    step = high / (teeth * 2 - 1)
    parts.append(box('k', metal, (bit * 0.5, shaft * 1.1, high), (flip * bit * 0.25, 0, base + high / 2)))
    for i in range(teeth):
        reach = bit * R.uniform(0.42, 0.72)
        parts.append(box('k', metal, (reach, shaft * 1.1, step * 1.15), (flip * (bit * 0.45 + reach / 2), 0, base + step * (2 * i + 0.5))))
    obj = join(parts, 'key')
    seed = Vector((R.random() * 9, 0, 0))
    paint(obj, lambda co, n: blend(tint(color, 0.8 + 0.5 * noise.noise(co * 40 + seed)), RUST, 0.9 * noise.noise(co * 22 + seed * 2) + 0.05))
    return obj


def hang(obj, tree, x, z, lean, up, lift, dip):
    """Pierces the lip at (x, z): ring on the porcelain, shaft over the mouth. `lean` turns it in the plane of the face, `dip` tips the end inward."""
    hit, normal = surface(tree, x, z)
    normal = Vector((normal.x * 0.8, normal.y, normal.z * 0.25)).normalized()
    down = Vector((math.sin(math.radians(lean)), 0, 1 if up else -1))
    down = (down - normal * down.dot(normal)).normalized()
    down = (down - normal * math.tan(math.radians(dip))).normalized()
    out = (normal - down * normal.dot(down)).normalized()
    side = down.cross(out).normalized()
    turn = Matrix((side, -out, down)).transposed().to_4x4()
    if turn.determinant() < 0:
        turn = Matrix((-side, -out, down)).transposed().to_4x4()
    obj.data.transform(Matrix.Translation(hit + normal * lift) @ turn)
    obj.data.update()
    return obj


#            x     off lip  length  bow    shaft   bit  teeth colour kind  flip lean dip
UPPER = [(-0.092, 0.024, 0.138, 0.0245, 0.0074, 0.033, 3, BRASS, 'ring', -1, -4, 6),
         (-0.036, 0.018, 0.100, 0.0195, 0.0062, 0.026, 2, IRON, 'oval', -1, 7, 8),
         (0.018, 0.028, 0.172, 0.0290, 0.0084, 0.038, 3, BRASS, 'ring', 1, -3, 5),
         (0.072, 0.022, 0.112, 0.0230, 0.0066, 0.029, 2, BRASS, 'trefoil', 1, 6, 6),
         (0.121, 0.018, 0.096, 0.0180, 0.0056, 0.024, 2, IRON, 'ring', -1, -9, 3)]
LOWER = [(-0.056, 0.026, 0.122, 0.0215, 0.0068, 0.028, 2, IRON, 'ring', -1, -5, 4),
         (0.050, 0.026, 0.100, 0.0225, 0.0068, 0.029, 2, BRASS, 'oval', 1, 7, 4),
         (0.104, 0.022, 0.074, 0.0165, 0.0054, 0.022, 2, IRON, 'ring', -1, 4, 4)]
upper = [hang(key(*k[2:7], k[7], k[8], k[9]), MASK, k[0], lip_top(k[0]) + k[1], k[10], False, 0.007, k[11]) for k in UPPER]
lower = [hang(key(*k[2:7], k[7], k[8], k[9]), JAW, k[0], lip_low(k[0]) - k[1], k[10], True, 0.011, k[11] - 9) for k in LOWER]


# ------------------------------------------------------------------ roots
def root(points, size, sides=8, ridge=0.20, twist=6.0, lump=0.12):
    """A tapering root with twisted ridges that catch the light, closing in a point."""
    pts = [Vector(p) for p in points]
    seed, count = R.random() * 50, len(pts)
    bm = bmesh.new()
    rings, side = [], None
    for i, p in enumerate(pts):
        along = (pts[min(count - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        side = side or along.orthogonal().normalized()
        side = (side - along * side.dot(along)).normalized()
        across = along.cross(side)
        t = i / (count - 1)
        r = size(t) * (1 + lump * noise.noise(Vector((t * 9, seed, 0))))
        if i == count - 1:
            rings.append([bm.verts.new(p)])
            break
        ring = []
        for k in range(sides):
            a = k / sides * math.tau
            rr = r * (1 + ridge * math.cos(3 * a + twist * t * 2 + seed) + ridge * 0.5 * math.cos(2 * a - twist * t * 3))
            ring.append(bm.verts.new(p + (side * math.cos(a) + across * math.sin(a)) * rr))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[0]) if len(high) == 1 else (low[k], low[j], high[j], high[k]))
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = add('root', bm, glaze)
    return paint(obj, lambda co, n: tint(ROOT, 1.0 + 0.8 * noise.noise(co * 14)))


def rim(a0, a1, grow, y, thick, wave=0.03, phase=0.0, steps=4):
    """A root of the hood: comes from behind, runs along the edge of the face, and dives back into the knot."""
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        tuck = max(0, 1 - t * 4) + max(0, t * 4 - 3)
        g = grow + 0.018 * math.sin(phase + t * 7) - 0.085 * tuck
        pts.append((math.cos(a) * (0.232 + g), y + wave * math.sin(phase * 2 + t * 6) + 0.19 * tuck, math.sin(a) * (0.268 + g) + 0.005))
    return root(curve(pts, steps), lambda t: thick * max(0.08, math.sin(math.pi * t)) ** 0.42, 7)


hood = [
    rim(-35, 150, 0.000, -0.085, 0.040, 0.030, 0.3),
    rim(20, 215, 0.022, -0.045, 0.048, 0.035, 1.9),
    rim(60, 245, -0.004, -0.110, 0.030, 0.025, 3.1),
    rim(-60, 70, 0.018, -0.030, 0.044, 0.035, 4.4),
    rim(95, 260, 0.030, 0.040, 0.050, 0.030, 0.9),
    rim(-80, 60, 0.030, 0.050, 0.046, 0.030, 2.6),
    rim(150, 285, -0.010, 0.030, 0.036, 0.030, 5.2),
    rim(250, 340, -0.005, 0.070, 0.044, 0.020, 1.2),
]
core = ball('core', glaze, (0, 0.10, 0.01), (0.215, 0.13, 0.25), 2)
back = []
for i in range(5):
    a = math.radians(i * 36 + 12)
    pts = [(math.cos(a) * 0.25 * math.cos(b) - math.sin(a) * 0.05 * math.sin(b * 2), 0.09 + 0.15 * math.sin(b), math.sin(a) * 0.28 * math.cos(b) + math.cos(a) * 0.05 * math.sin(b * 2)) for b in (math.pi * k / 4 for k in range(5))]
    back.append(root(curve(pts, 3), lambda t: 0.052 * max(0.1, math.sin(math.pi * t)) ** 0.5, 6))
paint(core, lambda co, n: tint(ROOT, 0.7))


# ------------------------------------------------------------------ tendrils: a turtle that turns harder toward the tip
def tendril(angle, out, y, heading, length, bend, curl, thick, drift, steps=21, sides=7):
    """Starts inside the knot, leaves it at the hinge, sweeps away and curls up. Angles in degrees, seen from the front."""
    a = math.radians(angle)
    hinge = Vector((math.cos(a) * (0.225 + out), y, math.sin(a) * (0.262 + out)))
    h = math.radians(heading)
    pts = [hinge - Vector((math.cos(a) * 0.075, -0.05, math.sin(a) * 0.075)), hinge - Vector((math.cos(a) * 0.03, -0.018, math.sin(a) * 0.03))]
    p, step = hinge.copy(), length / steps
    for i in range(steps + 1):
        t = i / steps
        pts.append(p.copy())
        h += math.radians(bend / steps + curl * 3 * t * t / steps)
        p = p + Vector((math.cos(h), drift * math.cos(t * 3.4), math.sin(h))) * step
    return root(pts, lambda t: thick * (1 - t) ** 0.8 * (1 + 0.25 * bump(t - 0.12, 0.12)) + 0.0022, sides), hinge, pts


# Two twist together into the hooked stalk it hangs from; the rest droop like something pulled out of the ground.
#         angle out   y     heading length bend curl thick  drift
TENDRILS = [(66, 0.00, 0.06, 118, 0.56, -40, -330, 0.060, -0.16),
            (112, 0.00, 0.02, 62, 0.50, 35, -150, 0.046, 0.22),
            (152, 0.00, 0.02, 180, 0.52, 150, -200, 0.050, -0.42),
            (196, 0.00, 0.05, 225, 0.42, 85, -270, 0.040, 0.36),
            (236, 0.00, 0.06, 252, 0.46, 45, -190, 0.037, -0.30),
            (298, 0.00, 0.06, 282, 0.34, -35, 240, 0.036, 0.30),
            (338, 0.00, 0.03, 312, 0.46, -70, 270, 0.047, -0.42),
            (26, 0.00, 0.02, 0, 0.44, -165, 210, 0.042, 0.36)]
arms = [tendril(*t, *((27, 9) if i == 0 else ())) for i, t in enumerate(TENDRILS)]


def rootlet(path, at, turn, length, thick):
    """A thin side root, so that they read as roots and not as snakes."""
    p = path[at].copy()
    along = (path[at + 1] - path[at - 1]).normalized()
    pts = []
    for i in range(7):
        pts.append(p.copy())
        if i == 0:
            along = Matrix.Rotation(math.radians(turn), 3, 'Y') @ along
        along = (along + Vector((R.uniform(-0.25, 0.25), R.uniform(-0.3, 0.3), -0.16))).normalized()
        p = p + along * length / 6
    return root(pts, lambda t: thick * (1 - t) ** 0.7 + 0.0012, 4, 0, 0, 0.2)


twigs = {i: [] for i in range(8)}
for i, at, turn, length, thick in ((0, 12, 60, 0.12, 0.011), (1, 13, -55, 0.10, 0.009), (2, 9, 50, 0.17, 0.012), (2, 15, -45, 0.10, 0.008), (3, 11, -50, 0.13, 0.010),
                                   (4, 10, 48, 0.15, 0.010), (5, 9, -45, 0.16, 0.011), (6, 9, -50, 0.17, 0.012), (6, 15, 45, 0.09, 0.008), (7, 12, 52, 0.15, 0.010)):
    twigs[i].append(rootlet(arms[i][2], at, turn, length, thick))


# ------------------------------------------------------------------ the brass room tag, torn across the corner
def tag(at):
    outline = [(-0.030, -0.020), (-0.012, 0), (0.012, 0), (0.030, -0.020), (0.034, -0.066), (0.021, -0.074), (0.017, -0.090), (0.002, -0.088), (-0.007, -0.104), (-0.022, -0.108), (-0.034, -0.100)]
    plate = prism(outline, -0.0022, 0.0022, glaze)
    paint(plate, lambda co, n: blend(BRASS, RUST, 0.25 + 0.9 * noise.noise(co * 30) + (0.4 if co.z < -0.085 else 0)))
    strokes = []
    # room 17; the foot of the 7 went with the missing corner
    for x, z, w, h in ((-0.014, -0.054, 0.006, 0.046), (0.009, -0.034, 0.021, 0.006), (0.0165, -0.050, 0.006, 0.034)):
        strokes.append(box('n', glaze, (w, 0.002, h), (x, -0.0026, z)))
    strokes.append(cone('n', glaze, 0.0062, 0.0062, 0.0055, (0, 0, -0.012), (90, 0, 0), 8, False))
    for s in strokes:
        paint(s, lambda co, n: srgb('#140c08'))
    ring = torus('n', glaze, 0.019, 0.0028, (0, 0, 0.004), (90, 0, 70), 12, 4)
    paint(ring, lambda co, n: tint(BRASS, 0.8))
    return place(join([plate, *strokes, ring], 'tag'), at, (0, 7, 14), 1.35)


twigs[2].append(tag(arms[2][2][16] - Vector((0, 0, 0.018))))

# the root growing out of the broken brow, up into the hood
sprout = root(curve([(0.092, -0.03, 0.190), (0.094, -0.115, 0.200), (0.112, -0.165, 0.222), (0.120, -0.150, 0.275), (0.080, -0.09, 0.305), (0.02, 0.0, 0.29)], 4), lambda t: 0.019 + 0.010 * t if t < 0.97 else 0.01, 7)

# ------------------------------------------------------------------ tilt the face, then put it all together
face = [mask, *cracks, *eyes, *pupils, *upper]
lowface = [jaw, *lower]
for obj in face + lowface:
    obj.data.transform(TILT)
    obj.data.update()

# everything was built a little large: bring it to about 0.95 m across
SIZE = 0.87
twig_list = sum(twigs.values(), [])
for obj in face + lowface + hood + back + [core, sprout] + [a[0] for a in arms] + twig_list:
    obj.data.transform(Matrix.Scale(SIZE, 4))
    obj.data.update()
hinge = (TILT @ HINGE) * SIZE
arms = [(obj, at * SIZE, path) for obj, at, path in arms]

for part, group in (('mask', [mask]), ('jaw', [jaw]), ('keys', upper + lower), ('hood', hood + back + [core, sprout]), ('arms', [a[0] for a in arms] + twig_list)):
    print('SIZE part', part, sum(len(p.vertices) - 2 for o in group for p in o.data.polygons))
bake_ao(face + lowface + hood + back + [core, sprout] + [a[0] for a in arms] + twig_list, 20, 0.13, 0.28, 1.1)
head = pivot('head', (0, 0, 0), face + hood + back + [core, sprout])
pivot('jaw', hinge, lowface, head)
print('SIZE hinge jaw', [round(c, 3) for c in hinge])
for i, (obj, at, _) in enumerate(arms):
    pivot(f'tendril_{i}', at, [obj, *twigs[i]], head)
    print(f'SIZE hinge tendril_{i}', [round(c, 3) for c in at])
finish('latchling', size=900)
