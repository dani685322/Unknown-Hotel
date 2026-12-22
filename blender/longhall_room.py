"""The Long Corridor: eleven bays that are the same bay, each a little smaller than the one before. Run with

    blender --background --factory-startup --threads 4 --python blender/longhall_room.py

Same conventions as library.py, whose piece builder and flood fill are reused: pieces are modelled in metres, Z up, and d
(+Y here, -z in the game) is the distance from the entrance. The false perspective: a bay comes in four sizes, 100 % at the
entrance to 88 % at the exit; doors, panelling, frames, mouldings and the length of the bay shrink together, and the change
from one size to the next always lies hidden behind an arch. The carpet shrinks steadily. What players walk on does not.

`half_*` is one side of a bay (its other side is the same piece turned round), `arch_*` half an arch, `leaf_*` a door leaf,
hung on its hinge, so that every pair of doors can stand open a finger's width further than the pair before.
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
import dining_room as dr
import bedrooms_room as br
import lostproperty_room as lp
from seek_hall import weld

W, L, H = lib.W, lib.L, lib.H = 8.0, 66.0, 4.4
STEP = lib.STEP = .25
PI = math.pi
quad, scaled, smooth, fuzz, spin = dr.quad, dr.scaled, br.smooth, br.fuzz, br.spin
WOOD, DARK, EDGE, BLACK = rgb('#5e4132'), rgb('#3a2a24'), rgb('#80604a'), rgb('#0a0b0d')
PETROL, NIGHT, SPRIG = rgb('#2a6470'), rgb('#233a64'), rgb('#56929a')
BRASS, GILT, PLASTER = rgb('#b98f4a'), rgb('#8f713c'), rgb('#66716f')
GLASS, LINEN, SILVER = rgb('#8fa8a4'), rgb('#a9a68f'), rgb('#8b9190')
RUG, RUG2, RUG3 = rgb('#183552'), rgb('#1f545f'), rgb('#101e34')
F = .26                   # face of the end walls before the boundary

# ---------------------------------------------------------------- the four sizes
S = [1.0, .96, .92, .88]
SIZE = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3]                  # of each bay, from the entrance
UNIT = L / sum(S[i] for i in SIZE)                        # length of a bay at 100 %
XW = [3.72 - .22 * i / 3 for i in range(4)]               # face of the side walls
XL = [2.90 - .26 * i / 3 for i in range(4)]               # front of the raised ledge under the doors
XP = [3.20 - .24 * i / 3 for i in range(4)]               # inner face of the piers
HC = [4.36 - .10 * i / 3 for i in range(4)]               # ceiling
ZS = [3.42 - .41 * i / 3 for i in range(4)]               # where the arches spring
ZC = [3.96 - .36 * i / 3 for i in range(4)]               # and their crowns
STRIP = 2.60                                              # half the walkable strip: the colliders' straight face
LENGTH = [UNIT * S[i] for i in SIZE]
ARCHES = [sum(LENGTH[:k + 1]) for k in range(10)]         # distance of every arch from the entrance
MIDDLE = [sum(LENGTH[:k]) + LENGTH[k] / 2 for k in range(11)]
HALF = UNIT / 2                                           # half a bay, in its own scale
LEDGE, RAIL = .17, 1.20                                   # in the bay's own scale: top of the ledge and of the panelling
DOORS, DW, DH = (-1.55, 1.55), .47, 2.22                  # doors: middle, half width, height
FIELDS = [(-HALF, -2.17), (-.93, .93), (2.17, HALF)]      # the wall between the doors
FINGER = .02
OPEN = [FINGER * k for k in range(11)]                    # how far the doors of each bay stand open, in metres
DRAFT = os.path.join(tempfile.gettempdir(), 'longhall-room-draft')
BAD = br.BAD
must = br.must


def done(p, reach=.45, floor=.26, grime=.75, stand=True, soft=True):
    p.mats = ['brass' if m == 'silver' else m for m in p.mats]
    if stand: p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    obj = weld(p.build(reach, floor), grime, .35)
    return lp.soften(obj, .003) if soft else obj


def mirror(p, point, face):
    """Repeats everything since `point` and `face` on the other side of y = 0."""
    first = len(p.points)
    old = p.points[point:first]
    p.points += [Vector((q.x, -q.y, q.z)) for q in old]
    p.tones += p.tones[point:first]; p.open += p.open[point:first]
    for k in range(face, len(p.faces)):
        p.faces.append(tuple(i - point + first for i in reversed(p.faces[k]))); p.mats.append(p.mats[k]); p.soft.append(p.soft[k])


def side_wall(p, i, right=True, y=0):
    """Frame of a side wall in its own scale: x along the wall, -Y into the corridor, Z up, origin at the wall's foot."""
    x = XW[i] if right else -XW[i]
    return p.moved((x, y, 0), (0, 0, -90 if right else 90))


def kite(p, x, y, z, w, h, tone, ao=False): p.face([(x, y - h, z), (x + w, y, z), (x, y + h, z), (x - w, y, z)], tone, ao)


# ---------------------------------------------------------------- one side of a bay
def floor_and_ledge(p, i):
    r, n, half = random.Random(3), 8, HALF * S[i]
    for k in range(n):  # boards beside the carpet
        a, b = 1.22 + (XL[0] + .05 - 1.22) * k / n, 1.22 + (XL[0] + .05 - 1.22) * (k + 1) / n  # the same width everywhere: the ledge is what changes
        cuts = [-half, r.uniform(-.8, .8) * half, half]
        for y0, y1 in zip(cuts, cuts[1:]):
            t = DARK * r.uniform(.75, 1.35); edge = .45
            p.face([(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)], [t, t * edge, t * edge, t] if k % 2 else [t * edge, t, t, t * edge], k > n - 3)


def ledge(p, i):
    """The raised step under the doors. The hotel's hot air came through the grilles in its front."""
    D = (XW[i] - XL[i]) / S[i]; line = [(-HALF, -D), (HALF, -D)]
    p.sweep(line, [(0, 0, .6), (0, .035, .8), (-.012, .042, 1.3), (-.012, .130, .9)], DARK * 1.3, False)
    p.mat = 'brass'; p.sweep(line, [(-.012, .130, .6), (.010, .138, 1.1), (.010, .162, 1.4), (-.035, .170, 1.3)], BRASS * .8, False); p.mat = 'walnut'
    with p.moved((0, -D + .012, 0)), p.wall():
        for x in (-2.33, -.78, .78, 2.33):
            quad(p, x - .52, x + .52, .050, .124, .002, BLACK * .4, False)
            for k in range(9): p.face([(x - .50 + k * .11, .052, .006), (x - .478 + k * .11, .052, .006), (x - .398 + k * .11, .122, .006), (x - .42 + k * .11, .122, .006)], IRON * 2.2, False)
    r = random.Random(5); cuts = [-HALF, -2.5, -1.55, -.6, .6, 1.55, 2.5, HALF]
    for j in range(3):
        a, b = -D + .035 + (D - .035) * j / 3, -D + .035 + (D - .035) * (j + 1) / 3; t = WOOD * r.uniform(.75, 1.0)
        for x0, x1 in zip(cuts, cuts[1:]): p.face([(x0, a, LEDGE), (x1, a, LEDGE), (x1, b, LEDGE), (x0, b, LEDGE)], [t * .7, t * .7, t, t])


def panelling(p):
    for a, b in FIELDS:
        line = [(a, 0), (b, 0)]
        p.sweep(line, [(.05, LEDGE), (.05, .33, .9), (.03, .37, 1.5), (0, .39, 1.2)], DARK * 1.2, False)
        p.sweep(line, [(0, RAIL - .13, .6), (.040, RAIL - .10, 1.2), (.055, RAIL - .04, 1.5), (.045, RAIL - .02, 1.6), (0, RAIL, 1.3)], WOOD * 1.1, False)
        with p.wall():
            quad(p, a, b, .38, RAIL - .12, 0, DARK * 1.1)
            for x, w in ((-.46, .82), (.46, .82)) if a > -1 and b < 1 else (((a + b) / 2 + (.12 if a < 0 else -.12), .62),):
                p.sweep(rect(w, .60, x, .735), [(0, 0), (-.012, .026, 1.5), (-.036, .004, .6), (-.050, .004, .6), (-.085, .024, 1.3)], WOOD, cap=1.05)
                kite(p, x, .735, .0255, .05, .085, DARK * 1.3)


def doorway(p, i, x):
    """Casing and what is behind the door: a dark box in the thickness of the wall."""
    top, a, b = LEDGE + DH, x - DW, x + DW
    with p.wall():
        p.sweep([(b, LEDGE), (b, top), (a, top), (a, LEDGE)], [(.150, 0, .7), (.150, .045, 1.1), (.115, .072, 1.6), (.045, .048, .8), (.020, .058, 1.5), (0, .030, 1.1), (0, -.06, .6)], WOOD, False)
        for s in (-1, 1):
            q = x + s * (DW + .078)
            p.box((.168, .27, .092), (q, LEDGE + .135, .046), DARK * 1.4, 'BD')
            p.sweep(rect(.165, .150, q, top + .075), [(0, 0), (0, .078, 1.1), (-.02, .092, 1.5), (-.045, .070, .7), (-.075, .092, 1.5)], WOOD * 1.1)
        p.box((1.29, .11, .06), (x, top + .205, .03), WOOD, 'BLR')
        t = top + .26
        p.sweep([(x - .69, t), (x + .69, t), (x + .69, t + .06), (x + .36, t + .115), (x + .17, t + .21), (x - .17, t + .21), (x - .36, t + .115), (x - .69, t + .06)], [(0, 0), (0, .085, 1.2), (-.014, .115, 1.7), (-.034, .080, .8)], WOOD * 1.05, cap=1.0)
        kite(p, x, t + .108, .082, .05, .062, GILT * 1.1)
    deep = (3.985 - XW[i]) / S[i]; u, v, h = a - .25, b + .25, top + .2; tone = BLACK * .35
    for q in ([(u, deep, LEDGE), (v, deep, LEDGE), (v, deep, h), (u, deep, h)], [(u, .05, LEDGE), (u, deep, LEDGE), (u, deep, h), (u, .05, h)], [(v, deep, LEDGE), (v, .05, LEDGE), (v, .05, h), (v, deep, h)],
              [(u, deep, h), (v, deep, h), (v, .05, h), (u, .05, h)], [(u, -.01, LEDGE), (v, -.01, LEDGE), (v, deep, LEDGE), (u, deep, LEDGE)]): p.face(q, tone, False)


def paper(p, top):
    """Petrol and midnight stripes with a woven palmette, cut round the doors. Lighter at eye height, darker where damp has come in."""
    w = HALF / 10; heads = [(x - DW - .145, x + DW + .145, LEDGE + DH + .14) for x in DOORS]
    cuts = sorted({round(k * w, 4) for k in range(-10, 11)} | {round(q, 4) for h in heads for q in h[:2]})
    cuts = [c for k, c in enumerate(cuts) if not k or c - cuts[k - 1] > .004]
    rows = [RAIL, 1.85, 2.75, top]
    wear = lambda x, y: 1.12 - .40 * smooth(.40 + 1.5 * fuzz(x * .6, y * .55, 4) + .30 * abs(y - 2.1) / 1.6) - .25 * smooth((abs(x) - 2.3) / .7)
    with p.wall():
        for a, b, c in ((-HALF, -2.03, 0), (-1.07, 1.07, 0), (2.03, HALF, 0), (-2.03, -1.07, LEDGE + DH + .01), (1.07, 2.03, LEDGE + DH + .01)): quad(p, a, b, c, top + .1, -.012, BLACK * .3, False)
        for a, b in zip(cuts, cuts[1:]):
            m = (a + b) / 2; tone = PETROL if math.floor(m / w) % 2 else NIGHT; low = max([RAIL] + [h[2] for h in heads if h[0] < m < h[1]])
            for r0, r1 in zip(rows, rows[1:]):
                r0 = max(r0, low)
                if r1 - r0 > .01: p.face([(a, r0, 0), (b, r0, 0), (b, r1, 0), (a, r1, 0)], [tone * wear(x, y) for x, y in ((a, r0), (b, r0), (b, r1), (a, r1))])
        for k in range(-10, 10):
            if k % 2 == 0: continue
            x = (k + .5) * w
            for j in range(5):
                y = 1.47 + j * .56 + (.28 if k % 4 == 1 else 0)
                if y > top - .20 or any(h[0] - .10 < x < h[1] + .10 and y < h[2] + .42 for h in heads) or (abs(x) < .45 and y < 2.95): continue
                t = SPRIG * .62 * wear(x, y)
                p.face([(x, y - .10, .004), (x + .055, y + .04, .004), (x, y + .19, .004), (x - .055, y + .04, .004)], t, False)
                for s in (-1, 1): p.face([(x, y - .13, .004), (x + s * .115, y - .05, .004), (x + s * .13, y + .085, .004), (x + s * .055, y - .01, .004)][::s], t * .75, False)


def cornice(p, top):
    """`top`: the ceiling, in the bay's scale."""
    line, c = [(-HALF, 0), (HALF, 0)], top - .60
    p.sweep(line, [(0, c, .7), (.028, c + .012, 1.5), (.028, c + .045, .9), (0, c + .055, .7)], GILT * .9, False)
    p.sweep(line, [(0, c + .055), (0, c + .235, .8), (.045, c + .245, .6), (.045, c + .345, .5), (.125, c + .350, .5), (.135, c + .375, 1.5), (.185, c + .430, 1.0), (.265, c + .450, .8), (.265, c + .485, 1.4), (.33, c + .56, 1.1), (.36, c + .60, 1.3)], PLASTER, False)
    n = 24
    with p.wall():
        for k in range(n): p.box((.115, .075, .05), (-HALF + (k + .5) * 2 * HALF / n, c + .297, .068), PLASTER * 1.05, 'BTD' if k % 2 else 'BT')
        for k in range(12): kite(p, -HALF + (k + .5) * HALF / 6, c + .145, .005, .10, .055, GILT * .75)


def bracket(p):
    """A gas bracket. No flame: `gas_*` brings that."""
    p.mat = 'brass'
    with p.wall():
        with p.moved((0, 2.44, 0)):
            p.turn([(.075, 0, .7), (.082, .014, 1.4), (.036, .026, .9), (.030, .050, 1.4), (0, .056, 1.4)], BRASS, 8)
            p.pipe(curve([(0, -.02, .03), (0, -.13, .10), (0, -.15, .21), (0, -.05, .29), (0, .02, .30)], 2), .012, BRASS, 5)
            p.pipe([(0, -.03, .05), (0, .07, .10), (0, .10, .17), (0, .05, .20), (0, .02, .16)], lambda t: .010 - .005 * t, BRASS, 4)
            p.box((.055, .012, .012), (0, -.145, .235), BRASS * 1.3, '')
    with p.moved((0, -.30, 2.44)): p.turn([(.012, .0, .8), (.040, .025, 1.4), (.046, .045, 1.5), (.020, .060, .7)], BRASS, 7)
    p.mat = 'walnut'
    with p.moved((0, -.30, 2.44)): p.turn([(.044, .046, .55), (.090, .098, .8), (.093, .160, .95), (.068, .225, 1.3), (.060, .240, 1.6), (0, .236, .25)], GLASS * .55, 9)


def picture_frame(p):
    with p.wall():
        p.sweep(rect(.46, .60, 0, 1.76), [(.075, 0, .6), (.075, .030, .9), (.048, .050, 1.6), (.022, .028, .7), (0, .036, 1.5), (-.004, .010, .6)], GILT)
        for sx in (-1, 1):
            for sy in (-1, 1): p.box((.10, .10, .052), (sx * .265, 1.76 + sy * .335, .026), GILT * 1.15, 'B')


def ceiling(p, i):
    x1, half = XW[i], HALF * S[i]; s = S[i]
    with p.moved((0, 0, HC[i]), (180, 0, 0)):
        n, rows = 5, []
        for j in range(9):
            y = -half + 2 * half * j / 8
            rows.append(p.add([(x1 * k / n, y, 0) for k in range(n + 1)], [PLASTER * (.92 - .5 * smooth(.42 + 1.5 * fuzz(x1 * k / n * .6, y * .6, 6))) for k in range(n + 1)], True))
        for a, b in zip(rows, rows[1:]):
            for k in range(n): p.tie((a + k, a + k + 1, b + k + 1, b + k))
        prof = [(.030, 0, .7), (.018, .030, 1.4), (-.030, .030, 1.1), (-.050, 0, .6)]
        for y in (-2.10 * s, 0, 2.10 * s):
            w = 1.72 * s if y else 2.0 * s
            p.sweep([(0, y - w / 2), (1.30, y - w / 2), (1.30, y + w / 2), (0, y + w / 2)], prof, PLASTER * 1.05, False)
            p.sweep(rect(x1 - 2.10, w, 1.55 + (x1 - 2.10) / 2, y), prof, PLASTER * 1.05)
        for y in (-1.12 * s, 1.12 * s): p.box((x1, .085, .045), (x1 / 2, y, .0225), WOOD * 1.1, 'DLR')  # ribs between the arches
        with p.moved(rot=(0, 0, -90)): p.turn([(.62, 0, .7), (.58, .040, 1.3), (.45, .024, .7), (.38, .060, 1.4), (.20, .035, .7), (.15, .080, 1.4), (.03, .080, .9), (.03, .15, .6), (0, .15, .6)], PLASTER * 1.05, 10, .5, flute=.05)


def half(i):
    p = Piece(f'half_{i + 1}')
    floor_and_ledge(p, i); ceiling(p, i)
    with side_wall(p, i), scaled(p, S[i]):
        ledge(p, i); panelling(p)
        for x in DOORS: doorway(p, i, x)
        paper(p, HC[i] / S[i] - .60); cornice(p, HC[i] / S[i]); bracket(p); picture_frame(p)
    return done(p)


def leaf(i):
    """A door leaf. Origin at the hinge, on the ledge; it reaches toward +X, its front looks to -Y."""
    p = Piece(f'leaf_{i + 1}'); w = 2 * DW - .02; tone = WOOD * 1.05
    with scaled(p, S[i]), p.moved((.012, 0, .006)):
        h = DH - .012
        with p.wall():
            left, right, lows, highs = (.115, .425), (w - .425, w - .115), (.20, .80), (1.02, h - .13)
            for a, b in ((0, .115), (.425, w - .425), (w - .115, w)): quad(p, a, b, 0, h, 0, tone)
            for a, b in (left, right):
                for c, d in ((0, .20), (.80, 1.02), (h - .13, h)): quad(p, a, b, c, d, 0, tone * .94)
                for c, d in (lows, highs): p.sweep(rect(b - a, d - c, (a + b) / 2, (c + d) / 2), [(0, 0), (-.010, .010, 1.6), (-.026, -.018, .6), (-.036, -.018, .5), (-.075, -.004, 1.4)], tone, cap=1.1)
            p.mat = 'brass'
            p.sweep(rect(.30, .155, w / 2, 1.60), [(0, 0), (-.003, .009, 1.2), (-.012, .010, 1.6)], BRASS, cap=1.0)  # the plate: no number
            for s in (-1, 1): kite(p, w / 2 + s * .125, 1.60, .0115, .010, .010, BRASS * .3)
            p.sweep(rect(.062, .22, w - .058, .98), [(0, 0), (-.008, .009, 1.5)], BRASS, cap=.9)
            p.face([(w - .066, .905, .0105), (w - .050, .905, .0105), (w - .053, .945, .0105), (w - .063, .945, .0105)], BLACK, False)
            with p.moved((w - .058, 1.03, 0)): p.turn([(.015, .008), (.013, .030, .8), (.031, .042, 1.2), (.034, .056, 1.4), (0, .072, 1.6)], BRASS, 7)
            for y in (.28, 1.94): p.box((.022, .13, .014), (.004, y, .006), BRASS * .8, 'BL')
            p.mat = 'walnut'
        p.face([(w, 0, 0), (w, .045, 0), (w, .045, h), (w, 0, h)], DARK * 1.4); p.face([(0, 0, h), (w, 0, h), (w, .045, h), (0, .045, h)], DARK)
        p.face([(w, .045, 0), (0, .045, 0), (0, .045, h), (w, .045, h)], BLACK, False)
    return done(p)


# ---------------------------------------------------------------- the arches
def arch_line(i, n=9, out=0.0):
    """From the springing on the right to the crown over the middle, `out` metres outside the opening."""
    a, b = XP[i] + out, ZC[i] - ZS[i] + out
    return [(a * math.cos(t), ZS[i] + b * math.sin(t)) for t in (k / n * PI / 2 for k in range(n))] + [(0, ZS[i] + b)]


def half_arch(i):
    p = Piece(f'arch_{i + 1}'); s, b, c, x0, zs, zc, end = S[i], .26 * S[i], HC[i], XP[i], ZS[i], ZC[i], 3.985
    line = lambda o=0, w=b: [(end, w), (x0 + o, w), (x0 + o, -w), (end, -w)]
    # Plinth, over the ends of two ledges.
    p.sweep([(end, .34 * s), (XL[i] - .025, .34 * s), (XL[i] - .025, -.34 * s), (end, -.34 * s)], [(0, 0, .6), (0, .035, .9), (-.010, .045, 1.4), (-.010, .165 * s + .01, 1.0), (.008, .175 * s + .012, 1.5), (-.02, .185 * s + .015, 1.4)], DARK * 1.4, False)
    top = .185 * s + .015
    p.face([(XL[i] - .005, -.32 * s, top), (end, -.32 * s, top), (end, .32 * s, top), (XL[i] - .005, .32 * s, top)], DARK * 1.4)
    # Pedestal, as high as the panelling; shaft; capital.
    p.sweep(line(), [(.06 * s, top), (.06 * s, .33 * s), (.045 * s, .36 * s, 1.5), (.02 * s, .38 * s, 1.2), (.028 * s, .40 * s, 1.5), (0, .42 * s, 1.0), (0, 1.07 * s, 1.0), (.04 * s, 1.10 * s, 1.2), (.06 * s, 1.16 * s, 1.5), (.05 * s, 1.19 * s, 1.6), (-.02 * s, 1.21 * s, 1.3),
                     (.012 * s, 1.215 * s, .8), (.018 * s, 1.25 * s, 1.5), (-.02 * s, 1.30 * s, 1.2), (-.02 * s, zs - .40 * s, 1.05)], WOOD, False)
    p.sweep(line(), [(-.02 * s, zs - .40 * s), (.012 * s, zs - .39 * s, 1.2), (.012 * s, zs - .365 * s, 1.6), (-.015 * s, zs - .355 * s, 1.2), (-.015 * s, zs - .27 * s, .9), (.02 * s, zs - .17 * s, 1.0), (.065 * s, zs - .11 * s, 1.2)], GILT * .85, False)
    p.sweep(line(), [(.065 * s, zs - .11 * s), (.085 * s, zs - .105 * s, .7), (.085 * s, zs - .06 * s, 1.1), (.110 * s, zs - .04 * s, 1.5), (.110 * s, zs - .012 * s, 1.5), (0, zs, 1.6)], WOOD * 1.1, False)
    fluted = zs - .55 * s
    with p.moved((x0 + .02 * s, 0, 0), (0, 0, -90)), p.wall():  # the face that looks into the corridor
        p.sweep(rect(.36 * s, .46 * s, 0, .745 * s), [(0, .02 * s), (-.008, .036 * s, 1.5), (-.024, .018 * s, .6), (-.034, .018 * s, .6), (-.055, .032 * s, 1.4)], WOOD, cap=1.0)
        lo, hi = 1.42 * s, zs - .48 * s; p.sweep(rect(.38 * s, hi - lo, 0, (lo + hi) / 2), [(0, 0), (-.008, .016, 1.6), (-.022, -.012, .5), (-.030, -.012, .5)], WOOD, cap=.75)
        for q in (-.10, 0, .10): p.sweep([(q * s - .030 * s, lo + .06), (q * s + .030 * s, lo + .06), (q * s + .030 * s, hi - .10), (q * s, hi - .06), (q * s - .030 * s, hi - .10)], [(0, -.012), (-.012 * s, .012, 1.7)], WOOD * 1.1, cap=1.25)
        for q in (-.17, 0, .17): p.face([(q * s - .055 * s, zs - .345 * s, .008), (q * s + .055 * s, zs - .345 * s, .008), (q * s + .02 * s, zs - .16 * s, .075 * s), (q * s, zs - .10 * s, .115 * s), (q * s - .02 * s, zs - .16 * s, .075 * s)], [GILT * 1.0, GILT * 1.0, GILT * 1.7, GILT * 2.0, GILT * 1.7])
    # The underside: a dark field between two borders.
    pts = arch_line(i)
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        for y0, y1, t in ((-b, -b * .62, 1.15), (-b * .62, b * .62, .5), (b * .62, b, 1.15)): p.face([(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)][::-1], WOOD * t)
    p.face([(0, b, 4.39), (end, b, 4.39), (end, -b, 4.39), (0, -b, 4.39)], BLACK, False)  # a lid, so that no seam shows the outside
    # Everything below looks to the entrance; the same again for the way back.
    point, face_ = len(p.points), len(p.faces)
    with p.moved((0, -b, 0)), p.wall():
        for (xa, za), (xb, zb) in zip(pts, pts[1:]): p.face([(xb, zb, 0), (xa, za, 0), (xa, 4.395, 0), (xb, 4.395, 0)], [WOOD * .85, WOOD * .85, WOOD * .6, WOOD * .6])
        quad(p, x0, end, zs - .01, 4.395, 0, WOOD * .8)
        p.sweep(pts, [(0, 0), (0, .028, 1.1), (.022, .046, 1.7), (.055, .040, .8), (.062, .024, .6)], WOOD * 1.1, False)
        p.sweep(pts, [(.062, .024), (.080, .040, 1.3), (.098, .024, .9)], GILT * 1.05, False)  # the gilt line that draws the arches one inside the other
        p.sweep(pts, [(.098, .024, .7), (.135, .020, 1.0), (.150, .032, 1.6), (.165, 0, .9)], WOOD * 1.1, False)
        for (z0, o0), (z1, o1), t in (((c - .14, 0), (c - .12, .030), 1.4), ((c - .12, .030), (c - .07, .030), .9), ((c - .07, .030), (c - .03, .075), 1.4), ((c - .03, .075), (c, .085), 1.1)): p.face([(0, z0, o0), (end, z0, o0), (end, z1, o1), (0, z1, o1)], WOOD * 1.1 * t)
        # Sunk field in the spandrel, papered, with one gilt spray.
        out = arch_line(i, 9, .235); q = [out[k] for k in (1, 2, 3, 4, 5)]; roof = c - .185
        q = [v for v in q if v[1] < roof - .03]
        field = [(XW[i] - .06, zs + .10), (XW[i] - .06, roof), (q[-1][0], roof), *q[::-1], (min(q[0][0], XW[i] - .10), zs + .10)]
        field = [v for k, v in enumerate(field) if math.dist(v, field[k - 1]) > .03]
        p.sweep(field, [(.012, 0), (0, .020, 1.6), (-.018, .003, .6)], WOOD * 1.1, cap=False); p.face([(x + (XW[i] - .3 - x) * .03, z, .003) for x, z in field], PETROL * .8, False)
        u, v = XW[i] - .34, roof - .20  # one gilt sprig in it
        kite(p, u, v + .02, .006, .045, .13, GILT * 1.0)
        for q in (-1, 1): p.face([(u, v - .12, .006), (u + q * .13, v - .03, .006), (u + q * .16, v + .10, .006), (u + q * .055, v + .01, .006)][::q], GILT * .8, False)
        # Pier: sunk panels on pedestal and shaft.
        mid = (x0 + XW[i]) / 2 + .01
        p.sweep(rect(.30 * s, .46 * s, mid, .745 * s), [(0, 0), (-.008, .016, 1.5), (-.024, 0, .6), (-.034, 0, .6), (-.055, .014, 1.4)], WOOD, cap=1.0)
        lo, hi = 1.42 * s, zs - .48 * s
        p.sweep(rect(.30 * s, hi - lo, mid, (lo + hi) / 2), [(0, -.02 * s), (-.008, .016 - .02 * s, 1.6), (-.022, .003 - .02 * s, .6)], WOOD, cap=.8)
        p.sweep(rect(.30 * s - .075, hi - lo - .075, mid, (lo + hi) / 2), [(0, .004 - .02 * s), (-.006, .012 - .02 * s, 1.4), (-.012, .004 - .02 * s, .8)], GILT, cap=False)
        kite(p, mid, (lo + hi) / 2, .005 - .02 * s, .055 * s, .16 * s, GILT * .75)
        # Half a keystone with half the hotel's crest.
        a, z0 = .115 * s, zc - .055
        key = [(0, z0), (a, z0 + .012), (a + .06 * s, c - .10), (0, c - .10)]
        p.face([(x, z, .115) for x, z in key], WOOD * 1.25); p.face([(a, z0 + .012, 0), (a + .06 * s, c - .10, 0), (a + .06 * s, c - .10, .115), (a, z0 + .012, .115)], WOOD * .9)
        p.face([(0, c - .10, .115), (a + .06 * s, c - .10, .115), (a + .06 * s, c - .10, 0), (0, c - .10, 0)], WOOD * 1.3)
        p.face([(0, z0, -b), (a, z0 + .012, -b), (a, z0 + .012, .115), (0, z0, .115)], WOOD * .7); p.face([(a, z0 + .012, -b), (a, zc + .05, -b), (a, zc + .05, .115), (a, z0 + .012, .115)], WOOD * .8)
        m, q = zc + .115 * s, .72 * s
        shield = [(x * q, m + y * q) for x, y in ((0, -.17), (.10, -.08), (.12, .06), (.07, .15), (0, .15))]
        inner = [(x * .80, m + (y - m) * .80) for x, y in shield]
        for (u, v), (e, f), (g, h), (k, l) in zip(shield, shield[1:], inner, inner[1:]): p.face([(u, v, .116), (e, f, .116), (k, l, .150), (g, h, .150)], GILT * 1.5)
        p.face([(x, y, .150) for x, y in inner], GILT * 1.05); p.face([(x * q, m + y * q, .153) for x, y in ((0, -.085), (.032, -.085), (.012, .005), (.036, .045), (0, .085))], BLACK * .5, False)
    mirror(p, point, face_)
    return done(p)


# ---------------------------------------------------------------- the carpet
def shrink(d): return 1 - .12 * d / L


def runner():
    """One carpet from door to door. It narrows and its pattern shortens all the way, 12 % in all; its arrows point to the exit."""
    p = Piece('runner'); a, b = F + .02, L - F - .02; n = 34
    at = [a + (b - a) * k / n for k in range(n + 1)]
    bands = [(1.50, 1.44, RUG3, RUG3), (1.44, 1.39, GILT * .85, GILT * .85), (1.39, 1.12, RUG2, RUG2), (1.12, 1.085, GILT * .7, GILT * .7), (1.085, .42, RUG, RUG * 1.12), (.42, 0, RUG * 1.12, RUG * 1.75)]
    for s in (-1, 1):
        for o, q, t0, t1 in bands:
            rows = [p.add([(s * x * shrink(d), d, .006 if x == 1.50 else .016) for d in at], [t * (1 + .35 * fuzz(x * s * 2, d * .7, 2)) for d in at], False) for x, t in ((o, t0), (q, t1))]
            for k in range(n):
                f = (rows[0] + k, rows[1] + k, rows[1] + k + 1, rows[0] + k + 1); p.tie(f if s < 0 else f[::-1])
    d, k = 1.15, 0
    while d < L - 1.4:
        c = shrink(d); z = .020
        P = lambda pts, tone: p.face([(x * c, d + y * c, z) for x, y in pts], tone, False)
        old = 1 + .3 * fuzz(1, d * .5, 7)
        for s in (-1, 1):  # chevron, open spearhead inside it
            P([(0, .50), (0, .38), (s * .88, -.32), (s * .88, -.20)][::s], GILT * .62 * old)
            P([(0, .17), (0, .07), (s * .46, -.30), (s * .46, -.21)][::s], RUG2 * 1.5 * old)
            y, w = .15, GILT * .55 * old
            P([(s * 1.255, y - .20), (s * 1.255 + .075, y), (s * 1.255, y + .20), (s * 1.255 - .075, y)], w)
            P([(s * 1.255, y - .43), (s * 1.255 + .04, y - .35), (s * 1.255, y - .27), (s * 1.255 - .04, y - .35)], RUG3 * 1.2)
        P([(0, -.19), (.085, -.09), (0, .0), (-.085, -.09)], GILT * .7 * old)
        d += .86 * c; k += 1
    return done(p, .1, 1, grime=.45, soft=False)


# ---------------------------------------------------------------- the ends
def end_wall(p, i, y, turn):
    s, c = S[i], HC[i]; x1 = XW[i]; rail, foot = RAIL * s, .39 * s
    with p.moved((0, y, 0), (0, 0, turn)):
        with p.wall():
            for q in (-1, 1):
                def span(a, b, z0, z1, z, tone): quad(p, *sorted((q * a, q * b)), z0, z1, z, tone)
                span(1.2, 4.0, 0, rail, 0, DARK * 1.1); span(1.2, 1.62, rail, 3.5, 0, NIGHT * .8); span(0, 1.62, 3.5, 4.395, 0, NIGHT * .8); span(1.9, 4.0, 3.4, 4.395, 0, PLASTER * .6)
                n = 6
                for k in range(n):
                    a, b = 1.62 + (4 - 1.62) * k / n, 1.62 + (4 - 1.62) * (k + 1) / n; span(a, b, rail, 2.4, 0, (PETROL if k % 2 else NIGHT) * .95); span(a, b, 2.4, 4.0, 0, (PETROL if k % 2 else NIGHT) * .8)
                    for j in range(4) if k % 2 else (): kite(p, q * (a + b) / 2, 1.52 + j * .56, .004, .06, .15, SPRIG * .5)
                w = (x1 - .03 - 2.02) / 2
                for k in (0, 1): p.sweep(rect(w - .08, .56 * s, q * (2.02 + w * (k + .5)), .74 * s), [(0, 0), (-.012, .026, 1.5), (-.036, .004, .6), (-.050, .004, .6), (-.085, .024, 1.3)], WOOD, cap=1.05)
                # A pilaster on either side of the game's own door casing.
                m = q * 1.775
                p.sweep(rect(.29, c - .02, m, c / 2), [(0, 0), (0, .05, 1.0), (-.012, .058, 1.4)], WOOD * .95, cap=.9)
                p.sweep(rect(.20, c - 2.35 * s, m, (1.32 * s + c - .55 * s) / 2 + .10), [(0, .058), (-.008, .070, 1.6), (-.022, .056, .6), (-.030, .056, .6)], WOOD, cap=.6)
                kite(p, m, 2.3 * s, .0575, .05, .16, GILT * .8)
                for z0, z1, o in ((0, .20 * s, .078), (rail - .13 * s, rail, .078), (c - .50, c - .42, .078)): p.sweep(rect(.31, z1 - z0, m, (z0 + z1) / 2), [(0, 0), (0, o - .012, 1.2), (-.012, o, 1.6)], (WOOD if z0 < 2 else GILT) * 1.1, cap=1.0)
                p.face([(q * 1.2, 0, -F), (q * 1.2, 0, 0), (q * 1.2, 3.5, 0), (q * 1.2, 3.5, -F)][::q], DARK)
            p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
        p.face([(-1.25, -.04, .004), (1.25, -.04, .004), (1.25, F, .004), (-1.25, F, .004)], DARK * .9)
        for q in (-1, 1):
            line = [(1.93, 0), (3.99, 0)] if q > 0 else [(-3.99, 0), (-1.93, 0)]
            p.sweep(line, [(.05, 0), (.05, .33 * s, .9), (.03, .37 * s, 1.5), (0, .39 * s, 1.2)], DARK * 1.2, False)
            p.sweep(line, [(0, rail - .13 * s, .6), (.040, rail - .10 * s, 1.2), (.055, rail - .04 * s, 1.5), (0, rail, 1.3)], WOOD * 1.1, False)
            z = c - .60 * s
            p.sweep(line, [(0, z, .7), (.028, z + .012, 1.5), (.028, z + .045, .9), (0, z + .055, .7)], GILT * .9, False)
            p.sweep(line, [(0, z + .055), (0, z + .235 * s, .8), (.045, z + .245 * s, .6), (.045, z + .345 * s, .5), (.125, z + .35 * s, .5), (.185, z + .43 * s, 1.0), (.265, z + .45 * s, .8), (.265, z + .485 * s, 1.4), (.36, c, 1.2)], PLASTER, False)


def ends():
    p = Piece('ends')
    end_wall(p, 0, F, 180); end_wall(p, 3, L - F, 0)
    return done(p)


# ---------------------------------------------------------------- what differs from bay to bay
def at_wall(p, bay, right): i = SIZE[bay]; return side_wall(p, i, right, MIDDLE[bay])


def painting(p, bay, right):
    """The same small picture everywhere: this corridor, and far down in it a light. It is nearer in every bay; in the last the corridor is empty."""
    w, h, z = .238, .308, 0.0115; cx, cy = 0, 1.76
    aim = (0, -.02)
    def ring(t): return [(cx + aim[0] + (x - aim[0]) * t, cy + aim[1] + (y - aim[1]) * t) for x, y in ((-w, -h), (w, -h), (w, h * .62), (w * .55, h * .92), (-w * .55, h * .92), (-w, h * .62))]
    quad(p, cx - w, cx + w, cy - h, cy + h, z - .001, WOOD * .55, False)
    for k in range(5):
        t = .93 * .66 ** k; a = ring(t)
        p.face([(x, y, z + .0012 * k) for x, y in a], (PETROL if k % 2 else NIGHT) * (1.25 - .2 * k), False)
        p.face([(a[0][0], a[0][1], z + .0004 + .0012 * k), (a[1][0], a[1][1], z + .0004 + .0012 * k), (cx + w * t * .55, cy + aim[1] - h * t * .60, z + .0004 + .0012 * k), (cx - w * t * .55, cy + aim[1] - h * t * .60, z + .0004 + .0012 * k)], RUG2 * (.9 - .1 * k), False)
    if bay == 10: return
    q = .035 + .0165 * bay; y = cy - .03 - .010 * bay; z += .0070  # the tall one
    body = [(-.30, 0), (.30, 0), (.24, .9), (.34, 1.9), (.13, 2.25), (.12, 2.62), (0, 2.75), (-.12, 2.62), (-.13, 2.25), (-.34, 1.9), (-.24, .9)]
    foot = y - 1.0 * q
    p.face([(cx + a * q, foot + b * q, z) for a, b in body], BLACK * .5, False)
    p.face([(cx - .30 * q, foot + 1.8 * q, z), (cx - .30 * q, foot + 1.55 * q, z), (cx - .72 * q, foot + 1.42 * q, z), (cx - .72 * q, foot + 1.55 * q, z)], BLACK * .5, False)


def lantern_dot(p, bay):
    q = .035 + .0165 * bay; y = 1.76 - .03 - .010 * bay - 1.0 * q
    kite(p, -.68 * q, y + 1.20 * q, .0190, .15 * q + .002, .23 * q + .002, STONE)


def card(p, x):
    """Do not disturb: a moon, no words."""
    with p.wall(), p.moved((x + DW - .068, LEDGE + 1.03, -.05 + .045), (0, 0, 6)):
        pts = [(-.045, -.24), (.045, -.24), (.045, -.02), (.025, .03), (-.025, .03), (-.045, -.02)]
        p.face([(a, b, .012) for a, b in pts], LINEN * .8, False); p.face([(a * .8, -.105 + (b + .105) * .86, .0135) for a, b in pts], NIGHT * 1.3, False)
        p.face([(.024 * math.cos(a), -.10 + .034 * math.sin(a), .015) for a in (math.radians(k) for k in (60, 110, 160, 200, 250, 300))] + [(-.006, -.112, .015), (-.006, -.088, .015)], LINEN * 1.1, False)


def peel(p, x, y, long, top, w=HALF / 10):
    """A strip of paper that has come away and hangs over, its grey back to the corridor."""
    p.face([(x + .004, y - .05, .007), (x + w * .4, y + .03, .007), (x + w - .004, y - .02, .007), (x + w - .004, top, .007), (x + .004, top, .007)], [PLASTER * .85, PLASTER * .95, PLASTER * .8, PLASTER * .5, PLASTER * .5], False)
    path_ = [(y - .04, .008), (y + .07, .05), (y + .09, .11), (y + .02, .155), (y - long * .5, .15), (y - long * .85, .12), (y - long, .15), (y - long + .05, .19)]
    for back in (0, 1):
        ids = [p.add([(x + .01 + .05 * t, v, z), (x + w - .01 - .13 * t * t, v + .05 * math.sin(k * 1.3), z)], [LINEN * (.8 - .35 * t if not back else .25)] * 2, False) for k, (v, z) in enumerate(path_) for t in [k / 7]]
        for a, b in zip(ids, ids[1:]): q = (b, b + 1, a + 1, a); p.tie(q if back else q[::-1])


SHOES = (7, True, -1.55)  # bay, right side, door


def details():
    p = Piece('details')
    for bay in range(11):
        for right in (True, False):
            with at_wall(p, bay, right), scaled(p, S[SIZE[bay]]), p.wall(): painting(p, bay, right)
    def here(bay, right): return at_wall(p, bay, right)
    size = lambda bay: scaled(p, S[SIZE[bay]])
    b, right, x = SHOES
    with here(b, right), size(b):
        for s in (-1, 1):
            with p.moved((x + s * .085, -.21, LEDGE), (0, 0, 180 + s * 5)), scaled(p, 1.18): lp.shoe(p, rgb('#46291e'))
    for b, right, x, up in ((1, True, 1.55, False), (4, False, -1.55, False), (9, True, 1.55, True)):  # supper: untouched, untouched, and then not
        with here(b, right), size(b), p.moved((x - .72, -.36, LEDGE), (0, 0, 8)): br.tray(p, up)
    for b, right, x in ((2, False, 1.55), (5, False, 1.55), (8, False, 1.55)):
        with here(b, right), size(b): card(p, x)
    for b, right, x, y, long in ((3, True, 2, 3.0, .45), (5, False, -1, 3.25, .55), (6, False, 2, 3.05, .7), (7, True, -1, 3.3, .8), (8, True, 0, 3.05, .75), (8, False, 8, 2.9, .9), (9, True, -9, 3.1, 1.0), (9, False, 1, 3.2, .9), (10, False, -2, 3.3, 1.2)):
        with here(b, right), size(b), p.wall(): peel(p, x * HALF / 10, y, long, HC[SIZE[b]] / S[SIZE[b]] - .60)
    for b, right, x in ((3, False, 1.55), (6, False, -1.55), (9, False, -1.55), (9, True, 1.55)):  # letters nobody has picked up
        with here(b, right), size(b), p.moved((x - .1, -.10, LEDGE + .004), (0, 0, 12)):
            p.face([(-.11, -.075, 0), (.11, -.075, 0), (.11, .075, 0), (-.11, .075, 0)], LINEN * 1.1, False); p.face([(-.11, .075, .002), (0, -.01, .002), (.11, .075, .002)][::-1], LINEN * .75, False)
    p.mats = ['walnut' if m == 'silver' else m for m in p.mats]
    return done(p, .2, .35, grime=.3)


# ---------------------------------------------------------------- lights that belong to pieces
def glimmer():
    """Not quite dark: a trace of cold blue behind the last doors, more of it from bay to bay, and the lantern in the pictures."""
    p = Piece('glimmer'); p.mat = 'glow-chill-c'
    for bay in range(11):
        i = SIZE[bay]; deep = (3.985 - XW[i]) / S[i] - .004
        for right in (True, False):
            with at_wall(p, bay, right), scaled(p, S[i]):
                if bay < 10:
                    with p.wall(): lantern_dot(p, bay)
                k = bay - 7
                if k < 1: continue
                bands = [[('a', 0, 1.25)], [('b', 0, .75), ('a', .75, 1.75)], [('c', 0, .60), ('b', .60, 1.30), ('a', 1.30, DH)]][k - 1]  # it lies low and fades upward
                for x in DOORS:
                    e, f = x + DW, LEDGE + .004; v = e + .246  # the free edge of the leaf; the whole of what the gap shows
                    for name, a, b in bands:
                        p.mat = 'glow-chill-' + name; a, b = f + a, f + b; lift = .16 if b < DH else 0; low = .16 if a > f else 0
                        p.face([(x, deep, a), (v, deep, a + low), (v, deep, b + lift), (x, deep, b)], STONE)
                        p.face([(v, deep, a + low), (v, .06, a), (v, .06, b), (v, deep, b + lift)], STONE)
                    p.mat = 'glow-chill-' + bands[0][0]
                    p.face([(x, .10, f), (v, .10, f), (v, deep, f), (x, deep, f)], STONE)
                    p.mat = 'glow-chill-a'; p.face([(e - .02 - .02 * k, .10, f), (e - .09 - .04 * k, -.16 - .08 * k, f), (e - .03, -.20 - .08 * k, f), (e - .003, .10, f)], STONE)  # and what falls out of it
                p.mat = 'glow-chill-c'
    return done(p, stand=False, soft=False)


LAMP = (0, -.30, 2.44)


def flame(name, mat):
    """A lit gas globe over the glass of a bracket. Origin at the burner."""
    p = Piece(name); p.mat = mat
    p.turn([(.046, .044), (.096, .096), (.099, .160), (.074, .228), (.032, .262), (0, .268)], STONE, 10)
    return done(p, stand=False, soft=False)


# ---------------------------------------------------------------- the plan
LIT = [(0, True, 'gas_brass', '#d8ae62', 1.25, 11, 0), (1, False, 'gas_petrol', '#7fb4ae', .9, 10, 1), (2, True, 'gas_petrol', '#6da3aa', .95, 11, 1), (4, False, 'gas_petrol', '#5487a6', .65, 10, 1),
       (7, True, 'gas_petrol', '#5a93a8', .8, 10, 1), (8, False, 'gas_petrol', '#6aa0a8', .7, 10, 1), (10, True, 'gas_brass', '#c9a562', 1.05, 10, 0)]


def lamp_spot(bay, right, up=0.0):
    i = SIZE[bay]; q = XW[i] + LAMP[1] * S[i]
    return (q if right else -q), MIDDLE[bay], (LAMP[2] + up) * S[i]


def plan():
    placed, solid = [], []
    def put(piece, x, d, turn=0.0, y=0.0): placed.append({'piece': piece, 'x': round(x, 4), 'y': round(y, 4), 'z': round(-d, 4), 'rotY': round(math.radians(turn), 5)})
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    for name in ('runner', 'ends', 'details', 'glimmer'): put(name, 0, 0)
    for bay, i in enumerate(SIZE):
        s, m = S[i], MIDDLE[bay]; open_ = math.degrees(math.asin(OPEN[bay] / (2 * DW * s)))
        for right in (True, False):
            q = 1 if right else -1
            put(f'half_{i + 1}', 0, m, 0 if right else 180)
            for x in DOORS:  # the hinge: x along the wall is toward the entrance on the right side, away from it on the left
                put(f'leaf_{i + 1}', q * (XW[i] + .045 * s), m - q * (x - DW) * s, -90 * q + open_, LEDGE * s)
    for k, d in enumerate(ARCHES): put(f'arch_{SIZE[k] + 1}', 0, d, 0); put(f'arch_{SIZE[k] + 1}', 0, d, 180)
    lights = []
    for bay, right, piece, colour, power, far, spark in LIT:
        x, d, y = lamp_spot(bay, right); put(piece, x, d, 0, y)
        x, d, y = lamp_spot(bay, right, .20); x -= math.copysign(.12, x)
        lights.append({'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'color': colour, 'intensity': power, 'distance': far, **({'spark': True} if spark else {})})
    i = SIZE[9]; lights.append({'x': round(-XW[i] - .26, 3), 'y': 1.0, 'z': round(-(MIDDLE[9] + (DOORS[1] + DW) * S[i]), 3), 'color': '#3f74c4', 'intensity': .45, 'distance': 8})  # comes out from behind the last doors
    for q in (-1, 1): block(*sorted((q * STRIP, q * W / 2)), 0, L)
    for q in (-1, 1):
        for a, b in ((0, F + .08), (L - F - .08, L)): block(*sorted((q * 1.62, q * STRIP)), a, b)
    return {'size': {'width': 8, 'length': 66, 'height': H}, 'placements': placed, 'colliders': solid, 'wardrobes': [], 'dressers': [], 'lights': lights}


# ---------------------------------------------------------------- checks
def check_plan(layout):
    boxes = layout['colliders']; room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    report = {'exit reached': bool(seen[lib.cell(0, -L + 1)]), 'free cells not reached': int(((room >= .4) & ~seen).sum()), 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'colliders': len(boxes)}
    widths = []
    for d in np.arange(.02, L, .05):  # the free width through x = 0 at every 5 cm
        near = [b for b in boxes if b['minZ'] < -d < b['maxZ']]
        widths.append((min([b['minX'] for b in near if b['minX'] > 0] + [4]) - max([b['maxX'] for b in near if b['maxX'] < 0] + [-4]), d))
    inner = [w for w, d in widths if .36 < d < L - .36]
    report['narrowest and widest free strip (m)'] = [round(min(inner), 3), round(max(inner), 3)]; report['between the end walls (door openings, m)'] = round(min(widths)[0], 3)
    over = lambda b, z, e=.001: min(b['maxX'], z['maxX']) - max(b['minX'], z['minX']) > e and min(b['maxZ'], z['maxZ']) - max(b['minZ'], z['minZ']) > e
    report['colliders in the door zones'] = [sum(over(b, z) for b in boxes) for z in ({'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.361}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -L + .361, 'maxZ': -L + 4})]
    report['colliders overlapping'] = sum(over(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
    must(report['exit reached'] and not report['free cells not reached'], 'way'); must(min(inner) >= 4.6, 'strip'); must(not any(report['colliders in the door zones']) and not report['colliders overlapping'], 'colliders'); must(len(layout['lights']) <= 8, 'lights')
    print('CHECK plan', json.dumps(report))


def check_world(layout, by_name):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    for s in layout['placements']:
        mesh, m, name = by_name[s['piece']].data, np.array(spin(s)), s['piece']; co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -4.001 or high[0] > 4.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .37, 4, .035, 4.1), 'exit zone': within(-1.79, 1.79, L - 4, L - .37, .035, 4.1), 'entrance casing': within(-1.59, 1.59, F + .01, .72, .035, 4.1), 'exit casing': within(-1.59, 1.59, L - .72, L - F - .01, .035, 4.1),
             'door openings': within(-1.19, 1.19, -1, .25, .035, 3.49) + within(-1.19, 1.19, L - .25, L + 1, .035, 3.49), 'the strip, floor to 3.0 m': within(-STRIP, STRIP, .37, L - .37, .035, 3.0)}
    print('CHECK nothing in:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'zones')
    inside = (hi[:, 0] > -STRIP) & (lo[:, 0] < STRIP) & (lo[:, 2] > .05) & (hi[:, 1] > .4) & (lo[:, 1] < L - .4)
    over = pts[tris[inside]].reshape(-1, 3); over = over[np.abs(over[:, 0]) < STRIP + .3]
    print('CHECK lowest thing over the strip (m):', round(float(over[:, 2].min()), 3), '| over the middle 2 m:', round(float(over[np.abs(over[:, 0]) < 1][:, 2].min()), 3), '| floor pieces up to', round(float(pts[(np.abs(pts[:, 0]) < STRIP) & (pts[:, 2] < 1) & (pts[:, 1] > .4) & (pts[:, 1] < L - .4)][:, 2].max()), 3)); must(over[:, 2].min() >= 3.0, 'too low')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, total = 2600, PI * (3 - math.sqrt(5)), [], 0
    for x, y in [(0, 1), (0, L - 1)] + [(q, d) for d in MIDDLE for q in (-2.15, 2.15)] + [(q, d + o) for d in ARCHES for q, o in ((-2.1, -.5), (2.1, .5))]:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; f = math.sqrt(1 - z * z); d = Vector((f * math.cos(a), f * math.sin(a), z)); at = Vector((x, y, 1.7)); total += 1
            for _ in range(24):  # a face seen from behind is not drawn: go on through it
                hit, normal, index, dist = tree.ray_cast(at, d)
                if hit is None:
                    q = ((0 if d.y < 0 else L) - y) / d.y if d.y else 0
                    if not (abs(x + d.x * q) <= 1.22 and 1.7 + d.z * q <= 3.52): leaks.append([round(v, 2) for v in (x, y, *d)])
                    break
                if normal.dot(d) < 0: break
                at = hit + d * .001
    must(not leaks, f'{len(leaks)} holes'); print('CHECK rays that leave the room:', len(leaks), 'of', total, leaks[:5])
    # Can the light behind the last doors be seen by someone walking in the middle?
    glow = {}
    for bay in (7, 8, 9, 10):
        i = SIZE[bay]; n = 0
        for spot in np.arange(-5, 5.1, .5):
            at = Vector((0, MIDDLE[bay] + spot, 1.7))
            if at.y > L - 1: continue
            for q in (-1, 1):
                for y in np.arange(-2.3, 2.3, .03):
                    for z in (.25, .5, .9, 1.4):
                        d = (Vector((q * (XW[i] + .02), MIDDLE[bay] + y, z)) - at).normalized(); p0 = at.copy()
                        for _ in range(8):
                            hit, normal, index, dist = tree.ray_cast(p0, d)
                            if hit is None: break
                            if normal.dot(d) < 0: n += owner[index] == 'glimmer' and abs(hit.x) > XW[i] + .02; break
                            p0 = hit + d * .001
        glow[bay + 1] = n
    print('CHECK rays from the middle of the way that see light behind a door, by bay:', glow)


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements']}; bent = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'translation', 'scale', 'matrix'))]
    must(need == top and not bent and len(nodes) == len(top), 'file nodes')
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| turned or moved', bent or 'none', '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])), '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))


def main():
    start(66)
    layout = plan(); check_plan(layout)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .60), 'brass': material('brass', white, .34, .45), 'glow-brass': material('glow-brass', '#4a3516', .5, emit='#b57a30'), 'glow-petrol': material('glow-petrol', '#16302f', .5, emit='#3b7a7e'),
                **{f'glow-chill-{k}': material(f'glow-chill-{k}', '#030507', .9, emit=c) for k, c in (('a', '#060b13'), ('b', '#09131f'), ('c', '#0c1c30'))}}
    pieces = [f(i) for f in (half, leaf, half_arch) for i in range(4)] + [runner(), ends(), details(), glimmer(), flame('gas_brass', 'glow-brass'), flame('gas_petrol', 'glow-petrol')]
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(DRAFT, 'longhall.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements']]; total = calls = 0
    for o in pieces:
        t, n, mats = sum(len(f.vertices) - 2 for f in o.data.polygons), used.count(o.name), [m.name for m in o.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {len(o.data.vertices)} corners, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces, {len(used)} placements')
    must(total <= 100000, f'{total} triangles'); must(calls <= 35, f'{calls} draw calls'); must(mb < 1.0, f'{mb:.2f} MB')
    by_name = {o.name: o for o in pieces}
    check_file(out, layout); check_world(layout, by_name)
    print('ARCHES z', [round(-d, 3) for d in ARCHES]); print('BAYS middle z', [round(-d, 3) for d in MIDDLE]); print('DOORS open (m)', OPEN)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'longhall-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('longhall.glb', 'longhall-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
    for o in pieces: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'longhall.blend'), compress=True)


if __name__ == '__main__':
    main()
