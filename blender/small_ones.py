"""Four small horrors, original characters of this hotel:

    timothy  a house spider with a bellboy's cap and a brass key for a mark, who lives in a drawer
    dupe     the false door: every door it has eaten, broken up into one mouth
    hide     what is already in the wardrobe: a face of hanging coats between two hands with too many joints
    gloam    the dark itself, rolling down the hallway

    blender --background --factory-startup --python blender/small_ones.py -- [names] [pictures]

`names`: any of the four (default: all). `pictures`: views, moves, quick (plain grey movement pictures) or none
(default: views moves). `assemble` puts the four finished scenes into scenes/small_ones.blend.
"""
import os
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler, Quaternion
import moves

PARTS = os.environ.get('SMALL_PARTS') or os.path.join(tempfile.gettempdir(), 'small_ones_parts')
FOLDER = os.path.normpath(os.path.join(HERE, '..', 'pictures'))
TAU = math.tau
sin, cos = math.sin, math.cos
HINGE = {}
rnd = random.Random(1)


# ================================================================ tools
def begin(seed):
    global rnd
    start(seed)
    rnd = random.Random(seed)
    HINGE.clear()


def white(name, rough, metal=0.0):
    """A white material: all its colour comes from the vertices, so one material can be fur, felt and bone at once."""
    return material(name, '#ffffff', rough, metal)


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
    if x <= rows[0][0]:
        return rows[0][1]
    for (x0, a), (x1, b) in zip(rows, rows[1:]):
        if x <= x1:
            return lerp(a, b, (x - x0) / (x1 - x0))
    return rows[-1][1]


def even(points, count, steps=8):
    """`count` points at even distances along a smooth curve."""
    pts = curve(points, steps)
    walk = [0.0]
    for a, b in zip(pts, pts[1:]):
        walk.append(walk[-1] + (b - a).length)
    out, i = [], 0
    for k in range(count):
        d = walk[-1] * k / (count - 1)
        while i < len(walk) - 2 and walk[i + 1] < d:
            i += 1
        out.append(pts[i].lerp(pts[i + 1], clamp((d - walk[i]) / max(1e-9, walk[i + 1] - walk[i]))))
    return out


def colored(name, bm, mat, colors, smooth=True):
    """Mesh plus one colour per vertex, in the order the vertices were made."""
    obj = add(name, bm, mat, smooth)
    it = iter(colors)
    return paint(obj, lambda co, n: next(it))


def limb(name, mat, pts, radius, color, sides=7, ref=(1, 0, 0), caps=(False, False)):
    """A skin round a path. radius(t, a) is a number or (width, depth); color(t, a, co) an (r, g, b); a = 0 lies along `ref`."""
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    rings, colors = [], []
    side = None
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


def sheet(name, mat, rows, color, out, wrap=False):
    """A surface through rows of points; its front looks towards `out`. color(i, j, co)."""
    bm = bmesh.new()
    verts, colors = [], []
    for i, row in enumerate(rows):
        verts.append([bm.verts.new(p) for p in row])
        colors += [color(i, j, Vector(p)) for j, p in enumerate(row)]
    n = len(rows[0])
    for a, b in zip(verts, verts[1:]):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.normal_update()
    if sum(f.normal.dot(Vector(out)) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return colored(name, bm, mat, colors)


def spikes(name, mat, items, base, tip):
    """Hairs: [(foot, direction * length, radius)], three faces each, darker at the foot."""
    bm = bmesh.new()
    colors = []
    for foot, way, r in items:
        foot, way = Vector(foot), Vector(way)
        side = way.orthogonal().normalized()
        up = way.normalized().cross(side)
        ring = [bm.verts.new(foot + (side * cos(a) + up * sin(a)) * r) for a in (0, TAU / 3, TAU * 2 / 3)]
        top = bm.verts.new(foot + way)
        colors += [base] * 3 + [tip]
        for k in range(3):
            bm.faces.new((ring[k], ring[(k + 1) % 3], top))
    return colored(name, bm, mat, colors)


def dye(obj, color, vary=0.0, scale=14):
    return paint(obj, lambda co, n: tuple(x * (1 - vary * (0.5 + noise.noise(co * scale))) for x in color))


def aim(objs, at, way, up=(0, 0, 1)):
    """Turns things built along +Z towards `way` and puts them at `at`."""
    turn = Vector(way).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        o.data.transform(Matrix.Translation(at) @ turn)
        o.data.update()
    return objs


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


# ---------------------------------------------------------------- movement
def turned(r):
    return Euler([math.radians(a) for a in r]).to_matrix()


def axes(along, normal):
    x = along.normalized()
    z = (normal - x * normal.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def reach(start_, a, b, c, target, pole):
    """Two bones with resting joints a, b, c: the world turns that bring the end to `target`, the middle joint towards `pole`."""
    l1, l2 = (b - a).length, (c - b).length
    way = Vector(target) - start_
    d = clamp(way.length, abs(l1 - l2) * 1.03 + 1e-5, (l1 + l2) * 0.999)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    k = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    bone1 = way * l1 * k + pole * l1 * math.sqrt(1 - k * k)
    bone2 = way * d - bone1
    normal, rest = bone1.cross(bone2), (b - a).cross(c - b)
    return axes(bone1, normal) @ axes(b - a, rest).transposed(), axes(bone2, normal) @ axes(c - b, rest).transposed()


class Angles:
    """Keeps angles running on from picture to picture, so nothing flips."""

    def __init__(self):
        self.before = {}

    def __call__(self, name, matrix):
        angles = matrix.to_euler('XYZ', self.before[name]) if name in self.before else matrix.to_euler('XYZ')
        self.before[name] = angles
        return tuple(math.degrees(x) for x in angles)


def play(stage, name, frames, pose_at):
    """Works out every picture of a clip: pose_at(u, seconds, angles), u from 0 to 1."""
    angles = Angles()
    stage.clip(name, [(i / moves.FPS, pose_at(i / frames, i / moves.FPS, angles)) for i in range(frames + 1)])


def between(keys):
    """Smooth settings between key pictures [(seconds, {name: tuple})], without overshooting them. Every key names every setting."""
    names = keys[0][1].keys()
    times = [t for t, _ in keys]
    lines = {}
    for k in names:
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


# ================================================================ TIMOTHY
def timothy():
    """Built ten times too large (body 0.9), brought to size at the end."""
    begin(5)
    velvet, brass = white('velvet', 0.92), white('brass', 0.30, 0.5)
    glow = material('glow-eyes', '#ffb733', 0.4, emit='#ffa21f')
    INK, FUR, FAWN = srgb('#23151c'), srgb('#5a3843'), srgb('#b48866')
    RED, WINE, GOLD, OLD, BONE = srgb('#b3243a'), srgb('#54101e'), srgb('#e2ab48'), srgb('#7a5020'), srgb('#e6d6b0')

    def fur(co, n=None, k=0.0):
        return mix(INK, FUR, 0.42 + k + 0.9 * noise.fractal(co * 7, 1, 2, 3))

    def hairs(points, long, base=0.0065):
        return spikes('hair', velvet, [(p, w.normalized() * rnd.uniform(*long), base) for p, w in points], INK, mix(FUR, FAWN, 0.55))

    # ---- abdomen: an egg of velvet with a pale damask of chevrons
    def egg(y):
        u = clamp((y + 0.055) / 0.545, 0.0, 1.0)
        k = max(0.0, sin(math.pi * u ** 0.80)) ** 0.60
        return 0.212 * k, 0.185 * k

    def skin(x, y, side=1):
        rx, rz = egg(y)
        return 0.312 + side * rz * math.sqrt(max(0.0, 1 - (x / max(rx, 1e-4)) ** 2))
    ys = [-0.055 + 0.545 * (0.5 - 0.5 * cos(math.pi * lerp(0.05, 0.95, i / 10))) for i in range(11)]

    def damask(t, a, p):
        c = fur(p)
        up = ease(p.z, 0.30, 0.42)
        chevron = ease(sin((p.y - 0.85 * abs(p.x)) * 34), 0.25, 0.85) * ease(abs(p.x), 0.02, 0.07)
        return mix(c, FAWN, (0.55 * chevron) * up + 0.10 * (1 - up))
    abdomen = [limb('abdomen', velvet, [(0, y, 0.312) for y in ys], lambda t, a: egg(ys[round(t * 10)]), damask, 16, caps=(True, True))]
    down = []
    for _ in range(74):
        y, a = rnd.uniform(-0.02, 0.47), rnd.uniform(-0.5, math.pi + 0.5)
        rx, rz = egg(y)
        p = Vector((cos(a) * rx, y, 0.312 + sin(a) * rz))
        if math.hypot(p.x, p.y - 0.21) < 0.13 and p.z > 0.4:
            continue
        down.append((p * 0.995 + Vector((0, 0, 0.0015)), Vector((cos(a), 0.9, sin(a) * 0.8))))
    abdomen.append(hairs(down, (0.05, 0.10)))
    for s in (-1, 1):
        abdomen.append(limb('spinneret', velvet, [(0.026 * s, 0.465, 0.29), (0.034 * s, 0.515, 0.285), (0.036 * s, 0.548, 0.292)], lambda t, a: 0.022 * (1 - 0.75 * t), lambda t, a, p: mix(FUR, FAWN, t * 0.6), 5))
    # the mark: the bow of a brass key, sunk in the velvet, its stem running to his waist
    mark = []
    for a in (90, 210, 330):
        mark.append(torus('bow', brass, 0.052, 0.0155, (cos(math.radians(a)) * 0.064, 0.245 + sin(math.radians(a)) * 0.064, 0), sides=11, tube_sides=4))
    mark.append(ball('boss', brass, (0, 0.245, 0.004), (0.028, 0.028, 0.017), 1))
    mark.append(limb('stem', brass, [(0, y, 0) for y in (0.150, 0.120, 0.090, 0.060, 0.030, 0.0)], lambda t, a: 0.0165, lambda t, a, p: (1, 1, 1), 5))
    for y, r in ((0.135, 0.030), (0.108, 0.025)):
        mark.append(torus('collar', brass, r * 0.72, 0.0085, (0, y, 0), (90, 0, 0), 7, 3))
    for m in mark:
        for v in m.data.vertices:
            v.co.z += skin(v.co.x, v.co.y) + 0.004
        m.data.update()
        paint(m, lambda co, n: mix(GOLD, OLD, 0.25 + 0.9 * noise.noise(co * 22)))
    # and underneath, where other spiders wear an hourglass, a keyhole: the last thing you see when he lands
    KEY = Vector((0, 0.205, 0))
    half = [(-0.150, 0.012), (-0.120, 0.050), (-0.075, 0.074), (-0.02, 0.080), (0.035, 0.070), (0.080, 0.052), (0.115, 0.044), (0.145, 0.010)]
    plate = sheet('plate', brass, [[(x * w, KEY.y + y, skin(x * w, KEY.y + y, -1) - 0.0060 - 0.004 * (1 - x * x)) for x in (-1, -0.5, 0, 0.5, 1)] for y, w in half], lambda i, j, p: mix(GOLD, OLD, 0.3 + 0.8 * noise.noise(p * 25)), (0, 0, -1))
    outline = [(w, y) for y, w in half] + [(-w, y) for y, w in reversed(half)]
    rim = tube('rim', brass, [(x, KEY.y + y, skin(x, KEY.y + y, -1) - 0.006) for x, y in outline], 0.0075, 3, closed=True)
    dye(rim, GOLD, 0.4)

    def under(x, y):
        return (x, KEY.y + y, skin(x, KEY.y + y, -1) - 0.0145)
    hole = sheet('hole', velvet, [[under(-w, y), under(w, y)] for y, w in ((-0.092, 0.012), (-0.080, 0.026), (-0.060, 0.032), (-0.040, 0.026), (-0.026, 0.013), (0.020, 0.024), (0.050, 0.030))], lambda i, j, p: srgb('#050304'), (0, 0, -1))
    abdomen += mark + [plate, rim, hole]

    # ---- the front half
    HUB = Vector((0, -0.12, 0.29))
    thorax = ball('thorax', velvet, HUB, (0.158, 0.185, 0.100), 2)

    def carapace(co, n):
        a = math.atan2(co.x, -(co.y - HUB.y))
        c = fur(co, k=0.1)
        groove = bell(abs((a * 4 / math.pi + 8.5) % 1 - 0.5), 0.13) * ease(math.hypot(co.x, co.y - HUB.y), 0.02, 0.07)
        c = mix(c, INK, 0.8 * groove * (n.z > 0))
        return mix(c, FAWN, 0.45 * ease(math.hypot(co.x / 0.158, (co.y - HUB.y) / 0.185), 0.80, 1.0) * (n.z > -0.3))
    paint(thorax, carapace)
    back = []
    for _ in range(26):
        a, b = rnd.uniform(0, TAU), rnd.uniform(0.2, 1.1)
        n = Vector((cos(a) * cos(b), sin(a) * cos(b), sin(b)))
        back.append((HUB + Vector((n.x * 0.156, n.y * 0.183, n.z * 0.098)), n + Vector((0, 0.5, 0))))
    front = [thorax, hairs(back, (0.04, 0.075))]

    # ---- head
    HEAD, SIZE = Vector((0, -0.295, 0.335)), Vector((0.120, 0.125, 0.112))
    skull = ball('head', velvet, HEAD, SIZE, 3)
    EYES = [(-14, 8, 0.0330), (15, 9, 0.0290), (-41, 3, 0.0165), (42, 5, 0.0175), (-30, 33, 0.0150), (33, 35, 0.0135), (-66, 24, 0.0185), (68, 26, 0.0170)]

    def on_head(az, el, out=0.0):
        a, b = math.radians(az), math.radians(el)
        n = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
        p = HEAD + Vector((n.x * SIZE.x, n.y * SIZE.y, n.z * SIZE.z))
        n = Vector((n.x / SIZE.x, n.y / SIZE.y, n.z / SIZE.z)).normalized()
        return p + n * out, n
    sockets = [(on_head(az, el)[0], r) for az, el, r in EYES]

    def face(co, n):
        c = fur(co, k=0.15)
        c = mix(c, FAWN, 0.5 * bell(co.z - 0.300, 0.030) * ease(-co.y, 0.33, 0.41))
        for p, r in sockets:
            c = mix(c, srgb('#070405'), 0.95 * (1 - ease((co - p).length, r * 1.0, r * 2.0)))
        return c
    head = [paint(skull, face)]
    lights = []
    for az, el, r in EYES:
        big = r > 0.02
        p, n = on_head(az, el, -0.35 * r)
        steps = 3 if big else 2
        eye = lathe('eye', glow, [(r * cos(k / steps * math.pi / 2), r * sin(k / steps * math.pi / 2)) for k in range(steps)] + [(0, r)], 14 if big else 8)
        lights.append(aim(eye, p, n))
        if big:  # pinpricks, not quite looking the same way
            look = (n + Vector((0.10 if az < 0 else -0.02, 0, -0.10))).normalized()
            head.append(dye(aim(lathe('pupil', velvet, [(r * 0.34, 0), (0, r * 0.10)], 7), p + look * r * 0.955, look), srgb('#040203')))
    for s in (-1, 1):  # palps, held like a waiter's hands
        path = even([(0.080 * s, -0.360, 0.285), (0.135 * s, -0.445, 0.330), (0.140 * s, -0.530, 0.270), (0.105 * s, -0.565, 0.190)], 8)
        head.append(limb('palp', velvet, path, lambda t, a: table([(0, 0.022), (0.3, 0.020), (0.4, 0.025), (0.6, 0.018), (0.85, 0.027), (1, 0.006)], t), lambda t, a, p: mix(fur(p, k=0.1), FAWN, 0.7 * bell(t - 0.62, 0.07)), 5))
        head.append(hairs([(path[k], Vector((s * 0.8, -0.5, 0.6 * (-1) ** k))) for k in (1, 2, 3, 4, 5, 6)], (0.035, 0.06)))
    beard = [(on_head(az, el)[0], on_head(az, el)[1] + Vector((0, -0.2, -0.5))) for az, el in ((-28, -18), (-12, -22), (3, -20), (16, -24), (30, -17), (-50, -10), (52, -12), (-60, 5), (62, 4), (-90, 10), (92, 12), (-110, 30), (112, 28))]
    head.append(hairs(beard, (0.04, 0.075)))

    fangs = {}
    for s in (-1, 1):
        path = even([(0.050 * s, -0.375, 0.300), (0.057 * s, -0.432, 0.255), (0.050 * s, -0.436, 0.185), (0.044 * s, -0.424, 0.150)], 6)
        jaw = limb('jaw', velvet, path, lambda t, a: table([(0, 0.036), (0.35, 0.046), (0.8, 0.036), (1, 0.022)], t), lambda t, a, p: mix(fur(p, k=0.1), FAWN, 0.35 * bell(t - 0.55, 0.2)), 7, caps=(False, True))
        tooth = limb('fang', velvet, even([(0.044 * s, -0.426, 0.165), (0.040 * s, -0.432, 0.115), (0.022 * s, -0.418, 0.072), (0.004 * s, -0.392, 0.052)], 6), lambda t, a: 0.0165 * (1 - t) ** 0.7 + 0.0012, lambda t, a, p: mix(OLD, BONE, 0.2 + t), 5)
        tuft = hairs([(path[k], Vector((0.4 * s, -1, -0.5))) for k in (1, 2, 3, 4)] + [(path[4], Vector((-0.5 * s, -0.6, -1)))], (0.035, 0.055))
        fangs[s] = [jaw, tooth, tuft]

    # ---- the cap: page to the sixth floor
    CAP = Matrix.Translation((0.012, -0.268, 0.426)) @ Matrix.Rotation(math.radians(14), 4, 'Y') @ Matrix.Rotation(math.radians(9), 4, 'X')
    pill = lathe('cap', velvet, [(0.088, -0.012), (0.094, 0.0), (0.091, 0.045), (0.099, 0.088), (0.092, 0.098), (0.05, 0.102), (0, 0.098)], 14)
    paint(pill, lambda co, n: mix(RED, WINE, 0.25 + 0.9 * noise.fractal(co * 12, 1, 2, 2)))
    cap = [pill, dye(torus('braid', velvet, 0.0955, 0.0080, (0, 0, 0.010), sides=14, tube_sides=3), GOLD, 0.4), dye(torus('braid', velvet, 0.0985, 0.0065, (0, 0, 0.086), sides=14, tube_sides=3), GOLD, 0.4),
           dye(lathe('button', velvet, [(0.017, 0.0), (0.012, 0.012), (0, 0.016)], 7, (0, 0, 0.099)), GOLD), dye(lathe('badge', velvet, [(0.021, 0), (0.013, 0.008), (0, 0.009)], 7, (0, -0.093, 0.048), (90, 0, 0)), GOLD)]
    move(cap, CAP)
    strap = []
    for k in range(9):
        a = lerp(-1, 1, k / 8) * 112
        p = HEAD + Vector((sin(math.radians(a)) * 0.127, -0.045 - 0.018 * cos(math.radians(a)), -cos(math.radians(a)) * 0.120))
        strap.append(p)
    cap.append(dye(tube('strap', velvet, strap, 0.0062, 3, cap=False), srgb('#120a0a')))

    # ---- legs: hip, knee, ankle, claw; a gold cuff at every knee
    LEGS = {}
    for s, side in ((-1, 'left'), (1, 'right')):
        for i, (az, r, kr, kz) in enumerate(((35, 1.22, 0.52, 0.66), (67, 1.17, 0.50, 0.71), (103, 1.16, 0.49, 0.67), (150, 1.26, 0.55, 0.69)), 1):
            a = math.radians(az)
            way = Vector((sin(a) * s, -cos(a), 0))
            hub = Vector((0, -0.12, 0))
            hip, knee, foot = hub + way * 0.128 + Vector((0, 0, 0.265)), hub + way * kr + Vector((0, 0, kz)), hub + way * r + Vector((0, 0, 0.004))
            seed = Vector((i * 3.1, s * 2.0, 0))
            up = even([hip, hip.lerp(knee, 0.5) + Vector((0, 0, 0.045)) + way * 0.01, knee], 6)
            thigh = limb('thigh', velvet, up, lambda t, a: table([(0, 0.034), (0.15, 0.047), (0.5, 0.050), (0.85, 0.036), (1, 0.034)], t), lambda t, a, p: mix(fur(p + seed), FAWN, 0.45 * bell(t - 0.55, 0.12)), 6)
            cuff = limb('cuff', velvet, [up[-1].lerp(up[-2], k) for k in (0.62, 0.50, 0.18, 0.06)], lambda t, a: (0.034, 0.0435, 0.0435, 0.034)[round(t * 3)], lambda t, a, p: mix(GOLD, OLD, 0.3 + noise.noise(p * 30)), 6)
            low = even([knee, knee.lerp(foot, 0.14) + way * 0.055 + Vector((0, 0, 0.035)), knee.lerp(foot, 0.52) + way * 0.075, knee.lerp(foot, 0.80) + way * 0.030, foot], 12)
            shin = limb('shin', velvet, low, lambda t, a: table([(0, 0.036), (0.07, 0.034), (0.12, 0.026), (0.20, 0.032), (0.46, 0.026), (0.50, 0.030), (0.56, 0.018), (0.78, 0.015), (0.82, 0.018), (0.88, 0.011), (1, 0.003)], t),
                        lambda t, a, p: mix(mix(fur(p + seed), FAWN, 0.62 * (bell(t - 0.34, 0.07) + bell(t - 0.68, 0.06))), INK, 0.8 * (bell(t - 0.5, 0.03) + ease(t, 0.86, 1))), 5, caps=(True, False))
            fuzz1, fuzz2 = [], []
            for k in range(6):
                p, q = up[k % 5], up[k % 5 + 1]
                d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 1))).normalized()
                fuzz1.append((p.lerp(q, rnd.random()) + d * 0.030, d + (q - p).normalized() * 0.8))
            for k in range(11):
                p, q = low[k % 10], low[k % 10 + 1]
                d = (way * rnd.uniform(-0.8, 1.2) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 0.7)))).normalized()
                fuzz2.append((p.lerp(q, rnd.random()) + d * 0.010, d + (q - p).normalized() * 0.9))
            LEGS[f'{side}{i}'] = (hip, knee, foot, [thigh, cuff, hairs(fuzz1, (0.05, 0.085), 0.006)], [shin, hairs(fuzz2, (0.05, 0.10), 0.0055)])

    whole = abdomen + front + head + cap + fangs[-1] + fangs[1] + [o for leg in LEGS.values() for o in leg[3] + leg[4]]
    bake_ao(whole, 16, 0.20, 0.30, 1.1)
    print('SIZE', {k: count(v) for k, v in (('abdomen', abdomen), ('front', front), ('head', head + lights), ('cap', cap), ('fangs', fangs[1] * 2), ('legs', [o for leg in LEGS.values() for o in leg[3] + leg[4]]))})
    S = 0.1
    move(whole + lights, Matrix.Scale(S, 4))
    node('body', HUB * S, front)
    node('abdomen', Vector((0, 0.02, 0.30)) * S, abdomen, 'body')
    node('head', Vector((0, -0.215, 0.315)) * S, head + lights, 'body')
    node('cap', Vector((0.03, -0.20, 0.42)) * S, cap, 'head')
    for s, side in ((-1, 'left'), (1, 'right')):
        node(f'{side}Fang', Vector((0.050 * s, -0.375, 0.290)) * S, fangs[s], 'head')
    JOINTS = {}
    for name, (hip, knee, foot, a, b) in LEGS.items():
        node(f'{name}Leg', hip * S, a, 'body')
        node(f'{name}Shin', knee * S, b, f'{name}Leg')
        JOINTS[name] = hip * S, knee * S, foot * S

    # ---- movement. Feet are places, and the legs bend to reach them.
    CENTRE = HUB * S
    ORDER = list(JOINTS)

    def spot(name, out, z, turn=0.0):
        """A place for a foot on a circle round the body, seen from the body itself."""
        way = JOINTS[name][2] - Vector((CENTRE.x, CENTRE.y, 0))
        way.z = 0
        return Vector((CENTRE.x, CENTRE.y, 0)) + Matrix.Rotation(turn, 3, 'Z') @ way.normalized() * out + Vector((0, 0, z))

    def solve(angles, at=(0, 0, 0), lift=(0, 0, 0), tilt=(0, 0, 0), planted=None, free=None, hold=1.0, belly=1.0, head_=(0, 0, 0), cap_=(0, 0, 0), bite=0.0, tail=(0, 0, 0)):
        """planted: feet in the world; free: feet carried by the body; hold blends from free (0) to planted (1)."""
        turn = turned(tilt)
        base = Vector(at) + CENTRE + Vector(lift)
        pose = {'root': {'l': tuple(at)}, 'body': {'l': tuple(lift), 'r': tuple(tilt)}, 'abdomen': {'r': tail, 's': (belly, 1 + (belly - 1) * 0.6, belly)},
                'head': {'r': head_}, 'cap': {'r': cap_}, 'leftFang': {'r': (-bite, 0, -bite * 0.7)}, 'rightFang': {'r': (-bite, 0, bite * 0.7)}}
        for name, (hip, knee, foot) in JOINTS.items():
            top = base + turn @ (hip - CENTRE)
            k = hold[name] if isinstance(hold, dict) else hold
            place_ = Vector((0, 0, 0))
            if k > 0:
                place_ += Vector((planted or {}).get(name, foot)) * k
            if k < 1:
                place_ += (base + turn @ (free[name] - CENTRE)) * (1 - k)
            out = foot - hip
            pole = turn @ (Vector((out.x, out.y, 0)).normalized() * 0.35 + Vector((0, 0, 1)))
            r1, r2 = reach(top, hip, knee, foot, place_, pole)
            pose[f'{name}Leg'] = {'r': angles(f'{name}Leg', turn.transposed() @ r1)}
            pose[f'{name}Shin'] = {'r': angles(f'{name}Shin', r1.transposed() @ r2)}
        return pose
    END = (0, -0.75, 0.55)
    LOOK = 46  # how far the head bends down to look at you while the belly shows

    def sit(a):
        feet = {}
        f = JOINTS['right1'][2]
        # one front leg goes over the wood in front of him, tap, tap, wait
        feet['right1'] = f + Vector((0.016 * sin(a) - 0.008, -0.010 * cos(a) + 0.004, 0.006 + 0.026 * abs(sin(a)) ** 0.7 + 0.008 * sin(2 * a) ** 2))
        g = JOINTS['left2'][2]
        feet['left2'] = g + Vector((0, 0, 0.010 * bell(((a / TAU - 0.62 + 0.5) % 1) - 0.5, 0.045)))
        return dict(lift=(0.0015 * sin(a), 0.001 * cos(a), -0.004 + 0.0022 * sin(a)), tilt=(-2 + 1.6 * sin(a + 0.6), 1.2 * sin(a), 2.0 * sin(a)), planted=feet, belly=1 + 0.035 * sin(a - 0.7), tail=(2.2 * sin(a - 0.5), 0, 0),
                    head_=(2 * sin(2 * a), 0, 6 * sin(a + 0.8)), cap_=(1.5 * sin(2 * a - 0.8), 0, 0), bite=5 + 6 * sin(3 * a))

    def spread(out=0.128, z=0.004, wave=0.0, t=0.0):
        return {n: spot(n, out, z + wave * sin(t * TAU + i * 1.9), 0.0) for i, n in enumerate(ORDER)}

    def cling(u):
        """On the glass: the feet run over it like fingers on a table."""
        free = {}
        for i, n in enumerate(ORDER):
            beat = ((u + (i * 3 % 8) / 8) % 1.0)
            up = max(0.0, sin(beat * TAU * 1.0)) ** 0.8
            free[n] = spot(n, 0.112 + 0.012 * sin(beat * TAU + 0.6), 0.004 + 0.034 * up, 0.10 * cos(beat * TAU))
        a = u * TAU
        return dict(at=END, tilt=(-80 + 2.5 * sin(2 * a), 3.0 * sin(a), 0), lift=(0.002 * sin(a), 0.0025 * sin(2 * a), 0), free=free, hold=0.0, belly=1 + 0.05 * sin(2 * a), tail=(-6 + 7 * sin(2 * a + 1), 0, 4 * sin(a)),
                    head_=(LOOK + 5 * sin(2 * a + 0.5), 0, 7 * sin(a)), cap_=(-9 + 3 * sin(2 * a), 0, 0), bite=20 + 17 * sin(3 * a))

    def clips(stage):
        play(stage, 'sit', 48, lambda u, t, angles: solve(angles, **sit(u * TAU)))
        rest = sit(0.0)
        blend = between([
            (0.0, dict(at=(0, 0, 0), lift=rest['lift'], tilt=rest['tilt'], hold=(1,), out=(0.09,), z=(0.0,), head=rest['head_'], cap=(0, 0, 0), bite=(5,), tail=(-1, 0, 0), turn=(0,))),
            (0.100, dict(at=(0, 0, 0), lift=(0, 0.013, -0.013), tilt=(4, 0, 0), hold=(1,), out=(0.09,), z=(0.0,), head=(-10, 0, 0), cap=(4, 0, 0), bite=(0,), tail=(10, 0, 0), turn=(0,))),
            (0.170, dict(at=(0, 0, 0), lift=(0, 0.015, -0.014), tilt=(-9, 0, 0), hold=(1,), out=(0.10,), z=(0.0,), head=(-14, 0, 0), cap=(6, 0, 0), bite=(8,), tail=(14, 0, 0), turn=(0,))),
            (0.235, dict(at=(0, -0.055, 0.075), lift=(0, 0, 0.0), tilt=(-38, 0, 0), hold=(0.35,), out=(0.105,), z=(-0.030,), head=(8, 0, 0), cap=(16, 0, 0), bite=(22,), tail=(-16, 0, 0), turn=(0.06,))),
            (0.300, dict(at=(0, -0.265, 0.290), lift=(0, 0, 0), tilt=(-58, 4, 0), hold=(0,), out=(0.118,), z=(-0.012,), head=(26, 0, 0), cap=(10, 0, 0), bite=(34,), tail=(-14, 0, 0), turn=(0.04,))),
            (0.380, dict(at=(0, -0.520, 0.470), lift=(0, 0, 0), tilt=(-74, -3, 0), hold=(0,), out=(0.134,), z=(0.012,), head=(40, 0, 0), cap=(-4, 0, 0), bite=(42,), tail=(-4, 0, 0), turn=(0,))),
            (14 / 30, dict(at=END, lift=(0, 0, 0), tilt=(-80, 0, 0), hold=(0,), out=(0.128,), z=(0.004,), head=(LOOK, 0, 0), cap=(-9, 0, 0), bite=(38,), tail=(-6, 0, 0), turn=(0,)))])

        def jump(u, t, angles):
            v = blend(t)
            free = {n: spot(n, v['out'][0] * (1 + 0.05 * sin(i * 2.4)), v['z'][0] + 0.008 * sin(i * 1.7 + t * 20) * ease(t, 0.2, 0.3), v['turn'][0] * (1 if n[0] == 'r' else -1)) for i, n in enumerate(ORDER)}
            return solve(angles, at=v['at'], lift=v['lift'], tilt=v['tilt'], planted=rest['planted'], free=free, hold=clamp(v['hold'][0]), head_=v['head'], cap_=v['cap'], bite=v['bite'][0], tail=v['tail'])
        play(stage, 'jump', 14, jump)
        play(stage, 'hang', 15, lambda u, t, angles: solve(angles, **cling(u)))
        fall = between([
            (0.0, dict(tilt=(-80, 0, 0), fold=(0,), out=(0,), head=(LOOK, 0, 0), bite=(20,), tail=(-6, 0, 0), cap=(-9, 0, 0))),
            (0.100, dict(tilt=(-90, 5, 0), fold=(0,), out=(1,), head=(20, 0, 0), bite=(44,), tail=(-18, 0, 0), cap=(-16, 0, 0))),
            (0.230, dict(tilt=(-116, 14, 0), fold=(0.55,), out=(0.5,), head=(30, 0, 0), bite=(20,), tail=(6, 0, 0), cap=(8, 0, 0))),
            (0.360, dict(tilt=(-150, 9, 0), fold=(1,), out=(0,), head=(34, 0, 0), bite=(4,), tail=(24, 0, 0), cap=(14, 0, 0))),
            (0.500, dict(tilt=(-178, -6, 0), fold=(1,), out=(0,), head=(36, 0, 0), bite=(0,), tail=(28, 0, 0), cap=(4, 0, 0)))])

        def drop(u, t, angles):
            v = fall(t)
            k = max(0.0, t - 0.085) / (0.5 - 0.085)
            first = cling(0.0)['free']
            free = {}
            for i, n in enumerate(ORDER):
                curled = spot(n, 0.030 + 0.004 * sin(i * 2.1), -0.022 + 0.004 * cos(i * 1.3), 0.35 * (1 if n[0] == 'r' else -1))
                wide = spot(n, 0.140, 0.034 + 0.006 * sin(i * 2.0))
                free[n] = first[n].lerp(wide, v['out'][0] * (1 - v['fold'][0])).lerp(curled, v['fold'][0])
            return solve(angles, at=(0, END[1] + 0.05 * k, END[2] - 0.60 * k ** 1.9), tilt=v['tilt'], free=free, hold=0.0, head_=v['head'], cap_=v['cap'], bite=v['bite'][0], tail=v['tail'])
        play(stage, 'drop', 15, drop)
    return clips


# ================================================================ DUPE
def dupe():
    begin(41)
    wood, brass = white('wood', 0.72), white('brass', 0.30, 0.5)
    glow = material('glow-throat', '#ff8a2c', 0.4, emit='#ff7a1c')
    WALNUT, DARK, RAW, PALE = srgb('#6a4128'), srgb('#24130c'), srgb('#c08c50'), srgb('#efd09a')
    GREEN, OX, CREAM, BLUE = srgb('#47705a'), srgb('#8a3229'), srgb('#cdbd98'), srgb('#3f5a72')
    GOLD, OLD, BLACK = srgb('#e6ac4e'), srgb('#6e4a20'), srgb('#060404')
    RED, WINE = srgb('#b0202c'), srgb('#3c0a10')

    def seam(x):
        return 1.24 + 0.40 * x * x

    def grain(co, along, a, b, k=0.5):
        """Streaks that run along the board."""
        across = co - along * co.dot(along)
        v = noise.noise(across * 34 + along * co.dot(along) * 1.6) * 0.75 + noise.noise(across * 90 + along * co.dot(along) * 3) * 0.35
        return mix(a, b, k + v)

    # ---- one whole panelled door, to be broken up
    def panelled():
        bm = bmesh.new()
        xs, zs = [-0.80, -0.65, -0.075, 0.075, 0.65, 0.80], [0, 0.22, 0.86, 1.02, 1.86, 2.02, 2.74, 2.90]
        keep = {}

        def at(x, y, z):
            key = round(x, 4), round(y, 4), round(z, 4)
            if key not in keep:
                keep[key] = bm.verts.new((x, y, z))
            return keep[key]
        for x0, x1, i in zip(xs, xs[1:], range(5)):
            for z0, z1, j in zip(zs, zs[1:], range(7)):
                bm.faces.new((at(x0, 0.06, z0), at(x0, 0.06, z1), at(x1, 0.06, z1), at(x1, 0.06, z0)))
                loops = [(0, 0)]
                if i in (1, 3) and j in (1, 3, 5):
                    loops += [(0.020, -0.022), (0.045, -0.016), (0.060, 0.026), (0.115, 0.026), (0.150, 0.002)]
                rings = [[at(x0 + d, y, z0 + d), at(x1 - d, y, z0 + d), at(x1 - d, y, z1 - d), at(x0 + d, y, z1 - d)] for d, y in loops]
                for a, b in zip(rings, rings[1:]):
                    for k in range(4):
                        bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
                bm.faces.new(rings[-1])
        for x0, x1 in zip(xs, xs[1:]):
            for z in (zs[0], zs[-1]):
                bm.faces.new((at(x0, 0, z), at(x0, 0.06, z), at(x1, 0.06, z), at(x1, 0, z)))
        for z0, z1 in zip(zs, zs[1:]):
            for x in (xs[0], xs[-1]):
                bm.faces.new((at(x, 0, z0), at(x, 0, z1), at(x, 0.06, z1), at(x, 0.06, z0)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return bm
    master = panelled()

    def piece(planes, color):
        bm = master.copy()
        for co, no in planes:
            cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)['geom_cut']
            edges = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
            if edges:
                bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = sharpen(add('shard', bm, wood, False), 25)
        obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
        seed = Vector((rnd.uniform(0, 9), rnd.uniform(0, 9), 0))

        def shade(co, n):
            if abs(n.y) < 0.06:  # where it broke
                return grain(co + seed, Vector((0, 0, 1)), RAW, PALE, 0.35)
            if n.y > 0.5:
                return DARK
            worn = ease(noise.noise(co * 6 + seed) + 0.5 * noise.noise(co * 21), 0.28, 0.42)
            return mix(grain(co + seed, Vector((0, 0, 1)), color, dim(color, 0.35), 0.25), grain(co, Vector((0, 0, 1)), WALNUT, RAW, 0.4), worn)
        return paint(obj, shade)

    UP, LOW = [], []
    seeds_up = [(-0.57, 1.72), (-0.12, 1.66), (0.40, 1.74), (-0.42, 2.20), (0.10, 2.14), (0.60, 2.22), (-0.60, 2.68), (-0.08, 2.62), (0.46, 2.66)]
    seeds_low = [(-0.60, 1.05), (-0.18, 0.92), (0.26, 1.00), (0.64, 1.06), (-0.44, 0.40), (0.06, 0.34), (0.54, 0.42)]
    paints = {0: [WALNUT, GREEN, WALNUT, OX, WALNUT, CREAM, WALNUT, WALNUT, GREEN], 1: [CREAM, WALNUT, OX, WALNUT, WALNUT, GREEN, WALNUT]}
    where = {}
    for upper, seeds, bag in ((True, seeds_up, UP), (False, seeds_low, LOW)):
        sign = 1 if upper else -1
        for i, (x, z) in enumerate(seeds):
            x, z = x + rnd.uniform(-0.03, 0.03), z + rnd.uniform(-0.03, 0.03)
            p = Vector((x, 0, z))
            planes = [((p + Vector((u, 0, w))) / 2, Vector((u, 0, w)) - p) for j, (u, w) in enumerate(seeds) if j != i]
            slope = 0.8 * x + rnd.uniform(-0.25, 0.25)
            planes.append((Vector((x, 0, seam(x) + sign * rnd.uniform(0.08, 0.14))), Vector((slope * sign, 0, -sign))))
            obj = piece(planes, paints[0 if upper else 1][i])
            near = clamp(1 - abs(z - seam(x)) / 1.0)
            turn = Matrix.Rotation(math.radians(-sign * (4 + 17 * near + rnd.uniform(-3, 5))), 4, 'X') @ Matrix.Rotation(math.radians(-16 * x + rnd.uniform(-6, 6)), 4, 'Z') @ Matrix.Rotation(math.radians(rnd.uniform(-5, 5)), 4, 'Y')
            y = 0.17 + 0.22 * (1 - near) + 0.16 * x * x + rnd.uniform(-0.02, 0.03)
            place_ = Matrix.Translation((x * 0.99, y, z)) @ turn @ Matrix.Scale(0.975, 4) @ Matrix.Translation(-p)
            move([obj], place_)
            low_edge = min(v.co.z for v in obj.data.vertices)
            if low_edge < 0.01:
                move([obj], Matrix.Translation((0, 0, 0.01 - low_edge)))
            front = min(v.co.y for v in obj.data.vertices)
            if front < 0.03:
                move([obj], Matrix.Translation((0, 0.03 - front, 0)))
            where[upper, i] = place_, p
            bag.append(obj)
    master.free()

    def splinter(base, tip, w, bend=0.0, skin_=WALNUT, rings=5, slivers=2, flat=0.45, raw=0.25, sides=5):
        """A tooth: a long broken splinter, flat like the board it came from."""
        base, tip = Vector(base), Vector(tip)
        way = tip - base
        long = way.length
        side = Vector((0, -1, 0)).cross(way)
        side = side.normalized() if side.length > 1e-3 * long else Vector((1, 0, 0))
        out = way.normalized().cross(side)
        seed = Vector((rnd.uniform(0, 9), rnd.uniform(0, 9), rnd.uniform(0, 9)))
        pts = [base + way * (k / (rings - 1)) + out * bend * sin(math.pi * k / (rings - 1)) * long + side * rnd.uniform(-0.05, 0.05) * w * (0 < k < rings - 1) for k in range(rings)]
        jag = [rnd.uniform(0.72, 1.25) for _ in range(sides)]
        along = way.normalized()

        steps = [rnd.uniform(0.80, 1.22) for _ in range(rings)]

        def size(t, a):  # a splinter does not taper like a claw: it gives way in steps
            k = max(0.02, (1 - t) ** 0.85 * (1 if t in (0, 1) else steps[round(t * (rings - 1))])) * jag[round(a / TAU * sides) % sides] * (1 + 0.30 * noise.noise(seed + Vector((t * 9, a * 2, 0))))
            return w * k * 1.12, w * flat * k

        def shade(t, a, p):
            c = mix(grain(p + seed, along, skin_, dim(skin_, 0.35), 0.4), grain(p + seed, along, RAW, PALE, 0.55 + 0.3 * t), ease(t + 0.25 * noise.noise(p * 26 + seed), raw * 0.4, raw + 0.12))
            c = mix(c, dim(WALNUT, 0.4), 0.75 * (noise.noise((p - along * p.dot(along)) * 70 + along * p.dot(along) * 2 + seed) > 0.16))
            return mix(c, srgb('#7a1c14'), 0.55 * ease(t, 0.88, 1.0))
        out_ = [sharpen(limb('tooth', wood, pts, size, shade, sides, ref=side), 28)]
        bits = []
        for _ in range(slivers):
            t = rnd.uniform(0.1, 0.45)
            foot = base.lerp(tip, t) + side * rnd.choice((-1, 1)) * w * 0.7
            bits.append((foot, (way * rnd.uniform(0.30, 0.55) + side * rnd.uniform(-0.2, 0.2) * long * 0.4 + out * rnd.uniform(-0.1, 0.05) * long), w * 0.26))
        if bits:
            out_.append(spikes('sliver', wood, bits, WALNUT, PALE))
        return out_

    def plank(a, b, w, thick, color):
        """A broken board; its face looks to -Y, its far end is torn."""
        a, b = Vector(a), Vector(b)
        way = b - a
        along = way.normalized()
        side = Vector((0, -1, 0)).cross(along).normalized()
        out = along.cross(side)
        if out.y > 0:
            out = -out
        profile = [(-1, 0), (-0.96, 1), (-0.35, 1), (0.3, 1), (0.95, 1), (1, 0)]
        rows, seed = [], Vector((rnd.uniform(0, 9), 0, rnd.uniform(0, 9)))
        ends = [rnd.uniform(-0.03, 0.02) if k % 2 else rnd.uniform(-0.26, -0.10) for k in range(6)]
        for t in (0, 0.5, 0.8, 1):
            rows.append([a + way * (t + (ends[k] if t == 1 else 0)) + side * u * w / 2 + out * v * thick for k, (u, v) in enumerate(profile)])
        return sheet('plank', wood, rows, lambda i, j, p: mix(grain(p + seed, along, color, dim(color, 0.3), 0.35), PALE, (0, 0, 0.12, 0.85)[i]), (0, -1, 0))

    def key(at, way, long, side=1):
        """An old hotel key grown into the gum; the bit is the biting end."""
        s = long / 0.40
        parts = [limb('shaft', brass, [(0, 0, 0), (0, 0, long * 0.5), (0, 0, long * 0.93), (0, 0, long)], lambda t, a: (0.019, 0.018, 0.017, 0.006)[round(t * 3)] * s, lambda t, a, p: (1, 1, 1), 6),
                 torus('collar', brass, 0.022 * s, 0.009 * s, (0, 0, long * 0.42), sides=7, tube_sides=3)]
        for z, r, h in ((0.60, 0.090, 0.055), (0.74, 0.066, 0.045), (0.87, 0.100, 0.055)):
            parts.append(box('bit', brass, (r * s, 0.014 * s, h * s), (side * (0.012 + r / 2) * s, 0, z * long)))
        for p in parts:
            paint(p, lambda co, n: mix(GOLD, OLD, 0.35 + 0.9 * noise.noise(co * 17)))
        return aim(parts, at, way)

    # ---- behind the front pieces: boards standing round the mouth like gums
    for k in range(17):
        a = k / 17 * TAU + 0.12
        c, s = cos(a), sin(a)
        far = min(0.96 / max(1e-3, abs(c)), (1.52 if s > 0 else 1.20) / max(1e-3, abs(s)), 1.62)
        x, z = c * far * 0.97, 1.30 + s * far * 0.98
        inner = Vector((c * 0.56, 0.38, seam(c * 0.56) + s * 0.20))
        base = Vector((clamp(x, -0.93, 0.93), 0.56, clamp(z, 0.05, 2.85)))
        color = rnd.choice((WALNUT, WALNUT, DARK, OX, GREEN, CREAM))
        (UP if s > 0.02 else LOW).append(plank(base, inner, rnd.uniform(0.20, 0.30), 0.045, dim(color, 0.75)))

    # ---- teeth
    for upper, bag in ((True, UP), (False, LOW)):
        sign = -1 if upper else 1
        for i in range(11):
            x = lerp(-0.70, 0.70, i / 10) + (0.035 if upper else -0.035) + rnd.uniform(-0.015, 0.015)
            long = lerp(0.40, 0.17, (abs(x) / 0.72) ** 1.4) * rnd.uniform(0.82, 1.18)
            root = Vector((x, 0.150 + 0.14 * x * x + rnd.uniform(-0.02, 0.03), seam(x) - sign * 0.13))
            way = Vector((-0.12 * x + rnd.uniform(-0.05, 0.05), -0.10 + rnd.uniform(-0.06, 0.08), sign * (long + 0.13)))
            root.y = max(root.y, 0.05 - min(0, way.y))
            if i in ((2, 7) if upper else (3, 8)):
                bag += key(root + Vector((0, 0.01, 0)), way, way.length * 0.98, 1 if x < 0 else -1)
            else:
                bag += splinter(root, root + way, rnd.uniform(0.050, 0.068), rnd.uniform(-0.05, 0.10), rnd.choice((WALNUT, OX, GREEN, WALNUT)))
        for i in range(8):  # the second row, further in, leaning back
            x = lerp(-0.58, 0.58, i / 7) + rnd.uniform(-0.03, 0.03)
            long = rnd.uniform(0.17, 0.29)
            root = Vector((x, 0.40 + rnd.uniform(-0.02, 0.04), seam(x) - sign * 0.10))
            bag += splinter(root, root + Vector((rnd.uniform(-0.04, 0.04), 0.09, sign * (long + 0.10))), rnd.uniform(0.038, 0.052), 0.06, WALNUT, rings=4, slivers=0)

    # ---- the brass that was on the doors
    def on(where_, x, z, out=0.0, turn=0.0):
        """From the flat door to its broken place in the jaw."""
        place_, _ = where_
        return place_ @ Matrix.Translation((x, -out, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Y')

    def patina(objs):
        for o in objs:
            paint(o, lambda co, n: mix(GOLD, OLD, 0.30 + 0.95 * noise.fractal(co * 11, 1, 2, 2)))
        return objs

    def number(text, size, matrix):
        data = bpy.data.curves.new('number', 'FONT')
        data.body, data.size, data.resolution_u, data.align_x, data.align_y, data.extrude, data.offset = text, size, 2, 'CENTER', 'CENTER', 0.010, 0.006
        source = bpy.data.objects.new('number', data)
        bpy.context.scene.collection.objects.link(source)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(source)
        mesh.materials.clear()
        mesh.materials.append(brass)
        obj = bpy.data.objects.new('number', mesh)
        bpy.context.scene.collection.objects.link(obj)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        sharpen(obj, 40)
        return patina(move([obj], matrix @ Matrix.Rotation(math.radians(90), 4, 'X')))

    def hinge(matrix):
        parts = [box('leaf', brass, (0.085, 0.012, 0.20), (0.050, 0, 0)), box('leaf', brass, (0.070, 0.012, 0.20), (-0.045, 0.004, 0.0), (0, 0, 24)), cone('pin', brass, 0.017, 0.017, 0.23, (0, -0.006, 0), sides=7)]
        for z in (-0.06, 0.06):
            parts.append(lathe('screw', wood, [(0.012, 0), (0, 0.004)], 6, (0.060, -0.007, z), (90, 0, 0)))
        patina(parts[:3])
        for p in parts[3:]:
            dye(p, dim(OLD, 0.4))
        return move(parts, matrix)

    def keyhole(size, matrix):
        rim = lathe('scutcheon', brass, [(size, 0), (size * 0.96, size * 0.14), (size * 0.78, size * 0.10), (size * 0.70, size * 0.16), (0, size * 0.17)], 14, rot=(90, 0, 0))
        place(rim, scale=(0.72, 1, 1.15))
        k = size
        hole = sheet('hole', wood, [[(-w * k, -0.19 * k, z * k), (w * k, -0.19 * k, z * k)] for z, w in ((0.50, 0.08), (0.42, 0.19), (0.27, 0.24), (0.12, 0.17), (0.04, 0.10), (-0.48, 0.21))], lambda i, j, p: BLACK, (0, -1, 0))
        return move(patina([rim]) + [hole], matrix)
    UP += number('3', 0.34, on(where[True, 3], -0.37, 2.27, 0.012, -14)) + number('1', 0.34, on(where[True, 4], 0.05, 2.32, 0.012, 9)) + number('7', 0.34, on(where[True, 8], 0.36, 2.52, 0.012, 24))
    LOW += number('0', 0.24, on(where[False, 5], 0.0, 0.46, 0.012, -38))
    UP += hinge(on(where[True, 0], -0.70, 1.86, 0.008)) + hinge(on(where[True, 5], 0.70, 2.22, 0.008, 180)) + keyhole(0.080, on(where[True, 2], 0.42, 1.93, 0.008, 11)) + keyhole(0.060, on(where[True, 7], -0.03, 2.55, 0.008, -20))
    LOW += hinge(on(where[False, 6], 0.71, 0.50, 0.008, 180)) + keyhole(0.090, on(where[False, 1], -0.26, 0.92, 0.008, -7))
    knob = [lathe('knob', brass, [(0.055, 0), (0.050, 0.012), (0.020, 0.020), (0.018, 0.045), (0.046, 0.065), (0.054, 0.090), (0.036, 0.112), (0, 0.118)], 12, rot=(90, 0, 0))]
    LOW += move(patina(knob), on(where[False, 3], 0.68, 0.96, 0.0))

    # ---- throat: damask paper gone to flesh, a ring of teeth, and two lit keyholes a long way in
    THROAT = Vector((0, 0.85, 1.26))
    funnel = []
    for y, rx, rz in ((0.52, 0.90, 0.86), (0.66, 0.70, 0.60), (0.84, 0.53, 0.42), (1.00, 0.36, 0.28), (1.13, 0.20, 0.15), (1.16, 0.01, 0.01)):
        funnel.append([(cos(a) * rx * (1 + 0.07 * sin(5 * a + y * 9)), y, 1.26 + sin(a) * rz * (1 + 0.07 * sin(4 * a - y * 7))) for a in (k / 18 * TAU for k in range(18))])
    gullet = [sheet('funnel', wood, funnel, lambda i, j, p: mix(mix(WINE, RED, 0.25 * (j % 3 == 0) + 0.3 * noise.noise(p * 8)), BLACK, 0.25 + 0.16 * i), (0, -1, 0), wrap=True)]
    for k in range(13):
        a = k / 13 * TAU + rnd.uniform(-0.1, 0.1)
        rim_ = Vector((cos(a) * 0.52, 0.80, 1.26 + sin(a) * 0.42))
        gullet += splinter(rim_, rim_ + Vector((-cos(a) * 0.23, 0.10, -sin(a) * 0.21)) * rnd.uniform(0.8, 1.2), 0.042, 0.10, WINE, rings=4, slivers=0, raw=0.45)
    eyes = []
    for x, y, z, k, roll in ((-0.140, 0.95, 1.125, 0.125, 9), (0.170, 0.99, 1.075, 0.092, -13)):
        lit = sheet('eye', glow, [[(-w * k, 0, h * k), (w * k, 0, h * k)] for h, w in ((0.55, 0.10), (0.48, 0.26), (0.30, 0.34), (0.10, 0.25), (0.0, 0.14), (-0.65, 0.30))], lambda i, j, p: (1, 1, 1), (0, -1, 0))
        eyes += move([lit], Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(roll), 4, 'Y'))

    # ---- tongue: a stair carpet, with its brass-yellow border and the fringe still on
    def carpet(path, wide, tip=False):
        rows = []
        path = [Vector(p) for p in path]
        for i, c in enumerate(path):
            w = wide[i]
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            up = Vector((1, 0, 0)).cross(along)
            up = up if up.z > 0 else -up
            rows.append([c + Vector((u * w, 0, 0)) + up * (0.030 * (1 - u * u) - 0.050 * (abs(u) < 0.1) + 0.008 * sin(i * 2.2 + u * 5)) for u in (-1, -0.86, -0.72, -0.36, 0, 0.36, 0.72, 0.86, 1)])

        def shade(i, j, p):
            if j in (1, 7):
                return mix(GOLD, OLD, 0.35 + noise.noise(p * 30))
            c = mix(RED, WINE, 0.30 + 0.9 * noise.fractal(p * 9, 1, 2, 2) + 0.35 * (j == 4))
            return mix(c, GOLD, 0.45 * ((i + j) % 4 == 0 and 2 < j < 6))
        parts = [sheet('carpet', wood, rows, shade, (0, 0, 1))]
        under = [[Vector(p) - Vector((0, 0, 0.026)) for p in row[::4]] for row in rows]
        parts.append(sheet('under', wood, under, lambda i, j, p: dim(WINE, 0.6), (0, 0, -1)))
        if tip:
            end, before = rows[-1], rows[-2]
            fringe = []
            for k in range(15):
                u = k / 14 * 8
                p = Vector(end[int(min(7, u))]).lerp(Vector(end[int(min(7, u)) + 1]), u - int(min(7, u)))
                fringe.append((p + Vector((0, 0.004, -0.010)), (p - Vector(before[4])).normalized() * 0.05 + Vector((rnd.uniform(-0.02, 0.02), -0.035, -0.06)), 0.012))
            parts.append(spikes('fringe', wood, fringe, GOLD, OLD))
        return parts
    tongue = carpet([(0, 1.10, 0.90), (0, 0.97, 0.915), (0, 0.84, 0.92), (0, 0.70, 0.91), (0, 0.58, 0.91)], (0.20, 0.25, 0.28, 0.29, 0.29))
    tip = carpet([(0, 0.60, 0.912), (0, 0.53, 0.915), (0, 0.46, 0.920), (0, 0.40, 0.930), (0, 0.35, 0.950), (0, 0.32, 0.985)], (0.29, 0.29, 0.285, 0.27, 0.24, 0.17), True)

    # ---- arms: the side posts of the frame itself, folded up where a door frame ought to be
    CASING = [(-0.082, 0.030), (-0.082, -0.022), (-0.062, -0.040), (-0.038, -0.024), (0, -0.040), (0.038, -0.024), (0.062, -0.040), (0.082, -0.022), (0.082, 0.030)]
    ARM = {}

    def casing(a, b, front=(0, -1, 0), scale=1.0):
        a, b = Vector(a), Vector(b)
        along = (b - a).normalized()
        out = Vector(front)
        out = (out - along * out.dot(along)).normalized()
        side = along.cross(out)
        rows = [[a.lerp(b, t) + side * u * scale * k - out * v * scale * k for u, v in CASING] for t, k in ((-0.02, 0.86), (0.05, 1), (0.5, 0.97), (0.93, 1), (1.02, 0.80))]
        seed = Vector((rnd.uniform(0, 9),) * 3)

        def shade(i, j, p):
            worn = ease(noise.noise(p * 7 + seed) + 0.5 * noise.noise(p * 24), 0.18, 0.40)
            c = mix(grain(p + seed, along, CREAM, dim(CREAM, 0.45), 0.25), grain(p, along, WALNUT, RAW, 0.3), worn)
            return mix(c, PALE, 0.7 * (i in (0, 4)))
        post = sheet('casing', wood, rows, shade, out)
        bits = []
        for end, way in ((a, -along), (b, along)):
            for k in range(4):
                bits.append((end - way * 0.05 + side * lerp(-0.065, 0.065, k / 3) * scale + out * rnd.uniform(-0.01, 0.03), way * rnd.uniform(0.13, 0.24) + side * rnd.uniform(-0.03, 0.03), 0.024 * scale))
        return [post, spikes('torn', wood, bits, WALNUT, PALE)]
    for s in (-1, 1):
        sh, el, wr = Vector((0.875 * s, 0.56, 1.98)), Vector((0.900 * s, 0.42, 1.00)), Vector((0.875 * s, 0.20, 1.90))
        upper_, fore = casing(sh, el, scale=1.0), casing(el, wr, scale=0.92)
        joint = move(patina([box('leaf', brass, (0.10, 0.012, 0.13), (0, 0, 0.08)), cone('pin', brass, 0.026, 0.026, 0.20, (0, 0, 0), (0, 90, 0), 8), box('leaf', brass, (0.10, 0.012, 0.11), (0, 0.004, -0.06))]), Matrix.Translation(el + Vector((0, -0.075, 0.0))))
        # the hand: a corner block with its carved rose, and the splinters that were nailed to it
        block = box('block', wood, (0.185, 0.066, 0.185), bevel=0.010, segments=1)
        rose = lathe('rose', wood, [(0.078, 0), (0.076, 0.018), (0.058, 0.010), (0.050, 0.020), (0.030, 0.012), (0.022, 0.026), (0, 0.032)], 12, (0, -0.032, 0), (90, 0, 0))
        hand = [paint(block, lambda co, n: mix(CREAM, WALNUT, 0.15 + noise.noise(co * 12))), paint(rose, lambda co, n: mix(CREAM, DARK, 0.7 * bell(math.hypot(co.x, co.z) - 0.058, 0.010) + 0.7 * bell(math.hypot(co.x, co.z) - 0.030, 0.008)))]
        for x, long, lean in ((-0.072, 0.27, -0.20), (-0.024, 0.34, -0.05), (0.026, 0.33, 0.07), (0.074, 0.26, 0.22)):
            root = Vector((x, 0.0, 0.07))
            knuckle = root + Vector((lean * long * 0.6, 0.015, long * 0.52))
            hand += splinter(root, knuckle + Vector((0, 0, 0.02)), 0.026, 0.0, WALNUT, rings=3, slivers=1, raw=0.9, flat=0.8, sides=5)
            hand += splinter(knuckle, knuckle + Vector((lean * long * 0.4, -0.085, long * 0.50)), 0.027, -0.12, WALNUT, rings=4, slivers=0, raw=0.35, flat=0.8)
        thumb = Vector((-0.085 * s, 0, 0.0))
        hand += splinter(thumb, thumb + Vector((-0.10 * s, -0.09, 0.15)), 0.027, 0.15, WALNUT, rings=4, slivers=0, raw=0.35, flat=0.8)
        palm = wr + (wr - el).normalized() * 0.06
        move(hand, Matrix.Translation(palm))
        ARM[s] = sh, el, wr, upper_, fore + joint, hand

    # ---- the closet it lives in: nothing to see, and that is the point
    lining = []
    corner = [(-1.0, 0.0), (1.0, 0.0), (1.0, 2.9), (-1.0, 2.9)]
    ring = []
    for k in range(4):
        (x0, z0), (x1, z1) = corner[k], corner[(k + 1) % 4]
        ring += [(lerp(x0, x1, t / 3), lerp(z0, z1, t / 3)) for t in range(3)]
    walls = [[(x, y, z) for x, z in ring] for y in (0.0, 0.25, 0.6, 1.2)]
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in row] for row in walls]
    for a, b in zip(rows, rows[1:]):
        for k in range(12):
            bm.faces.new((a[k], b[k], b[(k + 1) % 12], a[(k + 1) % 12]))
    bm.faces.new(rows[-1])
    bm.normal_update()
    middle = Vector((0, 0.6, 1.45))
    for f in list(bm.faces):
        if (middle - f.calc_center_median()).dot(f.normal) < 0:
            f.normal_flip()
    lining.append(colored('lining', bm, wood, [c for i in range(4) for c in [(dim(DARK, 0.55), dim(DARK, 0.25), dim(DARK, 0.06), (0, 0, 0))[i]] * 12]))
    # broken boards still wedged round the opening, pointing at the mouth
    wedge = [(-0.62, 2.86, -0.52, 2.30), (-0.22, 2.88, -0.28, 2.42), (0.16, 2.88, 0.22, 2.36), (0.56, 2.86, 0.62, 2.44), (0.90, 2.80, 0.66, 2.38), (-0.92, 2.78, -0.70, 2.46), (-0.95, 0.10, -0.62, 0.52), (0.95, 0.08, 0.60, 0.44),
             (-0.96, 0.62, -0.66, 0.80), (0.96, 0.66, 0.64, 0.86), (-0.30, 0.03, -0.24, 0.40), (0.34, 0.03, 0.26, 0.42), (0.97, 2.30, 0.68, 2.12), (-0.97, 2.24, -0.68, 2.08), (0.97, 1.40, 0.72, 1.46), (-0.97, 1.36, -0.72, 1.44)]
    for n_, (x0, z0, x1, z1) in enumerate(wedge):
        lining.append(plank((clamp(x0, -0.90, 0.90), 0.84 + 0.03 * (n_ % 3), clamp(z0, 0.10, 2.80)), (x1, 0.66 + 0.03 * (n_ % 2), z1), rnd.uniform(0.24, 0.36), 0.04, dim((WALNUT, OX, WALNUT, GREEN, CREAM)[n_ % 5], 0.5)))

    arms = [o for a in ARM.values() for part in a[3:] for o in part]
    whole = UP + LOW + gullet + tongue + tip + arms + lining[1:]
    bake_ao(whole, 16, 0.34, 0.22, 1.15)
    print('SIZE', {k: count(v) for k, v in (('upper', UP), ('lower', LOW), ('gullet', gullet + eyes), ('tongue', tongue + tip), ('arms', arms), ('lining', lining))})
    MAW = Vector((0, 0.60, 1.40))
    node('lining', (0, 0, 0), lining)
    node('maw', MAW, [])
    node('upper', (0, 0.34, 2.84), UP, 'maw')
    node('lower', (0, 0.34, 0.06), LOW, 'maw')
    node('gullet', THROAT, gullet, 'maw')
    node('eyes', (0, 0.97, 1.10), eyes, 'gullet')
    node('tongue', (0, 1.08, 0.89), tongue, 'maw')
    node('tongue_tip', (0, 0.60, 0.895), tip, 'tongue')
    for s, side in ((-1, 'left'), (1, 'right')):
        node(f'{side}Arm', ARM[s][0], ARM[s][3], 'maw')
        node(f'{side}Forearm', ARM[s][1], ARM[s][4], f'{side}Arm')
        node(f'{side}Claw', ARM[s][2], ARM[s][5], f'{side}Forearm')

    # ---- movement
    def solve(v, angles):
        base = MAW + Vector(v['maw'])
        turn = turned(v['tilt'])
        size = v['size']
        pose = {'maw': {'l': v['maw'], 'r': v['tilt'], 's': size}, 'upper': {'r': (-v['up'][0], v['up'][1], 0), 's': (1, 1, v['up'][2])}, 'lower': {'r': (v['low'][0], v['low'][1], 0), 's': (1, 1, v['low'][2])},
                'gullet': {'r': (0, v['gullet'][0], 0), 's': (v['gullet'][1], 1, v['gullet'][1])}, 'eyes': {'s': (v['eyes'][0], 1, v['eyes'][1])},
                'tongue': {'r': (v['tongue'][0], 0, v['tongue'][1]), 's': (1, v['tongue'][2], 1)}, 'tongue_tip': {'r': (v['tip'][0], 0, v['tip'][1]), 's': (1, v['tip'][2], 1)}}
        for s, side in ((-1, 'left'), (1, 'right')):
            sh, el, wr = ARM[s][:3]
            fold = v[f'{side}'][3]  # 0 folded against the frame, 1 at the place asked for
            top = base + turn @ Vector([a * b for a, b in zip(sh - MAW, size)])
            home = base + turn @ Vector([a * b for a, b in zip(wr - MAW, size)])
            place_ = home.lerp(Vector((v[side][0] * s, v[side][1], v[side][2])), clamp(fold))
            pole = turn @ (Vector((0.05 * s, -0.10, -1)).lerp(Vector((0.12 * s, 0.10, 1)), clamp(fold * 1.4 - 0.2)) + Vector((-0.5 * s, 0.4, 0)) * sin(math.pi * clamp(fold * 1.4 - 0.2)))
            r1, r2 = reach(top, sh, el, wr, place_, pole)
            pose[f'{side}Arm'] = {'r': angles(f'{side}Arm', turn.transposed() @ r1)}
            pose[f'{side}Forearm'] = {'r': angles(f'{side}Forearm', r1.transposed() @ r2)}
            pose[f'{side}Claw'] = {'r': (v['claw'][0], 0, v['claw'][1] * s)}
        return pose

    def shut(a=0.0):
        """Breathing: the seam opens by a finger and closes again."""
        w = 0.5 - 0.5 * cos(a)
        return {'maw': (0, 0.135, 0), 'tilt': (0, 0.5 * sin(a), 0), 'size': (1, 1, 1), 'up': (1.0 + 3.4 * w, 0.5 * sin(a), 1 - 0.034 * w), 'low': (0.5 + 2.6 * w, -0.4 * sin(a), 1 - 0.028 * w),
                'gullet': (5 * sin(a), 0.94 + 0.08 * w), 'eyes': (1, 1 - 0.94 * bell(((a / TAU - 0.66 + 0.5) % 1) - 0.5, 0.04)), 'tongue': (2 * sin(a), 0, 1), 'tip': (4 * sin(a + 0.5), 3 * sin(a), 1), 'claw': (3 * sin(a), 0),
                'left': (0.45, -0.5, 1.4, 0), 'right': (0.45, -0.5, 1.4, 0)}

    def clips(stage):
        play(stage, 'wait', 60, lambda u, t, angles: solve(shut(u * TAU), angles))
        gone = {**shut(), 'up': (6, 0, 0.97), 'low': (5, 0, 0.97)}
        bite = between([
            (0.0, shut()),
            (0.067, {**shut(), 'maw': (0, 0.19, 0), 'up': (-2, 0, 1.0), 'low': (-1, 0, 1.0), 'gullet': (-16, 0.75), 'claw': (18, 0)}),
            (0.167, {**shut(), 'maw': (0, -0.02, 0), 'tilt': (-3, 0, 0), 'up': (34, 2, 0.80), 'low': (30, -2, 0.80), 'gullet': (14, 1.20), 'eyes': (1.25, 1.25), 'tongue': (6, 4, 1.1), 'tip': (22, -8, 1.3), 'claw': (-34, 8),
                     'left': (0.72, -0.30, 1.85, 0.8), 'right': (0.74, -0.22, 1.75, 0.8)}),
            (0.300, {**shut(), 'maw': (0, -0.12, 0), 'tilt': (-4, -2, 0), 'up': (43, -2, 0.72), 'low': (38, 2, 0.74), 'gullet': (36, 1.30), 'eyes': (1.5, 1.5), 'tongue': (10, -6, 1.25), 'tip': (52, 10, 1.75), 'claw': (-22, 14),
                     'left': (0.50, -0.80, 1.42, 1), 'right': (0.44, -0.80, 1.28, 1)}),
            (0.367, {**shut(), 'maw': (0, -0.22, 0), 'tilt': (0, 1, 0), 'up': (38, 0, 0.76), 'low': (33, 0, 0.78), 'gullet': (44, 1.20), 'eyes': (1.5, 1.4), 'tongue': (8, 0, 1.15), 'tip': (30, 0, 1.5), 'claw': (30, 6),
                     'left': (0.34, -0.72, 1.36, 1), 'right': (0.30, -0.70, 1.26, 1)}),
            (0.450, {**gone, 'maw': (0, -0.30, 0.03), 'tilt': (4, 0, 0), 'up': (-1, 0, 1.0), 'low': (0, 0, 1.0), 'gullet': (60, 0.80), 'eyes': (1.2, 0.5), 'claw': (46, 0), 'left': (0.36, -0.52, 1.44, 1), 'right': (0.32, -0.50, 1.32, 1)}),
            (0.533, {**gone, 'maw': (0.03, -0.24, 0.045), 'tilt': (-2, 2.6, 0), 'up': (7, 3, 0.96), 'low': (5, 2, 0.97), 'gullet': (74, 0.9), 'claw': (40, 0), 'left': (0.40, -0.48, 1.50, 1), 'right': (0.30, -0.52, 1.26, 1)}),
            (0.600, {**gone, 'maw': (-0.03, -0.25, 0.045), 'tilt': (2, -2.6, 0), 'up': (-1, -3, 1.0), 'low': (0, -2, 1.0), 'gullet': (88, 0.8), 'claw': (48, 0), 'left': (0.33, -0.50, 1.36, 1), 'right': (0.36, -0.46, 1.42, 1)}),
            (0.667, {**gone, 'maw': (0.02, -0.21, 0.035), 'tilt': (-1, 2, 0), 'up': (5, 2, 0.98), 'low': (4, 1, 0.98), 'gullet': (100, 0.9), 'claw': (42, 0), 'left': (0.38, -0.46, 1.45, 1), 'right': (0.32, -0.48, 1.32, 1)}),
            (0.800, {**gone, 'maw': (0, -0.20, 0), 'tilt': (0, 0, 0), 'up': (0, 0, 1.0), 'low': (0, 0, 1.0), 'gullet': (110, 0.85), 'claw': (45, 0), 'left': (0.36, -0.46, 1.42, 1), 'right': (0.34, -0.46, 1.36, 1)})])
        after = bite(0.8)

        def with_shake(u, t, angles):
            v = bite(t)
            k = 1.6 * ease(t, 0.42, 0.45) * (1 - ease(t, 0.55, 0.8)) + 0.5 * ease(t, 0.1, 0.2)
            v['tilt'] = tuple(a + k * b for a, b in zip(v['tilt'], (0.9 * sin(t * 88), 1.4 * sin(t * 71 + 1), 1.2 * sin(t * 97 + 2))))
            if t > 0.79:
                v = after
            return solve(v, angles)
        play(stage, 'bite', 24, with_shake)
        back = between([
            (0.0, after),
            (0.133, {**after, 'maw': (0, -0.23, 0), 'tilt': (-3, 0, 0), 'up': (9, 0, 0.95), 'low': (7, 0, 0.96), 'claw': (-20, 8), 'left': (0.52, -0.55, 1.50, 1), 'right': (0.50, -0.55, 1.40, 1)}),
            (0.400, {**after, 'maw': (0, 0.12, 0), 'tilt': (4, 0, 0), 'size': (0.95, 1, 0.96), 'up': (-3, 0, 1.0), 'low': (-2, 0, 1.0), 'gullet': (60, 0.7), 'claw': (24, 0), 'left': (0.80, 0.0, 1.50, 1), 'right': (0.80, -0.05, 1.45, 1)}),
            (0.700, {**after, 'maw': (0, 0.70, 0), 'tilt': (2, 0, 0), 'size': (0.80, 0.75, 0.84), 'up': (-4, 0, 1.0), 'low': (-3, 0, 1.0), 'gullet': (10, 0.6), 'claw': (10, 0), 'left': (0.85, 0.3, 1.5, 0), 'right': (0.85, 0.3, 1.5, 0)}),
            (0.900, {**after, 'maw': (0, 1.00, 0), 'tilt': (0, 0, 0), 'size': (0.72, 0.50, 0.76), 'up': (-4, 0, 1.0), 'low': (-3, 0, 1.0), 'gullet': (0, 0.6), 'eyes': (1, 0.05), 'claw': (10, 0), 'left': (0.85, 0.3, 1.5, 0), 'right': (0.85, 0.3, 1.5, 0)})])
        play(stage, 'retreat', 27, lambda u, t, angles: solve(back(t), angles))
    return clips


# ================================================================ HIDE
def hide():
    begin(77)
    cloth, skin = white('cloth', 0.95), white('skin', 0.55)
    glow = material('glow-buttons', '#6a1410', 0.35, emit='#8a140d')
    LINEN, LINEN2, SHADE, BLACK = srgb('#dccdb0'), srgb('#c4b8a6'), srgb('#4a3d36'), srgb('#040304')
    PLUM, PLUM2, MOSS, TRIM = srgb('#4a2c38'), srgb('#241219'), srgb('#3b423a'), srgb('#7a5560')
    BONE, VEIN, NAIL = srgb('#ded2c0'), srgb('#8c7c80'), srgb('#4c3a34')
    GOLD = srgb('#b98a45')
    FACE = Vector((0, 0.55, 0))
    EYE = {-1: Vector((-0.100, 0, 0.070)), 1: Vector((0.096, 0, 0.082))}

    # ---- the face: two old coats hung front to front, and what the folds happen to look like
    def relief(x, z):
        """How far the cloth stands out towards you."""
        d = 0.036 * (1 - (x / 0.29) ** 2)
        for s in (-1, 1):
            e = EYE[s]
            d -= 0.040 * math.exp(-(((x - e.x) / 0.058) ** 2 + ((z - e.z) / 0.050) ** 2) ** 1.6)
            d += 0.017 * bell(z - (0.165 - 0.42 * abs(x)), 0.020) * ease(abs(x), 0.02, 0.05) * (1 - ease(abs(x), 0.17, 0.24))  # brows, high in the middle
            d += 0.016 * math.exp(-((x - s * 0.150) / 0.036) ** 2 - ((z + 0.030) / 0.042) ** 2)  # cheekbones
            d -= 0.018 * math.exp(-((x - s * 0.120) / 0.030) ** 2 - ((z + 0.150) / 0.085) ** 2)  # hollow cheeks
        d += 0.040 * bell(x - 0.004, 0.019) * ease(z, -0.095, -0.060) * (1 - ease(z, 0.02, 0.13)) + 0.012 * bell(x, 0.015) * ease(z, 0.02, 0.05) * (1 - ease(z, 0.12, 0.2))
        d -= 0.052 * math.exp(-((x / 0.095) ** 2 + ((z + 0.215) / 0.130) ** 2) ** 1.4)
        fold = ease(z, 0.17, 0.30) + ease(-z, 0.20, 0.42)
        d += 0.0105 * fold * sin(x * 88 + 2.0 * sin(z * 7)) + 0.0035 * sin(x * 46 + z * 21 + 1) + 0.010 * noise.noise(Vector((x * 9, z * 5, 3)))
        return d - 0.010 * (x < 0.010 + 0.012 * sin(z * 11))
    cols = [-1, -0.84, -0.69, -0.56, -0.46, -0.37, -0.28, -0.20, -0.13, -0.075, -0.03, 0.025, 0.055, 0.10, 0.16, 0.23, 0.31, 0.39, 0.48, 0.59, 0.71, 0.85, 1]
    levels = [0.37 - 0.86 * i / 25 for i in range(26)]
    rows = []
    for i, z in enumerate(levels):
        w = 0.275 - 0.045 * ease(-z, 0.10, 0.45) - 0.05 * ease(z, 0.22, 0.38)
        rows.append([(FACE.x + c * w, FACE.y - relief(c * w, z), z - (0.05 * abs(sin(j * 1.9)) + rnd.uniform(0, 0.03)) * (i == 25)) for j, c in enumerate(cols)])

    def worn(i, j, p):
        x, z = p.x, p.z
        c = mix(LINEN if x > 0.010 + 0.012 * sin(z * 11) else LINEN2, SHADE, 0.12 + 0.55 * noise.fractal(Vector((x * 13, 0, z * 6)), 1, 2, 3))
        for s in (-1, 1):
            c = mix(c, dim(SHADE, 0.22), 0.96 * math.exp(-(((x - EYE[s].x) / 0.054) ** 2 + ((z - EYE[s].z) / 0.046) ** 2) ** 1.5))
            c = mix(c, SHADE, 0.7 * math.exp(-((x - s * 0.122) / 0.030) ** 2 - ((z + 0.15) / 0.09) ** 2))
            c = mix(c, dim(SHADE, 0.5), 0.55 * bell(x - (EYE[s].x + 0.006 * s), 0.010) * ease(-z, 0.0, 0.03) * (1 - ease(-z, 0.10, 0.22)))  # where something has run down from the buttons
        c = mix(c, dim(SHADE, 0.25), 0.85 * math.exp(-(x / 0.060) ** 2 - ((z + 0.215) / 0.115) ** 2))
        c = mix(c, dim(SHADE, 0.4), 0.8 * bell(x - (0.004 + 0.012 * sin(z * 11)), 0.006))
        return mix(c, BLACK, 0.92 * max(ease(-z, 0.26, 0.47), ease(z, 0.24, 0.37), ease(abs(x), 0.19, 0.28)))
    face = [sheet('face', cloth, rows, worn, (0, -1, 0))]

    # the dark coats on either side of it, lapels rolled back
    def front(s, color, seed):
        rows = []
        for i in range(13):
            z = 0.44 - 1.24 * i / 12
            inner = 0.200 - 0.030 * bell(z + 0.06, 0.16) + 0.035 * ease(-z, 0.18, 0.6) - 0.075 * ease(z, 0.20, 0.40)
            row = []
            for j, c in enumerate((0, 0.05, 0.14, 0.27, 0.42, 0.57, 0.72, 0.86, 1)):
                x = inner + c * (0.30 + 0.05 * ease(-z, 0, 0.7))
                y = -0.044 + 0.115 * c + (0.030, -0.010, -0.016, 0.0, 0, 0, 0, 0, 0)[j] + 0.016 * sin(c * 19 + seed + 1.3 * sin(z * 4)) * ease(c, 0.15, 0.4)
                row.append((s * x, FACE.y + y, z - rnd.uniform(0, 0.06) * (i == 12)))
            rows.append(row)
        return sheet('coat', cloth, rows, lambda i, j, p: mix(mix(color, dim(color, 0.35), 0.35 + 0.9 * noise.fractal(Vector((p.x * 16, 0, p.z * 5)), 1, 2, 2)), TRIM, 0.7 * (j == 1) + 0.15 * (j == 2)), (0, -1, 0))
    face += [front(-1, PLUM, 0.4), front(1, MOSS, 2.1)]
    # collar and shoulders above it like a hood, the hanger still inside
    for s in (-1, 1):
        face.append(limb('collar', cloth, even([(0.012 * s, 0.500, 0.300), (0.075 * s, 0.492, 0.322), (0.165 * s, 0.500, 0.262), (0.225 * s, 0.535, 0.160)], 8), lambda t, a: (0.052 * (1 - 0.55 * t), 0.020), lambda t, a, p: mix(PLUM if s < 0 else MOSS, TRIM, 0.35 * (sin(a) < -0.5) + 0.3 * noise.noise(p * 20)), 7, ref=(0, 0, 1), caps=(True, True)))
        face.append(limb('shoulder', cloth, even([(0.0, 0.575, 0.400), (0.15 * s, 0.575, 0.405), (0.31 * s, 0.580, 0.330), (0.400 * s, 0.590, 0.170)], 8), lambda t, a: (0.075 + 0.012 * sin(a * 3 + t * 9), 0.055), lambda t, a, p: mix(PLUM2, PLUM if s < 0 else MOSS, 0.35 + 0.5 * noise.noise(p * 12)), 8, ref=(0, 0, 1)))
        face.append(limb('sleeve', cloth, even([(0.395 * s, 0.585, 0.24), (0.440 * s, 0.590, 0.02), (0.425 * s, 0.580, -0.30), (0.405 * s, 0.560, -0.62)], 8), lambda t, a: (0.052 + 0.006 * sin(a * 3 + t * 16), 0.038), lambda t, a, p: mix(mix(PLUM2, PLUM if s < 0 else MOSS, 0.35 + 0.6 * noise.noise(p * 13)), BLACK, 0.6 * (t > 0.95)), 7))
    face.append(dye(tube('hook', cloth, even([(0, 0.560, 0.43), (0.002, 0.555, 0.505), (0.026, 0.550, 0.545), (0.030, 0.545, 0.585), (0.0, 0.542, 0.610), (-0.030, 0.545, 0.590)], 9), 0.0055, 4), GOLD, 0.5))

    # ---- eyes: two coat buttons, not a pair
    lights = []
    for s, r, roll in ((-1, 0.0385, 12), (1, 0.0320, -24)):
        p = Vector((EYE[s].x, FACE.y - max(relief(EYE[s].x + r * 0.9 * cos(a), EYE[s].z + r * 0.9 * sin(a)) for a in (k * TAU / 12 for k in range(12))) + 0.002, EYE[s].z))
        button = lathe('button', glow, [(r, -0.002), (r, 0.006), (r * 0.88, 0.0095), (r * 0.72, 0.0060), (0, 0.0055)], 18)
        turn = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-5 * s), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Z')
        move([button], turn)
        lights.append(button)
        small = []
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            small.append(dye(lathe('hole', cloth, [(r * 0.15, 0.0062), (0, 0.0064)], 7, (x * r * 0.25, y * r * 0.25, 0)), BLACK))
        for a in ((-1, -1), (-1, 1)):
            small.append(dye(tube('thread', cloth, [(a[0] * r * 0.25, a[1] * r * 0.25, 0.0060), (0, 0, 0.0095), (-a[0] * r * 0.25, -a[1] * r * 0.25, 0.0060)], r * 0.045, 3), BLACK))
        # one thread has come loose and hangs down like a tear
        if s > 0:
            small.append(dye(tube('thread', cloth, even([(r * 0.25, -r * 0.25, 0.007), (r * 0.5, -r * 1.0, 0.014), (r * 0.9, -r * 1.7, 0.004), (r * 0.6, -r * 2.8, 0.006)], 6), 0.0013, 3), LINEN))
        face += move(small, turn)

    # ---- the mouth: a gap between the coats, sewn up once
    MOUTH = Vector((0.004, FACE.y - 0.030, -0.215))

    def lips(a, k=1.0):
        r = 1 + 0.10 * sin(3 * a + 0.6) + 0.06 * sin(5 * a)
        return Vector((cos(a) * 0.034 * r * k * (1 + 0.25 * (sin(a) < 0)), 0, sin(a) * 0.088 * r * k))
    n = 18
    gap = [[MOUTH + lips(k / n * TAU, q) + Vector((0, y, 0)) for k in range(n)] for q, y in ((1.50, 0.040), (1.30, 0.002), (1.08, -0.007), (0.92, 0.004), (0.85, 0.012), (0.02, 0.014))]
    mouth = [sheet('mouth', cloth, gap, lambda i, j, p: mix((dim(SHADE, 0.7), LINEN2, LINEN, SHADE, BLACK, BLACK)[i], SHADE, 0.35 + 0.8 * noise.noise(p * 40)) if i < 4 else BLACK, (0, -1, 0), wrap=True)]
    for k, z in enumerate((0.056, 0.026, -0.006, -0.036, -0.064)):
        w = 0.040 * math.sqrt(max(0.05, 1 - (z / 0.095) ** 2)) + 0.010
        lean = rnd.uniform(-0.016, 0.016)
        pts = [MOUTH + Vector((-w, -0.010, z - lean)), MOUTH + Vector((-w * 0.4, -0.014, z - lean * 0.3 - 0.003)), MOUTH + Vector((w * 0.4, -0.014, z + lean * 0.3 - 0.003)), MOUTH + Vector((w, -0.010, z + lean))]
        if k == 3:  # this one has already given way
            pts = [pts[0], pts[0].lerp(pts[1], 0.7) + Vector((0, -0.004, -0.012)), pts[0].lerp(pts[1], 0.9) + Vector((0, -0.002, -0.040))]
        mouth.append(dye(tube('stitch', cloth, pts, 0.0021, 3), srgb('#1c1412') if k % 2 else LINEN))

    # ---- hands. Five bones to a finger; they come round the edge of the dark from behind.
    EDGE = Vector((0.405, 0.605, 0))
    PATH = [(0.512, 0.702), (0.434, 0.694), (0.366, 0.660), (0.340, 0.586), (0.374, 0.522), (0.432, 0.506)]
    HANDS = {}

    def flesh(p, dark=0.0):
        return mix(mix(BONE, VEIN, 0.12 + 0.55 * noise.fractal(p * 15, 1, 2, 3)), VEIN, dark)

    def finger(s, joints, thick, split):
        """Two meshes: the first two bones, and the other three."""
        pts, radii, tint = [], [], []
        last = len(joints) - 1
        for k, (a, b) in enumerate(zip(joints, joints[1:])):
            r = thick * (1 - 0.11 * k)
            pts += [a, a.lerp(b, 0.22), a.lerp(b, 0.66)]
            radii += [r * 1.38, r * 0.92, r * 0.80]
            tint += [0.55, 0.0, 0.05]
        a, b = joints[-2], joints[-1]
        pts += [a.lerp(b, 0.90), b]
        radii += [thick * 0.42, thick * 0.12]
        tint += [0.3, 0.2]
        out = []
        for lo, hi in ((0, split * 3 + 1), (split * 3, len(pts))):
            part, size, dark = pts[lo:hi], radii[lo:hi], tint[lo:hi]
            m = len(part) - 1

            def shade(t, a, p):
                c = flesh(p, dark[round(t * m)])
                return mix(c, NAIL, 0.9 * (hi == len(pts) and t > 0.93))
            out.append(limb('finger', skin, part, lambda t, a: size[round(t * m)] * (1 + 0.10 * cos(2 * a)), shade, 5, ref=(0, 0, 1), caps=(True, True)))
        return out
    for s, side, middle in ((-1, 'left', 0.075), (1, 'right', -0.015)):
        fingers = {}
        roots = []
        for i, (long, dz, fan) in enumerate(((0.98, -0.072, -0.030), (1.14, -0.024, -0.006), (1.06, 0.026, 0.016), (0.86, 0.074, 0.046)), 1):
            joints = []
            for k, (x, y) in enumerate(PATH):
                q = Vector((x, y, 0))
                if k > 1:
                    q = EDGE + (q - EDGE) * (long + rnd.uniform(-0.05, 0.05))
                joints.append(Vector((q.x * s, q.y, middle + dz + fan * k / 5 + 0.012 * sin(k * 2 + i * 1.7) * (k > 1))))
            fingers[i] = joints, finger(s, joints, 0.0118 if i < 4 else 0.0105, 2)
            roots.append(joints[0])
        thumb = [Vector((x * s, y, middle + z)) for x, y, z in ((0.600, 0.700, -0.075), (0.520, 0.690, -0.128), (0.432, 0.668, -0.150), (0.366, 0.604, -0.154), (0.392, 0.535, -0.150))]
        fingers[5] = thumb, [join(finger(s, thumb, 0.0135, 2), 'thumb')]
        wrist = Vector((0.705 * s, 0.722, middle + 0.005))
        parts = [ball('palm', skin, (0.590 * s, 0.704, middle - 0.004), (0.082, 0.017, 0.086), 3), limb('wrist', skin, [wrist + Vector((0.02 * s, 0, 0)), wrist, wrist.lerp(Vector((0.60 * s, 0.704, middle)), 0.6)], lambda t, a: (0.030, 0.021), lambda t, a, p: BONE, 8, ref=(0, 0, 1), caps=(True, True)),
                 ball('heel', skin, thumb[0].lerp(Vector((0.63 * s, 0.704, middle - 0.03)), 0.5), (0.050, 0.020, 0.034), 2)]
        for r in roots:
            a = Vector((0.625 * s, 0.710, middle + (r.z - middle) * 0.55))
            parts.append(limb('bone', skin, [a, a.lerp(r, 0.5) + Vector((0, 0.005, 0)), r + Vector((-0.004 * s, 0, 0))], lambda t, a: (0.0125, 0.0135, 0.0150)[round(t * 2)], lambda t, a, p: BONE, 6, ref=(0, 0, 1), caps=(True, True)))
        palm = fuse(parts, 'palm', 0.0075, 2, 340)
        palm.data.color_attributes.remove(palm.data.color_attributes['Col']) if 'Col' in palm.data.color_attributes else None
        paint(palm, lambda co, n: flesh(co, 0.35 * ease(noise.noise(co * 30), 0.1, 0.5)))
        way = Vector((0.80 * s, 0.55, -0.22)).normalized()
        arm = [limb('forearm', cloth, [wrist - way * 0.015, wrist + way * 0.10, wrist + way * 0.22], lambda t, a: (0.024, 0.022, 0.028)[round(t * 2)], lambda t, a, p: flesh(p), 8, caps=(True, False)),
               limb('sleeve', cloth, [wrist + way * d for d in (0.150, 0.100, 0.104, 0.20, 0.34, 0.50, 0.70, 0.90)], lambda t, a: table([(0, 0.038), (0.14, 0.052), (0.3, 0.056), (1, 0.085)], t) * (1 + 0.09 * sin(a * 3 + t * 17) + 0.05 * sin(a * 2 - t * 31)), lambda t, a, p: mix(mix(PLUM if s < 0 else MOSS, PLUM2, 0.4 + 0.8 * noise.noise(p * 14)), BLACK, max(0.9 * (t < 0.1), 0.9 * ease(t, 0.5, 1.0))), 9)]
        for k in range(4):
            a = k * 1.4 + 0.4
            arm.append(spikes('torn', cloth, [(wrist + way * 0.11 + Vector((0, cos(a), sin(a))) * 0.050, -way * rnd.uniform(0.03, 0.07) + Vector((0, 0, -0.02)), 0.011)], PLUM2, BLACK))
        HANDS[s] = wrist, way, [palm], arm, fingers

    # ---- the edges of the dark: two black coats, hanging closer than you remember
    dark = {}
    for s in (-1, 1):
        rows = []
        for i in range(11):
            z = 0.66 - 1.44 * i / 10
            row = []
            for j, c in enumerate((-0.05, 0.0, 0.035, 0.11, 0.20, 0.30, 0.40, 0.50)):
                x = EDGE.x + c * 1.0 + (0.012 * sin(z * 7 + s) + 0.006 * sin(z * 19)) * (1 - ease(c, 0, 0.2))
                y = EDGE.y + (0.050, 0.004, -0.018, -0.008, 0, 0, 0, 0)[j] + 0.016 * sin(c * 34 + 1.4 * sin(z * 3 + s)) * ease(c, 0.03, 0.12)
                x = EDGE.x + 0.030 if j == 0 else x
                row.append((s * x, y, z))
            rows.append(row)
        dark[s] = [sheet('dark', cloth, rows, lambda i, j, p: mix(srgb('#0c090c'), srgb('#241c24'), 0.35 + 0.8 * noise.noise(p * 9) + 0.35 * (j == 2)), (0, -1, 0))]

    whole = face + mouth + dark[-1] + dark[1] + [o for h in HANDS.values() for part in (h[2], h[3], *[f[1] for f in h[4].values()]) for o in part]
    bake_ao(face + mouth, 18, 0.12, 0.32, 1.1)
    bake_ao([o for o in whole if o not in face + mouth], 14, 0.07, 0.35, 1.0)
    print('SIZE', {k: count(v) for k, v in (('face', face + lights), ('mouth', mouth), ('dark', dark[1] * 2), ('palms', HANDS[1][2] * 2), ('sleeves', HANDS[1][3] * 2), ('fingers', [o for f in HANDS[1][4].values() for o in f[1]] * 2))})
    node('face', FACE, face + lights)
    node('mouth', MOUTH, mouth, 'face')
    for s, side in ((-1, 'left'), (1, 'right')):
        wrist, way, palm, arm, fingers = HANDS[s]
        node(f'{side}Dark', EDGE * 1.0 if s > 0 else Vector((-EDGE.x, EDGE.y, 0)), dark[s])
        node(f'{side}Hand', wrist, palm)
        node(f'{side}Sleeve', wrist, arm, f'{side}Hand')
        for i, (joints, meshes) in fingers.items():
            label = f'{side}Finger{i}' if i < 5 else f'{side}Thumb'
            node(label, joints[0], meshes[:1], f'{side}Hand')
            if i < 5:
                node(f'{label}Tip', joints[2], meshes[1:], label)

    # ---- movement
    ORDER = {(1, 1): 0.42, (1, 2): 0.66, (1, 3): 0.86, (1, 4): 1.02, (1, 5): 1.72, (-1, 4): 1.22, (-1, 3): 1.38, (-1, 2): 1.50, (-1, 1): 1.60, (-1, 5): 1.84}

    def hands(pose, t, angles, part, push, grip=0.0):
        """part: how far the coats are pulled aside; push: 0 round the edge, 1 past your head."""
        for s, side in ((-1, 'left'), (1, 'right')):
            wrist, way = HANDS[s][:2]
            come = 0.40 * (1 - ease(t, 0.0, 0.55))
            aside = come + part
            pose[f'{side}Dark'] = {'l': (aside * s, 0.02 * push, 0), 'r': (0, 1.2 * s * sin(t * 2.2), 0)}
            q = Quaternion().slerp((Matrix.Rotation(math.radians(48), 3, 'X') @ Matrix.Rotation(math.radians(70 * s), 3, 'Y')).to_quaternion(), clamp(push * 1.35))
            goal = Vector((0.235 * s, -0.10, -0.09 + 0.03 * s))
            by = goal - wrist
            swing = sin(math.pi * clamp(push))
            l = Vector((by.x * ease(push, 0.0, 0.75) + aside * s * (1 - push), by.y * push, by.z * push + 0.04 * swing))
            tug = 0.6 * sin(t * 5 + s) * (1 - push)
            turn = q.to_matrix() @ turned((0, 0, -3 * s * grip + tug))
            pose[f'{side}Hand'] = {'l': tuple(l), 'r': angles(f'{side}Hand', turn)}
            back = Vector((0.18 * s, 0.95, -0.28)).normalized()
            want = way.lerp(back, ease(push, 0.0, 0.5)).normalized()
            pose[f'{side}Sleeve'] = {'r': angles(f'{side}Sleeve', turn.transposed() @ way.rotation_difference(want).to_matrix())}
            for i in range(1, 6):
                u = clamp((t - ORDER[s, i]) / 0.30)
                out = ease(u)
                tap = 13 * bell(t - ORDER[s, i] - 0.34, 0.05) - 5 * bell(t - ORDER[s, i] - 0.44, 0.04)  # it lands, lifts, and lands again
                crawl = 3.5 * sin(t * 3.1 + i * 1.3 + s) * ease(t, ORDER[s, i] + 0.4, ORDER[s, i] + 0.9) * (1 - push)
                size = lerp(0.03, 1.0, out ** 0.8)
                label = f'{side}Finger{i}' if i < 5 else f'{side}Thumb'
                open_ = ease(push, 0.0, 0.45)
                pose[label] = {'r': (0, (4 * (i - 2.5) * open_) if i < 5 else 0, s * (-34 * (1 - out) + 0.35 * crawl - 20 * open_ - 5 * grip)), 's': (size, size, size)}
                if i < 5:
                    pose[f'{label}Tip'] = {'r': (0, 0, s * (-62 * (1 - ease(u, 0.25, 1.0)) - tap + crawl - 66 * open_ + 9 * grip))}
        return pose

    def clips(stage):
        far = between([
            (0.0, dict(y=(0.85,), tilt=(0, 0, 0), side=(0, 0), mouth=(0.55, 0.80), part=(0.0,))),
            (1.10, dict(y=(0.85,), tilt=(0, 3, 0), side=(0.02, 0), mouth=(0.55, 0.80), part=(0.0,))),
            (1.70, dict(y=(0.62,), tilt=(4, 7, 4), side=(0.03, -0.02), mouth=(0.55, 0.82), part=(0.02,))),
            (2.30, dict(y=(0.36,), tilt=(2, -6, -3), side=(-0.015, 0.0), mouth=(0.65, 0.90), part=(0.075,))),
            (2.75, dict(y=(0.225,), tilt=(0, 9, 0), side=(0.0, 0.005), mouth=(0.90, 0.95), part=(0.085,))),
            (3.00, dict(y=(0.20,), tilt=(0, 11, 0), side=(0, 0), mouth=(1.0, 1.0), part=(0.085,)))])

        def pose(v, t, angles, push=0.0, grip=0.0):
            p = {'face': {'l': (v['side'][0], v['y'][0], v['side'][1]), 'r': v['tilt']}, 'mouth': {'s': (v['mouth'][0], 1, v['mouth'][1])}}
            return hands(p, t, angles, v['part'][0], push, grip)
        play(stage, 'creep', 90, lambda u, t, angles: pose(far(t), t, angles))
        end = far(3.0)
        lunge = between([
            (0.0, {**end, 'push': (0,), 'grip': (0,)}),
            (0.10, dict(y=(0.27,), tilt=(-8, 14, 0), side=(0, 0.01), mouth=(0.7, 0.9), part=(0.06,), push=(-0.02,), grip=(1,))),
            (0.233, dict(y=(0.06,), tilt=(6, 4, 0), side=(0, 0), mouth=(1.7, 1.15), part=(0.14,), push=(0.55,), grip=(0.4,))),
            (0.333, dict(y=(-0.20,), tilt=(3, -3, 2), side=(0, 0.02), mouth=(2.5, 1.35), part=(0.20,), push=(1.0,), grip=(0,))),
            (0.40, dict(y=(-0.165,), tilt=(9, 7, -5), side=(0.012, 0.005), mouth=(2.0, 1.20), part=(0.20,), push=(1.0,), grip=(0,))),
            (0.50, dict(y=(-0.20,), tilt=(4, -4, 0), side=(-0.004, 0.02), mouth=(2.7, 1.42), part=(0.20,), push=(1.05,), grip=(0,)))])
        play(stage, 'shove', 15, lambda u, t, angles: pose(lunge(t), 3.0 + t, angles, lunge(t)['push'][0], lunge(t)['grip'][0]))
    return clips


# ================================================================ GLOAM
def gloam():
    begin(13)
    soot, glass = white('soot', 0.90), white('globe', 0.22)
    glow = material('glow-ember', '#7a3a10', 0.5, emit='#c8581a')
    COAL, SMOKE, VIOLET, ASH = srgb('#08070c'), srgb('#191421'), srgb('#6a42b2'), srgb('#7d7288')
    WIDE, HIGH = 5.2, 4.7

    def line(x):
        """The front of it, seen from above: the middle runs ahead, the sides drag along the walls."""
        return 1.15 - 1.72 * (1 - (x / WIDE) ** 2) ** 1.15

    def velvet(co, n, crest=0.0):
        """Black where it faces you, a thin violet bloom where it turns away: that is how velvet takes the light."""
        rim = clamp(1 + n.y) ** 1.7
        c = mix(COAL, SMOKE, 0.30 + 0.8 * noise.fractal(co * 1.7, 1, 2, 3) + 0.55 * crest)
        return mix(c, VIOLET, 0.80 * rim)

    def shaded(obj, extra=None):
        paint(obj, lambda co, n: extra(co, n) if extra else velvet(co, n))
        return obj

    # ---- lobes: smoke rolled up like cloth, each a slow whirl of folds
    def lobe(x, z, rx, rz, deep, arms, twist, lean, seed, eye):
        """A few heavy rolls of smoke winding into a centre that is never in the middle; every roll swells and pinches."""
        y0 = line(x)
        R, J = 10, arms * 12
        rows, crest = [], []
        off = Vector((seed * 3.7, seed * 1.3, seed))
        luck = random.Random(seed)
        parts = [luck.uniform(0.6, 1.5) for _ in range(arms)]
        edges = [sum(parts[:k]) / sum(parts) * TAU for k in range(arms + 1)]
        for i in range(R + 1):
            q = i / R
            rho = 0.02 + 0.98 * q ** 0.9
            row = []
            for j in range(J):
                roll_, ph = j // 12, (j % 12) / 12
                pleat = (0.0, 1.0, 0.55)[j % 3] * ease(rho, 0.06, 0.25)
                puff = 0.45 + 1.25 * abs(noise.noise(off + Vector((roll_ * 5.1, rho * 3.4 + ph * 0.7, 0))))
                h = sin(math.pi * ph) ** 0.62 * puff
                a = lerp(edges[roll_], edges[roll_ + 1], ph) + (0.20 * h + 0.045 * pleat) * (1 if twist > 0 else -1)
                a += twist * (1 - rho) ** 1.25 + 0.55 * noise.noise(off + Vector((cos(edges[roll_] + ph) * 1.1, sin(edges[roll_] + ph) * 1.1, q * 1.7))) * ease(rho, 0.1, 0.5)
                r = rho * (1 + 0.26 * noise.noise(off + Vector((cos(a) * 1.3, sin(a) * 1.3, 7)))) * (1 + 0.16 * h * ease(rho, 0.45, 0.9))
                u, w = cos(a) * r * rx + eye[0] * (1 - rho), sin(a) * r * rz + eye[1] * (1 - rho)
                swell = deep * max(0.0, 1 - rho ** 2.2) ** 0.62
                lift = (0.44 * h + 0.150 * pleat * (0.7 + 0.8 * abs(noise.noise(off + Vector((j * 1.7, rho * 2.2, 3)))))) * ease(rho, 0.03, 0.34) * (1 - 0.45 * ease(rho, 0.7, 1.0)) * (rx / 1.7)
                back = 0.50 * ease(rho, 0.80, 1.0)
                c, s = cos(lean), sin(lean)
                px, pz = x + u * c - w * s, z + u * s + w * c
                fine = 0.13 * abs(noise.noise(Vector((px * 2.3, 0, pz * 2.3)) + off))
                row.append((clamp(px, -WIDE + 0.02 * h, WIDE - 0.02 * h), y0 - swell - lift - fine + back + 0.5 * (line(clamp(px, -WIDE, WIDE)) - y0), clamp(pz, 0.03 + 0.05 * h, HIGH - 0.03 * h)))
                crest.append((pleat, h))
            rows.append(row)
        obj = sheet('lobe', soot, rows, lambda i, j, p: (1, 1, 1), (0, -1, 0), wrap=True)
        it = iter(crest)
        
        def shade(co, n):
            fold_, h = next(it)
            c = velvet(co, n, 0.25 + 0.35 * h)
            return mix(dim(c, 0.42), mix(c, VIOLET, 0.07 * fold_), 0.25 + 0.75 * fold_)
        return paint(obj, shade)
    LOBES = [(-3.70, 1.10, 1.95, 1.35, 0.50, 3, 1.9, 0.3, 1, (0.5, 0.3)), (0.20, 1.00, 2.10, 1.25, 0.55, 3, -2.1, -0.2, 2, (-0.7, -0.1)), (3.75, 1.15, 1.90, 1.40, 0.50, 3, -1.8, 0.5, 3, (-0.5, 0.4)), (-1.95, 2.40, 1.75, 1.40, 0.55, 3, -2.0, 0.8, 4, (0.4, 0.5)),
             (2.05, 2.45, 1.80, 1.45, 0.55, 3, 2.1, -0.6, 5, (-0.6, 0.2)), (-3.85, 3.65, 1.90, 1.30, 0.48, 3, -1.8, -0.3, 6, (0.6, -0.2)), (0.05, 3.70, 2.00, 1.25, 0.50, 3, 1.9, 0.2, 7, (0.5, -0.3)), (3.85, 3.65, 1.85, 1.30, 0.48, 3, 1.8, 0.1, 8, (-0.6, -0.3))]
    lobes = {i: [lobe(*spec)] for i, spec in enumerate(LOBES, 1)}

    def plume(points, thick, sides=5, count_=11):
        """A loose end of smoke that curls up on itself."""
        return shaded(limb('plume', soot, even(points, count_), lambda t, a: (thick * (1 - t) ** 0.75 + 0.006) * (1 + 0.18 * cos(2 * a + t * 5)), lambda t, a, p: (1, 1, 1), sides, ref=(0, 0, 1)))

    def scroll(at, way, size, turns=1.15, hand=1, thick=0.15):
        at, way = Vector(at), Vector(way)
        pts = [at - way * size * 0.4, at + Vector((0, -0.10, 0))]
        a0 = math.atan2(way.z, way.x)
        c = at + way * size * 0.9 + Vector((-sin(a0), 0, cos(a0))) * size * 0.45 * hand + Vector((0, -0.22, 0))
        for k in range(9):
            t = k / 8
            a = a0 - hand * math.pi / 2 + hand * t * turns * TAU
            r = size * 0.45 * (1 - 0.80 * t)
            pts.append(c + Vector((cos(a) * r, -0.12 * t, sin(a) * r)))
        return plume(pts, thick * size, 4, 14)
    lobes[1] += [scroll((-3.1, line(-3.1) - 0.55, 1.75), Vector((0.55, 0, 0.83)), 0.75, hand=-1)]
    lobes[2] += [scroll((1.1, line(1.1) - 0.55, 1.30), Vector((0.9, 0, 0.3)), 0.70, hand=1)]
    lobes[3] += [scroll((3.1, line(3.1) - 0.60, 1.55), Vector((-0.7, 0, 0.7)), 0.70, hand=1)]
    lobes[4] += [scroll((-2.6, line(-2.6) - 0.60, 2.95), Vector((-0.8, 0, 0.6)), 0.70, hand=1)]
    lobes[5] += [scroll((2.7, line(2.7) - 0.60, 3.00), Vector((0.85, 0, 0.5)), 0.70, hand=-1)]
    lobes[6] += [scroll((-3.0, line(-3.0) - 0.50, 3.75), Vector((0.9, 0, 0.25)), 0.60, hand=-1)]
    lobes[7] += [scroll((-0.8, line(-0.8) - 0.50, 3.80), Vector((-0.9, 0, 0.1)), 0.65, hand=1)]
    lobes[8] += [scroll((3.2, line(3.2) - 0.45, 3.30), Vector((-0.8, 0, -0.45)), 0.60, hand=-1)]

    # ---- the lamps it has already put out
    def globe(x, z, r, out, tip, broken):
        """A gas globe with its brass gallery; `out` is how far it stands in front of the line."""
        parts = []
        profile = [(r * 0.40, -r * 0.92), (r * 0.74, -r * 0.67), (r * 0.96, -r * 0.28), (r, 0.06 * r), (r * 0.86, r * 0.52), (r * 0.60, r * 0.80), (r * 0.46, r * 0.90), (r * 0.52, r * 0.98)]
        shell = lathe('globe', glass, profile, 12)
        paint(shell, lambda co, n: mix(mix(srgb('#5d5866'), srgb('#1c1922'), 0.35 + 0.9 * noise.fractal(co * 6, 1, 2, 2)), srgb('#0a080c'), ease(co.z, r * 0.2, r * 0.95)))
        parts.append(shell)
        gallery = lathe('gallery', soot, [(r * 0.14, -r * 1.30), (r * 0.18, -r * 1.12), (r * 0.52, -r * 0.98), (r * 0.56, -r * 0.84), (r * 0.42, -r * 0.80)], 12)
        parts.append(paint(gallery, lambda co, n: mix(srgb('#7a5a2c'), srgb('#1c130c'), 0.45 + 0.8 * noise.noise(co * 14))))
        hot = []
        if broken:  # a hole in the glass, and the last of the wick
            a0 = Vector((0.15, -1, 0.10)).normalized()
            side, up = Vector((1, 0.15, 0)).normalized(), Vector((0, 0.1, 1)).normalized()
            pts = []
            for k in range(9):
                a, q = k / 9 * TAU, (0.44 if k % 2 else 0.27) * rnd.uniform(0.85, 1.15)
                pts.append((a0 + side * cos(a) * q + up * sin(a) * q).normalized() * r * 1.012)
            bm = bmesh.new()
            c = bm.verts.new(a0 * r * 1.004)
            ring = [bm.verts.new(p) for p in pts]
            for k in range(9):
                f = bm.faces.new((c, ring[k], ring[(k + 1) % 9]))
                f.normal_update()
                if f.normal.y > 0:
                    f.normal_flip()
            parts.append(colored('hole', bm, soot, [(0.0005, 0.0004, 0.0006)] * 10))
            hot.append(ball('ember', glow, a0 * r * 1.03 + Vector((0, 0, -r * 0.10)), (r * 0.10, r * 0.03, r * 0.13), 1))
        turn = Matrix.Translation((x, line(x) - out, z)) @ Matrix.Rotation(math.radians(tip[1]), 4, 'Y') @ Matrix.Rotation(math.radians(tip[0]), 4, 'X')
        return move(parts, turn), move(hot, turn)
    embers = {i: [] for i in lobes}
    for i, *spec in ((1, -4.30, 1.75, 0.24, 0.62, (18, -24), False), (3, 4.25, 0.70, 0.26, 0.60, (24, 32), True), (2, 0.55, 2.10, 0.27, 0.92, (14, 18), True), (5, 2.75, 1.80, 0.25, 0.84, (22, -30), False), (7, 0.55, 3.95, 0.25, 0.74, (-14, 150), False), (6, -4.55, 3.05, 0.22, 0.52, (10, -40), False)):
        solid, hot = globe(*spec)
        lobes[i] += solid
        embers[i] += hot

    # ---- behind it all a curtain from wall to wall; along the floor and the walls its hem runs ahead in tongues
    rows = []
    for i in range(12):
        z = HIGH * i / 11
        rows.append([(x, line(x) + 0.34 + 0.95 * math.exp(-(x / 2.6) ** 2) - 0.45 * abs(noise.noise(Vector((x * 0.9 + 0.3 * sin(z * 2), 4, z * 1.1)))), z) for x in (lerp(-WIDE, WIDE, j / 30) for j in range(31))])
    front = [shaded(sheet('curtain', soot, rows, lambda i, j, p: (1, 1, 1), (0, -1, 0)), lambda co, n: mix(dim(COAL, 0.6), dim(VIOLET, 0.5), 0.45 * clamp(1 + n.y) ** 1.5))]

    def tongue(points, wide, thick, up):
        pts = even(points, 8)
        return shaded(limb('tongue', soot, pts, lambda t, a: (wide * (1 - t ** 1.5) * (1 + 0.25 * sin(t * 13 + pts[0].x)) + 0.01, thick * (1 - t) + 0.008), lambda t, a, p: (1, 1, 1), 5, ref=up),
                      lambda co, n: mix(velvet(co, n), COAL, 0.55))
    for x, long, bend in ((-4.7, 1.35, 0.25), (-3.7, 1.15, -0.30), (-2.6, 0.85, 0.35), (-1.3, 0.75, -0.25), (1.5, 0.80, 0.30), (2.7, 0.95, -0.25), (3.6, 1.30, 0.28), (4.75, 1.45, -0.22)):
        y = line(x) - 0.15
        end = max(-1.50, y - 0.35 - long)
        front.append(tongue([(x, y + 0.3, 0.05), (x + bend * 0.25, lerp(y, end, 0.35), 0.045), (x + bend * 0.15, lerp(y, end, 0.7), 0.035), (x + bend * 0.9, end, 0.02)], 0.34, 0.045, (1, 0, 0)))
    for s in (-1, 1):
        for z, long, bend in ((0.9, 1.25, 0.3), (2.35, 1.55, -0.25), (3.7, 1.10, 0.25)):
            front.append(tongue([(s * 5.15, 1.15, z), (s * 5.16, 1.15 - long * 0.4, z + bend * 0.6), (s * 5.17, 1.15 - long * 0.75, z - bend * 0.2), (s * 5.18, 1.15 - long * 1.15, z + bend * 0.5)], 0.22, 0.045, (0, 0, 1)))
    # embers, at the bottom of the deepest cracks you can look into
    solid = [o for v in lobes.values() for o in v] + front
    verts, faces = [], []
    for o in solid:
        k = len(verts)
        verts += [v.co.copy() for v in o.data.vertices]
        faces += [[i + k for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    eye_, holes = Vector((0.3, -8.0, 1.65)), []
    for _ in range(900):
        x, z = rnd.uniform(-4.4, 4.4), rnd.uniform(0.6, 4.2)
        way = (Vector((x, line(x), z)) - eye_).normalized()
        hit = tree.ray_cast(eye_, way)[0]
        if hit is not None:
            holes.append((hit.y - line(clamp(hit.x, -WIDE, WIDE)), hit - way * 0.05))
    deep = []
    for depth_, p in sorted(holes, key=lambda h: -h[0]):
        if len(deep) < 9 and all((p - q).length > 0.9 for q in deep):
            deep.append(p)
    embers_ = []
    for i, p in enumerate(deep):
        r = (0.036, 0.024, 0.030)[i % 3]
        embers_.append(ball('ember', glow, p, (r, r, r), 1))
        if i % 3 == 0:
            embers_.append(ball('ember', glow, p + Vector((0.10, 0, 0.07)), (r * 0.6,) * 3, 1))
    deep = embers_

    # ---- hands
    def hand(flip):
        """Along -Y, palm down, elbow at zero. Skin of soot, ash on the finger bones."""
        arm = limb('arm', soot, even([(0, 0.45, -0.06), (0.02, 0.10, 0.02), (0, -0.35, 0.0), (0, -0.74, 0.015), (0, -0.98, 0.0), (0, -1.10, -0.012)], 9), lambda t, a: (table([(0, 0.20), (0.35, 0.120), (0.62, 0.078), (0.76, 0.066), (0.90, 0.120), (1, 0.105)], t) * (1 + 0.10 * sin(3 * a + t * 9)), table([(0, 0.18), (0.35, 0.110), (0.62, 0.072), (0.76, 0.052), (0.90, 0.046), (1, 0.036)], t)), lambda t, a, p: (1, 1, 1), 8, caps=(False, True))
        fingers = []
        for x, long, fan in ((-0.082, 0.50, -0.30), (-0.030, 0.60, -0.09), (0.026, 0.58, 0.10), (0.078, 0.46, 0.30)):
            p = Vector((x, -1.05, 0.0))
            way = Vector((sin(fan), -cos(fan), 0))
            fingers.append(limb('finger', soot, [p, p + way * long * 0.20 + Vector((0, 0, 0.035)), p + way * long * 0.42 + Vector((0, 0, 0.055)), p + way * long * 0.64 + Vector((0, 0, 0.018)), p + way * long * 0.82 + Vector((0, 0, -0.055)), p + way * long * 0.95 + Vector((0, 0, -0.170))], lambda t, a: table([(0, 0.032), (0.2, 0.024), (0.4, 0.031), (0.6, 0.021), (0.8, 0.023), (1, 0.003)], t), lambda t, a, p: (1, 1, 1), 5))
        fingers.append(limb('thumb', soot, [(-0.085 * flip, -0.92, 0), (-0.17 * flip, -1.00, 0.02), (-0.225 * flip, -1.12, 0.005), (-0.235 * flip, -1.25, -0.06), (-0.215 * flip, -1.32, -0.13)], lambda t, a: table([(0, 0.036), (0.3, 0.028), (0.5, 0.032), (0.8, 0.020), (1, 0.003)], t), lambda t, a, p: (1, 1, 1), 5))
        rags = [plume([(0.10 * k, 0.05 - 0.18 * k * k, -0.05), (0.13 * k, -0.15, -0.20), (0.10 * k, -0.20, -0.42), (0.16 * k, -0.12, -0.60)], 0.055, 4, 6) for k in (-1, 1)]
        return [arm] + rags, fingers
    HANDS, ALONG = {}, {}
    for i, (x, z, out, size, turn, tilt, flip) in enumerate(((-1.15, 0.95, 0.95, 1.45, -14, -56, 1), (1.45, 1.70, 0.95, 1.40, 26, -36, -1), (-3.05, 2.15, 0.80, 1.30, -30, -28, 1), (3.35, 0.95, 0.80, 1.25, 20, -54, -1)), 1):
        arm, fingers = hand(flip)
        at = Vector((x, line(x) - out + 0.45, z))
        place_ = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Scale(size, 4)
        move(arm + fingers, place_)
        for o in arm + fingers:
            o.data.update()
            shaded(o, lambda co, n: mix(velvet(co, n), ASH, (0.36 * ease(noise.noise(co * 5), -0.2, 0.5) + 0.26) * ease((co - at).length, 0.45, 1.25)))
        HANDS[i] = at, place_ @ Vector((0, -1.05, 0)), arm, fingers
        ALONG[i] = (place_.to_3x3() @ Vector((0, -1, 0))).normalized()

    # ---- moths
    def moth(size):
        """Wings spread flat against the glass of the dark, a keyhole for the eye on each."""
        parts = []
        for s in (-1, 1):
            for kind in (0, 1):
                rows = []
                for i in range(5):
                    r = 0.04 + 0.96 * i / 4
                    row = []
                    for j in range(8):
                        q = j / 7
                        a = lerp(0.80, -0.34, q) if kind == 0 else lerp(-0.30, -1.36, q)
                        far = (1.12 - 0.42 * q ** 0.8 + 0.06 * sin(q * math.pi)) if kind == 0 else (0.58 + 0.12 * sin(q * math.pi) - 0.02 * q)
                        edge = 1 - 0.035 * (j % 2) * (i == 4) - 0.12 * rnd.random() * (i == 4 and j in (3, 5))
                        d = r * far * edge
                        row.append((s * (0.05 + cos(a) * d), -0.05 * (kind == 0) - 0.22 * r * r + 0.025 * (j % 2) * r, 0.05 + sin(a) * d - 0.08 * kind))
                    rows.append(row)
                eye = Vector((s * 0.60, 0, 0.20)) if kind == 0 else Vector((s * 0.33, 0, -0.33))

                def shade(i, j, p, kind=kind, eye=eye):
                    c = mix(SMOKE, ASH, 0.24 + 0.7 * noise.fractal(p * 4, 1, 2, 2) - 0.22 * (j % 2) + 0.30 * bell(i / 4 - 0.5, 0.08))
                    c = mix(c, COAL, 0.75 * bell(i / 4 - 0.75, 0.10))
                    c = mix(c, VIOLET, 0.28 * (i == 4))
                    return c
                parts.append(sheet('wing', soot, rows, shade, (0, -1, 0)))
                k = 0.20 if kind == 0 else 0.13
                y = -0.05 * (kind == 0) - 0.22 * ((eye.length) / 1.0) ** 2 - 0.075
                spot = paint(lathe('spot', soot, [(1, 0), (0.78, 0.10), (0.62, 0.12), (0, 0.12)], 11), lambda co, n: COAL if math.hypot(co.x, co.y) > 0.9 else dim(ASH, 0.95) if math.hypot(co.x, co.y) > 0.7 else dim(ASH, 0.50))
                parts.append(place(spot, (eye.x, y, eye.z), (90, 0, 0), (k * 0.80, k, k * 0.35)))
                parts.append(sheet('hole', soot, [[(eye.x - w * k, y - 0.05 * k - 0.006, eye.z + h * k), (eye.x + w * k, y - 0.05 * k - 0.006, eye.z + h * k)] for h, w in ((0.62, 0.10), (0.50, 0.30), (0.25, 0.36), (0.05, 0.20), (-0.60, 0.34))], lambda i, j, p: (0.0004, 0.0003, 0.0005), (0, -1, 0)))
        parts.append(limb('body', soot, [(0, -0.08, 0.32), (0, -0.13, 0.26), (0, -0.16, 0.12), (0, -0.15, -0.04), (0, -0.14, -0.22), (0, -0.10, -0.42), (0, -0.06, -0.56)], lambda t, a: table([(0, 0.06), (0.15, 0.115), (0.35, 0.155), (0.5, 0.115), (0.65, 0.130), (1, 0.02)], t), lambda t, a, p: mix(SMOKE, ASH, 0.45 * (round(t * 6) % 2)), 7, caps=(True, True)))
        fur_ = []
        for k in range(15):
            a, z = rnd.uniform(-2.6, -0.5), rnd.uniform(-0.05, 0.27)
            fur_.append(((cos(a) * 0.12, -0.14 + sin(a) * 0.11, z), Vector((cos(a), sin(a) * 0.6, 0.5)) * rnd.uniform(0.08, 0.14), 0.022))
        parts.append(spikes('ruff', soot, fur_, SMOKE, ASH))
        for s in (-1, 1):
            parts.append(limb('feeler', soot, [(0.03 * s, -0.12, 0.32), (0.12 * s, -0.17, 0.48), (0.26 * s, -0.18, 0.60), (0.42 * s, -0.15, 0.62)], lambda t, a: (0.030 * sin(math.pi * clamp(t + 0.12)) + 0.004, 0.006), lambda t, a, p: ASH, 4, ref=(0, 0, 1)))
        return move(parts, Matrix.Scale(size, 4))
    MOTHS = {}
    for i, (x, z, out, size, roll, yaw) in enumerate(((-0.35, 3.05, 1.12, 1.25, 9, -6), (-3.55, 1.65, 0.95, 0.95, -24, -18), (3.10, 3.05, 1.00, 1.02, 19, 20)), 1):
        at = Vector((x, line(x) - out, z))
        MOTHS[i] = at, move(moth(size), Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'Y'))

    solid = [o for v in lobes.values() for o in v] + front + [o for h in HANDS.values() for part in h[2:] for o in part] + [o for m in MOTHS.values() for o in m[1]]
    bake_ao(solid, 14, 0.55, 0.22, 1.1)
    print('SIZE', {k: count(v) for k, v in (('lobes', [o for v in lobes.values() for o in v]), ('front', front + deep), ('hands', [o for h in HANDS.values() for part in h[2:] for o in part]), ('moths', [o for m in MOTHS.values() for o in m[1]]))})
    node('front', (0, 0, 0), front + deep)
    CENTRE = {}
    for i, spec in enumerate(LOBES, 1):
        CENTRE[i] = Vector((spec[0], line(spec[0]) + 0.2, spec[1]))
        node(f'lobe_{i}', CENTRE[i], lobes[i] + embers[i])
    for i, (at, knuckles, arm, fingers) in HANDS.items():
        node(f'hand_{i}', at, arm)
        node(f'hand_{i}_fingers', knuckles, fingers, f'hand_{i}')
    for i, (at, meshes) in MOTHS.items():
        node(f'moth_{i}', at, meshes)

    # ---- movement
    def roll(a):
        pose = {'front': {'l': (0, 0.05 * sin(a), 0)}}
        for i, c in CENTRE.items():
            b = a + i * 2.4
            low = c.z < 1.5
            pose[f'lobe_{i}'] = {'l': (0.05 * sin(b + 1), -0.10 + 0.24 * sin(b), 0.05 * sin(2 * b) * (0.4 if low else 1) + 0.02 * low), 'r': (4.5 * cos(b), 5.0 * sin(b + 0.7) * (0.5 if low else 1) * (1 if i % 2 else -1), 2.5 * sin(b)),
                                 's': (1 + 0.035 * sin(b + 0.5), 1 + 0.14 * sin(b), 1 + (0.03 if not low else 0.012) * sin(b + 2))}
        for i in HANDS:
            b = a + (0.0, 2.6, 4.4, 1.3)[i - 1]
            out = sin(b)
            far = 0.52 - 0.60 * out - 0.07 * sin(2 * b)  # how deep it has sunk back
            l = Vector((-ALONG[i].x * 0.4 * far + 0.05 * sin(b + 1), far * 0.92, -0.26 * far))
            pose[f'hand_{i}'] = {'l': tuple(l), 'r': (7 * sin(b - 0.8), 6 * sin(b + 0.9), 7 * sin(2 * b))}
            pose[f'hand_{i}_fingers'] = {'r': (12 + 26 * sin(b - 1.0) + 7 * sin(3 * b), 0, 6 * sin(2 * b))}  # they open while it reaches and close on nothing
        for i in MOTHS:
            b = a + (0.6, 3.0, 4.9)[i - 1]
            flap = 0.5 + 0.5 * sin(a * (5, 6, 7)[i - 1] + i)
            pose[f'moth_{i}'] = {'l': (0.10 * sin(b + 2), 0.36 - 0.44 * sin(b), 0.10 * sin(2 * b)), 'r': (6 * sin(b), 6 * sin(b + 1.2), 8 * sin(2 * b)), 's': (1 - 0.30 * flap, 1 + 0.7 * flap, 1)}
        return pose

    def clips(stage):
        play(stage, 'roll', 120, lambda u, t, angles: roll(u * TAU))
        still = roll(0.0)

        def recoil(u, t, angles):
            """A flame: the middle is gone at once, the sides fold after it, then it hangs back, trembling."""
            pose = {}

            def give(d):
                k = ease(t, 0.02 + 0.045 * d, 0.24 + 0.05 * d)
                back = 0.22 * ease(t, 0.36, 0.80)
                return k * (1 - back) + 0.10 * sin(math.pi * clamp((t - 0.24 - 0.05 * d) / 0.2)) * k
            for name, rest in still.items():
                p = {'l': Vector(rest.get('l', (0, 0, 0))), 'r': Vector(rest.get('r', (0, 0, 0))), 's': Vector(rest.get('s', (1, 1, 1)))}
                if name.startswith('lobe'):
                    c = CENTRE[int(name[5:])]
                    d = abs(c.x) / 1.9
                    k = give(d)
                    near = math.exp(-(c.x / 2.6) ** 2)
                    side = clamp(c.x / 1.5, -1, 1)
                    up = clamp((c.z - 1.6) / 1.2, -0.25, 1)
                    p['l'] += Vector((0.42 * side * near, 0.30 + 0.95 * near, 0.28 * up * near)) * k
                    p['r'] += Vector((-26 * up * near, 14 * side * (0.15 + near), -34 * side * (0.15 + near))) * k
                    p['s'] = Vector((p['s'].x * (1 - 0.16 * near * k), p['s'].y * (1 - 0.35 * near * k), p['s'].z * (1 - 0.12 * near * k)))
                elif name == 'front':
                    p['l'] += Vector((0, 0.30, 0)) * give(0.6)
                elif 'fingers' in name:
                    p['r'] += Vector((78, 0, 0)) * ease(t, 0.0, 0.14)
                elif name.startswith('hand'):
                    c = HANDS[int(name[5:])][0]
                    k = ease(t, 0.0, 0.20 + 0.03 * abs(c.x))
                    p['l'] += Vector((0.10 * math.copysign(1, c.x), 1.45 - p['l'].y, 0.05 - p['l'].z)) * k
                    p['r'] += Vector((-32 * sin(math.pi * clamp(t / 0.22)), 0, -20 * math.copysign(1, c.x) * k))
                elif name.startswith('moth'):
                    k = ease(t, 0.0, 0.24)
                    p['l'] += Vector((0, 1.05, 0.15)) * k
                    p['s'] = Vector((lerp(p['s'].x, 0.30, k), p['s'].y, lerp(1, 0.85, k)))
                shiver = 0.9 * ease(t, 0.2, 0.3) * (1 - ease(t, 0.55, 0.8))
                p['r'] += Vector((sin(t * 75 + len(name)), sin(t * 61 + 2), 0)) * shiver
                pose[name] = {q: tuple(v) for q, v in p.items()}
            return pose
        play(stage, 'recoil', 24, recoil)
    return clips


# ================================================================ out of the door
def export(name, clips):
    """The same GLB settings as hotel_kit.finish, without its pictures."""
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            paint(obj)
        if 'hinge' in obj:
            del obj['hinge']
    for obj in bpy.data.objects:
        if obj.type == 'EMPTY' and obj.name in HINGE:
            print('NODE', obj.name, '<', obj.parent.name if obj.parent else '-', [round(x, 3) for x in HINGE[obj.name][0]], [count([c]) for c in obj.children if c.type == 'MESH'])
    moves.CREATURES[name] = (clips, 'float')
    made = moves.animate(name)
    bpy.context.scene.frame_set(0)
    os.makedirs(MODELS, exist_ok=True)
    path = os.path.join(MODELS, f'{name}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False,
                              export_morph=False, export_extras=False, export_cameras=False, export_lights=False,
                              export_optimize_animation_keep_anim_object=True)  # or a part that keeps still away from its resting place would jump back to it
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    print(f'MODEL {name}: {count(meshes)} triangles, about {sum(len(o.data.materials) for o in meshes)} draw calls, {os.path.getsize(path) // 1024} KB, clips: {", ".join(made)}')


# Where to stand to look at each of them. `k` is its size: lamps move away and grow with it.
LOOKS = {
    'timothy': dict(k=0.12, views=[((0.10, -0.30, 0.12), (0, 0, 0.028), 50), ((0.20, -0.18, 0.16), (0, 0, 0.028), 50), ((0.02, 0.16, 0.27), (0, 0.0, 0.03), 50), ((0.05, -0.20, 0.07), (0, -0.02, 0.032), 50)],
                    moves=[('sit', 48, (0.12, -0.30, 0.15), (0, 0, 0.03), 50), ('jump', 14, (0.95, -0.95, 0.42), (0, -0.37, 0.29), 46), ('hang', 15, (0.0, -1.05, 0.58), (0, -0.75, 0.560), 40), ('drop', 15, (0.72, -1.55, 0.40), (0, -0.72, 0.30), 44)]),
    'dupe': dict(k=1.45, views=[((0.0, -3.1, 1.62), (0, 0, 1.45), 30), ((1.7, -2.4, 1.62), (0, 0.1, 1.40), 32), ((-0.6, -1.5, 1.6), (0, 0.2, 1.50), 30), ((0.0, -3.1, 1.62), (0, 0, 1.45), 30)],
                 moves=[('wait', 60, (0.0, -2.6, 1.62), (0, 0, 1.45), 26), ('bite', 24, (0.35, -2.7, 1.62), (0, 0, 1.40), 25), ('retreat', 27, (0.0, -2.6, 1.62), (0, 0, 1.45), 26)]),
    'hide': dict(k=0.42, views=[((0, -0.12, 0.0), (0, 1, 0.0), 24), ((0.42, -0.50, 0.12), (0, 0.55, 0), 34), ((0, -0.02, -0.02), (0, 0.55, -0.02), 40), ((0, -0.12, 0.0), (0, 1, 0.0), 24)],
                 moves=[('creep', 90, (0, 0, 0), (0, 1, 0), 21), ('shove', 15, (0, 0, 0), (0, 1, 0), 21)]),
    'gloam': dict(k=3.4, views=[((0.6, -9.0, 1.65), (0, 0, 2.25), 28), ((-3.6, -6.0, 1.65), (0.4, 0, 2.1), 24), ((-1.0, -4.2, 1.65), (-1.0, 0, 1.95), 28), ((0.6, -9.0, 1.65), (0, 0, 2.25), 28)],
                  moves=[('roll', 120, (0.6, -8.4, 1.65), (0, 0, 2.25), 26), ('recoil', 24, (0.6, -8.4, 1.65), (0, 0, 2.25), 26)]),
}


def pictures(name, wanted):
    scene = bpy.context.scene
    os.makedirs(FOLDER, exist_ok=True)
    for mat in list(bpy.data.materials):  # show the vertex colours, which the exporter handles by itself
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes['Principled BSDF']
        blend, col = nodes.new('ShaderNodeMix'), nodes.new('ShaderNodeVertexColor')
        blend.data_type, blend.blend_type = 'RGBA', 'MULTIPLY'
        blend.inputs['Factor'].default_value = 1
        blend.inputs[6].default_value = shader.inputs['Base Color'].default_value
        col.layer_name = 'Col'
        links.new(col.outputs['Color'], blend.inputs[7])
        links.new(blend.outputs[2], shader.inputs['Base Color'])
        if mat.name.startswith('glow'):
            shader.inputs['Emission Strength'].default_value = 1.6
    look = LOOKS[name]
    k, lamps = look['k'], []

    def lamp(loc, color, energy, radius):
        data = bpy.data.lights.new('lamp', 'POINT')
        data.color, data.energy, data.shadow_soft_size = srgb(color), energy, radius
        obj = bpy.data.objects.new('lamp', data)
        obj.location = loc
        scene.collection.objects.link(obj)
        lamps.append(obj)
    if name == 'hide':  # a slit of corridor light through the wardrobe doors behind you, and your own lighter
        lamp((0.12, -0.35, 0.42), '#ffb070', 11, 0.03)
        lamp((-0.55, -0.20, 0.05), '#ffc08a', 5, 0.03)
        lamp((0.6, 1.9, 0.9), '#7f98ff', 14, 0.10)
    elif name == 'gloam':
        for x, y in ((4.6, -3.2), (-4.6, -5.0), (4.6, -7.5), (-4.6, -9.0)):
            lamp((x, y, 2.6), '#ffc890', 420, 0.12)
        lamp((0.9, -8.2, 1.4), '#ffb878', 260, 0.05)
    else:
        lamp((1.3 * k, -2.3 * k, 1.7 * k), '#ffb878', 170 * k * k, 0.08 * k)
        lamp((-1.7 * k, -1.6 * k, 1.9 * k), '#ffb878', 100 * k * k, 0.08 * k)
        if name == 'timothy':
            lamp((0.8 * k, 1.9 * k, 2.4 * k), '#7f98ff', 90 * k * k, 0.2 * k)
            lamp((0.35, -1.45, 0.80), '#ffb878', 5, 0.02)
    if name != 'hide':
        plain = bpy.data.materials.new('floor')
        plain.use_nodes = True
        shader = plain.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (*srgb('#5a3626' if name == 'timothy' else '#3a2a26'), 1)
        shader.inputs['Roughness'].default_value = 0.8
        if name == 'dupe':
            stage = [box('floor', plain, (9, 6, 0.02), (0, -3.0, -0.0105)), box('wall', plain, (3, 0.2, 5), (-2.5, -0.1 + 0.2, 2.5)), box('wall', plain, (3, 0.2, 5), (2.5, 0.1, 2.5)), box('wall', plain, (2, 0.2, 2.1), (0, 0.1, 3.95))]
        elif name == 'gloam':
            stage = [box('floor', plain, (10.5, 26, 0.02), (0, -6, -0.0105)), box('wall', plain, (0.1, 26, 4.8), (-5.3, -6, 2.4)), box('wall', plain, (0.1, 26, 4.8), (5.3, -6, 2.4)), box('ceiling', plain, (10.5, 26, 0.1), (0, -6, 4.86))]
        else:
            stage = [box('floor', plain, (40 * k, 40 * k, 0.02), (0, 0, -0.0105))]
        for o in stage:
            paint(o)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1) if name != 'hide' else (0.0008, 0.0007, 0.0008, 1)
    scene.world = world
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.clip_start = 0.01
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'AgX'
    shot = os.path.join(FOLDER, f'_small_{name}.png')

    def picture(eye, target, lens, wide, high, samples):
        camera.location, camera.data.lens = eye, lens
        camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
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

    def save(rows, label):
        image = np.concatenate([np.concatenate(row, axis=1) for row in rows[::-1]], axis=0)
        out = bpy.data.images.new(label, image.shape[1], image.shape[0])
        out.pixels.foreach_set(image.ravel())
        out.filepath_raw = os.path.join(FOLDER, f'small-{name}-{label}.png')
        out.file_format = 'PNG'
        out.save()
        print('PICTURE', out.filepath_raw)
        bpy.data.images.remove(out)
    marks = {m.name: m.frame for m in scene.timeline_markers}
    if 'views' in wanted:
        first = look['moves'][0]
        scene.frame_set(marks[first[0]] + (10 if name != 'hide' else 90))
        tiles = [picture(*v, 620, 620 if name != 'gloam' else 440, 12) for v in look['views'][:3]]
        power = [l.data.energy for l in lamps]
        for l in lamps:
            l.data.energy *= 0.02 if name == 'gloam' else 0.012
        sky.inputs[0].default_value = (0.0022, 0.0022, 0.0030, 1)
        scene.frame_set(scene.frame_current + (20 if name == 'dupe' else 0))
        tiles.append(picture(*look['views'][3], 620, 620 if name != 'gloam' else 440, 12))
        for l, e in zip(lamps, power):
            l.data.energy = e
        sky.inputs[0].default_value = (0.012, 0.010, 0.011, 1) if name != 'hide' else (0.0008, 0.0007, 0.0008, 1)
        save([tiles[:2], tiles[2:]], 'views')
    if 'moves' in wanted or 'quick' in wanted:
        if 'quick' in wanted:
            scene.render.engine = 'BLENDER_WORKBENCH'
            scene.view_settings.view_transform = 'Standard'
            shading = scene.display.shading
            shading.light, shading.color_type, shading.show_shadows = 'STUDIO', 'VERTEX', False
        rows = []
        for clip, frames, eye, target, lens in look['moves']:
            last = frames * (7 / 8 if clip in ('sit', 'hang', 'wait', 'roll') else 1)
            tiles = []
            for i in range(8):
                scene.frame_set(marks[clip] + round(last * i / 7))
                tiles.append(picture(eye, target, lens, 320, 320 if name != 'gloam' else 230, 5))
            rows += [tiles[:4], tiles[4:]]
        save(rows, 'moves')
        scene.render.engine = 'BLENDER_EEVEE'
        scene.view_settings.view_transform = 'AgX'
    scene.frame_set(1)


def assemble():
    """One file, four scenes: pick one at the top right of Blender and press Space."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty = bpy.context.scene
    for name in MAKERS:
        path = os.path.join(PARTS, f'{name}.blend')
        if os.path.exists(path):
            with bpy.data.libraries.load(path) as (source, target):
                target.scenes = source.scenes
            for scene in target.scenes:
                scene.name = name
    if len(bpy.data.scenes) > 1:
        bpy.context.window.scene = bpy.data.scenes[next(n for n in MAKERS if n in bpy.data.scenes)] if bpy.context.window else None
        bpy.data.scenes.remove(empty)
    bpy.context.preferences.filepaths.save_version = 0
    out = os.path.join(HERE, 'scenes', 'small_ones.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SCENES', [s.name for s in bpy.data.scenes], os.path.getsize(out) // 1024, 'KB')


MAKERS = {'timothy': timothy, 'dupe': dupe, 'hide': hide, 'gloam': gloam}
if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = [n for n in MAKERS if n in asked] or ([] if asked == ['assemble'] else list(MAKERS))
    wanted = [w for w in asked if w in ('views', 'moves', 'quick', 'none')] or ['views', 'moves']
    os.makedirs(PARTS, exist_ok=True)
    for creature in names:
        export(creature, MAKERS[creature]())
        if 'none' not in wanted:
            pictures(creature, wanted)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.context.scene.name = creature
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PARTS, f'{creature}.blend'), compress=True)
    if 'assemble' in asked or len(names) == len(MAKERS):
        assemble()
