"""The Little Theatre: you come in on the stage, from behind, and the house is full. Run with

    blender --background --factory-startup --threads 2 --python blender/theatre_room.py

Same conventions as library.py and lobby_room.py, whose helpers are reused: metres, Z up, front toward -Y (= +Z in the game);
plan positions are (x, d), d = distance from the entrance = -z. One-off pieces are drawn in the room's own frame (x, d, height).

Everybody in the audience is a suit of evening clothes with nobody in it, and every one of them is turned to the stage.
The scenery on that stage is a painted hotel corridor. It runs, in false perspective, to the real door the players came through:
the house has been watching that door. One seat is free, and somebody has laid the players' own cap on it.
"""
import sys
sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lobby_room import *

W, L, H = lib.W, lib.L, lib.H = 24.0, 36.0, 9.5
STEP = lib.STEP = .25
T = F + .06
B = 4.2                                    # one bay of the side walls
PRO0, PRO1 = 10.2, 10.8                    # the proscenium wall
BACK = PRO1 + 5 * B                        # where the dress circle begins
T1, T2, TOP, CZ = 3.55, 6.20, 8.30, 9.24   # undersides of both tiers of boxes, their cornice, the ceiling
OPEN, HEAD = 5.6, 6.3                      # half width and height of the stage opening
PASS = (7.95, 10.25, 2.95)                 # the pass doors beside it
FOOT = 12.35                               # the footlights
MIDC = 21.4                                # chandelier and painted ceiling
STAGE = (0, 8.4)                           # where everybody looks
DRAFT = os.path.join(tempfile.gettempdir(), 'theatre-room-draft')
BAD = br.BAD
CREAM, PLUSH, LINING, CANVAS, BRICK = rgb('#b9a47a'), rgb('#6e1430'), rgb('#6e4a34'), rgb('#8c7c5c'), rgb('#7f5442')
PLANK, KID, COATS, ROSE, SEA, IVORY, VIOLET = rgb('#6a4a30'), rgb('#d9ccb0'), rgb('#17161c'), rgb('#9c4a5c'), rgb('#2f7168'), rgb('#c0a870'), rgb('#5c3f78')
NAVY, PEARL, VOID = rgb('#1b2848'), rgb('#e2d8c0'), rgb('#0a0706')

# ---------------------------------------------------------------- the stalls
CURVE, PITCH, SEAT, N, X0 = .009, 1.12, .70, 9, 1.78
BLOCKS = [(15.22, [.06, .24, .42, .60]), (22.25, [.30, .49, .68, .87, 1.06, 1.25])]
X1 = X0 + N * SEAT
FREE = (0, 0, -1, 0)                       # block, row, side, seat


def row_d(b, k, x, at=.62): return BLOCKS[b][0] + at + k * PITCH - CURVE * x * x


# ---------------------------------------------------------------- helpers
def fabric(p, rows, tones, eye, back=None, ao=True):
    """Cloth: rows of points, looked at from `eye`; `back` gives the tones of the other side."""
    k, i = (len(rows) - 1) // 2, (len(rows[0]) - 1) // 2; a, b, c = Vector(rows[k][i]), Vector(rows[k][i + 1]), Vector(rows[k + 1][i]); turn = (b - a).cross(c - a).dot(Vector(eye) - a) < 0
    for way, tt in ((turn, tones), (not turn, back)):
        if tt is None: continue
        ids = [p.add(r, t, ao) for r, t in zip(rows, tt)]
        for u, v in zip(ids, ids[1:]):
            for j in range(len(rows[0]) - 1): f = (u + j, u + j + 1, v + j + 1, v + j); p.tie(f[::-1] if way else f)


def oval(rx, ry, cy, z, n=8, dz=None): return [(rx * math.cos(a), cy + ry * math.sin(a), z + (dz(a) if dz else 0)) for a in (k / n * math.tau for k in range(n))]


def loft(p, rings, tones, inward=False):
    n = len(rings[0]); ids = [p.add(r, t if isinstance(t, list) else [t] * n) for r, t in zip(rings, tones)]
    for a, b in zip(ids, ids[1:]):
        for i in range(n): j = (i + 1) % n; f = (a + i, a + j, b + j, b + i); p.tie(f[::-1] if inward else f)
    return ids


def limb(p, pts, radii, tone, sides=5): p.pipe(pts, lambda t: float(np.interp(t * (len(radii) - 1), range(len(radii)), radii)), tone, sides)


def end(p, at, way, r, tone=VOID, n=5):
    """The dark mouth of a sleeve or a glove."""
    q = Vector(way).to_track_quat('Z', 'X'); p.face([tuple(Vector(at) + q @ Vector((r * math.cos(a), r * math.sin(a), 0))) for a in (k / n * math.tau for k in range(n))], tone, False)


def bunch(p, x0, x1, z0, z1, y, n, tone, eye, deep=.05, waist=None, seed=1, back=None, rows=(0, .3, .65, 1)):
    """A gathered hanging. waist(t) -> (x0, x1) lets it be tied back."""
    r = random.Random(seed); fold = [r.uniform(.6, 1.2) for _ in range(n + 1)]; g, t1, t2 = [], [], []
    for t in rows:
        a, b = waist(t) if waist else (x0, x1)
        g.append([(a + (b - a) * i / n, y - (deep * fold[i] if i % 2 else 0) * (1 if eye[1] < y else -1), z1 + (z0 - z1) * t) for i in range(n + 1)])
        t1.append([tone * (1.35 if i % 2 else .45) * (1.15 - .35 * t) for i in range(n + 1)])
        if back is not None: t2.append([back * (.6 if i % 2 else 1.15) * (1.1 - .3 * t) for i in range(n + 1)])
    fabric(p, g, t1, eye, t2 if back is not None else None)


# ---------------------------------------------------------------- floors
def boards():
    """4 x 4.2 m of stage, scuffed by a hundred years of scenery."""
    p = Piece('boards'); r = random.Random(4); n, d = 13, 4.2; w = 4 / n; quad(p, -2, 2, -d / 2, d / 2, .001, BLACK, False)
    for i in range(n):
        j = r.uniform(-1.3, 1.3)
        for a, b in ((-d / 2, j), (j, d / 2)):
            x, t = -2 + i * w, PLANK * r.uniform(.75, 1.15); p.face([(x + .007, a + .004, .005), (x + w - .007, a + .004, .005), (x + w - .007, b - .004, .005), (x + .007, b - .004, .005)], [t * (1 + .5 * fuzz(x + u, v, 5)) for u, v in ((0, a), (w, a), (w, b), (0, b))], False)
    return done(p, .1, 1, grime=.5)


def carpet():
    """4 x 3.9 m of the auditorium's carpet: keys and lozenges, worn."""
    p = Piece('carpet'); d = 3.9; lp.sheet(p, -2, 2, -d / 2, d / 2, .003, 2, 2, lambda x, y: WINE * .60 * (1 + .35 * fuzz(x * .9, y * .9, 2)))
    for i in range(4):
        for j in range(4):
            x, y = -1.5 + i, -d / 2 + (j + .5) * d / 4
            if (i + j) % 2: kite(p, x, y, .006, .15, .20, GILT * .42); kite(p, x, y, .008, .09, .12, WINE * .45)
            else: kite(p, x, y, .006, .055, .075, rgb('#2c4a44') * .9)
    return done(p, .1, 1, grime=.5)


# ---------------------------------------------------------------- the stage house
BW = 3.4


def brick():
    """One bay of the stage house: bricks under old black paint."""
    p = Piece('brick'); r = random.Random(9)
    with p.wall((0, -F, 0)):
        lp.sheet(p, -BW / 2, BW / 2, 0, H, 0, 3, 7, lambda x, y: BRICK * (.85 if y < 1.7 else 1.45) * (1 + .5 * fuzz(x, y, 4)) * (1 - .06 * y))
        for k in range(34):
            j = r.randint(0, 30) if k < 28 else r.randint(0, 60); y = .08 + j * .152; x = -BW / 2 + .06 + r.randint(0, 9) * .335 + (.16 if j % 2 else 0); w = min(.31, BW / 2 - x - .01)
            if w > .12 and y < H - .2: quad(p, x, x + w, y, y + .13, .012, BRICK * r.uniform(.6, 1.7) * (.65 if y < 1.7 else 1))
        for y, h, o in ((0, .16, .05), (1.70, .05, .02)): p.box((BW, h, o), (0, y + h / 2, o / 2), DARK * 1.5, 'BLRD')
    return done(p, .3, .5, grime=.7)


VP = 1.7


def flat(p, s, xi, xo, d, h, kind):
    """One wing. Toward the house: a corridor wall in false perspective. Toward the entrance: bare canvas on its frame."""
    Y = lambda x, a: min(h, VP + (a - VP) * x / xo); eye = (0, d + 60, 2); dim = lambda x: .62 + .55 * (x - xi) / (xo - xi)
    def q(a, b, y0, y1, t, z, ink=(1, 1)): aim(p, [(s * a, d + z, Y(a, y0)), (s * b, d + z, Y(b, y0)), (s * b, d + z, Y(b, y1)), (s * a, d + z, Y(a, y1))], [t * dim(a) * ink[0], t * dim(b) * ink[0], t * dim(b) * ink[1], t * dim(a) * ink[1]], eye, False)
    paper, rail_ = rgb('#7a2430'), rgb('#7a4a2c')
    aim(p, [(s * xi, d, 0), (s * xo, d, 0), (s * xi, d, Y(xi, 0))], WINE * .55, eye, False)
    q(xi, xo, 0, .32, DARK * 1.2, 0); q(xi, xo, .32, 1.30, rail_ * .75, 0); q(xi, xo, 1.30, 1.46, GILT * .75, 0); q(xi, xo, 1.46, 4.70, paper * .9, 0, (1.15, .75)); q(xi, xo, 4.70, 5.15, rail_, 0); aim(p, [(s * xi, d, Y(xi, 5.15)), (s * xo, d, Y(xo, 5.15)), (s * xo, d, h), (s * xi, d, h)], rgb('#3a3024'), eye, False)
    n = 8; g = [xi * (xo / xi) ** (k / n) for k in range(n + 1)]
    door = {0: (3, 6), 1: None, 2: (1, 4)}[kind]
    for k in range(n):
        if door and door[0] <= k < door[1]: continue
        if k % 2 == 0: q(g[k], g[k + 1], 1.46, 4.70, paper * 1.35, .004, (1.15, .75))
        q(g[k] + .04, g[k + 1] - .04, .44, 1.18, rail_ * 1.05, .004)
    if door:
        a, b = g[door[0]], g[door[1]]; q(a, b, 0, 3.55, GILT * .55, .008); q(a + .06, b - .06, 0, 3.42, DARK * 1.5, .012)
        for y0, y1 in ((.35, 1.35), (1.65, 3.1)): q(a + .20, b - .20, y0, y1, rail_ * .95, .016)
        q(a + .085, a + .15, 1.42, 1.56, BRASS * 1.5, .018)
    else:
        a, b = g[3], g[5]; m = (a + b) / 2; ring = lambda k_, u: [(s * (m + (b - a) * .52 * k_ * math.cos(t)), d + u, Y(m, 2.95) + .62 * k_ * math.sin(t)) for t in (j / 12 * math.tau for j in range(12))]
        aim(p, ring(1, .010), GILT * .9, eye, False); aim(p, ring(.84, .014), rgb('#2a2018'), eye, False); c = Y(m, 2.95)
        aim(p, [(s * (m + u), d + .018, c + v) for u, v in ((-.20, -.42), (.20, -.42), (.17, -.14), (.05, -.05), (-.05, -.05), (-.17, -.14))], COATS * 1.6, eye, False); aim(p, [(s * (m + u), d + .022, c + v) for u, v in ((-.045, -.06), (0, -.22), (.045, -.06))], PEARL * .7, eye, False)
        aim(p, [(s * (m + u), d + .020, c + v) for u, v in ((-.14, .20), (.14, .20), (.14, .23), (.08, .23), (.075, .40), (-.075, .40), (-.08, .23), (-.14, .23))], COATS * 1.6, eye, False)
    x = g[7]; aim(p, [(s * (x + .20 * math.cos(t)), d + .008, Y(x, 2.7) + .26 * math.sin(t)) for t in (j / 9 * math.tau for j in range(9))], paper * 2.1, eye, False); aim(p, [(s * (x + u), d + .012, Y(x, 2.7) + v) for u, v in ((0, -.16), (.07, .02), (0, .20), (-.07, .02))], rgb('#ffe0a0'), eye, False)
    # Behind: what the audience is not meant to see.
    m, w, y = s * (xi + xo) / 2, xo - xi, d - .05; back = (0, d - 60, 2)
    nx, nz = 5, 7; through = lambda x, z: (.55 if door and g[door[0]] < x < g[door[1]] and z < Y(x, 3.5) else 1.0) * (.62 if z < Y(x, 1.4) else 1.0) * (.72 if z > Y(x, 4.8) else 1.0); linen = rgb('#94764a')
    cell_ = [[(s * (xi + w * i / nx), d - .03, .02 + (h - .02) * j / nz) for i in range(nx + 1)] for j in range(nz + 1)]; fabric(p, cell_, [[linen * through(abs(x), z) * (.95 + .5 * fuzz(x * 1.3 + 9 * kind, z * 1.1, 6)) * (.8 + .06 * z) for x, _, z in row] for row in cell_], back, None, False)
    for k in range({(0, -1): 9, (1, 1): 5, (0, 1): 2}.get((kind, s), 0)):  # somebody has been counting, in chalk, five by five
        u, v = xi + .42 + .46 * (k % 3), 2.32 - .34 * (k // 3) + .03 * (k % 2)
        for j in range(5): a_, b_, c_, e_ = (u + .065 * j, v, u + .065 * j + .012, v + .22) if j < 4 else (u - .03, v + .05, u + .23, v + .17); aim(p, [(s * a_, d - .036, b_), (s * (a_ + .016), d - .036, b_), (s * (c_ + .016), d - .036, e_), (s * c_, d - .036, e_)], PEARL * .95, back, False)
    for k in range(9): a_, b_ = (.10, .20) if k % 2 else (.20, .10); z = .5 + k * .5; aim(p, [(s * (xi + a_), y - .024, z), (s * (xi + b_), y - .024, z + .5), (s * (xi + b_), y - .024, z + .522), (s * (xi + a_), y - .024, z + .022)], PEARL * .8, back, False)
    for x in (xi + .045, xo - .045): p.box((.09, .035, h), (s * x, y, h / 2), EDGE * .75, 'BD')
    for z in (.10, h * .34, h * .67, h - .05): p.box((w - .18, .03, .09), (m, y, z), EDGE * .65, 'BLR')
    for x, a in ((xi + .30, 1), (xo - .30, -1)): p.face([(s * x + u, y - .018, z) for u, z in ((-.24, .15 if a * s > 0 else .62), (-.18, .15 if a * s > 0 else .68), (.24, .62 if a * s > 0 else .15), (.18, .68 if a * s > 0 else .15))], EDGE * .7, False)
    aim(p, [(s * xi, d - .07, 0), (s * xi, d + .001, 0), (s * xi, d + .001, h), (s * xi, d - .07, h)], CANVAS * .9, (0, d, 2))
    aim(p, [(s * xo, d - .07, 0), (s * xo, d + .001, 0), (s * xo, d + .001, h), (s * xo, d - .07, h)], CANVAS * .5, (s * 40, d, 2))
    if not kind: return  # the first pair hangs on its lines, so that the way behind it stays wide
    bx = m + s * .25; p.pipe([(bx, y - .03, 2.5), (bx, y - .42, .06)], .026, EDGE * .9, 4); p.box((.26, .20, .13), (bx, y - .40, .065), IRON * 1.5, 'D'); p.pipe([(bx - .07, y - .40, .13), (bx - .05, y - .40, .20), (bx + .05, y - .40, .20), (bx + .07, y - .40, .13)], .010, IRON * 2, 3)


def sandbag(p, x, y, z, s=1.0, tone=CANVAS):
    """Hangs with its neck at z."""
    with p.moved((x, y, z)), scaled(p, s): p.turn([(0, -.62, .5), (.13, -.58, .7), (.175, -.42, .95), (.15, -.20, 1.05), (.055, -.04, .8), (.035, 0, 1.0), (.075, .06, 1.2)], tone * .8, 6); p.turn([(.052, -.045), (.052, .0, 1.4)], PLANK * .6, 6)


def rope(p, a, b, sag=0.0, r=.012, tone=CANVAS * .75, m=1): p.pipe([tuple(Vector(a).lerp(Vector(b), k / m) - Vector((0, 0, 4 * sag * (k / m) * (1 - k / m)))) for k in range(m + 1)], r, tone, 3)


FLATS = [(2.60, 5.05, 2.95, 5.2, 0), (3.45, 6.15, 5.35, 5.7, 1), (4.35, 7.10, 7.75, 6.1, 2)]
GHOST = (2.75, 8.75)
WORK = (0, .80)


def stage():
    """Everything on the stage, in the room's own frame."""
    p = Piece('stage'); r = random.Random(12)
    # The wall round the entrance: the far end of the painted corridor.
    eye = (0, 60, 3); f = lambda x0, x1, z0, z1, t, y=F, t2=None: aim(p, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [t, t, t if t2 is None else t2, t if t2 is None else t2], eye, False)
    paper = rgb('#7a2430'); f(-1.85, 1.85, 5.0, H, BLACK * 1.5); f(-1.85, 1.85, 3.5, 5.0, paper * .8)
    for s in (-1, 1):
        a, b = sorted((s * 1.2, s * 1.85)); f(a, b, 0, 3.5, paper * .6); a, b = sorted((s * 1.62, s * 2.42)); f(a, b, 0, 5.0, paper * .55, F + .03, paper * .8)
        f(a, b, 0, .28, DARK * 1.3, F + .045); f(a, b, .28, 1.2, WOOD * .8, F + .04); f(a, b, 1.2, 1.32, GILT * .7, F + .045); f(a + .10, b - .10, .40, 1.08, WOOD * 1.1, F + .045)
        for q in (a + .13, b - .29): f(q, q + .16, 1.34, 4.98, paper * .95, F + .034)
        for x, w in ((s * 1.62, -s), (s * 2.42, s)): aim(p, [(x, F, 0), (x, F + .03, 0), (x, F + .03, 5.0), (x, F, 5.0)], CANVAS * .6, (x + w * 9, F, 2), False)
        for xi, xo, d, h, kind in FLATS: flat(p, s, xi, xo, d, h, kind)
    f(-2.42, 2.42, 4.98, 5.16, GILT * .6, F + .05); reveal(p, 0, F)
    with p.wall((3.62, FLATS[0][2] - .075, 0)): mask(p, 0, 2.02, 0, .62, -1); p.pipe([(-.14, 2.18, .02), (0, 2.40, .01), (.14, 2.18, .02)], .006, PEARL, 3)
    for k in range(3): p.pipe([(-3.55 + .19 * math.sin(a + k * .3), FLATS[0][2] - .09 - .02 * k, 1.98 + (.30 + .02 * k) * math.cos(a)) for a in (j / 9 * math.tau for j in range(10))], .019, CANVAS * (.9 + .2 * k), 3)
    # The flies: gridiron, borders, battens and the lines that carry them.
    p.face([(-12, F, 9.44), (-12, PRO0, 9.44), (12, PRO0, 9.44), (12, F, 9.44)], BLACK * .8, False)
    for x in np.arange(-10.5, 11, 3.0): p.box((.22, PRO0 - F, .30), (x, (PRO0 + F) / 2, 9.28), DARK * .75, 'TFB')
    for d, z, w in ((3.25, 5.0, 6.4), (5.65, 5.45, 7.0), (8.05, 5.85, 7.6)):
        top = z + 1.7
        for y, e, t in ((d + .004, 60, None), (d - .004, -60, CANVAS)):
            m = 8; xs = [-w + 2 * w * k / m for k in range(m + 1)]
            low = [z + .05 * (k % 2) for k in range(m + 1)]
            tones = lambda k, up: (t * (.55 if k % 2 else .75) * (1.1 if up else .8)) if t is not None else rgb('#6a5436') * (.5 if up else .95) * (1.1 if k % 2 else .85)
            fabric(p, [[(x, y + .05 * (k % 2), top) for k, x in enumerate(xs)], [(x, y + .05 * (k % 2), q) for k, (x, q) in enumerate(zip(xs, low))]], [[tones(k, 1) for k in range(m + 1)], [tones(k, 0) for k in range(m + 1)]], (0, e, 3))
        aim(p, [(-w, d + .07, z + .16), (w, d + .07, z + .16), (w, d + .07, z + .32), (-w, d + .07, z + .32)], GILT * .55, (0, 60, 3), False)
        p.pipe([(-w - .3, d, top + .03), (w + .3, d, top + .03)], .035, EDGE * .7, 4)
        for x in (-w + .4, -w * .33, w * .33, w - .4): rope(p, (x, d, top), (x, d, 9.4))
    for x, d, z, s in ((4.3, 4.35, 4.1, 1.15), (4.75, 4.45, 4.9, .95), (-4.6, 6.7, 4.6, 1.2), (5.0, 6.75, 5.0, 1.0), (7.3, 5.0, 3.9, 1.2), (7.9, 5.0, 4.3, 1.1), (-7.4, 3.2, 3.7, 1.15), (-7.9, 3.25, 4.4, 1.0), (2.75, 9.3, 5.0, .9)): sandbag(p, x, d, z, s); rope(p, (x, d, z + .03), (x, d, 9.4), r=.014)
    # A crescent moon on two wires, for some other play.
    with p.moved((-3.05, 8.95, 4.65), (0, 0, 176)), p.wall():
        n = 9; o = [(.62 * math.cos(a), .62 * math.sin(a)) for a in (math.radians(-118 + 236 * k / n) for k in range(n + 1))]; i = [(-.10 + .52 * math.cos(a) * .80 + .10, .52 * math.sin(a) * 1.05) for a in (math.radians(-104 + 208 * k / n) for k in range(n + 1))]
        i = [(x - .16, y) for x, y in i]; pale = rgb('#cfd2c4')
        for z, turn in ((.03, 1), (-.03, -1)): [p.face([(*q, z) for q in ((o[k], o[k + 1], i[k + 1], i[k])[::turn])], [pale * (.80 + .35 * (1 - k / n)) * (1 if turn > 0 else .95)] * 4, False) for k in range(n)]
        for path_ in (o, i[::-1]): [p.face([(*path_[k], -.03), (*path_[k + 1], -.03), (*path_[k + 1], .03), (*path_[k], .03)], EDGE * .8, False) for k in range(n)]
    for x in (-3.22, -2.86): rope(p, (x, 8.95, 5.1), (x, 8.95, 9.4), r=.008, tone=IRON * 2)
    # The ghost light: every theatre leaves one burning on the empty stage.
    with p.moved((*GHOST, 0)):
        p.turn([(.22, 0, .7), (.23, .03, 1.2), (.08, .06), (.030, .10), (.022, .14), (.022, 1.52), (.045, 1.55, 1.4), (.035, 1.62)], IRON * 1.9, 9)
        for k in range(5): a = k / 5 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(.05 * c, .05 * s, 1.60), (.125 * c, .125 * s, 1.74), (.10 * c, .10 * s, 1.93), (0, 0, 2.00)], .007, BRASS, 3)
        p.mat = 'glow-lamp'; p.turn([(.028, 1.62), (.075, 1.74), (.068, 1.83), (0, 1.88)], PAPER, 8); p.mat = 'walnut'
        p.pipe([(.2, .05, .012), (.55, .5, .012), (.35, .95, .012), (.9, 1.15, .012)], .012, BLACK, 3)
    # Pin rail on the right wall: every line of the flies is made fast here.
    x = 12 - T - .16
    for z in (.92, 1.62): p.box((.12, 4.3, .13), (x, 3.55, z), EDGE * .8, 'R')
    for y in (1.45, 3.55, 5.65): p.box((.10, .12, 1.8), (x + .06, y, .90), DARK * 1.3, 'RD')
    for k in range(13):
        y = 1.65 + k * .32; q = x - .02
        for z in (.92, 1.62): p.pipe([(q, y, z - .16), (q, y, z + .20)], .016, EDGE * 1.2, 3)
        rope(p, (q - .05, y, 1.66), (q + .06, y + r.uniform(-.05, .05), 9.3), r=.012)
        if k % 2 == 0: p.pipe([(q - .09, y + .10 * math.cos(a), 1.32 + .24 * math.sin(a)) for a in (j / 7 * math.tau for j in range(8))], .024, CANVAS * r.uniform(.8, 1.2), 3)
    # The costume rail on the left: nothing but hangers.
    with p.moved((-11.03, 4.35, 0), (0, 0, 88)):
        for s in (-1, 1): p.pipe([(s * .95, 0, .08), (s * .95, 0, 1.78)], .022, BRASS * .8, 4); p.box((.05, .50, .05), (s * .95, 0, .08), IRON * 1.6)
        p.pipe([(-1.0, 0, 1.78), (1.0, 0, 1.78)], .022, BRASS * .9, 5)
        for k in range(8):
            h = -.80 + k * .22 + r.uniform(-.04, .04); a = r.uniform(-24, 24)
            with p.moved((h, 0, 1.79), (0, 0, 90 + a)): p.pipe([(-.20, 0, -.20), (0, 0, -.09), (.20, 0, -.20), (-.20, 0, -.20)], .011, EDGE * 1.1, 3); p.pipe([(0, 0, -.09), (0, 0, -.01), (.03, 0, .025), (.03, 0, 0)], .006, IRON * 3, 3)
        with p.moved((-.45, .12, .012), (0, 0, 30)): p.box((.42, .30, .02), (0, 0, .01), SILK * .9)  # one fallen glove box
    # Hamper, throne, coils of rope and a thunder sheet.
    with p.moved((11.22, 9.10, 0), (0, 0, 90)):
        p.box((1.15, .70, .58), (0, 0, .30), rgb('#8a6638') * .85, 'D'); p.box((1.20, .75, .10), (0, 0, .63), rgb('#8a6638'), 'D')
        for x in (-.38, .38): p.box((.07, .77, .64), (x, 0, .34), LEATHER * .6, 'D')
    with p.moved((-10.35, 1.35, 0), (0, 0, 135)):  # a king's chair of gilded plaster
        p.sweep(rect(.80, .70), [(0, .0, .7), (0, .30), (.03, .33, 1.4), (.03, .42, 1.2), (-.04, .44)], GILT * .7, cap=False); p.sweep(rect(.70, .60), [(0, .44), (-.03, .54, 1.2), (-.10, .56, 1.3)], PLUSH, cap=1.2)
        for s in (-1, 1): p.box((.10, .58, .09), (s * .38, -.04, .78), GILT * .8); p.box((.08, .08, .30), (s * .38, -.28, .60), GILT * .7, 'TD')
        with p.wall((0, .30, 0)): q = arch(.84, 1.55, 0, .44, 6, .55); p.sweep(q, [(0, -.06), (0, .05, 1.1), (-.06, .08, 1.5), (-.10, .03, .8)], GILT * .85, cap=False); p.face([(u, v, .03) for u, v in arch(.64, 1.35, 0, .54, 6, .42)], PLUSH * 1.1); p.face([(u, v, -.06) for u, v in reversed(q)], CANVAS * .5)
    for x, d, m in ((-7.42, 7.62, 3), (7.42, 7.62, 2), (-6.48, 5.28, 2)):
        for k in range(m): p.pipe([((.27 - .02 * k) * math.cos(a) + x, (.27 - .02 * k) * math.sin(a) + d, .03 + .05 * k) for a in (j / 9 * math.tau for j in range(10))], .028, CANVAS * (.6 + .12 * k), 4)
    for x, d, a in ((6.42, 5.42, 20), (6.72, 5.24, 70), (-5.30, 3.02, 40)):  # sandbags standing on the floor
        with p.moved((x, d, 0), (0, 0, a)): p.turn([(.16, 0, .6), (.19, .10, .9), (.16, .30, 1.0), (.05, .42, .8), (.07, .50, 1.2)], CANVAS * .75, 7)
    with p.moved((7.9, 1.0, 0)): p.box((1.5, .02, 2.4), (0, 0, 3.5), rgb('#7a7d80'), 'TD'); [rope(p, (s * .6, 0, 4.7), (s * .6, 0, 9.4)) for s in (-1, 1)]
    with p.moved((*WORK, 4.62)):  # the blue lamp that stagehands work by
        p.turn([(.05, .10, .5), (.30, .0, 1.0), (.31, .02, 1.6), (.10, .20, 1.2), (.05, .30, 1.4), (0, .32)], GREEN * 1.5, 10); p.turn([(0, -.06, 1.6), (.06, -.02, 1.6), (.05, .08, 1.3)], rgb('#cfe0ff'), 8); rope(p, (0, 0, .3), (0, 0, 4.8), tone=BLACK * 2)
    # Footlight trough, and the prompter's box in it.
    for s in (-1, 1): p.box((3.78, .30, .10), (s * 3.67, FOOT, .05), WOOD * .8, 'D'); p.box((3.78, .05, .20), (s * 3.67, FOOT + .15, .10), GILT * .65, 'D')
    prompter(p, -3.02, FOOT - .10)
    # The mark: somebody has chalked where you must stand.
    for a in (45, -45):
        with p.moved((0, STAGE[1] + .5, .012 + .001 * (a > 0)), (0, 0, a + 6)): quad(p, -.30, .30, -.028, .028, 0, PEARL * .75, False)
    return done(p, .4, .30, [((*GHOST, 1.78), WARM, .35, 2.4), ((-3.02, FOOT - .28, .46), WARM, .9, .8)], grime=.5, tiny=.006, area=.03)


def reveal(p, d0, d1):
    """The sides and the head of a door's opening."""
    m = (0, (d0 + d1) / 2, 1.7); aim(p, [(-1.2, d0, 3.5), (1.2, d0, 3.5), (1.2, d1, 3.5), (-1.2, d1, 3.5)], WOOD * .5, m, False); [aim(p, [(s * 1.2, d0, 0), (s * 1.2, d1, 0), (s * 1.2, d1, 3.5), (s * 1.2, d0, 3.5)], WOOD * .5, m, False) for s in (-1, 1)]


def prompter(p, x, d):
    """A hood like a shell with its back to the house. Inside: a lamp, the open book, and a pair of black gloves that keep the place."""
    with p.moved((x, d, 0)):
        n, rows, back = 9, [], []
        for y, k in ((-.30, 1.0), (-.05, .98), (.20, .80), (.36, .45)):
            rows.append([(.52 * k * math.cos(a), y, .03 + .74 * k * math.sin(a)) for a in (j / n * PI for j in range(n + 1))])
        fabric(p, rows, [[GREEN * (1.5 if j % 2 else .9) for j in range(n + 1)]] * 4, (0, 2, 3), [[PEARL * (.55 if j % 2 else .40) for j in range(n + 1)]] * 4)
        p.pipe([(.53 * math.cos(a), -.31, .03 + .75 * math.sin(a)) for a in (j / n * PI for j in range(n + 1))], .032, GILT, 4)
        p.face([(.24 * math.cos(a), .365, .03 + .34 * math.sin(a)) for a in (j / 6 * PI for j in range(7))], GREEN * .8, False)
        p.face([(-.44, -.28, .20), (.44, -.28, .20), (.40, .20, .30), (-.40, .20, .30)], WOOD * .9, False); p.box((.90, .03, .20), (0, -.285, .10), WOOD, 'D')
        for s in (-1, 1): p.face([(0, -.22, .225), (s * .24, -.22, .240), (s * .24, .10, .305), (0, .10, .290)][::s], [PEARL * .5, PEARL, PEARL, PEARL * .6], False)
        for s in (-1, 1):
            for k in range(5): y = -.16 + k * .052; aim(p, [(s * .04, y, .243 + (y + .22) * .203), (s * .20, y, .249 + (y + .22) * .203), (s * .20, y + .012, .252 + (y + .22) * .203), (s * .04, y + .012, .246 + (y + .22) * .203)], IRON * 3, (0, 0, 9), False)
            with p.moved((s * .20, -.13, .268), (-11, 0, s * 14 + 180)): glove_flat(p, -s, rgb('#2e2834'), 1.2, .15)
        p.pipe([(.33, .02, .26), (.33, .02, .40), (.24, -.02, .47)], .010, BRASS, 3); p.mat = 'glow-lamp'
        with p.moved((.23, -.02, .39)): p.turn([(0, 0), (.035, .02), (.028, .07), (0, .08)], PAPER, 6)
        p.mat = 'walnut'


def footlight():
    """A gas jet in front of a brass shell. It lights whoever stands on the stage."""
    p = Piece('footlight'); n = 6; rows = []
    for k, (r, y) in enumerate(((.035, .10), (.13, .085), (.205, .02), (.235, -.06))): rows.append([(r * math.cos(a) * 1.0, y, .10 + r * math.sin(a) * 1.18) for a in (j / n * PI for j in range(n + 1))])
    tones = lambda c: [[c * (1.4 if j % 2 else .75) * (.8 + .15 * k) for j in range(n + 1)] for k in range(4)]
    p.mat = 'brass'; fabric(p, rows, tones(BRASS), (0, -9, 1), tones(GILT * .8)); p.turn([(.05, .02), (.02, .06), (.02, .12)], BRASS, 6)
    p.mat = 'glow-lamp'
    with p.moved((0, -.01, .12)): p.turn([(0, 0), (.036, .04), (.030, .10), (0, .19)], PAPER, 6)
    return done(p, .2, .55, [((0, -.03, .22), WARM, 1.2, .5)], grime=0, stand=False)


# ---------------------------------------------------------------- the curtain
def curtain():
    """Wine-red velvet, drawn up and tied back; from the stage one sees its brown lining. Room frame."""
    p = Piece('curtain'); p.mat = 'cloth'; y = 9.86; n = 15
    for s in (-1, 1):
        levels = [(6.55, 1.15, 6.3), (5.9, 1.95, 6.25), (5.0, 3.0, 6.2), (4.1, 3.80, 6.15), (3.2, 4.38, 6.05), (2.35, 4.78, 5.92), (1.95, 4.92, 5.85), (1.6, 4.86, 5.95), (.8, 4.66, 6.1), (.02, 4.54, 6.2)]
        rows, a, b = [], [], []
        for k, (z, i, o) in enumerate(levels):
            pinch = .5 if k in (5, 6, 7) else 1; row = []
            for j in range(n + 1):
                u = j / n; f = 1 if j % 2 else -1; droop = -.55 * (1 - u) ** 2 * (k == 0) * 0; row.append((s * (i + (o - i) * u), y + .085 * f * pinch + .10 * math.sin(k * .7), z + droop))
            rows.append(row); light = (1.25 - .04 * k) * (1.3 if k == 6 else 1)
            a.append([PLUSH * 1.05 * light * (1.4 if j % 2 else .38) for j in range(n + 1)]); b.append([LINING * light * (.42 if j % 2 else 1.10) for j in range(n + 1)])
        fabric(p, rows, a, (0, 60, 3), b)
        ring = [(s * (5.38 + .60 * math.cos(t)), y + .03 + .20 * math.sin(t), 1.98 + .07 * math.cos(t)) for t in (k / 12 * math.tau for k in range(13))]; p.pipe(ring, .045, GILT * 1.1, 5)
        for q in (-.10, .12):
            with p.moved((s * (4.96 + q * .4), y + .24, 1.90 + q)): p.turn([(0, 0), (.05, -.02, 1.3), (.035, -.10), (.075, -.14, 1.4), (.085, -.44, .8), (0, -.44, .5)], GILT, 7)
    # Pelmet: five swags with a gold fringe, and the lining behind it.
    w, m = 2 * 6.0 / 5, 6
    for k in range(5):
        x0 = -6.0 + k * w; rows, a, b, hem = [], [], [], []
        for v in range(5):
            row = [(x0 + w * j / m, y + .30 + .10 * math.sin(v * 1.5 + 1) * math.sin(PI * j / m), 6.62 - (.20 + .17 * v) * (v > 0) - v * .17 * math.sin(PI * j / m)) for j in range(m + 1)]; rows.append(row)
            a.append([PLUSH * (1.5 if v % 2 else .60) * (1.15 - .06 * v)] * (m + 1)); b.append([LINING * (.55 if v % 2 else 1.0)] * (m + 1))
        fabric(p, rows, a, (0, 60, 3), b); low = rows[-1]; fringe = [[(x, q + .01, z + .02) for x, q, z in low], [(x, q + .01, z - .13) for x, q, z in low]]
        fabric(p, fringe, [[GILT * 1.2] * (m + 1), [GILT * (.6 if j % 2 else 1.0) for j in range(m + 1)]], (0, 60, 3), [[GILT * .7] * (m + 1), [GILT * .5] * (m + 1)])
        if k: bunch(p, x0 - .17, x0 + .17, 5.15, 6.62, y + .40, 4, PLUSH * 1.15, (0, 60, 3), .06, seed=k, back=LINING * .7, rows=(0, 1))
    return done(p, .5, .26, grime=.25, stand=True, tiny=.006, area=.03)


# ---------------------------------------------------------------- the house: proscenium, stalls, dress circle, foyer wall
def mask(p, x, y, z, s, smile):
    """A plaster mask in wall coordinates; its mouth is a keyhole."""
    ring = [(x + s * .30 * math.cos(a), y + s * (.38 if math.sin(a) > 0 else .46) * math.sin(a), z) for a in (k / 12 * math.tau for k in range(12))]; inner = [(x + (u - x) * .62, y + (v - y) * .62, z + .16 * s) for u, v, _ in ring]
    a, b, c = p.add(ring, [CREAM * .7] * 12), p.add(inner, [CREAM * 1.25] * 12), p.add([(x, y - .02, z + .20 * s)], [CREAM * 1.45])
    for k in range(12): j = (k + 1) % 12; p.tie((a + k, a + j, b + j, b + k)); p.tie((b + k, b + j, c))
    for q in (-1, 1): p.face([(x + q * s * u, y + s * v, z + .205 * s) for u, v in ((.05, .06), (.17, .09 - .05 * smile), (.15, .14), (.06, .13))][::q], BLACK, False)
    hole(p, x, y - .20 * s, z + .215 * s, .20 * s, BLACK)


def proscenium(p):
    front = lambda pts, t, y=PRO1: aim(p, [(x, y, z) for x, z in pts], t, (0, 99, 3)); rear = lambda pts, t: aim(p, [(x, PRO0, z) for x, z in pts], t, (0, -99, 3))
    a0, a1, ah = PASS; r = 1.1; corner = [(OPEN - r + r * math.cos(a), HEAD - r + r * math.sin(a)) for a in (k / 5 * PI / 2 for k in range(6))]; am, aw = (a0 + a1) / 2, (a1 - a0) / 2
    arc = [(am + aw * math.cos(a), ah - .75 + .75 * math.sin(a)) for a in (k / 8 * PI for k in range(9))]
    green = rgb('#23443a')
    for s in (-1, 1):
        g = lambda pts: [(s * x, z) for x, z in pts]
        for face, tones in ((front, (green * .8, green * .95, WINE * .8)), (rear, (DARK * .7, DARK * .6, DARK * .5))):
            face(g([(OPEN, 0), (a0, 0), (a0, HEAD), (OPEN, HEAD)]), tones[0]); face(g([(a1, 0), (12, 0), (12, HEAD), (a1, HEAD)]), tones[0]); face(g([*corner, (OPEN, HEAD)]), tones[1]); face(g([(a1, ah - .75), (a1, HEAD), (am, HEAD), *arc[4::-1][:4]]), tones[0]); face(g([(a0, ah - .75), (a0, HEAD), (am, HEAD), *arc[4:8]]), tones[0]); face(g([(0, HEAD), (12, HEAD), (12, H), (0, H)]), tones[2])
    with p.moved(rot=(0, 0, 180)), p.wall((0, -PRO1, 0)):
        path_ = [(OPEN, 0), *corner, *[(-x, z) for x, z in reversed(corner)], (-OPEN, 0)]
        p.sweep(path_, [(.62, 0, .7), (.60, .08, 1.1), (.52, .13, 1.5), (.42, .06, .7), (.36, .06, .9), (.30, .16, 1.5), (.16, .20, 1.7), (.06, .13, .9), (.0, .10, 1.2), (0, -.06, .6), (.05, -.10, 1.1), (.05, -.44, .42), (0, -.48, 1.1), (0, -.60, .45)], GILT * .9, False)
        for k in range(26):  # beads along the frame
            t = (k + .5) / 26 * (2 * HEAD + 2 * OPEN); x, z = (OPEN + .39, t) if t < HEAD - .5 else (-OPEN - .39, 2 * HEAD + 2 * OPEN - t) if t > HEAD + 2 * OPEN + .5 else (OPEN - (t - HEAD), HEAD + .39); kite(p, x, z, .075, .055, .11, CREAM * 1.1)
        for s in (-1, 1):
            q = [(s * a1, 0), (s * a1, ah - .75), *[(s * x, z) for x, z in arc[1:-1]], (s * a0, ah - .75), (s * a0, 0)]; p.sweep(q if s > 0 else q[::-1], [(.20, 0, .7), (.18, .06, 1.2), (.08, .09, 1.6), (0, .05, .9), (0, -.60, .35)], GILT * .85, False)
            p.sweep(rect(1.9, 1.75, s * am, 4.75), RAISED, GILT * .6, cap=False); p.face([(x, y, .006) for x, y in rect(1.76, 1.61, s * am, 4.75)], SILK * 1.1); mask(p, s * am, 4.78, .02, 1.25, s); p.sweep(rect(1.1, 5.6, s * 11.15, 3.1), RAISED[:4], GILT * .55, cap=False)
    for s in (-1, 1):  # two pairs of columns
        for x in (6.54, 7.42):
            with p.moved((s * x, PRO1 + .26, 0)):
                p.sweep(rect(.56, .50), [(0, 0, .7), (0, .16), (-.03, .20, 1.4), (-.03, 1.12), (0, 1.18, 1.5), (0, 1.26, 1.3), (-.05, 1.28)], WOOD * 1.1, cap=1.1); p.turn([(.22, 1.28), (.22, 1.34, 1.5), (.175, 1.42, 1.0)], GILT, 8)
                p.turn([(.170, 1.42), (.170, 3.4), (.145, 5.5)], CREAM * 1.05, 12, flute=.12); p.turn([(.15, 5.5), (.18, 5.55, 1.5), (.16, 5.62), (.21, 5.84, 1.3), (.27, 5.98, 1.6)], GILT, 7); p.sweep(rect(.56, .50), [(-.04, 5.98), (0, 6.02, 1.3), (0, 6.12, 1.2)], GILT * .8)
    y = PRO1; path_ = [(12, y), (7.75, y), (7.75, y + .52), (6.18, y + .52), (6.18, y + .30), (-6.18, y + .30), (-6.18, y + .52), (-7.75, y + .52), (-7.75, y), (-12, y)]
    p.sweep(path_, [(0, 6.84, .6), (0, 6.90), (.05, 6.94, 1.5), (.05, 7.02, .9), (.0, 7.05), (.0, 7.38, .9)], GILT * .75, False); p.sweep(path_, [(0, 7.38), (.10, 7.44, 1.4), (.18, 7.52, 1.1), (.22, 7.62, 1.6), (0, 7.64, 1.2)], CREAM, False)
    for s in (-1, 1): aim(p, [(s * 6.18, y + .52, 6.12), (s * 7.75, y + .52, 6.12), (s * 7.75, y + .52, 6.86), (s * 6.18, y + .52, 6.86)], CREAM * .8, (0, 99, 5)); aim(p, [(s * 6.18, y, 6.12), (s * 7.75, y, 6.12), (s * 7.75, y + .52, 6.12), (s * 6.18, y + .52, 6.12)], CREAM * .4, (0, y, -9)); [aim(p, [(s * x, y, 6.12), (s * x, y + .52, 6.12), (s * x, y + .52, 6.86), (s * x, y, 6.86)], CREAM * .6, (s * (x + w), y, 6)) for x, w in ((6.18, -5), (7.75, 5))]
    aim(p, [(-6.18, y + .30, 6.84), (6.18, y + .30, 6.84), (6.18, y, 6.84), (-6.18, y, 6.84)], GILT * .4, (0, y, -9))
    with p.moved(rot=(0, 0, 180)), p.wall((0, -PRO1 - .30, 0)):  # crest over the opening
        for k in range(17):
            a = math.radians(-8 + 196 * k / 16); c, s_ = math.cos(a), math.sin(a); r1 = 1.62 if k % 2 == 0 else 1.25; aim(p, [(.55 * c - .09 * s_, 7.66 + .55 * s_ + .09 * c, .02), (r1 * c, 7.66 + r1 * s_, .05), (.55 * c + .09 * s_, 7.66 + .55 * s_ - .09 * c, .02)], GILT * (1.25 if k % 2 else .8), (0, 7, 9))
        with p.moved((0, 0, .03)): keyhole(p, 0, 7.86, 3.0, True)
    for s in (-1, 1):  # attic panels
        with p.moved(rot=(0, 0, 180)), p.wall((0, -PRO1, 0)): p.sweep(rect(3.4, 1.05, s * 4.1, 8.45), RAISED, GILT * .6, cap=False); p.sweep(rect(3.4, 1.05, s * 9.0, 8.45), RAISED, GILT * .6, cap=False)


PARA2 = [(-.05, 0, .6), (0, 0, .8), (.03, .06, 1.4), (.09, .42, 1.0), (.03, .80, 1.0), (.07, .94, 1.6)]
PARA = [(-.05, 0, .6), (0, 0, .8), (.03, .06, 1.4), (0, .11, .8), (.08, .32, .95), (.10, .55, 1.15), (.03, .80, 1.0), (.07, .88, 1.5), (.07, .94, 1.6)]


def armrest(p, path_, z, out=.09): rail(p, [(x, y, z) for x, y in path_], [(out, 0, .7), (out + .015, .035, 1.2), (.0, .07, 1.5), (-.08, .05, 1.0), (-.10, -.05, .6)], PLUSH * 1.1)


def ground_wall(p, a, b, lamp=True):
    """The wall under the boxes, 3.55 m: dado, silk, one lamp. Mouldings stay within 6 cm, for a wardrobe may stand here."""
    line = [(a, 0), (b, 0)]; w = b - a; m = (a + b) / 2
    p.sweep(line, [(.05, 0, .7), (.05, .20), (.02, .25, 1.4), (0, .27, 1.2)], DARK * 1.3, False); p.sweep(line, [(0, 1.10, .7), (.045, 1.14, 1.2), (.055, 1.22, 1.5), (0, 1.26, 1.3)], WOOD * 1.1, False); p.sweep(line, [(0, 3.28, .7), (.04, 3.31, 1.4), (.04, 3.40, .9), (.0, 3.42, 1.2), (.0, T1)], GILT * .9, False)
    with p.wall():
        quad(p, a, b, .25, 1.12, 0, DARK); quad(p, a, b, 1.25, 3.30, 0, WOOD * .65)
        n = max(1, round(w / 1.4)); [p.sweep(rect(w / n - .16, .66, a + (k + .5) * w / n, .70), FIELD, WOOD, cap=1.1) for k in range(n)]
        for q, f in ((-.355, .24), (0, .40), (.355, .24)) if w > 3 else ((0, .84),): silk_field(p, f * w, 1.78, m + q * w, 2.28, 2)
        if lamp: lamp_two(p, m, 2.42)


def lamp_two(p, x, y):
    """Two globes on a brass plate, in wall coordinates."""
    p.sweep([(x + u, y + v) for u, v in ((0, -.18), (.07, -.04), (.05, .15), (0, .20), (-.05, .15), (-.07, -.04))], [(0, .004), (0, .02, 1.1), (-.02, .035, 1.6)], BRASS, cap=1.0)
    for s in (-1, 1):
        p.pipe([(x, y - .05, .03), (x + s * .08, y - .13, .12), (x + s * .16, y - .06, .16), (x + s * .17, y + .02, .16)], .011, BRASS, 4); old, p.mat = p.mat, 'glow-lamp'
        with p.moved((x + s * .17, y + .02, .16), (-90, 0, 0)): p.turn([(.030, 0), (.078, .05), (.074, .12), (0, .17)], PAPER, 6)
        p.mat = old


def boxbay():
    """One bay of the side wall: the wall below, a box with curtains on each of two tiers, cornice and cove. Origin on the boundary."""
    p = Piece('boxbay'); a, b = -B / 2 - .003, B / 2 + .003; n = 6; bow = lambda x: -(1.36 + .20 * math.cos(PI * x / B)); way = [(a + (b - a) * k / n, bow(a + (b - a) * k / n)) for k in range(n + 1)]; eye = (0, -9, 5)
    with p.moved((0, -F, 0)): ground_wall(p, a, b)
    for z, prof, dark in ((T1, PARA, .7), (T2, PARA2, .55)):
        rail(p, [(x, y, z) for x, y in way], prof, CREAM * .85); armrest(p, way, z + .94)
        for (x0, y0), (x1, y1) in zip(way, way[1:]): p.face([(x0, -F, z), (x1, -F, z), (x1, y1 + .05, z), (x0, y0 + .05, z)], [WOOD * dark, WOOD * dark, GILT * .4, GILT * .4])
        top = T2 if z == T1 else TOP
        aim(p, [(a, -F - .01, z + .8), (b, -F - .01, z + .8), (b, -F - .01, top), (a, -F - .01, top)], [SILK * .9, SILK * .9, SILK * .35, SILK * .35], eye)
        for s in (-1, 1):
            aim(p, [(s * 2.04, -F, z + .85), (s * 2.04, -1.36, z + .85), (s * 2.04, -1.36, top), (s * 2.04, -F, top)], WINE * .55, (0, -.8, z + 1)); aim(p, [(s * 2.04, -1.36, z + .9), (s * 2.105, -1.36, z + .9), (s * 2.105, -1.36, top), (s * 2.04, -1.36, top)], GILT * .7, eye)
            with p.moved((s * 1.99, -1.42, z + .99)): h = top - z - 1.06; p.turn([(.075, 0, 1.2), (.045, .10, 1.5), (.050, h * .4, 1.0), (.036, h * .8, 1.1), (.075, h, 1.5)], GILT, 5)
    p.face([(a, -F, TOP - .02), (b, -F, TOP - .02), (b, -1.36, TOP - .02), (a, -1.36, TOP - .02)], WOOD * .45)
    # First tier: swags, curtains, a gilt shield with garlands.
    for s in (-1, 1): bunch(p, s * 1.95, s * 1.30, T1 + .85, T2 - .05, -1.20, 5, PLUSH * 1.05, eye, .06, lambda t, s=s: (s * 1.95, s * (1.05 + .55 * math.sin(PI * min(1, t * .8)))), 3, rows=(0, .55, 1))
    m = 8; xs = [-1.95 + 3.9 * k / m for k in range(m + 1)]; fabric(p, [[(x, -1.40, T2) for x in xs], [(x, -1.44, T2 - .30 - .10 * (k % 2 == 0) - .16 * abs(x) / 1.95) for k, x in enumerate(xs)]], [[PLUSH * 1.3] * 9, [PLUSH * (.7 if k % 2 else 1.1) for k in range(9)]], eye)
    with p.wall((0, bow(0) - .075, 0)):
        keyhole(p, 0, T1 + .47, 1.35, False)
        for s in (-1, 1):
            p.pipe([(s * .22, T1 + .60, .02), (s * .55, T1 + .30, -.0), (s * .95, T1 + .28, -.035), (s * 1.30, T1 + .60, -.075)], lambda t: .022 + .022 * math.sin(PI * t), GILT * 1.15, 4); kite(p, s * 1.33, T1 + .55, -.062, .06, .13, GILT * 1.3)
        for x, z_ in ((-1.0, -.055), (0, .0), (1.0, -.055)): kite(p, x, T2 + .46, z_ + .012, .20, .13, GILT * 1.1); kite(p, x, T2 + .46, z_ + .016, .10, .065, WINE * 1.3)
    line = [(a, -1.36), (b, -1.36)]; p.sweep(line, [(-.05, TOP - .02, .5), (.02, TOP, 1.0), (.02, TOP + .16, .9), (.07, TOP + .20, 1.5), (.07, TOP + .27, 1.0), (.03, TOP + .30, .7)], GILT * .85, False)
    p.sweep(line, [(.03, TOP + .30), (.08, TOP + .52, .9), (.28, TOP + .76, 1.15), (.60, CZ + .01, 1.3)], CREAM * .65, False)
    return done(p, .5, .26, [((0, -F - .3, 2.5), WARM, .6, 1.5), ((0, -1.0, T1 + 1.7), WARM, .7, 1.9), ((0, -.9, T2 + 1.5), WARM, .5, 1.7)], grime=.35, tiny=.006, area=.03)


def stalls(p):
    """Two raked blocks on either side of the middle aisle, their rows bent round the stage."""
    m = 5; xa, xb = X0 - .05, X1 + .05
    for b, (d0, high) in enumerate(BLOCKS):
        for s in (-1, 1):
            xs = [xa + (xb - xa) * k / m for k in range(m + 1)]; edge = lambda k, x: d0 + k * PITCH - CURVE * x * x + (.0 if k < len(high) else -.17); up = (0, d0 + 2, 99); fro = (s * 4, -99, 1); rear = (s * 4, 199, 1)
            for k, z in enumerate(high):
                low = high[k - 1] if k else 0
                for u, v in zip(xs, xs[1:]):
                    aim(p, [(s * u, edge(k, u), z), (s * v, edge(k, v), z), (s * v, edge(k + 1, v), z), (s * u, edge(k + 1, u), z)], WINE * .42, up); aim(p, [(s * u, edge(k, u), low), (s * v, edge(k, v), low), (s * v, edge(k, v), z), (s * u, edge(k, u), z)], WOOD * .8, fro)
                for x, w in ((xa, -1), (xb, 1)):
                    y0, y1 = edge(k, x), edge(k + 1, x); e = (s * (x + 9 * w), (y0 + y1) / 2, .3); aim(p, [(s * x, y0, 0), (s * x, y1, 0), (s * x, y1, z), (s * x, y0, z)], WOOD * .9, e); aim(p, [(s * (x + .012 * w), y0, z - .045), (s * (x + .012 * w), y1, z - .045), (s * (x + .012 * w), y1, z), (s * (x + .012 * w), y0, z)], GILT, e)
                    if z > .2: aim(p, [(s * (x + .01 * w), y0 + .10, .05), (s * (x + .01 * w), y1 - .10, .05), (s * (x + .01 * w), y1 - .10, z - .09), (s * (x + .01 * w), y0 + .10, z - .09)], WOOD * 1.35, e)
            k, z = len(high), high[-1]
            for u, v in zip(xs, xs[1:]): aim(p, [(s * u, edge(k, u), 0), (s * v, edge(k, v), 0), (s * v, edge(k, v), z), (s * u, edge(k, u), z)], WOOD * .85, rear); aim(p, [(s * u, edge(k, u) + .012, z - .05), (s * v, edge(k, v) + .012, z - .05), (s * v, edge(k, v) + .012, z), (s * u, edge(k, u) + .012, z)], GILT, rear)


def runner(p):
    """The carpet of the middle aisle, from the footlights to the doors of the foyer."""
    a, b, m = FOOT + .35, L - F - .02, 9
    for s in (-1, 1):
        for o, q, t0, t1 in ((1.30, 1.24, DARK, DARK), (1.24, 1.17, GILT * .8, GILT * .8), (1.17, .98, GREEN * 1.0, GREEN * 1.0), (.98, .93, GILT * .7, GILT * .7), (.93, 0, WINE * 1.0, WINE * 1.35)):
            rows = [p.add([(s * x, a + (b - a) * k / m, .016 if x != 1.30 else .008) for k in range(m + 1)], [t * (1 + .3 * fuzz(x * s * 2, k * 1.7, 2)) for k in range(m + 1)], False) for x, t in ((o, t0), (q, t1))]
            for k in range(m): f = (rows[0] + k, rows[1] + k, rows[1] + k + 1, rows[0] + k + 1); p.tie(f if s < 0 else f[::-1])
    quad(p, -11.7, 11.7, 12.54, 12.66, .007, BRASS * .6, False)  # brass strip where the boards end
    y = a + .9
    while y < b - .8:
        for s in (-1, 1): p.face([(0, y + .42, .019), (s * .30, y + .02, .019), (s * .13, y - .02, .019), (0, y + .20, .019)][::-s], GILT * .6, False)
        kite(p, 0, y - .14, .020, .09, .15, GILT * .75); y += 1.45


def circle_y(x): return BACK - .10 - .70 * math.cos(PI * x / 23.5)


def circle(p):
    """The dress circle over the doors, the wall with the doors and the lit panes of the foyer, and both walls of the last bay."""
    n = 14; X = 12 - F; way = [(-X + 2 * X * k / n, circle_y(-X + 2 * X * k / n)) for k in range(n + 1)]; z = 4.22; eye = (0, 0, 5)
    rail(p, [(x, y, z) for x, y in way], PARA, CREAM * .9); armrest(p, way, z + .94)
    for (x0, y0), (x1, y1) in zip(way, way[1:]): p.face([(x0, L - F, z), (x1, L - F, z), (x1, y1 + .05, z), (x0, y0 + .05, z)], [WOOD * .6, WOOD * .6, GILT * .45, GILT * .45])
    for k in range(-5, 6):
        x = k * 2.1; q = circle_y(x)
        with p.wall((x, q - .085, 0)):
            if k == 0: keyhole(p, 0, z + .48, 1.9, True)
            else: kite(p, 0, z + .46, .01, .22, .14, GILT * 1.15); kite(p, 0, z + .46, .015, .11, .07, WINE * 1.3)
        if abs(k) < 5: a = [(x + 2.1 * t, circle_y(x + 2.1 * t) - .075 - .02 * math.sin(PI * t), z + .62 - .26 * math.sin(PI * t)) for t in (.18, .4, .6, .82)]; p.pipe(a, .026, GILT * 1.1, 3)
    d = L - F - (BACK - .8)
    with p.moved((0, L - F - 1.95, z), (180, 0, 0)):  # soffit with sunk lamps
        for x in (-8.1, 0, 8.1):
            p.sweep(rect(6.6 if x else 6.0, 3.2, x), [(0, 0), (-.03, .04, 1.4), (-.09, .04, 1.1), (-.12, .004, .7)], WOOD * 1.1); p.sweep(rect(5.6 if x else 5.0, 2.3, x), [(0, .002), (-.03, .015, 1.4), (-.06, .002, .7)], GILT * .8, cap=False)
            for q in ((-1.7, 1.7) if x else (-1.75, 1.75)): ring = p.moved((x + q, 0, 0)); ring.__enter__(); p.turn([(.24, .002, .8), (.20, .05, 1.5), (.15, .03, .9)], BRASS, 10); p.mat = 'glow-lamp'; p.turn([(.15, .03), (.10, .08), (0, .10)], PAPER, 8); p.mat = 'walnut'; ring.__exit__()
    for x in (-8.55, -3.75, 3.75, 8.55):  # iron columns
        with p.moved((x, 31.75, 0)): p.turn([(.20, 0, .7), (.20, .10), (.15, .16, 1.4), (.13, .75), (.16, .80, 1.6), (.085, .88), (.075, 3.35, 1.0), (.10, 3.42, 1.6), (.08, 3.50), (.12, 3.75, 1.3), (.26, 4.10, 1.5), (.26, 4.23, 1.2)], GREEN * 1.7, 9); p.turn([(.108, 3.40, 1.4), (.108, 3.44, 1.6)], GILT, 9)
    # The wall of the foyer.
    with p.moved((0, L - F, 0)):
        with p.wall():
            quad(p, -1.2, 1.2, 3.5, z, 0, WOOD * .8)
            for s in (-1, 1):
                a, b = sorted((s * 1.2, s * 2.16)); quad(p, a, b, 0, z, 0, WOOD * .8)
                x0, x1 = 2.14, 5.07; a, b = sorted((s * x0, s * x1)); m = (a + b) / 2
                quad(p, a, b, 0, .62, 0, DARK * 1.1); p.sweep(rect(2.7, .42, m, .34), FIELD, WOOD, cap=1.1)
                for q in (-.72, .72):  # panes, with the foyer's light behind them
                    w = arch(1.24, 3.02, m + q, .74, 8, .5); p.mat = 'glow-foyer'; p.face([(x, y, -.06) for x, y in w], PAPER, False); p.mat = 'walnut'; c = m + q; arc_ = w[2:]
                    p.face([(x, y, 0) for x, y in ((c + .62, .74), (c + .73, .74), (c + .73, 3.80), (c, 3.80), *arc_[4:0:-1], arc_[0])], WOOD * .8); p.face([(x, y, 0) for x, y in ((c - .73, .74), (c - .62, .74), arc_[8], *arc_[7:3:-1], (c, 3.80), (c - .73, 3.80))], WOOD * .8)
                    for k in range(6):  # coloured panes down both sides
                        for u in (-.505, .505): quad(p, c + u - .095, c + u + .095, .80 + k * .41, 1.15 + k * .41, -.045, (rgb('#7a3a14') if k % 2 else rgb('#2f6a4a')) * 1.5, False)
                    p.sweep(w, [(.09, 0, .7), (.08, .045, 1.2), (.02, .05, 1.5), (0, .02, .9), (0, -.06, .5)], GILT * .8, cap=False)
                    for x in (-.21, .21): p.box((.035, 2.95, .03), (m + q + x, 2.18, -.04), DARK * 1.2, 'BTD')
                    for y in (1.35, 2.05, 2.75): p.box((1.22, .035, .03), (m + q, y, -.041), DARK * 1.2, 'BLR')
                    for x, y in ((0, 1.70), (0, 2.40), (0, 3.18)): p.face([(m + q + x + u, y + v, -.030) for u, v in ((0, -.20), (.12, 0), (0, .20), (-.12, 0))], WINE * 1.2, False); kite(p, m + q + x, y, -.027, .045, .08, GILT * 1.2)
                for u, v, y0, y1 in ((a, m - 1.44, .62, z), (m + 1.44, b, .62, z), (m - .0 - .10, m + .10, .62, z)): quad(p, u, v, y0, y1, 0, WOOD * .8)
                quad(p, a, b, 3.79, z, 0, WOOD * .75); [quad(p, *sorted((m + q - .75, m + q + .75)), .62, .75, 0, WOOD * .8) for q in (-.72, .72)]
            c = 4.33; shade_ = [(-.30, .76), (.30, .76), (.31, 1.75), (.27, 2.02), (.10, 2.14), (.09, 2.20), (.13, 2.30), (.12, 2.44), (.22, 2.46), (.22, 2.49), (.12, 2.50), (.12, 2.74), (-.11, 2.74), (-.12, 2.50), (-.21, 2.49), (-.21, 2.46), (-.12, 2.44), (-.12, 2.30), (-.09, 2.20), (-.10, 2.14), (-.27, 2.02), (-.32, 1.75)]
            p.face([(c + x, y, -.056) for x, y in shade_], rgb('#54300f'), False)  # somebody waits behind the glass, and that one has a head
        for s in (-1, 1):
            for x in (1.98, 5.24):  # pilasters
                with p.wall((s * x, 0, 0)): p.sweep(rect(.34, 4.18, 0, 2.10), [(0, 0), (0, .05, 1.1), (-.03, .058, 1.5), (-.05, .03, .7)], WOOD * 1.1, cap=1.0); kite(p, 0, 2.6, .034, .055, .30, GILT * .9); p.box((.355, .22, .10), (0, .11, .05), DARK * 1.5, 'B'); p.box((.355, .16, .10), (0, 4.10, .05), GILT * .9, 'BT')
            u, v = sorted((s * 5.41, s * X)); ground_wall(p, u, v, False)
            with p.wall(): quad(p, u, v, T1 - .01, z, 0, WOOD * .7)
        # Above, behind the circle.
        with p.wall():
            for k in range(20): x = -X + (k + .5) * 2 * X / 20; quad(p, x - X / 20, x + X / 20, z, TOP + .35, 0, SILK * (1.25 if k % 2 else .80))
            for x in (-7.2, 0, 7.2):
                w = arch(2.4, 2.9, x, 4.9, 8, .8); p.sweep(w, [(.16, 0, .7), (.14, .07, 1.2), (.05, .09, 1.6), (0, .03, .9)], GILT * .9, cap=False); p.face([(u, v, .012) for u, v in w], BLACK, False)
                for s in (-1, 1): p.face([(x + s * 1.18, 4.9, .03), (x + s * .62, 4.9, .05), (x + s * .80, 6.2, .06), (x + s * .20, 7.45, .05), (x + s * 1.18, 7.2, .03)][::-s], [PLUSH * .5, PLUSH * 1.3, PLUSH * .6, PLUSH * 1.2, PLUSH * .5], False)
        p.sweep([(-X, 0), (X, 0)], [(0, TOP + .30, .6), (.06, TOP + .36, 1.4), (.06, TOP + .45, .9), (.25, CZ + .01, 1.2)], GILT * .8, False)
    for s in (-1, 1):  # side walls of the last bay
        with p.moved((s * 12, (BACK + L) / 2, 0), (0, 0, -90 * s)), p.moved((0, -F, 0)):
            u, v = (-B / 2 + F, B / 2 + .02) if s > 0 else (-B / 2 - .02, B / 2 - F); ground_wall(p, u, v, True)
            with p.wall(): quad(p, u, v, T1 - .01, CZ + .01, 0, SILK * .8)
        aim(p, [(s * (12 - F), BACK, T1 - .02), (s * (12 - 1.62), BACK, T1 - .02), (s * (12 - 1.62), BACK, 4.3), (s * (12 - F), BACK, 4.3)], WINE * .5, (0, 60, 6)); aim(p, [(s * (12 - F), BACK, 4.3), (s * (12 - 1.42), BACK, 4.3), (s * (12 - 1.42), BACK, CZ), (s * (12 - F), BACK, CZ)], WINE * .5, (0, 60, 6))


def cap_(p, x, y, z, turn):
    """The cap that every player of the game wears, laid down on the only free seat."""
    tone = rgb('#cdb68c')
    with p.moved((x, y, z), (38, 0, turn)), scaled(p, .74):
        p.turn([(.170, 0, .6), (.200, .03, .8), (.262, .075, 1.1), (.250, .125, 1.2), (.150, .165, 1.15), (.022, .178, .8), (.024, .192, 1.2), (0, .195, 1.2)], tone, 16, flute=.05)
        for lift, way, t in ((.012, 1, 1.05), (.004, -1, .5)): q = [(.186 * math.sin(a), -.19 * math.cos(a), lift) for a in (math.radians(66 * (k / 4 - 1)) for k in range(9))]; o = [(.30 * math.sin(a) * .9, -.19 - .14 * math.cos(a) ** .7, lift - .035) for a in (math.radians(75 * (k / 4 - 1)) for k in range(9))]; [p.face([q[k], q[k + 1], o[k + 1], o[k]][::-way], tone * t, False) for k in range(8)]


def house():
    """Everything in the auditorium that is there once, in the room's own frame."""
    p = Piece('house'); proscenium(p); stalls(p); seat_ends(p); runner(p); circle(p); reveal(p, L - F, L)
    b, k, s, i = FREE; x = s * (X0 + (i + .5) * SEAT); d, z = row_d(b, k, x), BLOCKS[b][1][k]; turn = math.degrees(math.atan2(2 * CURVE * -x, 1))
    with p.moved((x, d, z), (0, 0, turn)):
        chair(p, PLUSH * 1.5); cap_(p, .05, .03, .590, 12)
        with p.moved((-.30, -.10, .675), (0, 0, 20)): glove_flat(p, 1, KID)                       # the neighbour keeps the place
        with p.moved((-.13, -.20, .478), (0, 0, -18)): quad(p, -.07, .07, -.10, .10, 0, PEARL * .9, False); p.sweep(rect(.11, .17), [(0, .002), (-.006, .002)], GILT * .7, cap=False); kite(p, 0, 0, .003, .02, .035, WINE)
    return done(p, .45, .26, [((s_ * q, L - F - .6, 2.4), WARM, .5, 2.4) for s_ in (-1, 1) for q in (2.8, 4.3)] + [((x_, 33.8, 3.8), WARM, .35, 3.0) for x_ in (-9.8, -6.4, -1.75, 1.75, 6.4, 9.8)], grime=.35, tiny=.006, area=.03)


# ---------------------------------------------------------------- the ceiling and the great lamp
def ceiling():
    """Painted as if the roof were open: a balustrade under the night sky, and guests who lean over it and look down.
    Between every collar and every hat there is only sky. At one place of the balustrade nobody stands."""
    p = Piece('ceiling'); a, b = 12, (L - PRO1) / 2; mid = (L + PRO1) / 2; off = mid - MIDC
    with p.moved((0, mid, CZ), (180, 0, 0)):
        quad(p, -a, a, -b, b, 0, CREAM * .55, False)
        p.sweep(rect(20.6, 2 * b - .7), [(0, .0), (-.10, .08, 1.4), (-.26, .08, 1.1), (-.32, .01, .7)], GILT * .7, cap=False)
    RX, RY, n = 7.9, 8.6, 48; at = lambda q, t, z=0.0: (q * RX * math.cos(t), q * RY * math.sin(t), z)
    with p.moved((0, MIDC, CZ), (180, 0, 0)):
        def band(q0, q1, tone, z, every=1):
            for k in range(0, n, every): t0, t1 = k / n * math.tau, (k + 1) / n * math.tau; aim(p, [at(q0, t0, z), at(q0, t1, z), at(q1, t1, z), at(q1, t0, z)], [tone(t0, q0), tone(t1, q0), tone(t1, q1), tone(t0, q1)], (0, 0, 9), False)
        flat_ = lambda c: (lambda t, q: c)
        ring = [at(1, k / n * math.tau)[:2] for k in range(n)]
        p.sweep(ring, [(.34, 0, .7), (.30, .09, 1.2), (.14, .14, 1.6), (.03, .08, .9), (0, .012, 1.0)], GILT * .9, cap=False)
        night = lambda t, q: rgb('#22355c') * (.8 + 1.3 * q) * (1 + .5 * fuzz(3 * q * math.cos(t), 3 * q * math.sin(t), 8)) + rgb('#7a6a70') * max(0, fuzz(2.2 * q * math.cos(t) + 4, 2.2 * q * math.sin(t), 3)) * 1.2
        band(1.0, .90, flat_(rgb('#8a7a58') * .55), .010); band(.90, .885, flat_(CREAM * 1.05), .012); band(.885, .60, night, .008); band(.60, .30, night, .008); band(.30, .0, night, .008)
        for k in range(n * 2):  # balusters
            t = (k + .5) / (2 * n) * math.tau; dt = .011 if k % 8 else .026; aim(p, [at(.99, t - dt, .013), at(.99, t + dt, .013), at(.905, t + dt, .013), at(.905, t - dt, .013)], CREAM * (.85 if k % 8 else 1.1), (0, 0, 9), False)
        for sx in (-1, 1):  # gilt sprays in the corners
            for sy in (-1, 1):
                with p.moved((sx * 8.2, sy * 9.4, .006), (0, 0, math.degrees(math.atan2(sy * 9.4, sx * 8.2)) + 90)): [damask(p, o, abs(o) * -.35, 3.6 - abs(o) * 1.2, GILT * .75) for o in (-1.1, 0, 1.1)]
        r = random.Random(21); m = 22; gowns = [ROSE * 1.3, SEA * 1.4, IVORY * 1.1, VIOLET * 1.5, WINE * 1.8]; black = COATS * 1.5
        for k in range(m):
            t = (k + .5) / m * math.tau; x, y, _ = at(.893, t); s = r.uniform(1.45, 1.65)
            if k == 16: continue                                          # nobody stands here
            with p.moved((x, y, .016), (0, 0, math.degrees(math.atan2(-y * RX, -x * RY)) - 90 + r.uniform(-6, 6))), scaled(p, s):
                him = k % 2 == 0; c = black if him else gowns[(k // 2) % 5]; g = r.uniform(-.04, .04); P = lambda pts, c_, z: p.face([(u, v, z) for u, v in pts], c_, False)
                if him:
                    P([(-.26, -.02), (.26, -.02), (.33, .30), (.31, .44), (.10, .54), (-.10, .54), (-.31, .44), (-.33, .30)], c, 0); P([(-.085, .54), (0, .04), (.085, .54)], PEARL * .95, .002); P([(-.08, .49), (0, .525), (-.08, .56)], PEARL * 1.1, .004); P([(.08, .56), (0, .525), (.08, .49)], PEARL * 1.1, .004)
                    g2 = -.06; P([(-.20 + g, .74 + g2), (.20 + g, .74 + g2), (.20 + g, .775 + g2), (.125 + g, .785 + g2), (.135 + g, 1.04 + g2), (-.135 + g, 1.04 + g2), (-.125 + g, .785 + g2), (-.20 + g, .775 + g2)], c * 1.1, .003)
                else:
                    P([(-.15, -.02), (.15, -.02), (.22, .36), (.0, .30), (-.22, .36)], c, 0); P([(-.22, .36), (0, .30), (.22, .36), (.10, .43), (-.10, .43)], c * .22, .001); P([(-.23, .34), (0, .27), (.23, .34), (.22, .38), (0, .315), (-.22, .38)], PEARL, .003)
                    for q in (-1, 1): P([(q * .30 + .105 * math.cos(a), .355 + .095 * math.sin(a)) for a in (j / 7 * math.tau for j in range(7))], c * 1.25, .002)
                    P([(-.30 + g, .745), (.30 + g, .785), (.13 + g, .83), (.05 + g, .92), (-.10 + g, .905), (-.15 + g, .80)], c * .5, .003); P([(.02 + g, .84), (.20 + g, .97), (.36 + g, .92), (.40 + g, .79), (.27 + g, .86)], PEARL * .9, .004)
                for q in (-1, 1): sl = [(q * (.30 if him else .33), .34 if him else .24), (q * (.42 if him else .40), .30 if him else .26), (q * .46, .02), (q * .34, .02)]; P(sl[::-q], c * 1.25 if him else KID * .8, .001); P([(q * .31, -.06), (q * .47, -.06), (q * .46, .05), (q * .33, .05)][::q], KID * .95, .003)
        for k in range(52):
            t, q = r.uniform(0, math.tau), .60 * math.sqrt(r.uniform(.10, 1)); x, y, _ = at(q, t); w = r.uniform(.04, .09); kite(p, x, y, .012, w * .32, w, PEARL * 1.1); kite(p, x, y, .013, w, w * .32, PEARL * 1.1) if k % 3 == 0 else None
        rose = [(1.25 * math.cos(k / 24 * math.tau) * (1 if k % 2 else .86), 1.25 * math.sin(k / 24 * math.tau) * (1 if k % 2 else .86)) for k in range(24)]; p.sweep(rose, [(0, .008), (-.05, .09, 1.4), (-.30, .12, 1.1), (-.40, .05, .7)], GILT * .85, cap=.7)
    return done(p, .3, .55, [((0, MIDC, CZ - .8), WARM, .35, 5.0)], grime=.15, stand=False, tiny=.0, area=.02)


def chandelier():
    """A tent and a basket of crystal, twelve globes round its waist. It hangs from the painted sky and turns a little: node "sway"."""
    b = Piece('chandelier'); b.mat = 'brass'; b.turn([(.05, -.20), (.12, -.17, 1.4), (.10, -.11, .9), (.30, -.05, 1.3), (.34, 0, 1.0)], GILT, 12)
    p = Piece('chandelier_sway'); p.mat = 'brass'; g, glass = BRASS * 1.1, rgb('#a49c88'); R, z, n = 1.45, -2.55, 16
    dr.links(p, 0, 0, 0, -.95, g, .05, .19); p.turn([(.05, -.92, 1.2), (.34, -1.02, 1.5), (.36, -1.10, 1.0), (.30, -1.13, .7)], g, 14)
    ring = [(R * math.cos(k / 24 * math.tau), R * math.sin(k / 24 * math.tau)) for k in range(24)]; p.sweep(ring, [(-.05, z - .02, .7), (.0, z - .06, .9), (.05, z, 1.3), (.05, z + .12, 1.2), (.0, z + .17, 1.6), (-.05, z + .14, .9)], g)
    for k in range(n):
        a = (k + .5) / n * math.tau; c, s = math.cos(a), math.sin(a)
        p.pipe([(.31 * c, .31 * s, -1.10), (.62 * c, .62 * s, -1.92), (R * c, R * s, z + .12)], .017, glass * (1.25 if k % 2 else .8), 3); p.pipe([(R * .98 * c, R * .98 * s, z), (.92 * c, .92 * s, z - .52), (.16 * c, .16 * s, z - .92)], .017, glass * (.8 if k % 2 else 1.25), 3); dr.drop(p, R * c, R * s, z - .07, .036, .20, glass * 1.3)
    for k in range(8): a = k / 8 * math.tau; dr.drop(p, .72 * math.cos(a), .72 * math.sin(a), z - .66, .034, .20, glass * 1.3)
    p.turn([(0, z - 1.32, .8), (.08, z - 1.22, 1.5), (.03, z - 1.10), (.17, z - .96, 1.4), (.17, z - .90, 1.0)], g, 10); lamps = []
    for k in range(12):
        a = k / 12 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(R * c, R * s, z + .05), (1.66 * c, 1.66 * s, z - .10), (1.80 * c, 1.80 * s, z + .10)], .020, g, 4)
        with p.moved((1.80 * c, 1.80 * s, z + .10)): p.turn([(.03, 0), (.075, .02, 1.4), (.05, .05)], g, 6)
        globe(p, 1.80 * c, 1.80 * s, z + .27, .135, 7)
        if k % 2: lamps.append(((1.80 * c, 1.80 * s, z + .27), WARM, .45, 1.6))
    p.mat = 'glow-lamp'; p.turn([(.10, z - .45), (.26, z - .30), (.24, z - .10), (0, z)], PAPER, 8); p.mat = 'brass'
    return done(b, .3, .5, grime=0, stand=False), done(p, .3, .6, lamps, grime=0, stand=False, tiny=.006)


# ---------------------------------------------------------------- seats and guests. A guest sits at the origin and looks to -Y
def chair(p, tone=PLUSH):
    """A stall: carved frame with a gilt edge, plush, one arm (its neighbour has the other)."""
    q = [(.335, .36), (.335, .80), (.22, .965), (-.22, .965), (-.335, .80), (-.335, .36)]
    with p.moved((0, .26, 0)), p.wall():
        p.sweep(q, [(0, -.03, .7), (0, .045, 1.1)], WOOD * 1.1, False); p.sweep(q, [(0, .045, 1.0), (-.045, .058, 1.3)], GILT * .8, False); p.face([(x * .87, y - (.035 if y > .5 else 0), .053) for x, y in q], [tone * (.45 if y < .4 else .95 if y < .9 else 1.35) for _, y in q]); p.face([(x, y, -.03) for x, y in reversed(q)], [WOOD * (.5 + .55 * y) for _, y in reversed(q)]); p.face([(x * .78, y * .82 + .12, -.034) for x, y in reversed(q)], [PLUSH * (.35 + .5 * y) for _, y in reversed(q)], False); p.face([(-.045, .845, -.037), (-.045, .815, -.037), (.045, .815, -.037), (.045, .845, -.037)], BRASS * 1.1, False)
    p.box((.62, .48, .10), (0, 0, .42), tone, 'BDLR'); p.box((.055, .46, .05), (-.345, .02, .64), WOOD * 1.3, 'BDR')


def seat_ends(p):
    """The carved ends of the rows, along the aisles."""
    for b, (d0, high) in enumerate(BLOCKS):
        for k, z in enumerate(high):
            for s in (-1, 1):
                for x, w in ((X0 + .012, -1), (X1 - .012, 1)):
                    e = (s * (x + 9 * w), row_d(b, k, x), z + .5); d = row_d(b, k, x); X = s * (x + .012 * w); shape = [(-.26, 0), (.24, 0), (.30, .36), (.34, .82), (.24, .90), (.16, .68), (-.22, .665), (-.28, .60), (-.22, .30)]
                    aim(p, [(X, d + u, z + v) for u, v in shape], [WOOD * (.7 + .8 * v) for _, v in shape], e); aim(p, [(X + s * w * .012, d + u, z + v) for u, v in ((-.12, .12), (.13, .12), (.17, .36), (.14, .56), (-.12, .56), (-.14, .30))], GILT * .55, e); aim(p, [(X + s * w * .016, d + u, z + v) for u, v in ((-.08, .16), (.09, .16), (.13, .36), (.10, .52), (-.08, .52), (-.10, .30))], WOOD * 1.1, e)
                    aim(p, [(X, d - .24, z + .665), (X, d + .20, z + .665), (X - s * w * .055, d + .20, z + .665), (X - s * w * .055, d - .24, z + .665)], WOOD * 1.4, (X, d, 9))

def stall():
    p = Piece('seat'); p.mat = 'cloth'; chair(p); return done(p, .3, .3, grime=.3, tiny=.004, area=.03)


def glove_flat(p, s, tone, k=1.12, droop=1.0):
    """An empty glove lying over a knee, fingers to -Y and down; s = 1 or -1 for the hands."""
    up = (0, -6, 9); T_ = lambda pts: [(s * x * k, y * k, z * k) for x, y, z in pts]; h = droop
    aim(p, T_([(-.031, .012, -.004), (.031, .012, -.004), (.043, -.078, .020), (0, -.084, .026), (-.041, -.074, .018)]), [tone * .85, tone * .85, tone, tone * 1.1, tone], up, False)
    aim(p, T_([(-.034, -.014, .008), (-.040, -.058, .010), (-.066, -.092, -.012 * h), (-.076, -.072, -.012 * h)]), tone * .9, up, False)
    for i, (x, long) in enumerate(((-.031, .94), (-.0105, 1.06), (.0105, 1.0), (.0315, .80))):
        t = tone * (1.0 if i % 2 else .90); a, b, c = (-.076, .021), (-.076 - .046 * long, .004 * (2 - h) - .006 * h), (-.076 - .066 * long, -.040 * h * long + .004)
        aim(p, T_([(x - .0095, *a), (x + .0095, *a), (x * 1.12 + .0090, *b), (x * 1.12 - .0090, *b)]), [t, t, t * 1.08, t * 1.08], up, False); aim(p, T_([(x * 1.12 - .0090, *b), (x * 1.12 + .0090, *b), (x * 1.16 + .0050, *c), (x * 1.16 - .0050, *c)]), [t * 1.08, t * 1.08, t * .8, t * .8], up, False)

def glasses(p, x, y, z, tone=BRASS):
    """Opera glasses held up to eyes that are not there."""
    for s in (-1, 1):
        p.pipe([(x + s * .030, y, z), (x + s * .034, y - .075, z)], lambda t: .020 + .009 * t, tone if s > 0 else tone * .8, 6); end(p, (x + s * .034, y - .076, z), (0, -1, 0), .026, rgb('#bcd0d8') * 1.1, 6)
    p.box((.03, .05, .012), (x, y - .035, z), tone, 'B')


def mitt(p, wrist, tip, r, tone):
    """A glove closed round something."""
    a, b = Vector(wrist), Vector(tip); limb(p, [a, a.lerp(b, .45), b], [r * .8, r * 1.25, r * .75], tone, 5); end(p, b, b - a, r * .72, tone * .7)


def collar(p, r, z0, z1, tone, cy=.028):
    """A standing collar, open in front, and the dark inside it."""
    dz = lambda a: .016 * math.sin(a); top = oval(r * 1.05, r * 1.05, cy, z1, 8, dz)
    loft(p, [oval(r, r, cy, z0), top], [tone * .85, tone * 1.1]); loft(p, [oval(r * .90, r * .90, cy, z0 - .03), oval(r * 1.0, r * 1.0, cy, z1 - .002, 8, dz)], [VOID, tone * .42], True); p.face(oval(r * .90, r * .90, cy, z0 - .028), VOID, False)


def coat_body(p, coat, n=8):
    loft(p, [oval(rx, ry, .025, z, n) for rx, ry, z in ((.168, .128, .50), (.198, .142, .80), (.208, .122, .955), (.150, .088, 1.045), (.072, .068, 1.078))], [coat * t for t in (.65, 1.0, 1.25, 1.5, 1.1)])


FRONT = [(1.070, .042, -.046), (.955, .078, -.108), (.820, .064, -.127), (.690, .030, -.120), (.540, .046, -.108)]


def shirt(p, white, vest, silk):
    """Shirt front, waistcoat and lapels on the coat."""
    for k, ((z0, w0, y0), (z1, w1, y1)) in enumerate(zip(FRONT, FRONT[1:])):
        t = white if k < 2 else vest
        for s in (-1, 1): p.face([(0, y0 - .014, z0), (s * w0, y0 - .004, z0), (s * w1, y1 - .004, z1), (0, y1 - .014, z1)][::-s], [t, t * .8, t * .75, t * .95])
        if k < 3:
            for s in (-1, 1): p.face([(s * w0, y0 - .010, z0), (s * (w0 + (.045 if k else .02)), y0 + .012, z0 + .004), (s * (w1 + (.058 if k == 0 else .040 if k == 1 else .012)), y1 + .012, z1), (s * w1, y1 - .010, z1)][::-s], [silk * 1.4, silk * .8, silk * .8, silk * 1.2])
    for s in (-1, 1): p.face([(0, -.066, 1.068), (s * .058, -.060, 1.094), (s * .058, -.060, 1.040)][::-s], PEARL * 1.05, False)
    for z in (.965, .88): p.face([(-.007, -.128 - (.955 - z) * .12, z), (0, -.128 - (.955 - z) * .12, z - .010), (.007, -.128 - (.955 - z) * .12, z), (0, -.128 - (.955 - z) * .12, z + .010)], GILT * 1.4, False)


def sleeves(p, coat, cuff=PEARL, up=False, trim=None):
    for s in (-1, 1):
        if up and s > 0:
            limb(p, [(.165, .025, .985), (.245, -.01, .90), (.265, -.09, .80), (.175, -.17, .965), (.095, -.195, 1.085)], [.066, .068, .056, .048, .042], coat, 5); limb(p, [(.100, -.194, 1.078), (.078, -.200, 1.115)], [.036, .036], cuff, 5); mitt(p, (.080, -.198, 1.112), (.040, -.205, 1.225), .034, KID); continue
        limb(p, [(s * .165, .025, .985), (s * .246, .02, .890), (s * .285, -.01, .735), (s * .145, -.325, .668)], [.066, .070, .060, .045], coat, 5)
        limb(p, [(s * .149, -.316, .668), (s * .134, -.352, .661)], [.037, .036], trim if trim is not None else cuff, 5); end(p, (s * .1335, -.353, .661), (-s * .4, -.9, -.2), .035)
        with p.moved((s * .132, -.350, .655), (4, 0, s * -9)): glove_flat(p, s, KID)


def gent(name, coat, vest, up=False):
    p = Piece(name); p.mat = 'cloth'; coat_body(p, coat); shirt(p, PEARL, vest, coat * 1.5); sleeves(p, coat, up=up); collar(p, .066, 1.062, 1.128, PEARL)
    if up: glasses(p, 0, -.105, 1.225)
    else:  # an eyeglass on its ribbon, where the eye would be
        ring = lambda q: [(.034 + q * math.cos(a), -.085, 1.225 + q * math.sin(a)) for a in (k / 8 * math.tau for k in range(8))]; a, b = ring(.028), ring(.019); [aim(p, [a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]], GILT * 1.6, (0, -9, 1.3), False) for k in range(8)]; p.pipe([(.060, -.085, 1.215), (.064, -.112, 1.05), (.058, -.140, .90)], .0035, BLACK * 3, 3)
    return done(p, .22, .32, grime=.12, stand=False, tiny=.004, area=.03)


def officer():
    """Dress uniform: a broad sash, a star, two rows of buttons, epaulettes, and the cap still on."""
    p = Piece('officer'); p.mat = 'cloth'; blue = rgb('#1f2c50'); coat_body(p, blue); sleeves(p, blue, trim=GILT); collar(p, .068, 1.060, 1.122, SILK * 1.3)
    line = [(.150, -.040, 1.030), (.085, -.112, .945), (.005, -.140, .820), (-.075, -.134, .690), (-.150, -.085, .560)]; off = Vector((.030, 0, .024))
    for u, v in zip(line, line[1:]): a, b = Vector(u), Vector(v); n = Vector((0, -.014, 0)); aim(p, [tuple(a - off + n), tuple(a + off + n), tuple(b + off + n), tuple(b - off + n)], [SILK * 1.5, SILK * 2.1, SILK * 1.9, SILK * 1.3], (0, -9, 1))
    for x in (-.052, .052):
        for z in (.965, .885, .805, .725): y = -.122 - (.975 - z) * .12 if z > .9 else -.139; aim(p, [(x + u, y + abs(x) * .32 - .006, z + v) for u, v in ((-.011, 0), (0, -.012), (.011, 0), (0, .012))], GILT * 1.7, (0, -9, 1), False)
    for k in range(6): a, b = k / 6 * math.tau, (k + .5) / 6 * math.tau; aim(p, [(-.092, -.128, .870), (-.092 + .034 * math.cos(a), -.121, .870 + .034 * math.sin(a)), (-.092 + .013 * math.cos(b), -.123, .870 + .013 * math.sin(b))], PEARL * 1.1, (0, -9, 1), False)
    for s in (-1, 1):
        with p.moved((s * .188, .025, 1.020), (0, s * 16, 0)): p.turn([(.068, -.044, .6), (.064, .002, 1.2), (0, .010, 1.1)], GILT, 6)
    with p.moved((0, .0, 1.285), (-7, 3, 0)):
        p.turn([(0, .03, .1), (.086, -.012, .6), (.088, .034, 1.0), (.112, .070, 1.1), (0, .082, 1.3)], blue * .9, 8); p.turn([(.0890, .004), (.0915, .020, 1.3)], GILT, 8)
        q = [(.088 * math.sin(a), -.088 * math.cos(a)) for a in (math.radians(-55 + 27.5 * k) for k in range(5))]; [aim(p, [(*q[k], -.008), (*q[k + 1], -.008), (q[k + 1][0] * 1.25, q[k + 1][1] * 1.42, -.030), (q[k][0] * 1.25, q[k][1] * 1.42, -.030)], BLACK * 2.5, (0, -1, 1.5), False) for k in range(4)]
    return done(p, .22, .32, grime=.12, stand=False, tiny=.004, area=.03)

def bodice(p, silk, lace, n=8):
    dz = lambda a: .045 * abs(math.cos(a)) + .030 * math.sin(a)
    loft(p, [oval(.150, .125, .02, .46), oval(.112, .092, .015, .575), oval(.158, .132, .005, .775), oval(.172, .118, .008, .915, 8, dz)], [silk * .7, [silk * (.75 if k % 2 else 1.15) for k in range(8)], [silk * (1.0 if k % 2 else 1.3) for k in range(8)], silk * 1.2])
    loft(p, [oval(.118, .084, .008, .72), oval(.166, .112, .008, .912, 8, dz)], [VOID, silk * .38], True); p.face(oval(.118, .084, .008, .722), VOID, False)
    loft(p, [oval(.186, .134, .006, .862, 8, dz), oval(.174, .120, .008, .922, 8, dz)], [[lace * (.65 if k % 2 else 1.0) for k in range(8)], lace * 1.15])


def jewels(p, tone, ears=True):
    """A ribbon round a neck that is not there, and two drops beside no face."""
    loft(p, [oval(.048, .048, .020, 1.094, 8), oval(.048, .048, .020, 1.109, 8)], [tone * .8, tone * 1.3]); loft(p, [oval(.047, .047, .020, 1.094, 8), oval(.047, .047, .020, 1.109, 8)], [tone * .35, tone * .5], True)
    dr.drop(p, 0, -.032, 1.094, .013, .050, PEARL)
    if ears: [dr.drop(p, s * .074, .012, 1.205, .010, .055, PEARL * 1.1) for s in (-1, 1)]


def long_glove(p, s, pts, radii, tone=KID):
    limb(p, pts, radii, tone, 5); end(p, Vector(pts[0]) + (Vector(pts[0]) - Vector(pts[1])).normalized() * .001, Vector(pts[0]) - Vector(pts[1]), radii[0] * .97)


def arms(p, silk, puff=True, up=None, tone=KID):
    """Short sleeves; then nothing; then long gloves."""
    for s in (-1, 1):
        if puff: limb(p, [(s * .135, .012, .965), (s * .190, .012, .945), (s * .232, .008, .895), (s * .246, .004, .850)], [.048, .088, .084, .050], silk * 1.15, 5); end(p, (s * .2465, .004, .849), (s * .3, 0, -1), .049, VOID, 5)
        if up and s > 0:
            if up == 'glass': long_glove(p, s, [(.285, -.045, .800), (.268, -.110, .775), (.165, -.180, .980), (.095, -.198, 1.115)], [.046, .040, .033, .026], tone); mitt(p, (.095, -.198, 1.112), (.040, -.205, 1.222), .028, tone)
            else: long_glove(p, s, [(.285, -.045, .800), (.272, -.110, .765), (.240, -.215, .885), (.205, -.270, .985)], [.046, .040, .033, .026], tone); mitt(p, (.206, -.268, .982), (.180, -.300, 1.060), .028, tone)
            continue
        long_glove(p, s, [(s * .278, -.004, .765), (s * .276, -.050, .708), (s * .190, -.210, .676), (s * .098, -.335, .664)], [.046, .043, .034, .026], tone)
        with p.moved((s * .096, -.337, .664), (4, 0, s * -20)): glove_flat(p, s, tone, 1.0)


def lady(name, silk, lace, up=None, tiara=False, boa=None, ribbon=BLACK):
    p = Piece(name); p.mat = 'cloth'; bodice(p, silk, lace); arms(p, silk, boa is None, up); jewels(p, ribbon if ribbon is not BLACK else BLACK * 3)
    if up == 'glass': glasses(p, 0, -.105, 1.222, PEARL)
    if tiara:
        for k in range(6):
            a, c = math.radians(-162 + 24 * k), math.radians(-162 + 24 * (k + 1)); m = (a + c) / 2; h = .040 + .022 * math.sin((k + .5) / 6 * PI); q = [(.088 * math.cos(a), .02 + .088 * math.sin(a), 1.300), (.088 * math.cos(c), .02 + .088 * math.sin(c), 1.300), (.096 * math.cos(m), .02 + .096 * math.sin(m), 1.300 + h * 1.6)]
            p.face(q, [GILT * 1.1, GILT * 1.1, PEARL * 1.2], False); p.face(q[::-1], GILT * .6, False)
    if boa is not None:
        m = 9; ang = [math.radians(-68 + 316 * j / m) for j in range(m + 1)]; near_ = [max(0, -math.sin(a)) for a in ang]; top_ = [.950 + .015 * abs(math.cos(a)) - .22 * q * q for a, q in zip(ang, near_)]
        rows = [[(rx * math.cos(a), .012 + ry * math.sin(a), z - low - (.012 if j % 2 else 0)) for j, (a, z) in enumerate(zip(ang, top_))] for rx, ry, low in ((.196, .136, 0), (.262, .186, .085), (.280, .205, .235))]
        fabric(p, rows, [[boa * c * (1.35 if j % 2 else .75) for j in range(m + 1)] for c in (1.3, 1.1, .8)], (9 * math.cos(ang[m // 2]), .012 + 9 * math.sin(ang[m // 2]), 1.2), [[boa * .4] * (m + 1)] * 3)
        hem_ = [[(x * 1.004, .012 + (y - .012) * 1.004, z) for x, y, z in rows[2]], [(x * 1.004, .012 + (y - .012) * 1.004, z - .035) for x, y, z in rows[2]]]; fabric(p, hem_, [[GILT * 1.2] * (m + 1), [GILT * .7] * (m + 1)], (9 * math.cos(ang[m // 2]), .012 + 9 * math.sin(ang[m // 2]), 1.2))
    else:
        with p.moved((-.085, -.118, .862), (60, 0, -20)): p.turn([(.036, 0, .8), (.030, .016, 1.3), (.010, .022, .8), (0, .034, 1.4)], lace * 1.05, 6)
    return p


def child():
    """A sailor suit and a straw hat, on two cushions. Its feet would not reach the ground."""
    p = Piece('child'); p.mat = 'cloth'; blue, white = rgb('#2c4674'), PEARL
    p.box((.42, .36, .15), (0, .02, .50), PLUSH * 1.2, 'BD')
    with scaled(p, .74, (0, .02, .235)):
        coat_body(p, white * .85); sleeves(p, white * .85, blue); collar(p, .066, 1.062, 1.080, blue)
        for s in (-1, 1): aim(p, [(s * .036, -.052, 1.080), (s * .105, -.060, 1.050), (s * .128, -.112, .958), (s * .060, -.146, .868), (0, -.156, .800), (0, -.156, .850), (s * .040, -.128, .955)], [blue, blue * 1.3, blue * 1.2, blue, blue * .8, blue * .8, blue], (0, -9, 1))
        p.face([(-.030, -.152, .80), (.030, -.152, .80), (.055, -.150, .66), (-.055, -.150, .66)], WINE * 1.6, False)
        with p.moved((0, .03, 1.275), (-6, 5, 0)): straw = rgb('#c8a45c'); p.turn([(0, .03, .1), (.165, -.002, .6), (.170, .012, 1.3), (.092, .014, .8), (.090, .075, 1.0), (0, .080, 1.2)], straw, 10); p.turn([(.094, .016), (.0935, .048, 1.2)], blue, 10)
    for s in (-1, 1): limb(p, [(s * .07, -.10, .60), (s * .075, -.30, .60), (s * .075, -.36, .52), (s * .075, -.35, .36)], [.055, .055, .050, .048], blue * .9, 5); limb(p, [(s * .075, -.35, .30), (s * .075, -.42, .28)], [.032, .022], BLACK * 2.5, 5)
    return done(p, .22, .32, grime=.12, stand=False, tiny=.004, area=.03)


def skirt(name, silk, trim):
    """What a gown does over knees that are not there."""
    p = Piece(name); p.mat = 'cloth'; m = 9; rows, tones = [], []
    for k, (y, z, w, deep, t) in enumerate(((-.02, .585, .150, 0, .9), (-.24, .640, .215, 0, 1.15), (-.42, .612, .262, .10, 1.35), (-.505, .500, .292, .24, 1.05), (-.555, .255, .322, .36, .85), (-.640, .012, .365, .46, .72))):
        row, tt = [], []
        for i in range(m + 1):
            u = 2 * i / m - 1; f = 1 if i % 2 else -1; a = u * PI / 2; e = max(0, abs(u) - .5) / .5; r_ = 1 + (.045 * f if k > 2 else 0)
            row.append((w * math.sin(a) * r_, y + deep * (1 - math.cos(a)) - (.020 * f if k > 2 else 0), max(.008, z - (.20 * e * e if k < 3 else 0) + (.012 * f if k in (1, 2) else 0) - (.02 * (abs(u) < .22) if k < 2 else 0)))); tt.append((trim if k == 5 else silk) * t * (1.25 if i % 2 else .70))
        rows.append(row); tones.append(tt)
    fabric(p, rows, tones, (0, -4, 4))
    return done(p, .25, .35, grime=.12, tiny=.004, area=.03)

def trousers():
    p = Piece('trousers'); p.mat = 'cloth'
    for s in (-1, 1): limb(p, [(s * .085, -.02, .545), (s * .115, -.36, .565), (s * .120, -.465, .49), (s * .115, -.445, .09)], [.082, .076, .068, .056], COATS * 1.5, 5); limb(p, [(s * .115, -.42, .056), (s * .122, -.605, .034)], [.052, .024], BLACK * 2.6, 4)
    return done(p, .25, .35, grime=.1, tiny=.004, area=.03)


def topper():
    p = Piece('tophat'); p.mat = 'cloth'
    with p.moved((0, 0, 0), (-4, 5, 0)): p.turn([(0, .03, .05), (.146, .0, .55), (.150, .014, 1.9), (.100, .014, .55), (.097, .058, .7), (.093, .16, 1.2), (.104, .195, 1.8), (0, .198, 1.3)], COATS * 1.7, 8)
    return done(p, .2, .4, grime=.05, stand=False, tiny=.004, area=.03)


def plume(p, pts, w, tone):
    """An ostrich feather with ragged edges that hang, seen from both sides."""
    q = curve(pts, 2); m = len(q) - 1; rows, tones = [], []
    for k, c in enumerate(q):
        t = k / m; along = (q[min(k + 1, m)] - q[max(k - 1, 0)]).normalized(); side = along.cross(Vector((.25, -.9, .45))).normalized(); h = w * (.40 + 1.1 * math.sin(PI * min(1, .12 + .84 * t))) * (1.18 if k % 2 else .82); sag = Vector((0, 0, h * .38))
        rows.append([tuple(c - side * h - sag), tuple(c + Vector((0, 0, .010))), tuple(c + side * h - sag)]); tones.append([tone * (.95 if k % 2 else .62), tone * (1.35 - .3 * t), tone * (1.05 if k % 2 else .70)])
    fabric(p, rows, tones, (0, -3, 3), [[t * .65 for t in r] for r in tones])

def picture_hat(name, felt, feather, small=False):
    p = Piece(name); p.mat = 'cloth'
    with p.moved((0, 0, .012), (-9, 11, 0)):
        if not small:
            n = 9; z = lambda a, r: .030 * math.cos(2 * a) * r / .24; R = lambda r, h: [(r * math.cos(a), r * math.sin(a), h + z(a, r)) for a in (k / n * math.tau for k in range(n))]
            loft(p, [R(.09, .018), R(.238, .006), R(.098, .026), R(.088, .105)], [VOID, felt * 1.2, felt * .8, felt * 1.2]); p.face(R(.088, .105), felt * 1.3); p.face(R(.09, .019)[::-1], VOID, False)
            plume(p, [(-.03, -.105, .06), (.09, -.10, .135), (.215, -.03, .125), (.285, .08, .035)], .025, feather); plume(p, [(-.05, -.10, .06), (.02, -.05, .165), (.13, .03, .175), (.20, .12, .07)], .023, feather * .7)
        else:
            p.turn([(0, .03, .05), (.092, 0, .4), (.100, .025, 1.0), (.092, .075, 1.2), (0, .090, 1.4)], felt, 9)
            for a, b, h, t in ((.05, -.080, .062, feather), (-.025, -.090, .056, PEARL * .9)):
                with p.moved((a, b, h), (55, 0, 30)): p.turn([(.040, 0, .7), (.034, .020, 1.3), (0, .034, .9)], t, 6)
            plume(p, [(.06, -.01, .07), (.09, .02, .17), (.05, .05, .25), (-.04, .07, .245)], .024, PEARL * .75)
    return done(p, .2, .4, grime=.05, stand=False, tiny=.004, area=.03)


def quill(p, pts, w, tone):
    """A feather for people far away."""
    rows = []; q = [Vector(a) for a in pts]
    for k, c in enumerate(q): along = (q[min(k + 1, len(q) - 1)] - q[max(k - 1, 0)]).normalized(); side = along.cross(Vector((.3, -.9, .3))).normalized() * w * (.7, 1, .9, .15)[k]; rows.append([tuple(c - side), tuple(c + side)])
    fabric(p, rows, [[tone * .8, tone * 1.2]] * 4, (0, -3, 2), [[tone * .6] * 2] * 4)


def far(name, cloth, kind, trim=PEARL):
    """The same people from a distance: rows further back, boxes, dress circle. Hats included."""
    p = Piece(name); p.mat = 'cloth'; n = 6
    if kind == 'gent':
        loft(p, [oval(.170, .13, .025, .64, n), oval(.206, .132, .025, .90, n), oval(.180, .105, .025, 1.01, n), oval(.070, .066, .028, 1.076, n)], [cloth * t for t in (.7, 1.1, 1.5, 1.2)])
        p.face([(-.066, -.080, 1.066), (0, -.136, .72), (.066, -.080, 1.066)], [PEARL, PEARL * .7, PEARL], False); loft(p, [oval(.066, .066, .028, 1.060, n), oval(.070, .070, .028, 1.125, n, lambda a: .012 * math.sin(a))], [PEARL * .8, PEARL * 1.1]); p.face(oval(.068, .068, .028, 1.112, n, lambda a: .012 * math.sin(a)), VOID, False)
        for s in (-1, 1): limb(p, [(s * .170, .02, .985), (s * .285, .01, .75), (s * .15, -.28, .66)], [.082, .072, .050], cloth, 3)
        with p.moved((0, .01, 1.285), (-3, 6, 0)): p.turn([(0, .03, .05), (.150, .004, 1.2), (.100, .016, .8), (.101, .19, 1.7), (0, .194, 1.3)], cloth * 1.1, 6)
    else:
        dz = lambda a: .045 * abs(math.cos(a)) + .030 * math.sin(a)
        loft(p, [oval(.115, .095, .015, .62, n), oval(.160, .132, .005, .775, n), oval(.176, .120, .008, .915, n, dz)], [cloth * .7, cloth * 1.1, cloth * 1.35]); loft(p, [oval(.110, .075, .008, .84, n), oval(.170, .114, .008, .912, n, dz)], [VOID, cloth * .40], True); p.face(oval(.110, .075, .008, .841, n), VOID, False)
        loft(p, [oval(.190, .136, .006, .868, n, dz), oval(.178, .122, .008, .922, n, dz)], [trim * .8, trim * 1.2])
        for s in (-1, 1): limb(p, [(s * .135, .012, .965), (s * .212, .010, .925), (s * .246, .004, .850)], [.050, .094, .050], cloth * 1.2, 4); limb(p, [(s * .280, -.01, .755), (s * .240, -.12, .68), (s * .10, -.32, .665)], [.048, .040, .030], KID, 3)
        p.face([(-.045, -.028, 1.092), (.045, -.028, 1.092), (.045, -.028, 1.118), (-.045, -.028, 1.118)], trim * 1.1, False)
        with p.moved((0, 0, 1.290), (-8, 10, 0)):
            if kind == 'hat': p.turn([(0, .02, .05), (.215, .004, 1.0), (.090, .024, 1.0), (.080, .110, 1.2), (0, .114, 1.3)], cloth * .55, 6); quill(p, [(-.03, -.10, .06), (.09, -.10, .125), (.20, -.03, .125), (.26, .06, .045)], .034, trim)
            else: p.turn([(0, .02, .1), (.095, .0, .8), (.088, .07, 1.2), (0, .085, 1.3)], cloth * .8, 6); quill(p, [(.06, -.03, .06), (.085, -.01, .15), (.05, .02, .225), (-.03, .04, .225)], .026, trim)
    return done(p, .22, .36, grime=.12, stand=False, tiny=.004, area=.03)

def fan_lady():
    """The only one who moves: her fan goes to and fro. The fan is node "wave"."""
    b = lady('fanlady', VIOLET, PEARL, 'fan', True); p = Piece('fanlady_wave'); p.mat = 'cloth'; n = 9; R, q = [], .20
    for r in (.035, .115, q): R.append([(r * math.sin(a), -.006 * (k % 2), r * math.cos(a)) for k, a in ((k, math.radians(-72 + 144 * k / n)) for k in range(n + 1))])
    t = lambda c: [[c[0] * (1.2 if k % 2 else .8) for k in range(n + 1)], [c[1] * (1.2 if k % 2 else .8) for k in range(n + 1)], [c[2] * (1.2 if k % 2 else .85) for k in range(n + 1)]]
    fabric(p, R, t((GILT, WINE * 1.3, PEARL)), (0, -9, 0), t((GILT * .6, WINE * .8, PEARL * .6)))
    return done(b, .22, .32, grime=.12, stand=False, tiny=.004, area=.03), done(p, .1, .7, grime=0, stand=False, tiny=.004, area=.03)


FAN_AT = (.178, -.304, 1.066)


def pendulum():
    """One of the sandbags has been let down too far, and swings. Rope and bag are node "swing"."""
    b = Piece('sandbag'); b.box((.34, .10, .16), (0, 0, -.08), DARK * 1.3); b.pipe([(-.05, 0, -.18), (.05, 0, -.18)], .07, IRON * 1.8, 7)
    p = Piece('sandbag_swing'); long = 4.55; rope(p, (0, 0, 0), (0, 0, -long), r=.016); sandbag(p, 0, 0, -long, 1.45); return done(b, .3, .5, grime=.2, stand=False), done(p, .3, .4, grime=.3, stand=False)


# ---------------------------------------------------------------- the plan
SCONCED = (17.1, 25.5)
BAG = (-3.05, 4.25, 9.12)
LAPS = {'lady_rose': 'skirt_rose', 'lady_sea': 'skirt_sea', 'lady_ivory': 'skirt_ivory', 'gent': 'trousers', 'gent_glass': 'trousers', 'officer': 'trousers'}
FANS = (0, 1, 1, 3)


def plan():
    placed, solid, moving = [], [], []; r = random.Random(77)

    def put(piece, x, d, turn=0.0, y=0.0, extra=None): (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5), **(extra or {})})
    def block(x0, x1, d0, d1): solid.append({'minX': round(min(x0, x1), 3), 'maxX': round(max(x0, x1), 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    def look(x, d, base=0.0, most=26):
        """Turns a guest to the stage as far as the seat allows."""
        a = math.degrees(math.atan2(-x + STAGE[0], d - STAGE[1])); return base + max(-most, min(most, a - base))
    E = 12 - T
    # Shell.
    for i in range(6):
        for j in range(3): put('boards', -10 + 4 * i, 2.1 + 4.2 * j, 180 * ((i + j) % 2))
        for j in range(6): put('carpet', -10 + 4 * i, 12.6 + 3.9 * (j + .5), 180 * ((i + j) % 2))
    for s, turn in ((-1, 90), (1, -90)):
        for k in range(3): put('brick', s * 12, (k + .5) * BW, turn); put('brick', s * (1.8 + (k + .5) * BW), 0, 180)
        for k in range(5): put('boxbay', s * 12, PRO1 + (k + .5) * B, turn)
    put('stage', 0, 0); put('curtain', 0, 0); put('house', 0, 0); put('ceiling', 0, 0)
    put('chandelier', 0, MIDC, 0, CZ - .10, {'node': 'sway', 'axis': 'y', 'speed': .30, 'swing': .14}); put('sandbag', *BAG[:2], 0, BAG[2], {'node': 'swing', 'axis': 'z', 'speed': 1.45, 'swing': .045})
    for s in (-1, 1):
        for k in range(8):
            x = s * (2.05 + k * .47)
            if not (s < 0 and 1 <= k <= 3): put('footlight', x, FOOT - .02, 0, .08)
    # Colliders of the shell.
    block(-12, -E, 0, L); block(E, 12, 0, L)
    for s in (-1, 1):
        block(s * 1.62, s * E, 0, T); block(s * 1.62, s * E, L - T, L); block(s * PASS[1], s * E, PRO0 - .02, PRO1 + .05); block(s * OPEN, s * PASS[0], PRO0 - .02, PRO1 + .58); block(s * 4.62, s * 6.1, 9.66, PRO0 - .02)
        block(s * 1.78, s * 5.58, FOOT - (.42 if s < 0 else .20), FOOT + .19)
        for xi, xo, d, h, kind in FLATS: block(s * xi, s * xo, d - .09, d + .03); m = s * ((xi + xo) / 2 + .25); kind and block(m - .14, m + .14, d - .56, d - .09)
        for x in (3.75, 8.55): block(s * x - .20, s * x + .20, 31.55, 31.95)
    block(GHOST[0] - .22, GHOST[0] + .22, GHOST[1] - .22, GHOST[1] + .22); block(E - .34, E, 1.35, 5.75); block(-11.36, -10.74, 3.30, 5.40); block(10.84, 11.62, 8.48, 9.72); block(-10.98, -9.72, .74, 1.96)
    for x, d, q in ((-7.43, 7.62, .30), (7.43, 7.62, .30), (-6.48, 5.28, .30)): block(x - q, x + q, d - q, d + q)
    block(6.20, 6.92, 5.04, 5.62); block(-5.50, -5.08, 2.84, 3.22)
    # The stalls.
    order = ['gent', 'lady_rose', 'gent_glass', 'lady_sea', 'officer', 'lady_ivory', 'gent', 'lady_sea', 'gent_glass', 'lady_rose', 'gent', 'lady_ivory']; mark = {}
    for b, (d0, high) in enumerate(BLOCKS):
        for s in (-1, 1):
            m = 4
            for q in range(m): x0, x1 = X0 - .06 + (X1 - X0 + .12) * q / m, X0 - .06 + (X1 - X0 + .12) * (q + 1) / m; block(s * x0, s * x1, d0 - CURVE * x1 * x1, d0 + len(high) * PITCH - .16 - CURVE * x0 * x0)
            for k, z in enumerate(high):
                for i in range(N):
                    x = s * (X0 + (i + .5) * SEAT); d = row_d(b, k, x); turn = math.degrees(math.atan2(-2 * CURVE * x, 1)); me = (b, k, s, i)
                    if me == FREE: continue
                    put('seat', x, d, turn, z); near = k == 0 or (b == 0 and k == 1) or i < (1 if b else 3); to = look(x, d, turn) + r.uniform(-3, 3); bad = {mark.get((b, k, s, i - 1)), mark.get((b, k - 1, s, i)), mark.get((b, k - 1, s, i - 1)), mark.get((b, k - 1, s, i + 1))}
                    if me == FANS: put('fanlady', x, d + .02, to, z, {'node': 'wave', 'axis': 'z', 'speed': 1.9, 'swing': .42}); mark[me] = 'lady_rose'; continue
                    if me in ((0, 0, 1, 2), (1, 0, -1, 1)): put('child', x, d + .02, to, z); mark[me] = 'child'; continue
                    if i == N - 1 and not near: mark[me] = 'far_gent'; put('far_gent', x, d + .02, to, z); put('trousers', x, d, turn, z); continue
                    if near:
                        kind = next((q for q in r.sample(order, len(order)) if q not in bad), 'gent'); mark[me] = kind; put(kind, x, d + .02, to, z)
                        if k == 0 or i in (0, N - 1): put(LAPS[kind], x, d, turn, z)
                        a = math.radians(to); hx, hd = x + .012 * math.sin(a), d + .02 - .012 * math.cos(a)
                        if kind in ('gent', 'gent_glass') and r.random() < .82: put('tophat', hx, hd, r.uniform(0, 360), z + 1.285 + r.uniform(-.008, .012))
                        elif kind in ('lady_sea', 'lady_ivory'): put(('hat_plume', 'hat_flower')[(kind == 'lady_ivory') ^ (r.random() < .25)], hx, hd, to + r.uniform(-24, 24), z + 1.290)
                    else: kind = next((q for q in r.sample(['far_gent', 'far_gent', 'far_plum', 'far_gold'], 4) if q not in bad), 'far_gent'); mark[me] = kind; put(kind, x, d + .02, to, z)
    # Boxes and dress circle.
    kinds = ['far_plum', 'far_gent', 'far_gold', 'far_gent']
    for s in (-1, 1):
        for k in range(5):
            d0 = PRO1 + (k + .5) * B
            for j, (o, q) in enumerate(((-.62, 1.10), (.62, 1.10))): x, d = s * (12 - q), d0 + o + r.uniform(-.12, .12); put(kinds[(j + k + (s > 0)) % 4], x, d, look(x, d, 0, 180) + r.uniform(-4, 4), T1 + .34 + r.uniform(0, .06))
            x, d = s * (12 - 1.02), d0 + r.uniform(-.7, .7); put(kinds[(k * 3 + (s < 0)) % 4], x, d, look(x, d, 0, 180), T2 + .32)
    for k in range(20):
        x = -9.98 + k * 1.05; d = circle_y(x) + .46; put(kinds[(k + k // 4) % 4], x, d, look(x, d) + r.uniform(-4, 4), 4.60 + r.uniform(-.02, .03))
        if k % 3 == 0 and k < 19: x += .52; d = circle_y(x) + 1.45; put(kinds[(k + 2 + k // 3) % 4], x, d, look(x, d), 5.12)

    wardrobes = [{'x': -E + .67, 'z': -7.70, 'rotY': 1.5708}, {'x': E - .67, 'z': -20.02, 'rotY': -1.5708}, {'x': -8.0, 'z': -(L - T - .67), 'rotY': 0.0}]
    dressers = [{'x': E - .55, 'z': -7.05, 'rotY': -1.5708}, {'x': 8.0, 'z': -(L - T - .55), 'rotY': 0.0}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (0, MIDC, 6.1, '#ffbe70', 2.1, 22), (0, 33.9, 3.3, '#ffc27a', 1.75, 11), (-3.7, FOOT - .1, .75, '#ffb866', 1.2, 11), (3.7, FOOT - .1, .75, '#ffb866', 1.2, 11),
        (GHOST[0], GHOST[1], 1.80, '#ffe0a8', 1.15, 10), (*WORK, 4.55, '#86a6ee', 1.9, 13), (-11.4, SCONCED[1], 2.5, '#ffb45c', 1.0, 11), (11.4, SCONCED[1], 2.5, '#ffb45c', 1.0, 11))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -13.8}, 'lights': lights}, everything


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1.5))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for spots, f in ((layout['wardrobes'], 1.35), (layout['dressers'], 1.2)) for s in spots]
    report = {'exit reached': reached(0, -L + 1), 'fronts of wardrobes and dressers reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots: f = deep + need / 2; zone = lib.box_of({'x': s['x'] + math.sin(s['rotY']) * f, 'z': s['z'] + math.cos(s['rotY']) * f, 'rotY': s['rotY']}, wide, need / 2 - .01); clear.append(sum(over(b, zone) for b in boxes))
    report['colliders in front of them'] = clear
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide)
    report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)])
    lane = min(min((b['minX'] for b in boxes if b['minX'] > 0 and over(b, {'minX': 0, 'maxX': 12, 'minZ': -d - .1, 'maxZ': -d + .1})), default=12) - max((b['maxX'] for b in boxes if b['maxX'] < 0 and over(b, {'minX': -12, 'maxX': 0, 'minZ': -d - .1, 'maxZ': -d + .1})), default=-12) for d in np.arange(.8, L - .8, .1))
    report['narrowest place of the straight way (m)'] = round(float(lane), 2)
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2); must(report['farthest open spot from a 2.2 m wide way (m)'] <= 2.5, 'a part of the room is reached by narrow ways only')
    ways = {}
    for name, hole_ in (('gap in the footlights shut', (-1.9, 1.9, FOOT - .3, FOOT + .3)), ('stage opening shut', (-5, 5, PRO0, PRO1)), ('middle aisle shut, front block', (-1.9, 1.9, 16.5, 17.5)), ('middle aisle shut, back block', (-1.9, 1.9, 24, 25)), ('left half shut at 17 m', (-12, 0, 16.8, 17.3)), ('right half shut at 25 m', (0, 12, 24.8, 25.3))):
        a, b, c, d = hole_; ways[name] = bool(flood(lib.grid(boxes + [{'minX': a, 'maxX': b, 'minZ': -d, 'maxZ': -c}]) >= .4, lib.cell(0, -1.5))[lib.cell(0, -L + 1)])
    report['another way round'] = ways
    lost_, where, ij = 0, None, np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near; begin = max(np.argwhere(open_ & wide).tolist(), key=lambda q: min(np.hypot(*(np.array(q) - c)) * STEP, 6)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut) and len(cut) < .5 * open_.sum():
            q = float(np.hypot(*(cut - c).T).max()) * STEP - 1.15
            if q > lost_: lost_, where = q, lib.spot_of(c)
    report['deepest dead end (m)'] = (round(lost_, 2), where)
    # How long to the nearest wardrobe, at 4 m a second.
    far_ = np.full(room.shape, 9e9); heap = []
    for f in fronts[:3]:
        c = min(np.argwhere(seen).tolist(), key=lambda q: math.dist(lib.spot_of(q), f)); far_[tuple(c)] = 0; heap.append((0, tuple(c)))
    while heap:
        e, c = lib.heapq.heappop(heap)
        if e > far_[c]: continue
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = (c[0] + dx, c[1] + dz)
                if 0 <= q[0] < room.shape[0] and 0 <= q[1] < room.shape[1] and seen[q] and e + math.hypot(dx, dz) * STEP < far_[q] - 1e-6: far_[q] = e + math.hypot(dx, dz) * STEP; lib.heapq.heappush(heap, (far_[q], q))
    w = np.where(seen, far_, 0); worst = np.unravel_index(int(w.argmax()), w.shape); report['farthest walk to a wardrobe (m)'] = (round(float(w.max()), 1), lib.spot_of(worst))
    report['colliders in the entrance zone and the exit zone'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.321}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .321, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]; report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    e = layout['eyes']; report['free round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['fronts of wardrobes and dressers reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'] and lane >= 3.4, 'narrow'); must(all(ways.values()), 'only one way'); must(lost_ <= 5, 'dead end')
    must(not any(report['colliders in the entrance zone and the exit zone']) and not clash, 'colliders'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4 and len(layout['wardrobes']) == 3 and len(layout['dressers']) == 2, 'counts'); must(report['free round the eyes (m)'] >= 1.2, 'eyes')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def check_world(layout, by_name, child_):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child_[s['piece']][0].data, spin(s) @ Matrix.Translation(child_[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -12.001 or high[0] > 12.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .32, 4, .035, 4.1), 'entrance casing': within(-1.59, 1.59, F + .01, .72, .035, 4.1), 'entrance opening': within(-1.19, 1.19, -1, .25, .035, 3.49), 'exit zone': within(-1.79, 1.79, L - 4, L - .33, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1), 'exit opening': within(-1.19, 1.19, L - .25, L + 1, .035, 3.49),
             "the monster's line, 1.5 m to each side, 0.4 to 3.4 m": within(-1.5, 1.5, .4, L - .4, .4, 3.4), 'the eyes, 1.1 m round': within(-1.1, 1.1, 12.7, 14.9, .95, 3.15)}
    for i, s in enumerate(layout['wardrobes']): q = lib.box_of(s, 1.0, .65); zones[f'wardrobe {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 3.45)
    for i, s in enumerate(layout['dressers']): q = lib.box_of(s, 1.1, .525); zones[f'dresser {i + 1}'] = within(q['minX'] + .01, q['maxX'] - .01, -q['maxZ'] + .01, -q['minZ'] - .01, .035, 1.24)
    print('CHECK zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    room = lib.grid(layout['colliders'] + [lib.box_of(s, 1.0, .65) for s in layout['wardrobes']] + [lib.box_of(s, 1.1, .525) for s in layout['dressers']]); mids = corner.mean(1); high_ = (lo[:, 2] < 1.8) & (hi[:, 2] > .06) & (np.abs(mids[:, 0]) < 11.6) & (mids[:, 1] > .4) & (mids[:, 1] < L - .4); far_ = np.zeros(len(mids)); boxes = layout['colliders']
    far_[high_] = clearance(mids[high_, 0], -mids[high_, 1], boxes); loose = {n: round(float(far_[(owner == n) & high_].max()), 2) for n in sorted(set(owner[high_])) if far_[(owner == n) & high_].max() > .12}; print('CHECK things lower than 1.8 m that stand outside every collider (piece: how far, m):', loose or 'none')
    print('CHECK highest floor piece (m):', round(max(v.co.z for n in ('boards', 'carpet') for v in by_name[n].data.vertices), 3))
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); n, golden, leaks, total = 3000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, .8), (0, 2.5), (0, 8.4), (0, 11.6), (0, 13.6), (0, 20.4), (0, 27), (0, 33), (0, 35), (-10, 2.6), (10, 2.8), (-10.6, 9.4), (10.9, 9.7), (-9.1, 10.5), (9.1, 10.5), (-10.2, 13), (10.2, 13), (-10.2, 24), (10.2, 24), (-6, 20), (6, 20), (-10.6, 34), (10.6, 33.4), (5, 30.3), (-5, 34.6)):
        for i in range(n):
            z = 1 - 2 * (i + .5) / n; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(40):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0; u, v = abs(x + d.x * q), 1.7 + d.z * q
                    if not (u <= 1.22 and v <= 3.52): first = tree.ray_cast(Vector((x, y, 1.7)), d); leaks.append([round(v, 2) for v in (x, y, *d)] + [owner[first[2]] if first[0] else 'free'])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:8])
    for s in layout['moving']:
        part, at = child_[s['piece']]; base = spin(s) @ Matrix.Translation(at); centre = base.translation; hits, lowest, reach = set(), 9, 0
        trees = [(q, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for q, m, mm in items if '/' not in q and q not in ('boards', 'carpet', 'brick', 'boxbay') and ((mm.translation - centre).length < 1.6 or q in ('stage', 'house', 'ceiling', 'curtain'))]
        for a in (-s['swing'], 0, s['swing']):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {m for m, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))
    who = [s for s in layout['placements'] + layout['moving'] if s['piece'] in {*LAPS, 'child', 'fanlady', 'far_gent', 'far_plum', 'far_gold'}]; off = [abs((math.degrees(s['rotY'] - math.atan2(-s['x'], -s['z'] - STAGE[1])) + 180) % 360 - 180) for s in who]; seats = sum(s['piece'] == 'seat' for s in layout['placements'])
    print('CHECK guests:', len(who), '| in the stalls', sum(s['y'] < 2 for s in who), 'on', seats, 'taken seats, one more is free | farthest anybody looks past the middle of the stage (degrees):', round(max(off), 1), '| on average', round(sum(off) / len(off), 1)); must(sum(s['y'] < 2 for s in who) == seats, 'an empty seat')


def trim(layout, by_name, boxes, names, tries=130):
    """Takes away every face that no player can see, in any copy of a piece. Looks from places to stand near the face itself and from all over
    the room, at four heights (the big pieces of this room are drawn in its own frame, so their origin says nothing about who is near)."""
    room = lib.grid(boxes); cells = np.argwhere(flood(room >= .4, lib.cell(0, -1.5))); k = np.random.default_rng(5); spots = np.array([(lib.spot_of(c)[0], -lib.spot_of(c)[1]) for c in cells]); pts, faces = [], []
    for s in layout['placements']:
        m, mesh = spin(s), by_name[s['piece']].data; first = len(pts); pts += [m @ v.co for v in mesh.vertices]; faces += [tuple(first + i for i in f.vertices) for f in mesh.polygons]
    tree = BVHTree.FromPolygons(pts, faces); before = after = 0
    for name in names:
        mesh = by_name[name].data; at_ = [np.array(spin(s)) for s in layout['placements'] + layout['moving'] if s['piece'] == name]; co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); co = co.reshape(-1, 3); gone = []
        order = [np.argsort(np.hypot(spots[:, 0] - m[0, 3], spots[:, 1] - m[1, 3])) for m in at_] if len(at_) > 1 else None
        for f in mesh.polygons:
            corners, seen = co[list(f.vertices)], False; each = tries * 5 if len(at_) == 1 else max(16, tries * 6 // len(at_))
            for i, m in enumerate(at_):
                q = corners @ m[:3, :3].T + m[:3, 3]; nrm = m[:3, :3] @ np.array(f.normal); mid = q.mean(0)
                close = np.argpartition(np.hypot(spots[:, 0] - mid[0], spots[:, 1] - mid[1]), 700)[:700] if order is None else order[i][:700]
                pick = np.concatenate([close[k.integers(0, 60, each // 3)] if order is not None else close[k.integers(0, 700, each // 2)], close[k.integers(0, 700, each // 3)], k.integers(0, len(spots), each // 3)]); look = np.column_stack([spots[pick], k.choice((1.0, 1.4, 1.7, 2.1), len(pick))])
                mix = k.random((len(look), len(q))) ** 2; mix /= mix.sum(1, keepdims=True); a = (mix @ q) * .94 + mid * .06 + nrm * .004; way = look - a; far_ = np.sqrt((way ** 2).sum(1)); ok = way @ nrm > .01 * far_
                for u, w, d in zip(a[ok], way[ok], far_[ok]):
                    if tree.ray_cast(Vector(u), Vector(w / d), d)[0] is None: seen = True; break
                if seen: break
            if not seen: gone.append(f.index)
        before += len(mesh.polygons); after += len(mesh.polygons) - len(gone); bm = bmesh.new(); bm.from_mesh(mesh); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(mesh); bm.free(); mesh.update()
    print('CHECK faces nobody can see: took away', before - after, 'of', before)


def materials():
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .58), 'cloth': material('cloth', white, .82), 'brass': material('brass', white, .32, .45), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc878'), 'glow-foyer': material('glow-foyer', '#a8702c', .6, emit='#a8651f')}


def finish_(p): return done(p, .22, .32, grime=.12, stand=False, tiny=.004, area=.03)


def main():
    start(1); lib.WOOD, lib.DARK, lib.EDGE, lib.GOLD = WOOD, DARK, EDGE, BRASS
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    materials(); lustre_, fan_, bag_ = chandelier(), fan_lady(), pendulum()
    pieces = [boards(), carpet(), brick(), stage(), curtain(), house(), ceiling(), boxbay(), footlight(), stall(), gent('gent', COATS * 1.25, PEARL * .85), gent('gent_glass', rgb('#2c2320') * 1.1, rgb('#6a6456'), True), officer(),
              finish_(lady('lady_rose', ROSE, PEARL * .95, None, True)), finish_(lady('lady_sea', SEA, IVORY, 'glass')), finish_(lady('lady_ivory', IVORY, PEARL, None, False, rgb('#5a1f44'))), child(), topper(), picture_hat('hat_plume', COATS * 1.6, IVORY * .8), picture_hat('hat_flower', SEA * .7, ROSE * .9, True),
              skirt('skirt_rose', ROSE, PEARL * .8), skirt('skirt_sea', SEA, IVORY * .8), skirt('skirt_ivory', IVORY, WINE), trousers(), far('far_gent', COATS * 1.5, 'gent'), far('far_plum', VIOLET * .95, 'hat', IVORY * .75), far('far_gold', IVORY * .95, 'toque', ROSE * .8), lustre_[0], fan_[0], bag_[0]]
    child_ = {'chandelier': (lustre_[1], (0, 0, 0)), 'fanlady': (fan_[1], FAN_AT), 'sandbag': (bag_[1], (0, 0, -.18))}
    for root, node in (('chandelier', 'sway'), ('fanlady', 'wave'), ('sandbag', 'swing')):
        e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child_[root][1]; child_[root][0].parent = e
    for o in pieces: o.data.validate()
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if os.environ.get('TRIM', '1') == '1': trim(layout, by_name, boxes, [n for n in by_name if n not in ('boards', 'carpet', 'brick', 'chandelier', 'sandbag', 'ceiling', 'curtain')])
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True); out = os.path.join(DRAFT, 'theatre.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child_[o.name][0]] if o.name in child_ else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}, {sum(len(q.data.vertices) for q in parts)} corners')
    mb = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    br.check_file(out, layout); check_world(layout, by_name, child_)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'theatre-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('theatre.glb', 'theatre-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child_: part, at = child_[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'theatre.blend'), compress=True)


if __name__ == '__main__':
    main()
