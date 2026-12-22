"""The Winter Garden: the hotel's Victorian conservatory at night, taken over by its plants. Its pieces, plan and checks. Run with

    blender --background --factory-startup --threads 4 --python blender/glasshouse_room.py

Same conventions as library.py and exit_room.py, whose piece builder and helpers are reused: pieces at the origin (metres,
Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = distance from the entrance.
The beds are whatever `walk` leaves over: it gives the distance to the nearest path (below 0 = on the path), and the kerbs,
the soil, the mosaic and the colliders all follow from it.
"""
import json
import os
import struct
import shutil
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import exit_room as ex
from exit_room import *
from courtyard import lantern

W, L, H = lib.W, lib.L, lib.H = 22.0, 34.0, 8.4
PITCH = L / 8
WHITE, RUSTY, VERD = rgb('#9ba095'), rgb('#6b4a35'), rgb('#4d6a5e')
STONE, BRICK, MORTAR = rgb('#777468'), rgb('#6e3a2b'), rgb('#2a2420')
SOIL, WOOD, DARKWOOD = rgb('#2b1d15'), rgb('#6a4630'), rgb('#3c261a')
CLAY, WICKER, ZINC = rgb('#8e4d34'), rgb('#a5834f'), rgb('#6d7678')
LEAF, FERN, BANANA, DEEP = rgb('#3f6a38'), rgb('#2f5f3a'), rgb('#5a8038'), rgb('#234a3c')
IVY, BARK, PLUM, DEAD = rgb('#35552c'), rgb('#463a30'), rgb('#4b2234'), rgb('#7a5a2c')
IVORY, BLUSH, WINE = rgb('#e2d6bd'), rgb('#b5716a'), rgb('#5a1420')
CREAM, TERRA, SLATE, OCHRE, INK = rgb('#766e5c'), rgb('#613427'), rgb('#2c414f'), rgb('#705631'), rgb('#1a2024')
MURK = rgb('#0d1d1c')
WARM, COLD = np.array([1.5, .85, .38]), np.array([.62, .85, 1.35])
DRAFT = os.path.join(tempfile.gettempdir(), 'glasshouse-draft')
BAD = []
def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- where people walk
def rbox(x, d, x0, x1, d0, d1, r):
    qx, qd = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(d - (d0 + d1) / 2) - (d1 - d0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qd, 0)) + np.minimum(np.maximum(qx, qd), 0) - r


def way(x, d, points, half):
    best = np.full(np.shape(x), 99.0)
    for (a, b), (c, e) in zip(points, points[1:]):
        t = np.clip(((x - a) * (c - a) + (d - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(x - a - t * (c - a), d - b - t * (e - b)))
    return best - half


def smooth_min(parts, k):
    out = parts[0]
    for f in parts[1:]:
        h = np.clip(.5 + .5 * (f - out) / k, 0, 1); out = f * (1 - h) + out * h - k * h * (1 - h)
    return out


MAIN = [(1.2, 3.2), (2.7, 5.4), (3.0, 7.6), (2.9, 10.2), (2.2, 12.6)]
SIDE = [(-7.9, 2.4), (-7.9, 8.6), (-7.2, 10.3), (-5.4, 11.6), (-3.4, 13.4)]
turned = lambda points: [(-x, L - d) for x, d in points]


def walk(x, d):
    """Distance to the paths: the same S from both doors, turned half round about the pool."""
    x, d = np.asarray(x, float), np.asarray(d, float)
    half = []
    for u, v in ((x, d), (-x, L - d)):
        half += [rbox(u, v, -4.4, 4.4, -3, 4.65, 1.0), rbox(u, v, -13, 1, -3, 3.8, .5), rbox(u, v, 0, 13, -3, 3.7, .5), way(u, v, MAIN, 1.45), way(u, v, SIDE, 1.40), rbox(u, v, -13, -7, 6.8, 9.2, .3)]
    half += [np.hypot(x, d - 17) - 5.92, rbox(x, d, -9.6, -3, 25.95, 29.2, .5), np.hypot(x - 6.95, d - 19.1) - 1.45, rbox(x, d, -6.85, -4.8, 18.05, 20.15, .1)]
    return smooth_min(half, .35)


def slope(x, d, e=.03):
    g = Vector((float(walk(x + e, d) - walk(x - e, d)), float(walk(x, d + e) - walk(x, d - e))))
    return g.normalized() if g.length > 1e-6 else Vector((1, 0))


def outlines(step=.55):
    """The edges of the paths as chains of evenly spaced points, by marching squares."""
    h = .25; xs, ds = np.linspace(-10.7, 10.7, 87), np.linspace(.3, 33.7, 135)
    f = walk(xs[:, None], ds[None, :])
    links = {}
    def cut(a, b):
        fa, fb = f[a], f[b]; t = fa / (fa - fb)
        key = (min(a, b), max(a, b))
        return key, (xs[a[0]] + (xs[b[0]] - xs[a[0]]) * t, ds[a[1]] + (ds[b[1]] - ds[a[1]]) * t)
    at = {}
    for i in range(len(xs) - 1):
        for j in range(len(ds) - 1):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            hit = [cut(c[k], c[(k + 1) % 4]) for k in range(4) if (f[c[k]] > 0) != (f[c[(k + 1) % 4]] > 0)]
            for (ka, pa), (kb, pb) in zip(hit[::2], hit[1::2]):
                at[ka], at[kb] = pa, pb; links.setdefault(ka, []).append(kb); links.setdefault(kb, []).append(ka)
    chains, left = [], set(links)
    while left:
        first = next((k for k in sorted(left) if len(links[k]) == 1), None) or min(left)
        chain, now = [first], first; left.discard(first)
        while True:
            now = next((k for k in links[now] if k in left), None)
            if now is None: break
            chain.append(now); left.discard(now)
        closed = first in links[chain[-1]] and len(chain) > 2
        pts = [Vector(at[k]) for k in chain] + ([Vector(at[first])] if closed else [])
        run = [0.0]
        for a, b in zip(pts, pts[1:]): run.append(run[-1] + (b - a).length)
        if run[-1] < 1: continue
        n = max(4, round(run[-1] / step)); out = []
        for k in range(n if closed else n + 1):
            s = run[-1] * k / n; i = min(len(run) - 2, max(0, int(np.searchsorted(run, s)) - 1))
            q = pts[i].lerp(pts[i + 1], (s - run[i]) / max(1e-6, run[i + 1] - run[i]))
            for _ in range(3): q = q - slope(*q) * float(walk(*q))
            out.append(q)
        # The path must lie to the right of the way the chain runs.
        a, b = out[0], out[1]; t = (b - a).normalized()
        if Vector((t.y, -t.x)).dot(slope(*((a + b) / 2))) > 0: out.reverse()
        chains.append((out, closed))
    return chains


def moon(x, d):
    """Bars of moonlight on the floor, 0 to 1."""
    s = ((d + .5 * x) / 2.125) % 1
    bar = min(1, max(0, min(s - .10, .72 - s) / .12))
    patch = max(0, 1 - ((x + .8) / 7.6) ** 2) * min(1, max(0, .9 + 1.4 * noise.noise(Vector((x * .23, d * .19, 3)))))
    return bar * patch


# ---------------------------------------------------------------- building helpers
def share(obj, dirt, turn=.70, near=.48):
    """Adds soot, moss and rust, then shares corners between faces that meet at less than 44 degrees in nearly the same colour."""
    old = obj.data; n = len(old.vertices); co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4); mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    shiny = [m.name.startswith('glow') for m in old.materials]; groups, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        c = col[v, :3]
        if dirt and not shiny[mat[v]]:
            q = Vector(co[v]); k = min(1, max(0, .5 + .95 * noise.fractal(q * 1.5 + Vector((7.3, 1.1, 3.7)), 1.0, 2.0, 4))) * dirt
            c = c * (1.1 - .55 * k) * (1 - .3 * dirt * max(0, 1 - co[v, 2] / .5) if co[v, 2] < .5 else 1)
            col[v, :3] = c = c * (1 - .45 * k) + c.mean() * RUST * .45 * k
        spot = groups.setdefault((*np.round(co[v] * 1500).astype(int).tolist(), int(mat[v])), [])
        for w in spot:
            if shiny[mat[v]] or no[v] @ no[w] > turn and np.abs(c - col[w, :3]).max() < .012 + near * col[w, :3].max(): back[v] = back[w]; break
        else: spot.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(old.name + '_w'); mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.validate(); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh; bpy.data.meshes.remove(old); return obj


class Bit(Part):
    def __init__(self, name, mat='iron'):
        super().__init__(name); self.mat = mat

    def done(self, reach=.45, floor=.25, lamps=(), dirt=1.0, plain=(), **how):
        self.mats = [dict(plain).get(m, m) for m in self.mats]
        return share(self.build(reach, floor, lamps), dirt, **how)

    def clip(self, axis, low, high):
        for q in self.points: q[axis] = min(high, max(low, q[axis]))

    def aim(self, pts, toward, tone, ao=True):
        """A face that looks at the point `toward`."""
        a, b, c = (Vector(q) for q in pts[:3])
        if (b - a).cross(c - a).dot(Vector(toward) - a) < 0:
            pts = pts[::-1]
            if isinstance(tone, list): tone = tone[::-1]
        self.face(pts, tone, ao)

    def bar(self, pts, out, w, h, tone):
        """A glazing bar: three sides, `w` to each side of the line and `h` proud of it. `out` gives the way it stands out at each point."""
        pts = [Vector(q) for q in pts]; rows = []
        for i, q in enumerate(pts):
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            o = Vector(out(i) if callable(out) else out); o = (o - along * o.dot(along)).normalized(); s = along.cross(o)
            rows.append(self.add([q + s * w, q + s * w + o * h, q - s * w + o * h, q - s * w], [tone * .7, tone * 1.15, tone * 1.15, tone * .7]))
        for a, b in zip(rows, rows[1:]):
            for k in range(3): self.tie((a + k, b + k, b + k + 1, a + k + 1))

    def blade(self, pts, width, tone, fold=.25, vein=1.3, up=(0, 0, 1), jag=0.0, across=1, root=.6):
        """A leaf along `pts`: a midrib with `across` strips to each side, folded up by `fold`."""
        pts = [Vector(q) for q in pts]; n, rows = len(pts), []; side = (pts[-1] - pts[0]).cross(Vector(up)); side = side.normalized() if side.length > .02 else Vector((1, 0, 0))
        m = 2 * across + 1
        for i, q in enumerate(pts):
            t = i / (n - 1); along = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            s = along.cross(Vector(up)); s = s.normalized() if s.length > .15 else side
            if s.dot(side) < 0: s = -s
            side = s; o = s.cross(along)
            w = width(t) * (1 - jag * (i % 2)); shade = tone * (root + (1.2 - root) * t)
            rows.append(self.add([q + s * w * k / across + o * abs(w) * fold * (abs(k) / across) ** 1.5 for k in range(-across, across + 1)], [shade * (vein if k == 0 else 1.0 - .22 * (abs(k) == across)) for k in range(-across, across + 1)]))
        for a, b in zip(rows, rows[1:]):
            for k in range(m - 1): self.tie((a + k, a + k + 1, b + k + 1, b + k))

    def frond(self, pts, n, length, tone, droop=.25, width=.05, rib=.018, lean=.55):
        """A feather: pairs of leaflets along a bent stem."""
        pts = [Vector(q) for q in pts]; m = len(pts) - 1
        self.blade(pts, lambda t: rib * (1.2 - t), tone * .7, 0, 1.2)
        for i in range(n):
            t = (i + .6) / n * m; k = min(m - 1, int(t)); c = pts[k].lerp(pts[k + 1], t - k); t /= m
            along = (pts[k + 1] - pts[k]).normalized(); s = along.cross(Vector((0, 0, 1))).normalized(); o = s.cross(along)
            for w in (-1, 1):
                way_ = (s * w + along * (lean + .5 * t)).normalized(); far = length(t); shade = tone * rng.uniform(.75, 1.2)
                mid = c + way_ * far * .42 + o * far * .07; tip = c + way_ * far - Vector((0, 0, droop * far))
                q = [c, mid - along * width, tip, mid + along * width]
                a = self.add(q if w > 0 else q[::-1], [shade * .55, shade, shade * 1.35, shade] if w > 0 else [shade, shade * 1.35, shade, shade * .55])
                self.tie(range(a, a + 4))

    def leaf(self, at, normal, size, tone, spin):
        n = Vector(normal).normalized(); a = Matrix.Rotation(spin, 3, n) @ n.orthogonal().normalized(); b = n.cross(a); c = Vector(at)
        self.face([c - a * size, c - b * size * .6 + n * size * .25, c + a * size, c + b * size * .6 + n * size * .25], [tone * .65, tone, tone * 1.3, tone], False)

    def take(self, obj, tone, matrix=Matrix()):
        first = self.add([matrix @ v.co for v in obj.data.vertices], [tone(v.co) if callable(tone) else tone for v in obj.data.vertices])
        for f in obj.data.polygons: self.tie([first + i for i in f.vertices])
        bpy.data.objects.remove(obj)


def frame(at, axis, up=(0, 0, 1)):
    """A matrix whose Z looks along `axis`, with Y as near to `up` as it can be."""
    z = Vector(axis).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Vector(at); return m


def ring(r, n=8, z=0, x=0, y=0): return [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n + 1))]


# ---------------------------------------------------------------- the glass shell
IN, EAVE, COL, LAN = 10.74, 4.45, 6.2, 1.5  # glass line, eaves, column line, half width of the lantern
def aisle(t): return COL + (IN - COL) * math.cos(t * PI / 2), EAVE + 1.12 * math.sin(t * PI / 2)
def nave(t): return LAN + (COL - LAN) * math.cos(t * PI / 2), 5.88 + 1.62 * math.sin(t * PI / 2)
def top(x):
    x = abs(x)
    if x < LAN - .001: return 7.95 + .41 * (1 - x / LAN)
    if x <= COL: return 5.88 + 1.62 * math.sqrt(max(0, 1 - ((x - LAN) / (COL - LAN)) ** 2))
    return EAVE + 1.12 * math.sqrt(max(0, 1 - ((x - COL) / (IN - COL)) ** 2))


def bay(name, seed, broken=()):
    """Half of a 4.25 m bay, from the side wall to the ridge. Origin at the wall line, room toward -Y."""
    rng.seed(seed); p = Bit(name); half = PITCH / 2
    P = lambda x, X, z: (x, X - 11, z)  # X = distance from the middle of the room
    heart = (0, -8, 3.2)
    # Low wall of brick with a stone sill.
    with p.wall((0, -.32, 0)):
        quad(p, -half, half, 0, .84, -.01, MORTAR)
        bricks(p, -half, half, .16, .80, 0, None, .607, .213, BRICK)
    p.sweep([(-half, -.32), (half, -.32)], [(.05, 0, .8), (.05, .12), (.02, .16, 1.3), (0, .165, .8)], STONE, False)
    p.sweep([(-half, -.32), (half, -.32)], [(0, .78, .6), (.06, .81, .8), (.06, .89, 1.3), (-.12, .93, 1.4)], STONE, False)
    # Panes.
    cols = [-half + PITCH * k / 5 for k in range(6)]
    up = [(IN, z) for z in (.90, 2.05, 3.2, EAVE)]
    low, high = [aisle(k / 4) for k in range(5)], [nave(k / 5) for k in range(6)]
    lamp_ = [(LAN, 7.48), (LAN, 7.96)]; ridge = [(LAN + .06, 7.95), (0, 8.36)]
    for part, line in (('u', up), ('a', low), ('n', high), ('s', lamp_), ('r', ridge)):
        for j, ((X0, z0), (X1, z1)) in enumerate(zip(line, line[1:])):
            for i, (a, b) in enumerate(zip(cols, cols[1:])):
                q = [Vector(P(a, X0, z0)), Vector(P(b, X0, z0)), Vector(P(b, X1, z1)), Vector(P(a, X1, z1))]
                mid = sum(q, Vector()) / 4; n = (q[1] - q[0]).cross(q[3] - q[0]).normalized(); n = n if n.dot(Vector(heart) - mid) > 0 else -n
                if (part, i, j) in broken:
                    p.mat = 'iron'; back = [mid + (v - mid) * 1.06 - n * .03 for v in q]
                    p.aim(back, heart, rgb('#0b1420'), False)
                    p.mat = 'glow-night'
                    for k in range(4):
                        u, v = q[k], q[(k + 1) % 4]
                        for f, g in ((0, .3), (.3, .62), (.62, 1)):
                            if rng.random() < .85: p.aim([u.lerp(v, f), u.lerp(v, g), u.lerp(v, rng.uniform(f, g)).lerp(mid, rng.uniform(.25, .7))], heart, STONE, False)
                    p.mat = 'iron'; continue
                k = rng.random()
                p.mat = 'glow-moon' if k < (.07 if part in 'nsr' else .02) and not broken else 'iron' if k > .92 else 'glow-night'
                tone = rgb('#121c26') * rng.uniform(.6, 1.2) if p.mat == 'iron' else STONE
                p.aim([tuple(v) for v in q], heart, tone, False)
                p.mat = 'iron'
                if part in 'uan' and rng.random() < .45:  # moss and dirt in the lower corners
                    s = rng.uniform(.10, .28); u, v = (q[0], q[1]) if rng.random() < .5 else (q[1], q[0])
                    w = q[3] if u is q[0] else q[2]
                    p.aim([u + n * .006, u.lerp(v, rng.uniform(.3, .8)) + n * .006, u.lerp(w, s) + n * .006], heart, [IVY * .14] * 3, False)
    # Rain standing on the glass.
    p.mat = 'iron' if broken else 'glow-moon'
    with p.wall((0, IN - 11 - .008, 0)):
        for _ in range(26):
            x, y, w = rng.uniform(-half + .1, half - .1), rng.uniform(1.0, 4.3), rng.uniform(.006, .014)
            h = w * 1.6 if rng.random() < .55 else rng.uniform(.08, .32)
            p.face([(x, y, 0), (x + w, y + w, 0), (x, y + h + w, 0), (x - w, y + w, 0)], rgb('#8fa9c0'), False)
    p.mat = 'iron'
    # Glazing bars and purlins.
    for i, x in enumerate(cols[1:-1]):
        for line in (up[:1] + up[-1:], low, high, lamp_, ridge):
            pts = [P(x, X, z) for X, z in line]
            towards = lambda k, pts=pts: Vector((x, -11.0 if pts[k][2] > 5.8 else -7, 2.5)) - Vector(pts[k]) if len(pts) > 2 else (0, -1, 0) if abs(pts[0][1] - pts[1][1]) < .01 else (0, -.3, -1)
            p.bar(pts, towards, .026, .06, WHITE)
    for X, z, o in [(IN, 2.05, (0, -1, 0)), (IN, 3.2, (0, -1, 0))] + [(*low[k], (0, -.5, -1)) for k in (1, 2, 3)] + [(*high[k], (0, -.5, -1)) for k in (1, 2, 3, 4)]:
        p.bar([P(-half, X, z), P(half, X, z)], o, .022, .045, WHITE * .95)
    # Round heads and pierced spandrels over the upright lights.
    with p.wall((0, IN - 11 - .02, 0)):
        for a, b in zip(cols, cols[1:]):
            c, r = (a + b) / 2, (b - a) / 2; s = EAVE - .12 - r
            for w in (-1, 1):
                arc = [(c + w * r * math.cos(t), s + r * math.sin(t), .02) for t in (k / 4 * PI / 2 for k in range(5))]
                p.aim([(c + w * r, EAVE, .02), *arc, (c, EAVE, .02)], (c, 3, 9), WHITE)
            p.pipe([(c + r * .99 * math.cos(t), s + r * .99 * math.sin(t), .03) for t in (k / 5 * PI for k in range(6))], .022, WHITE * 1.1, 3)
    # Eaves gutter with a row of leaves, girder on the columns, kerb of the lantern.
    p.sweep([(-half, IN - 11), (half, IN - 11)], [(0, EAVE - .14, .6), (.10, EAVE - .10, .8), (.12, EAVE - .02, 1.3), (.20, EAVE + .02, .8), (.20, EAVE + .13, 1.3), (.02, EAVE + .15, 1.2)], WHITE, False)
    for k in range(10):
        x = -half + (k + .5) * PITCH / 10
        p.aim([(x - .10, IN - 11.18, EAVE + .13), (x + .10, IN - 11.18, EAVE + .13), (x + .05, IN - 11.2, EAVE + .24), (x, IN - 11.22, EAVE + .31), (x - .05, IN - 11.2, EAVE + .24)], heart, WHITE * 1.1)
    for z, h in ((5.52, .09), (5.86, .09)): p.box((PITCH, .16, h), (0, COL - 11, z), WHITE, 'LR')
    for k in range(6):
        x = -half + (k + .5) * PITCH / 6
        for y, o in ((COL - 11 - .03, -1), (COL - 11 + .03, 1)):
            for s in (-1, 1): p.aim([(x - s * .34, y, 5.56), (x - s * .28, y, 5.56), (x + s * .34, y, 5.82), (x + s * .28, y, 5.82)], (x, y + o, 5.7), WHITE * (.9 if s < 0 else 1.05))
    p.face([(-half, COL - 11 + .0, 5.55), (half, COL - 11 + .0, 5.55), (half, COL - 11 + .0, 5.84), (-half, COL - 11 + .0, 5.84)], rgb('#16222c'), False)
    p.face([(half, COL - 11 + .01, 5.55), (-half, COL - 11 + .01, 5.55), (-half, COL - 11 + .01, 5.84), (half, COL - 11 + .01, 5.84)], rgb('#16222c'), False)
    p.box((PITCH, .10, .14), (0, LAN - 11 - .0, 7.48), WHITE * 1.05, 'LRT')
    p.box((PITCH, .08, .06), (0, LAN - 11 - .0, 7.95), WHITE, 'LRT')
    # Ivy through the holes.
    p.mat = 'leaf'
    for part, i, j in broken:
        if part == 'u': continue
        line = low if part == 'a' else high
        x, X, z = (cols[i] + cols[i + 1]) / 2, (line[j][0] + line[j + 1][0]) / 2, (line[j][1] + line[j + 1][1]) / 2
        for _ in range(3 if part == 'n' else 2):
            long = rng.uniform(1.0, 2.0) if part == 'n' else rng.uniform(.6, 1.1)
            u, v, pts = x + rng.uniform(-.25, .25), X - 11 + rng.uniform(-.25, .25), []
            for k in range(6): pts.append((u, v, z + .02 - long * k / 5)); u += rng.uniform(-.07, .07); v += rng.uniform(-.07, .07)
            p.pipe(pts, lambda t: .016 * (1 - .7 * t), BARK, 3)
            for k in range(int(long * 9)):
                t = rng.random() ** .8 * 5; a = min(4, int(t)); q = Vector(pts[a]).lerp(Vector(pts[a + 1]), t - a)
                p.leaf(q + Vector((rng.uniform(-.09, .09), rng.uniform(-.09, .09), 0)), (rng.uniform(-1, 1), rng.uniform(-1, 1), .5), rng.uniform(.08, .15), IVY * rng.uniform(.7, 1.7), rng.uniform(0, 6))
    p.clip(0, -half, half)
    return p.done(.3, .4, (), 1.15, {'iron': 'leaf'} if broken else ())


def endwall():
    """A whole end wall, 22 m: a stone doorway, a fan of glass over it and tall lights to both sides."""
    rng.seed(21); p = Bit('endwall'); eye = (0, -9, 3)
    with p.wall((0, -.26, 0)):
        view = (0, 3, 9)
        def pane(a, b, z0, z1, z2, z3):
            k = rng.random(); p.mat = 'iron' if k > .88 else 'glow-night'
            p.aim([(a, z0, 0), (b, z1, 0), (b, z2, 0), (a, z3, 0)], view, rgb('#131f2a') * rng.uniform(.6, 1.2) if p.mat == 'iron' else STONE, False); p.mat = 'iron'
        xs = [2.3, 3.6, 4.9, COL, 7.35, 8.5, 9.65, 10.98]
        for s in (-1, 1):
            for a, b in zip(xs, xs[1:]):
                rows = [.88, 2.05, 3.2, EAVE] + ([5.72] if b <= COL else [])
                for z0, z1 in zip(rows, rows[1:]): pane(s * a, s * b, z0, z0, z1, z1)
                pane(s * a, s * b, rows[-1], rows[-1], min(8.38, top(min(b, IN)) + .05), min(8.38, top(a) + .05))
            for a in xs[:-1]:
                p.bar([(s * a, .9, 0), (s * a, min(8.36, top(a) + .02), 0)], (0, 0, 1), .05 if a in (2.3, COL) else .028, .12 if a in (2.3, COL) else .07, WHITE)
            for z in (2.05, 3.2): p.bar([(s * 2.3, z, 0), (s * 10.98, z, 0)], (0, 0, 1), .022, .05, WHITE)
            p.bar([(s * 2.3, 5.72, 0), (s * COL, 5.72, 0)], (0, 0, 1), .03, .08, WHITE)
            p.box((8.68, .84, .06), (s * 6.64, .42, .05), MORTAR, 'DLRB')
            bricks(p, *sorted((s * 2.3, s * 10.98)), .16, .80, .09, None, .62, .213, BRICK)
            p.box((8.68, .16, .13), (s * 6.64, .08, .065), STONE, 'DLRF'); p.box((8.68, .1, .18), (s * 6.64, .86, .09), STONE * 1.15, 'LRD')
            for a, b in zip(xs, xs[1:]):  # round heads
                c, r = (a + b) / 2, (b - a) / 2 - .02; q = EAVE - .16 - r
                for w in (-1, 1):
                    arc = [(s * (c + w * r * math.cos(t)), q + r * math.sin(t), .03) for t in (k / 4 * PI / 2 for k in range(5))]
                    p.aim([(s * (c + w * (b - a) / 2), q, .03), *arc[1:], (s * c, EAVE - .06, .03), (s * (c + w * (b - a) / 2), EAVE - .06, .03)], view, WHITE)
            # Stone doorway, quoined.
            for k in range(8): quad(p, *sorted((s * 1.2, s * (2.36 if k % 2 else 2.2))), k * .53 + .008, (k + 1) * .53 - .008, .12, STONE * rng.uniform(.7, 1.1))
            quad(p, *sorted((s * 1.2, s * 2.34)), 0, EAVE - .1, .10, MORTAR)
            p.aim([(s * 2.36, 0, 0), (s * 2.36, 0, .12), (s * 2.36, EAVE, .12), (s * 2.36, EAVE, 0)], (s * 9, 2, 0), STONE * .7)
            p.aim([(s * 1.2, 0, -.26), (s * 1.2, 0, .12), (s * 1.2, 3.5, .12), (s * 1.2, 3.5, -.26)], (0, 2, 0), STONE * .5)
        quad(p, -1.2, 1.2, 3.5, EAVE, .12, STONE * .8)
        p.aim([(-1.2, 3.5, -.26), (1.2, 3.5, -.26), (1.2, 3.5, .12), (-1.2, 3.5, .12)], (0, 0, 0), STONE * .4)
        for a, b in ((-1.5, -.02), (-2.3, -1.5), (.0, 1.5), (1.5, 2.3)):
            for z0, z1 in ((EAVE, 5.6), (5.6, 6.75)): pane(a, b, z0, z0, z1, z1)
        for a, b in ((-2.3, -LAN), (LAN, 2.3)): pane(a, b, 6.75, 6.75, top(b) + .06, top(a) + .06)
        for a, b in ((-1.5, -.75), (-.75, 0), (0, .75), (.75, 1.5)): pane(a, b, 6.75, 6.75, min(8.38, top(b * .998) + .04), min(8.38, top(a * .998) + .04))
        # Cornice right across, then the fan.
        for z, h, o in ((EAVE - .05, .12, .16), (EAVE + .05, .1, .24), (EAVE + .13, .06, .18)): p.box((21.9, h, o), (0, z, o / 2), (STONE if h > .1 else WHITE) * 1.05, 'LRD')
        with p.moved((0, EAVE + .16, .02)):
            for r, w in ((2.62, .09), (1.25, .05), (.62, .06)):
                p.sweep([(r * math.cos(t), r * math.sin(t)) for t in (k / 16 * PI for k in range(16, -1, -1))], [(w, 0, .7), (w * .6, .10, 1.2), (-w * .6, .10, 1.2), (-w, 0, .7)], WHITE, False)
            for k in range(1, 12):
                a = k / 12 * PI; p.bar([(.6 * math.cos(a), .6 * math.sin(a), 0), (2.6 * math.cos(a), 2.6 * math.sin(a), 0)], (0, 0, 1), .024, .07, WHITE)
                if k % 2:
                    with p.moved((1.92 * math.cos(a), 1.92 * math.sin(a), .03)): p.pipe(ring(.17, 7), .018, WHITE, 3)
            p.face([(.6 * math.cos(t), .6 * math.sin(t), .02) for t in (k / 10 * PI for k in range(11))], VERD, True)
            with p.moved((0, .24, .02)): keyhole(p, 0, 0, 1.1, False)
        for s in (-1, 1):  # lamps to both sides of the door, clear of its casing
            with p.moved((s * 1.98, 0, .12)):
                p.pipe(curve([(0, 2.55, 0), (0, 2.5, .16), (0, 2.62, .30), (0, 2.78, .30)], 2), .02, WHITE * .8, 4)
                with p.moved((0, 2.78, .30), (-90, 0, 0)): lantern(p, 0, 0, 0, .85)
    return p.done(.4, .35, [((s * 2.0, -.8, 3.0), WARM, 1.3, 2.0) for s in (-1, 1)], .8)


def arch():
    """A column with its leaf capital and half of the great rib it carries. Placed twice, back to back, to cross the room."""
    rng.seed(5); p = Bit('arch')
    for s in (1,):
        for line, w, h in (([(IN, .9), (IN, EAVE)], .07, .16), ([aisle(k / 5) for k in range(6)], .06, .15), ([nave(k / 6) for k in range(7)], .06, .16), ([(LAN, 7.5), (LAN, 7.95)], .05, .1), ([(LAN, 7.95), (0, 8.34)], .05, .1)):
            pts = [(s * X, 0, z) for X, z in line]
            hub = Vector((s * 6.5, 0, 2)) if line[-1][1] < 5.8 and len(line) > 2 else Vector((0, 0, 3))
            p.bar(pts, lambda k, pts=pts, hub=hub, n=len(line): hub - Vector(pts[k]) if n > 2 else Vector((-s, 0, -.8 if pts[0][2] > 7.9 else 0)), w, h, WHITE)
        p.box((.12, .2, .3), (s * (IN - .16), 0, EAVE - .15), WHITE * 1.1); p.box((.24, .24, .5), (s * (IN - .1), 0, .62), STONE, 'D')
        with p.moved((s * COL, 0, 0)):
            p.sweep(rect(.42, .42), [(0, 0), (0, .46, .9), (-.04, .52, 1.3)], STONE, cap=1.1)
            p.turn([(.15, .52, .8), (.16, .58, 1.3), (.10, .66), (.125, .74, 1.3), (.085, .82), (.082, 2.3), (.12, 2.36, 1.3), (.12, 2.42, 1.3), (.075, 2.5), (.066, 4.35), (.10, 4.4, 1.4), (.07, 4.46), (.085, 4.8), (.17, 5.06, 1.2)], WHITE, 8)
            p.box((.40, .40, .07), (0, 0, 5.1), WHITE * 1.1); p.box((.26, .26, .36), (0, 0, 5.31), WHITE, 'TD')
            for k in range(8):  # the leaves of the capital
                a = (k + .5) / 8 * math.tau; c, q = math.cos(a), math.sin(a); big = k % 2
                p.blade([(r * c, r * q, z) for r, z in (((.075, 4.5), (.11, 4.72), (.20, 4.92), (.29, 4.98), (.31, 4.90)) if big else ((.075, 4.48), (.10, 4.62), (.17, 4.74), (.22, 4.70)))], lambda t: .085 * math.sin(PI * min(1, .25 + .72 * t)), WHITE * 1.05, -.25, 1.25, (0, 0, 1), root=.8)
            for way_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # brackets, each with a ring
                u = Vector((*way_, 0)); reach = 1.15 if way_[0] else .95
                p.pipe([u * r + Vector((0, 0, z)) for r, z in ((.07, 4.42), (.14, 4.86), (.42, 5.24), (reach, 5.49))], .026, WHITE, 4)
                m = frame(u * .26 + Vector((0, 0, 5.29)), Vector((-u.y, u.x, 0)))
                with Within(p, m): p.pipe(ring(.13, 6), .017, WHITE * 1.1, 3)
    p.pipe([(0, 0, 5.72), (COL, 0, 5.72)], .02, WHITE * .8, 3)
    p.pipe([(.012, 0, 5.72), (.012, 0, 8.2)], .016, WHITE * .8, 3)
    with p.moved((0, 0, 5.5), (0, 0, -90)): p.turn([(0, 0), (.05, .08, 1.3), (.1, .2, 1.3), (.04, .3), (0, .36)], WHITE, 3, .5)
    return p.done(.4, .4, (), 1.2, {'iron': 'leaf'})


# ---------------------------------------------------------------- ground
def floor(chains):
    """The mosaic: bordered paths, two star medallions, bars of moonlight, puddles and the footprints. In room coordinates."""
    rng.seed(31); p = Bit('floor', 'wet')
    def light(x, d, tone):
        m, near = moon(x, d), min(1, max(0, -float(walk(x, d))) / .7)
        return np.clip(tone * (.34 + .20 * near) * (1 - .3 * m) + (tone * 1.25 + .035) * m * COLD, 0, 1)
    def lay(corners, tone, z):
        p.face([(x, d, z) for x, d in corners], [light(x, d, tone * rng.uniform(.88, 1.12)) for x, d in corners], False)
    p.face([(-11, 0, .002), (11, 0, .002), (11, 34, .002), (-11, 34, .002)], MORTAR * .55, False)
    h = .44; stars = ((0, 2.35), (0, 31.65))  # lozenges in two colours, small dark dots where they meet
    for i in range(-24, 25):
        for j in range(1, 77):
            cx, cd = i * h, j * h; far = min(math.hypot(cx, cd - q) for _, q in stars)
            if abs(cx) > 10.5 or cd > 33.6 or math.hypot(cx, cd - 17) < 2.95 or far < 1.2 or float(walk(cx, cd)) > (-.30 if (i + j) % 2 == 0 else -.45): continue
            if (i + j) % 2 == 0:
                g = h - .012; tone = CREAM * rng.uniform(.7, 1.1) if i % 2 else TERRA * rng.uniform(.65, 1.2)
                if rng.random() < .05: tone = tone * .3  # lost tiles
                lay([(cx - g, cd), (cx, cd - g), (cx + g, cd), (cx, cd + g)], tone, .010)
            elif i % 2 and (i + j) % 4 == 1 and far > 1.7: g = .10; lay([(cx - g, cd - g), (cx + g, cd - g), (cx + g, cd + g), (cx - g, cd + g)], SLATE * rng.uniform(.6, 1.0), .014)
    for cx, cd in stars:
        for r, n, inner, tone, z in ((1.62, 24, 1, OCHRE * .7, .015), (1.50, 24, 1, SLATE * .7, .018), (1.36, 16, .52, CREAM * .8, .021), (.80, 16, .55, TERRA, .024), (.34, 8, 1, INK * 1.5, .027)):
            p.face([(cx + r * (inner if k % 2 else 1) * math.cos(a), cd + r * (inner if k % 2 else 1) * math.sin(a), z) for k, a in ((k, k / n * math.tau) for k in range(n))], tone * .62, False)
        with p.moved((cx, cd, .0275)): p.face([(.09 * math.cos(a), .05 + .09 * math.sin(a), 0) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.09, -.2, 0), (.09, -.2, 0)], OCHRE * 1.2, False)
    # Borders along the beds and round the pool.
    circle = [Vector((3.02 * math.cos(-a), 17 + 3.02 * math.sin(-a))) for a in (k / 40 * math.tau for k in range(36))]
    for pts, closed in chains + [(circle[::-1], True)]:
        n = len(pts); out = []
        for q in pts: g = slope(*q) if pts is not circle and abs((q - Vector((0, 17))).length - 3.02) > .01 else (Vector((0, 17)) - q).normalized(); out.append(g)
        for k in range(n if closed else n - 1):
            a, b, ga, gb = pts[k], pts[(k + 1) % n], out[k], out[(k + 1) % n]
            for o0, o1, tone in ((-.02, .17, INK * 1.3), (.17, .45, OCHRE * .85 if k // 2 % 2 else SLATE * .9)):
                lay([tuple(a - ga * o0), tuple(b - gb * o0), tuple(b - gb * o1), tuple(a - ga * o1)][::-1], tone, .019)
    # Puddles of rain under the broken panes, with glass in them.
    for x, d, size in ((-3.2, 14.0, .8), (3.4, 9.0, .5), (-8.0, 5.2, .6), (4.6, 18.2, .7), (-2.8, 27.4, .6), (7.7, 29.6, .7), (-3.0, 3.1, .45)):
        first = p.add([(x + size * rng.uniform(.7, 1.15) * math.cos(a) * 1.25, d + size * rng.uniform(.7, 1.1) * math.sin(a), .0245) for a in (k / 11 * math.tau for k in range(11))], [rgb('#0c1418')] * 11, False); c = p.add([(x, d, .0245)], [rgb('#33506e')], False)
        for k in range(11): p.tie((first + k, first + (k + 1) % 11, c))
        for _ in range(4):
            a, r, t = rng.uniform(0, 6), size * rng.uniform(.3, 1.4), rng.uniform(.05, .13)
            u, v = x + r * math.cos(a), d + r * math.sin(a); p.face([(u + t * math.cos(a + q), v + t * math.sin(a + q), .029) for q in (0, 2.0, 3.6)], rgb('#8fb0c8') * rng.uniform(.5, 1), False)
    for _ in range(90):  # dead leaves, blown against the kerbs
        x, d = rng.uniform(-9.5, 9.5), rng.uniform(1, 33); w = float(walk(x, d))
        if w > -.08 or w < -.9 or math.hypot(x, d - 17) < 3.3 or abs(x) < 1.7 and not 5 < d < 29: continue
        a, s_ = rng.uniform(0, 6), rng.uniform(.05, .09); c, q = math.cos(a) * s_, math.sin(a) * s_; tone = (DEAD if rng.random() < .7 else IVY) * rng.uniform(.4, 1.0)
        p.face([(x - c, d - q, .0225), (x + q * .5, d - c * .5, .027), (x + c, d + q, .0225), (x - q * .5, d + c * .5, .0255)], tone, False)
    # Somebody walked here with wet soil on their boots, left the path, and did not come back.
    trail = [Vector((*q, 0)) for q in TRAIL]
    for k, (x, d, a, z) in enumerate(prints(trail)):
        c, s_ = math.cos(a), math.sin(a); w = 1 if k % 2 else -1
        spot = lambda u, v: (x + u * c + (v + w * .11) * -s_, d + u * s_ + (v + w * .11) * c, z)
        tone = SOIL * (.40 if z < .1 else .16)
        p.face([spot(u, v) for u, v in ((-.02, -.045), (.09, -.058), (.17, -.035), (.185, .01), (.15, .048), (.06, .054), (-.02, .04))], tone, False)
        p.face([spot(u, v) for u, v in ((-.13, -.035), (-.05, -.04), (-.05, .035), (-.13, .03))], tone, False)
        if z < .1 and k % 2: p.face([spot(u + .02, v + .12) for u, v in ((-.03, -.02), (.03, -.015), (.01, .03))], tone, False)
    for i, f in enumerate(p.faces):  # everything looks up
        if sum(p.points[a].x * p.points[b].y - p.points[b].x * p.points[a].y for a, b in zip(f, f[1:] + f[:1])) < 0: p.faces[i] = f[::-1]
    return p.done(.1, 1, (), 0)


TRAIL = [(4.35, 14.0), (4.7, 16.0), (4.55, 18.6), (3.9, 20.6), (3.05, 21.8), (2.6, 23.0), (2.52, 23.5)]
def prints(trail, pace=.62):
    run, out = 0.0, []
    for a, b in zip(trail, trail[1:]):
        far = (b - a).length
        while run < far:
            q = a.lerp(b, run / far); w = float(walk(q.x, q.y))
            if w < -.12 or w > .36: out.append((q.x, q.y, math.atan2(b.y - a.y, b.x - a.x), .0285 if w < 0 else soil_height(q.x, q.y) + .03))
            run += pace
        run -= far
    return out


def soil_height(x, d): return .35 + .07 * noise.noise(Vector((x * .8, d * .8, 1))) + .10 * min(1, max(0, float(walk(x, d)) - .4) / 1.5)


def beds(chains):
    """Kerbs of brick and stone, and the soil inside them. In room coordinates."""
    rng.seed(32); p = Bit('beds', 'earth')
    for pts, closed in chains:
        n = len(pts); g = [slope(*q) for q in pts]
        rows = [(0, 0), (0, .15), (0, .30), (-.05, .31), (-.05, .41), (-.01, .43), (.28, .43), (.29, .28)]
        spots = [[(q.x + g[k].x * s, q.y + g[k].y * s, z) for s, z in rows] for k, q in enumerate(pts)]
        stone = 1.0
        for k in range(n if closed else n - 1):
            a, b = spots[k], spots[(k + 1) % n]
            if k % 2 == 0: stone = rng.uniform(.75, 1.15)
            mossy = max(0, noise.noise(Vector((pts[k].x * .5, pts[k].y * .5, 7)))) * 1.6
            for r in range(len(rows) - 1):
                if r < 2: tone = BRICK * (rng.uniform(.5, .8) if (r + k) % 2 else rng.uniform(.9, 1.35))
                else: tone = STONE * stone * (.8, .95, 1.15, 1.1, .8)[r - 2]
                tone = tone * (1 - mossy * .6) + IVY * mossy * .6
                p.face([b[r], a[r], a[r + 1], b[r + 1]][::-1], [tone * (.7 if r == 0 else 1), tone * (.7 if r == 0 else 1), tone, tone][::-1])
    s = .74; nx, nd = round(21.4 / s), round(33.4 / s); ids = {}
    def spot(i, j):
        if (i, j) not in ids:
            x, d = -10.7 + i * 21.4 / nx, .3 + j * 33.4 / nd; w = float(walk(x, d))
            for _ in range(3):
                if w < .14: g = slope(x, d); x += g.x * (.14 - w); d += g.y * (.14 - w); w = float(walk(x, d))
            x, d = min(10.7, max(-10.7, x)), min(33.7, max(.3, d))
            ids[i, j] = p.add([(x, d, soil_height(x, d))], [SOIL * .62 * (1 + .9 * noise.noise(Vector((x * 1.7, d * 1.7, 0)))) + IVY * .42 * max(0, .15 + noise.noise(Vector((x * .6, d * .6, 5)) ))])
        return ids[i, j]
    for i in range(nx):
        for j in range(nd):
            w = [float(walk(-10.7 + u * 21.4 / nx, .3 + v * 33.4 / nd)) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if max(w) > .14: p.tie([spot(*c) for c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    # The gardener's straw hat and trowel, where the footprints end.
    with p.moved((3.25, 23.5, soil_height(3.25, 23.5) + .03), (9, -6, 20)):
        p.turn([(.30, .0, .8), (.29, .03, 1.2), (.15, .05, .8), (.15, .055, .4)], WICKER, 12); p.turn([(.152, .05, .5), (.152, .09, .6), (.145, .092, 1.1), (.13, .17, 1.1), (.05, .20, 1.2), (0, .2, 1.2)], WICKER, 12)
    with p.moved((2.95, 23.95, soil_height(2.95, 23.95) + .05), (0, 30, 70)): p.pipe([(-.16, 0, 0), (0, 0, 0)], .016, WOOD, 5); p.face([(0, -.035, 0), (.12, -.03, 0), (.18, 0, 0), (.12, .03, 0), (0, .035, 0)], ZINC)
    return p.done(.35, .3, (), .5)


def pool():
    """The round pool in the middle with its giant water lilies."""
    rng.seed(33); p = Bit('pool')
    p.turn([(3.08, 0, .7), (3.08, .12), (3.02, .15, 1.3), (3.02, .30), (3.10, .33, .8), (3.10, .41, 1.2), (3.06, .43, 1.3), (2.74, .43, 1.2), (2.72, .39, .8), (2.76, .10, .4)], STONE, 32)
    for k in range(20):  # panels of glazed tile
        with p.moved(rot=(0, 0, k * 18)), p.wall((0, -3.03, 0)): quad(p, -.36, .36, .165, .285, .0, (SLATE if k % 2 else VERD) * rng.uniform(.8, 1.3))
    p.mat = 'water'
    first = p.add([(0, 0, .13)] + [(r * math.cos(a), r * math.sin(a), .13) for r in (1.4, 2.76) for a in (k / 24 * math.tau for k in range(24))], [MURK * 2.2] + [MURK * (1.4 + 1.3 * noise.noise(Vector((k, 1, 2)) * .7)) for k in range(24)] + [MURK * .8] * 24, False)
    for k in range(24): j = (k + 1) % 24; p.tie((first, first + 1 + k, first + 1 + j)); p.tie((first + 1 + k, first + 25 + k, first + 25 + j, first + 1 + j))
    p.mat = 'leaf'
    pads = []
    for x, y, r in ((-1.25, -1.35, .92), (1.15, -1.55, .72), (1.75, .15, .84), (.35, .15, .60), (-1.75, .55, .78), (-.55, 1.6, .86), (1.05, 1.65, .66), (-.25, -.75 - 1.35, .42), (2.25, 1.25, .36), (-.75, .3, .34)):
        a0, n = rng.uniform(0, 6), 13 if r > .5 else 9; pads.append((x, y, r))
        with p.moved((x, y, .15 + rng.uniform(0, .02)), (0, 0, math.degrees(a0))):
            tone = LEAF * rng.uniform(.9, 1.35)
            rows = [p.add([(q * r * math.cos(a), q * r * math.sin(a), z) for a in (.10 + k / n * (math.tau - .20) for k in range(n + 1))], [t * (1.25 if k % 3 == 0 and q < 1 else 1) for k in range(n + 1)]) for q, z, t in ((.02, .012, tone * 1.4), (.62, .0, tone * .85), (.97, .012, tone * .6), (1.0, .11 * r + .02, BLUSH * .42), (1.03, .125 * r + .02, tone * 1.3))]
            for a, b in zip(rows, rows[1:]):
                for k in range(n): p.tie((a + k, b + k, b + k + 1, a + k + 1))
    for x, y, s in ((.15, -1.15, 1.0), (-.2, .75, .8), (1.85, -.95, .7)):  # flowers that open at night
        with p.moved((x, y, .15)):
            for tier, (m, r, h) in enumerate(((8, .27, .10), (7, .19, .20), (5, .10, .25))):
                for k in range(m):
                    a = (k + tier * .5) / m * math.tau; c, q = math.cos(a), math.sin(a)
                    p.face([(.02 * c * s, .02 * q * s, .02), (s * (r * .6 * c - r * .32 * q), s * (r * .6 * q + r * .32 * c), h * .5 * s), (r * c * s, r * q * s, h * s), (s * (r * .6 * c + r * .32 * q), s * (r * .6 * q - r * .32 * c), h * .5 * s)][::-1], [BLUSH * .8, IVORY * .85, IVORY, IVORY * .85], False)
    return p.done(.35, .35, (), .35, {'iron': 'leaf'})


# ---------------------------------------------------------------- plants
def trunk(p, pts, r0, r1, tone, rings, sides=7):
    n = rings
    path_ = curve(pts, 6); m = len(path_) - 1
    out = [path_[round(i / (2 * n) * m)] for i in range(2 * n + 1)]
    p.pipe(out, lambda t: (r0 + (r1 - r0) * t) * (1.12 if round(t * 2 * n) % 2 else .92) * (1 + .5 * max(0, 1 - t * 9)), tone, sides)


def palm():
    """A tall feather palm: 4.4 m of trunk under a crown 4.6 m across."""
    rng.seed(41); p = Bit('palm', 'leaf')
    trunk(p, [(0, 0, .1), (.08, 0, 1.5), (.02, .05, 3.0), (-.12, .08, 4.45)], .17, .11, BARK * 1.3, 8)
    c = Vector((-.12, .08, 4.4))
    for k in range(12):
        a = k * 2.4 + rng.uniform(-.15, .15); hi = (k % 3) * .22; u = Vector((math.cos(a), math.sin(a), 0)); far = 1.0 - .13 * (k % 3)
        pts = [c + u * r * far + Vector((0, 0, z + hi)) for r, z in ((.05, .05), (.55, .50), (1.15, .60), (1.75, .28), (2.2, -.35))]
        p.frond(pts, 10, lambda t: .64 * math.sin(PI * min(1, .22 + .70 * t)) + .06, LEAF * rng.uniform(.85, 1.2), .42, .066)
    for k in range(5):  # dead fronds folded down the trunk
        a = k * 1.3; u = Vector((math.cos(a), math.sin(a), 0)); p.blade([c + u * r + Vector((0, 0, z)) for r, z in ((.1, .0), (.34, -.05), (.36, -.55), (.24, -1.0))], lambda t: .09 * (1 - .7 * t), DEAD * .8, .3)
    return p.done(.6, .4, (), .3)


def fanpalm():
    rng.seed(42); p = Bit('fanpalm', 'leaf')
    trunk(p, [(0, 0, .1), (-.05, .05, 1.2), (.06, 0, 2.6)], .15, .13, BARK, 7)
    c = Vector((.06, 0, 2.6))
    for k in range(13):
        a = k * 2.4; tilt = .15 + (k % 4) * .24; u = Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)))
        hub = c + u * rng.uniform(.75, .95); p.pipe([c, hub], .016, LEAF * .6, 3)
        out = (u * .8 + Vector((0, 0, -.35))).normalized(); side = out.cross(Vector((0, 0, 1))).normalized(); tone = DEEP * rng.uniform(1.1, 1.7)
        n = 11; rim = []
        for i in range(n):
            b = (i / (n - 1) - .5) * 4.0; w = (out * math.cos(b) + side * math.sin(b)).normalized(); far = .78 * (1 - .12 * abs(b)) * rng.uniform(.92, 1.05)
            v = side * math.cos(b) - out * math.sin(b); nrm = v.cross(w)
            at = p.add([hub, hub + w * far * .6 - v * .13, hub + w * far - Vector((0, 0, .16)), hub + w * far * .6 + v * .13], [tone * .6, tone * .85, tone * 1.5, tone * 1.15]); p.tie(range(at, at + 4))
            at = 0
    return p.done(.5, .4, (), .3)


def treefern():
    """An arching tree fern with curled young fronds."""
    rng.seed(43); p = Bit('treefern', 'leaf')
    trunk(p, [(0, 0, .1), (.07, 0, 1.0), (.0, .05, 2.45)], .20, .15, BARK * .75, 9, 7)
    c = Vector((0, .05, 2.4))
    for k in range(11):
        a = k / 11 * math.tau + rng.uniform(-.1, .1); u = Vector((math.cos(a), math.sin(a), 0)); hi = .22 * (k % 2)
        pts = [c + u * r * (1 - .12 * (k % 2)) + Vector((0, 0, z + hi)) for r, z in ((.05, .1), (.45, .50), (1.0, .66), (1.55, .48), (1.95, .12))]
        p.frond(pts, 10, lambda t: .52 * (1 - t) ** .6 * min(1, .45 + 3 * t) + .04, FERN * rng.uniform(.9, 1.35), .25, .080, lean=.25)
    for k in range(4):
        a = k * 1.6 + .4; u = Vector((math.cos(a), math.sin(a), 0)); q = c + u * .12
        spiral = [q, q + u * .05 + Vector((0, 0, .4))] + [q + u * (.05 + .14 - .14 * f * math.cos(b)) + Vector((0, 0, .55 + .15 * f * math.sin(b))) for b, f in ((0, 1), (1.2, .95), (2.4, .8), (3.6, .62), (4.8, .45), (6.0, .3))]
        p.pipe(spiral, lambda t: .028 * (1 - .6 * t), LEAF * 1.1, 4)
    return p.done(.6, .4, (), .3)


def banana_leaf(p, pts, wide, tone):
    p.blade(pts, lambda t: wide * math.sin(PI * min(1, .12 + .84 * t)) ** .7, tone, .28, 1.7, jag=.16, across=1, root=.75)
    p.pipe(pts[:4], lambda t: .03 * (1 - .4 * t), tone * 1.5, 3)


def banana():
    """Torn paddles as long as a person."""
    rng.seed(44); p = Bit('banana', 'leaf')
    for x, y, h, n in ((0, 0, 1.9, 6), (.42, .25, 1.25, 4), (-.35, .3, .8, 3)):
        trunk(p, [(x, y, .1), (x * 1.05, y, h * .5), (x * 1.1, y, h)], .13, .07, BANANA * .55, 3, 6)
        for k in range(n):
            a = k * 2.4 + x * 5; u = Vector((math.cos(a), math.sin(a), 0)); s = (.62 + h * .22) * (1 - .06 * k); b = Vector((x * 1.1, y, h - .1)); steep = .75 + .35 * (k % 3)
            pts = [b + u * r * s + Vector((0, 0, z * s * steep)) for r, z in ((0, 0), (.12, .55), (.34, 1.05), (.62, 1.38), (.95, 1.50), (1.27, 1.40), (1.52, 1.12), (1.66, .78))]
            banana_leaf(p, pts, .31 * s, BANANA * rng.uniform(.75, 1.15) if rng.random() < .85 else DEAD)
    return p.done(.6, .35, (), .35)


def nodder():
    """One great banana leaf on its own stem: node "leaf" nods about its foot."""
    p = Bit('nodder_mesh', 'leaf')
    banana_leaf(p, [(0, 0, 0), (0, -.05, .7), (0, -.22, 1.35), (0, -.55, 1.85), (0, -1.0, 2.1), (0, -1.45, 2.0), (0, -1.8, 1.65), (0, -1.98, 1.25)], .42, BANANA * 1.1)
    return p.done(.4, .5, (), .25)


def elephant():
    """Elephant's ears: great dark hearts on bending stalks."""
    rng.seed(45); p = Bit('elephant', 'leaf')
    for k in range(8):
        a = k * 2.4 + .3; u = Vector((math.cos(a), math.sin(a), 0)); h = (1.55, 1.2, .85)[k % 3] * rng.uniform(.9, 1.1); r = (.35, .55, .62)[k % 3]
        neck = u * r + Vector((0, 0, h)); p.pipe([u * .05 + Vector((0, 0, .25)), u * r * .45 + Vector((0, 0, h * .65)), neck], lambda t: .024 * (1 - .4 * t), PLUM * 1.6, 3)
        back = neck - u * .20 + Vector((0, 0, .10)); s = .30 + .05 * (k % 3); tone = (DEEP if k % 4 else PLUM * 1.5) * rng.uniform(.9, 1.4)
        p.blade([back, neck, neck + u * .22 + Vector((0, 0, -.04)), neck + u * .45 + Vector((0, 0, -.17)), neck + u * .62 + Vector((0, 0, -.38))], lambda t: s * (.62, 1.0, .92, .52, .02)[round(t * 4)], tone, .22, 2.0, across=1, root=.9)
    return p.done(.5, .4, (), .3)


def lowfern():
    rng.seed(46); p = Bit('lowfern', 'leaf')
    for k in range(11):
        a = k * 2.4; u = Vector((math.cos(a), math.sin(a), 0)); h = rng.uniform(.35, .62); r = rng.uniform(.55, .78)
        p.blade([u * r * f + Vector((0, 0, .30 + h * z)) for f, z in ((.05, 0), (.25, .62), (.45, .93), (.65, 1.0), (.85, .82), (1.0, .5))], lambda t: .115 * (1 - t) ** .5 + .01, FERN * rng.uniform(.9, 1.5), .2, 1.4, jag=.45)
    return p.done(.35, .4, (), .3)


def bromeliad():
    """A stiff rosette with one pale spike of flower."""
    rng.seed(47); p = Bit('bromeliad', 'leaf')
    for k in range(12):
        a = k * 2.4; u = Vector((math.cos(a), math.sin(a), 0)); t_ = k / 12; r, h = .62 - .32 * t_, .30 + .42 * t_
        p.blade([u * r * f + Vector((0, 0, .32 + h * z)) for f, z in ((.05, 0), (.45, .75), (.8, 1.0), (1.0, .8))], lambda t: .075 * (1 - t * .92), (VERD * 1.1 if k % 3 else PLUM * 1.9) * rng.uniform(.9, 1.3), .35, 1.25)
    p.pipe([(0, 0, .4), (.02, 0, .95)], .018, LEAF, 3)
    for k in range(9):
        a, z = k * 2.4, .72 + k * .035; p.leaf((.05 * math.cos(a), .05 * math.sin(a), z), (math.cos(a), math.sin(a), .8), .075, BLUSH * rng.uniform(.7, 1.3), 1.57)
    return p.done(.3, .4, (), .2)


def cover():
    """Ground ivy and seedlings, a mat 1.3 m across."""
    rng.seed(51); p = Bit('cover', 'leaf')
    for k in range(34):
        a, r = k * 2.4, .66 * math.sqrt((k + .5) / 34); c, s = math.cos(a), math.sin(a)
        p.leaf((r * c, r * s, .40 + rng.uniform(.0, .12) * (1.2 - r)), (c * .5 + rng.uniform(-.3, .3), s * .5 + rng.uniform(-.3, .3), 1), rng.uniform(.09, .16), (IVY if k % 5 else DEAD * .7) * rng.uniform(.6, 1.5), rng.uniform(0, 6))
    return p.done(.25, .4, (), .3)


def creeper():
    """Ivy that spills over a kerb. Origin on the face of the kerb, the path toward -Y."""
    rng.seed(48); p = Bit('creeper', 'leaf')
    for k in range(5):
        x = -.55 + k * .27; e = rng.uniform(-.15, .15); low = rng.uniform(.08, .26)
        pts = [(x - e, .7, .44), (x, .3, .47), (x + e * .5, -.03, .47), (x + e, -.09, .34), (x + e * 1.3, -.08, low)]
        p.pipe(pts, .010, BARK, 3)
        for _ in range(10):
            t = rng.random() * 4; i = min(3, int(t)); q = Vector(pts[i]).lerp(Vector(pts[i + 1]), t - i)
            out = Vector((0, 0, 1)) if i < 2 else Vector((0, -1, .3))
            p.leaf(q + Vector((rng.uniform(-.11, .11), 0, 0)) + out * .03, out + Vector((rng.uniform(-.4, .4), rng.uniform(-.4, .4), 0)), rng.uniform(.06, .115), IVY * rng.uniform(.7, 1.7), rng.uniform(0, 6))
    return p.done(.2, .5, (), .2)


def climber():
    """Ivy up a column, to 4.3 m."""
    rng.seed(49); p = Bit('climber', 'leaf')
    for k in range(2):
        pts = [(.13 * math.cos(a), .13 * math.sin(a), z) for a, z in ((k * 3 + i * .75, .4 + i * .48 * (1 - .3 * k)) for i in range(9))]
        p.pipe(pts, lambda t: .022 * (1 - .7 * t), BARK, 3)
        for _ in range(38):
            t = rng.random() ** 1.2 * 8; i = min(7, int(t)); q = Vector(pts[i]).lerp(Vector(pts[i + 1]), t - i); o = Vector((q.x, q.y, 0)).normalized()
            p.leaf(q * 1.0 + o * rng.uniform(.0, .07), o + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-.1, .6))), rng.uniform(.08, .15), IVY * rng.uniform(.6, 1.6), rng.uniform(0, 6))
    return p.done(.25, .45, (), .2)


def flower():
    """The landmark: a pale flower with teeth, taller than two people, that has turned its face to the path."""
    rng.seed(50); p = Bit('flower', 'leaf')
    stem = curve([(0, .55, .2), (.12, .72, 1.1), (.05, .66, 2.2), (0, .46, 3.05), (0, .20, 3.38)], 4)
    p.pipe(stem, lambda t: .20 - .09 * t + .02 * math.sin(t * 40), LEAF * .75, 8)
    for k in range(12):  # thorns
        q = stem[1 + k]; a = k * 2.4; u = Vector((math.cos(a), math.sin(a), .35)); p.pipe([q + u * .13, q + u * .33], lambda t: .035 * (1 - t) + .001, BLUSH * .7, 3)
    axis = Vector((-.10, -1, -.16)); m = frame((0, -.30, 3.35), axis)
    with Within(p, m):
        p.turn([(.10, -.55, .6), (.26, -.42, .8), (.40, -.18), (.52, .05, 1.1), (.60, .20, 1.0)], LEAF * .8 + BLUSH * .12, 14)  # cup behind
        for tier, (n, r, w, lift_, curl) in enumerate(((6, 1.55, .47, .06, -.50), (5, 1.10, .34, .34, -.02))):
            for k in range(n):
                a = (k + .5 * tier) / n * math.tau + .22; c, s = math.cos(a), math.sin(a); f = rng.uniform(.92, 1.06); far = lambda t: .42 + (r * f - .42) * t
                path_ = [(far(t) * c, far(t) * s, .08 + lift_ * min(1, t * 1.6) + .12 * math.sin(PI * t) + curl * max(0, (t - .55) / .45) ** 2) for t in (i / 6 for i in range(7))]
                at = len(p.points)
                p.blade(path_, lambda t: w * (.50, .84, 1.0, .94, .70, .36, .015)[round(t * 6)], IVORY * (.80 if tier == 0 else 1.0), .16 if tier == 0 else .34, 1.0, (0, 0, 1), across=2, root=.92)
                for i in range(at, len(p.points)):  # dark toward the throat, with a dark vein out to the tip
                    q = m.inverted() @ p.points[i]; t = min(1, max(0, 1 - (math.hypot(q.x, q.y) - .44) / .36)); place_ = (i - at) % 5
                    t = max(t, (.80, .0, .22)[abs(place_ - 2)]) if place_ == 2 else max(t, .16 if place_ in (0, 4) else 0); p.tones[i] = p.tones[i] * (1 - t) + (WINE * 1.3 + BLUSH * .18) * t
        rows = [(.60, .16, WINE * 1.4), (.56, .27, BLUSH * .9), (.49, .14, WINE * 1.6), (.40, -.06, WINE), (.36, -.22, WINE * .6)]
        for (r0, z0, t0), (r1, z1, t1) in zip(rows, rows[1:]):
            a = p.add([(r0 * math.cos(q), r0 * math.sin(q), z0) for q in (k / 18 * math.tau for k in range(18))], [t0] * 18); b = p.add([(r1 * math.cos(q), r1 * math.sin(q), z1) for q in (k / 18 * math.tau for k in range(18))], [t1] * 18)
            for k in range(18): p.tie((a + k, a + (k + 1) % 18, b + (k + 1) % 18, b + k))
        p.face(disc(.36, 18, 0, 0, -.215), WINE * .75, False)
        key = [(.12 * math.cos(a), .09 + .12 * math.sin(a), -.19) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.11, -.27, -.19), (.11, -.27, -.19)]
        p.face(key, rgb('#030203'), False)
        for k in range(18):  # teeth, closing over the throat
            a = (k + .5) / 18 * math.tau; c, s = math.cos(a), math.sin(a); long = .24 if k % 2 else .36
            p.pipe([(.55 * c, .55 * s, .24), (.52 * c, .52 * s, .46), ((.50 - long) * c, (.50 - long) * s, .56)], lambda t: .042 * (1 - t) + .002, IVORY * 1.1, 3)
    for k in range(4):  # tendrils with drops on them
        x = (-.55, -.2, .3, .62)[k]; pts = [(x * .5, -.25, 2.95), (x, -.42, 2.72), (x * 1.15, -.38, 2.2 + .14 * k), (x * 1.0, -.46, 1.75 + .2 * k), (x * 1.2, -.52, 1.72 + .2 * k)]
        p.pipe(curve(pts, 2), lambda t: .017 * (1 - .6 * t), BLUSH * .8, 3)
        with p.moved((x * 1.2, -.52, 1.66 + .2 * k)): p.turn([(0, 0), (.028, .03, 1.3), (0, .09)], IVORY, 5)
    for k in range(7):  # leaves at the foot, big enough to sleep under
        a = k * .9 + .5; u = Vector((math.cos(a), math.sin(a), 0)); s = rng.uniform(.88, 1.05)
        if u.y < -.8: s *= .72
        p.blade([Vector((0, .5, .2)) + u * r * s + Vector((0, 0, z * s)) for r, z in ((.1, .1), (.42, .72), (.82, 1.12), (1.2, 1.12), (1.5, .80), (1.66, .45))], lambda t: .36 * math.sin(PI * min(1, .15 + .83 * t)), DEEP * rng.uniform(1.0, 1.4), .3, 2.4, across=1)
    for x, y, h, s in ((-.85, .7, 1.95, 1.0), (.80, .95, 2.35, 1.15), (.95, .25, 1.35, .75)):  # buds
        p.pipe(curve([(x * .35, .55, .25), (x * .8, y, h * .55), (x, y - .05, h * .9), (x * 1.02, y - .22, h)], 2), lambda t: .045 - .015 * t, LEAF * .8, 5)
        with Within(p, frame((x * 1.02, y - .22, h), (0, -.8, .55))): p.turn([(.03, 0, .7), (.12 * s, .10), (.14 * s, .24, 1.1), (.09 * s, .42, 1.2), (0, .58 * s, 1.2)], IVORY * .85, 8, flute=.10)
    return p.done(.45, .35, (), .25)


# ---------------------------------------------------------------- garden furniture
def rose(p, at, out, s, tone):
    with Within(p, frame(at, out, (0.1, .2, 1))):
        for r, z, t, turn in ((1.0, .0, .75, 0), (.68, .35, 1.05, .6), (.34, .62, .8, 1.2)):
            a = p.add([(0, 0, z * s)] + [(s * r * math.cos(q + turn), s * r * math.sin(q + turn), (z + .28) * s) for q in (k / 5 * math.tau for k in range(5))], [tone * t * .45] + [tone * t * 1.25] * 5, False)
            for k in range(5): p.tie((a, a + 1 + k, a + 1 + (k + 1) % 5))


def rosearch():
    """An iron arch over the path, 3.4 m wide inside and 3.1 m high, with climbing roses."""
    rng.seed(60); p = Bit('rosearch')
    R, foot = 1.66, 1.62
    line = [(R, .0), (R, .8), (R, foot)] + [(R * math.cos(a), foot + 1.6 * math.sin(a)) for a in (k / 10 * PI for k in range(1, 10))] + [(-R, foot), (-R, .8), (-R, 0)]
    for y in (-.32, .32): p.pipe([(x, y, z) for x, z in line], .026, WHITE, 3)
    for k in range(1, len(line) - 1): x, z = line[k]; p.pipe([(x, -.32, z), (x, .32, z)], .013, WHITE * .9, 3)
    for x in (-R, R):
        for z in (.55, 1.15):
            with Within(p, frame((x, 0, z), (1, 0, 0))): p.pipe(ring(.2, 7), .012, WHITE, 3)
    p.mat = 'leaf'
    dense = curve([(x, 0, z) for x, z in line], 3); m = len(dense) - 1
    for side in (0, 1):
        p.pipe([(q.x + .05 * math.sin(k * .9 + side), (.25 if side else -.25) * math.sin(k * .5 + side * 2), q.z) for k, q in enumerate(dense[2:-2])], .017, BARK * .9, 3)
    for k in range(165):
        t = rng.random(); q = dense[min(m, int(t * m))]; hub = Vector((0, 0, foot)); o = (Vector((q.x, 0, max(0, q.z - foot))) if q.z > foot else Vector((q.x, 0, 0))).normalized()
        at = Vector((q.x, rng.uniform(-.42, .42), q.z)) + o * rng.uniform(-.03, .24)
        if at.z < .45: continue
        p.leaf(at, o + Vector((rng.uniform(-.8, .8), rng.uniform(-1, 1), rng.uniform(-.3, .8))), rng.uniform(.09, .16), IVY * rng.uniform(.7, 1.7), rng.uniform(0, 6))
    for k in range(22):
        q = dense[min(m, int((k + rng.random()) / 22 * m))]; o = (Vector((q.x, 0, max(0, q.z - foot) * 1.1))).normalized(); y = rng.choice((-1, 1)) * rng.uniform(.25, .42)
        if q.z > .7: rose(p, Vector((q.x, y, q.z)) + o * rng.uniform(.02, .16), o * .5 + Vector((0, y * 2.4, .15)), rng.uniform(.085, .125), IVORY * .9 if k % 3 else BLUSH * 1.1)
    return p.done(.3, .4, (), .4, {'iron': 'leaf'})


def pot(p, x, y, z, s, tone=CLAY, sides=6):
    with p.moved((x, y, z)): p.turn([(.10 * s, 0, .7), (.14 * s, .20 * s), (.165 * s, .20 * s, .8), (.17 * s, .27 * s, 1.3), (.13 * s, .25 * s, .4), (0, .23 * s, .3)], tone, sides)


def sprig(p, x, y, z, s, kind, seed):
    """Something still growing (or not) in a pot."""
    r = random.Random(seed)
    if kind == 0:
        for k in range(7): a = k * 2.4; u = Vector((math.cos(a), math.sin(a), 0)); p.blade([Vector((x, y, z)) + u * f * s + Vector((0, 0, h * s)) for f, h in ((.02, 0), (.14, .30), (.30, .34), (.40, .20))], lambda t: .05 * s * (1 - t * .85), FERN * r.uniform(.9, 1.6), .3, 1.4)
    elif kind == 1:
        for k in range(5): a = k * 1.3; h = r.uniform(.3, .55) * s; p.pipe([(x, y, z), (x + .06 * math.cos(a), y + .06 * math.sin(a), z + h)], .008, LEAF, 3); p.leaf((x + .07 * math.cos(a), y + .07 * math.sin(a), z + h), (math.cos(a), math.sin(a), .6), .09 * s, (BLUSH if seed % 2 else IVORY * .8), a); p.leaf((x + .06 * math.cos(a + 1), y + .06 * math.sin(a + 1), z + h * .5), (math.cos(a), math.sin(a), 1), .09 * s, LEAF * 1.2, a)
    else:
        for k in range(4): a = k * 1.7; p.pipe([(x, y, z), (x + .05 * math.cos(a), y + .05 * math.sin(a), z + .22 * s), (x + .17 * math.cos(a), y + .17 * math.sin(a), z + .36 * s)], .008, DEAD * .7, 3)


def potstand():
    """Three tiers of white iron with rows of pots, 2.5 m wide. Back to a wall."""
    rng.seed(61); p = Bit('potstand')
    tiers = ((.22, -1.02), (.68, -.62), (1.14, -.22))
    for z, y in tiers:
        for k in range(3): p.box((2.5, .09, .03), (0, y - .13 + k * .13, z), WHITE * rng.uniform(.8, 1.05), '')
        p.box((2.5, .02, .07), (0, y - .185, z - .03), WHITE, 'TB')
    for x in (-1.2, 0, 1.2):
        for z, y in tiers: p.box((.05, .05, z), (x, y - .12, z / 2), WHITE * .9, 'TD')
        p.pipe([(x, -1.18, .22), (x, -.78, .68), (x, -.38, 1.14)], .018, WHITE * .9, 3); p.box((.05, .05, 1.14), (x, -.04, .57), WHITE * .9, 'TD')
    for j, (z, y) in enumerate(tiers):
        for i in range(4):
            x = -.95 + i * .63 + rng.uniform(-.05, .05)
            if (i, j) in ((2, 0),): continue
            s = rng.uniform(1.0, 1.3) * (1 + .12 * j); pot(p, x, y, z + .015, s, CLAY * rng.uniform(.7, 1.2) if (i + j) % 4 else VERD)
            p.mat = 'leaf'; sprig(p, x, y, z + .22 * s, 1.25 * s, (i * 2 + j) % 3 if (i + j) % 3 else 0, i + 7 * j); p.mat = 'iron'
    with p.moved((.38, -1.06, .36), (90, 0, 35)): pot(p, 0, 0, -.12, 1.0)  # one has fallen over
    p.clip(1, -2, .1)
    return p.done(.3, .35, (), .6, {'iron': 'leaf'})


def can(p, x, y, z, turn, s=1.0, tone=ZINC):
    with p.moved((x, y, z), (0, 0, turn)):
        p.turn([(.13 * s, 0, .7), (.135 * s, .02, 1.2), (.13 * s, .26 * s), (.12 * s, .28 * s, 1.3), (.05 * s, .32 * s, 1.1), (0, .32 * s)], tone, 10)
        p.pipe([(.11 * s, 0, .06 * s), (.26 * s, 0, .20 * s), (.40 * s, 0, .40 * s)], lambda t: .024 * s * (1 - .4 * t), tone, 5)
        with Within(p, frame((.40 * s, 0, .40 * s), (1, 0, .75))): p.turn([(.016 * s, 0), (.055 * s, .05 * s, 1.2), (0, .06 * s, 1.4)], VERD * 1.2, 7)
        p.pipe(curve([(-.12 * s, 0, .08 * s), (-.25 * s, 0, .20 * s), (-.20 * s, 0, .40 * s), (.05 * s, 0, .42 * s), (.10 * s, 0, .30 * s)], 2), .011 * s, tone * 1.2, 4)


def bench():
    """The potting bench: seed drawers, pots, a heap of soil, tools on the board, cans below. 2.7 m, back to a wall."""
    rng.seed(62); p = Bit('bench')
    for k in range(3): p.box((2.7, .25, .06), (0, -.14 - .255 * k, .92), WOOD * rng.uniform(.75, 1.1), 'D')
    p.box((2.6, .04, .16), (0, -.72, .81), WOOD * .8, 'TB')
    for x in (-1.24, 0, 1.24):
        for y in (-.70, -.08): p.box((.09, .09, .9), (x, y, .45), WOOD * .75, 'TD')
    p.box((2.6, .6, .04), (0, -.38, .26), WOOD * .7)
    with p.wall((0, -.05, 0)):
        for k in range(4): quad(p, -1.32, 1.32, .955 + k * .345, 1.295 + k * .345, .0, WOOD * rng.uniform(.4, .62))
        p.sweep([(-1.35, .95), (-1.35, 2.3), (-.5, 2.34), (0, 2.46), (.5, 2.34), (1.35, 2.3), (1.35, .95)][::-1], [(0, -.03), (0, .05, 1.2), (-.05, .05, 1.4), (-.06, 0, .7)], WOOD, False)
        for i in range(7):  # little drawers with brass knobs
            for j in range(3):
                x, y, o = -1.14 + i * .235, 1.16 + j * .19, .20 if (i, j) != (4, 1) else .34
                p.box((.22, .175, o), (x, y, o / 2), WOOD * rng.uniform(.85, 1.25), 'B' + ('' if o > .3 else 'DLR' if 0 < i < 6 else 'D'))
                quad(p, x - .055, x + .055, y + .005, y + .06, o + .003, IVORY * .55, False)
                p.face([(x - .02, y - .035, o + .012), (x, y - .055, o + .012), (x + .02, y - .035, o + .012), (x, y - .015, o + .012)], GOLD * 1.2, False)
        p.box((1.72, .03, .26), (-.435, 1.06, .13), WOOD, 'D'); p.box((1.72, .04, .26), (-.435, 1.66, .13), WOOD * 1.2, 'D')
        for x, long, kind in ((.70, .62, 0), (.88, .70, 1), (1.06, .55, 2), (1.22, .6, 0)):  # spade, fork, hoe
            p.pipe([(x, 2.18, .06), (x, 2.18 - long, .06)], .016, WOOD * 1.5, 4); y = 2.18 - long
            if kind == 0: p.plate([(x - .07, y), (x + .07, y), (x + .06, y - .16), (x, y - .23), (x - .06, y - .16)], .07, ZINC)
            elif kind == 1:
                for k in (-1, 0, 1): p.pipe([(x, y + .02, .06), (x + k * .05, y - .02, .07), (x + k * .05, y - .24, .08)], .009, ZINC, 3)
            else: p.box((.17, .05, .10), (x, y, .10), ZINC)
    for k, (x, s) in enumerate(((-1.12, .9), (-.86, .7), (-.62, .85), (-.1, .8), (.2, 1.0))):
        pot(p, x, -.18, 1.68, s, CLAY * (.8 + .1 * (k % 4)))
        if k in (0, 3): p.mat = 'leaf'; sprig(p, x, -.18, 1.86, .9, 2 if k else 0, k); p.mat = 'iron'
    for k in range(4): pot(p, .62 + .002 * k, -.42, .95 + k * .075, 1.0, CLAY * (.8 + .12 * k))  # a stack
    with p.moved((-.25, -.48, .95)):
        a = [p.add([(r * (1 + .18 * math.sin(3 * q + z * 9)) * math.cos(q) * 1.4, r * math.sin(q), z) for q in (k / 9 * math.tau for k in range(9))], [SOIL * t] * 9) for r, z, t in ((.24, 0, .8), (.15, .10, 1.3), (.04, .17, 1.8))]
        for u, v in zip(a, a[1:]):
            for k in range(9): p.tie((u + k, u + (k + 1) % 9, v + (k + 1) % 9, v + k))
    with p.moved((.22, -.56, .97), (0, 0, 25)): p.pipe([(-.14, 0, .02), (0, 0, .02)], .016, WOOD * 1.4, 5); p.face([(0, -.03, .02), (.12, -.03, .03), (.18, 0, .03), (.12, .03, .03), (0, .03, .02)], ZINC)
    can(p, -.75, -.40, .28, 200, 1.1); can(p, .85, -.45, .28, 20, 1.0, VERD); can(p, 1.05, -.36, .95, 160, .75, GOLD * .8)
    p.box((.5, .34, .24), (.1, -.42, .40), WOOD * .9, 'D')
    return p.done(.35, .3, [((-.3, -.9, 1.7), WARM, .5, 1.5)], .7, {'iron': 'leaf'})


def barrow(p):
    """A wooden wheelbarrow, half loaded with earth, a spade in it, two cans beside it."""
    a, b = [(-.34, -.36), (.34, -.36), (.34, .42), (-.34, .42)], [(-.42, -.62), (.42, -.62), (.42, .50), (-.42, .50)]
    for k in range(4):
        q = [(*a[k], .40), (*a[(k + 1) % 4], .40), (*b[(k + 1) % 4], .74), (*b[k], .74)]
        p.face(q, WOOD * 1.1); p.face([(x * .95, y * .95, z) for x, y, z in reversed(q)], WOOD * .7)
        p.box((abs(b[k][0] - b[(k + 1) % 4][0]) + .05, abs(b[k][1] - b[(k + 1) % 4][1]) + .05, .04), ((b[k][0] + b[(k + 1) % 4][0]) / 2, (b[k][1] + b[(k + 1) % 4][1]) / 2, .745), WOOD * 1.3)
    p.face([(x, y, .40) for x, y in reversed(a)], WOOD * .5)
    top_ = p.add([(x * .93, y * .93, .64) for x, y in b] + [(0, -.08, .80)], [SOIL * .9] * 4 + [SOIL * 1.7])
    for k in range(4): p.tie((top_ + k, top_ + (k + 1) % 4, top_ + 4))
    for s in (-1, 1):
        p.pipe([(s * .12, -.92, .24), (s * .30, -.2, .42), (s * .34, .5, .50), (s * .33, 1.05, .60)], .028, WOOD * 1.2, 4)
        p.box((.05, .06, .42), (s * .32, .38, .21), WOOD, 'TD')
    with Within(p, frame((0, -.92, .262), (1, 0, 0))):
        p.pipe(ring(.23, 12), .024, RUSTY, 4); p.turn([(0, -.05), (.04, -.05), (.04, .05), (0, .05)], RUSTY, 6)
        for k in range(3): c, s = math.cos(k * PI / 3), math.sin(k * PI / 3); p.pipe([(-.22 * c, -.22 * s, 0), (.22 * c, .22 * s, 0)], .012, WOOD, 3)
    p.pipe([(.1, .1, .7), (.02, .42, 1.05), (-.05, .72, 1.42)], .017, WOOD * 1.5, 5); p.pipe([(-.13, .72, 1.42), (.03, .72, 1.42)], .018, WOOD * 1.5, 4)
    can(p, .12, 1.36, 0, 70, 1.15); can(p, -.30, 1.28, 0, 200, .95, VERD)


def weave(p, profile, tone, n, a0=0.0, a1=math.tau, sides=12):
    """Basketwork: a turned surface in a chequer of light and dark, seen from both sides."""
    rows = []
    for j, (r, z) in enumerate(profile): rows.append([(r * math.cos(a0 + (a1 - a0) * k / sides), r * math.sin(a0 + (a1 - a0) * k / sides), z) for k in range(sides + 1)])
    for j, (low, high) in enumerate(zip(rows, rows[1:])):
        for k in range(sides): p.face([low[k], low[k + 1], high[k + 1], high[k]], tone * (1.15 if (j + k) % 2 else .62) * rng.uniform(.9, 1.1))


def wicker_chair(p):
    weave(p, [(.30, .02), (.27, .22), (.31, .42)], WICKER, 0, sides=10)
    weave(p, [(.31, .42), (.35, .60), (.37, .78)], WICKER, 0, -.5, PI + .5, 10)
    weave(p, [(.37, .78), (.36, .98), (.29, 1.12)], WICKER, 0, .55, PI - .55, 8)
    p.pipe([(.37 * math.cos(a), .37 * math.sin(a), z) for a, z in ((-.55, .55), (-.4, .72), (0, .79), (.45, .82), (.7, 1.0), (1.1, 1.14), (PI / 2, 1.18), (PI - 1.1, 1.14), (PI - .7, 1.0), (PI - .45, .82), (PI, .79), (PI + .4, .72), (PI + .55, .55))], .028, WICKER * 1.2, 4)
    p.turn([(.30, .42, .7), (.31, .47), (.27, .51, 1.2), (0, .52, 1.2)], BLUSH * .45, 12)


def tea():
    """Tea for three, long cold. One chair lies on its back, and one cup is still full."""
    rng.seed(64); p = Bit('tea')
    weave(p, [(.30, .0), (.13, .30), (.12, .52), (.36, .70)], WICKER * .9, 0, sides=12)
    p.turn([(.56, .69, .6), (.60, .71), (.60, .74, 1.3), (0, .745, 1.2)], WICKER, 18)
    cloth = [(.50 + .10 * (k % 2)) for k in range(16)]
    p.face([(r * math.cos(k / 16 * math.tau), r * math.sin(k / 16 * math.tau), .752) for k, r in enumerate(cloth)], IVORY * .55)
    for x, y, turn in ((-.95, .30, 75), (.30, 1.0, -15)):
        with p.moved((x, y, 0), (0, 0, turn)): wicker_chair(p)
    with p.moved((1.02, -1.0, .37), (-88, 0, 6)): wicker_chair(p)
    china = IVORY * .85
    for a in (.2, 2.3, 4.2):
        with p.moved((.36 * math.cos(a), .36 * math.sin(a), .755)):
            p.turn([(0, .004), (.085, .015, 1.1), (.09, .02, 1.3)], china, 9); p.turn([(.02, .015, .8), (.045, .05), (.052, .085, 1.2), (.045, .085, .6), (0, .07, .5)], china if a > 1 else china * np.array([1, .8, .8]), 8)
            if a > 4: p.face([(x, y, .08) for x, y, _ in disc(.044, 8)], rgb('#3a1a0c'), False)
    with p.moved((-.05, -.02, .755)):
        p.turn([(.05, 0, .8), (.10, .03), (.115, .10, 1.1), (.08, .17, 1.2), (.04, .19), (.02, .21, 1.2), (.02, .24, 1.3), (0, .25)], china, 10)
        p.pipe([(.09, 0, .07), (.17, 0, .10), (.20, 0, .18)], lambda t: .022 * (1 - .5 * t), china, 5); p.pipe(curve([(-.09, 0, .14), (-.18, 0, .16), (-.18, 0, .06), (-.10, 0, .04)], 2), .010, china, 4)
    lantern(p, .10, -.30, .755, .62)
    for k in range(9): a, r = k * 2.4, rng.uniform(.5, 1.5); p.leaf((r * math.cos(a), r * math.sin(a), .035), (.1, .1, 1), .08, DEAD * rng.uniform(.6, 1.2), a)
    return p.done(.35, .3, [((.10, -.30, 1.1), WARM, 1.4, 1.5)], .6, {'iron': 'leaf'})


def lion():
    """A stone lion's head over a basin, in a niche of its own. 1.9 m wide, 1.15 m deep, 2.75 m tall."""
    rng.seed(65); p = Bit('lion')
    p.box((1.9, .5, .3), (0, -.25, .15), STONE * .9, 'D')
    for s in (-1, 1):
        p.box((.34, .44, 1.6), (s * .74, -.24, 1.1), STONE, 'TD'); p.box((.42, .50, .12), (s * .74, -.25, 1.94), STONE * 1.1); p.box((.42, .50, .10), (s * .74, -.25, .35), STONE * 1.1, 'D')
        with p.wall((s * .74, -.46, 1.1)): p.sweep(rect(.20, 1.3), [(0, 0), (-.03, -.03, .6), (-.05, -.03, .8)], STONE, cap=1.05)
    p.box((1.2, .2, 1.7), (0, -.12, 1.15), STONE * .7, 'TDB')
    with p.wall((0, -.5, 0)):
        gable_ = [(.95, 2.0), (.95, 2.1), (.62, 2.14), (.50, 2.38), (.27, 2.56), (0, 2.63), (-.27, 2.56), (-.50, 2.38), (-.62, 2.14), (-.95, 2.1), (-.95, 2.0)]
        p.plate(gable_, .0, STONE); p.sweep(gable_, [(.03, -.46, .7), (.05, .02, 1.2), (-.04, .05, 1.4), (-.07, .01, .7)], STONE); p.face([(-x, y, -.46) for x, y in gable_], STONE * .6)
        for k in range(7):  # a shell
            a = PI * (k + .5) / 7; p.aim([(.03 * math.cos(a), 2.12, .02), (.30 * math.cos(a - .2), 2.12 + .30 * math.sin(a - .2), .02), (.34 * math.cos(a), 2.12 + .34 * math.sin(a), .06), (.30 * math.cos(a + .2), 2.12 + .30 * math.sin(a + .2), .02)], (0, 2.2, 5), STONE * 1.25)
    m = lib.MATS['iron']; hz = 1.36; big = 1.42; swell = Matrix.Translation((0, -.24, hz)) @ Matrix.Scale(big, 4) @ Matrix.Translation((0, .24, -hz))
    parts = [ball('skull', m, (0, -.34, hz + .03), (.20, .18, .21), 3), ball('muzzle', m, (0, -.53, hz - .06), (.115, .12, .085), 3), ball('nose', m, (0, -.64, hz - .01), (.052, .03, .035), 2), ball('jaw', m, (0, -.48, hz - .20), (.09, .11, .045), 3)]
    for s in (-1, 1):
        parts += [ball('brow', m, (s * .085, -.50, hz + .105), (.07, .05, .032), 2, (0, s * 14, 0)), ball('cheek', m, (s * .075, -.56, hz - .075), (.068, .075, .058), 2), ball('ear', m, (s * .19, -.36, hz + .20), (.055, .035, .065), 2)]
    for layer, (count, reach_, thick) in enumerate(((13, 1.0, .092), (11, .72, .078))):  # the mane, in two layers of locks
        for k in range(count):
            a = -PI / 2 + (k + .5 * (1 + layer)) / count * math.tau; c, s = math.cos(a) * reach_, math.sin(a) * reach_; y = -.10 * layer
            parts.append(tube('lock', m, curve([(.17 * c, -.34 + y, hz + .02 + .18 * s), (.27 * c, -.37 + y, hz + .27 * s), (.35 * c + .03 * s, -.31 + y, hz - .03 + .34 * s), (.37 * c + .09 * s, -.24 + y, hz - .08 + .36 * s)], 3), lambda t: thick * (1 - .60 * t), 6))
    head = fuse(parts, 'lionhead', .021, 1, 1150)
    p.take(head, lambda q: STONE * (1.45 if math.hypot(q.x, q.z - hz - .01) < .20 else .80) * (1.0 - .7 * max(0, 1 - abs(q.x) / .05) * (q.y < -.4) * (q.z < hz - .10)), swell)
    with Within(p, swell):
        for s in (-1, 1): p.face([(s * .085 + .028 * math.cos(a), -.538, hz + .055 + .018 * math.sin(a)) for a in (k / 7 * math.tau for k in range(7))], INK * .2, False)
        p.pipe([(0, -.55, hz - .13), (0, -.67, hz - .135)], .017, VERD, 6)
    # Half-round basin.
    n = 12
    rows = [p.add([(r * math.cos(PI + a) , -.45 + .78 * r * math.sin(PI + a), z) for a in (k / n * PI for k in range(n + 1))], [STONE * t * (1 - .3 * (k % 2) * (z < .5)) for k in range(n + 1)]) for r, z, t in ((.30, .0, .7), (.34, .10, 1.0), (.24, .22, .8), (.40, .42, .9), (.70, .56, 1.0), (.74, .60, 1.3), (.74, .66, 1.4), (.64, .67, 1.3), (.61, .60, .6), (.60, .52, .4))]
    for a, b in zip(rows, rows[1:]):
        for k in range(n): p.tie((a + k, a + k + 1, b + k + 1, b + k))
    p.mat = 'water'
    p.face([(.62 * math.cos(PI + a), -.45 + .78 * .62 * math.sin(PI + a), .585) for a in (k / n * PI for k in range(n + 1))], MURK * 1.6, False)
    p.pipe([(0, -.85, hz - .20), (0, -.865, hz - .40), (.004, -.87, .59)], lambda t: .010 * (1 - .45 * t), rgb('#7fa3b8'), 4)
    p.mat = 'leaf'
    for k in range(16):
        a = rng.uniform(-1, 1); p.leaf((a * .95, -.5 - rng.uniform(0, .05), 2.05 + .5 * (1 - abs(a)) + rng.uniform(-.25, .1)), (rng.uniform(-.4, .4), -1, .4), rng.uniform(.07, .12), IVY * rng.uniform(.7, 1.6), rng.uniform(0, 6))
    for k in range(10):  # slime where it runs over
        x = rng.uniform(-.55, .55); y = -.45 - .78 * math.sqrt(max(0, .745 ** 2 - x * x)); h = rng.uniform(.12, .4)
        p.face([(x - .03, y - .004, .66), (x, y + .02 + h * .3, .66 - h), (x + .03, y - .004, .66)], [IVY * .6, IVY * .3, IVY * .6], False)
    return p.done(.35, .25, (), .6, {'iron': 'leaf', 'water': 'leaf'})


DECK = 3.2
def gallery():
    """A spiral stair (foot toward the pool) up to a narrow gallery along the right-hand wall, a chain across its foot; and the wheelbarrow by the exit. In room coordinates."""
    rng.seed(66); p = Bit('gallery'); cx, cd, n = 6.95, 19.1, 14
    with p.moved((5.9, 32.95, 0), (0, 0, -90)): barrow(p)
    rise, first, step = DECK / (n + 1), 180 + 30, -26.4
    spot = lambda r, a, z: (cx + r * math.cos(math.radians(a)), cd + r * math.sin(math.radians(a)), z)
    rail_ = []
    for i in range(n):
        a, b, z = first + i * step, first + (i + 1) * step, (i + 1) * rise
        t_, l_ = [spot(.07, a, z), spot(1.1, a, z), spot(1.1, b, z), spot(.07, b, z)][::-1], [spot(.07, a, z - .05), spot(1.1, a, z - .05), spot(1.1, b, z - .05), spot(.07, b, z - .05)][::-1]
        p.face(t_, WHITE * .75); p.face(l_[::-1], WHITE * .5)
        for k in range(4): p.face([l_[k], l_[(k + 1) % 4], t_[(k + 1) % 4], t_[k]], WHITE * 1.05) if k != 3 else None
        m = [(Vector(spot(.45, a - 3, z - .02)) * f + Vector(spot(.95, b + 6, z - rise + .02)) * (1 - f)) for f in (0, 1)]
        mid = (a + b) / 2; p.pipe([spot(1.06, mid, z), spot(1.06, mid, z + .92)], .013, WHITE, 4); rail_.append(spot(1.06, mid, z + .94))
        if i % 3 == 1: q = Vector(spot(1.06, mid, z + .52)); u = Vector((-math.sin(math.radians(mid)), math.cos(math.radians(mid)), 0)); p.pipe([q + (u * math.cos(e) + Vector((0, 0, 1)) * math.sin(e)) * .10 for e in (k / 6 * math.tau for k in range(7))], .010, WHITE * 1.1, 3)
    p.pipe(rail_, .024, WOOD * 1.2, 5)
    with p.moved((cx, cd, 0)): p.turn([(.16, 0), (.16, .06, 1.3), (.07, .14), (.055, .3), (.055, 4.1), (.10, 4.16, 1.3), (.04, 4.24), (.09, 4.36, 1.3), (0, 4.5)], WHITE, 8)
    # Landing and deck.
    d0, d1, x0, x1 = 12.85, 21.15, 9.28, 10.62
    for a, b, c, e in ((7.0, x0, cd - .55, cd + .55), (x0, x1, d0, d1)):
        k = max(1, round((e - c) / 1.4))
        for i in range(k):
            u, v = c + (e - c) * i / k, c + (e - c) * (i + 1) / k
            p.face([(a, u, DECK), (b, u, DECK), (b, v, DECK), (a, v, DECK)], WHITE * rng.uniform(.5, .7)); p.face([(a, u, DECK - .10), (a, v, DECK - .10), (b, v, DECK - .10), (b, u, DECK - .10)], WHITE * rng.uniform(.4, .6))
    for a, b in (((x0, d0), (x0, cd - .55)), ((x0, cd + .55), (x0, d1)), ((8.0, cd - .55), (x0, cd - .55)), ((x0, cd + .55), (8.0, cd + .55)), ((x1, d0), (x0, d0)), ((x0, d1), (x1, d1))):
        a, b = Vector((*a, DECK)), Vector((*b, DECK)); far = (b - a).length; u = (b - a) / far; out = Vector((-u.y, u.x, 0)); k = max(1, round(far / .72)); up = Vector((0, 0, 1))
        p.aim([a - up * .13, b - up * .13, b + up * .03, a + up * .03], (a + b) / 2 + out, WHITE * 1.05); p.aim([a - up * .13, b - up * .13, b + up * .03, a + up * .03], (a + b) / 2 - out, WHITE * .8)
        p.pipe([a + up * .95, b + up * .95], .024, WOOD * 1.2, 4); p.pipe([a + up * .16, b + up * .16], .012, WHITE, 3)
        for i in range(k + 1):
            q = a + u * far * i / k; p.pipe([q, q + up * .95], .014, WHITE, 3)
            if i < k:
                c = q + u * far / k / 2 + up * .55; w = min(.24, far / k / 2.3); p.pipe([c + u * w * math.cos(e) + up * .34 * math.sin(e) for e in (j / 7 * math.tau for j in range(8))], .012, WHITE * 1.1, 3)
    for d in (d0 + .1, 14.9, 17.0, 19.1, d1 - .1):
        p.pipe([(10.6, d, DECK - .95), (10.35, d, DECK - .42), (9.9, d, DECK - .2), (9.32, d, DECK - .11)], .028, WHITE, 4)
        with Within(p, frame((10.38, d, DECK - .28), (0, 1, 0))): p.pipe(ring(.12, 7), .013, WHITE, 3)
    for x, d in ((8.0, cd - .5), (8.0, cd + .5)): p.pipe([(x, d, 0.3), (x, d, DECK - .1)], .035, WHITE, 6)
    # The chain across the foot of the stair, with a blank enamel disc.
    a, b = Vector(spot(1.18, first + 8, 0)), Vector(spot(1.18, first - 44, 0))
    for q in (a, b):
        with p.moved(q): p.turn([(.09, 0), (.09, .05, 1.3), (.03, .1), (.028, .95), (.055, 1.0, 1.4), (0, 1.08, 1.4)], WHITE, 6)
    u = (b - a).normalized()
    for sag, z in ((.20, .92), (.16, .55)):
        for k in range(12):
            t = (k + .5) / 12; q = a.lerp(b, t) + Vector((0, 0, z - sag * 4 * t * (1 - t))); w = u * .042 if k % 2 else Vector((u.y, -u.x, 0)) * .03 ; o = Vector((0, 0, .022)) if k % 2 else u * .045 + Vector((0, 0, .0))
            c = [q - u * .045 - Vector((0, 0, .02)), q + u * .045 - Vector((0, 0, .02)), q + u * .045 + Vector((0, 0, .02)), q - u * .045 + Vector((0, 0, .02))]
            p.face(c, RUSTY * (1.6 if k % 2 else .9), False); p.face(c[::-1], RUSTY * (1.6 if k % 2 else .9), False)
    q = a.lerp(b, .5) + Vector((0, 0, .58)); out = Vector((u.y, -u.x, 0)); out = out if out.x < 0 else -out
    with Within(p, frame(q + out * .02, out)): p.turn([(.13, 0), (.13, .012, 1.2), (0, .014, 1.1)], WINE * 1.5, 14); quad(p, -.085, .085, -.022, .022, .016, IVORY * .8, False)
    return p.done(.4, .35, (), .9, {'iron': 'leaf'})


def lamppost():
    p = Bit('lamppost')
    p.turn([(.13, .2), (.13, .46, 1.2), (.07, .54), (.085, .66, 1.3), (.04, .74), (.032, 1.9), (.055, 1.95, 1.4), (.03, 2.0), (.028, 2.22), (.05, 2.27, 1.3), (.02, 2.32)], WHITE * .9, 7)
    for w in (-1, 1): p.pipe(curve([(w * .03, 0, 1.75), (w * .18, 0, 1.82), (w * .22, 0, 1.97), (w * .11, 0, 2.0)], 2), .012, WHITE, 3)
    lantern(p, 0, 0, 2.30, 1.15)
    return p.done(.3, .4, [((0, -.25, 2.5), WARM, .8, 1.4)], .8)


def basket(name, seed, drop=1.55):
    """A hanging basket on three chains; its hook is the origin."""
    rng.seed(seed); p = Bit(name)
    p.pipe([(0, 0, .02), (0, 0, -drop + .75)], .010, WHITE * .8, 3)
    for k in range(3): a = k / 3 * math.tau; p.pipe([(0, 0, -drop + .76), (.27 * math.cos(a), .27 * math.sin(a), -drop)], .008, WHITE * .8, 3)
    p.turn([(0, -drop - .28), (.13, -drop - .25), (.23, -drop - .13), (.28, -drop, 1.3), (.25, -drop + .03, 1.0), (0, -drop + .05)], BARK * .8 + IVY * .4, 9)
    p.pipe(ring(.285, 9, -drop), .014, WHITE, 3)
    p.mat = 'leaf'
    for k in range(9):
        a = k * 2.4; u = Vector((math.cos(a), math.sin(a), 0)); s = rng.uniform(.8, 1.15); far = -.55 - .3 * (k % 3)
        p.blade([Vector((0, 0, -drop)) + u * r * s + Vector((0, 0, z)) for r, z in ((.08, .04), (.24, .24), (.42, .12), (.50, -.20), (.48, far))], lambda t: .055 * math.sin(PI * min(1, .2 + .78 * t)), (FERN if k % 2 else LEAF) * rng.uniform(1, 1.5), .3, 1.4, jag=.25)
    for k in range(16):
        a = rng.uniform(0, 6.3); r = rng.uniform(.1, .33); p.leaf((r * math.cos(a), r * math.sin(a), -drop + rng.uniform(.04, .17)), (math.cos(a), math.sin(a), 1), rng.uniform(.06, .1), (IVY * 1.5 if k % 3 else IVORY * .8), a * 3)
    return p.done(.3, .4, (), .4, {'iron': 'leaf'})


def loose():
    """A lantern on a long chain that has come loose at one side: node "lantern_hang"."""
    p = Bit('loose_mesh')
    p.pipe([(0, 0, .02), (0, 0, -.95)], .012, RUSTY, 3)
    for k in range(5): p.pipe([(-.02, 0, -.12 - k * .18), (.02, 0, -.16 - k * .18)], .016, RUSTY * 1.4, 3)
    with p.moved((0, 0, -1.72), (0, 7, 0)): lantern(p, 0, 0, 0, 1.25)
    return p.done(.25, .5, (), .8)


def shafts():
    """Moonlight in the wet air: faint slanted sheets that stand on the bars of light on the floor. Soft at every edge."""
    p = Bit('shafts', 'glow-shaft'); alpha = []
    for k, (x, d, w, s) in enumerate(((-1.6, 6.2, .55, .8), (-2.4, 9.0, .8, 1.0), (-1.9, 14.4, .7, .9), (-.6, 17.2, 1.0, 1.0), (-2.6, 20.1, .6, .8), (-.4, 24.4, .8, .8), (-2.2, 28.7, .7, .9))):
        foot, head = Vector((x, d, .05)), Vector((x + 3.0, d + 1.1, 7.3)); side = Vector((-.45, .89, 0))
        rows = []
        for t, f in ((0, .25), (.25, 1), (.7, .7), (1, 0)):
            c = foot.lerp(head, t); rows.append(p.add([c + side * w * u for u in (-1, -.35, .35, 1)], [STONE] * 4, False)); alpha += [f * s * g for g in (0, 1, 1, 0)]
        for a, b in zip(rows, rows[1:]):
            for i in range(3): p.tie((a + i, a + i + 1, b + i + 1, b + i))
    obj = p.build(.1)
    layer = obj.data.color_attributes['Col']
    for i, a in enumerate(alpha): layer.data[i].color = (1, 1, 1, a)
    return obj


# ---------------------------------------------------------------- the plan
SOLID = {'potstand': [(-1.3, 1.3, 0, 1.25)], 'bench': [(-1.4, 1.4, 0, .82)], 'tea': [(-1.4, 1.45, -1.4, .85)], 'lion': [(-1.0, 1.0, 0, 1.12)]}
SIZE = {'palm': .5, 'fanpalm': .5, 'treefern': .5, 'banana': 1.25, 'elephant': 1.12, 'lowfern': .80, 'bromeliad': .64, 'cover': .62}


def plan(chains):
    placed, moving, solids, plants = [], [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn); spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)}
        (moving if extra else placed).append({**spot, **(extra or {})})
        for x0, x1, z0, z1 in SOLID.get(piece, []):
            q = [(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]; xs, zs = zip(*q); solids.append((min(xs), max(xs), -max(zs), -min(zs)))

    def grow(piece, x, d, turn): plants.append((x, d, SIZE[piece])); put(piece, x, d, turn, max(0, soil_height(x, d) - .37))

    for k in range(8):
        d = PITCH * (k + .5); put('bay_b' if k in (1, 4, 6) else 'bay_a', 11, d, -90); put('bay_b' if k in (2, 5) else 'bay_a', -11, d, 90)
        if k: put('arch', 0, PITCH * k); put('arch', 0, PITCH * k, 180)
    put('endwall', 0, 0, 180); put('endwall', 0, 34, 0)
    for name in ('floor', 'beds', 'gallery', 'shafts'): put(name, 0, 0)
    put('pool', 0, 17)
    solids.append((5.85, 8.05, 18.0, 20.2))
    wardrobes = [{'x': -9.85, 'z': -8.0, 'rotY': 1.5708}, {'x': 9.85, 'z': -26.0, 'rotY': -1.5708}, {'x': -5.9, 'z': -32.85, 'rotY': 0.0}]
    dressers = [{'x': 6.2, 'z': -1.03, 'rotY': 3.14159}, {'x': 9.97, 'z': -31.9, 'rotY': -1.5708}]

    put('flower', 2.68, 24.5, -4); plants.append((2.68, 24.2, 1.75))
    put('rosearch', 3.0, 7.4); put('rosearch', -2.96, 24.75)
    put('bench', -10.62, 2.1, 90); put('potstand', 10.62, 2.05, -90); put('potstand', -10.62, 31.95, 90)
    solids.append((4.7, 7.5, 32.45, 33.45))  # the wheelbarrow
    put('tea', -7.75, 27.7, 0); put('lion', -6.72, 19.1, 90)
    for x, d in ((4.78, 5.3), (-6.1, 6.3), (6.45, 14.7), (6.1, 27.7)): put('lamppost', x, d, 40, .15); plants.append((x, d, .3))
    # The tall ones by hand, where they frame the way without closing it.
    for x, d, t in ((7.7, 7.0, 20), (-3.9, 7.0, 150), (-8.3, 15.2, 80), (-7.9, 23.2, 200), (4.7, 28.3, 300)): grow('palm', x, d, t)
    for x, d, t in ((5.7, 10.4, 0), (-9.0, 20.6, 90), (8.6, 22.0, 200), (-9.0, 12.3, 120)): grow('fanpalm', x, d, t)
    for x, d, t in ((-3.15, 9.35, 30), (8.0, 15.4, 100), (4.6, 25.2, 40), (8.4, 11.3, 0)): grow('treefern', x, d, t)
    for x, d, t in ((9.2, 5.1, 60), (-4.9, 5.75, 200), (-9.2, 17.6, 10), (-6.0, 22.0, 90), (7.2, 12.8, 250)): grow('banana', x, d, t)
    r = random.Random(77); want = [('elephant', 13), ('lowfern', 24), ('bromeliad', 13), ('cover', 60)]
    for piece, n in want:
        tries = 0
        while n and tries < 6000:
            tries += 1; x, d = r.uniform(-10, 10), r.uniform(4, 30); size = SIZE[piece]
            if float(walk(x, d)) < size - .04 or min(abs(x - w) for w in (-10.66, 10.66)) < size * .9: continue
            if piece == 'elephant' and abs(x) < 1.7: continue
            if any(math.hypot(x - a, d - b) < (size + c) * (.74 if piece != 'cover' else .5) for a, b, c in plants) or piece == 'cover' and math.hypot(x - 2.8, d - 23.4) < 1.1 or any(a - .1 < x < b + .1 and c - .1 < d < e + .1 for a, b, c, e in solids) or any(abs(abs(x) - COL) < .45 and abs(d - PITCH * k) < .45 for k in range(9)): continue
            grow(piece, x, d, r.randrange(0, 360, 15)); n -= 1
        if n: print('NOTE', n, piece, 'did not fit')
    # Ivy over the kerbs and up some of the columns.
    edge = [(q, slope(*q)) for pts, _ in chains for q in pts[3:-3]]; spots = []
    while len(spots) < 16:
        q, g = r.choice(edge)
        if all((q - o).length > 2.6 for o in spots) and float(walk(*(q + g * .8))) > .6 and all(g.dot(slope(*(q + Vector((-g.y, g.x)) * e))) > .93 for e in (-.6, .6)) and 4.5 < q.y < 29.8 and (q - Vector((2.6, 22.6))).length > 1.4: spots.append(q); put('creeper', q.x, q.y, math.degrees(math.atan2(-g.x, g.y)))
    for x, k, t in ((-COL, 1, 0), (COL, 2, 90), (-COL, 4, 200), (COL, 4, 30), (-COL, 6, 120), (COL, 6, 270), (-COL, 7, 80), (COL, 7, 10)): put('climber', x, PITCH * k, t)
    for x, k, t in ((-10.56, 3, 90), (-10.56, 4, 70), (-10.56, 5, 110), (-10.56, 6, 80), (10.56, 2, 270), (10.56, 5, 250)): put('climber', x, PITCH * k, t)
    for x, d, y in ((-3.1, 12.75, 5.72), (3.1, 12.75, 5.72), (-3.3, 29.75, 5.72), (3.3, 21.25, 5.72), (-COL, 10.6, 5.5), (COL, 23.4, 5.5)): put('basket', x, d, d * 40 % 360, y)
    rock = lambda node, axis, speed, swing: {'node': node, 'axis': axis, 'speed': speed, 'swing': swing}
    put('basket_loose', -3.3, 4.25, 0, 5.72, rock('basket_hang', 'x', 1.3, .10)); put('basket_loose', 3.3, 29.75, 60, 5.72, rock('basket_hang', 'x', 1.1, .08))
    put('loose', -1.95, 30.6 - .85, 0, 5.72, rock('lantern_hang', 'z', 1.6, .16)); put('nodder', -6.75, 21.35, -115 + 180, .4, rock('leaf', 'x', .7, .07))

    # Colliders: everything solid between the walls, cut into rectangles on a quarter-metre grid, so none overlap.
    s = .25; xs, ds = np.arange(-10.5 + s / 2, 10.5, s), np.arange(.5 + s / 2, 33.5, s)
    X, D = np.meshgrid(xs, ds, indexing='ij'); solid = (walk(X, D) > .02) | (np.hypot(X, D - 17) < 3.08)
    for a, b, c, e in solids: solid |= (X > a) & (X < b) & (D > c) & (D < e)
    boxes = [dict(zip(('minX', 'maxX', 'minZ', 'maxZ'), b)) for b in ((-11, -10.5, -34, 0), (10.5, 11, -34, 0), (-10.5, -1.6, -.5, 0), (1.6, 10.5, -.5, 0), (-10.5, -1.6, -34, -33.5), (1.6, 10.5, -34, -33.5))]
    left = solid.copy()
    while left.any():
        best = (0,)
        for i in range(left.shape[0]):  # the largest rectangle that is still free, by histogram
            tall = np.zeros(left.shape[1], int)
            if not left[i].any(): continue
            wide = left[i:].cumprod(0).sum(0); stack = []
            for j in range(left.shape[1] + 1):
                h = wide[j] if j < left.shape[1] else 0; start_ = j
                while stack and stack[-1][1] >= h:
                    start_, g = stack.pop()
                    if g * (j - start_) > best[0]: best = (g * (j - start_), i, i + g, start_, j)
                stack.append((start_, h))
        _, i0, i1, j0, j1 = best; left[i0:i1, j0:j1] = False
        if best[0] < 2: continue  # single corner cells are too small to matter
        boxes.append({'minX': round(-10.5 + i0 * s, 3), 'maxX': round(-10.5 + i1 * s, 3), 'minZ': round(-.5 - j1 * s, 3), 'maxZ': round(-.5 - j0 * s, 3)})

    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q, **({'spark': True} if sp else {})} for x, d, y, c, i, q, sp in (
        (4.78, 5.3, 2.75, '#ffb45e', 1.3, 13, 0), (-6.1, 6.3, 2.75, '#ffb45e', 1.05, 12, 0), (6.45, 14.7, 2.75, '#ffb45e', 1.1, 12, 1), (6.1, 27.7, 2.75, '#ffb45e', 1.05, 12, 0),
        (-1.95, 30.6, 3.9, '#ffb866', 1.9, 15, 0), (-7.65, 28.2, 1.35, '#ffa850', .8, 9, 0), (.4, 19.6, 6.6, '#9dbcff', 1.7, 22, 0), (-3.4, 10.2, 6.4, '#8fb0ff', 1.2, 18, 0))]
    everything = boxes + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.1, .53) for s in dressers]
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': boxes, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 2.75, 'y': 2.05, 'z': -11.2}, 'lights': lights}
    return layout, everything


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); free = room >= .4; seen = flood(free, lib.cell(0, -1))
    def reached(x, z, map_=seen): i, j = lib.cell(x, z); return bool(map_[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.3, s['z'] + math.cos(s['rotY']) * 1.3) for s in layout['wardrobes'] + layout['dressers']]
    report = {'exit reached': reached(0, -33), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'colliders': len(layout['colliders']), 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int((free & ~seen).sum())}
    xs, ds = np.arange(-W / 2, W / 2 + .01, STEP), np.arange(0, L + .01, STEP)
    def without(keep):  # close one way and see whether the exit can still be reached
        m = free & ~keep(xs[:, None], ds[None, :]); return reached(0, -33, flood(m, lib.cell(0, -1)))
    ways = {'without the main path at the front': lambda x, d: (x > 1) & (x < 5) & (abs(d - 7.5) < .6), 'without the side path at the front': lambda x, d: (x < -6) & (abs(d - 7.0) < .6), 'without the left of the pool': lambda x, d: (x < 0) & (abs(d - 17) < .6),
            'without the right of the pool': lambda x, d: (x > 0) & (abs(d - 17) < .6), 'without the main path at the back': lambda x, d: (x < -1) & (x > -5) & (abs(d - 25) < .6), 'without the side path at the back': lambda x, d: (x > 6) & (abs(d - 25) < .6)}
    report['exit still reached'] = {k: without(f) for k, f in ways.items()}
    wide = flood(room >= 1.12, lib.cell(0, -2)); spots = np.argwhere(wide)  # 2.6 m less the grid and the rounding of the boxes
    report['exit by a way 2.5 m wide'] = bool(wide[lib.cell(0, -32)])
    lost = 0; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.25).reshape(room.shape); open_ = free & seen & ~near
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.25)
    report['deepest dead end (m)'] = round(lost, 2)
    over = lambda a, b, m=.001: min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > m and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > m
    doors = [{'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.501}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -33.499, 'maxZ': -30}]
    report['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in doors); clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .06)]
    report['footprints overlapping'] = len(clash)
    fronts_ = [lib.box_of({'x': s['x'] + math.sin(s['rotY']) * q, 'z': s['z'] + math.cos(s['rotY']) * q, 'rotY': s['rotY']}, w, h) for s, q, w, h in [(s, .65 + .7, .9, .69) for s in layout['wardrobes']] + [(s, .53 + .65, 1.0, .64) for s in layout['dressers']]]
    report['things in the free space before wardrobes and dressers'] = sum(over(b, f, .05) for f in fronts_ for b in boxes)
    e = layout['eyes']; report['clear round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['wardrobe and dresser fronts reached']) and all(report['exit still reached'].values()) and report['exit by a way 2.5 m wide'], 'ways'); must(lost <= 5, 'dead end')
    must(not report['colliders in the door zones'] and not clash and not report['things in the free space before wardrobes and dressers'], 'colliders')
    print('CHECK plan', json.dumps(report, indent=1, default=lambda v: v.item()))
    for c in clash[:6]: print('CLASH', c)


def check_world(layout, by_name, parts):
    pts, tris, owner, count, outside, low = [], [], [], 0, [], {}
    closets = [(lib.box_of(s, 1.0, .65), 3.45) for s in layout['wardrobes']] + [(lib.box_of(s, 1.1, .53), 1.24) for s in layout['dressers']]; inside = {}
    def take(name, mesh, m):
        nonlocal count
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ np.array(m)[:3, :3].T + np.array(m)[:3, 3]
        if q[:, 0].min() < -11.002 or q[:, 0].max() > 11.002 or q[:, 1].min() < -.002 or q[:, 1].max() > 34.002 or q[:, 2].min() < -.002 or q[:, 2].max() > 8.402: outside.append((name, q.min(0).round(3).tolist(), q.max(0).round(3).tolist()))
        if name not in ('floor', 'shafts', 'rosearch', 'arch', 'bay_a', 'bay_b', 'endwall', 'beds', 'pool', 'potstand', 'bench', 'tea', 'lion'):
            over = (q[:, 2] < 2.3) & (q[:, 2] > .6); w = walk(q[:, 0], q[:, 1]); hit = over & (w < -.10)
            if name == 'gallery': hit &= (np.hypot(q[:, 0] - 6.95, q[:, 1] - 19.1) > 1.3) & (q[:, 1] < 32)
            if hit.any(): k = int(np.argmin(np.where(hit, w, 9))); low.setdefault(name, []).append((round(float(-w[k]), 2), q[k].round(2).tolist()))
        for b, h in closets:
            hit = (q[:, 0] > b['minX']) & (q[:, 0] < b['maxX']) & (-q[:, 1] > b['minZ']) & (-q[:, 1] < b['maxZ']) & (q[:, 2] < h) & (q[:, 2] > .05)
            if hit.any(): inside[name] = q[hit][0].round(2).tolist()
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner.extend([name] * (len(t) // 3)); count += len(q)
    for s in layout['placements']:
        if s['piece'] != 'shafts': take(s['piece'], by_name[s['piece']].data, spin(s))
    for s in layout['moving']:
        turn = Matrix.Rotation(s['swing'], 4, {'x': 'X', 'y': 'Z', 'z': 'Y'}[s['axis']])
        for m in (Matrix(), turn, turn.inverted()): take(s['piece'], parts[s['piece']].data, spin(s) @ m)
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside or 'none')
    must(not low, 'plants hang into the way'); print('CHECK hanging over the way below 2.3 m:', {k: max(v) for k, v in low.items()} or 'nothing')
    must(not inside, 'in a wardrobe'); print('CHECK inside a wardrobe or dresser:', inside or 'nothing')
    pts, tris = np.concatenate(pts), np.concatenate(tris); owner = np.array(owner); g = np.stack([pts[:, 0], pts[:, 2], pts[:, 1]], 1)[tris]; lo, hi = g.min(1), g.max(1)
    within = lambda x0, x1, y0, y1, d0, d1: sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > d0) & (lo[:, 2] < d1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, .52, 4), 'exit zone': within(-1.8, 1.8, .035, 4.1, 30, 33.48), 'door casing, entrance': within(-1.6, 1.6, .035, 4.1, .40, 3), 'door casing, exit': within(-1.6, 1.6, .035, 4.1, 31, 33.60),
             'openings': within(-1.19, 1.19, .035, 3.49, -1, .37) + within(-1.19, 1.19, .035, 3.49, 33.63, 35)}
    must(not any(zones.values()), 'door zones'); print('CHECK door zones hold:', {k: v or 'nothing' for k, v in zones.items()})
    print('CHECK along x = 0, 1 m to each side, from 2.4 m up to 4.5 m:', within(-1, 1, 2.4, 4.5, .6, 33.4) or 'nothing', '| from 1.3 m to 2.4 m:', within(-1, 1, 1.3, 2.4, .6, 33.4) or 'nothing')
    print('CHECK highest floor point', round(float(max(v.co.z for v in by_name['floor'].data.vertices if float(walk(v.co.x, v.co.y)) < 0)), 4))
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k = 4000; golden = PI * (3 - math.sqrt(5)); leaks, wrong, total = [], {}, 0
    for at in ((0, 2, 1.7), (2.9, 9, 1.7), (-7.9, 6, 1.7), (-4.4, 16, 1.7), (4.4, 18, 1.7), (7.9, 28, 1.7), (-2.9, 28, 1.7), (0, 31.5, 1.7)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d); total += 1
            if hit is None:
                far = (34 - at[1]) / d.y if d.y > 0 else -at[1] / d.y if d.y else 0; x, h = at[0] + d.x * far, at[2] + d.z * far
                if not (abs(x) < 1.3 and h < 3.6): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0 and owner[index] in ('bay_a', 'bay_b', 'endwall', 'floor', 'beds', 'arch'): wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, hit.y)])
    must(len(leaks) < 4, f'{len(leaks)} holes in the shell'); print('CHECK holes in the shell:', len(leaks), 'of', total, leaks[:5], '| rays that met the back of a face:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none')
    # The exit door from the main path: the share of its opening that can be seen.
    for at in ((0, 1, 1.7), (3.0, 9.0, 1.7), (1.4, 12.2, 1.7), (-4.4, 15.5, 1.7), (4.4, 15.5, 1.7), (-4.0, 19.5, 1.7), (-3.0, 23, 1.7)):
        n = [tree.ray_cast(Vector(at), (Vector((x, 33.9, h)) - Vector(at)).normalized())[0] for x in np.linspace(-1.1, 1.1, 7) for h in np.linspace(.2, 3.4, 9)]
        print(f'CHECK exit door seen from x {at[0]}, d {at[1]}: {round(100 * sum(q is None or q.y > 33.4 for q in n) / len(n))} %')


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']; top_ = [nodes[i] for i in head['scenes'][0]['nodes']]
    need = {s['piece'] for s in layout['placements'] + layout['moving']}; names = {n['name'] for n in top_}
    odd = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix')) or ('translation' in n and n in top_)]
    kids = {n['name']: [nodes[c]['name'] for c in n['children']] for n in nodes if n.get('children')}
    must(need == names and not odd and all(s['node'] in kids[s['piece']] for s in layout['moving']), 'file nodes')
    print('CHECK file: missing', need - names or 'none', '| unused', names - need or 'none', '| turned, scaled or moved', odd or 'none', '| children', kids, '| images, animations', len(head.get('images', [])), len(head.get('animations', [])), '| extensions', head.get('extensionsUsed', []))
    print('CHECK vertices', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']), '| materials', [(m['name'], m.get('alphaMode', 'OPAQUE'), 'two-sided' if m.get('doubleSided') else 'one-sided') for m in head['materials']])


def main():
    start(34); layout_only = os.environ.get('PLAN_ONLY')
    chains = outlines(); print('EDGES', [(len(c), 'closed' if o else 'open') for c, o in chains])
    layout, boxes = plan(chains); check_plan(layout, boxes)
    if layout_only: return
    white = '#ffffff'
    lib.MATS = {'iron': material('iron', white, .58, .05), 'leaf': material('leaf', white, .55), 'wet': material('wet', white, .36), 'earth': material('earth', white, .97), 'water': material('water', white, .08, .1), 'glow-lamp': material('glow-lamp', '#ffd08a', .5, emit='#ffc26c'),
                'glow-night': material('glow-night', '#16263a', .22, emit='#0c1728'), 'glow-moon': material('glow-moon', '#5b7894', .25, emit='#33496a'), 'glow-shaft': material('glow-shaft', '#a8c4e8', 1, emit='#6f90bd')}
    for name in ('leaf', 'glow-shaft'): lib.MATS[name].use_backface_culling = False
    lib.MATS['glow-shaft'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .07; lib.MATS['glow-shaft'].surface_render_method = 'BLENDED'
    broken = {('a', 1, 2), ('n', 2, 1), ('n', 3, 3), ('u', 4, 2), ('a', 3, 1)}
    pieces = [bay('bay_a', 3), bay('bay_b', 9, sorted(broken)), endwall(), arch(), floor(chains), beds(chains), pool(), palm(), fanpalm(), treefern(), banana(), elephant(), lowfern(), bromeliad(), cover(), creeper(), climber(), flower(), rosearch(), potstand(), bench(), tea(), lion(), gallery(), lamppost(), basket('basket', 71), shafts()]
    twin = bpy.data.objects.new('basket_loose_mesh', next(o for o in pieces if o.name == 'basket').data); bpy.context.scene.collection.objects.link(twin)
    parts = {'basket_loose': twin, 'loose': loose(), 'nodder': nodder()}
    for name, node in (('basket_loose', 'basket_hang'), ('loose', 'lantern_hang'), ('nodder', 'leaf')):  # three.js needs every name in the file to be different
        root, hinge = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None)
        for o in (root, hinge): bpy.context.scene.collection.objects.link(o)
        hinge.parent = root; parts[name].parent = hinge; pieces.append(root)
    bpy.context.view_layer.update()
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); out = os.path.join(DRAFT, 'glasshouse.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    pack(out)
    by_name = {o.name: o for o in pieces}; used = [s['piece'] for s in layout['placements']] + [s['piece'] for s in layout['moving']]; total = calls = 0
    for obj in pieces:
        mesh = parts[obj.name].data if obj.name in parts else obj.data; t = sum(len(f.vertices) - 2 for f in mesh.polygons); n = used.count(obj.name); mats = [m.name for m in mesh.materials]; c = len(mats) * (n if obj.name in parts else 1)
        total += n * t; calls += c; print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(mesh.vertices)} corners, {"+".join(mats)}')
    size = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {size:.3f} MB, {len(pieces)} pieces')
    must(total <= 112000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(size < 1.2, f'{size:.2f} MB')
    check_file(out, layout); check_world(layout, by_name, parts)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'glasshouse-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('glasshouse.glb', 'glasshouse-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    with open(os.path.join(DRAFT, 'preview-layout.json'), 'w') as f: json.dump(layout, f)
    # The whole room, placed, to open in Blender.
    for i, s in enumerate(layout['placements'] + layout['moving']):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", (parts.get(s['piece']) or by_name[s['piece']]).data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
        if s['piece'] in parts: obj.matrix_world = spin(s) @ Matrix.Rotation(s['swing'] * .6, 4, {'x': 'X', 'z': 'Y'}[s['axis']])
    keep = {f"{s['piece']}.{i:03d}" for i, s in enumerate(layout['placements'] + layout['moving'])}
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'glasshouse.blend'), compress=True)


def pack(path_):
    """Stores the colours of a GLB in one byte each, which the format allows and which saves a tenth of the file."""
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size])
    data, views = raw[28 + size:], head['bufferViews']; blocks = [data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in views]
    for i in {q['attributes']['COLOR_0'] for m in head['meshes'] for q in m['primitives']}:
        a = head['accessors'][i]; assert a['componentType'] == 5123 and a['type'] == 'VEC4' and not a.get('byteOffset')
        blocks[a['bufferView']] = np.round(np.frombuffer(blocks[a['bufferView']], '<u2') / 257).astype('u1').tobytes(); a['componentType'] = 5121
    out = b''
    for v, b in zip(views, blocks): v['byteOffset'], v['byteLength'] = len(out), len(b); out += b + b'\0' * (-len(b) % 4)
    head['buffers'][0]['byteLength'] = len(out)
    body = json.dumps(head, separators=(',', ':')).encode(); body += b' ' * (-len(body) % 4)
    open(path_, 'wb').write(raw[:8] + struct.pack('<II', 28 + len(body) + len(out), len(body)) + raw[16:20] + body + struct.pack('<I', len(out)) + raw[24 + size:28 + size] + out)


if __name__ == '__main__':
    main()
