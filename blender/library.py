"""The great library of door 50: original set pieces, the room plan and its checks. Run with

    blender --background --factory-startup --threads 2 --python blender/library.py

Pieces are modelled once at the origin (metres, Z up, front toward -Y, which is +Z in the game) and exported to
src/assets/rooms/library.glb. The plan is in game coordinates (x right, y up, the room runs toward -z).
"""
import heapq
import json
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotel_kit import *

ROOMS = os.path.normpath(os.path.join(HERE, '..', 'src', 'assets', 'rooms'))
W, L, H = 34.0, 46.0, 11.0
rgb = lambda c: np.array(srgb(c))
WOOD, DARK, EDGE, HOLLOW = rgb('#6a3f2a'), rgb('#4a2a1c'), rgb('#9a6a42'), rgb('#22120c')
WINE, GOLD, STONE, PAGE, IRON = rgb('#6b1a22'), rgb('#c79a4a'), rgb('#6f6a62'), rgb('#c4ab7c'), rgb('#2a2625')
SPINES = ['#7a2226', '#5a181c', '#7a2226', '#6a4128', '#8a5a34', '#3a241a', '#2c4a34', '#28405c', '#a57c3c', '#5a181c', '#6a4128', '#c0a878', '#2a4a4a', '#4e2a44']
rng = random.Random(50)


class Piece:
    """Collects faces with a colour per vertex. Coordinates go through `self.at`, so parts can be turned and repeated."""

    def __init__(self, name):
        self.name, self.points, self.tones, self.faces, self.mats, self.soft, self.open, self.at, self.mat = name, [], [], [], [], [], [], Matrix(), 'walnut'

    def add(self, points, tones, ao=True):
        first = len(self.points)
        self.points += [self.at @ Vector(p) for p in points]
        self.tones += [np.asarray(t, float) for t in tones]
        self.open += [ao] * len(points)
        return first

    def face(self, points, tone, ao=True):
        tones = tone if isinstance(tone, list) else [tone] * len(points)
        first = self.add(points, tones, ao)
        self.tie(range(first, first + len(points)), False)

    def tie(self, loop, soft=True):
        self.faces.append(tuple(loop)); self.mats.append(self.mat); self.soft.append(soft)

    def box(self, size, at, tone, skip='', ao=True):
        (w, d, h), (x, y, z) = size, at
        a, b, c, e, f, g = x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - h / 2, z + h / 2
        sides = {'F': [(a, c, f), (b, c, f), (b, c, g), (a, c, g)], 'B': [(b, e, f), (a, e, f), (a, e, g), (b, e, g)], 'R': [(b, c, f), (b, e, f), (b, e, g), (b, c, g)],
                 'L': [(a, e, f), (a, c, f), (a, c, g), (a, e, g)], 'T': [(a, c, g), (b, c, g), (b, e, g), (a, e, g)], 'D': [(a, e, f), (b, e, f), (b, c, f), (a, c, f)]}
        for key, corners in sides.items():
            if key not in skip:
                self.face(corners, tone * (1.15 if key == 'T' else 1), ao)

    def sweep(self, path, profile, tone, closed=True, cap=False):
        """A moulding: `profile` [(out, up, brightness)] carried along a flat path with mitred corners."""
        pts, n = [Vector(p) for p in path], len(path)
        rings = []
        for out, up, *_ in profile:
            ring = []
            for i, p in enumerate(pts):
                a = (p - pts[i - 1]).normalized() if closed or i else (pts[1] - p).normalized()
                b = (pts[(i + 1) % n] - p).normalized() if closed or i < n - 1 else a
                m = Vector((a.y + b.y, -a.x - b.x)) / max(0.3, 1 + a.dot(b))
                ring.append((p.x + m.x * out, p.y + m.y * out, up))
            rings.append(ring)
        for k in range(len(rings) - 1):
            shade = tone * (profile[k + 1][2] if len(profile[k + 1]) > 2 else 1)
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                self.face([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], shade)
        if cap:
            self.face(rings[-1], tone * (cap if cap is not True else 1))

    def turn(self, profile, tone, sides=10, arc=1.0, flute=0.0):
        """Turned wood or metal: [(radius, height, brightness)] spun round Z."""
        n = sides if arc == 1 else sides + 1
        rows = []
        for r, z, *t in profile:
            ring = [(r * (1 - flute * (i % 2)) * math.cos(a), r * (1 - flute * (i % 2)) * math.sin(a), z) for i, a in ((i, i / sides * math.tau * arc) for i in range(n))]
            rows.append(self.add(ring, [tone * (t[0] if t else 1) * (1 - 2.5 * flute * (i % 2)) for i in range(n)]))
        for a, b, low, high in zip(rows, rows[1:], profile, profile[1:]):
            for i in range(sides):
                j = (i + 1) % n
                loop = [a + i, a + j, b + j, b + i]
                if low[0] < 1e-4: loop = [a, b + j, b + i]
                elif high[0] < 1e-4: loop = [a + i, a + j, b]
                self.tie(loop)

    def pipe(self, points, radius, tone, sides=5):
        pts = [Vector(p) for p in points]
        size = radius if callable(radius) else lambda t: radius
        side, rows = None, []
        for i, p in enumerate(pts):
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
            up = along.cross(side)
            rows.append(self.add([p + (side * math.cos(a) + up * math.sin(a)) * size(i / (len(pts) - 1)) for a in (k / sides * math.tau for k in range(sides))], [tone] * sides))
        for a, b in zip(rows, rows[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self.tie((a + i, a + j, b + j, b + i))

    def plate(self, outline, thick, tone, back=False):
        """A flat cut-out standing `thick` proud of the plane."""
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) < 0: outline = outline[::-1]
        n = len(outline)
        self.face([(x, y, thick) for x, y in outline], tone * 1.1)
        for i in range(n):
            (a, b), (c, d) = outline[i], outline[(i + 1) % n]
            self.face([(a, b, 0), (c, d, 0), (c, d, thick), (a, b, thick)], tone * 0.8)
        if back:
            self.face([(x, y, 0) for x, y in reversed(outline)], tone)

    def moved(self, loc=(0, 0, 0), rot=(0, 0, 0)):
        turn = Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
        return Within(self, Matrix.Translation(loc) @ turn)

    def wall(self, loc=(0, 0, 0), rot=0):
        """Draw on an upright surface: x right, y up, z toward the viewer (-Y)."""
        return self.moved(loc, (90, 0, rot))

    def build(self, reach=0.5, floor=0.22, lamps=()):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points, [], self.faces)
        names = list(dict.fromkeys(self.mats))
        for name in names: mesh.materials.append(MATS[name])
        mesh.polygons.foreach_set('material_index', [names.index(m) for m in self.mats])
        mesh.polygons.foreach_set('use_smooth', self.soft)
        mesh.update()
        solid = [f for f, m in zip(self.faces, self.mats) if not m.startswith('glow')]
        tree = BVHTree.FromPolygons(self.points, solid)
        golden = math.pi * (3 - math.sqrt(5))
        dirs = [Vector((math.cos(i * golden) * math.sqrt(1 - z * z), math.sin(i * golden) * math.sqrt(1 - z * z), z)) for i, z in ((i, (i + 0.5) / 14) for i in range(14))]
        colours = np.ones((len(self.points), 4))
        for i, (v, tone, ao) in enumerate(zip(mesh.vertices, self.tones, self.open)):
            light = 1.0
            if ao:
                q, start_at = v.normal.to_track_quat('Z', 'X'), v.co + v.normal * 0.008
                seen = sum(1.0 if hit is None else hit / reach for hit in (tree.ray_cast(start_at, q @ d, reach)[3] for d in dirs)) / 14
                light = floor + (1 - floor) * seen ** 1.2
            colour = tone * light
            for spot, colour_of, strength, radius in lamps:
                way = Vector(spot) - v.co
                colour = colour + tone * colour_of * strength * max(0, v.normal.dot(way.normalized())) * max(0, 1 - way.length / radius) ** 2
            colours[i, :3] = np.clip(colour, 0, 1)
        layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        layer.data.foreach_set('color', colours.ravel())
        mesh.color_attributes.active_color = layer
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Within:
    def __init__(self, piece, matrix): self.piece, self.matrix = piece, matrix
    def __enter__(self): self.old = self.piece.at; self.piece.at = self.old @ self.matrix
    def __exit__(self, *_): self.piece.at = self.old


def rect(w, h, x=0, y=0): return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
def arch(w, h, x=0, y=0, n=8, rise=None):
    rise = rise or w / 2
    return [(x - w / 2, y), (x + w / 2, y)] + [(x + w / 2 * math.cos(a), y + h - rise + rise * math.sin(a)) for a in (k / n * math.pi for k in range(n + 1))]
RAISED = [(0, 0, 1), (0, .02, 1.3), (-.02, .025, 1.5), (-.035, .004, .7), (-.07, .004, .7), (-.10, .02, 1.25)]


def keyhole(p, x, y, s=1.0, scrolls=True):
    """The hotel's crest: a brass-coloured shield with a keyhole, between two carved scrolls."""
    shield = [(x + a * s, y + b * s) for a, b in ((0, -.17), (.09, -.10), (.12, .04), (.08, .14), (0, .17), (-.08, .14), (-.12, .04), (-.09, -.10))]
    p.sweep(shield, [(0, 0), (0, .03, 1.2), (-.025 * s, .045, 1.3), (-.035 * s, .03, .8)], GOLD, cap=.75)
    hole = [(x + .035 * s * math.cos(a), y + .03 * s + .035 * s * math.sin(a)) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(x - .035 * s, y - .09 * s), (x + .035 * s, y - .09 * s)]
    p.face([(a, b, .034) for a, b in hole], HOLLOW * .3, False)
    for way in (-1, 1) if scrolls else ():
        path = [(x + way * a * s, y + b * s, .02) for a, b in ((.12, -.06), (.22, -.10), (.34, -.04), (.40, .05), (.35, .11), (.29, .07), (.32, .02))]
        p.pipe(path, lambda t: .03 * s * (1 - .55 * t), EDGE, 3)


def books(p, x0, x1, z, y, clear, rich, tops, deep=.26):
    """A shelf of books: sets, single volumes, leaning ones, piles and gaps."""
    x, row = x0 + rng.uniform(0, .04), []
    while x < x1 - .05:
        kind = rng.random()
        tone = rgb(rng.choice(SPINES)) * rng.uniform(.75, 1.25)
        wide, tall = rng.uniform(.075, .135) * (1 if rich or tops else 1.7 if clear > .5 else 1.35), clear * rng.uniform(.62, .93)
        if kind < .10: x += rng.uniform(.06, .2); row.append(None); continue
        if kind < .17 and x1 - x > .4:  # a pile lying flat
            up, w = z, rng.uniform(.27, .34)
            for _ in range(rng.randint(2, 4)):
                h, t, o = rng.uniform(.045, .08), rgb(rng.choice(SPINES)), rng.uniform(-.015, .015)
                p.box((w, deep, h), (x + w / 2 + o, y + deep / 2, up + h / 2), t, 'BD'); up += h
            x += w + .02; row.append(None); continue
        if kind < .26 and row and row[-1] and x1 - x > .3:
            a, w, h = rng.uniform(.14, .3), wide, tall * .95
            q = [(x + w * math.cos(a) * 0 + h * math.sin(a) * 0, 0)]
            foot = x + h * math.sin(a)
            c = [(foot, 0), (foot + w * math.cos(a), w * math.sin(a)), (foot + w * math.cos(a) - h * math.sin(a), w * math.sin(a) + h * math.cos(a)), (foot - h * math.sin(a), h * math.cos(a))]
            p.face([(cx, y, z + cz) for cx, cz in c], [tone * 1.1, tone * .6, tone * .6, tone * 1.1])
            p.face([(c[1][0], y, z + c[1][1]), (c[1][0], y + deep, z + c[1][1]), (c[2][0], y + deep, z + c[2][1]), (c[2][0], y, z + c[2][1])], tone * .7)
            x = c[1][0] + .01; row.append(None); continue
        for _ in range(rng.randint(3, 6) if kind > .6 else 1):
            if x + wide > x1: break
            row.append((x, wide, tall, y + (0 if kind > .6 else rng.uniform(0, .035)), tone, kind)); x += wide + .002
    for i, book in enumerate(row):
        if not book: continue
        x, w, h, front, tone, kind = book
        if rich:
            first = p.add([(x + w * u, front - (.012 if u == .5 else 0), z + v) for v in (0, h) for u in (0, .5, 1)], [tone * s for s in (.4, .95, .35, .6, 1.25, .5)])
            p.tie((first, first + 1, first + 4, first + 3)); p.tie((first + 1, first + 2, first + 5, first + 4))
            if kind % .1 < .055:
                mark = GOLD if kind % .01 < .006 else HOLLOW
                p.face([(x + w * .2, front - .013, z + h * .66), (x + w * .8, front - .013, z + h * .66), (x + w * .8, front - .013, z + h * .80), (x + w * .2, front - .013, z + h * .80)], mark)
        else:
            p.face([(x, front, z), (x + w, front, z), (x + w, front, z + h), (x, front, z + h)], [tone * 1.0, tone * .4, tone * .6, tone * 1.25])
        if tops:
            p.face([(x, front, z + h), (x + w, front, z + h), (x + w, front + deep, z + h), (x, front + deep, z + h)], [tone, tone, PAGE * .8, PAGE * .8])
        for way, other in ((0, row[i - 1] if i else None), (1, row[i + 1] if i + 1 < len(row) else None)):
            low = other[2] if other else 0
            if h - low > (.05 if rich or tops else .16):
                e = x + w * way
                q = [(e, front, z + low), (e, front + deep, z + low), (e, front + deep, z + h), (e, front, z + h)]
                p.face(q if way else q[::-1], tone * .6)


def bookcase(name, seed):
    """Double-sided, 3.6 long, 1.0 deep, 3.4 tall (3.75 with its crest)."""
    rng.seed(seed)
    p = Piece(name)
    p.sweep(rect(3.6, 1.0), [(0, 0), (0, .11), (-.03, .13, 1.5), (-.05, .14), (-.05, .57), (-.01, .59, .8), (0, .61, 1.5), (0, .64, 1.2), (-.1, .642, 1.2)], WOOD)
    p.sweep(rect(3.4, .9), [(-.06, 3.03, .6), (.0, 3.03, .7), (.0, 3.07), (.03, 3.09, 1.4), (.03, 3.2, .8), (.06, 3.22, 1.5), (.1, 3.33), (.1, 3.38, 1.5), (-.1, 3.42, 1.2)], WOOD, cap=.6)
    for way in (0, 180):
        with p.moved(rot=(0, 0, way)):
            with p.wall((0, -.45, 0)):
                for x in (-1.12, 0, 1.12): p.sweep(rect(.98, .36, x, .355), [(0, 0), (-.02, .025, 1.5), (-.05, .004, .7), (-.09, .02, 1.25)], WOOD, cap=1.2)
                for x in (-1.64, 1.64): p.sweep(rect(.12, 2.4, x, 1.84), [(0, 0), (0, .02, 1.3), (-.03, .02, 1.2), (-.035, .005, .5)], WOOD, cap=.7)
                for k in range(10): p.box((.16, .07, .03), (-1.53 + k * .34, 3.145, .045), EDGE, 'BT')
            for x in (-.535, .535): p.box((.07, .4, 2.4), (x, -.25, 1.84), WOOD, 'BTD')
            for way2 in (-1, 1): p.box((.02, .4, 2.4), (way2 * 1.58, -.25, 1.84), DARK, 'BTDF')
            p.face([(-1.6, -.05, .64), (1.6, -.05, .64), (1.6, -.05, 3.04), (-1.6, -.05, 3.04)], HOLLOW * .5, False)
            for row in range(5):
                z = .66 + row * .48
                if row: p.box((3.18, .36, .035), (0, -.25, z - .017), EDGE * .9, 'BLR')
                for x in (-1.57, -.5, .57): books(p, x, x + 1.0, z, -.415, .44, row == 2, row < 2)
    for way in (0, 180):
        with p.moved(rot=(0, 0, way)):
            with p.wall((0, 0, 0)): keyhole(p, 0, 3.58, 1.0, way == 0)
    return p.build(.4)


def endcap():
    """Dresses the end of a run: arched panel, brass number, reading lamp and a ledge that can hold a code book."""
    p = Piece('endcap')
    p.box((.96, .02, .64), (0, -.01, .32), DARK, 'BD')
    p.box((.98, .16, 2.36), (0, .05, 1.84), WOOD, 'B')
    with p.wall((0, -.03, 0)):
        p.sweep(arch(.70, 1.66, 0, 1.28, 7), [(.05, .03), (.02, .045, 1.6), (-.01, .004, .8)], WOOD, cap=False)
        p.face([(x, y, .004) for x, y in arch(.68, 1.64, 0, 1.29, 7)], WINE)
        for x in (-.44, .44): p.sweep(rect(.075, 2.2, x, 1.84), [(0, 0), (-.008, .04, 1.4)], WOOD, cap=1.1)
    with p.wall((0, -.02, 0)): p.sweep(rect(.74, .42, 0, .33), [(0, 0), (-.02, .025, 1.5), (-.05, .004, .7), (-.09, .02, 1.25)], WOOD, cap=1.2)
    p.sweep([(-.36, -.03), (-.36, -.24), (.36, -.24), (.36, -.03)], [(-.03, 1.05), (0, 1.09, 1.2), (0, 1.12, 1.6)], EDGE, False)
    p.face([(-.36, -.24, 1.12), (.36, -.24, 1.12), (.36, -.03, 1.12), (-.36, -.03, 1.12)], EDGE)
    p.face([(-.33, -.03, 1.05), (.33, -.03, 1.05), (.33, -.21, 1.05), (-.33, -.21, 1.05)], DARK)
    for x in (-.25, .25):
        with p.moved((x - .025, -.03, 1.05), (90, 0, 90)): p.plate([(0, 0), (-.17, 0), (-.17, -.05), (-.06, -.12), (-.03, -.24), (0, -.27)][::-1], .05, WOOD, True)
    with p.wall((0, -.05, 0)): keyhole(p, 0, 1.95, .8)
    p.mat = 'brass'
    p.pipe(curve([(0, -.04, 2.62), (0, -.14, 2.74), (0, -.26, 2.72), (0, -.29, 2.62)], 1), .014, GOLD, 3)
    with p.moved((0, -.29, 2.44)): p.turn([(.13, 0, .7), (.12, .03), (.07, .13), (.02, .19)], GOLD, 8)
    p.mat = 'glow-lamp'
    with p.moved((0, -.29, 2.38)): p.turn([(0, 0), (.055, .03), (.03, .1)], PAGE, 6)
    return p.build(.35, lamps=[((0, -.33, 2.36), np.array([1, .72, .4]), 2.6, 1.9)])


def wallcase(name, seed):
    """One 4 m bay, two storeys: cupboards, arched shelves, the band behind the gallery floor, upper shelves, cornice."""
    rng.seed(seed)
    p = Piece(name)
    line = [(-2, -.5), (2, -.5)]
    p.sweep(line, [(0, 0), (0, .14), (-.03, .16, 1.5), (-.04, .17), (-.04, .88), (0, .92, 1.4), (0, .96, 1.6), (-.12, .962, 1.2)], WOOD, False)
    p.sweep(line, [(-.12, 3.98, .7), (-.1, 4.02, 1.4), (-.1, 4.2, .8), (-.05, 4.24, 1.5), (0, 4.36), (0, 4.56, 1.2)], WOOD, False)
    p.sweep(line, [(0, 4.9, .8), (0, 5.02), (-.1, 5.04, 1.4)], WOOD, False)
    p.sweep(line, [(-.12, 9.5, .6), (-.06, 9.55, 1.5), (-.06, 9.85, .8), (.0, 9.92, 1.5), (0, 10.02, 1.2), (-.4, 10.05)], WOOD, False)
    p.box((4, .5, .34), (0, -.25, 4.73), DARK, 'BLRTD')
    with p.wall((0, -.46, 0)):
        for x in (-1.32, 0, 1.32): p.sweep(rect(1.12, .56, x, .53), [(0, 0), (-.02, .025, 1.5), (-.05, .004, .7), (-.09, .02, 1.25)], WOOD, cap=1.2)
    with p.wall((0, -.40, 0)):
        for k in range(12): p.box((.14, .1, .04), (-1.83 + k * .333, 4.11, .02), EDGE, 'BT')
        for x in (-1.32, 0, 1.32):  # arched heads
            top = [(x + .58 * math.cos(a), 3.7 + .22 * math.sin(a), 0) for a in (k / 6 * math.pi for k in range(7))]
            p.face([(x + .58, 3.98, 0), (x - .58, 3.98, 0), *reversed(top)], WOOD * 1.1)
    p.face([(-2, -.08, .96), (2, -.08, .96), (2, -.08, 4.0), (-2, -.08, 4.0)], HOLLOW * .5, False)
    p.face([(-2, -.08, 5.0), (2, -.08, 5.0), (2, -.08, 9.5), (-2, -.08, 9.5)], HOLLOW * .5, False)
    for x in (-1.95, -.66, .66, 1.95):
        w = .1 if abs(x) > 1 else .16
        for z, h in ((2.47, 3.02), (7.27, 4.46)): p.box((w, .33, h), (x, -.245 - .01, z), WOOD, 'BTD')
    for row in range(6):
        z = .965 + row * .5
        if row: p.box((4, .32, .035), (0, -.24, z - .017), EDGE * .9, 'BLR')
        for x in (-1.9, -.58, .74): books(p, x, x + 1.16, z, -.375, .45, row == 1, row < 2)
    for row in range(7):
        z = 5.04 + row * .635
        if row: p.box((4, .32, .05), (0, -.24, z - .025), EDGE * .8, 'BLRT')
        for x in (-1.9, -.58, .74): books(p, x, x + 1.16, z, -.375, .58, False, False)
    return p.build(.4)


def panel():
    p = Piece('panel')
    p.sweep([(-1, -.05), (1, -.05)], [(0, 0), (.03, 0), (.03, .2), (0, .24, 1.5), (0, 1.2), (.04, 1.25, 1.5), (.04, 1.3, 1.3), (0, 1.32), (0, 4.3), (.05, 4.4, 1.4), (.05, 4.55, 1.2)], WOOD, False)
    with p.wall((0, -.05, 0)):
        for x in (-.5, .5):
            p.sweep(rect(.82, .78, x, .72), RAISED, WOOD, cap=1.2)
            p.sweep(arch(.82, 2.75, x, 1.45, 8, .3), [(0, 0), (0, .03, 1.4), (-.04, .03, 1.5), (-.06, .005, .7)], WOOD, cap=False)
            p.face([(a, b, .006) for a, b in arch(.72, 2.66, x, 1.5, 8, .27)], WINE * .8)
    return p.build(.4)


def window():
    """Upper-storey bay, 4 wide, origin at the underside of the gallery floor (4.55 above the ground)."""
    p = Piece('window')
    p.box((4, .5, .35), (0, -.25, .175), DARK, 'B')
    front, glass = -.34, -.10
    hole = arch(2.5, 4.5, 0, .85, 12)
    p.sweep([(-2, front), (2, front)], [(0, .35), (0, .85)], WOOD, False)
    with p.wall((0, front, 0)):
        right = [(1.25, .85, 0), (2, .85, 0), (2, 5.9, 0), (0, 5.9, 0)] + [(a, b, 0) for a, b in reversed(hole[2:9])]
        p.face(right[:-1] if right[-1][:2] == right[0][:2] else right, DARK)
        left = [(-2, .85, 0), (-1.25, .85, 0)] + [(a, b, 0) for a, b in reversed(hole[8:-1])] + [(0, 5.9, 0), (-2, 5.9, 0)]
        p.face(left, DARK)
        p.sweep(hole, [(.16, 0), (.16, .05, 1.3), (.06, .08, 1.6), (0, .04, 1.2), (0, -.24, .7)], WOOD)
        for x in (-1.75, 1.75): p.sweep(rect(.3, 4.4, x, 3.2), RAISED[:4], WOOD, cap=1.1)
        p.sweep([(-2, 5.5), (2, 5.5), (2, 5.9), (-2, 5.9)], [(0, 0), (0, .1, 1.4), (-.05, .14, 1.6)], WOOD, cap=1.0)
    with p.wall((0, glass, 0)):
        for x in (-.42, .42): p.box((.07, 4.3, .07), (x, 2.9, .035), DARK, 'BTD')
        for y in (1.7, 2.6, 3.5, 4.3): p.box((2.5, .05, .05), (0, y, .025), DARK, 'BLR')
        p.sweep([(.3 * math.cos(a), 4.72 + .3 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))], [(.03, 0), (.03, .07, 1.3), (-.03, .07, 1.2), (-.03, 0)], WOOD)
        for i in range(6):
            for j in range(10):
                p.mat = 'glow-moon' if rng.random() < .45 else 'glow-night'
                x, y = -1.27 + i * .425, .84 + j * .455
                p.face([(x, y, -.02), (x + .41, y, -.02), (x + .41, y + .44, -.02), (x, y + .44, -.02)], STONE)
        p.mat = 'walnut'
        p.face([(-1.3, .8, -.03), (1.3, .8, -.03), (1.3, 5.5, -.03), (-1.3, 5.5, -.03)], IRON * .3, False)
    for w in (-1, 1):  # velvet drapes, tied back
        n, rows = 8, []
        for z, near, far, bulge in ((5.3, .12, 1.5, .05), (3.2, .72, 1.5, .05), (2.0, 1.12, 1.45, .03), (.75, .95, 1.6, .05)):
            rows.append(p.add([(w * (near + (far - near) * i / n), front - .1 - bulge * (i % 2), z) for i in range(n + 1)], [WINE * (1.3 if i % 2 else .45) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                q = (b + i, b + i + 1, a + i + 1, a + i)
                p.tie(q if w > 0 else q[::-1])
    return p.build(.4, lamps=[((0, -.9, 3.2), np.array([.5, .75, 1.3]), .9, 3)])


def baluster(p, x, y, z, h, tone, sides=4):
    with p.moved((x, y, z)): p.turn([(.03, 0), (.046, h * .36, 1.3), (.02, h, 1.1)], tone, 3)


def gallery(name, gate=False):
    """A 4 m bay of balcony, origin at the wall, at the underside of its floor (y = 4.55). Its edge is 2.74 from the wall."""
    p = Piece(name)
    p.face([(-2, -2.74, .35), (2, -2.74, .35), (2, -.502, .35), (-2, -.502, .35)], WINE * .6)
    p.sweep([(-2, -2.74), (2, -2.74)], [(-.3, -.02, .7), (-.02, -.02, .7), (0, 0, 1.4), (0, .07), (-.02, .09, 1.4), (-.02, .24, .7), (0, .26, 1.5), (0, .35, 1.3)], WOOD, False)
    p.face([(-2, -.502, 0), (2, -.502, 0), (2, -2.5, 0), (-2, -2.5, 0)], DARK * .8)
    with p.moved((0, -1.5, 0), (180, 0, 0)):
        for x in (-1, 1): p.sweep(rect(1.7, 1.7, x, 0), [(.08, 0), (.06, .07, 1.4), (-.03, .02, .8)], WOOD, cap=.7)
    for x in (-1, 1):
        with p.moved((x - .08, -.52, 0), (90, 0, 90)):
            p.plate([(0, 0), (-.95, 0), (-.95, -.09), (-.6, -.15), (-.3, -.42), (0, -.6)][::-1], .16, WOOD, True)
        post = 1 if not gate else .8
        q = x * post
        p.box((.14, .14, 1.02), (q, -2.64, .86), WOOD, 'D')
        with p.moved((q, -2.64, 1.37)): p.turn([(.1, 0), (.04, .05), (.08, .13, 1.3), (0, .2)], EDGE, 5)
        p.sweep([(x * 2, -2.7), (x * 2, -2.58), (q, -2.58), (q, -2.7)][::x], [(0, 1.2), (.03, 1.24, 1.4), (.03, 1.28, 1.6), (0, 1.31, 1.4)], EDGE, cap=1.4)
        p.box((abs(2 - post), .07, .06), (x * (1 + post / 2), -2.64, .45), WOOD, 'LR')
        for k in range(4 if not gate else 5): baluster(p, x * (post + .16 + k * (.23 if not gate else .24)), -2.64, .48, .74, WOOD)
    if not gate:
        p.box((1.86, .12, .1), (0, -2.64, 1.25), EDGE, 'LR'); p.box((1.86, .07, .06), (0, -2.64, .45), WOOD, 'LR')
        for k in range(6): baluster(p, -.75 + k * .3, -2.64, .48, .74, WOOD)
    return p.build(.4)


def gallery_corner():
    """Fills a 3 x 3 m corner: origin in the corner of the room, reaching toward +X and -Y."""
    p = Piece('gallery_corner')
    plan = [(0, 0), (0, -3), (2.74, -3), (2.74, -2.74), (3, -2.74), (3, 0)]
    p.face([(x, y, .35) for x, y in plan], WINE * .6); p.face([(x, y, 0) for x, y in reversed(plan)], DARK * .8)
    p.sweep(plan[2:5], [(-.02, 0), (0, 0, 1.4), (0, .24, .8), (0, .35, 1.4)], WOOD, False)
    with p.moved((1.4, -1.4, 0), (180, 0, 0)): p.sweep(rect(2, 2), [(.08, 0), (.08, .07, 1.2), (0, .07, 1.5), (-.04, .02, .8)], WOOD, cap=.7)
    p.box((.16, .16, 1.05), (2.64, -2.64, .87), WOOD, 'D')
    with p.moved((2.64, -2.64, 1.4)): p.turn([(.12, 0), (.12, .03, 1.4), (.03, .05), (.09, .15, 1.3), (0, .24)], EDGE, 8)
    for size, at in (((.12, .28, .1), (2.64, -2.86, 1.25)), ((.28, .12, .1), (2.86, -2.64, 1.25))): p.box(size, at, EDGE)
    for turn, spot in ((0, (1.5, 0)), (90, (0, -1.5))):  # panelling on both walls, both storeys
        with p.wall((spot[0], spot[1], 0), turn):
            for x in (-.72, .72):
                for y, h in ((-4.5, 1.2), (-3.2, 3.0), (.5, 1.2), (1.8, 3.6)): p.sweep(rect(1.3, h - .06, x, y + h / 2), [(.05, 0), (.05, .03), (0, .06, 1.4), (-.03, .06, 1.5), (-.06, .03, .7)], WOOD, cap=1.0)
    return p.build(.5)


def column():
    p = Piece('column')
    foot = [(0, 0), (0, .5), (-.02, .53, 1.5), (-.05, .55, 1.3)]
    p.sweep(rect(.5, .5), foot, WOOD, cap=1.1)
    with p.wall((0, -.25, 0)): pass
    for turn in range(0, 360, 90):
        with p.moved(rot=(0, 0, turn)), p.wall((0, -.248, 0)): p.sweep(rect(.34, .34, 0, .25), RAISED[:4], WOOD, cap=1.2)
    p.turn([(.22, .55), (.22, .6, 1.4), (.18, .64), (.21, .7, 1.4), (.17, .74)], EDGE, 12)
    p.turn([(.175, .74), (.175, 2.4), (.15, 4.0)], WOOD * 1.1, 12, flute=.14)
    p.turn([(.16, 4.0), (.18, 4.04, 1.5), (.155, 4.1), (.17, 4.2), (.24, 4.38, 1.5)], EDGE, 8)
    p.sweep(rect(.48, .48), [(-.1, 4.36, .7), (0, 4.38), (0, 4.5), (-.03, 4.53, 1.4), (-.03, 4.86), (0, 4.9, 1.5), (0, 5.0), (-.06, 5.04, 1.4)], WOOD, cap=1.0)
    p.turn([(.16, 5.04), (.14, 5.12, 1.4), (.14, 7.5), (.12, 9.5)], WOOD * 1.1, 10, flute=.14)
    p.turn([(.13, 9.5), (.15, 9.55, 1.5), (.13, 9.62), (.15, 9.8), (.22, 10.05, 1.5)], EDGE, 8)
    p.box((.5, .5, .3), (0, 0, 10.2), WOOD)
    
    return p.build(.4)


def beam():
    """A roof truss across the hall, resting on two columns 28 m apart. Origin on the ceiling."""
    p = Piece('beam')
    p.box((28.5, .42, .6), (0, 0, -.3), DARK, 'T')
    p.box((28.5, .5, .08), (0, 0, -.56), EDGE, 'T')
    for w in (-1, 1):
        for reach, drop in ((2.6, 2.0),):
            path = [(w * (13.75 - reach * math.sin(a)), 0, -.6 - drop * math.cos(a)) for a in (k / 7 * math.pi / 2 for k in range(8))]
            p.pipe(path, .13, WOOD, 6)
    for x in range(-12, 13, 4):
        with p.moved((x, 0, -.6), (180, 0, 0)): p.turn([(.2, 0), (.2, .04, 1.4), (.08, .1), (.1, .16, 1.3), (0, .24)], GOLD, 8)
    return p.build(.4)


def stairs():
    """Spiral stair, radius 1.22, its landing reaching the gallery edge behind it (+Y). Climbs to 4.9."""
    p = Piece('stairs')
    n, rise = 21, 4.9 / 22
    first = 90 - 14 - n * 24
    for i in range(n):
        a, b, z = math.radians(first + i * 24), math.radians(first + i * 24 + 27), (i + 1) * rise
        spot = lambda r, t, h: (r * math.cos(t), r * math.sin(t), h)
        top, low = [spot(.08, a, z), spot(1.2, a, z), spot(1.2, b, z), spot(.08, b, z)], [spot(.08, a, z - .06), spot(1.2, a, z - .06), spot(1.2, b, z - .06), spot(.08, b, z - .06)]
        p.face(top, WINE); p.face(low[::-1], WOOD)
        for k in range(3): p.face([low[k], low[k + 1], top[k + 1], top[k]], EDGE)
        baluster(p, 1.13 * math.cos((a + b) / 2), 1.13 * math.sin((a + b) / 2), z, .9, IRON * 2, 3)
    p.box((1.3, 1.2, .1), (0, .81, 4.85), WOOD); p.box((.05, 1.0, .06), (.62, .9, 5.8), EDGE); p.box((.05, 1.0, .06), (-.62, .9, 5.8), EDGE)
    for x in (-.62, .62):
        for k in range(4): baluster(p, x, .45 + k * .28, 4.9, .9, IRON * 2, 3)
    p.turn([(.2, 0), (.2, .08, 1.3), (.1, .14), (.08, .2), (.08, 5.7), (.14, 5.76, 1.4), (.05, 5.82), (.13, 5.95, 1.4), (0, 6.1)], WOOD, 10)
    path = [(1.13 * math.cos(math.radians(first + 13 + i * 24)), 1.13 * math.sin(math.radians(first + 13 + i * 24)), (i + 1) * rise + .93) for i in range(n)]
    p.mat = 'brass'
    p.pipe(curve(path, 2), .03, GOLD, 5)
    return p.build(.4)


def ladder():
    """Rolling ladder and 4 m of rail, for the front of a wallcase (same origin as the wallcase)."""
    p = Piece('ladder')
    foot, top = Vector((0, -1.2, .1)), Vector((0, -.62, 3.95))
    for x in (-.24, .24):
        p.pipe([foot + Vector((x, 0, 0)), top + Vector((x, 0, 0))], .035, EDGE, 4)
    for k in range(11):
        c = foot.lerp(top, (k + .6) / 11.6)
        p.box((.46, .11, .03), c, WOOD)
    p.mat = 'brass'
    p.pipe([(-1.98, -.57, 3.9), (1.98, -.57, 3.9)], .018, GOLD, 5)
    for x in (-1.3, 1.3): p.box((.04, .06, .05), (x, -.54, 3.9), GOLD)
    for x in (-.24, .24):
        with p.moved((x - .02, -1.2, .08), (0, 90, 0)): p.turn([(0, 0), (.08, 0), (.08, .04), (0, .04)], GOLD, 8)
        p.pipe([(x, -.62, 3.93), (x, -.6, 4.0), (x, -.55, 3.94)], .014, GOLD, 4)
    return p.build(.3)


def lamp_on(p, x, y, z):
    p.mat = 'brass'
    with p.moved((x, y, z)):
        p.turn([(.1, 0), (.1, .02, 1.3), (.03, .04), (.015, .1), (.025, .16, 1.3), (.012, .22), (.012, .34)], GOLD, 8)
    p.mat = 'glow-shade'
    n, rows = 6, []
    for k in range(n + 1):
        a = k / n * math.pi
        rows.append(p.add([(x + s * .17, y - .085 * math.cos(a), z + .32 + .085 * math.sin(a)) for s in (-1, 1)], [STONE] * 2))
    for a, b in zip(rows, rows[1:]): p.tie((a, a + 1, b + 1, b))
    p.face([(x - .17, y - .085, z + .32), (x - .17, y + .085, z + .32), (x + .17, y + .085, z + .32), (x + .17, y - .085, z + .32)], STONE)
    p.mat = 'walnut'


def book_flat(p, x, y, z, turn, w, d, h, tone):
    with p.moved((x, y, z), (0, 0, turn)):
        p.box((w - .02, d - .02, h - .016), (0, 0, h / 2), PAGE, 'TD')
        p.box((w, d, .01), (0, 0, h - .005), tone, 'D'); p.box((w, d, .01), (0, 0, .005), tone, 'D'); p.box((.012, d, h), (-w / 2, 0, h / 2), tone * .8, 'TD')


def table():
    p = Piece('table')
    p.sweep(rect(3.0, 1.2), [(-.12, .60, .5), (-.12, .70), (-.04, .71, .8), (0, .73, 1.5), (0, .77, 1.6), (-.02, .785, 1.5), (-.1, .785, 1.2), (-.11, .781, .5)], WOOD, cap=False)
    p.sweep(rect(2.78, .98), [(0, .781), (-.02, .781)], GOLD, cap=False)
    p.face([(-1.37, -.47, .781), (1.37, -.47, .781), (1.37, .47, .781), (-1.37, .47, .781)], rgb('#2c4a38'))
    for x in (-1.25, 1.25):
        for y in (-.42, .42):
            with p.moved((x, y, 0)): p.turn([(.05, 0), (.07, .05, 1.3), (.035, .1), (.06, .3), (.075, .42, 1.3), (.04, .52), (.07, .58, 1.4), (.07, .68)], WOOD, 8)
        p.box((.07, .8, .07), (x, 0, .16), WOOD)
    p.box((2.5, .07, .07), (0, 0, .16), WOOD)
    for x in (-.75, .75): lamp_on(p, x, 0, .785)
    r = random.Random(4)
    for x, y, n in ((-1.15, .2, 3), (.15, -.25, 2), (1.2, -.2, 4)):
        z = .785
        for _ in range(n):
            h = r.uniform(.04, .08); book_flat(p, x + r.uniform(-.02, .02), y, z, r.uniform(-25, 25), r.uniform(.2, .26), r.uniform(.28, .34), h, rgb(r.choice(SPINES))); z += h
    for s in (-1, 1): p.face([(-.3, -.42, .80), (-.3 + s * .2, -.42, .812), (-.3 + s * .2, -.14, .812), (-.3, -.14, .80)][::s], [PAGE * .6, PAGE * 1.3, PAGE * 1.3, PAGE * .6], False)
    return p.build(.35, lamps=[((x, y, 1.1), np.array([.8, 1.1, .6]), 1.6, 1.0) for x in (-.75, .75) for y in (-.05, .05)])


def chair():
    p = Piece('chair')
    for x in (-.2, .2):
        with p.moved((x, -.2, 0)): p.turn([(.02, 0), (.03, .12), (.022, .2), (.034, .4, 1.3)], WOOD, 5)
        p.pipe([(x, .23, 0), (x, .2, .42), (x * 1.03, .22, .75), (x * 1.06, .29, 1.08)], .024, WOOD, 4)
    p.sweep(rect(.48, .46), [(-.03, .38, .6), (0, .40), (0, .44, 1.5), (-.03, .45, 1.2)], WOOD)
    p.sweep(rect(.42, .40), [(0, .45), (-.03, .49, 1.3), (-.1, .505, 1.3)], WINE, cap=1.3)
    with p.wall((0, .245, 0)):
        p.sweep(arch(.40, .50, 0, .60, 6, .12), [(0, -.03), (0, .03, 1.3), (-.04, .035, 1.5), (-.05, .02, .8)], WOOD, cap=False)
        p.face([(a, b, .022) for a, b in arch(.31, .41, 0, .645, 6, .1)], WINE)
        p.face([(a, b, -.03) for a, b in reversed(arch(.40, .50, 0, .60, 6, .12))], DARK)
    return p.build(.3)


def catalogue():
    """Card-catalogue cabinet, 1.9 wide. One drawer has been left open."""
    p = Piece('catalogue')
    p.sweep(rect(1.9, .56), [(-.04, .22, .6), (0, .24), (0, .3, 1.5), (-.03, .32), (-.03, 1.3), (0, 1.33, .8), (.02, 1.36, 1.5), (.02, 1.4, 1.4), (-.02, 1.42, 1.3)], WOOD, cap=1.3)
    for x in (-.85, .85):
        for y in (-.2, .2):
            with p.moved((x, y, 0)): p.turn([(.03, 0), (.05, .1, 1.3), (.03, .16), (.05, .23)], WOOD, 6)
    for i in range(7):
        for j in range(5):
            x, z, out = -.78 + i * .26, .42 + j * .195, .3 if (i, j) == (4, 3) else 0
            with p.wall((x, -.25 - out, z)):
                p.sweep(rect(.235, .17), [(0, 0), (0, .015, 1.2), (-.015, .022, 1.5)], EDGE * .8, cap=1.0)
                p.face([(-.05, .02, .026), (.05, .02, .026), (.05, .055, .026), (-.05, .055, .026)], PAGE)
                p.mat = 'brass'; p.box((.04, .025, .03), (0, -.03, .035), GOLD, 'B'); p.mat = 'walnut'
            if out: p.box((.21, .3, .15), (x, -.4, z), PAGE, 'F')
    return p.build(.25)


def globe():
    """A great floor globe, 2.5 m tall."""
    p = Piece('globe')
    noise.seed_set(50)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.78)
    def land(c):
        v = noise.fractal(c * 1.9 + Vector((3, 1, 7)), 1.0, 2.0, 4)
        return rgb('#b08a4a') * (1 + v) if v > .06 else rgb('#d8c08a') if v > -.02 else rgb('#1f4a55') * (1.1 + v)
    tilt = Matrix.Rotation(math.radians(23), 4, 'Y')
    first = p.add([Vector((0, 0, 1.5)) + tilt @ v.co for v in bm.verts], [land(v.co) for v in bm.verts])
    for f in bm.faces: p.tie([first + v.index for v in f.verts])
    bm.free()
    ring = [(.95 * math.cos(a), .95 * math.sin(a)) for a in (k / 24 * math.tau for k in range(24))]
    p.sweep(ring, [(-.13, 1.46, .8), (0, 1.46, .8), (.02, 1.49, 1.4), (0, 1.54, 1.5), (-.13, 1.54, 1.4), (-.13, 1.46)], WOOD)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        p.pipe(curve([(.9 * c, .9 * s, 1.47), (.82 * c, .82 * s, 1.1), (.5 * c, .5 * s, .6), (.72 * c, .72 * s, .12), (.86 * c, .86 * s, .07)], 3), lambda t: .06 - .02 * math.sin(t * math.pi), WOOD, 6)
    p.turn([(.3, .5, .6), (.34, .55), (.3, .62, 1.4), (.1, .66), (.06, .74)], WOOD, 10)
    p.mat = 'brass'
    p.pipe([Vector((0, 0, 1.5)) + tilt @ Vector((.85 * math.sin(a), 0, .85 * math.cos(a))) for a in (k / 24 * math.tau for k in range(25))], .028, GOLD, 5)
    return p.build(.4)


def fireplace():
    """4 m wide chimney piece under the gallery, with a clock stopped at five to midnight."""
    p = Piece('fireplace')
    marble = rgb('#3c4a42')
    p.box((4, .42, 4.55), (0, -.21, 2.275), DARK, 'BTDF')
    mouth = arch(1.7, 1.5, 0, .12, 10, .35)
    with p.wall((0, -.42, 0)):
        right = [(.85, .12, 0), (2, .12, 0), (2, 1.95, 0), (0, 1.95, 0)] + [(a, b, 0) for a, b in reversed(mouth[3:8])]
        p.face(right, marble)
        p.face([(-a, b, 0) for a, b, _ in reversed(right)], marble)
        p.sweep(mouth, [(.12, 0), (.12, .06, 1.3), (.04, .09, 1.7), (0, .06, 1.2), (0, -.36, .5)], marble)
        p.face([(x, y, -.36) for x, y in rect(1.8, 1.6, 0, .9)], IRON * .5)
        p.sweep(rect(4, 2.5, 0, 3.3), [(0, 0), (0, .05), (-.08, .09, 1.5), (-.14, .05, 1.2), (-.16, .02, .8)], WOOD, cap=.9)
        for x in (-1.35, 1.35): p.sweep(arch(.75, 2.0, x, 2.3, 8), [(.04, .02), (.04, .06, 1.4), (0, .07, 1.6), (-.03, .03, .8)], WOOD, cap=False); p.face([(a, b, .028) for a, b in arch(.72, 1.97, x, 2.31, 8)], WINE)
    p.box((3.4, 1.0, .06), (0, -.8, .03), marble * 1.3, 'D')
    p.sweep([(-1.9, -.42), (-1.9, -.72), (1.9, -.72), (1.9, -.42)], [(-.06, 1.78, .7), (0, 1.84, 1.2), (.05, 1.92, 1.5), (.05, 2.0, 1.7), (-.02, 2.02, 1.6)], marble, False)
    p.face([(-1.9, -.72, 2.02), (1.9, -.72, 2.02), (1.9, -.42, 2.02), (-1.9, -.42, 2.02)], marble * 1.5)
    p.face([(-1.85, -.42, 1.79), (1.85, -.42, 1.79), (1.85, -.67, 1.79), (-1.85, -.67, 1.79)], marble * .6)
    for x in (-1.4, 1.4):
        with p.moved((x, -.55, 0)):
            p.box((.34, .3, .3), (0, 0, .21), marble, 'D')
            p.turn([(.13, .36), (.14, .4, 1.5), (.11, .46), (.11, 1.0), (.095, 1.5), (.13, 1.56, 1.6), (.12, 1.62), (.16, 1.78, 1.5)], marble * 1.4, 12)
    with p.wall((0, -.50, 0)):
        ring = [(.62 * math.cos(a), 3.25 + .62 * math.sin(a)) for a in (k / 24 * math.tau for k in range(24))]
        p.sweep(ring, [(.12, -.05), (.12, .05, 1.2), (.03, .12, 1.6), (0, .06, 1.3), (-.02, .04)], EDGE, cap=False)
        p.face([(x * .985, 3.25 + (y - 3.25) * .985, .04) for x, y in ring], PAGE * 1.3)
        for k in range(12):
            a = k / 12 * math.tau
            c, s, w = math.cos(a), math.sin(a), .02 if k % 3 else .035
            p.face([(c * .44 + s * w, 3.25 + s * .44 - c * w, .045), (c * .56 + s * w, 3.25 + s * .56 - c * w, .045), (c * .56 - s * w, 3.25 + s * .56 + c * w, .045), (c * .44 - s * w, 3.25 + s * .44 + c * w, .045)], HOLLOW, False)
        for a, long, w in ((math.radians(92.5), .34, .03), (math.radians(120), .5, .02)):
            c, s = math.cos(a), math.sin(a)
            p.face([(s * w, 3.25 - c * w, .055), (c * long, 3.25 + s * long, .055), (-s * w, 3.25 + c * w, .055), (-c * .1, 3.25 - s * .1, .055)], HOLLOW, False)
        with p.moved((0, 0, .06)): keyhole(p, 0, 4.18, 1.3)
    for x in (-1.5, -.95, .95, 1.5):
        with p.moved((x, -.57, 2.02)): p.turn([(.07, 0), (.09, .02, 1.4), (.03, .06), (.1, .2, 1.3), (.06, .34), (.08, .38, 1.4), (.0, .46)], GOLD if abs(x) > 1 else rgb('#28405c'), 8)
    for x, y, a in ((0, -.3, 4), (.05, -.42, -9), (0, -.36, 14)):
        with p.moved((x, y, .2 if a < 10 else .3), (0, 90, a)): p.turn([(0, -.45), (.07, -.45, 1.6), (.06, .45), (0, .45, 1.6)], IRON, 7)
    p.mat = 'brass'
    for x in (-.5, .5):
        with p.moved((x, -.5, .06)): p.turn([(.06, 0), (.03, .05), (.03, .3), (.06, .38, 1.3), (0, .46)], GOLD, 7)
    p.mat = 'glow-fire'
    r = random.Random(3)
    for k in range(9):
        x, tall = -.42 + k * .105, r.uniform(.3, .75) * (1 - abs(k - 4) * .1)
        p.pipe([(x + .05 * math.sin(k + 5 * t), -.32 + .03 * (k % 3), .3 + tall * t) for t in (0, .25, .55, .8, 1)], lambda t: .075 * (1 - t) ** .7 + .002, EDGE, 5)
    return p.build(.4, lamps=[((0, -.7, .5), np.array([1.5, .6, .2]), 2.2, 1.8)])


def chandelier():
    """Two brass rings on chains, 3.6 across. Origin at the ceiling."""
    p = Piece('chandelier'); p.mat = 'brass'
    p.turn([(.02, -3.9), (.18, -3.75, 1.3), (.1, -3.55), (.2, -3.3, 1.3), (.06, -3.1), (.04, -1.0), (.04, -.12), (.25, -.05, 1.2), (.25, 0)], GOLD, 8)
    for radius, z, lamps, thick in ((1.8, -3.5, 12, .07), (1.0, -2.6, 6, .055)):
        ring = [(radius * math.cos(a), radius * math.sin(a)) for a in (k / 24 * math.tau for k in range(24))]
        p.sweep(ring[::1], [(-thick * .5, z + thick, .8), (0, z - thick, .8), (thick * .5, z + thick, 1.3), (-thick * .5, z + thick, 1.5)], GOLD)
        for k in range(6):
            a = k / 6 * math.tau
            p.pipe([(radius * math.cos(a), radius * math.sin(a), z), (.05 * math.cos(a), .05 * math.sin(a), -1.0)], .012, GOLD, 3)
            p.pipe(curve([(radius * math.cos(a), radius * math.sin(a), z), (radius * .6 * math.cos(a), radius * .6 * math.sin(a), z - .22), (.08 * math.cos(a), .08 * math.sin(a), z + .05)], 1), .024, GOLD, 3)
        for k in range(lamps):
            a = (k + .5) / lamps * math.tau
            with p.moved((radius * math.cos(a), radius * math.sin(a), z + thick)):
                p.turn([(.03, 0), (.085, .05, 1.4)], GOLD, 5)
                p.mat = 'glow-lamp'; p.turn([(.035, .05), (.075, .15), (0, .34)], PAGE, 5); p.mat = 'brass'
    return p.build(.3)


def pile(name, seed, count):
    r = random.Random(seed)
    p = Piece(name)
    spots = [(0, 0, 0), (.3, .12, 0), (-.18, .3, 0)]
    heights = [0.0] * 3
    for k in range(count):
        i = r.choice((0, 0, 1, 2)); h = r.uniform(.045, .09)
        book_flat(p, spots[i][0] + r.uniform(-.03, .03), spots[i][1] + r.uniform(-.03, .03), heights[i], r.uniform(-40, 40), r.uniform(.22, .28), r.uniform(.3, .38), h, rgb(r.choice(SPINES))); heights[i] += h
    return p.build(.25)


def cart():
    p = Piece('cart')
    rng.seed(9)
    for x in (-.5, .5): p.box((.05, .5, 1.0), (x, 0, .62), WOOD)
    for z in (.2, .62, 1.06):
        p.box((.95, .48, .04), (0, 0, z), EDGE)
        for turn in (0, 180):
            with p.moved(rot=(0, 0, turn)): books(p, -.46, .46, z + .02, -.22, .36, True, True, .2)
    p.mat = 'brass'
    for x in (-.5, .5):
        for y in (-.2, .2):
            with p.moved((x, y - .02, .07), (-90, 0, 0)): p.turn([(0, 0), (.07, 0), (.07, .04), (0, .04)], GOLD, 8)
    return p.build(.3)


def rug():
    """A 6 x 10 m carpet for the hall."""
    p = Piece('rug')
    p.sweep(rect(6, 10), [(0, 0), (0, .012), (-.12, .013, 1), (-.16, .013, 2.4), (-.55, .013, .55), (-.6, .013, 2.4), (-.8, .013, 1.0)], WINE, cap=.7)
    for y in (-2.8, 0, 2.8):
        for r, tone in ((1.15, GOLD * .5), (1.05, rgb('#28405c') * .6), (.7, GOLD * .5), (.62, WINE)):
            r *= 1.4 if y == 0 else 1
            p.face([(r * (1 - .18 * (k % 2)) * math.cos(a), y + r * (1 - .18 * (k % 2)) * math.sin(a), .016 + (1.7 - r) * .004) for k, a in ((k, k / 16 * math.tau) for k in range(16))], tone, False)
    return p.build(.1)


def codebook():
    """The glowing code book: a heavy tome standing face out, 0.32 x 0.12 x 0.44, origin under its middle."""
    p = Piece('codebook')
    p.box((.30, .09, .42), (0, 0, .22), PAGE)
    for y in (-.055, .055): p.box((.33, .02, .45), (0, y, .225), rgb('#16324a'))
    p.box((.02, .12, .45), (-.165, 0, .225), rgb('#16324a'))
    p.mat = 'glow-code'
    with p.wall((0, -.066, 0)):
        p.sweep(rect(.27, .39, 0, .225), [(0, 0), (0, .004), (-.015, .004), (-.015, 0)], STONE)
        p.plate([(.045 * math.cos(a), .26 + .045 * math.sin(a)) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.05, .12), (.05, .12)], .005, STONE)
    return p.build(.2)


# ---------------------------------------------------------------- the plan, in game coordinates (d = distance from the entrance)
FOOT = {'bookcase_a': (-1.8, 1.8, -.5, .5), 'bookcase_b': (-1.8, 1.8, -.5, .5), 'endcap': (-.48, .48, 0, .3), 'wallcase_a': (-2, 2, 0, .5), 'wallcase_b': (-2, 2, 0, .5),
        'panel': (-1, 1, 0, .1), 'fireplace': (-2, 2, 0, 1.3), 'column': (-.25, .25, -.25, .25), 'stairs': (-1.25, 1.25, -1.25, 1.25), 'ladder': (-.3, .3, .5, 1.3),
        'table': (-1.5, 1.5, -.6, .6), 'chair': (-.26, .26, -.3, .26), 'catalogue': (-.97, .97, -.3, .3), 'globe': (-1, 1, -1, 1), 'pile_a': (-.2, .5, -.5, .25), 'pile_b': (-.2, .5, -.5, .25), 'cart': (-.55, .55, -.27, .27)}


def plan():
    placed, solid, ends = [], [], []

    def put(piece, x, d, turn=0, y=0.0):
        a = math.radians(turn)
        placed.append({'piece': piece, 'x': round(x, 3), 'y': y, 'z': round(-d, 3), 'rotY': round(a, 5)})
        if piece in FOOT:
            x0, x1, z0, z1 = FOOT[piece]
            spots = [(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]
            xs, zs = zip(*spots)
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    flip = [0]

    def run(x, d, along, n=1):
        """`n` bookcases end to end, centred on the point, dressed at both ends."""
        for k in range(n):
            o = (k - (n - 1) / 2) * 3.62
            flip[0] += 1
            put('bookcase_' + 'ab'[flip[0] % 2], x + (o if along == 'x' else 0), d + (o if along == 'd' else 0), (0 if along == 'x' else 90) + 180 * (flip[0] % 3 == 0))
        for way in (-1, 1):
            o = way * (1.81 * n)
            if along == 'x': spot = (x + o, d, 90 * way)
            else: spot = (x, d + o, 0 if way < 0 else 180)
            put('endcap', *spot); ends.append(spot)

    # Front maze.
    for x, d in ((-2.9, 7.0), (2.9, 7.0), (-2.9, 13.1), (2.9, 13.1)): run(x, d, 'd')
    run(6.5, 10.0, 'd', 2); run(11.2, 6.4, 'x'); run(10.3, 11.4, 'd'); run(11.2, 16.4, 'x')
    run(-7.8, 6.2, 'x'); run(-9.5, 10.0, 'x', 2); run(-7.8, 13.8, 'x')
    # Beside the hall.
    run(9.4, 20.6, 'x'); run(9.0, 29.6, 'x'); run(-9.4, 18.0, 'x'); run(-9.4, 28.6, 'x')
    # Back maze: a screen hides the exit.
    run(0, 32.6, 'x', 2); run(0, 36.6, 'x'); run(6.7, 36.6, 'd', 2); run(-6.7, 36.4, 'd')
    run(10.6, 34.4, 'd'); run(11.4, 40.0, 'x'); run(-11.4, 34.0, 'x'); run(-11.4, 39.0, 'x')

    wardrobes, dressers = [], []
    order = [0]

    def bay(x, d, turn, kind):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        if kind == 'W':
            order[0] += 1; put('wallcase_' + 'ab'[order[0] % 2], x, d, turn); return
        put('window', x, d, turn, 4.55)
        if kind == 'D': return
        for o in (-1, 1): put('panel', x + o * c, d + o * s, turn)
        spot = {'x': round(x + s * .82, 3), 'z': round(-d + c * .82, 3), 'rotY': round(math.radians(turn), 5)}
        (wardrobes if kind == 'H' else dressers).append(spot)
    for k, kind in enumerate('WHWWRWWHWW'): bay(17, 5 + 4 * k, -90, kind)
    for k, kind in enumerate('WWHW'): bay(-17, 5 + 4 * k, 90, kind)
    for d in (21, 25): put('window', -17, d, 90, 4.55)
    put('fireplace', -17, 23, 90); put('panel', -17, 20, 90); put('panel', -17, 26, 90)
    for k, kind in enumerate('WHWW'): bay(-17, 29 + 4 * k, 90, kind)
    for k, kind in enumerate('RWWDWHW'): bay(-12 + 4 * k, 0, 180, kind)
    for k, kind in enumerate('WHWDWWW'): bay(-12 + 4 * k, 46, 0, kind)
    for k in range(10):
        put('gallery_gate' if k == 5 else 'gallery', 17, 5 + 4 * k, -90, 4.55); put('gallery', -17, 5 + 4 * k, 90, 4.55)
    for k in range(7): put('gallery', -12 + 4 * k, 0, 180, 4.55); put('gallery', -12 + 4 * k, 46, 0, 4.55)
    # The corner piece fills +x, +z of its origin (Blender -Y is game +z).
    for x, d, turn in ((-17, 46, 0), (17, 46, -90), (17, 0, 180), (-17, 0, 90)): put('gallery_corner', x, d, turn, 4.55)
    for d in (3, 11, 19, 27, 35, 43): put('column', -14, d); put('column', 14, d); put('beam', 0, d, 0, 11.0)
    for x in (-6, 6): put('column', x, 3); put('column', x, 43)
    # Hall and furniture.
    put('stairs', 12.84, 25, -90)
    put('rug', 0, 23); put('globe', 0, 23)
    for x, d in ((-4.4, 20), (4.4, 20), (-4.4, 26), (4.4, 26)):
        put('table', x, d)
        for o in (-.8, .75): put('chair', x + o, d + .98, 180 * 0); put('chair', x + o + .05, d - .98, 180)
    put('chair', -12.7, 22.0, -75); put('chair', -12.7, 24.0, -105)
    put('catalogue', -12.6, 6.2, 90); put('catalogue', 1.8, 31.76, 0); put('catalogue', 0, 37.44, 180)
    put('cart', 13.0, 32.2, 20 * 0); put('cart', -5.6, 16.3, 90)
    for x, d, turn, y in ((-1.4, 15.6, 30, 0), (8.6, 14.3, 80, 0), (12.6, 21.6, 10, 0), (-7.2, 31.2, 200, 0), (3.4, 39.6, 120, 0), (-12.9, 15.0, 0, 0), (9.2, 38.0, 300, 0)):
        put('pile_a' if flip[0] % 2 else 'pile_b', x, d, turn, y); flip[0] += 1
    for x, d, turn in ((17, 17, -90), (17, 37, -90), (-17, 9, 90), (4, 46, 0)): put('ladder', x, d, turn)
    for d in (9, 23, 37): put('chandelier', 0, d, 0, 11.0)

    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r} for x, d, y, c, i, r in (
        (0, 9, 6.6, '#ffb866', 1.5, 20), (0, 23, 6.6, '#ffb866', 1.6, 22), (0, 37, 6.6, '#ffb866', 1.5, 20), (-15, 23, 1.6, '#ff7a30', 1.8, 14),
        (11.5, 12, 4.2, '#ffa550', 1.1, 15), (-11.5, 9, 4.2, '#ffa550', 1.1, 15), (11.5, 34, 4.2, '#8fb4ff', 1.0, 15), (-11.5, 37, 4.2, '#ffa550', 1.1, 15))]
    solid_all = solid + [box_of(s, .98, .66) for s in wardrobes] + [box_of(s, 1.16, .6) for s in dressers]
    return placed, solid, solid_all, ends, wardrobes, dressers, lights


def box_of(spot, wide, deep):
    side = abs(math.sin(spot['rotY'])) > .5
    hx, hz = (deep, wide) if side else (wide, deep)
    return {'minX': spot['x'] - hx, 'maxX': spot['x'] + hx, 'minZ': spot['z'] - hz, 'maxZ': spot['z'] + hz}


def clearance(x, z, boxes):
    """Distance from points to the nearest collider or wall."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.minimum(np.minimum(x + W / 2, W / 2 - x), np.minimum(-z, z + L))
    for b in boxes:
        dx, dz = np.maximum(np.maximum(b['minX'] - x, x - b['maxX']), 0), np.maximum(np.maximum(b['minZ'] - z, z - b['maxZ']), 0)
        best = np.minimum(best, np.hypot(dx, dz))
    return best


STEP = .25
def grid(boxes):
    xs, zs = np.arange(-W / 2, W / 2 + .01, STEP), -np.arange(0, L + .01, STEP)
    return clearance(xs[:, None], zs[None, :], boxes)
def cell(x, z): return round((x + W / 2) / STEP), round(-z / STEP)
def spot_of(c): return c[0] * STEP - W / 2, -c[1] * STEP


def flood(free, start_at):
    seen, stack = np.zeros_like(free), [start_at]
    seen[start_at] = free[start_at]
    while stack:
        i, j = stack.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < free.shape[0] and 0 <= b < free.shape[1] and free[a, b] and not seen[a, b]:
                seen[a, b] = True; stack.append((a, b))
    return seen


def path(room, a, b, need):
    """Shortest way between two cells that keeps `need` metres clear."""
    best, came, heap = {a: 0}, {}, [(0, a)]
    while heap:
        _, c = heapq.heappop(heap)
        if c == b: break
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                n = (c[0] + dx, c[1] + dz)
                if n == c or not (0 <= n[0] < room.shape[0] and 0 <= n[1] < room.shape[1]) or room[n] < need: continue
                cost = best[c] + math.hypot(dx, dz) * (1 + .6 * max(0, 1.4 - room[n]))
                if cost < best.get(n, 1e9): best[n], came[n] = cost, c; heapq.heappush(heap, (cost + math.hypot(n[0] - b[0], n[1] - b[1]), n))
    if b not in came and a != b: raise SystemExit(f'NO WAY for the patrol from {spot_of(a)} to {spot_of(b)}')
    out = [b]
    while out[-1] != a: out.append(came[out[-1]])
    return out[::-1]


def line_clear(a, b, boxes):
    n = max(2, int(math.dist(a, b) / .05))
    t = np.linspace(0, 1, n)
    return float(clearance(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, boxes).min())


def settle(placed, solid, solid_all, ends, wardrobes, dressers, lights):
    room = grid(solid_all)
    nearest = lambda x, z, need: min(np.argwhere(room >= need).tolist(), key=lambda c: math.dist(spot_of(c), (x, z)))
    stops = [(0, 5), (0, 16.8), (4.6, 15.8), (8.4, 8.6), (12.4, 9), (15.3, 7), (15.3, 13), (12.6, 18.6), (7.2, 23), (12, 28), (15.3, 31), (12.8, 36.5), (8.8, 34), (4.4, 34.6), (0, 34.6), (0, 39), (4.4, 42), (9, 42), (0, 41.5), (-9, 42), (-9.1, 38.5), (-12, 35), (-15.3, 35), (-15.3, 31), (-11, 31), (-4, 30.4), (-7, 23), (-11.6, 23), (-11.6, 20.5), (-12.6, 16), (-6, 16), (-4.6, 12), (-9, 8), (-12, 4.2), (-4, 4.4)]
    route = []
    cells = [tuple(nearest(x, -d, 1.0)) for x, d in stops]
    for a, b in zip(cells, cells[1:] + cells[:1]): route += path(room, a, b, 1.0)[:-1]
    patrol, i = [spot_of(route[0])], 0
    points = [spot_of(c) for c in route] + [spot_of(route[0])]
    while i < len(points) - 1:  # the longest straight steps that stay clear
        j = min(i + 40, len(points) - 1)
        while j > i + 1 and line_clear(points[i], points[j], solid_all) < .93: j -= 1
        patrol.append(points[j]); i = j
    patrol = patrol[:-1]
    # Code books: shelf-end ledges and tables, far from each other.
    options = []
    for x, d, turn in ends:
        a = math.radians(turn); s, c = math.sin(a), math.cos(a)
        face = (x + s * .85, -d + c * .85)
        if float(clearance(*face, solid_all)) >= .45:
            options.append({'x': round(x + s * .135, 3), 'y': 1.12, 'z': round(-d + c * .135, 3), 'rotY': round(a, 5), 'faceX': round(face[0], 3), 'faceZ': round(face[1], 3)})
    books_at = [min(options, key=lambda o: math.dist((o['x'], o['z']), (-11.5, -36))), {'x': -4.1, 'y': .785, 'z': -20.0, 'rotY': 0.0, 'faceX': -4.4, 'faceZ': -18.2 - .55}, {'x': 4.7, 'y': .785, 'z': -26.0, 'rotY': 3.14159, 'faceX': 4.4, 'faceZ': -27.6}]
    books_at[1]['faceX'], books_at[1]['faceZ'] = -4.4, -18.2
    while len(books_at) < 12: books_at.append(max(options, key=lambda o: min(math.dist((o['x'], o['z']), (b['x'], b['z'])) for b in books_at)))

    # ---- checks
    seen = flood(room >= .45, cell(0, -1))
    def reached(x, z):
        i, j = cell(x, z)
        return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    report = {'exit': reached(0, -45), 'books': sum(reached(b['faceX'], b['faceZ']) for b in books_at), 'patrol': sum(reached(*p) for p in patrol)}
    fronts = [(w['x'] + math.sin(w['rotY']) * 1.3, w['z'] + math.cos(w['rotY']) * 1.3) for w in wardrobes + dressers]
    report['wardrobes+dressers'] = sum(reached(*f) for f in fronts)
    lows = [line_clear(a, b, solid_all) for a, b in zip(patrol, patrol[1:] + patrol[:1])]
    report['patrol clearance'] = round(min(lows), 3)
    report['patrol length'] = round(sum(math.dist(a, b) for a, b in zip(patrol, patrol[1:] + patrol[:1])), 1)
    # Widths: every open spot must be near a place 2.2 m wide that belongs to one connected network.
    wide = flood(room >= .99, tuple(nearest(0, -5, 1.0)))  # 2.2 m, less half a grid step each side
    spots = np.argwhere(wide)
    far = [min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)[::3]]
    report['farthest from a 2.2 m aisle'] = round(max(far), 2)
    # Dead ends: thin the network of wide aisles to lines, then trim the loose ends.
    report['walkable m2'] = round(float(seen.sum()) * STEP ** 2)
    report['unreached free cells'] = int(((room >= .45) & ~seen).sum())
    doors = [b for b in solid_all if b['minX'] < 1.8 and b['maxX'] > -1.8 and (b['maxZ'] > -4 or b['minZ'] < -42)]
    report['colliders in the doorways'] = len(doors)
    clash = [(a, b) for i, a in enumerate(solid_all) for b in solid_all[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .02 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .02]
    report['footprints overlapping'] = len(clash)
    print('CHECK', json.dumps(report)); print('COUNTS', len(books_at), 'books', len(wardrobes), 'wardrobes', len(dressers), 'dressers', len(patrol), 'patrol points')
    for pair in clash[:8]: print('CLASH', pair)
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'colliders': solid, 'bookSpots': books_at, 'wardrobes': wardrobes, 'dressers': dressers,
              'lights': lights, 'patrol': [{'x': round(x, 3), 'z': round(z, 3)} for x, z in patrol]}
    os.makedirs(ROOMS, exist_ok=True)
    with open(os.path.join(ROOMS, 'library-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    return layout


def main():
    global MATS
    start(50)
    parts = plan()
    layout = settle(*parts)
    white = '#ffffff'
    MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-shade': material('glow-shade', '#2f9a58', .4, emit='#37a862'),
            'glow-moon': material('glow-moon', '#9fc0ea', .3, emit='#8fb2e2'), 'glow-night': material('glow-night', '#3a5a8c', .3, emit='#33507e'), 'glow-fire': material('glow-fire', '#ff9040', .5, emit='#ff8a34'), 'glow-code': material('glow-code', '#4fd1ff', .4, emit='#4fd1ff')}
    pieces = [bookcase('bookcase_a', 11), bookcase('bookcase_b', 29), endcap(), wallcase('wallcase_a', 5), wallcase('wallcase_b', 8), panel(), window(), gallery('gallery'), gallery('gallery_gate', True), gallery_corner(),
              column(), beam(), stairs(), ladder(), table(), chair(), catalogue(), globe(), fireplace(), chandelier(), pile('pile_a', 2, 11), pile('pile_b', 6, 8), cart(), rug(), codebook()]
    out = os.path.join(ROOMS, 'library.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    slim(out)
    used = [p['piece'] for p in layout['placements']] + ['codebook'] * 5
    total = calls = 0
    for obj in pieces:
        tris, mats = sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials]
        n = used.count(obj.name); total += n * tris; calls += len(mats) if n else 0
        print(f'PIECE {obj.name}: {tris} triangles x {n} = {tris * n}, {"+".join(mats)}')
    print(f'TOTAL {total} triangles, {calls} draw calls, {os.path.getsize(out) // 1024} KB')
    # The whole room, placed, to open in Blender.
    by_name = {o.name: o for o in pieces}
    spots = layout['placements'] + [{'piece': 'codebook', **{k: b[k] for k in ('x', 'y', 'z', 'rotY')}} for b in layout['bookSpots'][:5]]
    for i, s in enumerate(spots):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data)
        obj.location, obj.rotation_euler = (s['x'], -s['z'], s['y']), (0, 0, s['rotY'])
        bpy.context.scene.collection.objects.link(obj)
    trees = [(s, m) for s in layout['placements'] for m in [Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')]]
    shells = []
    for s, m in trees:
        mesh = by_name[s['piece']].data
        pts = [m @ v.co for v in mesh.vertices]
        mid = sum(pts, Vector()) / len(pts)
        pts = [q + (mid - q).normalized() * .012 for q in pts]
        shells.append((s, BVHTree.FromPolygons(pts, [tuple(f.vertices) for f in mesh.polygons]), Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))))
    hits = {}
    for i, (a, ta, la, ha) in enumerate(shells):
        for b, tb, lb, hb in shells[i + 1:]:
            if all(la[k] < hb[k] and lb[k] < ha[k] for k in range(3)) and ta.overlap(tb):
                hits.setdefault(' / '.join(sorted((a['piece'], b['piece']))), []).append((a['x'], a['z'], b['x'], b['z']))
    print('CHECK touching meshes:', {k: (len(v), v[0]) for k, v in hits.items()} or 'none')
    for obj in pieces: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'library.blend'), compress=True)


def slim(path_):
    """Reports what is in the file, read back without Blender."""
    raw = open(path_, 'rb').read()
    size = struct.unpack('<I', raw[12:16])[0]
    head = json.loads(raw[20:20 + size])
    kinds = {(k, head['accessors'][i]['componentType'], head['accessors'][i]['type']) for m in head['meshes'] for q in m['primitives'] for k, i in q['attributes'].items()}
    # Turn the exported points with the game's own formula and compare with Blender's placed copy.
    worst = 0
    for node in head['nodes']:
        at = [(head['accessors'][q['attributes']['POSITION']]) for q in head['meshes'][node['mesh']]['primitives']]
        pts = np.concatenate([np.frombuffer(raw, '<f4', a['count'] * 3, 28 + size + head['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3) for a in at])
        r = .7
        game = np.stack([pts[:, 0] * math.cos(r) + pts[:, 2] * math.sin(r) + 3, pts[:, 1] + 1, -pts[:, 0] * math.sin(r) + pts[:, 2] * math.cos(r) - 9], 1)
        turn = Matrix.Translation((3, 9, 1)) @ Matrix.Rotation(r, 4, 'Z')
        own = np.array([turn @ v.co for v in bpy.data.objects[node['name']].data.vertices])
        own = np.stack([own[:, 0], own[:, 2], -own[:, 1]], 1)
        worst = max(worst, float(np.abs(game.min(0) - own.min(0)).max()), float(np.abs(game.max(0) - own.max(0)).max()))
        assert not any(k in node for k in ('rotation', 'translation', 'scale', 'matrix')), node
    print('CHECK turning: exported points and Blender agree within', round(worst, 5), 'm for', len(head['nodes']), 'pieces')
    print('GLB', len(head['nodes']), 'nodes', sorted(kinds), sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']), 'vertices')


if __name__ == '__main__':
    main()
