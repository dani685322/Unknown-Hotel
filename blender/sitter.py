"""The Sitter: the lady of an old oil portrait who has stepped out of her frame. She is made of paint (raised strokes, craquelure,
runs and drips) and still carries the lower corner and one side of the gilt frame on her shoulders like a yoke.
An original character of this hotel. Also writes sitter_frame.glb, the empty frame she came from.

She never walks: the game moves her while nobody looks and picks one of four held poses. Hands and skirt exist twice
(relaxed / clawing, standing / striding); each clip shows one of them and shrinks the other to nothing."""
import json
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *
from mathutils import Euler
from mathutils.geometry import delaunay_2d_cdt

SEED = 23
start(SEED)
R = random.Random(SEED)


# ================================================================ small tools
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def ease(x, low, high):
    t = clamp((x - low) / (high - low))
    return t * t * (3 - 2 * t)


def bump(d, width):
    return math.exp(-(d / width) ** 2)


def mix(a, b, t):
    t = clamp(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def dim(c, k):
    return tuple(x * k for x in c)


def ramp(colors, t):
    """Smooth walk through a list of colours, t from 0 to 1."""
    t = clamp(t) * (len(colors) - 1)
    i = min(int(t), len(colors) - 2)
    return mix(colors[i], colors[i + 1], t - i)


def table(rows, x):
    """Smooth (Catmull-Rom) lookup in rows of (x, a, b, ...)."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for i, (low, high) in enumerate(zip(rows, rows[1:])):
        if x <= high[0]:
            t = (x - low[0]) / (high[0] - low[0])
            before, after = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 2)]
            out = []
            for k in range(1, len(low)):
                span = high[0] - low[0]
                m0 = (high[k] - before[k]) / max(1e-9, high[0] - before[0]) * span
                m1 = (after[k] - low[k]) / max(1e-9, after[0] - low[0]) * span
                out.append((2 * t ** 3 - 3 * t * t + 1) * low[k] + (t ** 3 - 2 * t * t + t) * m0 + (3 * t * t - 2 * t ** 3) * high[k] + (t ** 3 - t * t) * m1)
            return tuple(out)
    return rows[-1][1:]


# ================================================================ colours: every painted thing shares one white material
GREENS = [srgb(c) for c in ('#0a1b15', '#164030', '#2a6a50', '#4a9371', '#93c49c')]
UNDER = srgb('#3a2417')                                             # the brown ground that shows where the paint is thin
SKINS = [srgb(c) for c in ('#5c3a2a', '#a8775a', '#e2b892', '#f6dcbc', '#fff4e2')]
HAIRS = [srgb(c) for c in ('#120a07', '#2e170e', '#5c301a', '#9a5a2e')]
ROSE, LIP, LIPDARK = srgb('#d0705c'), srgb('#b8403a'), srgb('#6e1c20')
LACE, INK, CRACKLE = srgb('#d8cdb0'), srgb('#0d0807'), srgb('#4a2c1f')
GOLDS = [srgb(c) for c in ('#2a1508', '#7d5220', '#dcab4c', '#ffe9a6')]
BOLE = srgb('#7c2718')                                              # red clay under the gold leaf


def materials():
    global OIL, GILT, VOID, GLOW
    OIL = material('oil', '#ffffff', 0.56)
    GILT = material('gilt', '#ffffff', 0.36, 0.45)
    VOID = material('void', '#020102', 1.0)
    GLOW = material('glow-varnish', '#e9dcb8', 0.2, emit='#c4aa72')


materials()


# ================================================================ meshes with their own colours
class Clay:
    """Collects vertices, faces and colours, then becomes one object."""

    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def put(self, verts, faces, colors, toward=None):
        """`toward` is a direction (or one per face) the faces must look at; the whole patch is flipped if it does not."""
        base = len(self.v)
        if toward is not None:
            score = 0
            for i, f in enumerate(faces):
                a, b, c = (Vector(verts[k]) for k in f[:3])
                score += (b - a).cross(c - a).dot(toward[i] if isinstance(toward, list) else toward)
            if score < 0:
                faces = [tuple(reversed(f)) for f in faces]
        self.v += [Vector(p) for p in verts]
        self.f += [tuple(i + base for i in f) for f in faces]
        self.c += list(colors)
        return self

    def object(self, name, mat=None, smooth=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in self.v], [], self.f)
        mesh.materials.append(mat or OIL)
        mesh.polygons.foreach_set('use_smooth', [smooth] * len(mesh.polygons))
        layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', [x for c in self.c for x in (*c, 1.0)])
        mesh.color_attributes.active_color = layer
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Surf:
    """A surface p(u, v) with a normal that looks along out(p)."""

    def __init__(self, p, out, du=0.004, dv=0.004):
        self.p, self.out, self.du, self.dv = p, out, du, dv

    def frame(self, u, v):
        a = self.p(u + self.du, v) - self.p(u - self.du, v)
        b = self.p(u, v + self.dv) - self.p(u, v - self.dv)
        n = a.cross(b)
        n = n.normalized() if n.length > 1e-12 else Vector((0, -1, 0))
        here = self.p(u, v)
        if n.dot(self.out(here)) < 0:
            n = -n
        return here, n, max(1e-4, a.length / (2 * self.du)), max(1e-4, b.length / (2 * self.dv))


def sheet(clay, surf, us, vs, color, closed=False):
    verts, colors, faces, toward = [], [], [], []
    for u in us:
        for v in vs:
            p = surf.p(u, v)
            verts.append(p)
            colors.append(color(u, v, p))
    n, m = len(us), len(vs)
    for i in range(n if closed else n - 1):
        for j in range(m - 1):
            k = (i + 1) % n
            f = (i * m + j, k * m + j, k * m + j + 1, i * m + j + 1)
            faces.append(f)
            toward.append(surf.out((verts[f[0]] + verts[f[2]]) / 2))
    clay.put(verts, faces, colors, toward)


def dab(clay, surf, path, width, color, lift=0.005, segs=3, blunt=0.72, tail=0.62, sink=0.0016, rag=0.34):
    """One loaded brush stroke lying on a surface: two bristle ridges, sunken edges, a thick start and a dragged end."""
    pts = curve([(u, v, 0) for u, v in path], 6)
    rows, normals = [], []
    streak = [R.uniform(0.80, 1.0), R.uniform(1.0, 1.3), R.uniform(0.78, 1.05), R.uniform(0.75, 0.95)]
    high = (0, R.uniform(0.75, 1.1), R.uniform(0.45, 0.9), 0)
    colors = []
    for i in range(segs + 1):
        t = i / segs
        x = t * (len(pts) - 1)
        k = min(int(x), len(pts) - 2)
        at, along = pts[k].lerp(pts[k + 1], x - k), (pts[min(k + 2, len(pts) - 1)] - pts[max(0, k - 1)]) * ((len(pts) - 1) / segs / (min(k + 2, len(pts) - 1) - max(0, k - 1)))
        here, n, mu, mv = surf.frame(at.x, at.y)
        way = Vector((along.x * mu, along.y * mv)).normalized()
        w = width * 0.5 * lerp(blunt, 1, min(1, t * 3)) * lerp(1, tail, max(0, t - 0.55) / 0.45)
        load = lift * (0.45 if i == 0 else 1.15 - 0.55 * t) * (0.25 if i == segs else 1)
        row = []
        for q, (off, h) in enumerate(zip((-1, -0.38, 0.34, 1), high)):
            off = off * w * R.uniform(0.9, 1.1)
            slip = R.uniform(-rag, rag) if i in (0, segs) else 0  # the bristles do not all lift off together
            p = surf.p(at.x - way.y * off / mu + along.x * slip, at.y + way.x * off / mv + along.y * slip)
            row.append(p + n * (h * load if h else -sink))
            colors.append(dim(color, streak[q] * (1.12 - 0.3 * t)))
        rows.append(row)
        normals.append(n)
    faces, toward = [], []
    for i in range(segs):
        for q in range(3):
            faces.append((i * 4 + q, i * 4 + q + 1, i * 4 + q + 5, i * 4 + q + 4))
            toward.append(normals[i])
    clay.put([p for row in rows for p in row], faces, colors, toward)


def pipe(clay, points, size, color, sides=5):
    """A thin round run of paint, a cord or a strand. size(t) and color(t) or constants. Closed at both ends."""
    pts = [Vector(p) for p in points]
    verts, colors, side = [], [], None
    for i, p in enumerate(pts):
        t = i / (len(pts) - 1)
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
        up = along.cross(side)
        r = size(t) if callable(size) else size
        for k in range(sides):
            a = k / sides * math.tau
            verts.append(p + (side * math.cos(a) + up * math.sin(a)) * r)
            colors.append(color(t) if callable(color) else color)
    faces, toward = [], []
    for i in range(len(pts) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            faces.append((i * sides + k, i * sides + j, (i + 1) * sides + j, (i + 1) * sides + k))
            toward.append((verts[i * sides + k] + verts[i * sides + j]) / 2 - pts[i])
    faces += [tuple(range(sides))[::-1], tuple(range((len(pts) - 1) * sides, len(pts) * sides))]
    toward += [pts[0] - pts[1], pts[-1] - pts[-2]]
    clay.put(verts, faces, colors, toward)


def drip(clay, top, length, thick, color, sides=5, sway=(0, 0)):
    """Wet paint about to fall: a broad root, a thin neck, a heavy bead."""
    shape = ((0, 0.95), (0.20, 0.72), (0.48, 0.50), (0.72, 0.62), (0.88, 0.95), (0.97, 0.62), (1, 0.12))
    top = Vector(top)
    pts = [top + Vector((sway[0] * t * t, sway[1] * t * t, -length * t)) for t, _ in shape]
    sizes = [thick * r for _, r in shape]
    pipe(clay, pts, lambda t: sizes[round(t * (len(sizes) - 1))], lambda t: dim(color, 0.8 + 0.5 * ease(t, 0.5, 0.85)), sides)


def blob(clay, at, rx, ry, color, high=0.006, sides=11):
    """A flat wet spot on the floor."""
    at = Vector(at)
    verts, colors = [at + Vector((0, 0, high))], [dim(color, 1.2)]
    wild = [R.uniform(0.72, 1.18) for _ in range(sides)]
    for ring, z in ((0.72, high * 0.8), (1.0, 0.0006)):
        for k in range(sides):
            a = k / sides * math.tau
            verts.append(at + Vector((math.cos(a) * rx * ring * wild[k], math.sin(a) * ry * ring * wild[k], z)))
            colors.append(dim(color, 0.95 if ring < 1 else 0.7))
    faces = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)]
    faces += [(1 + k, 1 + sides + k, 1 + sides + (k + 1) % sides, 1 + (k + 1) % sides) for k in range(sides)]
    clay.put(verts, faces, colors, Vector((0, 0, 1)))


def bake(targets, blockers, rays=18, reach=0.35, floor=0.2, power=1.15):
    """Like the kit's bake_ao, but only `targets` are darkened: the spare hands and skirt must not shade the others."""
    verts, faces = [], []
    for obj in blockers:
        base = len(verts)
        verts += [v.co.copy() for v in obj.data.vertices]
        faces += [[i + base for i in p.vertices] for p in obj.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    golden = math.pi * (3 - math.sqrt(5))
    dirs = [Vector((math.cos(i * golden) * math.sqrt(1 - z * z), math.sin(i * golden) * math.sqrt(1 - z * z), z)) for i, z in ((i, (i + 0.5) / rays) for i in range(rays))]

    def shade(co, normal):
        if normal.length < 0.5:
            return 1.0
        turn, sky = normal.to_track_quat('Z', 'X'), 0.0
        for d in dirs:
            hit = tree.ray_cast(co + normal * 0.004, turn @ d, reach)[3]
            sky += 1.0 if hit is None else hit / reach
        return floor + (1 - floor) * (sky / rays) ** power
    for obj in targets:
        if not any(m.name.startswith('glow') or m.name == 'void' for m in obj.data.materials):
            paint(obj, shade)


# ================================================================ the gown
WAIST, LOBES = 1.37, 13
SKIRT = [(0, .098, .106, .086), (.05, .120, .128, .150), (.12, .140, .146, .222), (.26, .152, .160, .250), (.50, .172, .186, .262), (.76, .206, .230, .300), (1, .258, .290, .372)]
lobe_at = [math.tau * (i + R.uniform(-0.2, 0.2)) / LOBES for i in range(LOBES)]
lobe_big = [R.uniform(0.65, 1.25) for _ in range(LOBES)]


def around(u):
    """Lobe number to angle: 0 is the front, positive toward +X. Every whole number is the bottom of a fold."""
    i = math.floor(u)
    a = lobe_at[i % LOBES] + math.tau * (i // LOBES)
    b = lobe_at[(i + 1) % LOBES] + math.tau * ((i + 1) // LOBES)
    return lerp(a, b, u - i)


def fold(u):
    """0 in the valley, 1 on the ridge."""
    return abs(math.sin(math.pi * u)) ** 0.72


def wide(a, t):
    front, side, back = table(SKIRT, t)
    c = math.cos(a)
    return side + ((front - side) * c ** 1.6 if c > 0 else (back - side) * (-c) ** 1.3)


def hem(u):
    return 0.098 + 0.055 * noise.noise(Vector((math.cos(around(u)) * 3, math.sin(around(u)) * 3, 4)))


def gown(u, t):
    a = around(u) + 0.10 * t * math.sin(u * 1.7)
    r = wide(a, t) + lerp(0.002, 0.052, clamp(t) ** 1.1) * lobe_big[int(math.floor(u)) % LOBES] * (fold(u) - 0.5)
    r += 0.006 * math.sin(t * 17 + u * 2.4) * t + 0.0085 * ease(t, 0.05, 0.3) * noise.noise(Vector((u * 5.0, t * 3.0, 7.0)))  # bristle ridges
    return Vector((math.sin(a) * r, -math.cos(a) * r, lerp(WAIST, hem(u), t)))


def stride(p):
    """The same gown in the middle of a step: one knee drives the cloth forward, the other side trails behind."""
    h = 1 - p.z / WAIST
    front, right = ease(-p.y, -0.20, 0.17), ease(p.x, -0.14, 0.12)
    push = front * right * (0.20 * ease(h, 0.10, 0.55) + 0.05 * h) + 0.075 * front * bump(h - 0.44, 0.15) * bump(p.x - 0.075, 0.085)
    drag = (1 - front) * 0.16 * h * h + front * (1 - right) * 0.07 * h
    return p + Vector((0.02 * front * right * h, -push + drag, 0))


def out_of_axis(p):
    return Vector((p.x, p.y, 0.05))


def touch(col, along, seed=0.0):
    """Every stroke of the brush came out of the pot a little different: a random tone for a patch a few rows long."""
    col = math.floor(col + 0.5)
    first = noise.cell(Vector((col + 0.5, 0.5, seed + 0.5)))
    return noise.cell(Vector((col + 0.5, math.floor(along + first * 3) + 0.5, seed + 2.5))) - 0.5


def green(value, p, seed=0.0):
    """Paint laid on in strokes that follow the fall of the cloth; the brown ground shows where the brush ran dry."""
    a = math.atan2(p.x, -p.y)
    brush = noise.fractal(Vector((a * 9, p.z * 1.6 + seed, seed)), 1, 2, 3)
    dry = noise.noise(Vector((a * 14, p.z * 3.5, seed + 9)))
    lit = 0.10 * clamp(-p.x * 5)  # the light of the portrait: it always came from her right
    return mix(ramp(GREENS, value + 0.22 * brush + lit), UNDER, clamp((dry - 0.52) * 2.2) * 0.6)


def make_skirt(name, bend):
    clay = Clay()
    move = bend or (lambda p: p)
    surf = Surf(lambda u, t: move(gown(u, t)), out_of_axis, 0.03, 0.01)
    us = [i / 5 for i in range(LOBES * 5)]
    ts = [0, .05, .12, .22, .34, .47, .60, .72, .83, .92, 1.0]
    sheet(clay, surf, us, ts, lambda u, t, p: green(0.20 + 0.44 * fold(u) * ease(t, 0, 0.35) + 0.42 * touch(u * 5, t * 7), p), closed=True)
    # inside of the hem: a dark lid, so nobody looks up under her and there are no feet to see
    ring = [move(gown(u, 1.0)) + Vector((0, 0, 0.004)) for u in us]
    clay.put([sum(ring, Vector()) / len(ring) + Vector((0, 0, 0.10))] + ring, [(0, i + 1, (i + 1) % len(ring) + 1) for i in range(len(ring))], [(0.004, 0.006, 0.005)] * (len(ring) + 1), Vector((0, 0, -1)))
    # draped apron, looped up at the sides
    REACH = 1.95

    def apron(a, v):
        s = abs(a) / REACH
        t = lerp(0.015, 0.50 - 0.27 * s ** 1.7 + 0.018 * math.sin(a * 9), v)
        swag = abs(math.sin(math.pi * (v * 5.0 + 0.9 * s * s))) ** 0.7
        r = wide(a, t) + 0.026 * ease(v, 0.12, 0.42) - 0.006 + 0.026 * v + (0.010 + 0.040 * v) * (swag - 0.45) * (1 - 0.4 * s) * ease(v, 0, 0.12)
        r += 0.005 * noise.noise(Vector((a * 7, v * 9, 3)))
        r -= 0.045 * ease(s, 0.86, 1.0)
        if v > 1:
            r -= 0.03
        return move(Vector((math.sin(a) * r, -math.cos(a) * r, lerp(WAIST, 0.07, min(t, 0.52)))))
    drape = Surf(apron, out_of_axis, 0.01, 0.008)

    def apron_color(a, v, p):
        swag = abs(math.sin(math.pi * (min(v, 1) * 5.0 + 0.9 * (a / REACH) ** 2))) ** 0.7
        if v > 0.95:
            return mix(GOLDS[2], GOLDS[3], 0.4 + 1.2 * noise.noise(p * 30))  # a gold edge, painted, not sewn
        return green(0.22 + 0.46 * swag + 0.34 * touch(v * 10, a * 3.2, 4), p, 5)
    sheet(clay, drape, [REACH * (i / 11 - 1) for i in range(23)], [0, .10, .20, .30, .40, .50, .60, .70, .80, .90, .945, .955, 1.0, 1.02], apron_color)
    # brush strokes: light ones on the ridges, dark ones along the valleys, swags across the apron
    for i in range(28):
        u = R.randrange(LOBES) + R.uniform(0.30, 0.70)
        t = R.uniform(0.30, 0.80)
        if math.cos(around(u)) > -0.1 and t < 0.5:
            t += 0.25
        long = R.uniform(0.10, 0.24)
        value = R.choice((0.40, 0.52, 0.62, 0.72)) - (0.10 if around(u) % math.tau < math.pi else 0)
        dab(clay, surf, [(u, t), (u + R.uniform(-.1, .1), t + long / 2), (u + R.uniform(-.14, .14), min(1.0, t + long))], R.uniform(0.034, 0.062), ramp(GREENS, value), R.uniform(0.006, 0.010))
    for i in range(9):
        a, k = R.uniform(-1.3, 0.6), i % 4 + 1
        long = R.uniform(0.6, 1.1)

        def level(x, k=k):  # along the crest of one swag
            return clamp((k + 0.46 - 0.9 * (x / REACH) ** 2) / 5.0, 0.03, 0.93)
        dab(clay, drape, [(x, level(x)) for x in (a, a + long / 2, a + long)], R.uniform(0.028, 0.046), ramp(GREENS, R.choice((0.52, 0.60, 0.70))), 0.0055)
    # the hem is still wet: drips, and what has already reached the floor
    for i in range(10):
        u = (i + R.uniform(0.2, 0.8)) * LOBES / 10
        u = math.floor(u) + R.uniform(0.35, 0.65)
        p = move(gown(u, 0.985))
        length = p.z - (0.004 if i % 3 == 0 else R.uniform(0.010, 0.045))
        drip(clay, p * 0.985 + Vector((0, 0, 0.028)), length + 0.024, R.uniform(0.012, 0.019), ramp(GREENS, 0.70), 4)
        if i % 3 == 0:
            blob(clay, (p.x * 1.03, p.y * 1.03, 0), R.uniform(0.07, 0.12), R.uniform(0.05, 0.08), ramp(GREENS, 0.52))
    if bend:  # one narrow shoe, half melted, under the lifted hem
        shoe = [(0.085, -0.36, 0.060), (0.088, -0.44, 0.046), (0.090, -0.52, 0.026), (0.092, -0.585, 0.012)]
        pipe(clay, shoe, lambda t: lerp(0.040, 0.010, t), lambda t: mix(INK, GREENS[1], t), 7)
    return clay.object(name)


skirt = make_skirt('skirt', None)
skirt_step = make_skirt('skirt_step', stride)

# ---------------------------------------------------------------- the train: down from the bustle, along the floor, into smears
TRAIN = [(0, .205, 1.10, .10), (.14, .285, .92, .135), (.30, .330, .62, .17), (.45, .385, .30, .215), (.57, .47, .105, .26), (.70, .66, .046, .315), (.85, .92, .034, .33), (1.0, 1.20, .016, .26)]


def train_at(u, v):
    y, z, half = table(TRAIN, clamp(v, 0, 1))
    y += max(0, v - 1) * 1.6
    down = ease(v, 0.42, 0.62)  # 0 while it hangs, 1 once it lies
    rip = abs(math.sin(math.pi * (u * 2.6 + 0.35 * math.sin(v * 5)))) ** 0.75
    rag = 0.10 * noise.noise(Vector((u * 5, 2, 1))) * ease(v, 0.8, 1.0)
    p = Vector((u * half * (1 + 0.05 * math.sin(v * 11 + u)) + 0.05 * v * v, y + rag - (1 - down) * u * u * 0.20 + (1 - down) * 0.035 * rip, 0))
    p.z = max(0.003, z * (1 - down * abs(u) ** 2.5 * 0.92) + down * 0.030 * rip * (1 - v * 0.55) * (1 - u * u)) * (1 - 0.92 * ease(v, 0.88, 1.0))
    return p


train_surf = Surf(train_at, lambda p: Vector((0, 0.55, 1.0)), 0.02, 0.01)
clay = Clay()
sheet(clay, train_surf, [i / 11 - 1 for i in range(23)], [0, .07, .15, .24, .34, .43, .50, .57, .65, .75, .86, .95, 1.0],
      lambda u, v, p: green(0.16 + 0.40 * abs(math.sin(math.pi * (u * 2.6 + 0.35 * math.sin(v * 5)))) ** 0.75 + 0.42 * touch(u * 11, v * 7, 6), Vector((u * 0.5, 0.1, v * 1.4)), 3))
for i in range(15):
    u, v = R.uniform(-0.75, 0.75), R.uniform(0.02, 0.72)
    dab(clay, train_surf, [(u, v), (u + R.uniform(-.05, .05), v + 0.11), (u + R.uniform(-.07, .07), v + 0.24)], R.uniform(0.028, 0.05), ramp(GREENS, R.choice((0.42, 0.55, 0.68))), 0.008)
for i in range(7):  # the end is dragged out over the carpet
    u = -0.8 + i * 0.27 + R.uniform(-0.06, 0.06)
    y0 = train_at(u, 0.99).y - 0.004
    flat = Surf(lambda a, b: Vector((a, b, 0.004)), lambda p: Vector((0, 0, 1)))
    x = train_at(u, 1).x
    dab(clay, flat, [(x, y0), (x * 1.05 + 0.02, y0 + 0.10), (x * 1.1 + 0.04, y0 + R.uniform(0.18, 0.34))], R.uniform(0.03, 0.06), ramp(GREENS, 0.45), 0.004, tail=0.15, sink=0.003)
train = clay.object('train')

# ---------------------------------------------------------------- bodice and high collar
BODICE = [(1.285, -.002, .172, .170), (1.33, 0, .143, .134), (1.375, 0, .107, .091), (1.44, -.004, .116, .100), (1.53, -.014, .140, .122), (1.60, -.014, .152, .124), (1.66, -.004, .160, .108), (1.705, .006, .158, .092),
          (1.742, .016, .118, .078), (1.768, .022, .076, .066), (1.79, .024, .061, .060), (1.83, .022, .057, .058), (1.862, .020, .061, .062), (1.876, .018, .068, .070)]


def bodice(a, z):
    cy, rx, ry = table(BODICE, z)
    k = 1 + 0.012 * abs(math.sin(a * 7)) * bump(z - 1.42, 0.07) + 0.030 * math.sin(a * 13) * ease(z, 1.855, 1.876)
    bust = 0.012 * bump(z - 1.575, 0.05) * bump(abs(a) - 0.52, 0.30)
    dip = (0.055 * max(0, math.cos(a)) ** 8 - 0.012) * ease(z, 1.345, 1.285)  # the point of the basque
    return Vector((math.sin(a) * (rx * k + bust), cy - math.cos(a) * (ry * k + bust + 0.10 * max(0, dip)), z - dip))


body_surf = Surf(bodice, out_of_axis, 0.02, 0.004)
clay = Clay()
angles = [i / 28 * math.tau for i in range(28)]


def bodice_color(a, z, p):
    seam = bump(math.sin(a * 3.5), 0.12) * ease(z, 1.74, 1.66)
    if z > 1.872:
        return dim(LACE, 0.85)
    if z < 1.29:
        return dim(GOLDS[2], 0.9)
    return green(0.38 + 0.16 * ease(z, 1.42, 1.34) + 0.18 * bump(z - 1.60, 0.07) * clamp(math.cos(a)) - 0.25 * seam + 0.40 * touch(a / math.tau * 28, z * 14, 8), p, 11)


sheet(clay, body_surf, angles, [1.285, 1.299, 1.335, 1.375, 1.415, 1.46, 1.51, 1.56, 1.605, 1.65, 1.69, 1.72, 1.745, 1.768, 1.79, 1.825, 1.86, 1.876], bodice_color, closed=True)
inner = [Vector((math.sin(a) * r, 0.02 - math.cos(a) * r, z)) for z, r in ((1.878, .066), (1.84, .048), (1.80, .046)) for a in angles]
clay.put(inner, [(28 * j + i, 28 * j + (i + 1) % 28, 28 * j + 28 + (i + 1) % 28, 28 * j + 28 + i) for j in range(2) for i in range(28)], [dim(LACE, 0.8)] * 28 + [INK] * 56, [-(inner[28 * j + i] - Vector((0, 0.02, inner[28 * j + i].z))) for j in range(2) for i in range(28)])
for s in (-1, 1):  # revers: a V of thick light strokes from the shoulders to the waist
    def revers(q, t, s=s):
        z = lerp(1.735, 1.385, t)
        a = s * (lerp(0.62, 0.10, t ** 0.8) + q * lerp(0.62, 0.16, t ** 0.7))
        p, n, _, _ = body_surf.frame(a, z)
        return p + n * (0.004 + 0.012 * math.sin(math.pi * min(1, q * 1.15 + 0.12)) + 0.004 * noise.noise(Vector((q * 4, t * 14, s))))
    lapel = Surf(revers, out_of_axis, 0.03, 0.02)
    sheet(clay, lapel, [0, .10, .45, .85, 1.0], [i / 9 for i in range(10)], lambda q, t, p, s=s: dim(GOLDS[2], 0.8) if q == 0 else ramp(GREENS, (0.30 if q == 1 else 0.70) - (0.10 if s > 0 else 0) + 0.34 * touch(q * 4, t * 7, 14 + s)))
    for i in range(3):
        z = 1.62 - i * 0.075
        dab(clay, body_surf, [(s * (1.25 - i * .12), z + 0.05), (s * (1.08 - i * .12), z), (s * (0.92 - i * .12), z - 0.06)], 0.034, ramp(GREENS, 0.56), 0.006)
for i in range(9):
    a = R.uniform(1.6, 4.7)
    z = R.uniform(1.45, 1.66)
    dab(clay, body_surf, [(a, z + 0.06), (a + 0.05, z), (a, z - 0.07)], 0.036, ramp(GREENS, R.choice((0.5, 0.62, 0.72))), 0.007)
for i in range(4):  # dark lace painted over the collar
    a = -0.9 + i * 0.6
    dab(clay, body_surf, [(a, 1.866), (a + 0.05, 1.83), (a - 0.03, 1.785)], 0.022, ramp(GREENS, 0.72 if i < 2 else 0.5), 0.005)
for i in range(8):  # buttons: one touch of the brush each
    z = 1.72 - i * 0.042
    p, n, _, _ = body_surf.frame(0, z)
    r = 0.0085
    ring = [p + n * 0.002 + Vector((math.cos(k / 6 * math.tau) * r, 0, math.sin(k / 6 * math.tau) * r)) for k in range(6)]
    clay.put([p + n * 0.0095] + ring, [(0, k + 1, (k + 1) % 6 + 1) for k in range(6)], [GOLDS[3]] + [dim(GOLDS[1], 0.8)] * 6, n)
# cameo at the throat, with a face as blank as hers will be
p, n, _, _ = body_surf.frame(0, 1.795)
for rx, rz, off, c in ((.026, .032, .006, GOLDS[2]), (.020, .026, .011, srgb('#6e3a34')), (.011, .017, .0145, LACE)):
    ring = [p + n * off + Vector((math.cos(k / 12 * math.tau) * rx, 0, math.sin(k / 12 * math.tau) * rz)) for k in range(12)]
    low = [q - n * 0.009 for q in ring]
    clay.put([p + n * (off + 0.003)] + ring + low, [(0, k + 1, (k + 1) % 12 + 1) for k in range(12)] + ([(k + 1, k + 13, (k + 1) % 12 + 13, (k + 1) % 12 + 1) for k in range(12)] if rx > .02 else []), [dim(c, 1.15)] + [c] * 12 + [dim(c, 0.5)] * 12, n)
body = clay.object('body')

# ================================================================ arms: puffed at the shoulder, tight below, lace at the wrist
UPPER, LOWER = 0.35, 0.32
SHOULDER = {s: Vector((s * 0.176, 0.006, 1.700)) for s in (-1, 1)}
PUFF = [(-.062, .020), (-.045, .062), (-.010, .086), (.045, .094), (.105, .086), (.165, .066), (.225, .054), (.300, .049), (.350, .047), (.378, .036), (.390, .012)]
FORE = [(-.036, .012), (-.024, .036), (0, .047), (.06, .046), (.14, .041), (.23, .035), (.285, .033), (.300, .036)]


def make_arm(s):
    sh, el = SHOULDER[s], SHOULDER[s] + Vector((0, 0, -UPPER))

    def upper(a, d):
        r = table(PUFF, d)[0] * (1 + 0.075 * (abs(math.sin(a * 4 + 0.6)) - 0.5) * bump(d - 0.04, 0.12) + 0.05 * math.sin(d * 60 + a * 2) * ease(d, 0.17, 0.26))
        return sh + Vector((math.sin(a) * r * (0.95 if d < 0.2 else 1), -math.cos(a) * r, -d))

    def fore(a, d):
        r = table(FORE, d)[0] * (1 + 0.035 * math.sin(d * 85 + a * 2 + s))
        return el + Vector((math.sin(a) * r, -math.cos(a) * r, -d))
    out = []
    for name, f, ds, n, count in ((f'upper{s}', upper, [x[0] for x in PUFF], 16, 7), (f'fore{s}', fore, [x[0] for x in FORE], 12, 5)):
        axis = sh
        surf = Surf(f, lambda p: Vector((p.x - axis.x, p.y - axis.y, 0)), 0.02, 0.004)
        clay = Clay()
        sheet(clay, surf, [i / n * math.tau for i in range(n)], ds, lambda a, d, p: green(0.40 + 0.12 * math.sin(a * 8 + 1) + 0.44 * touch(a / math.tau * n, d * 22, 20 + s), p - Vector((axis.x, 0, 0)), 20 + s), closed=True)
        for i in range(count):
            a, d = (i + R.uniform(0, 0.7)) / count * math.tau, R.uniform(0.0, 0.06) if n == 16 else R.uniform(0.03, 0.12)
            dab(clay, surf, [(a, d), (a + 0.12, d + 0.055), (a + 0.05, d + 0.13)], R.uniform(0.028, 0.044), ramp(GREENS, R.choice((0.52, 0.62, 0.74))), 0.007)
        out.append(clay)
    # wrist and lace, torn on one side
    wrist = el + Vector((0, 0, -LOWER))
    clay = out[1]
    k = 16
    ring = lambda r, z, wave: [wrist + Vector((math.sin(i / k * math.tau) * r * (1 + wave * (i % 2)), -math.cos(i / k * math.tau) * r * (1 + wave * (i % 2)), z)) for i in range(k)]
    lace = ring(.035, .030, 0) + ring(.043, .002, .10) + ring(.041, -.036, .22)
    clay.put(lace, [(k * j + i, k * j + (i + 1) % k, k * j + k + (i + 1) % k, k * j + k + i) for j in range(2) for i in range(k)], [dim(LACE, 0.7)] * k + [LACE] * k + [dim(LACE, R.uniform(0.6, 1)) for _ in range(k)], [Vector((lace[i].x - wrist.x, lace[i].y - wrist.y, 0)) for j in range(2) for i in range(k)])
    clay.put([wrist + Vector((0, 0, 0.02))] + ring(.040, -.006, .10), [(0, i + 1, (i + 1) % k + 1) for i in range(k)], [dim(LACE, 0.25)] * (k + 1), Vector((0, 0, -1)))

    return out[0].object(f'upper{s}'), out[1].object(f'fore{s}')


arms = {s: make_arm(s) for s in (-1, 1)}
WRIST = {s: SHOULDER[s] + Vector((0, 0, -UPPER - LOWER)) for s in (-1, 1)}
TIPS = {}


def make_hand(s, claw):
    """Hangs from the wrist: fingers down, palm toward the body, thumb to the front. The fingertips have run."""
    palm = Vector((-s, 0, 0))
    thumb = Vector((0, -1, 0))
    down = Vector((0, 0, -1))

    def at(t, n, d):
        return thumb * t + palm * n + down * d
    parts = [tube('p', OIL, curve([at(0, 0, -.03), at(0, 0, .02), at(0, .002, .05), at(0, .003, .088)], 3), lambda t: lerp(.0195, .024, ease(t, .2, .8)), 8)]
    for q in (-1, 1):
        parts.append(tube('p', OIL, [at(q * .010, 0, 0), at(q * .020, .001, .045), at(q * .024, .002, .084)], lambda t: lerp(.015, .0125, t), 7))
    knuckles, tips, bones = [], [], []
    for i, (t, long) in enumerate(((.029, .092), (.0095, .104), (-.010, .098), (-.028, .078))):
        flex = [(-14, 42, 26), (-20, 38, 22), (-16, 46, 24), (-8, 40, 30)][i] if claw else [(16, 14, 8), (20, 17, 9), (25, 20, 10), (31, 24, 12)][i]
        splay = math.radians((24, 7, -9, -27)[i] if claw else (3, 1, -1, -3)[i])
        p, bend = at(t, .001, .084 - .004 * abs(i - 1.2)), 0.0
        path = [p]
        for part, f in zip((.46, .30, .24), flex):
            bend += math.radians(f)
            way = (down * math.cos(splay) + thumb * math.sin(splay)) * math.cos(bend) + palm * math.sin(bend)
            path.append(path[-1] + way * long * part * (1.12 if claw else 1.0))
        run = path[-1] + (path[-1] - path[-2]).normalized() * R.uniform(.016, .034)  # the paint has run past the tip
        for a, b, r1, r2 in ((path[0], path[1], .0100, .0086), (path[1], path[2], .0086, .0074), (path[2], path[3], .0072, .0052), (path[3], run, .0052, .0022)):
            parts.append(tube('p', OIL, [a, a.lerp(b, .5), b], lambda x, r1=r1, r2=r2: lerp(r1, r2, x) * (1 - .10 * math.sin(math.pi * x)), 7))
        parts += [ball('k', OIL, path[0], .0112, 1), ball('k', OIL, path[1], .0092, 1)]
        knuckles += path[:3]
        tips.append(run)
    root = at(.018, .002, .022)
    joints = [root, at(.042, .012, .052), at(.066, .018 if claw else .022, .080), at(.080 if claw else .064, .026 if claw else .030, .112), at(.086 if claw else .062, .036, .130)]
    for a, b, r1, r2 in zip(joints, joints[1:], (.0135, .0115, .0095, .0060), (.0115, .0095, .0062, .0024)):
        parts.append(tube('p', OIL, [a, a.lerp(b, .5), b], lambda x, r1=r1, r2=r2: lerp(r1, r2, x), 7))
    hand = fuse(parts, f'hand{s}{claw}', .0042, 2, 560)

    def skin(co, n):
        light = 0.62 + 0.34 * n.dot(Vector((-0.45, -0.75, 0.45))) + 0.16 * noise.fractal(co * 60, 1, 2, 2)
        c = ramp(SKINS, light)
        near = min((co - k).length for k in knuckles)
        c = mix(c, ROSE, 0.42 * bump(near, .011))
        return mix(c, dim(SKINS[1], 0.8), 0.6 * ease(-co.z, .165, .215))
    paint(hand, skin)
    # craquelure: fine dark lines that walk along the surface
    mesh = hand.data
    near = [[] for _ in mesh.vertices]
    for e in mesh.edges:
        near[e.vertices[0]].append(e.vertices[1])
        near[e.vertices[1]].append(e.vertices[0])
    clay = Clay()
    for _ in range(13):
        i = R.randrange(len(mesh.vertices))
        way = Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))).normalized()
        line = [i]
        for _ in range(R.randint(3, 5)):
            nexts = [j for j in near[line[-1]] if j not in line]
            if not nexts:
                break
            line.append(max(nexts, key=lambda j: (mesh.vertices[j].co - mesh.vertices[line[-1]].co).normalized().dot(way) + R.uniform(-.5, .5)))
        ribbon(clay, [(mesh.vertices[j].co.copy(), mesh.vertices[j].normal.copy()) for j in line], .0011, mix(CRACKLE, SKINS[0], .3))
    hand = join([hand, clay.object('lines')], f'hand{s}{claw}')
    hand.data.transform(Matrix.Translation(WRIST[s]))
    TIPS[s, claw] = [v.co.copy() for v in hand.data.vertices if v.co.z < WRIST[s].z - .15]  # the ends of the fingers, for the drip
    return hand


def ribbon(clay, line, width, color, lift=.0007):
    """A thin painted line through (point, normal) pairs, thinning toward its end."""
    verts, normals = [], []
    for i, (p, n) in enumerate(line):
        along = line[min(i + 1, len(line) - 1)][0] - line[max(i - 1, 0)][0]
        side = along.cross(n)
        side = side.normalized() if side.length > 1e-9 else n.orthogonal().normalized()
        w = width * (1 - 0.75 * i / max(1, len(line) - 1)) * R.uniform(0.75, 1.25)
        verts += [p + n * lift + side * w, p + n * lift - side * w]
        normals.append(n)
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]
    clay.put(verts, faces, [color] * len(verts), normals[:-1])


hands = {(s, claw): make_hand(s, claw) for s in (-1, 1) for claw in (False, True)}

# ================================================================ the face: a painting of a face, on a shape that is too flat
HS = 1.07
C = Vector((0, 0.0, 2.022))
EGG = [(-.175, -.116, .026, .030), (-.150, -.128, .036, .068), (-.128, -.122, .043, .092), (-.105, -.104, .051, .0985), (-.070, -.070, .063, .099), (-.030, -.030, .072, .100), (.010, .010, .0765, .101), (.050, .050, .077, .102),
       (.085, .085, .073, .099), (.115, .114, .066, .090), (.135, .132, .060, .080)]
EYE = {-1: (-.0435, .0215), 1: (.0465, .0230)}  # a little too wide apart, and one a little higher


def relief(x, v):
    s = abs(x)
    h = .0075 * bump(x, .0075) * ease(v, .052, .020) * ease(v, -.034, -.022)
    h += .0105 * bump(x, .0098) * bump(v + .0215, .0125) + .0050 * bump(s - .0125, .0055) * bump(v + .0255, .0065)
    h -= .0085 * bump(math.hypot((s - .040) / 1.35, v - .030), .0165)
    h += .0045 * bump(math.hypot((s - .0445) / 1.6, v - .0225), .0095)
    h += .0030 * bump(v - .048, .009) * bump(s - .034, .030)
    h += .0050 * bump(math.hypot(s - .054, v + .010), .030)
    h += .0052 * bump(x, .019) * (bump(v + .0520, .0058) + 1.15 * bump(v + .0655, .0068)) - .0040 * bump(v + .0585, .0030) * bump(x, .024)
    h -= .0016 * bump(x, .0032) * bump(v + .0425, .008)
    h += .0068 * bump(math.hypot(x * .85, v + .102), .0165) - .0036 * bump(v + .0800, .0070) * bump(x, .022)
    return h


def face(x, v, gain=0.72):
    z, w, d = table(EGG, v)
    a = x / .0775
    return C + HS * Vector((w * math.sin(a), -d * max(0, math.cos(a)) ** 0.72 - relief(x, v) * gain, z))


def out_of_head(p):
    return p - (C + Vector((0, 0.01, 0)))


FACE = Surf(face, out_of_head, .0015, .0015)
DEEP = Surf(lambda x, v: face(x, v, 1.7), out_of_head, .0022, .0022)
LIGHT = Vector((-.52, -.66, .54)).normalized()
MOUTH = -.0585


def complexion(x, v, p=None):
    """Light, shadow and colour are painted on, as strongly as on a real face, though there is little face to catch them."""
    n = DEEP.frame(x, v)[1]
    lit = n.dot(LIGHT)
    brush = noise.fractal(Vector((x * 95 + v * 40, v * 55 - x * 30, 3)), 1, 2, 2)
    value = 0.33 + 0.55 * lit + 0.12 * brush
    value += 0.10 * bump(x, .006) * ease(v, .045, .0) * ease(v, -.03, -.018)              # light down the nose
    value -= 0.16 * bump(math.hypot((abs(x) - .043) / 1.6, v - .036), .010)                # under the brows
    value -= 0.20 * bump(math.hypot(x / 2.2, v + .0365), .0055)                            # under the nose
    value -= 0.16 * bump(math.hypot(x / 2.6, v + .0775), .0060)                            # under the lip
    value -= 0.30 * ease(-v, .118, .150) + 0.14 * ease(v, .085, .125)                      # under the chin, under the hair
    value -= 0.20 * ease(x, .045, .10) + 0.08 * ease(-x, .070, .11)
    c = ramp(SKINS, value)
    for s in (-1, 1):
        c = mix(c, ROSE, 0.40 * bump(math.hypot((x - s * .053) / 1.2, v + .012), .0185))
    c = mix(c, ROSE, 0.22 * bump(math.hypot(x, v + .022), .010) + 0.18 * bump(math.hypot(x, v + .102), .013))
    return mix(c, srgb('#6d6a45'), 0.25 * ease(x, .03, .09) + 0.2 * ease(-v, .12, .16))


def wander(points, step, wild):
    """A broken line: subdivided and shaken."""
    line = [Vector(points[0])]
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, round((b - a).length / step))
        side = Vector((-(b - a).y, (b - a).x)).normalized()
        for i in range(1, n + 1):
            line.append(a.lerp(b, i / n) + side * (R.uniform(-wild, wild) if i < n else 0))
    return line


EDGE = .108
TOP, BOTTOM = .130, -.172
CRACK = wander([(.050, TOP), (.043, .108), (.050, .088), (.0345, .071), (.0385, .050), (.0225, .036), (.0255, .018), (.0185, .003), (.0225, -.011), (.0180, -.029), (.0190, -.040), (.0095, -.049), (.0105, MOUTH)], .006, .0012)
smile = lambda x: MOUTH + .0022 * bump(abs(x) - .007, .007) - .0012 * bump(x, .004) + .0030 * ease(abs(x), .012, .026)
MOUTH_L = [Vector((x, smile(x))) for x in (.0105, .006, .001, -.004, -.009, -.014, -.019, -.0255)]
MOUTH_R = [Vector((x, smile(x))) for x in (.0105, .014, .018, .022, .0265)]
SEAM_L = wander([tuple(MOUTH_L[-1]), (-.033, -.068), (-.038, -.083), (-.054, -.092), (-.064, -.108), (-.088, -.112), (-EDGE, -.124)], .008, .0012)
SEAM_R = wander([tuple(MOUTH_R[-1]), (.032, -.071), (.046, -.080), (.052, -.097), (.071, -.103), (.086, -.118), (EDGE, -.120)], .008, .0012)


def shifted(line, gap):
    """Moves a line sideways by gap(t): both banks of a crack."""
    out = []
    for i, p in enumerate(line):
        d = line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]
        out.append(p + Vector((d.y, -d.x)).normalized() * gap(i / (len(line) - 1)))
    return out


def straight(a, b, step=.012):
    n = max(1, round((Vector(b) - Vector(a)).length / step))
    return [Vector(a).lerp(Vector(b), i / n) for i in range(n + 1)]


def loop(*lines):
    out = []
    for line in lines:
        for p in line:
            if not out or (p - out[-1]).length > 5e-4:
                out.append(p)
    if (out[0] - out[-1]).length < 5e-4:
        out.pop()
    return out


gape = lambda t: .0004 + .0008 * math.sin(math.pi * clamp(t * 1.05)) ** .6
bank_l = shifted(CRACK, lambda t: -gape(t) * R.uniform(.7, 1.3))
bank_r = shifted(CRACK, lambda t: gape(t) * R.uniform(.7, 1.3))
if bank_l[4].x > bank_r[4].x:
    bank_l, bank_r = bank_r, bank_l
thin = lambda line, dv: [Vector((p.x, p.y + dv)) for p in line]
OUTLINE = {
    'main': loop(straight((-EDGE, TOP), (bank_l[0].x, TOP)), bank_l, thin(MOUTH_L[1:], .0005), thin(SEAM_L[1:], .0002), straight((-EDGE, SEAM_L[-1].y), (-EDGE, TOP))),
    'flap': loop(bank_r[::-1], straight((bank_r[0].x, TOP), (EDGE, TOP)), straight((EDGE, TOP), (EDGE, SEAM_R[-1].y)), thin(SEAM_R[::-1], .0002), thin(MOUTH_R[::-1][1:-1], .0005)),
    'jaw': loop(thin(SEAM_L[::-1], -.0002), thin(MOUTH_L[::-1][1:], -.0005), thin(MOUTH_R[1:], -.0005), thin(SEAM_R[1:], -.0002), straight((EDGE, SEAM_R[-1].y), (EDGE, BOTTOM)), straight((EDGE, BOTTOM), (-EDGE, BOTTOM)), straight((-EDGE, BOTTOM), (-EDGE, SEAM_L[-1].y))),
}


def inside(p, poly):
    hit = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            hit = not hit
    return hit


def off_edge(p, poly):
    best = 9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        d = b - a
        t = clamp((p - a).dot(d) / max(1e-12, d.dot(d)))
        best = min(best, (p - a - d * t).length)
    return best


def fill(poly, points):
    """Triangles of a polygon with extra points inside."""
    n = len(poly)
    verts, _, faces, *_ = delaunay_2d_cdt(poly + points, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
    faces = [f for f in faces if inside(sum((verts[i] for i in f), Vector((0, 0))) / 3, poly)]
    return verts, faces


def grid(poly, step, fine=None, margin=.45):
    out = []
    low = Vector((min(p.x for p in poly), min(p.y for p in poly)))
    high = Vector((max(p.x for p in poly), max(p.y for p in poly)))
    j, y = 0, low.y
    while y < high.y:
        x = low.x + (step / 2 if j % 2 else 0)
        while x < high.x:
            p = Vector((x + R.uniform(-.1, .1) * step, y + R.uniform(-.1, .1) * step))
            if inside(p, poly) and off_edge(p, poly) > step * margin:
                out.append(p)
            x += step
        y += step * .87
        j += 1
    if fine:
        out = [p for p in out if not fine(p)] + [p for p in grid(poly, step * .55) if fine(p)]
    return out


def face_piece(clay, poly, step, inner_step=None):
    verts, faces = fill(poly, grid(poly, step, lambda p: abs(p.x) < .030 and -.080 < p.y < .012 or abs(abs(p.x) - .044) < .020 and .008 < p.y < .046))
    clay.put([face(p.x, p.y) for p in verts], faces, [complexion(p.x, p.y) for p in verts], [out_of_head(face(verts[f[0]].x, verts[f[0]].y)) for f in faces])
    # broken edges: chalk ground, then dark
    n = len(poly)
    rim = [face(p.x, p.y) for p in poly]
    back = [FACE.frame(p.x, p.y) for p in poly]
    deep = [p - n_ * .006 for p, n_, _, _ in back]
    middle = Vector((sum(p.x for p in poly) / n, sum(p.y for p in poly) / n))
    toward = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        side = Vector(((b - a).y, -(b - a).x)).normalized()
        if inside((a + b) / 2 + side * .0004, poly):
            side = -side
        q = (a + b) / 2
        toward.append(face(q.x + side.x * .002, q.y + side.y * .002) - face(q.x, q.y))
    clay.put(rim + deep, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [dim(SKINS[1], .55)] * n + [dim(INK, .6)] * n, toward)
    if inner_step:  # the back of the paint, seen when the face opens
        verts, faces = fill(poly, grid(poly, inner_step))
        lined = [FACE.frame(p.x, p.y) for p in verts]
        clay.put([p - n_ * .006 for p, n_, _, _ in lined], faces, [mix(srgb('#2a0808'), INK, R.uniform(.4, 1)) for _ in verts], [-out_of_head(p) for p, *_ in lined][:1] * len(faces))


pieces = {k: Clay() for k in OUTLINE}
face_piece(pieces['main'], OUTLINE['main'], .0098)
face_piece(pieces['flap'], OUTLINE['flap'], .0098, .026)
face_piece(pieces['jaw'], OUTLINE['jaw'], .0110, .026)


def patch(piece, columns, colors, lift):
    """A painted shape on the face: columns of (x, v) points."""
    clay = pieces[piece]
    verts, cols = [], []
    for column, tone in zip(columns, colors):
        for (x, v), c in zip(column, tone):
            p, n, _, _ = FACE.frame(x, v)
            verts.append(p + n * lift)
            cols.append(c)
    m = len(columns[0])
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(len(columns) - 1) for j in range(m - 1)]
    clay.put(verts, faces, cols, Vector((0, -1, 0)))


def line(piece, points, width, color, lift=.0012, both=True, steps=3):
    """A line drawn with a pointed brush: thin, thick, thin."""
    pts = curve([(x, v, 0) for x, v in points], steps)
    columns, tones = [], []
    for i, p in enumerate(pts):
        t = i / (len(pts) - 1)
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        w = width * (math.sin(math.pi * lerp(.06, .94, t)) ** .7 if both else (1 - t) ** .6 + .08) / 2
        columns.append([(p.x - d.y * w, p.y + d.x * w), (p.x + d.y * w, p.y - d.x * w)])
        c = color(t) if callable(color) else color
        tones.append([c, dim(c, .8)])
    patch(piece, columns, tones, lift)


glow = Clay()
GAZE = Vector((.0052, .0012))  # both look past you, over your shoulder


def eye(s):
    piece = 'main' if s < 0 else 'flap'
    ex, ev = EYE[s]
    half = .0205
    up = lambda q: .0088 * (1 - abs(q) ** 2.3) ** .8 + .0010 * (q * s) + (.0008 if s > 0 else 0)
    low = lambda q: -.0056 * (1 - abs(q) ** 2.0) ** .9 + .0010 * (q * s)
    qs = [i / 5 - 1 for i in range(11)]
    white, grey = srgb('#efe3cd'), srgb('#8d7f72')
    patch(piece, [[(ex + q * half, ev + lerp(up(q), low(q), k)) for k in (0, .35, 1)] for q in qs], [[dim(grey, .7), mix(white, grey, .25 + .5 * abs(q) ** 2), mix(white, ROSE, .3 + .3 * abs(q))] for q in qs], .0006)

    def disc(r, colors, lift, clay=None, dx=0.0, dv=0.0, sides=14, squash=1.0):
        cx, cv = ex + GAZE.x + dx, ev + GAZE.y + dv
        verts, cols = [], []
        for i in range(-1, sides):
            a = i / sides * math.tau
            x, v = (cx, cv) if i < 0 else (cx + math.cos(a) * r, cv + math.sin(a) * r * squash)
            q = clamp((x - ex) / half, -.98, .98)
            v = clamp(v, ev + low(q) + .0003, ev + up(q) - .0002)
            p, n, _, _ = FACE.frame(x, v)
            verts.append(p + n * lift)
            cols.append(colors(0 if i < 0 else 1, 0 if i < 0 else math.sin(a)))
        (clay or pieces[piece]).put(verts, [(0, i + 1, (i + 1) % sides + 1) for i in range(sides)], cols, Vector((0, -1, 0)))
    iris = srgb('#54705c') if s < 0 else srgb('#2c2417')
    disc(.0098, lambda ring, up_: INK if ring and up_ > .2 else mix(dim(iris, .5), iris, .5 - .5 * up_), .0011)
    if s < 0:
        disc(.0044, lambda ring, up_: INK, .0016, sides=9)
        disc(.0021, lambda ring, up_: srgb('#fff8e8'), .0021, dx=-.0040, dv=.0032, sides=6)
    else:  # this one never dried: a ring of wet varnish that still holds the light of the studio
        rings = []
        for r in (.0084, .0043):
            for i in range(16):
                a = i / 16 * math.tau
                x, v = ex + GAZE.x + math.cos(a) * r, ev + GAZE.y + math.sin(a) * r
                q = clamp((x - ex) / half, -.98, .98)
                v = clamp(v, ev + low(q) + .0006, ev + up(q) - .0012)
                p, n, _, _ = FACE.frame(x, v)
                rings.append(p + n * (.0018 if r > .005 else .0026))
        glow.put(rings, [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)], [(.8, .8, .8)] * 16 + [(1, 1, 1)] * 16, Vector((0, -1, 0)))
        disc(.0024, lambda ring, up_: (1, 1, 1), .0030, clay=glow, dx=-.0046, dv=.0034, sides=6)
    dark = mix(INK, srgb('#3a1c12'), .35)
    line(piece, [(ex + q * half * 1.02, ev + up(q) + .0004) for q in ((-1, -.6, -.2, .2, .6, 1) if s > 0 else (1, .6, .2, -.2, -.6, -1))] + [(ex + s * half * 1.25, ev + .0016)], .0034, dark, .0024, both=False if s < 0 else True)
    line(piece, [(ex + q * half, ev + low(q) - .0002) for q in (-.9, -.45, 0, .45, .9)], .0014, mix(dark, ROSE, .5), .0016, steps=2)
    line(piece, [(ex + q * half * 1.05, ev + up(q * .97) + .0052) for q in (-.85, -.4, .1, .5, .95)], .0016, mix(SKINS[0], ROSE, .3), .0010, steps=2)
    brow = [(ex - s * .0225, ev + .0215), (ex - s * .010, ev + .0262), (ex + s * .006, ev + .0282), (ex + s * .018, ev + .0238), (ex + s * .0265, ev + .0165)]
    if s > 0:
        brow = brow[1:]
    line(piece, brow, .0050, lambda t: mix(HAIRS[1], HAIRS[2], .3 + .5 * t), .0016)


eye(-1)
eye(1)
# a run of varnish from the wet eye, all the way down the cheek
ex, ev = EYE[1]
tear = [(ex + .006, ev - .0052), (ex + .0072, ev - .016), (ex + .0060, ev - .030), (ex + .0078, ev - .046), (ex + .0074, ev - .053)]
rows = []
for (x, v), w in zip(tear, (.0024, .0011, .0010, .0013, .0026)):
    p, n, _, _ = FACE.frame(x, v)
    side = n.cross(Vector((0, 0, 1))).normalized()
    rows.append([p + side * w, p + n * .0022, p - side * w])
glow.put([p for r in rows for p in r], [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(4) for j in range(2)], [(.75, .75, .75)] * 15, Vector((0, -1, 0)))
line('main', [(-.0135, -.0268), (-.0090, -.0300), (-.0045, -.0290)], .0042, mix(INK, LIPDARK, .5), .0009, steps=2)
line('main', [(.0050, -.0290), (.0090, -.0300), (.0130, -.0275)], .0038, mix(INK, LIPDARK, .5), .0009, steps=2)
line('main', [(-.0165, -.0180), (-.0180, -.0245), (-.0145, -.0290)], .0018, mix(SKINS[1], ROSE, .4), .0008, steps=2)

# lips, cut where the crack runs into them
bow = lambda x: MOUTH + .0078 * max(0, 1 - (abs(x) / .0262) ** 1.7) - .0020 * bump(x, .0035)
pout = lambda x: MOUTH - .0098 * max(0, 1 - (abs(x) / .0235) ** 2.4)
for piece, xs, edge, flip in (('main', [.0092, .005, .001, -.003, -.007, -.012, -.017, -.022, -.0258], bow, 1), ('flap', [.0122, .0155, .0190, .0225, .0268], bow, 1), ('jaw', [-.0240, -.019, -.013, -.007, 0, .007, .013, .019, .0240], pout, -1)):
    tones, columns = [], []
    for x in xs:
        e, m = edge(x), smile(x) + flip * .0006
        columns.append([(x, e), (x, lerp(e, m, .5)), (x, m)])
        shine = .55 * bump(x + .006, .007) if flip < 0 else 0
        tones.append([mix(LIP, SKINS[2], .45), mix(LIP if flip < 0 else dim(LIP, .8), srgb('#f2b7a4'), shine), LIPDARK])
    patch(piece, columns, tones, .0010)

# ---------------------------------------------------------------- craquelure over the whole face
seeds = grid([Vector(p) for p in ((-.1, -.14), (.1, -.14), (.1, .12), (-.1, .12))], .0245, margin=0)
seeds = [p + Vector((R.uniform(-1, 1), R.uniform(-1, 1))) * .0085 for p in seeds]
verts, _, tris, *_ = delaunay_2d_cdt(seeds, [], [], 0, 1e-6)


def centre(f):
    a, b, c = (verts[i] for i in f)
    d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y))
    if abs(d) < 1e-9:
        return None
    sa, sb, sc = a.dot(a), b.dot(b), c.dot(c)
    return Vector(((sa * (b.y - c.y) + sb * (c.y - a.y) + sc * (a.y - b.y)) / d, (sa * (c.x - b.x) + sb * (a.x - c.x) + sc * (b.x - a.x)) / d))


centres, shared = [centre(f) for f in tris], {}
for i, f in enumerate(tris):
    for a, b in zip(f, f[1:] + f[:1]):
        shared.setdefault((min(a, b), max(a, b)), []).append(i)
keep_clear = [Vector(EYE[-1]), Vector(EYE[1])]
for pair in shared.values():
    if len(pair) < 2 or R.random() < .20:
        continue
    a, b = centres[pair[0]], centres[pair[1]]
    if a is None or b is None or not .003 < (a - b).length < .05:
        continue
    path = wander([tuple(a), tuple(b)], .010, .0016)
    if any(math.hypot((p.x - c.x) / 1.7, p.y - c.y) < .0135 for p in path for c in keep_clear) or any(math.hypot(p.x / 2.3, p.y - MOUTH) < .0125 for p in path):
        continue
    for name, poly in OUTLINE.items():
        if all(inside(p, poly) and off_edge(p, poly) > .0015 for p in path):
            pts = [FACE.frame(p.x, p.y)[:2] for p in path]
            tone = complexion(*path[0])
            ribbon(pieces[name], pts, R.uniform(.0005, .0011), mix(tone, CRACKLE, R.uniform(.55, .9)))
# the chin has run: three drips over the collar
for x, v, long, thick in ((-.012, -.122, .040, .0056), (.003, -.127, .066, .0068), (.017, -.120, .026, .0046)):
    drip(pieces['jaw'], FACE.frame(x, v)[0] + Vector((0, .003, .004)), long, thick, ramp(SKINS, .60), 5)
CHIN = FACE.frame(.003, -.127)[0]

# ---------------------------------------------------------------- hair
HC, HR = C + HS * Vector((0, .014, .052)), HS * Vector((.097, .116, .108))


def scalp(az, el, k=1.0):
    a, e = math.radians(az), math.radians(el)
    k *= 1 + .085 * bump(el - 50, 22) * bump(az, 75)  # brushed up high over the brow
    return HC + Vector((HR.x * math.sin(a) * math.cos(e), -HR.y * math.cos(a) * math.cos(e), HR.z * math.sin(e))) * k


def hair(value, p):
    return ramp(HAIRS, value + .22 * noise.fractal(p * 45, 1, 2, 2))


head = pieces['main']
low = lambda az: lerp(-38, 27, ease(math.cos(math.radians(az)), .05, .62))
scalp_surf = Surf(scalp, lambda p: p - HC, .8, .8)
sheet(head, Surf(lambda az, k: scalp(az, lerp(low(az), 90, k)), lambda p: p - HC), [i / 18 * 360 for i in range(18)], [0, .18, .38, .60, .82, 1], lambda az, k, p: hair(.22, p), closed=True)
for s in (-1, 1):
    for j in range(9):
        e0 = 35 + j * 5.0
        path = [(s * 2.5, e0), (s * 30, e0 - 1 + j * .4), (s * 62, 21 + j * 6.2), (s * 96, 3 + j * 8.2), (s * 138, 6 + j * 8.4), (s * 172, 34 + j * 5.2)]
        dab(head, scalp_surf, path, .032 if j else .027, ramp(HAIRS, R.uniform(.45, .85) + (.10 if s < 0 else -.05)), R.uniform(.010, .015), 7, blunt=.8, tail=.8, sink=.002, rag=.2)
    for j in range(3):  # behind the ears and up from the nape
        dab(head, scalp_surf, [(s * (112 + 22 * j), -34), (s * (124 + 20 * j), -8), (s * (150 + 10 * j), 28)], .030, ramp(HAIRS, R.uniform(.35, .65)), .011, 4, blunt=.6, tail=.8)
dab(head, scalp_surf, [(-1, 29), (0, 46), (1, 72)], .026, HAIRS[2], .008, 3, blunt=1, tail=1, sink=.001, rag=0)
BC, BR = HC + HS * Vector((0, .038, .108)), HS * Vector((.058, .062, .047))


def bun(az, el):
    a, e = math.radians(az), math.radians(el)
    return BC + Vector((BR.x * math.sin(a) * math.cos(e), -BR.y * math.cos(a) * math.cos(e), BR.z * math.sin(e)))


bun_surf = Surf(bun, lambda p: p - BC, 1.0, 1.0)
sheet(head, bun_surf, [i / 12 * 360 for i in range(12)], [-60, -25, 10, 45, 75, 90], lambda az, el, p: hair(.25, p), closed=True)
for i in range(9):
    az = i * 40 + R.uniform(-8, 8)
    dab(head, bun_surf, [(az, -42), (az + 48, -6), (az + 88, 34), (az + 118, 66)], .028, ramp(HAIRS, R.uniform(.5, .95)), .012, 5, blunt=.6, tail=.6)
for s, base, tip in ((-1, (-.03, .09), (-.10, .17)), (1, (.03, .09), (.095, .185))):  # two pins
    a, b = BC + Vector((base[0], -.01, -.01)), BC + Vector((tip[0], -.03, tip[1] - .12))
    pipe(head, [a, a.lerp(b, .9), b], lambda t: .0022, GOLDS[2], 4)
    head.put(*(lambda q: ([q + Vector(d) * .0085 for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], [GOLDS[3]] * 6))(b))
# strands that dried in the air, stiff and kinked
for az, el, way, long in ((-66, 6, (-.30, -.35, -1), .19), (-80, -4, (-.45, .10, -1), .14), (70, 4, (.35, -.25, -1), .23), (84, -8, (.60, .05, -.8), .13), (-24, 40, (-.25, -.75, -.45), .10), (30, 58, (.55, -.35, .75), .12), (150, 60, (.5, .6, .5), .13), (-150, 62, (-.6, .5, .6), .11)):
    p, way = scalp(az, el, 1.02), Vector(way).normalized()
    path = [p - way * .01]
    for i in range(5):
        way = (way + Vector((R.uniform(-.35, .35), R.uniform(-.3, .3), -.10 + R.uniform(-.2, .25)))).normalized()
        path.append(path[-1] + way * long / 5)
    pipe(head, path, lambda t: lerp(.0036, .0008, t), lambda t: ramp(HAIRS, .45 + .4 * t), 4)
# pearls, one ear only, and the throat that disappears into the collar
drop = scalp(-78, -20, 1.03)
pipe(head, [drop, drop + Vector((0, -.004, -.018)), drop + Vector((0, -.004, -.030)), drop + Vector((0, -.004, -.040)), drop + Vector((0, -.004, -.046))], lambda t: (.0014, .0040, .0078, .0064, .0010)[round(t * 4)], LACE, 6)
neck = Surf(lambda a, z: Vector((math.sin(a) * .044, .024 - math.cos(a) * .045, z)), out_of_axis)
sheet(head, neck, [i / 12 * math.tau for i in range(12)], [1.80, 1.86, 1.93], lambda a, z, p: dim(SKINS[1], .55 + .3 * math.sin(a * 5)), closed=True)

head_obj = pieces['main'].object('face')
flap_obj = pieces['flap'].object('flapface')
jaw_obj = pieces['jaw'].object('jawface')
glow_obj = glow.object('varnish', GLOW)
dark = ball('dark', VOID, C + Vector((0, .010, -.002)), HS * Vector((.066, .086, .112)), 2)

# what runs out of the crack: umber, madder, flesh. Stretched by the clips.
clay = Clay()
RUNS = face(.021, .0)
for x, v, long, thick, c in ((.0190, -.002, .050, .0062, INK), (.0240, -.010, .036, .0050, LIPDARK), (.0160, -.030, .034, .0058, INK), (.0085, -.050, .042, .0066, mix(LIPDARK, INK, .5)), (-.0040, -.0580, .030, .0050, LIPDARK), (.0300, .020, .044, .0048, mix(INK, GREENS[1], .5))):
    p, n, _, _ = FACE.frame(x, v)
    pts = [p - n * .004, p + n * .0012 - Vector((0, 0, .004))]
    for t in (.35, .65, .85, 1.0):
        q = FACE.frame(x + .002 * math.sin(t * 5 + x * 900), max(-.128, v - long * t))[0]
        pts.append(Vector((q.x, min(q.y, pts[-1].y + .004) - .0012, p.z - long * t * HS)))
    sizes = (.5, .8, .62, .55, 1.1, .35)
    pipe(clay, pts, lambda t: thick * sizes[round(t * 5)], c, 4)
runs = clay.object('run')

# the one drip that moves, and the crumb of paint that falls
clay = Clay()
drip(clay, (0, 0, .008), .044, .0062, ramp(SKINS, .62), 6)
drop_obj = clay.object('dripping')
drop_obj.data.transform(Matrix.Translation(CHIN))
crumb = place(ball('flake', OIL, (0, 0, 0), (.0105, .0085, .0060), 1, (20, 30, 0)), CHIN)
paint(crumb, lambda co, n: mix(SKINS[2], GREENS[2], .5 + .5 * noise.noise(co * 160)))


# ================================================================ the gilt frame
MOULD = [(0, 0), (0, .62), (.09, .92), (.24, .36), (.34, .62), (.48, 1.0), (.62, .62), (.72, .34), (.88, .58), (1, .20), (1, 0)]
PLAIN = [(0, 0), (0, .62), (.10, .92), (.27, .42), (.48, 1.0), (.69, .40), (.87, .58), (1, .20)]  # outer edge to sight edge


def gold(value, p, wear=0.0):
    c = ramp(GOLDS, value + .22 * noise.fractal(p * 16, 1, 2, 2))
    rub = noise.fractal(p * 9 + Vector((4, 4, 4)), 1, 2, 2)
    return mix(c, BOLE, clamp((rub - .22 + wear) * 2.4) * .7)


def rail(clay, a, b, inward, front, width, depth, step, mitre_a=False, mitre_b=False, broken=0.0, leaf=.118, mould=MOULD, back=True):
    """A length of carved moulding from a to b (the outer edge). `inward` points to the picture, `front` at the viewer."""
    a, b = Vector(a), Vector(b)
    along, long = (b - a).normalized(), (b - a).length
    n = max(2, round(long / leaf) * 4) if leaf else max(2, round(long / step))
    verts, colors, faces, toward = [], [], [], []
    m = len(mould)
    for i in range(n + 1):
        d = long * i / n
        for k, (q, h) in enumerate(mould):
            x = clamp(d, q * width if mitre_a else 0, long - (q * width if mitre_b else 0))
            if broken and i == n:
                x -= broken * (.5 + .5 * math.sin(k * 2.3)) * width
            leafy = (.0, .80, 1.0, .72)[i % 4] if .3 < q < .7 else (1, .62)[i % 2] if q in (.09, .10) else 1
            edge = q + ((q - .48) * (-.45, .15, .25, -.05)[i % 4] if .3 < q < .7 else 0)
            p = a + along * x + inward * edge * width + front * h * depth * (lerp(.50, 1.0, leafy) if h else 1)
            verts.append(p)
            colors.append(gold(h * lerp(.25, 1.0, leafy) - (.35 if h < .4 else 0) + .05, p) if h else dim(UNDER, .6))
    for i in range(n):
        for k in range(m - 1):
            faces.append((i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1))
            q = (mould[k][0] + mould[k + 1][0]) / 2
            toward.append(front * .6 + inward * (q - .5) * 2)
        if back:
            faces.append((i * m, i * m + m - 1, (i + 1) * m + m - 1, (i + 1) * m))
            toward.append(-front * 4)
    clay.put(verts, faces, colors, toward)
    for i, way in ((0, -along), (n, along)):
        if not (mitre_a if i == 0 else mitre_b):
            cap = [verts[i * m + k] for k in range(m)]
            middle = sum(cap, Vector()) / m - way * .01
            clay.put([middle] + cap, [(0, k + 1, (k + 1) % m + 1) for k in range(m)], [UNDER] + [dim(srgb('#9a6a3c'), R.uniform(.5, 1)) for _ in cap], way)


def corner(clay, at, u, v, front, size, depth, leaves=5, spread=(-22, 112)):
    """A carved shell of acanthus leaves on the corner, spreading along both rails (u and v point along them)."""
    at = Vector(at)
    flat = Surf(lambda x, y: at + u * x + v * y + front * depth * (.80 + .30 * bump(math.hypot(x - size * .55, y - size * .55), size * .75)), lambda p: front, .002, .002)
    for i in range(leaves):
        a = math.radians(lerp(*spread, i / (leaves - 1)))
        long = size * (1.75 if i in (0, leaves - 1) else 1.15 if i % 2 else 1.3)
        o = Vector((size * .42, size * .42))
        way, side = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
        hook = side * long * .16 * (1 if i < leaves / 2 else -1)
        dab(clay, flat, [tuple(o), tuple(o + way * long * .55 + hook * .3), tuple(o + way * long + hook)], size * .62, GOLDS[3 if i % 2 else 2], depth * .55, 4, blunt=.5, tail=.18, sink=depth * .3)
    middle = at + (u + v) * size * .45 + front * depth * 1.0
    ring = [middle + (u * math.cos(k / 9 * math.tau) + v * math.sin(k / 9 * math.tau)) * size * .36 for k in range(9)]
    clay.put([middle + front * depth * .5] + ring + [p - front * depth * .5 for p in ring], [(0, k + 1, (k + 1) % 9 + 1) for k in range(9)] + [(k + 1, k + 10, (k + 1) % 9 + 10, (k + 1) % 9 + 1) for k in range(9)], [GOLDS[3]] + [GOLDS[2]] * 9 + [GOLDS[0]] * 9, front)


def splinters(clay, at, along, across, front, width, count=5):
    for i in range(count):
        p = Vector(at) + across * width * (i + .5) / count + front * R.uniform(.008, .026)
        long = R.uniform(.03, .10)
        pipe(clay, [p - along * .04, p + along * long * .4, p + along * long + across * R.uniform(-.012, .012)], lambda t: lerp(.0085, .0010, t), lambda t: mix(srgb('#8a5a30'), srgb('#d6a873'), t), 4)


def scrap(clay, points, front, tone=0.0, pale=False):
    """Torn canvas, seen from both sides: a strip of (a, b) pairs."""
    verts = [p for pair in points for p in pair]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(points) - 1)]
    dusk = [mix(srgb('#33281a'), srgb('#0f1613'), clamp(.5 + noise.noise(p * 14) + tone)) for p in verts]
    if pale:  # curled over: what shows is the unpainted back
        dusk = [mix(srgb('#a8987a'), srgb('#5a4a34'), R.random()) for _ in verts]
    clay.put(verts, faces, dusk, front)
    clay.put([p - front * .0025 for p in verts], faces, [dim(srgb('#8f7c5c'), R.uniform(.35, .6)) for _ in verts], -front)


clay = Clay()
TILT = math.radians(11)
ALONG, UP, FRONT = Vector((math.cos(TILT), 0, math.sin(TILT))), Vector((-math.sin(TILT), 0, math.cos(TILT))), Vector((0, -1, 0))
KNEE = Vector((-.335, .150, 1.585))  # outer corner of the frame, below her right shoulder
WIDTH, DEPTH = .125, .052
rail(clay, KNEE, KNEE + UP * .93, ALONG, FRONT, WIDTH, DEPTH, .030, mitre_a=True, broken=.5)
rail(clay, KNEE, KNEE + ALONG * .70, UP, FRONT, WIDTH, DEPTH, .030, mitre_a=True, broken=.4)
corner(clay, KNEE, ALONG, UP, FRONT, .085, DEPTH)
splinters(clay, KNEE + UP * .90, UP, ALONG, FRONT, WIDTH, 6)
splinters(clay, KNEE + ALONG * .67, ALONG, UP, FRONT, WIDTH, 5)
# rags of the picture still tacked to the wood
sight = KNEE + (ALONG + UP) * WIDTH + FRONT * .014
scrap(clay, [(sight + UP * d - ALONG * .01, sight + UP * (d + R.uniform(-.02, .02)) + ALONG * w + FRONT * w * R.uniform(-.1, .35)) for d, w in ((.02, .07), (.08, .035), (.15, .12), (.20, .05), (.27, .03), (.35, .10), (.41, .145), (.47, .05), (.55, .02), (.62, .075), (.68, .015))], FRONT)
hang = KNEE + ALONG * .60 + UP * .02 + FRONT * .006
scrap(clay, [(hang + ALONG * (.0 - .02 * i) + Vector((0, .010 * math.sin(i), -.075 * i)), hang + ALONG * (.10 - .034 * i + .012 * (i % 2)) + Vector((0, .02 * math.sin(i * 1.4), -.080 * i))) for i in range(5)], FRONT, .2)
# the plate with her name, scratched out
plate = KNEE + ALONG * .235 + UP * .045 + FRONT * (DEPTH + .004)
clay.put([plate + ALONG * x + UP * y + FRONT * z for x, y, z in ((0, 0, 0), (.13, 0, 0), (.13, .042, 0), (0, .042, 0), (.004, .004, .005), (.126, .004, .005), (.126, .038, .005), (.004, .038, .005))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [GOLDS[1]] * 4 + [GOLDS[3]] * 4, FRONT)
# the picture cord: over both shoulders and across her chest, holding it all like the strap of a yoke
cord = curve([KNEE + UP * .19 + ALONG * .06 + FRONT * .045, (-.215, .020, 1.806), (-.130, -.098, 1.700), (-.030, -.150, 1.610), (.070, -.140, 1.640), (.135, -.070, 1.735), (.165, .030, 1.782), KNEE + ALONG * .52 + UP * .08 + FRONT * .045], 4)
for i, p in enumerate(cord):  # it lies on the gown
    if 1.50 < p.z < 1.75 and p.y < .02:
        a = math.atan2(p.x, -(p.y - .0))
        q, n, _, _ = body_surf.frame(a, p.z)
        if (q - p).dot(n) > -.012:
            cord[i] = q + n * .012
pipe(clay, cord, .0062, lambda t: dim(GOLDS[2], .55 + .35 * (round(t * 28) % 2)), 5)
frame = sharpen(clay.object('gilding', GILT), 62)

# ================================================================ shade, nodes
RARELY = [body, head_obj, flap_obj, jaw_obj]
bake([skirt], [skirt, body, train])
bake([skirt_step], [skirt_step, body])
bake([train], [train, skirt], floor=.45)
bake([body], [body, skirt, *arms[-1][:1], *arms[1][:1], head_obj, jaw_obj], floor=.3)
bake([head_obj, flap_obj, jaw_obj], [head_obj, flap_obj, jaw_obj, body], reach=.10, floor=.42, power=1.0)
bake([frame], [frame, body], floor=.35, reach=.2)
for s in (-1, 1):
    bake(arms[s][:1], [*arms[s], body], floor=.35)
    bake(arms[s][1:], arms[s], floor=.35)
    for claw in (False, True):
        bake([hands[s, claw]], [hands[s, claw], arms[s][1]], reach=.08, floor=.4)

counts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}
print('PARTS', counts, sum(counts.values()))

HINGE = {
    'body': Vector((0, 0, WAIST)), 'skirt': Vector((0, 0, WAIST)), 'train': Vector((0, .20, 1.10)), 'head': Vector((0, .024, 1.862)), 'frame': Vector((-.16, .10, 1.72)),
    'flap': C + HS * Vector((.080, .012, 0)), 'jaw': C + HS * Vector((0, .010, -.036)), 'runs': RUNS + Vector((0, 0, .012)),
    'leftArm': SHOULDER[-1], 'rightArm': SHOULDER[1], 'leftForearm': SHOULDER[-1] + Vector((0, 0, -UPPER)), 'rightForearm': SHOULDER[1] + Vector((0, 0, -UPPER)), 'leftHand': WRIST[-1], 'rightHand': WRIST[1], 'drip': CHIN, 'crumb': CHIN}
nodes = {}
nodes['skirt'] = pivot('skirt', HINGE['skirt'], [skirt])
nodes['skirtStep'] = pivot('skirtStep', HINGE['skirt'], [skirt_step])
nodes['train'] = pivot('train', HINGE['train'], [train])
nodes['body'] = pivot('body', HINGE['body'], [body])
nodes['frame'] = pivot('frame', HINGE['frame'], [frame], nodes['body'])
nodes['head'] = pivot('head', HINGE['head'], [head_obj, dark], nodes['body'])
nodes['flap'] = pivot('flap', HINGE['flap'], [flap_obj, glow_obj], nodes['head'])
nodes['jaw'] = pivot('jaw', HINGE['jaw'], [jaw_obj], nodes['head'])
nodes['runs'] = pivot('runs', HINGE['runs'], [runs], nodes['head'])
for s, side in ((-1, 'left'), (1, 'right')):
    nodes[f'{side}Arm'] = pivot(f'{side}Arm', HINGE[f'{side}Arm'], [arms[s][0]], nodes['body'])
    nodes[f'{side}Forearm'] = pivot(f'{side}Forearm', HINGE[f'{side}Forearm'], [arms[s][1]], nodes[f'{side}Arm'])
    nodes[f'{side}Hand'] = pivot(f'{side}Hand', WRIST[s], [hands[s, False]], nodes[f'{side}Forearm'])
    nodes[f'{side}Claw'] = pivot(f'{side}Claw', WRIST[s], [hands[s, True]], nodes[f'{side}Forearm'])
nodes['drip'] = pivot('drip', CHIN, [drop_obj])
nodes['crumb'] = pivot('crumb', CHIN, [crumb])


# ================================================================ the poses
SPARE = ('skirtStep', 'leftClaw', 'rightClaw')  # shrunk to nothing at rest (see `show`)
NOTHING = .001


def show(*names):
    """Which of the doubled parts are seen in this clip."""
    out = {}
    for a, b in (('skirt', 'skirtStep'), ('leftHand', 'leftClaw'), ('rightHand', 'rightClaw')):
        for k, seen in ((a, b not in names), (b, b in names)):
            size = 1.0 if seen else NOTHING
            out[k] = {'s': (size / NOTHING,) * 3 if k in SPARE else (size,) * 3}
    return out


def degrees(m):
    return tuple(math.degrees(a) for a in m.to_euler('XYZ'))


def columns(x, y, z):
    return Matrix((x, y, z)).transposed()


def limb(s, wrist, pole, fingers, palm):
    """Puts a wrist in a place (in the body's own space). `pole` is where the elbow points."""
    side = 'left' if s < 0 else 'right'
    a = SHOULDER[s]
    way = Vector(wrist) - a
    d = min(way.length, UPPER + LOWER - .004)
    way.normalize()
    pole = Vector(pole)
    pole = (pole - way * pole.dot(way)).normalized()
    cosine = (UPPER ** 2 + d ** 2 - LOWER ** 2) / (2 * UPPER * d)
    elbow = a + way * UPPER * cosine + pole * UPPER * math.sqrt(max(0, 1 - cosine ** 2))
    one, two = (elbow - a).normalized(), (a + way * d - elbow).normalized()
    bend = one.angle(two)
    y = (one * math.cos(bend) - two) / math.sin(bend)
    first = columns(y.cross(-one), y, -one)
    both = first @ Matrix.Rotation(-bend, 3, 'X')
    f = Vector(fingers).normalized()
    p = Vector(palm)
    p = (p - f * p.dot(f)).normalized()
    x = p * -s
    hand = columns(x, (-f).cross(x), -f)
    turn = degrees(both.inverted() @ hand)
    return {f'{side}Arm': {'r': degrees(first)}, f'{side}Forearm': {'r': (-math.degrees(bend), 0, 0)}, f'{side}Hand': {'r': turn}, f'{side}Claw': {'r': turn}}


def merge(*poses):
    out = {}
    for pose in poses:
        for k, part in pose.items():
            out[k] = {**out.get(k, {}), **part}
    return out


PARENTS = {'head': 'body', 'jaw': 'head', 'leftArm': 'body', 'rightArm': 'body', 'leftForearm': 'leftArm', 'rightForearm': 'rightArm', 'leftHand': 'leftForearm', 'rightHand': 'rightForearm', 'leftClaw': 'leftForearm', 'rightClaw': 'rightForearm'}


def whereabouts(pose, key, point):
    """Where a point of the resting model is once the pose is taken."""
    p = Vector(point)
    while key:
        part = pose.get(key, {})
        h = HINGE[key.replace('Claw', 'Hand')]
        p = h + Vector(part.get('l', (0, 0, 0))) + Euler([math.radians(a) for a in part.get('r', (0, 0, 0))], 'XYZ').to_matrix() @ (p - h)
        key = PARENTS.get(key)
    return p


def fingertip(pose, side, claw):
    """The lowest point of the fingers in this pose: that is where paint gathers."""
    key = side + ('Claw' if claw else 'Hand')
    return min((whereabouts(pose, key, p) for p in TIPS[-1 if side == 'left' else 1, claw]), key=lambda p: p.z)


def sitter(s):
    for k in SPARE:
        s.nodes[k].delta_scale = (NOTHING,) * 3
    gone = (NOTHING,) * 3

    def held(name, pose, wet, flake, begin=.3):
        """She does not move. A drip grows and lets go; later a crumb of paint comes off."""
        def at(drip_size, crumb, size, spin=0.0):
            return merge(pose, {'drip': {'l': tuple(wet - CHIN), 's': drip_size}, 'crumb': {'l': tuple(crumb - CHIN), 's': (size if isinstance(size, tuple) else (size,) * 3), 'r': (spin, spin * .6, 0)}})
        full = (1.1, 1.1, 2.35)
        wet = wet + Vector((0, 0, .006))
        keys = [(0, at((1, 1, 1), flake, NOTHING)), (.5, at((1, 1, 1.25), flake, NOTHING)), (1.1, at((1.06, 1.06, 1.8), flake, NOTHING)), (1.4333, at(full, flake, NOTHING))]
        # the bead lets go
        t = 1.4667
        keys.append((t, at((1, 1, 1.0), flake, NOTHING)))
        t += 1 / 30
        long = math.sqrt(2 * max(.05, flake.z - .006) / 9.8)
        steps = max(3, math.ceil(long * 30 / 2))
        for i in range(steps + 1):
            k = i / steps
            keys.append((t + round(long * k * 30) / 30, at((1, 1, .85 + .15 * k), Vector((flake.x, flake.y - .02 * k, lerp(flake.z, .006, k * k))), 1.0, 260 * k)))
        land = keys[-1][0]
        rest = Vector((flake.x, flake.y - .02, .004))
        keys += [(land + .1, at((1, 1, 1), rest, 1.0, 260)), (land + .5, at((1, 1, 1), rest, 1.0, 260)), (land + .7, at((1, 1, 1), rest, NOTHING, 260)), (land + .7333, at((1, 1, 1), flake, NOTHING)), (3.0, at((1, 1, 1), flake, NOTHING))]
        s.clip(name, keys)

    still = {'frame': {'r': (0, 0, 0)}, 'train': {'r': (0, 0, 0)}, 'flap': {'r': (0, 0, 0)}, 'jaw': {'r': (0, 0, 0)}, 'runs': {'s': (1, 1, .8)}}
    crack = lambda pose: whereabouts(pose, 'head', face(.020, -.012)) + Vector((0, -.012, 0))

    # as in the portrait: hands folded, eyes lowered
    one = merge(still, show(), {'body': {'r': (3, 0, 0)}, 'head': {'r': (13, 4, -7)}, 'runs': {'s': (NOTHING,) * 3}},
                limb(1, (.088, -.205, 1.290), (.9, .35, -.5), (-1, -.10, -.42), (.05, 1, -.15)),
                limb(-1, (-.082, -.168, 1.268), (-.9, .35, -.5), (1, -.12, -.36), (0, 1, -.1)))
    held('pose_1', one, fingertip(one, 'right', False), crack(one))

    # a hand held out to be kissed
    two = merge(still, show(), {'body': {'r': (5, 2, 7)}, 'head': {'r': (5, 18, -9)}, 'train': {'r': (0, 0, -5)}, 'flap': {'r': (0, 0, .6)}, 'runs': {'s': (NOTHING,) * 3}},
                limb(1, (.215, -.500, 1.640), (.75, .1, -1), (-.16, -.84, -.52), (-.10, -.35, -.92)),
                limb(-1, (-.070, -.180, 1.300), (-.9, .4, -.4), (1, -.10, -.55), (.05, 1, -.1)))
    held('pose_2', two, fingertip(two, 'right', False), crack(two))

    # caught in the middle of a step
    three = merge(still, show('skirtStep', 'leftClaw', 'rightClaw'), {'body': {'r': (19, 3, 12), 'l': (0, -.035, -.012)}, 'head': {'r': (-13, -7, -9)}, 'train': {'r': (0, 0, -7), 'l': (.02, .10, 0)}, 'frame': {'r': (-5, 0, -4)}, 'flap': {'r': (0, 0, 3)}, 'jaw': {'r': (2.5, 0, 0)}},
                  limb(-1, (-.165, -.610, 1.735), (-.8, .1, -1), (.08, -.86, .42), (.12, -.55, -.85)),
                  limb(1, (.340, .150, 1.170), (.6, 1, .1), (.35, .15, -1), (-.6, .5, -.2)))
    held('pose_3', three, fingertip(three, 'left', True), crack(three))

    # close enough to touch
    four = merge(still, show('leftClaw', 'rightClaw'), {'body': {'r': (13, 5, 0)}, 'head': {'r': (0, 37, 5)}, 'frame': {'r': (0, -3, 0)}, 'flap': {'r': (0, 0, 9)}, 'jaw': {'r': (8.5, 0, 0)}, 'runs': {'s': (1, 1, 1.0)}},
                 limb(-1, (-.285, -.490, 1.760), (-.9, .3, -.7), (-.22, -.52, .84), (.25, -1, -.35)),
                 limb(1, (.300, -.520, 1.560), (.9, .3, -.6), (.30, -.70, .62), (-.25, -1, -.45)))
    held('pose_4', four, whereabouts(four, 'jaw', CHIN - Vector((0, 0, .066))) + Vector((0, 0, .01)), crack(four))

    # ------------------------------------------------ she takes you
    quiet = {'drip': {'s': gone}, 'crumb': {'s': gone}}
    claws = show('skirtStep', 'leftClaw', 'rightClaw')

    def lunge(push, lean, head, flap, jaw, run, left, right, frame=0.0, sway=0.0):
        return merge(still, claws, quiet, {
            'root': {'l': (0, -push, 0)}, 'body': {'r': (lean, sway * .4, sway)}, 'head': {'r': head}, 'flap': {'r': (0, 0, flap), 'l': (.0004 * flap, 0, 0)}, 'jaw': {'r': (jaw, 0, 0)}, 'runs': {'s': (1.0, 1.0, run)},
            'frame': {'r': (frame, 0, frame * .5)}, 'train': {'r': (0, 0, sway * .8), 'l': (0, .06 + push * .25, 0)}}, limb(-1, *left), limb(1, *right))
    wide_l, wide_r = ((-.44, -.300, 1.870), (-1, .4, -.4), (-.35, -.25, .9), (.3, -1, -.1)), ((.46, -.270, 1.830), (1, .4, -.4), (.35, -.25, .9), (-.3, -1, -.1))
    near_l, near_r = ((-.270, -.530, 1.990), (-1, .2, -.5), (.02, -.80, .60), (.60, -.60, -.5)), ((.270, -.540, 1.950), (1, .2, -.5), (-.02, -.80, .60), (-.60, -.60, -.5))
    shut_l, shut_r = ((-.195, -.530, 2.010), (-1, .1, -.5), (.35, -.80, .45), (.85, .10, -.45)), ((.195, -.540, 1.980), (1, .1, -.5), (-.35, -.80, .45), (-.85, .10, -.45))
    s.clip('grab', [
        (0.0000, lunge(0, 13, (0, 34, 5), 9, 8.5, 1.0, four_l := ((-.285, -.490, 1.760), (-.9, .3, -.7), (-.22, -.52, .84), (.25, -1, -.35)), four_r := ((.300, -.520, 1.560), (.9, .3, -.6), (.30, -.70, .62), (-.25, -1, -.45)))),
        (0.1000, lunge(-.07, -7, (16, 24, 0), 6, 2, .8, wide_l, wide_r, 5)),
        (0.1667, lunge(-.08, -9, (20, 12, 0), 5, 1, .8, wide_l, wide_r, 7)),
        (0.2333, lunge(.34, 24, (-25, -5, 0), 18, 25, 1.9, near_l, near_r, -9)),
        (0.3000, lunge(.40, 28, (-30, 7, 3), 27, 31, 2.4, near_l, near_r, 4, 3)),
        (0.3667, lunge(.38, 26, (-26, -8, -4), 22, 27, 2.7, near_l, near_r, -3, -3)),
        (0.4667, lunge(.41, 28, (-30, 9, 4), 30, 33, 3.2, shut_l, shut_r, 2, 3)),
        (0.5667, lunge(.42, 27, (-27, -7, -3), 26, 29, 3.7, shut_l, shut_r, -2, -2)),
        (0.7000, lunge(.44, 29, (-30, 6, 3), 33, 35, 4.3, shut_l, shut_r, 1, 2)),
        (0.9000, lunge(.45, 30, (-31, 2, 0), 37, 37, 5.0, shut_l, shut_r)),
    ])

    # ------------------------------------------------ and she runs, like any wet picture
    def melt(tall, spread, body_tall, head, sink, arm_l, arm_r, stretch=1.0, run=1.0, flap=4.0, jaw=4.0, lean=(0, 0, 0), frame=(0, 0, 0), drop=0.0, back=0.0):
        """`tall` squashes the gown, `body_tall` what stands on it, `sink` lets the head slide into the collar."""
        size = (spread, spread, tall)
        top = -WAIST * (1 - tall)
        pose = merge(still, show('leftClaw', 'rightClaw'), quiet, {
            'skirt': {'s': size, 'l': (0, 0, top)}, 'body': {'s': (lerp(1, spread, .7), lerp(1, spread, .7), body_tall), 'l': (0, back, top), 'r': lean},
            'train': {'s': (lerp(1, spread, .5), 1 + (spread - 1) * .2, max(.12, tall)), 'l': (0, 0, -1.10 * (1 - max(.12, tall)) - (0.0 if tall > .12 else .0))},
            'head': {'r': head, 'l': (0, 0, -sink), 's': (1 + sink * 1.6, 1 + sink * 1.2, 1 - sink * 1.4)}, 'flap': {'r': (0, 0, flap)}, 'jaw': {'r': (jaw, 0, 0)}, 'runs': {'s': (1, 1, run)},
            'frame': {'r': frame, 'l': (0, 0, -drop)}}, limb(-1, *arm_l), limb(1, *arm_r))
        for side in ('left', 'right'):
            pose[f'{side}Forearm']['s'] = (lerp(1, .8, stretch - 1), lerp(1, .8, stretch - 1), stretch)
        return pose
    fall_l, fall_r = ((-.30, -.200, 1.130), (-1, .6, .1), (-.1, -.3, -1), (.8, .3, -.1)), ((.31, -.230, 1.110), (1, .6, .1), (.1, -.3, -1), (-.8, .3, -.1))
    hang_l, hang_r = ((-.25, -.060, 1.050), (-1, .5, .1), (0, -.1, -1), (1, .2, 0)), ((.25, -.070, 1.045), (1, .5, .1), (0, -.1, -1), (-1, .2, 0))
    s.clip('banish', [
        (0.0000, melt(1, 1, 1, (0, 30, 5), 0, four_l, four_r, run=1.0, flap=9, jaw=8.5, lean=(13, 5, 0))),
        (0.1000, melt(1, 1, 1.03, (-24, -8, 0), 0, wide_l, wide_r, run=1.6, flap=30, jaw=24, lean=(-13, 0, 6), frame=(-6, 0, 0), back=.03)),
        (0.2333, melt(.98, 1.02, 1.00, (-18, 10, 6), .01, wide_l, wide_r, run=2.6, flap=34, jaw=30, lean=(-8, 0, -4), frame=(-3, 4, 0))),
        (0.4333, melt(.86, 1.08, .92, (18, 14, 0), .05, fall_l, fall_r, 1.12, 3.6, 26, 24, (6, 4, -2), (0, 9, 0), .04)),
        (0.6333, melt(.62, 1.20, .74, (32, 20, 0), .12, hang_l, hang_r, 1.32, 4.2, 20, 20, (9, 7, 0), (4, 16, 0), .10)),
        (0.8333, melt(.34, 1.38, .46, (38, 26, 0), .20, hang_l, hang_r, 1.45, 4.0, 16, 16, (10, 8, 0), (8, 22, 0), .16)),
        (1.0333, melt(.12, 1.62, .17, (34, 30, 0), .26, hang_l, hang_r, 1.45, 3.0, 12, 12, (7, 5, 0), (10, 22, 0), .18)),
        (1.1667, melt(.035, 1.80, .045, (20, 30, 0), .28, hang_l, hang_r, 1.4, 2.0, 10, 10, (2, 2, 0), (6, 16, 0), .18)),
        (1.3000, melt(.022, 1.88, .022, (10, 30, 0), .28, hang_l, hang_r, 1.4, 1.5, 10, 10, (0, 0, 0), (2, 12, 0), .18)),
    ])


# ================================================================ a smaller file: channels that never change need two keys, not ninety
def slim(path):
    with open(path, 'rb') as f:
        data = f.read()
    size = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + size])
    blob_ = data[20 + size + 8:]
    views, accessors = doc['bufferViews'], doc['accessors']
    KIND = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}

    def floats(i):
        a = accessors[i]
        n = KIND[a['type']]
        at = views[a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(blob_, '<f4', a['count'] * n, at).reshape(a['count'], n)
    used, extra = set(), []
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            used |= set(prim['attributes'].values()) | {prim['indices']}
    fresh, times = [], {}

    def store(array, kind):
        key = (array.tobytes(), kind)
        if key not in times:
            entry = {'componentType': 5126, 'count': len(array), 'type': kind}
            if kind == 'SCALAR':
                entry['min'], entry['max'] = [float(array.min())], [float(array.max())]
            fresh.append((entry, array.astype('<f4').tobytes()))
            times[key] = len(fresh) - 1
        return times[key]
    # a channel that keeps its resting value in every clip says nothing
    REST = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
    busy = set()
    for anim in doc.get('animations', []):
        for c in anim['channels']:
            node, path_ = c['target']['node'], c['target']['path']
            if np.abs(floats(anim['samplers'][c['sampler']]['output']) - np.array(doc['nodes'][node].get(path_, REST[path_]))).max() > 1e-4:
                busy.add((node, path_))
    for anim in doc.get('animations', []):
        kept = [c for c in anim['channels'] if (c['target']['node'], c['target']['path']) in busy]
        anim['samplers'] = [anim['samplers'][c['sampler']] for c in kept]
        anim['channels'] = [{**c, 'sampler': i} for i, c in enumerate(kept)]
        for sampler in anim['samplers']:
            t, v = floats(sampler['input']), floats(sampler['output'])
            keep = np.ones(len(t), bool)
            if len(t) > 2 and np.abs(v - v[0]).max() < 1e-5:
                keep[1:-1] = False
            elif len(t) > 2:  # drop keys that lie on the straight line between their neighbours
                last = 0
                for i in range(1, len(t) - 1):
                    k = (t[last + 1:i + 1] - t[last]) / (t[i + 1] - t[last])
                    if np.abs(v[last] + (v[i + 1] - v[last]) * k - v[last + 1:i + 1]).max() < 8e-4:
                        keep[i] = False
                    else:
                        last = i
            sampler['input'], sampler['output'] = store(t[keep], 'SCALAR'), store(v[keep], 'VEC4' if v.shape[1] == 4 else 'VEC3')
    out, new_views, new_accessors, where = bytearray(), [], [], {}
    for i in sorted(used):
        a = dict(accessors[i])
        view = views[a['bufferView']]
        start_ = view.get('byteOffset', 0)
        new_views.append({**view, 'buffer': 0, 'byteOffset': len(out)})
        out += blob_[start_:start_ + view['byteLength']]
        out += b'\0' * (-len(out) % 4)
        a['bufferView'] = len(new_views) - 1
        where[i] = len(new_accessors)
        new_accessors.append(a)
    base = len(new_accessors)
    keys = b''.join(raw for _, raw in fresh)
    if keys:
        at = 0
        new_views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(keys)})
        for entry, raw in fresh:
            new_accessors.append({**entry, 'bufferView': len(new_views) - 1, 'byteOffset': at})
            at += len(raw)
        out += keys
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            prim['attributes'] = {k: where[i] for k, i in prim['attributes'].items()}
            prim['indices'] = where[prim['indices']]
    for anim in doc.get('animations', []):
        for sampler in anim['samplers']:
            sampler['input'] += base
            sampler['output'] += base
    doc['bufferViews'], doc['accessors'], doc['buffers'] = new_views, new_accessors, [{'byteLength': len(out)}]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(out)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
    print(f'SLIM {os.path.basename(path)}: {len(data) // 1024} KB -> {os.path.getsize(path) // 1024} KB')


import moves
moves.CREATURES['sitter'] = (sitter, 'float')
def export(name, clips):
    """Like the kit's export, but it keeps channels that stand still: a held pose is made of nothing else."""
    path = os.path.join(MODELS, f'{name}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=clips, export_animation_mode='NLA_TRACKS', export_merge_animation='NLA_TRACK',
                              export_anim_slide_to_zero=True, export_force_sampling=True, export_optimize_animation_keep_anim_object=True, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    return path


finish('sitter', previews=())
slim(export('sitter', True))


# ================================================================ the empty frame on the wall
def empty_frame():
    start(SEED + 1)
    R.seed(SEED + 1)
    materials()
    front, X, Z = Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))
    W, LOW, HIGH, wide_, deep = .75, .9, 3.2, .165, .078
    clay = Clay()
    for a, b, inward in (((-W, 0, LOW), (W, 0, LOW), Z), ((-W, 0, HIGH), (W, 0, HIGH), -Z), ((-W, 0, LOW), (-W, 0, HIGH), X), ((W, 0, LOW), (W, 0, HIGH), -X)):
        rail(clay, a, b, inward, front, wide_, deep, .1, True, True, leaf=.33, mould=PLAIN, back=False)
    for x in (-1, 1):
        for z, up in ((LOW, 1), (HIGH, -1)):
            corner(clay, (x * (W - .012), 0, z + up * .012), Vector((-x, 0, 0)), Vector((0, 0, up)), front, .115, deep * .92, spread=(4, 86))
    plate = Vector((-.13, -deep - .004, LOW + .045))
    clay.put([plate + Vector(p) for p in ((0, 0, 0), (.26, 0, 0), (.26, 0, .07), (0, 0, .07), (.006, -.008, .006), (.254, -.008, .006), (.254, -.008, .064), (.006, -.008, .064))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [GOLDS[1]] * 4 + [GOLDS[3]] * 4, front)
    gilt = sharpen(clay.object('gilding', GILT), 50)

    # what is left of the picture: a dark room, and bare linen where she sat
    x1, z0, z1 = W - wide_ + .012, LOW + wide_ - .012, HIGH - wide_ + .012
    half = [(.47, z0), (.430, 1.22), (.365, 1.43), (.285, 1.61), (.222, 1.72), (.205, 1.785), (.295, 1.825), (.345, 1.92), (.338, 2.07), (.320, 2.21), (.285, 2.335), (.210, 2.425), (.120, 2.470), (.071, 2.50), (.064, 2.565), (.090, 2.610), (.115, 2.69), (.121, 2.79), (.102, 2.865), (.064, 2.898), (.071, 2.945), (.040, 2.985)]
    left = [(-x * 1.05 - .01, z) for x, z in half[1:]]
    ghost = [Vector(p) for p in half] + [Vector(p) for p in left[::-1]] + [Vector((-.50, z0))]
    ghost = [q for a, b in zip(ghost, ghost[1:] + ghost[:1]) for q in (wander([tuple(a), tuple(b)], .09, .008)[:-1] if a.y > z0 + .001 or b.y > z0 + .001 else [a])]
    a0, b0 = ghost[0], next(p for p in reversed(ghost) if p.y < z0 + .001)
    ring = ghost[:ghost.index(b0) + 1]
    around_ = ring + [Vector((-x1, z0)), Vector((-x1, z1)), Vector((x1, z1)), Vector((x1, z0))]
    clay = Clay()
    Y = -.030

    def dusk(p):
        c = mix(srgb('#6a4c28'), srgb('#161a14'), .35 + 1.0 * math.hypot(p.x, (p.y - 2.4) * .7) + .45 * noise.fractal(Vector((p.x * 9, p.y * 5, 0)), 1, 2, 3))
        return mix(c, srgb('#5a1f1a'), .8 * ease(p.x, .33, .42) * (.6 + .4 * math.sin(p.x * 60 + p.y * 3)) * ease(p.y, 1.3, 1.7))  # a curtain she sat beside
    verts, faces = fill(around_, grid(around_, .135))
    clay.put([(p.x, Y - .006 + .006 * noise.noise(Vector((p.x * 5, p.y * 5, 1))), p.y) for p in verts], faces, [dusk(p) for p in verts], front)
    verts, faces = fill(ring, grid(ring, .13))
    linen = [mix(srgb('#b9ab8c'), srgb('#7f7156'), .40 + .8 * noise.fractal(Vector((p.x * 7, p.y * 4, 2)), 1, 2, 3) + (.5 if off_edge(p, ring) < .01 else 0)) for p in verts]
    clay.put([(p.x, Y, p.y) for p in verts], faces, linen, front)
    n = len(ring)  # the broken edge of the paint round her outline
    clay.put([(p.x, Y - .008, p.y) for p in ring] + [(p.x * .985, Y + .001, p.y - .004) for p in ring], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], [srgb('#d8c49a')] * n + [srgb('#2a1c10')] * n, front)
    # under the paint: the charcoal lines the painter began with
    coal = srgb('#3a2c22')
    oval = lambda cx, cz, rx, rz, a, b, n=9: [(cx + rx * math.sin(math.radians(lerp(a, b, i / n))), cz + rz * math.cos(math.radians(lerp(a, b, i / n)))) for i in range(n + 1)]
    for path, w in ((oval(-.004, 2.735, .086, .118, -160, 175, 12), .0045), ([(-.002, 2.85), (.004, 2.75), (.000, 2.60)], .0030), ([(-.080, 2.755), (-.01, 2.745), (.078, 2.752)], .0030), (oval(-.03, 1.815, .070, .036, -30, 330, 9), .0045), (oval(.045, 1.80, .062, .032, -90, 200, 9), .0040), ([(-.120, 1.70), (.0, 1.665), (.125, 1.70)], .0040), ([(-.10, 2.44), (-.075, 2.16), (.0, 1.86)], .0040), ([(.12, 2.44), (.085, 2.16), (.012, 1.86)], .0040)):
        pts = curve([(x, z, 0) for x, z in path], 2 if len(path) > 5 else 4)
        ribbon(clay, [(Vector((p.x, Y, p.y)), front) for p in pts[::1 if len(path) < 6 else 2]], w, coal, .0012)
    for i in range(5):  # green that came off on her way out, down over the wood
        x = -.38 + i * .18 + R.uniform(-.05, .05)
        z = R.uniform(1.12, 1.42)
        end = R.choice((1.02, .97, .93))
        pipe(clay, [(x, Y - .004, z), (x + .004, Y - .010, z0 + .02), (x + .002, -deep * .55, z0 - .03), (x + .003, -deep - .006, end + .02), (x + .003, -deep - .006, end)], lambda t: (.003, .009, .008, .013, .004)[round(t * 4)], ramp(GREENS, .60), 4)
    # tears, with the canvas curling out of them
    hole = Clay()
    for tear_ in ([(.13, 2.36), (.26, 2.42), (.40, 2.60), (.47, 2.78)], [(-.10, 2.40), (-.27, 2.36), (-.43, 2.20), (-.52, 1.98)], [(.05, 1.62), (.02, 1.45), (.07, 1.27), (.03, 1.12)]):
        pts = curve([(x, z, 0) for x, z in tear_], 3)
        banks = []
        for i, p in enumerate(pts):
            t = i / (len(pts) - 1)
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            w = .019 * math.sin(math.pi * t) ** .6 * R.uniform(.45, 1.5) + .001
            banks.append((Vector((p.x - d.y * w, Y - .0125, p.y + d.x * w)), Vector((p.x + d.y * w, Y - .0125, p.y - d.x * w)), Vector((-d.y, 0, d.x)), math.sin(math.pi * t)))
        hole.put([q for a, b, *_ in banks for q in (a, b)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(banks) - 1)], [(1, 1, 1)] * 2 * len(banks), front)
        for sign in (0, 1):  # a lip of canvas on either side
            lip = []
            for i, bank in enumerate(banks):
                away = bank[2] * (1 if sign == 0 else -1)
                curl = bank[3] * R.uniform(.012, .055)
                lip.append((bank[sign] - away * .003, bank[sign] + away * curl * .55 + front * curl * .8))
            scrap(clay, lip, front, pale=True)
    canvas, black = clay.object('canvas'), hole.object('hole', VOID)
    print('FRAMEPARTS', len(gilt.data.polygons), len(canvas.data.polygons), len(black.data.polygons))
    bake([gilt, canvas], [gilt, canvas], reach=.18, floor=.4)
    pivot('frame_empty', (0, 0, 0), [gilt, canvas, black])
    for obj in bpy.data.objects:
        if 'hinge' in obj:
            del obj['hinge']
    path = os.path.join(MODELS, 'sitter_frame.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    print('FRAME', sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons), 'triangles', os.path.getsize(path) // 1024, 'KB')


empty_frame()
