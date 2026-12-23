"""The tools for shaping and moving that most residents share, and one resident of its own, original to this hotel:

    gloam    the dark itself, rolling down the hallway

The other three that once stood here were made anew, each in a script of its own: timothy.glb in thimble.py, dupe.glb in
miscount.py, hide.glb in lodger.py. Asking for them by their old names runs those. As they were: small_ones_before_trades.py.

    blender --background --factory-startup --python blender/small_ones.py -- [names] [pictures]

`names`: gloam (default), timothy, dupe, hide. `pictures`: views, moves, quick (plain grey movement pictures) or none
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


MAKERS = {'gloam': gloam}
ELSEWHERE = {'timothy': 'thimble.py', 'dupe': 'miscount.py', 'hide': 'lodger.py'}
if __name__ == '__main__':
    asked = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for name in [n for n in ELSEWHERE if n in asked]:
        import runpy
        sys.argv = [sys.argv[0], '--', 'make', 'check', 'pictures']
        runpy.run_path(os.path.join(HERE, ELSEWHERE[name]), run_name='__main__')
    names = [n for n in MAKERS if n in asked] or ([] if asked == ['assemble'] or any(n in asked for n in ELSEWHERE) else list(MAKERS))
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
