"""Door 200, the last room of the Cellars: the winding house that hauls the cage up through the hotel. Run with

    blender --background --factory-startup --threads 4 --python blender/winder_room.py

It plays the part of the power house (exit_room.py), whose piece builder and helpers are used: pieces are modelled at the origin
(metres, Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = distance from the entrance. Inside
`p.wall()` coordinates are (x right, y up, z toward the viewer). Rock and lamps come from mine_kit.py.
The cage (`lift`) rises alone past the standing `headframe` and through the `shaft` behind the end wall.
"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exit_room as ex
from exit_room import *
import mine_kit as mine
from mine_kit import along

W, L, H = lib.W, lib.L, lib.H = 22.0, 28.0, 8.0
DRAFT = os.path.join(tempfile.gettempdir(), 'winder-room-draft')
BAD = ex.BAD
IRON, STEEL, BLACK = rgb('#33363a'), rgb('#767a7c'), rgb('#141516')
RUSTY, OXIDE, BRICK, MORTAR = rgb('#7c3019'), rgb('#96432a'), rgb('#5f2f22'), rgb('#1d1411')
TIMBER, OLD, STONE, SLAB = rgb('#7a5636'), rgb('#553a26'), rgb('#4d4640'), rgb('#4a3d35')
GOLD, COPPER, ROPE, LEATHER = rgb('#b88a3e'), rgb('#8a4c2e'), rgb('#6e5c46'), rgb('#7a5130')
VELVET, WALNUT, COAL, CREAM = rgb('#8c1a24'), rgb('#6e3b22'), rgb('#17171a'), rgb('#b5a27a')
COLD, WARM, FIRE = np.array([.75, 1.15, 1.75]), np.array([1.6, .9, .4]), np.array([1.8, .62, .18])
DRUM_Y, DRUM_X, DRUM_D = 3.35, -4.65, 9.2
WHEEL = (-.75, 5.85, 26.1)  # x, y, d of the wheel above the shaft
AIM = math.radians(-42.5)    # its turn, so that the cable runs into it


class Part(ex.Part):
    """A Part that remembers which corners belong to hewn facets: those stay sharp."""
    def __init__(self, name): super().__init__(name); self.keen, self.crisp = [], 0
    def add(self, points, tones, ao=True): points = list(points); self.keen += [self.crisp] * len(points); return super().add(points, tones, ao)
    def done(self, reach=.45, floor=.25, lamps=(), dirt=.9): self.mats = ['iron' if m == 'brass' else m for m in self.mats]; return weld(self.build(reach, floor, lamps), dirt, self.keen)


def weld(obj, dirt, keen):
    """exit_room.weld with soot, oil and rust, but hewn facets only share corners inside one plane."""
    old, n = obj.data, len(obj.data.vertices)
    co, no, col = np.empty(n * 3), np.empty(n * 3), np.empty(n * 4)
    old.vertices.foreach_get('co', co); old.vertices.foreach_get('normal', no); old.color_attributes['Col'].data.foreach_get('color', col)
    co, no, col = co.reshape(-1, 3), no.reshape(-1, 3), col.reshape(-1, 4); mat = np.zeros(n, int)
    for f in old.polygons:
        for v in f.vertices: mat[v] = f.material_index
    shiny = [m.name.startswith('glow') for m in old.materials]; spots, back, keep = {}, np.zeros(n, int), []
    for v in range(n):
        if dirt and not shiny[mat[v]]:
            k = min(1, max(0, .5 + .9 * noise.fractal(Vector(co[v]) * 1.6 + Vector((7.3, 1.1, 3.7)), 1.0, 2.0, 4))) * dirt
            c = col[v, :3] * (1.1 - .5 * k) * (1 - .3 * dirt * max(0, 1 - co[v, 2] / .5)); col[v, :3] = c * (1 - .35 * k) + c.mean() * RUST * .35 * k
        near = spots.setdefault((*np.round(co[v] * 2000).astype(int).tolist(), int(mat[v])), [])
        for w in near:
            if no[v] @ no[w] > (.85, .985, .88)[keen[v]] and np.abs(col[v, :3] - col[w, :3]).max() < .016 + .3 * col[w, :3].max(): back[v] = back[w]; break
        else: near.append(v); back[v] = len(keep); keep.append(v)
    faces, mats = [], []
    for f in old.polygons:
        loop = [int(back[i]) for i in f.vertices]; loop = [v for i, v in enumerate(loop) if v != loop[i - 1]]
        if len(loop) > 2 and len(set(loop)) == len(loop): faces.append(loop); mats.append(f.material_index)
    mesh = bpy.data.meshes.new(old.name + '_w'); mesh.from_pydata(co[keep].tolist(), [], faces)
    for m in old.materials: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index', mats); mesh.polygons.foreach_set('use_smooth', [True] * len(faces)); mesh.update()
    layer = mesh.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); layer.data.foreach_set('color', col[keep].ravel()); mesh.color_attributes.active_color = layer
    obj.data = mesh; bpy.data.meshes.remove(old); return obj


# ---------------------------------------------------------------- small helpers
def timber(p, a, b, w, h=None, tone=TIMBER, segs=3, caps=True):
    """A hewn beam from a to b with worn edges."""
    h = h or w; a, b = Vector(a), Vector(b); long = (b - a).length; c = .14 * min(w, h)
    x, y = w / 2, h / 2; ring = [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]
    with along(p, a, b):
        for k in range(8):
            q, r = ring[k], ring[(k + 1) % 8]; side = rng.uniform(.75, 1.12) * (1.4 if k % 2 == 0 else 1)
            first = p.add([(*e, long * i / segs) for i in range(segs + 1) for e in (q, r)], [tone * side * rng.uniform(.82, 1.15) for _ in range(segs + 1) for _ in (0, 1)])
            for i in range(segs): f = first + 2 * i; p.tie((f, f + 1, f + 3, f + 2))
        if caps: p.face([(*q, long) for q in ring], tone * .8); p.face([(*q, 0) for q in ring[::-1]], tone * .8)


def strap(p, a, b, at, w, h, tone=IRON):
    """An iron band round a beam, at the share `at` of its length, with bolts."""
    a, b = Vector(a), Vector(b)
    with along(p, a.lerp(b, at), b): p.sweep(rect(w + .02, h + .02), [(-.03, -.07, .7), (.012, -.07, .8), (.012, .07), (-.03, .07, 1.4)], tone)


def spoked(p, R, r0, w, n, tone, sides=30, hub=.42, lean=0, rib=True):
    """A cast wheel round the local z axis."""
    p.turn([(r0, -w / 2, .6), (R - .03, -w / 2, .9), (R, -w / 2 + .03, 1.4), (R, w / 2 - .03, 1.1), (R - .03, w / 2, 1.5), (r0, w / 2, 1.1), (r0 - .04, w / 2 - .05, .7), (r0 - .04, -w / 2 + .05, .6), (r0, -w / 2, .6)], tone, sides)
    for k in range(n):
        with p.moved(rot=(0, 0, k * 360 / n)):
            u, v = hub * .33, hub * .22
            p.plate([(-u, hub * .6), (u, hub * .6), (v * .8 + lean, (r0 + hub) * .5), (v * 1.1, r0 + .02), (-v * 1.1, r0 + .02), (-v * .8 + lean, (r0 + hub) * .5)], w * .22, tone * rng.uniform(.8, 1.1), True)
            if rib: p.box((v * .55, r0 - hub * .9, w * .55), (lean * .5, (r0 + hub) * .5, w * .11), tone * 1.1, 'FB')
    p.turn([(hub * .55, -w * .75, .6), (hub, -w * .7), (hub * 1.06, -w * .5, 1.3), (hub * 1.06, w * .5), (hub, w * .7, 1.5), (hub * .5, w * .78, 1.1)], IRON * 1.2, 14)


def ring_rivets(p, r, n, z, size=.04, tone=None, off=0): rivets(p, [(r * math.cos(a), r * math.sin(a), z) for a in ((k + off) / n * math.tau for k in range(n))], size, tone)


def oilcan(p, x, y, z, s=1.0, tone=COPPER, turn=0):
    with p.moved((x, y, z), (0, 0, turn)):
        p.turn([(.11 * s, 0), (.12 * s, .02 * s, 1.3), (.11 * s, .13 * s, 1.1), (.035 * s, .22 * s, 1.4), (0, .23 * s)], tone, 9)
        p.pipe([(0, 0, .2 * s), (.08 * s, 0, .33 * s), (.24 * s, 0, .42 * s)], lambda t: .015 * s * (1 - .5 * t), tone * 1.2, 4)
        p.pipe([(-.1 * s, 0, .04 * s), (-.19 * s, 0, .1 * s), (-.15 * s, 0, .2 * s), (-.03 * s, 0, .2 * s)], .01 * s, tone, 3)


def lantern(p, x, y, z, s=1.0):
    """A pit lamp that hangs from the point given, in floor coordinates."""
    with p.moved((x, y, z - .46 * s)):
        p.turn([(.0, 0, .5), (.085 * s, 0, .7), (.09 * s, .03 * s, 1.4), (.075 * s, .09 * s), (.055 * s, .11 * s, 1.4)], GOLD * .8, 8)
        old = p.mat; p.mat = 'glow-lamp'; p.turn([(.05 * s, .11 * s), (.066 * s, .16 * s), (.062 * s, .24 * s), (.045 * s, .28 * s)], CREAM, 8); p.mat = old
        p.turn([(.05 * s, .27 * s, .6), (.11 * s, .28 * s, .8), (.1 * s, .30 * s, 1.4), (.04 * s, .35 * s, 1.1), (0, .37 * s, 1.3)], IRON * 1.3, 8)
        for k in range(4): a = (k + .5) * PI / 2; p.pipe([(.078 * s * math.cos(a), .078 * s * math.sin(a), h * s) for h in (.09, .28)], .006 * s, STEEL, 3)
        p.pipe([(-.09 * s, 0, .29 * s), (-.05 * s, 0, .42 * s), (0, 0, .46 * s), (.05 * s, 0, .42 * s), (.09 * s, 0, .29 * s)], .007 * s, STEEL, 3)


def lumps(p, spots, tone=COAL):
    """Coal: broken blocks that catch the light."""
    for x, y, z, r in spots:
        with p.wall((x, y, z)): mine.stone(p, (0, 0, 0), (r * rng.uniform(.8, 1.3), r * rng.uniform(.6, 1.0), r * rng.uniform(.8, 1.2)), tone * rng.uniform(.7, 2.4), 7)


def heap(p, w, dd, h, tone=COAL, n=7, back=True, seed=0):
    """A slope of small coal, highest at the back (y = 0), in facets."""
    pts, cols = [], []; old = p.crisp; p.crisp = 1
    top = lambda x, y: h * max(0, (1 - (abs(x) / (w / 2)) ** 2.4)) * max(0, 1 - (-y / dd) ** 1.4) * (1 + .5 * noise.noise(Vector((x * 2.3, y * 2.3, seed)))) + .02
    grid_ = [[Vector((-w / 2 + w * i / n + rng.uniform(-.06, .06) * (0 < i < n), -dd * j / 5 + rng.uniform(-.06, .06) * (0 < j < 5), 0)) for i in range(n + 1)] for j in range(6)]
    for row in grid_:
        for q in row: q.z = top(q.x, q.y)
    for j in range(5):
        for i in range(n):
            a, b, c, d = grid_[j + 1][i], grid_[j + 1][i + 1], grid_[j][i + 1], grid_[j][i]
            for f in ((a, b, c), (a, c, d)): p.face(f, tone * rng.uniform(.6, 1.6))
    p.crisp = old


# ---------------------------------------------------------------- the shell
def rock(p, x0, x1, y0, y1, n, period=0, low=(-.16, .0), high=(.10, .55), tone=1.0, lit=None):
    """Hewn rock over the brick, leaning into the room toward the roof."""
    lim = lambda x, y: tuple(a + (b - a) * ((y - y0) / (y1 - y0)) ** 1.3 for a, b in ((low[0], low[1]), (high[0], high[1])))
    colour = lambda x, y: mine.bedded(x, y - 2.5, s=3.0, high=5.5) * np.array([.96, .66, .54]) * tone * (1 if lit is None else lit(x, y))
    mine.crag(p, x0, x1, y0, y1, n, lim, colour, period=period, tilt=.5)


def plate_wall(p, x0, x1, y0, y1, z, tone=RUSTY, cols=2, rows=2, size=.035):
    """Riveted plates, each a little different."""
    w, h = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols):
        for j in range(rows):
            a, b = x0 + i * w, y0 + j * h; t = tone * rng.uniform(.75, 1.15)
            sheet(p, a + .008, a + w - .008, b + .008, b + h - .008, z + (.012 if (i + j) % 2 else 0), 2, 3, lambda x, y: t * rng.uniform(.7, 1.15) * (1 - .25 * max(0, (b + .5 - y))))
            n, m = max(2, round(w / .4)), max(2, round(h / .45))
            rivets(p, [(a + .06 + (w - .12) * k / (n - 1), c, z + .012) for k in range(n) for c in (b + .06, b + h - .06)] + [(c, b + .06 + (h - .12) * k / m, z + .012) for k in range(1, m) for c in (a + .06, a + w - .06)], size * .8, t * 1.25)


def wall(name, kind, seed):
    """A 4 m bay: stone foot, brick or rusty plates to 3.7 m, a timber plate on posts, and bare rock above it."""
    rng.seed(seed); p = Part(name)
    p.sweep([(-2, -.25), (2, -.25)], [(.13, 0), (.13, .3), (.04, .36, 1.5), (0, .37, 1.2)], STONE, False)
    with p.wall((0, -.25, 0)):
        quad(p, -2, 2, 0, 8, -.2, BLACK, False)
        if kind == 'arch':
            wide, foot, crown = 1.15, .37, 3.25; spring = crown - .62
            inside = lambda x, y, m=0: abs(x) < wide + m and (y < spring or (x / (wide + m)) ** 2 + ((y - spring) / (.62 + m)) ** 2 < 1)
            for x0, x1, y0, y1 in ((-2, -wide, .3, 3.95), (wide, 2, .3, 3.95), (-2, 2, crown, 3.95)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
            bricks(p, -1.84, 1.84, foot, 3.9, 0, lambda x, y: not inside(x, y, .14), .46, .21, BRICK * 1.15)
            for k in range(11):
                a, b = (k + .05) / 11 * PI, (k + .95) / 11 * PI
                p.face([(q * math.cos(t), spring + r * math.sin(t), .03) for q, r, t in ((wide, .62, a), (wide + .27, .89, a), (wide + .27, .89, b), (wide, .62, b))], (STONE * 1.2 if k % 2 else BRICK * 1.7) * rng.uniform(.85, 1.1))
            for s in (-1, 1): p.face([(s * wide, .3, 0), (s * wide, .3, -.19), (s * wide, spring, -.19), (s * wide, spring, 0)][::-s], BRICK * .5)
            sheet(p, -wide - .1, wide + .1, .3, crown + .1, -.19, 4, 6, lambda x, y: SOOT * rng.uniform(.9, 1.9))
            for x, r, t in ((-.66, .14, OXIDE), (-.2, .08, COPPER * .8), (.55, .2, IRON * 1.1)):  # steam pipes
                p.pipe([(x, .3, .1), (x, 1.6, .1), (x, 2.7, .1), (x, 3.3, .1)], r, t, 8)
                for y in (.95, 2.3):
                    with p.moved((x, y, .1), (-90, 0, 0)): p.turn([(r, -.06, .7), (r * 1.45, -.055, .8), (r * 1.45, .055, 1.4), (r, .06, 1.3)], t * 1.1, 9)
            handwheel(p, .55, 1.62, .24, .27, RUSTY * 1.3)
        else:
            quad(p, -2, 2, .3, 3.95, -.03, BLACK, False)
            plate_wall(p, -1.84, 1.84, .4, 3.88, 0, RUSTY, 2, 2)
            with p.moved((0, 2.15, .012)):  # a bolted lid
                p.turn([(.62, 0, .8), (.62, .05, 1.2), (.52, .07, 1.5), (.48, .035, .7), (.2, .07, 1.0), (0, .09, 1.2)], IRON * 1.2, 16); ring_rivets(p, .56, 10, .055, .035, STEEL)
                p.box((.5, .06, .05), (0, 0, .1), STEEL, 'D')
            p.pipe([(-2, 3.45, .1), (2, 3.45, .1)], .075, COPPER * .8, 7); p.pipe([(-2, 3.2, .06), (2, 3.2, .06)], .035, IRON * 1.2, 4)
            for x in (-1.2, 1.2): p.box((.08, .5, .2), (x, 3.32, .08), IRON, 'D')
        for s in (-1, 1):  # half a post: the next bay has the other half
            t = OLD * rng.uniform(.95, 1.1)
            for y0, y1 in ((.36, 1.5), (1.5, 2.7), (2.7, 3.92)): p.face(mir([(1.84, y0, .2), (2, y0, .2), (2, y1, .2), (1.84, y1, .2)], s), t * rng.uniform(.9, 1.15)); p.face(mir([(1.8, y0, 0), (1.84, y0, .2), (1.84, y1, .2), (1.8, y1, 0)], s), t * .7)
            for y in (.55, 3.5): p.box((.2, .16, .23), (s * 1.9, y, .115), IRON * 1.3, 'D' + ('R' if s > 0 else 'L')); rivets(p, [(s * 1.9, y, .23)], .035, STEEL)
        p.sweep([(-2, 3.9), (2, 3.9), (2, 4.26), (-2, 4.26)], [(0, -.2), (0, .28), (-.03, .32, 1.4)], TIMBER * .8, cap=1.0)
        for x in (-1.0, 1.0): p.box((.12, .4, .03), (x, 4.08, .33), IRON * 1.2, 'D'); rivets(p, [(x, 4.2, .345), (x, 3.96, .345)], .035, STEEL)
        mine.rng.seed(41); rock(p, -2, 2, 4.2, 7.97, 17, 4)
    return p.done(.4)


def gatewall():
    """Entrance wall, 6 m wide; the game's own casing goes over the opening. Above it the engine bell with the hotel's crest."""
    rng.seed(6); p = Part('gatewall')
    with p.wall((0, -.25, 0)):
        for x0, x1, y0, y1 in ((-3, -1.2, 0, 3.5), (1.2, 3, 0, 3.5), (-3, 3, 3.5, 8)): quad(p, x0, x1, y0, y1, -.15, MORTAR)
        for s in (-1, 1):
            plate_wall(p, *sorted((s * 1.62, s * 2.92)), .33, 3.9, 0, RUSTY, 1, 2); quad(p, *sorted((s * 1.2, s * 1.66)), 0, 4.2, -.01, BLACK, False)
            p.face(mir([(1.2, 0, -.25), (1.2, 0, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25)], -s), BRICK * .5)
            p.box((1.38, .32, .06), (s * 2.31, .16, .03), STONE, 'FD')
            timber(p, (s * 3, .3, .06), (s * 3, 7.95, .16), .36, .34, OLD, 5)
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25), (-1.2, 3.5, -.25)][::-1], BRICK * .4); quad(p, -1.7, 1.7, 3.5, 4.3, -.01, BLACK, False)
        timber(p, (-3.1, 4.34, .1), (3.1, 4.34, .1), .36, .36, TIMBER * .85, 4)
        mine.rng.seed(9); rock(p, -3, 3, 4.4, 7.97, 17, 0)
        with p.moved((0, 5.95, .5)):  # crest on an iron shield
            p.turn([(1.0, -.4), (1.0, .06, 1.2), (.86, .12, 1.6), (.78, .05, .7), (0, .06, 1)], IRON * 1.2, 20); ring_rivets(p, .92, 12, .09, .04, STEEL)
            keyhole_plate(p, 0, .02, .05); p.mat = 'iron'
        for s in (-1, 1): timber(p, (s * 1.0, 5.2, .35), (s * .55, 6.9, .25), .1, .1, TIMBER * 1.2, 2)
    return p.done(.4)


ROOF = 7.86
def roof(name, hole=False):
    """Boards on joists over a 4 m bay; the last one has the mouth of the shaft."""
    rng.seed(5 + hole); p = Part(name)
    xs = [-11, -9.2, -7.4, -5.6, -3.9, -2.3, 0, 2.3, 3.9, 5.6, 7.4, 9.2, 11]; ys = [-2, -1.5, -.45, .6, 1.7, 2]
    down = lambda x0, x1, y0, y1, z, t: p.face([(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], t)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (c, d) in enumerate(zip(ys, ys[1:])):
            if hole and abs(a + b) < 4 and 0 < j < 4: continue
            down(a, b, c, d, ROOF + .08, BLACK)
            if d - c > .4:
                m = (c + d) / 2
                for e, f in ((c, m), (m, d)): z = ROOF - rng.uniform(0, .03); p.face([(a, e + .015, z), (a, f - .015, z), (b, f - .015, z), (b, e + .015, z)], [OLD * rng.uniform(.45, 1.1) for _ in range(4)])
            else: down(a, b, c + .015, d - .015, ROOF, OLD * rng.uniform(.5, .9))
    for x in xs[1:-1]:
        if hole and abs(x) < 2: continue
        p.box((.18, 4, .22), (x, 0, ROOF - .11), TIMBER * rng.uniform(.55, .8), 'FBT')
    if hole:
        x, y0, y1 = 2.3, -1.5, 1.7; z = 7.32; blue = lambda t: STONE * (.8 + 1.0 * t) * (1 + COLD * (.4 + 2.2 * t))
        for a, b in (((-x - .5, y0, z), (x + .5, y0, z)), ((-x - .5, y1, z), (x + .5, y1, z)), ((-x, y0, z), (-x, y1, z)), ((x, y0, z), (x, y1, z))): timber(p, a, b, .34, .34, TIMBER, 4)
        for a, b in (((-x, y0 - .02), (x, y0 - .02)), ((x, y1 + .02), (-x, y1 + .02))): p.face([(*a, z), (*b, z), (*b, ROOF + .1), (*a, ROOF + .1)][:: 1], TIMBER * .5)
        mid = Vector((0, .1)); steps = (0, .2, .418, .56, .653, .74, .803, .86, .907, .95, 1)  # a deep shaft in false perspective: every course looks 1.1 m high
        at = lambda c, t: (mid.x + (c[0] - mid.x) * (1 - .70 * t), mid.y + (c[1] - mid.y) * (1 - .70 * t), 7.36 + .61 * t)
        ring = [(-x, y0), (x, y0), (x, y1), (-x, y1)]
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            for n_, (t, u) in enumerate(zip(steps, steps[1:])):
                m = 4
                for i in range(m):
                    e, f = (Vector(a).lerp(Vector(b), (i + v) / m) for v in (0, 1)); s = blue(t) * rng.uniform(.6, 1.15) * (1.35 if n_ % 2 else .75)
                    p.face([at(f, t), at(e, t), at(e, u), at(f, u)], s, False)
        p.mat = 'glow-day'; p.face([at(q, 1) for q in ring[::-1]], STONE, False); p.mat = 'iron'
        p.face([(2.45, -1.62, 7.985), (-2.45, -1.62, 7.985), (-2.45, 1.82, 7.985), (2.45, 1.82, 7.985)], BLACK, False)
    return p.done(.35, .3, [((0, .1, 6.4), COLD, 1.4, 3.2)] if hole else ())


def truss():
    """A great tie beam with knees, iron shoes and hooks."""
    rng.seed(8); p = Part('truss')
    for a, b in ((-10.95, 0), (0, 10.95)): timber(p, (a, 0, 7.27), (b, 0, 7.27), .4, .42, TIMBER * .8, 4, False)
    for s in (-1, 1):
        timber(p, (s * 10.45, 0, 5.35), (s * 8.7, 0, 7.12), .26, .26, TIMBER * .75, 3, False); p.box((.3, .42, .5), (s * 10.35, 0, 5.2), IRON, 'T')
        for x in (3.2, 6.6): p.sweep([(s * x + a, b) for a, b in rect(.16, .44)], [(0, 7.04), (0, 7.5)], IRON * 1.2); p.box((.16, .46, .03), (s * x, 0, 7.045), IRON * 1.2, 'T')
        timber(p, (s * 3.3, 0, 7.45), (s * 1.2, 0, 7.8), .2, .2, TIMBER * .7, 1, False)
        p.pipe([(s * 6.6, 0, 7.06), (s * 6.6, 0, 6.9), (s * 6.6 + .08, 0, 6.83), (s * 6.6 + .02, 0, 6.76), (s * 6.6 - .07, 0, 6.82)], .02, STEEL, 4)
    p.box((.9, .46, .5), (0, 0, 7.27), IRON * 1.1, 'T')
    for y in (-.235, .235):
        with p.wall((0, y, 7.27), 0 if y < 0 else 180): rivets(p, [(a, b, 0) for a in (-.36, -.12, .12, .36) for b in (-.17, .17)], .04, STEEL)
    return p.done(.4, .3)


def track():
    """4 m of the middle, 4.6 m wide: rails between rusty plates."""
    rng.seed(12); p = Part('track')
    quad(p, -2.3, 2.3, -2, 2, .003, BLACK * .8, False)
    for k in range(6):
        y = -1.66 + k * .667; t = OLD * rng.uniform(.7, 1.1); p.face([(-.78, y - .13, .012), (.78, y - .13, .012), (.78, y + .13, .012), (-.78, y + .13, .012)], [t * rng.uniform(.7, 1.2) for _ in range(4)], False)
    for s in (-1, 1):
        p.box((.075, 4, .026), (s * .38, 0, .015), STEEL * 1.1, 'FBD', False)
        for j in range(2):
            t = IRON * np.array([1.35, 1.05, .9]) * rng.uniform(.85, 1.15); a, b = (.86, 2.18); y = -2 + 2 * j
            sheet(p, *sorted((s * a, s * b)), y + .02, y + 1.98, .014, 3, 4, lambda *_: t * rng.uniform(.6, 1.25))
            rivets(p, [(s * x, y + v, .010) for x in (a + .1, b - .1) for v in (.14, .7, 1.3, 1.86)], .021, STEEL * .9)
        quad(p, *sorted((s * 2.2, s * 2.3)), -2, 2, .022, RUSTY, False)
    return p.done(.12, .6)


def slabs():
    """Side floor, 8.7 x 4 m: worn slabs, oily, with coal dust trodden in."""
    rng.seed(14); p = Part('slabs')
    quad(p, -4.35, 4.35, -2, 2, .003, MORTAR * .7, False)
    for j in range(4):
        x = -4.35
        while x < 4.34:
            w = rng.uniform(.8, 1.4); w = 4.35 - x if 4.35 - x - w < .5 else w; t = SLAB * rng.uniform(.55, .95) * (np.array([1.2, .92, .8]) if rng.random() < .35 else 1)
            p.face([(x + .012, -2 + j + .012, .012), (x + w - .012, -2 + j + .012, .012), (x + w - .012, -1 + j - .012, .012), (x + .012, -1 + j - .012, .012)], [t * rng.uniform(.55, 1.2) for _ in range(4)], False); x += w
    return p.done(.12, .6)


def landing():
    """The last 4 m before the cage: planks on which the daylight lies."""
    rng.seed(15); p = Part('landing')
    quad(p, -2.3, 2.3, -2, 2, .003, BLACK * .8, False)
    day = lambda x, y: 1 + COLD * 2.6 * max(0, 1 - math.hypot(x / 2.15, (y + .1) / 1.9)) ** .8
    for k in range(13):
        a, b = -2.3 + k * 4.6 / 13 + .01, -2.3 + (k + 1) * 4.6 / 13 - .01; cut = rng.uniform(-1.2, 1.2); t = TIMBER * rng.uniform(.6, 1.0)
        for y0, y1 in ((-2, cut - .01), (cut + .01, 2)):
            n = max(1, round((y1 - y0) / .55)); f = t * rng.uniform(.8, 1.15); q = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
            first = p.add([(x, y, .018) for y in q for x in (a, b)], [f * rng.uniform(.85, 1.1) * day(x, y) for y in q for x in (a, b)], False)
            for i in range(n): e = first + 2 * i; p.tie((e, e + 1, e + 3, e + 2))
        rivets(p, [((a + b) / 2, y, .017) for y in (-1.85, 1.85)], .013, STEEL)
    return p.done(.12, .6, dirt=.5)


def light():
    """The one beam of daylight in the Cellars, soft at every edge. Its sheets face the entrance and cannot be seen from the cage."""
    p = Part('daylight'); p.mat = 'glow-shaft'; alpha = []
    for turn, wide, s in ((0, 1.0, 1.0), (40, .95, .75), (-38, .95, .75), (0, .7, .6), (12, .5, 1.0), (-14, .42, .9)):
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn)); rows = []
        for t, f in ((0, .30), (.12, .55), (.45, .75), (.8, 1), (1, 1)):
            y = .03 + 7.85 * t; half = wide * (2.25 - 1.45 * t); at = Vector((0, .35 - .55 * (1 - t), y))
            rows.append(p.add([at + Vector((c, q, 0)) * half * u for u in (-1, -.45, .45, 1)], [STONE] * 4, False)); alpha += [f * s * g for g in (0, 1, 1, 0)]
        for a, b in zip(rows, rows[1:]):
            for i in range(3): p.tie((a + i, a + i + 1, b + i + 1, b + i))
    obj = p.build(.1); layer = obj.data.color_attributes['Col']
    for i, a in enumerate(alpha): layer.data[i].color = (1, 1, 1, a)
    return obj


# ---------------------------------------------------------------- the engine
def drum():
    """Cable drum, 6 m across. Its cheeks and rope turn (node "wheel", hinge 3.35 up, round x); frames, brake blocks and plinth stand."""
    rng.seed(20); b = Part('drum')
    b.sweep(rect(4.3, 7.0), [(0, 0), (0, .2), (-.06, .26, 1.5), (-.4, .26, 1.0), (-.4, .1, .4)], STONE * 1.1, cap=.12)
    for s in (-1, 1):
        x = s * 1.62
        for q in (-1, 1): timber(b, (x, q * 2.5, .2), (x, q * .34, DRUM_Y - .1), .26, .34, IRON * 1.35, 3)
        timber(b, (x, -1.7, 1.25), (x, 1.7, 1.25), .16, .22, IRON * 1.2, 1, False); b.box((.36, 1.0, .5), (x, 0, DRUM_Y - .22), IRON * 1.4)
        with b.moved((x - .2, 0, DRUM_Y), (0, 90, 0)): b.turn([(.13, -.02, .8), (.36, 0), (.36, .4, 1.2), (.13, .42, 1.3)], GOLD, 12)
        with b.moved((x, 0, DRUM_Y + .34)): b.turn([(.05, 0), (.05, .08), (.13, .12, 1.3), (.13, .28), (.06, .33, 1.4), (0, .35, 1.4)], GOLD, 8)
    for q in (-1, 1):  # brake blocks on the aisle side, hung on a strut
        with b.moved((1.25, 0, DRUM_Y), (0, 90, 0)):
            a0 = 0 if q > 0 else PI; arc = [a0 + PI / 2 + math.radians(k) for k in (-17, -8, 0, 8, 17)]
            pts = [(r * math.cos(a), r * math.sin(a)) for r, seq in ((3.06, arc), (3.34, arc[::-1])) for a in seq]
            with b.moved((0, 0, -.11)): b.plate(pts, .22, OLD * .6, True)
        timber(b, (1.25, q * 3.32, .2), (1.25, q * 3.42, 3.9), .14, .16, IRON * 1.3, 2); b.pipe([(1.25, q * 3.42, 3.8), (1.62, q * 2.2, 1.9), (1.62, q * 1.6, 1.3)], .035, STEEL, 5)
    body = b.done(.5, .25)
    p = Part('drum_mesh')
    with p.moved(rot=(0, 90, 0)):
        n = 28
        p.turn([(2.3, -1.1), (2.3, -.62)], TIMBER * .9, n)  # bare lagging where the rope has run off
        rope = [(2.31, -.62, .5)]
        for k in range(12): rope += [(2.41, -.62 + k * .1433 + .07, 1.5), (2.33, -.62 + (k + 1) * .1433, .45)]
        p.turn(rope, ROPE, n); p.turn([(2.2, 1.12, .4), (2.2, -1.12, .4)], TIMBER * .6, n)
        for k in range(16):
            with p.moved(rot=(0, 0, k * 22.5)): p.box((.10, .05, .44), (0, -2.31, -.86), TIMBER * rng.uniform(.8, 1.3), 'BTD')
        for s in (-1, 1):
            with p.moved((0, 0, s * 1.22)):
                spoked(p, 3.0, 2.52, .24, 10, RUSTY * 1.15, 32, .5, 0, s > 0)
                p.turn([(2.86, .121), (2.84, .14, 1.6), (2.76, .14, 1.4), (2.74, .121)], STEEL, 32) if s > 0 else None
                ring_rivets(p, 2.63, 20, .12, .05, STEEL)
        p.pipe([(0, 0, -1.95), (0, 0, 2.05)], .13, STEEL, 10)
        with p.moved((0, 0, 1.98)):  # the pulley of the rope drive
            p.turn([(.2, -.12, .7), (.68, -.12, .8), (.82, -.1, 1.2), (.74, -.03, .6), (.82, .02, 1.3), (.74, .08, .6), (.82, .13, 1.4), (.68, .15, 1.2), (.62, .06, .7), (.24, .08), (.2, .16, 1.4), (0, .17, 1.3)], IRON * 1.5, 20)
            for k in range(5): a = k / 5 * math.tau; p.face(disc(.13, 7, .43 * math.cos(a), .43 * math.sin(a), .074), BLACK * .6, False)
    return body, p.done(.5, .25)


def sheave():
    """The second wheel, high above the shaft, in a fork that hangs from the roof. Origin at its axle; turns round x."""
    rng.seed(21); b = Part('sheave')
    for s in (-1, 1):
        timber(b, (s * .42, 0, -.05), (s * .42, 0, 1.75), .16, .3, IRON * 1.3, 2); b.box((.2, .5, .34), (s * .42, 0, 0), IRON * 1.5)
        for q in (-1, 1): timber(b, (s * .42, q * .12, .1), (s * .42, q * 1.0, 1.7), .12, .14, IRON * 1.2, 1)
        with b.moved((s * .42 - .12, 0, 0), (0, 90, 0)): b.turn([(.08, -.03), (.2, -.02, 1.2), (.2, .26, 1.4), (.08, .27, 1.3)], GOLD, 10)
    b.box((1.5, .34, .16), (0, 0, 1.78), IRON * 1.2, 'T')
    body = b.done(.4, .3, [((.6, -1.0, .8), COLD, .6, 2.4)])
    p = Part('sheave_mesh')
    with p.moved(rot=(0, 90, 0)):
        p.turn([(.96, -.09, .6), (1.16, -.13, .9), (1.2, -.12, 1.5), (1.07, -.02, .6), (1.07, .02, .6), (1.2, .12, 1.4), (1.16, .13, 1.6), (.96, .09, 1.1), (.93, 0, .7), (.96, -.09, .6)], RUSTY * 1.2, 28)
        for k in range(6):
            with p.moved(rot=(0, 0, k * 60)): p.plate([(-.10, .16), (.10, .16), (.05, .6), (.075, .97), (-.075, .97), (-.05, .6)], .05, RUSTY * 1.1, True); p.box((.04, .76, .1), (0, .56, .025), RUSTY * 1.3, 'FB')
        p.turn([(.08, -.22, .6), (.2, -.2), (.22, -.12, 1.3), (.22, .12), (.2, .2, 1.5), (.08, .22, 1.2)], IRON * 1.5, 12); p.pipe([(0, 0, -.55), (0, 0, .55)], .06, STEEL, 8)
    return body, p.done(.4, .3, [((.6, -1.0, .8), COLD, .7, 2.6)])


def engine():
    """Tall steam engine, 3.7 x 4.4 m, 5.2 m high: cylinder between iron columns, crankshaft and rope pulley on top."""
    rng.seed(22); p = Part('engine')
    p.sweep(rect(3.7, 4.4), [(0, 0), (0, .22), (-.07, .28, 1.5)], STONE * 1.1, cap=.7)
    p.sweep(rect(2.9, 3.0), [(0, .27), (0, .42), (-.05, .46, 1.4)], IRON * 1.1, cap=.8)
    p.turn([(.86, .46), (.86, .56, 1.3), (.68, .58, .7), (.7, .7), (.7, 1.98), (.72, 2.0, 1.4), (.88, 2.02, .8), (.88, 2.14, 1.4), (.3, 2.22, 1.2), (.26, 2.36, 1.4), (.1, 2.38)], OXIDE, 20)
    for z in (.78, 1.34, 1.86): p.turn([(.7, z - .035), (.725, z - .03, 1.3), (.725, z + .03, 1.6), (.7, z + .035)], GOLD, 20)
    for k in range(12): a = k / 12 * math.tau; p.box((.07, .07, .07), (.8 * math.cos(a), .8 * math.sin(a), 2.16), STEEL, 'D')
    p.pipe([(0, 0, 2.3), (0, 0, 3.0)], .07, STEEL * 1.2, 8); p.box((1.7, .3, .24), (0, 0, 3.0), IRON * 1.4)
    for s in (-1, 1): p.pipe([(s * .5, 0, 3.05), (s * .16, 0, 4.0), (0, 0, 4.3)], lambda t: .06, STEEL, 6)
    for x in (-1.2, 1.2):
        for y in (-1.2, 1.2):
            with p.moved((x, y, .46)): p.turn([(.22, 0), (.22, .12, 1.3), (.14, .18, 1.4), (.15, .3), (.12, 2.7), (.13, 2.8, 1.4), (.2, 2.92, 1.5), (.2, 3.0, 1.2)], RUSTY * 1.1, 9)
        [p.pipe([(x * .72, y, 2.1), (x * .72, y, 3.46)], .04, STEEL, 6) for y in (-.11, .11)]; p.box((.12, .4, .2), (x * .72, 0, 3.0), GOLD * .9)
    p.sweep(rect(2.9, 2.9), [(-.3, 3.44, .5), (0, 3.44, .6), (0, 3.5, 1.2), (-.05, 3.54), (-.05, 3.66), (.04, 3.72, 1.5), (.04, 3.78, 1.3), (-.3, 3.79)], IRON * 1.4)
    p.face([(x, y, 3.45) for x, y in rect(2.9, 2.9)[::-1]], IRON * .7)
    for x in (-1.0, 1.05): p.box((.5, .62, .56), (x, 0, 4.06), IRON * 1.3); p.box((.36, .7, .12), (x, 0, 4.4), GOLD * .9); p.box((.3, 2.6, .06), (x, 0, 3.80), IRON, 'D')
    p.pipe([(-1.4, 0, 4.3), (2.1, 0, 4.3)], .11, STEEL, 10)
    with p.moved((0, 0, 4.3), (0, 90, 0)):
        for z in (-.28, .16): p.plate([(-.22, -.5), (.22, -.5), (.3, .1), (.16, .42), (-.16, .42), (-.3, .1)], .12, IRON * 1.5, True) if z > 0 else None
    with p.moved((1.98, 0, 4.3), (0, 90, 0)):
        p.turn([(.1, -.16, .7), (.76, -.13, .8), (.94, -.12, 1.3), (.86, -.04, .6), (.94, .02, 1.3), (.86, .08, .6), (.94, .14, 1.4), (.78, .16, 1.2), (.72, .08, .7), (.26, .1), (.22, .2, 1.4), (0, .21, 1.3)], IRON * 1.5, 22); ring_rivets(p, .5, 6, .09, .05, STEEL)
    # valve chest, steam pipe, drain cocks and a gauge
    p.box((.5, .5, 1.1), (0, -.86, 1.35), RUSTY * 1.1); p.box((.58, .08, .12), (0, -1.12, 1.84), IRON * 1.4)
    with p.wall((0, -1.11, 0)): rivets(p, [(x, y, 0) for x in (-.2, .2) for y in (.9, 1.2, 1.5, 1.78)], .035, STEEL); dial(p, 0, 2.2, .2, 70, .06, face='iron'); p.mat = 'iron'
    p.pipe([(0, -1.02, 1.95), (0, -1.02, 2.1)], .03, GOLD, 5)
    p.pipe(curve([(-.2, -.9, .9), (-.9, -1.0, .8), (-1.62, -.6, .9), (-1.66, .2, 1.2), (-1.66, .5, 3.0), (-1.66, .9, 6.6)], 3), .12, COPPER, 9)
    for z in (2.0, 3.4, 5.4):
        with p.moved((-1.66, .52 + max(0, z - 3) * .11, z)): p.turn([(.12, -.05, .7), (.18, -.045, .8), (.18, .045, 1.4), (.12, .05, 1.3)], COPPER * 1.1, 9)
    for s in (-1, 1):
        with p.wall((s * .8, -1.5, 0)): handwheel(p, 0, 1.0, .22, 0, RUSTY * 1.4, .1); p.pipe([(0, 1.0, .02), (0, .45, .02)], .03, STEEL, 5)
    oilcan(p, 1.35, -1.85, .28, 1.2, COPPER, 200); oilcan(p, 1.0, -1.95, .28, .8, GOLD, 120); oilcan(p, -1.5, 1.8, .28, 1.1, COPPER, 30)
    return p.done(.45, .26, [((-1.4, -2.4, 3.2), WARM, .5, 2.4)])


def governor():
    """Two brass balls that swing round, node "balls", hinge 1.0 up."""
    b = Part('governor'); b.turn([(.2, 0), (.2, .06, 1.4), (.08, .1), (.06, .5), (.1, .54, 1.4), (.04, .58)], IRON * 1.4, 10); body = b.done(.3)
    p = Part('balls_mesh'); p.turn([(.035, -.5), (.035, .42), (.09, .44, 1.3), (.09, .5, 1.5), (0, .56, 1.4)], STEEL, 8); p.turn([(.036, -.28), (.1, -.27, .8), (.1, -.18, 1.4), (.036, -.16)], GOLD, 8)
    for s in (-1, 1):
        p.pipe([(0, 0, .42), (s * .46, 0, -.02)], .02, STEEL, 5); p.pipe([(s * .05, 0, -.22), (s * .27, 0, .16)], .015, STEEL, 4)
        with p.moved((s * .5, 0, -.07)): p.turn([(0, -.14, .7), (.1, -.1, .8), (.14, 0, 1.1), (.1, .1, 1.5), (0, .14, 1.7)], GOLD * 1.15, 10)
    return body, p.done(.3)


def boiler():
    """The boiler, 3.4 wide, 7.2 long, lying in brick; its front (toward the entrance) has one glowing eye."""
    rng.seed(33); p = Part('boiler'); R, cy, n = 1.5, 1.95, 22
    for s in (-1, 1):
        with p.wall((s * 1.7, 0, 0), 90 * s):
            quad(p, -3.45, 3.6, 0, 1.75, -.012, MORTAR); bricks(p, -3.45, 3.6, .3, 1.72, 0, None, .62, .284, BRICK * .95); p.box((7.05, .3, .07), (.07, .15, .035), STONE, 'FD')
    p.face([(-1.7, -3.45, 1.75), (1.7, -3.45, 1.75), (1.7, 3.6, 1.75), (-1.7, 3.6, 1.75)], BRICK * .8)
    with p.wall((0, 3.6, 0), 180): quad(p, -1.7, 1.7, 0, 1.75, 0, BRICK * .7);
    with p.wall((0, 0, cy)):  # z runs toward the entrance
        prof = [(0, -3.55, .8), (1.0, -3.45), (R, -3.1, 1.1)]
        for k in range(5): z = -2.6 + k * 1.3; prof += [(R, z - .1, 1), (R + .035, z - .09, .8), (R + .035, z + .09, 1.3), (R, z + .1, 1.4)]
        p.turn(prof + [(R, 3.3, 1)], RUSTY * .8, n)
        for k in range(5):
            for i in range(14):
                with p.moved(rot=(0, 0, -98 + i * 196 / 13)), p.moved((0, R + .03, -2.6 + k * 1.3), (-90, 0, 0)): rivets(p, [(0, 0, 0)], .05, OXIDE * 1.2)
        p.turn([(R - .02, 3.25, .7), (R + .16, 3.27, .8), (R + .16, 3.42, 1.4), (R + .02, 3.46, 1.5), (R - .1, 3.44, .8), (R - .16, 3.5, 1.2), (.86, 3.55, 1.0), (.8, 3.52, .6)], IRON * 1.35, n); ring_rivets(p, R + .07, 22, 3.44, .045, STEEL); ring_rivets(p, 1.02, 14, 3.53, .035, STEEL, .5)
        # the eye: a furnace mouth behind bars, with a slit and two heavy lids
        with p.moved((0, 0, 3.5)):
            p.turn([(.86, .0), (.86, .14, 1.2), (.74, .2, 1.6), (.66, .1, .8), (.6, .04, .6)], IRON * 1.5, 20)
            p.mat = 'glow-fire'; p.face(disc(.66, 20, z=.03), STONE, False); p.mat = 'iron'
            p.face([(0, -.6, .10), (.075, -.3, .11), (.10, 0, .115), (.075, .3, .11), (0, .6, .10), (-.075, .3, .11), (-.10, 0, .115), (-.075, -.3, .11)], BLACK * .5, False)
            for k in range(14):  # a grate like an iris
                a = k / 14 * math.tau; c, q = math.cos(a), math.sin(a); p.pipe([(c * .30, q * .34, .10), (c * .64, q * .64, .05)], .020, BLACK * 2, 3)
            p.sweep([(.30 * math.cos(a), .34 * math.sin(a)) for a in (k / 16 * math.tau for k in range(16))], [(.03, .06), (.03, .12, 1.3), (-.02, .13, 1.6), (-.02, .07, .7)], IRON * 1.4)
            for s, drop in ((1, 0), (-1, 0)):  # heavy lids
                arc = [(.7 * math.cos(a), s * .7 * math.sin(a)) for a in (PI * k / 10 for k in range(11))]; low = [(x, s * (.36 if s > 0 else .46) * math.sqrt(max(0, 1 - (x / .7) ** 2))) for x, _ in arc]
                for (a, b), (c, d) in zip(zip(arc, arc[1:]), zip(low, low[1:])):
                    q = [(*a, .10), (*b, .10), (*d, .22), (*c, .22)]; p.face(q[::s] if s > 0 else q[::-1], IRON * 1.7 * rng.uniform(.9, 1.1))
        for s in (-1, 1): dial(p, s * .55, 1.12, .17, 90 + s * 40, 3.5, 12, 6, 'iron')
        p.mat = 'iron'
        p.pipe([(1.18, -.35, 3.5), (1.18, -.35, 3.66), (1.18, .4, 3.66), (1.18, .4, 3.5)], .035, GOLD, 6)
    with p.wall((0, -3.6, 0)):  # brick front below, ash doors
        quad(p, -1.7, 1.7, 0, .95, -.16, MORTAR); bricks(p, -1.7, 1.7, .3, .92, -.15, lambda x, y: abs(x) > .75, .5, .21, BRICK * 1.1); p.box((3.4, .3, .1), (0, .15, -.1), STONE, 'FD')
        for s in (-1, 1): p.sweep(rect(.62, .5, s * .34, .62), [(0, -.15), (0, -.06, 1.3), (-.05, -.03, 1.5), (-.08, -.07, .8)], IRON * 1.4, cap=.9); p.box((.2, .04, .05), (s * .16, .64, -.03), GOLD, 'D')
    for s in (-1, 1): p.face([(s * 1.7, -3.45, .95), (s * 1.7, -3.45, 1.75), (0, -3.45, 1.75), (0, -3.45, .95)][::s], BRICK * .6)
    with p.moved((0, -.5, cy + R - .06)): p.turn([(.62, 0), (.6, .06, 1.3), (.5, .1), (.5, .55), (.4, .78, 1.2), (.16, .9, 1.4), (0, .92, 1.5)], RUSTY * 1.1, 16); p.turn([(.5, .3), (.54, .31, 1.3), (.54, .39, 1.5), (.5, .4)], GOLD, 16)
    with p.moved((0, 1.0, cy + R - .06)):  # safety valve with its weight
        p.turn([(.2, 0), (.2, .06, 1.3), (.1, .1), (.1, .34), (.16, .36, 1.4), (.16, .42, 1.3), (0, .44)], GOLD, 10); p.pipe([(0, .1, .5), (0, -.95, .56)], .025, STEEL, 5)
        with p.moved((0, -.85, .28)): p.turn([(0, 0), (.13, .01), (.13, .24, 1.3), (0, .28, 1.4)], IRON * 1.4, 10)
    p.pipe(curve([(0, 2.6, cy + 1.2), (0, 2.6, 4.4), (0, 2.6, 6.0), (0, 2.6, 7.9)], 1), .42, IRON * 1.1, 12)  # flue
    for z in (3.45, 4.9, 6.4):
        with p.moved((0, 2.6, z)): p.turn([(.42, -.06), (.5, -.05, .8), (.5, .05, 1.4), (.42, .06, 1.4)], IRON * 1.4, 12)
    p.pipe(curve([(0, -.5, cy + R + .8), (0, -.5, 4.9), (.0, -.3, 5.4), (-.4, .6, 5.6), (-1.2, 1.2, 5.6)], 2), .1, COPPER, 8)
    return p.done(.5, .25, [((0, -4.3, 1.95), FIRE, .8, 1.5), ((0, -4.2, .6), FIRE, .3, 1.4)])


def stand():
    """The driver's place, 4.2 x 3.8 m, front toward the aisle: chair from the hotel, dial column, levers, bell."""
    rng.seed(40); p = Part('stand')
    p.sweep(rect(4.2, 3.8), [(0, 0), (0, .17), (-.03, .2, 1.5), (-.1, .2, 1.2)], RUSTY, cap=.4)
    for i in range(3):
        for j in range(3): t = IRON * rng.uniform(1.0, 1.45); a, b = -1.98 + i * 1.33, -1.78 + j * 1.2; sheet(p, a, a + 1.3, b, b + 1.17, .206, 1, 1, lambda *_: t * rng.uniform(.75, 1.15)); rivets(p, [(a + u, b + v, .2) for u in (.08, 1.22) for v in (.08, 1.09)], .03, STEEL)
    with p.moved((-.15, .55, .2), (0, 0, -14)):  # the armchair
        for x in (-.34, .34):
            with p.moved((x, -.34, 0)): p.turn([(.03, 0), (.05, .04, 1.4), (.03, .1), (.05, .26, 1.3), (.04, .34)], WALNUT, 7)
            p.pipe([(x, .36, 0), (x, .32, .36), (x * .98, .36, .9), (x * .96, .46, 1.42)], .04, WALNUT, 6)
            p.pipe(curve([(x, .34, .82), (x * 1.08, 0, .84), (x * 1.1, -.34, .8), (x * 1.12, -.42, .72)], 2), .035, WALNUT * 1.3, 6); p.pipe([(x, -.32, .42), (x * 1.08, -.33, .8)], .03, WALNUT, 6)
        p.sweep(rect(.78, .78), [(-.05, .32, .6), (0, .34), (0, .42, 1.4), (-.03, .44, 1.3)], WALNUT)
        p.sweep(rect(.72, .7), [(0, .43, .7), (.02, .48, 1.1), (0, .56, 1.5), (-.1, .60, 1.3), (-.3, .575, .8)], VELVET, cap=.6)
        with p.wall((0, .36, 0)):
            q = arch(.66, .9, 0, .6, 10, .24)
            p.sweep(q, [(.04, -.08), (.04, .02, 1.2), (0, .05, 1.7), (-.04, .02, .9)], WALNUT * 1.2); p.sweep(arch(.58, .82, 0, .64, 10, .22), [(0, .0, .7), (-.05, .06, 1.4), (-.14, .075, 1.2)], VELVET, cap=1.0); p.face([(x, y, -.08) for x, y in reversed(arch(.74, .94, 0, .56, 10, .26))], WALNUT * .8)
            keyhole(p, 0, 1.6, .55)
            for x, y in ((-.12, 1.05), (.12, 1.05), (0, .9), (0, 1.2)): rivets(p, [(x, y, .07)], .016, GOLD)
    # the dial column: how deep the cage is
    with p.moved((1.45, .1, .2)):
        p.sweep(rect(.7, .6), [(0, 0), (0, .5), (-.05, .55, 1.5), (-.08, .56)], IRON * 1.4, cap=1.0)
        for x in (-.24, .24): p.turn([(0, 0), (0, 0)], IRON, 3) if False else p.pipe([(x, 0, .5), (x, 0, 4.0)], .045, GOLD * .85, 7)
        with p.wall((0, -.06, 0)):
            p.box((.34, 3.3, .05), (0, 2.25, -.05), WALNUT); quad(p, -.13, .13, .68, 3.82, -.02, CREAM * .9)
            for k in range(20): quad(p, -.12 if k % 5 == 0 else -.04, .12 if k % 5 == 0 else .04, .8 + k * .15, .82 + k * .15, -.016, BLACK, False)
            for x, y, t in ((-.2, 1.02, RED), (.2, 3.4, IRON)): s = 1 if x < 0 else -1; q = [(x, y - .05, .02), (x + s * .19, y, .02), (x, y + .05, .02)]; p.face(q[::s], t * 1.6, False); p.box((.1, .16, .1), (x * 1.2, y, 0), GOLD)
        p.sweep(rect(.72, .3), [(0, 3.98), (.04, 4.04, 1.4), (.04, 4.12, 1.5), (-.04, 4.16)], IRON * 1.5, cap=1.0)
        with p.moved((0, 0, 4.14)): p.turn([(.16, 0), (.18, .05, 1.4), (.06, .12), (.12, .22, 1.3), (.0, .36, 1.5)], GOLD, 10)
        p.pipe([(-.34, 0, 3.9), (-.62, -.1, 3.95), (-.72, -.12, 3.85), (-.72, -.12, 3.72)], .02, IRON * 1.4, 4); lantern(p, -.72, -.12, 3.74, 1.5)
    # small levers in a quadrant, foot plate, bell on a post
    for k in range(3):
        x = .42 + k * .2; t = (.12, -.1, .02)[k]
        p.pipe([(x, -1.1, .3), (x, -1.1 - t, 1.2)], .02, STEEL, 5)
        with p.moved((x, -1.1 - t, 1.2)): p.turn([(0, -.03), (.035, 0), (.04, .05), (0, .1, 1.4)], (RED, GOLD, BLACK * 3)[k], 7)
    p.box((.62, .34, .14), (.62, -1.1, .27), IRON * 1.4, 'D')
    p.pipe(curve([(-1.8, -1.5, .2), (-1.8, -1.5, 2.3), (-1.8, -1.42, 2.6), (-1.62, -1.2, 2.66)], 2), .035, IRON * 1.5, 6)
    with p.moved((-1.62, -1.2, 2.34)): p.turn([(.21, 0, 1.4), (.17, .05), (.13, .2, 1.3), (.05, .29, 1.5), (0, .3)], GOLD, 12); p.turn([(.0, -.05), (.04, -.02), (.02, .1)], IRON, 6)
    p.pipe([(-1.62, -1.2, 2.3), (-1.6, -1.2, 1.35)], .012, ROPE * 1.3, 3)
    # rail round the back
    for a, b in (((-2.0, -.6), (-2.0, 1.8)), ((-2.0, 1.8), (2.0, 1.8)), ((2.0, 1.8), (2.0, -.6))):
        for z in (.72, 1.2): p.pipe([(*a, z), (*b, z)], .026, GOLD * .8, 5)
    for x, y in ((-2, -.6), (-2, .6), (-2, 1.8), (-.7, 1.8), (.7, 1.8), (2, 1.8), (2, .6), (2, -.6)):
        p.pipe([(x, y, .2), (x, y, 1.2)], .03, GOLD * .75, 5)
        with p.moved((x, y, 1.2)): p.turn([(.03, 0), (.055, .04, 1.4), (0, .1, 1.5)], GOLD, 6)
    # a crate with his supper: a hotel cup, a dropped napkin, an oil can
    with p.moved((-1.35, .9, .2), (0, 0, 12)): p.sweep(rect(.62, .46), [(0, 0), (0, .46), (-.03, .48, 1.4)], TIMBER, cap=1.1); p.face([(-.12, -.2, .486), (.2, -.2, .486), (.24, .08, .488), (-.08, .1, .488)], CREAM * 1.5, False); p.face([(-.1, -.235, .485), (-.05, -.24, .2), (.14, -.24, .26), (.18, -.235, .485)], CREAM * 1.3, False)
    with p.moved((-1.42, .95, .69)): p.turn([(.03, 0), (.045, .02, 1.2), (.055, .08, 1.4), (.047, .08, .5), (0, .03, .4)], CREAM * 1.4, 9)
    oilcan(p, -1.15, 1.05, .69, .8, GOLD, -30); oilcan(p, .1, 1.45, .2, 1.4, COPPER, 60)
    return p.done(.4, .28, [((.7, -.35, 3.2), WARM, 1.1, 3.4)])


def glove(p, s):
    """An empty glove closed round a bar that runs along x at the origin. Its cuff points back to the chair (+y) and there is nobody in it."""
    t = LEATHER
    with p.moved((s * .16, 0, 0)):
        p.pipe([(0, .15, -.045), (0, .10, -.02), (0, .05, .035), (0, .0, .055)], lambda k: .062 - .008 * k, t, 7)
        for k in range(4):
            x = -.052 + k * .035
            p.pipe([(x, .02, .058), (x, -.045, .052), (x, -.07, .0), (x, -.045, -.045), (x, .0, -.055)], lambda q: .0195 - .003 * q, t * (1.05 + .12 * (k % 2)), 5)
        p.pipe([(-s * .06, .06, .0), (-s * .075, .01, -.045), (-s * .055, -.045, -.05)], .019, t, 5)
        cuff = [(0, .13, -.035), (0, .20, -.075), (0, .27, -.13), (0, .33, -.19)]
        p.pipe(cuff, lambda q: .062 + .045 * q, t * .9, 9)
        with along(p, cuff[-1], (0, .39, -.25)):
            p.face(disc(.100, 9, z=-.02), BLACK * .4, False); p.turn([(.098, -.01, .6), (.116, 0, 1.2), (.116, .025, 1.6), (.098, .025, 1.2)], t * 1.2, 9)


def brake():
    """The brake lever, as big as a man, with the driver's gloves still on it. Node "lever", hinge .3 up, rocks a little round x."""
    rng.seed(41); b = Part('brake')
    b.box((.5, 1.0, .1), (0, 0, .05), IRON * 1.4, 'D')
    for x in (-.13, .13):
        with b.wall((x + .02, 0, 0), 90): b.plate([(-.34, .1), (.34, .1), (.36, .34)] + [(.42 * math.sin(a), .22 + .42 * math.cos(a) * .95) for a in (math.radians(k) for k in (50, 25, 0, -25, -50))] + [(-.36, .34)], .04, RUSTY * 1.2, True)
    for k in range(9): a = math.radians(-44 + k * 11); b.box((.3, .025, .05), (0, .43 * math.sin(a), .22 + .41 * math.cos(a)), STEEL, 'D')
    body = b.done(.3, .3)
    p = Part('lever_mesh')
    timber(p, (0, 0, -.05), (0, -.02, 1.72), .085, .13, IRON * 1.7, 3); p.pipe([(-.30, -.02, 1.75), (.30, -.02, 1.75)], .034, STEEL * 1.2, 7)
    for s in (-1, 1):
        with p.moved((s * .30, -.02, 1.75), (0, 90 * s, 0)): p.turn([(.034, -.01), (.05, .01, 1.3), (0, .06, 1.5)], GOLD, 8)
    p.pipe([(0, .1, .5), (0, .1, 1.35), (0, .05, 1.55)], .014, STEEL, 4); p.box((.04, .12, .05), (0, .08, .55), GOLD)
    with p.moved((0, -.02, 1.75)): glove(p, -1); glove(p, 1)
    return body, p.done(.2, .35, [((-.2, .8, 2.4), WARM, .7, 1.8)], .5)


# ---------------------------------------------------------------- stores along the walls (back at y = 0)
def bunker():
    """Coal behind boards, 3.2 wide, 1.3 deep."""
    rng.seed(51); p = Part('bunker')
    with p.moved((0, -.02, 0)): heap(p, 3.0, 1.12, 1.55, seed=3)
    for x in (-1.55, 1.55):
        timber(p, (x, -1.2, 0), (x, -1.2, 1.25), .16, .16, OLD * 1.2, 2); timber(p, (x, -.1, 0), (x, -.1, 2.0), .16, .16, OLD * 1.2, 2)
        for k in range(4): p.box((.05, 1.05, .23), (x, -.65, .16 + k * .27), TIMBER * rng.uniform(.6, 1.0), 'FBD')
    for k in range(3): p.box((3.0 if k != 1 else 2.94, .05, .23), (0 if k != 1 else -.03, -1.2, .14 + k * .26), TIMBER * rng.uniform(.6, 1.0), 'LRD')
    lumps(p, [(rng.uniform(-1.2, 1.2), rng.uniform(-1.0, -.3), 0, .1) for _ in range(0)] + [(-.9, -.75, .78, .16), (.3, -.85, .72, .2), (1.0, -.6, .75, .15), (-.2, -.5, 1.15, .17), (.6, -.3, 1.3, .14), (-1.1, -.35, 1.0, .13)])
    with p.moved((.95, -1.27, .02), (-12, 0, 8)):  # the shovel
        p.pipe([(0, 0, .3), (0, 0, 1.35)], .02, TIMBER * 1.4, 5); p.pipe([(-.07, 0, 1.36), (.07, 0, 1.36)], .02, TIMBER * 1.4, 5)
        with p.wall((0, 0, 0)): p.plate([(-.14, .0), (.14, .0), (.15, .3), (.04, .36), (-.04, .36), (-.15, .3)], .02, STEEL, True)
    return p.done(.4, .28)


def rack():
    """Shelf of oil cans, lamps and spare parts, 2.4 wide, .7 deep, 2.2 high."""
    rng.seed(52); p = Part('rack')
    for x in (-1.15, 1.15):
        for y in (-.62, -.06): timber(p, (x, y, 0), (x, y, 2.15), .08, .08, OLD * 1.2, 2)
    for z in (.32, .95, 1.55, 2.12): p.box((2.4, .66, .05), (0, -.34, z), TIMBER * rng.uniform(.7, 1.05))
    x = -.98
    for k in range(6): s = rng.uniform(1.0, 1.6); oilcan(p, x, -.34 + rng.uniform(-.08, .08), .975, s, (COPPER, GOLD, IRON * 1.6, RUSTY)[k % 4], rng.uniform(-60, 60)); x += .37
    for x, r in ((-.85, .2), (-.35, .15), (.05, .19)):
        with p.moved((x, -.34, 1.575)): p.turn([(r, 0), (r * 1.03, .02, 1.3), (r, .3), (r * .5, .36, 1.4), (r * .45, .44, 1.2), (0, .45)], (RUSTY, OXIDE, IRON * 1.5)[int(r * 50) % 3], 10)
    for x, r in ((.55, .22), (.95, .15)):
        with p.wall((x, -.3, 1.58 + r)): n = 16; p.plate([(r * (1 if k % 4 < 2 else .82) * math.cos(a), r * (1 if k % 4 < 2 else .82) * math.sin(a)) for k, a in ((k, k / n * math.tau) for k in range(n))], .07, GOLD * .7); p.face(disc(r * .3, 8, 0, 0, .074), BLACK, False)
    with p.moved((-.6, -.34, .35)):
        for k in range(3): ring = disc(.27 - .02 * (k % 2), 10, z=.05 + k * .09); p.pipe(ring + ring[:2], .05, ROPE, 5)
    with p.moved((.5, -.34, .35), (0, 0, 8)): p.sweep(rect(.85, .5), [(0, 0), (0, .4), (-.03, .43, 1.4)], OLD * 1.3, cap=1.0); p.box((.12, .52, .05), (.2, 0, .43), IRON * 1.3)
    p.pipe([(1.0, -.67, 2.1), (1.0, -.76, 2.06), (1.0, -.76, 1.98)], .012, STEEL, 4); p.pipe([(-.2, -.69, 1.95), (-.2, -.7, 1.4)], .06, CREAM * .8, 6)
    return p.done(.35, .3)


def valves():
    """A bank of steam pipes with wheels and gauges, 3.2 wide, .8 deep, up to 4 m."""
    p = Part('valves')
    for x, r, y, t, top in ((-1.3, .2, -.45, RUSTY, 3.9), (-.6, .12, -.48, COPPER, 3.2), (.1, .16, -.46, IRON * 1.3, 3.9), (1.2, .2, -.45, RUSTY, 3.5)):
        p.pipe(curve([(x, y, 0), (x, y, 1.4), (x, y, top - .4), (x, y + .1, top - .1), (x, -.15, top), (x, .15, top)], 2), r, t, 8)
        for z in (.12, 2.5):
            with p.moved((x, y, z)): p.turn([(r, -.06, .7), (r * 1.45, -.055, .7), (r * 1.45, .055, 1.3), (r, .06, 1.4)], t * 1.1, 9)
    p.pipe([(-1.6, -.5, 1.4), (1.6, -.5, 1.4)], .15, IRON * 1.35, 9)
    for s in (-1, 1):
        with p.moved((s * 1.5, -.5, 1.4), (0, 90 * s, 0)): p.turn([(.2, 0, .7), (.2, .1, 1.2), (0, .13, 1.4)], IRON * 1.4, 10)
    with p.wall((0, -.6, 0)):
        for x, y, r, t in ((-1.3, 1.4, .3, RED), (.1, 1.4, .24, GOLD), (1.2, 1.4, .3, RED), (-.6, 2.0, .15, GOLD)): handwheel(p, x, y, r, 0, t, .15)
        for x, y, r, a in ((-.25, 2.0, .16, 40), (.65, 1.95, .19, 110)): p.pipe([(x, 1.5, .05), (x, y, .05)], .028, GOLD, 5); dial(p, x, y, r, a, .06, 12, 6, 'iron')
    p.mat = 'iron'
    for z in (.5, 2.9): p.box((3.0, .1, .1), (0, -.2, z), IRON * 1.2)
    return p.done(.4)


def tub():
    """A mine tub full of coal, 1.1 x 1.8."""
    rng.seed(54); p = Part('tub')
    ring = lambda w, l: rect(w, l)
    p.sweep(rect(.72, 1.3), [(0, .3, .5), (.06, .32, .8), (.12, .6), (.17, .95), (.2, .96, 1.4), (.2, 1.02, 1.6), (.14, 1.02, 1.2), (.1, .8, .4)], RUSTY, cap=False)
    for y in (-.45, .45):
        p.pipe([(-.44, y, .2), (.44, y, .2)], .035, STEEL, 6)
        for s in (-1, 1):
            with p.moved((s * .38 - .03, y, .2), (0, 90, 0)): p.turn([(0, 0), (.17, 0), (.2, .01, 1.3), (.2, .05), (.17, .06, 1.3), (0, .06)], IRON * 1.5, 12)
    p.box((.5, 1.6, .1), (0, 0, .28), IRON * 1.2)
    for s in (-1, 1):
        for q in (-.4, .05, .5):
            timber(p, (s * .44, q, .34), (s * .56, q, .98), .03, .08, IRON * 1.3, 1, False)
    with p.moved((0, .72, .82)):
        heap(p, 1.0, .8, .0, seed=1);
    r = random.Random(3); lumps(p, [(r.uniform(-.3, .3), -.58 + .145 * k, .9 + r.uniform(0, .1), r.uniform(.14, .21)) for k in range(9)] + [(.1, -.1, 1.08, .16), (-.12, .2, 1.06, .15)]); p.box((.86, 1.44, .04), (0, 0, .86), COAL, 'D')
    return p.done(.35, .28)


def spare():
    """An old wheel leaning on the wall, with a length of cable, 2.4 wide, .75 deep."""
    rng.seed(55); p = Part('spare')
    with p.moved((-.1, -.42, 1.2), (-78, 0, 0)), p.moved(rot=(180, 0, 0)): spoked(p, 1.18, .98, .16, 6, OXIDE * .8, 24, .22)
    with p.moved((.95, -.42, 0)):
        for k in range(4): ring = disc(.3 - .02 * (k % 2), 10, z=.05 + k * .095); p.pipe(ring + ring[:2], .05, ROPE * 1.1, 5)
    p.pipe(curve([(.9, -.1, .4), (.8, -.06, 1.5), (.85, -.05, 2.3), (.92, -.12, 2.36)], 2), .045, ROPE, 5)
    timber(p, (-1.15, -.55, .06), (.4, -.62, .06), .12, .12, OLD * 1.2, 1)
    return p.done(.35, .28)


def lamp():
    """Iron shade on a chain, 2.6 m below its hook, with a caged bulb."""
    p = Part('lamp'); p.pipe([(0, 0, 0), (0, 0, -2.2)], .02, IRON * 1.4, 4)
    with p.moved((0, 0, -2.6)):
        p.turn([(.42, 0, 1.4), (.41, .03, .9), (.33, .13), (.12, .23, 1.1), (.09, .3, 1.5), (.09, .4), (.02, .44, 1.3)], RUSTY * 1.2, 16); p.turn([(.12, .21), (.32, .11), (.4, .02)], CREAM, 16)
        p.mat = 'glow-lamp'; p.turn([(0, -.09), (.09, -.04), (.11, .05), (.06, .18)], STONE, 8); p.mat = 'iron'
        for k in range(3): a = k / 3 * PI; c, s = math.cos(a), math.sin(a); p.pipe([(r * c, r * s, z) for r, z in ((.3, .1), (.19, -.1), (0, -.17), (-.19, -.1), (-.3, .1))], .009, IRON, 3)
    return p.done(.3, .3, [((0, 0, -2.64), WARM, 1.2, .8)])


def spill():
    """Coal lost on the way, flat."""
    rng.seed(57); p = Part('spill'); p.crisp = 1
    for _ in range(16):
        a, r = rng.uniform(0, 6.3), rng.uniform(.05, .8); x, y, s = r * math.cos(a), r * .7 * math.sin(a), rng.uniform(.03, .07); n = 5; ring = [(x + s * rng.uniform(.7, 1.2) * math.cos(k / n * math.tau), y + s * math.sin(k / n * math.tau), .013) for k in range(n)]; top = (x, y, .013 + s * .5)
        for k in range(n): p.face([ring[k], ring[(k + 1) % n], (x, y, min(.03, .013 + s * .5))], COAL * rng.uniform(.8, 2.6), False)
    return p.done(.1, 1, dirt=0)


def cables():
    """The two cables from the drum under the roof, round a guide pulley and over the wheel to the cage; and the drive to the engine. Room coordinates (x, d, y)."""
    p = Part('cables'); top = DRUM_Y + 2.4; tone = ROPE * .9
    c, s = math.cos(AIM), math.sin(AIM); way = Vector((-s, c, 0))  # direction of the wheel's groove, away from the entrance
    hub = Vector((WHEEL[0], WHEEL[2], WHEEL[1])); turn_at = Vector((-4.6, 0, 0)); d1 = hub.y - (hub.x + 4.55) * way.y / way.x
    for k, (x0, off) in enumerate(((-4.05, .035), (-4.75, -.035))):
        side = Vector((way.y, -way.x, 0)) * off; crown = hub + Vector((0, 0, 1.13)) + side
        swag(p, (x0, DRUM_D, top), (-4.55 + off * 2, d1, 6.72 + off), .10, .042, tone, 9, 5)
        p.pipe([(-4.55 + off * 2, d1, 6.72 + off), crown], .042, tone, 6)
        p.pipe([crown + way * 1.13 * math.sin(a) + Vector((0, 0, 1.13 * (math.cos(a) - 1))) for a in (k_ / 6 * PI / 2 for k_ in range(7))] + [hub + way * 1.13 + side - Vector((0, 0, 1.55))], .042, tone, 6)
    with p.moved((-4.78, d1 - .05, 6.72)):  # guide pulley
        p.turn([(.06, -.1), (.34, -.09, .8), (.36, -.06, 1.3), (.27, 0, .6), (.36, .06, 1.3), (.34, .09, 1.5), (.06, .1, 1.2)], RUSTY * 1.2, 16); p.pipe([(0, 0, -.16), (0, 0, .5)], .05, STEEL, 6); p.box((.16, .5, .12), (0, 0, .42), IRON * 1.4)
    p.pipe([(-4.78, d1, 7.2), (-4.78, 24.0, 7.2)] if d1 < 24 else [(-4.78, 20, 7.2), (-4.78, d1, 7.2)], .07, IRON * 1.4, 5)
    x = DRUM_X + 1.98; far = 17.2
    for z0, z1 in ((DRUM_Y + .80, 4.3 + .92), (DRUM_Y - .80, 4.3 - .92)):
        for o in (-.045, .05): swag(p, (x + o, DRUM_D, z0), (x + o, far, z1), .05, .026, ROPE * 1.2, 7, 4)
    for s in (-1, 1): swag(p, (s * 10.6, 4, 5.1), (s * 10.5, 12, 5.1), .5, .035, BLACK * 3, 5); swag(p, (s * 10.5, 12, 5.1), (s * 10.5, 20, 5.1), .35, .035, BLACK * 3, 5)
    return p.done(.3, dirt=0)


# ---------------------------------------------------------------- the headframe, the shaft and the cage
F, TOP = .30, 3.2
def headframe():
    """Stands before the end wall: plated front with the way into the cage, legs, head beams, backstays. z = 0 is the end wall."""
    rng.seed(60); p = Part('headframe'); cold = lambda x, y: .9 + COLD * (.35 + 1.5 * max(0, (y - 4) / 4) ** .8) * max(.12, 1 - abs(x) / 3.6)
    with p.wall((0, 0, 0)):
        for s in (-1, 1):
            quad(p, *sorted((s * 1.1, s * 3)), 0, 4.2, F - .02, BLACK, False); plate_wall(p, *sorted((s * 1.36, s * 3)), .34, 4.16, F, IRON * 1.25, 1, 3)
            p.face([(s * 1.1, 0, -.02), (s * 1.1, 0, F), (s * 1.1, TOP, F), (s * 1.1, TOP, -.02)][::s], RUSTY * .5)
            p.face([(s * 1.1, 0, -.02), (s * 3.0, 0, -.02), (s * 3.0, 3.4, -.02), (s * 1.1, 3.4, -.02)][::-s], IRON * .4, False)      # back of the front
            p.face(mir([(1.1, 0, -.30), (3.35, 0, -.30), (3.35, 3.4, -.30), (1.1, 3.4, -.30)], s), IRON * .3, False)                    # pocket the gate slides into
            p.face(mir([(1.1, 0, -.305), (1.6, 0, -.305), (1.6, 3.4, -.305), (1.1, 3.4, -.305)], -s), IRON * .5, False)
            p.box((1.9, .32, .1), (s * 2.05, .16, F + .03), STONE, 'FD')
            timber(p, (s * 1.24, 0, F + .10), (s * 1.24, TOP + .1, F + .10), .26, .24, RUSTY * 1.5, 4)                                   # jambs
            rivets(p, [(s * 1.24, .3 + k * .42, F + .22) for k in range(8)], .035, STEEL)
            a, b = (s * 2.3, 0, .72), (s * 2.12, 7.9, .72); timber(p, a, b, .44, .44, TIMBER, 5)                                          # legs
            for t in (.03, .3, .52, .78): strap(p, a, b, t, .44, .44, IRON * 1.4)
            p.box((.62, .34, .56), (s * 2.3, .17, .70), IRON * 1.4, 'FD')
            timber(p, (s * 2.2, 4.75, .72), (-s * 1.9, 6.95, .72 if s > 0 else .6), .2, .2, TIMBER * .9, 4, False)                       # cross braces
            a, b = (s * 4.27, .14, 5.82), (s * 1.95, 7.3, 1.35); timber(p, a, b, .40, .40, TIMBER * .95, 5)                                   # backstays
            for t in (.06, .4, .75): strap(p, a, b, t, .40, .40, IRON * 1.4)
            p.box((.8, .12, .9), (s * 4.3, .06, 5.86), STONE * 1.2, 'F'); p.box((.6, .22, .66), (s * 4.27, .2, 5.84), IRON * 1.4, 'F')
            timber(p, (s * 1.95, 7.12, .5), (s * 1.95, 7.12, 3.4), .3, .3, TIMBER * .9, 4)
        p.face([(-1.1, TOP, -.02), (-1.1, TOP, F), (1.1, TOP, F), (1.1, TOP, -.02)][::-1], RUSTY * .4)
        quad(p, -1.36, 1.36, TOP, 4.2, F, BLACK, False)
        timber(p, (-1.42, TOP + .17, F + .12), (1.42, TOP + .17, F + .12), .28, .34, RUSTY * 1.5, 4); rivets(p, [(-1.2 + k * .3, TOP + .17, F + .26) for k in range(9)], .035, STEEL)
        timber(p, (-2.75, 4.22, .74), (2.75, 4.22, .74), .36, .42, TIMBER, 6); timber(p, (-2.6, 7.1, .74), (2.6, 7.1, .74), .34, .36, TIMBER, 5); timber(p, (-2.5, 7.12, 3.2), (2.5, 7.12, 3.2), .32, .32, TIMBER, 5)
        for x in (-2.2, 2.2): p.box((.5, .56, .05), (x, 4.22, .955), IRON * 1.4, 'D'); rivets(p, [(x + a, 4.22 + b, .98) for a in (-.17, .17) for b in (-.2, .2)], .04, STEEL)
        keyhole_plate(p, 0, 3.80, F + .02) if False else None
        # the shaft's own wall above the front, where the day reaches it
        quad(p, -3.02, 3.02, 4.1, 7.99, .2, BLACK, False); mine.rng.seed(17); rock(p, -3.02, 3.02, 4.15, 7.98, 22, 0, (.22, .22), (.46, .46), 1.9, cold)
        p.face([(-1.1, .014, F), (1.1, .014, F), (1.1, .014, -.32), (-1.1, .014, -.32)], IRON * 2)                                       # threshold
        p.face([(-3.3, .004, -.02), (3.3, .004, -.02), (3.3, .004, -.32), (-3.3, .004, -.32)], IRON * .3, False)
        p.box((1.42, 2.2, .06), (3.9, 1.72, .5), OLD * 1.2, 'D'); p.box((1.42, 2.2, .22), (3.9, 1.72, .37), OLD * .7, 'DT')               # back board of the fuse box
        for y in (.72, 2.72): p.box((1.5, .1, .05), (3.9, y, .53), IRON * 1.3, 'D')
        # signal wire, bell and the hotel's plate
        with p.moved((-1.75, 3.0, F + .08), (0, 0, 0)):
            p.sweep(rect(.42, .3), [(0, 0), (0, .03, 1.2), (-.03, .045, 1.6), (-.05, .02, .8)], GOLD, cap=.9)
    for s in (-1, 1): lantern(p, s * 1.72, -.62, 2.95, 1.5); p.pipe([(s * 1.72, -.3, 3.0), (s * 1.72, -.62, 3.02), (s * 1.72, -.62, 2.93)], .02, IRON * 1.4, 4)
    return p.done(.45, .28, [((s * 1.72, -.85, 2.7), WARM, .9, 1.7) for s in (-1, 1)] + [((0, -2.0, 6.6), COLD, .9, 3.6), ((0, -1.6, 2.0), COLD, .35, 3.0)], .7)


def shaft():
    """The way up behind the end wall, 14.6 m high: seen through the gate and during the ride. Lighter and bluer toward the top."""
    rng.seed(61); p = Part('shaft'); top = 14.6; r = random.Random(4)
    day = lambda y: .55 + np.array([1.0, 1.12, 1.3]) * (.2 + 2.1 * (y / top) ** 1.6); tone = lambda x, y: mine.bedded(x, y, s=1.0, high=12) * r.uniform(.7, 1.25) * day(y)
    with p.wall((0, 0, 0)):
        def face_(x0, x1, y0, y1, nx, ny, put_):
            pts = [[put_(x0 + (x1 - x0) * i / nx + (r.uniform(-.09, .09) if 0 < i < nx else 0), y0 + (y1 - y0) * j / ny + (r.uniform(-.1, .1) if 0 < j < ny else 0), r.uniform(-.03, .06) if 0 < i < nx and 0 < j < ny else 0) for i in range(nx + 1)] for j in range(ny + 1)]
            p.crisp = 1
            for j in range(ny):
                for i in range(nx):
                    a, b, c, d = pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]; t = tone(x0 + i * .4, y0 + (y1 - y0) * j / ny)
                    p.face((a, b, c, d), [t * r.uniform(.55, 1.3) for _ in range(4)], False)
            p.crisp = 0
        face_(-1.56, 1.56, 0, top, 4, 12, lambda x, y, z: (x, y, -2.66 + z * .5))
        for s in (-1, 1):
            face_(-2.7, -.31, 0, 3.42, 2, 4, lambda z_, y, z, s=s: (s * (1.56 - z * .5), y, z_ if s > 0 else -3.01 - z_)); face_(-2.7, .16, 3.42, top, 3, 10, lambda z_, y, z, s=s: (s * (1.56 - z * .5), y, z_ if s > 0 else -2.54 - z_))
            p.face([(s * 1.14, 3.41, -.02), (s * 3.35, 3.41, -.02), (s * 3.35, 3.41, -.30), (s * 1.14, 3.41, -.30)][::-s], BLACK, False)
        face_(-1.56, 1.56, TOP + .02, top, 4, 10, lambda x, y, z: (-x, y, .16 - max(0, z)))
        for y in [4.6 + 2 * k for k in range(5)]:  # timber sets
            t = TIMBER * day(y)
            for a, b, w in (((-1.5, y, .09), (1.5, y, .09), .14), ((-1.5, y, -2.62), (1.5, y, -2.62), .1), ((-1.47, y, .1), (-1.47, y, -2.6), .16), ((1.47, y, .1), (1.47, y, -2.6), .16)): timber(p, a, b, w, w, t, 1, False)
        for s in (-1, 1): timber(p, (s * 1.47, 0, -1.4), (s * 1.47, top, -1.4), .1, .14, OLD * 1.2, 4, False)
        p.mat = 'glow-day'; p.face([(-1.6, top, -2.7), (1.6, top, -2.7), (1.6, top, .2), (-1.6, top, .2)], STONE, False); p.mat = 'iron'
        p.face([(-1.6, -.0, 0), (1.6, 0, 0), (1.6, 0, -2.7), (-1.6, 0, -2.7)], BLACK, False)
    return p.done(.3, .4, dirt=.4)


def lift():
    """The hoist cage: the hotel lift's inside measures (floor 2.56 x 2.23 at .012, 3.3 high, way in 2.2 x 3.2), open bars all round, rope above."""
    rng.seed(100); p = Part('lift'); z0, z1, cw, ch = -.32, -2.55, 1.28, 3.3
    with p.wall((0, 0, 0)):
        for i in range(3):
            for j in range(2): t = IRON * rng.uniform(1.1, 1.6); a, b = -cw + i * 2 * cw / 3, z1 + j * (z0 - z1) / 2; w, h = 2 * cw / 3, (z0 - z1) / 2; p.face([(a + .01, .012, b + h - .01), (a + w - .01, .012, b + h - .01), (a + w - .01, .012, b + .01), (a + .01, .012, b + .01)], [t * rng.uniform(.7, 1.2) for _ in range(4)], False)
        p.face([(-cw, .006, z0), (cw, .006, z0), (cw, .006, z1), (-cw, .006, z1)], BLACK, False)
        m = [(-.62, -.62), (.66, -.6), (.6, -2.2), (-.66, -2.24)]  # a scrap of the hotel's carpet
        p.face([(x, .020, z) for x, z in m], VELVET * .8, False); p.face([(x * .82, .022, -1.4 + (z + 1.4) * .82) for x, z in m], GOLD * .55, False); p.face([(x * .76, .024, -1.4 + (z + 1.4) * .77) for x, z in m], VELVET * .75, False)
        for s in (-1, 1):
            for z in (z0 - .07, z1 + .05):
                p.box((.11, ch, .11), (s * (cw - .02), ch / 2, z), RUSTY * 1.4, 'F')
                rivets(p, [(s * (cw - .02), .3 + k * .45, z + .055) for k in range(7)], .022, STEEL)
            for y, h in ((.1, .2), (1.05, .09), (2.1, .09), (3.2, .14)): p.box((.05, h, z0 - z1 - .1), (s * (cw - .01), y, (z0 + z1) / 2), RUSTY * 1.25, 'TD')
            for k in range(1, 9): z = z1 + k * (z0 - z1) / 9; p.pipe([(s * (cw - .02), .2, z), (s * (cw - .02), 3.15, z)], .016, IRON * 1.9, 4)
            p.pipe([(s * (cw - .09), 1.05, z0 - .3), (s * (cw - .09), 1.05, z1 + .25)], .025, GOLD, 6)
        for y, h in ((.12, .24), (1.05, .09), (2.1, .09), (3.2, .14)): p.box((2 * cw - .1, h, .05), (0, y, z1 + .03), RUSTY * 1.25, 'LR')
        for k in range(1, 12): x = -cw + k * 2 * cw / 12; p.pipe([(x, .2, z1 + .03), (x, 3.15, z1 + .03)], .016, IRON * 1.9, 4)
        p.box((2 * cw - .1, .16, .07), (0, ch - .06, z0 - .03), RUSTY * 1.4, 'LR')
        for k in range(1, 8): x = -cw + k * 2 * cw / 8; p.box((.05, .05, z0 - z1 - .1), (x, ch - .03, (z0 + z1) / 2), IRON * 1.7, 'TD')   # open roof
        for s in (-1, 1): p.box((.14, .16, z0 - z1), (s * .5, ch + .08, (z0 + z1) / 2), RUSTY * 1.4, '')
        p.box((1.2, .2, .2), (0, ch + .22, (z0 + z1) / 2), IRON * 1.7); c = (z0 + z1) / 2
        for s in (-1, 1):
            for z in (z0 - .1, z1 + .1): p.pipe([(s * (cw - .1), ch, z), (0, 4.75, c)], .028, STEEL, 5)
        with p.moved((0, 4.62, c), (-90, 0, 0)): p.turn([(.05, 0), (.13, .05, 1.2), (.15, .2), (.08, .34, 1.4), (.045, .36)], GOLD, 10)
        for x in (-.045, .045): p.pipe([(x, 4.9, c), (x, 14.55, c)], .035, ROPE * 1.2, 6)
        with p.moved((cw - .06, 1.45, -.8), (0, -90, 0)):  # bell push and lever
            p.box((.34, .5, .05), (0, 0, .02), GOLD, 'D'); p.pipe([(0, -.12, .05), (.03, .02, .22)], .02, STEEL, 5); p.turn([(.05, .05), (.045, .08, 1.4), (0, .09)], RED, 8)
            with p.moved((.03, .02, .22)): p.turn([(0, -.04), (.045, 0, 1.3), (0, .05, 1.4)], RED * 1.3, 7)
    lantern(p, -.95, 2.25, 3.1, 1.6)
    body = p.done(.4, .3, [((-.95, 2.1, 2.7), WARM, 1.6, 2.8), ((0, 1.4, 4.6), COLD, 1.2, 3.4)], .6)

    g = Part('gate_mesh'); x0, x1, z = -1.08, 1.12, -.12
    with g.wall((0, 0, 0)):
        for x in (x0 + .035, x1 - .035): g.box((.07, 3.13, .09), (x, 1.605, z), RUSTY * 1.6, 'F')
        for y, h in ((.08, .1), (.95, .08), (1.6, .08), (2.3, .08), (3.13, .1)): g.box((x1 - x0 - .14, h, .06), ((x0 + x1) / 2, y, z), RUSTY * 1.5, 'LR')
        n = 11; step = (x1 - x0 - .14) / n
        for k in range(1, n): g.box((.032, 3.04, .032), (x0 + .07 + k * step, 1.61, z - .02), IRON * 2.0, 'FB')
        for u, v, q in (((x0 + .07, .13), (x1 - .07, .91), .036), ((x0 + .07, 3.08), (x1 - .07, 2.34), .036), ((x0 + .07, .91), (x1 - .07, .13), .044), ((x0 + .07, 2.34), (x1 - .07, 3.08), .044)):  # flat braces
            t = (Vector(v) - Vector(u)).normalized(); o = Vector((-t.y, t.x)) * .035; f = [(u[0] - o.x, u[1] - o.y, z + q), (v[0] - o.x, v[1] - o.y, z + q), (v[0] + o.x, v[1] + o.y, z + q), (u[0] + o.x, u[1] + o.y, z + q)]
            g.face(f, RUSTY * 1.9, False); g.face([(i, j, z - q - .02) for i, j, _ in reversed(f)], RUSTY * 1.3, False)
        for y in (.52, 2.7): rivets(g, [((x0 + x1) / 2, y, z + .044)], .05, STEEL)
        for y in (.08, .95, 1.6, 2.3, 3.13): rivets(g, [(x0 + .07 + k * step, y, z + .03) for k in range(1, n, 2)], .024, STEEL)
        with g.moved(((x0 + x1) / 2, 1.62, z + .03)):
            shield = [(a * 1.5, b * 1.5) for a, b in ((0, -.19), (.1, -.11), (.14, .04), (.09, .15), (0, .18), (-.09, .15), (-.14, .04), (-.1, -.11))]
            g.sweep(shield, [(0, 0), (0, .03, 1.2), (-.03, .05, 1.6), (-.045, .035, .8)], GOLD * 1.2, cap=.9)
            hole = [(.05 * math.cos(a), .045 + .05 * math.sin(a)) for a in (math.radians(k) for k in range(-60, 241, 50))] + [(-.05, -.13), (.05, -.13)]; g.face([(a, b, .039) for a, b in hole], BLACK * .4, False)
    return body, g.done(.25, .45, [((0, 1.4, 2.4), WARM, .4, 2.6), ((0, -1.2, 3.4), COLD, .5, 3.0)], .5)


# ---------------------------------------------------------------- the plan
FOOT = {'drum': [(-2.15, 2.15, -3.5, 3.5)], 'engine': [(-1.85, 1.85, -2.2, 2.2)], 'boiler': [(-1.75, 1.75, -3.65, 3.65)], 'stand': [(-2.1, 2.1, -1.9, 1.9)], 'bunker': [(-1.65, 1.65, 0, 1.35)], 'rack': [(-1.22, 1.22, 0, .72)],
        'valves': [(-1.65, 1.65, 0, .85)], 'tub': [(-.6, .6, -.85, .85)], 'spare': [(-1.35, 1.35, 0, .8)]}


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn); spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)}
        (moving if extra else placed).append({**spot, **(extra or {})})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)])
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})
    def block(x0, x1, d0, d1): solid.append({'minX': x0, 'maxX': x1, 'minZ': -d1, 'maxZ': -d0})

    for k in range(7):
        d = 2 + 4 * k
        put('wall_a' if k % 2 else 'wall_b', 11, d, -90); put('wall_b' if k % 2 else 'wall_a', -11, d, 90)
        put('track' if k < 6 else 'landing', 0, d); put('slabs', 6.65, d, 180 * (k % 2)); put('slabs', -6.65, d, 180 * ((k + 1) % 2)); put('roof' if k < 6 else 'roof_shaft', 0, d, 180 * (k % 2) if k < 6 else 0)
        if k: put('truss', 0, 4 * k)
    for x in (-9, -5, 5, 9): put('wall_a' if abs(x) == 9 else 'wall_b', x, 0, 180); put('wall_a' if abs(x) == 9 else 'wall_b', x, 28, 0)
    put('gatewall', 0, 0, 180); put('headframe', 0, 28); put('daylight', 0, 25.55)
    block(-11, -10.5, 0, 28); block(10.5, 11, 0, 28)
    for s in (-1, 1): block(*sorted((s * 1.62, s * 10.5)), 0, .5); block(*sorted((s * 3.0, s * 10.5)), 27.5, 28); block(*sorted((s * 1.1, s * 3.0)), 27.0, 28); block(*sorted((s * 3.4, s * 4.75)), 21.65, 23.75)
    # The machine: drum and engine on the left, boiler and driver on the right.
    put('drum', DRUM_X, DRUM_D, 0, 0, {'node': 'wheel', 'axis': 'x', 'speed': -.32}); put('engine', DRUM_X, 17.2)
    put('governor', DRUM_X - .05, 16.35, 0, 3.78, {'node': 'balls', 'axis': 'y', 'speed': 2.2})
    put('sheave', WHEEL[0], WHEEL[2], math.degrees(AIM), WHEEL[1], {'node': 'pulley', 'axis': 'x', 'speed': -.68})
    put('boiler', 4.75, 9.1); put('stand', 4.65, 17.4, -90); put('brake', 3.25, 17.2, -90, .2, {'node': 'lever', 'axis': 'x', 'speed': .7, 'swing': .025})
    put('cables', 0, 0)
    # Along the walls.
    put('valves', -10.48, 3.4, 90); put('bunker', -10.48, 8.2, 90); put('spare', -10.48, 12.4, 90); put('rack', -10.48, 20.3, 90)
    put('valves', 10.48, 9.6, -90); put('bunker', 10.48, 13.9, -90); put('rack', 10.48, 22.4, -90); put('spare', 10.48, 25.6, -90)
    put('rack', -4.6, .5, 180); put('spare', 4.7, .5, 180); put('valves', 7.4, 27.5, 0); put('bunker', -5.6, 27.5, 0); put('tub', -9.4, 26.3, 12); put('tub', 9.5, 1.6, 90)
    for x, d in ((-2.6, 4), (2.6, 8), (-7.9, 8), (2.6, 16), (-7.9, 20), (7.9, 12), (7.9, 24)): put('lamp', x, d, 0, 7.06)
    for x, d, turn in ((-1.2, 6.2, 40), (7.6, 15.0, 200), (-8.0, 13.6, 90), (-3.4, 13.8, 10), (6.4, 3.4, 130), (1.6, 14.0, 220)): put('oil', x, d, turn)
    for x, d, turn in ((-8.6, 9.6, 0), (8.6, 12.4, 90), (4.6, 4.2, 30), (-5.6, 25.4, 200), (1.4, 10.6, 70), (-8.6, 24.9, 300), (8.4, 2.6, 160)): put('spill', x, d, turn)

    wardrobes = [{'x': -9.82, 'z': -16.05, 'rotY': 1.5708}, {'x': 9.82, 'z': -18.95, 'rotY': -1.5708}]
    dressers = [{'x': 9.94, 'z': -5.0, 'rotY': -1.5708}, {'x': -9.94, 'z': -23.3, 'rotY': 1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r, **({'spark': True} if sp else {})} for x, d, y, c, i, r, sp in (
        (.2, 25.4, 6.3, '#a9d0ff', 2.8, 18, 0), (0, 28.7, 4.8, '#8fbcff', 1.7, 12, 0), (4.75, 3.5, 1.95, '#ff5a1c', 1.35, 13, 0), (-2.6, 4.0, 4.4, '#ffb466', 1.05, 13, 0),
        (3.6, 16.4, 3.5, '#ffb05a', 1.5, 12, 0), (-7.9, 8.0, 4.4, '#ffa04c', 1.15, 13, 0), (-7.9, 20.0, 4.4, '#ffa850', 1.2, 12, 1), (7.9, 12.0, 4.4, '#ffb060', 1.15, 12, 1))]
    fuse_box = {'x': 3.9, 'y': .85, 'z': -27.42, 'rotY': 0, 'half': .68, 'deep': .36}
    fuses = [{'x': x, 'z': -d} for x, d in ((-8.8, 1.9), (-8.6, 10.4), (-4.6, 13.9), (-8.4, 18.3), (-3.0, 20.6), (-7.9, 25.6), (7.6, 1.8), (8.6, 11.7), (4.7, 14.0), (8.3, 20.8), (8.9, 27.0 - .9))]
    patrol = [{'x': x, 'z': -d} for x, d in ((0, 4.4), (0, 14.0), (0, 24.9), (7.9, 25.0), (7.9, 14.0), (7.9, 3.6), (0, 4.0), (-7.9, 4.0), (-7.95, 13.9), (-7.7, 24.9), (0, 24.7), (0, 14.4))]
    everything = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'lift': {'x': 0, 'y': 0, 'z': -L, 'rotY': 0}, 'fuseBox': fuse_box, 'fuseSpots': fuses, 'patrol': patrol, 'moving': moving, 'colliders': solid,
              'wardrobes': wardrobes, 'dressers': dressers, 'lights': lights}
    return layout, everything


# ---------------------------------------------------------------- checks
def check_play(layout, boxes):
    """Fuses, patrol and the place before the fuse box, on top of exit_room.check_plan."""
    f = layout['fuseBox']; box_ = {'minX': f['x'] - f['half'], 'maxX': f['x'] + f['half'], 'minZ': f['z'], 'maxZ': f['z'] + f['deep']}
    boxes = boxes + [box_]; room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    near = lambda x, z: bool(seen[lib.cell(x, z)[0] - 1:lib.cell(x, z)[0] + 2, lib.cell(x, z)[1] - 1:lib.cell(x, z)[1] + 2].any())
    spots = layout['fuseSpots']; clear = [round(float(clearance(s['x'], s['z'], boxes)), 2) for s in spots]; gaps = min(math.dist((a['x'], a['z']), (b['x'], b['z'])) for i, a in enumerate(spots) for b in spots[i + 1:])
    left, right = sum(s['x'] < 0 for s in spots), sum(s['x'] > 0 for s in spots)
    must(len(spots) == 11 and left >= 5 and right >= 5 and min(clear) >= .4 and all(near(s['x'], s['z']) for s in spots), 'fuse spots')
    print('CHECK fuses:', len(spots), 'spots', left, 'left', right, 'right, clearances', clear, 'closest pair', round(gaps, 2), 'all reached', all(near(s['x'], s['z']) for s in spots))
    way = [(q['x'], q['z']) for q in layout['patrol']]; lows = [round(line_clear(a, b, boxes), 3) for a, b in zip(way, way[1:] + way[:1])]
    must(len(way) == 12 and min(lows) >= .95, f'patrol {lows}'); print('CHECK patrol:', len(way), 'points, clear on both sides', lows, 'length', round(sum(math.dist(a, b) for a, b in zip(way, way[1:] + way[:1])), 1))
    zone = [b for b in boxes[:-1] if min(b['maxX'], f['x'] + f['half']) - max(b['minX'], f['x'] - f['half']) > .001 and min(b['maxZ'], f['z'] + f['deep'] + 2) - max(b['minZ'], f['z']) > .001]
    must(not zone and near(f['x'], f['z'] + f['deep'] + .7), 'fuse box zone'); print('CHECK 2 m before the fuse box:', zone or 'free')


HINGE = {'drum': (0, 0, DRUM_Y), 'sheave': (0, 0, 0), 'governor': (0, 0, 1.0), 'brake': (0, 0, .3)}
def check_world(layout, by_name, gate, parts):
    names, pts, tris, owner, count, outside = [], [], [], [], 0, []
    spots = layout['placements'] + layout['moving'] + [{'piece': 'lift', **layout['lift']}]
    def put(name, mesh, m):
        nonlocal count
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ np.array(m)[:3, :3].T + np.array(m)[:3, 3]
        g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, high = g.min(0), g.max(0); deep, tall = (-30.73, 14.61) if name in ('lift', 'headframe') else (-28.001, 8.001)
        if low[0] < -11.01 or high[0] > 11.01 or low[2] < deep or high[2] > .01 or low[1] < -.02 or high[1] > tall: outside.append((name, low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner.extend([name] * (len(t) // 3)); count += len(q)
    for s in spots:
        if s['piece'] == 'daylight': continue
        put(s['piece'], by_name[s['piece']].data, spin(s))
        if s['piece'] in parts: put(s['piece'], parts[s['piece']].data, spin(s) @ Matrix.Translation(HINGE[s['piece']]))
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside or 'none')
    P, T = np.concatenate(pts), np.concatenate(tris); own = np.array(owner); corner = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)[T]; lo, hi = corner.min(1), corner.max(1)
    within = lambda x0, x1, y0, y1, z0, z1: sorted(set(own[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance 3.6 x 4 m': within(-1.8, 1.8, .035, 4.1, -4, -.42), 'lift 3.6 x 4 m': within(-1.8, 1.8, .035, 4.1, -26.99, -23), 'casing': within(-1.6, 1.6, .035, 4.1, -3, -.27), 'door opening': within(-1.19, 1.19, .035, 3.49, -.24, 1), 'way into the cage': within(-1.08, 1.08, .035, 3.18, -28.0, -26),
             'inside the cage (.5 m round the rider)': within(-.5, .5, .06, 3.1, -29.65, -28.65), 'fuse box': within(3.23, 4.57, .86, 2.59, -27.41, -25.1)}
    must(not any(zones.values()), f'zones {({k: v for k, v in zones.items() if v})}'); print('CHECK free zones:', {k: v or 'free' for k, v in zones.items()})
    print('CHECK Rush line |x| < 1.5, y .3 to 3.4, d 1 to 26.9:', within(-1.5, 1.5, .3, 3.4, -26.9, -1) or 'free')
    print('CHECK floor: highest', {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('track', 'slabs', 'landing', 'oil', 'spill')})
    tree = BVHTree.FromPolygons(P.tolist(), T.tolist()); k = 4000; golden = PI * (3 - math.sqrt(5)); leaks, wrong = [], {}
    for at in ((0, 2, 1.7), (0, 14, 1.7), (0, 26.4, 1.7), (7.9, 3.4, 1.7), (-8, 11, 1.7), (7.9, 20, 1.7), (-8, 25, 1.7), (4.7, 14, 1.7), (0, 29.15, 1.7), (0, 29.15, 6.5)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, dist = tree.ray_cast(Vector(at), d)
            if hit is None:
                back = -at[1] / d.y if d.y < 0 else 0; x, h = at[0] + d.x * back, at[2] + d.z * back
                if not (d.y < 0 and abs(x) < 1.3 and h < 3.6): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(own[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    must(len(leaks) < 6, f'{len(leaks)} holes in the shell'); print('CHECK holes:', len(leaks), 'of', k * 10, 'rays', leaks[:4], '| backs of faces met:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none')
    g = np.array([v.co for v in gate.data.vertices]); x0, x1, y0, y1 = g[:, 0].min(), g[:, 0].max(), g[:, 2].min(), g[:, 2].max()
    print(f'CHECK gate: closed x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f} over an opening -1.1..1.1 x 0..3.2; open (+2.1) it starts at x {x0 + 2.1:.2f}')
    short = lambda mesh: [tuple(f.vertices) for f in mesh.polygons if max(mesh.vertices[i].co.z for i in f.vertices) < 6]  # without the long rope
    cage = lambda up: BVHTree.FromPolygons([v.co + Vector((0, 0, up)) for v in by_name['lift'].data.vertices], short(by_name['lift'].data)); shape = lambda mesh, m: BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons]); still = [(n, shape(by_name[n].data, Matrix())) for n in ('lift', 'headframe')]
    bumps = {n: [round(k * .1, 1) for k in range(22) if shape(gate.data, Matrix.Translation((k * .1, 0, 0))).overlap(t)] for n, t in still}; bumps = {n: v for n, v in bumps.items() if v}
    ride = {n: [round(k * .37, 2) for k in range(1, 23) if cage(k * .37).overlap(t) or shape(gate.data, Matrix.Translation((0, 0, k * .37))).overlap(t)] for n, t in still[1:]}; ride = {n: v for n, v in ride.items() if v}
    must(not bumps and x0 + 2.1 > 1.0, f'gate {bumps}'); print('CHECK gate touches while sliding:', bumps or 'nothing', '| cage touches on its way up:', ride or 'nothing')
    for s in layout['moving']:
        axis = {'x': 'X', 'y': 'Z', 'z': 'Y'}[s['axis']]; body = spin(s) @ Matrix.Translation(HINGE[s['piece']]); hits = set(); mesh = parts[s['piece']].data
        around = [(o['piece'], shape(by_name[o['piece']].data, spin(o))) for o in layout['placements'] + layout['moving'] if math.hypot(o['x'] - s['x'], o['z'] - s['z']) < 6 or o['piece'] in ('cables', 'headframe', 'truss')]
        for k in range(24): t = shape(mesh, body @ Matrix.Rotation(s['swing'] * math.sin(k) if 'swing' in s else k / 24 * math.tau, 4, axis)); hits |= {n for n, q in around if n != 'daylight' and t.overlap(q)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing')


def pack(path_):
    """Stores the colours of a GLB in one byte each, which the format allows and which saves a tenth of the file."""
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size])
    data, views = raw[28 + size:], head['bufferViews']; blocks = [data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in views]
    for i in {q['attributes']['COLOR_0'] for m in head['meshes'] for q in m['primitives']}:
        a = head['accessors'][i]; assert a['componentType'] == 5123 and a['type'] == 'VEC4' and not a.get('byteOffset')
        blocks[a['bufferView']] = np.round(np.frombuffer(blocks[a['bufferView']], '<u2') / 257).astype('u1').tobytes(); a['componentType'] = 5121
    out = b''
    for v, b in zip(views, blocks): v['byteOffset'], v['byteLength'] = len(out), len(b); out += b + b'\0' * (-len(b) % 4)
    head['buffers'][0]['byteLength'] = len(out); body = json.dumps(head, separators=(',', ':')).encode(); body += b' ' * (-len(body) % 4)
    open(path_, 'wb').write(raw[:8] + struct.pack('<II', 28 + len(body) + len(out), len(body)) + raw[16:20] + body + struct.pack('<I', len(out)) + raw[24 + size:28 + size] + out)


def main():
    start(200); layout, boxes = plan(); check_plan(layout, boxes); check_play(layout, boxes)
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); white = '#ffffff'
    lib.MATS = {'iron': material('iron', white, .56, .12), 'oil': material('oil', white, .1, .2), 'brass': material('iron', white, .56, .12), 'glow-lamp': material('glow-lamp', '#ffd08a', .5, emit='#ffc26c'), 'glow-fire': material('glow-fire', '#3c0e02', .5, emit='#c23203'),
                'glow-day': material('glow-day', '#cfe2ff', .5, emit='#b8d6ff'), 'glow-shaft': material('glow-shaft', '#b4d2f6', 1, emit='#7ea6da')}
    haze = lib.MATS['glow-shaft']; haze.use_backface_culling = True;  # seen from the entrance only: whoever stands at the gate must see who is coming
    haze.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .14; haze.surface_render_method = 'BLENDED'
    pieces = [f() for f in (lambda: wall('wall_a', 'arch', 1), lambda: wall('wall_b', 'plate', 2), gatewall, lambda: roof('roof'), lambda: roof('roof_shaft', True), truss, track, slabs, landing, light, engine, boiler, stand, bunker, rack, valves, tub, spare, lamp, oil, spill, cables, lambda: join([headframe(), shaft()], 'headframe'))]
    body, gate = lift(); pieces.append(body); parts = {}
    for f, node in ((drum, 'wheel'), (sheave, 'pulley'), (governor, 'balls'), (brake, 'lever')):
        still, mesh = f(); pieces.append(still); parts[still.name] = mesh; empty = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(empty); empty.parent, empty.location, mesh.parent = still, HINGE[still.name], empty
    empty = bpy.data.objects.new('gate', None); bpy.context.scene.collection.objects.link(empty); empty.parent, gate.parent = body, empty
    bpy.context.view_layer.update(); out = os.path.join(DRAFT, 'winder.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False); pack(out)
    by_name = {o.name: o for o in pieces}; used = [s['piece'] for s in layout['placements'] + layout['moving']] + ['lift']; total = calls = 0; child = {**parts, 'lift': gate}
    for obj in pieces:
        n = used.count(obj.name); c = len(obj.data.materials); t = sum(len(f.vertices) - 2 for f in obj.data.polygons); v = len(obj.data.vertices); note = ''
        if obj.name in child: m = child[obj.name].data; u = sum(len(f.vertices) - 2 for f in m.polygons); note = f' ({u} of them in {child[obj.name].parent.name})'; t += u; c += len(m.materials); v += len(m.vertices)
        total += n * t; calls += c; print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {v} corners, {"+".join(m.name for m in obj.data.materials)}{note}')
    size = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {size:.3f} MB, {len(pieces)} pieces')
    must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(size < 1.2, f'{size:.2f} MB')
    check_file(out, layout, by_name); check_world(layout, by_name, gate, parts)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(map(str, BAD)) if BAD else 'valid: both files installed')
    with open(os.path.join(DRAFT, 'winder-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    if not BAD:
        for name in ('winder.glb', 'winder-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    keep = set()
    for i, s in enumerate(layout['placements'] + layout['moving'] + [{'piece': 'lift', **layout['lift']}]):  # the whole room, placed, to open in Blender
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj); keep.add(obj.name)
        if s['piece'] in child: part = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", child[s['piece']].data); part.matrix_world = spin(s) @ Matrix.Translation(HINGE.get(s['piece'], (0, 0, 0))); bpy.context.scene.collection.objects.link(part); keep.add(part.name)
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'winder.blend'), compress=True)


if __name__ == '__main__':
    main()
