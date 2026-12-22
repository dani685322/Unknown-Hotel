"""Door 150, the boiler house that heats the whole hotel: original set pieces, the plan and its checks. Run with

    blender --background --factory-startup --threads 4 --python blender/boilerhouse_room.py

It plays the part of the library: same size, same layout keys. Built on library.py and exit_room.py, whose piece builder
and checks are reused. Pieces are modelled at the origin (metres, Z up, front toward -Y = +Z in the game); the plan is
in game coordinates with d = distance from the entrance. Inside `p.wall()` coordinates are (x right, y up, z to the viewer).

The idea: the steam pipes over the firing aisle are the ribs of a chest. The spine runs down into the middle boiler, and
that one has a mouth. The other six are asleep.
"""
import os
import shutil
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exit_room as ex
from exit_room import *

W, L, H = lib.W, lib.L, lib.H = 34.0, 46.0, 11.0
BAY = 4.6
DRAFT = os.path.join(tempfile.gettempdir(), 'boilerhouse-draft')  # both files are installed together, once every check has passed
BRICK, MORTAR, SOOT = rgb('#6a3022'), rgb('#1f1412'), rgb('#15100f')
IRON, STEEL, BLACK = rgb('#3a3c3d'), rgb('#6a6c6a'), rgb('#141414')
RUSTY, OXIDE, LAG = rgb('#7a3a1e'), rgb('#6b2a1c'), rgb('#7d6c55')
STONE, GOLD, COPPER = rgb('#4c443d'), rgb('#b88a3e'), rgb('#8a4c2e')
TIMBER, CREAM, COAL, GREEN = rgb('#5a3b26'), rgb('#a8966c'), rgb('#17171a'), rgb('#31463c')
EMBER, FLAME = np.array([1.9, .42, .10]), np.array([1.8, .66, .20])
SPINE, HEADER = 9.0, 4.9   # heights of the backbone and of the two steam mains
BAD = ex.BAD
def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- helpers
def flange(p, at, rot, r, tone, sides=9, wide=.06, fat=1.38):
    with p.moved(at, rot): p.turn([(r * .98, -wide, .7), (r * fat, -wide * .9, .8), (r * fat, wide * .9, 1.35), (r * .98, wide, 1.3)], tone, sides)


def plug(p, at, rot, r, tone, sides=8):
    """Closes the end of a pipe."""
    with p.moved(at, rot): p.turn([(r * 1.3, -.05, .8), (r * 1.3, .03, 1.3), (0, .05, 1.2)], tone, sides)


def coal(p, x0, x1, y0, y1, high, nx, ny, seed, tone=COAL, rough=.06):
    """A heap of coal, every facet its own black."""
    r = random.Random(seed)
    grid_ = [[Vector((x0 + (x1 - x0) * (i + (r.uniform(-.3, .3) if 0 < i < nx else 0)) / nx, y0 + (y1 - y0) * (j + (r.uniform(-.3, .3) if 0 < j < ny else 0)) / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for row in grid_:
        for v in row: v.z = max(0, high(v.x, v.y) + r.uniform(-rough, rough))
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = grid_[j][i], grid_[j][i + 1], grid_[j + 1][i + 1], grid_[j + 1][i]
            for t in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                k = r.random(); p.face([tuple(q) for q in t], tone * (3.6 if k > .93 else r.uniform(.8, 2.0)))


def lump(p, x, y, z, s, r, tone=COAL):
    with p.moved((x, y, z), (r.uniform(-40, 40), r.uniform(-40, 40), r.uniform(0, 90))): p.turn([(0, -s * .7, .7), (s, -s * .2, .9), (s * .9, s * .35, 1.6), (0, s * .75, 2.2)], tone, 5)


def lid(p, x, y, r, open_=0.0):
    """A round hatch cover that looks like a closed eye. `open_` leaves a red slit."""
    with p.moved((x, y, 0)):
        p.turn([(r * 1.25, 0), (r * 1.25, .05, 1.3), (r * 1.08, .09, 1.5), (r * 1.0, .03, .6)], IRON * 1.2, 11)
        if open_:
            p.mat = 'glow-red'; p.face(disc(r * .98, 14, z=.05), STONE, False); p.mat = 'iron'
        low = r * .28
        for way in (1, -1):  # upper lid and lower lid
            rows = []
            for k in range(4):
                t = k / 3
                rows.append(p.add([(r * math.cos(a), (r * math.sin(a) * way) * (1 - t) + t * (-low * math.sin(a) + (way * open_ * r * math.sin(a))), .05 + .17 * math.sin(t * PI * .5) * abs(math.sin(a)) ** .5) for a in (i / 7 * PI for i in range(8))], [IRON * (1.0 + .5 * t if way > 0 else .8 + .5 * t)] * 8))
            for a, b in zip(rows, rows[1:]):
                for i in range(7):
                    q = (a + i, a + i + 1, b + i + 1, b + i); p.tie(q if way > 0 else q[::-1])
        rivets(p, [(r * 1.17 * math.cos(a), r * 1.17 * math.sin(a), .065) for a in ((k + .5) / 8 * math.tau for k in range(8))], r * .11, STEEL)


# ---------------------------------------------------------------- the shell
def wall(name, kind, seed):
    """One bay, 4.6 m wide and 11 m high: plinth, brick, two mains, a tall blind arch like a church window above the gallery."""
    rng.seed(seed); p = Part(name); h = BAY / 2
    line = [(-h, -.25), (h, -.25)]
    p.sweep(line, [(.07, 0), (.07, .27), (.02, .33, 1.5), (0, .34, 1.2)], STONE, False)
    p.sweep(line, [(0, 4.55), (.08, 4.6, 1.3), (.08, 4.74, 1.5), (0, 4.8, 1.2)], STONE * .8, False)
    p.sweep(line, [(0, 9.66), (.1, 9.72, .7), (.1, 9.86, 1.4), (0, 9.9)], IRON, False)
    wide, foot, crown = 1.2, 5.5, 9.3; spring = crown - wide
    inside = lambda x, y, m=0: foot < y and abs(x) < wide + m and (y < spring or x * x + (y - spring) ** 2 < (wide + m) ** 2)
    soot = lambda y: .55 + .55 * min(1, max(0, (7.5 - y) / 7)) if y > 1.2 else .8
    with p.wall((0, -.25, 0)):
        for x0, x1, y0, y1 in ((-h, h, .3, foot), (-h, -wide, foot, crown), (wide, h, foot, crown), (-h, h, crown, 11)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        y, row = .36, 0
        while y < 9.6:
            tall = .30 if y < 4.4 else .42
            wide_ = .78 if y < 4.4 else 1.3
            if not 4.4 < y < 4.8:
                x = -1.95 - (wide_ / 2 if row % 2 else 0)
                while x < 1.93:
                    a, b = max(x, -1.95), min(x + wide_, 1.95)
                    if b - a > .08 and not inside((a + b) / 2, y + tall / 2, .16):
                        k = rng.random()
                        t = BRICK * rng.uniform(.6, 1.2) * soot(y) * (np.array([.5, .5, .6]) if k < .14 else np.array([1.4, 1.2, .9]) if k > .93 else 1)
                        quad(p, a + .012, b - .012, y + .011, y + tall - .011, 0, t)
                    x += wide_
            y += tall; row += 1
        for s in (-1, 1):  # half piers: they meet the next bay's
            for k in range(9):
                y0 = .34 + k * 1.035
                p.face(mir([(1.95, y0, .13), (h, y0, .13), (h, y0 + 1.02, .13), (1.95, y0 + 1.02, .13)], s), BRICK * rng.uniform(.55, .85) * soot(y0))
            p.face(mir([(1.95, .34, 0), (1.95, .34, .13), (1.95, 9.66, .13), (1.95, 9.66, 0)], s), BRICK * .4)
            p.box((.35, .26, .17), (s * (h - .175), 9.5, .085), STONE, 'D' + ('R' if s > 0 else 'L'))
        for k in range(9):  # ring of the arch
            a, b = (k + .04) / 9 * PI, (k + .96) / 9 * PI
            p.face([(q * math.cos(t), spring + q * math.sin(t), .03) for q, t in ((wide, a), (wide + .27, a), (wide + .27, b), (wide, b))], (OXIDE * 1.25 if k % 2 else BRICK * .7) * rng.uniform(.8, 1.1))
        ring = [(wide, foot)] + [(wide * math.cos(a), spring + wide * math.sin(a)) for a in (k / 9 * PI for k in range(10))] + [(-wide, foot)]
        p.sweep(ring, [(0, .03), (0, -.2, .55)], BRICK * .8, False)
        p.face([(-wide - .1, foot, .06), (wide + .1, foot, .06), (wide + .1, foot, -.2), (-wide - .1, foot, -.2)][::1], STONE)
        sheet(p, -wide - .2, wide + .2, foot - .1, crown + .3, -.2, 2, 4, lambda x, y: SOOT * rng.uniform(.8, 1.8))
        if kind == 'pipes':
            for x, r, t in ((-.8, .13, OXIDE * 1.2), (-.38, .1, STEEL * .7), (.16, .2, IRON * 1.1), (.76, .15, RUSTY)):
                p.pipe([(x, 4.0, .16), (x, 5.4, .04), (x, 9.2, .04), (x, 9.6, .2), (x, 10.95, .2)], r, t, 5)
                if r > .12: flange(p, (x, 6.6 + .5 * x, .04), (-90, 0, 0), r, t, 6)
        else:  # shutters of sheet iron, bolted across a window that has nothing behind it
            for k in range(3):
                x0 = -1.12 + k * .76
                p.face([(x0, foot, -.13), (x0 + .7, foot, -.13), (x0 + .7, spring + (.95 if k == 1 else .55), -.13), (x0, spring + (.95 if k == 1 else .55), -.13)], (IRON, GREEN * .8, IRON * .8)[k] * rng.uniform(.8, 1.1))
            for y in (6.0, 7.6): p.box((2.4, .14, .07), (0, y, -.09), RUSTY * .8, 'LRD'); rivets(p, [(-.75 + k * .5, y, -.05) for k in range(4)], .04, RUSTY)
        for y, z, r, t in ((3.98, .16, .125, IRON * 1.15), (4.3, .14, .085, RUSTY)):  # mains that run right round the house
            p.pipe([(-h, y, z), (h, y, z)], r, t, 6)
            flange(p, (.9 if r > .1 else -.7, y, z), (0, 90, 0), r, t, 7)
        for x in (-1.3, 1.3): p.box((.07, .75, .06), (x, 4.12, .03), IRON, 'DB'); p.box((.07, .05, .26), (x, 3.83, .13), IRON, 'D')
    return p.done(.4, .3)


def gate():
    """6.4 m of door wall: the game's casing covers the opening. Above it a round soot-black opening behind bars."""
    rng.seed(6); p = Part('gate')
    with p.wall((0, -.25, 0)):
        for x0, x1, y0, y1 in ((-3.2, -1.2, 0, 3.5), (1.2, 3.2, 0, 3.5), (-3.2, 3.2, 3.5, 11)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        bricks(p, -3.2, 3.2, .34, 9.66, 0, lambda x, y: not (abs(x) < 1.42 and y < 3.9) and math.dist((x, y), (0, 7.0)) > 1.35, 1.0, .36, BRICK * .72)
        for s in (-1, 1):
            p.face(mir([(1.2, 0, -.25), (1.2, 0, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25)], -s), BRICK * .4)
            quad(p, *sorted((s * 1.62, s * 3.2)), 0, .34, .01, STONE)
            for k in range(5): p.box((.5, .42, .08), (s * 2.0, .6 + k * .86, .04), STONE * rng.uniform(.8, 1.2), 'D')
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -.25), (-1.2, 3.5, -.25)][::-1], BRICK * .4)
        for k in range(9):  # flat arch over the lintel
            x = -1.96 + k * .49; lean = (k - 4) * .035
            p.face([(x - .235 + lean * .2, 4.14, .05), (x + .235 + lean * .2, 4.14, .05), (x + .25 + lean * 2, 4.66 + (.12 if k == 4 else 0), .05), (x - .25 + lean * 2, 4.66 + (.12 if k == 4 else 0), .05)], (STONE * 1.4 if k % 2 == 0 else BRICK) * rng.uniform(.8, 1.1))
        with p.moved((0, 7.0, 0)):
            p.turn([(1.5, 0), (1.5, .1, 1.3), (1.32, .14, 1.5), (1.2, .05, .8), (1.18, -.01, .5)], STONE * 1.2, 18)
            p.face(disc(1.2, 18, z=-.005), BLACK * .5, False)
            for k in range(5): p.box((.08, 2 * math.sqrt(1.2 - (k - 2) ** 2 * .19) , .06), ((k - 2) * .42, 0, .04), IRON, 'DBF')
            rivets(p, [(1.41 * math.cos(a), 1.41 * math.sin(a), .12) for a in (k / 12 * math.tau for k in range(12))], .05, IRON)
        for y, z, r, t in ((5.05, .16, .125, IRON * 1.15), (5.35, .14, .085, RUSTY)):  # the mains step over the door
            low = 3.98 if r > .1 else 4.3
            p.pipe(curve([(-3.2, low, z), (-2.95, low, z), (-2.66, low + .25, z), (-2.6, y - .2, z), (-2.3, y, z), (2.3, y, z), (2.6, y - .2, z), (2.66, low + .25, z), (2.95, low, z), (3.2, low, z)], 2), r, t, 7)
            for x in (-1.4, 1.4): flange(p, (x, y, z), (0, 90, 0), r, t, 8)
        for s in (-1, 1): p.pipe([(s * 2.86, 0, .1), (s * 2.86, 9.6, .1), (s * 2.86, 10.95, .14)], .09, OXIDE, 6)
    line = [(-3.2, -.25), (3.2, -.25)]
    p.sweep(line, [(0, 9.66), (.1, 9.72, .7), (.1, 9.86, 1.4), (0, 9.9)], IRON, False)
    return p.done(.4, .3)


def roof():
    """4.6 m of ceiling, 34 m across: a barrel of sooted brick between riveted girders."""
    rng.seed(8); p = Part('roof'); h = BAY / 2
    n, m = 6, 9
    first = p.add([(-17 + 34 * i / m, h - BAY * j / n, 10.15 + .8 * math.sin(PI * j / n) ** .8) for j in range(n + 1) for i in range(m + 1)], [BRICK * rng.uniform(.28, .6) * (.8 + .35 * (abs(i - m / 2) / m)) for j in range(n + 1) for i in range(m + 1)])
    for j in range(n):
        for i in range(m): a = first + j * (m + 1) + i; p.tie((a, a + 1, a + m + 2, a + m + 1)[::1])
    for x in range(-15, 16, 3):  # ribs of the barrel
        pts = [(x, h - BAY * j / n, 10.12 + .8 * math.sin(PI * j / n) ** .8) for j in range(n + 1)]
        for a, b in zip(pts, pts[1:]): p.face([(a[0] - .14, *a[1:]), (a[0] + .14, *a[1:]), (b[0] + .14, *b[1:]), (b[0] - .14, *b[1:])], BRICK * rng.uniform(.5, .75))
    # Half of a girder at each end of the bay would show a seam: this one stands wholly on the far border.
    y = h - .19
    p.box((34, .06, .62), (0, y, 9.98), IRON, 'LRTD'); p.box((34, .34, .07), (0, y, 9.66), IRON * 1.15, 'LR')
    for s in (-1, 1):
        for k in range(5): p.box((.07, .13, .56), (-15.2 + k * 7.6, y + s * .09, 9.98), IRON * .9, 'TD')
    for k in range(9): p.box((.5, .3, .03), (-15.2 + k * 3.8, y, 9.61), IRON * .9, 'T')
    return p.done(.6, .35)


def plates():
    """Middle of the floor, 9.2 x 4.6 m: iron firing plates, two rails that lead to the mouth, ash in the gutters."""
    rng.seed(9); p = Part('plates'); h = BAY / 2
    p.face([(-4.6, -h, .0), (4.6, -h, .0), (4.6, h, .0), (-4.6, h, .0)], BLACK * .7, False)
    for i in range(6):
        for j in range(3):
            x0, y0 = -4.6 + i * 1.5333, -h + j * 1.5333
            t = (IRON * .72 if (i + j) % 2 else IRON * .56 + RUSTY * .10) * rng.uniform(.75, 1.05)
            p.face([(x0 + .02, y0 + .02, .012), (x0 + 1.513, y0 + .02, .012), (x0 + 1.513, y0 + 1.513, .012), (x0 + .02, y0 + 1.513, .012)], [t * rng.uniform(.55, 1.3) for _ in range(4)], False)
            rivets(p, [(x0 + a, y0 + b, .012) for a in (.1, 1.43) for b in (.1, 1.43)], .019, STEEL * .6)
    for x, y, a, b in ((-2.3, .4, 1.1, .6), (2.0, -1.0, .8, .9), (3.8, 1.0, .6, 1.0), (-4.0, -1.1, .5, .9), (-.05, .5, .36, 1.3)):  # ash
        p.face([(x + a * q * math.cos(k / 9 * math.tau), y + b * q * math.sin(k / 9 * math.tau), .0155) for k, q in ((k, rng.uniform(.6, 1.05)) for k in range(9))], [IRON * rng.uniform(.28, .62) for _ in range(9)], False)
    for k in range(26):  # crumbs of coal
        x, y, r = rng.choice((-1, 1)) * rng.uniform(.75, 4.5) if k % 4 else rng.uniform(-.35, .35), rng.uniform(-2.2, 2.2), rng.uniform(.02, .035)
        q = p.add([(x + r * math.cos(a), y + r * math.sin(a), .012) for a in (k, k + 2.1, k + 4.2)] + [(x, y, .012 + min(.018, r * .8))], [COAL * .6] * 3 + [COAL * 4], False)
        for i in range(3): p.tie((q + i, q + (i + 1) % 3, q + 3), False)
    for s in (-1, 1):
        for a, b, z, t in ((.50, .62, .026, STEEL * .62), (.42, .50, .018, BLACK), (.62, .70, .018, BLACK)): p.face([(s * (a if s > 0 else b), -h, z), (s * (b if s > 0 else a), -h, z), (s * (b if s > 0 else a), h, z), (s * (a if s > 0 else b), h, z)], t, False)
    return p.done(.2, .5, dirt=.8)


def flags():
    """Side floor, 12.4 x 4.6 m, of worn flagstones."""
    rng.seed(12); p = Part('flags'); h = BAY / 2
    p.face([(-6.2, -h, .0), (6.2, -h, .0), (6.2, h, .0), (-6.2, h, .0)], MORTAR * .8, False)
    for j in range(4):
        x, row = -6.2, .0
        while x < 6.15:
            w = rng.uniform(.9, 1.6); b = min(6.2, x + w)
            if 6.2 - b < .5: b = 6.2
            y0 = -h + j * 1.15; k = rng.uniform(0, .008)
            p.face([(x + .015, y0 + .015, .008 + k), (b - .015, y0 + .015, .008 + k), (b - .015, y0 + 1.135, .008 + k), (x + .015, y0 + 1.135, .008 + k)], [STONE * rng.uniform(.4, .85) * (np.array([1.15, .92, .8]) if rng.random() < .3 else 1) for _ in range(4)], False)
            x = b
    return p.done(.2, .5)


# ---------------------------------------------------------------- the animals
def shell(p, R, z0, z1, n, sides, tone, hoops=1.02):
    """The upper half of a riveted drum, lying. In wall coordinates round its own middle."""
    prof, step = [(0, z0 - .22, .7), (R * .7, z0 - .16, .8), (R, z0, .9)], (z1 - z0) / n
    for k in range(n):
        r = R * (hoops if k % 2 else 1)
        prof += [(r, z0 + k * step + .005, 1.25 if k % 2 else .7), (r, z0 + (k + 1) * step, 1.0)]
    p.turn(prof, tone, sides, .5)
    for k in range(1, n):
        for i in range(1, 8):
            a = i / 8 * PI
            with p.moved((0, 0, z0 + k * step + (.09 if k % 2 else -.09)), (0, 0, math.degrees(a))), p.moved((R * hoops, 0, 0), (0, 90, 0)): rivets(p, [(0, 0, 0)], .045, tone * 1.5)


def firedoor(p, x, y, w, h, bars, z=0):
    d = arch(w, h, x, y, 6, h * .4)
    p.mat = 'glow-fire'; p.face([(a, b, z + .02) for a, b in d], STONE, False); p.mat = 'iron'
    p.sweep(d, [(.11, z), (.11, z + .1, 1.2), (.05, z + .15, 1.6), (0, z + .13, 1.3), (0, z + .02, .6)], IRON * 1.15)
    for k in range(bars):
        t = (k + .5) / bars
        ww = w * (1 if t < .6 else math.sqrt(max(.1, 1 - ((t - .6) / .42) ** 2)))
        p.box((ww - .04, h / bars * .66, .07), (x, y + h * t, z + .08), IRON * (1.15 if k % 2 else .95), 'DLR')
    s = 1 if x < 0 else -1
    for q in (.24, .7): p.box((.24, .07, .04), (x - s * w * .42, y + h * q, z + .15), STEEL * .8, 'D')
    p.pipe([(x + s * w * .3, y + h * .36, z + .12), (x + s * w * .3, y + h * .36, z + .22), (x + s * w * .3, y + h * .62, z + .22), (x + s * w * .3, y + h * .62, z + .12)], .02, STEEL * 1.3, 4)


def setting(p, half, y0, y1, top, wallx, ledge=None, piers=3):
    """Brick sides and back of a boiler. `ledge` = (along, height): an iron shelf between two piers, on the right side."""
    for s in (-1, 1):
        a, b = (y0, y1) if s > 0 else (-y1, -y0)
        with p.wall((s * wallx, 0, 0), 90 * s):
            quad(p, a, b, 0, top, -.012, MORTAR)
            bricks(p, a, b, .3, top, 0, None, .78, .292, BRICK * .95)
            quad(p, a, b, 0, .3, .03, STONE * .8)
            deep = half - wallx
            for k in range(piers):
                x = a + .28 + (b - a - .56) * k / (piers - 1)
                p.box((.46, top - .02, deep), (x, top / 2 - .01, deep / 2), BRICK * rng.uniform(.6, .85), 'DFB')
                p.box((.12, top - .5, .03), (x, top / 2 + .05, deep + .008), IRON * 1.2, 'DBF'); rivets(p, [(x, .5 + q * (top - 1.0) / 2, deep + .023) for q in range(3)], .04, STEEL)
            if ledge and s > 0:
                x, h = ledge
                p.box((.86, .045, deep + .04), (x, h - .0225, deep / 2 + .02), IRON * 1.5, 'D')
                for q in (-.34, .34): p.face([(x + q - .02, h - .045, 0), (x + q - .02, h - .045, deep), (x + q - .02, h - .3, 0)], IRON); p.face([(x + q + .02, h - .3, 0), (x + q + .02, h - .045, deep), (x + q + .02, h - .045, 0)], IRON); p.face([(x + q - .02, h - .3, 0), (x + q + .02, h - .3, 0), (x + q + .02, h - .045, deep), (x + q - .02, h - .045, deep)], IRON * 1.2)
    with p.wall((0, y1, 0), 180): quad(p, -wallx, wallx, 0, top, -.0, MORTAR * 1.4); bricks(p, -wallx, wallx, .3, top, .012, None, .8, .3, BRICK * .8)
    path = [(-half, y1 + .0), (-half, y0), (half, y0), (half, y1 + .0)]
    p.sweep(path, [(-.02, top - .1), (.0, top - .08, 1.2), (.0, top + .06, 1.4), (-.1, top + .08, 1.2)], STONE, False)
    p.face([(-half + .1, y0 + .1, top + .08), (half - .1, y0 + .1, top + .08), (half - .1, y1, top + .08), (-half + .1, y1, top + .08)], BRICK * .5)
    p.face([(half, y1, top - .1), (-half, y1, top - .1), (-half + .1, y1, top + .08), (half - .1, y1, top + .08)], STONE)


SIDE = 1.95
def boiler():
    """A Lancashire boiler asleep in its bricks: 3.9 wide, 5.8 deep, 4.9 tall, its uptake runs to the ceiling. Front at y = -2.9."""
    rng.seed(33); p = Part('boiler'); R, up = 1.7, 2.45
    F = 2.5  # the brick front
    setting(p, SIDE, -F, 2.9, 2.35, 1.75, (.35, 1.12))
    with p.wall((0, 0, up)):
        shell(p, R, -2.35, F, 5, 12, IRON * 1.05)
    with p.wall((0, -F, 0)):
        quad(p, -SIDE, SIDE, 0, 2.35, -.012, MORTAR)
        bricks(p, -SIDE, SIDE, .3, 2.3, 0, lambda x, y: math.dist((x, y), (0, up)) > 1.6 and not (.2 < abs(x) < 1.25 and y < .72), .5, .22, BRICK)
        quad(p, -SIDE, SIDE, 0, .1, .05, STONE)
        with p.moved((0, up, 0)):
            p.turn([(R * 1.06, -.12, .8), (R * 1.06, .1, 1.2), (R, .17, 1.6), (R * .9, .17, 1.2), (R * .88, .1, .6), (R * .86, .1, .9), (0, .1, 1.1)], IRON * 1.15, 19)
            rivets(p, [(R * .955 * math.cos(a), R * .955 * math.sin(a), .17) for a in (k / 18 * math.tau for k in range(18))], .045, STEEL)
        with p.moved((0, 0, .1)):
            for s in (-1, 1):
                firedoor(p, s * .7, 1.62, .84, .82, 4)
                lid(p, s * .66, 3.2, .3)
            with p.moved((0, 0, 0)): dial(p, 0, 3.72, .19, 65, .0, 10, 5, 'iron')
            p.pipe([(0, 2.55, .02), (0, 2.55, .16), (0, 3.25, .16), (0, 3.25, .02)], .035, GOLD, 5)
            for y in (2.6, 3.2): p.box((.12, .09, .1), (0, y, .16), GOLD * .9, 'D')
        for s in (-1, 1):  # ash pits, still red
            d = arch(.86, .5, s * .7, .14, 5, .2)
            p.mat = 'glow-red'; p.face([(x, y, .012) for x, y in d], STONE, False); p.mat = 'iron'
            p.sweep(d, [(.09, 0), (.09, .09, 1.2), (0, .1, 1.5), (0, .012, .5)], IRON)
            for k in range(5): p.box((.06, .44, .05), (s * .7 - .33 + k * .165, .36, .06), IRON * .8, 'DBF')
        p.box((3.0, .035, .3), (0, .055, .2), IRON * 1.1, 'DF')
        for s in (-1, 1): p.pipe(curve([(s * 1.72, 0, .16), (s * 1.72, 1.9, .16), (s * 1.62, 2.6, .2), (s * 1.62, 3.0, .1)], 1), .06, COPPER, 4)
    # Dome, safety valve and the pipe forward to the main; uptake behind.
    with p.moved((0, -.55, up + R - .12)):
        p.turn([(.62, 0), (.62, .08, 1.4), (.46, .1, .8), (.46, .44), (.38, .60, 1.2), (0, .71, 1.4)], IRON * 1.2, 10); rivets(p, [(.54 * math.cos(a), .54 * math.sin(a), .08) for a in (k / 8 * math.tau for k in range(8))], .04, STEEL)
    p.pipe(curve([(0, -.95, 4.42), (0, -1.5, 4.5), (0, -2.1, 4.8), (0, -2.85, HEADER)], 2), .15, OXIDE * 1.2, 5); flange(p, (0, -1.5, 4.5), (75, 0, 0), .15, OXIDE, 8)
    with p.moved((0, 1.0, up + R - .06)): p.turn([(.2, 0), (.2, .06, 1.4), (.08, .1), (.08, .34), (.13, .36, 1.4), (0, .46, 1.3)], GOLD * .9, 8)
    p.pipe([(0, 1.0, up + R + .3), (.75, 1.0, up + R + .42)], .02, STEEL, 4); p.box((.12, .12, .12), (.75, 1.0, up + R + .42), IRON)
    with p.moved((.75, 2.1, 0)):
        p.turn([(.58, 3.3), (.58, 3.86, 1.2), (.5, 3.9, 1.3), (.44, 3.92), (.44, 6.4), (.47, 6.42, 1.3), (.47, 6.57, 1.4), (.44, 6.59), (.44, 8.8), (.47, 8.82, 1.3), (.47, 8.97, 1.4), (.44, 10.9)], IRON * .95 + RUSTY * .15, 7)
    return p.done(.55, .24, [((s * .7, -F - .7, z), FLAME, .9, 1.6) for s in (-1, 1) for z in (.35, 1.9)], plain={'brass': 'iron'})


def lips(w, up, down, y):
    """The outline of the fire door, counter-clockwise from the lower left: an oven arch whose corners hang down."""
    right = [(w * a, y + (up if b > 0 else down) * b) for a, b in ((.55, -.84), (.92, -1.0), (1.0, -.72), (.99, -.12), (.88, .42), (.66, .78), (.36, .96))]
    return [(-a, b) for a, b in right[1::-1]] + [(0, y - down * .74)] + right + [(0, y + up)] + [(-a, b) for a, b in reversed(right[2:])]


def flames(w, base, high, seed, n=19):
    """The light of a bed of coals, as a strip of quads: [(x, foot, top)]. Uneven, but no paper flames."""
    r = random.Random(seed); out = []
    for k in range(n + 1):
        x = -w + 2 * w * k / n; dome = max(0, 1 - (x / w) ** 2) ** .5
        out.append((x, base(x), base(x) + high * (.2 + .8 * dome) * (1 + .10 * math.sin(k * 1.9 + seed) + r.uniform(-.09, .09))))
    return out


HEAD = 2.9
def head():
    """The middle boiler, 5.8 wide and 7.8 long. The spine comes down into it, and its fire door is a mouth. Slippers in front."""
    rng.seed(150); p = Part('head'); R, up, F = 2.5, 2.95, 3.35
    setting(p, HEAD, -F, 3.9, 2.8, 2.62, (.0, 1.15), 4)
    with p.wall((0, 0, up)): shell(p, R, -3.45, F, 7, 18, IRON)
    y0, wide = 1.95, 1.62
    with p.wall((0, -F, 0)):
        quad(p, -HEAD, HEAD, 0, 2.8, -.012, MORTAR)
        bricks(p, -HEAD, HEAD, .3, 2.75, 0, lambda x, y: math.dist((x, y), (0, up)) > 2.35, .56, .245, BRICK)
        quad(p, -HEAD, HEAD, 0, .3, .05, STONE)
        with p.moved((0, up, 0)):
            p.turn([(R * 1.05, -.15, .8), (R * 1.05, .1, 1.2), (R, .19, 1.6), (R * .92, .19, 1.2), (R * .9, .06, .6), (R * .88, .06, .9), (R * .66, .09, 1.0), (R * .44, .12, 1.05), (R * .2, .15, 1.0), (0, .16, 1.0)], IRON * 1.1, 26)
            rivets(p, [(R * .96 * math.cos(a), R * .96 * math.sin(a), .19) for a in (k / 30 * math.tau for k in range(30))], .055, STEEL)
        for i in range(len(p.points)):  # soot licks up from the door, rust runs down from the rim
            v = p.points[i]
            if v.y < -F - .05 and math.dist((v.x, v.z), (0, up)) < R * .9: p.tones[i] = p.tones[i] * (.45 + .5 * min(1, abs(v.x) / 1.7) + rng.uniform(-.12, .12)) + RUSTY * max(0, rng.uniform(-.15, .22))
        for s in (-1, 1): p.box((.05, 1.5, .03), (s * .62, 4.3, .14), IRON * .7, 'D'); rivets(p, [(s * .62, 3.7 + k * .24, .155) for k in range(6)], .035, STEEL)
        # the mouth
        out = lips(wide, .80, .66, y0)
        p.sweep(out, [(.42, .02), (.42, .24, 1.0), (.36, .30, 1.4), (.16, .34, 1.2), (.12, .46, 1.7), (.0, .46, 1.4), (-.03, .30, .8), (-.03, .10, .5)], IRON * 1.15 + RUSTY * .12)
        n = len(out)
        rivets(p, [(out[i][0] * 1.16, y0 + (out[i][1] - y0) * 1.36, .32) for i in range(n) if i not in (0, 4)], .055, STEEL)
        p.face([(x, y, .17) for x, y in out], [SOOT * .8 if y > y0 + .1 else OXIDE * .9 for x, y in out], False)
        foot = lambda x: y0 - .66 * (.74 + .26 * min(1, abs(x) / (wide * .92)) ** 2) - .02
        for mat_, high, z, seed in (('glow-red', .98, .19, 3), ('glow-fire', .50, .215, 8)):
            p.mat = mat_; row = flames(wide * .93, foot, high, seed)
            for a, b in zip(row, row[1:]): p.face([(a[0], a[1], z), (b[0], b[1], z), (b[0], b[2], z), (a[0], a[2], z)], STONE, False)
        p.mat = 'iron'
        r = random.Random(5)
        for k in range(17):  # what it chews on
            x = -1.38 + k * .172; lump(p, x, foot(x) + r.uniform(.03, .15), .31 + r.uniform(-.04, .04), r.uniform(.08, .15), r)
        def edge(x):
            """Height of the arch over x."""
            pts = sorted((q for q in out if q[1] > y0 - .2), key=lambda q: q[0])
            for a, b in zip(pts, pts[1:]):
                if a[0] <= x <= b[0]: return a[1] + (b[1] - a[1]) * (x - a[0]) / max(1e-6, b[0] - a[0])
            return y0
        for k in range(13):  # the bars of the grate: a row hangs from above, a row stands below, and they do not quite meet
            x = (k - 6) * .228
            if k in (3,): continue  # one has burnt away
            top_ = edge(x) + .05; p_tooth(p, x, top_, -(top_ - (y0 + .30)) * (.86 + .2 * math.cos(k * 2.6)), .36, .07)
            if k < 12 and k != 8: p_tooth(p, x + .114, foot(x + .114) - .04, .30 + .07 * math.cos(k * 1.7), .38, .07)
        for s in (-1, 1):  # hinges of the jaw, with their chains going up
            with p.moved((s * (wide + .30), y0 - .1, .2), (0, 0, 0)): p.turn([(.26, -.1), (.26, .16, 1.3), (.18, .22, 1.5), (0, .24, 1.3)], IRON * 1.3, 10); rivets(p, [(.17 * math.cos(a), .17 * math.sin(a), .22) for a in (q * PI / 2.5 for q in range(5))], .035, STEEL)
            for q in range(7):
                with p.moved((s * 1.92, y0 + .24 + q * .17, .3)): links(p, 0, 0, 0, q)
            with p.moved((0, 0, .12)): lid(p, s * 1.05, 4.0, .36, .2)
        # nose: twin cocks and the water glass; brow: one gauge
        for s in (-1, 1):
            p.pipe([(s * .17, 3.36, .1), (s * .17, 3.36, .26)], .08, IRON * 1.3, 7)
            with p.moved((s * .17, 3.36, .26)): p.turn([(.12, -.03), (.12, .03, 1.4), (.07, .04, .8), (.06, -.02, .3), (0, -.02, .2)], GOLD * .55, 8)
        p.mat = 'brass'; p.pipe([(0, 3.6, .1), (0, 3.6, .24), (0, 4.35, .24), (0, 4.35, .1)], .04, GOLD, 5); dial(p, 0, 4.8, .27, 200, .1, 14, 7, 'iron'); p.mat = 'iron'
        # the tongue: a plate to push coal over
        a, b = (1.36, .40, .74), (.80, 1.06, .56)
        for t0, t1 in ((0, .5), (.5, 1)):
            q = [tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) for t in (t0, t1)]
            tone = IRON * .9 + RUSTY * (.25 if t0 else .1)
            p.face([(-q[1][2], q[1][0], q[1][1]), (q[1][2], q[1][0], q[1][1]), (q[0][2], q[0][0], q[0][1]), (-q[0][2], q[0][0], q[0][1])], [tone * 1.3, tone * 1.3, tone * .8, tone * .8])
            p.face([(-q[0][2], q[0][0] - .04, q[0][1]), (q[0][2], q[0][0] - .04, q[0][1]), (q[1][2], q[1][0] - .04, q[1][1]), (-q[1][2], q[1][0] - .04, q[1][1])], IRON * .4)
        for s in (-1, 1): p.pipe([(s * a[2], a[0] + .05, a[1]), (s * b[2], b[0] + .05, b[1])], .055, IRON * 1.5, 4)
        p.pipe([(-b[2], b[0], b[1]), (b[2], b[0], b[1])], .045, STEEL, 5)
        r = random.Random(12)
        for k in range(9): t = r.uniform(.05, .8); lump(p, r.uniform(-.42, .42), a[0] + (b[0] - a[0]) * t + .05, a[1] + (b[1] - a[1]) * t, r.uniform(.05, .1), r)
        for s in (-1, 1): p.pipe([(s * .46, 0, .92), (s * .46, .9, .92)], .05, IRON, 5)
    # Slippers: somebody has warmed their feet here.
    for s, turn, y in ((-1, 5, -5.35), (1, -9, -5.31)):
        with p.moved((s * .145, y, .032), (0, 0, turn)):
            sole = [(.062 * math.cos(a) * (1 + .14 * math.sin(a)), .15 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))]
            wine = rgb('#8a2230')
            p.plate(sole, .022, wine * .55)
            rows = []
            for y1, w, h in ((.155, .03, .03), (.12, .058, .062), (.05, .066, .082), (-.0, .066, .085)): rows.append(p.add([(w * math.cos(a), y1, .015 + h * math.sin(a)) for a in (k / 6 * PI for k in range(7))], [wine * (1.1 + .4 * math.sin(k / 6 * PI)) for k in range(7)]))
            for a, b in zip(rows, rows[1:]):
                for i in range(6): p.tie((a + i, b + i, b + i + 1, a + i + 1)); p.tie((a + i, a + i + 1, b + i + 1, b + i))
            p.pipe([(.066 * math.cos(a), -.0, .015 + .088 * math.sin(a)) for a in (k / 6 * PI for k in range(7))], .011, CREAM * 1.3, 4)
    # Crown: dome, the neck with its rings, and the pipes that feed the house.
    with p.moved((0, -.3, up + R - .1)):
        p.turn([(1.0, 0), (1.0, .1, 1.4), (.8, .13, .8), (.76, .62), (.62, .84, 1.3), (.5, .9)], IRON * 1.2, 16); rivets(p, [(.9 * math.cos(a), .9 * math.sin(a), .1) for a in (k / 14 * math.tau for k in range(14))], .05, STEEL)
    neck = curve([(0, -5.06, SPINE), (0, -3.9, SPINE + .02), (0, -2.2, 8.7), (0, -.75, 7.7), (0, -.3, 6.1)], 3)
    p.pipe(neck, lambda t: .34 + .16 * t, OXIDE * 1.15, 10)
    for i in range(1, len(neck) - 1):
        t = i / (len(neck) - 1); way = (neck[i + 1] - neck[i - 1]).normalized()
        flange(p, neck[i], (math.degrees(math.atan2(-way.y, way.z)), 0, 0), .34 + .16 * t, OXIDE * 1.2, 10, .1, 1.3)
    for s in (-1, 1):
        for x, y, r, t, top in ((1.25, 1.3, .2, RUSTY, 8.2), (1.75, 2.4, .15, IRON * 1.2, 7.4), (.8, 3.0, .24, OXIDE, 8.8)):
            base = up + math.sqrt(R * R - x * x) - .1
            p.pipe(curve([(s * x, y, base), (s * x, y, base + 1.0), (s * (x + .5), y + .1, top - .6), (s * (x + .6), y + .1, 10.9)], 2), r, t, 7)
            flange(p, (s * x, y, base + .25), (0, 0, 0), r, t, 9); flange(p, (s * (x + .58), y + .1, 9.6), (0, 0, 0), r, t, 9)
    fires = [((x, -F - .75, 1.55), EMBER, .75, 1.7) for x in (-1.0, 0, 1.0)]
    return p.done(.6, .22, fires)


def p_tooth(p, x, y, tall, z, w=.1):
    """One bar of the grate: a four-sided spike, worn bright at the tip. `tall` is negative for the upper row."""
    way = 1 if tall > 0 else -1
    base = [(x - w, y, z - .07), (x + w, y, z - .07), (x + w, y, z + .07), (x - w, y, z + .07)]
    mid = [(x + (a - x) * .95, y + tall * .6, z + (c - z)) for a, _, c in base]
    tip = [(x + (a - x) * .5, y + tall, z + (c - z) * .6) for a, _, c in base]
    a, b, c = (p.add(q, [STEEL * s] * 4) for q, s in ((base, .3), (mid, .55), (tip, 1.0)))
    for lo, hi in ((a, b), (b, c)):
        for i in range(4):
            j = (i + 1) % 4; q = (lo + i, lo + j, hi + j, hi + i); p.tie(q if way < 0 else q[::-1])
    p.tie((c + 3, c + 2, c + 1, c) if way < 0 else (c, c + 1, c + 2, c + 3))


def chimney():
    """Back to back with the mouth: a brick shaft to the ceiling, 3.6 wide, 1.75 deep, and its throat. Sill at 0.92 m."""
    rng.seed(40); p = Part('chimney'); D, h = 1.7, 1.8
    t = arch(1.7, 2.15, 0, .92, 8)
    hole = lambda x, y: abs(x) < 1.12 and .8 < y < 2.22 or math.dist((x, y), (0, 2.22)) < 1.14
    with p.wall((0, -D, 0)):
        for x0, x1, y0, y1 in ((-h, -.85, .92, 3.07), (.85, h, .92, 3.07), (-h, h, 0, .92), (-h, h, 3.07, 11)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        for s in (-1, 1): p.face(mir([(.0, 3.07, -.012), (.85 * math.cos(1.18), 2.22 + .85 * math.sin(1.18), -.012), (.85 * math.cos(.79), 2.22 + .85 * math.sin(.79), -.012), (.85 * math.cos(.39), 2.22 + .85 * math.sin(.39), -.012), (.85, 2.22, -.012), (.85, 3.07, -.012)][::-1], s), MORTAR)
        bricks(p, -h, h, .0, 10.9, 0, lambda x, y: not hole(x, y), .6, .3, BRICK * .85)
        for k in range(13):
            a, b = (k + .05) / 13 * PI, (k + .95) / 13 * PI
            p.face([(q * math.cos(u), 2.22 + q * math.sin(u), .04) for q, u in ((.85, a), (1.17, a), (1.17, b), (.85, b))], (STONE * 1.3 if k % 2 else BRICK * 1.1) * rng.uniform(.8, 1.1))
        for s in (-1, 1):
            for k in range(4): quad(p, *sorted((s * .85, s * 1.15)), .92 + k * .325 + .01, .92 + (k + 1) * .325 - .01, .04, (BRICK * 1.1 if k % 2 else STONE * 1.3) * rng.uniform(.8, 1.1))
        # The gullet: ring behind ring, each a little smaller, red at the bottom of it.
        prof, inn, z = [(0, .04)], 0, .04
        for k in range(5): z -= .24; prof.append((-inn, z, .8 - .06 * k)); inn += .085; prof.append((-inn, z + .05, 1.25 - .12 * k))
        p.sweep(t, prof, OXIDE * .95 + SOOT)
        p.face([(x * .62, .9 + (y - .92) * .9, z + .02) for x, y in t], SOOT * .5, False)
        p.mat = 'glow-red'; row = flames(.5, lambda x: 1.2, .36, 4, 9)
        for a, b in zip(row, row[1:]): p.face([(a[0], a[1], z + .05), (b[0], b[1], z + .05), (b[0], b[2], z + .05), (a[0], a[2], z + .05)], STONE, False)
        p.mat = 'iron'
        p.pipe([(0, 3.0, -.5), (0, 2.45, -.5)], .02, STEEL, 4)
        with p.moved((0, 2.12, -.5), (-90, 0, 0)): p.turn([(0, -.2), (.1, -.14, 1.4), (.13, 0, 1.1), (.05, .25, .9), (.02, .34)], OXIDE * 1.6, 8)
        p.box((3.5, .1, .27), (0, .87, .1), STONE * 1.5, 'D')
        for x in (-1.45, 1.45): p.box((.2, .22, .16), (x, .71, .08), STONE, 'DB')
        for y in (4.3, 7.4): p.box((3.68, .16, .05), (0, y, .02), IRON * 1.1, 'D'); rivets(p, [(-1.6 + k * .8, y, .045) for k in range(5)], .05, STEEL)
    for s in (-1, 1):
        with p.wall((s * h, 0, 0), 90 * s):
            a, b = (-D, 0) if s > 0 else (0, D)
            quad(p, a, b, 0, 11, -.012, MORTAR); bricks(p, a, b, 0, 10.9, 0, None, .85, .3, BRICK * .75)
            for y in (4.3, 7.4): p.box((D + .05, .16, .05), ((a + b) / 2 - s * .02, y, .02), IRON * 1.1, 'D')
    with p.wall((0, 0, 0), 180): quad(p, -h, h, 2.8, 11, 0, MORTAR * 1.6); bricks(p, -h, h, 5.2, 10.9, .012, None, .9, .4, BRICK * .6)
    return p.done(.6, .16, [((0, -D - .1, 1.6), EMBER, .5, 1.6)])


STEP_RIB = BAY / 3
def rib():
    """One pair of ribs, one vertebra of the spine and a length of both mains: 1.53 m of the chest over the aisle."""
    p = Part('rib'); h = STEP_RIB / 2
    p.pipe([(0, -h, SPINE), (0, h, SPINE)], .34, OXIDE * 1.1, 10)
    with p.moved((0, 0, SPINE), (90, 0, 0)): p.turn([(.33, -.3, .7), (.44, -.24, 1.0), (.5, -.1, 1.3), (.5, .1, 1.3), (.44, .24, 1.1), (.33, .3, .7)], OXIDE * 1.2, 8)
    with p.moved((-.05, 0, SPINE), (90, 0, 90)): p.plate([(-.2, .3), (.2, .3), (.09, 1.1), (-.09, 1.1)], .1, IRON * 1.1, True)
    for s in (-1, 1):
        path = curve([(s * .3, 0, SPINE + .02), (s * 1.35, 0, SPINE + .36), (s * 2.9, 0, SPINE + .06), (s * 4.25, 0, 7.95), (s * 4.95, 0, 6.5), (s * 4.85, 0, 5.45), (s * 4.35, 0, HEADER)], 2)
        path = path[:1] + path[2:]
        p.pipe(path, lambda t: .205 - .085 * t, OXIDE * 1.15, 6)
        for i, r in ((6, .16),):
            way = (path[i + 1] - path[i - 1]).normalized()
            flange(p, path[i], (0, math.degrees(math.atan2(way.x, way.z)), 0), r, OXIDE * 1.1, 7)
        p.pipe([(s * 4.35, -h, HEADER), (s * 4.35, h, HEADER)], .18, IRON * 1.2, 7); flange(p, (s * 4.35, h - .1, HEADER), (90, 0, 0), .18, IRON * 1.1, 7)
        for way in (-1, 1):
            with p.moved((s * 4.35, way * (h - .02), HEADER), (90 if way < 0 else -90, 0, 0)): p.face(disc(.17, 7), IRON * .8, False)
    with p.moved((0, -h + .02, SPINE), (90, 0, 0)): p.face(disc(.33, 10), OXIDE * .8, False)
    return p.done(.4, .3)


# ---------------------------------------------------------------- iron
def gallery():
    """4.6 m of gallery, origin on the wall at deck level (5 m up). 2.3 m deep; seen from below."""
    p = Part('gallery'); h = BAY / 2; rng.seed(20)
    for k in range(12): p.box((.25, 1.94, .03), (-h + BAY / 12 * (k + .5), -1.36, -.02), IRON * rng.uniform(.7, 1.1), 'FB')
    for y in (-.42, -2.3): p.sweep([(-h, y - .04), (h, y - .04)], [(-.08, -.14, .7), (0, -.14, .7), (0, .03, 1.2), (-.08, .03, 1.4)], IRON * 1.1, False); p.sweep([(h, y + .04), (-h, y + .04)], [(0, -.14, .7), (0, .03, 1.2)], IRON, False)
    for x in (-h + .05, 0):
        with p.moved((x - .04, -.38, -.14), (90, 0, 90)): p.plate([(0, 0), (-1.95, 0), (-1.95, -.08), (-1.2, -.16), (-.5, -.55), (-.12, -1.2), (0, -1.25)][::-1], .09, IRON * 1.1, True)
    for x in (-h + .03, -h / 2, 0, h / 2): p.box((.05, .05, 1.05), (x, -2.32, .53), IRON * 1.2, 'TD')
    p.pipe([(-h, -2.32, 1.08), (h, -2.32, 1.08)], .035, GOLD * .7, 5); p.box((BAY, .03, .05), (0, -2.32, .56), IRON * 1.2, 'LR')
    for k in (0, 2):  # rings between the posts, as in the railings upstairs
        ring = [(-h * .75 + k * h / 2 + .2 * math.cos(a), -2.32, .3 + .2 * math.sin(a)) for a in (q / 6 * math.tau for q in range(6))]; p.pipe(ring + ring[:1], .014, IRON * 1.2, 3)
    return p.done(.4, .3)


def ladder():
    """To the gallery, against its edge. A plate is chained over the lower rungs: nobody goes up here. Origin on the floor."""
    p = Part('ladder')
    for x in (-.24, .24): p.box((.06, .04, 6.0), (x, 0, 3.0), IRON * 1.2, 'D')
    for k in range(16): p.pipe([(-.24, 0, .3 + k * .34), (.24, 0, .3 + k * .34)], .017, STEEL, 4)
    for k in range(5):
        z = 2.7 + k * .72
        p.pipe([(-.24, 0, z), (-.36, -.3, z), (-.22, -.62, z), (.22, -.62, z), (.36, -.3, z), (.24, 0, z)], .018, IRON * 1.2, 4)
    for x, y in ((-.22, -.62), (.22, -.62), (-.36, -.3), (.36, -.3)): p.pipe([(x, y, 2.7), (x, y, 5.6)], .014, IRON * 1.1, 3)
    with p.wall((0, -.05, 0)):
        p.box((.56, 1.75, .03), (0, 1.35, 0), OXIDE * 1.2, 'D'); rivets(p, [(x, y, .015) for x in (-.23, .23) for y in (.6, 1.35, 2.1)], .035, STEEL)
        for s in (-1, 1): p.pipe([(s * .3, 1.75, .02), (s * .14, 1.52, .05), (0, 1.42, .06)], .022, STEEL * 1.2, 4)
        p.box((.13, .15, .06), (0, 1.33, .06), GOLD, 'D')
    return p.done(.3)


def risers():
    """A clump of the forest: seven pipes from floor to ceiling in front of an iron screen, 2.9 x 0.9. A valve platform at 1.02 m."""
    p = Part('risers'); rng.seed(21)
    p.sweep(rect(2.9, .9), [(0, 0), (0, .16), (-.04, .2, 1.5)], STONE, cap=1.1)
    p.box((2.7, .05, 2.45), (0, .12, 1.42), IRON * .8 + RUSTY * .15, 'D')
    for z in (.5, 1.45, 2.4):
        for w in (0, 180):
            with p.moved((0, .12, 0), (0, 0, w)): p.box((2.7, .03, .09), (0, -.04, z), IRON * 1.2, 'B')
    for x, y, r, t in ((-1.2, -.12, .14, OXIDE), (.18, -.1, .25, LAG), (.68, -.12, .12, IRON * 1.2), (1.13, -.08, .19, RUSTY), (-.9, .3, .11, IRON * 1.2), (-.2, .31, .1, OXIDE), (.9, .3, .13, GREEN * 1.2)):
        n = 8 if r > .16 else 6
        p.pipe([(x, y, .18), (x, y, 4.0), (x, y, 10.9)], r, t, n)
        for z in (.3, 2.9 + .3 * math.sin(x * 9)) if y < 0 else (3.3,): flange(p, (x, y, z), (0, 0, 0), r, t, n)
        if r > .18: flange(p, (x, y, 7.2 + x * .4), (0, 0, 0), r, t, n)
    for z, a, b, r in ((1.7, -1.2, 1.13, .1), (.62, .18, 1.13, .08)): p.pipe([(a, -.12, z), (b, -.12, z)], r, IRON * 1.2, 7)
    with p.wall((0, 0, 0)):
        for x, y, r, z, t in ((-.62, 1.9, .22, .1, OXIDE * 1.4), (.66, 1.32, .17, .22, GOLD), (1.13, 1.95, .2, .24, OXIDE * 1.4)): handwheel(p, x, y, r, z, t, .14)
        dial(p, .18, 2.05, .14, 120, .24, 9, 5, 'iron')
    p.box((1.0, .32, .035), (-.62, -.28, 1.0025), IRON * 1.5); p.box((.05, .05, .85), (-1.06, -.38, .6), IRON, 'TD'); p.box((.05, .05, .85), (-.18, -.38, .6), IRON, 'TD')
    with p.moved((0, .15, 0), (0, 0, 180)), p.wall((0, -.1, 0)): handwheel(p, .2, 1.3, .2, .0, OXIDE * 1.4, .16); handwheel(p, -.9, 1.7, .16, .1, GOLD, .14)
    return p.done(.4, .26, plain={'brass': 'iron'})


def rack():
    """Stokers' stores, 3.4 x 0.8 x 2.55, used from both sides, a sheet of iron between. A free place on each side at 1.10 m."""
    p = Part('rack'); r = random.Random(30); rng.seed(30)
    for x in (-1.66, 0, 1.66):
        for y in (-.37, .37): p.box((.06, .06, 2.5), (x, y, 1.25), IRON * 1.3, 'D')
    p.box((3.3, .03, 2.42), (0, 0, 1.3), OXIDE * .75, 'D')
    p.sweep(rect(3.46, .86), [(-.02, 2.42), (0, 2.43, 1.2), (0, 2.53, 1.4), (-.03, 2.55, 1.3)], IRON * 1.2, cap=1.0)
    levels = (.14, 1.10, 1.74)
    for z in levels:
        for y in (-.2, .2): p.box((3.36, .37, .04), (0, y, z - .02), TIMBER * r.uniform(.8, 1.2), 'LR')
    def can(x, y, z, s, t):
        with p.moved((x, y, z)): p.turn([(.1 * s, 0), (.1 * s, .17 * s, 1.1), (.035 * s, .26 * s, 1.4), (0, .33 * s, 1.3)], t, 6); p.pipe([(.05 * s, 0, .2 * s), (.22 * s, 0, .4 * s)], .013, t, 3)
    def drum_(x, y, z, a, h, t):
        with p.moved((x, y, z)): p.turn([(a, 0), (a, h * .45), (a * 1.07, h * .5, 1.5), (a, h * .55), (a, h, 1.3), (a * .88, h - .03, .6), (0, h - .03, .9)], t, 7)
    def crate_(x, y, z, w, d, h, t):
        with p.moved((x, y, z), (0, 0, r.uniform(-7, 7))):
            p.box((w, d, h), (0, 0, h / 2), t * .6, 'DFB')
            for k in range(3): p.face([(-w / 2, -d / 2, h * k / 3 + .008), (w / 2, -d / 2, h * k / 3 + .008), (w / 2, -d / 2, h * (k + 1) / 3 - .006), (-w / 2, -d / 2, h * (k + 1) / 3 - .006)], t * r.uniform(.75, 1.25))
            for s in (-1, 1): p.box((.05, .015, h), (s * w * .4, -d / 2 - .007, h / 2), t * 1.4, 'BDT')
    def wheel_(x, y, z, a, t):
        with p.moved((x, y, z), (78, 0, 0)):
            ring = [(a * math.cos(q), a * math.sin(q), 0) for q in (k / 8 * math.tau for k in range(8))]; p.pipe(ring + ring[:1], a * .14, t, 3)
            for k in range(2): p.pipe([(-a * math.cos(k * PI / 2 + .3), -a * math.sin(k * PI / 2 + .3), 0), (a * math.cos(k * PI / 2 + .3), a * math.sin(k * PI / 2 + .3), 0)], a * .09, t, 3)
    def coil_(x, y, z):
        with p.moved((x, y, z)): p.turn([(.17, 0), (.18, .05, 1.4), (.165, .07, .7), (.18, .11, 1.4), (.165, .14, .7), (.17, .18, 1.5), (.1, .19, 1.2), (.09, .05, .5)], BLACK * 3, 8)
    for side, free in ((0, -.85), (180, -.85)):
        with p.moved(rot=(0, 0, side)):
            for z, hi in ((.14, .85), (1.10, .55), (1.74, .6)):
                x = -1.45
                while x < 1.5:
                    k = r.random(); w = .3
                    if z == 1.10 and abs(x - free) < .62: x += .1; continue
                    if abs(x) < .12: x += .16; continue
                    if r.random() < .36: x += r.uniform(.22, .36); continue
                    room_ = (0 if x < 0 else 1.6) - x
                    if k < .26 and room_ > .3: a = r.uniform(.12, .16); drum_(x + a, -.21, z, a, hi * r.uniform(.5, .85), r.choice((OXIDE, GREEN, RUSTY, IRON * 1.2))); w = 2 * a + .09
                    elif k < .62 and room_ > .5: w = r.uniform(.38, .55); crate_(x + w / 2, -.21, z, w, .3, hi * r.uniform(.4, .75), TIMBER); w += .1
                    elif k < .74 and room_ > .24: s = r.uniform(.8, 1.15); can(x + .11, -.2, z, s, r.choice((COPPER, GOLD * .8, IRON * 1.4))); w = .34
                    elif k < .86 and room_ > .45: a = r.uniform(.15, .2); wheel_(x + a, -.17, z + a + .02, a, r.choice((OXIDE * 1.4, GOLD * .8))); w = 2 * a + .06
                    elif k < .92 and room_ > .4:
                        coil_(x + .19, -.21, z)
                        w = .4
                    x += w
    return p.done(.35, .25)


def bunker():
    """Coal store, 4.4 wide, 3 deep, 2.7 tall, back to the wall; a chute feeds it. Origin at the wall, floor level."""
    p = Part('bunker'); rng.seed(41); D = 2.75
    for s in (-1, 1):
        x = s * 2.12
        for k in range(8): p.box((.09, D, .305), (x, -D / 2, .16 + k * .315), TIMBER * rng.uniform(.55, .95), 'B' if k < 7 else 'B')
        for y in (-.12, -D / 2, -D + .1): p.box((.2, .2, 2.7), (x, y, 1.35), IRON * 1.1 if y < -2 else TIMBER * .7, 'D')
        with p.wall((s * 2.23, 0, 0), 90 * s):
            for q in (.6, 1.9): p.box((D, .1, .02), (-s * D / 2, q, .0), IRON * 1.2, 'D'); rivets(p, [(-s * (.35 + k * .68), q, .01) for k in range(4)], .04, STEEL)
    p.face([(-2.1, -.02, 0), (2.1, -.02, 0), (2.1, -.02, 2.6), (-2.1, -.02, 2.6)], SOOT)
    for k in range(3): p.box((4.05, .09, .3), (0, -D + .1, .16 + k * .31), TIMBER * rng.uniform(.6, 1.0), 'LRD')
    p.box((4.3, .16, .2), (0, -D + .1, 2.6), IRON * 1.2);
    top = lambda x, y: 2.25 - .52 * ((x * .55) ** 2) - .42 * max(0, -y - .5) ** 1.25
    coal(p, -2.08, 2.08, -D + .13, -.03, lambda x, y: max(.6, top(x, y)), 10, 7, 4)
    coal(p, -1.3, 1.25, -D - .25 + .02, -D + .06, lambda x, y: (.28 if y > -D - .1 else .0) * (1 - (x / 1.4) ** 2), 7, 2, 7)
    for s in (-1, 1): p.face([(s * .42, -1.25, 2.35), (s * .42, -.02, 3.55), (s * .42, -.02, 4.0), (s * .42, -1.35, 2.7)][::s], IRON); p.face([(s * .42, -1.25, 2.35), (s * .42, -.02, 3.55), (s * .42, -.02, 4.0), (s * .42, -1.35, 2.7)][::-s], IRON * .7)
    p.face([(-.42, -1.25, 2.35), (.42, -1.25, 2.35), (.42, -.02, 3.55), (-.42, -.02, 3.55)], IRON * 1.3); p.face([(.42, -1.25, 2.36), (-.42, -1.25, 2.36), (-.42, -.02, 3.56), (.42, -.02, 3.56)][::1], IRON * .8)
    return p.done(.5, .25)


def tub():
    """A coal tub on the rails, 1.35 x 2.1 m, heaped. The stokers' own work, never emptied."""
    p = Part('tub'); rng.seed(43)
    lo, hi = rect(.95, 1.55), rect(1.32, 2.0)
    for i in range(4):
        j = (i + 1) % 4
        p.face([(*lo[i], .42), (*lo[j], .42), (*hi[j], 1.18), (*hi[i], 1.18)], (IRON * 1.1 + RUSTY * .35) * rng.uniform(.85, 1.1)); p.face([(*hi[i], 1.18), (*hi[j], 1.18), (*lo[j], .6), (*lo[i], .6)], IRON * .5)
    p.sweep(hi, [(-.03, 1.13, .8), (.035, 1.14, 1.0), (.035, 1.21, 1.5), (-.03, 1.22, 1.3)], IRON * 1.3)
    p.box((.8, 1.9, .12), (0, 0, .36), IRON, 'T')
    for y in (-.55, .55):
        for s in (-1, 1):
            with p.moved((s * .56, y, .243), (0, 90 * s, 0)): p.turn([(.21, -.1, .8), (.24, -.09), (.24, -.05, 1.3), (.21, -.04), (.21, .05, 1.2), (.16, .05, .7), (.07, .03), (.07, .08, 1.4), (0, .09, 1.4)], IRON * 1.2, 11)
        for x in (-.42, 0, .42):
            for w in (-1, 1): pass
    for w in (0, 180):
        with p.moved(rot=(0, 0, w)):
            p.box((.12, .16, .1), (0, -1.0, .36), STEEL, 'B')
            for x in (-.35, .35): p.face([(x - .04, -.785, .44), (x + .04, -.785, .44), (x + .04, -1.0, 1.13), (x - .04, -1.0, 1.13)], IRON * 1.5)
    coal(p, -.62, .62, -.96, .96, lambda x, y: 1.12 + .42 * max(0, 1 - (x / .66) ** 2) * max(0, 1 - (y / 1.0) ** 2), 6, 9, 3, COAL * .75, .12)
    return p.done(.4, .25)


def heap():
    """Coal shovelled up against bricks, 2.4 wide, 1.0 deep, 0.75 high. Origin at the wall."""
    p = Part('heap')
    coal(p, -1.2, 1.2, -1.0, 0, lambda x, y: .82 * max(0, 1 - (x / 1.22) ** 2) * max(0, 1 + y / 1.02) ** .8, 9, 5, 9)
    r = random.Random(2)
    for k in range(7): lump(p, r.uniform(-1.1, 1.1), r.uniform(-1.05, -.8), .07, r.uniform(.05, .09), r)
    return p.done(.35, .3)


def shovels():
    """Eight coal shovels, each on its hook. Over every hook sits an oval brass plate from a hotel door, and a room key hangs beside it. 4.2 wide."""
    p = Part('shovels'); rng.seed(44)
    with p.wall((0, -.03, 0)):
        for k in range(5): quad(p, -2.1, 2.1, .52 + k * .372, .885 + k * .372, .0, TIMBER * rng.uniform(.3, .5))
        p.sweep(rect(4.2, 1.88, 0, 1.45), [(0, -.03), (0, .05, 1.2), (-.07, .06, 1.5), (-.08, .0, .6)], TIMBER * .9)
        for k in range(8):
            x = -1.78 + k * .508
            with p.moved((x, 0, 0), (0, 0, 0)):
                p.mat = 'brass'
                p.sweep([(.085 * math.cos(a), 2.2 + .058 * math.sin(a)) for a in (q / 8 * math.tau for q in range(8))], [(0, 0), (0, .014, 1.4), (-.016, .012, .9)], GOLD, cap=1.15)
                p.mat = 'iron'
                for q in range(3): p.face([(-.045 + q * .034, 2.178, .0135), (-.027 + q * .034, 2.178, .0135), (-.025 + q * .034, 2.222, .0135), (-.043 + q * .034, 2.222, .0135)], BLACK * 1.5, False)  # worn past reading
                p.pipe([(0, 2.08, 0), (0, 2.08, .09), (0, 2.12, .12)], .016, STEEL, 4)
                lean = rng.uniform(-1.5, 1.5)
                with p.moved((0, 2.06, .085), (0, 0, lean)):
                    p.box((.17, .03, .035), (0, 0, 0), TIMBER * 1.5); p.pipe([(-.07, 0, 0), (0, -.13, 0), (.07, 0, 0)], .012, TIMBER * 1.4, 4)
                    p.pipe([(0, -.12, 0), (0, -.95, 0)], .02, TIMBER * 1.5, 4); p.pipe([(0, -.72, 0), (0, -1.0, .005)], .028, IRON * 1.4, 4)
                    blade = [(-.15, -1.02), (-.165, -1.36), (-.12, -1.45), (.12, -1.45), (.165, -1.36), (.15, -1.02), (.04, -.95), (-.04, -.95)]
                    p.face([(a, b, .03 if abs(a) > .13 else -.005) for a, b in blade], (IRON * 1.5 + RUSTY * .2) * rng.uniform(.8, 1.2))
                p.mat = 'brass'; p.pipe([(.13, 2.07, .03), (.13, 1.98, .03)], .009, GOLD, 3); p.plate([(.13 + a, 1.9 + b) for a, b in ((0, -.09), (.035, -.04), (.035, .05), (0, .075), (-.035, .05), (-.035, -.04))], .02, GOLD * .9); p.mat = 'iron'
    return p.done(.25, .3)


def table():
    """The stokers' corner: a table laid for one with the hotel's own silver, one chair, a lamp, a coat on its hook. 2.6 x 1.9, table top 0.76."""
    p = Part('table'); rng.seed(45)
    for k in range(4): p.box((1.5, .204, .045), (0, -.3 + k * .205, .7375), TIMBER * rng.uniform(.8, 1.2))
    for x in (-.66, .66):
        for y in (-.32, .32): p.box((.08, .08, .72), (x, y, .36), TIMBER * .8, 'TD')
    p.box((1.36, .03, .1), (0, -.34, .66), TIMBER * .7, 'T'); p.box((1.36, .03, .1), (0, .34, .66), TIMBER * .7, 'T')
    white = rgb('#cfc6b0')
    p.face([(-.68, -.41, .762), (-.02, -.41, .762), (-.02, .30, .762), (-.68, .30, .762)], [white * .8, white, white * .9, white], False)
    p.face([(-.68, -.415, .52), (-.02, -.415, .50), (-.02, -.41, .762), (-.68, -.41, .762)], [white * .5, white * .6, white, white * .9], False)
    with p.moved((-.35, -.16, .764)): p.turn([(.08, 0), (.145, .018, 1.3), (.15, .024, 1.4), (.1, .012, .9), (0, .01, 1.0)], white * 1.1, 14)
    for x, w in ((-.56, .014), (-.14, .012), (-.10, .02)): p.box((w, .2, .006), (x, -.16, .768), STEEL * 2)
    with p.moved((-.2, .13, .764)): p.turn([(.035, 0), (.008, .012), (.008, .08), (.04, .12, 1.3), (.044, .19, 1.4), (.036, .19), (0, .125)], STEEL * 1.7, 8)
    with p.moved((-.5, .12, .764), (0, 0, 20)): p.turn([(.075, 0, .9), (.055, .06, 1.1), (.0, .17, 1.4)], white * 1.2, 5)  # the napkin, folded as they do it upstairs
    # lamp
    with p.moved((.12, .24, .76)):
        p.turn([(.09, 0), (.09, .03, 1.4), (.05, .06), (.06, .12, 1.2), (.03, .15)], GOLD, 9)
        p.mat = 'glow-lamp'; p.turn([(.035, .15), (.055, .22), (.03, .33), (0, .34)], STONE, 8); p.mat = 'iron'
        p.pipe([(-.07, 0, .12), (-.09, 0, .3), (0, 0, .44), (.09, 0, .3), (.07, 0, .12)], .008, GOLD, 3)
    # chair, pushed back as if somebody has just got up
    with p.moved((-.5, -.92, 0), (0, 0, 164)):
        p.box((.44, .42, .04), (0, 0, .45), TIMBER * 1.2)
        for x in (-.18, .18):
            p.box((.045, .045, .44), (x, -.17, .22), TIMBER, 'TD'); p.box((.045, .045, 1.02), (x, .18, .51), TIMBER, 'D')
        for z in (.68, .9): p.box((.36, .025, .1), (0, .18, z), TIMBER * 1.3, 'LR')
        p.box((.36, .03, .03), (0, -.17, .2), TIMBER)
    # coat stand
    with p.moved((1.02, .1, 0)):
        p.turn([(.2, 0), (.2, .04, 1.3), (.035, .09), (.03, 1.85), (.05, 1.88, 1.4), (0, 1.94, 1.4)], IRON * 1.2, 8)
        for k in range(3): a = k * 2.1 + .3; p.pipe([(0, 0, 1.7), (.13 * math.cos(a), .13 * math.sin(a), 1.74), (.17 * math.cos(a), .17 * math.sin(a), 1.84)], .013, IRON * 1.2, 4)
        rows = []
        for z, w, d in ((1.72, .06, .05), (1.62, .2, .1), (1.2, .19, .1), (.72, .25, .13)): rows.append(p.add([(w * math.cos(a) * (1 - .12 * (k % 2)) - .02, -.12 + d * math.sin(a), z) for k, a in ((k, k / 10 * math.tau) for k in range(10))], [rgb('#2a3142') * (1.4 if k % 2 == 0 else .7) for k in range(10)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(10): j = (i + 1) % 10; p.tie((b + i, b + j, a + j, a + i))
        with p.moved((0, 0, 1.93)): p.turn([(.13, 0, .8), (.13, .05, 1.0), (.12, .1, 1.3), (0, .12, 1.3)], BLACK * 2.2, 9)
    return p.done(.3, .3, [((.12, .0, 1.35), WARM, 1.5, 2.4)])


def gauges():
    """The wall of gauges, 8.4 wide, 6.4 tall: one dial for every pipe that goes up. A desk with a ledge runs along its foot."""
    p = Part('gauges'); rng.seed(46); w = 4.2
    p.box((8.4, .14, 5.2), (0, -.07, 3.7), IRON * .75 + GREEN * .15, 'BD')
    p.sweep([(-w, -.02), (-w, -.14), (w, -.14), (w, -.02)], [(0, 6.1), (.1, 6.2, 1.3), (.1, 6.34, 1.6), (0, 6.42, 1.2)], IRON * 1.2, False, False)
    p.face([(-w, -.14, 6.3), (w, -.14, 6.3), (w, 0, 6.3), (-w, 0, 6.3)], IRON)
    with p.wall((0, -.14, 0)):
        for x in (-w + .09, -1.45, 1.45, w - .09): p.box((.16, 5.0, .05), (x, 3.7, .025), IRON * 1.15, 'DBF'); rivets(p, [(x, 1.45 + k * .75, .05) for k in range(7)], .035, STEEL)
        dial(p, 0, 4.25, 1.12, 148, 0, 24, 13, 'glow-dial')
        spots = [(x, y, r) for x, y, r in ((-.95, 5.7, .2), (0, 5.78, .22), (.95, 5.7, .2), (-.95, 2.65, .22), (0, 2.5, .25), (.95, 2.65, .22))]
        for s in (-1, 1):
            for i in range(4):
                for j in range(5):
                    if (i, j) in ((1, 3), (2, 3), (2, 2), (1, 2)): continue
                    spots.append((s * (1.82 + i * .64), 1.98 + j * .92 + (.0 if i % 2 else .16), .2 + .06 * ((i * 3 + j) % 3)))
            spots.append((s * 2.78, 4.4, .55))
        for k, (x, y, r) in enumerate(spots):
            p.mat = 'iron'; dial(p, x, y, r, 215 - 250 * (.12 + .7 * abs(math.sin(k * 2.4))), 0, 14 if r > .4 else 9, 7 if r > .4 else 3, 'glow-dial' if k % 5 == 0 or r > .5 else 'iron')
            p.mat = 'brass'
            if y < 5 and r < .4: p.pipe([(x, y - r * 1.2, .03), (x, y - r * 1.2 - .22, .03)], .022, GOLD, 4)
        p.mat = 'iron'
    # The desk: slope, ledge, a brass bell from room service.
    p.box((8.2, .56, .06), (0, -.44, .89), TIMBER * 1.1, 'B'); p.box((8.2, .06, .1), (0, -.70, .84), TIMBER * .8, 'BT')
    p.box((8.0, .05, .84), (0, -.3, .42), IRON * .8, 'BDT')
    for x in (-3.9, -1.95, 0, 1.95, 3.9): p.box((.1, .4, .86), (x, -.5, .43), IRON * 1.1, 'BDT')
    with p.moved((.3, -.45, .92)): p.mat = 'brass'; p.turn([(.09, 0), (.09, .015, 1.4), (.075, .03), (.06, .075, 1.3), (.0, .1, 1.5)], GOLD, 10); p.turn([(.012, .1), (.012, .13), (0, .135)], GOLD, 5); p.mat = 'iron'
    for x in (-2.7, 2.9):
        with p.moved((x, -.46, .92)): p.box((.5, .3, .05), (0, 0, .025), IRON * 1.3, 'D');
        with p.moved((x, -.46, .97)):
            for k in range(3): p.pipe([(-.15 + k * .15, 0, 0), (-.15 + k * .15, -.05 + .04 * k, .2)], .013, STEEL, 4); p.turn([(0, 0)], STEEL, 4) if False else None; p.box((.05, .05, .05), (-.15 + k * .15, -.05 + .04 * k, .21), (OXIDE * 1.6, GOLD, BLACK * 2)[k])
    return p.done(.35, .3)


def bulb():
    """A caged bulb on a long rod from the ceiling: cold greenish light, 5.2 m above the floor. Origin on the ceiling."""
    p = Part('bulb')
    p.pipe([(0, 0, 0), (0, 0, -5.3)], .02, IRON * 1.2, 4)
    with p.moved((0, 0, -5.8)):
        p.turn([(.4, .1, 1.2), (.38, .13, .9), (.2, .3, 1.0), (.09, .34, 1.4), (.02, .5, 1.3)], GREEN * 1.3, 9)
        p.turn([(.1, .32, .9), (.37, .12, 1)], CREAM, 9)
        p.mat = 'glow-lamp'; p.turn([(0, -.14), (.08, -.1), (.11, .02), (.05, .2)], STONE, 6); p.mat = 'iron'
        for k in range(3): a = k / 3 * PI; c, s = math.cos(a), math.sin(a); p.pipe([(r * c, r * s, z) for r, z in ((.2, .2), (.17, -.08), (0, -.2), (-.17, -.08), (-.2, .2))], .01, IRON * 1.4, 3)
    return p.done(.3, .35, [((0, 0, -5.85), np.array([.8, 1.0, .75]), 1.2, .8)])


def logbook():
    """The stokers' logbook in the place of the library's code book: same size, same node name, scorched, a glowing flame on its cover."""
    p = Part('codebook')
    p.box((.30, .09, .42), (0, 0, .22), rgb('#c4ab7c') * .8)
    for y in (-.055, .055): p.box((.33, .02, .45), (0, y, .225), rgb('#2a1a14'))
    p.box((.02, .13, .45), (-.165, 0, .225), rgb('#5a2a1a'))
    for x in (-.14, .14):
        for z in (.02, .43): p.box((.05, .135, .05), (x, 0, z), GOLD)
    p.mat = 'glow-code'
    with p.wall((0, -.066, 0)):
        p.sweep(rect(.25, .37, 0, .225), [(0, 0), (0, .004), (-.014, .004), (-.014, 0)], STONE)
        p.plate([(-.055, .14), (.055, .14), (.075, .2), (.06, .25), (.035, .23), (.02, .33), (-.03, .27), (-.05, .24), (-.075, .2)], .005, STONE)
    return p.done(.2, dirt=0)


# ---------------------------------------------------------------- the plan
FOOT = {'boiler': [(-1.95, 1.95, -2.9, 2.9)], 'head': [(-2.9, 2.9, -3.9, 3.9), (-.75, .75, 3.92, 4.46)], 'chimney': [(-1.8, 1.8, .02, 1.95)], 'risers': [(-1.45, 1.45, -.45, .45)], 'rack': [(-1.73, 1.73, -.43, .43)],
        'bunker': [(-2.25, 2.25, .0, 3.0)], 'tub': [(-.68, .68, -1.05, 1.05)], 'heap': [(-1.15, 1.15, 0, .9)], 'shovels': [(-2.1, 2.1, -.07, .2)], 'table': [(-.78, .78, -.42, .44), (-.76, -.22, .68, 1.18), (.8, 1.28, -.3, .32)],
        'gauges': [(-4.2, 4.2, -.21, .76)], 'ladder': [(-.4, .4, -.1, .66)], 'workbench': [(-1.5, 1.5, 0, 1.0)]}
WALL = .34  # how far the plinth stands out


def plan():
    placed, solid, books_, papers = [], [], [], []

    def put(piece, x, d, turn=0, y=0.0):
        a = math.radians(turn); c, s = math.cos(a), math.sin(a)
        placed.append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            spots = [(x + u * c + v * s, -d - u * s + v * c) for u in (x0, x1) for v in (z0, z1)]
            xs, zs = zip(*spots)
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

        def book(u, v, h, turned=0, stand=.78):
            """A free place: `u` right, `v` toward the front of the piece."""
            b = a + math.radians(turned); fu, fv = u + math.sin(math.radians(turned)) * stand, v + math.cos(math.radians(turned)) * stand
            books_.append({'x': round(x + u * c + v * s, 3), 'y': h, 'z': round(-d - u * s + v * c, 3), 'rotY': round(math.atan2(math.sin(b), math.cos(b)), 5), 'faceX': round(x + fu * c + fv * s, 3), 'faceZ': round(-d - fu * s + fv * c, 3), 'on': piece})

        def paper(u, v, h, turned=0):
            papers.append({'x': round(x + u * c + v * s, 3), 'y': h, 'z': round(-d - u * s + v * c, 3), 'rotY': round(math.atan2(math.sin(a + math.radians(turned)), math.cos(a + math.radians(turned))), 5)})
        return book, paper

    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    # Shell.
    for k in range(10):
        d = BAY * (k + .5)
        put('wall_a' if k % 2 else 'wall_b', 17, d, -90); put('wall_b' if k % 2 else 'wall_a', -17, d, 90)
        put('roof', 0, d); put('plates', 0, d); put('flags', 10.8, d, 180 * (k % 2)); put('flags', -10.8, d, 180 * ((k + 1) % 2))
        put('gallery', 17, d, -90, 5.0); put('gallery', -17, d, 90, 5.0)
    for i, x in enumerate((-14.7, -10.1, -5.5, 5.5, 10.1, 14.7)): put('wall_b' if i % 2 else 'wall_a', x, 0, 180); put('wall_a' if i % 2 else 'wall_b', x, 46, 0)
    put('gate', 0, 0, 180); put('gate', 0, 46, 0)
    block(-17, -17 + WALL, 0, 46); block(17 - WALL, 17, 0, 46)
    for s in (-1, 1): block(*sorted((s * 1.62, s * (17 - WALL))), 0, WALL); block(*sorted((s * 1.62, s * (17 - WALL))), 46 - WALL, 46)
    # The animals: three asleep on each side of the aisle, the middle one awake at its end.
    for d in (9.0, 16.5, 24.0):
        for s in (-1, 1):
            book, _ = put('boiler', s * 7.2, d, -90 * s); book(1.86, .35 * -1, 1.12, 90)
    put('head', 0, 34.1); placed[-1]
    book, _ = put('chimney', 0, 38.0, 180); book(-1.32, 1.8, .92, 0, .75)
    for k in range(15): put('rib', 0, 6.13 + STEP_RIB * (k + .5))
    put('tub', 0, 19.2); put('tub', 6.4, 28.55, 78)
    for x, d, turn in ((-6.6, 14.55, 0), (8.0, 18.45, 180), (-8.0, 25.95, 180)): put('heap', x, d, turn)

    def rack_(x, d, turn, sides=(0, 1)):
        book, _ = put('rack', x, d, turn)
        for q in sides: book(-.85 if q == 0 else .85, .22 if q == 0 else -.22, 1.10, 180 * q)
    def risers_(x, d, turn):
        book, _ = put('risers', x, d, turn); book(-.62, .31, 1.02)
    # Front corners.
    rack_(-7.2, 3.55, 180); risers_(7.2, 3.6, 0)
    _, paper = put('table', -13.7, 3.2, 90); paper(.42, .12, .762, 12)
    put('bunker', 17 - WALL, 4.1, -90)
    put('shovels', 9.4, WALL + .07, 180)
    # Outer aisles.
    side = 17 - WALL
    put('shovels', -side + .07, 12.75, 90)
    risers_(-12.8, 16.5, 90); rack_(12.75, 9.3, 90); risers_(12.8, 24.4, -90)
    rack_(-12.8, 24.0, 90)
    book, paper = put('workbench', side - .02, 14.6, -90); book(-.42, .5, .945, 0, .95); paper(.72, .56, .945, -10)
    book, paper = put('workbench', -side + .02, 20.6, 90); book(-.42, .5, .945, 0, .95); paper(.72, .56, .945, 14)
    put('ladder', 14.45, 17.9, -90); put('ladder', -14.45, 29.2, 90); put('ladder', 14.45, 36.4, -90)
    # Behind the mouth.
    put('bunker', side, 31.6, -90); put('bunker', -side, 33.4, 90)
    rack_(6.3, 33.2, 90); risers_(-6.3, 33.4, -90)
    rack_(10.4, 29.4, 0); rack_(-9.9, 30.4, 180)
    risers_(10.2, 34.6, 90); rack_(-10.0, 35.6, 90)
    rack_(6.9, 38.6, 0); risers_(-6.6, 38.6, 180)
    rack_(11.7, 40.0, 90); rack_(-11.3, 41.4, 0)
    book, paper = put('gauges', 9.3, 45.44, 0); book(-3.3, .46, .92, 0, .95); paper(1.35, .45, .92, 8)
    put('shovels', -8.6, 46 - WALL - .07, 0)
    for x, d in ((-11.6, 5.9), (11.6, 5.4), (-12.4, 13.4), (12.4, 17.6), (-12.4, 20.4), (8.3, 31.4), (-8.1, 35.6), (9.2, 42.4), (-8.2, 43.2)): put('bulb', x, d, 0, 11.0)

    deep = WALL + .67
    wardrobes = [{'x': s * (17 - deep), 'z': -d, 'rotY': round(-s * PI / 2, 5)} for s, d in ((-1, 8.4), (1, 10.6), (-1, 25.4), (1, 27.2), (-1, 38.4), (1, 41.6))]
    dressers = [{'x': s * (17 - WALL - .55), 'z': -d, 'rotY': round(-s * PI / 2, 5)} for s, d in ((-1, 16.7), (1, 21.8))]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r} for x, d, y, c, i, r in (
        (0, 28.4, 2.3, '#ff6a24', 2.1, 17), (0, 5.6, 5.2, '#ff9850', 1.35, 19), (0, 19.0, 5.6, '#ff7e3a', 1.3, 18), (-11.6, 5.9, 4.6, '#d6e6b8', 1.1, 17), (12.4, 17.6, 4.8, '#cfe8c0', 1.1, 17),
        (0, 42.4, 4.4, '#ffb45a', 1.6, 15), (9.2, 40.6, 4.8, '#ffb060', 1.2, 15), (-8.1, 35.6, 4.9, '#cfe8c0', 1.1, 16))]
    everything = solid + [lib.box_of(s, .98, .66) for s in wardrobes] + [lib.box_of(s, 1.1, .53) for s in dressers]
    return placed, solid, everything, books_, papers, wardrobes, dressers, lights


STOPS = [(0, 5.2), (-4.0, 5.6), (-10.4, 5.6), (-11.4, 9), (-11.4, 12.7), (-11.4, 19.6), (-7.2, 20.3), (-2.4, 20.3), (-2.2, 27.3), (2.3, 27.2), (8.2, 27.2), (14.6, 27.3 - 1.8), (14.9, 23.6), (13.4, 20.2), (11.3, 14.5), (11.3, 6.2), (4.0, 5.4), (2.3, 9),
         (2.4, 12.75), (-5.0, 12.75), (-12.6, 12.75), (-14.6, 14), (-14.4, 18.7), (-12.8, 20.4), (-11.3, 24), (-12.2, 28.0), (-7.9, 28.4), (-7.8, 32), (-12.0, 32.6), (-12.2, 38.4), (-13.8, 40), (-14.0, 43.4), (-8, 43.4), (-8.3, 40.2), (-3.6, 40.4), (0, 41.9), (4.0, 41.6), (9.3, 42.7), (13.8, 43.2), (13.8, 38.4), (12.2, 36.4), (12.2, 33.0),
         (12.6, 31.4), (8.4, 31.4), (8.2, 36.6), (4.3, 36.2), (4.4, 30.4), (2.6, 27.0), (2.3, 20.4), (7.2, 20.3), (11.3, 20.2), (11.3, 13), (7.2, 12.75), (2.3, 12.6), (1.5, 7)]


def patrol_of(boxes):
    room = lib.grid(boxes)
    nearest = lambda x, z: tuple(min(np.argwhere(room >= 1.0).tolist(), key=lambda c: math.dist(lib.spot_of(c), (x, z))))
    cells = [nearest(x, -d) for x, d in STOPS]
    route = []
    for a, b in zip(cells, cells[1:] + cells[:1]): route += lib.path(room, a, b, 1.0)[:-1]
    points = [lib.spot_of(c) for c in route] + [lib.spot_of(route[0])]
    out, i = [points[0]], 0
    while i < len(points) - 1:
        j = min(i + 40, len(points) - 1)
        while j > i + 1 and lib.line_clear(points[i], points[j], boxes) < .96: j -= 1
        out.append(points[j]); i = j
    return out[:-1]


def choose(options, boxes, n):
    """The free places farthest from each other that a player can stand in front of."""
    ok = [o for o in options if float(lib.clearance(o['faceX'], o['faceZ'], boxes)) >= .42]
    print('PLACES', len(options), 'offered,', len(ok), 'reachable;', 'left out:', [(o['on'], o['x'], o['z']) for o in options if o not in ok] or 'none')
    out = [min(ok, key=lambda o: math.dist((o['x'], o['z']), (0, -40)))]
    while len(out) < n and len(out) < len(ok): out.append(max((o for o in ok if o not in out), key=lambda o: min(math.dist((o['x'], o['z']), (b['x'], b['z'])) for b in out)))
    return out


def check_plan(layout, boxes):
    room = lib.grid(boxes)
    seen = lib.flood(room >= .4, lib.cell(0, -1))
    def reached(x, z):
        i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    lay = layout
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.3, s['z'] + math.cos(s['rotY']) * 1.3) for s in lay['wardrobes'] + lay['dressers']]
    walk = [(q['x'], q['z']) for q in lay['patrol']]
    report = {'exit reached': reached(0, -45), 'book places reached': [reached(b['faceX'], b['faceZ']) for b in lay['bookSpots']].count(True), 'of': len(lay['bookSpots']), 'fronts reached': [reached(*f) for f in fronts].count(True),
              'free in front of wardrobes': round(min(lib.line_clear((s['x'] + math.sin(s['rotY']) * 1.15, s['z'] + math.cos(s['rotY']) * 1.15), (s['x'] + math.sin(s['rotY']) * 1.62, s['z'] + math.cos(s['rotY']) * 1.62), [b for b in boxes if not (b['minX'] < s['x'] < b['maxX'] and b['minZ'] < s['z'] < b['maxZ'])]) for s in lay['wardrobes']), 2),
              'patrol points': len(walk), 'patrol clearance': round(min(lib.line_clear(a, b, boxes) for a, b in zip(walk, walk[1:] + walk[:1])), 3), 'patrol length': round(sum(math.dist(a, b) for a, b in zip(walk, walk[1:] + walk[:1]))),
              'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int(((room >= .4) & ~seen).sum())}
    wide = lib.flood(room >= .99, lib.cell(0, -3)); spots = np.argwhere(wide)
    report['farthest open spot from a 2.2 m wide way'] = max((round(float(min(np.hypot(*(spots - c).T)) * STEP), 2), lib.spot_of(c)) for c in np.argwhere(seen)[::3])
    lost, ij = (0, None), np.indices(room.shape).reshape(2, -1).T
    for c in spots[::29]:
        open_ = seen & ~(np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape)
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12))
        cut = np.argwhere(open_ & ~lib.flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, (round(float(np.hypot(*(cut - c).T).max()) * STEP - 1.15, 2), lib.spot_of(c)), key=lambda q: q[0])
    report['deepest dead end'] = lost
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    report['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4.4, -.4), (-1.8, 1.8, -45.6, -41.6)))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .02 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .02]
    report['footprints overlapping'] = len(clash)
    near = min(math.dist((a['x'], a['z']), (b['x'], b['z'])) for i, a in enumerate(lay['bookSpots']) for b in lay['bookSpots'][i + 1:])
    report['two nearest book places'] = round(near, 1)
    for x, z in ((0, -5), (0, -23)): pass
    must(report['exit reached'] and report['book places reached'] == len(lay['bookSpots']) >= 12 and report['fronts reached'] == 8, 'something cannot be reached')
    must(report['patrol clearance'] >= .95, 'patrol too narrow'); must(lost[0] <= 5, 'a dead end is too deep'); must(not clash and not report['colliders in the door zones'], 'colliders')
    print('CHECK plan', json.dumps(report))
    for c in clash[:8]: print('CLASH', c)


def check_world(layout, by_name):
    pts, tris, owner, outside, count = [], [], [], [], 0
    for s in layout['placements']:
        mesh = by_name[s['piece']].data; m = np.array(spin(s))
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, high = g.min(0), g.max(0)
        if low[0] < -17.004 or high[0] > 17.004 or low[2] < -46.004 or high[2] > .004 or low[1] < -.004 or high[1] > 11.01: outside.append((s['piece'], low.round(2).tolist(), high.round(2).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [s['piece']] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside[:4] or 'none')
    corner = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -.36), 'exit zone': within(-1.8, 1.8, .035, 4.1, -45.64, -42), 'on the door walls': within(-1.6, 1.6, .035, 4.1, -3, -.26) + within(-1.6, 1.6, .035, 4.1, -45.74, -43), 'in the openings': within(-1.19, 1.19, .035, 3.49, -.24, 1) + within(-1.19, 1.19, .035, 3.49, -47, -45.76)}
    must(not any(zones.values()), 'door zones'); print('CHECK', zones, '| lowest thing over the aisle x = 0, d 5 to 17:', round(float(lo[(hi[:, 0] > -1.5) & (lo[:, 0] < 1.5) & (lo[:, 1] > .1) & (lo[:, 2] > -17) & (hi[:, 2] < -5)][:, 1].min()), 2))
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist())
    k = 3000; golden = PI * (3 - math.sqrt(5)); leaks, wrong = [], {}
    for at in ((0, 2, 1.7), (0, 14, 1.7), (0, 43, 1.7), (11.3, 13, 1.7), (-11.4, 9, 1.7), (12.2, 33, 1.7), (-8, 43, 1.7), (-12, 28, 1.7), (-14, 6, 1.7)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z))
            hit, normal, index, dist = tree.ray_cast(Vector(at), d)
            if hit is None:
                back = ((0 if d.y < 0 else 46) - at[1]) / d.y; x, h = at[0] + d.x * back, at[2] + d.z * back
                if not (abs(x) < 1.3 and h < 3.6): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    must(len(leaks) < 4, 'holes in the shell')
    print('CHECK holes in the shell:', len(leaks), 'of', k * 9, 'rays', leaks[:4], '| backs of faces seen:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none')
    # Books and papers must stand on something and have air round them.
    def rests(s, w, dp, tall):
        a = s['rotY']; bad = []
        for u, v in ((0, 0), (-w, -dp), (w, -dp), (-w, dp), (w, dp)):
            x, z = s['x'] + u * math.cos(a) + v * math.sin(a), s['z'] - u * math.sin(a) + v * math.cos(a)
            hit = tree.ray_cast(Vector((x, -z, s['y'] + tall)), Vector((0, 0, -1)))[0]
            bad.append(round(99 if hit is None else hit.z - s['y'], 3))
        up = tree.ray_cast(Vector((s['x'], -s['z'], s['y'] + .02)), Vector((0, 0, 1)), tall)[0]
        return bad, up is None
    for name, spots, size in (('bookSpots', layout['bookSpots'], (.15, .055, .46)), ('paperSpots', layout['paperSpots'], (.105, .15, .3))):
        bad = [(s['x'], s['y'], s['z'], rests(s, *size)) for s in spots]
        off = [b for b in bad if sum(abs(v) > .012 for v in b[3][0]) > 1 or not b[3][1]]  # one corner may lie over the gap between two boards
        must(not off, name + ' do not rest'); print('CHECK', name, len(spots), 'heights', sorted({s['y'] for s in spots}), 'not resting freely:', off or 'none')


def main():
    start(150)
    placed, solid, boxes, options, papers, wardrobes, dressers, lights = plan()
    books_ = choose(options, boxes, 16)
    way = patrol_of(boxes)
    kinds = [b['on'] for b in books_]; print('BOOKS ON', {k: kinds.count(k) for k in kinds})
    layout = {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'colliders': solid, 'bookSpots': [{k: v for k, v in b.items() if k != 'on'} for b in books_], 'paperSpots': papers, 'wardrobes': wardrobes, 'dressers': dressers, 'lights': lights,
              'patrol': [{'x': round(x, 3), 'z': round(z, 3)} for x, z in way]}
    check_plan(layout, boxes)
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True)
    white = '#ffffff'
    lib.MATS = {'iron': material('iron', white, .56, .1), 'brass': material('brass', white, .36, .45), 'glow-lamp': material('glow-lamp', '#d8ecc8', .5, emit='#cfe8c0'), 'glow-dial': material('glow-dial', '#a08a5e', .5, emit='#c99c5a'),
                'glow-fire': material('glow-fire', '#ff8a34', .5, emit='#ff7a22'), 'glow-red': material('glow-red', '#c02a10', .5, emit='#d8300e'), 'glow-code': material('glow-code', '#4fd1ff', .4, emit='#4fd1ff')}
    ex.IRON, ex.STEEL = IRON, STEEL
    make = [lambda: wall('wall_a', 'pipes', 1), lambda: wall('wall_b', 'shutters', 2), gate, roof, plates, flags, boiler, head, chimney, rib, gallery, ladder, risers, rack, bunker, tub, heap, shovels, table, gauges, bulb, workbench, logbook]
    pieces = [f() for f in make]
    bpy.context.view_layer.update()
    out = os.path.join(DRAFT, 'boilerhouse.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    by_name = {o.name: o for o in pieces}
    used = [s['piece'] for s in placed] + ['codebook'] * 5
    total = calls = 0
    for obj in pieces:
        t, mats, n = sum(len(f.vertices) - 2 for f in obj.data.polygons), [m.name for m in obj.data.materials], used.count(obj.name)
        total += n * t; calls += len(mats)
        print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(obj.data.vertices)} corners, {"+".join(mats)}')
    size = os.path.getsize(out)
    print(f'TOTAL {total} triangles, {calls} draw calls, {size / 1e6:.3f} MB, {len(pieces)} pieces')
    lib.slim(out)
    raw = open(out, 'rb').read(); head_ = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])
    top = {head_['nodes'][i]['name'] for i in head_['scenes'][0]['nodes']}
    must({s['piece'] for s in placed} | {'codebook'} == top, 'names'); print('CHECK names: missing', {s['piece'] for s in placed} - top or 'none', 'unused', top - {s['piece'] for s in placed} - {'codebook'} or 'none')
    check_world(layout, by_name)
    must(total <= 110000 and calls <= 40 and size < 1.2e6, 'budget')
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'boilerhouse-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('boilerhouse.glb', 'boilerhouse-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    with open(os.path.join(DRAFT, 'last.json'), 'w') as f: json.dump(layout, f)
    # The whole room, placed, to open in Blender.
    for i, s in enumerate(layout['placements'] + [{'piece': 'codebook', **{k: b[k] for k in ('x', 'y', 'z', 'rotY')}} for b in layout['bookSpots'][:5]]):
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in pieces: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'boilerhouse.blend'), compress=True)


if __name__ == '__main__':
    main()
