"""Door 100, "Electrical Room (Exit)": a Victorian power house under the hotel, its plan and its checks. Run with

    blender --background --factory-startup --threads 4 --python blender/exit_room.py

Same conventions as library.py, whose piece builder and check functions are reused: pieces are modelled at the origin
(metres, Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = distance from the entrance.
Inside `p.wall()` coordinates are (x right, y up, z toward the viewer).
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
from library import *

W, L, H = lib.W, lib.L, lib.H = 22.0, 28.0, 8.0
BRICK, MORTAR, SOOT = rgb('#643327'), rgb('#231815'), rgb('#171211')
IRON, STEEL, BLACK = rgb('#41474a'), rgb('#6c7172'), rgb('#1a1c1d')
GREEN, CREAM, STONE = rgb('#1b4337'), rgb('#a8966c'), rgb('#57524a')
COPPER, GOLD, RED, YELLOW = rgb('#8a4c2e'), rgb('#b88a3e'), rgb('#6f2119'), rgb('#a87e26')
MARBLE, PORCELAIN, TIMBER, WINE = rgb('#aca493'), rgb('#a59880'), rgb('#5f3f27'), rgb('#6e1a22')
ENAMEL, MAHOGANY = rgb('#17392f'), rgb('#5e2f1c')
RUST = np.array([1.25, .82, .55])
WARM, BLUE, FIRE = np.array([1.5, .85, .38]), np.array([.55, .85, 1.5]), np.array([1.7, .62, .18])
PI = math.pi
DRAFT = os.path.join(tempfile.gettempdir(), 'exit-room-draft')  # both files move to src/assets/rooms together, once every check has passed
BAD = []
def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- small helpers
class Part(Piece):
    def __init__(self, name):
        super().__init__(name)
        self.mat = 'iron'

    def done(self, reach=.45, floor=.25, lamps=(), dirt=1.0, plain=()):
        self.mats = [dict(plain).get(m, m) for m in self.mats]
        return weld(self.build(reach, floor, lamps), dirt)


def weld(obj, dirt):
    """Adds soot, oil and rust, then shares corners between faces that meet at less than 30 degrees, which rounds
    curved mouldings and keeps the file small."""
    old = obj.data
    n = len(old.vertices)
    co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4)
    mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    shiny = [m.name.startswith('glow') for m in old.materials]
    groups, back = {}, np.zeros(n, int)
    keep = []
    for v in range(n):
        c = col[v, :3]
        if dirt and not shiny[mat[v]]:
            q = Vector(co[v])
            k = min(1, max(0, .5 + .9 * noise.fractal(q * 1.6 + Vector((7.3, 1.1, 3.7)), 1.0, 2.0, 4))) * dirt
            low = 1 - .3 * dirt * max(0, 1 - co[v, 2] / .5) if co[v, 2] < .5 else 1
            c = c * (1.1 - .55 * k) * low
            col[v, :3] = c = c * (1 - .4 * k) + c.mean() * RUST * .4 * k
        spot = groups.setdefault((*np.round(co[v] * 2000).astype(int).tolist(), int(mat[v])), [])
        for w in spot:
            if no[v] @ no[w] > .85 and np.abs(c - col[w, :3]).max() < .016 + .3 * col[w, :3].max(): back[v] = back[w]; break
        else:
            spot.append(v); back[v] = len(keep); keep.append(v)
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


def mir(pts, s): return pts if s > 0 else [(-q[0], *q[1:]) for q in reversed(pts)]
def disc(r, n=12, x=0, y=0, z=0): return [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]
def quad(p, x0, x1, y0, y1, z, tone, ao=True): p.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tone, ao)


def sheet(p, x0, x1, y0, y1, z, nx, ny, tone):
    """A flat field with shared corners, so stains, veins and baked light can vary over it. `tone(x, y)` gives the colour."""
    pts = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    first = p.add([(x, y, z) for x, y in pts], [tone(x, y) for x, y in pts])
    for j in range(ny):
        for i in range(nx):
            a = first + j * (nx + 1) + i
            p.tie((a, a + 1, a + nx + 2, a + nx + 1))


def rivets(p, spots, r=.026, tone=None):
    for x, y, z in spots:
        a = p.add([(x - r, y - r, z), (x + r, y - r, z), (x + r, y + r, z), (x - r, y + r, z), (x, y, z + r * .9)], [(IRON if tone is None else tone) * s for s in (.8, .8, 1.2, 1.2, 1.7)], False)
        for k in range(4): p.tie((a + k, a + (k + 1) % 4, a + 4))


def bricks(p, x0, x1, y0, y1, z=0, keep=None, w=.5, h=.2, tone=BRICK):
    y, row = y0, 0
    while y < y1 - .03:
        top, x = min(y + h, y1), x0 - (w / 2 if row % 2 else 0)
        while x < x1 - .02:
            a, b = max(x, x0), min(x + w, x1)
            if b - a > .05 and (keep is None or keep((a + b) / 2, (y + top) / 2)):
                k = rng.random()
                t = tone * rng.uniform(.62, 1.2) * (np.array([.75, .7, .85]) if k < .12 else np.array([1.35, 1.2, 1.0]) if k > .9 else 1)
                quad(p, a + .012, b - .012, y + .011, top - .011, z, t)
            x += w
        y = top; row += 1


def dial(p, x, y, r, needle=50, z=0, sides=11, ticks=6, face='glow-dial'):
    old = p.mat
    with p.moved((x, y, z)):
        p.mat = 'brass'; p.turn([(r * 1.2, 0), (r * 1.22, r * .16, 1.2), (r * 1.08, r * .26, 1.6), (r * .96, r * .1, .7)], GOLD, sides)
        p.mat = face; p.face(disc(r * .98, sides, z=r * .1), CREAM, False)
        p.mat = 'iron'
        for k in range(ticks):
            a = math.radians(215 - k * 250 / (ticks - 1)); c, s, w = math.cos(a), math.sin(a), r * .035
            p.face([(c * r * .68 + s * w, s * r * .68 - c * w, r * .12), (c * r * .9 + s * w, s * r * .9 - c * w, r * .12), (c * r * .9 - s * w, s * r * .9 + c * w, r * .12), (c * r * .68 - s * w, s * r * .68 + c * w, r * .12)], RED if k > ticks - 3 else BLACK, False)
        a = math.radians(needle); c, s, w = math.cos(a), math.sin(a), r * .06
        p.face([(-c * r * .2 + s * w, -s * r * .2 - c * w, r * .15), (c * r * .78, s * r * .78, r * .15), (-c * r * .2 - s * w, -s * r * .2 + c * w, r * .15)], BLACK, False)
    p.mat = old


def handwheel(p, x, y, r, z=0, tone=RED, stem=.14, n=8):
    with p.moved((x, y, z)):
        ring = [(r * math.cos(a), r * math.sin(a), stem) for a in (k / n * math.tau for k in range(n))]
        p.pipe(ring + ring[:2], r * .13, tone, 3)
        for k in range(4):
            a = k * PI / 2 + .4; p.pipe([(0, 0, stem), (r * math.cos(a), r * math.sin(a), stem)], r * .07, tone * 1.2, 3)
        p.turn([(r * .16, 0), (r * .16, stem + .02, 1.4), (0, stem + .05, 1.4)], STEEL, 6)


def hazard(p, x0, x1, y0, y1, z, pitch=.3, wear=.4):
    """Worn yellow bars on black, along x."""
    quad(p, x0, x1, y0, y1, z, BLACK, False)
    n = round((x1 - x0) / pitch); step = (x1 - x0) / n; lean = min(step * .45, y1 - y0)
    for k in range(n):
        a = x0 + k * step
        p.face([(a, y0, z + .004), (a + step * .5, y0, z + .004), (a + step * .5 + lean, y1, z + .004), (a + lean, y1, z + .004)], YELLOW * rng.uniform(wear, 1.05), False)


def zigzag(p, a, b, tone, r=.02, n=7, size=.14, seed=0):
    """An electric arc."""
    a, b, k = Vector(a), Vector(b), random.Random(seed)
    pts = [a.lerp(b, i / n) + (Vector([k.uniform(-size, size) for _ in range(3)]) if 0 < i < n else Vector()) for i in range(n + 1)]
    p.pipe(pts, lambda t: r * (1.1 - .7 * t), tone, 3)


def insulator(p, r=.12, h=.7, n=3, sides=7, tone=PORCELAIN):
    prof = [(r * .55, 0)]
    for k in range(n):
        z = h * (.08 + .8 * k / n)
        prof += [(r * 1.0, z, .7), (r * .95, z + h * .06, 1.35), (r * .5, z + h * .17, 1.0)]
    p.turn(prof + [(r * .42, h * .94, 1.2), (0, h, 1.4)], tone, sides)


# ---------------------------------------------------------------- the shell
SAG = 2.0
RV = (11 ** 2 + SAG ** 2) / (2 * SAG)
def roof(x): return 7.94 - (RV - math.sqrt(RV * RV - x * x))


def wall(name, kind, seed):
    """A 4 m bay: plinth, glazed tiles, brick, a blind arch, iron stanchions, cable tray and crane rail."""
    rng.seed(seed); p = Part(name)
    line = [(-2, -.25), (2, -.25)]
    p.sweep(line, [(.1, 0), (.1, .26), (.03, .32, 1.5), (0, .33, 1.2)], STONE, False)
    p.sweep(line, [(0, 1.29), (.045, 1.31, 1.2), (.06, 1.39, 1.5), (0, 1.43, 1.2)], CREAM * .8, False)
    p.sweep(line, [(0, 5.28), (.2, 5.30, .7), (.2, 5.37, 1.5), (.05, 5.39, .7), (.05, 5.6, .9), (.24, 5.62, .6), (.24, 5.71, 1.7), (0, 5.72, 1.2)], IRON, False)
    wide, crown, foot = 1.12, 4.0, 1.43
    spring = crown - .9
    inside = lambda x, y, m=0: abs(x) < wide + m and (y < spring or (x / (wide + m)) ** 2 + ((y - spring) / (.9 + m)) ** 2 < 1)
    with p.wall((0, -.25, 0)):
        for x0, x1, y0, y1 in ((-2, -wide, .3, 5.4), (wide, 2, .3, 5.4), (-wide, wide, .3, foot), (-2, 2, crown, 5.4), (-2, 2, 5.7, 6.15)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        for j in range(4):
            for i in range(9 if j % 2 else 8):
                a, b = max(-1.78, -1.78 + (i - .5 * (j % 2)) * .445), min(1.78, -1.78 + (i + 1 - .5 * (j % 2)) * .445)
                quad(p, a + .008, b - .008, .34 + j * .238, .57 + j * .238, 0, (CREAM * .8 if j == 3 else GREEN) * rng.uniform(.75, 1.25))
        bricks(p, -1.78, 1.78, foot, 5.3, 0, lambda x, y: not inside(x, y, .12))
        bricks(p, -2, 2, 5.72, 6.12, 0, None, .5)
        for k in range(11):  # the arch ring, block by block
            a, b = (k + .04) / 11 * PI, (k + .96) / 11 * PI
            big = .36 if k == 5 else .26
            p.face([(q * math.cos(t), spring + r * math.sin(t), .04 if k == 5 else .025) for q, r, t in ((wide, .9, a), (wide + big, .9 + big, a), (wide + big, .9 + big, b), (wide, .9, b))], (CREAM * .55 if k % 2 or k == 5 else BRICK * 1.25) * rng.uniform(.85, 1.1))
        for s in (-1, 1):
            for k in range(6): quad(p, *sorted((s * wide, s * (wide + (.34 if k % 2 else .22)))), foot + k * .278 + .01, foot + (k + 1) * .278 - .01, .022, (CREAM * .55 if k % 2 else BRICK * 1.25) * rng.uniform(.8, 1.1))
        ring = [(wide, foot)] + [(wide * math.cos(a), spring + .9 * math.sin(a)) for a in (k / 10 * PI for k in range(11))] + [(-wide, foot)]
        p.sweep(ring, [(0, .02), (0, -.19, .55)], BRICK, False)
        p.face([(-wide, foot, 0), (wide, foot, 0), (wide, foot, -.19), (-wide, foot, -.19)], STONE * .8)
        sheet(p, -wide - .2, wide + .2, foot - .1, crown + .3, -.19, 4, 6, lambda x, y: SOOT * rng.uniform(.8, 1.7))
        if kind == 'pipes':  # risers with flanges and a stop valve
            for x, r, t in ((-.62, .13, COPPER * .8), (-.18, .09, STEEL * .7), (.52, .17, IRON)):
                p.pipe([(x, foot, .0), (x, 2.4, .0), (x, 4.1, .0), (x, 4.6, .06), (x, 5.3, .06)], r, t, 7)
                for y in (1.75, 3.0):
                    with p.moved((x, y, 0), (-90, 0, 0)): p.turn([(r * 1.02, -.05), (r * 1.45, -.045, .8), (r * 1.45, .045, 1.4), (r * 1.02, .05, 1.3)], t, 8)
            handwheel(p, .52, 2.35, .2, .16)
            with p.moved((-.4, 2.45, .02)): p.pipe([(-.2, 0, 0), (.25, 0, 0)], .05, COPPER, 5)
        else:  # an iron ventilator behind bars
            for k in range(9):
                y = 1.75 + k * .2; w = min(.95, wide * math.sqrt(max(.05, 1 - (max(0, y + .15 - spring) / .9) ** 2)) - .08)
                p.face([(-w, y, -.06), (w, y, -.06), (w, y + .16, -.17), (-w, y + .16, -.17)], [IRON * 1.2, IRON * 1.2, IRON * .5, IRON * .5])
            for x in (-.5, 0, .5): p.box((.06, 2.35 if x == 0 else 2.1, .06), (x, 2.75 if x == 0 else 2.62, -.03), IRON, 'FB' + 'D')
            p.box((2 * wide, .1, .16), (0, 1.55, -.06), IRON, 'LRD')
        for s in (-1, 1):  # half stanchions: they meet the next bay's
            p.face(mir([(1.78, .3, .25), (2, .3, .25), (2, 5.3, .25), (1.78, 5.3, .25)], s), IRON)
            p.face(mir([(1.78, .3, 0), (1.78, .3, .25), (1.78, 5.3, .25), (1.78, 5.3, 0)], s), IRON * .7)
            p.face(mir([(2, .3, .25), (2, .3, 0), (2, 5.3, 0), (2, 5.3, .25)], s), IRON * .7)
            p.face([(s * 2, y, z) for z, y in ((0, 5.28), (.2, 5.30), (.2, 5.37), (.05, 5.39), (.05, 5.6), (.24, 5.62), (.24, 5.71), (0, 5.72))][::-s], IRON * .7)
            for y, h, o in ((.2, .4, .05), (1.36, .16, .025), (5.0, .3, .06)): p.box((.22 + o, h, .25 + o), (s * (2 - .11 - o / 2), y, .125 + o / 2), IRON * 1.15, 'D' + ('R' if s > 0 else 'L'))
            p.face(mir([(1.72, 5.3, 0), (1.72, 4.7, 0), (1.72, 4.98, .16), (1.72, 5.3, .24)], s), IRON)
            rivets(p, [(s * 1.88, .7 + k * .47, .25) for k in range(9)], .028)
        p.box((3.6, .03, .2), (0, 4.3, .12), IRON, 'LRD'); p.box((3.6, .08, .015), (0, 4.34, .225), IRON * 1.3, 'LRDF')
        for x in (-1, 1): p.face([(x - .03, 4.29, .2), (x - .03, 4.02, 0), (x + .03, 4.02, 0), (x + .03, 4.29, .2)], IRON)
        for k, (z, r, t) in enumerate(((.05, .05, BLACK * 1.4), (.12, .04, RED * .8), (.185, .035, COPPER * .8))):
            p.pipe([(-2, 4.38, z), (-1, 4.36 + .04 * k, z), (0, 4.40, z), (1, 4.36 + .02 * k, z), (2, 4.38, z)], r, t, 4)
    return p.done(.4)


def gable():
    """Brick above the end walls, up to the vault, with two round ventilators. The middle 6 m belong to the door and the lift."""
    rng.seed(4); p = Part('gable')
    with p.wall((0, -.25, 0)):
        for s in (-1, 1):
            xs = [3, 5, 7, 9, 11]
            p.face(mir([(3, 5.7, -.012), (11, 5.7, -.012)] + [(x, min(7.99, roof(x) + .15), -.012) for x in reversed(xs)], s), MORTAR)
            c = 6.0
            bricks(p, *sorted((s * 3, s * 10.95)), 5.72, 7.9, 0, lambda x, y: y < roof(abs(x)) + .05 and math.dist((abs(x), y), (c, 6.62)) > .6, .9, .29)
            with p.moved((s * c, 6.62, 0)):
                p.turn([(.72, 0), (.72, .05, 1.2), (.56, .07, 1.5), (.52, -.02, .8)], IRON, 14)
                p.face(disc(.55, 14, z=-.008), BLACK * .5, False)
                for k in range(6):
                    with p.moved(rot=(0, 0, k * 60)): p.face([(.07, -.02, .02), (.5, -.16, .0), (.53, .1, .045), (.07, .07, .03)], STEEL * .7)
                p.turn([(.12, .02), (.1, .08, 1.4), (0, .1, 1.4)], IRON, 8)
    return p.done(.4)


def gatewall():
    """Entrance wall, 6 m wide: the game's own door casing goes over the opening. Above it, the station clock."""
    rng.seed(6); p = Part('gatewall')
    with p.wall((0, -.25, 0)):
        for x0, x1, y0, y1 in ((-3, -1.2, 0, 3.5), (1.2, 3, 0, 3.5), (-3, 3, 3.5, 8)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        for s in (-1, 1):
            bricks(p, *sorted((s * 1.46, s * 3)), .33, 3.5, 0)
            p.face(mir([(1.2, 0, -.25), (1.2, 0, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25)], -s), BRICK * .5)
            p.sweep([(1.62, 0), (3, 0)] if s > 0 else [(-3, 0), (-1.62, 0)], [(0, 0)], STONE, False)
            p.box((1.38, .32, .06), (s * 2.31, .16, .03), STONE, 'FD')
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25), (-1.2, 3.5, -.25)][::-1], BRICK * .4)
        bricks(p, -3, 3, 3.5, 7.95, 0, lambda x, y: math.dist((x, y), (0, 5.75)) > .95 and (y > 3.9 or abs(x) > 1.4), .75, .3)
        # station clock in an iron and brass wreath
        with p.moved((0, 5.75, 0)):
            p.turn([(1.14, 0), (1.14, .1, 1.2), (.98, .16, 1.6), (.84, .06, .7)], IRON, 20)
            for k in range(16):
                a = k / 16 * math.tau; rivets(p, [(1.03 * math.cos(a), 1.03 * math.sin(a), .13)], .04, GOLD)
            p.mat = 'glow-dial'; p.face(disc(.86, 20, z=.05), CREAM, False); p.mat = 'iron'
            for k in range(12):
                a = k / 12 * math.tau; c, s, w = math.cos(a), math.sin(a), .035 if k % 3 == 0 else .018
                p.face([(c * .62 + s * w, s * .62 - c * w, .056), (c * .8 + s * w, s * .8 - c * w, .056), (c * .8 - s * w, s * .8 + c * w, .056), (c * .62 - s * w, s * .62 + c * w, .056)], BLACK, False)
            for a, r, w in ((math.radians(93), .42, .05), (math.radians(118), .66, .032)):
                c, s = math.cos(a), math.sin(a); p.face([(s * w, -c * w, .07), (c * r, s * r, .07), (-s * w, c * w, .07), (-c * .12, -s * .12, .07)], BLACK, False)
        for s in (-1, 1):
            p.pipe([(s * 2.2, 4.2, .1), (s * 2.2, 5.6, .1), (s * 2.2, 7.6, .1)], .09, COPPER, 7)
            for y in (4.6, 6.8):
                with p.moved((s * 2.2, y, .1), (-90, 0, 0)): p.turn([(.09, -.05), (.14, -.045, .8), (.14, .045, 1.4), (.09, .05, 1.3)], COPPER, 8)
        p.box((5.98, .22, .16), (0, 4.36, .08), IRON, 'LRD'); rivets(p, [(-2.8 + k * .4, 4.36, .16) for k in range(15)], .035)
    return p.done(.4)


def vault():
    """A 4 m bay of the iron and glass roof, 22 m across."""
    rng.seed(9); p = Part('vault')
    xs = [-11 + 22 * k / 12 for k in range(13)]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        glazed = 3 <= i <= 8
        for j in range(4):
            y, lift_ = -2 + j, .04 if glazed else 0
            dark = glazed and rng.random() < .2
            p.mat = 'glow-night' if glazed and not dark else 'iron'
            q = [(a, y, roof(a) + lift_), (a, y + 1, roof(a) + lift_), (b, y + 1, roof(b) + lift_), (b, y, roof(b) + lift_)]
            p.face(q, STONE if glazed and not dark else SOOT if dark else BRICK * rng.uniform(.45, .7), not glazed)
        p.mat = 'iron'
    for i, x in enumerate(xs[1:-1]): p.box((.12, 4, .2), (x, 0, roof(x) - .08), IRON * (1.1 if 2 <= i <= 8 else .9), 'FBT')
    for y in (-1.98, -1, 0, 1): p.pipe([(x, y, roof(x) + .01) for x in xs[3:10]], .035, IRON, 4)
    for s in (-1, 1): p.pipe([(s * 8.4, -2, roof(8.4) - .26), (s * 8.4, 0, roof(8.4) - .28), (s * 8.4, 2, roof(8.4) - .26)], .1, COPPER * .8, 6)
    return p.done(.4, .3)


def rib():
    """Lattice arch carrying the roof."""
    p = Part('rib')
    xs = [-10.72 + 21.44 * k / 16 for k in range(17)]
    low = lambda x: roof(x) - .42 - .75 * (abs(x) / 10.75) ** 4
    with p.wall((0, 0, 0)):
        for f, t in ((lambda x: roof(x) - .06, .05), (low, .06)):
            p.sweep([(x, f(x)) for x in xs], [(-t, -.13, .8), (t, -.13, .7), (t, .13, 1.2), (-t, .13, 1.3)], IRON, False)
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            u, v = ((a, low(a)), (b, roof(b) - .06)) if i % 2 else ((a, roof(a) - .06), (b, low(b)))
            p.pipe([(*u, 0), (*v, 0)], .042, IRON * 1.2, 3)
        rivets(p, [(x, low(x), .13) for x in xs[1:-1]], .05)
        with p.moved((0, low(0) + .02, .13)): p.turn([(.3, 0), (.3, .05, 1.2), (.2, .08, 1.6), (.1, .06, 1), (0, .14, 1.6)], GOLD * .8, 12)
    return p.done(.4)


def walkway():
    """4 m of the central aisle, 4.6 m wide: chequer plate, hazard edges and drain grates."""
    rng.seed(12); p = Part('walkway')
    quad(p, -2.3, 2.3, -2, 2, .004, BLACK * .6, False)
    for x in (-.9, .9):
        for y in (-1, 1):
            t = IRON * rng.uniform(.8, 1.1)
            sheet(p, x - .885, x + .885, y - .985, y + .985, .016, 3, 3, lambda *_: t * rng.uniform(.62, 1.12))
            for i in range(6):
                for j in range(6):
                    c, d = x - .74 + i * .296, y - .82 + j * .328
                    s = 1 if (i + j) % 2 else -1
                    if max(abs(c - x), abs(d - y)) > .7 and (i in (0, 5)) and (j in (0, 5)): rivets(p, [(c, d, .004)], .028, STEEL); continue
                    p.face([(c - .1, d - .085 * s - .02, .026), (c - .07, d - .085 * s - .035, .026), (c + .1, d + .085 * s + .02, .026), (c + .07, d + .085 * s + .035, .026)] if s > 0 else
                           [(c - .1, d + .085 + .02, .026), (c - .1 + .0, d + .085 - .02, .026), (c + .1, d - .085 - .02, .026), (c + .1, d - .085 + .02, .026)], STEEL * rng.uniform(.6, 1.1), False)
    for s in (-1, 1):
        with p.moved((s * 1.9, 0, .012), (0, 0, 90)): hazard(p, -1.99, 1.99, -.09, .09, 0, .31, .35)
        quad(p, *sorted((s * 2.0, s * 2.3)), -2, 2, .008, BLACK * .3, False)
        for k in range(20): quad(p, *sorted((s * 2.02, s * 2.28)), -1.95 + k * .2, -1.95 + k * .2 + .09, .02, STEEL * rng.uniform(.4, .7), False)
        for x in (2.01, 2.29): quad(p, s * x - .015, s * x + .015, -2, 2, .024, IRON, False)
    return p.done(.12, .6)


def flags():
    """Side floor, 8.7 x 4 m of worn stone flags."""
    rng.seed(14); p = Part('flags')
    quad(p, -4.35, 4.35, -2, 2, .003, MORTAR * .5, False)
    for j in range(4):
        x = -4.35
        while x < 4.34:
            w = rng.uniform(.8, 1.35)
            if 4.35 - x - w < .5: w = 4.35 - x
            t = STONE * rng.uniform(.5, .85) * (np.array([1.1, 1, .9]) if rng.random() < .5 else 1)
            p.face([(x + .012, -2 + j + .012, .012), (x + w - .012, -2 + j + .012, .012), (x + w - .012, -1 + j - .012, .012), (x + .012, -1 + j - .012, .012)], [t * rng.uniform(.6, 1.15) for _ in range(4)], False)
            x += w
    return p.done(.12, .6)


def oil():
    p = Part('oil'); p.mat = 'oil'
    r = random.Random(5)
    for cx, cy, size in ((0, 0, .8), (.95, .5, .28), (-.7, .75, .2), (.5, -.85, .16)):
        n, ph = 14, r.uniform(0, 6)
        rim = [(cx + size * (1 + .22 * math.sin(3 * a + ph) + .12 * math.sin(5 * a)) * math.cos(a), cy + size * .8 * (1 + .2 * math.cos(2 * a + ph)) * math.sin(a), .018) for a in (k / n * math.tau for k in range(n))]
        first = p.add([(cx, cy, .018)] + rim, [rgb('#12100e')] + [rgb('#1c1a1c')] * n, False)
        for k in range(n): p.tie((first, first + 1 + k, first + 1 + (k + 1) % n))
    return p.done(.1, 1)


# ---------------------------------------------------------------- machines
AXLE = 1.95


def dynamo():
    """Ring-frame dynamo, 3.8 x 4.9 m, 3.9 m tall. Its flywheel is the separate moving piece in front."""
    rng.seed(20); p = Part('dynamo')
    p.sweep(rect(3.8, 4.9), [(0, 0), (0, .16), (-.05, .2, 1.4)], STONE, cap=.8)
    for turn, long in ((0, 3.8), (90, 4.9), (180, 3.8), (270, 4.9)):
        with p.moved(rot=(0, 0, turn)), p.wall((0, -(2.45 if long < 4 else 1.9) - .004, 0)): hazard(p, -long / 2 + .02, long / 2 - .02, .02, .15, 0, .42, .3)
    for x in (-.95, .95):
        p.box((.34, 4.5, .2), (x, 0, .3), IRON, 'D'); p.box((.5, 4.6, .05), (x, 0, .225), IRON, 'D')
    with p.wall((0, .1, AXLE)):
        p.turn([(1.28, -.52, .6), (1.62, -.52), (1.74, -.42, 1.4), (1.74, .42), (1.62, .52, 1.5), (1.28, .52, 1.1), (1.24, .44, .7), (1.24, -.52, .5)], ENAMEL * 1.25, 24)
        p.mat = 'brass'; p.turn([(1.5, .521), (1.47, .55, 1.5), (1.40, .55, 1.4), (1.37, .521)], GOLD, 24); p.mat = 'iron'
        rivets(p, [(1.56 * math.cos(a), 1.56 * math.sin(a), .52) for a in ((k + .5) / 18 * math.tau for k in range(18))], .045, STEEL)
        for k in range(6):  # field coils
            with p.moved(rot=(0, 0, 30 + k * 60)), p.moved((0, .82, 0), (-90, 0, 0)):
                p.mat = 'brass'; p.turn([(.2, .02, .6), (.36, .04, .9), (.39, .1, 1.3), (.33, .16, .6), (.39, .22, 1.3), (.33, .28, .6), (.38, .35, 1.2), (.3, .42, .7)], COPPER, 9); p.mat = 'iron'
                p.box((.42, .84, .08), (0, 0, .0), IRON)
        p.turn([(.1, -.5, .6), (.74, -.48), (.78, -.4, 1.3), (.78, .4), (.74, .48, 1.3), (.46, .56, .9)], STEEL * .7, 18, flute=.07)  # armature
        p.mat = 'brass'; p.turn([(.42, .56), (.44, .58, 1.3), (.44, .95, 1.1), (.4, .98, 1.4), (.1, .985, .6)], COPPER, 18, flute=.05)  # commutator
        ring = disc(.72, 12, z=.8); p.pipe(ring + ring[:2], .035, GOLD, 5)
        for k in range(6):
            with p.moved(rot=(0, 0, k * 60)):
                p.box((.12, .3, .16), (0, .58, .78), GOLD); p.mat = 'glow-spark'; p.box((.09, .03, .1), (0, .445, .78), STONE, ao=False); p.mat = 'brass'
        p.mat = 'iron'
        p.pipe([(0, 0, -1.95), (0, 0, 1.75)], .12, STEEL, 10)
        with p.moved((0, 0, -1.95)): p.turn([(.0, 0), (.3, 0), (.3, .12, 1.3), (.12, .12)], IRON, 10)
        for z in (-1.45, 1.22):  # bearings on A-frames
            with p.moved((0, 0, z - .13)):
                p.plate([(-1.15, -1.6), (1.15, -1.6), (.9, -1.45), (.36, -.35), (.34, .1), (.18, .32), (-.18, .32), (-.34, .1), (-.36, -.35), (-.9, -1.45)], .26, ENAMEL * 1.25, True)
                p.box((1.7, .3, .4), (0, -1.6, .13), ENAMEL, 'F')
                p.mat = 'brass'; p.turn([(.3, -.05), (.3, .31, 1.2), (.24, .34, 1.5), (.13, .34, .8)], GOLD, 14)
                with p.moved((0, .3, .13), (-90, 0, 0)): p.turn([(.05, 0), (.05, .08), (.12, .12, 1.3), (.12, .28), (.06, .32, 1.4), (0, .34, 1.4)], GOLD, 8)
                p.mat = 'iron'
        for s in (-1, 1):  # feet, terminals
            p.box((.62, .95, .9), (s * 1.38, -1.28, 0), ENAMEL * 1.2, 'F'); p.box((.8, .1, 1.1), (s * 1.38, -1.68, 0), ENAMEL * 1.2, 'F')
    for x in (-.55, 0, .55):
        with p.moved((x, .1, AXLE + 1.62 + .08)): insulator(p, .13, .5, 2)
    with p.moved((0, .1, AXLE + 1.62)): p.box((1.6, .5, .26), (0, 0, .0), ENAMEL * 1.2, 'D')
    p.box((.7, .5, .75), (-1.2, 1.95, .6), IRON, 'D'); p.box((.75, .55, .04), (-1.2, 1.95, .98), GOLD * .6)
    with p.wall((-1.2, 1.70, .62)): handwheel(p, 0, 0, .2, 0, RED, .1, 8)
    return p.done(.5, .25, [((0, -1.0, AXLE), BLUE, .9, 1.4)])


def flywheel():
    """The turning part, node "wheel", with the outer bearing. Hinge 1.95 m up."""
    b = Part('flywheel')
    with b.wall((0, 0, AXLE)):
        with b.moved((0, 0, .36)):
            b.plate([(-.6, -1.72), (.6, -1.72), (.5, -1.6), (.2, -.3), (.2, .1), (.1, .2), (-.1, .2), (-.2, .1), (-.2, -.3), (-.5, -1.6)], .16, ENAMEL * 1.25, True)
            b.mat = 'brass'; b.turn([(.19, -.02), (.19, .2, 1.2), (.12, .26, 1.5), (0, .28, 1.4)], GOLD, 12)
    body = b.done(.4, plain={'brass': 'iron'})
    p = Part('wheel_mesh')
    with p.wall((0, 0, 0)):
        p.turn([(1.42, -.17, .6), (1.64, -.17), (1.66, -.14, 1.4), (1.66, .14, 1.1), (1.64, .17, 1.4), (1.42, .17, 1.1), (1.38, .12, .7), (1.38, -.12, .6), (1.42, -.17, .6)], RED * .8, 28)
        p.turn([(.12, -.24, .6), (.3, -.24), (.33, -.2, 1.4), (.33, .2), (.28, .25, 1.5), (.12, .25, 1.2)], IRON, 14)
        for k in range(6):
            with p.moved(rot=(0, 0, k * 60)):
                p.pipe([(.0, .28, 0), (.13, .6, 0), (.13, .85, 0), (.02, 1.12, 0), (.0, 1.42, 0)], lambda t: .115 - .045 * math.sin(t * PI) , RED * .8, 7)
                rivets(p, [(0, 1.53, .165)], .06, STEEL)
        p.mat = 'brass'; p.turn([(1.62, .168), (1.6, .19, 1.4), (1.575, .19, 1.3), (1.56, .168)], GOLD, 28)
    mesh = p.done(.4, plain={'brass': 'iron'})
    return body, mesh


def transformer():
    """Open three-limb transformer: glowing windings in a laminated core. 2.7 wide, 1.7 deep, 3.5 tall."""
    rng.seed(22); p = Part('transformer')
    p.sweep(rect(2.7, 1.7), [(0, 0), (0, .12), (-.06, .16, 1.4)], STONE, cap=.8)
    for y in (-.55, .55): p.box((2.5, .2, .16), (0, y, .24), IRON, 'D')
    for z in (.5, 2.36):
        for y, t in ((-.27, 1.0), (0, .8), (.27, 1.0)): p.box((2.5, .25, .4), (0, y, z), IRON * t, '')
        for y in (-.44, .44):
            p.box((2.6, .08, .16), (0, y, z), ENAMEL * 1.3)
            with p.wall((0, y - .04 if y < 0 else y, z)): rivets(p, [(x, 0, 0 if y < 0 else 0) for x in (-1.2, -.4, .4, 1.2)] if y < 0 else [], .05, GOLD)
    for x in (-.85, 0, .85):
        p.box((.3, .3, 1.5), (x, 0, 1.43), IRON, 'TD')
        with p.moved((x, 0, .72)):
            for k in range(5):
                z = k * .285
                p.mat = 'brass'; p.turn([(.2, z, .5), (.375, z + .015, .9), (.405, z + .08, 1.35), (.375, z + .205, 1.0), (.2, z + .22, .8)], COPPER, 10)
                p.mat = 'glow-coil'
                if k < 4: p.turn([(.33, z + .20), (.33, z + .30)], STONE, 10)
            p.mat = 'iron'
        with p.moved((x, 0, 2.56)): insulator(p, .19, .8, 3)
        p.mat = 'brass'
        with p.moved((x, 0, 3.34)): p.turn([(.04, 0), (.1, .04, 1.3), (.1, .1, 1.4), (0, .16, 1.4)], GOLD, 8)
        p.mat = 'iron'
    p.mat = 'brass'; p.pipe([(-.95, 0, 3.42), (.95, 0, 3.42)], .035, COPPER, 5)
    for x in (-1.22, 1.22):
        p.pipe([(x, -.6, .3), (x, -.6, 2.3), (x, -.5, 2.55), (x, 0, 2.6), (x, .5, 2.55), (x, .6, 2.3), (x, .6, .3)], .05, COPPER, 5)
    p.mat = 'iron'
    with p.wall((0, -.86, 0)):
        p.box((.5, .34, .03), (0, .42, .03), YELLOW, 'D')
        p.face([(.03, .56, .05), (-.09, .41, .05), (-.01, .41, .05), (-.04, .28, .05), (.09, .44, .05), (.01, .44, .05)], BLACK, False)
    return p.done(.4, .28, [((x, y, z), FIRE, .9, .9) for x in (-.43, .43) for y in (-.7, .7) for z in (1.4,)])


def spark_column():
    """The spark column: copper helix, stacked porcelain, and a brass thistle that holds the lightning. 5.75 m tall, radius 1.9."""
    p = Part('spark_column')
    octo = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in ((k + .5) / 8 * math.tau for k in range(8))]
    p.sweep(octo(1.9), [(0, 0), (0, .14), (-.05, .18, 1.5), (-.6, .181, .7), (-.6, .42), (-.66, .47, 1.5)], STONE, cap=.7)
    rng.seed(30)
    for k in range(8):
        with p.moved(rot=(0, 0, k * 45)), p.wall((0, -1.9 * math.cos(PI / 8) - .004, 0)): hazard(p, -.7, .7, .015, .13, 0, .35, .35)
    for k in range(6):
        a = k / 6 * math.tau
        with p.moved((.95 * math.cos(a), .95 * math.sin(a), .46)): insulator(p, .12, .34, 2, 6)
    p.turn([(.4, .47), (1.1, .8, .6), (1.14, .82), (1.14, .92, 1.4), (1.0, .95, 1.2), (.5, .96)], TIMBER, 16)
    p.mat = 'brass'
    turns, per = 5, 12
    p.pipe([((1.02 - .05 * t) * math.cos(t * math.tau), (1.02 - .05 * t) * math.sin(t * math.tau), 1.04 + .17 * t) for t in (k / per for k in range(turns * per + 1))], .055, COPPER * 1.1, 4)
    p.mat = 'iron'
    for k in range(4):
        a = (k + .5) * PI / 2; p.box((.09, .09, 1.05), (.98 * math.cos(a) * .97, .98 * math.sin(a) * .97, 1.46), TIMBER * 1.2, 'D')
    # shaft: wound copper between porcelain skirts
    prof = [(.5, .95, .7), (.5, 1.1, 1.2), (.42, 1.2)]
    for k in range(4): prof += [(.36, 1.3 + k * .62, .7), (.52 - .05 * k, 1.36 + k * .62, .8), (.5 - .05 * k, 1.42 + k * .62, 1.5), (.34 - .02 * k, 1.52 + k * .62, 1.1)]
    p.turn(prof + [(.26, 3.8, 1), (.24, 4.05, 1.2)], PORCELAIN, 12)
    p.mat = 'brass'
    for k in range(4):
        z = 1.55 + k * .62; r = .37 - .025 * k
        p.turn([(r - .06, z, .5), (r, z + .03, 1.2), (r - .03, z + .10, .6), (r, z + .165, 1.3), (r - .03, z + .23, .6), (r, z + .3, 1.2), (r - .06, z + .33, .6)], COPPER, 12)
    p.turn([(.24, 4.02, .7), (.42, 4.08), (.5, 4.18, 1.4), (.42, 4.28, 1.5), (.2, 4.34, .8), (.16, 4.5), (.3, 4.62, 1.3), (.1, 4.72, 1.3), (0, 4.74)], GOLD, 14)
    for k in range(8):  # the thistle's leaves
        a = k / 8 * math.tau; c, s = math.cos(a), math.sin(a)
        path = [(r * c, r * s, z) for r, z in ((.38, 4.2), (.78, 4.34), (.98, 4.72), (.9, 5.12), (.66, 5.42), (.60, 5.62) if k % 2 else (.70, 5.5))]
        p.pipe(path, lambda t: .062 * (1 - .75 * t), GOLD, 4)
        with p.moved(path[-1]): p.turn([(0, -.06), (.065, 0, 1.3), (0, .07, 1.5)], GOLD, 6)
    p.mat = 'glow-spark'
    with p.moved((0, 0, 5.02)): p.turn([(0, -.27), (.19, -.19), (.27, 0), (.19, .19), (0, .27)], STONE, 10)
    for k, (r, z) in enumerate(((.62, 5.6), (.92, 5.1), (.62, 5.6), (.97, 4.75), (.92, 5.1), (.62, 5.6), (.97, 4.75))):
        a = (k * 3 % 8) / 8 * math.tau; zigzag(p, (.1 * math.cos(a), .1 * math.sin(a), 5.05), (r * math.cos(a), r * math.sin(a), z), STONE, .026, 6, .07, k)
    for k, a in enumerate((.6, 2.9, 4.7)): zigzag(p, (.97 * math.cos(a), .97 * math.sin(a), 4.7), (1.0 * math.cos(a + .5), 1.0 * math.sin(a + .5), 1.95), STONE, .024, 12, .13, 20 + k)
    # guard rail
    p.mat = 'iron'
    ring = octo(1.72)
    for x, y in ring:
        p.pipe([(x, y, .16), (x, y, 1.12)], .03, GOLD * .8, 5)
        with p.moved((x, y, 1.12)): p.turn([(.03, 0), (.055, .04, 1.3), (0, .1, 1.4)], GOLD * .9, 6)
    for z in (.62, 1.06): p.pipe([(x, y, z) for x, y in ring + ring[:1]], .022, GOLD * .8, 5)
    for k in (0, 2, 4, 6):
        with p.moved(rot=(0, 0, k * 45)), p.wall((0, -1.72 * math.cos(PI / 8) - .025, .84)):
            p.plate([(-.24, -.2), (.24, -.2), (0, .22)], .02, YELLOW, True)
            p.face([(.02, .1, .024), (-.05, -.03, .024), (-.005, -.03, .024), (-.025, -.14, .024), (.055, 0, .024), (.01, 0, .024)], BLACK, False)
    return p.done(.45, .28, [((0, 0, 5.1), BLUE, 0.0, 1.0)] + [((1.6 * math.cos(a), 1.6 * math.sin(a), 5.0), BLUE, 1.0, 2.6) for a in (.4, 2.5, 4.6)])


def boiler():
    """Fire-tube boiler front in its brick setting, 2.7 wide, 1.6 deep (from the wall), 4.3 tall."""
    rng.seed(33); p = Part('boiler')
    D = 1.25
    with p.wall((0, -D, 0)):
        quad(p, -1.35, 1.35, 0, 3.75, -.012, MORTAR)
        bricks(p, -1.35, 1.35, .3, 3.7, 0, lambda x, y: math.dist((x, y), (0, 2.45)) > 1.0 and not (abs(x) < .92 and y < 1.45), .5, .21, BRICK * .95)
        p.box((2.7, .3, .1), (0, .15, .05), STONE, 'FD')
        with p.moved((0, 2.45, 0)):
            p.turn([(1.2, 0), (1.2, .08, 1.3), (1.12, .14, 1.5), (1.02, .14), (1.0, .06, .6), (.94, .06, .7), (.9, .16, 1.2), (.62, .28, 1.2), (.0, .34, 1.4)], IRON * 1.1, 22)
            rivets(p, [(1.09 * math.cos(a), 1.09 * math.sin(a), .14) for a in (k / 18 * math.tau for k in range(18))], .042, STEEL)
            with p.moved((0, -.32, .24)):
                p.turn([(.3, 0), (.3, .06, 1.4), (.2, .1, 1.3), (0, .12, 1.3)], IRON, 12); p.box((.66, .08, .05), (0, 0, .13), STEEL, 'D'); p.turn([(.06, .12), (.06, .2, 1.4), (0, .21, 1.4)], GOLD, 6)
        dial(p, 0, 2.92, .2, 70, .22, face='iron')
        for s in (-1, 1): dial(p, s * 1.02, 3.42, .11, 120 - 60 * s, .0, 8, 3, 'iron')
        for x in (.62,):  # water gauge glass
            p.mat = 'brass'; p.pipe([(x, 2.05, .24), (x, 2.05, .34), (x, 2.75, .34), (x, 2.75, .22)], .028, GOLD, 5); p.mat = 'iron'
        p.box((1.86, 1.16, .14), (0, .88, .07), IRON * 1.05, 'D')
        rivets(p, [(x, y, .14) for x in (-.86, 0, .86) for y in (.36, .88, 1.38)], .034)
        for s in (-1, 1):  # fire doors, ajar in the grate slots
            d = arch(.64, .62, s * .44, .74, 6, .16)
            p.mat = 'glow-fire'; p.face([(x, y, .145) for x, y in d], STONE, False); p.mat = 'iron'
            p.sweep(d, [(.07, .14), (.07, .2, 1.3), (0, .22, 1.5), (0, .145, .6)], IRON)
            for k in range(4): p.box((.62, .062, .04), (s * .44, .80 + k * .135, .18), IRON * 1.1, 'LRD')
            p.box((.05, .5, .05), (s * .44, 1.0, .21), STEEL, 'D'); p.box((.16, .05, .06), (s * .2, 1.0, .24), GOLD, 'D')
            p.mat = 'glow-fire'; quad(p, s * .44 - .28, s * .44 + .28, .42, .58, .145, STONE, False); p.mat = 'iron'
            for k in range(5): p.box((.04, .2, .05), (s * .44 - .24 + k * .12, .5, .165), IRON, 'FBD')
    for s in (-1, 1): p.face([(s * 1.35, -D, 0), (s * 1.35, 0, 0), (s * 1.35, 0, 3.7), (s * 1.35, -D, 3.7)][::s], BRICK * .7)
    p.sweep([(-1.35, 0), (-1.35, -D), (1.35, -D), (1.35, 0)], [(0, 3.62), (.06, 3.66, 1.2), (.06, 3.78, 1.4), (0, 3.8, 1.3)], CREAM * .5, False)
    p.face([(-1.35, -D, 3.8), (1.35, -D, 3.8), (1.35, 0, 3.8), (-1.35, 0, 3.8)], BRICK * .6)
    p.mat = 'brass'
    p.pipe(curve([(-.5, -.9, 3.8), (-.5, -.9, 4.05), (-.4, -.86, 4.2), (.1, -.8, 4.22), (.5, -.7, 4.22), (.62, .05, 4.22)], 2), .12, COPPER, 8)
    with p.moved((-.5, -.9, 3.8)): p.turn([(.24, 0), (.24, .07, 1.4), (.13, .09, 1.2)], GOLD, 10)
    p.mat = 'iron'
    return p.done(.5, .25, [((s * .44, -D - .45, z), FIRE, 1.5, 1.7) for s in (-1, 1) for z in (.5, 1.1)])


def battery():
    """Rack of glass accumulator jars, 2.4 wide, 0.7 deep, 2.35 tall."""
    p = Part('battery')
    for x in (-1.16, 0, 1.16):
        for y in (-.62, -.08): p.box((.07, .07, 2.2), (x, y, 1.1), TIMBER * .8, 'D')
        p.box((.07, .5, .06), (x, -.35, 2.17), TIMBER * .8)
    r = random.Random(8)
    for z in (.2, .9, 1.6):
        p.box((2.4, .66, .06), (0, -.35, z), TIMBER, '' if z > .3 else 'D'); p.box((2.4, .03, .1), (0, -.69, z + .03), TIMBER * 1.2, 'D')
        for k in range(6):
            x = -.98 + k * .37 + (.13 if k > 2 else 0)
            p.mat = 'glow-cell' if r.random() < .78 else 'iron'
            with p.moved((x, -.37, z + .03)): p.turn([(.15, .01), (.155, .06, 1.2), (.155, .36, .9), (.11, .42, 1.3)], rgb('#2f6f70'), 6)
            p.mat = 'iron'
            with p.moved((x, -.37, z + .44)): p.turn([(.125, -.02), (0, .04, 1.5)], BLACK * 1.7, 6)
            for s in (-1, 1): p.pipe([(x + s * .055, -.37, z + .45), (x + s * .055, -.37, z + .56)], .022, COPPER, 3)
            if k not in (2, 5): p.pipe([(x + .055, -.37, z + .54), (x + .185, -.37, z + .57), (x + .315, -.37, z + .54)], .014, COPPER, 3)
    return p.done(.3, .35, [((0, -.75, z), np.array([.3, 1.0, 1.0]), .8, .9) for z in (.6, 1.3)])


def switchboard():
    """7 m of veined marble on an iron and mahogany frame: dials, knife switches, fuses, lamps, a control desk and a pediment."""
    rng.seed(40); noise.seed_set(40); p = Part('switchboard')
    vein = lambda x, y: MARBLE * (.45 + .55 * min(1, abs(noise.fractal(Vector((x * 1.3 + 5, y * 1.3, 2.2)), 1.0, 2.0, 4)) * 4 + .25))
    back = .42
    p.sweep([(-3.5, 0), (-3.5, -.9), (3.5, -.9), (3.5, 0)], [(-.08, 0, .5), (-.08, .12), (0, .13, 1.2), (0, .2, 1.4), (-.04, .22), (-.04, .86), (0, .88, 1.4), (0, .95, 1.6), (-.03, .96, 1.4)], MAHOGANY, False)
    p.sweep([(-3.5, 0), (-3.5, -back), (3.5, -back), (3.5, 0)], [(-.05, 3.0, .7), (.03, 3.04, 1.2), (.03, 3.16), (.09, 3.2, 1.5), (.12, 3.32, 1.2), (.12, 3.36, 1.6), (-.3, 3.38, 1.2)], MAHOGANY, False)
    for s in (-1, 1): p.face([(s * 3.45, -back, .9), (s * 3.45, 0, .9), (s * 3.45, 0, 3.05), (s * 3.45, -back, 3.05)][::s], MAHOGANY * .7)
    with p.moved((0, -.9, .96), (28, 0, 0)): sheet(p, -3.45, 3.45, 0, .55, 0, 10, 1, lambda x, y: IRON * rng.uniform(.8, 1.2))
    p.face([(3.46, -.9, .95), (3.46, -.42, .95), (3.46, -.42, 1.21)], IRON); p.face([(-3.46, -.42, 1.21), (-3.46, -.42, .95), (-3.46, -.9, .95)], IRON)
    with p.wall((0, -.86, 0)):
        for k in range(5): p.sweep(rect(1.2, .5, -2.72 + 1.36 * k, .54), [(0, 0), (0, .025, 1.4), (-.05, .004, .7), (-.1, .02, 1.2)], MAHOGANY, cap=1.2)
    with p.wall((0, -back, 0)):
        quad(p, -3.45, 3.45, 1.0, 3.05, -.03, SOOT, False)
        for k in range(6):
            x = -3.4 + 1.36 * k
            p.box((.12, 1.9, .1), (x, 2.08, .03), MAHOGANY, 'FBD')
            p.mat = 'brass'; p.box((.03, 1.86, .02), (x, 2.08, .09), GOLD, 'FBD'); p.mat = 'iron'
        for k in range(5):
            x = -2.72 + 1.36 * k
            sheet(p, x - .61, x + .61, 1.18, 3.02, 0, 5, 6, vein)
            rivets(p, [(x + a * .55, b, 0) for a in (-1, 1) for b in (1.26, 2.94)], .03, GOLD)
            if k % 2 == 0:
                dial(p, x, 2.62, .27, (70, 0, 20, 0, 130)[k], 0, 14, 7)
                for a in (-1, 1): dial(p, x + a * .43, 2.2, .1, 60 + 40 * a + k * 9, 0, 8, 3)
            else:
                for a in (-1, 1): dial(p, x + a * .29, 2.65, .2, 90 + 50 * a * (k - 2), 0, 12, 6)
                p.mat = 'iron'; p.box((.8, .2, .05), (x, 2.24, .025), BLACK * 1.5, 'D')
                for j in range(5):
                    p.box((.09, .15, .06), (x - .32 + j * .16, 2.24, .07), PORCELAIN, 'D')
                    p.mat = 'brass'; quad(p, x - .345 + j * .16, x - .295 + j * .16, 2.145, 2.335, .06, COPPER); p.mat = 'iron'
            for a in (-1, 0, 1) if k % 2 else (-.7, .7):  # knife switches
                sx, up = x + a * .38, (k + int(a * 2)) % 3 != 0
                p.box((.2, .5, .035), (sx, 1.72, .018), BLACK * 1.6, 'D')
                p.mat = 'brass'
                for b in (1.55, 1.88): p.box((.15, .06, .07), (sx, b, .07), GOLD, 'DF')
                for b in (-.055, .055):
                    end = (1.9, .09) if up else (1.74, .36)
                    p.pipe([(sx + b, 1.54, .09), (sx + b, *end)], .02, COPPER, 4)
                p.mat = 'iron'
                p.pipe([(sx - .1, *end), (sx + .1, *end)], .024, BLACK * 2, 5)
                p.pipe([(sx, *end), (sx, end[0] + (.02 if up else .1), end[1] + (.14 if up else .1))], .03, RED, 5)
            for j in range(3):  # warning lamps
                lx = x - .16 + j * .16
                p.mat = 'brass'
                with p.moved((lx, 1.33, 0)):
                    p.turn([(.05, 0), (.045, .03, 1.4), (.035, .03)], GOLD, 6); p.mat = 'glow-red' if (j + k) % 3 == 0 else 'glow-lamp'
                    p.turn([(.036, .02), (.03, .06), (0, .075)], STONE, 6)
                p.mat = 'iron'
        # pediment
        p.plate([(-1.5, 3.36), (1.5, 3.36), (1.42, 3.5), (.8, 3.62), (.62, 3.95), (.3, 4.14), (0, 4.2), (-.3, 4.14), (-.62, 3.95), (-.8, 3.62), (-1.42, 3.5)], .1, MAHOGANY)
        dial(p, 0, 3.74, .3, 160, .1, 16, 9)
        for s in (-1, 1):
            for x in (1.2, 2.7):
                p.mat = 'brass'; p.pipe(curve([(s * x, 3.2, .1), (s * x, 3.55, .16), (s * x, 3.68, .4), (s * x, 3.52, .6)], 2), .022, GOLD, 4)
                with p.moved((s * x, 3.36, .6), (-90, 0, 0)):
                    p.turn([(.17, 0, .8), (.15, .05), (.05, .15, 1.3), (.03, .19)], GOLD, 9); p.mat = 'glow-lamp'; p.face([(a, b, .03) for a, b, _ in reversed(disc(.14, 9))], STONE, False)
                p.mat = 'iron'
    for k in range(10):  # levers on the desk
        x = -3.06 + k * .68
        if k % 3 == 1:
            with p.moved((x, -.66, 1.09), (28, 0, 0)): handwheel(p, 0, 0, .15, 0, GOLD, .1, 8)
        else:
            t = -.1 if k % 2 else .14
            p.pipe([(x, -.68, 1.06), (x, -.68 - t, 1.36)], .018, STEEL, 4)
            with p.moved((x, -.68 - t, 1.36)): p.turn([(0, -.03), (.035, 0), (0, .04, 1.4)], RED if k % 2 else BLACK * 2, 6)
    return p.done(.3, .3, [((s * x, -1.0, 3.1), WARM, .45, 1.6) for s in (-1, 1) for x in (1.2, 2.7)], .8)


def workbench():
    """Fitter's bench, 3 m, with vice, tools on a board, gears, lamp and oil cans. Back to a wall."""
    p = Part('workbench')
    rng.seed(50)
    for k in range(4): p.box((3.0, .22, .09), (0, -.12 - .225 * k, .9), TIMBER * rng.uniform(.75, 1.1), 'D')
    p.box((2.8, .05, .16), (0, -.82, .78), TIMBER * .8, 'TBD')
    for x in (-1.36, 1.36):
        for y in (-.8, -.12): p.box((.12, .12, .86), (x, y, .43), TIMBER * .8, 'TD')
    p.box((2.7, .7, .05), (0, -.45, .24), TIMBER * .7)
    for x in (.45, .95):
        p.box((.46, .6, .5), (x, -.5, .6), MAHOGANY * .8, 'TB')
        with p.wall((x, -.8, 0)):
            for y in (.5, .72): p.sweep(rect(.42, .19, 0, y), [(0, 0), (-.01, .02, 1.5)], MAHOGANY, cap=1.1); p.box((.12, .03, .03), (0, y, .035), GOLD, 'D')
    with p.wall((0, -.02, 0)):
        for k in range(5): quad(p, -1.4, 1.4, 1.2 + k * .22, 1.415 + k * .22, .03, TIMBER * rng.uniform(.4, .6))
        for x in (-1.36, 1.36): p.box((.09, 1.45, .05), (x, 1.6, .02), TIMBER * .8, 'FBD')
        p.sweep(rect(2.84, 1.16, 0, 1.76), [(0, 0), (0, .07, 1.2), (-.05, .07, 1.4), (-.05, .03, .6)], TIMBER)
        for k in range(5):  # spanners, small to large
            x, h = -1.2 + k * .17, .3 + k * .09
            with p.moved((x, 2.2, .04)): p.plate([(-.02, -h), (.02, -h), (.022, -.09), (.055, -.05), (.055, .05), (.02, .02), (-.02, .02), (-.055, .05), (-.055, -.05), (-.022, -.09)], .02, STEEL)
        with p.moved((-.05, 2.05, .04)): p.plate([(-.3, 0), (.22, -.1), (.34, -.12), (.44, .02), (.36, .1), (.24, .06), (-.3, .05)], .02, STEEL * .9)  # saw
        for x, a in ((.62, 8), (.85, -6)):
            with p.moved((x, 1.75, .04), (0, 0, a)): p.plate(rect(.04, .5), .03, TIMBER * 1.4); p.box((.2, .09, .08), (0, .28, .04), STEEL * .8, 'D')
        for x, y, r in ((1.12, 1.95, .2), (1.2, 1.5, .13), (-.1, 1.5, .11)):
            n = 16; p.plate([(x + r * (1 if k % 4 < 2 else .82) * math.cos(a), y + r * (1 if k % 4 < 2 else .82) * math.sin(a)) for k, a in ((k, k / n * math.tau) for k in range(n))], .06, GOLD * .7)
            p.face(disc(r * .3, 8, x, y, .064), BLACK, False)
    with p.moved((-.95, -.72, .945)):  # vice
        p.turn([(.13, 0), (.13, .03, 1.4), (.07, .05), (.07, .12)], IRON, 8); p.box((.16, .34, .12), (0, -.02, .17), IRON); p.box((.24, .07, .14), (0, -.05, .26), STEEL); p.box((.24, .07, .14), (0, -.19, .26), STEEL)
        p.pipe([(0, -.2, .16), (0, -.36, .16)], .025, STEEL, 5); p.pipe([(-.12, -.35, .16), (.12, -.35, .16)], .014, STEEL, 4)
    for x, y, s in ((.1, -.5, 1), (.32, -.36, .75)):
        with p.moved((x, y, .945)): p.turn([(.09 * s, 0), (.1 * s, .02), (.09 * s, .12 * s, 1.2), (.03 * s, .2 * s, 1.4), (0, .21 * s)], COPPER * .8, 8); p.pipe([(0, 0, .18 * s), (.06 * s, 0, .3 * s), (.2 * s, 0, .4 * s)], .012, COPPER, 4)
    p.mat = 'brass'
    p.pipe(curve([(1.25, -.2, .94), (1.25, -.18, 1.3), (1.15, -.3, 1.52), (.95, -.42, 1.42)], 2), .018, GOLD, 4)
    with p.moved((.95, -.42, 1.26)): p.turn([(.15, 0, .8), (.13, .05), (.05, .15, 1.3), (.02, .18)], GOLD, 9); p.mat = 'glow-lamp'; p.face([(a, b, .03) for a, b, _ in reversed(disc(.125, 9))], STONE, False)
    return p.done(.35, .28, [((.95, -.45, 1.3), WARM, 1.3, 1.1)], plain={'brass': 'iron'})


def drum():
    """A wooden reel of armoured cable, 1.5 m across, standing on edge, its axle along x."""
    p = Part('drum'); rng.seed(60)
    with p.moved((0, 0, .755), (0, 90, 0)):
        for s in (-1, 1):
            z0, z1 = (.3, .37) if s > 0 else (-.37, -.3)
            p.turn([(.75, z0), (.75, z1, 1.2)], TIMBER, 16)
            for z, way in ((z1 if s > 0 else z0, s), (z0 if s > 0 else z1, -s)):
                for k in range(5):  # planks
                    a, b = -.75 + k * .3, -.75 + (k + 1) * .3 - .012
                    rim = [math.acos(max(-1, min(1, v / .75))) for v in (a, b)]
                    top = [(.75 * math.cos(t), .75 * math.sin(t), z) for t in (rim[1], (rim[0] + rim[1]) / 2, rim[0])]
                    pts = [(x, -y, q) for x, y, q in reversed(top)] + [(x, y, q) for x, y, q in reversed(top)][::1]
                    loop = [(x, -y, q) for x, y, q in reversed(top)] + top
                    p.face(loop if way > 0 else loop[::-1], TIMBER * rng.uniform(.7, 1.2))
            with p.moved((0, 0, s * .37), (0 if s > 0 else 180, 0, 0)): p.turn([(.16, 0), (.16, .03, 1.4), (.07, .035, 1), (.06, -.02, .3)], IRON, 10); rivets(p, [(.5 * math.cos(a), .5 * math.sin(a), 0) for a in (k * PI / 3 + .3 for k in range(6))], .04)
        prof = []
        for k in range(7): prof += [(.57, -.3 + k * .086, .5), (.61, -.3 + k * .086 + .043, 1.5)]
        p.turn(prof + [(.57, .3, .5)], BLACK * 2.6, 14)
    p.pipe(curve([(-.05, .1, 1.33), (-.05, -.4, 1.2), (-.08, -.72, .6), (-.2, -.78, .1), (-.5, -.7, .06), (-.62, -.45, .06)], 2), .045, BLACK * 2.6, 6)
    for x in (-.25, .25): p.box((.14, .3, .12), (x, -.55, .06), TIMBER * .7, 'D')
    return p.done(.35)


def manifold():
    """Pipe bank with valves and gauges, 3.6 wide, 0.8 deep, 4.2 tall. Back to a wall."""
    p = Part('manifold')
    for x, r, y, t, m in ((-1.45, .2, -.52, IRON, 'iron'), (-.8, .13, -.55, COPPER, 'brass'), (-.25, .13, -.55, COPPER, 'brass'), (.45, .2, -.52, IRON, 'iron'), (1.35, .15, -.55, COPPER, 'brass')):
        p.mat = m
        top = 4.1 if r > .18 else 3.4
        p.pipe(curve([(x, y, 0), (x, y, 1.4), (x, y, top - .45), (x, y + .12, top - .1), (x, -.2, top), (x, .27, top)], 2), r, t, 8)
        for z in (.12, 2.5):
            with p.moved((x, y, z)): p.turn([(r, -.06, .7), (r * 1.5, -.055, .7), (r * 1.5, .055, 1.3), (r, .06, 1.4)], t, 8)
        p.mat = 'iron'
    p.mat = 'iron'
    for z, r in ((1.75, .17), (.62, .11)):
        p.pipe([(-1.75, -.55, z), (1.75, -.55, z)], r, IRON * 1.1, 8)
        for s in (-1, 1):
            with p.moved((s * 1.75, -.55, z), (0, 90 * s, 0)): p.turn([(r * 1.4, -.1, .7), (r * 1.4, 0, 1.2), (0, .02, 1.4)], IRON, 10)
        for x in (-1.12, .1, .9):
            with p.moved((x, -.55, z), (0, 90, 0)): p.turn([(r, -.05, .7), (r * 1.4, -.045, .7), (r * 1.4, .045, 1.3), (r, .05, 1.4)], IRON, 8)
    with p.wall((0, -.7, 0)):
        for x, y, r, t in ((-1.45, 1.75, .27, RED), (.45, 1.75, .27, RED), (-.52, .62, .17, GOLD), (1.35, 1.75, .2, GOLD), (-.8, 2.95, .14, RED), (-.25, 2.95, .14, RED)): handwheel(p, x, y, r, -.02, t, .16)
        for x, y, r, a in ((-.52, 2.12, .17, 40), (.95, 2.2, .14, 110)):
            p.mat = 'brass'; p.pipe([(x, 1.85, .1), (x, y, .1)], .03, GOLD, 5); dial(p, x, y, r, a, .1, 12, 6, 'iron')
    for z in (.3, 3.0): p.box((3.4, .1, .1), (0, -.3, z), IRON)
    return p.done(.4, plain={'brass': 'iron'})


def catwalk():
    """4 m of overhead walkway on brackets, origin at the wall and at deck level less 0.1. Seen mostly from below."""
    p = Part('catwalk')
    for k in range(14): p.box((.16, 1.36, .03), (-1.86 + k * .286, -1.12, .1), IRON * (.8 if k % 2 else 1.0), 'FBT')
    for y in (-.46, -1.8): p.sweep([(-2, y - .04), (2, y - .04)], [(-.08, 0, .7), (0, 0, .7), (0, .16, 1.1), (-.08, .16, 1.4)], IRON * 1.1, False)
    for x in (-1, 1):
        with p.moved((x - .05, -.26, .02), (90, 0, 90)): p.plate([(0, 0), (-1.5, 0), (-1.5, -.08), (-1.0, -.13), (-.45, -.42), (-.1, -.95), (0, -1.0)][::-1], .1, IRON, True)
    for x in (-1.5, -.5, .5, 1.5): p.pipe([(x, -1.8, .14), (x, -1.8, 1.14)], .026, GOLD * .7, 5)
    p.pipe([(-2, -1.8, 1.14), (2, -1.8, 1.14)], .034, GOLD * .85, 5); p.pipe([(-2, -1.8, .66), (2, -1.8, .66)], .02, GOLD * .7, 4)
    for x in (-1.5, -.5, .5):
        n = 8; ring = [(x + .5 + .2 * math.cos(a), -1.8, .4 + .2 * math.sin(a)) for a in (k / n * math.tau for k in range(n))]; p.pipe(ring + ring[:2], .014, IRON, 3)
    return p.done(.4)


LETTERS = {'E': [(0, 0, 0, 1), (0, 1, .6, 1), (0, .5, .5, .5), (0, 0, .6, 0)], 'X': [(0, 0, .65, 1), (0, 1, .65, 0)], 'I': [(.1, 0, .1, 1)], 'T': [(0, 1, .7, 1), (.35, 0, .35, 1)]}


def bridge():
    """Footbridge between the catwalks, 18.2 m, carrying the lit EXIT sign."""
    p = Part('bridge')
    half = 9.1
    for k in range(23): p.box((.45, 1.1, .03), (-half + .3 + k * .795, 0, .1), IRON * (.8 if k % 2 else 1.0), 'FBT')
    for s in (-1, 1):
        y = s * .58
        path = [(-half, y), (half, y)]
        p.box((2 * half, .08, .24), (0, y, .06), IRON * 1.1, 'LR')
        p.pipe([(-half, y, 1.14), (half, y, 1.14)], .036, GOLD * .85, 5)
        for k in range(14):
            x = -half + .1 + k * 1.3692
            p.pipe([(x, y, .16), (x, y, 1.14)], .026, GOLD * .7, 3)
            if k < 13: p.pipe([(x, y, .2), (x + 1.3692, y, 1.12)], .016, IRON * 1.2, 3); p.pipe([(x, y, 1.12), (x + 1.3692, y, .2)], .016, IRON * 1.2, 3)
        arc = [(x, y, -.75 + .72 * (1 - (abs(x) / half) ** 3)) for x in (-half + 2 * half * k / 16 for k in range(17))]
        p.pipe(arc, .05, IRON, 5)
        for x, _, z in arc[1:4] + arc[13:16]: p.pipe([(x, y, z), (x, y, -.05)], .025, IRON, 4)
    for s in (-1, 1): p.pipe([(s * .95, -.6, .0), (s * .95, -.6, -.22)], .025, GOLD, 4)
    with p.wall((0, -.6, -.5)):
        p.sweep(rect(2.5, .62), [(0, -.08), (0, .04), (-.05, .06, 1.5), (-.07, .02, .7)], GOLD * .9, cap=False)
        p.face([(x, y, .02) for x, y in rect(2.4, .52)], ENAMEL * .8); p.face([(x, y, -.08) for x, y in reversed(rect(2.5, .62))], IRON)
        p.mat = 'glow-lamp'
        x = -.76
        for ch in 'EXIT':
            for a, b, c, d in LETTERS[ch]:
                k = .34; t = Vector((c - a, d - b)).normalized() * .035; n = Vector((-t.y, t.x))
                u, v = Vector((x + a * k * 1.1, (b - .5) * k)) - t, Vector((x + c * k * 1.1, (d - .5) * k)) + t
                p.face([(*(u - n), .045), (*(v - n), .045), (*(v + n), .045), (*(u + n), .045)], STONE, False)
            x += .43 if ch != 'I' else .25
    return p.done(.35, .28)


def crane():
    """Travelling crane on the wall rails, 21 m, with trolley and hook over the right-hand dynamo."""
    p = Part('crane'); rng.seed(70)
    z0, z1 = 5.74, 6.22
    paint_ = YELLOW * .62
    for y in (-.42, .42):
        p.box((20.9, .05, z1 - z0), (0, y, (z0 + z1) / 2), paint_, 'LRTD'); p.box((20.9, .24, .06), (0, y, z0), paint_ * 1.1, 'LR'); p.box((19.4, .24, .06), (0, y, z1), paint_ * 1.1, 'LR')
        for k in range(9): p.box((.06, .2, z1 - z0 - .06), (-9.6 + k * 2.4, y, (z0 + z1) / 2), paint_, 'TD')
        with p.wall((0, y - .03, 0)): rivets(p, [(-9.0 + k * 1.2, 5.98, 0) for k in range(16)] if y < 0 else [], .035, YELLOW)
    for s in (-1, 1): p.box((.4, 1.7, .26), (s * 10.22, 0, 5.86), IRON);
    for x in (-6.4, 6.4):
        with p.wall((x, -.55, 6.0)): hazard(p, -.9, .9, -.12, .12, 0, .3, .5)
    with p.moved((4.4, 0, 0)):
        p.box((.9, 1.2, .2), (0, 0, 6.36), IRON);
        with p.moved((-.35, 0, 6.56), (0, 90, 0)): p.turn([(0, 0), (.2, 0), (.2, .06, 1.4), (.14, .07), (.14, .63), (.2, .64, 1.4), (.2, .7), (0, .7)], RED * .8, 10)
        for x in (-.12, .12): p.pipe([(x, 0, 6.3), (x, 0, 4.95)], .022, STEEL, 4)
        p.box((.42, .2, .4), (0, 0, 4.78), YELLOW);
        with p.wall((0, -.105, 4.78)): hazard(p, -.2, .2, -.12, .12, 0, .14, .8)
        p.pipe(curve([(0, 0, 4.58), (0, 0, 4.42), (.13, 0, 4.32), (.1, 0, 4.15), (-.06, 0, 4.12), (-.14, 0, 4.24)], 2), lambda t: .055 - .03 * t, STEEL, 6)
        # chain of the hand hoist
        for k in range(16): links(p, .34, 0, 6.2 - k * .17, k)
    return p.done(.4)


def links(p, x, y, z, k):
    w, h = .045, .11
    q = [(x - w, y, z - h), (x + w, y, z - h), (x + w, y, z + h), (x - w, y, z + h)] if k % 2 else [(x, y - w, z - h), (x, y + w, z - h), (x, y + w, z + h), (x, y - w, z + h)]
    p.face(q, STEEL, False); p.face(q[::-1], STEEL, False)


def hoist():
    """Chain hoist hanging from the roof: origin at the ceiling, 3 m long."""
    p = Part('hoist')
    p.box((.5, .12, .1), (0, 0, -.05), IRON); p.turn([(0, -.62), (.12, -.6, .8), (.2, -.5), (.2, -.3, 1.3), (.1, -.18), (.04, -.1)], RED, 9)
    with p.wall((0, -.2, -.4)): p.turn([(.15, 0), (.13, .06, 1.4), (0, .08, 1.3)], GOLD * .8, 8)
    for k in range(13): links(p, 0, 0, -.7 - k * .17, k)
    for k in range(9): links(p, .15, 0, -.6 - k * .17, k)
    p.pipe(curve([(0, 0, -2.85), (0, 0, -3.0), (.11, 0, -3.1), (.08, 0, -3.24), (-.05, 0, -3.26), (-.12, 0, -3.15)], 2), lambda t: .045 - .025 * t, STEEL, 5)
    return p.done(.3)


def lamp():
    """Enamel pendant on a rod, 2.7 m below its hook."""
    p = Part('lamp')
    p.pipe([(0, 0, 0), (0, 0, -2.3)], .022, GOLD * .7, 4)
    with p.moved((0, 0, -2.72)):
        p.turn([(.44, 0, 1.4), (.43, .03, .9), (.34, .14, 1.0), (.12, .24, 1.1), (.09, .3, 1.5), (.09, .42), (.02, .46, 1.3)], ENAMEL * 1.4, 16)
        p.turn([(.12, .22, 1), (.33, .12, 1), (.42, .02, 1)], CREAM, 16)
        p.mat = 'glow-lamp'; p.turn([(0, -.08), (.09, -.04), (.11, .05), (.06, .18)], STONE, 8); p.mat = 'iron'
        for k in range(3):
            a = k / 3 * PI; c, s = math.cos(a), math.sin(a); p.pipe([(r * c, r * s, z) for r, z in ((.3, .1), (.2, -.1), (0, -.17), (-.2, -.1), (-.3, .1))], .009, IRON, 3)
    return p.done(.3, .3, [((0, 0, -2.75), WARM, 1.2, .8)])


def swag(p, a, b, sag, r, tone, n=8, sides=4):
    a, b = Vector(a), Vector(b)
    p.pipe([a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (k / n for k in range(n + 1))], r, tone, sides)


def cables():
    """Every hanging cable of the room in one piece, in room coordinates (x, distance from the entrance, height)."""
    p = Part('cables')
    dark = BLACK * 2.2
    for s in (-1, 1):
        swag(p, (s * 4.45, 8.0, 4.12), (s * 3.4, 13.75, 3.42), .75, .05, dark); swag(p, (s * 5.0, 8.0, 4.12), (s * 5.45, 13.75, 3.42), .55, .05, dark)
        swag(p, (s * 3.9, 8.0, 4.12), (s * 10.62, 10.2, 5.34), .9, .045, dark, 10)
        swag(p, (s * 3.4, 15.45, 3.42), (s * 4.15, 20.0, 4.16), .5, .05, RED * .8); swag(p, (s * 5.45, 15.45, 3.42), (s * 4.75, 20.0, 4.16), .75, .05, dark)
        swag(p, (s * 4.35, 20.68, 4.16), (s * 2.78, 27.62, 6.3), .9, .05, dark, 10); swag(p, (s * 4.78, 20.55, 4.16), (s * 10.62, 22.3, 5.34), 1.0, .045, dark, 10)
        swag(p, (s * 10.62, 25.6, 5.34), (s * 2.85, 27.64, 6.9), .8, .04, RED * .8, 9)
        swag(p, (s * 10.62, 3.6, 5.34), (s * 2.9, .22, 6.8), .6, .04, dark, 9)
    swag(p, (-10.72, 16, 5.6), (10.72, 16.4, 5.6), .15, .045, dark, 14); swag(p, (-10.72, 16.3, 5.65), (10.72, 15.8, 5.65), .4, .03, RED * .8, 14)
    swag(p, (-9.2, 11.6, 4.68), (-9.2, 6.2, 4.68), .7, .035, dark); swag(p, (9.2, 13, 4.68), (9.2, 18.6, 4.68), .9, .035, dark); swag(p, (9.2, 14, 4.68), (9.2, 17.2, 4.68), .5, .03, RED * .8)
    return p.done(.3, dirt=0)


def crates():
    """Stores: two crates, an oil drum, a jerrycan, a spare gear and a coil of cable."""
    p = Part('crates'); rng.seed(80)
    for x, y, z, w, turn in ((-.45, -.05, 0, .8, 6), (-.42, -.02, .8, .58, -14)):
        with p.moved((x, y, z), (0, 0, turn)):
            for side in range(4):
                with p.moved(rot=(0, 0, side * 90)), p.wall((0, -w / 2 + .025, 0)):
                    for k in range(3): quad(p, -w / 2 + .03, w / 2 - .03, k * w / 3 + .006, (k + 1) * w / 3 - .006, 0, TIMBER * rng.uniform(.6, 1.0))
                    p.sweep(rect(w, w - .004, 0, w / 2), [(0, .025), (-.08, .025, 1.3), (-.08, 0, .6)], TIMBER * 1.1)
                    with p.moved((0, w / 2, .012), (0, 0, 45 if side % 2 else -45)): p.plate(rect(w * 1.16, .08), .012, TIMBER * 1.1)
            for k in range(4): p.face([(-w / 2, -w / 2 + k * w / 4 + .006, w), (w / 2, -w / 2 + k * w / 4 + .006, w), (w / 2, -w / 2 + (k + 1) * w / 4 - .006, w), (-w / 2, -w / 2 + (k + 1) * w / 4 - .006, w)], TIMBER * rng.uniform(.8, 1.2))
    with p.moved((.42, .08, 0)): p.turn([(.3, 0), (.31, .02), (.3, .3), (.325, .31, 1.4), (.3, .33), (.3, .6), (.325, .61, 1.4), (.3, .63), (.3, .9), (.315, .92, 1.4), (.28, .92), (.27, .89, .7), (0, .89)], RED * .7, 14)
    with p.moved((.35, -.42, 0)):
        for k in range(3): ring = disc(.2 + .02 * (k % 2), 9, z=.045 + k * .08); p.pipe(ring + ring[:2], .045, BLACK * 2.6, 4)
    with p.moved((.62, .0, .92)): p.turn([(.08, 0), (.09, .02), (.08, .12, 1.2), (.02, .2, 1.4), (0, .2)], GOLD * .8, 8)
    return p.done(.35)


# ---------------------------------------------------------------- the lift
def lift():
    """The way out. Everything in wall coordinates: z = 0 is the end wall, z > 0 is in the room (at most 1.0)."""
    p = Part('lift'); rng.seed(100)
    F, top = .30, 3.2
    fan = 3.62  # centre of the sunburst
    with p.wall((0, 0, 0)):
        for s in (-1, 1):
            sheet(p, *sorted((s * 1.1, s * 3)), 0, top, F, 3, 5, lambda x, y: ENAMEL * rng.uniform(.9, 1.1))
            p.face([(s * 1.1, 0, -.02), (s * 1.1, 0, F), (s * 1.1, top, F), (s * 1.1, top, -.02)][::s], GOLD * .5)
            p.face([(s * 1.1, 0, -.02), (s * 3.0, 0, -.02), (s * 3.0, 3.4, -.02), (s * 1.1, 3.4, -.02)][::-s], IRON * .3, False)  # back of the front
            p.face(mir([(1.1, 0, -.30), (3.35, 0, -.30), (3.35, 3.4, -.30), (1.1, 3.4, -.30)], s), IRON * .25, False)  # pocket the gate slides into
        p.face([(-1.1, top, -.02), (-1.1, top, F), (1.1, top, F), (1.1, top, -.02)][::-1], GOLD * .5)
        p.face([(-1.25, top + .02, -.30), (-1.25, top + .02, -.02), (1.25, top + .02, -.02), (1.25, top + .02, -.30)][::-1], IRON * .3, False)
        sheet(p, -3, 3, top, 7.98, F, 10, 8, lambda x, y: ENAMEL * rng.uniform(.9, 1.1))
        p.face([(-3.3, .006, -.02), (3.3, .006, -.02), (3.3, .006, -.32), (-3.3, .006, -.32)], IRON * .3, False)
        p.mat = 'brass'; p.sweep([(2.52, 3.9), (2.52, 7.72), (-2.52, 7.72), (-2.52, 3.9)], [(0, F), (-.01, F + .035, 1.3), (-.06, F + .035, 1.4), (-.07, F, .8)], GOLD * .9, False); p.mat = 'iron'
        # brass frame of the opening with its row of bulbs
        p.mat = 'brass'
        way = [(1.1, 0), (1.1, top), (-1.1, top), (-1.1, 0)]
        p.sweep(way, [(.3, F, .8), (.3, F + .06, 1.2), (.24, F + .1, 1.5), (.17, F + .05, .8), (.09, F + .05, .9), (.05, F + .1, 1.5), (0, F + .07, 1.3), (0, F, .8)], GOLD, False)
        p.mat = 'glow-warm'
        for s in (-1, 1): rivets(p, [(s * 1.23, .25 + k * .295, F + .05) for k in range(11)], .042, STONE)
        rivets(p, [(-1.02 + k * .292, top + .13, F + .05) for k in range(8)], .042, STONE)
        # side lights behind scrolled grilles
        for s in (-1, 1):
            x0 = s * 1.74
            q = arch(.52, 1.95, x0, 1.05, 8)
            p.mat = 'glow-warm'; p.face([(x, y, F + .012) for x, y in q], STONE, False); p.mat = 'brass'
            p.sweep(q, [(.1, F), (.1, F + .06, 1.2), (.04, F + .1, 1.6), (0, F + .06, 1.2), (0, F + .01, .6)], GOLD)
            for x in (-.13, 0, .13): p.box((.028, 1.86 if x == 0 else 1.78, .03), (x0 + x, 1.96, F + .06), GOLD, 'FBD')
            for y in (1.5, 2.1, 2.7):
                ring = disc(.13, 10, x0, y, F + .08); p.pipe(ring + ring[:2], .017, GOLD * 1.2, 4)
                for a in (-1, 1): p.pipe([(x0 + a * .13, y - .12, F + .07), (x0 + a * .23, y - .2, F + .07), (x0 + a * .2, y - .3, F + .07), (x0 + a * .11, y - .3, F + .07)], .015, GOLD * 1.2, 3)
            p.mat = 'iron'
            p.sweep(rect(.62, .62, x0, .56), [(0, F), (0, F + .04, 1.3), (-.04, F + .06, 1.6), (-.07, F + .02, .8)], ENAMEL * 1.3, cap=1.2)
            p.box((1.9, .16, .08), (s * 2.05, .08, F + .04), BLACK * 1.6, 'FD')
        # columns with globes
        for s in (-1, 1):
            with p.moved((s * 2.52, 0, .64), (-90, 0, 0)):
                p.mat = 'iron'
                p.sweep(rect(.62, .62), [(.03, 0), (.03, .1), (0, .14, 1.4), (0, .8), (.04, .86, 1.5), (.04, .92, 1.4)], BLACK * 1.8, cap=1.2)
                p.turn([(.19, 1.02), (.19, 2.9), (.16, 3.02)], ENAMEL * 1.7, 14, flute=.16)
                p.mat = 'brass'
                p.turn([(.27, .92), (.27, .98, 1.4), (.2, 1.02, .9), (.23, 1.06, 1.5), (.18, 1.1)], GOLD, 14)
                p.turn([(.17, 2.98), (.2, 3.02, 1.5), (.16, 3.07, .8), (.2, 3.2), (.3, 3.36, 1.4), (.3, 3.42, 1.5), (.1, 3.44), (.08, 3.52), (.14, 3.58, 1.4), (.0, 3.6)], GOLD, 14)
                p.mat = 'glow-warm'; p.turn([(.1, 3.57), (.2, 3.64), (.255, 3.8), (.2, 3.97), (.08, 4.04)], STONE, 12)
                p.mat = 'brass'; p.turn([(.1, 4.02), (.09, 4.08, 1.4), (.03, 4.12), (.045, 4.18, 1.5), (0, 4.3, 1.5)], GOLD, 10)
                for k in range(4):
                    a = (k + .5) * PI / 2; p.pipe([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.13, 3.56), (.27, 3.7), (.275, 3.9), (.1, 4.05))], .013, GOLD, 3)
        # sunburst: glass sectors, rays, arch and spikes
        with p.moved((0, fan, 0)):
            n = 12
            p.mat = 'glow-warm'
            for k in range(n):
                a, b = k / n * PI, (k + 1) / n * PI; m = (a + b) / 2
                p.face([(r * math.cos(t), r * math.sin(t), F + .03) for r, t in ((.95, a), (2.06, a), (2.06, m), (2.06, b), (.95, b))], STONE, False)
            p.mat = 'brass'
            for k in range(n + 1):
                a = k / n * PI; c, s = math.cos(a), math.sin(a)
                if 0 < k < n:  # tapered, ridged rays; every other one breaks through the arch
                    long = k % 2 == 0
                    for r0, r1, w0, w1, h in ((.9, 2.1, .05, .105, .12),) + (((2.3, 2.95 if k != n // 2 else 3.25, .15, .004, .12),) if long else ((2.3, 2.62, .085, .004, .09),)):
                        u, v = Vector((c, s, 0)), Vector((-s, c, 0))
                        lo, hi = u * r0 + Vector((0, 0, F + h)), u * r1 + Vector((0, 0, F + (h if w1 > .01 else .02)))
                        base = Vector((0, 0, F + .01))
                        p.face([u * r0 - v * w0 + base, u * r1 - v * w1 + base, hi, lo], GOLD * 1.35); p.face([lo, hi, u * r1 + v * w1 + base, u * r0 + v * w0 + base], GOLD * .8)
            p.turn([(2.36, F), (2.36, F + .1, 1.2), (2.29, F + .17, 1.6), (2.2, F + .1, .9), (2.12, F + .14, 1.5), (2.05, F + .02, .8)], GOLD, 24, .5)
            # floor dial
            p.turn([(1.0, F), (1.0, F + .16, 1.2), (.93, F + .22, 1.6), (.86, F + .12, .8)], GOLD, 18, .5)
            p.mat = 'glow-dial'; p.face([(.88 * math.cos(a), .88 * math.sin(a), F + .11) for a in (k / 18 * PI for k in range(19))], STONE, False)
            p.mat = 'iron'
            for k in range(21):
                a = PI - (k + .5) / 21 * PI; c, s = math.cos(a), math.sin(a); r0, w = (.6, .018) if k % 5 == 0 else (.7, .009)
                p.face([(c * r0 + s * w, s * r0 - c * w, F + .118), (c * .8 + s * w, s * .8 - c * w, F + .118), (c * .8 - s * w, s * .8 + c * w, F + .118), (c * r0 - s * w, s * r0 + c * w, F + .118)], RED if k > 18 else BLACK, False)
            a = math.radians(17); c, s, w = math.cos(a), math.sin(a), .055
            p.face([(s * w - c * .2, -c * w - s * .2, F + .26), (c * .84, s * .84, F + .15), (-s * w - c * .2, c * w - s * .2, F + .26)], RED * 1.1, False)
            p.mat = 'brass'; p.turn([(.13, F + .11), (.12, F + .28, 1.5), (0, F + .31, 1.4)], GOLD, 10)
        p.box((5.1, .16, .2), (0, fan - .09, F + .1), GOLD, 'D'); p.box((4.9, .05, .24), (0, fan + .0, F + .11), GOLD * 1.3, 'D')
        # crest and cornice
        keyhole_plate(p, 0, 7.1 - .02, F + .02)
        p.mat = 'iron'
        for s in (-1, 1):
            p.box((.34, 2.0, .1), (s * 2.78, 6.3, F + .05), ENAMEL * 1.5, 'D')
            p.mat = 'brass'
            for k in (-1, 0, 1): p.box((.035, 1.8, .03), (s * 2.78 + k * .085, 6.3, F + .11), GOLD, 'FBD')
            p.mat = 'iron'
        # ---- the car, seen through the gate
        z0, z1, cw, ch = -.32, -2.55, 1.28, 3.3
        for i in range(6):
            for j in range(5):
                a, b = -cw + i * 2 * cw / 6, z1 + j * (z0 - z1) / 5
                p.face([(a, .012, b + (z0 - z1) / 5), (a + 2 * cw / 6, .012, b + (z0 - z1) / 5), (a + 2 * cw / 6, .012, b), (a, .012, b)], (CREAM if (i + j) % 2 else WINE * .8) * .9)
        p.mat = 'brass'; p.face([(-1.1, .014, F), (1.1, .014, F), (1.1, .014, z0), (-1.1, .014, z0)], GOLD * .7); p.mat = 'iron'
        for turn, at, w in ((0, (0, 0, z1), 2 * cw), (90, (-cw, 0, (z0 + z1) / 2), z0 - z1), (-90, (cw, 0, (z0 + z1) / 2), z0 - z1)):
            with p.moved(at, (0, turn, 0)):
                sheet(p, -w / 2, w / 2, 0, ch, 0, 2, 3, lambda x, y: MAHOGANY)
                m = 3 if turn == 0 else 2
                for k in range(m):
                    x, pw = (k - (m - 1) / 2) * (w - .1) / m, (w - .1) / m - .1
                    p.sweep(rect(pw, .75, x, .52), [(0, 0), (-.03, .03, 1.5), (-.08, .004, .7)], MAHOGANY * 1.1, cap=1.3)
                    q = arch(pw, 1.75, x, 1.12, 6)
                    p.mat = 'brass'; p.sweep(q, [(.02, .0), (.0, .04, 1.5), (-.03, .01, .9)], GOLD); p.mat = 'iron'
                    p.face([(a, b, .012) for a, b in arch(pw - .06, 1.69, x, 1.15, 6)], WINE * 1.2)
                    for a, b in ((-.18, 1.5), (.18, 1.5), (0, 1.8), (-.18, 2.1), (.18, 2.1)): rivets(p, [(x + a * pw / .75, b, .013)], .03, GOLD)
                p.mat = 'brass'; p.pipe([(-w / 2 + .08, 1.0, .1), (w / 2 - .08, 1.0, .1)], .028, GOLD, 6)
                for x in (-w / 2 + .2, w / 2 - .2): p.box((.04, .04, .1), (x, 1.0, .05), GOLD, 'D')
                p.sweep([(-w / 2, 0), (w / 2, 0)], [(0, 0)], GOLD, False)
                p.box((w, .1, .05), (0, 3.02, .025), GOLD, 'LRD'); p.mat = 'iron'; p.box((w, .16, .035), (0, .08, .018), BLACK * 1.5, 'LRFD')
        p.face([(-cw, ch, z1), (cw, ch, z1), (cw, ch, z0), (-cw, ch, z0)], CREAM * .8)
        with p.moved((0, ch, (z0 + z1) / 2), (90, 0, 0)):
            p.mat = 'brass'; p.turn([(.85, 0), (.85, .06, 1.2), (.75, .1, 1.5), (.66, .03, .8)], GOLD, 18); p.mat = 'glow-warm'; p.turn([(.68, .03), (.4, .16), (0, .22)], STONE, 14)
            p.mat = 'brass'; p.turn([(.1, .2), (.08, .26, 1.4), (0, .32, 1.5)], GOLD, 8)
        for s in (-1, 1): p.box((.18, ch, .06), (s * 1.19, ch / 2, z0 - .02), GOLD * .8, 'FBD')  # car front frame
        p.box((2.56, .14, .06), (0, ch - .03, z0 - .02), GOLD * .8, 'LRD')
        with p.moved((cw, 1.45, -.72), (0, -90, 0)):  # controls: lever quadrant and buttons
            p.mat = 'brass'; p.box((.36, .62, .05), (0, 0, .03), GOLD, 'D'); p.mat = 'glow-dial'
            for k in range(6): p.face(disc(.034, 8, -.07 + .14 * (k % 2), .2 - .13 * (k // 2), .058), STONE, False)
            p.mat = 'iron'; p.pipe([(0, -.2, .05), (.02, -.1, .2)], .02, STEEL, 5)
            with p.moved((.02, -.1, .2)): p.turn([(0, -.04), (.045, 0, 1.3), (0, .05, 1.4)], RED, 7)
    car = [((0, 1.5, 2.6), WARM, 2.6, 3.4), ((0, .6, 1.4), WARM, 1.2, 2.4)]
    front = [((s * 2.52, -1.15, 3.8), WARM, .8, 2.2) for s in (-1, 1)] + [((0, -1.2, 4.6), WARM, .75, 3.6), ((0, -.9, 1.6), WARM, .45, 2.4)]
    body = p.done(.4, .28, car + front, .4)

    g = Part('gate_mesh'); g.mat = 'brass'
    x0, x1, z = -1.08, 1.12, -.12
    with g.wall((0, 0, 0)):
        for x, w in ((x0 + .035, .07), (x1 - .035, .07)): g.box((w, 3.13, .09), (x, 1.605, z), GOLD, 'F')
        n = 10; step = (x1 - x0 - .14) / n
        for k in range(1, n): g.box((.026, 3.04, .03), (x0 + .07 + k * step, 1.61, z - .02), GOLD * .9, 'FB')
        for y, h in ((.07, .08), (3.13, .1), (1.6, .07)): g.box((x1 - x0 - .14, h, .06), ((x0 + x1) / 2, y, z), GOLD, 'LR')
        for y0, y1 in ((.12, .84), (.84, 1.56), (1.64, 2.36), (2.36, 3.08)):  # scissor lattice
            for k in range(0, n, 2):
                a, b = x0 + .07 + k * step, x0 + .07 + (k + 2) * step
                for u, v, q in (((a, y0), (b, y1), .022), ((a, y1), (b, y0), .034)):
                    t = (Vector(v) - Vector(u)).normalized(); o = Vector((-t.y, t.x)) * .016
                    f = [(u[0] - o.x, u[1] - o.y, z + q), (v[0] - o.x, v[1] - o.y, z + q), (v[0] + o.x, v[1] + o.y, z + q), (u[0] + o.x, u[1] + o.y, z + q)]
                    g.face(f, GOLD * (1.25 if q > .03 else 1.0), False); g.face([(i, j, z - q - .02) for i, j, _ in reversed(f)], GOLD * .8, False)
                rivets(g, [((a + b) / 2, (y0 + y1) / 2, z + .034)], .028, GOLD * 1.3)
        for y in (.84, 1.6, 2.36): rivets(g, [(x0 + .07 + k * step, y, z + .035) for k in range(0, n + 1, 2)], .026, GOLD * 1.3)
        with g.moved(((x0 + x1) / 2, 1.6, z + .03)):
            shield = [(a * 1.35, b * 1.35) for a, b in ((0, -.19), (.1, -.11), (.14, .04), (.09, .15), (0, .18), (-.09, .15), (-.14, .04), (-.1, -.11))]
            g.sweep(shield, [(0, 0), (0, .03, 1.2), (-.03, .045, 1.5), (-.045, .03, .8)], GOLD, cap=.9)
            hole = [(.045 * math.cos(a), .04 + .045 * math.sin(a)) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.045, -.12), (.045, -.12)]
            g.face([(a, b, .034) for a, b in hole], BLACK * .4, False)
    gate = g.done(.25, .45, [((0, 1.4, 2.4), WARM, .4, 2.6)], .4)
    return body, gate


def keyhole_plate(p, x, y, z):
    """The hotel's crest in brass, between scrolls."""
    p.mat = 'brass'
    with p.moved((x, y, z)):
        s = 2.0
        shield = [(a * s, b * s) for a, b in ((0, -.17), (.09, -.10), (.12, .04), (.08, .14), (0, .17), (-.08, .14), (-.12, .04), (-.09, -.10))]
        p.sweep(shield, [(0, 0), (0, .06, 1.2), (-.05, .09, 1.5), (-.07, .06, .8)], GOLD, cap=.8)
        hole = [(.07 * math.cos(a), .06 + .07 * math.sin(a)) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.07, -.18), (.07, -.18)]
        p.face([(a, b, .068) for a, b in hole], BLACK * .3, False)
        for way in (-1, 1):
            p.pipe([(way * a * s, b * s, .04) for a, b in ((.12, -.06), (.24, -.11), (.38, -.05), (.46, .05), (.41, .12), (.33, .09), (.35, .02))], lambda t: .055 * (1 - .6 * t), GOLD * 1.2, 5)
            p.pipe([(way * a * s, b * s, .03) for a, b in ((.36, -.06), (.55, -.10), (.78, -.04), (1.0, -.07))], lambda t: .04 * (1 - .8 * t), GOLD * 1.1, 4)


# ---------------------------------------------------------------- the plan
FOOT = {'dynamo': [(-1.95, 1.95, -2.5, 2.5)], 'transformer': [(-1.35, 1.35, -.85, .85)], 'spark_column': [(-1.85, 1.85, -1.85, 1.85)], 'boiler': [(-1.35, 1.35, 0, 1.6)], 'battery': [(-1.2, 1.2, 0, .72)],
        'switchboard': [(-3.55, 3.55, 0, .95)], 'workbench': [(-1.5, 1.5, 0, 1.0)], 'drum': [(-.6, .45, -.75, .8)], 'manifold': [(-1.85, 1.85, 0, .9)], 'crates': [(-.9, .75, -.45, .66)]}


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn)
        spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)}
        (moving if extra else placed).append({**spot, **(extra or {})})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            spots = [(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]
            xs, zs = zip(*spots)
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def block(x0, x1, d0, d1): solid.append({'minX': x0, 'maxX': x1, 'minZ': -d1, 'maxZ': -d0})

    # Shell.
    for k in range(7):
        d = 2 + 4 * k
        put('wall_a' if k % 2 else 'wall_b', 11, d, -90); put('wall_b' if k % 2 else 'wall_a', -11, d, 90)
        put('walkway', 0, d); put('flags', 6.65, d, 180 * (k % 2)); put('flags', -6.65, d, 180 * ((k + 1) % 2)); put('vault', 0, d, 180 * (k % 2))
        if k: put('rib', 0, 4 * k)
    for x in (-9, -5, 5, 9): put('wall_a' if abs(x) == 5 else 'wall_b', x, 0, 180); put('wall_a' if abs(x) == 5 else 'wall_b', x, 28, 0)
    put('gatewall', 0, 0, 180); put('gable', 0, 0, 180); put('gable', 0, 28, 0)
    block(-11, -10.5, 0, 28); block(10.5, 11, 0, 28)
    for s in (-1, 1): block(*sorted((s * 1.62, s * 10.5)), 0, .5); block(*sorted((s * 3.0, s * 10.5)), 27.5, 28); block(*sorted((s * 1.1, s * 3.0)), 27.0, 28)
    # Centre: dynamos, transformers and spark columns on both sides of the aisle.
    for s in (-1, 1):
        put('dynamo', s * 4.45, 7.9); put('flywheel', s * 4.45, 5.95, 0, 0, {'node': 'wheel', 'axis': 'z', 'speed': 1.7 * s})
        put('transformer', s * 3.4, 14.6, -90 * s); put('transformer', s * 5.45, 14.6, 90 * s)
        put('spark_column', s * 4.45, 20.3)
    # Left wall: fitter's corner, boilers, hiding place, accumulators.
    put('workbench', -10.48, 3.5, 90)
    for d in (7.1, 9.95, 12.8): put('boiler', -10.75, d, 90)
    for d in (18.7, 21.2): put('battery', -10.45, d, 90)
    # Right wall: the switchboard and more accumulators.
    put('switchboard', 10.5, 11.2, -90)
    for d in (16.3, 21.5): put('battery', 10.45, d, -90)
    # Ends.
    put('manifold', -5.6, .5, 180); put('manifold', 6.6, 27.5, 0); put('manifold', -6.6, 27.5, 0); put('battery', 4.2, .5, 180); put('battery', 6.8, .5, 180)
    put('drum', 9.55, 1.5, 90); put('drum', 9.6, 26.2, 0); put('drum', -9.6, 26.3, 180);
    put('crates', -8.6, 1.25, 180); put('crates', 9.7, 23.9, -90)
    # Overhead.
    for d in (6, 10, 14, 18, 22): put('catwalk', 11, d, -90, 4.6); put('catwalk', -11, d, 90, 4.6)
    put('bridge', 0, 12.0, 0, 4.62); put('crane', 0, 7.0); put('cables', 0, 0)
    for x, d in ((-6.9, 12), (6.9, 20), (-6.2, 24), (3.2, 24)): put('hoist', x, d, 25, roof(x) - .46)
    for x, d in ((-2.6, 4), (2.6, 4), (-2.6, 16), (2.6, 16), (-7.6, 16), (7.6, 24), (-7.6, 4), (7.6, 8)): put('lamp', x, d, 0, roof(x) - .42)
    for x, d, turn in ((-1.2, 5.2, 40), (5.9, 11.7, 200), (-6.9, 16.9, 90), (3.6, 17.2, 300), (-3.4, 11.6, 10), (7.6, 3.2, 130), (-7.6, 23.6, 220), (6.2, 24.4, 60), (.9, 18.4, 150)): put('oil', x, d, turn)

    wardrobes = [{'x': -9.82, 'z': -16.05, 'rotY': 1.5708}, {'x': 9.82, 'z': -18.95, 'rotY': -1.5708}]
    dressers = [{'x': 9.94, 'z': -5.0, 'rotY': -1.5708}, {'x': -9.94, 'z': -23.8, 'rotY': 1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r, **({'spark': True} if sp else {})} for x, d, y, c, i, r, sp in (
        (0, 26.0, 3.1, '#ffb45e', 2.2, 17, 0), (0, 4.2, 5.2, '#ffb466', 1.35, 15, 0), (0, 14.5, 5.6, '#ffb466', 1.15, 16, 0), (-7.7, 10, 1.7, '#ff7a30', 1.3, 12, 0),
        (-4.45, 20.3, 5.3, '#a8ccff', 1.7, 14, 1), (4.45, 20.3, 5.3, '#a8ccff', 1.7, 14, 1), (8.3, 11.2, 3.6, '#ffc070', 1.35, 12, 0), (8.0, 23.6, 4.4, '#ffb466', .9, 11, 0))]
    everything = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'lift': {'x': 0, 'y': 0, 'z': -L, 'rotY': 0}, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'lights': lights}, everything


def check_plan(layout, boxes):
    room = lib.grid(boxes)
    seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z):
        i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.2, s['z'] + math.cos(s['rotY']) * 1.2) for s in layout['wardrobes'] + layout['dressers']]
    report = {'lift reached': reached(0, -26.5), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int(((room >= .4) & ~seen).sum())}
    # 2.2 m wide network, and how far any open spot is from it.
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide)
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2)
    # A dead end is a place that one blocked cell column can cut off: remove each spot of the wide network with a 2.2 m disc and see what is lost.
    lost = 0
    ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::7]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape)
        open_ = (room >= .4) & seen & ~near
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12))
        cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    report['deepest dead end (m)'] = round(lost, 2)
    must(report['lift reached'] and all(report['wardrobe and dresser fronts reached']), 'something cannot be reached')
    must(report['deepest dead end (m)'] <= 5, 'a dead end is too deep')
    zones = {'entrance': (-1.8, 1.8, -4, 0), 'lift': (-1.8, 1.8, -27, -23)}
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    report['colliders in the lift zone'] = sum(over(b, zones['lift']) for b in boxes)
    report['colliders in the entrance zone (its own wall apart)'] = sum(over(b, zones['entrance']) for b in boxes if b['minZ'] < -.51)
    aisle = [b for b in boxes if -26.9 < b['maxZ'] < -.6 or b['minZ'] > -26.9 and b['maxZ'] < -.6]
    report['central aisle width'] = round(2 * min(min(abs(b['minX']), abs(b['maxX'])) for b in aisle), 2)
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .26 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .26]
    report['footprints overlapping'] = len(clash)
    must(not report['colliders in the lift zone'] and not report['colliders in the entrance zone (its own wall apart)'] and not clash and report['central aisle width'] >= 3.2, 'colliders')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:6]: print('CLASH', c)
    return zones


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def check_world(layout, by_name, gate, wheel, zones):
    """Everything placed as the game does it: bounds, door zones, holes, wrong-way faces, moving parts."""
    names, pts, tris, owner = [], [], [], []
    spots = layout['placements'] + layout['moving'] + [{'piece': 'lift', **layout['lift']}]
    count = 0
    outside = []
    for s in spots:
        mesh = by_name[s['piece']].data
        m = np.array(spin(s))
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)
        low, high = g.min(0), g.max(0)
        far = (-3.36, 3.36, -30.61) if s['piece'] == 'lift' else (-11.001, 11.001, -28.001)
        if low[0] < min(far[0], -11.004) or high[0] > 11.004 or low[2] < far[2] - .003 or high[2] > .006 or low[1] < -.002 or high[1] > 8.001: outside.append((s['piece'], low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles()
        t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [s['piece']] * (len(t) // 3); count += len(q)
    pts, tris = np.concatenate(pts), np.concatenate(tris)
    must(not outside, 'out of bounds')
    print('CHECK outside the room:', outside or 'none')
    corner = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]
    lo, hi = corner.min(1), corner.max(1)
    owner = np.array(owner)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    must(not within(-1.8, 1.8, .035, 4.1, -4, -.36) and not within(-1.8, 1.8, .035, 4.1, -26.99, -23) and not within(-1.6, 1.6, .035, 4.1, -3, -.26) and not within(-1.19, 1.19, .035, 3.49, -.24, 1), 'door zones')
    print('CHECK in the entrance zone, 3.6 x 4 m, above 0.035:', within(-1.8, 1.8, .035, 4.1, -4, -.36) or 'nothing', '| in the lift zone:', within(-1.8, 1.8, .035, 4.1, -26.99, -23) or 'nothing',
          '| on the door wall |x| < 1.6 below 4.1, more than 0.26 deep:', within(-1.6, 1.6, .035, 4.1, -3, -.26) or 'nothing', '| in the 2.4 x 3.5 opening:', within(-1.19, 1.19, .035, 3.49, -.24, 1) or 'nothing')
    print('CHECK floor: highest point of the floor pieces', round(float(max(by_name[n].data.vertices[i].co.z for n in ('walkway', 'flags', 'oil') for i in range(len(by_name[n].data.vertices)))), 3))
    # Rays from places a player can stand: none may leave the room except through the entrance opening.
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist())
    k = 4000; golden = PI * (3 - math.sqrt(5)); leaks, wrong = [], {}
    for at in ((0, 2, 1.7), (0, 14, 1.7), (0, 26, 1.7), (7.6, 4, 1.7), (-7.6, 11, 1.7), (7.6, 20, 1.7), (-8, 25.5, 1.7), (4.5, 12, 1.7)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z))
            hit, normal, index, dist = tree.ray_cast(Vector(at), d)
            if hit is None:
                back = -at[1] / d.y if d.y < 0 else 0
                x, h = at[0] + d.x * back, at[2] + d.z * back
                if not (d.y < 0 and abs(x) < 1.3 and h < 3.6): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    must(len(leaks) < 4, 'holes in the shell')
    print('CHECK holes in the shell:', len(leaks), 'of', k * 8, 'rays', leaks[:4], '| rays that met the back of a face:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none')
    # Gate.
    g = np.array([v.co for v in gate.data.vertices]); x0, x1, y0, y1 = g[:, 0].min(), g[:, 0].max(), g[:, 2].min(), g[:, 2].max()
    print(f'CHECK gate: closed x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f} over an opening -1.1..1.1 x 0..3.2; open (+2.1) it starts at x {x0 + 2.1:.2f}, leaving {x0 + 2.1 + 1.1:.2f} m of the 2.2 m free')
    shape = lambda mesh, m: BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons])
    still = BVHTree.FromPolygons([v.co for v in by_name['lift'].data.vertices], [tuple(f.vertices) for f in by_name['lift'].data.polygons])
    bumps = [round(k * .1, 1) for k in range(22) if shape(gate.data, Matrix.Translation((k * .1, 0, 0))).overlap(still)]
    end = Matrix.Translation((0, L, 0)); bumps_wall = sum(bool(shape(gate.data, end @ Matrix.Translation((k * .1, 0, 0))).overlap(shape(by_name[s['piece']].data, spin(s)))) for k in range(22) for s in layout['placements'] if s['piece'].startswith('wall') and s['z'] == -L)
    must(not bumps and not bumps_wall and x0 + 2.1 > 1.0, 'gate')
    print('CHECK gate touches the lift at slides:', bumps or 'none', '| touches the end wall:', bumps_wall)
    for s in layout['moving']:
        body = spin(s) @ Matrix.Translation((0, 0, AXLE)); hits = set()
        around = [(o['piece'], shape(by_name[o['piece']].data, spin(o))) for o in layout['placements'] + layout['moving'] if abs(o['x'] - s['x']) < 2.5 and abs(o['z'] - s['z']) < 2.6 or o['piece'] in ('cables', 'crane', 'rib', 'walkway')]
        for k in range(24):
            turned = shape(wheel.data, body @ Matrix.Rotation(-k / 24 * math.tau, 4, 'Y'))
            hits |= {n for n, t in around if turned.overlap(t)}
        must(not hits, 'a wheel hits something')
        print(f"CHECK {s['piece']} at x {s['x']}: over a full turn its {s['node']} meets", hits or 'nothing')


def check_file(path_, layout, by_name):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = [nodes[i]['name'] for i in head['scenes'][0]['nodes']]
    need = {s['piece'] for s in layout['placements'] + layout['moving']} | {'lift'}
    kids = {n['name']: [(nodes[c]['name'], nodes[c].get('translation'), 'mesh' in nodes[c]) for c in n.get('children', [])] for n in nodes if n.get('children')}
    must(not need - set(top) and not any(k in n for n in nodes for k in ('rotation', 'scale', 'matrix')), 'file nodes')
    print('CHECK file: pieces missing', need - set(top) or 'none', '| pieces not used', set(top) - need or 'none', '| turned or scaled nodes', [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix'))] or 'none', '| moved top nodes', [nodes[i]['name'] for i in head['scenes'][0]['nodes'] if 'translation' in nodes[i]] or 'none')
    print('CHECK children', kids, '| images, animations, lights:', len(head.get('images', [])), len(head.get('animations', [])), 'extensions', head.get('extensionsUsed', []))
    print('CHECK vertices', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))


def main():
    start(100)
    layout, boxes = plan()
    zones = check_plan(layout, boxes)
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True)
    white = '#ffffff'
    lib.MATS = {'iron': material('iron', white, .52, .12), 'brass': material('brass', white, .36, .45), 'oil': material('oil', white, .1, .2),
                'glow-lamp': material('glow-lamp', '#ffd08a', .5, emit='#ffca7c'), 'glow-warm': material('glow-warm', '#4a280c', .5, emit='#f08a24'), 'glow-dial': material('glow-dial', '#a08a5e', .5, emit='#c99c5a'),
                'glow-spark': material('glow-spark', '#cfe4ff', .3, emit='#bcd8ff'), 'glow-coil': material('glow-coil', '#7a2a08', .5, emit='#e84e0e'), 'glow-fire': material('glow-fire', '#7a340c', .5, emit='#f56514'),
                'glow-cell': material('glow-cell', '#1d5653', .25, emit='#145a5c'), 'glow-red': material('glow-red', '#ff4a30', .4, emit='#ff3018'), 'glow-night': material('glow-night', '#3a5a8c', .3, emit='#2c4a7c')}
    make = [lambda: wall('wall_a', 'pipes', 1), lambda: wall('wall_b', 'vent', 2), gable, gatewall, vault, rib, walkway, flags, oil, dynamo, transformer, spark_column, boiler, battery, switchboard, workbench, drum, manifold,
            catwalk, bridge, crane, hoist, lamp, cables, crates]
    pieces = [f() for f in make]
    body, gate = lift(); wheel_body, wheel = flywheel()
    pieces += [body, wheel_body]
    for name, parent, mesh, at in (('gate', body, gate, (0, 0, 0)), ('wheel', wheel_body, wheel, (0, 0, AXLE))):
        node = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(node)
        node.parent, node.location, mesh.parent = parent, at, node
    bpy.context.view_layer.update()
    out = os.path.join(DRAFT, 'exit.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    by_name = {o.name: o for o in pieces}
    used = [s['piece'] for s in layout['placements']] + [s['piece'] for s in layout['moving']] + ['lift']
    total = calls = 0
    child = {'lift': gate, 'flywheel': wheel}
    for obj in pieces:
        tris = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
        t, mats, n = tris(obj), [m.name for m in obj.data.materials], used.count(obj.name)
        extra = child.get(obj.name)
        note = ''
        c = len(mats) * (n if obj.name == 'flywheel' else 1)
        if extra: note = f' + {tris(extra)} in {extra.name} ({"+".join(m.name for m in extra.data.materials)})'; t += tris(extra); c += len(extra.data.materials) * n
        total += n * t; calls += c
        print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(obj.data.vertices)} corners, {"+".join(mats)}{note}')
    print(f'TOTAL {total} triangles, {calls} draw calls, {os.path.getsize(out) / 1e6:.3f} MB, {len(pieces)} pieces')
    check_file(out, layout, by_name)
    check_world(layout, by_name, gate, wheel, zones)
    must(total <= 130000 and os.path.getsize(out) < 1.4e6, 'budget')
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'exit-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('exit.glb', 'exit-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    # The whole room, placed, to open in Blender.
    for i, s in enumerate(layout['placements'] + layout['moving'] + [{'piece': 'lift', **layout['lift']}]):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
        if s['piece'] in child:
            part = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", child[s['piece']].data); part.matrix_world = spin(s) @ Matrix.Translation((0, 0, AXLE if s['piece'] == 'flywheel' else 0)); bpy.context.scene.collection.objects.link(part)
    for obj in list(bpy.data.objects):
        if '.' not in obj.name: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'exit.blend'), compress=True)


if __name__ == '__main__':
    main()
