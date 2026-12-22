"""The Dining Hall: a grand hotel dining room set for a dinner that never ended. Run with

    blender --background --factory-startup --threads 4 --python blender/dining_room.py

Same conventions as library.py, whose piece builder, chair and check functions are reused: pieces are modelled at the
origin (metres, Z up, front toward -Y = +Z in the game); plan positions are (x, d), d = distance from the entrance = -z.
Inside `p.wall()` coordinates are (x right, y up, z toward the viewer). Every napkin is the same small standing figure,
a piece of its own, and plan() turns each one to look at the entrance door.
"""
import json
import os
import shutil
import struct
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
from library import *
from exit_room import sheet
from seek_hall import weld

W, L, H = lib.W, lib.L, lib.H = 24.0, 32.0, 7.5
STEP = lib.STEP = .25
PI = math.pi
WOOD, DARK, EDGE, BLACK = rgb('#5e3222'), rgb('#3b2018'), rgb('#90603c'), rgb('#1a1412')
TEAL, SILK, WINE, IVORY = rgb('#1e3b3b'), rgb('#2c5450'), rgb('#6b1721'), rgb('#94876a')
GILT, SILVER, DULL, CHINA = rgb('#b98c42'), rgb('#9c9c96'), rgb('#6a604e'), rgb('#cfc6b2')
LINEN, STAIN, GLASS, WAX = rgb('#c2b698'), rgb('#6e5434'), rgb('#8fa0a2'), rgb('#cdb98c')
CRYSTAL = rgb('#87908c')
BLUE, WARM = np.array([.55, .85, 1.5]), np.array([1.5, .85, .4])
F = .26  # the walls' face, in front of the boundary
TOP = .78  # table height
BEAM = 6.85  # underside of the ceiling beams
DRAFT = os.path.join(tempfile.gettempdir(), 'dining-room-draft')
BAD = []


def must(ok, what):
    if not ok: BAD.append(what)


# ---------------------------------------------------------------- small helpers
def disc(r, n=12, x=0, y=0, z=0): return [(x + r * math.cos(a), y + r * math.sin(a), z) for a in (k / n * math.tau for k in range(n))]
def quad(p, x0, x1, y0, y1, z, tone, ao=True): p.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tone, ao)
def scaled(p, s, loc=(0, 0, 0), turn=0): return Within(p, Matrix.Translation(loc) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((s, s, s, 1)))


def blot(p, x, y, z, r, seed, tone, n=9):
    """A stain with an uneven rim."""
    k = random.Random(seed)
    p.face([(x + r * q * math.cos(a), y + r * q * math.sin(a), z) for a, q in ((i / n * math.tau, k.uniform(.6, 1.15)) for i in range(n))], tone, False)


def drop(p, x, y, z, r, h, tone=rgb('#b0bab6')):
    """A cut crystal, hanging from its top."""
    with p.moved((x, y, z)): p.turn([(0, -h, .8), (r, -h * .35, 1.5), (0, 0, 1)], tone, 4)


def links(p, x, y, z0, z1, tone=GILT, w=.045, h=.17):
    n = max(1, round((z0 - z1) / (h * .82)))
    for k in range(n):
        z = z0 - (k + .5) * (z0 - z1) / n; a, b = w, h / 2
        q = [(x - a, y, z - b), (x + a, y, z - b), (x + a, y, z + b), (x - a, y, z + b)] if k % 2 else [(x, y - a, z - b), (x, y + a, z - b), (x, y + a, z + b), (x, y - a, z + b)]
        p.face(q, tone * (1 if k % 2 else .7), False); p.face(q[::-1], tone * (1 if k % 2 else .7), False)


def candle(p, x, y, z, tall, s=1.0, cup=GILT):
    """A drip cup, a candle burnt down unevenly, a flame."""
    with p.moved((x, y, z)):
        p.turn([(.010 * s, -.02 * s, .7), (.042 * s, .012 * s, 1.4), (.02 * s, .016 * s, .8)], cup, 5)
        p.turn([(.021 * s, .014 * s, .7), (.017 * s, tall * .6, 1), (.018 * s, tall, 1.3), (0, tall - .004, 1.6)], WAX, 5)
        old, p.mat = p.mat, 'glow-flame'
        p.turn([(0, tall), (.015 * s, tall + .025 * s), (.009 * s, tall + .06 * s), (0, tall + .10 * s)], CHINA, 4)
        p.mat = old


# ---------------------------------------------------------------- the shell
def crown(p, x0, x1):
    """Gilt string, frieze and dentil cornice: runs round the whole room."""
    line = [(x0, -F), (x1, -F)]
    p.sweep(line, [(0, 5.74, .7), (.05, 5.78, 1.2), (.07, 5.85, 1.5), (0, 5.90, .9)], GILT, False)
    p.sweep(line, [(0, 5.90), (0, 6.34)], TEAL * .8, False)
    p.sweep(line, [(0, 6.34, .7), (.05, 6.37, 1.3), (.05, 6.50, .8), (.13, 6.53, 1.3), (.16, 6.66, .9), (.23, 6.74, 1.3), (.24, 6.87, 1.4)], IVORY * .8, False)
    n = round((x1 - x0) * 2)
    with p.wall((0, -F, 0)):
        for k in range(n):
            x = x0 + (k + .5) * (x1 - x0) / n
            p.box((.2, .1, .07), (x, 6.44, .075), IVORY * .9, 'BD')
            if k % 2: p.face([(x - .13, 6.12, .006), (x, 6.01, .006), (x + .13, 6.12, .006), (x, 6.23, .006)], GILT * .8, False)


def dado(p, x0, x1, n):
    line = [(x0, -F), (x1, -F)]
    p.sweep(line, [(.07, 0), (.07, .20), (.03, .25, 1.4), (0, .27, 1.3)], DARK * 1.2, False)
    p.sweep(line, [(0, 1.18, .7), (.05, 1.22, 1.2), (.07, 1.30, 1.5), (0, 1.34, 1.3)], WOOD * 1.1, False)
    with p.wall((0, -F, 0)):
        quad(p, x0, x1, .27, 1.19, 0, DARK)
        w = (x1 - x0) / n
        for k in range(n): p.sweep(rect(w - .16, .76, x0 + (k + .5) * w, .73), [(0, 0), (-.015, .03, 1.4), (-.05, .004, .7), (-.10, .025, 1.25)], WOOD, cap=1.1)


def framed(p, w, h, x, y, fill=SILK, corners=True):
    """A silk panel in a gilt moulding with notched corners."""
    c = .16 if corners else 0
    a, b = w / 2, h / 2
    pts = [(x - a + c, y - b), (x + a - c, y - b), (x + a - c, y - b + c), (x + a, y - b + c), (x + a, y + b - c), (x + a - c, y + b - c), (x + a - c, y + b), (x - a + c, y + b), (x - a + c, y + b - c), (x - a, y + b - c), (x - a, y - b + c), (x - a + c, y - b + c)] if corners else rect(w, h, x, y)
    p.sweep(pts, [(.03, 0, .7), (.015, .035, 1.4), (-.02, .035, 1.2), (-.035, .004, .6)], GILT * .85)
    tones = [fill * (1.15 - .5 * (q[1] - (y - b)) / h) for q in pts]
    p.face([(u, v, .005) for u, v in pts], tones)


def damask(p, x, y, s, tone):
    """A woven palmette."""
    at = lambda pts: [(x + a * s, y + b * s, .010) for a, b in pts]
    p.face(at([(0, -.08), (.06, .10), (0, .33), (-.06, .10)]), tone * 1.1, False); p.face(at([(0, -.31), (.05, -.21), (0, -.12), (-.05, -.21)]), tone * .9, False)
    p.face(at([(.02, -.11), (.16, .0), (.20, .17), (.09, .08)]), tone * .8, False); p.face(at([(-.02, -.11), (-.09, .08), (-.20, .17), (-.16, .0)]), tone * .8, False)

def wall_panel():
    p = Piece('wall_panel'); dado(p, -2, 2, 3); crown(p, -2, 2)
    with p.wall((0, -F, 0)):
        quad(p, -2, 2, 1.34, 5.75, 0, TEAL)
        framed(p, 2.24, 4.0, 0, 3.55)
        for x in (-1.5, 1.5): framed(p, .44, 4.0, x, 3.55, corners=False); [damask(p, x, y, .7, GILT * .32) for y in (2.2, 3.5, 4.8)]
        for j in range(5):
            for x in ((-.62, 0, .62) if j % 2 == 0 else (-.31, .31)): damask(p, x, 2.02 + j * .76, .95, GILT * (.36 - .03 * j))
    return p.build(.4, .3)


def mirror_scene(p):
    """What the old glass still shows: the moonlit windows, the table - and people sitting at it."""
    glass = arch(1.96, 3.86, 0, 1.57, 8, .7)
    p.face([(x, y, .012) for x, y in glass], [np.array([.10, .075, .055]) * (1 - f) + np.array([.035, .05, .065]) * f for f in ((y - 1.57) / 3.86 for x, y in glass)], False)
    pale, dim = np.array([.13, .21, .34]), np.array([.03, .035, .045])
    for x, w, h in ((-.58, .36, 1.25), (.08, .32, 1.12), (.62, .28, 1.0)):
        p.face([(a, b, .016) for a, b in arch(w, h, x, 2.85, 5)], pale, False)
        quad(p, x - .012, x + .012, 2.85, 2.85 + h, .018, dim, False)
        for k in (1, 2, 3): quad(p, x - w / 2, x + w / 2, 2.85 + k * h * .24, 2.87 + k * h * .24, .018, dim, False)
    for x, s in ((-.70, .95), (-.28, 1.0), (.30, .92), (.72, 1.0)):
        p.face([(x + a * s, 2.26 + b * s, .020) for a, b in ((-.17, 0), (.17, 0), (.155, .17), (.055, .25), (.075, .37), (0, .44), (-.075, .37), (-.055, .25), (-.155, .17))], np.array([.012, .013, .018]), False)
    p.face([(-.98, 1.9, .023), (.98, 1.9, .023), (.86, 2.29, .023), (-.86, 2.29, .023)], [LINEN * .16, LINEN * .16, LINEN * .32, LINEN * .32], False)
    for x, y in ((-.5, 2.56), (-.44, 2.62), (.02, 2.60), (.08, 2.53), (.52, 2.58)): p.face([(x - .012, y, .026), (x, y - .025, .026), (x + .012, y, .026), (x, y + .035, .026)], np.array([1, .62, .24]), False)


def sconce(p, x, y):
    with p.moved((x, y, 0)):
        p.mat = 'silver'
        p.plate([(0, -.26), (.07, -.14), (.10, .05), (.05, .20), (0, .27), (-.05, .20), (-.10, .05), (-.07, -.14)], .03, GILT * .45); p.plate([(0, -.13), (.05, 0), (0, .13), (-.05, 0)], .05, GILT)
        for s in (-1, 1):
            p.pipe([(0, -.08, .03), (s * .06, -.15, .10), (s * .13, -.10, .13), (s * .14, .0, .13)], .012, GILT, 3)
            with p.moved((s * .14, .02, .13), (-90, 0, 0)): candle(p, 0, 0, 0, .13 if s > 0 else .09)
        p.mat = 'walnut'


def wall_mirror():
    p = Piece('wall_mirror'); dado(p, -2, 2, 3); crown(p, -2, 2)
    with p.wall((0, -F, 0)):
        quad(p, -2, 2, 1.34, 5.75, 0, TEAL)
        for x in (-1.5, 1.5): framed(p, .5, 4.0, x, 3.55, corners=False)
        p.mat = 'silver'; mirror_scene(p); p.mat = 'walnut'
        p.sweep(arch(1.96, 3.86, 0, 1.57, 8, .7), [(.17, 0, .7), (.17, .06, 1.1), (.10, .10, 1.6), (.05, .05, .8), (.02, .07, 1.4), (-.01, .014, .7)], GILT)
        for w in (-1, 1): p.pipe([(w * a, b, .06) for a, b in ((.10, 5.55), (.34, 5.62), (.56, 5.50), (.60, 5.36), (.50, 5.33))], lambda t: .045 * (1 - .6 * t), GILT * 1.2, 4)
        keyhole(p, 0, 5.52, .85, False)
        for x in (-1.5, 1.5): sconce(p, x, 2.55)
    return p.build(.4, .3, [((x, -F - .2, 2.75), WARM, .45, 1.3) for x in (-1.5, 1.5)])


def window():
    """Tall arched window, 2 m clear, onto a cold night, with heavy drapes to the floor."""
    p = Piece('window'); dado(p, -2, 2, 3); crown(p, -2, 2)
    y0, y1 = 1.34, 5.75
    hole = arch(2.0, 4.15, 0, y0 + .02, 10, .8)
    with p.wall((0, -F, 0)):
        p.face([(1.0, y0, 0), (2, y0, 0), (2, y1, 0), (0, y1, 0)] + [(a, b, 0) for a, b in reversed(hole[2:8])], TEAL)
        p.face([(-2, y0, 0), (-1.0, y0, 0)] + [(a, b, 0) for a, b in reversed(hole[7:13])] + [(0, y1, 0), (-2, y1, 0)], TEAL)
        p.sweep(hole, [(.14, 0), (.14, .05, 1.3), (.05, .08, 1.6), (0, .04, 1.2), (0, -.20, .7)], WOOD)
        p.box((2.4, .07, .13), (0, y0, .065), EDGE, 'D')
        p.mat = 'glow-moon'; p.face([(a, b, -.19) for a, b in hole], CHINA, False); p.mat = 'walnut'
        night = np.array([.010, .016, .030])
        hills = [(-1, y0), (1, y0), (1, 2.02), (.82, 2.30), (.70, 1.98), (.52, 2.12), (.38, 1.9), (.24, 2.55), (.18, 2.0), (-.05, 1.86), (-.30, 1.96), (-.42, 2.75), (-.55, 1.95), (-.78, 2.15), (-1, 1.9)]
        p.face([(a, b, -.186) for a, b in hills], night, False)
        for path in ([(1.0, 2.6), (.62, 3.2), (.42, 3.9), (.05, 4.4)], [(.62, 3.2), (.15, 3.45), (-.15, 3.35)], [(.42, 3.9), (.55, 4.5), (.46, 5.0)], [(1.0, 3.9), (.75, 4.4), (.72, 4.9)]):
            for i, ((a, b), (c, d)) in enumerate(zip(path, path[1:])):
                n = Vector((-(d - b), c - a)).normalized(); t0, t1 = .045 - i * .012, .033 - i * .012
                p.face([(a - n.x * t0, b - n.y * t0, -.184), (c - n.x * t1, d - n.y * t1, -.184), (c + n.x * t1, d + n.y * t1, -.184), (a + n.x * t0, b + n.y * t0, -.184)][::-1] if n.x * 0 - 1 > 0 else [(a + n.x * t0, b + n.y * t0, -.184), (a - n.x * t0, b - n.y * t0, -.184), (c - n.x * t1, d - n.y * t1, -.184), (c + n.x * t1, d + n.y * t1, -.184)], night, False)
        for x in (-.34, .34): p.box((.06, 4.0, .05), (x, 3.35, -.14), DARK * 1.2, 'FBD')
        for y in (2.1, 2.85, 3.6, 4.35): p.box((2.0, .045, .045), (0, y, -.14), DARK * 1.2, 'DLR')
        # Pelmet with a scalloped hem and a gilt fringe.
        n, rows = 12, []
        for k, (h, z) in enumerate(((5.98, .20), (5.90, .235), (5.42, .20))):
            rows.append(p.add([(-1.72 + 3.44 * i / n, h if k < 2 else h - .13 * abs(math.sin(i / n * 3 * PI)) + .05, z + .02 * (i % 2)) for i in range(n + 1)], [(GILT if k < 1 else WINE) * (1.25 if i % 2 else .65) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i))
        for i in range(n):
            f = lambda i: 5.42 - .13 * abs(math.sin(i / n * 3 * PI)) + .05
            a, b = -1.72 + 3.44 * i / n, -1.72 + 3.44 * (i + 1) / n
            p.face([(a, f(i) - .07, .21), (b, f(i + 1) - .07, .21), (b, f(i + 1), .215), (a, f(i), .215)], GILT * .8, False)
        for s in (-1, 1): p.face([(s * 1.72, 5.4, 0), (s * 1.72, 5.4, .2), (s * 1.72, 5.98, .2), (s * 1.72, 5.98, 0)][::s], WINE * .6)
    for w in (-1, 1):
        n, rows = 9, []
        for z, near, far, out in ((5.7, .55, 1.70, .10), (4.0, .82, 1.70, .10), (2.35, 1.26, 1.66, .12), (2.0, 1.30, 1.62, .11), (1.1, 1.18, 1.70, .12), (.02, 1.10, 1.78, .13)):
            rows.append(p.add([(w * (near + (far - near) * i / n), -F - out - (.075 if i % 2 else 0), z) for i in range(n + 1)], [WINE * (1.35 if i % 2 else .42) * (1 - .25 * (z < .5)) for i in range(n + 1)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                q = (b + i, b + i + 1, a + i + 1, a + i); p.tie(q if w > 0 else q[::-1])
        p.pipe([(w * 1.18, -F - .18, 2.26), (w * 1.30, -F - .225, 2.14), (w * 1.52, -F - .225, 2.14), (w * 1.70, -F - .12, 2.24)], .028, GILT, 4)
        p.face([(w * 1.36, -F - .235, 2.12), (w * 1.44, -F - .235, 2.12), (w * 1.46, -F - .235, 1.80), (w * 1.34, -F - .235, 1.80)][::w], GILT * .8, False)
    return p.build(.4, .3, [((0, -.75, 3.4), BLUE, 1.5, 2.6)])


def doorwall():
    """8 m of end wall round the door. Above it: the hotel's keyhole over a crossed knife and fork."""
    p = Piece('doorwall')
    for a, b in ((-4, -1.58), (1.58, 4)): dado(p, a, b, 2)
    crown(p, -4, 4)
    with p.wall((0, -F, 0)):
        for x0, x1, y0, y1 in ((-1.58, -1.2, 0, 3.5), (1.2, 1.58, 0, 3.5), (-4, -1.2, 1.34, 3.5), (1.2, 4, 1.34, 3.5), (-4, 4, 3.5, 5.75)): quad(p, x0, x1, y0, y1, 0, TEAL if y1 > 1.35 and abs(x0) + abs(x1) > 3 else DARK)
        for s in (-1, 1):
            p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
            framed(p, 1.7, 4.0, s * 2.78, 3.55)
            for j in range(5): [damask(p, s * 2.78 + x, 2.02 + j * .76, .95, GILT * (.36 - .03 * j)) for x in ((-.42, .42) if j % 2 == 0 else (0,))]
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
        p.sweep(arch(3.0, 1.36, 0, 4.22, 10, .9), [(.06, 0, .7), (.05, .06, 1.3), (0, .08, 1.6), (-.05, .03, .8), (-.07, .006, .6)], GILT)
        p.face([(a, b, .008) for a, b in arch(2.86, 1.29, 0, 4.29, 10, .85)], WINE * .9)
        for way in (-1, 1):  # knife and fork
            with p.moved((0, 4.80, .02), (0, 0, way * 58)):
                p.plate([(-.035, -1.02), (.035, -1.02), (.045, -.55), (.02, -.30), (-.02, -.30), (-.045, -.55)], .04, GILT)
                if way > 0: p.plate([(-.022, -.30), (.022, -.30), (.03, .15), (.085, .32), (.10, .95), (.055, .95), (.03, .50), (0, .42), (-.03, .50), (-.055, .95), (-.10, .95), (-.085, .32), (-.03, .15)], .035, GILT * 1.1)
                else: p.plate([(-.03, -.30), (.045, -.30), (.085, .30), (.075, .75), (-.03, 1.0)], .035, GILT * 1.1)
            p.pipe([(way * a, b, .04) for a, b in ((.35, 4.36), (.75, 4.33), (1.12, 4.42), (1.26, 4.58), (1.14, 4.66), (1.06, 4.58))], lambda t: .035 * (1 - .5 * t), GILT, 4)
        with p.moved((0, 0, .05)): keyhole(p, 0, 4.84, 1.7, False)
    return p.build(.4, .3)


def pilaster():
    p = Piece('pilaster')
    path = [(-.27, 0), (-.27, -F - .10), (.27, -F - .10), (.27, 0)]
    p.sweep(path, [(.03, 0), (.03, .24), (0, .30, 1.4), (0, 1.16), (.02, 1.20, 1.4), (.02, 1.33, 1.2), (-.03, 1.38, 1.5), (-.03, 5.10), (.0, 5.15, 1.5), (-.03, 5.22, .9), (-.01, 5.66), (.03, 5.74, 1.5), (.03, 5.90, 1.2), (-.02, 5.94), (-.02, 6.30), (.02, 6.36, 1.5), (.02, 6.86)], WOOD, False)
    with p.wall((0, -F - .10, 0)):
        p.sweep(rect(.34, .66, 0, .74), [(0, 0), (-.02, .03, 1.5), (-.05, .004, .7)], WOOD, cap=1.2)
        for x in (-.13, 0, .13): p.face([(x - .035, 1.55, -.028), (x + .035, 1.55, -.028), (x + .035, 4.95, -.028), (x - .035, 4.95, -.028)], [DARK * .35, WOOD * 1.1, WOOD * 1.1, DARK * .35], False)
        for x, a in ((-.17, 20), (0, 0), (.17, -20)):  # gilt leaves
            with p.moved((x, 5.24, .0), (-12, 0, a)):
                for s in (-1, 1): p.face([(0, 0, .0), (s * .085, .16, .0), (s * .05, .32, .02), (0, .42, .05)][::s], GILT * (1.1 if s > 0 else .7))
        p.sweep([(0, 6.0), (.09, 6.12), (0, 6.24), (-.09, 6.12)], [(0, -.02), (0, .01, 1.2), (-.03, .03, 1.5)], GILT, cap=1.1)
    return p.build(.35, .3)


def ceiling():
    """One coffer, 4 x 4 m; placed at the underside of the beams."""
    p = Piece('ceiling'); rng.seed(12)
    with p.moved((0, 0, 0), (180, 0, 0)):
        p.sweep(rect(4, 4), [(0, 0), (-.13, 0, .9), (-.14, .03, 1.4), (-.22, .03, 1.1), (-.26, -.05, .7), (-.28, -.20, .8)], WOOD * 1.05)
        p.sweep(rect(3.44, 3.44), [(0, -.20), (-.16, -.20, 1.1), (-.20, -.25, 1.5), (-.22, -.38, .6), (-.36, -.42, 1.3), (-.40, -.50, .8)], IVORY * .75)
        sheet(p, -1.32, 1.32, -1.32, 1.32, -.50, 3, 3, lambda x, y: TEAL * rng.uniform(.55, .95))
        p.sweep(rect(2.0, 2.0), [(.02, -.50), (0, -.47, 1.3), (-.03, -.50, .7)], GILT * .8)
        for k in range(8):
            a = k * PI / 4; r = .62 if k % 2 == 0 else .40
            for s in (-1, 1): p.face([(0, 0, -.40), (r * math.cos(a), r * math.sin(a), -.49), (.22 * math.cos(a + s * PI / 8), .22 * math.sin(a + s * PI / 8), -.47)][::-s], GILT * (1.05 if s > 0 else .6))
    return p.build(.7, .3)


def floor():
    """4 x 4 m of parquet in basket weave."""
    p = Piece('floor'); rng.seed(21); quad(p, -2, 2, -2, 2, .001, BLACK * .5, False)
    base = rgb('#4d2c1d')
    for i in range(4):
        for j in range(4):
            for k in range(4):
                t = base * rng.uniform(.62, 1.25) * (np.array([1.05, 1, .92]) if rng.random() < .5 else 1)
                a, b = -2 + i, -2 + j
                x0, x1, y0, y1 = (a, a + 1, b + k / 4, b + (k + 1) / 4) if (i + j) % 2 else (a + k / 4, a + (k + 1) / 4, b, b + 1)
                g = .007; x0, x1, y0, y1 = x0 + g, x1 - g, y0 + g, y1 - g; p.face([(x0, y0, .006), (x1, y0, .006), (x1, y1, .006), (x0, y1, .006)], [t * rng.uniform(.75, 1.12) for _ in range(4)], False)
    return p.build(.1, 1)


def rug():
    """Carpet runner, 2.8 x 5.2 m. Its lozenges point along the way."""
    p = Piece('rug')
    p.sweep(rect(2.8, 5.2), [(0, .004), (0, .014, .8), (-.07, .014, .5), (-.12, .014, 1.6)], WINE)
    p.sweep(rect(2.56, 4.96), [(0, .014), (-.05, .014)], GILT * .7); p.sweep(rect(2.46, 4.86), [(0, .014), (-.24, .014)], TEAL * 1.2); p.sweep(rect(1.98, 4.38), [(0, .014), (-.04, .014)], GILT * .7)
    quad(p, -.95, .95, -2.15, 2.15, .014, WINE * .9)
    for y in (-1.45, 0, 1.45):
        for s, z, t in ((1.0, .017, GILT * .6), (.86, .020, TEAL), (.45, .023, GILT * .55), (.32, .026, WINE * 1.2)): p.face([(0, y - .66 * s, z), (.52 * s, y - .06 * s, z), (.30 * s, y + .20 * s, z), (0, y + .66 * s, z), (-.30 * s, y + .20 * s, z), (-.52 * s, y - .06 * s, z)], t, False)
    for k in range(9):
        for s in (-1, 1): y = -2.0 + k * .5; p.face([(s * 1.11 - .06, y, .018), (s * 1.11, y - .11, .018), (s * 1.11 + .06, y, .018), (s * 1.11, y + .11, .018)], GILT * .5, False)
    blot(p, .55, -.9, .028, .24, 4, WINE * .30, 15); blot(p, .26, -1.10, .028, .07, 5, WINE * .30)
    return p.build(.1, 1)


def moonpool():
    """Moonlight through the window panes, lying on the floor. Origin at the wall."""
    p = Piece('moonpool')
    cold = np.array([.150, .215, .335])
    for j in range(5):
        a, b = -.80 - j * .95, -.80 - j * .95 - .87
        for i in range(3):
            x0, x1 = -.98 + i * .67, -.98 + i * .67 + .60
            u, v = .42 * -a, .42 * -b
            cut = [.30, .12, .30][i] if j == 4 else 0
            q = [(x0 + v + (cut if i == 0 else 0), b + cut, .012), (x1 + v - (cut if i == 2 else 0), b + cut, .012), (x1 + u, a, .012), (x0 + u, a, .012)]
            p.face(q, [cold * (.86 - .11 * j)] * 2 + [cold * (1.0 - .11 * j)] * 2, False)
    return p.build(.1, 1)


# ---------------------------------------------------------------- the table and what stands on it
def shroud(p, tone=LINEN * 1.35):
    """The folded napkin: a small standing figure in a pleated robe, sleeves crossed, head bowed under a cowl, a fan of
    pleats for a collar. 0.36 tall, faces -Y."""
    p.turn([(.094, 0, .60), (.066, .09, .92), (.047, .155, .85), (.064, .205, 1.15), (.022, .238, .9)], tone, 10, flute=.15)
    for s in (-1, 1):  # crossed sleeves
        p.pipe([(s * .066, -.004, .205), (s * .058, -.056, .165), (-s * .030, -.076 - .010 * (s > 0), .150 + .012 * s)], lambda t: .017 + .009 * t, tone * (1.2 if s > 0 else 1.05), 4)
    # The collar: a fan of pleats behind the head.
    n, base = 9, (0, .022, .222)
    ring = [(.128 * math.sin(a) * (1 if k % 2 == 0 else .93), .034 + (.016 if k % 2 else 0), .238 + .125 * math.cos(a) * (1 if k % 2 == 0 else .93)) for k, a in ((k, math.radians(-112 + 224 * k / n)) for k in range(n + 1))]
    for k, (a, b) in enumerate(zip(ring, ring[1:])):
        t = tone * (1.15 if k % 2 else .62); p.face([base, b, a], [tone * .4, t, t]); p.face([base, a, b], [tone * .5, t * .9, t * .9])
    n = 7
    ring = lambda w, h, y, z: [(w * math.sin(a), y, z - h * math.cos(a)) for a in (k / n * math.tau for k in range(n))]
    rim, outer, mid = ring(.022, .030, -.056, .262), ring(.040, .050, -.036, .272), ring(.037, .045, .006, .274)
    p.face([(x, y + .010, z) for x, y, z in rim], BLACK * .2, False)
    a, b, c = p.add(rim, [tone * .6] * n), p.add(outer, [tone * 1.2] * n), p.add(mid, [tone * 1.0] * n)
    for k in range(n): j = (k + 1) % n; p.tie((b + k, b + j, a + j, a + k)); p.tie((c + k, c + j, b + j, b + k))

def napkin():
    p = Piece('napkin')
    with scaled(p, 1.15): shroud(p)
    return p.build(.10, .45)


def around(w, h, n, r=.10):
    """`n` even steps round a rectangle with round corners, counter-clockwise from the middle of its front edge."""
    a, b = w / 2 - r, h / 2 - r
    parts = [(2 * a, lambda s: (-a + s, -b - r)), (r * PI / 2, lambda s: (a + r * math.sin(s / r), -b - r * math.cos(s / r))), (2 * b, lambda s: (a + r, -b + s)), (r * PI / 2, lambda s: (a + r * math.cos(s / r), b + r * math.sin(s / r))),
             (2 * a, lambda s: (a - s, b + r)), (r * PI / 2, lambda s: (-a - r * math.sin(s / r), b + r * math.cos(s / r))), (2 * b, lambda s: (-a - r, b - s)), (r * PI / 2, lambda s: (-a - r * math.cos(s / r), -b - r * math.sin(s / r)))]
    total = sum(q[0] for q in parts); out = []
    for k in range(n):
        s = k / n * total
        for long, f in parts:
            if s <= long: out.append(f(s)); break
            s -= long
    return out


def drape(p, pts, z, hem, folds, seed, amp=.052, flare=.08, closed=True, tone=LINEN):
    """A cloth falling from the edge `pts` in soft folds, dirty at the hem."""
    n, r = len(pts), random.Random(seed)
    out = []
    for i in range(n):
        a, b = Vector(pts[i - 1] if closed or i else pts[0]), Vector(pts[(i + 1) % n] if closed or i < n - 1 else pts[-1])
        t = (b - a).normalized(); out.append((t.y, -t.x))
    rows = []
    for t in (0, .05, .5, 1):
        ring, tones = [], []
        for i, ((x, y), (u, v)) in enumerate(zip(pts, out)):
            w = i / n * folds * math.tau; f = math.cos(w + .5 * math.sin(w * .31 + seed))
            o = 0 if t == 0 else .014 + flare * t + amp * min(1, t * 1.3) * f
            low = z - (z - hem) * t + (r.uniform(-.012, .03) if t == 1 else 0)
            ring.append((x + u * o, y + v * o, low))
            shade = tone * (1.05 if t == 0 else .72 + .50 * f * min(1, t * 2.2))
            k = max(0, noise.fractal(Vector((x * 1.3 + seed, y * 1.3, t * 1.5)), 1.0, 2.0, 3)) * .9 + (.45 if t == 1 else 0)
            tones.append(shade * (1 - k * .55) + STAIN * .5 * k * .55)
        rows.append(p.add(ring, tones))
    for a, b in zip(rows, rows[1:]):
        for i in range(n if closed else n - 1): j = (i + 1) % n; p.tie((b + i, b + j, a + j, a + i))
    return rows[0]


def setting(p, r, small=True):
    """Plate, knife, fork, spoon and glasses. The diner sits at -Y."""
    p.mat = 'silver'
    p.turn([(.10, 0, .6), (.148, .013, 1.15), (.098, .007, .8), (0, .007, 1.0)], CHINA, 10)
    a = p.add([(x, y, z + .0005) for x, y, z in disc(.142, 10, z=.0125)] + [(x, y, z) for x, y, z in disc(.128, 10, z=.0112)], [GILT * .9] * 20, False)
    for k in range(10): p.tie((a + k, a + (k + 1) % 10, a + 10 + (k + 1) % 10, a + 10 + k))
    t = SILVER * r.uniform(.7, 1.1)
    with p.moved(rot=(0, 0, r.uniform(-3, 3))):
        quad(p, -.205, -.193, -.10, .03, .004, t, False); p.face([(-.203, .03, .004), (-.195, .03, .004), (-.184, .06, .004), (-.184, .12, .004), (-.214, .12, .004), (-.214, .06, .004)], t, False)
        p.face([(.186, -.10, .004), (.198, -.10, .004), (.204, .0, .004), (.200, .12, .004), (.186, .12, .004)], t, False)
        quad(p, .222, .232, -.10, .03, .004, t, False); p.face(disc(.017, 6, .227, .05, .004), t, False)
    with p.moved((.17 + r.uniform(-.015, .015), .20, 0)):
        full = r.uniform(.13, .175)
        p.turn([(.036, .002, .8), (.006, .014, .9), (.006, .09, 1.1), (.040, .125, .8), (.043, .20, 1.5)], GLASS * .75, 7)
        p.face(disc(.040, 7, z=full), WINE * .55, False)
    if small:
        with p.moved((.055, .235, 0)): p.turn([(.024, .002, .8), (.007, .012), (.028, .07, .9), (.031, .115, 1.5)], GLASS * .8, 6); p.face(disc(.026, 6, z=.08), LINEN * .5, False)


def cloche(p, r, tone=SILVER, n=12):
    p.mat = 'silver'
    p.turn([(r * 1.22, 0, .6), (r * 1.30, .012, 1.35), (r * 1.02, .010, .7)], tone, n)
    p.turn([(r * 1.02, .010, .7), (r * 1.0, r * .10, 1.4), (r * .94, r * .38, .85), (r * .70, r * .74, 1.0), (r * .32, r * .95, 1.25), (0, r)], tone, n)
    with p.moved((0, 0, r)): p.turn([(r * .08, -.004, .7), (r * .06, r * .10, 1), (r * .15, r * .20, 1.5), (0, r * .28, 1.3)], GILT, 6)


def bottle(p, tone):
    p.mat = 'silver'; p.turn([(.040, 0), (.041, .19, 1.1), (.015, .25, 1.3), (.015, .32, 1), (0, .322, 1)], tone, 7)
    a = p.add([(.0425 * math.cos(k), .0425 * math.sin(k), z) for z in (.06, .14) for k in (-2.4, -1.57, -.74)], [LINEN * .7] * 6, False)
    p.tie((a, a + 1, a + 4, a + 3)); p.tie((a + 1, a + 2, a + 5, a + 4))


def tureen(p):
    p.mat = 'silver'
    p.turn([(.10, 0, .7), (.11, .015, 1.3), (.05, .04, .8), (.14, .10, 1.1), (.175, .17, 1.2), (.185, .19, 1.5), (.15, .235, 1), (.06, .275, 1.2), (0, .28)], SILVER * .9, 12)
    with p.moved((0, 0, .275)): p.turn([(.012, 0), (.026, .025, 1.4), (0, .05, 1.2)], GILT, 6)
    for s in (-1, 1): p.pipe([(s * .16, 0, .13), (s * .23, 0, .15), (s * .23, 0, .20), (s * .175, 0, .185)], .010, SILVER, 3)


def round_table():
    p = Piece('round_table'); r = random.Random(7)
    n = 48
    rim = [(q[0], q[1]) for q in disc(1.0, n)]
    first = drape(p, rim, TOP, .07, 14, 3)
    inner = p.add([(x * .52, y * .52, TOP) for x, y in rim[::2]], [LINEN * (1.0 + .12 * math.sin(k * 2.1)) for k in range(n // 2)])
    for k in range(n // 2):
        a, b, c = first + 2 * k, first + (2 * k + 1), first + (2 * k + 2) % n; u, v = inner + k, inner + (k + 1) % (n // 2)
        p.tie((a, b, u)); p.tie((b, v, u)); p.tie((b, c, v))
    p.face([(x * .52, y * .52, TOP) for x, y in rim[::2]], LINEN * .95)
    star = [((.50 if k % 2 == 0 else .37) * math.cos(k / 8 * math.tau), (.50 if k % 2 == 0 else .37) * math.sin(k / 8 * math.tau)) for k in range(8)]
    p.face([(x, y, TOP + .003) for x, y in star], WINE * .9); p.face([(x * .86, y * .86, TOP + .005) for x, y in star], WINE * .65)
    for x, y, s, seed, t in ((.62, .32, .13, 1, WINE * .7), (.72, .47, .05, 2, WINE * .7), (-.42, -.68, .10, 3, STAIN), (-.15, .82, .08, 4, STAIN * .8), (-.86, .12, .06, 5, WINE * .8)): blot(p, x, y, TOP + .003, s, seed, t)
    for k in range(6):
        a = k * PI / 3
        with p.moved((.72 * math.cos(a), .72 * math.sin(a), TOP), (0, 0, math.degrees(a) + 90)): setting(p, r)
    for a, what in ((.55, 'c'), (2.65, 'c'), (4.75, 'b'), (3.75, 't'), (5.5, 'g')):
        with p.moved((.35 * math.cos(a), .35 * math.sin(a), TOP + .004)):
            if what == 'c': cloche(p, .125 if a > 1 else .14)
            elif what == 'b': bottle(p, rgb('#1d3524'))
            elif what == 't': p.mat = 'silver'; p.turn([(.05, 0, .7), (.065, .05, 1.1), (.05, .10, 1.4), (.0, .10, .4)], SILVER, 8)
            else:  # a glass that fell over
                with p.moved((.05, -.02, .04), (0, 90, 40)): p.mat = 'silver'; p.turn([(.036, -.10, .8), (.006, -.088, .9), (.006, -.01, 1.1), (.040, .025, .8), (.043, .10, 1.5)], GLASS * .75, 7)
    p.mat = 'walnut'
    return p.build(.35, .32, [((0, 0, TOP + .75), WARM, 1.0, 1.3)])


def long_table():
    """5 x 1.35 m, ten places."""
    p = Piece('long_table'); r = random.Random(11)
    n = 116; rim = around(5.0, 1.35, n)
    drape(p, rim, TOP, .07, 33, 8)
    sheet(p, -2.40, 2.40, -.675, .675, TOP, 8, 3, lambda x, y: LINEN * r.uniform(.8, 1.08))
    for s in (-1, 1): p.face([(s * 2.40, -.675, TOP), (s * 2.5, -.575, TOP), (s * 2.5, .575, TOP), (s * 2.40, .675, TOP)][::s], LINEN * .9)
    quad(p, -2.42, 2.42, -.175, .175, TOP + .003, GILT * .5); quad(p, -2.40, 2.40, -.155, .155, TOP + .005, WINE * .75)
    for x, y, s, seed, t in ((-1.55, -.33, .10, 1, WINE * .7), (-1.36, -.42, .05, 2, WINE * .7), (.45, .30, .13, 3, STAIN), (1.4, -.30, .12, 4, STAIN * .8), (2.25, .30, .10, 5, WINE * .7), (.0, -.40, .07, 6, WINE * .8), (-2.2, .40, .09, 7, STAIN)): blot(p, x, y, TOP + .003, s, seed, t)
    for k in range(5):
        for s in (-1, 1):
            with p.moved((-1.88 + k * .94, s * .47, TOP), (0, 0, 90 + s * 90)): setting(p, r)
    for x, y, what in ((0, 0, 't'), (-.62, .0, 'c'), (.66, .02, 'C'), (-1.95, .0, 'C'), (1.95, 0, 'c'), (-.33, .08, 'b'), (1.62, -.06, 'b'), (-1.60, .06, 'b')):
        with p.moved((x, y, TOP + .005)):
            if what in 'cC': cloche(p, .15 if what == 'c' else .19)
            elif what == 't': tureen(p)
            else: bottle(p, rgb('#1d3524') if x < 1 else rgb('#3a1c18'))
    p.mat = 'walnut'
    return p.build(.35, .32, [((x, 0, TOP + .75), WARM, 1.0, 1.4) for x in (-1.25, 1.25)])


def branches(p, seed=1, tone=SILVER * .95):
    """Five-branched candelabrum, 0.62 to the tip of its middle flame."""
    r = random.Random(seed); p.mat = 'silver'
    p.turn([(.115, 0, .7), (.120, .014, 1.4), (.050, .045, 1.0), (.020, .09, .8), (.036, .15, 1.4), (.016, .20, .8), (.018, .32, 1.1), (.034, .355, 1.5), (.014, .40, .9)], tone, 8)
    for k in range(4):
        a = k * PI / 2 + .4; c, s = math.cos(a), math.sin(a)
        p.pipe([(x * c, x * s, z) for x, z in ((.01, .30), (.10, .25), (.18, .28), (.205, .37))], .011, tone, 3)
        p.pipe([(x * c, x * s, z) for x, z in ((.10, .25), (.14, .33), (.08, .35))], .007, tone * 1.2, 3)
        candle(p, .205 * c, .205 * s, .38, r.uniform(.06, .15), 1.15, tone * 1.1)
    candle(p, 0, 0, .41, .11, 1.15, tone * 1.1)


def candelabrum():
    p = Piece('candelabrum'); branches(p)
    return p.build(.2, .4)


def pedestal():
    """A turned stand, 1.2 m, for a candelabrum."""
    p = Piece('pedestal')
    p.sweep(rect(.44, .44), [(0, 0), (0, .10), (-.03, .13, 1.4), (-.06, .14)], WOOD, cap=1.1)
    p.turn([(.15, .14), (.16, .18, 1.4), (.10, .24), (.13, .36, 1.2), (.075, .52), (.085, .80), (.06, .92), (.12, 1.04, 1.3), (.19, 1.10, 1.4), (.20, 1.16, 1.5), (.17, 1.20, 1.3), (0, 1.20, 1.2)], WOOD * 1.1, 10)
    return p.build(.3, .3)


def tiers():
    """A three-tiered stand for the middle of a round table. The upper part, node "turn", goes round by itself."""
    b = Piece('tiers'); b.mat = 'silver'
    b.turn([(.10, 0, .7), (.105, .015, 1.4), (.04, .05, 1), (.02, .10, .8), (.03, .20, 1.3), (.016, .30, 1), (.035, .335, 1.4), (0, .34)], SILVER, 8)
    p = Piece('tiers_turn'); p.mat = 'silver'
    p.turn([(.02, .0), (.014, .02), (.014, .56), (.03, .58, 1.4), (.012, .61), (.03, .64, 1.5), (0, .68, 1.3)], GILT, 6)
    r = random.Random(5)
    for z, size, k_ in ((.02, .40, 8), (.24, .28, 6), (.43, .18, 4)):
        p.turn([(size * .5, z - .015, .5), (size, z + .012, 1.0), (size * .97, z + .022, 1.6), (size * .8, z + .006, .8), (0, z + .006, .9)], SILVER, 14)
        for k in range(k_):
            a = (k + .5 * (z > .3)) / k_ * math.tau
            with p.moved((size * .72 * math.cos(a), size * .72 * math.sin(a), z + .008)):
                if k % 2: p.turn([(.032, 0, .8), (.036, .02, 1.2), (.030, .04, 1), (.0, .058, 1.3)], (WINE * 1.3, STAIN * 1.1, IVORY)[r.randrange(3)], 6)
                else: p.turn([(.018, 0, .7), (.005, .01), (.026, .05, .9), (.028, .09, 1.5)], GLASS * .8, 6); p.face(disc(.025, 6, z=.066), WINE * .7, False)
    return b.build(.2, .35), p.build(.2, .35)


# ---------------------------------------------------------------- the high table
def stage():
    """12.6 m of low stage with the high table: one place laid, at a chair made for something four metres tall. Back to a wall."""
    p = Piece('stage'); r = random.Random(3); rng.seed(33)
    X, Y, Z = 6.3, 3.7, .36
    p.sweep([(-X, -F), (-X, -Y), (X, -Y), (X, -F)], [(0, 0), (0, .06), (-.02, .07, .8), (-.02, .27, .8), (.02, .29, 1.4), (.03, .33, 1.6), (.02, Z, 1.4), (-.10, Z + .002, 1.3)], WOOD, False)
    with p.wall((0, -Y + .02, 0)):
        for k in range(9): p.sweep(rect(1.22, .15, -5.6 + k * 1.4, .17), [(0, 0), (-.012, .015, 1.5), (-.03, .004, .7)], GILT * .7, cap=.6)
    sheet(p, -X + .1, X - .1, -Y + .1, -F, Z + .002, 8, 3, lambda x, y: WINE * r.uniform(.5, .85))
    # The table.
    top, cy, w, d = 1.24, -2.92, 9.4, .96
    path = [(-w / 2, cy + d / 2 - .001)] + [(-w / 2, cy + d / 2 - d * k / 4) for k in range(1, 4)] + [(-w / 2 + w * k / 92, cy - d / 2) for k in range(93)] + [(w / 2, cy - d / 2 + d * k / 4) for k in range(1, 5)]
    drape(p, path, top, Z + .03, 29, 5, .06, .08, False)
    sheet(p, -w / 2, w / 2, cy - d / 2, cy + d / 2, top, 12, 2, lambda x, y: LINEN * r.uniform(.75, 1.05))
    quad(p, -w / 2 + .05, w / 2 - .05, cy - .20, cy + .20, top + .003, GILT * .5); quad(p, -w / 2 + .07, w / 2 - .07, cy - .17, cy + .17, top + .005, WINE * .7)
    for x, s, seed in ((-2.6, .20, 1), (1.7, .16, 2), (3.4, .24, 3), (.75, .12, 4)): blot(p, x, cy - .25, top + .004, s, seed, WINE * .6 if seed % 2 else STAIN)
    for k in range(6):  # garlands along the front
        a, b = -4.5 + k * 1.5, -3.0 + k * 1.5
        p.pipe([(a + (b - a) * t, cy - d / 2 - .10 - .05 * math.sin(t * PI), top - .06 - .30 * 4 * t * (1 - t)) for t in (j / 6 for j in range(7))], lambda t: .022 + .030 * math.sin(t * PI), rgb('#3f3a20') * 1.3, 4)
        with p.moved((a, cy - d / 2 - .10, top - .05)): p.turn([(0, -.10), (.055, -.03, 1.3), (.05, .03, 1.5), (0, .06)], WINE * 1.2, 6)
    # The one place.
    with scaled(p, 2.5, (0, cy - .02, top + .006), 0): pass
    with scaled(p, 2.45, (0, cy + .06, top + .006), 180): setting(p, r)
    p.mat = 'walnut'
    door = math.degrees(math.atan2(-(12 + cy), 16)) + 90  # the stage stands turned by -90 degrees, 12 m to the right and 16 m in
    with scaled(p, 2.5, (0, cy + .06, top + .03), door): shroud(p)
    for x, s in ((-1.75, .42), (1.65, .34), (3.0, .26)):
        with p.moved((x, cy, top + .006)): cloche(p, s, SILVER, 16)
    for x in (-3.3, 4.1):
        with scaled(p, 1.7, (x, cy, top + .006)): branches(p, 4)
    p.mat = 'walnut'
    # The chair.
    with p.moved((0, -1.42, Z)):
        for x in (-.80, .80):
            with p.moved((x, -.62, 0)): p.turn([(.08, 0), (.13, .08, 1.3), (.07, .20), (.11, .55), (.14, .85, 1.3), (.08, .98), (.12, 1.06, 1.3)], WOOD, 8)
            p.box((.17, .17, 4.55), (x * 1.09, .55, 2.275), WOOD, 'DB')
            with p.moved((x * 1.09, .55, 4.55)): p.turn([(.14, 0, 1.2), (.14, .05, 1.5), (.06, .10), (.12, .22, 1.3), (.07, .36), (.035, .50, 1.2), (0, .74, 1.4)], GILT * .8, 8)
            s = x * 1.085  # broad arms that end in scrolls, on turned posts
            p.box((.20, 1.16, .11), (s, -.06, 2.20), WOOD * 1.1, 'B'); p.box((.15, .80, .05), (s, .06, 2.28), WINE, 'D')
            with p.moved((s - .125, -.66, 2.17), (0, 90, 0)): p.turn([(0, 0, 1.3), (.05, 0, .6), (.15, .0, 1.4), (.15, .25), (.05, .25, .6), (0, .25, 1.3)], WOOD * 1.2, 12)
            with p.moved((s, -.58, 1.18)): p.turn([(.08, 0), (.10, .08, 1.4), (.05, .20), (.11, .46, 1.2), (.05, .74), (.09, .84, 1.4)], WOOD, 8)
        p.sweep(rect(1.86, 1.42, 0, -.02), [(-.06, 1.02, .6), (0, 1.05), (0, 1.20, 1.2), (-.05, 1.23, 1.5)], WOOD)
        p.sweep(rect(1.72, 1.28, 0, -.02), [(0, 1.22), (.03, 1.32, 1.2), (-.05, 1.42, 1.3), (-.30, 1.45, 1.1), (-.55, 1.39, .7)], WINE, cap=.6)
        with p.wall((0, .52, 0)):
            q = arch(1.62, 3.10, 0, 1.40, 10, .75)
            p.sweep(q, [(.16, -.05), (.16, .08, 1.1), (.08, .14, 1.6), (.0, .09, 1.0), (-.05, .02, .7)], WOOD)
            p.face([(a, b, .03) for a, b in arch(1.54, 3.02, 0, 1.44, 10, .72)], [WINE * (1.0 if b > 2.6 else .55) for a, b in arch(1.54, 3.02, 0, 1.44, 10, .72)])
            for j in range(6):
                for x in ((-.45, 0, .45) if j % 2 else (-.225, .225)): p.face([(x - .035, 1.75 + j * .42, .036), (x, 1.715 + j * .42, .036), (x + .035, 1.75 + j * .42, .036), (x, 1.785 + j * .42, .036)], GILT, False)
            with p.moved((0, 0, .08)): keyhole(p, 0, 4.72, 1.75)
            p.face([(a, b, -.05) for a, b in reversed(q)], DARK)
    return p.build(.5, .28, [((x, cy, 2.3), WARM, 1.0, 2.2) for x in (-3.3, 4.1)] + [((.4, -3.1, 2.6), WARM, .5, 3.0)])


# ---------------------------------------------------------------- chandeliers
def lustre(p, R, arms, z, up, seed, fine=5):
    """Arms, candles, crystal swags and drops round a stem; `z` is the height of the arms' cups, `up` the crown above."""
    r = random.Random(seed); ends = []
    for k in range(arms):
        a = k / arms * math.tau; c, s = math.cos(a), math.sin(a)
        path = [(R * f * c, R * f * s, z + h * R) for f, h in ((.05, -.10), (.28, -.26), (.62, -.24), (.90, -.14), (1.0, -.02))]
        p.pipe(path, lambda t: .030 * R ** .5 * (1 - .45 * t), GILT, 4)
        candle(p, R * c, R * s, z, r.uniform(.12, .2), 1.6, GILT * 1.1); ends.append((R * c, R * s, z - .03))
        drop(p, R * c, R * s, z - .04, .028, .14); drop(p, R * .62 * c, R * .62 * s, z - .27 * R, .032, .17)
        p.pipe([(.14 * R * c, .14 * R * s, up), (.40 * R * c, .40 * R * s, up + (z - up) * .72), (.74 * R * c, .74 * R * s, up + (z - up) * 1.02), (R * c, R * s, z)], .011, CRYSTAL, 3)
    for (a, b, c), (d, e, f) in zip(ends, ends[1:] + ends[:1]):
        p.pipe([(a + (d - a) * t, b + (e - b) * t, c - .16 * R ** .5 * 4 * t * (1 - t)) for t in (0, .25, .5, .75, 1)], .010, CRYSTAL, 3)
        drop(p, (a + d) / 2, (b + e) / 2, c - .16 * R ** .5, .026, .13)


def great_chandelier():
    """Two tiers, 3.4 m across, 3 m down from the beams."""
    p = Piece('great_chandelier'); p.mat = 'silver'
    p.turn([(.10, -.16, 1.3), (.30, -.08, .8), (.46, -.05, 1.3), (.50, 0, 1.2)], GILT, 14)
    links(p, 0, 0, -.12, -.85, GILT, .06, .2)
    p.turn([(0, -2.95, .8), (.06, -2.88, 1.4), (.03, -2.80), (.16, -2.66, 1.2), (.24, -2.50, 1.5), (.10, -2.36), (.07, -2.20), (.15, -2.02, 1.4), (.07, -1.86), (.055, -1.50), (.13, -1.36, 1.4), (.06, -1.24), (.05, -1.02), (.24, -.96, 1.4), (.20, -.90, 1.5), (.04, -.84)], GILT, 10)
    lustre(p, 1.62, 12, -2.20, -.95, 3); lustre(p, .86, 6, -1.42, -.93, 8)
    for k in range(10):
        a = k / 10 * math.tau; c, s = math.cos(a), math.sin(a)
        p.pipe([(.62 * c, .62 * s, -2.56), (.42 * c, .42 * s, -2.80), (.05 * c, .05 * s, -2.86)], .010, CRYSTAL, 3); drop(p, .42 * c, .42 * s, -2.80, .025, .12)
    drop(p, 0, 0, -2.93, .07, .26)
    return p.build(.3, .6, [((0, 0, -1.9), WARM, .35, 3.2), ((0, 0, -3.6), WARM, .35, 3.0)])


def low_chandelier():
    """A smaller one, let down on a single chain. The chain and all below it are node "sway"."""
    b = Piece('low_chandelier'); b.mat = 'silver'
    b.turn([(.03, -.12, 1.2), (.07, -.09, .8), (.17, -.03, 1.4), (.18, 0)], GILT, 10)
    p = Piece('low_sway'); p.mat = 'silver'
    links(p, 0, 0, 0, -3.28, GILT * .9, .04, .17)
    with p.moved((0, 0, -3.28), (3, 4, 0)):
        p.turn([(0, -1.0, .8), (.045, -.94, 1.4), (.02, -.88), (.12, -.76, 1.3), (.05, -.64), (.04, -.50), (.09, -.38, 1.4), (.03, -.28), (.03, -.12), (.13, -.08, 1.4), (.10, -.03, 1.4), (.02, 0)], GILT, 8)
        lustre(p, .80, 8, -.60, -.08, 5)
        drop(p, 0, 0, -.98, .045, .16)
    return b.build(.3, .45), p.build(.3, .6, [((0, 0, -3.7), WARM, .35, 2.0), ((0, 0, -4.7), WARM, .35, 2.0)])


# ---------------------------------------------------------------- service, piano, chairs
def service():
    """The serving side: dumb waiter, mirrored sideboard and carving trolley, 6.4 m. Back to a wall."""
    p = Piece('service'); r = random.Random(9)
    B = F + .10
    # Sideboard, 3.5 wide.
    with p.moved((.2, 0, 0)):
        p.sweep([(-1.75, -B), (-1.75, -.92), (1.75, -.92), (1.75, -B)], [(0, .0), (0, .12), (-.03, .15, 1.4), (-.03, .88), (.0, .91, .8), (.03, .95, 1.5), (.03, .99, 1.5), (0, 1.0, 1.3)], WOOD, False)
        p.face([(-1.75, -.92, 1.0), (1.75, -.92, 1.0), (1.75, -B, 1.0), (-1.75, -B, 1.0)], EDGE * .8)
        with p.wall((0, -.89, 0)):
            for k in range(4):
                x = -1.29 + k * .86
                p.sweep(rect(.74, .16, x, .80), [(0, 0), (-.012, .02, 1.4), (-.03, .015, 1.0)], WOOD, cap=1.1)
                if k in (0, 3): p.sweep(arch(.70, .54, x, .18, 6, .16), [(0, 0), (0, .02, 1.4), (-.035, .02, 1.3), (-.05, .004, .7), (-.09, .02, 1.2)], WOOD, cap=1.15)
                else: p.sweep(rect(.70, .52, x, .44), [(0, 0), (0, .02, 1.4), (-.035, .02, 1.3), (-.05, .004, .7), (-.09, .02, 1.2)], WOOD, cap=1.15)
                p.mat = 'silver'; p.box((.12, .02, .03), (x, .80, .035), GILT, 'D'); p.box((.02, .08, .03), (x + (.27 if k % 2 == 0 else -.27), .46, .03), GILT, 'D'); p.mat = 'walnut'
        with p.wall((0, -B, 0)):
            p.sweep([(-1.68, 1.0), (1.68, 1.0), (1.68, 2.2), (1.2, 2.32), (.7, 2.62), (0, 2.74), (-.7, 2.62), (-1.2, 2.32), (-1.68, 2.2)], [(0, 0), (0, .07, 1.2), (-.06, .09, 1.6), (-.12, .03, .8)], WOOD)
            p.mat = 'silver'; q = [(-1.56, 1.1), (1.56, 1.1), (1.56, 2.09), (1.16, 2.2), (.66, 2.5), (0, 2.61), (-.66, 2.5), (-1.16, 2.2), (-1.56, 2.09)]
            p.face([(a, b, .028) for a, b in q], [np.array([.11, .08, .055])] * 2 + [np.array([.05, .06, .07])] * 7, False); p.mat = 'walnut'
            for x in (-.02,): keyhole(p, 0, 2.86, .8)
            for x in (-1.2, 1.2): p.box((.62, .04, .20), (x, 1.72, .13), EDGE, 'D')
        for x, z, k in ((-1.4, 1.74, 0), (-1.2, 1.74, 1), (-1.0, 1.74, 2), (1.05, 1.74, 1), (1.3, 1.74, 0)):  # decanters
            p.mat = 'silver'
            with p.moved((x, -B - .13, z)): p.turn([(.055, 0), (.065, .05, 1.2), (.045, .12), (.015, .17), (.022, .21, 1.4), (.030, .235, 1.4), (0, .27, 1.5)], (rgb('#5e2a14'), GLASS * .7, WINE * .8)[k], 7)
        for k in range(7):
            with p.moved((1.46 + r.uniform(-.006, .006), -.60, 1.0 + k * .018)): p.turn([(.10, 0, .7), (.14, .016, 1.3)], CHINA, 10)
        with p.moved((1.46, -.60, 1.0 + 7 * .018)): p.turn([(.10, -.01, .8), (0, -.01, 1)], CHINA, 10)
        with p.moved((-1.35, -.62, 1.0)): cloche(p, .20)
        p.mat = 'walnut'
    # Dumb waiter: a tall case, its shutter half up, something delivered.
    with p.moved((-2.55, 0, 0)):
        y0, y1, D = 1.0, 1.95, .92
        for x in (-.62, .62): p.box((.12, D - B, 3.0), (x, -(B + D) / 2, 1.5), WOOD, 'BD')
        p.box((1.12, D - B - .02, y0), (0, -(B + D) / 2 + .01, y0 / 2), WOOD, 'BDLR'); p.box((1.12, D - B - .02, 3.0 - 2.25), (0, -(B + D) / 2 + .01, (3.0 + 2.25) / 2), WOOD, 'BTLR')
        p.sweep([(-.68, -B), (-.68, -D), (.68, -D), (.68, -B)], [(0, 2.94, .7), (.04, 2.98, 1.3), (.04, 3.08), (.09, 3.13, 1.5), (.09, 3.18, 1.5), (-.02, 3.22, 1.2)], WOOD, False)
        p.face([(-.70, -D, 3.2), (.70, -D, 3.2), (.70, -B, 3.2), (-.70, -B, 3.2)], WOOD * .6)
        quad_ = np.array([.030, .020, .015])
        with p.wall((0, -B - .02, 0)): quad(p, -.56, .56, y0, 2.3, 0, quad_, False)
        for s in (-1, 1): p.face([(s * .559, -D, y0), (s * .559, -B, y0), (s * .559, -B, 2.3), (s * .559, -D, 2.3)][::-s], [DARK * .8, quad_, quad_, DARK * .8], False)
        with p.wall((0, -D + .05, 0)):
            for k in range(5): p.box((1.12, .085, .03), (0, 1.80 + k * .098, .0), EDGE * (.7 + .08 * k), 'DLR')
            p.box((.24, .03, .05), (0, 1.79, .03), GILT, 'D')
        with p.wall((0, -D, 0)):
            p.sweep(rect(.98, .70, 0, .52), [(0, 0), (-.02, .025, 1.5), (-.05, .004, .7), (-.09, .02, 1.25)], WOOD, cap=1.15)
            p.sweep(rect(.98, .46, 0, 2.62), [(0, 0), (-.02, .025, 1.5), (-.05, .004, .7), (-.09, .02, 1.25)], WOOD, cap=1.15)
            p.box((1.24, .06, .08), (0, y0 - .01, .04), EDGE, 'D')
            p.mat = 'silver'
            with p.moved((0, 2.62, .02)): p.turn([(.10, 0), (.10, .02, 1.3), (.07, .05, 1.3), (0, .07, 1.5)], GILT, 9)  # call bell
            for y in (2.52, 2.62, 2.72): p.face(disc(.02, 6, .30, y, .024), CHINA, False); p.face(disc(.02, 6, -.30, y, .024), CHINA, False)
        p.box((1.06, D - B - .1, .03), (0, -(B + D) / 2, y0 + .02), SILVER * .7, 'D')
        for x in (-.46, .46): p.pipe([(x, -.55, y0 + .03), (x, -.55, 2.3)], .014, LINEN * .6, 4)
        with p.moved((.16, -.64, y0 + .036)): cloche(p, .17)
        p.mat = 'walnut'
    # Carving trolley.
    with p.moved((2.85, -.86, 0)):
        for x in (-.46, .46):
            for y in (-.20, .20): p.box((.05, .05, .74), (x, y, .52), WOOD, 'TD')
        for z, h in ((.30, .04), (.86, .07)): p.box((1.08, .56, h), (0, 0, z), WOOD * 1.1, '')
        p.mat = 'silver'
        for x in (-.46, .46):
            for y in (-.20, .20):
                with p.moved((x, y - .015, .075), (-90, 0, 0)): p.turn([(0, 0), (.03, 0, 1.4), (.045, .002, .4), (.075, 0, 1.1), (.075, .03, .8), (0, .03)], DULL, 9)
        p.pipe([(.54, -.22, .86), (.70, -.22, .96), (.70, .22, .96), (.54, .22, .86)], .018, GILT, 5)
        with p.moved((0, 0, .895)): cloche(p, .23, SILVER, 16)
        for x, t in ((-.44, .05), (.42, -.06)): p.face([(x - .012, -.24, .905), (x + .012, -.24, .905), (x + .018 + t, .12, .905), (x - .006 + t, .16, .905)], SILVER * 1.2, False)
        with p.moved((-.22, 0, .32)): cloche(p, .17)
        with p.moved((.22, .02, .32)): tureen(p)
        p.mat = 'walnut'
    return p.build(.35, .28, [((.2, -1.0, 1.7), WARM, 1.0, 2.4), ((-2.5, -1.3, 1.7), WARM, .6, 1.6)])


BODY = [(-.76, -.62), (.76, -.62), (.76, .02), (.72, .28), (.56, .50), (.32, .66), (.14, .86), (.04, 1.10), (-.10, 1.27), (-.32, 1.36), (-.56, 1.32), (-.72, 1.18), (-.76, .95)]
TICK = (.52, -.47, .985)


def piano():
    """Grand piano, lid up, with its stool. The rod of the metronome on it is node "tick"."""
    p = Piece('piano'); ebony = rgb('#1c1512') * 1.25
    p.sweep(BODY, [(-.06, .56, .5), (0, .59), (0, .90, 1.2), (-.015, .92, 2.2), (-.05, .92, 1.6), (-.055, .80, .5)], ebony, cap=False)
    p.face([(x * .93, y * .955 + .02, .80) for x, y in BODY], GILT * .55); p.face([(x, y, .57) for x, y in reversed(BODY)], ebony * .5)
    for k in range(15): x = -.62 + k * .088; e = min(1.18, .22 + 1.0 * ((14 - k) / 14) ** .75); p.face([(x, -.28, .822), (x + .010, -.28, .822), (x + .010 - .10 * (e + .28), e, .822), (x - .10 * (e + .28), e, .822)], CHINA * .8, False)
    p.pipe([(-.66, -.18, .82), (-.15, .10, .84), (.55, .0, .82)], .028, GILT, 4); p.pipe([(-.15, .10, .84), (-.45, 1.12, .82)], .026, GILT, 4)
    # Keyboard.
    p.box((1.52, .42, .10), (0, -.83, .61), ebony, ''); [p.box((.09, .42, .20), (s * .715, -.83, .75), ebony, 'D') for s in (-1, 1)]
    p.face([(-.67, -.70, .70), (.67, -.70, .70), (.67, -.62, .90), (-.67, -.62, .90)], ebony * 1.6); p.box((1.52, .30, .035), (0, -.47, .935), ebony * 1.2, '')
    for k in range(28): x = -.668 + k * .0477; quad(p, x, x + .0445, -1.0, -.70, .685, CHINA * (1.0 if k % 5 else .75), False)
    p.face([(-.668, -1.0, .66), (.668, -1.0, .66), (.668, -1.0, .685), (-.668, -1.0, .685)], CHINA * .6, False)
    for k in range(27):
        if k % 7 not in (2, 6): x = -.668 + (k + 1) * .0477; p.box((.024, .18, .018), (x, -.79, .694), BLACK, 'BD', False)
    # Music desk with a blank, curling page.
    with p.moved((-.05, -.40, .95), (72, 0, 0)):
        p.plate([(-.36, 0), (.36, 0), (.36, .20), (.22, .27), (0, .30), (-.22, .27), (-.36, .20)], .02, ebony * 1.5, True)
        for s in (-1, 1): p.face([(0, .01, .026), (s * .20, .01, .034), (s * .21, .25, .045), (0, .25, .028)][::s], [CHINA * .5, CHINA, CHINA * 1.1, CHINA * .5], False)
    # Lid on its prop.
    with p.moved((-.76, 0, .925), (0, -44, 0)): p.plate([(x + .76, y) for x, y in BODY[2:]] + [(0, -.30), (1.52, -.30)], .03, ebony * 1.3, True)
    p.pipe([(.60, -.05, .90), (.36, .10, 1.98)], .014, GILT, 5)
    for x, y in ((-.62, -.55), (.62, -.55), (-.40, 1.05)):
        with p.moved((x, y, 0)): p.turn([(.035, 0, 1.6), (.045, .05, 1.2), (.05, .12, 1.4), (.045, .18), (.08, .44), (.095, .52, 1.4), (.06, .56)], ebony, 7)
    for s in (-1, 1): p.pipe([(s * .06, -.38, .56), (s * .10, -.38, .30), (s * .05, -.38, .13)], .016, ebony * 1.4, 4)
    p.box((.24, .10, .05), (0, -.38, .12), ebony); [p.box((.04, .14, .015), (x, -.48, .10), GILT, 'B') for x in (-.05, .05)]
    # Stool.
    with p.moved((.06, -1.52, 0)):
        for x in (-.24, .24):
            for y in (-.13, .13):
                with p.moved((x, y, 0)): p.turn([(.02, 0), (.03, .08, 1.3), (.018, .16), (.032, .38, 1.2)], ebony * 1.2, 5)
        p.sweep(rect(.62, .40), [(-.03, .36, .6), (0, .38), (0, .42, 1.4), (-.02, .44, 1.2), (-.02, .47, 1.2), (-.08, .50, 1.3)], WINE, cap=1.2)
    x, y, z = TICK
    with p.moved((x, y, z - .032)):  # metronome
        p.sweep(rect(.15, .15), [(0, 0), (0, .03, 1.4), (-.01, .035, 1.2), (-.05, .24, 1.0), (-.055, .26, 1.4)], WOOD * 1.3, cap=1.2)
        p.face([(-.045, -.070, .045), (.045, -.070, .045), (.022, -.034, .215), (-.022, -.034, .215)], CHINA * .8, False)
    a = Piece('piano_tick')
    with a.wall((0, 0, 0)):
        for f in ((lambda q: q), (lambda q: [(u, v, -.004) for u, v, _ in reversed(q)])):
            a.face(f([(-.005, 0, 0), (.005, 0, 0), (.004, .27, 0), (-.004, .27, 0)]), GILT * 1.2, False); a.face(f([(-.018, .17, .002), (.018, .17, .002), (.012, .21, .002), (-.012, .21, .002)]), GILT * 1.5, False)
    return p.build(.4, .35, [((.9, .2, 1.9), WARM, .5, 2.0)]), a.build(.1, 1)


def chairs():
    """The library's chair, and the same one lying on its back."""
    a = lib.chair()
    mesh = a.data.copy(); mesh.name = 'chair_fallen'
    mesh.transform(Matrix.Rotation(math.radians(24), 4, 'Z') @ Matrix.Translation((0, -.55, .30)) @ Matrix.Rotation(math.radians(-93), 4, 'X'))
    low = min(v.co.z for v in mesh.vertices); mesh.transform(Matrix.Translation((0, 0, .008 - low)))
    b = bpy.data.objects.new('chair_fallen', mesh); bpy.context.scene.collection.objects.link(b)
    return a, b


def litter():
    """What fell: a broken plate, a bottle, spilt wine, a napkin that came undone, petals."""
    p = Piece('litter'); r = random.Random(2)
    blot(p, .15, .10, .030, .26, 1, WINE * .35, 11); blot(p, .42, .28, .030, .07, 2, WINE * .35)
    with p.moved((-.10, .16, .046), (0, 90, 35)): p.turn([(0, -.16), (.040, -.16, 1.2), (.041, .03, 1.1), (.015, .09, 1.3), (.015, .16, 1), (0, .16, .5)], rgb('#1d3524'), 7)
    for k in range(6):
        a = r.uniform(0, 6.28); x, y, s = -.42 + r.uniform(-.2, .2), -.25 + r.uniform(-.18, .18), r.uniform(.05, .10)
        p.face([(x + s * math.cos(a + t), y + s * math.sin(a + t), .030 + .02 * (i % 2)) for i, t in enumerate((0, 1.6, 2.4, 4.0))], CHINA * r.uniform(.7, 1.1), False)
    first = p.add([(.45 + .13 * i + .04 * math.sin(j * 2 + i), -.38 + .12 * j + .03 * math.cos(i * 3), .032 + .035 * ((i * 2 + j * 3) % 3) * (0 < i < 3 or 0 < j < 3)) for j in range(4) for i in range(4)], [LINEN * r.uniform(.7, 1.15) for _ in range(16)], False)
    for j in range(3):
        for i in range(3): a = first + j * 4 + i; p.tie((a, a + 1, a + 5)); p.tie((a, a + 5, a + 4))
    for k in range(9): x, y, a = r.uniform(-.7, .8), r.uniform(-.5, .6), r.uniform(0, 6); p.face([(x + .028 * math.cos(a), y + .028 * math.sin(a), .029), (x + .02 * math.cos(a + 2), y + .02 * math.sin(a + 2), .034), (x + .02 * math.cos(a + 4), y + .02 * math.sin(a + 4), .034)], WINE * 1.1, False)
    return p.build(.1, .8)


# ---------------------------------------------------------------- the plan
FOOT = {'stage': [(-6.32, 6.32, .36, 3.74)], 'service': [(-1.57, 1.97, .36, .96), (-3.26, -1.86, .36, 1.02), (2.29, 3.58, .50, 1.17)], 'piano': [(-.20, .20, -.20, .20)], 'long_table': [(-2.56, 2.56, -.74, .74)],
        'round_table': [(-1.02, 1.02, -.45, .45), (-.62, .62, .45, .86), (-.62, .62, -.86, -.45)], 'chair': [(-.27, .27, -.27, .27)], 'chair_fallen': [(-.34, .34, -.34, .34)], 'pedestal': [(-.23, .23, -.23, .23)]}
ROUND = [(-7.2, 7.0, 10), (6.8, 5.0, 40), (-4.0, 14.6, 25), (4.0, 14.6, -8), (-6.6, 20.8, 50), (5.4, 26.2, 18)]
LONG = [(0, 8.6, 0), (0, 21.2, 90)]


def plan():
    placed, solid, moving, r = [], [], [], random.Random(24)

    def put(piece, x, d, turn=0, y=0.0, extra=None, block=True):
        a = math.radians(turn)
        spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5)}
        (moving if extra else placed).append({**spot, **(extra or {})})
        for x0, x1, z0, z1 in FOOT.get(piece, []) if block else []:
            if piece in ('round_table', 'chair', 'chair_fallen'): a = 0  # nearly as deep as wide: the blocks stay square to the room
            if piece == 'piano':  # its slanting body in slices, then the stool
                ring = [of(x, d, turn, u, v) for u, v in [(-.76, -1.04), (.76, -1.04)] + BODY[1:]]
                edge = [Vector(p).lerp(Vector(q), k / 20) for p, q in zip(ring, ring[1:] + ring[:1]) for k in range(20)]
                low, high = min(q.y for q in edge), max(q.y for q in edge)
                for k in range(4):
                    d0, d1 = low + (high - low) * k / 4, low + (high - low) * (k + 1) / 4; xs = [q.x for q in edge if d0 - .02 <= q.y <= d1 + .02]
                    solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
                sx, sd = of(x, d, turn, .06, -1.80); spots = [(sx + u, -sd + v) for u in (x0, x1) for v in (z0, z1)]
            else: spots = [(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)]
            xs, zs = zip(*spots)
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def of(x, d, turn, u, v):  # a point of a turned piece, v = away from its front
        a = math.radians(turn); return x + u * math.cos(a) - v * math.sin(a), d + u * math.sin(a) + v * math.cos(a)

    def napkin_at(x, d, y): put('napkin', x, d, math.degrees(math.atan2(-x, d)), y)

    # Shell.
    for k, kind in enumerate(('panel', 'window', 'window', 'panel', 'window', 'window', 'window', 'panel')):
        piece = 'window' if kind == 'window' else 'wall_panel'
        put(piece, -12, 2 + 4 * k, 90)
        if kind == 'window': put('moonpool', -12, 2 + 4 * k, 90)
    for k, kind in enumerate(('panel', 'panel', 'mirror', 'mirror', 'mirror', 'mirror', 'panel', 'panel')): put('wall_' + kind, 12, 2 + 4 * k, -90)
    for x, a, b in ((-10, 'mirror', 'mirror'), (-6, 'panel', 'mirror'), (6, 'panel', 'panel'), (10, 'mirror', 'mirror')): put('wall_' + a, x, 0, 180); put('wall_' + b, x, 32, 0)
    put('doorwall', 0, 0, 180); put('doorwall', 0, 32, 0)
    for d in range(4, 32, 4): put('pilaster', -12, d, 90); put('pilaster', 12, d, -90)
    for x in (-8, -4, 4, 8): put('pilaster', x, 0, 180); put('pilaster', x, 32, 0)
    for i in range(6):
        for j in range(8): put('ceiling', -10 + 4 * i, 2 + 4 * j, 0, BEAM); put('floor', -10 + 4 * i, 2 + 4 * j, 90 * r.randrange(4))
    T = .36
    solid += [{'minX': -12, 'maxX': -12 + T, 'minZ': -L, 'maxZ': 0}, {'minX': 12 - T, 'maxX': 12, 'minZ': -L, 'maxZ': 0}]
    for s in (-1, 1):
        for z0, z1 in ((-T, 0), (-L, -L + T)): a, b = sorted((s * 1.62, s * (12 - T))); solid.append({'minX': a, 'maxX': b, 'minZ': z0, 'maxZ': z1})
    for d in (3.1, 14.6, 28.7): put('rug', 0, d)
    # Tables, chairs all pushed back by the same half metre, a figure on every plate.
    fallen = {(0, 2), (2, 4), (4, 1), ('b', 3)} | {('a', k) for k in range(5)}  # those with their backs to the door jumped up
    def seat(key, x, d, ux, ud):
        if key in fallen: put('chair_fallen', x + ux * .16, d + ud * .16, math.degrees(math.atan2(-ux, ud))); return
        put('chair', x, d, math.degrees(math.atan2(-ux, ud)) + r.uniform(-7, 7))
    for i, (x, d, turn) in enumerate(ROUND):
        put('round_table', x, d, turn)
        if i != 3: put('candelabrum', x, d, turn + 20, TOP + .005)
        for k in range(6):
            a = k * PI / 3
            u, v = of(x, d, turn, .72 * math.cos(a), .72 * math.sin(a)); napkin_at(u, v, TOP + .008)
            u, v = of(x, d, turn, 1.52 * math.cos(a), 1.52 * math.sin(a)); n = Vector((u - x, v - d)).normalized(); seat((i, k), u, v, n.x, n.y)
    for name, (x, d, turn) in zip('ab', LONG):
        put('long_table', x, d, turn)
        for u in (-1.27, 1.29): put('candelabrum', *of(x, d, turn, u, 0), turn + 40 * u, TOP + .005)
        for k in range(5):
            for s in (-1, 1):
                u = -1.88 + k * .94
                napkin_at(*of(x, d, turn, u, s * .47), TOP + .008)
                c = of(x, d, turn, u, s * 1.24); q = of(0, 0, turn, 0, s); seat((name, k + 5 * (s > 0)), *c, *q)
    # The high table, the serving side, the piano.
    put('stage', 12, 16, -90); put('service', 12, 27, -90)
    for k in range(10): napkin_at(12 - (.56 if k % 2 else .74), 25.72 + k * .175, 1.004)
    napkin_at(12 - .62, 27 + 2.55 + .24, 1.04); put('candelabrum', 11.36, 27.72, 15, 1.004)
    put('piano', -8.75, 28.7, -35, 0, {'node': 'tick', 'axis': 'z', 'speed': 3.1, 'swing': .42})
    napkin_at(*of(-8.75, 28.7, -35, .06, -1.52), .505)
    put('chair', 6.1, 19.3, 90 + 8); napkin_at(6.1, 19.3, .507)  # one guest was made to sit before the high table
    for x, d, y in ((-2.45, 31.25, 0), (2.45, 31.25, 0), (-2.45, .75, 0), (2.45, .75, 0), (9.6, 10.4, .36), (9.6, 21.6, .36)): put('pedestal', x, d, 0, y, block=y == 0); put('candelabrum', x, d, 30 * x, y + 1.205)
    # Overhead and by themselves.
    put('great_chandelier', 0, 16, 0, BEAM)
    put('low_chandelier', -4.0, 14.6, 0, BEAM, {'node': 'sway', 'axis': 'z', 'speed': .9, 'swing': .045})
    put('tiers', 4.0, 14.6, 0, TOP + .005, {'node': 'turn', 'axis': 'y', 'speed': .3})
    for x, d, turn in ((2.9, 17.9, 40), (-2.6, 11.9, 200), (3.4, 23.6, 120), (-9.6, 9.9, 300), (7.2, 8.4, 75)): put('litter', x, d, turn)

    back = T + .65
    wardrobes = [{'x': -12 + back, 'z': -14.0, 'rotY': 1.5708}, {'x': 12 - back, 'z': -6.0, 'rotY': -1.5708}, {'x': 6.0, 'z': -L + back, 'rotY': 0.0}]
    dressers = [{'x': -6.0, 'z': -(T + .53), 'rotY': 3.14159}, {'x': -12 + .5 + .53, 'z': -22.0, 'rotY': 1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q, **({'spark': True} if sp else {})} for x, d, y, c, i, q, sp in (
        (0, 16, 3.45, '#ffb866', 1.5, 18, 0), (-4.0, 14.6, 2.15, '#ffa550', .9, 9, 1), (0, 7.6, 2.2, '#ffa550', 1.15, 12, 0), (0, 21.6, 2.2, '#ffa550', 1.0, 11, 0),
        (8.0, 16.6, 3.0, '#ff9a48', 1.15, 12, 0), (0, 28.9, 3.0, '#ffb45e', 1.65, 14, 0), (-10.2, 8, 3.8, '#8fb4ff', 1.35, 13, 0), (-10.2, 22.4, 3.8, '#8fb4ff', 1.35, 13, 0))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -14.6}, 'lights': lights}, everything


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * f, s['z'] + math.cos(s['rotY']) * f) for spots, f in ((layout['wardrobes'], 1.35), (layout['dressers'], 1.2)) for s in spots]
    report = {'exit reached': reached(0, -L + 1), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free cells not reached': int(((room >= .4) & ~seen).sum())}
    clear = []
    for spots, deep, wide, need in ((layout['wardrobes'], .65, 1.0, 1.4), (layout['dressers'], .525, 1.1, 1.3)):
        for s in spots:
            c, q = math.cos(s['rotY']), math.sin(s['rotY']); f = deep + need / 2
            zone = lib.box_of({'x': s['x'] + q * f, 'z': s['z'] + c * f, 'rotY': s['rotY']}, wide, need / 2 - .01)
            clear.append(sum(min(b['maxX'], zone['maxX']) > max(b['minX'], zone['minX']) and min(b['maxZ'], zone['maxZ']) > max(b['minZ'], zone['minZ']) for b in boxes))
    report['colliders in front of wardrobes and dressers'] = clear
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide)  # 2.2 m, less half a grid step each side
    report['exit reached on 2.2 m wide ways'] = bool(wide[lib.cell(0, -L + 2)])
    report['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2)
    # Block the room's middle line left, then right of the centre: the other way must still lead to the exit.
    ways = {}
    for d in (8.6, 14.6, 21.2):
        for side in (-1, 1):
            wall = boxes + [{'minX': min(0, side * 12), 'maxX': max(0, side * 12), 'minZ': -d - .3, 'maxZ': -d + .3}]
            ways[f'{d} m, {"left" if side < 0 else "right"} half shut'] = bool(flood(lib.grid(wall) >= .4, lib.cell(0, -1))[lib.cell(0, -L + 1)])
    report['another way round'] = ways
    lost, ij = 0, np.indices(room.shape).reshape(2, -1).T
    for c in spots[::7]:
        near = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = (room >= .4) & seen & ~near
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12))
        cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    report['deepest dead end (m)'] = round(lost, 2)
    over = lambda b, z, e=.001: min(b['maxX'], z['maxX']) - max(b['minX'], z['minX']) > e and min(b['maxZ'], z['maxZ']) - max(b['minZ'], z['minZ']) > e
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.361}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .361, 'maxZ': -L + 4})]
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b, .02)]
    report['colliders overlapping'] = len(clash); report['colliders'] = len(layout['colliders'])
    e = layout['eyes']; report['free round the eyes (m)'] = round(float(clearance(e['x'], e['z'], boxes)), 2)
    must(report['exit reached'] and all(report['wardrobe and dresser fronts reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'], 'narrow'); must(all(ways.values()), 'only one way'); must(lost <= 5, 'dead end')
    must(not any(report['colliders in the door zones']) and not clash, 'colliders')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child[s['piece']][0].data, spin(s) @ Matrix.Translation(child[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -12.001 or high[0] > 12.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .37, 4, .035, 4.1), 'exit zone': within(-1.79, 1.79, L - 4, L - .37, .035, 4.1), 'entrance casing': within(-1.57, 1.57, F + .01, .7, .035, 4.1), 'exit casing': within(-1.57, 1.57, L - .7, L - F - .01, .035, 4.1),
             'openings': within(-1.19, 1.19, -1, .25, .035, 3.49) + within(-1.19, 1.19, L - .25, L + 1, .035, 3.49)}
    print('CHECK door zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones')
    print('CHECK along Rush\'s line, 1.2 m to each side:', {f'{a}-{b} m high': within(-1.2, 1.2, .5, L - .5, a, b) for a, b in ((1.0, 1.4), (1.4, 2.4), (2.4, 3.8))}, '| highest floor piece', round(max(v.co.z for n in ('floor', 'rug', 'moonpool') for v in by_name[n].data.vertices), 3))
    must(not within(-1.2, 1.2, .5, L - .5, 1.6, 3.6), 'something hangs in the line of the charge')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, total = 3000, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 2), (0, 13), (0, 26), (0, 30), (-10.3, 4), (-9.8, 11), (-10, 25), (-3, 26), (7.4, 11), (7.3, 18), (9, 24), (9, 2.4), (3, 11)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(16):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0
                    if not (abs(x + d.x * q) <= 1.22 and 1.7 + d.z * q <= 3.52): leaks.append([round(v, 2) for v in (x, y, *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:5])
    # Moving parts against everything still.
    for s in layout['moving']:
        part, at = child[s['piece']]
        base = spin(s) @ Matrix.Translation(at); centre = base.translation
        near = [(n, m, mm) for n, m, mm in items if '/' not in n and (mm.translation - centre).length < 6 and n not in ('floor', 'ceiling')]
        trees = [(n, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for n, m, mm in near]
        hits = set()
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 12 * math.tau for k in range(12)]):
            turn = Matrix.Rotation(a, 4, 'Z') if s['axis'] == 'y' else Matrix.Rotation(-a, 4, 'Y')
            own = BVHTree.FromPolygons([base @ turn @ v.co for v in part.data.vertices], [tuple(f.vertices) for f in part.data.polygons])
            hits |= {n for n, t in trees if n != s['piece'] and own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(min((base @ v.co).z for v in part.data.vertices), 2))
    # The napkins.
    worst = max(abs(math.degrees(math.atan2(-s['x'], -s['z']) - s['rotY'])) for s in layout['placements'] if s['piece'] == 'napkin')
    print('CHECK napkins:', sum(s['piece'] == 'napkin' for s in layout['placements']), 'figures, all face the entrance door within', round(worst, 3), 'degrees')


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements'] + layout['moving']}
    bent = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix'))] + [nodes[i]['name'] for i in head['scenes'][0]['nodes'] if 'translation' in nodes[i]]
    kids = {n['name']: [nodes[c]['name'] for c in n['children']] for n in nodes if n.get('children')}
    must(need == top and not bent and all(s['node'] in kids.get(s['piece'], []) for s in layout['moving']), 'file nodes')
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| turned or moved', bent or 'none', '| children', kids, '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])), '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))


def main():
    start(24)
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    wood = material('walnut', white, .6)
    lib.MATS = {'walnut': wood, 'silver': material('silver', white, .32, .42), 'glow-flame': material('glow-flame', '#ffcf80', .5, emit='#ffb850'), 'glow-moon': material('glow-moon', '#6f93cc', .3, emit='#5c86c8')}
    lib.WOOD, lib.DARK, lib.WINE = WOOD * 1.1, WOOD * .8, WINE  # the chairs take this room's colours
    sway, turn, tick = low_chandelier(), tiers(), piano()
    pieces = [wall_panel(), wall_mirror(), window(), doorwall(), pilaster(), ceiling(), floor(), rug(), moonpool(), round_table(), long_table(), candelabrum(), pedestal(), napkin(), stage(), service(), great_chandelier(), litter(), *chairs(), sway[0], turn[0], tick[0]]
    child = {'low_chandelier': (sway[1], (0, 0, -.10)), 'tiers': (turn[1], (0, 0, .34)), 'piano': (tick[1], (TICK[0], TICK[1] - .084, TICK[2] + .02))}
    for o in pieces + [c[0] for c in child.values()]: weld(o, 0 if o.name in ('napkin', 'candelabrum', 'floor', 'great_chandelier', 'low_chandelier', 'low_sway', 'piano_tick') else .8, .12)  # weld darkens what is near z = 0: not for things that hang below it
    for root, node in (('low_chandelier', 'sway'), ('tiers', 'turn'), ('piano', 'tick')):
        e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child[root][1]; child[root][0].parent = e
    bpy.context.view_layer.update()
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(DRAFT, 'dining.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces')
    must(total <= 110000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2, f'{mb:.2f} MB')
    by_name = {o.name: o for o in pieces}
    check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'dining-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('dining.glb', 'dining-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    with open(os.path.join(DRAFT, 'preview-layout.json'), 'w') as f: json.dump(layout, f)
    for i, s in enumerate(layout['placements'] + layout['moving']):
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child: part, at = child[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'dining.blend'), compress=True)


if __name__ == '__main__':
    main()
