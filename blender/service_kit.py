"""Kit of parts for the hotel's service corridors: the ways behind the scenes that guests are not meant to see.

    blender --background --factory-startup --threads 4 --python blender/service_kit.py

Writes src/assets/rooms/service.glb, checks it, assembles a corridor of 6.5 x 20 m in scenes/service-corridor.blend and takes
the pictures. SHOTS=entrance,middle picks pictures (names in SHOTS_, SHOTS=none for none). Original designs.

Same conventions as hall_kit.py, whose builder is used here: GAME axes, x right, y up, z out of the wall into the room, every
piece modelled where it belongs above the floor. The modular parts stand in for those of the grand halls, one for one:
tiles / tiles_broken for wainscot, downpipe for pilaster, pipes for cornice, duct for beam, slab for coffer, staffdoor_a / _b for
the guest doors.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hall_kit as hall
from hall_kit import *
import laundry_room as wash

GLB = hall.GLB = os.path.join(ROOT, 'src', 'assets', 'rooms', 'service.glb')
TILE, OLD, GREEN, DEEP = rgb('#c3b893'), rgb('#a08a55'), rgb('#24583f'), rgb('#143528')
GROUT, CLAY, BRICK, MORTAR, WHITE = rgb('#3a342b'), rgb('#94553a'), rgb('#6a3a2b'), rgb('#2c2823'), rgb('#a29a83')
STEEL, RUST, COPPER, LAG, ZINC = rgb('#46504b'), rgb('#6a3a20'), rgb('#7c4c36'), rgb('#9a8f70'), rgb('#858a86')
PAINT, OAK, PINE, HIDE, SHEET, BLUE = rgb('#43594c'), rgb('#5c3e2c'), rgb('#86643f'), rgb('#472a1a'), rgb('#b9b7a8'), rgb('#6b8791')
SPAN = 10.5 / 6.5   # what hangs across the ceiling is squeezed to the corridor's width, so details along x are drawn this much longer


# ---------------------------------------------------------------- small helpers
def disc(r, n=10, x=0, y=0, z=0, squash=1.0): return [(x + r * math.cos(a), y + r * squash * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]


def bolt(p, at, rot, r, tone, long=1.0):
    """A rivet head: four faces round a point."""
    with p.moved(at, rot):
        a = p.add([(-r * long, -r, 0), (r * long, -r, 0), (r * long, r, 0), (-r * long, r, 0), (0, 0, r * .8)], [tone * s for s in (.7, .7, 1.1, 1.1, 1.7)], False)
        for k in range(4): p.tie((a + k, a + (k + 1) % 4, a + 4))
UP, DOWN, SIDE, BACK = (-90, 0, 0), (90, 0, 0), (0, 90, 0), (0, 180, 0)


def sleeve(p, at, rot, r, long, tone, sides=7, fat_=1.4):
    with p.moved(at, rot): p.turn([(r, -long / 2, .6), (r * fat_, -long / 2 + .006, .9), (r * fat_, long / 2 - .006, 1.4), (r, long / 2, 1.1)], tone, sides)


def wheel(p, at, rot, r, tone=RED, stem=.10, n=8):
    with p.moved(at, rot):
        ring = [(r * math.cos(a), r * math.sin(a), stem) for a in (k / n * math.tau for k in range(n))]
        p.pipe(ring + ring[:2], r * .14, tone * 1.1, 3)
        for k in range(3): a = k * PI / 3 + .3; p.pipe([(-r * math.cos(a), -r * math.sin(a), stem), (r * math.cos(a), r * math.sin(a), stem)], r * .08, tone * .8, 3)
        p.turn([(r * .15, 0), (r * .15, stem + .01, 1.3), (0, stem + .03, 1.5)], ZINC, 5)


def gauge(p, at, r, needle, rot=(0, 0, 0)):
    old = p.mat
    with p.moved(at, rot):
        p.mat = 'brass'; p.turn([(r * 1.12, 0), (r * 1.18, r * .4, 1.0), (r * 1.04, r * .55, 1.7), (r * .95, r * .34, .6)], GOLD, 10)
        p.mat = 'walnut'; p.face(disc(r * .97, 10, 0, 0, r * .36), CREAM * 1.5, False)
        for k in range(6):
            a = math.radians(215 - k * 50); c, s, w = math.cos(a), math.sin(a), r * (.05 if k < 4 else .09)
            p.face([(c * r * .62 + s * w, s * r * .62 - c * w, r * .38), (c * r * .88 + s * w, s * r * .88 - c * w, r * .38), (c * r * .88 - s * w, s * r * .88 + c * w, r * .38), (c * r * .62 - s * w, s * r * .62 + c * w, r * .38)], BLACK if k < 4 else RED * 1.4, False)
        a = math.radians(needle); c, s, w = math.cos(a), math.sin(a), r * .08
        p.face([(-c * r * .2 + s * w, -s * r * .2 - c * w, r * .42), (c * r * .76, s * r * .76, r * .42), (-c * r * .2 - s * w, -s * r * .2 + c * w, r * .42)], BLACK, False)
    p.mat = old


STROKES = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgecd', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd'}
def number(p, text, x, y, z, h, tone):
    """Painted figures, a few strokes each; centred on x, y."""
    w, t = h * .5, h * .085; step = w * 1.5; x -= step * (len(text) - 1) / 2
    lines = {'a': ((-w / 2, h / 2), (w / 2, h / 2)), 'g': ((-w / 2, 0), (w / 2, 0)), 'd': ((-w / 2, -h / 2), (w / 2, -h / 2)), 'b': ((w / 2, 0), (w / 2, h / 2)), 'c': ((w / 2, -h / 2), (w / 2, 0)), 'f': ((-w / 2, 0), (-w / 2, h / 2)), 'e': ((-w / 2, -h / 2), (-w / 2, 0))}
    for k, sign in enumerate(text):
        for q in STROKES[sign]:
            (a, b), (c, d) = lines[q]
            i, j = (t, t) if a == c else (0, t); u = x + k * step
            quad(p, u + a - (i or t), u + c + (i or t), y + b - (j if b == d else 0), y + d + (j if b == d else 0), z, tone, False)


def streak(p, x, top, low, w, tone, z=.004):
    """Something has run down the wall here for years."""
    m = (top + low) / 2 + (top - low) * .15
    p.face([(x, low, z), (x + w * .45, m, z), (x + w, top, z), (x - w, top, z), (x - w * .5, m, z)], tone, False)


def limb(p, spine, tone, n=9, fold=.10, flat=.8):
    """A hanging tube of cloth through [(x, y, z, radius)], with folds along it."""
    rows = []
    for i, (*c, r) in enumerate(spine):
        a, b = Vector(spine[max(0, i - 1)][:3]), Vector(spine[min(len(spine) - 1, i + 1)][:3]); way = (b - a).normalized()
        s = Vector((1, 0, 0)); s = (s - way * way.dot(s)).normalized(); u = way.cross(s)
        rows.append(p.add([Vector(c) + (s * math.cos(q) + u * math.sin(q) * flat) * r * (1 + fold * math.sin(k * 2.2 + i * .5)) for k, q in ((k, k / n * math.tau) for k in range(n))], [tone * (1 + 3.2 * fold * math.sin(k * 2.2 + i * .5)) for k in range(n)]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))


def seam(obj, at):
    """Gives the two open ends of a repeated part the same colours, so that the joint cannot be seen."""
    mesh = obj.data; col = mesh.color_attributes['Col'].data; ends = {}
    for v in mesh.vertices:
        if abs(abs(v.co.x) - at) < 1e-4: ends.setdefault((round(v.co.y, 3), round(v.co.z, 3)), []).append(v.index)
    for both in ends.values():
        mean = np.mean([col[i].color[:3] for i in both], 0)
        for i in both: col[i].color = (*mean, 1)
    return obj


# ---------------------------------------------------------------- walls
def glazed(p, a, b, c, d, z, tone, chip=.05):
    """One tile. Now and then it is cracked across or has lost a corner."""
    k = rng.random(); p.mat = 'brass'
    if k < .03:
        u, v = (a + (b - a) * rng.uniform(.3, .7) for _ in (0, 1))
        p.face([(a, c, z), (u - .002, c, z), (v - .002, d, z), (a, d, z)], tone * .95); p.face([(u + .004, c, z), (b, c, z), (b, d, z), (v + .004, d, z)], tone * .74)
    elif k < .03 + chip:
        m, n = rng.uniform(.03, .075), rng.uniform(.025, .055)
        cut = [[(b, d - n), (b - m, d), (b, d)], [(a + m, d), (a, d - n), (a, d)], [(b - m, c), (b, c + n), (b, c)]][rng.randrange(3)]
        ring = [(a, c), (b, c), (b, d), (a, d)]; i = ring.index(cut[2]); ring[i:i + 1] = cut[:2]
        p.face([(x, y, z) for x, y in ring], tone); p.mat = 'walnut'; p.face([(x, y, z - .010) for x, y in (cut[0], cut[2], cut[1])], CLAY, False)
    else: p.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], [tone * .86, tone * .92, tone * 1.14, tone * 1.08])
    p.mat = 'walnut'


def tiles(name='tiles', broken=False):
    p = Kit(name, 23 if broken else 3)
    Z, w, h, y0, n = .026, .2, .1, .165, 13
    holes = [(-.78, .60, .47, .33), (1.05, 1.24, .30, .25), (.55, .22, .24, .13)] if broken else []
    patch = (-.10, .70, y0 + 6 * h, y0 + 10 * h)
    def gone(x, y, grow=0.0): return any(((x - a) / (r + grow)) ** 2 + ((y - b) / (s + grow)) ** 2 < 1 + .5 * fuzz(x * 5, y * 7, 3) for a, b, r, s in holes)
    quad(p, -1.5, 1.5, .10, 1.72, .006, GROUT)
    if broken:
        for a, b, r, s in holes:
            for j in range(round((b - s - .12 - .1) / .08), round((b + s + .1) / .08)):
                for i in range(-9, 9):
                    x, y = (i + .5 * (j % 2)) * .235, .10 + j * .08
                    if abs(x - a) < r + .16 and gone(x + .11, y + .04, .07) and -1.49 < x and x + .235 < 1.49: quad(p, x + .006, x + .229, y + .006, y + .074, .012, BRICK * rng.uniform(.6, 1.25))
        for k in range(9):  # somebody has been counting, on the inside of the tiles
            x = -1.06 + k * .042 + .03 * (k > 4); p.face([(x, .60, .0135), (x + .008, .60, .0135), (x + .014, .74, .0135), (x + .008, .74, .0135)] if k != 4 else [(-1.09, .625, .014), (-1.085, .615, .014), (-.915, .715, .014), (-.92, .725, .014)], WHITE * 1.3, False)
    for k in range(6):  # coved foot, black-green
        a, b = -1.5 + k * .5 + .002, -1.0 + k * .5 - .002
        if broken and k == 4: continue
        p.mat = 'brass'; p.run([(.046, 0), (.046, .118, .9), (.038, .140, 1.7), (.020, .156, 1.3)], a, b, DEEP * rng.uniform(.8, 1.2)); p.mat = 'walnut'
    for j in range(n):
        for i in range(-1, 15):
            a, b = max(-1.5, -1.5 + (i + .5 * (j % 2)) * w), min(1.5, -1.5 + (i + 1 + .5 * (j % 2)) * w); y = y0 + j * h; x = (a + b) / 2
            if b - a < .03 or gone(x, y + h / 2): continue
            if broken and patch[0] - .06 < x < patch[1] + .06 and patch[2] < y + h / 2 < patch[3]: continue
            tone = blend(TILE, OLD, .30 + .9 * fuzz(x * 1.3, y * 1.6, 2)) * rng.uniform(.88, 1.06) * (1 - .35 * max(0, .5 - y))
            if rng.random() < .06: tone = OLD * rng.uniform(.6, .95)
            glazed(p, a + .003, b - .003, y + .003, y + h - .003, Z, tone, .10 if broken else .05)
            if broken:  # the thickness of the tiles round the holes
                if gone(x, y - h / 2): p.face([(a, y + .003, .006), (b, y + .003, .006), (b, y + .003, Z), (a, y + .003, Z)], CLAY * .9)
                if gone(x, y + h * 1.5): p.face([(a, y + h - .003, Z), (b, y + h - .003, Z), (b, y + h - .003, .006), (a, y + h - .003, .006)], CLAY * 1.2)
                if gone(x + w, y + h / 2): p.face([(b - .003, y, Z), (b - .003, y, .006), (b - .003, y + h, .006), (b - .003, y + h, Z)], CLAY)
                if gone(x - w, y + h / 2): p.face([(a + .003, y, .006), (a + .003, y, Z), (a + .003, y + h, Z), (a + .003, y + h, .006)], CLAY)
    if broken:  # repaired once, with what was left over from the bathrooms
        with p.moved((.30, (patch[2] + patch[3]) / 2, 0), (0, 0, 1.4)):
            quad(p, -.43, .43, -.215, .215, .021, rgb('#7d7460'))
            for i in range(4):
                for j in range(2): glazed(p, -.40 + i * .2 + .008, -.20 + i * .2 - .008, -.20 + j * .2 + .008, j * .2 - .008, Z + .005, BLUE * rng.uniform(.8, 1.1), .1)
    top = y0 + n * h
    p.mat = 'brass'; quad(p, -1.5, 1.5, top + .004, top + .022, Z + .003, DEEP * 1.3)
    for i in range(15):
        a = -1.5 + i * w
        if broken and i in (12, 13): continue
        p.mat = 'brass'; t = GREEN * rng.uniform(.72, 1.15); p.face([(a + .003, top + .028, Z), (a + w - .003, top + .028, Z), (a + w - .003, top + .148, Z), (a + .003, top + .148, Z)], [t * .8, t * .9, t * 1.25, t * 1.1])
        x, y = a + w / 2, top + .088; p.face([(x - .055, y, Z + .001), (x, y - .032, Z + .001), (x + .055, y, Z + .001), (x, y + .032, Z + .001)], TILE * rng.uniform(.6, .85), False)
    for k in range(6):
        a, b = -1.5 + k * .5 + .002, -1.0 + k * .5 - .002
        if broken and k == 2: p.mat = 'walnut'; quad(p, a, b, top + .15, 1.735, .010, CLAY * .7); continue
        p.mat = 'brass'; p.run([(.026, top + .152, .7), (.044, top + .168, .8), (.052, top + .205, 1.1), (.044, top + .240, 1.6), (.0, top + .285, 1.4)], a, b, DEEP * rng.uniform(1.0, 1.35), 'LR' if broken else '')
    p.mat = 'walnut'
    if broken:
        for x, z, turn in ((-.95, .10, 30), (-.62, .15, -50), (.62, .11, 75)):
            with p.stand(x, .004, z, (0, turn, 0)): p.mat = 'brass'; p.sweep([(-.09, -.045), (.05, -.045), (.09, .01), (.02, .045), (-.09, .045)], [(0, 0), (0, .014, .8)], TILE, cap=1); p.mat = 'walnut'
    return p.done(.30, .30, dirt=.7)


def downpipe():
    p = Kit('downpipe', 4); x1, z1, x2, z2 = -.105, .125, .120, .105
    p.wrap([(0, 0), (0, 1.76), (-.02, 1.775, 1.4)], .40, .040, GROUT)   # a tiled pier closes the gap between two stretches of tiles
    for j in range(8):
        for i in (-1, 0):
            y = .02 + j * .2175; glazed(p, .2 * i + .004, .2 * i + .196, y + .003, y + .2145, .044, (GREEN if j < 7 else DEEP * 1.4) * rng.uniform(.7, 1.1), .08)
    # the main: up from the floor and into the lagged pipe under the ceiling
    p.pipe([(x1, 0, z1), (x1, .9, z1), (x1, 1.8, z1), (x1, 2.7, z1), (x1, 3.62, z1)], .055, RUST * .9, 7)
    sleeve(p, (x1, .05, z1), UP, .055, .10, IRON * 1.7, 7, 1.7)
    for y in (.98, 2.24): sleeve(p, (x1, y, z1), UP, .055, .05, IRON * 1.9, 7, 1.7)
    sleeve(p, (x1, 3.66, .125), SIDE, .080, .20, RUST * 1.1, 8, 1.18)
    # the thin one: out of the wall, past a gauge, up to the copper pipe
    p.pipe([(x2, .42, 0), (x2, .42, .08), (x2, .47, z2), (x2, 1.5, z2), (x2, 3.28, z2), (x2, 3.42, .17), (x2, 3.56, .30), (x2, 3.66, .31)], .030, COPPER, 5)
    sleeve(p, (x2, 3.68, .31), SIDE, .05, .13, COPPER * 1.1, 6, 1.3)
    p.mat = 'brass'; sleeve(p, (x2, 1.20, z2), UP, .030, .12, GOLD * .8, 6, 1.6); p.pipe([(x2, 1.62, z2), (x2, 1.62, .175)], .016, GOLD, 4); p.mat = 'walnut'
    gauge(p, (x2, 1.62, .165), .072, -20)
    wheel(p, (x1, 1.36, .165), (0, 0, 0), .105, RED * 1.25, .085); sleeve(p, (x1, 1.36, z1), UP, .055, .16, IRON * 1.8, 7, 1.45)
    for y in (.70, 1.98, 3.08):  # straps
        p.block(.34, .045, .035, 0, y, .030, IRON * 1.6, 'B'); p.run([(z1 - .02, y - .02), (z1 + .062, y - .02), (z1 + .062, y + .02, 1.5), (z1 - .02, y + .02, 1.2)], x1 - .075, x1 + .075, IRON * 1.6, 'LR'); p.run([(z2 - .02, y - .02), (z2 + .036, y - .02), (z2 + .036, y + .02, 1.5), (z2 - .02, y + .02, 1.2)], x2 - .045, x2 + .045, IRON * 1.6, 'LR')
    # junction box; its lid is where a caged lamp can sit (y = 2.75, z = .21)
    p.sweep(rect(.25, .30, 0, 2.75), [(0, .02), (0, .195), (-.010, .210, 1.5)], STEEL * 1.1, cap=1.05)
    for a in (-.10, .10):
        for b in (-.125, .125): p.stud(a, 2.75 + b, .210, .010, ZINC, .6)
    # the bracket that carries the girder
    side = [(0, 3.10), (.05, 3.10), (.14, 3.42), (.30, 3.60), (.46, 3.70), (.46, 3.785), (0, 3.785)]
    for s in (-1, 1): p.face([(s * .014, y, z) for z, y in side][::-s], STEEL * .9)
    for (z0, y0), (z1_, y1) in zip(side[1:5], side[2:6]): p.face([(-.03, y0, z0), (.03, y0, z0), (.03, y1, z1_), (-.03, y1, z1_)], STEEL * 1.3)
    p.block(.36, .022, .47, 0, 3.789, .235, STEEL * 1.2, 'BT')
    return p.done(.30, .28)


def pipes():
    """Steam, water and gas on their way to somebody else's comfort; repeats without a seam."""
    p = Kit('pipes', 5); X = 1.625
    A, B, C = (3.66, .125, .080), (3.68, .31, .050), (3.555, .045, .020)
    for (y, z, r), tone, n, cuts in ((A, LAG, 8, (-1.05, -.35, .35, 1.05)), (B, COPPER, 6, (-.55, .55)), (C, IRON * 2.2, 4, (0,))): p.pipe([(x, y, z) for x in (-X, *cuts, X)], r, tone, n)
    for x in (-1.2, .10): sleeve(p, (x, A[0], A[1]), SIDE, A[2], .030, ZINC * .8, 8, 1.05)     # bands round the lagging
    for x in (.915, .965): sleeve(p, (x, A[0], A[1]), SIDE, A[2], .034, RUST, 8, 1.4)                 # the flange that weeps
    sleeve(p, (-.72, B[0], B[1]), SIDE, B[2], .11, COPPER * .8, 5, 1.4)
    p.mat = 'brass'; sleeve(p, (.42, B[0], B[1]), SIDE, B[2], .13, GOLD * .7, 6, 1.35); p.mat = 'walnut'
    wheel(p, (.42, B[0], B[1] + .04), (35, 0, 0), .055, RED * 1.2, .060, 6)
    for x in (-.8125, .8125):  # hangers
        p.block(.045, .30, .014, x, 3.68, .007, IRON * 1.5, 'B'); p.block(.035, .022, .37, x, 3.567, .195, IRON * 1.5, 'B'); p.block(.030, .08, .012, x, 3.59, .374, IRON * 1.6, 'BDLR')
    # the cable tray
    y, z0, z1 = 3.935, .03, .235
    p.face([(-X, y, z0), (X, y, z0), (X, y, z1), (-X, y, z1)], STEEL * .9); quad(p, -X, X, y, y + .05, z1, STEEL * 1.25); p.face([(-X, y + .05, z1), (X, y + .05, z1), (X, y + .05, z1 - .02), (-X, y + .05, z1 - .02)], STEEL * 1.5)
    for k in range(8): x = -X + (k + .5) * X / 4; p.face([(x - .06, y - .0015, .10), (x + .06, y - .0015, .10), (x + .06, y - .0015, .165), (x - .06, y - .0015, .165)], BLACK * .8, False)
    p.pipe([(-X, y + .055, .19), (-1.05, y + .055, .19), (-.80, y + .055, .25), (-.35, y - .095, .272), (.12, y + .050, .252), (.35, y + .055, .19), (X, y + .055, .19)], .013, BLACK * 2.2, 3)   # one has slipped out
    p.pipe([(-X, y + .05, .13), (X, y + .05, .13)], .016, rgb('#4a2018'), 3)
    # the slow drip
    for x, low, w in ((.94, 2.42, .022), (.975, 2.98, .013), (.90, 3.12, .016), (-.80, 3.20, .012)): streak(p, x, 3.60 if x > 0 else 3.55, low, w, rgb('#54442a') * (.8 if w > .02 else 1.1))
    p.mat = 'brass'
    with p.moved((.94, 3.520, .125), UP): p.turn([(0, -.022, 1.6), (.012, -.008, 1.2), (0, .030, .8)], SHEET, 4)
    p.mat = 'walnut'
    return seam(p.done(.30, .30, dirt=.8), X)


def duct():
    """The riveted girder between two vaults; its lower flange hangs at 3.80 m."""
    p = Kit('duct', 6); X, n = 5.25, 8
    half = [(.175, 3.80, .8), (.175, 3.828, 1.5), (.112, 3.836, 1.4), (.112, 3.850, 1.3), (.050, 3.856, 1.2), (.050, 4.055, 1.0), (.205, 4.095, .8), (.205, 4.16, 1.0)]
    line = [(-z, y, half[min(k + 1, len(half) - 1)][2]) for k, (z, y, t) in enumerate(half)][::-1] + half
    def tone(x, y, z): return blend(STEEL, RUST, .25 + 1.3 * fuzz(x * .8, y * 3 + z * 3, 4) + (.35 if y < 3.84 else 0))
    for i in range(n):
        a, b = -X + 2 * X * i / n, -X + 2 * X * (i + 1) / n
        for (z0, y0, _), (z1, y1, t) in zip(line, line[1:]):
            q = [(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)]; p.face(q, [tone(*c) * t for c in q])
    m = 20
    for k in range(m):
        x = -X + (k + .5) * 2 * X / m
        for s in (-1, 1): bolt(p, (x, 3.80, s * .125), DOWN, .017, STEEL * 1.1, SPAN); bolt(p, (x, 3.955, s * .050), (0, 0, 0) if s > 0 else BACK, .016, STEEL * 1.2, SPAN)
    for k in range(5):  # stiffeners
        x = (k - 2) * 2 * X / 5
        for s in (-1, 1): p.block(.045, .205, .075, x, 3.957, s * .085, STEEL * 1.3, 'TD' + ('B' if s > 0 else 'F'))
    return p.done(.35, .30, dirt=.8)


def slab():
    """A shallow whitewashed brick vault from girder to girder, 4.14 m at its feet and 4.52 m at its crown."""
    p = Kit('slab', 8); X, c, foot, rise, m, n = 5.25, 1.6, 4.14, .38, 13, 9
    R = (c * c + rise * rise) / (2 * rise); a0 = math.asin(c / R); mid = foot + rise - R
    def at(x, a, o=0): return (x, mid + (R + o) * math.cos(a), (R + o) * math.sin(a))
    def damp(x, z): return blend(WHITE, rgb('#5d5136'), .08 + 1.6 * fuzz(x * .42, z * .8, 6)) * (.92 + .25 * fuzz(x * 1.3, z * 3, 2))
    for i in range(6): a, b = -a0 + 2 * a0 * i / 6, -a0 + 2 * a0 * (i + 1) / 6; p.face([at(-X, a, .024), at(X, a, .024), at(X, b, .024), at(-X, b, .024)], MORTAR * 1.5)
    bare = {(4, 2), (5, 2), (5, 3), (6, 2), (9, 6), (10, 6)}   # here the whitewash has come down and shows the brick
    for i in range(m):
        a, b = -a0 + 2 * a0 * (i + .035) / m, -a0 + 2 * a0 * (i + .965) / m; w = 2 * X / n
        for k in range(n + i % 2):
            x0, x1 = max(-X, -X + (k - .5 * (i % 2)) * w) + .014, min(X, -X + (k + 1 - .5 * (i % 2)) * w) - .014
            if (i, k) in bare:
                for r in range(2):
                    c0, c1 = a + (b - a) * (r * .5 + .02), a + (b - a) * (r * .5 + .47)
                    for q in range(2): u0, u1 = x0 + (x1 - x0) * (q * .5 + .01 + .06 * r), min(x1, x0 + (x1 - x0) * (q * .5 + .48 + .06 * r)); p.face([at(u0, c0, .006), at(u1, c0, .006), at(u1, c1, .006), at(u0, c1, .006)], BRICK * rng.uniform(.65, 1.25))
                continue
            t = rng.uniform(.82, 1.10); q = [at(x0, a), at(x1, a), at(x1, b), at(x0, b)]; p.face(q, [damp(x, z) * t for x, _, z in q])
    for s in (-1, 1):  # a lip that runs on into the girder, or to the end wall
        z0, z1 = sorted((s * 1.6, s * 1.8)); y0, y1 = (4.15, 4.17)[::s]; p.face([(-X, y0, z0), (X, y0, z0), (X, y1, z1), (-X, y1, z1)], WHITE * .5)
    return p.done(.5, .40, dirt=.5)


# ---------------------------------------------------------------- doors
def staffdoor_a():
    """Painted, kicked open ten thousand times by people with both hands full. Somebody has leant against the glass from inside."""
    p = Kit('staffdoor_a', 11); F, cy, r, n = .085, 1.64, .165, 16
    p.sweep([(.515, 0), (.515, 2.40), (-.515, 2.40), (-.515, 0)], [(.140, 0), (.140, .105), (.128, .118, 1.5), (.012, .118, 1.1), (0, .108, 1.4), (0, .05, .5)], PAINT * .72, False)
    p.wrap([(0, 2.54), (0, 2.665), (.018, 2.685, .8), (.022, 2.715, 1.5), (-.02, 2.75, 1.3)], 1.30, .108, PAINT * .72, top=1.1)
    p.face([(x, .008, z) for x, z in ((-.515, .03), (.515, .03), (.515, .14), (-.515, .14))][::-1], ZINC * .6)   # sill
    up, down = PAINT * 1.25, PAINT * .60
    def worn(x, y): return (up if y > 1.17 else down) * (1 + .30 * fuzz(x * 2.5, y * 2.2, 8)) * (1 + .4 * math.exp(-((x - .40) / .12) ** 2 - ((y - 1.05) / .20) ** 2))
    lo, hi, w = 1.18, 2.395, .512
    turns = sorted({k / n * math.tau for k in range(n)} | {math.atan2(b - cy, a) % math.tau for a in (-w, w) for b in (lo, hi)})
    def out(a): c, s = math.cos(a), math.sin(a); q = min(w / max(abs(c), 1e-6), ((hi - cy) if s > 0 else (cy - lo)) / max(abs(s), 1e-6)); return c * q, cy + s * q
    for a, b in zip(turns, turns[1:] + [math.tau]):
        q = [(r * math.cos(a), cy + r * math.sin(a), F), (*out(a), F), (*out(b), F), (r * math.cos(b), cy + r * math.sin(b), F)]; p.face(q, [worn(x, y) * f for (x, y, _), f in zip(q, (.92, .62, .62, .92))], False)
    for j, (a, b) in enumerate(((.42, .66), (.66, .92), (.92, 1.16))):
        for i in range(4): x0, x1 = -w + i * w / 2, -w + (i + 1) * w / 2; q = [(x0, a, F), (x1, a, F), (x1, b, F), (x0, b, F)]; p.face(q, [worn(x, y) for x, y, _ in q])
    quad(p, -w, w, .012, .06, F, down * .6); quad(p, -w, w, 1.158, 1.182, F + .0005, CREAM * .55, False)
    for x, y, long, lean in ((-.30, .60, .24, 8), (.05, .74, .30, -5), (.22, .52, .18, 12), (-.12, .90, .20, 3)):  # scrapes of trolleys
        with p.moved((x, y, F + .001), (0, 0, lean)): p.face([(-long / 2, 0, 0), (long * .2, -.006, 0), (long / 2, .002, 0), (0, .006, 0)], PAINT * 1.9, False)
    # porthole
    p.mat = 'brass'
    p.sweep([(x, y) for x, y, _ in disc(r, n, 0, cy)], [(.042, F), (.040, F + .016, 1.1), (.022, F + .026, 1.6), (.004, F + .018, 1.3), (-.004, F - .012, .5)], GOLD * .75)
    for k in range(6): a = (k + .5) / 6 * math.tau; p.stud((r + .024) * math.cos(a), cy + (r + .024) * math.sin(a), F + .022, .011, GOLD, .7)
    p.mat = 'walnut'
    g, fog = F - .010, rgb('#2b3431')
    p.face(disc(r, n, 0, cy, g), rgb('#070b0a'), False)
    mid = p.add([(.02, cy - .03, g + .001)], [fog * 1.5], False); rim = p.add(disc(.128, 11, .02, cy - .025, g + .001, .85), [fog * .45] * 11, False)
    for k in range(11): p.tie((mid, rim + k, rim + (k + 1) % 11))
    hand = rgb('#0a0f0e')
    p.face(disc(.034, 7, .015, cy - .060, g + .002, 1.1), hand, False)
    for a, long in ((62, .066), (84, .085), (104, .092), (124, .083), (158, .058)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); u = (.015 + c * .040, cy - .060 + s * .044)
        p.face([(u[0] + s * .007, u[1] - c * .007, g + .002), (u[0] + c * long + s * .008, u[1] + s * long - c * .008, g + .002), (u[0] + c * (long + .010), u[1] + s * (long + .010), g + .002), (u[0] + c * long - s * .008, u[1] + s * long + c * .008, g + .002), (u[0] - s * .007, u[1] + c * .007, g + .002)], hand, False)
    p.face([(-.115, cy + .055, g + .003), (-.05, cy + .125, g + .003), (-.075, cy + .125, g + .003), (-.13, cy + .070, g + .003)], ZINC * .45, False)
    # plates
    p.mat = 'brass'
    p.sweep(rect(.94, .33, 0, .235), [(0, F), (-.003, F + .008, 1.3)], ZINC * .9, cap=.8)
    for x in (-.44, -.15, .15, .44):
        for y in (.09, .38): p.stud(x, y, F + .008, .010, ZINC * 1.3, .7)
    for k in range(6): x, y = rng.uniform(-.36, .30), rng.uniform(.12, .34); p.face([(x, y, F + .0088), (x + .10, y + .004, F + .0088), (x + .12, y + .012, F + .0088), (x + .02, y + .007, F + .0088)], ZINC * (1.7 if k % 2 else .35), False)
    p.sweep(rect(.085, .30, .415, 1.10), [(0, F), (-.004, F + .008, 1.4)], GOLD * .85, cap=1)
    p.pipe([(.415, 1.00, F + .006), (.415, 1.00, F + .050), (.415, 1.20, F + .050), (.415, 1.20, F + .006)], .011, GOLD, 5)
    for y in (.30, 1.25, 2.12): p.pipe([(-.507, y - .055, F + .006), (-.507, y + .055, F + .006)], .013, ZINC * .8, 4)
    p.sweep(notched(.20, .105, 0, 2.10, .018), [(0, F), (-.003, F + .007, 1.3)], CREAM * 1.2, cap=1)
    p.mat = 'walnut'
    return p.done(.30, .28, dirt=.8)


def staffdoor_b():
    """The goods lift. The gate is shut, the car is not here, and the hand points below the lowest floor there is."""
    p = Kit('staffdoor_b', 12); ow, oh = .53, 2.24
    way = [(ow, 0), (ow, oh), (-ow, oh), (-ow, 0)]
    p.sweep(way, [(.145, 0), (.145, .145), (.135, .155, 1.5), (.090, .155, 1.0), (.085, .110, .6), (.030, .110, .9), (.025, .150, 1.4), (0, .150, 1.3), (0, .010, .3)], STEEL, False)
    quad(p, -ow, ow, 0, oh, .008, BLACK * .10, False)
    p.face([(-ow, oh, .11), (ow, oh, .11), (ow, 2.75, .11), (-ow, 2.75, .11)], STEEL * .8); p.wrap([(0, oh + .145), (0, 2.66), (.012, 2.675, .7), (.018, 2.71, 1.5), (-.02, 2.75, 1.3)], 1.31, .135, STEEL * 1.05, top=1)
    for s in (-1, 1):
        for k in range(8): bolt(p, (s * (ow + .113), .16 + k * .30, .155), (0, 0, 0), .014, STEEL * 1.3)
    p.block(1.06, .02, .15, 0, .01, .075, ZINC * .7, 'BD')
    for x in (-.16, .19): p.pipe([(x, .02, .030), (x + .01, oh, .030)], .011, IRON * .9, 3)
    # scissor gate
    p.mat = 'brass'; m, x0, x1, Z = 6, -.505, .435, .080; pitch = (x1 - x0) / m; gate_ = ZINC * .62
    for k in range(m + 1): x = x0 + k * pitch; p.block(.020, 2.16, .024, x, 1.11, Z + .012, gate_ * (1.0 if k % 2 else .85), 'BTD')
    rows, h = 5, .40
    for j in range(rows):
        for i in range(m):
            a, b, c, d = x0 + i * pitch, x0 + (i + 1) * pitch, .14 + j * h, .14 + (j + 1) * h - .02
            for lean, z in ((1, Z + .027), (-1, Z + .031)):
                u, v = (a, b) if lean > 0 else (b, a); L_ = math.hypot(b - a, d - c); ox, oy = (d - c) / L_ * .008, -lean * (b - a) / L_ * .008
                p.face([(u + ox, c + oy, z), (v + ox, d + oy, z), (v - ox, d - oy, z), (u - ox, c - oy, z)], gate_ * (1.5 if lean > 0 else 1.15), False)
            if (i + j) % 2 == 0: p.stud((a + b) / 2, (c + d) / 2, Z + .032, .012, GOLD * .8, .7)
    p.block(.034, 2.18, .040, x1 + .012, 1.11, Z + .016, gate_ * 1.2, 'BTD'); p.pipe([(x1 + .012, .98, Z + .034), (x1 + .012, .99, Z + .075), (x1 + .012, 1.19, Z + .075), (x1 + .012, 1.20, Z + .034)], .012, GOLD, 5)
    for y in (.035, 2.215): p.block(1.05, .025, .045, 0, y, Z + .012, gate_ * .9, 'BLR')
    # floor hand
    y, z = 2.44, .137
    p.sweep([(-.20, y - .02), (.20, y - .02)] + [(.20 * math.cos(a), y + .20 * math.sin(a)) for a in (k / 8 * PI for k in range(1, 8))], [(0, z), (0, z + .012, .9), (-.012, z + .020, 1.6), (-.022, z + .010, .8)], GOLD * .75)
    p.mat = 'walnut'; p.face([(-.178, y, z + .011), (.178, y, z + .011)] + [(.178 * math.cos(a), y + .178 * math.sin(a), z + .011) for a in (k / 8 * PI for k in range(1, 8))], CREAM * 1.2, False)
    for k in range(7): a = PI * (.12 + .76 * k / 6); c, s = math.cos(a), math.sin(a); p.face([(c * .125 + s * .004, y + s * .125 - c * .004, z + .012), (c * .160 + s * .004, y + s * .160 - c * .004, z + .012), (c * .160 - s * .004, y + s * .160 + c * .004, z + .012), (c * .125 - s * .004, y + s * .125 + c * .004, z + .012)], BLACK, False)
    a = math.radians(188); c, s = math.cos(a), math.sin(a); p.face([(s * .009, y + .012 - c * .009, z + .014), (c * .15, y + .012 + s * .15, z + .014), (-s * .009, y + .012 + c * .009, z + .014)], RED * 1.3, False); p.stud(0, y + .012, z + .012, .018, GOLD, .7)
    for y in (1.12, 1.24): p.stud(ow + .058, y, .110, .020, CREAM if y < 1.2 else RED * 1.5, .8)
    return p.done(.25, .28, dirt=.7)


def bulb_cage():
    """Origin on the wall at the height of the lamp."""
    p = Kit('bulb_cage', 13)
    p.turn([(.112, 0, .8), (.112, .016, 1.0), (.100, .026, 1.6), (.078, .030, 1.0), (.074, .058, 1.1), (.040, .062, .8)], STEEL * 1.2, 12)
    p.pipe([(0, .085, .028), (0, .19, .028)], .020, STEEL, 5); sleeve(p, (0, .115, .028), UP, .020, .03, STEEL * 1.3, 6, 1.5)
    p.mat = 'brass'; bar = ZINC * .8
    for k in range(3):
        a = k * PI / 3 + PI / 6; c, s = math.cos(a), math.sin(a)
        p.pipe([(q * c, q * s, z) for q, z in ((.094, .026), (.100, .100), (.085, .165), (.045, .205), (0, .216), (-.045, .205), (-.085, .165), (-.100, .100), (-.094, .026))], .0058, bar, 3)
    ring = disc(.101, 12, 0, 0, .105); p.pipe(ring + ring[:2], .0055, bar, 3)
    p.mat = 'glow-lamp'; p.turn([(.036, .058), (.050, .085), (.062, .125), (.052, .165), (.026, .186), (0, .190)], PAGE, 9)
    return p.done(.12, .45, [((0, 0, .15), WARM, 1.5, .30)], dirt=.5)


# ---------------------------------------------------------------- things along the walls
def folded(p, x, y, z, w, d, n, seed, tone):
    """A stack of thick towels, each folded in three with the fold to the front; p in a standing frame (y into the wall)."""
    k = random.Random(seed)
    for _ in range(n):
        h, a, b, t, o = k.uniform(.058, .085), w * k.uniform(.93, 1), d * k.uniform(.93, 1), tone * k.uniform(.80, 1.08), k.uniform(-.012, .012)
        side = [(-.985, .02, .40), (-1.03, .24, 1.05), (-.985, .49, .50), (-1.03, .76, 1.1), (-.975, .985, 1.1), (1, 1, .9), (1, 0, .4)]
        c = p.add([(x + o + u * a / 2, y + v * b / 2, z + q * h) for u in (-1, 1) for v, q, _ in side], [t * s for _ in range(2) for *_, s in side]); m = len(side)
        for i in range(m - 2): p.tie((c + i, c + m + i, c + m + 1 + i, c + 1 + i), i < 4)
        p.face([(x + o - a / 2, y + v * b / 2, z + q * h) for v, q, _ in side], [t * s * .85 for *_, s in side]); p.face([(x + o + a / 2, y + v * b / 2, z + q * h) for v, q, _ in side][::-1], [t * s * .85 for *_, s in side][::-1]); z += h
    return z


def tag_key(p, x, y, z, text, tone, turn=0, tag=CREAM):
    """A lost key and its numbered tag on a hook."""
    with p.moved((x, y, z), (0, 0, turn)):
        p.mat = 'brass'; p.face([(a * .72, b * .72 - .115, .004) for a, b in wash.kit.KEY], tone, False); p.face([(a, b - .059, .0045) for a, b, _ in disc(.013, 6)], BLACK, False)
        p.mat = 'walnut'; p.face([(-.030, -.265, .008), (.030, -.265, .008), (.030, -.205, .008), (.010, -.185, .008), (-.010, -.185, .008), (-.030, -.205, .008)], tag * 1.2, False)
        number(p, text, 0, -.234, .0092, .034, BLACK)


def shelf_supplies():
    p = Kit('shelf_supplies', 31); t = PINE * .72; W_, D = 2.4, .50
    with p.stand(0, 0, .02 + D / 2):
        for x in (-1.165, 1.165):
            for y in (-.215, .215): p.box((.07, .06, 1.92), (x, y, .96), t, 'D' + ('B' if y > 0 else ''))
        for z in (.13, .66, 1.16, 1.64): p.box((W_ - .02, D - .02, .034), (0, 0, z - .017), t * rng.uniform(1.0, 1.25), 'BLR')
        front = -.02
        # towels, folded by somebody who takes pride in it
        for x, z, n, tone, k in ((-.86, 1.16, 4, SHEET, 1), (-.40, 1.16, 3, SHEET * .85, 2), (.06, 1.16, 3, SHEET, 3), (-.86, 1.64, 2, rgb('#7b8d93'), 4), (-.40, 1.64, 3, SHEET, 5)): folded(p, x, front, z, .42, .38, n, k, tone)
        # soap by the box
        for x, z, turn, w, h in ((-.82, .13, 3, .50, .30), (-.24, .13, -4, .50, .30), (-.80, .43, -5, .46, .20)):
            with p.moved((x, front, z), (0, 0, turn)):
                p.sweep(rect(w, .36), [(0, 0, .7), (0, h - .004), (-.008, h, 1.3)], PINE * rng.uniform(.75, .95), cap=1.1)
                with p.wall((0, -.18, h / 2)): quad(p, -w * .34, w * .34, -h * .30, h * .30, .002, rgb('#7e2d22') * .9, False); keyhole(p, 0, 0, .002, .42, CREAM * .8)
        for k in range(5): p.box((.115, .07, .045), (.12 + (k % 3) * .13, front - .08 + .02 * (k // 3), .153 + .046 * (k // 3)), rgb('#b0a05c') * rng.uniform(.75, 1.05), 'BD')
        # lamp oil
        for x, y, r in ((.52, -.05, .088), (.73, -.02, .088), (.95, -.06, .088), (.30, -.04, .070), (.80, -.02, 0)):
            if not r: continue
            z = .66 if x < .9 else .66
            with p.moved((x, y, z)):
                p.mat = 'brass'; p.turn([(r, 0, .7), (r, r * 2.5, 1.1), (r * .35, r * 3.2, 1.3), (r * .30, r * 3.7, .9), (r * .42, r * 3.75, 1.5), (0, r * 3.9, 1.5)], (rgb('#39604f') if x != .73 else rgb('#7a2f22')) * .9, 8); p.mat = 'walnut'
        for x in (-.92, -.62, -.30): folded(p, x, front, .66, .27, .30, 2, int(x * 100) + 200, rgb('#8c6a4a') * .9)   # rough cloths
        with p.moved((.62, front, 1.16)): p.sweep(rect(.62, .34), [(0, 0, .7), (0, .27), (-.008, .275, 1.3)], rgb('#5e4a33'), cap=1.1)
        with p.moved((.58, front, 1.435), (0, 0, 9)): p.sweep(rect(.40, .28), [(0, 0, .7), (0, .125), (-.008, .13, 1.3)], rgb('#7e2d22') * .8, cap=1.1)
        for x in (.38, .70): p.box((.05, .010, .27), (x, front - .172, 1.295), CREAM * .7, 'BTD', False)
        for x, r in ((.22, .060), (.40, .060), (.92, .115)):
            with p.moved((x, -.06, 1.64)): p.turn([(r, 0, .6), (r * 1.05, r * 1.9, 1.1), (r * .9, r * 2.1, 1.4), (0, r * 2.15, 1.2)], (LAG if r < .1 else ZINC) * .8, 8)
    # what people leave behind: keys, each with the number of a room. One hook is empty.
    p.block(W_ - .16, .10, .020, 0, 1.600, .508, t * 1.25, 'B')
    for k, text in enumerate(('12', '47', '08', '31', '', '66', '19', '50', '23')):
        x = -1.04 + k * .26; p.mat = 'brass'; p.pipe([(x, 1.612, .515), (x, 1.604, .545), (x, 1.626, .552)], .006, GOLD, 3); p.mat = 'walnut'
        if text: tag_key(p, x, 1.618, .540, text, GOLD * (.6 + .15 * (k % 3)), (3, -4, 2, 0, 0, 7, -2, 3, -5)[k])
        
    return p.done(.28, .28, dirt=.6)


def crate(p, x, y, z, w, h, d, turn, tone, lid=True, mark=True):
    """Slatted sides on corner battens; p in game axes, x and z are its middle on the ground."""
    with p.stand(x, y, z, (0, turn, 0)):
        for side in range(4):
            a, b = (w, d) if side % 2 == 0 else (d, w)
            if side == 2: continue
            with p.moved(rot=(0, 0, side * 90)), p.wall((0, -b / 2, 0)):
                quad(p, -a / 2, a / 2, 0, h, -.014, BLACK * .8, False)
                m = 4 if h > .5 else 3
                for k in range(m): p.face([(-a / 2, k * h / m + .008, 0), (a / 2, k * h / m + .008, 0), (a / 2, (k + 1) * h / m - .008, 0), (-a / 2, (k + 1) * h / m - .008, 0)], tone * rng.uniform(.72, 1.15))
                if side == 0:
                    for s in (-1, 1): p.board(.07, h - .01, .001, s * (a / 2 - .036), h / 2, .018, tone * 1.05, .005)
                    if mark: keyhole(p, 0, h / 2, .001, h * .8, BLACK * 1.6, tone)
        if lid:
            for k in range(3): p.box((w / 3 - .01, d + .02, .024), (-w / 2 + (k + .5) * w / 3, 0, h + .010), tone * rng.uniform(.85, 1.2), 'BD')
        else: p.face([(-w / 2, -d / 2, h * .70), (w / 2, -d / 2, h * .70), (w / 2, d / 2, h * .70), (-w / 2, d / 2, h * .70)], rgb('#8f7a44') * .7)


def crates():
    p = Kit('crates', 32)
    crate(p, -.42, 0, .40, .70, .60, .62, 4, PINE * .85); crate(p, .38, 0, .37, .74, .42, .60, -5, PINE * .70, True, False); crate(p, -.36, .625, .37, .56, .40, .48, -9, PINE, False)
    for k in range(26):  # straw
        a = rng.uniform(0, math.tau); x, z, q = -.36 + rng.uniform(-.22, .22), .37 + rng.uniform(-.16, .20), rng.uniform(.08, .16)
        p.face([(x, .90, z), (x + .012, .90, z + .006), (x + q * math.cos(a), .945 + rng.uniform(0, .10), z + q * .8 * math.sin(a))][:: 1 if math.sin(a) < 0 else -1], rgb('#b89a52') * rng.uniform(.6, 1.2), False)
    for x, z, lean in ((-.48, .40, -9), (-.30, .33, 6), (-.22, .44, 14)):
        with p.stand(x, .84, z, (lean, 0, -lean)): p.mat = 'brass'; p.turn([(.040, 0), (.042, .15, 1.1), (.015, .215, 1.2), (.015, .27, 1.0), (.019, .275, 1.6), (0, .29, 1.4)], GREEN * .75, 7); p.mat = 'walnut'
    with p.stand(.40, .455, .36, (0, 22, 0)): p.sweep([(-.20, -.13), (.20, -.13), (.17, 0), (.20, .13), (-.20, .13), (-.17, 0)], [(-.03, 0, .5), (.02, .06, 1.0), (.01, .15, 1.2), (-.05, .19, 1.4)], rgb('#8a7a5c'), cap=1.05)   # a sack of flour laid flat
    p.pipe([(.60, .455, .10), (.61, .75, .05), (.62, 1.02, .022)], .016, IRON * 1.8, 5); p.pipe([(.62, 1.01, .022), (.60, 1.07, .03), (.55, 1.08, .04)], .016, IRON * 1.8, 5)   # crowbar
    return p.done(.28, .26, dirt=.8)


def mop():
    p = Kit('mop', 33); bx, bz = -.32, .32
    with p.stand(bx, 0, bz):
        p.mat = 'brass'; p.turn([(.130, .012, .6), (.140, .02, .9), (.172, .285, 1.1), (.182, .300, 1.7), (.168, .300, 1.2), (.150, .19, .4)], ZINC * .8, 13); p.mat = 'walnut'
        p.turn([(.152, .195, .8), (0, .195, 1.0)], rgb('#1e211c'), 13)
        p.box((.20, .11, .03), (.06, .04, .295), PINE * .7, '');
    p.mat = 'brass'; p.pipe([(bx + .175 * math.cos(a), .29 + .21 * math.sin(a), bz + .02) for a in (PI * k / 7 for k in range(8))], .006, ZINC, 3); p.mat = 'walnut'
    # the mop stands in it with its head up against the wall, like something resting its forehead
    a, b = Vector((bx - .03, .10, bz + .02)), Vector((bx + .10, 1.62, .115)); p.pipe([a, a.lerp(b, .5), b], .014, PINE * .95, 5)
    with p.moved(b): p.pipe([(-.085, -.01, .01), (.085, -.01, .01)], .020, IRON * 1.6, 5)
    for k in range(17):
        t = k / 16 * 2 - 1; x = b.x + t * .085; w = .018; o = .075 + .02 * math.sin(k * 2.3); long = .34 + .07 * math.sin(k * 1.7)
        q = [(x, b.y + .015, .115 + .012), (x + t * .045, b.y - .05, .115 + o), (x + t * .075, b.y - long * .55, .105 + o * .8), (x + t * .06 + .012 * math.sin(k), b.y - long, .085 + o * .6)]
        p.pipe(q, lambda s: w * (.7 + .5 * s), SHEET * (.62 + .22 * (k % 3 == 0)) * np.array([1.05, 1, .85]), 3)
    # a trestle that warns of the wet floor, without a word
    Y, tx, tz = rgb('#a5762a'), .32, .42
    for s in (-1, 1):
        with p.moved((tx, .74, tz + s * .03), (s * -13, 0 if s > 0 else 180, 0) if s > 0 else (13, 0, 0)):
            if s > 0:
                p.sweep(rect(.46, .72, 0, -.36), [(0, -.012), (0, .006, .9), (-.010, .012, 1.5)], Y, cap=1)
                quad(p, -.23, .23, -.72, 0, -.012, Y * .4) if False else None
                z = .0135; ink = BLACK * 1.2   # a figure losing its footing
                p.face(disc(.034, 8, .055, -.17, z), ink, False)
                for q in ([(.030, -.205), (.062, -.215), (-.010, -.375), (-.050, -.355)], [(-.050, -.355), (-.010, -.375), (.095, -.440), (.085, -.468)], [(.085, -.468), (.095, -.440), (.160, -.375), (.170, -.395)], [(-.048, -.350), (-.020, -.380), (-.090, -.520), (-.115, -.505)], [(.028, -.222), (.018, -.250), (-.090, -.200), (-.085, -.180)], [(.055, -.225), (.045, -.250), (.135, -.290), (.140, -.270)]):
                    q = q if sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(q, q[1:] + q[:1])) > 0 else q[::-1]; p.face([(x, y, z) for x, y in q], ink, False)
                for k in range(3): x = -.13 + k * .10; p.face([(x, -.600, z), (x + .03, -.612, z), (x + .07, -.592, z), (x + .035, -.600, z)], ink, False)
                p.face([(-.225, -.715, -.012), (-.225, 0, -.012), (.225, 0, -.012), (.225, -.715, -.012)], Y * .45)
            else: p.sweep(rect(.46, .72, 0, -.36), [(0, .012), (0, -.012, .7)], Y * .8, cap=False); p.face([(-.23, 0, -.012), (.23, 0, -.012), (.23, -.72, -.012), (-.23, -.72, -.012)], Y * .8); p.face([(-.23, -.72, .012), (.23, -.72, .012), (.23, 0, .012), (-.23, 0, .012)], Y * .35)
    p.pipe([(tx - .19, .745, tz), (tx + .19, .745, tz)], .014, IRON * 1.7, 4)
    return p.done(.25, .28, dirt=.6)


def trunk_stack():
    p = Kit('trunk_stack', 35); G = GOLD * .75
    with p.stand(.27, 0, .33): hall.case(p, .94, .46, .56, rgb('#3f4a34'), (-.34, 0, .34))
    with p.stand(.30, .465, .32, (0, -5, 0)): hall.case(p, .80, .34, .48, rgb('#5a3420'), (-.30, .30))
    with p.stand(.20, .810, .30, (0, 12, 0)): hall.case(p, .56, .18, .36, rgb('#6e2a24'), (-.28, .28))
    # a wardrobe trunk on its end, not quite shut
    with p.stand(-.49, 0, .30, (0, 6, 0)):
        w, h, d = .46, 1.12, .50; tone = rgb('#2e3d4a')
        for x0, x1, t in ((-w / 2, -.012, 1.0), (.012, w / 2, .92)):
            c, ww = (x0 + x1) / 2, x1 - x0; p.sweep(rect(ww, d, c, 0), [(-.008, 0, .6), (0, .012), (0, h * .5), (0, h - .012, 1.05), (-.010, h, 1.5)], tone * t, cap=1.1)
        p.box((.03, d - .04, h - .03), (0, .01, h / 2), BLACK * .3, 'BD', False)
        for z in (.16, .56, .96):
            for s in (-1, 1): p.box((w / 2 - .02, .012, .045), (s * (w / 4 + .003), -d / 2 - .004, z), PINE * .75, 'B')
        p.mat = 'brass'
        for z in (.36, .78): p.box((.075, .016, .055), (0, -d / 2 - .010, z), G, 'B'); p.box((.022, .010, .030), (0, -d / 2 - .022, z - .035), G * 1.3, 'B')
        for sx in (-1, 1):
            for z in (0, h):
                e = .075; q = [(sx * w / 2 + sx * .003, -d / 2 - .003, z + (.001 if z else 0)), (sx * (w / 2 - e), -d / 2 - .004, z), (sx * w / 2, -d / 2 - .004, z + (-e if z else e)), (sx * (w / 2 + .004), -d / 2 + e, z)]
                for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1)): u = [q[i] for i in f]; p.face(u if (sx < 0) == bool(z) else u[::-1], G)
        p.mat = 'walnut'; p.pipe([(-.09, -.02, h - .002), (-.075, -.02, h + .035), (.075, -.02, h + .035), (.09, -.02, h - .002)], .013, HIDE, 4)
        # a glove caught in the gap, fingers out
        for k in range(4): p.pipe([(.0, -d / 2 + .01, .60 + k * .020), (.002, -d / 2 - .030, .595 + k * .022), (.004, -d / 2 - .058, .560 + k * .024)], lambda t: .0105 * (1.1 - .35 * t), SHEET * .9, 4)
    for x, y, z, w, h, a, tone in ((.02, .20, .6115, .15, .10, 7, CREAM), (.50, .27, .6115, .12, .12, -12, BLUE * .8), (.42, .60, .5685, .13, .08, 4, RED * 1.4)):
        with p.moved((x, y, z), (0, -5 if y > .5 else 0, a)): quad(p, -w / 2, w / 2, -h / 2, h / 2, .001, tone, False); quad(p, -w * .36, w * .36, -h * .12, h * .22, .002, tone * .55, False)
    return p.done(.28, .26, dirt=.8)


def dumbwaiter():
    """A hatch in a proud wooden case: somebody has sent supper up to a floor where nobody lives."""
    p = Kit('dumbwaiter', 36); D, x, y0, y1 = .24, .40, .92, 1.86; t = OAK * 1.25
    for s in (-1, 1):
        a, b = sorted((s * x, s * .56)); quad(p, a, b, .62, 2.16, D, t); q = s * .56; p.face([(q, .62, D), (q, .62, 0), (q, 2.16, 0), (q, 2.16, D)][::s], t * .8); q = s * x; p.face([(q, y0, 0), (q, y0, D), (q, y1, D), (q, y1, 0)][::s], t * .45)
        p.sweep(rect(.09, 1.20, s * .48, 1.40), [(0, D), (-.006, D + .010, 1.5), (-.018, D + .002, .7)], t, cap=1)
    quad(p, -x, x, .62, y0, D, t); quad(p, -x, x, y1, 2.16, D, t); p.sweep(rect(.70, .18, 0, .765), [(0, D), (-.006, D + .012, 1.5), (-.020, D + .002, .7)], t, cap=1)
    p.face([(-.56, .62, 0), (.56, .62, 0), (.56, .62, D), (-.56, .62, D)], t * .5)
    p.face([(-x, y0, D), (x, y0, D), (x, y0, 0), (-x, y0, 0)], t * .9); p.face([(-x, y1, 0), (x, y1, 0), (x, y1, D), (-x, y1, D)], t * .3); quad(p, -x, x, y0, y1, .010, BLACK * .15, False)
    p.wrap([(0, 2.16), (.012, 2.175, .8), (.030, 2.20, 1.3), (.034, 2.225, 1.5), (-.02, 2.245, 1.3)], 1.12, D, t * 1.05, top=1.1)
    p.run([(D, .885), (D + .035, .892, 1.2), (D + .040, .912, 1.6), (D, .922, 1.3)], -.47, .47, t * 1.2, 'LR')
    # shutter, stuck a third of the way down
    p.block(.80, .30, .024, 0, 1.71, .185, t * 1.1, 'TLR'); p.sweep(rect(.68, .19, 0, 1.715), [(0, .197), (-.006, .207, 1.5), (-.020, .198, .7)], t, cap=1.05)
    p.mat = 'brass'; p.pipe([(-.07, 1.585, .197), (-.06, 1.585, .230), (.06, 1.585, .230), (.07, 1.585, .197)], .009, GOLD, 4)
    # tray, plate and dome
    with p.stand(-.06, y0 + .006, .130):
        p.sweep(rect(.46, .20), [(-.006, .002, .6), (.010, .016, 1.6), (-.002, .012, .8)], SILVER * .8, cap=.7)
    cloche(p, -.13, y0 + .020, .130, .088, SILVER, 9)
    p.mat = 'walnut'; spindle(p, .095, y0 + .018, .125, [(.030, 0, .7), (.034, .055, 1.1), (.036, .075, 1.5), (.028, .074, .6), (0, .055, .25)], CREAM * 1.1, 8)
    p.face([(.20, y0 + .002, .20), (.285, y0 + .002, .215), (.295, y0 + .002, .145), (.215, y0 + .002, .135)], PAGE * 1.2, False)   # an order, face down
    # the ropes run on; one end comes out over a wheel and hangs beside the case
    for q in (-.335, .335): p.pipe([(q, y0 + .001, .060), (q, y1, .060)], .012, rgb('#9a865c'), 4)
    with p.moved((.66, 2.02, .10), (0, 90, 0)): p.mat = 'brass'; p.turn([(0, -.022), (.075, -.022, .9), (.060, 0, .6), (.075, .022, 1.4), (0, .022, 1.2)], ZINC * .7, 10); p.mat = 'walnut'
    p.block(.055, .10, .13, .60, 2.02, .065, IRON * 1.6, 'B')
    p.pipe([(.66, 1.02, .17), (.665, 1.5, .172), (.66, 2.02, .172), (.66, 2.085, .115), (.66, 2.02, .035), (.655, 1.4, .035), (.66, .80, .04), (.68, .70, .06), (.70, .76, .09), (.68, .80, .10)], .012, rgb('#9a865c'), 4)
    sleeve(p, (.66, 1.02, .17), UP, .012, .07, rgb('#7a6a48'), 6, 1.8)
    return p.done(.28, .25, [((0, 1.35, .35), WARM, .35, .7)], dirt=.7)


def chute():
    """Riveted iron, a flap that never closes, and a shirt that did not want to go down."""
    p = Kit('chute', 37); c, w, h = 1.36, .92, 1.04; t = STEEL * .85
    p.sweep(rect(w, h, 0, c), [(0, 0), (0, .030), (-.008, .036, 1.5)], t, cap=False)
    a, b, u, v = .31, .30, w / 2 - .008, h / 2 - .008  # opening half width, half height
    for q in ([(-u, -v), (u, -v), (a, -b), (-a, -b)], [(u, -v), (u, v), (a, b), (a, -b)], [(u, v), (-u, v), (-a, b), (a, b)], [(-u, v), (-u, -v), (-a, -b), (-a, b)]): p.face([(x, c + y, .036) for x, y in q], [blend(t, RUST, .3 + fuzz(x * 3, y * 4, 5)) for x, y in q])
    for k in range(6):
        for s in (-1, 1): bolt(p, (-.40 + k * .16, c + s * .465, .036), (0, 0, 0), .016, t * 1.5)
    for k in range(1, 5):
        for s in (-1, 1): bolt(p, (s * .405, c - .465 + k * .186, .036), (0, 0, 0), .016, t * 1.5)
    quad(p, -a, a, c - b, c + b, .010, BLACK * .12, False)
    p.sweep(rect(2 * a, 2 * b, 0, c), [(.045, .036), (.045, .058, 1.2), (.030, .068, 1.6), (0, .060, 1.2), (0, .010, .3)], t * 1.1)
    # flap: hinged below, open; cheeks at its sides
    with p.moved((0, c - b + .012, .055), (38, 0, 0)):
        p.sweep(rect(.60, .50, 0, .255), [(0, -.012), (0, .006, 1.2), (-.010, .012, 1.5)], t * 1.2, cap=1.0); p.face([(-.30, .505, -.012), (.30, .505, -.012), (.30, .005, -.012), (-.30, .005, -.012)], t * .5)
        p.sweep(rect(.40, .26, 0, .25), [(0, .012), (-.006, .022, 1.5), (-.020, .014, .7)], t * 1.1, cap=1.05)
        p.mat = 'brass'; p.pipe([(-.09, .425, .012), (-.08, .425, .050), (.08, .425, .050), (.09, .425, .012)], .012, GOLD * .9, 5); p.mat = 'walnut'
    top = (c - b + .012 + .505 * math.cos(math.radians(38)), .055 + .505 * math.sin(math.radians(38)))
    for s in (-1, 1):
        q = [(s * .296, c - b + .02, .060), (s * .296, top[0] - .02, top[1] - .02), (s * .296, c + .19, .060)]; p.face(q[::-s], t * .9); p.face(q[::s], t * .5)
    for x in (-.22, .22): p.pipe([(x - .05, c - b - .010, .068), (x + .05, c - b - .010, .068)], .016, ZINC * .8, 5)
    # the shirt: a collar's worth of cloth in the dark, one arm out over the lip
    y, z = top
    limb(p, [(-.13, c + .10, .06, .10), (-.04, c + .13, .16, .13), (.02, y + .075, z - .10, .115), (.055, y + .055, z + .010, .090), (.080, y - .08, z + .060, .088), (.105, y - .24, z + .055, .092), (.085, y - .36, z + .045, .080), (.060, y - .47, z + .045, .056)], SHEET * .95, 11, .15, .60)
    limb(p, [(.062, y - .455, z + .045, .062), (.058, y - .485, z + .046, .068), (.050, y - .555, z + .050, .072)], SHEET * 1.2, 10, .02, .62)
    p.face(disc(.050, 8, 0, 0, 0) and [(.050 + .066 * math.cos(q), y - .552, z + .050 + .041 * math.sin(q)) for q in (k / 8 * math.tau for k in range(8))], BLACK * .4, False)
    p.stud(.060, y - .520, z + .088, .009, GOLD, .7)
    limb(p, [(-.17, c - .10, .06, .07), (-.16, c + .02, .10, .10), (-.13, y - .02, z - .18, .095), (-.11, y - .01, z - .10, .04)], SHEET * .8, 8, .12, .7)
    return p.done(.28, .26, dirt=.7)


def bells():
    """Eight servants' bells on their springs. One of them has just rung."""
    p = Kit('bells', 38); y, n = 2.46, 8
    p.sweep(rect(2.36, .16, 0, y), [(0, 0), (0, .022), (-.012, .034, 1.5), (-.026, .028, .9)], OAK * 1.1, cap=1)
    p.pipe([(-1.18, y + .115, .030), (1.18, y + .115, .030)], .005, IRON * 2, 3)
    for k in range(n):
        x = -1.01 + k * 2.02 / (n - 1); rung = k == 5; tilt = 34 if rung else (3, -2, 0, 4, -3, 0, 2, -4)[k]
        p.mat = 'brass'
        with p.moved((x, y, .028)): p.turn([(.030, 0, .9), (0, .014, 1.4)], GOLD, 6)
        with p.moved((x, y, 0), (0, 0, tilt)):  # the coil, then the arm that carries the bell
            coil = [((.012 + .010 * t) * math.cos(t * 2.1 + 1.6), (.012 + .010 * t) * math.sin(t * 2.1 + 1.6), .048 + .004 * t) for t in (0, .75, 1.5, 2.25, 3.0, 3.75)]
            p.pipe(coil + [(.020, -.075, .085), (0, -.115, .105)], .0055, GOLD * 1.1, 3)
            s = 1.12 - .045 * k
            with p.moved((0, -.115 - .105 * s, .105)), p.moved(rot=UP):
                p.turn([(.080 * s, 0, 1.7), (.058 * s, .030 * s, .95), (.048 * s, .075 * s, 1.1), (.030 * s, .102 * s, 1.4), (0, .112 * s, 1.3)], GOLD * (1.25 if rung else .72), 9); p.turn([(0, .070 * s, .2), (.078 * s, 0, .35)], GOLD, 9)
                with p.moved(rot=(0, 0, 0) if not rung else (0, 24, 0)): p.turn([(0, -.026 * s, 1.3), (.015 * s, -.010 * s, 1), (.004, .03 * s, .5)], IRON * 1.7, 4)
        p.pipe([(x, y + .012, .046), (x + (.02 if rung else 0), y + .115, .034)], .0035, IRON * 2, 3)
        p.mat = 'walnut'
        with p.moved((x, y + .185, 0), (0, 0, 3 if k == 2 else 0)):
            p.sweep(notched(.11, .085, 0, 0, .014), [(0, 0), (-.004, .009, 1.2)], CREAM * 1.25, cap=1); number(p, str(k + 1), 0, 0, .0105, .044, BLACK if not rung else RED)
    return p.done(.18, .32, dirt=.5)


def timeclock():
    """Everybody has clocked out, except one. One card hangs upside down."""
    p = Kit('timeclock', 39); t = OAK * 1.1; x, y = -.40, 1.56
    p.sweep(rect(.44, .86, x, y), [(.012, 0, .7), (.012, .020), (0, .032, 1.4), (0, .175), (-.014, .190, 1.5), (-.036, .184, .8)], t, cap=1)
    p.wrap([(-.01, y + .43), (.018, y + .445, .8), (.030, y + .475, 1.5), (-.03, y + .515, 1.3)], .44, .185, t * 1.1, x, top=1.1)
    cy = y + .20
    p.mat = 'brass'; p.sweep([(a, b) for a, b, _ in disc(.158, 14, x, cy)], [(0, .184), (-.003, .206, 1.2), (-.018, .206, 1.6), (-.026, .192, .8)], GOLD * .8); p.mat = 'walnut'
    p.face(disc(.135, 14, x, cy, .191), CREAM * 1.45, False)
    for k in range(12): a = k * PI / 6; c, s = math.cos(a), math.sin(a); w, l = (.0055, .030) if k % 3 == 0 else (.003, .018); p.face([(x + c * q + s * u, cy + s * q - c * u, .192) for q, u in ((.124 - l, w), (.124, w), (.124, -w), (.124 - l, -w))], BLACK, False)
    for a, l, w in ((63, .064, .008), (96, .100, .006)): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p.face([(x - c * .02 + s * w, cy - s * .02 - c * w, .194), (x + c * l, cy + s * l, .194), (x - c * .02 - s * w, cy - s * .02 + c * w, .194)], BLACK, False)
    # mouth for the card, lever, bell
    p.mat = 'brass'; p.sweep(rect(.20, .13, x, y - .115), [(0, .184), (-.004, .204, 1.4), (-.020, .212, 1.5), (-.036, .196, .6)], ZINC * .8, cap=.03)
    with p.moved((x + .215, y - .10, .10), SIDE): p.turn([(.040, 0), (.036, .022, 1.4), (0, .028, 1.4)], ZINC, 8)
    p.pipe([(x + .232, y - .10, .10), (x + .240, y - .19, .15), (x + .240, y - .28, .20)], lambda q: .012 - .003 * q, ZINC * 1.1, 5); p.globe(x + .240, y - .295, .207, .024, BLACK * 3, 6, 4)
    p.sweep(rect(.27, .15, x, y - .305), [(0, .184), (-.005, .192, 1.4)], GOLD * .55, cap=.8); p.mat = 'walnut'; hall.keyhole(p, x, y - .305, .191, .36, GOLD)
    # rack
    rx, cols, rows = .36, 3, 5
    p.sweep(rect(.74, 1.06, rx, 1.56), [(0, 0), (0, .035), (-.012, .046, 1.5), (-.030, .040, .8), (-.030, .016, .6)], t, cap=.55)
    for i in range(cols):
        for j in range(rows):
            cx, cyy = rx + (i - 1) * .222, 1.155 + j * .190
            up = (i, j) == (1, 3); out_ = (i, j) == (2, 1)
            if not out_:
                z = .030; lift = .012 * ((i * 7 + j * 3) % 3); lean = (-2.5, 1.5, 0, 2)[(i + 2 * j) % 4] + (4 if up else 0)
                with p.moved((cx, cyy + .055 + lift + (.012 if up else 0), z), (0, 0, lean)):
                    tone = CREAM * rng.uniform(1.15, 1.45); quad(p, -.088, .088, -.075, .085, 0, tone, False)
                    q = (.052, .076) if not up else (-.022, -.002)
                    quad(p, -.080, .080, *q, .001, RED * 1.3 if up else GREEN, False)
                    if not up:
                        for m in range(2): quad(p, -.076, .076 - .05 * ((i + j + m) % 3), .034 - m * .020, .038 - m * .020, .001, BLACK * 3, False)
                    else: number(p, '13', 0, .042, .001, .036, RED)
            p.run([(.016, cyy - .045), (.052, cyy - .042, 1.1), (.056, cyy + .024, 1.3), (.050, cyy + .030, 1.7), (.036, cyy + .026, .7)], cx - .105, cx + .105, t * 1.15)
    p.pipe([(x - .10, y + .50, .06), (x - .10, 2.24, .05), (x - .10, 2.28, .02), (x - .10, 2.28, 0)], .012, IRON * 1.8, 4)
    return p.done(.22, .30, dirt=.6)


def boiler_small():
    p = Kit('boiler_small', 40); c, r = .435, .385; t = rgb('#4c4238')
    tone = lambda a, y: blend(t, RUST, .2 + 1.2 * fuzz(a * 2, y * 2.4, 7))
    for turn, w, off in ((0, .98, .82), (90, .80, .49), (-90, .80, .49)):   # brick footing
        with p.moved((0, 0, .42), (0, turn, 0)):
            z = .40 if turn == 0 else .49
            for j in range(2):
                m = 4
                for k in range(m): a, b = -w / 2 + k * w / m, -w / 2 + (k + 1) * w / m; quad(p, a + .004, b - .004, .004 + j * .075, .074 + j * .075, z, BRICK * rng.uniform(.55, 1.1))
            quad(p, -w / 2, w / 2, 0, .154, z - .006, MORTAR)
    p.face([(-.49, .154, .82), (.49, .154, .82), (.49, .154, .02), (-.49, .154, .02)], rgb('#5c574c') * .8)
    with p.stand(0, 0, c):
        p.turn([(r * 1.03, .154, .6), (r * 1.03, .20, 1.1), (r, .21, .8), (r, .50), (r * 1.022, .505, 1.4), (r * 1.022, .565, 1.0), (r, .57, .7), (r, 1.18, 1.05), (r * 1.022, 1.185, 1.4), (r * 1.022, 1.245, 1.1), (r * .97, 1.29, 1.4), (r * .72, 1.40, 1.2), (r * .28, 1.46, 1.1)], t, 18)
    for y in (.535, 1.215):
        for k in range(13): a = math.radians(-20 + k * 220 / 12); bolt(p, (r * 1.02 * math.cos(a), y, c + r * 1.02 * math.sin(a)), (0, 90 - math.degrees(a), 0), .014, t * 1.7)
    a = math.radians(38);
    for k in range(5): bolt(p, (r * math.cos(a), .66 + k * .115, c + r * math.sin(a)), (0, 52, 0), .013, t * 1.6)
    # fire door, bolted from outside with a poker, just in case
    F = c + r + .035
    p.sweep(rect(.44, .32, 0, .37), [(.012, F - .12), (.012, F - .012, 1.0), (0, F, 1.6), (-.022, F, 1.2), (-.028, F - .014, .5)], IRON * 1.7, cap=.55)
    p.sweep(rect(.34, .23, 0, .37), [(0, F - .014), (0, F + .006, 1.0), (-.010, F + .013, 1.6)], IRON * 1.5, cap=1.0)
    p.mat = 'glow-red'
    for y, w in ((.325, .11), (.350, .115), (.375, .11)): quad(p, -w, w, y - .0055, y + .0055, F + .0145, STONE, False)
    p.mat = 'walnut'
    for x in (-.155, .155): p.pipe([(x, .435, F + .008), (x, .435, F + .036), (x, .475, F + .036), (x, .475, F + .008)], .008, IRON * 2, 4)
    p.pipe([(-.27, .425, F + .024), (.20, .462, F + .024), (.29, .469, F + .024)], .009, ZINC * .7, 5)
    p.pipe([(-.27, .425, F + .024), (-.31, .44, F + .024), (-.31, .39, F + .024), (-.28, .395, F + .024)], .008, ZINC * .7, 4)
    p.face([(-.20, .157, .80), (.17, .157, .81), (.10, .157, .70), (-.14, .157, .71)], BLACK * 1.4, False)
    # flue into the wall
    p.pipe([(0, 1.42, c), (0, 2.45, c), (0, 2.70, c - .03), (0, 2.86, c - .15), (0, 2.90, c - .30), (0, 2.90, 0)], .092, IRON * 1.5, 9)
    for y in (1.50, 2.05): sleeve(p, (0, y, c), UP, .092, .05, IRON * 1.7, 9, 1.14)
    with p.moved((0, 2.90, 0)): p.turn([(.150, 0, .8), (.145, .018, 1.4), (.095, .022, 1.0)], IRON * 1.6, 10)
    # what tells you how it feels: gauge, glass, safety valve
    p.pipe([(-.12, .98, c + r - .04), (-.12, .98, c + r + .022)], .020, GOLD, 5); gauge(p, (-.12, .98, c + r + .004), .080, -30)
    p.mat = 'brass'
    for y in (.78, 1.12): p.pipe([(.16, y, c + r - .06), (.16, y, c + r + .020)], .013, GOLD, 5); p.globe(.16, y, c + r + .020, .022, GOLD, 6, 3)
    p.pipe([(.16, .78, c + r + .020), (.16, 1.12, c + r + .020)], .010, rgb('#8fa39a'), 5)
    p.pipe([(.20, 1.36, c + .06), (.20, 1.50, c + .06)], .022, GOLD, 6); p.pipe([(.20, 1.50, c + .06), (.05, 1.535, c + .16), (-.10, 1.55, c + .26)], .008, GOLD, 4); p.globe(-.10, 1.535, c + .26, .034, IRON * 2, 7, 4)
    p.mat = 'walnut'
    # hot out on the right, cold in on the left
    p.pipe([(r - .03, 1.06, c - .05), (.53, 1.06, c - .05), (.565, 1.10, c - .05), (.565, 1.9, c - .12), (.565, 1.96, c - .16), (.565, 1.96, 0)], .032, COPPER, 6)
    p.pipe([(-r + .03, .34, c - .05), (-.52, .34, c - .05), (-.555, .38, c - .05), (-.555, .84, c - .05), (-.555, .88, c - .09), (-.555, .88, 0)], .030, RUST, 6)
    wheel(p, (-.47, .34, c - .03), (0, 0, 0), .055, RED * 1.2, .07, 6)
    return p.done(.35, .26, [((0, .345, F + .10), np.array([1.6, .30, .10]), 1.1, .42)], dirt=.9)


# ---------------------------------------------------------------- floor and doorway
def grate():
    """Flat on the floor. Under it something has been dropped, and it is not worth fetching."""
    p = Kit('grate', 41); X, Z, y = .6, 1.3, .018
    def floor(x0, x1, z0, z1, h, tone): p.face([(x0, h, z1), (x1, h, z1), (x1, h, z0), (x0, h, z0)], tone, False)
    floor(-X + .02, X - .02, -Z + .02, Z - .02, .002, BLACK * .06)
    p.mat = 'brass'; bar = IRON * 2.1
    ring = lambda o, h: [(-X + o, h, Z - o), (X - o, h, Z - o), (X - o, h, -Z + o), (-X + o, h, -Z + o)]
    for (o0, h0), (o1, h1), t in (((0, 0), (.006, y), .8), ((.006, y), (.05, y), 1.0), ((.05, y), (.052, .003), .35)):
        a, b = ring(o0, h0), ring(o1, h1)
        for i in range(4): p.face([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], bar * t * rng.uniform(.85, 1.15), False)
    n = 25
    for k in range(n):
        z = -Z + .05 + (k + 1) * (2 * Z - .10) / (n + 1); t = bar * rng.uniform(.75, 1.15)
        floor(-X + .05, X - .05, z - .010, z + .010, y - .001, t); p.face([(-X + .05, .003, z + .012), (X - .05, .003, z + .012), (X - .05, y - .001, z + .010), (-X + .05, y - .001, z + .010)], t * .35, False)
    for x in (-.2, .2): floor(x - .014, x + .014, -Z + .05, Z - .05, y + .0005, bar * .95)
    p.mat = 'walnut'
    for s in (-1, 1): floor(s * .5 - .035, s * .5 + .035, -.05, .05, y + .001, BLACK * .3)   # finger holes
    p.mat = 'brass'
    with p.moved((.05, .0045, .43), (-90, 35, 0)): p.face([(a * 1.1, b * 1.1, 0) for a, b in wash.kit.KEY], GOLD * .5, False)
    return p.done(.1, 1, dirt=.35)


def puddle():
    p = Kit('puddle', 42); p.mat = 'brass'
    for cx, cz, size, y in ((0, 0, .58, .006), (.66, .26, .17, .005), (-.58, -.30, .12, .005), (.30, -.44, .08, .005)):
        n, ph = 18 if size > .3 else 9, rng.uniform(0, 6)
        def ring(q, h, tone): return p.add([(cx + q * size * (1 + .20 * math.sin(3 * a + ph) + .08 * math.sin(5 * a)) * math.cos(a), h, cz - q * size * .72 * (1 + .18 * math.cos(2 * a + ph)) * math.sin(a)) for a in (k / n * math.tau for k in range(n))], [tone] * n, False)
        edge, inner = ring(1, .001, rgb('#454539')), ring(.93, y, rgb('#262c24')); mid = p.add([(cx, y + .001, cz)], [rgb('#151a16')], False)
        for k in range(n): j = (k + 1) % n; p.tie((edge + k, edge + j, inner + j, inner + k)); p.tie((mid, inner + k, inner + j))
    return p.done(.1, 1, dirt=0)


def curtain_strips():
    """A boarded partition across the corridor, a steel frame, and the leather that keeps the heat in, tied back on both sides."""
    p = Kit('curtain_strips', 43); W_, ow, oh, D, H_ = 3.25, 1.6, 3.5, .06, 4.8
    paint = rgb('#7f7a62')
    def shade(x, y): return (paint if y > 1.3 else DEEP * 2.2) * (1 + .35 * fuzz(x * 2, y * 1.3, 4))
    def boards(x0, x1, y0, y1, m):
        for k in range(m):
            a, b = x0 + (x1 - x0) * k / m, x0 + (x1 - x0) * (k + 1) / m; g, f = .004, rng.uniform(.82, 1.1)
            for z in (D, -D):
                q = [(a + g, y0, z), (b - g, y0, z), (b - g, y1, z), (a + g, y1, z)]; q = q if z > 0 else q[::-1]; p.face(q, [shade(x, (y0 + y1) / 2) * f * (.7 if y < .1 else 1) for x, y, _ in q])
    for s in (-1, 1):
        a, b = sorted((s * (ow + .10), s * W_))
        for y0, y1 in ((0, 1.27), (1.33, H_)): boards(a, b, y0, y1, 8)
        for z in (D, -D): q = [(a, 1.27, z * 1.35), (b, 1.27, z * 1.35), (b, 1.33, z * 1.35), (a, 1.33, z * 1.35)]; p.face(q if z > 0 else q[::-1], OAK * 1.1); q = [(a, 0, z - .004 * np.sign(z)), (b, 0, z - .004 * np.sign(z)), (b, H_, z - .004 * np.sign(z)), (a, H_, z - .004 * np.sign(z))]; p.face(q if z > 0 else q[::-1], BLACK, False)
    boards(-ow - .10, ow + .10, oh + .13, H_, 16)
    for z in (D - .004, .004 - D): q = [(-1.7, oh, z), (1.7, oh, z), (1.7, H_, z), (-1.7, H_, z)]; p.face(q if z > 0 else q[::-1], BLACK, False)
    way = [(ow, 0), (ow, oh), (-ow, oh), (-ow, 0)]
    p.sweep(way, [(.14, -.05), (.14, -.10, .8), (.128, -.115, 1.4), (.02, -.115, 1.0), (0, -.10, 1.4), (0, .10, .9), (.02, .115, 1.4), (.128, .115, 1.0), (.14, .10, 1.5), (.14, .05, .8)][::-1], STEEL * 1.1, False)
    for s in (-1, 1):
        for z in (-1, 1):
            for k in range(7): bolt(p, (s * (ow + .075), .25 + k * .5, z * .115), (0, 0, 0) if z > 0 else BACK, .018, STEEL * 1.5)
    # rail with the hooks the middle strips once hung on
    p.pipe([(-1.98, oh + .13, .20), (1.98, oh + .13, .20)], .022, IRON * 1.9, 6)
    for x in (-1.98, -.7, .7, 1.98): p.block(.05, .10, .14, x, oh + .13, .13, IRON * 1.7, 'B')
    for x in (-1.1, -.88, -.36, -.1, .22, .42, 1.0, 1.2): p.pipe([(x, oh + .155, .20), (x + .01, oh + .10, .222), (x + .012, oh + .055, .205), (x + .008, oh + .07, .18)], .006, IRON * 2.2, 3)
    for s in (-1, 1):
        for k in range(5):
            top_x, low, tone = 1.535 + k * .125, .08 + .07 * ((k * 3) % 4), HIDE * (.62 + .22 * ((k * 2) % 5))
            tie, wide = 1.66 + k * .040, .125
            line = [(low, 1.61 + k * .105, .20 + .026 * ((k * 2) % 5), 1.0), (.55, 1.615 + k * .095, .19 + .024 * ((k * 2) % 5), 1.0), (1.12, tie, .165 + .022 * k, .80), (1.30, tie, .160 + .020 * k, .72), (1.55, tie - .01, .170 + .018 * k, .82), (2.40, 1.57 + k * .100, .19 + .012 * k, 1.0), (3.10, top_x + .01, .20 + .008 * k, .97), (oh + .15, top_x, .205 + .006 * k, 1.0)]
            rows = []
            for y, x, z, w in line:
                h = wide / 2 * w; lo, hi = max(1.47, x - h), x + h; bend = .035 * (1.2 - w); rows.append([(s * u, y, z + v) for u, v in ((lo, bend * .4), ((lo + hi) / 2, -bend + .012), (hi, bend))][::s])
            p.grid(rows, lambda j, i, t=tone: t * (.55, 1.25, .95)[i] * (.80 + .05 * j), back=True)
        # the strap that holds them, and its cleat
        loop = [(s * u, 1.30 + .02 * v, z) for u, z, v in ((1.60, .12, 0), (1.585, .20, 1), (1.62, .285, 1), (1.78, .310, 0), (1.90, .265, -1), (1.92, .16, 0), (1.90, .11, 0))]
        p.pipe(loop, .016, rgb('#8d7850'), 4); p.pipe([(s * 1.80, 1.29, .300), (s * 1.81, 1.16, .315), (s * 1.79, 1.02, .300)], .012, rgb('#8d7850'), 4)
        p.mat = 'brass'; p.pipe([(s * 1.93, 1.40, .12), (s * 1.93, 1.36, .155), (s * 1.93, 1.24, .155), (s * 1.93, 1.20, .12)], .012, GOLD * .8, 4); p.mat = 'walnut'
    return p.done(.28, .28, dirt=.7)


# ---------------------------------------------------------------- export and checks
NAMES = ['tiles', 'tiles_broken', 'downpipe', 'pipes', 'duct', 'slab', 'staffdoor_a', 'staffdoor_b', 'bulb_cage', 'shelf_supplies', 'crates', 'mop', 'trunk_stack', 'dumbwaiter', 'chute', 'bells', 'timeclock', 'boiler_small', 'grate', 'puddle', 'curtain_strips']
MAKERS = [tiles, lambda: tiles('tiles_broken', True), downpipe, pipes, duct, slab, staffdoor_a, staffdoor_b, bulb_cage, shelf_supplies, crates, mop, trunk_stack, dumbwaiter, chute, bells, timeclock, boiler_small, grate, puddle, curtain_strips]
BASIC = ('tiles', 'tiles_broken', 'downpipe', 'pipes', 'duct', 'slab')
hall.NAMES, hall.CENTRED = NAMES, ('duct', 'slab', 'grate', 'puddle', 'curtain_strips')
hall.SOLID = ('shelf_supplies', 'crates', 'mop', 'trunk_stack', 'boiler_small')
hall.LIMITS = {**{n: 1600 for n in NAMES}, **{n: 900 for n in ('tiles', 'tiles_broken', 'downpipe', 'duct', 'staffdoor_a', 'staffdoor_b')}, 'pipes': 600, 'slab': 300}


def corridor_checks():
    """What the game counts on: the middle stays open, hanging parts keep their heights, floor parts stay flat, ends match."""
    raw, head, data = hall.read(GLB); bad = []; at = {}
    for node in head['nodes']: at[node['name']] = np.concatenate([data(q['attributes']['POSITION']) for q in head['meshes'][node['mesh']]['primitives']]).astype(float)
    k = 6.5 / 10.5
    for n in ('duct', 'slab'):
        v = at[n]; middle = v[np.abs(v[:, 0] * k) < 1.45]; print(f'CHECK {n}: lowest {v[:, 1].min():.3f}, in the middle {middle[:, 1].min():.3f}')
        if v[:, 1].min() < 3.7: bad.append(n + ' hangs too low')
    v = at['curtain_strips']; low = v[v[:, 1] < 3.499]; print(f'CHECK curtain_strips: opening |x| < {np.abs(low[:, 0]).min():.3f} below 3.5 m')
    if np.abs(low[:, 0]).min() < 1.45: bad.append('curtain in the way')
    if at['grate'][:, 1].max() > .0201: bad.append('grate too high')
    if at['puddle'][:, 1].max() > .0101: bad.append('puddle too high')
    a, b = (at['pipes'][np.abs(at['pipes'][:, 0] - s * 1.625) < 1e-4][:, 1:] for s in (-1, 1)); far = max(float(np.linalg.norm(u[:, None] - v[None], axis=2).min(1).max()) for u, v in ((a, b), (b, a)))
    print(f'CHECK ends of the pipes match within {far * 1000:.2f} mm, {len(a)} and {len(b)} points')
    if far > .001: bad.append('pipes have a seam')
    for n in NAMES:  # footprint on the ground: everything below 1.9 m
        v = at[n]; v = v[v[:, 1] < 1.9]
        if len(v) and n not in ('grate', 'puddle', 'slab', 'duct', 'pipes', 'bells'): print(f'  footprint {n}: x {v[:, 0].min():.2f}..{v[:, 0].max():.2f}, z {v[:, 2].min():.2f}..{v[:, 2].max():.2f}'); bad += [f'{n} too deep'] if v[:, 2].max() > .905 else []
    if len(raw) > 9e5: bad.append(f'file {len(raw) / 1e6:.3f} MB')
    print('CHECK corridor:', bad or 'all good')


# ---------------------------------------------------------------- a corridor, 6.5 x 20 m, laid out by the same rules as in src/world/hallway.js
W, L = 6.5, 20.0
LEFT = {0: ['shelf_supplies'], 1: ['staffdoor_a'], 2: ['timeclock'], 3: ['boiler_small'], 4: ['chute'], 5: ['trunk_stack']}
RIGHT = {0: ['crates'], 1: ['dumbwaiter'], 2: ['staffdoor_b'], 3: ['mop', 'bells'], 4: ['staffdoor_a'], 5: ['chute']}


def plan():
    out, count = [], round(L / 3.25); pitch = L / count; lines, middles = [-pitch * (i + 1) for i in range(count - 1)], [-pitch * (i + .5) for i in range(count)]
    for side, turn, extras in ((-1, 90, LEFT), (1, -90, RIGHT)):
        x = side * W / 2
        for k, z in enumerate(middles):
            out += [('tiles_broken' if (side, k) in ((-1, 2), (1, 3), (-1, 4)) else 'tiles', x, z, turn, (pitch - .24) / 3, 1, 0), ('pipes', x, z, turn, (pitch + .02) / 3.25, 1, 0)]
            for name in extras.get(k, ()): out.append((name, x - side * (.10 if name in hall.SOLID else .07 if 'door' in name else .02), z, turn, 1, 1, 0))
        for i, z in enumerate(lines):
            out.append(('downpipe', x, z, turn, 1, 1, 0))
            if i % 2 == (side > 0): out.append(('bulb_cage', x - side * .21, z, turn, 1, 1, 2.75))
    for z in lines: out.append(('duct', 0, z, 0, W / 10.5, 1, 0))
    for z in middles: out.append(('slab', 0, z, 0, W / 10.5, (pitch - .36) / 3.2, 0))
    for z, turn in ((-L, 0), (0, 180)):
        for s in (-1, 1): out += [('tiles', s * (W / 4 + .76), z, turn, (W / 2 - 1.52) / 3, 1, 0), ('pipes', s * W / 4, z, turn, (W / 2 + .02) / 3.25, 1, 0)]
    return out + [('grate', 0, -6.4, 0, 1, 1, 0), ('puddle', .9, -10.6, 20, 1, 1, 0), ('puddle', -1.0, -3.4, 200, 1, 1, 0), ('curtain_strips', 0, -13.95, 0, 1, 1, 0)]


def scenes(count):
    scene = bpy.context.scene
    for mat in list(bpy.data.materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; shader = nodes['Principled BSDF']
        if mat.name.startswith('glow'): shader.inputs['Emission Strength'].default_value = 5 if mat.name == 'glow-lamp' else 2.2; continue
        col = nodes.new('ShaderNodeVertexColor'); col.layer_name = 'Col'; links.new(col.outputs['Color'], shader.inputs['Base Color'])
    wall, ground, ceiling = plain('plaster', '#8b8266', .9), plain('concrete', '#35342e', .75), plain('ceiling', '#2a2620', .9)
    room = group('corridor'); shell_of_room(room, W, L, wall, ground, ceiling)
    used = plan()
    for name, x, z, turn, sx, sz, y in used: put(name, x, z, turn, sx, y, room).scale.y = sz
    basic = sum(count[n][0] for n, *_ in used if n in BASIC); kinds = {n for n, *_ in used}
    print(f'CHECK corridor: {len(used)} placements, {basic} triangles of walls and ceiling, {sum(count[n][0] for n, *_ in used)} in all, {sum(count[k][1] for k in kinds)} draw calls if every part is instanced')
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'src', 'assets', 'rooms', 'furniture-wood.glb')); fresh = [o for o in bpy.data.objects if o not in before]; keep = []
    for o in fresh:
        top = o
        while top.parent: top = top.parent
        if o.type == 'MESH' and top.name.split('.')[0] in ('doorframe', 'doorleaf'):
            for m in o.data.materials:
                if not any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in m.node_tree.nodes): a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = o.data.color_attributes[0].name; m.node_tree.links.new(a.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            keep.append((o.data, o.matrix_world.copy()))
    for o in fresh: bpy.data.objects.remove(o)
    for z, turn in ((-L + .14, 0), (-.14, 180)):
        for d, m in keep: o = bpy.data.objects.new('game_door', d); o.matrix_world = Matrix.Translation((0, -z, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ m; room.objects.link(o)
    for name, x, z, turn, sx, sz, y in used:
        if name == 'bulb_cage': light(room, x - math.copysign(.32, x), 2.72, z, 78, '#dfe08c', .10)
    for z in (-2.0, -L / 2, -L + 2.4): light(room, 0, 3.2, z, 34, '#b9c98a', .35, False)
    show = group('pieces'); studio = group('studio lamps')
    shelf = [[('boiler_small', 1.7), ('shelf_supplies', 2.8), ('crates', 2.0), ('mop', 1.6), ('trunk_stack', 1.9), ('dumbwaiter', 1.9), ('chute', 1.4), ('timeclock', 1.9)], [('staffdoor_a', 1.8), ('staffdoor_b', 1.8), ('tiles', 3.4), ('tiles_broken', 3.4), ('downpipe', 1.0), ('bells', 2.8)], [('curtain_strips', 7.2), ('pipes', 3.6), ('bulb_cage', .8), ('grate', 1.8), ('puddle', 1.8)], [('duct', 11.4)], [('slab', 11.4)]]
    for row, y, xx in zip(shelf, (0, 3.6, 7.6, 9.6, 11.6), (60, 60, 60, 60, 60)):
        x = xx - sum(w for _, w in row) / 2
        for name, w in row:
            o = put(name, x + w / 2, 0, 0, 1, y + {'pipes': -2.2, 'bulb_cage': 1.6, 'duct': 0, 'slab': 0}.get(name, 0), show); x += w
            if name in ('grate', 'puddle'): o.rotation_euler, o.location.z = (math.radians(70), 0, 0), y + 2.0
    for x, y, z, watts in ((53, 6, 8, 900), (60, 8, 9, 900), (67, 6, 8, 900), (60, 13, 9, 900), (60, 2, 9, 700)): light(studio, x, y, z, watts, '#fff0d0', .4, False)
    for name in NAMES: bpy.data.objects.remove(bpy.data.objects[name])
    world = bpy.data.worlds.new('world'); world.use_nodes = True; scene.world = world
    world.node_tree.nodes['Background'].inputs[0].default_value = (.24, .27, .16, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .42
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); scene.collection.objects.link(cam); scene.camera = cam
    scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 12; scene.view_settings.view_transform = 'AgX'; scene.render.image_settings.file_format = 'PNG'
    return scene, cam, {'corridor': room, 'pieces': show, 'studio lamps': studio}


SHOTS_ = {
    'entrance': (('corridor',), (0, 1.7, -.9), (0, 1.9, -12), 68, 1280, 720), 'middle': (('corridor',), (.9, 1.7, -8.2), (-1.2, 1.75, -16), 68, 1280, 720), 'back': (('corridor',), (-.4, 1.7, -18.6), (.3, 1.9, -8), 68, 1280, 720),
    'left': (('corridor',), (1.9, 1.7, -2.6), (-3.2, 1.55, -5.6), 66, 1280, 720), 'right': (('corridor',), (-1.9, 1.7, -7.2), (3.2, 1.6, -10.2), 66, 1280, 720), 'up': (('corridor',), (-.6, 1.7, -3.2), (2.4, 4.0, -8.4), 62, 1280, 720),
    'clock': (('corridor',), (-1.5, 1.7, -7.7), (-3.2, 1.6, -8.5), 52, 1000, 760), 'shelf': (('corridor',), (-1.2, 1.7, -2.6), (-3.2, 1.2, -1.6), 62, 1000, 760), 'chute': (('corridor',), (-1.75, 1.6, -15.6), (-3.2, 1.3, -14.95), 56, 1000, 760),
    'things': (('pieces', 'studio lamps'), (60, 1.6, 17), (60, 1.5, 0), 11.4, 2600, 540), 'walls': (('pieces', 'studio lamps'), (60, 5.4, 17), (60, 5.4, 0), 13.2, 2600, 720), 'large': (('pieces', 'studio lamps'), (60, 10.0, 20), (60, 11.9, 0), 28, 1900, 1100)}


def pictures(scene, cam, groups):
    def aim_at(at, aim): cam.location = (at[0], -at[2], at[1]); cam.rotation_euler = (Vector((aim[0], -aim[2], aim[1])) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    for name in os.environ.get('SHOTS', ','.join(SHOTS_)).split(','):
        if name not in SHOTS_: continue
        rooms, at, aim, angle, wide, high = SHOTS_[name]
        for key, g in groups.items(): g.hide_render = key not in rooms
        aim_at(at, aim); cam.data.angle = math.radians(angle); scene.render.resolution_x, scene.render.resolution_y = wide, high
        scene.render.filepath = os.path.join(ROOT, 'pictures', f'service-{name}.png'); bpy.ops.render.render(write_still=True)
    for g in groups.values(): g.hide_render = False
    aim_at(*SHOTS_['entrance'][1:3]); cam.data.angle = math.radians(68)


def main():
    start(7); white = '#ffffff'
    library.MATS = {'walnut': material('walnut', white, .62), 'brass': material('brass', white, .38, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-red': material('glow-red', '#4a0f08', .6, emit='#8f1f0c')}
    for make in MAKERS: hall.snap(make())
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False,
                              export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    count = hall.check(); corridor_checks()
    if os.environ.get('SHOTS') == 'none': return
    got = scenes(count); os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); pictures(*got)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'service-corridor.blend'), compress=True)


if __name__ == '__main__':
    main()
