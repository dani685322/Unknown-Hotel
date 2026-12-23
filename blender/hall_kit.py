"""Kit of parts for the hotel's ordinary hallways: panelling, pilasters, ceiling, guest rooms and what stands about.

    blender --background --factory-startup --threads 4 --python blender/hall_kit.py

Writes src/assets/rooms/hall.glb, checks it, assembles a sample hallway in scenes/hall.blend and takes the pictures.
SHOTS=entrance,wall,up picks pictures (names in SHOTS_, SHOTS=none for none). Original designs.

All coordinates here are GAME axes: x right, y up, z out of the wall into the room (`Kit` turns them into Blender's).
Every piece is modelled where it belongs above the floor, so the game puts all of them at y = 0.
"""
import json
import math
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library
from library import DARK, EDGE, GOLD, HOLLOW, IRON, PAGE, STONE, WINE, WOOD, Piece, Within, arch, rect, rgb
from hotel_kit import *

ROOT = os.path.normpath(os.path.join(HERE, '..'))
GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'hall.glb')
PI = math.pi
rng = random.Random(7)
PLASTER, LINEN, SILVER, BLACK = rgb('#8d7d66'), rgb('#a99c84'), rgb('#9a958a'), rgb('#0b0908')
ENAMEL, CREAM, RED, SKIN, RAW = rgb('#1b4337'), rgb('#b5a27a'), rgb('#74201a'), rgb('#a8937a'), rgb('#a87a4c')
NIGHT = rgb('#1c2a3c')
WARM = np.array([1.5, .85, .38])
STRETCH = ('wainscot', 'wainscot_worn', 'cornice', 'beam', 'coffer')
LIMITS = {'wainscot': 540, 'wainscot_worn': 515, 'pilaster': 816, 'cornice': 310, 'beam': 310, 'coffer': 490, 'guestdoor_a': 750, 'guestdoor_b': 1073, 'guestdoor_open': 882, 'hat_rail': 560, 'picture_turned': 330, 'paper_torn': 400, 'gas_bracket': 600, 'hatch': 330, 'lift_lobby': 3500, 'stairs_lobby': 3500}


# ---------------------------------------------------------------- the modelling helper
class Kit(Piece):
    figured = False  # hall_kit.py and hall_parts.py switch the grain on; other kits that borrow this builder keep their plain colours

    def __init__(self, name, seed=1):
        super().__init__(name)
        self.at = Matrix.Rotation(PI / 2, 4, 'X')
        self.along, self.tree, self.period = None, 0.0, 0.0  # which way the grain runs (None: the long way), which board it is, after how many metres of x it repeats
        rng.seed(seed)

    def add(self, points, tones, ao=True):
        if Kit.figured and ao and self.mat == 'walnut' and self.along != 'none' and len(points) > 1:
            size = [max(q[k] for q in points) - min(q[k] for q in points) for k in range(3)]
            axis = size.index(max(size)) if self.along is None else self.along
            tones = [grain(t, q, axis, self.tree, self.period) if woody(t) else t for q, t in zip(points, tones)]
        elif Kit.figured and ao and self.mat == 'brass': tones = [t * (.94 + .42 * noise.noise(Vector(q) * 8)) for q, t in zip(points, tones)]
        return super().add(points, tones, ao)

    def turn(self, *a, **k):
        old, self.along = self.along, 2 if self.along is None else self.along
        super().turn(*a, **k); self.along = old

    def pipe(self, *a, **k):
        old, self.along = self.along, 'none'
        super().pipe(*a, **k); self.along = old

    def of(self, board, along=None):
        """Everything built inside is cut from this board (its grain differs from that of its neighbours)."""
        return Board(self, board, along)

    def stand(self, x=0, y=0, z=0, rot=(0, 0, 0)):
        """A frame whose third axis points up, for `turn` and for `sweep` round a plan. `rot` tilts it in game axes."""
        turn = Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X') @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z')
        return Within(self, Matrix.Translation((x, y, z)) @ turn @ Matrix.Rotation(-PI / 2, 4, 'X'))

    def block(self, w, h, d, x, y, z, tone, skip='B', ao=True):
        """A plain box centred on x, y, z without the faces in `skip` (Front Back Left Right Top Down)."""
        a, b, c, e, f, g = x - w / 2, x + w / 2, y - h / 2, y + h / 2, z - d / 2, z + d / 2
        sides = {'F': [(a, c, g), (b, c, g), (b, e, g), (a, e, g)], 'B': [(b, c, f), (a, c, f), (a, e, f), (b, e, f)], 'R': [(b, c, g), (b, c, f), (b, e, f), (b, e, g)],
                 'L': [(a, c, f), (a, c, g), (a, e, g), (a, e, f)], 'T': [(a, e, g), (b, e, g), (b, e, f), (a, e, f)], 'D': [(a, c, f), (b, c, f), (b, c, g), (a, c, g)]}
        for key, corners in sides.items():
            if key not in skip: self.face(corners, tone * (1.2 if key == 'T' else 1), ao)

    def board(self, w, h, d, x, y, z, tone, bevel=.008):
        """A board on the wall side of z, with a worn edge."""
        self.sweep(rect(w, h, x, y), [(0, z), (0, z + d - bevel), (-bevel, z + d, 1.35)], tone, cap=1.0)

    def run(self, profile, x0, x1, tone, ends='', cuts=None):
        """A straight moulding along x: [(z, y, brightness)] from its lower edge over the front to the top. `cuts` tells for some strips (by number) in how many lengths they fall."""
        for k, ((z0, y0, *_), (z1, y1, *t)) in enumerate(zip(profile, profile[1:])):
            n = (cuts or {}).get(k, 1)
            if n > 1:
                self.grid([[(x0 + (x1 - x0) * i / n, y, z) for i in range(n + 1)] for y, z in ((y0, z0), (y1, z1))], tone * (t[0] if t else 1)); continue
            self.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)], tone * (t[0] if t else 1))
        loop = [(z, y) for z, y, *_ in profile]
        loop = ([(0, loop[0][1])] if loop[0][0] > 1e-6 else []) + loop + ([(0, loop[-1][1])] if loop[-1][0] > 1e-6 else [])
        if 'L' in ends: self.face([(x0, y, z) for z, y in loop], tone * .9)
        if 'R' in ends: self.face([(x1, y, z) for z, y in reversed(loop)], tone * .9)

    def wrap(self, profile, w, d, tone, x=0, z=0, top=0):
        """A moulding round the front and both sides of something w wide and d deep: [(outward, y, brightness)]."""
        ring = lambda o, y: [(x - w / 2 - o, y, z), (x - w / 2 - o, y, z + d + o), (x + w / 2 + o, y, z + d + o), (x + w / 2 + o, y, z)]
        for (o0, y0, *_), (o1, y1, *t) in zip(profile, profile[1:]):
            a, b = ring(o0, y0), ring(o1, y1)
            for i in range(3): self.face([a[i], a[i + 1], b[i + 1], b[i]], tone * (t[0] if t else 1))
        if top: self.face([b[1], b[2], b[3], b[0]], tone * top)

    def grid(self, rows, tone, ao=True, flip=False, back=False):
        """A soft skin through rows of points (left to right, rows going up). `tone` may be a function of (row, column)."""
        n = len(rows[0])
        shade = tone if callable(tone) else lambda i, j: tone
        for turned in (flip, not flip) if back else (flip,):
            first = self.add([q for r in rows for q in r], [shade(i, j) for i, r in enumerate(rows) for j in range(n)], ao)
            for i in range(len(rows) - 1):
                for j in range(n - 1):
                    a = first + i * n + j
                    self.tie((a, a + 1, a + n + 1, a + n) if not turned else (a, a + n, a + n + 1, a + 1))

    def stud(self, x, y, z, r, tone, up=.8, ry=None):
        """A little four-sided pearl."""
        ry = ry or r
        a = self.add([(x, y - ry, z), (x + r, y, z), (x, y + ry, z), (x - r, y, z), (x, y, z + r * up)], [tone * s for s in (.7, .9, 1.2, .9, 1.5)], False)
        for k in range(4): self.tie((a + k, a + (k + 1) % 4, a + 4))

    def globe(self, x, y, z, r, tone, sides=8, rows=4, squash=1.0):
        with self.stand(x, y, z):
            self.turn([(r * math.sin(PI * k / rows) if 0 < k < rows else 0, -r * squash * math.cos(PI * k / rows)) for k in range(rows + 1)], tone, sides)

    def leaf(self, x, y, z, w, h, curl, tone, turn=0):
        """An acanthus leaf: lobed edges folded along a rib, the tip curling out toward the viewer and over."""
        with self.moved((x, y, z), (0, turn, 0)):
            rib, side = [], []
            for t, k in ((0, .52), (.20, .92), (.32, .60), (.52, 1.0), (.66, .62), (.84, .58), (1, .03)):
                up, out = h * math.sin(t * PI * .62) / .93, curl * t ** 2.1
                rib.append((0, up, out + .20 * w * (1 - .75 * t))); side.append((w / 2 * k, up + (.07 * h if k > .8 else -.02 * h), out))
            for s in (-1, 1):
                rows = [[(s * a, b, c), r][::-s] for (a, b, c), r in zip(side, rib)]
                self.grid(rows, lambda i, j, e=(0 if s < 0 else 1): tone * (.50 if j == e else 1.55) * (.80 + .08 * i))
    def done(self, reach=.45, floor=.24, lamps=(), dirt=1.0):
        obj = weld(self.build(reach, floor, [(Vector((s[0], -s[2], s[1])), *rest) for s, *rest in lamps]), dirt, self.period)
        return seamless(obj, self.period / 2) if self.period else obj


class Board:
    def __init__(self, kit, board, along): self.kit, self.new = kit, (board, along)
    def __enter__(self): self.old = self.kit.tree, self.kit.along; self.kit.tree, self.kit.along = self.new
    def __exit__(self, *_): self.kit.tree, self.kit.along = self.old


def woody(t): return t[2] > 1e-5 and 1.75 < t[0] / t[1] < 3.7 and 1.2 < t[1] / t[2] < 4.3


def grain(tone, q, axis, board=0.0, period=0.0, force=1.0):
    """What wood looks like at q: streaks along `axis`, broad and fine, every board cut from another place in the tree.
    Dark streaks are redder, light ones go toward honey. With a `period` the pattern comes round again along x."""
    f = [1.2 if k == axis else 19.0 for k in range(3)]
    if period:
        t, r = q[0] / period * math.tau, period / math.tau * f[0]
        at = Vector((r * math.cos(t), r * math.sin(t) + q[2] * f[2], q[1] * f[1] + board * 7.37))
    else: at = Vector((q[0] * f[0], q[2] * f[2], q[1] * f[1] + board * 7.37))
    v = .85 * noise.noise(at) + .95 * noise.noise(at * .27 + Vector((5.2, 1.3, board * 3.1)))
    s = math.exp(1.05 * force * max(-.85, min(.75, v)))
    return np.array([tone[0] * .90 * s, tone[1] * 1.05 * s ** 1.07, tone[2] * 1.18 * s ** .92])


def seamless(obj, half):
    """The two ends of a piece that is laid end to end get the same colours, corner by corner."""
    mesh = obj.data; layer = mesh.color_attributes['Col'].data
    ends = [[v for v in mesh.vertices if abs(v.co.x - s * half) < 1e-4] for s in (-1, 1)]
    left, worst, alone = list(ends[0]), 0.0, 0
    for v in ends[1]:
        near = [w for w in left if abs(w.co.y - v.co.y) + abs(w.co.z - v.co.z) < 1e-3]
        if not near: alone += 1; continue
        w = min(near, key=lambda w: (w.normal - v.normal).length + sum(abs(a - b) for a, b in zip(layer[w.index].color, layer[v.index].color)))
        a, b = np.array(layer[w.index].color), np.array(layer[v.index].color)
        worst = max(worst, float(np.abs(a - b).max())); layer[w.index].color = layer[v.index].color = (a + b) / 2
    print(f'CHECK {obj.name}: {len(ends[0])} and {len(ends[1])} corners at its ends, {alone} without a partner, colours differed by up to {worst:.3f} before they were made equal')
    return obj


def weld(obj, dirt, period=0.0):
    """Grime and wear, then shares the corners of faces that meet at less than 30 degrees: round mouldings, small file."""
    old, n = obj.data, len(obj.data.vertices)
    co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
    mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    shiny = [m.name.startswith('glow') for m in old.materials]
    spots, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        if dirt and not shiny[mat[v]]:
            q = Vector(co[v])
            if period: t = q.x / period * math.tau; q = Vector((period / math.tau * math.cos(t), period / math.tau * math.sin(t) + q.y, q.z))
            stain = min(1, max(0, .5 + .9 * noise.fractal(q * 1.7 + Vector((3.1, 8.2, 1.7)), 1.0, 2.0, 4))) * dirt
            low = 1 - .38 * dirt * max(0, 1 - co[v, 2] / .4)
            c = col[v, :3] * (1.12 - .42 * stain) * low
            col[v, :3] = c * (1 - .18 * stain) + c.mean() * .16 * stain
        near = spots.setdefault((*np.round(co[v] * 2500).astype(int).tolist(), int(mat[v])), [])
        for w in near:
            if no[v] @ no[w] > .85 and np.abs(col[v, :3] - col[w, :3]).max() < .012 + .32 * col[w, :3].max(): back[v] = back[w]; break
        else:
            near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]
        loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(old.name + '_w')
    mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return obj


def oval(w, h, n=10, x=0, y=0): return [(x + w / 2 * math.cos(a), y + h / 2 * math.sin(a)) for a in (k / n * math.tau for k in range(n))]


def notched(w, h, x=0, y=0, r=.07):
    """A rectangle with its corners bitten out in quarter rounds."""
    a, b, q = w / 2, h / 2, .72 * r
    pts = [(-a, r - b), (q - a, q - b), (r - a, -b), (a - r, -b), (a - q, q - b), (a, r - b), (a, b - r), (a - q, b - q), (a - r, b), (r - a, b), (q - a, b - q), (-a, b - r)]
    return [(x + u, y + v) for u, v in pts]


def spiral(x, y, r, way=1, flip=1, turns=1.25, n=9, z=0, tail=()):
    """Path of a carved C-scroll from its eye outward; the tail points continue it, relative to its end."""
    pts = []
    for k in range(n):
        t = k / (n - 1); a = -PI / 2 - (1 - t) * turns * math.tau; q = r * (.24 + .76 * t)
        pts.append((x + way * math.cos(a) * q, y + flip * math.sin(a) * q, z + .010 * (1 - t)))
    ex, ey, _ = pts[-1]
    return pts + [(ex + way * u, ey + flip * v, z) for u, v in tail]


def fat(thick, tip=.25): return lambda t: thick * (.55 + .6 * math.sin(PI * min(1, t * 1.1))) * (1 if t < .75 else max(tip, 1 - (t - .75) * 3))


def shell(p, x, y, z, r, tone, ribs=7, spread=80, deep=1.0):
    """The hotel's scallop: ridged ribs fanning up from a pearl."""
    rim = []
    for k in range(2 * ribs + 1):
        a = math.radians(spread * (k / ribs - 1)); reach = r * (1 - .18 * abs(k / ribs - 1)) * (1 if k % 2 else .86)
        rim.append((x + math.sin(a) * reach, y + math.cos(a) * reach, z + (.10 if k % 2 else .02) * r * deep))
    for a, b in zip(rim, rim[1:]):
        p.face([(x, y, z + .06 * r), b, a], [tone * .7, tone * (1.5 if b is not rim[0] else 1), tone * 1.1])
    p.stud(x, y + .02 * r, z + .06 * r, r * .2, tone * 1.3)


def keyhole(p, x, y, z, s, tone=GOLD, hole=BLACK):
    """The hotel's crest: a shield with a keyhole."""
    shield = [(x + a * s, y + b * s) for a, b in ((0, -.17), (.10, -.08), (.12, .06), (.07, .15), (-.07, .15), (-.12, .06), (-.10, -.08))]
    p.sweep(shield, [(0, z), (-.004 * s, z + .05 * s, 1.2), (-.03 * s, z + .055 * s, 1.5)], tone, cap=.85)
    w = z + .057 * s
    p.face([(x - .032 * s, y - .08 * s, w), (x + .032 * s, y - .08 * s, w), (x + .012 * s, y + .01 * s, w), (x + .036 * s, y + .045 * s, w), (x, y + .085 * s, w), (x - .036 * s, y + .045 * s, w), (x - .012 * s, y + .01 * s, w)], hole, False)


def sheet(p, x0, x1, y0, y1, z, nx, ny, tone, ao=False):
    """A flat field with shared corners, coloured by `tone(u, v)` with u, v in 0..1."""
    p.grid([[(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z) for i in range(nx + 1)] for j in range(ny + 1)], lambda j, i: tone(i / nx, j / ny), ao)


def lumber(p, xs, ys, z, tone, board=0, rub=None):
    """A flat board with corners at all xs and ys; an entry may carry its brightness, as those of `rings` do.
    `rub(x, y)` brightens it where hands and feet have been."""
    xs, ys = ([q if isinstance(q, tuple) else (q, 1.0) for q in line] for line in (xs, ys))
    with p.of(board):
        p.grid([[(x, y, z) for x, _ in xs] for y, _ in ys], lambda j, i: tone * xs[i][1] * ys[j][1] * (rub(xs[i][0], ys[j][0]) if rub else 1))


def rings(a, b, n, seed=0, line=.0045):
    """Corners across a board from a to b with n growth rings: each darkens slowly and ends in a hard line."""
    out, r = [(a, 1.12)], random.Random(seed * 31 + 7)
    for k in range(n):
        x = a + (b - a) * (k + .5 + r.uniform(-.28, .28)) / n
        out += [(x, r.uniform(.42, .62)), (x + line, r.uniform(1.15, 1.4))]
    return out + [(b, r.uniform(.72, .9))]


def cuts(a, b, n): return [a + (b - a) * k / n for k in range(n + 1)]


def inset(path, out):
    """Where `sweep` puts the corners of a closed path that moves outward by `out`."""
    pts, ring = [Vector(q) for q in path], []
    for i, q in enumerate(pts):
        a, b = (q - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - q).normalized()
        m = Vector((a.y + b.y, -a.x - b.x)) / max(.3, 1 + a.dot(b)); ring.append((q.x + m.x * out, q.y + m.y * out))
    return ring


def veneer(p, low, high, z, tone, marks, board=0, rows=1):
    """The flat top of a panel between two lines of points (left to right), with a brightness for every line from below to above."""
    n, pts = len(low), []
    for j in range(rows + 1):
        t = j / rows; pts.append([(a + (c - a) * t, b + (d - b) * t, z) for (a, b), (c, d) in zip(low, high)])
    with p.of(board, 1): p.grid(pts, lambda j, i: tone * marks[i] * (1.08 if j == rows else .90))


def quad(p, x0, x1, y0, y1, z, tone, ao=True): p.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tone, ao)
def blend(a, b, t): return a + (b - a) * min(1, max(0, t))
def fuzz(x, y, s=0.0): return noise.noise(Vector((x, y, s)))


def spindle(p, x, y, z, points, tone, sides=6, rot=(0, 0, 0)):
    with p.stand(x, y, z, rot): p.turn(points, tone, sides)


# ---------------------------------------------------------------- walls and ceiling
def fielded(p, w, h, x, y, z0, z1, tone, board, n=3):
    '''The raised field of a panel: bitten corners, a slope all round, figured wood on top.'''
    a, b, r = w / 2, h / 2, .07
    corner = notched(w, h, x, y, r)
    foot = rings(x - a + r + .01, x + a - r - .01, n, board)[1:-1]
    lean = random.Random(board).uniform(-.05, .05)
    head = [(u + lean * (.6 + .8 * ((k // 2) * .37 % 1)), m) for k, (u, m) in enumerate(foot)]
    line = corner[:3] + [(u, y - b) for u, _ in foot] + corner[3:9] + [(u, y + b) for u, _ in head[::-1]] + corner[9:]
    with p.of(board): p.sweep(line, [(0, z0), (-.030, z1, 1.35)], tone)
    ring = inset(line, -.030); m = len(foot) + 6
    veneer(p, ring[:m], ring[m:][::-1], z1, tone * 1.15, [.72, .8, .95] + [q for _, q in foot] + [.95, .85, .72], board)


def wainscot(name='wainscot', worn=False):
    p = Kit(name, 3)
    p.period = 3.0
    skirt = [(.066, 0), (.066, .135), (.060, .152, 1.4), (.050, .160, 1.5), (.050, .172, .7), (.040, .190, 1.3), (.030, .198, .8)]
    with p.of(1): p.run(skirt, -1.5, 1.5, DARK * 1.2, cuts={0: 5, 2: 3})
    F, w, h, y, spots = .030, .78, .80, .70, (-.93, 0, .93)
    lumber(p, cuts(-1.5, 1.5, 2), rings(.198, y - h / 2, 1, 1), F, WOOD * .86, 2); lumber(p, cuts(-1.5, 1.5, 2), rings(y + h / 2, 1.19, 1, 2), F, WOOD * .92, 3)
    edges = [-1.5] + [x + s * w / 2 for x in spots for s in (-1, 1)] + [1.5]
    for k, (a, b) in enumerate(zip(edges[::2], edges[1::2])): lumber(p, rings(a, b, 1, k % 3) if k % 3 else (a, b), (y - h / 2, y + h / 2), F, WOOD * .9, 4 + k % 3)  # the two halves at the ends are one stile
    for k, x in enumerate(spots):
        cracked, bare = worn and x > .5, worn and x < -.5
        with p.of(8 + k): p.sweep(rect(w, h, x, y), [(.004, F), (-.006, F + .015, 1.7), (-.022, F + .012, 1.3), (-.034, .010, .5)], WOOD * .95)
        quad(p, x - w / 2 + .034, x + w / 2 - .034, y - h / 2 + .034, y + h / 2 - .034, .010, DARK * .8 if not cracked else HOLLOW * .35)
        if cracked:  # split from top to bottom; one half has sprung out, a corner is gone
            split = [(.06, .315), (-.02, .20), (.05, .06), (-.05, -.06), (.03, -.20), (-.03, -.315)]
            left, right = [(-.305, b) for _, b in split], [(.285, b) for _, b in split[:4]] + [(.285, -.20)]
            out = lambda u: .030 + .05 * max(0, u + .1)
            for a, b, low, board, high in ((-.305, -.075, -.315, 20, lambda u: .024), (.095, .285, -.20, 21, out)):  # the whole boards, with the same rings as their neighbours
                grown = rings(a, b, 2, board)
                with p.of(board, 1): p.grid([[(x + u, y + v, high(u)) for u, _ in grown] for v in (low, .315)], lambda j, i: WOOD * 1.12 * grown[i][1] * (1.05 if j else .9))
            for k2 in range(5):  # and strips from there to the crack
                (a, b), (c, d) = split[k2], split[k2 + 1]
                with p.of(20, 1): p.face([(x - .075, y + b, .024), (x - .075, y + d, .024), (x + c, y + d, .024), (x + a, y + b, .024)], [WOOD * .92, WOOD * .84, WOOD * 1.3, WOOD * 1.3])
                with p.of(21, 1):
                    if k2 < 4: p.face([(x + a + .022, y + b, out(a)), (x + c + .022, y + d, out(c)), (x + .095, y + d, out(.095)), (x + .095, y + b, out(.095))], [WOOD * 1.4, WOOD * 1.4, WOOD * 1.12, WOOD * 1.18])
                p.face([(x + a, y + b, .024), (x + c, y + d, .024), (x + c + .012, y + d, .012), (x + a + .012, y + b, .012)][::-1], RAW, False)
        else:
            fielded(p, w - .12, h - .12, x, y, .010, .034, WOOD, 12 + k)
            if bare:  # the carved oval has come off: clean wood where it sat, two nail holes, a run of old glue
                p.face([(u, v, .0352) for u, v in oval(.17, .26, 8, x, y)], [EDGE * (1.05 if k3 in (1, 2, 3) else .85) for k3 in range(8)], False)
                for v in (-.07, .06): p.face([(x + a, y + v + b, .0358) for a, b in ((-.007, 0), (0, -.007), (.007, 0), (0, .007))], BLACK, False)
            else:
                p.sweep(oval(.17, .26, 8, x, y), [(0, .034), (-.016, .044, 1.7)], DARK, cap=.8)
                if x == 0 and not worn:  # the hotel looks through a keyhole at the height of your knee
                    p.face([(x + a * 1.15, y + b * 1.15, .0452) for a, b in ((-.020, -.062), (.020, -.062), (.009, -.004), (.024, .022), (.014, .048), (-.014, .048), (-.024, .022), (-.009, -.004))], BLACK * .5, False)
    dado = [(.030, 1.19), (.044, 1.196, .7), (.048, 1.208, 1.4), (.044, 1.220, 1.1), (.044, 1.252, .8), (.062, 1.258, .7), (.080, 1.270, 1.2), (.090, 1.286, 1.4), (.090, 1.302, 1.5), (.080, 1.313, 1.7), (0, 1.32, 1.4)]
    gap = (-1.02, -.44)
    with p.of(3.4):
        if worn:
            p.run(dado, -1.5, gap[0], WOOD * 1.05, 'R', {8: 2}); p.run(dado, gap[1], 1.5, WOOD * 1.05, 'L', {8: 3, 9: 2})
            p.face([(gap[0], 1.19, .02), (gap[1], 1.19, .02), (gap[1], 1.32, .02), (gap[1] - .2, 1.302, .02), (gap[0] + .22, 1.325 - .005, .02), (gap[0], 1.31, .02)], RAW * .8)
        else: p.run(dado, -1.5, 1.5, WOOD * 1.05, cuts={7: 3, 8: 4, 9: 3})
    if worn:
        for x in (-.9, -.6): p.stud(x, 1.25, .02, .012, IRON * 2, 2)
        for k in range(4):  # four claws, dragged down across the middle panel and the rail beside it
            x0, tilt = -.21 + k * .085, .10 + .02 * k
            line = [(x0 + tilt * t, 1.10 - .62 * t - .03 * k, .0365 if t > .12 else .047) for t in (.10, .5, 1.0)]
            for off, tone in ((.009, BLACK), (0, RAW * 1.3)):
                p.face([(line[0][0] + off, line[0][1], line[1][2]), (line[1][0] - .009 + off, line[1][1], .0365), (line[2][0] + off, line[2][1], .0365), (line[1][0] + .009 + off, line[1][1], .0365 + off * .02)], tone, False)
    p.mat = 'brass'
    for k in range(20):
        x = -1.425 + k * .15
        if not (worn and (gap[0] - .02 < x < gap[1] + .02 or .3 < x < .72)): p.stud(x, 1.236, .043, .020, GOLD * (.75 + .35 * ((k * .618) % 1)), .9, .015)
    return p.done(.35)


def pilaster():
    p = Kit('pilaster', 4)
    w, d = .34, .15
    p.wrap([(.04, 0), (.04, .20), (.032, .215, 1.4), (.02, .225, 1.4), (.026, .245, 1.4), (.014, .262), (0, .27, 1.2)], w, d, DARK * 1.2)
    with p.of(1): p.wrap([(0, .27), (0, .72), (0, 1.18)], w, d, WOOD * .84)
    form = [(0, d), (-.002, d + .016, 1.4), (-.018, d + .016, 1.6), (-.03, d + .003, .5), (-.045, d + .003, .5), (-.065, d + .015, 1.4)]
    with p.of(2): p.sweep(rect(.24, .74, 0, .725), form, WOOD * .95)
    grown = rings(-.055, .055, 2, 5, .003); veneer(p, [(x, .725 - .305) for x, _ in grown], [(x, .725 + .305) for x, _ in grown], d + .015, WOOD * 1.25, [m for _, m in grown], 3)
    p.sweep([(0, .50), (.045, .725), (0, .95), (-.045, .725)], [(0, d + .015), (-.012, d + .032, 1.5)], DARK * 1.2, cap=1.1)
    p.wrap([(0, 1.18), (.010, 1.19, .8), (.016, 1.21, 1.4), (.022, 1.25), (.040, 1.28, 1.4), (.040, 1.305, 1.4), (.030, 1.32, 1.6), (-.04, 1.325, 1.2)], w, d, WOOD * 1.1)
    p.wrap([(.02, 1.32), (.02, 1.36), (.028, 1.375, 1.5), (.02, 1.39, 1.3), (.006, 1.40, .7), (.013, 1.415, 1.5), (0, 1.43, 1.2)], .30, .13, EDGE)
    lo, hi = 1.43, 3.77  # fluted shaft
    cut = [(-.15, 0, 1), (-.15, .13, 1.1)]
    for k in range(5):
        x = -.129 + k * .052
        cut += [(x, .13, 1.3), (x + .012, .112, .55), (x + .036, .112, .55), (x + .048, .13, 1.3)]
    cut += [(.15, .13, 1.1), (.15, 0, 1)]
    with p.of(5):
        levels = (lo, 2.05, 2.9, hi)
        for k, (a, b) in enumerate(zip(cut, cut[1:])):
            n = 2 if k % 4 in (0, 2) else 1  # lengths only where the light falls: the fillets and the floors of the flutes
            ys = levels if n == 2 else (lo, hi)
            p.along = 1; p.grid([[(a[0], y, a[1]), (b[0], y, b[1])] for y in ys], lambda j, i: WOOD * (1.22 if ys[j] < 1.6 else 1.0) * (a, b)[i][2])
    p.wrap([(0, 3.76), (.012, 3.77, 1.4), (.018, 3.785, 1.6), (.010, 3.80, 1.2), (0, 3.805, .7)], .30, .13, EDGE)
    p.wrap([(0, 3.805), (0, 3.98), (.012, 4.10), (.045, 4.19, 1.2)], .29, .125, DARK)
    with p.moved((0, 3.835, .142), (15, 0, 0)): shell(p, 0, 0, 0, .235, EDGE * 1.1, 9, 74, 1.9)
    for k in range(7): p.stud(-.132 + k * .044, 3.822, .134, .019, EDGE * 1.1, .8)
    for s in (-1, 1):
        with p.moved((s * .148, 3.835, .068), (0, 90 * s, 0)), p.moved((0, 0, 0), (12, 0, 0)): shell(p, 0, 0, 0, .20, EDGE, 5, 38, 1.9)
        p.pipe(spiral(s * .142, 4.115, .070, s, -1, 1.35, 11, .178), fat(.022, .5), EDGE * 1.2, 4)
        with p.moved((s * .142, 4.115, .182)): p.stud(0, 0, 0, .020, EDGE * 1.5, 1)
    p.wrap([(-.02, 4.185), (.012, 4.195, .7), (.022, 4.215, 1.4), (.022, 4.245, 1.3), (0, 4.262, 1.5), (-.05, 4.265)], .36, .16, WOOD * 1.1)
    p.wrap([(0, 4.262), (0, 4.8)], .32, .14, WOOD)
    # The console under the ceiling beam: an S seen from the side.
    side = [(.14, 4.10), (.185, 4.095), (.225, 4.12), (.245, 4.17), (.25, 4.25), (.275, 4.32), (.33, 4.36), (.40, 4.365), (.455, 4.385), (.48, 4.42), (.48, 4.47), (.14, 4.47)]
    half = .075
    p.face([(-half, y, z) for z, y in side[::-1]][::-1], WOOD); p.face([(half, y, z) for z, y in side[::-1]], WOOD)
    for (z0, y0), (z1, y1) in zip(side[:-1], side[1:-1]): p.face([(-half, y0, z0), (half, y0, z0), (half, y1, z1), (-half, y1, z1)], WOOD * 1.25)
    band = [(z + .014 * nz, y + .014 * ny) for (z, y), (nz, ny) in zip(side[2:10], ((.9, -.4), (1, 0), (1, .1), (.8, -.6), (.3, -1), (.1, -1), (.6, -.8), (1, 0)))]
    for ((z0, y0), (z1, y1)), ((c0, b0), (c1, b1)) in zip(zip(side[2:9], side[3:10]), zip(band, band[1:])):  # a carved ribbon down its front
        p.face([(-.026, b0, c0), (.026, b0, c0), (.026, b1, c1), (-.026, b1, c1)], EDGE * 1.4)
        for q in (-1, 1): p.face([(q * .038, y0, z0), (q * .026, b0, c0), (q * .026, b1, c1), (q * .038, y1, z1)][::-q], EDGE * .8)
    p.wrap([(0, 4.465, .7), (.018, 4.475, 1.5), (.018, 4.505, 1.3)], .18, .34, WOOD * 1.1, 0, .142)
    p.face([(-.09, 4.465, .15), (.09, 4.465, .15), (.09, 4.465, .482), (-.09, 4.465, .482)], WOOD * .8)
    spindle(p, 0, 4.375, .415, [(0, -.085), (.022, -.06, 1.5), (.026, -.04, 1.3), (.012, -.018, .8), (.028, 0, 1.3)], EDGE, 6)
    return p.done(.4)


def cornice():
    p = Kit('cornice', 5)
    x = 1.625
    p.period = 3.25
    p.run([(0, 4.40), (.022, 4.40, .7), (.032, 4.412, 1.5), (.026, 4.428, 1.3), (.020, 4.436, .7), (.020, 4.500, .9), (.036, 4.512, 1.4), (.048, 4.530, 1.2), (.052, 4.535, .6), (.052, 4.618, .5), (.115, 4.620, .5),
           (.125, 4.632, 1.5), (.165, 4.660, 1.1), (.235, 4.672, .8), (.235, 4.705, 1.3), (.262, 4.715, 1.4), (.300, 4.742, 1.1), (.335, 4.765, 1.3), (.350, 4.775, 1.5), (.350, 4.80, 1.3)], -x, x, WOOD, cuts={4: 6, 11: 5, 12: 5, 14: 5, 17: 5})
    n = 22
    for k in range(n):
        cx = -x + (k + .5) * 2 * x / n
        p.block(.086, .070, .056, cx, 4.578, .080, EDGE * (.95 + .1 * (k % 2)), 'BT')
        if k % 2 == 0: p.stud(cx + x / n, 4.468, .020, .050, GOLD * .75, .3, .020)
    return p.done(.35)


def beam():
    p = Kit('beam', 6)
    x = 5.25
    half = [(.125, 4.51, .85), (.150, 4.525, 1.4), (.165, 4.545, 1.4), (.165, 4.575, 1.2), (.150, 4.585, .7), (.150, 4.730, 1.0), (.165, 4.735, .7), (.185, 4.750, 1.4), (.200, 4.765, 1.4), (.200, 4.80, 1.2)]
    # Down the far side, under, and up the near side; a face takes the brightness of the lip it leads to.
    back = [(-z, y, half[min(k + 1, len(half) - 1)][2]) for k, (z, y, t) in enumerate(half)][::-1]
    p.run(back + half, -x, x, WOOD * .95, cuts={4: 7, 9: 6, 14: 7})
    with p.moved((0, 4.51, 0), (90, 0, 0)):
        for k, s in enumerate((-3.95, -1.5, 1.5, 3.95)):
            with p.of(3 + k): p.sweep(rect(2.15, .17, s, 0), [(0, 0), (-.012, .015, 1.6), (-.03, .001, .5)], WOOD)
            lumber(p, cuts(s - 1.045, s + 1.045, 3), (-.055, .055), .001, WOOD * .8, 3 + k)
        rings = [(.165, 0, .7), (.150, .026, 1.4), (.065, .018, .7), (0, .050, 1.7)]
        first = [p.add([(r * (1 + (.13 if i < 2 else 0) * (-1) ** k) * math.cos(a), r * (1 + (.13 if i < 2 else 0) * (-1) ** k) * math.sin(a), up) for k, a in ((k, k / 10 * math.tau) for k in range(10))] if r else [(0, 0, up)],
                       [EDGE * t * (1.1 - .25 * (k % 2)) for k in range(10 if r else 1)]) for i, (r, up, t) in enumerate(rings)]
        for a, b, ring in zip(first, first[1:], rings[1:]):
            for k in range(10): p.tie((a + k, a + (k + 1) % 10, b + (k + 1) % 10, b + k) if ring[0] else (a + k, a + (k + 1) % 10, b))
    keyhole(p, 0, 4.655, .150, .74, GOLD * .85)
    for s in (-1, 1): p.pipe(spiral(s * .17, 4.655, .036, s, 1, 1.0, 5, .158, [(.36, .040)]), fat(.017), EDGE * 1.2, 3)
    return p.done(.4)


def coffer():
    p = Kit('coffer', 8)
    nx, ny, X, Z, rib = 6, 2, 10.5, 3.2, .085
    cw, ch, ow, oh = X / nx, Z / ny, 1.47, 1.32
    with p.moved((0, 4.80, 0), (90, 0, 0)):  # third axis points down
        for j in range(ny + 1):
            lo, hi = max(-Z / 2, -Z / 2 + j * ch - (ch - oh) / 2), min(Z / 2, -Z / 2 + j * ch + (ch - oh) / 2)
            lumber(p, cuts(-X / 2, X / 2, 3 if j == 1 else 1), (lo, hi), rib, WOOD * .85, j)
        for j in range(ny):
            for i in range(nx + 1):
                lo, hi = max(-X / 2, -X / 2 + i * cw - (cw - ow) / 2), min(X / 2, -X / 2 + i * cw + (cw - ow) / 2)
                lumber(p, (lo, hi), (-Z / 2 + j * ch + (ch - oh) / 2, -Z / 2 + (j + 1) * ch - (ch - oh) / 2), rib, WOOD * .85, 4 + i + 9 * j)
            for i in range(nx):
                x, y = -X / 2 + (i + .5) * cw, -Z / 2 + (j + .5) * ch
                with p.of(30 + i + 7 * j): p.sweep(rect(ow, oh, x, y), [(.018, rib), (-.012, rib + .014, 1.7), (-.045, .050, .8), (-.085, .010, 1.0)], WOOD)
                a, b = ow / 2 - .085, oh / 2 - .085
                square = [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]
                damp = [rng.uniform(.55, 1.15) for _ in range(4)]
                tones = [PLASTER * s * (np.array([1.05, .92, .72]) if s < .8 else 1) for s in damp]
                cx, cy = x + rng.uniform(-.2, .2), y + rng.uniform(-.15, .15)
                if (i, j) == (4, 1):  # water came through: a brown tide mark round a wet middle, and the plaster hangs in a belly
                    base = p.add([(*q, .010) for q in square], tones); n = 12
                    far = [1 + .20 * math.sin(k * 1.05 + 1) + .15 * math.sin(k * 2.6) + .08 * math.sin(k * 4.4 + 2) for k in range(n)]
                    ring = lambda r, z, tone: p.add([(cx + r * far[k] * math.cos(k / n * math.tau), cy + r * .85 * far[k] * math.sin(k / n * math.tau), z) for k in range(n)], [tone * (.8 + .5 * far[(k + 3) % n] - .2) for k in range(n)], False)
                    out, mark, mid = ring(.45, .012, PLASTER * .94), ring(.36, .016, rgb('#6e5840')), ring(.25, .023, rgb('#80704f'))
                    core = p.add([(cx + .04, cy - .03, .029)], [rgb('#78674a')], False)
                    for k in range(n):
                        q = (k + 1) % n
                        for u, v in ((out, mark), (mark, mid)): p.tie((u + k, u + q, v + q, v + k))
                        p.tie((mid + k, mid + q, core))
                    for k, first in enumerate((8, 11, 2, 5)):  # from each side of the coffer to the ring
                        p.tie((base + k, base + (k + 1) % 4, out + (first + 1) % n, out + first)); p.tie((base + k, out + first, out + (first - 1) % n)); p.tie((base + k, out + (first - 1) % n, out + (first - 2) % n))
                else:
                    mid = p.add([(cx, cy, .010)], [PLASTER * rng.uniform(.8, 1.25)], False); rim = p.add([(*q, .010) for q in square], tones)
                    for k in range(4): p.tie((rim + k, rim + (k + 1) % 4, mid))
        for i in range(1, nx): p.stud(-X / 2 + i * cw, 0, rib, .085, EDGE, .3)
    return p.done(.4, .3)


# ---------------------------------------------------------------- guest rooms
def casing(p, kit_board=40):
    """1.35 x 2.75; the opening is 1.03 x 2.40. Stands in front of the panelling, which may run on behind it."""
    path = [(.515, .22), (.515, 2.40), (-.515, 2.40), (-.515, .22)]
    p.sweep(path, [(.150, 0), (.150, .138), (.140, .150, 1.5), (.112, .146, 1.2), (.100, .124, .7), (.056, .124, 1.0), (.048, .138, 1.5), (.012, .138, 1.2), (0, .128, 1.4), (0, .092, .5)], WOOD, False)
    for s in (-1, 1):
        p.block(.17, .20, .155, s * .590, .10, .0775, DARK * 1.2, 'BT'); p.sweep(rect(.10, .12, s * .59, .105), [(0, .155), (-.02, .160, 1.6)], DARK * 1.2, cap=1.2)
        x0, x1 = sorted((s * .505, s * .675)); p.face([(x0, .20, .155), (x1, .20, .155), (x1, .225, .135), (x0, .225, .135)], DARK * 1.7)
        p.sweep([(s * .59 + a, 2.475 + b) for a, b in ((0, -.06), (.055, 0), (0, .06), (-.055, 0))], [(0, .13), (-.02, .16, 1.5)], EDGE, cap=1.2)
    p.wrap([(0, 2.55), (0, 2.625), (.008, 2.632, .7), (.012, 2.655, 1.4), (.030, 2.680, 1.2), (.034, 2.705, 1.5), (.022, 2.718, 1.4), (-.06, 2.725)], 1.28, .125, WOOD * 1.1, top=1.1)


def leaf_front(p, tone, plate=True, light=None, hy=.955):
    '''The door itself, 1.03 wide: x from 0 at the hinges, its front at z = .032. With `light` (a material) somebody is in there:
    it shines through the keyhole and under the door.'''
    F, S, low = .032, .006, .040  # in halls with a carpet the boards along the wall lie .02 high
    left, right, top = (.14, .43), (.60, .89), 2.27
    def rub(x, y):  # polished round the knob, where every hand has been, and grey with dirt a little further out; pale scuffs low down
        r = math.hypot(x - .955, (y - 1.10) * .8)
        return 1 + .75 * math.exp(-(r / .10) ** 2) - .28 * math.exp(-((r - .26) / .12) ** 2) - .30 * max(0, 1 - y / .35)
    ys = (low, .30, .84, 1.06, 1.24, 1.75, 2.40)
    lumber(p, rings(0, .14, 1, 3), (low, 1.2, 2.40), F, tone * .95, 1, rub); lumber(p, rings(.43, .60, 1, 8), (low, 1.2, 2.40), F, tone * .95, 2, rub); lumber(p, (.89, .955, 1.03), ys[:1] + ys[2:], F, tone * .92, 3, rub)
    for n, (a, b) in enumerate((left, right)):
        lumber(p, (a, b), (low, .24), F, tone * .8, 5, rub)
        lumber(p, (a, b), rings(.84, 1.06, 1, 6 + n), F, tone * .95, 6 + n, rub); lumber(p, (a, b), (top, 2.40), F, tone * .95, 8 + n)
        w, x = b - a, (a + b) / 2
        frame = [(0, F), (-.010, F + .010, 1.7), (-.026, S, .6), (-.036, S, .4), (-.070, F - .008, 1.45)]
        with p.of(11 + n): p.sweep(rect(w, .60, x, .54), frame, tone)
        grown = rings(a + .07, b - .07, 2, 13 + n, .0035); veneer(p, [(u, .31) for u, _ in grown], [(u, .77) for u, _ in grown], F - .008, tone * 1.2, [m for _, m in grown], 13 + n)
        half = w / 2 - .0; bend = lambda t: top - .13 + .13 * math.sqrt(max(0, 1 - t * t))
        across = (1, .86, .42, -.42, -.86, -1)
        head = [(a, 1.06), (b, 1.06)] + [(x + half * t, bend(t)) for t in across]
        with p.of(15 + n): p.sweep(head, frame, tone)
        ring = inset(head, -.070)[2:][::-1]
        crown_ = lambda u: float(np.interp(u, [q[0] for q in ring], [q[1] for q in ring]))
        grown = rings(ring[0][0], ring[-1][0], 3, 17 + n, .0035)  # drawn inside the arch; its own corners get the tone that lies there
        tone_at = lambda u: float(np.interp(u, [g[0] for g in grown], [g[1] for g in grown]))
        grown = sorted(grown + [(q[0], tone_at(q[0])) for q in ring[1:-1] if min(abs(q[0] - g[0]) for g in grown) > .001])
        veneer(p, [(u, 1.13) for u, _ in grown], [(u, crown_(u)) for u, _ in grown], F - .008, tone * 1.2, [m for _, m in grown], 17 + n)
        for part in (head[2:5], head[5:]):  # what is left of the square above the arch
            corner = (b, top, F) if part is not None and part[0][0] > x + .01 else (a, top, F)
            p.face(([corner] + [(u, v, F) for u, v in part])[::-1], tone * .95)
        p.face([(head[5][0], head[5][1], F), (head[4][0], head[4][1], F), (b, top, F), (a, top, F)], tone * .95)
        p.sweep([(x, .40), (x + .045, .54), (x, .68), (x - .045, .54)], [(0, F - .008), (-.012, F + .006, 1.6)], DARK * 1.2, cap=1)
    p.face([(0, low, F), (0, low, -.01), (1.03, low, -.01), (1.03, low, F)], tone * .4)
    hole = [(.955 + a, hy + b) for a, b in ((-.0065, -.042), (.0065, -.042), (.0045, -.012), (.0115, .000), (.0070, .0115), (-.0070, .0115), (-.0115, .000), (-.0045, -.012))]
    if light: p.mat = light
    p.face([(a, b, F + .0095) for a, b in hole], BLACK * .3, False)
    if light: quad(p, .012, 1.018, .001, low, .026, CREAM, False); p.mat = 'walnut'
    else: quad(p, 0, 1.03, 0, low, .010, BLACK * .3, False)
    p.mat = 'brass'
    # kick plate: dull, scraped bright at the level of a shoe, one corner bent up
    old = lambda x, y: GOLD * (.42 + .75 * math.exp(-((x - .60) / .22) ** 2 - ((y - .13) / .05) ** 2) + .22 * fuzz(x * 9, y * 14, 2))
    xs, ys = cuts(.05, .98, 5), (.056, .135, .205)
    p.grid([[(x, y, F + .006 + (.030 if (i, j) == (5, 2) else 0)) for i, x in enumerate(xs)] for j, y in enumerate(ys)], lambda j, i: old(xs[i], ys[j]))
    p.face([(.05, .205, F + .006), (.98, .205, F + .036), (.98, .205, F), (.05, .205, F)], GOLD * 1.3); p.stud(.955, .078, F + .006, .009, GOLD * 1.4, .6)
    if plate: p.sweep(notched(.21, .125, .515, 1.75, .02), [(0, F), (-.003, F + .007, 1.3), (-.010, F + .008, 1.5)], GOLD, cap=.95)
    p.sweep(oval(.074, .25, 8, .955, 1.01 if hy < 1 else 1.095), [(0, F), (-.010, F + .009, 1.6)], GOLD * .8, cap=.62)
    with p.moved((.955, 1.06, F)): p.turn([(.016, .004), (.013, .030, .7), (.030, .040, 1.0), (.034, .054, 1.5), (.022, .068, 1.7), (0, .072, 1.7)], GOLD, 7)
    for y in (.30, 1.25, 2.12): p.pipe([(.004, y - .055, F + .004), (.004, y + .055, F + .004)], .015, GOLD * .7, 3)
    p.mat = 'walnut'


def guestdoor(kind):
    p = Kit('guestdoor_' + kind, {'a': 11, 'b': 12, 'open': 13}[kind])
    casing(p)
    if kind != 'open':
        shell(p, 0, 2.553, .126, .10, EDGE)
        with p.moved((-.515, 0, .094)): leaf_front(p, WOOD * (1.0 if kind == 'a' else .82), True, *(('glow-lamp', 1.155) if kind == 'b' else ()))
    if kind == 'b':
        F = .127
        # the card on the knob: a sleeping moon, no words
        with p.moved((.44, 1.06, F + .045), (0, 0, 7)):
            card = [(-.045, -.24), (.045, -.24), (.045, -.02), (.025, .03), (-.025, .03), (-.045, -.02)]
            p.face([(a, b, .012) for a, b in card], RED * 1.5, False)
            p.face([(a * .8, -.105 + (b + .105) * .86, .013) for a, b in card], CREAM * .95, False)
            p.face([(.024 * math.cos(a), -.10 + .034 * math.sin(a), .014) for a in (math.radians(k) for k in (60, 110, 160, 200, 250, 300))] + [(-.006, -.112, .014), (-.006, -.088, .014)], RED * .8, False)
            for y in (-.165, -.185, -.205): quad(p, -.022, .022, y - .003, y + .003, .014, RED * .6, False)
        # supper, untouched
        with p.stand(-.23, 0, .38):
            p.mat = 'brass'
            p.turn([(.150, 0, .4), (.160, .016, .5), (.216, .034, 1.5), (.180, .024, .9), (0, .024, .9)], SILVER, 10)
            p.turn([(.142, .026, .7), (.140, .044, 1.6), (.122, .102, .8), (.072, .153, 1.2), (.012, .164, .7), (.022, .184, 1.5), (0, .194, 1.6)], SILVER, 9)
            p.mat = 'walnut'
        for turn, x, z, lie in ((8, .20, .31, 0), (-24, .365, .345, 84)):  # a pair of shoes put out for cleaning. Both are left ones, and one has been knocked over.
            with p.moved((x, 0, z), (0, turn + 180, 0)), p.moved((-.032 if lie else 0, .036 if lie else 0, 0), (0, 0, lie)):
                rows = []  # from the heel to the toe: half width, height, how far the foot bends inward
                for zz, w, h0, bend in ((.138, .026, .072, 0), (.070, .034, .084, .002), (.020, .033, .062, .006), (-.075, .045, .046, .004), (-.132, .036, .037, -.006), (-.158, .010, .014, -.010)):
                    w *= 1.12; rows.append([(bend - w * 1.06, .0, zz), (bend - w * 1.04, .026, zz), (bend - w * .74, .012 + h0 * .76, zz), (bend, .012 + h0, zz), (bend + w * .74, .012 + h0 * .76, zz), (bend + w * 1.04, .026, zz), (bend + w * 1.06, .0, zz)])
                hide = rgb('#4a2c20')
                p.grid(rows, lambda i, j: hide * (.30 if j in (0, 6) else (3.2 if i > 3 else 1.7) if j == 3 else 1.0))
                p.face(rows[0][::-1], hide * .8); p.face([rows[-1][k] for k in (0, 2, 3, 4, 6)], hide * .7)
                if lie: p.face([r[0] for r in rows] + [r[6] for r in rows[::-1]], hide * .45)
                p.face([(-.022, .0965, .072), (.026, .0965, .072), (.023, .0915, .122), (-.019, .0915, .122)][::-1], BLACK * .4, False)
                for k in range(2): p.face([(-.012, .092 - k * .0075, .052 - k * .016), (.024, .092 - k * .0075, .052 - k * .016), (.024, .0905 - k * .0075, .047 - k * .016), (-.012, .0905 - k * .0075, .047 - k * .016)][::-1], LINEN * .5, False)
    if kind == 'open':
        quad(p, -.515, .515, 0, 2.40, .093, BLACK * .15, False)
        shell(p, 0, 2.553, .126, .10, EDGE)
        with p.moved((-.510, 0, .097), (0, -12, 0)):
            leaf_front(p, WOOD * .85)
            p.face([(1.03, 0, .032), (1.03, 0, -.01), (1.03, 2.4, -.01), (1.03, 2.4, .032)], DARK)
            p.face([(1.03, 0, -.01), (0, 0, -.01), (0, 2.4, -.01), (1.03, 2.4, -.01)], DARK * .5)
            p.face([(0, 2.4, .032), (1.03, 2.4, .032), (1.03, 2.4, -.01), (0, 2.4, -.01)], DARK)
            # A plank still nailed to the leaf; it tore off the casing when the door was pushed open from inside.
            with p.moved((.55, 1.42, .043), (0, 0, -9)): plank(p, 1.18, .15, 1)
        with p.moved((.590, .78, .152), (0, 0, 86)): plank(p, .78, .125, -1, .30)
    return p.done(.4)


def plank(p, long, wide, way, shift=0):
    """A rough board on the wall side of z = 0, splintered at one end, with bent nails."""
    a, b, h = -long / 2 - way * shift, long / 2 - way * shift, wide / 2
    tip = [(b, -h), (b + .05, -h * .5), (b - .03, -h * .1), (b + .09, h * .35), (b + .01, h)] if way > 0 else [(b, -h), (b, h)]
    foot = [(a, h), (a, -h)] if way > 0 else [(a, h), (a - .08, h * .5), (a + .02, h * .1), (a - .05, -h * .4), (a, -h)]
    line = foot + tip
    line = line[len(foot) - 1:] + line[:len(foot) - 1]
    p.sweep(line, [(0, 0), (0, .022), (-.004, .026, 1.4)], RAW * .62, cap=.95)
    for t in (.1, .5): quad(p, a + long * t, a + long * (t + .38), -h * .2 + t * .05, -h * .2 + .005 + t * .05, .0265, HOLLOW, False)
    for x in (a + .06, a + .10, b - .09, b - .13): p.stud(x, rng.uniform(-h * .6, h * .6), .026, .010, IRON * 2.2, 1.5)


def window():
    p = Kit('window', 21)
    # Apron and sill come out over the dado rail behind them.
    p.run([(.105, 1.10), (.120, 1.112, 1.4), (.112, 1.135, .8), (.112, 1.235, 1.0), (.130, 1.250, 1.4), (.165, 1.270, .8), (.205, 1.276, 1.2), (.215, 1.295, 1.5), (.205, 1.315, 1.5), (.03, 1.335, 1.3)], -.80, .80, WOOD * 1.1, 'LR')
    for x in (-.5, 0, .5): p.sweep([(x - .16, 1.185), (x, 1.150), (x + .16, 1.185), (x, 1.220)], [(0, .112), (-.012, .122, 1.5)], EDGE, cap=1.1)
    y0, y1, G = 1.33, 3.98, .030
    p.sweep(rect(1.42, y1 - y0, 0, (y0 + y1) / 2), [(.06, 0), (.06, .075), (.045, .090, 1.5), (.01, .085, 1.2), (0, .065, 1.4), (0, G, .5)], WOOD)
    p.mat = 'glow-moon'
    cols, rows = 3, 5
    for i in range(cols):
        for j in range(rows):
            a, b = -.71 + i * 1.42 / cols, y0 + j * (y1 - y0) / rows
            if (i, j) != (2, 3): quad(p, a, a + 1.42 / cols, b, b + (y1 - y0) / rows, G, STONE, False)
    p.mat = 'walnut'
    quad(p, .23, .71, y0 + 3 * .53, y0 + 4 * .53, G, NIGHT * .5, False)  # one pane is out: the night looks in
    for i in range(1, cols): p.block(.036, y1 - y0, .03, -.71 + i * 1.42 / cols, (y0 + y1) / 2, G + .016, DARK, 'BTD')
    for j in range(1, rows): p.block(1.42, .030 if j != 2 else .055, .036, 0, y0 + j * (y1 - y0) / rows, G + .018, DARK, 'BLR')
    # A dead tree against the moon, then the rain running down the glass.
    tree = NIGHT * .30
    def limb(x, y, turn, long, wide, depth):
        a = math.radians(turn); ex, ey = x + math.sin(a) * long, y + math.cos(a) * long; u, v = math.cos(a) * wide, -math.sin(a) * wide
        ex = max(-.69, min(.69, ex))
        p.face([(x - u, y - v, G + .0015), (x + u, y + v, G + .0015), (ex + u * .55, ey + v * .55, G + .0015), (ex - u * .55, ey - v * .55, G + .0015)], tree, False)
        if depth:
            for s in (-1, 1): limb(ex, ey, turn + s * rng.uniform(18, 46), long * rng.uniform(.55, .8), wide * .55, depth - 1)
    limb(.05, 1.34, 6, .75, .055, 3)
    p.face([(-.71, y0, G + .001), (.71, y0, G + .001), (.71, y0 + .17, G + .001), (.2, y0 + .24, G + .001), (-.3, y0 + .16, G + .001), (-.71, y0 + .27, G + .001)], tree, False)
    for k in range(26):
        x, y, long = rng.uniform(-.68, .68), rng.uniform(y0 + .4, y1 - .05), rng.uniform(.15, .55)
        lean = rng.uniform(-.012, .012)
        p.face([(x + lean - .006, max(y0, y - long), G + .003), (x + lean + .006, max(y0, y - long), G + .003), (x + .0025, y, G + .003), (x - .0025, y, G + .003)], rgb('#6f8aa8') * (1.0 if k % 3 else .55), False); p.stud(x + lean, max(y0 + .02, y - long), G + .002, .009, rgb('#8fa9c4'), .6, .016)
    # Velvet: the left curtain is drawn across, the right one is tied back.
    def drape(rows_, n, folds):
        out = []
        for y, a, b, deep in rows_:
            out.append([(a + (b - a) * t, y + .012 * math.sin(9 * t), deep + .034 * math.cos(folds * math.tau * t) * (1 if 0 < t < 1 else .3)) for t in (i / n for i in range(n + 1))])
        p.grid(out, lambda i, j: WINE * (.95 + .75 * math.cos(folds * math.tau * j / n)) * (.75 + .06 * i), True)
    drape([(1.36, -.80, -.06, .245), (1.9, -.785, -.10, .20), (2.9, -.78, -.12, .185), (3.98, -.77, -.05, .165)], 14, 3.5)
    drape([(1.36, .43, .80, .245), (2.02, .52, .785, .215), (2.22, .60, .78, .19), (2.55, .42, .78, .20), (3.2, .22, .775, .19), (3.98, .06, .77, .165)], 10, 2.5)
    p.mat = 'brass'
    p.pipe([(.585, 2.215, .16), (.60, 2.19, .245), (.69, 2.165, .262), (.785, 2.19, .22), (.795, 2.23, .10)], .015, GOLD, 4)
    p.mat = 'walnut'
    spindle(p, .70, 1.88, .262, [(0, -.02), (.034, 0, .8), (.026, .13, 1.2), (.012, .17, .7), (.024, .20, 1.4), (0, .27, 1.2)], GOLD * .8, 6)
    # Pelmet: carved board, scalloped velvet, a scallop on top.
    n = 16
    p.grid([[(-.79 + 1.58 * i / n, 3.86 - .085 * abs(math.sin(PI * i / 4)) , .235 + .012 * (i % 2)) for i in range(n + 1)], [(-.79 + 1.58 * i / n, 4.0, .235) for i in range(n + 1)]], lambda i, j: WINE * (1.25 if j % 2 else .75) * (.8 + .4 * i))
    p.wrap([(-.01, 3.955), (0, 3.955, .8), (.005, 3.985, 1.4), (0, 4.0, 1.0), (0, 4.045, 1.0), (.012, 4.052, 1.4), (.03, 4.075, 1.2), (.034, 4.10, 1.5)], 1.532, .216, WOOD * 1.1, top=1.1)
    shell(p, 0, 3.965, .218, .125, EDGE * 1.1)
    for s in (-1, 1): p.pipe(spiral(s * .17, 4.02, .028, s, 1, 1.0, 6, .222, [(.18, 0), (.42, .02)]), fat(.013), EDGE, 3)
    return p.done(.35, .22, [((0, 2.6, .9), np.array([.5, .75, 1.3]), .35, 2.2)])


# ---------------------------------------------------------------- things along the walls
def radiator():
    p = Kit('radiator', 31)
    tone, n, pitch = rgb('#6d6553'), 9, .118
    for k in range(n):
        x = (k - (n - 1) / 2) * pitch
        end = k in (0, n - 1)
        p.pipe([(x, .02 if end else .13, .245), (x, .16, .235), (x, .46, .222), (x, .74, .230), (x, .845, .200), (x, .855, .110), (x, .74, .070), (x, .14, .070)], lambda t: .050 + .008 * math.cos(t * 14), tone * (1 + .12 * (k % 2)), 5)
        p.stud(x, .74, .272, .026, GOLD * .7, .5, .055); p.stud(x, .235, .270, .020, GOLD * .6, .5, .04)
    for y, r in ((.17, .036), (.78, .034)): p.pipe([(-.50, y, .15), (.50, y, .15)], r, tone * .8, 5)
    p.sweep([(-.17, .43), (.17, .43), (.17, .55), (-.17, .55)], [(0, .255), (0, .272), (-.012, .280, 1.5)], IRON * 1.6, cap=1.1)
    keyhole(p, 0, .49, .280, .30)
    p.pipe([(.50, .17, .15), (.60, .17, .15), (.63, .14, .15), (.63, 0, .15)], .024, rgb('#7a4a30'), 5)
    p.pipe([(-.50, .80, .15), (-.56, .83, .10), (-.56, .83, 0)], .018, rgb('#7a4a30'), 4)
    p.mat = 'brass'
    spindle(p, .60, .19, .15, [(.034, 0), (.036, .05, 1.3), (.016, .06, .8), (.014, .11, .8), (.052, .115, 1.4), (.052, .135, 1.5), (0, .14, 1.2)], GOLD, 7)
    p.mat = 'walnut'
    return p.done(.3, .2)


def mirror():
    p = Kit('mirror', 32)
    w, h, y = .94, 2.0, 1.43
    line = arch(w, h, 0, y + .06, 10, .34)
    p.mat = 'brass'
    p.sweep(line, [(0, 0), (0, .045, .7), (-.012, .066, 1.4), (-.035, .070, 1.5), (-.050, .048, .7), (-.075, .044, .9), (-.090, .060, 1.5), (-.104, .052, 1.3), (-.115, .016, .5)], GOLD * .72)
    # The glass has gone black at the edges. Somebody stands in it, further back than the hall is deep.
    n, m = 6, 9
    rows = []
    for v in (0, .16, .33, .50, .66, .80, .87, .93, .97, 1.0):
        yy = y + .165 + v * (h - .22)
        over = max(0, yy - (y + .06 + h - .34)); half = (w / 2 - .11) * math.sqrt(max(.0, 1 - (over / .245) ** 2)) if over else w / 2 - .11
        half = max(half + (.014 if over else .004), .10)
        rows.append([(-half + 2 * half * i / n, yy, .018) for i in range(n + 1)])
    def glass(x, yy):
        edge = max(abs(x) / .36, abs(yy - 2.50) / .93) ** 3
        return blend(rgb('#24282a'), rgb('#56544a'), .5 + .6 * fuzz(x * 5, yy * 3, 2.2)) * (1 - .6 * min(1, edge))
    p.grid(rows, lambda j, i: glass(rows[j][i][0], rows[j][i][1]), False)
    def breath(line_, x, yy, z, tone):  # a shape without an outline: it fades into the glass
        a = p.add([(x, yy, z)], [tone], False); b = p.add([(u, v, z) for u, v in line_], [glass(u, v) for u, v in line_], False)
        for k in range(len(line_)): p.tie((a, b + k, b + (k + 1) % len(line_)))
    gx = .055
    breath([(gx + u, v) for u, v in ((-.21, 1.62), (.21, 1.62), (.215, 2.10), (.18, 2.30), (.07, 2.39), (-.07, 2.39), (-.18, 2.30), (-.215, 2.10))], gx, 2.12, .0184, BLACK * .3)
    breath(oval(.27, .36, 14, gx, 2.47), gx, 2.47, .0188, BLACK * .5)
    p.sweep(oval(.125, .185, 12, gx, 2.465), [(0, .0190), (-.030, .0191, 3.4)], rgb('#4a4740'), cap=3.7)
    for s in (-1, 1): p.face([(a, b, .0194) for a, b in oval(.030, .022, 6, gx + s * .028, 2.485)], BLACK, False)
    p.mat = 'walnut'
    for k in range(16):  # black freckles where the silver has come off
        a, r = rng.uniform(0, math.tau), rng.uniform(.012, .035)
        x, yy = .34 * math.cos(a) * rng.uniform(.85, 1), 2.45 + .80 * math.sin(a) * rng.uniform(.8, 1)
        p.face([(x + r * rng.uniform(.6, 1.2) * math.cos(b), yy + r * rng.uniform(.6, 1.5) * math.sin(b), .0195) for b in (q / 5 * math.tau for q in range(5))], BLACK * .7, False)
    p.mat = 'brass'
    shell(p, 0, y + h - .02, .05, .17, GOLD * .85)
    for s in (-1, 1):
        p.pipe(spiral(s * .15, y + h - .02, .045, s, 1, 1.1, 8, .055, [(.10, -.03), (.21, -.13)]), fat(.018), GOLD * .8, 4)
        p.pipe(spiral(s * .47, y + 1.05, .035, -s, 1, 1.0, 7, .05, [(-.02, -.10), (.0, -.28)]), fat(.014), GOLD * .8, 3)
        p.pipe(spiral(s * .14, y + .055, .035, s, -1, 1.0, 7, .055, [(.16, -.01), (.30, .03)]), fat(.015), GOLD * .8, 3)
    p.sweep([(-.10, y + .06), (0, y), (.10, y + .06), (0, y + .13)], [(0, .03), (-.02, .075, 1.5)], GOLD * .8, cap=1)
    return p.done(.3, .3)


def bust():
    p = Kit('bust', 33)
    c = .24
    with p.stand(0, 0, c):  # pedestal
        p.sweep(rect(.44, .44), [(.02, 0), (.02, .10), (.005, .125, 1.4), (-.02, .14, 1.4), (-.045, .155, .8), (-.045, .83), (-.03, .845, .8), (-.005, .875, 1.4), (.01, .90, 1.3), (.01, .935, 1.5), (-.02, .95, 1.4)], WOOD, cap=1.2)
    for turn in (0, 90, -90):
        with p.moved((0, 0, c), (0, turn, 0)):
            p.sweep(rect(.25, .56, 0, .50), [(0, .175), (-.006, .188, 1.5), (-.022, .180, .7), (-.04, .186, 1.3)], WOOD, cap=1.1)
    keyhole(p, 0, .52, c + .186, .52, GOLD * .9)
    with p.stand(0, .95, c): p.turn([(.115, 0, .8), (.12, .02, 1.3), (.075, .045, .8), (.06, .090), (.10, .175, .7)], rgb('#3a3632'), 10)
    mat = library.MATS['walnut']
    black = library.MATS['brass']
    B = lambda x, y, z: (x, -z, y)
    # A veiled head: the cloth clings to the brow, falls in folds over the shoulders, and has been breathed in at the mouth.
    lumps = [ball('b', mat, B(0, 1.555, c - .008), (.098, .118, .125), 3), ball('b', mat, B(0, 1.470, c + .028), (.080, .082, .098), 3), ball('b', mat, B(0, 1.392, c + .070), (.034, .032, .026), 2),
             ball('b', mat, B(0, 1.525, c + .108), (.013, .022, .040), 2), ball('b', mat, B(0, 1.497, c + .120), (.018, .016, .013), 2), ball('b', mat, B(0, 1.578, c + .088), (.070, .030, .016), 2),
             ball('b', mat, B(0, 1.150, c - .005), (.205, .115, .095), 3), ball('b', mat, B(-.155, 1.185, c - .015), (.085, .085, .075), 2), ball('b', mat, B(.155, 1.185, c - .015), (.085, .085, .075), 2)]
    drape = cone('b', mat, .185, .088, .34, B(0, 1.34, c - .010), (0, 0, 0), 20); place(drape, (0, 0, 0), (0, 0, 0), (1, .74, 1)); place(drape, (0, -(c - .010) * .26, 0)); lumps.append(drape)
    for s in (-1, 1):
        lumps.append(ball('b', mat, B(s * .050, 1.492, c + .070), (.030, .034, .028), 2))
        for k, (a0, a1, r) in enumerate(((.42, .98, .017), (.80, .72, .022), (1.20, .45, .021), (1.62, .12, .021))):
            w0, w1 = math.sin(a0), math.cos(a0)
            lumps.append(tube('b', mat, [Vector(B(*q)) for q in curve([(s * .055 * w0, 1.655, c + .02 + .05 * w1), (s * .100 * w0, 1.555, c - .005 + .105 * w1), (s * .098 * w0, 1.43, c - .005 + .095 * w1), (s * .150 * w0, 1.29, c - .010 + .12 * w1), (s * .215 * w0, 1.155, c - .012 + .135 * w1), (s * .20 * w0, 1.085, c - .012 + .12 * w1)], 3)], lambda t, r=r: r * (.35 + 1.35 * t), 6))
    head = fuse(lumps, 'head', .0090, 1, 999999)
    pits = [((s * .037, 1.532, c + .116), (.0235, .030, .0190), .030) for s in (-1, 1)] + [((0, 1.437, c + .118), (.0225, .034, .0290), .036)]
    carve(head, [ball('cut', mat, B(*at_), size_, 3) for at_, size_, _ in pits])
    head = fuse([head], 'head', .0075, 3, 999999)
    trim = bmesh.new(); trim.from_mesh(head.data)  # nobody sees it from inside the wall
    bmesh.ops.delete(trim, geom=[f for f in trim.faces if f.calc_center_median().y > -(c - .075) and f.normal.y > .55], context='FACES'); trim.to_mesh(head.data); trim.free()
    head = reduce(head, 950)
    high = max(v.co.z for v in head.data.vertices)
    for v in head.data.vertices: v.co.z = 1.065 + (v.co.z - 1.065) * (1.70 - 1.065) / (high - 1.065) if v.co.z > 1.065 else v.co.z
    pits = [((x, 1.065 + (y - 1.065) * (1.70 - 1.065) / (high - 1.065), z), q, r) for (x, y, z), q, r in pits]
    dark = {v.index: max(0, 1 - min((Vector(B(*at_)) + Vector((0, .012, 0)) - v.co).length / reach_ for at_, _, reach_ in pits)) for v in head.data.vertices}

    # Turned a little, as if it had just been listening.
    for v in head.data.vertices:
        t = min(1, max(0, (v.co.z - 1.28) / .14)); a = math.radians(-13) * t
        x, y = v.co.x, v.co.y + c
        v.co.x, v.co.y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a) - c
        v.co.x += .10 * t * (v.co.z - 1.30) * .8
    stone, n0 = rgb('#8f8a80'), len(p.points)
    for v in head.data.vertices:
        p.points.append(v.co.copy()); p.open.append(True)
        p.tones.append(blend(stone * (1 + .16 * noise.noise(v.co * 14)), BLACK * .5, 2.6 * dark[v.index]))
    for f in head.data.polygons: p.mats.append('walnut'); p.faces.append(tuple(n0 + i for i in f.vertices)); p.soft.append(True)
    tree = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    # Black tears from the hollow eyes, and a crack through the brow: thin strips laid on the stone.
    def trail(points, wide, tone):
        spots_ = []
        for x, y in points:
            hit = tree.ray_cast(Vector((x, -1, y)), Vector((0, 1, 0)))
            if hit[0]: spots_.append(hit[0] + Vector((0, -.0022, 0)))
        for k, (a, b) in enumerate(zip(spots_, spots_[1:])):
            u, w = wide * (1 - k / len(spots_)), wide * (1 - (k + 1) / len(spots_))
            first = len(p.points); p.points += [a - Vector((u, 0, 0)), b - Vector((w, 0, 0)), b + Vector((w, 0, 0)), a + Vector((u, 0, 0))]; p.tones += [tone] * 4; p.open += [False] * 4; p.tie(range(first, first + 4), False)
    def turned(x, y, z):  # the same turn as the head's, from game axes
        t = min(1, max(0, (y - 1.28) / .14)); a = math.radians(-13) * t; v = -z + c
        return x * math.cos(a) - v * math.sin(a) + .10 * t * (y - 1.30) * .8, y
    for (x, y, z), (rx, _, ry), _ in pits:  # hollows under the cloth, black in the middle, fading at the rim
        cx, cy = turned(x, y, z); wide = 1.15 if ry > .02 else 1.25
        def ring_(q, tone):
            out = []
            for k in range(8):
                b = k / 8 * math.tau; u, v = cx + rx * q * math.cos(b), cy + ry * q * math.sin(b); hit = tree.ray_cast(Vector((u, -1, v)), Vector((0, 1, 0)))
                out.append(hit[0] + Vector((0, -.0025, 0)))
            first = len(p.points); p.points.extend(out); p.tones.extend([tone] * 8); p.open.extend([False] * 8); return first
        outer, inner = ring_(wide * 1.12, stone * .42), ring_(wide * .72, BLACK * .4)
        for k in range(8): p.tie((outer + k, outer + (k + 1) % 8, inner + (k + 1) % 8, inner + k))
        p.tie(range(inner, inner + 8))
    for s in (-1, 1):
        x0, brow = turned(s * .037, pits[0][0][1] - .018, c + .105)
        trail([(x0 + .003 * math.sin(k * 1.9 + s), brow - k * .024) for k in range(5)], .0060, BLACK)
    bpy.data.objects.remove(head)
    return p.done(.12, .30)


def cloche(p, x, y, z, r, tone=SILVER, sides=10):
    spindle(p, x, y, z, [(r, 0, .7), (r * 1.02, r * .12, 1.5), (r * .95, r * .16, .8), (r * .86, r * .55, 1.1), (r * .5, r * .93, 1.3), (r * .08, r * 1.02, .8), (r * .16, r * 1.18, 1.4), (0, r * 1.26, 1.5)], tone, sides)


def trolley():
    p = Kit('trolley', 34)
    c, w, d = .30, .92, .46
    for y, tone in ((.26, WOOD), (.80, WOOD * 1.1)):
        with p.stand(0, y, c): p.sweep(rect(w, d), [(-.01, 0, .6), (.012, .010, 1.3), (.014, .036, 1.2), (.004, .046, 1.6), (-.010, .046, 1.3), (-.014, .030, .6)], tone, cap=1.1)
        with p.stand(0, y, c): p.face([(-w / 2, -d / 2, 0), (-w / 2, d / 2, 0), (w / 2, d / 2, 0), (w / 2, -d / 2, 0)], DARK)
    p.mat = 'brass'
    for sx in (-1, 1):
        for sz in (-1, 1): spindle(p, sx * (w / 2 - .005), .10, c + sz * (d / 2 - .005), [(.016, 0), (.024, .17, 1.4), (.013, .24), (.014, .68), (.026, .78, 1.4), (0, .82, 1.5)], GOLD, 4)
    p.pipe([(w / 2, .86, c - d / 2), (w / 2 + .10, .95, c - d / 2 + .03), (w / 2 + .12, .97, c), (w / 2 + .10, .95, c + d / 2 - .03), (w / 2, .86, c + d / 2)], .016, GOLD, 5)
    for sx, r in ((-1, .135), (1, .070)):
        for sz in (-1, 1):
            x, z = sx * .36, c + sz * (d / 2 + .012)
            ring = [(x + r * math.cos(a), r + .008 + r * math.sin(a), z) for a in (k / 10 * math.tau for k in range(10))]
            p.pipe(ring + ring[:2], .016, IRON * 1.6, 3)
            for k in range(3): a = k * PI / 3; p.pipe([(x - r * math.cos(a), r + .008 - r * math.sin(a), z), (x + r * math.cos(a), r + .008 + r * math.sin(a), z)], .007, GOLD, 3)
    p.mat = 'walnut'
    # linen over the top, hanging down in front
    n, top = 12, .848
    rows = [[(-.36 + .72 * i / n + .02 * (j - 1), y + .018 * math.sin(i * 2.1), z + (.014 * math.cos(i * PI) if j < 2 else 0)) for i in range(n + 1)] for j, (y, z) in enumerate(((.56, c + .262), (.72, c + .256), (.846, c + .246), (.856, c + .22), (.836, c + .19), (.836, c - .20)))]
    p.grid(rows, lambda j, i: LINEN * (1.0 if j > 1 else 1.25 if i % 2 == 0 else .62))
    p.face([(x, .8375, c + z) for x, z in ((-.10, .10), (.02, .16), (.13, .13), (.16, .04), (.05, -.01), (-.08, .02))], RED * .55, False)  # spilt wine
    p.mat = 'brass'
    cloche(p, -.19, .84, c - .03, .135)
    with p.stand(.19, .838, c - .08):  # coffee pot
        p.turn([(.040, 0), (.062, .02, 1.2), (.070, .06, 1.1), (.050, .115), (.032, .15, .8), (.038, .165, 1.5), (.020, .18), (.010, .195, 1.4), (0, .20)], SILVER, 7)
    p.pipe(curve([(.245, .895, c - .08), (.285, .93, c - .08), (.30, .985, c - .08)], 2), lambda t: .015 * (1.2 - .6 * t), SILVER, 4)
    p.pipe(curve([(.15, .97, c - .08), (.09, .95, c - .08), (.095, .89, c - .08), (.135, .875, c - .08)], 2), .008, DARK, 3)
    with p.stand(.07, .848, c + .10, (0, 40, 0)):  # a glass lying on its side
        with p.moved((0, 0, .03), (0, 90, 0)): p.turn([(.028, -.09), (.005, -.08), (.005, -.03), (.026, 0, 1.2), (.030, .04, 1.4), (.022, .075, 1.6)], SILVER * .9, 7)
    p.mat = 'walnut'
    spindle(p, .20, .306, c + .02, [(.07, 0, .7), (.115, .012, 1.3), (.085, .013, .5), (.115, .026, 1.3), (.085, .027, .5), (.115, .040, 1.3), (.08, .034, .9), (0, .034, 1)], CREAM, 9)
    spindle(p, -.20, .306, c + .03, [(.045, 0), (.048, .16, 1.1), (.040, .19, 1.3), (.018, .235), (.017, .30), (.022, .305, 1.4), (.020, .32), (0, .322)], ENAMEL * .8, 7)
    spindle(p, -.02, .306, c - .05, [(.10, 0), (.115, .05, 1.2), (.085, .10, 1.4), (.02, .12), (.025, .135, 1.3), (0, .14)], CREAM * .9, 8)
    return p.done(.3, .25)


def case(p, w, h, d, tone, straps=(-.28, .28), handle=True):
    """An old suitcase lying flat, its handle to the front; third axis up, origin under its middle."""
    seam = h * .60
    p.sweep(rect(w, d), [(-.012, 0, .5), (0, .014, .9), (0, seam - .006), (-.007, seam, .3), (0, seam + .006, 1.3), (0, h - .020, 1.05), (-.018, h, 1.6)], tone, cap=1.1)
    for u in straps:
        x = u * w
        p.sweep([(x - .019, -d / 2 - .004), (x + .019, -d / 2 - .004)], [(-.004, .004), (.003, .006, .8), (.003, h - .012, 1.0), (-.012, h + .005, 1.5)], EDGE * .8, False)
        p.face([(x - .019, -d / 2 + .010, h + .005), (x + .019, -d / 2 + .010, h + .005), (x + .019, d / 2 - .01, h + .005), (x - .019, d / 2 - .01, h + .005)], EDGE * .9)
    p.mat = 'brass'
    for sx in (-1, 1):
        for z in (0, h):  # caps on the front corners
            a, e, s = sx * w / 2, .055, 1 if z else -1
            c = [(a + sx * .003, -d / 2 - .003, z + s * .001), (a - sx * e, -d / 2 - .004, z), (a + sx * .004, -d / 2 - .004, z - s * e), (a + sx * .004, -d / 2 + e, z)]
            for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1)): q = [c[i] for i in f]; p.face(q if sx * s < 0 else q[::-1], GOLD * .8)
        with p.moved((sx * w * .16, -d / 2, seam), (90, 0, 0)): p.sweep(rect(.045, .060), [(0, 0), (-.006, .010, 1.4)], GOLD, cap=1)
    p.mat = 'walnut'
    if handle: p.pipe([(-.075, -d / 2, seam - .03), (-.065, -d / 2 - .035, seam - .032), (.065, -d / 2 - .035, seam - .032), (.075, -d / 2, seam - .03)], .012, DARK, 4)


def luggage():
    p = Kit('luggage', 35)
    with p.stand(0, 0, .27): case(p, 1.02, .46, .52, rgb('#4b2f20'), (-.33, 0, .33))
    with p.stand(-.06, .463, .255, (0, 5, 0)): case(p, .80, .21, .46, rgb('#6e2a24'))
    with p.stand(.03, .675, .25, (0, -9, 0)): case(p, .60, .165, .38, rgb('#54603c'), (-.3, .3))
    with p.stand(-.08, .842, .24, (0, 30, 0)):  # hat box with a ribbon
        p.turn([(.150, 0, .7), (.155, .10, 1.0), (.155, .135, 1.0), (.168, .137, .6), (.168, .175, 1.2), (.155, .182, 1.5), (0, .186, 1.1)], rgb('#7d7257'), 12)
        for a in (0, 90):
            with p.moved((0, 0, 0), (0, 0, a)):
                p.box((.03, .33, .002), (0, 0, .188), WINE * 1.3, 'BD')
                p.box((.03, .002, .17), (0, -.170, .088), WINE * 1.1, 'BTD')
    # Labels of other hotels, all worn blank, and a tag on a string.
    for x, y, z, w, h, a, tone in ((-.18, .20, .5305, .15, .10, 8, CREAM), (.20, .27, .5305, .12, .12, -14, ENAMEL * 1.8), (.30, .13, .5305, .13, .07, 5, RED * 1.4), (-.02, .555, .4915, .13, .08, -5, CREAM * .8)):
        with p.moved((x, y, z), (0, 5 if y > .5 else 0, a)): p.face([(-w / 2, -h / 2, .001), (w / 2, -h / 2, .001), (w / 2, h / 2 - .02, .001), (w / 2 - .02, h / 2, .001), (-w / 2, h / 2, .001)], tone, False); quad(p, -w * .34, w * .34, -h * .1, h * .22, .002, tone * .6, False)
    with p.moved((.05, .72, .455), (0, -9, -12)): p.face([(-.03, -.15, .012), (.03, -.15, .012), (.03, -.05, .012), (0, -.02, .012), (-.03, -.05, .012)], PAGE, False)
    spindle(p, .405, .468, .415, [(0, .004, .6), (.100, .010, .8), (.108, .022, 1.5), (.066, .014, .6), (.068, .055, 1.0), (.058, .092, 1.3), (.030, .112, 1.5), (0, .116, 1.5)], IRON * 1.3, 11, (4, 0, -6))
    return p.done(.3, .25)


def telephone():
    p = Kit('telephone', 36)
    p.sweep(arch(.36, .80, 0, 1.42, 7, .10), [(0, 0), (0, .018), (-.010, .030, 1.5), (-.022, .026, .8)], DARK * 1.2, cap=1.1)
    p.sweep(rect(.27, .36, 0, 1.83), [(0, .026), (0, .135), (-.012, .150, 1.5), (-.024, .146, .7), (-.036, .152, 1.3)], WOOD * 1.1, cap=1.1)
    p.run([(.03, 1.515), (.10, 1.52, .6), (.19, 1.545, .8), (.20, 1.56, 1.5), (.03, 1.63, 1.2)], -.15, .15, WOOD, 'LR')
    p.face([(-.10, 1.5795, .165), (.10, 1.5785, .167), (.10, 1.6135, .078), (-.10, 1.6145, .076)], PAGE, False)  # a pad with nothing on it
    p.mat = 'brass'
    for s in (-1, 1):  # two bells for eyes
        with p.moved((s * .075, 2.075, .028)): p.turn([(.016, 0), (.016, .02), (.058, .024, .8), (.056, .040, 1.2), (.030, .058, 1.4), (.010, .062, 1.0), (.012, .070, 1.5), (0, .074, 1.5)], GOLD, 9)
    p.pipe([(0, 2.02, .04), (0, 2.045, .055), (0, 2.075, .055)], .007, GOLD, 3); p.globe(0, 2.085, .055, .015, GOLD, 5, 3)
    with p.moved((0, 1.86, .152), (-12, 0, 0)): p.turn([(.045, 0), (.040, .012, 1.4), (.018, .020, .8), (.018, .075), (.028, .085, 1.3), (.050, .125, 1.2), (.054, .130, 1.6), (.044, .122, .6)], IRON * 1.5, 9); p.face([(.044 * math.cos(a), .044 * math.sin(a), .112) for a in (k / 8 * math.tau for k in range(8))], BLACK, False)
    p.pipe([(.135, 1.79, .09), (.175, 1.79, .09), (.18, 1.74, .09), (.18, 1.72, .09)], .009, GOLD, 4)
    spindle(p, .205, 1.72, .09, [(0, -.018), (.014, -.012), (.014, .012, 1.3), (0, .018)], DARK, 5)
    p.pipe([(-.135, 1.90, .09), (-.185, 1.90, .09)], .008, GOLD, 4)
    for z in (.065, .115): p.pipe([(-.18, 1.90, .09), (-.205, 1.90, z), (-.215, 1.925, z)], .007, GOLD, 3)
    p.mat = 'walnut'
    cord = curve([(-.11, 1.655, .10), (-.17, 1.40, .135), (-.235, 1.18, .125), (-.215, 1.02, .13), (-.225, .93, .13)], 4)
    p.pipe(cord, .0065, rgb('#3a2018'), 3)
    with p.stand(-.225, .93, .13, (7, 0, 6)):  # the receiver, still off the hook
        with p.moved(rot=(180, 0, 0)): p.turn([(.010, 0), (.020, .012, 1.4), (.017, .03), (.014, .06), (.018, .115, 1.2), (.017, .135), (.036, .155, 1.0), (.041, .175, 1.5), (.036, .182, .8), (0, .172, .4)], IRON * 1.4, 8)
    return p.done(.3, .25)


def umbrella_stand():
    p = Kit('umbrella_stand', 37)
    c = .19
    with p.stand(0, 0, c):
        p.turn([(.120, 0, .7), (.155, .012), (.160, .035, 1.3), (.140, .055, .8), (.128, .14), (.133, .32), (.150, .47, 1.2), (.142, .475, .5), (.118, .30, .3), (0, .26, .15)], ENAMEL * 1.1, 14, flute=.05)
        p.mat = 'brass'
        for z, r in ((.075, .143), (.43, .153)): p.turn([(r - .012, z - .016), (r, z - .008, 1.3), (r, z + .008, 1.5), (r - .012, z + .016)], GOLD, 14)
        ring = [(.153 * math.cos(a), .153 * math.sin(a), .475) for a in (k / 14 * math.tau for k in range(14))]; p.pipe(ring + ring[:2], .012, GOLD * 1.2, 4)
        p.mat = 'walnut'
    with p.moved((0, .25, c + .128)): keyhole(p, 0, 0, 0, .55)
    for (x, z), lean, turn, tone, high in (((-.04, .01), 9, 200, WINE * .8, .66), ((.055, .02), 11, 60, IRON * 1.1, .70), ((.0, -.05), 5, -60, rgb('#33402c'), .60)):  # furled umbrellas
        with p.stand(x, .10, c + z, (lean, turn, 0)):
            p.turn([(.014, .10), (.040, .30, .9), (.046, high - .20, 1.1), (.030, high - .05, 1.2), (.018, high, .8)], tone, 8, flute=.22)
            p.mat = 'brass'; p.turn([(.015, high - .01), (.017, high + .015, 1.5), (.010, high + .03)], GOLD, 6); p.mat = 'walnut'
            p.pipe([(0, 0, high + .01), (0, 0, high + .15)] + [(.042 - .042 * math.cos(a), 0, high + .15 + .045 * math.sin(a)) for a in (PI * k / 5 for k in range(1, 6))] + [(.084, 0, high + .12)], .0125, EDGE * .8, 5)
    # One came back broken: the ribs stick out like a dead bird's foot.
    with p.stand(.02, .15, c - .02, (-13, 95, 0)):
        p.pipe([(0, 0, 0), (0, 0, .92)], .010, DARK, 4)
        for k in range(5):
            a = k * 1.26 + .3; u, v = math.cos(a), math.sin(a)
            p.pipe([(0, 0, .90), (u * .06, v * .06, .82), (u * .13, v * .13, .80 if k % 2 else .70)], .005, IRON * 1.8, 3)
            if k in (0, 2): b = a + 1.26; p.face([(0, 0, .895), (u * .12, v * .12, .78), (math.cos(b) * .06, math.sin(b) * .06, .72)], IRON * .8); p.face([(0, 0, .895), (math.cos(b) * .06, math.sin(b) * .06, .72), (u * .12, v * .12, .78)], IRON * .5)
    return p.done(.25, .2)


def tufted(p, place_, nx, ny, puff, tone, buttons=False, edge=.28):
    """Buttoned upholstery: every other point of the grid is a button pulled deep, the others are fat diamonds between
    them, creased from button to button. `place_(u, v, up)` puts a point of the cushion in the room."""
    n, pts, tones = nx + 1, [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            rim, pit = i in (0, nx) or j in (0, ny), (i + j) % 2 == 0
            pts.append(place_(i / nx, j / ny, puff * (edge if rim else .12 if pit else 1))); tones.append(tone * (.55 + .9 * edge if rim else .34 if pit else 1.45))
            if buttons and pit and not rim: x, y, z = pts[-1]; p.stud(x, y, z - .002, .013, tone * 1.5, .9)
    a0 = p.add(pts, tones)
    for j in range(ny):
        for i in range(nx):
            a = a0 + j * n + i
            for f in (((a, a + 1, a + n + 1), (a, a + n + 1, a + n)) if (i + j) % 2 == 0 else ((a, a + 1, a + n), (a + 1, a + n + 1, a + n))): p.tie(f)

def bench():
    p = Kit('bench', 38)
    w, c = 1.5, .29
    for sx in (-1, 1):
        for z in (.09, .50): spindle(p, sx * .70, 0, z, [(.018, 0), (.030, .02, 1.3), (.020, .05), (.034, .13, 1.2), (.040, .20, 1.3), (.022, .235, .7), (.042, .26, 1.5), (.042, .30)], DARK * 1.3, 6)
    p.wrap([(-.01, .29, .6), (.012, .30, 1.3), (.012, .325), (0, .335, 1.4), (0, .385), (.012, .395, 1.4), (.012, .41, 1.5), (-.02, .415)], w, .53, WOOD, z=.03)
    with p.moved((0, .345, .56)):
        shell(p, 0, -.055, .0, .085, EDGE)
        for s in (-1, 1): p.pipe(spiral(s * .13, .015, .024, s, -1, 1, 6, .008, [(.18, 0), (.46, .02)]), fat(.012), EDGE, 3)
    velvet = WINE * 1.1
    tufted(p, lambda u, v, up: (-.745 + 1.49 * u, .415 + up, .555 - .44 * v), 16, 4, .070, velvet, False, .75)
    p.face([(-.745, .415, .555), (.745, .415, .555), (.745, .4675, .555), (-.745, .4675, .555)], velvet)
    p.sweep([(-.745, .425), (.745, .425), (.745, .44), (-.745, .44)], [(0, .54), (0, .566), (-.004, .570, 1.3)], GOLD * .7, cap=1)
    # Back: a carved rail with swept ends round two rows of buttons.
    line = [(-.77, .42), (.77, .42), (.79, .92), (.70, 1.00), (.38, .985), (.16, 1.04), (-.16, 1.04), (-.38, .985), (-.70, 1.00), (-.79, .92)]
    p.sweep(line, [(0, .02), (0, .055), (-.012, .075, 1.5), (-.035, .078, 1.4), (-.050, .060, .7)], WOOD * 1.1, cap=.6)
    p.face([(x, y, .02) for x, y in line[::-1]], DARK * .5)
    tufted(p, lambda u, v, up: ((-.725 + 1.45 * u) * (1 - .02 * v), .46 + (.485 + .045 * max(0, 1 - abs(u - .5) * 5)) * v, .060 + up), 16, 4, .055, velvet, True)
    shell(p, 0, .975, .075, .10, EDGE * 1.1)
    for sx in (-1, 1):
        p.pipe([(sx * .755, .83, .06), (sx * .765, .80, .20), (sx * .765, .74, .40), (sx * .765, .735, .52), (sx * .765, .69, .565), (sx * .765, .655, .525), (sx * .765, .68, .49)], lambda t: .030 - .008 * t, WOOD * 1.2, 5)
        spindle(p, sx * .755, .41, .475, [(.026, 0), (.032, .05, 1.3), (.018, .10), (.030, .17, 1.3), (.018, .25), (.026, .30, 1.3)], WOOD, 6)
    return p.done(.3, .25)


def laundry_cart():
    p = Kit('laundry_cart', 39)
    c, canvas = .32, rgb('#7a6c52')
    p.mat = 'walnut'
    frame = lambda y, w, d: [(-w / 2, y, c - d / 2), (w / 2, y, c - d / 2), (w / 2, y, c + d / 2), (-w / 2, y, c + d / 2)]
    # sagging canvas between the iron rails
    ring = lambda y, w, d, sag: [(x * w / 2, y, c + z * d / 2) for x, z in ((-1, -1), (-1, 0), (-1, 1), (-.33, 1 + sag), (.33, 1 + sag), (1, 1), (1, 0), (1, -1))]
    p.grid([ring(.20, .70, .40, -.06), ring(.30, .78, .46, .10), ring(.52, .84, .50, .06), ring(.78, .88, .54, 0)], lambda j, i: canvas * (.7 + .16 * j) * (1.15 if i in (3, 4) else .9))
    with p.stand(0, .20, c): p.face([(-.35, -.2, 0), (-.35, .2, 0), (.35, .2, 0), (.35, -.2, 0)], canvas * .4)
    for s in (-1, 1): p.board(.05, .52, .004, s * .22, .53, c + .262, EDGE * .8, .002)
    for y, w, d, r in ((.795, .90, .56, .017), (.155, .76, .46, .014)):
        q = frame(y, w, d); p.pipe([q[3], q[2], q[1], q[0], q[3], q[2]], r, IRON * 1.8, 5)
    for sx in (-1, 1):
        for sz in (-1, 1): p.pipe([(sx * .38, .15, c + sz * .23), (sx * .45, .80, c + sz * .28)], .012, IRON * 1.7, 4)
    p.pipe([(.45, .80, c - .24), (.56, .93, c - .20), (.58, .95, c), (.56, .93, c + .20), (.45, .80, c + .24)], .015, IRON * 2, 5)
    for sx in (-1, 1):
        for sz in (-1, 1):
            with p.moved((sx * .33, .066, c + sz * .21 - .015)): p.turn([(.02, -.006), (.064, 0, .8), (.066, .015, 1.3), (.064, .03, .9), (.02, .036, 1.2), (0, .036)], IRON * 1.3, 9)
            p.block(.03, .07, .05, sx * .33, .125, c + sz * .21, IRON * 1.5, 'TD')
    # A heap of sheets; one has slid over the edge to the floor, and something under it has kept its shape.
    n, m = 12, 8
    def heap(i, j):
        u, v = 2 * i / n - 1, 2 * j / m - 1
        h = max(0, 1 - (abs(u) ** 3 + abs(v) ** 3)) * .20 + .035 * fuzz(u * 3.1, v * 3.3, 4.0) + .02 * abs(fuzz(u * 7, v * 6, 1.0))
        face = math.exp(-((u - .20) ** 2 / .10 + (v + .10) ** 2 / .16)) * .055
        return (u * .425, .775 + h + face, c - v * .262)
    p.grid([[heap(i, j) for i in range(n + 1)] for j in range(m + 1)], lambda j, i: LINEN * (1.15 + 1.1 * fuzz(i * .9, j * .8, 9.0)))
    fall = [(.03, .54, .30), (.16, .46, .06), (.40, .40, .035), (.66, .36, .03), (.80, .34, .01), (.855, .30, -.02), (.90, .22, -.12)]
    rows = [[(-.24 + (i / 8 - .5) * w + .02 * math.sin(j), y + (.02 * math.sin(i * 1.7) if j else 0), c + .275 + out + .022 * math.cos(i * 1.9 + j * .3) * (1 if j < 5 else .2)) for i in range(9)] for j, (y, w, out) in enumerate(fall)]
    rows[0] = [(x, .010 + .010 * (i % 2), z - .08) for i, (x, y, z) in enumerate(rows[0])]
    p.grid(rows, lambda j, i: LINEN * (1.0 + .45 * math.cos(i * 1.9 + j * .3)), back=False)
    p.pipe([(-.33, .79, c + .262), (-.10, .80, c + .30), (.08, .785, c + .262)], .012, LINEN * .8, 3)
    return p.done(.3, .28)


def fire_bucket():
    p = Kit('fire_bucket', 40)
    p.sweep(notched(.86, .84, 0, 1.86, .05), [(0, 0), (0, .016), (-.010, .026, 1.5), (-.030, .024, 1.3), (-.040, .014, .6)], DARK * 1.3, cap=.95)
    # The painted outline of the axe that ought to hang here.
    with p.moved((.17, 1.86, .0155), (0, 0, -12)):
        axe = [(-.020, -.33), (.020, -.33), (.016, .12), (.035, .13), (.13, .07), (.155, .19), (.135, .30), (.035, .245), (-.016, .245), (-.07, .27), (-.07, .12), (-.016, .12)]
        p.face([(x, y, 0) for x, y in axe], RED * 1.7, False)
        inner = [(-.010, -.318), (.010, -.318), (.006, .13), (.034, .143), (.122, .090), (.142, .19), (.126, .283), (.036, .233), (-.014, .233), (-.058, .252), (-.058, .134), (-.006, .13)]
        p.face([(x, y, .002) for x, y in inner], HOLLOW * 1.1, False)
    p.mat = 'brass'
    for x, y in ((.115, 2.02), (.235, 1.965), (.12, 1.60)): p.pipe([(x, y, .012), (x, y, .055), (x, y + .022, .062)], .008, GOLD, 4)
    p.pipe([(-.20, 2.20, .014), (-.20, 2.17, .075), (-.20, 2.135, .125), (-.20, 2.15, .155), (-.20, 2.185, .155)], .011, GOLD, 5)
    p.board(.10, .15, .010, -.20, 2.17, .014, GOLD, .003)
    p.mat = 'walnut'
    with p.stand(-.20, 1.62, .15, (0, 0, 0)):
        p.turn([(0, 0, .5), (.082, 0, .6), (.088, .012, 1.3), (.112, .20, 1.0), (.126, .285, 1.1), (.131, .292, 1.5), (.122, .295, 1.0), (.105, .20, .4), (0, .19, .2)], RED * 1.25, 12)
        for z, r in ((.05, .094), (.235, .1195)): p.turn([(r, z - .008), (r + .005, z, 1.4), (r, z + .008)], CREAM * .8, 12)
    p.pipe([(-.20 + .128 * math.cos(a), 1.905 + .235 * math.sin(a) ** .8, .15) for a in (PI * k / 8 for k in range(9))], .006, IRON * 2, 4)
    return p.done(.3, .25)


def wall_clock():
    p = Kit('wall_clock', 41)
    y, r = 2.62, .30
    ring = lambda q, n=12: [(q * math.cos(a), y + q * math.sin(a)) for a in ((k + .5) / n * math.tau for k in range(n))]
    p.sweep([(-.15, 1.98), (0, 1.90), (.15, 1.98), (.17, 2.42), (-.17, 2.42)], [(0, 0), (0, .085), (-.012, .100, 1.5), (-.030, .092, .8)], WOOD, cap=1)
    p.sweep([(-.095, 2.05), (0, 2.00), (.095, 2.05), (.105, 2.33), (-.105, 2.33)], [(.012, .092), (0, .106, 1.6), (-.010, .094, .8)], EDGE, cap=False)
    p.face([(x, v, .0935) for x, v in ((-.09, 2.055), (0, 2.01), (.09, 2.055), (.10, 2.325), (-.10, 2.325))], BLACK, False)
    p.sweep(ring(r), [(0, 0), (0, .085), (-.016, .115, 1.5), (-.040, .118, 1.4), (-.062, .092, .7)], WOOD * 1.1)
    for s in (-1, 1): p.pipe(spiral(s * .215, 2.36, .036, s, 1, 1.0, 7, .075, [(.02, .02)]), fat(.018, .5), EDGE, 4)
    shell(p, 0, y + r - .03, .10, .11, EDGE)
    p.face([(x, v, .094) for x, v in ring(.235)], CREAM * 1.05, False)
    for k in range(12):
        a = k * PI / 6; c, s = math.cos(a), math.sin(a); long, w = (.045, .0075) if k % 3 == 0 else (.026, .005)
        p.face([(c * q + s * u, y + s * q - c * u, .0955) for q, u in ((.205 - long, w), (.205, w), (.205, -w), (.205 - long, -w))], BLACK, False)
    for a, long, w, z in ((118, .115, .012, .0985), (63, .175, .009, .100)):  # stopped at three minutes to eleven
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.face([(-c * .035 + s * w * .6, y - s * .035 - c * w * .6, z), (c * long * .6 + s * w, y + s * long * .6 - c * w, z), (c * long, y + s * long, z), (c * long * .6 - s * w, y + s * long * .6 + c * w, z), (-c * .035 - s * w * .6, y - s * .035 + c * w * .6, z)], BLACK, False)
    crack = [(-.02, .02), (.06, .05), (.09, .12), (.17, .15)]
    for (a, b), (c, d) in zip(crack, crack[1:]): p.face([(a, y + b - .003, .102), (c, y + d - .003, .102), (c, y + d + .003, .102), (a, y + b + .003, .102)], IRON, False)
    p.mat = 'brass'
    p.sweep(ring(.245), [(0, .092), (-.004, .108, 1.5), (-.018, .098, 1.0)], GOLD)
    with p.moved((0, y, .098)): p.turn([(.016, 0), (.012, .010, 1.4), (0, .012, 1.4)], GOLD, 6)
    p.pipe([(.012, 2.34, .098), (.035, 2.13, .098)], .004, GOLD, 3)
    with p.moved((.037, 2.11, .094)): p.turn([(.042, 0), (.040, .008, 1.4), (0, .014, 1.2)], GOLD, 10)
    return p.done(.3, .28)


# ---------------------------------------------------------------- what is missing, and what was left
def hat_rail():
    """A row of brass pegs, 1.3 wide, at the height of a hand. One hat, one scarf; nobody came back for them."""
    p = Kit('hat_rail', 61)
    p.sweep(rect(1.30, .15, 0, 1.80), [(0, 0), (0, .016), (-.012, .028, 1.6), (-.024, .024, .8)], WOOD * .95)
    lumber(p, cuts(-.626, .626, 7), (1.749, 1.80, 1.851), .024, WOOD * 1.05, 2)
    p.run([(.03, 1.875), (.050, 1.878, .7), (.110, 1.882, .8), (.116, 1.892, 1.6), (.108, 1.900, 1.5), (0, 1.902, 1.2)], -.67, .67, WOOD * 1.05, 'LR', {4: 6})
    for s in (-1, 1):
        q = [(s * .50, 1.878, .02), (s * .50, 1.878, .095), (s * .50, 1.83, .060), (s * .50, 1.78, .028)]
        for d, way in ((-.012, -1), (.012, 1)): p.face([(a + d, b, c) for a, b, c in q][::way], WOOD * .9)
        p.face([(s * .50 - .012, 1.78, .028), (s * .50 + .012, 1.78, .028), (s * .50 + .012, 1.83, .060), (s * .50 - .012, 1.83, .060)], WOOD * 1.3); p.face([(s * .50 - .012, 1.83, .060), (s * .50 + .012, 1.83, .060), (s * .50 + .012, 1.878, .095), (s * .50 - .012, 1.878, .095)], WOOD)
    p.mat = 'brass'
    for k, x in enumerate((-.38, -.19, 0, .19, .38)):
        if k == 3:  # this one was torn out
            p.mat = 'walnut'; p.face([(x + a, 1.80 + b, .0248) for a, b in ((-.020, -.006), (-.004, -.022), (.018, -.012), (.022, .010), (.002, .020), (-.016, .012))], RAW * .9, False); p.mat = 'brass'; continue
        p.pipe([(x, 1.80, .024), (x, 1.795, .075), (x, 1.815, .112)], lambda t: .010 - .002 * t, GOLD * .85, 5)
        p.globe(x, 1.822, .115, .018, GOLD * 1.1, 6, 3)
    p.mat = 'walnut'
    felt = rgb('#1d1a1b')
    with p.stand(-.38, 1.795, .122, (72, 0, 6)):  # a bowler hat, its hollow against the wall
        p.turn([(.104, -.012, .7), (.150, -.010, 1.2), (.151, .000, 1.7), (.100, .003, .8), (.099, .040, 1.1), (.094, .092, 1.2), (.066, .128, 1.6), (0, .140, 1.9)], felt * 1.6, 11)
        p.turn([(.1025, .004, .8), (.1030, .034, 1.2)], WINE * .9, 11)
    # the scarf: hung over its peg by the middle, one end much longer than the other, as if it had been pulled
    for x0, long, seed_, over in ((-.030, 1.02, 0, .118), (.034, .52, 3, .098)):
        rows, n = [], 7
        for j in range(n + 1):
            t = j / n; w = .034 + .042 * min(1, t * 2.2); y = 1.832 - long * t
            rows.append([(x0 + (i / 3 - .5) * 2 * w + .012 * math.sin(5 * t + seed_), y - .006 * (i % 2), over - .050 * min(1, t * 3) * min(1, max(0, (y - 1.40) / .08)) + .018 * math.cos(i * 2.6 + seed_) * min(1, t * 3)) for i in range(4)])
        p.grid(rows[::-1], lambda j, i: rgb('#5b6a58') * (.55 if i % 2 else 1.25) * (1.5 if (n - j) in (n - 1, n - 3) else 1) * (.8 + .4 * j / n))
        for i in range(4):  # fringe
            a, b, c = rows[-1][i]; p.face([(a - .008, b, c), (a + .003 * i - .004, b - .055, c + .002), (a + .008, b, c)], rgb('#8a8a70'), False)
    return p.done(.3, .25)


def picture_turned():
    """A picture that somebody took down and stood on the floor, its face to the wall. Above it the nail, the cord, and the dust round the place where it hung."""
    p = Kit('picture_turned', 62)
    w, h, lean = 1.06, .80, 12.0
    with p.moved((0, 0, .285), (-lean, 0, 0)):  # leaning back: the third axis comes out of the canvas's back
        p.mat = 'brass'
        for s in (-1, 1): p.face([(s * w / 2, .004, -.052), (s * w / 2, .004, 0), (s * w / 2, h, 0), (s * w / 2, h, -.052)][::-s], GOLD * .7)
        p.face([(-w / 2, h, 0), (w / 2, h, 0), (w / 2, h, -.052), (-w / 2, h, -.052)], GOLD * .9)
        p.mat = 'walnut'
        for k, (x0, x1, y0, y1) in enumerate(((-w / 2, -w / 2 + .085, .004, h), (w / 2 - .085, w / 2, .004, h), (-w / 2 + .085, w / 2 - .085, .004, .089), (-w / 2 + .085, w / 2 - .085, h - .085, h))):  # the raw back of the frame
            lumber(p, cuts(x0, x1, 5) if x1 - x0 > .5 else (x0, x1), (y0, y1) if x1 - x0 > .5 else cuts(y0, y1, 4), 0, RAW * .36, 20 + k)
        a, b, c = w / 2 - .085, .089, h - .085
        stain = lambda x, y: LINEN * (.52 + .5 * fuzz(x * 4, y * 5, 3)) * (.7 if y < .22 else 1)
        xs, ys = cuts(-a, a, 5), cuts(b, c, 4)
        p.grid([[(x, y, -.022) for x in xs] for y in ys], lambda j, i: stain(xs[i], ys[j]) * (.55 if i in (0, 5) or j in (0, 4) else 1))
        for q in ([(-a, b, 0), (a, b, 0), (a, b, -.022), (-a, b, -.022)], [(-a, c, -.022), (a, c, -.022), (a, c, 0), (-a, c, 0)]): p.face(q[::-1], RAW * .25)
        p.block(.055, c - b, .016, .02, (b + c) / 2, -.012, RAW * .42, 'BTD')  # stretcher
        for x, y, s in ((-a + .02, b + .02, 1), (a - .02, b + .02, -1), (-a + .02, c - .02, 1), (a - .02, c - .02, -1)): p.face([(x, y, -.018), (x + s * .05, y, -.018), (x, y + (.05 if y < .4 else -.05), -.018)][:: s if y < .4 else -s], RAW * .8, False)
        p.pipe([(-a - .03, .57, .004), (-.2, .50, .012), (.18, .505, .012), (a + .03, .57, .004)], .0045, IRON * 1.8, 3)
        for s in (-1, 1): p.stud(s * (a + .03), .57, 0, .013, IRON * 2.4, 1)
        # what the painter left on the back: a thumb, in black
        p.face([(.16 + .020 * math.cos(q), .27 + .029 * math.sin(q), -.0212) for q in (k / 7 * math.tau for k in range(7))], BLACK, False)
    # on the wall: a border of old dust, wider at the top, and a nail
    y0, y1, W_ = 1.78, 2.58, .53
    dust = rgb('#2b211b')
    for x0, x1, a, b in ((-W_ - .02, W_ + .02, y1, y1 + .035), (-W_ - .012, W_ + .012, y0 - .010, y0), (-W_ - .016, -W_, y0, y1), (W_, W_ + .016, y0, y1)): quad(p, x0, x1, a, b, .0025, dust * .7, False)
    for k in range(7):  # it runs down where the frame kept the damp
        x = -.46 + k * .15 + .03 * math.sin(k * 2.2); long = .10 + .12 * ((k * .618) % 1); p.face([(x, y0 - .01 - long, .0025), (x + .010, y0 - .01, .0025), (x - .010, y0 - .01, .0025)], dust, False)
    with p.moved((.015, 2.72, 0), (0, 0, -16)): p.pipe([(0, 0, .002), (0, .010, .045)], .006, IRON * 2.2, 5)
    p.pipe([(.012, 2.735, .030), (.040, 2.66, .016), (.030, 2.56, .010), (.055, 2.44, .010), (.048, 2.33, .012)], .0045, rgb('#6a5a3c'), 3)
    return p.done(.35, .25)


def paper_torn():
    """The wallpaper has let go of the wall and hangs over, back outward. In the bare plaster somebody bored a hole at the height of an eye."""
    p = Kit('paper_torn', 63)
    edge = [(-.33, 1.36), (.35, 1.36), (.39, 1.80), (.34, 2.20), (.42, 2.62), (.33, 3.02), (.18, 3.30), (.10, 3.62), (-.02, 3.36), (-.16, 3.12), (-.33, 2.96), (-.38, 2.50), (-.31, 2.10), (-.37, 1.74)]
    ys = (1.36, 1.55, 1.80, 2.05, 2.30, 2.62, 2.96, 3.30, 3.62)
    left, right = [(b, a) for a, b in edge[13:6:-1]], [(b, a) for a, b in edge[1:8]]
    side = lambda pts, y: float(np.interp(y, *zip(*sorted(pts))))
    xs = lambda y: [side(left, y) + (side(right, y) - side(left, y)) * i / 5 for i in range(6)]
    glue = lambda x, y: PLASTER * (1.0 + .75 * fuzz(x * 5, y * 3.1, 8)) * (.72 + .2 * math.sin(y * 9 + x * 3))
    grid_ = [[(x, y, .004) for x in xs(y)] for y in ys]
    p.grid(grid_, lambda j, i: glue(*grid_[j][i][:2]) * (.5 if i in (0, 5) else 1), False)
    for a, b in zip(edge[1:], edge[2:]):  # the torn rim of the paper that stayed, white where it split
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized() * .013
        p.face([(a[0], a[1], .0065), (a[0] + d.y, a[1] - d.x, .0065), (b[0] + d.y, b[1] - d.x, .0065), (b[0], b[1], .0065)][::-1], CREAM * (.9 + .5 * fuzz(a[0] * 9, a[1] * 7)), False)
    hx, hy = -.13, 1.70  # hidden by the paper until you stand close
    hy = 2.13
    p.face([(hx + .026 * math.cos(q), hy + .026 * math.sin(q), .0062) for q in (k / 9 * math.tau for k in range(9))], PLASTER * 1.6, False); p.face([(hx + .014 * math.cos(q), hy + .014 * math.sin(q), .0072) for q in (k / 8 * math.tau for k in range(8))], BLACK * .1, False)
    for (a, b), (c, d) in zip(((.05, 3.2), (.02, 2.9), (.10, 2.7), (.06, 2.45)), ((.02, 2.9), (.10, 2.7), (.06, 2.45), (.12, 2.2))): p.face([(a, b, .0066), (c - .004, d, .0066), (c + .004, d, .0066)], HOLLOW, False)
    # the hanging sheet: it leaves the wall at 1.5, swells out, breaks over and hangs down past the rail with a curl
    path = [(1.50, .006), (1.72, .030), (1.90, .085), (1.985, .150), (1.975, .205), (1.86, .235), (1.62, .228), (1.36, .205), (1.16, .190), (1.05, .205), (1.02, .240), (1.05, .265)]
    n, rows = 6, []
    wide = (.66, .68, .66, .62, .60, .57, .55, .47, .36, .27, .20, .12)
    for j, ((y, z), w) in enumerate(zip(path, wide)):
        t = j / (len(path) - 1); slant = min(1, j / 3)
        rows.append([(.02 + .16 * max(0, t - .35) + (i / n - .5) * w + .012 * math.sin(j * 2.3 + i), y + .15 * (i / n - .5) * slant, z + (.020 * math.sin(i * 1.9 + t * 3) + .05 * (i / n - .5)) * slant) for i in range(n + 1)])
    back = lambda j, i: CREAM * (.70 + .7 * fuzz(i * .9, j * .7, 5)) * (.55 if i in (0, n) else 1) * (.8 + .5 * (j in (3, 4)))
    under = lambda j, i: rgb('#3b2a22') * (.7 + .5 * (i % 2)) * (.6 + .5 * (j in (0, 11)))  # its printed side lies in its own shadow: no colour, so that it suits every wallpaper
    p.grid(rows, under, True, False); p.grid(rows, back, True, True)
    return p.done(.35, .3)


def plaster_hole():
    """Fits into one field of the ceiling: the plaster has come down, the laths show, and behind them it is dark. A strip hangs on by its horsehair."""
    p = Kit('plaster_hole', 66)
    with p.moved((0, 4.80, 0), (90, 0, 0)):  # third axis points down; the plaster lies at .010
        n = 11
        rim = [((.30 + .20 * ((k * .618) % 1)) * 1.25 * math.cos(k / n * math.tau), (.30 + .20 * ((k * .618) % 1)) * math.sin(k / n * math.tau)) for k in range(n)]
        out = [(u * 1.10 + .02 * math.sin(k * 3), v * 1.12 + .02 * math.cos(k * 5)) for k, (u, v) in enumerate(rim)]
        p.face([(u, v, .0125) for u, v in rim], BLACK * .3, False)
        a = p.add([(u, v, .0125) for u, v in out], [PLASTER * .75] * n, False); b = p.add([(u, v, .027) for u, v in rim], [PLASTER * (1.7 if k % 2 else 1.2) for k in range(n)], False)
        for k in range(n): q = (k + 1) % n; p.tie((a + k, a + q, b + q, b + k))
        for k in range(7):  # laths, one of them broken
            v = -.33 + k * .098; at = []
            for (a0, b0), (a1, b1) in zip(rim, rim[1:] + rim[:1]):
                if (b0 - v - .018) * (b1 - v - .018) < 0: at.append(a0 + (a1 - a0) * (v + .018 - b0) / (b1 - b0))
            if len(at) < 2: continue
            left_, right_ = min(at) - .012, max(at) + .012
            for u0, u1, sag in (((left_, right_, 0),) if k != 3 else ((left_, -.05, .06), (.12, right_, 0))):
                p.face([(u0, v, .0145), (u1, v + .006, .0145 + sag), (u1 - .012, v + .040, .0145 + sag), (u0, v + .036, .0145)], RAW * (.40 + .16 * ((k * .618) % 1)), False)
        for (x, y, turn, long) in ((.44, .10, 12, .30), (-.40, -.20, 205, .34), (-.10, .40, 100, .22)):  # cracks that run on from it
            u, v = math.cos(math.radians(turn)), math.sin(math.radians(turn)); path = [(x + u * long * t - v * o, y + v * long * t + u * o) for t, o in ((0, 0), (.35, .04), (.65, -.02), (1, .03))]
            for (c, d), (e, g), w0, w1 in zip(path, path[1:], (.009, .007, .005), (.007, .005, .001)): p.face([(c + v * w0, d - u * w0, .013), (e + v * w1, g - u * w1, .013), (e - v * w1, g + u * w1, .013), (c - v * w0, d + u * w0, .013)], HOLLOW, False)
        with p.moved((-.30, .10, .02), (0, -58, 12)):  # the last piece, hanging by a corner
            piece = [(0, -.06), (.17, -.10), (.27, -.02), (.22, .09), (.05, .10)]
            p.sweep(piece, [(0, 0, .8), (.004, .016, .9)], PLASTER * 1.1, cap=1.2); p.face([(u, v, 0) for u, v in piece[::-1]], PLASTER * .6)
        for k in range(4): p.pipe([(-.05 + k * .06, .02 - .05 * (k % 2), .015), (-.045 + k * .06, .03 - .05 * (k % 2), .06), (-.06 + k * .065, .02, .10 + .03 * (k % 3))], .0022, IRON * 2, 3)
    return p.done(.3, .3)


def gas_bracket():
    """A dead gas lamp: its glass broken off, the wall black above it."""
    p = Kit('gas_bracket', 64)
    soot = rgb('#15100e')
    # thin tongues of soot, longest over the flame: the wall shows between them, whatever its colour is
    for k in range(13):
        u = (k - 6) / 6; x = .014 + .115 * u + .010 * math.sin(k * 2.3); y = 2.60 + .10 * abs(u) + .03 * math.sin(k * 1.7)
        long = .16 + .62 * math.exp(-(u / .42) ** 2) * (.75 + .25 * math.sin(k * 2.9)); wide = .0075 + .008 * math.exp(-(u / .5) ** 2); lean = .05 * u
        p.face([(x, y, .0025), (x + wide, y + .22 * long, .0025), (x + wide * .5 + lean * .6, y + .62 * long, .0025), (x + lean, y + long, .0025), (x - wide * .6 + lean * .5, y + .55 * long, .0025), (x - wide, y + .25 * long, .0025)], soot * (1.0 + .5 * (k % 2)), False)
    p.mat = 'brass'
    p.sweep(oval(.17, .30, 10, 0, 2.30), [(0, 0), (0, .012, .8), (-.012, .022, 1.5), (-.030, .018, .7), (-.044, .026, 1.4)], GOLD * .7, cap=1.0)
    with p.moved((0, 2.30, .02)): p.turn([(.030, 0), (.034, .012, 1.4), (.018, .024, .8), (.016, .05)], GOLD * .8, 8)
    arm = curve([(0, 2.30, .06), (0, 2.235, .13), (.005, 2.25, .215), (.012, 2.34, .245), (.014, 2.43, .245)], 3)
    p.pipe(arm, .011, GOLD * .8, 6)
    p.pipe(spiral(0, 2.30, .045, 1, -1, 1.1, 8, .10), .006, GOLD, 3)
    with p.stand(.014, 2.43, .245, (4, 0, -5)):
        p.turn([(.012, 0), (.020, .008, 1.3), (.012, .018, .8), (.045, .035, 1.1), (.050, .044, 1.6), (.030, .040, .6), (.010, .042, .5), (.009, .085, 1.2), (0, .088, .6)], GOLD * .8, 9)
        p.mat = 'walnut'
        glass = rgb('#8a8576'); n = 9  # what is left of the shade: a crown of splinters
        low = [(.040 * math.cos(k / n * math.tau), .040 * math.sin(k / n * math.tau), .040) for k in range(n)]
        high = [((.058 + .010 * (k % 2)) * math.cos(k / n * math.tau), (.058 + .010 * (k % 2)) * math.sin(k / n * math.tau), (.075, .135, .070, .050, .110, .060, .165, .085, .058)[k]) for k in range(n)]
        for flip in (1, -1):
            for k in range(n): q = (k + 1) % n; p.face([low[k], low[q], high[q], high[k]][::flip], [glass * .5, glass * .5, glass * 1.5, glass * 1.5][::flip], False)
        p.mat = 'brass'
    with p.moved((.014, 2.365, .247)): p.pipe([(-.030, 0, 0), (.030, 0, 0)], .005, GOLD, 4); p.globe(.034, 0, 0, .010, GOLD * 1.2, 5, 3); p.globe(-.034, 0, 0, .010, GOLD * 1.2, 5, 3)
    p.mat = 'walnut'
    return p.done(.25, .3)


def hatch():
    """The way up to the loft, between two beams. It does not shut any more, and its cord still swings a little lower than you like."""
    p = Kit('hatch', 65)
    w, y0 = 1.10, 4.635
    with p.moved((0, 4.80, 0), (90, 0, 0)):  # third axis points down; the plane of the ceiling is 0
        d = 4.80 - y0
        with p.of(1): p.sweep(rect(w, w), [(0, 0), (0, d - .030, .9), (-.012, d - .010, 1.5), (-.050, d, 1.3), (-.095, d - .010, 1.1), (-.110, d - .030, 1.6), (-.110, .110, .5)], WOOD * .95)
        a = w / 2 - .110
        p.face([(-a, -a, .112), (a, -a, .112), (a, a, .112), (-a, a, .112)], BLACK * .1, False)
        with p.moved((-a + .006, 0, d - .035), (0, -9, 0)):  # the lid, on its hinges at the left; the right side has come down
            t = 2 * a - .02
            for k in range(4):  # four boards
                y = -a + .012 + (2 * a - .024) * k / 4
                lumber(p, cuts(0, t, 4), (y + .003, y + (2 * a - .024) / 4 - .003), .022, WOOD * (1.02 + .12 * (k % 2)), 10 + k)
            p.face([(t, -a + .01, 0), (t, a - .01, 0), (t, a - .01, .022), (t, -a + .01, .022)], WOOD * 1.5)
            for q in (-1, 1): p.face([(0, q * (a - .012), 0), (t, q * (a - .012), 0), (t, q * (a - .012), .022), (0, q * (a - .012), .022)][::-q], WOOD * .7)
            for x in (.16, t - .16): p.block(.085, 2 * a - .06, .020, x, 0, .032, WOOD * .8, 'B')
            for x in (.16, t - .16):
                for y in (-.36, -.12, .12, .36): p.stud(x, y, .042, .011, IRON * 2.2, .5)
            for k in range(4):  # marks of nails, from above
                p.face([(t - .02 - .24 - .03 * k, -.10 + k * .035, .0232), (t - .012, -.115 + k * .040, .0232), (t - .012, -.107 + k * .040, .0232)], RAW * 1.1, False)
            p.mat = 'brass'
            for y in (-.3, .3): p.block(.12, .05, .006, .055, y, .045, GOLD * .6, 'B')
            with p.moved((t - .07, 0, .030)): p.turn([(.030, 0), (.026, .010, 1.4), (.010, .016, 1.0)], GOLD, 7)
            p.mat = 'walnut'
    x1, y1 = -w / 2 + .116 + .81 * math.cos(math.radians(9)), 4.67 - .81 * math.sin(math.radians(9)) - .045
    cord = [(x1, y1, 0), (x1 + .010, y1 - .35, .006), (x1 + .004, y1 - .75, .002), (x1 + .012, y1 - 1.10, .006)]
    p.pipe(cord, .006, rgb('#8a7a58'), 4)
    p.mat = 'brass'
    ring = [(x1 + .012 + .034 * math.sin(q), y1 - 1.135 - .034 * math.cos(q) + .0, .006) for q in (k / 9 * math.tau for k in range(9))]; p.pipe(ring + ring[:2], .006, GOLD, 4)
    p.mat = 'walnut'
    return p.done(.35, .2)


# ---------------------------------------------------------------- pictures
def framed(name, seed, w, h, y, gilt=True, crooked=0):
    """A moulded frame with leaves at the corners; hands back the piece and the frame of its canvas (origin in the middle)."""
    p = Kit(name, seed)
    p.at = p.at @ Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(crooked), 4, 'Z')
    p.mat = 'brass' if gilt else 'walnut'
    tone = GOLD * .62 if gilt else DARK * 1.5
    p.sweep(rect(w, h), [(0, 0), (0, .030, .7), (-.012, .050, 1.4), (-.032, .054, 1.6), (-.046, .036, .7), (-.066, .034, .9), (-.080, .046, 1.6), (-.092, .042, 1.3), (-.106, .012, .5)], tone)
    for sx in (-1, 1):
        for sy in (-1, 1):
            with p.moved((sx * (w / 2 - .052), sy * (h / 2 - .052), .036)):
                p.sweep([(.066 * (1 - .30 * math.cos(4 * a)) * math.cos(a), .066 * (1 - .30 * math.cos(4 * a)) * math.sin(a)) for a in ((k + .5) / 12 * math.tau for k in range(12))], [(0, 0), (-.016, .028, 1.5)], tone * 1.15, cap=1.1)
    with p.moved((0, h / 2 - .035, .040)): shell(p, 0, -.02, 0, .085, tone * 1.2, 5)
    p.mat = 'walnut'
    return p, w - .20, h - .20


def lay(p, pts, z, tone): p.face([(x, y, z) for x, y in pts], tone, False)


def picture_a():
    """The hotel in a storm; one window is lit."""
    p, w, h = framed('picture_a', 51, 1.6, 1.15, 2.55)
    W, H, Z = w / 2, h / 2, .013
    def sky(u, v):
        x, y = u * 2 - 1, v * 2 - 1
        swirl = math.sin(7 * math.hypot(x - .35, (y - .45) * .8) + 3 * math.atan2(y - .45, x - .35)) * .5 + .5
        tone = blend(rgb('#16222b'), rgb('#59707a'), swirl * .75 * (.4 + .6 * v) + .25 * fuzz(x * 4, y * 5))
        return blend(tone, rgb('#8c8a63'), 1.2 * math.exp(-((x - .1) ** 2 * 3 + (y + .25) ** 2 * 14)))
    sheet(p, -W, W, -H, H, Z, 16, 10, sky)
    bolt = [(.26, .47), (.19, .35), (.25, .32), (.17, .22), (.225, .195), (.19, .10)]
    for (a, b), (c, d) in zip(bolt, bolt[1:]): lay(p, [(a, b), (c, d), (c + .012, d + .01), (a + .015, b)], Z + .001, rgb('#e8e6c0'))
    lay(p, [(-W, -.17), (-.45, -.12), (-.1, -.05), (.3, -.07), (W, -.20), (W, -H), (-W, -H)][::-1], Z + .002, rgb('#1c2218'))
    lay(p, [(-W, -.30), (-.3, -.24), (.2, -.30), (W, -.26), (W, -H), (-W, -H)][::-1], Z + .003, rgb('#11160f'))
    lay(p, [(-.06, -H), (.16, -H), (.06, -.27), (.045, -.10), (.005, -.10), (-.03, -.27)], Z + .004, rgb('#6d6448'))
    wall_, roof = rgb('#35302e'), rgb('#1a1c22')
    def body(x, y, w_, h_, tall, z=.012):  # wall in relief under a pointed roof
        p.sweep(rect(w_, h_, x, y + h_ / 2), [(0, Z), (0, Z + z, .7), (-.004, Z + z + .003, 1.4)], wall_, cap=1.1)
        p.sweep([(x - w_ / 2 - .015, y + h_ - .004), (x + w_ / 2 + .015, y + h_ - .004), (x + w_ * .22, y + h_ + tall), (x - w_ * .22, y + h_ + tall)], [(0, Z + z - .004), (-.006, Z + z + .008, 1.8)], roof, cap=1.2)
    body(-.22, -.10, .30, .20, .07); body(.27, -.10, .30, .20, .07)
    body(-.38, -.11, .11, .30, .15, .017); body(.43, -.11, .11, .30, .15, .017); body(.025, -.10, .17, .34, .16, .020)
    for x in (-.28, -.14, .20, .34): p.block(.022, .07, .010, x, .19, Z + .012, wall_, 'BD')
    for x0, n, y0, m, z in ((-.325, 4, -.055, 3, .0155), (.165, 4, -.055, 3, .0155), (-.404, 2, -.06, 4, .0205), (.406, 2, -.06, 4, .0205), (-.030, 3, .0, 4, .0235)):
        for i in range(n):
            for j in range(m):
                lit = x0 == -.030 and (i, j) == (1, 3)
                a, b = x0 + i * (.060 if n > 2 else .048) * (1 if n != 3 else .92), y0 + j * .056
                quad(p, a - .010, a + .010, b - .015, b + .015, Z + z + .001, rgb('#e9b552') if lit else BLACK * 1.5, False)
    quad(p, .002, .048, -.10, -.045, Z + .0245, rgb('#a56a2c'), False)
    def tree(x, y, s, way):
        for a, b, c, d, t in ((0, 0, .02, .22, .014), (.02, .20, .10, .34, .008), (.02, .16, -.06, .27, .008), (.06, .27, .16, .30, .005), (-.03, .235, -.02, .33, .005), (.02, .21, .03, .37, .006)):
            lay(p, [(x + way * a * s - t * s, y + b * s), (x + way * a * s + t * s, y + b * s), (x + way * c * s + t * s * .3, y + d * s), (x + way * c * s - t * s * .3, y + d * s)], Z + .024, BLACK * 1.2)
    tree(-.57, -.30, 1.15, 1); tree(.60, -.28, .95, -1)
    return p.done(.12, .5, dirt=.5)


def picture_b():
    """A family sits for its portrait. The painter left out the faces."""
    p, w, h = framed('picture_b', 52, 1.08, 1.36, 2.52)
    W, H, Z = w / 2, h / 2, .013
    sheet(p, -W, W, -H, H, Z, 8, 10, lambda u, v: blend(rgb('#5a4a30'), rgb('#201a14'), 1.3 * math.hypot(u - .45, (v - .6) * .8) + .35 * fuzz(u * 5, v * 6, 3)))
    lay(p, [(-W, H), (-W, -H + .1), (-W + .09, -H + .12), (-W + .13, .1), (-W + .05, H)][::1], Z + .001, WINE * .55)
    def person(x, y, s, coat, shirt, hair, z, long=False):
        base = -H + .002
        a = [(x - .19 * s, base), (x + .19 * s, base), (x + .185 * s, y - .16 * s), (x + .13 * s, y - .06 * s), (x + .04 * s, y - .015 * s), (x - .04 * s, y - .015 * s), (x - .13 * s, y - .06 * s), (x - .185 * s, y - .16 * s)]
        p.sweep(a, [(0, z), (-.012 * s, z + .010, .7), (-.035 * s, z + .015, 1.3)], coat, cap=1.05)
        t = z + .0155
        lay(p, [(x - .035 * s, y - .02 * s), (x, y - .20 * s), (x + .035 * s, y - .02 * s)], t, shirt)
        for q in (-1, 1): lay(p, [(x + q * .035 * s, y - .02 * s), (x + q * .075 * s, y - .06 * s), (x + q * .012 * s, y - .24 * s), (x, y - .20 * s)][::-q], t + .0008, coat * 1.8)
        p.stud(x, y - .055 * s, t, .018 * s, shirt * .25 if not long else GOLD, .5, .010)
        for q in (-1, 1): lay(p, [(x + q * .125 * s, y - .16 * s), (x + q * .132 * s, y - .16 * s), (x + q * .150 * s, base), (x + q * .140 * s, base)][::q], t, coat * .35)
        c = y + .075 * s
        if long: p.sweep(oval(.205 * s, .27 * s, 9, x, c + .005 * s), [(0, z + .006), (-.015 * s, z + .013, 1.4)], hair, cap=1)
        else: p.sweep(oval(.165 * s, .20 * s, 8, x, c + .025 * s), [(0, z + .006), (-.012 * s, z + .013, 1.4)], hair, cap=1)
        p.sweep(oval(.125 * s, .17 * s, 10, x, c - .004 * s), [(0, z + .013), (-.012 * s, z + .021, 1.0), (-.032 * s, z + .025, 1.15)], SKIN, cap=1.22)
    person(.17, .27, 1.10, rgb('#1f2022'), CREAM, rgb('#2b1d14'), Z + .002)
    person(-.20, .13, 1.0, rgb('#3b2030'), CREAM * .8, rgb('#57351d'), Z + .008, True)
    person(.20, -.20, .74, rgb('#2b3a2c'), CREAM, rgb('#6a4a24'), Z + .020)
    person(-.10, -.27, .66, LINEN * .75, LINEN, rgb('#241712'), Z + .024, True)
    # The father's hand on the boy's shoulder has one finger too many.
    for k in range(6): p.pipe([(.262 + k * .0135, -.232 - .004 * abs(k - 2.5), Z + .040), (.262 + k * .0150, -.285 - .010 * (2.5 - abs(k - 2.5)), Z + .041)], .0062, SKIN * 1.1, 3)
    for k, (x, y) in enumerate(((-.135, -.20), (-.125, -.235), (-.145, -.215))): lay(p, [(x, y + .03), (x + .08, y - .012), (x + .082, y - .009), (x + .002, y + .034)][::1], Z + .0508, BLACK)
    return p.done(.10, .5, dirt=.5)


def picture_c():
    """A quiet lake, a drifting boat, and a hand."""
    p, w, h = framed('picture_c', 53, 1.36, 1.0, 2.55, gilt=False)
    W, H, Z = w / 2, h / 2, .013
    far = .06
    sheet(p, -W, W, far, H, Z, 12, 5, lambda u, v: blend(rgb('#8a5a3c'), rgb('#23303e'), v * 1.25 + .25 * fuzz(u * 5, v * 3, 1)) * (1 + .6 * math.exp(-((u - .7) ** 2 * 30 + (v - .62) ** 2 * 8))))
    def water(u, v):
        glint = math.exp(-((u - .7) ** 2 * 60)) * (.6 + .4 * math.sin(v * 40))
        return blend(rgb('#0e1a20'), rgb('#4a4238'), v ** 2 * .9 + .2 * fuzz(u * 3, v * 14, 5)) + rgb('#7d7a60') * .45 * max(0, glint)
    sheet(p, -W, W, -H, far, Z, 12, 9, water)
    lay(p, oval(.105, .105, 12, .235, .27), Z + .001, rgb('#d9d2ae'))
    for pts, tone in (([(-W, far), (-.42, .24), (-.30, .15), (-.18, .21), (.02, far)], '#22303a'), ([(.0, far), (.2, .13), (.36, .11), (.48, .20), (W, .10), (W, far)], '#1b2730')): lay(p, [(x, y) for x, y in pts][::-1], Z + .0015, rgb(tone))
    for x, s in ((-.53, 1.3), (-.45, .9), (-.38, 1.1), (.50, 1.2), (.43, .8)): p.sweep([(x - .035 * s, far - .015), (x + .035 * s, far - .015), (x, far + .15 * s)], [(0, Z + .002), (-.006, Z + .010, 1.5)], rgb('#121c18'), cap=1)
    for k in range(7):
        x, y, long = rng.uniform(-.45, .35), -.05 - k * .045, rng.uniform(.10, .26)
        lay(p, [(x, y), (x + long / 2, y - .005), (x + long, y), (x + long / 2, y + .004)], Z + .001, rgb('#5f6a66') * rng.uniform(.5, 1))
    # empty rowing boat
    p.sweep([(-.40, -.02), (-.35, -.055), (-.20, -.055), (-.14, -.012)], [(0, Z + .001), (-.004, Z + .014, 1.5)], rgb('#4d2f1d'), cap=1.1)
    lay(p, [(-.39, -.02), (-.27, -.030), (-.15, -.013), (-.27, -.012)], Z + .0155, BLACK)
    lay(p, [(-.19, -.02), (-.185, -.02), (-.06, -.075), (-.065, -.08)][::-1], Z + .016, RAW)
    # rings on the water and the hand reaching out of them
    hx, hy = .14, -.22
    for a, b in ((.40, .10), (.27, .066), (.155, .036)): p.sweep(oval(a, b, 14, hx, hy), [(0, Z + .001), (-.004, Z + .005, 1.5), (-.008, Z + .001, .6)], rgb('#75807a'))
    flesh = rgb('#97a08c')
    p.pipe([(hx - .012, hy - .01, Z + .004), (hx - .006, hy + .07, Z + .014), (hx + .004, hy + .12, Z + .018)], lambda t: .024 + .006 * t, flesh * .8, 6)
    p.pipe([(hx + .001, hy + .10, Z + .016), (hx + .005, hy + .14, Z + .020), (hx + .008, hy + .175, Z + .018)], lambda t: .030 + .010 * math.sin(PI * t), flesh, 6)
    for k, (dx, bend, long) in enumerate(((-.030, -.030, .085), (-.010, -.012, .105), (.012, .006, .100), (.033, .026, .080))):
        x, y = hx + .006 + dx, hy + .165; p.pipe([(x, y, Z + .020), (x + bend * .5, y + long * .55, Z + .030), (x + bend * .7, y + long, Z + .036)], lambda t: .0105 * (1 - .45 * t), flesh * 1.15, 4)
    p.pipe([(hx - .025, hy + .12, Z + .018), (hx - .062, hy + .155, Z + .026), (hx - .070, hy + .20, Z + .030)], lambda t: .012 * (1 - .4 * t), flesh * 1.1, 4)
    return p.done(.10, .5, dirt=.5)


def picture_d():
    """A fox in a guest's coat, with somebody's room key."""
    p, w, h = framed('picture_d', 54, .92, 1.22, 2.55, crooked=-2.5)
    W, H, Z = w / 2, h / 2, .013
    sheet(p, -W, W, -H, H, Z, 7, 9, lambda u, v: blend(rgb('#3f5340'), rgb('#141a16'), 1.35 * math.hypot(u - .5, (v - .62) * .9) + .3 * fuzz(u * 4, v * 5, 7)))
    coat, fur, white = rgb('#5b1d22'), rgb('#a4501f'), rgb('#cdb893')
    p.sweep([(-.34, -H), (.34, -H), (.335, -.20), (.25, -.075), (.10, -.02), (-.10, -.02), (-.25, -.075), (-.335, -.20)], [(0, Z + .001), (-.015, Z + .014, .7), (-.05, Z + .022, 1.2)], coat, cap=1.05)
    f = Z + .0225
    lay(p, [(-.075, -.03), (0, -.36), (.075, -.03)], f, white); lay(p, [(-.07, -.17), (0, -.42), (.07, -.17), (.05, -H), (-.05, -H)][::1], f - .0004, rgb('#2f3a26'))
    for s in (-1, 1):
        p.sweep([(s * a, b) for a, b in ((.080, -.03), (.165, -.10), (.145, -.17), (.175, -.19), (.03, -.42), (.012, -.40))][::-s], [(0, f), (-.006, f + .010, 1.6)], coat * 1.4, cap=1.1)
        p.sweep([(s * a, b) for a, b in ((0, -.085), (.075, -.055), (.080, -.125))][::-s], [(0, f + .002), (-.008, f + .016, 1.4)], BLACK * 3, cap=1.5)
    p.mat = 'brass'
    for y in (-.445, -.385): p.stud(.045, y, f, .013, GOLD, .7)
    p.mat = 'walnut'
    # head: cheeks of white fur, a long muzzle in relief, ears up
    z = Z + .020
    for s in (-1, 1):
        p.sweep([(s * a, b) for a, b in ((.045, .27), (.165, .22), (.150, .43))][::s], [(0, z - .006), (-.010, z + .010, 1.3)], fur, cap=1.0); lay(p, [(s * a, b) for a, b in ((.080, .275), (.140, .245), (.140, .370))][::s], z + .0105, BLACK * 2)
    def face_(pts, tone): p.face([(x, y, zz) for x, y, zz in pts], tone, False)
    for s in (-1, 1):
        w_ = lambda pts, tone: face_([(s * x, y, zz) for x, y, zz in pts][::s], tone)
        w_([(0, .30, z + .020), (0, .16, z + .050), (.060, .15, z + .034), (.150, .255, z + .008), (.075, .305, z + .012)], fur * 1.15)
        w_([(.150, .255, z + .008), (.060, .15, z + .034), (.045, .06, z + .040), (.185, .125, z + .004)], fur * .85)
        w_([(.185, .125, z + .004), (.045, .06, z + .040), (.020, .0, z + .046), (.10, .015, z + .006)], white)
        w_([(0, .16, z + .050), (0, .045, z + .072), (.026, .04, z + .062), (.060, .15, z + .034)], fur * 1.4)
        w_([(.026, .04, z + .062), (0, -.005, z + .060), (.020, 0, z + .046), (.045, .06, z + .040), (.060, .15, z + .034)], white * 1.1)
        w_([(.050, .172, z + .040), (.082, .190, z + .031), (.100, .183, z + .026), (.078, .168, z + .034)][::-1], BLACK); w_([(.066, .176, z + .0375), (.076, .186, z + .0350), (.086, .180, z + .0330), (.076, .171, z + .0360)][::-1], rgb('#e0b040'))
    p.stud(0, .045, z + .068, .020, BLACK * 2, .6)
    # the key it holds up in a black paw
    p.pipe([(-.30, -H, z + .010), (-.245, -.40, z + .022), (-.205, -.30, z + .026)], lambda t: .052 - .018 * t, coat * 1.3, 6)
    p.pipe([(-.215, -.32, z + .026), (-.195, -.265, z + .032), (-.175, -.245, z + .034)], .030, BLACK * 3, 6); p.globe(-.172, -.240, z + .034, .032, BLACK * 3, 6, 3)
    p.mat = 'brass'
    ring = [(-.165 + .026 * math.cos(a), -.19 + .026 * math.sin(a), z + .055) for a in (k / 8 * math.tau for k in range(8))]; p.pipe(ring + ring[:2], .006, GOLD, 3)
    p.pipe([(-.165, -.215, z + .055), (-.165, -.33, z + .058)], .006, GOLD, 3); p.block(.030, .024, .006, -.150, -.318, z + .058, GOLD, 'B')
    return p.done(.10, .5, dirt=.5)


# ---------------------------------------------------------------- wrecks, niche
def chandelier_fallen():
    p = Kit('chandelier_fallen', 61)
    p.mat = 'brass'
    G = GOLD * .75
    arms = []
    p.at = p.at @ Matrix.Translation((0, 0, .80))
    with p.stand(0, .185, 0, (17, 25, 0)):
        p.turn([(0, -.15, .7), (.020, -.13, 1.3), (.030, -.10), (.075, -.06, 1.2), (.090, -.01, 1.4), (.060, .035), (.035, .07, .8), (.062, .13, 1.2), (.070, .20, 1.3), (.026, .29, .9), (.045, .33, 1.5), (0, .40, 1.3)], G, 9)
        for k in range(8):
            a = k / 8 * math.tau + .2; u, v = math.cos(a), math.sin(a)
            reach, drop = (.60, 0) if k not in (1, 5) else (.42, -.05)
            low = -.10 - .11 * math.sin(a - .4)  # bent flat where they hit the floor
            path = curve([(u * .07, v * .07, 0), (u * reach * .45, v * reach * .45, low * .8 + drop), (u * reach * .85, v * reach * .85, low + .02), (u * reach, v * reach, low + .11 + drop * 2)], 2)
            if k == 5: path = path[:4]
            p.pipe(path, lambda t: .019 - .006 * t, G * 1.1, 3)
            if k not in (5,): arms.append((p.at @ path[-1], k))
    base = Matrix.Rotation(PI / 2, 4, 'X').inverted()
    for spot, k in arms:
        x, y, z = base @ spot
        y = max(.03, y); tilt = (rng.uniform(-35, 35), rng.uniform(0, 360), 0)
        with p.moved((0, 0, -.80)), p.stand(x, y, z, tilt):
            p.mat = 'brass'; p.turn([(.012, -.015), (.054, .010, 1.4), (.020, .012, .7), (.020, .030)], G * 1.1, 6)
            p.mat = 'walnut'
            if k not in (2, 6): p.turn([(.016, .012, .8), (.016, .10 if k % 3 else .05, 1.1), (.008, .115 if k % 3 else .062, 1.3), (0, .118 if k % 3 else .064)], CREAM, 6)
    # the chain that let go
    p.mat = 'brass'
    line = curve([(.02, .55, .02), (.14, .42, .10), (.26, .10, .22), (.40, .022, .30), (.52, .022, .18), (.66, .022, .26)], 2)
    for k, (a, b) in enumerate(zip(line, line[1:])):
        m, u = (a + b) / 2, (b - a).normalized(); v = u.cross(Vector((0, 1, 0)) if k % 2 else Vector((.4, .3, 1))).normalized()
        v = v if k % 2 or m.y > .06 else Vector((u.z, 0, -u.x)); s = (b - a).length * .62
        loop = [m + u * s * math.cos(t) + v * .020 * math.sin(t) for t in (q / 6 * math.tau for q in range(6))]
        p.pipe([(max(-.8, q.x), max(.007, q.y), q.z) for q in loop + loop[:2]], .008, G * 1.2, 3)
    # crystal everywhere, and wax
    for k in range(17):
        a, r = rng.uniform(0, math.tau), rng.uniform(.22, .74); s = rng.uniform(.012, .022); x, z = r * math.cos(a), r * math.sin(a) * .98
        with p.moved((x, s * .8, z), (0, rng.uniform(0, 360), 0)):
            q = p.add([(-s * 2.2, 0, 0), (0, 0, s), (s * 2.6, 0, 0), (0, 0, -s), (0, s, 0)], [rgb('#a9b3b4') * t for t in (.7, 1.2, .9, .8, 1.7)], False)
            for i in range(4): p.tie((q + i, q + (i + 1) % 4, q + 4))
    p.mat = 'walnut'
    for x, z, turn, n in ((.45, -.42, 70, .11), (-.52, .50, 20, .09)):
        with p.stand(x, .016, z, (0, turn, 0)), p.moved(rot=(0, 90, 0)): p.turn([(0, -n / 2), (.016, -n / 2, .9), (.016, n / 2, 1.1), (0, n / 2 + .012)], CREAM, 6)
    for x, z in ((-.68, -.30), (.70, -.10)): p.face([(x + .05 * math.cos(a) * rng.uniform(.6, 1.3), .003, z - .05 * math.sin(a) * rng.uniform(.6, 1.3)) for a in (k / 7 * math.tau for k in range(7))], CREAM * .8, False)
    return p.done(.25, .3, dirt=.6)


def debris():
    p = Kit('debris', 62)
    X, D = .80, 1.1
    for k in range(13):  # plaster, paler where it broke
        s = rng.uniform(.05, .15) if k > 2 else .20
        x, z, n, h = rng.uniform(-X + s, X - s), rng.uniform(s, D - s), rng.randint(5, 6), rng.uniform(.012, .035)
        ring = [(s * rng.uniform(.65, 1.05) * math.cos(a), s * rng.uniform(.6, 1.0) * math.sin(a)) for a in (q / n * math.tau for q in range(n))]
        with p.stand(x, 0, z, (rng.uniform(-3, 3), rng.uniform(0, 360), 0)): p.sweep(ring, [(.004, .001, .5), (0, h, 1.4)], PLASTER, cap=1.1 if k % 3 else .8)
    for k in range(5):  # letters and pages, curled
        x, z = (-.45, .10, .50, -.15, .32)[k], (.35, .22, .62, .85, .92)[k]
        with p.moved((x, .040 if k < 2 else .006, z), (0, (20, -35, 70, 10, -60)[k], 0)):
            curl = (.030, .012, .040, .02, .028)[k]
            p.grid([[(u * .10, .004 + curl * (abs(u + v * .4) ** 2.2) * .6, -v * .14) for u in (-1, -.3, .4, 1)] for v in (-1, 1)], lambda j, i: PAGE * (1.15 if i in (1, 2) else .8), False, back=False)
            for v in (-.06, -.02, .02, .06): p.face([(-.065, .0095 + curl * .06, v + .0035), (.055, .0095 + curl * .06, v + .0035), (.055, .0095 + curl * .06, v - .0035), (-.065, .0095 + curl * .06, v - .0035)], IRON * 1.2, False)
    for x, z, long, turn in ((-.30, .60, .62, 24), (.35, .38, .50, -40), (.05, 1.0, .44, 8)):  # laths
        with p.moved((x, .018, z), (0, turn, rng.uniform(-2, 2))): p.block(long, .012, .035, 0, 0, 0, RAW * .7, 'D')
    p.mat = 'brass'
    for k in range(22):
        x, z, s = rng.gauss(.42, .17), rng.gauss(.70, .16), rng.uniform(.02, .06)
        x, z, a = min(X - .06, x), min(D - .06, max(.06, z)), rng.uniform(0, 6)
        p.face([(x + s * rng.uniform(.5, 1) * math.cos(a - q), rng.uniform(.004, .016), z + s * rng.uniform(.5, 1) * math.sin(a - q)) for q in (0, 1.9, 4.1)], rgb('#8fa3a6') * rng.uniform(.5, 1.3), False)
    return p.done(.12, .4, dirt=.6)


def alcove():
    p = Kit('alcove', 63)
    w, h, D, T = 2.6, 2.7, .55, .10
    iw, spring, rise = 1.86, 1.62, .62  # the opening
    top = [(iw / 2 * math.cos(a), spring + rise * math.sin(a)) for a in (k / 12 * PI for k in range(13))]
    F = .47
    # front: two piers, the arch between them
    for s in (-1, 1): x0, x1 = sorted((s * iw / 2, s * (w / 2 - .035))); quad(p, x0, x1, 0, spring, F, WOOD)
    crown = 2.44
    for k, ((a, b), (c, d)) in enumerate(zip(top, top[1:])): p.face([(a, b, F), (a, crown, F), (c, crown, F), (c, d, F)], WOOD * 1.05)
    for s in (-1, 1): x0, x1 = sorted((s * iw / 2, s * (w / 2 - .035))); quad(p, x0, x1, spring, crown, F, WOOD)
    edge = [(iw / 2, 0)] + top + [(-iw / 2, 0)]
    p.sweep(edge, [(.10, F), (.10, F + .024, 1.2), (.085, F + .040, 1.5), (.045, F + .036, 1.2), (.030, F + .018, .7), (.008, F + .032, 1.5), (0, F, .8)], WOOD * 1.1, False)
    # Inside: smoky green with a gilt line, dark round the edges. All of it stands in front of the panelling.
    for (a, b), (c, d) in zip(edge, edge[1:]): p.face([(a, b, F), (c, d, F), (c, d, T), (a, b, T)], WOOD * .75)
    green = rgb('#28443a')
    n, rows = 6, []
    for v in (.38, 1.0, spring, spring + .34, spring + .52, spring + .61):
        half = iw / 2 * math.sqrt(max(0, 1 - ((v - spring) / rise) ** 2)) + .05 if v > spring else iw / 2
        rows.append([(-half + 2 * half * i / n, v, T) for i in range(n + 1)])
    p.grid(rows, lambda j, i: green * (1.0 if j else .7) * (1.05 if i % 2 else .88))
    p.sweep(arch(1.50, 1.12, 0, 1.0, 10, .46), [(.012, T), (0, T + .014, 1.5), (-.012, T, 1)], GOLD * .75)
    # piers: carved panels on plinths, sides, a cap that carries the wall's own cornice line
    for s in (-1, 1):
        x = s * 1.105
        p.wrap([(.012, 0), (.012, .16), (.004, .175, 1.5), (0, .19)], .245, F + .012, DARK * 1.3, x)
        p.sweep(rect(.17, 1.30, x, .92), [(0, F), (-.004, F + .016, 1.5), (-.020, F + .012, 1.2), (-.034, F + .002, .6), (-.055, F + .012, 1.4)], WOOD, cap=1.1)
        shell(p, x, 1.36, F + .012, .085, EDGE * 1.1, 5, 80, 1.6)
        for k in range(5): p.stud(x, 1.27 - k * .135, F + .012, .030 - .003 * k, EDGE, .7, .055 - .004 * k)
        x0 = s * (w / 2 - .035)
        p.face([(x0, 0, F), (x0, 0, 0), (x0, crown, 0), (x0, crown, F)][::s], WOOD * .9)
        with p.moved((x0, 1.0, .27), (0, 90 * s, 0)): p.sweep(rect(.28, 1.4), [(0, 0), (-.004, .014, 1.5), (-.03, .004, .7), (-.06, .012, 1.3)], WOOD, cap=1)
        with p.moved((x, 1.86, F)): p.sweep([(.075 * math.cos(a) * (1 if k % 2 else .68), .075 * math.sin(a) * (1 if k % 2 else .68)) for k, a in ((k, k / 16 * math.tau) for k in range(16))], [(0, 0), (-.016, .028, 1.5)], EDGE, cap=1.2)
    p.wrap([(-.01, 2.44), (0, 2.44, .7), (.006, 2.455, 1.5), (.006, 2.52, 1.0), (.016, 2.535, 1.4), (.030, 2.57, 1.1), (.045, 2.60, 1.4), (.045, 2.64, 1.4), (.030, 2.66, 1.5), (-.02, 2.675)], 2.51, F + .035, WOOD * 1.15, top=1.1)
    for k in range(13): p.block(.09, .045, .022, -1.14 + k * .19, 2.49, F + .050, EDGE, 'BT')
    # keystone
    p.sweep([(-.075, 2.16), (.075, 2.16), (.115, 2.47), (-.115, 2.47)], [(0, F), (0, F + .045), (-.014, F + .060, 1.5)], EDGE, cap=1.1)
    keyhole(p, 0, 2.325, F + .060, .55)
    # the seat
    p.sweep(rect(iw, .30, 0, .21), [(0, .40), (-.02, .415, 1.4)], WOOD, cap=.9)
    for x in (-.62, 0, .62): p.sweep(rect(.52, .20, x, .21), [(0, .415), (-.004, .428, 1.5), (-.025, .418, .6), (-.05, .426, 1.3)], WOOD, cap=1.1)
    quad(p, -iw / 2, iw / 2, 0, .06, .40, DARK)
    p.run([(.40, .355), (.445, .362, 1.3), (.450, .385, 1.5), (.40, .395, 1.2)], -iw / 2, iw / 2, WOOD * 1.2)
    tufted(p, lambda u, v, up: (-.93 + 1.86 * u, .385 + up, .448 - .348 * v), 16, 3, .080, WINE * 1.15, False, .75)
    p.face([(-.93, .385, .448), (.93, .385, .448), (.93, .445, .448), (-.93, .445, .448)], WINE * 1.1)
    for x, turn, tilt, tone in ((-.72, 14, -12, rgb('#7d6a3c')), (.76, -20, 14, WINE * .8)):  # two cushions; nobody has sat between them for years
        with p.moved((x, .63, .235), (-16, turn, tilt)):
            for side in (1,): p.grid([[(.17 * u * (1 - .10 * (1 - abs(v))), .17 * v * (1 - .10 * (1 - abs(u))), side * .062 * math.sqrt(max(0, (1 - u * u) * (1 - v * v)))) for u in (-1, -.5, 0, .5, 1)] for v in (-1, -.4, .4, 1)], lambda j, i: tone * (1.2 if 0 < j < 3 and 0 < i < 4 else .75), flip=side < 0)
    # shelf with its lamp
    y, x = 1.40, 0
    p.wrap([(-.04, y - .05, .6), (-.01, y - .045, .7), (.006, y - .02, 1.4), (.010, y, 1.5)], .50, .16, WOOD * 1.2, x, T, top=1.3)
    p.face([(-.25, y - .05, T), (.25, y - .05, T), (.21, y - .05, T + .12), (-.21, y - .05, T + .12)], DARK)
    for s in (-1, 1): p.pipe([(s * .17, y - .20, T + .012), (s * .17, y - .13, T + .05), (s * .17, y - .05, T + .11)], lambda t: .012 + .016 * t, EDGE, 4)
    p.mat = 'brass'
    with p.stand(x, y, T + .085): p.turn([(.055, 0, .8), (.058, .012, 1.4), (.022, .03), (.030, .07, 1.3), (.014, .11), (.012, .15), (.030, .155, 1.3)], GOLD, 9)
    p.mat = 'glow-lamp'
    with p.stand(x, y, T + .085): p.turn([(.074, .150), (.080, .165), (.050, .250), (.030, .270), (0, .272)], PAGE, 10)
    p.mat = 'walnut'
    spindle(p, -.17, y, T + .075, [(.05, 0, .8), (.052, .03, 1.2), (.040, .034), (.040, .05, 1.1), (0, .052)], rgb('#3c2a4a'), 7)
    return p.done(.4, .22, [((0, 1.62, .45), WARM, 1.3, 1.5)])


# ---------------------------------------------------------------- the reception
def lift_lobby():
    """The little sister of the golden cage at the end: same green enamel, fan, half dial and globes, but shut."""
    p = Kit('lift_lobby', 71)
    F, ow, oh = .24, .90, 2.55
    for s in (-1, 1): x0, x1 = sorted((s * ow, s * 1.66)); p.grid([[(x0 + (x1 - x0) * i / 2, y, F) for i in range(3)] for y in (0, .9, 1.8, oh)], lambda j, i: ENAMEL * (1.15 - .1 * j))
    p.grid([[(-1.66 + 3.32 * i / 6, y, F) for i in range(7)] for y in (oh, 3.2, 3.86)], lambda j, i: ENAMEL * (1.2 if i in (2, 3, 4) else .95))
    for s in (-1, 1): p.face([(s * 1.66, 0, F), (s * 1.66, 0, 0), (s * 1.66, 3.86, 0), (s * 1.66, 3.86, F)][::s], ENAMEL * .8)
    for s in (-1, 1):
        p.wrap([(.012, 0), (.012, .17), (.0, .19, 1.5), (0, .20)], .70, F + .03, IRON * 1.1, s * 1.295)
        p.sweep(rect(.20, 1.02, s * 1.075, .78), [(0, F), (-.003, F + .014, 1.6), (-.02, F + .010, 1.2), (-.032, F + .001, .6), (-.05, F + .008, 1.4)], ENAMEL * 1.3, cap=1.15)
    # crown: mahogany steps with brass pearls, the same rhythm as the hall's cornice
    p.wrap([(0, 3.86, .7), (.012, 3.872, 1.5), (.004, 3.89), (.004, 3.955), (.02, 3.97, .7), (.04, 3.985, 1.4), (.07, 4.03, 1.1), (.10, 4.06, 1.4), (.105, 4.085, 1.5), (.09, 4.10, 1.3), (.02, 4.11, 1.2)], 3.18, F + .05, WOOD * 1.1, top=1)
    p.mat = 'brass'
    for k in range(25): p.stud(-1.50 + k * .125, 3.922, F + .054, .030, GOLD, .6, .022)
    p.sweep([(-.36, 4.10), (.36, 4.10), (.20, 4.15), (.10, 4.2), (-.10, 4.2), (-.20, 4.15)], [(0, F), (0, F + .09), (-.012, F + .105, 1.5)], GOLD * .85, cap=1)
    p.mat = 'walnut'; p.face([(-1.60, 4.105, 0), (-1.60, 4.105, F + .06), (1.60, 4.105, F + .06), (1.60, 4.105, 0)], DARK * .6)
    # the opening: a heavy brass frame, black slot behind
    p.mat = 'brass'
    way = [(ow, .02), (ow, oh), (-ow, oh), (-ow, .02)]
    p.sweep(way, [(.15, F, .7), (.15, F + .045, 1.0), (.135, F + .070, 1.5), (.105, F + .072, 1.3), (.090, F + .040, .7), (.050, F + .040, 1.0), (.035, F + .062, 1.5), (.010, F + .058, 1.3), (0, F + .03, .9), (0, .10, .5)], GOLD, False)
    for s in (-1, 1):
        for k in range(9): p.stud(s * (ow + .070), .22 + k * .27, F + .040, .017, GOLD * 1.3, .8)
    p.block(2 * ow + .30, .022, .32, 0, .011, F - .02, GOLD * .7, 'BD')  # sill
    # two shut leaves: lattice like the cage, sunburst over the seam
    Z = .135
    for s in (-1, 1):
        x0, x1 = sorted((s * .004, s * ow))
        p.grid([[(x0 + (x1 - x0) * i / 4, y, Z) for i in range(5)] for y in (.02, .7, 1.4, 2.0, oh)], lambda j, i: GOLD * (.62 + .10 * (i % 2)) * (.72 + .1 * j))
        c = s * .452
        p.sweep(rect(.80, 1.02, c, 1.42), [(0, Z), (-.004, Z + .018, 1.5), (-.026, Z + .018, 1.3), (-.034, Z + .002, .6)], GOLD)
        p.sweep(rect(.80, .62, c, .46), [(0, Z), (-.004, Z + .018, 1.5), (-.026, Z + .018, 1.3), (-.040, Z + .002, .6), (-.075, Z + .012, 1.3)], GOLD, cap=1)
        p.sweep([(c + .17 * math.cos(a) * (1 if k % 2 else .55), .46 + .17 * math.sin(a) * (1 if k % 2 else .55)) for k, a in ((k, k / 16 * math.tau) for k in range(16))], [(0, Z + .012), (-.014, Z + .030, 1.5), (-.050, Z + .016, .8)], GOLD * .9, cap=1.3)
        a0, a1, b0, b1 = c - .366, c + .366, .944, 1.896  # diamonds within the upper panel
        for k in range(-2, 4):
            for lean in (1, -1):
                # line x = a0 + (k + t) * step going up; clipped to the panel
                step, rise_ = .183, .317
                pts = []
                for (px, py) in [(a0 + (k if lean > 0 else 4 - k) * step, b0)]:
                    dx = lean * step / rise_
                    t0, t1 = 0, b1 - b0
                    lo, hi = ((a0 - px) / dx, (a1 - px) / dx) if dx > 0 else ((a1 - px) / dx, (a0 - px) / dx)
                    t0, t1 = max(t0, lo), min(t1, hi)
                    if t1 - t0 > .05: pts = [(px + dx * t0, py + t0), (px + dx * t1, py + t1)]
                if pts:
                    (ax, ay), (bx, by) = pts; u = Vector((bx - ax, by - ay)).normalized() * .011; o = Z + (.012 if lean > 0 else .016)
                    p.face([(ax + u.y, ay - u.x, Z), (bx + u.y, by - u.x, Z), (bx, by, o), (ax, ay, o)], GOLD * 1.5); p.face([(ax, ay, o), (bx, by, o), (bx - u.y, by + u.x, Z), (ax - u.y, ay + u.x, Z)], GOLD * .8)
        # half a sun on each leaf, over the panels
        for k in range(5):
            a = PI / 2 - s * (k + .5) / 5 * PI / 2; r = .42 if k % 2 else .47
            u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); o = Vector((0, 2.02, Z + .003))
            p.face([o + u * .13 - v * .018, o + u * r - v * .045, o + u * (r + .03) + Vector((0, 0, .018)), o + u * .13 + Vector((0, 0, .02))], GOLD * 1.4); p.face([o + u * .13 + Vector((0, 0, .02)), o + u * (r + .03) + Vector((0, 0, .018)), o + u * r + v * .045, o + u * .13 + v * .018], GOLD * .8)
    p.mat = 'walnut'; quad(p, -.006, .006, .02, oh, Z + .0235, BLACK, False)
    p.mat = 'brass'; keyhole(p, 0, 2.05, Z + .004, .95, GOLD * 1.1)
    # fan and floor dial
    cy = 2.93
    with p.moved((0, cy, 0)):
        n = 11
        for k in range(n):
            a, b = k / n * PI, (k + 1) / n * PI; m = (a + b) / 2
            q = lambda r, t, z: (r * math.cos(t), r * math.sin(t), F + z)
            p.face([q(.36, a, .012), q(.76, a, .012), q(.80, m, .045), q(.36, m, .045)], GOLD * (1.2 if k % 2 else 1.0)); p.face([q(.36, m, .045), q(.80, m, .045), q(.76, b, .012), q(.36, b, .012)], GOLD * (.72 if k % 2 else .6))
        p.turn([(.875, F), (.880, F + .040, 1.0), (.850, F + .070, 1.6), (.800, F + .050, .8), (.775, F + .062, 1.5), (.755, F + .010, .7)], GOLD, 22, .5)
        p.turn([(.420, F), (.420, F + .060, 1.0), (.390, F + .085, 1.6), (.355, F + .045, .7)], GOLD, 16, .5)
        p.mat = 'walnut'
        lay_ = [(.36 * math.cos(a), .36 * math.sin(a), F + .042) for a in (k / 16 * PI for k in range(17))]; p.face(lay_, CREAM * 1.15, False)
        for k in range(13):
            a = PI - (k + .5) / 13 * PI; c, s = math.cos(a), math.sin(a); r0, wd = (.245, .008) if k % 3 == 0 else (.28, .0045)
            p.face([(c * r0 + s * wd, s * r0 - c * wd, F + .044), (c * .33 + s * wd, s * .33 - c * wd, F + .044), (c * .33 - s * wd, s * .33 + c * wd, F + .044), (c * r0 - s * wd, s * r0 + c * wd, F + .044)], RED if k > 10 else BLACK, False)
        a = math.radians(158); c, s, wd = math.cos(a), math.sin(a), .024
        p.face([(s * wd - c * .07, -c * wd - s * .07 + .02, F + .075), (c * .31, s * .31, F + .052), (-s * wd - c * .07, c * wd - s * .07 + .02, F + .075)], RED * 1.2, False)
        p.mat = 'brass'; p.turn([(.050, F + .042), (.046, F + .085, 1.4), (0, F + .095, 1.5)], GOLD, 9)
        p.run([(F, -.085), (F + .075, -.080, .8), (F + .090, -.065, 1.5), (F + .090, -.020, 1.2), (F + .070, -.005, 1.5), (F, 0, 1.2)], -1.02, 1.02, GOLD, 'LR')
        for s in (-1, 1): p.pipe(spiral(s * 1.17, .64, .105, -s, -1, 1.25, 10, F + .02, [(.14, .025), (.32, .030), (.52, -.005)]), fat(.030, .15), GOLD * .9, 4)
    # columns with their globes
    for s in (-1, 1):
        with p.stand(s * 1.42, 0, .30):
            p.mat = 'walnut'
            p.sweep(rect(.30, .30), [(.02, 0), (.02, .20), (0, .22, 1.5), (0, .62), (.02, .65, 1.5), (.02, .69, 1.4)], IRON * 1.2, cap=1.2)
            p.turn([(.088, .74), (.092, 1.2), (.078, 2.70)], ENAMEL * 1.8, 12, flute=.16)
            p.mat = 'brass'
            p.turn([(.130, .69), (.132, .715, 1.4), (.098, .74, .8), (.112, .765, 1.5), (.088, .785)], GOLD, 12)
            p.turn([(.082, 2.68), (.098, 2.70, 1.5), (.080, 2.73, .8), (.100, 2.80), (.150, 2.88, 1.4), (.150, 2.91, 1.5), (.050, 2.92), (.044, 2.96), (.075, 2.99, 1.4), (.050, 3.0)], GOLD, 12)
            p.mat = 'glow-lamp'; p.turn([(.050, 2.99), (.105, 3.03), (.130, 3.12), (.105, 3.21), (.040, 3.245)], STONE, 10)
            p.mat = 'brass'; p.turn([(.050, 3.235), (.044, 3.265, 1.4), (.015, 3.285), (.024, 3.31, 1.5), (0, 3.36, 1.5)], GOLD, 8)
            for k in range(4): a = (k + .5) * PI / 2; p.pipe([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.06, 2.985), (.138, 3.07), (.140, 3.16), (.05, 3.245))], .007, GOLD, 3)
        p.mat = 'walnut'
        with p.moved((s * 1.42, .41, .45)): p.sweep(rect(.20, .28), [(0, 0), (-.012, .014, 1.6), (-.03, .004, .7)], IRON * 1.3, cap=1.1)
    # call plate: one button is lit
    p.mat = 'brass'
    p.sweep(notched(.13, .36, 1.115, 1.50, .025), [(0, F), (-.004, F + .014, 1.3), (-.014, F + .016, 1.5)], GOLD * 1.1, cap=1)
    keyhole(p, 1.115, 1.60, F + .016, .26, GOLD * 1.2)
    for y in (1.51, 1.41):
        with p.moved((1.115, y, F + .015)): p.turn([(.032, 0), (.030, .010, 1.5), (.021, .006, .7)], GOLD, 9)
    p.mat = 'glow-lamp'; p.globe(1.115, 1.51, F + .018, .019, STONE, 7, 3, .9)
    p.mat = 'walnut'; p.globe(1.115, 1.41, F + .016, .019, CREAM, 7, 3, .9)
    return p.done(.4, .24, [((s * 1.42, 3.12, .52), WARM, .9, 1.7) for s in (-1, 1)])


def stairs_lobby():
    """Runs along the side wall: 5 m in x, 3.2 m out into the room. You climb from +x to a landing at -x."""
    p = Kit('stairs_lobby', 72)
    n, rise, going, X0, wide = 13, .2, .28, 2.385, 3.0
    edge = lambda k: X0 - going * k  # riser of step k
    LX = edge(n - 1)  # where the landing begins, -0.94
    # `cross`: x runs across the stair (left = room side, -1.5 .. 1.5), z runs along it toward the foot
    cross = lambda: p.moved((0, 0, 1.5), (0, 90, 0))
    with cross():
        steps = [(X0, 0)]
        for k in range(n):
            y, x = k * rise, edge(k)
            steps += [(x, y + .158, .55 + .25), (x + .024, y + .164, .5), (x + .030, y + .184, 1.5), (x + .018, y + .2, 1.6), (x - going if k < n - 1 else x - .9, y + .2, 1.1)]
        p.run(steps[5:], -1.5, 1.5, WOOD)
        # bottom step swells round the newel
        plan = [(-1.70, .27), (-1.70, .02), (-1.60, -.06), (-1.45, -.08), (1.5, -.08), (1.5, .27)]
        p.run([(X0 + .08, 0), (X0 + .08, .158, .8), (X0 + .104, .164, .5), (X0 + .110, .184, 1.5), (X0 + .098, .2, 1.6), (X0 - going, .2, 1.1)], -1.62, 1.5, WOOD, 'L')
        def carpet(a, b, tone):
            for k in range(n):
                y, x, lead = k * rise, edge(k) + (.08 if k == 0 else 0), .012
                back_ = edge(k + 1) if k < n - 1 else LX - .9
                p.run([(x + lead, y), (x + .036, y + .180, 1.0), (x + .016, y + .211, 1.4), (back_ + lead, y + .211, 1.0)], a, b, tone)
        carpet(-.78, .78, WINE * 1.1)
        for a, b in ((-.88, -.78), (.78, .88)): carpet(a, b, GOLD * .55)
        p.mat = 'brass'
        for k in range(1, n):
            y, x = k * rise + .016, edge(k) + .022
            p.pipe([(-.95, y, x), (.95, y, x)], .010, GOLD, 3)
            for s in (-1, 1): p.stud(s * .95, y, x, .020, GOLD, .9)
        p.mat = 'walnut'
        for k in (3, 8): p.face([(rng.uniform(-.5, .3) + a, k * rise + .2125, edge(k) - .02 - b) for a, b in ((0, 0), (.16, .03), (.20, .13), (.08, .19), (-.05, .10))][::1], WINE * .25, False)  # stains
        # wall side: a sloping skirting board and a handrail
        lo, hi = (1.5, 0, X0 + .1), (1.5, 2.6, LX)
        p.face([(1.485, .0, X0 + .10), (1.485, .34, X0 + .10), (1.485, 2.96, LX), (1.485, 2.55, LX)][::-1], DARK * 1.3)
        p.face([(1.485, .34, X0 + .10), (1.5, .34, X0 + .10), (1.5, 2.96, LX), (1.485, 2.96, LX)][::-1], DARK * 2)
    # ---- room side: stringer, panelling, cupboard under the stair
    S = 3.0
    saw = [(X0, 0)]
    for k in range(n): saw += [(edge(k), (k + 1) * rise - .03), (edge(k + 1), (k + 1) * rise - .03)]
    saw = saw[:-1] + [(-2.45, 2.57), (-2.45, 0)]
    p.face([(x, y, S) for x, y in saw], WOOD * .95)
    slope = rise / going
    line = lambda x, off: (X0 - x) * slope + off
    p.face([(X0 - .20, .12, S + .012), (X0 - .12, .12, S + .012), (LX + .05, 2.42, S + .012), (LX + .05, 2.34, S + .012)], EDGE * .9)
    for k in range(1, n - 1):  # carved bracket under each tread
        x, y = edge(k) - .05, (k + 1) * rise - .055
        p.stud(x - .07, y - .015, S, .115, EDGE * 1.0, .22, .042)
    base = [(0, S), (-.012, S + .020, 1.6), (-.040, S + .016, 1.2), (-.055, S + .003, .6), (-.105, S + .016, 1.35)]
    for x0, x1 in ((1.34, .86), (.74, .08), (-.04, -.72)):
        a, b, foot = line(x0, -.30), line(x1, -.30), .24
        p.sweep([(x1, foot), (x0, foot), (x0, a), (x1, b)], base if x0 < 1 else [(o * .62, z, *t) for o, z, *t in base], WOOD, cap=1.1)
    p.sweep(rect(.62, 1.86, -1.22, 1.17), base, WOOD, cap=1.05); p.sweep(rect(.62, 1.86, -2.05, 1.17), base, WOOD, cap=1.05)
    p.run([(S + .045, 0), (S + .045, .14), (S + .036, .16, 1.5), (S, .175, 1.2)], -2.45, X0 - .24, DARK * 1.3)
    p.mat = 'brass'
    with p.moved((-.95, 1.15, S + .01)): p.turn([(.022, 0), (.012, .02), (.026, .035, 1.4), (0, .05, 1.5)], GOLD, 7)
    p.mat = 'walnut'
    # ---- the enclosed landing: a panelled tower with an arch in its flank, black inside
    T, top = 4.46, 4.46
    p.face([(-2.45, 0, 0), (-2.45, 0, S), (-2.45, top, S), (-2.45, top, 0)], WOOD * .8)
    with p.moved((-2.45, 0, 1.5), (0, -90, 0)):
        for x in (-.74, .74):
            for y, h in ((2.16, 3.80),): p.sweep(rect(1.25, h, x, y), [(0, 0), (-.012, .020, 1.6), (-.04, .016, 1.2), (-.055, .003, .6), (-.105, .016, 1.35)], WOOD * .9, cap=1.05)
        p.run([(.045, 0), (.045, .14), (.036, .16, 1.5), (0, .175, 1.2)], -1.5, 1.5, DARK * 1.3)
    A = LX - .06
    quad(p, -2.45, A, 2.57, top, S, WOOD)
    p.sweep(rect(1.12, 1.46, (A - 2.5) / 2, 3.42), [(0, S), (-.012, S + .020, 1.6), (-.04, S + .016, 1.2), (-.055, S + .003, .6), (-.105, S + .016, 1.35)], WOOD, cap=1.1)
    with p.moved(((A - 2.5) / 2, 3.42, S + .016)): keyhole(p, 0, 0, 0, 1.3); [p.pipe(spiral(s * .24, -.02, .06, s, 1, 1.1, 8, .012, [(.10, .03), (.17, .12)]), fat(.018), EDGE, 3) for s in (-1, 1)]
    with cross():
        aw, ah = 1.90, 1.52
        head = [(aw / 2 * math.cos(a), 2.6 + ah - .62 + .62 * math.sin(a)) for a in (k / 10 * PI for k in range(11))]
        for s in (-1, 1): x0, x1 = sorted((s * aw / 2, s * 1.5)); quad(p, x0, x1, 2.58, top, A, WOOD * 1.05)
        for (a, b), (c, d) in zip(head, head[1:]): p.face([(a, b, A), (a, top, A), (c, top, A), (c, d, A)], WOOD * 1.05)
        rim = [(aw / 2, 2.61)] + head + [(-aw / 2, 2.61)]
        p.sweep(rim, [(.13, A), (.13, A + .020, 1.2), (.11, A + .036, 1.5), (.050, A + .026, 1.1), (.030, A + .012, .7), (0, A + .022, 1.5), (0, A - .75, .15)], WOOD * 1.1, False)
        p.face([(x, y, A - .75) for x, y in rim][::1], BLACK * .15, False)
        p.sweep([(-.10, 4.06), (.10, 4.06), (.14, 4.36), (-.14, 4.36)], [(0, A), (0, A + .040), (-.014, A + .055, 1.5)], EDGE, cap=1.1)
        keyhole(p, 0, 4.21, A + .055, .60)
        # the gate, its chains and the padlock
        G = A - .05
        iron = IRON * 1.5
        for k in range(13):
            x = -.875 + k * .1458
            h = 2.6 + ah - .62 + .62 * math.sqrt(max(0, 1 - (x / (aw / 2)) ** 2)) - .02
            if abs(x) < .02:
                p.block(.045, h - 2.62, .04, 0, (h + 2.62) / 2, G, iron * 1.2, 'TD'); continue
            p.pipe([(x, 2.62, G), (x, h, G)], .011, iron, 4)
        for y in (2.70, 3.42): p.block(aw - .02, .040, .030, 0, y, G, iron * 1.2, 'LR')
        for s in (-1, 1):
            for q in range(2): p.pipe(spiral(s * (.30 + q * .30), 3.52, .060, s if q % 2 else -s, -1, 1.1, 9, G + .01, [(.03, .05)]), .009, iron * 1.2, 3)
        def chain(a, b, sag, m=8):
            a, b = Vector(a), Vector(b); pts = [a.lerp(b, k / m) + Vector((0, -sag * math.sin(PI * k / m), 0)) for k in range(m + 1)]
            for k, (u, v) in enumerate(zip(pts, pts[1:])):
                c, t = (u + v) / 2, (v - u).normalized(); o = Vector((-t.y, t.x, 0)) * .024 if k % 2 else Vector((0, 0, .024)); s = (v - u).length * .68
                loop = [c + t * s, c + o, c - t * s, c - o]; p.pipe(loop + loop[:2], .010, SILVER * .62, 3)
        p.mat = 'brass'
        chain((-.80, 3.62, G + .045), (.80, 2.92, G + .045), .05); chain((.80, 3.62, G + .050), (-.80, 2.92, G + .050), .05)
        p.sweep(notched(.17, .19, 0, 3.17, .02), [(0, G + .04), (0, G + .085), (-.012, G + .095, 1.5)], GOLD * .9, cap=1)
        p.pipe([(-.05, 3.26, G + .066), (-.05, 3.32, G + .066), (0, 3.355, G + .066), (.05, 3.32, G + .066), (.05, 3.26, G + .066)], .013, SILVER, 5)
        p.mat = 'walnut'
        lay(p, [(-.022, 3.11), (.022, 3.11), (.008, 3.165), (.022, 3.20), (0, 3.22), (-.022, 3.20), (-.008, 3.165)], G + .0965, BLACK)
    # crown of the tower
    cap = [(0, 4.24, .7), (.014, 4.25, 1.5), (.010, 4.28), (.010, 4.33), (.030, 4.345, .8), (.055, 4.375, 1.3), (.085, 4.40, 1.2), (.092, 4.43, 1.5), (.080, 4.46, 1.4)]
    for (o0, y0, *_), (o1, y1, *t) in zip(cap, cap[1:]):
        a = lambda o, y: [(-2.45, y, 0), (-2.45, y, S + o), (A + o, y, S + o), (A + o, y, 0)]
        q, r = a(o0, y0), a(o1, y1)
        for i in (1, 2): p.face([q[i], q[i + 1], r[i + 1], r[i]], WOOD * 1.1 * (t[0] if t else 1))
    p.face([(-2.45, top, 0), (-2.45, top, S), (A, top, S), (A, top, 0)], DARK)
    # ---- balustrade: turned balusters, two to a step, a heavy rail between two newels
    Bz = S - .075
    for k in range(1, n):
        for q in (.07, .21):
            x, y = edge(k) - q, (k + 1) * rise; h = line(x, .2) + .80 - y
            if x < LX + .02: continue
            spindle(p, x, y, Bz, [(.026, 0), (.017, .10, .8), (.034, h * .34, 1.3), (.015, h * .62, .9), (.024, h, 1.2)], WOOD * 1.15, 4)
    rail = [(-.040, -.030, .7), (.040, -.030, .8), (.050, .005, 1.2), (.030, .035, 1.5), (-.030, .035, 1.5), (-.050, .005, 1.2)]
    x0, x1 = X0 - .10, LX - .02
    ends = [(x, line(x, .2) + .82) for x in (x0, x1)]
    for (a, b, t), (c, d, _) in zip(rail, rail[1:] + rail[:1]): p.face([(ends[0][0], ends[0][1] + b, Bz + a), (ends[1][0], ends[1][1] + b, Bz + a), (ends[1][0], ends[1][1] + d, Bz + c), (ends[0][0], ends[0][1] + d, Bz + c)][::-1], EDGE * .95 * t)
    def newel(x, y, h):
        with p.stand(x, y, S + .02):
            p.sweep(rect(.24, .24), [(.02, 0), (.02, .12), (.005, .14, 1.5), (0, .15), (0, h), (.018, h + .015, 1.4), (.030, h + .04, 1.3), (.030, h + .065, 1.5), (-.02, h + .08, 1.4)], WOOD * 1.1, cap=1.2)
            p.turn([(.075, h + .08), (.050, h + .10, .8), (.105, h + .19, 1.3), (.110, h + .25, 1.4), (.060, h + .32, 1.2), (.030, h + .34, .8), (.040, h + .37, 1.5), (0, h + .43, 1.5)], EDGE, 8, flute=.10)
        for turn in (0, 90):
            with p.moved((x, y, S + .02), (0, turn, 0)): p.sweep(rect(.15, h - .32, 0, h / 2 + .07), [(0, .12), (-.004, .134, 1.5), (-.022, .124, .7), (-.04, .132, 1.4)], WOOD, cap=1.15)
    with p.stand(LX + .10, 2.38, S + .02): p.sweep(rect(.24, .24), [(-.118, -.20, 1.5), (.02, 0, .8)], EDGE)  # drop under the upper post
    newel(X0 - .10, .2, 1.02); newel(LX + .10, 2.38, 1.08)
    # wall rail in brass
    p.mat = 'brass'
    p.pipe([(X0 + .05, .95, .02), (X0 + .02, .98, .085), (X0 - .10, 1.06, .09), (LX + .12, 3.42, .09), (LX + .03, 3.45, .085), (LX, 3.45, .02)], .022, GOLD, 5)
    return p.done(.45, .22)


# ---------------------------------------------------------------- export and checks
CENTRED = ('beam', 'coffer', 'hatch', 'plaster_hole')  # hang across the hall, so their middle is at z = 0
SOLID = ('bust', 'trolley', 'luggage', 'umbrella_stand', 'laundry_cart', 'bench', 'chandelier_fallen', 'debris', 'radiator')


def thin(obj, share):
    """Fewer triangles for pieces that the game does not show at present. Their outer size stays."""
    less = obj.modifiers.new('less', 'DECIMATE'); less.ratio = share; name = obj.name
    apply_modifiers(obj); obj.data.color_attributes.active_color = obj.data.color_attributes['Col']; obj.name = name


def snap(obj):
    """Puts the back of a piece exactly at z = 0 (Blender y = 0) where it is off by a hair, and reports a real gap."""
    if obj.name in CENTRED: return
    ys = [v.co.y for v in obj.data.vertices]
    if obj.name in SOLID:
        shift = max(ys)
        for v in obj.data.vertices: v.co.y -= shift
        low = min(v.co.z for v in obj.data.vertices)
        for v in obj.data.vertices: v.co.z -= low
    else:
        for v in obj.data.vertices: v.co.y = min(0, v.co.y)
    obj.data.update()


def read(path_):
    raw = open(path_, 'rb').read()
    size = struct.unpack('<I', raw[12:16])[0]
    head = json.loads(raw[20:20 + size])
    kind = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    def data(i):
        a = head['accessors'][i]; view = head['bufferViews'][a['bufferView']]; m = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(raw, kind[a['componentType']], a['count'] * m, 28 + size + view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, m)
    return raw, head, data


def check():
    raw, head, data = read(GLB)
    nodes, bad, count = head['nodes'], [], {}
    tops = [nodes[i]['name'] for i in head['scenes'][0]['nodes']]
    print(f'CHECK file {len(raw) / 1e6:.3f} MB, {len(tops)} top nodes, materials', [m['name'] for m in head['materials']], 'animations', len(head.get('animations', [])), 'textures', len(head.get('textures', [])), 'lights', 'extensions' in head)
    if len(raw) > 1.6e6: bad.append('file too big')
    if sorted(tops) != sorted(NAMES): bad.append(f'names {set(tops) ^ set(NAMES)}')
    for i in head['scenes'][0]['nodes']:
        node = nodes[i]
        if any(k in node for k in ('rotation', 'scale', 'translation', 'matrix', 'children')): bad.append('transform or children on ' + node['name'])
        prims, name = head['meshes'][node['mesh']]['primitives'], node['name']
        tri, nor, colour = [], [], True
        for q in prims:
            pos, idx = data(q['attributes']['POSITION']), data(q['indices']).ravel().astype(int)
            tri.append(pos[idx].reshape(-1, 3, 3).astype(float)); nor.append(data(q['attributes']['NORMAL'])[idx].reshape(-1, 3, 3).astype(float)); colour &= 'COLOR_0' in q['attributes']
        tri, nor = np.concatenate(tri), np.concatenate(nor)
        lo, hi, n = tri.min((0, 1)), tri.max((0, 1)), len(tri)
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); area = np.linalg.norm(cross, axis=1) / 2
        mean = nor.mean(1); turned = (cross * mean).sum(1) < -.3 * area * 2 * np.linalg.norm(mean, axis=1)  # a face wound the wrong way gives about -1
        flipped = int(turned.sum())
        front, behind = area[cross[:, 2] > 0].sum(), area[(cross[:, 2] < 0) & (tri[:, :, 2].max(1) < .004)].sum()
        mats = [head['materials'][q['material']]['name'] for q in prims]
        count[name] = (n, len(mats), mats)
        limit = LIMITS.get(name, 1400)
        flags = []
        if n > limit: flags.append(f'OVER {limit}')
        if len(mats) > 3: flags.append('TOO MANY MATERIALS')
        if name not in CENTRED and abs(lo[2]) > .0015: flags.append(f'BACK at {lo[2]:.3f}')
        if behind > 1e-4 and name not in SOLID + CENTRED: flags.append(f'faces on the wall {behind:.3f} m2')
        if flipped: flags.append(f'{flipped} flipped ' + str(np.round(tri.mean(1)[turned][:4], 2).tolist()))
        rear = area[cross[:, 2] < 0].sum()
        if name not in CENTRED + SOLID and front < 1.15 * rear: flags.append(f'front {front:.2f} m2 against rear {rear:.2f} m2')
        if not colour: flags.append('NO COLOURS')
        bad += [f'{name}: {f}' for f in flags]
        print('  %-18s %5.2f x %4.2f x %4.2f  x %.2f..%.2f y %.2f..%.2f z %.3f..%.3f  %4d tris  %s %s' % (name, *(hi - lo), lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], n, '+'.join(mats), ' '.join(flags)))
    print('CHECK vertices', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']), {head['accessors'][q['attributes']['COLOR_0']]['componentType'] for m in head['meshes'] for q in m['primitives'] if 'COLOR_0' in q['attributes']}, 'triangles in the file', sum(c[0] for c in count.values()))
    print('CHECK problems:', bad or 'none')
    return count


# ---------------------------------------------------------------- the sample hallway
W, L, H = 10.5, 22.0, 4.8
BAYS = [-4 - 3.25 * k for k in range(6)]
LEFT = {0: ['picture_a', 'bench'], 1: ['guestdoor_a'], 2: ['window', 'radiator'], 3: ['alcove'], 4: ['guestdoor_b'], 5: ['paper_torn']}
RIGHT = {0: ['guestdoor_open'], 1: ['picture_c', 'luggage'], 2: ['guestdoor_a'], 3: ['window'], 4: ['hat_rail'], 5: ['picture_turned']}


def plan():
    """[(piece, x, z, turn in degrees, stretch in x, stretch in z if not 1)] in game axes: walls at x = +-W/2, entrance at z = 0."""
    out = []
    for side, turn, extras in ((-1, 90, LEFT), (1, -90, RIGHT)):
        x = side * W / 2
        for k, z in enumerate(BAYS):
            out.append(('wainscot_worn' if (side, k) in ((-1, 5), (1, 1)) else 'wainscot', x, z, turn, 1))
            for name in extras.get(k, ()): out.append((name, x - side * (.10 if name in SOLID else 0), z, turn, 1))
        out.append(('wainscot', x, -1.2, turn, .8))  # the short stretch by the entrance
        for k in range(7): out.append(('pilaster', x, max(-2.375 - 3.25 * k, -L + .21), turn, 1))
        for k in range(7): out.append(('cornice', x, -(k + .5) * L / 7, turn, L / 7 / 3.25))
    for k in range(7): out.append(('beam', 0, max(-2.375 - 3.25 * k, -L + .21), 0, W / 10.5))
    for k, z in enumerate(BAYS): out.append(('coffer', 0, z, 180 * (k % 2), W / 10.5))
    out.append(('coffer', 0, -1.19, 180, W / 10.5, 2.38 / 3.2))
    for z, turn in ((-L, 0), (0, 180)):  # beside the doors at both ends
        for side in (-1, 1): out.append(('wainscot', side * (W / 4 + .75), z, turn, (W / 2 - 1.5) / 3))
        for k in (-1, 0, 1): out.append(('cornice', k * W / 3, z, turn, W / 3 / 3.25))
    out += [('hatch', 0, BAYS[2], 0, 1), ('plaster_hole', .875, BAYS[1] + .8, 0, 1), ('gas_bracket', W / 2, -15.95, -90, 1), ('debris', 2.3, -13.2, 20, 1), ('chandelier_fallen', -1.6, -16.6, -20, 1)]
    return out


def put(name, x, z, turn=0, stretch=1, y=0, group=None):
    obj = bpy.data.objects.new(f'{name}.{len(bpy.data.objects):03d}', bpy.data.objects[name].data)
    obj.location, obj.rotation_euler, obj.scale = (x, -z, y), (0, 0, math.radians(turn)), (stretch, 1, 1)
    group.objects.link(obj)
    return obj


def plain(name, colour, rough=.85, stripe=None):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*srgb(colour), 1); shader.inputs['Roughness'].default_value = rough
    if stripe:
        where, split, band, over, mix = nodes.new('ShaderNodeNewGeometry'), nodes.new('ShaderNodeSeparateXYZ'), nodes.new('ShaderNodeMath'), nodes.new('ShaderNodeMath'), nodes.new('ShaderNodeMix')
        plus = nodes.new('ShaderNodeMath'); plus.operation = 'ADD'
        band.operation, band.inputs[1].default_value = 'PINGPONG', .14; over.operation, over.inputs[1].default_value = 'GREATER_THAN', .07; mix.data_type = 'RGBA'
        mix.inputs[6].default_value, mix.inputs[7].default_value = (*srgb(colour), 1), (*srgb(stripe), 1)
        links.new(where.outputs['Position'], split.inputs[0]); links.new(split.outputs[0], plus.inputs[0]); links.new(split.outputs[1], plus.inputs[1]); links.new(plus.outputs[0], band.inputs[0])
        links.new(band.outputs[0], over.inputs[0]); links.new(over.outputs[0], mix.inputs['Factor']); links.new(mix.outputs[2], shader.inputs['Base Color'])
    return mat


def flat(name, corners, mat, group):
    mesh = bpy.data.meshes.new(name); mesh.from_pydata([(x, -z, y) for x, y, z in corners], [], [(0, 1, 2, 3)]); mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); group.objects.link(obj); return obj


def light(group, x, y, z, watts, colour, soft=.12, shadow=True):
    data = bpy.data.lights.new('lamp', 'POINT'); data.energy, data.color, data.shadow_soft_size, data.use_shadow = watts, srgb(colour), soft, shadow
    obj = bpy.data.objects.new('lamp', data); obj.location = (x, -z, y); group.objects.link(obj)


def group(name):
    g = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(g); return g


def shell_of_room(g, w, l, wall, carpet, ceiling):
    x = w / 2
    flat('floor', [(-x, 0, 0), (x, 0, 0), (x, 0, -l), (-x, 0, -l)], carpet, g); flat('ceiling', [(-x, H, -l), (x, H, -l), (x, H, 0), (-x, H, 0)], ceiling, g)
    flat('wall_left', [(-x, 0, 0), (-x, 0, -l), (-x, H, -l), (-x, H, 0)], wall, g); flat('wall_right', [(x, 0, -l), (x, 0, 0), (x, H, 0), (x, H, -l)], wall, g)
    flat('wall_far', [(-x, 0, -l), (x, 0, -l), (x, H, -l), (-x, H, -l)], wall, g); flat('wall_near', [(x, 0, 0), (-x, 0, 0), (-x, H, 0), (x, H, 0)], wall, g)


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 1.0 if mat.name == 'glow-moon' else 2.6; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, carpet, ceiling = plain('wallpaper', '#5a1c22', .8, '#481419'), plain('carpet', '#3d1014', .95), plain('ceiling', '#2a1c14', .9)
    hall = group('hallway')
    shell_of_room(hall, W, L, wall, carpet, ceiling)
    used = plan()
    for name, x, z, turn, stretch, *deep in used: put(name, x, z, turn, stretch, 0, hall).scale.y = deep[0] if deep else 1
    basic = sum(count[n][0] for n, *_ in used if n in ('wainscot', 'wainscot_worn', 'pilaster', 'cornice', 'beam', 'coffer'))
    total, kinds = sum(count[n][0] for n, *_ in used), {n for n, *_ in used}
    print(f'CHECK sample hallway: {len(used)} placements, {basic} triangles of panelling and ceiling, {total} in all; {sum(count[k][1] for k in kinds)} draw calls if each piece is instanced, {len({m for k in kinds for m in count[k][2]})} if everything is merged by material')
    # The game's own doors, for scale and colour, from the furniture file (they stay in the .blend as a reference).
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb'))
    fresh = [o for o in bpy.data.objects if o not in before]
    keepers = {}
    for o in fresh:
        if o.type == 'MESH':
            for m in o.data.materials:
                if not any(n.type == 'VERTEX_COLOR' or n.type == 'ATTRIBUTE' for n in m.node_tree.nodes):
                    a, b, s = m.node_tree.nodes.new('ShaderNodeVertexColor'), m.node_tree.nodes.new('ShaderNodeMix'), m.node_tree.nodes['Principled BSDF']
                    a.layer_name = o.data.color_attributes[0].name; b.data_type, b.blend_type = 'RGBA', 'MULTIPLY'; b.inputs['Factor'].default_value = 1; b.inputs[6].default_value = s.inputs['Base Color'].default_value
                    m.node_tree.links.new(a.outputs['Color'], b.inputs[7]); m.node_tree.links.new(b.outputs[2], s.inputs['Base Color'])
            top = o
            while top.parent: top = top.parent
            if top.name.split('.')[0] in ('doorframe', 'doorleaf', 'wardrobe', 'dresser', 'reception'): keepers.setdefault(top.name.split('.')[0], []).append((o.data, o.matrix_world.copy()))
    for o in fresh: bpy.data.objects.remove(o)
    def borrow(name, x, z, turn, g):
        for data, m in keepers.get(name, []):
            o = bpy.data.objects.new('game_' + name, data); o.matrix_world = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ m; g.objects.link(o)
    for name in ('doorframe', 'doorleaf'): borrow(name, 0, -L + .14, 0, hall); borrow(name, 0, -.14, 180, hall)
    for z in (-L / 3, -2 * L / 3): light(hall, 0, 3.9, z, 620, '#ffb468', .25)
    for z in (-1.5, -L / 2, -L + 1.5): light(hall, 0, 3.0, z, 190, '#ffbe7c', .3, False)
    show = group('pieces')
    # Every piece once, far to the side, on three shelves.
    shelf = [[('umbrella_stand', .9), ('bust', .9), ('trolley', 1.5), ('luggage', 1.4), ('laundry_cart', 1.5), ('bench', 2.0), ('radiator', 1.5), ('chandelier_fallen', 2.0), ('debris', 1.9)],
             [('telephone', .9), ('fire_bucket', 1.2), ('wall_clock', 1.0), ('mirror', 1.35), ('picture_a', 1.9), ('picture_b', 1.4), ('picture_c', 1.7), ('picture_d', 1.3)],
             [('guestdoor_a', 1.8), ('guestdoor_b', 1.8), ('guestdoor_open', 1.8), ('window', 2.0), ('alcove', 3.0), ('pilaster', .9), ('wainscot_worn', 3.3)]]
    for (row, y) in zip(shelf, (0, 1.6, 6.0)):
        x = 60 - sum(w for _, w in row) / 2
        for name, w in row: put(name, x + w / 2, 0, 0, 1, y, show); x += w
    lobby = group('reception')
    shell_of_room(lobby, 12.0, 24.0, wall, carpet, ceiling)
    for o in lobby.objects: o.location.x = 100
    put('lift_lobby', 100, 0, 180, 1, 0, lobby)
    put('stairs_lobby', 106, -7.0, -90, 1, 0, lobby)
    for x, z, w in ((97.2, 0, 180), (102.8, 0, 180)): put('pilaster', x, z, w, 1, 0, lobby)
    for k in range(4): put('beam', 100, -2.4 - 3.25 * k, 0, 12 / 10.5, 0, lobby)
    for k in range(3): put('coffer', 100, -4.0 - 3.25 * k, 0, 12 / 10.5, 0, lobby)
    for k in range(4): put('wainscot', 94, -1.6 - 3.25 * k, 90, 1, 0, lobby); put('cornice', 94, -1.6 - 3.25 * k, 90, 1, 0, lobby); put('pilaster', 94, -3.225 - 3.25 * k, 90, 1, 0, lobby)
    borrow('reception', 96.8, -8.5, 0, lobby)
    light(lobby, 100, 3.9, -4.5, 750, '#ffb468', .25); light(lobby, 100, 3.6, -11, 500, '#ffb468', .25)
    for s in (-1, 1): light(lobby, 100 + s * 1.42, 3.1, -.75, 22, '#ffc070', .1, False)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .24, .18, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .6
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12
    scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    studio = group('studio lamps')
    for x, y, z, watts in ((54, 6, 7, 900), (60, 7, 8, 900), (66, 6, 7, 900), (60, 2, 9, 700)): light(studio, x, y, z, watts, '#ffdcb0', .4, False)
    return scene, cam, {'hallway': hall, 'pieces': show, 'reception': lobby, 'studio lamps': studio}


SHOTS_ = {  # name: (rooms, from, to, vertical angle, width, height) in game axes
    'entrance': (('hallway',), (0, 1.7, -.9), (0, 2.15, -12), 66, 1280, 720), 'wall': (('hallway',), (-2.6, 1.7, -4.9), (-5.3, 1.45, -7.6), 62, 1280, 720), 'capital': (('hallway',), (-3.4, 2.6, -7.0), (-5.0, 4.1, -8.9), 40, 1000, 800), 'up': (('hallway',), (-1.6, 1.7, -6.6), (3.6, 4.6, -12.6), 66, 1280, 720),
    'back': (('hallway',), (1.2, 1.7, -20.6), (-1.2, 1.9, -10), 66, 1280, 720), 'right': (('hallway',), (-1.6, 1.7, -2.2), (5.2, 1.8, -6.4), 62, 1280, 720),
    'reception': (('reception',), (99.0, 1.7, -.9), (100.9, 1.85, -9), 68, 1280, 720), 'lift': (('reception',), (99.6, 1.7, -4.9), (100, 2.1, 0), 60, 1000, 800), 'stairs': (('reception',), (99.4, 1.7, -2.2), (105.0, 2.1, -8.0), 62, 1280, 720),
    'floor': (('pieces', 'studio lamps'), (58.5, 2.9, 15.5), (60, .82, 0), 8.6, 2400, 390), 'pictures': (('pieces', 'studio lamps'), (60, 3.9, 16.0), (60, 4.05, 0), 10.6, 2400, 640), 'tall': (('pieces', 'studio lamps'), (58.0, 8.6, 18.5), (60, 8.35, 0), 15.6, 2400, 760),
    'gas': (('hallway',), (3.6, 1.7, -15.0), (5.25, 2.5, -16.1), 62, 720, 640), 'near': (('hallway',), (-3.55, 1.5, -7.0), (-5.25, 1.0, -7.45), 62, 960, 640), 'leaf': (('hallway',), (-3.4, 1.55, -16.6), (-5.2, .95, -17.05), 66, 960, 720), 'late': (('hallway',), (-2.9, 1.6, -18.6), (-5.25, 1.9, -20.3), 66, 960, 720), 'late2': (('hallway',), (2.6, 1.6, -18.2), (5.25, 1.35, -18.9), 72, 960, 720), 'loft': (('hallway',), (1.2, 1.7, -7.9), (-.1, 4.5, -10.6), 60, 960, 640), 'worn': (('hallway',), (3.3, 1.5, -7.0), (5.25, .75, -7.3), 66, 960, 640),
    'bust': (('pieces', 'studio lamps'), (54.2, 1.75, 2.4), (54.72, 1.42, .2), 22, 700, 700), 'door': (('hallway',), (-3.1, 1.6, -15.2), (-5.2, .95, -17.2), 48, 1000, 760), 'alcove': (('hallway',), (-2.4, 1.7, -11.9), (-5.2, 1.25, -14.0), 58, 1000, 700), 'bench': (('pieces', 'studio lamps'), (60.0, 1.75, 4.2), (60.75, .55, .3), 32, 1100, 700)}


def pictures(scene, cam, groups):
    wanted = os.environ.get('SHOTS', ','.join(SHOTS_))
    for name in wanted.split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key, g in groups.items(): g.hide_render = key not in rooms
        cam.location = (at[0], -at[2], at[1])
        cam.data.sensor_fit, cam.data.angle = 'VERTICAL', math.radians(angle)
        cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        less = min(1, 960 / wide); scene.render.resolution_x, scene.render.resolution_y = round(wide * less), round(high * less)
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'hall-{name}.png')
        bpy.ops.render.render(write_still=True)
    for g in groups.values(): g.hide_render = False
    at, aim = SHOTS_['entrance'][1:3]  # leave the camera at the entrance of the assembled hallway
    cam.location, cam.data.angle = (at[0], -at[2], at[1]), math.radians(66)
    cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()


NAMES = ['wainscot', 'wainscot_worn', 'pilaster', 'cornice', 'beam', 'coffer', 'guestdoor_a', 'guestdoor_b', 'guestdoor_open', 'window', 'radiator', 'mirror', 'bust', 'trolley', 'luggage', 'telephone', 'umbrella_stand', 'bench', 'laundry_cart',
         'fire_bucket', 'wall_clock', 'picture_a', 'picture_b', 'picture_c', 'picture_d', 'chandelier_fallen', 'debris', 'alcove', 'lift_lobby', 'stairs_lobby', 'hat_rail', 'picture_turned', 'paper_torn', 'gas_bracket', 'hatch', 'plaster_hole']


def main():
    start(7)
    Kit.figured = True
    white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-moon': material('glow-moon', '#3f5878', .3, emit='#435c7e')}
    makers = [wainscot, lambda: wainscot('wainscot_worn', True), pilaster, cornice, beam, coffer, lambda: guestdoor('a'), lambda: guestdoor('b'), lambda: guestdoor('open'), window, radiator, mirror, bust, trolley, luggage, telephone, umbrella_stand,
              bench, laundry_cart, fire_bucket, wall_clock, picture_a, picture_b, picture_c, picture_d, chandelier_fallen, debris, alcove, lift_lobby, stairs_lobby, hat_rail, picture_turned, paper_torn, gas_bracket, hatch, plaster_hole]
    for make in makers:
        obj = make()
        if obj.name in ('lift_lobby', 'stairs_lobby'): thin(obj, .62)
        snap(obj)
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    count = check()
    got = scenes(count)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    pictures(*got)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'hall.blend'), compress=True)


if __name__ == '__main__':
    main()
