"""The Connecting Rooms: one hotel bedroom, made three times, one behind the other. Run with

    blender --background --factory-startup --threads 3 --python blender/bedrooms_room.py

Same conventions as library.py, whose piece builder and flood fill are reused: pieces are modelled at the origin (metres,
Z up, front toward -Y = +Z in the game). A room is 10 m of the plan; inside it u = 0..10 is the distance from its own
start, and the pieces `bedroom` and `details_*` have their origin in its middle (x, y = u - 5). What is the same in all
three rooms is the one piece `bedroom`; what is only in one of them is in `details_a`, `details_b` or `details_c`.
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
from exit_room import sheet
from seek_hall import weld
from hall_kit import grain, rings, seamless, woody

W, L, H = lib.W, lib.L, lib.H = 16.0, 30.0, 4.8
STEP = lib.STEP = .25
PI = math.pi
disc, quad, scaled = dr.disc, dr.quad, dr.scaled
WOOD, DARK, EDGE, BLACK = rgb('#5c3222'), rgb('#38201a'), rgb('#8c5c3a'), rgb('#120e0d')
PAPER, SPRIG, CARPET, CARPET2 = rgb('#50665c'), rgb('#94885e'), rgb('#33202a'), rgb('#452a30')
OCHRE, PLASTER, CREAM, LINEN = rgb('#75572f'), rgb('#7c7566'), rgb('#b3a481'), rgb('#beb294')
WINE, TEAL, PLUM, BRASS = rgb('#6d1a23'), rgb('#234846'), rgb('#4c2c40'), rgb('#b98c42')
SILVER, CHINA, GLASS, DUST = rgb('#9c9c96'), rgb('#c6bda9'), rgb('#7f979c'), rgb('#6a5c44')
BLUE, WARM = np.array([.55, .85, 1.5]), np.array([1.5, .85, .4])
F, B = .26, .20          # face of the outer walls before the boundary; half the thickness of the walls between the rooms
RAIL, CORN = 1.06, 4.26  # top of the panelling, underside of the cornice
UNDER = 4.72             # what stands on the ceiling stands here
BED = (2.12, .18)        # the bed's place in each room, and that of the ceiling's lamp
DRAFT = os.path.join(tempfile.gettempdir(), 'bedrooms-room-draft')
BAD = []


class Piece(lib.Piece):
    """The library's builder, but wood has grain (across the long way of every part) and brass is worn unevenly."""
    along = None

    def add(self, points, tones, ao=True):
        if ao and len(points) > 1:
            if self.mat == 'walnut' and self.along != 'none':
                size = [max(q[k] for q in points) - min(q[k] for q in points) for k in range(3)]
                axis = size.index(max(size)) if self.along is None else self.along
                tones = [grain(t, q, axis, 0, 0, .9) if woody(t) else t for q, t in zip(points, tones)]
            elif self.mat == 'silver': tones = [t * (.92 + .45 * noise.noise(Vector(q) * 7)) for q, t in zip(points, tones)]
        return super().add(points, tones, ao)

    def turn(self, *a, **k):
        old, self.along = self.along, 2 if self.along is None else self.along
        super().turn(*a, **k); self.along = old

    def pipe(self, *a, **k):
        old, self.along = self.along, 'none'
        super().pipe(*a, **k); self.along = old


def boards(p, x0, x1, y0, y1, z, tone, n, seed):
    """A flat top cut from one board, its growth rings running along x."""
    lines = rings(y0, y1, n, seed); first = p.add([(x, y, z) for y, _ in lines for x in (x0, x1)], [tone * m * (1.08 if x == x0 else .9) for _, m in lines for x in (x0, x1)])
    for j in range(len(lines) - 1): k = first + 2 * j; p.tie((k, k + 1, k + 3, k + 2))


def must(ok, what):
    if not ok: BAD.append(what)


def done(p, reach=.45, floor=.28, lamps=(), grime=.8, flame='glow-lamp', stand=True):
    p.mats = [flame if m == 'glow-flame' else m for m in p.mats]
    if stand: p.points = [Vector((q.x, q.y, max(0, q.z))) for q in p.points]
    return weld(p.build(reach, floor, lamps), grime, .30)


def smooth(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def fuzz(x, y, seed=0): return noise.fractal(Vector((x, y, seed * 3.7)), 1.0, 2.0, 3)


# ---------------------------------------------------------------- walls. Frame: the wall's face at y = 0, the viewer at -Y
def dado(p, a, b):
    line = [(a, 0), (b, 0)]
    p.sweep(line, [(.06, 0), (.06, .17), (.03, .21, 1.4), (0, .23, 1.3)], DARK * 1.2, False)
    p.sweep(line, [(0, RAIL - .14, .7), (.045, RAIL - .10, 1.2), (.06, RAIL - .03, 1.5), (0, RAIL, 1.3)], WOOD * 1.1, False)
    with p.wall():
        quad(p, a, b, .20, RAIL - .06, 0, DARK)
        n = max(1, round((b - a) / .82)); w = (b - a) / n
        for k in range(n):
            if w <= .3: continue
            x, tone, half = a + (k + .5) * w, WOOD * (.92, 1.08, .98, 1.14, 1.02)[k % 5], (w - .13) / 2 - .09
            p.sweep(rect(w - .13, .55, x, .575), [(0, 0), (-.015, .03, 1.4), (-.045, .004, .7), (-.09, .024, 1.25)], tone)
            lines = rings(x - half, x + half, 1, k + 2) if half > .12 else [(x - half, 1.0), (x + half, .85)]; old, p.along = p.along, 1  # its field: two boards, the grain upright
            first = p.add([(u, v, .024) for u, _ in lines for v in (.39, .76)], [tone * 1.2 * m * t for _, m in lines for t in (.92, 1.06)]); p.along = old
            for j in range(len(lines) - 1): q = first + 2 * j; p.tie((q, q + 2, q + 3, q + 1))


def cornice(p, a, b):
    line = [(a, 0), (b, 0)]
    p.sweep(line, [(0, CORN, .7), (.05, CORN + .03, 1.4), (.05, CORN + .08, .9), (0, CORN + .10)], WOOD * 1.15, False)
    p.sweep(line, [(0, CORN + .10), (0, CORN + .26, .9), (.05, CORN + .28, 1.3), (.07, CORN + .36, .8), (.17, CORN + .41, 1.3), (.20, CORN + .48, 1.0), (.27, CORN + .52, 1.2), (.27, H - .005, 1.0)], PLASTER * .9, False)
    n = round((b - a) / .8)
    with p.wall():
        for k in range(n):
            x, y = a + (k + .5) * (b - a) / n, CORN + .18
            p.face([(x - .11, y, .006), (x, y - .05, .006), (x + .11, y, .006), (x, y + .05, .006)], BRASS * .55, False)


def hole_at(h, x):
    """The part of a wall taken by a hole at `x`: (low, high) or None. Holes: (x0, x1, low, spring, radius)."""
    x0, x1, low, spring, r = h
    return low, spring + (math.sqrt(max(0, r * r - (x - (x0 + x1) / 2) ** 2)) if r else 0)


def paper(p, a, b, holes=(), seed=1):
    """Striped wallpaper with a woven sprig, cut round the holes; it is faded, and darker where damp has come in."""
    w, eps = .32, 1e-4
    cuts = {a, b} | {k * w for k in range(math.ceil(a / w), math.floor(b / w) + 1)}
    for x0, x1, low, spring, r in holes: cuts |= {x0, x1} | ({(x0 + x1) / 2 + r * math.cos(k / 12 * PI) for k in range(13)} if r else set())
    cuts = sorted(c for c in cuts if a - eps <= c <= b + eps); cuts = [c for i, c in enumerate(cuts) if not i or c - cuts[i - 1] > .004]
    rows = [RAIL, RAIL + .45, 3.2, CORN]
    damp = lambda x, y: 1.06 - .42 * smooth(.42 + 1.7 * fuzz(x * .55, y * .5, seed) * smooth(min(x - a, b - x) / .8) + .4 * abs(y - 2.6) / 1.7)
    with p.wall():
        for xl, xr in zip(cuts, cuts[1:]):
            mid = (xl + xr) / 2; tone = PAPER * (1.0 if math.floor(mid / w) % 2 else 1.27)
            spans = [(RAIL, RAIL, CORN, CORN)]
            for h in holes:
                if h[0] < mid < h[1]:
                    (l0, h0), (l1, h1) = hole_at(h, xl), hole_at(h, xr); spans = [(RAIL, RAIL, max(RAIL, l0), max(RAIL, l1)), (h0, h1, CORN, CORN)]
            for l0, l1, h0, h1 in spans:
                for r0, r1 in zip(rows, rows[1:]):
                    q = [(xl, min(max(r0, l0), h0)), (xr, min(max(r0, l1), h1)), (xr, min(max(r1, l1), h1)), (xl, min(max(r1, l0), h0))]
                    if q[3][1] - q[0][1] + q[2][1] - q[1][1] > .003: p.face([(x, y, 0) for x, y in q], [tone * damp(x, y) for x, y in q])
        for k in range(math.ceil(a / w), math.floor(b / w)):
            if k % 2: continue
            x = (k + .5) * w
            if x < a + .1 or x > b - .1: continue
            for j in range(5):
                y = 1.42 + j * .62 + (.31 if k % 4 else 0)
                if y > CORN - .16 or any(h[0] - .24 < x < h[1] + .24 and h[2] - .3 < y < h[3] + h[4] + .26 for h in holes): continue
                t = SPRIG * (.62 + .25 * fuzz(x, y, 9))
                at = lambda pts: [(x + u * .62, y + v * .62, .004) for u, v in pts]
                p.face(at([(0, -.06), (.055, .08), (0, .25), (-.055, .08)]), t, False)
                for s in (-1, 1): p.face(at([(0, -.10), (s * .13, -.02), (s * .17, .12), (s * .06, .03)][::s]), t * .8, False)


CASING = [(.17, 0, .7), (.17, .045, 1.1), (.13, .075, 1.6), (.045, .05, .9), (.02, .06, 1.5), (0, .03, 1.1)]
HEAD = [(-.10, 1.32), (-.03, 1.26), (.05, 1.29), (.065, 1.335), (.055, 1.365), (.10, 1.405), (.072, 1.45), (.075, 1.52), (.03, 1.60), (-.06, 1.61), (-.13, 1.55), (-.145, 1.44)]


def portrait():
    """A small oval frame with a head cut from black paper, as guests used to buy them. Origin on the wall, in its middle."""
    p = Piece('portrait'); x, y, way, s = 0, 0, 1, 1.2
    with p.wall(): cut_paper(p, x, y, way, s)
    return done(p, stand=False, grime=0)


def cut_paper(p, x, y, way=1, s=1.0):
    ring = [(x + .15 * s * math.cos(a), y + .20 * s * math.sin(a)) for a in (k / 14 * math.tau for k in range(14))]
    p.sweep(ring, [(.035, 0, .7), (.03, .025, 1.3), (-.005, .03, 1.5), (-.012, .008, .8)], BRASS * .8, cap=False)
    p.face([(u, v, .006) for u, v in ring], CREAM * .75)
    q = [(x + way * (u + .02) * .62 * s, y + (v - 1.42) * .62 * s, .009) for u, v in [(-.17, 1.17), (.12, 1.17), (.09, 1.23), *HEAD[2:], (-.09, 1.30), (-.08, 1.22)]]
    p.face(q if way > 0 else q[::-1], BLACK, False)


def picture_scene(p):
    """The first room, painted from its door. Drawn on x -.95..95, y -.65...65 round the middle."""
    z = [0.0]
    def flat(pts, tone):
        z[0] += .0012; pts = [(a * .95, b * .65, z[0]) for a, b in pts]
        if sum(q[0] * r[1] - r[0] * q[1] for q, r in zip(pts, pts[1:] + pts[:1])) < 0: pts = pts[::-1]
        p.face(pts, tone, False)
    old = np.array([.30, .20, .10])
    flat([(-1, -1), (1, -1), (1, 1), (-1, 1)], old * .22)
    flat([(-1, -1), (1, -1), (.55, -.25), (-.55, -.25)], [CARPET * 1.0, CARPET * 1.0, CARPET2 * 1.6, CARPET2 * 1.6])
    flat([(-.55, .55), (.55, .55), (1, 1), (-1, 1)], [PLASTER * .55, PLASTER * .55, PLASTER * .2, PLASTER * .2])
    flat([(-1, -1), (-.55, -.25), (-.55, .55), (-1, 1)], [PAPER * .35, PAPER * .8, PAPER * .8, PAPER * .35]); flat([(1, -1), (1, 1), (.55, .55), (.55, -.25)], [PAPER * .35, PAPER * .35, PAPER * .8, PAPER * .8])
    flat([(-.55, -.25), (.55, -.25), (.55, .55), (-.55, .55)], [PAPER * 1.0 + old * .3, PAPER + old * .5, PAPER + old * .3, PAPER * .9])
    flat([(-.55, -.25), (.55, -.25), (.55, -.05), (-.55, -.05)], DARK * 1.3)
    flat([(-.45, -.25), (-.15, -.25), (-.15, .31), (-.45, .31)], WOOD * 1.7); flat([(-.42, -.25), (-.18, -.25), (-.18, .28), (-.42, .28)], BLACK)
    flat([(.13 * math.cos(a), .17 + .24 * math.sin(a)) for a in (k / 6 * PI for k in range(7))], WOOD * 1.5); flat([(.10 * math.cos(a), .18 + .20 * math.sin(a)) for a in (k / 6 * PI for k in range(7))], BLACK * 1.5)
    flat([(-.90, -.22), (-.70, -.08), (-.70, .46), (-.90, .60)], WINE * .7); flat([(-.805, -.15), (-.79, -.14), (-.79, .53), (-.805, .54)], np.array([.45, .62, .85]))
    flat([(-.16, -1), (.16, -1), (-.04, -.55), (-.23, -.25), (-.36, -.25), (-.20, -.55)], WINE * 1.1)
    flat([(.13, -.30), (.47, -.30), (.47, .02), (.42, .07), (.18, .07), (.13, .02)], BRASS * .8)
    flat([(.12, -.55), (.64, -.55), (.46, -.24), (.14, -.24)], [WINE * 1.2, TEAL * 1.5, LINEN * .9, LINEN * .9]); flat([(.12, -.84), (.64, -.84), (.64, -.55), (.12, -.55)], [LINEN * .25, LINEN * .25, WINE * .9, WINE * .9])
    for a in (.07, .53): flat([(a - .035, -.32), (a + .035, -.32), (a + .035, -.12), (a - .035, -.12)], WOOD); flat([(a - .09, -.09), (a, -.17), (a + .09, -.09), (a, .08)], [np.array([.55, .30, .10])] * 4); flat([(a - .035, -.10), (a + .035, -.10), (a + .02, -.02), (a - .02, -.02)], np.array([1, .75, .4]))


def picture_person(p, near):
    """Somebody in the painted room: far off in the opening, or close behind the glass."""
    skin = np.array([.42, .36, .28])
    if near: cx, foot, s, z = -.05, -.64, 1.0, .046
    else: cx, foot, s, z = -.285, -.165, .285, .042
    at = lambda pts, k: [(cx + u * s, foot + v * s, z + k * .0015) for u, v in pts]
    p.face(at([(-.21, 0), (.21, 0), (.19, .40), (.16, .72), (.07, .80), (-.07, .80), (-.16, .72), (-.19, .40)], 0), BLACK * .8, False)
    p.face(at([(-.115, .70), (.115, .70), (.13, .95), (.09, 1.09), (0, 1.13), (-.09, 1.09), (-.13, .95)], 1), BLACK * .5, False)
    p.face(at([(0, .82), (.055, .87), (.068, .97), (.04, 1.05), (0, 1.07), (-.04, 1.05), (-.068, .97), (-.055, .87)], 2), skin, False)
    if near:
        for a in (.07, .53): p.face([((a + u) * .95, v, z - .002) for u, v in ((-.10, -.058), (0, -.125), (.10, -.058), (0, .06))], BLACK * 2.2, False)  # its lamps are out


# ---------------------------------------------------------------- the room that is made three times
CLOCK = (5.55, 4.42)


def carpet_tone(x, y):
    """Trodden paler along the way, unfaded where the bed stands."""
    inside = lambda cx, cy, hx, hy, soft: smooth(1 - max(0, max(abs(x - cx) - hx, abs(y - cy) - hy)) / soft)
    edge = smooth(min(7.8 - abs(x), 4.9 - abs(y)) / 1.1)
    return (.62 + .38 * edge) * (1 - .62 * inside(BED[0], BED[1], .9, 1.0, .55)) * (1.0 + .25 * fuzz(x * .8, y * .8, 4))


def carpet(p):
    c = .8
    for i in range(20):
        for j in range(12):
            x, y = -8 + (i + .5) * c, -4.8 + (j + .5) * c; h = c / 2
            mids, corners = [(x, y - h), (x + h, y), (x, y + h), (x - h, y)], [(x + h, y - h), (x + h, y + h), (x - h, y + h), (x - h, y - h)]
            t = lambda q, tone: tone * carpet_tone(*q)
            for k in range(4):
                a, b, m = mids[k], mids[(k + 1) % 4], corners[k]
                p.face([(*a, .004), (*m, .004), (*b, .004)], [t(a, CARPET2), t(m, OCHRE * .55), t(b, CARPET2)], False)
                p.face([(x, y, .004), (*a, .004), (*b, .004)], [t((x, y), rgb('#5a2a2c') if (i + j) % 2 else rgb('#3a3036')), t(a, CARPET), t(b, CARPET)], False)


def window(p):
    """Tall arched window on the left wall. Drawn curtains hang before it in two of the rooms."""
    hole = arch(1.9, 2.6, 0, 1.1, 12, .95)
    with p.wall():
        p.sweep(hole, [(.15, 0), (.15, .05, 1.3), (.05, .08, 1.6), (0, .04, 1.2), (0, -.20, .7)], WOOD)
        p.box((2.3, .07, .15), (0, 1.09, .075), EDGE, 'D')
        p.mat = 'glow-moon'; p.face([(a, b, -.19) for a, b in hole], CHINA, False); p.mat = 'walnut'
        night = np.array([.010, .016, .030])
        p.face([(a, b, -.186) for a, b in [(-.95, 1.1), (.95, 1.1), (.95, 1.55), (.7, 1.75), (.55, 1.5), (.3, 1.6), (.1, 1.42), (-.2, 1.55), (-.45, 1.9), (-.6, 1.6), (-.95, 1.7)]], night, False)
        for path, r in (([(-.95, 1.9, -.17), (-.5, 2.4, -.17), (-.25, 2.95, -.17), (.25, 3.35, -.17)], .045), ([(-.5, 2.4, -.17), (.05, 2.55, -.17), (.45, 2.45, -.17)], .026), ([(-.25, 2.95, -.17), (-.45, 3.3, -.17), (-.3, 3.6, -.17)], .022), ([(.05, 2.55, -.17), (.3, 2.85, -.17), (.62, 2.9, -.17)], .018)): p.pipe(path, lambda t: r * (1 - .6 * t), night, 3)
        for x in (-.32, .32): p.box((.05, 2.55, .05), (x, 2.4, -.13), DARK * 1.2, 'FBD')
        for y in (1.62, 2.16, 2.75): p.box((1.9, .05, .05), (0, y, -.13), DARK * 1.2, 'DLR')
        p.mat = 'silver'
        p.pipe([(-1.32, 3.98, .14), (1.32, 3.98, .14)], .022, BRASS, 6)
        for s in (-1, 1):
            with p.moved((s * 1.32, 3.98, .14), (0, s * 90, 0)): p.turn([(.022, 0, .8), (.05, .03, 1.3), (.055, .07, 1.5), (0, .15, 1.2)], BRASS, 7)
            p.pipe([(s * 1.16, 3.98, 0), (s * 1.16, 3.98, .14)], .014, BRASS, 4)
        p.mat = 'walnut'


def bath_door(p, x):
    """A hand's width open, on black. Hinge on the left, seen from the room."""
    w, h = 1.0, 2.35; black = np.array([.002, .002, .002])
    with p.wall():
        p.sweep([(x + w / 2, 0), (x + w / 2, h), (x - w / 2, h), (x - w / 2, 0)], [*CASING, (0, -.24, .5)], WOOD, False)
        p.box((w + .46, .10, .12), (x, h + .22, .06), WOOD * 1.1, 'D'); p.box((w + .56, .05, .16), (x, h + .295, .08), EDGE, '')
        quad(p, x - w / 2, x + w / 2, 0, h, -.245, black, False)
        with p.moved((x - w / 2 + .01, 0, -.045), (0, 8, 0)):
            lw = .885; p.box((lw, h - .02, .04), (lw / 2, h / 2, -.02), WOOD * .9, 'BD')
            for px in (.24, .645):
                for y0, y1 in ((.16, .92), (1.06, 2.18)): p.sweep(rect(.30, y1 - y0, px, (y0 + y1) / 2), [(0, .001), (-.012, .014, 1.5), (-.03, -.004, .6), (-.07, .008, 1.2)], WOOD, cap=1.05)
            p.mat = 'silver'; p.face([(lw - .085, .93, .002), (lw - .035, .93, .002), (lw - .035, 1.10, .002), (lw - .085, 1.10, .002)], BRASS * .8)
            with p.moved((lw - .06, 1.03, 0)): p.turn([(.012, 0), (.012, .03), (.030, .045, 1.3), (.026, .07, 1.5), (0, .078, 1.3)], BRASS, 8)
            p.mat = 'walnut'


def tub(p):
    """Roll-top bath on claw feet, long side along X, full of dark water."""
    n = 20; rows = []
    for (a, b, z, t) in ((.52, .20, .15, .7), (.68, .30, .19, .8), (.78, .355, .36, 1), (.83, .38, .56, 1.05), (.90, .435, .62, 1.6), (.885, .42, .655, 1.9), (.83, .375, .64, 1.6), (.77, .335, .45, .9)):
        tone = (TEAL * .8 if z < .6 and a > .8 or z < .4 else CHINA * .55) * t
        rows.append(p.add([(math.copysign(abs(math.cos(q)) ** .72, math.cos(q)) * a, math.copysign(abs(math.sin(q)) ** .8, math.sin(q)) * b, z + (.10 * max(0, -math.cos(q)) ** 3 if z > .5 else 0)) for q in (k / n * math.tau for k in range(n))], [tone] * n))
    for a, b in zip(rows, rows[1:]):
        for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k))
    p.face([(math.copysign(abs(math.cos(q)) ** .72, math.cos(q)) * .78, math.copysign(abs(math.sin(q)) ** .8, math.sin(q)) * .345, .50) for q in (k / n * math.tau for k in range(n))], np.array([.010, .016, .018]), False)
    p.mat = 'silver'
    for x in (-.56, .56):
        for y in (-.24, .24): p.pipe([(x * .9, y * .8, .24), (x * 1.05, y * 1.15, .15), (x * 1.0, y * 1.1, .07), (x * 1.08, y * 1.3, .0)], lambda t: .042 - .012 * t + (.012 if t > .9 else 0), BRASS * .75, 5)
    for y in (-.09, .09):
        p.pipe([(.97, y, 0), (.97, y, .78), (.86, y, .80)], .016, BRASS, 5)
        with p.moved((.97, y, .78)): p.turn([(.02, 0), (.024, .03, 1.3), (.045, .045, 1.5), (.045, .06, 1.2), (0, .066, 1.4)], BRASS, 6)
    p.pipe([(.97, -.09, .72), (.97, .09, .72)], .014, BRASS, 5); p.pipe([(.97, 0, .72), (.93, 0, .86), (.80, 0, .86), (.77, 0, .76)], .018, BRASS, 6)
    p.mat = 'walnut'
    hang = [(-.40, .23), (-.43, .55), (-.455, .665), (-.41, .69), (-.35, .62)]  # a towel over the side
    for (y0, z0), (y1, z1) in zip(hang, hang[1:]): quad3 = [(-.30, y0, z0), (.05, y0, z0), (.05, y1, z1), (-.30, y1, z1)]; p.face(quad3, CREAM * (.8 if z0 < .3 else 1.1))


def washstand(p):
    """Marble top, tiled back, jug and basin."""
    for x in (-.50, .50):
        for y in (-.19, .19):
            with p.moved((x, y, 0)): p.turn([(.02, 0), (.034, .05, 1.3), (.022, .10), (.036, .30, 1.2), (.026, .44), (.040, .52, 1.4), (.035, .60)], WOOD, 6)
    p.sweep(rect(1.12, .50), [(-.02, .57, .6), (-.02, .74), (.01, .75, 1.2)], WOOD); p.box((1.0, .40, .035), (0, 0, .20), WOOD, 'D')
    p.sweep(rect(1.18, .54), [(-.02, .75, .7), (0, .76, .9), (0, .785, 1.3), (-.02, .795, 1.4)], CHINA * .72, cap=1.0)
    with p.wall((0, -.23, 0)):
        for x in (-.27, .27): p.sweep(rect(.48, .12, x, .655), [(0, 0), (-.01, .018, 1.4), (-.03, .012, 1)], WOOD, cap=1.1)
    with p.wall((0, .25, 0)):
        p.sweep([(-.56, .79), (.56, .79), (.56, 1.12), (.30, 1.22), (-.30, 1.22), (-.56, 1.12)], [(0, 0), (0, .05, 1.3), (-.04, .05, 1.4), (-.045, .03, .7)], WOOD, cap=False)
        for k in range(4): x = -.51 + k * .255; quad(p, x + .004, x + .251, .84, 1.085, .034, (TEAL * 1.2 if k % 2 else CHINA * .55), False); p.face([(x + .13, .90, .036), (x + .19, .96, .036), (x + .13, 1.03, .036), (x + .07, .96, .036)], CHINA * .6 if k % 2 else TEAL, False)
    with p.moved((-.02, -.02, .795)):
        p.turn([(.10, 0, .7), (.17, .045, .9), (.215, .115, 1.3), (.20, .118, 1.5), (.13, .05, .8), (0, .035, .8)], CHINA * .9, 14)
        with p.moved((.03, .02, .04)):
            p.turn([(.055, 0, .7), (.095, .07, 1), (.092, .14, 1.1), (.050, .22, .9), (.055, .27, 1.4), (.042, .265, .5), (0, .20, .2)], CHINA, 10)
            p.pipe([(.05, 0, .24), (.12, 0, .23), (.13, 0, .15), (.09, 0, .09)], .011, CHINA, 4); p.face([(-.04, -.03, .255), (-.095, 0, .285), (-.04, .03, .255)], CHINA)
    p.box((.12, .08, .02), (.42, -.10, .805), CHINA * .8, 'D'); p.box((.07, .045, .02), (.42, -.10, .822), rgb('#8a6a5a'), 'D')
    with p.moved((0, 0, .218)): p.turn([(.12, 0, .7), (.14, .03), (.15, .24, 1.1), (.16, .27, 1.4), (.13, .27, .4), (0, .20, .2)], CHINA * .75, 10)


def tall_clock(p):
    """Long-case clock, 2.5 m, without its hands: those are in the details of the first two rooms."""
    p.sweep(rect(.62, .38, 0, .19), [(0, 0), (0, .10), (-.02, .13, 1.4), (-.02, .56), (0, .60, 1.4), (-.07, .68, 1.2)], WOOD)
    p.sweep(rect(.48, .30, 0, .21), [(0, .66), (0, 1.62), (.03, 1.66, 1.3), (.07, 1.70, 1.4), (.07, 1.73, 1.2)], WOOD, cap=1.0)
    p.sweep(rect(.60, .37, 0, .19), [(-.01, 1.73, .8), (-.01, 2.22), (.03, 2.25, 1.4), (.03, 2.30, 1.2)], WOOD, cap=.8)
    with p.wall((0, .02, 0)): p.sweep(rect(.46, .34, 0, .34), RAISED[:4], WOOD, cap=1.15)
    with p.wall((0, .06, 0)):
        p.sweep(arch(.30, .82, 0, .74, 8), [(.03, .001), (.025, .02, 1.4), (0, .02, 1.5), (-.012, .004, .7)], WOOD)
        p.face([(a, b, .004) for a, b in arch(.28, .80, 0, .75, 8)], BLACK * .8)
        p.mat = 'silver'; p.pipe([(0, 1.5, .012), (.02, .98, .012)], .006, BRASS, 3); p.face([(.02 + .055 * math.cos(a), .95 + .055 * math.sin(a), .014) for a in (k / 10 * math.tau for k in range(10))], BRASS * 1.2, False); p.mat = 'walnut'
    with p.wall((0, .015, 0)):
        p.sweep([(.20 * math.cos(a), 1.98 + .20 * math.sin(a)) for a in (k / 18 * math.tau for k in range(18))], [(.025, 0), (.02, .02, 1.4), (-.005, .022, 1.6), (-.012, .006, .7)], BRASS)
        p.face([(.195 * math.cos(a), 1.98 + .195 * math.sin(a), .006) for a in (k / 18 * math.tau for k in range(18))], CREAM * 1.15)
        for k in range(12):
            a = k / 12 * math.tau; c, s, w = math.cos(a), math.sin(a), .006 if k % 3 else .011
            p.face([(c * .135 + s * w, 1.98 + s * .135 - c * w, .008), (c * .175 + s * w, 1.98 + s * .175 - c * w, .008), (c * .175 - s * w, 1.98 + s * .175 + c * w, .008), (c * .135 - s * w, 1.98 + s * .135 + c * w, .008)], BLACK, False)
        p.sweep([(-.32, 2.30), (.32, 2.30), (.32, 2.36), (.20, 2.44), (.07, 2.47), (0, 2.42), (-.07, 2.47), (-.20, 2.44), (-.32, 2.36)], [(0, -.20), (0, .02, 1.3), (-.015, .035, 1.6), (-.03, .015, .8)], WOOD * 1.1, cap=1.0)
        keyhole(p, 0, 2.52, .38, False)


def ceiling(p):
    with p.moved((0, 0, H - .02), (180, 0, 0)):
        sheet(p, -8, 8, -4.85, 4.85, 0, 12, 8, lambda x, y: PLASTER * (.95 - .45 * smooth(.45 + 1.5 * fuzz(x * .5, y * .5, 6)) - .25 * smooth(1 - math.hypot(x, y) / 1.6)))
        for i in range(5):
            for j in range(3): p.sweep(rect(2.94, 2.94, -6.4 + 3.2 * i, -3.2 + 3.2 * j), [(.03, 0, .8), (.015, .028, 1.3), (-.03, .028, 1.1), (-.05, 0, .7)], PLASTER)
        p.turn([(.84, 0, .8), (.80, .045, 1.3), (.62, .03, .8), (.56, .075, 1.4), (.34, .05, .9), (.26, .10, 1.4), (.12, .10, 1), (0, .10, 1)], PLASTER * 1.05, 24, flute=.07)


def side(p, right):
    """One long wall: x -5..5 in its own frame."""
    if right:
        x = 3.2
        dado(p, 1.6, x - .67); dado(p, x + .67, 4.8); cornice(p, 1.6, 4.8)
        paper(p, 1.6, 4.8, [(x - .5, x + .5, 0, 2.35, 0)], 3); bath_door(p, x)
        with p.wall():
            for a, b in ((x - .68, x - .5), (x + .5, x + .68)): quad(p, a, b, 0, RAIL, 0, DARK)
            with p.moved((0, 2.32, .012)): picture_scene(p)
            p.sweep(rect(1.90, 1.30, 0, 2.32), [(.15, 0, .6), (.15, .05, .9), (.10, .10, 1.5), (.06, .06, .8), (.03, .08, 1.5), (-.005, .03, .8), (-.01, .012, .6)], BRASS * .85)
            for sx in (-1, 1):
                for sy in (-1, 1): p.pipe([(sx * 1.10, 2.32 + sy * .52, .07), (sx * 1.13, 2.32 + sy * .74, .09), (sx * .92, 2.32 + sy * .80, .07)], lambda t: .045 * math.sin(.4 + 2.3 * t), BRASS, 4)
        with p.moved((-.02, -.34, 0)): washstand(p)
    else:
        dado(p, -1.6, 1.6); cornice(p, -1.6, 1.6); paper(p, -1.6, 1.6, [(-.95, .95, 1.1, 2.75, .95)], 5); window(p)
        with p.moved((3.35, -.50, 0)): tub(p)
        with p.moved((-4.25, -.52, 0)): plant(p)


def bay():
    """3.2 m of plain wall: panelling, striped paper, cornice. Origin on its face."""
    p = Piece('bay'); dado(p, -1.6, 1.6); cornice(p, -1.6, 1.6); paper(p, -1.6, 1.6, (), 2)
    return seamless(done(p, grime=0), 1.6)


def plant(p):
    """An aspidistra on a turned stand."""
    p.turn([(.17, 0, .7), (.17, .03, 1.3), (.05, .07), (.075, .20, 1.2), (.04, .34), (.05, .50, 1.1), (.15, .56, 1.3), (.16, .59, 1.4), (0, .59, 1)], WOOD, 9)
    p.turn([(.11, .59, .7), (.17, .72, 1), (.165, .82, 1.1), (.18, .84, 1.5), (.15, .835, .7), (0, .80, .2)], TEAL * 1.5, 11)
    r = random.Random(4)
    for k in range(15):
        a = k * 2.4 + r.uniform(-.2, .2); c, s = math.cos(a), math.sin(a); long, up, w = r.uniform(.30, .52), r.uniform(.30, .62), r.uniform(.045, .07); tone = rgb('#33492c') * r.uniform(.55, 1.1); rows = []
        for t, q in ((0, .3), (.35, .8), (.7, 1), (1, .1)):
            h = .80 + up * math.sin(t * 2.3) * (1 - .15 * t); d = .04 + long * t ** 1.2
            rows.append([(c * d - s * w * q, s * d + c * w * q, h), (c * d, s * d, h - .02), (c * d + s * w * q, s * d - c * w * q, h)])
        for flip in (0, 1):
            ids = [p.add(q, [tone * 1.2, tone * .7, tone * 1.0], False) for q in rows]
            for u, v in zip(ids, ids[1:]):
                for i in (0, 1): q = (u + i, u + i + 1, v + i + 1, v + i); p.tie(q[::-1] if flip else q)


def bedroom():
    p = Piece('bedroom')
    with p.moved((-8 + F, 0, 0), (0, 0, 90)): side(p, False)
    with p.moved((8 - F, 0, 0), (0, 0, -90)): side(p, True)
    carpet(p); ceiling(p)
    with p.moved((CLOCK[0], CLOCK[1], 0)): tall_clock(p)
    return done(p, .5, .28, grime=0)


def doorwall():
    """The middle 3.2 m of an end wall, round the door."""
    p = Piece('doorwall')
    with p.moved((0, -F, 0)):
        cornice(p, -1.6, 1.6); paper(p, -1.6, 1.6, [(-1.2, 1.2, 0, 3.5, 0)], 7)
        with p.wall():
            for s in (-1, 1):
                a, b = sorted((s * 1.2, s * 1.6)); quad(p, a, b, 0, RAIL, 0, DARK)
                p.face([(s * 1.2, 0, -F), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, -F)][::s], DARK)
            p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -F), (-1.2, 3.5, -F)][::-1], DARK * .7)
    return done(p, grime=0)


def partition():
    """The wall between two rooms, x -4.8..1.6 (bays carry it on): a wide opening on one side, and in the middle a fan light
    that something has flown through."""
    p = Piece('partition'); r = random.Random(8)
    fan = arch(2.2, 1.6, 0, 2.4, 14, 1.1)
    for turn, ox in ((0, -3.5), (180, 3.5)):
        with p.moved((0, -B if turn == 0 else B, 0), (0, 0, turn)):
            x0, x1 = ox - 1.3, ox + 1.3; a, b = (x0, 1.6) if ox < 0 else (-1.6, x1)
            dado(p, *((x1 + .16, 1.6) if ox < 0 else (-1.6, x0 - .16))); cornice(p, a, b)
            paper(p, a, b, [(x0, x1, 0, 3.6, 0), (-1.1, 1.1, 2.4, 2.9, 1.1)], 11 + turn)
            with p.wall():
                quad(p, *((x1, x1 + .17) if ox < 0 else (x0 - .17, x0)), 0, RAIL, 0, DARK)
                p.sweep([(x1, 0), (x1, 3.6), (x0, 3.6), (x0, 0)], [*CASING, (0, -B, .75)], WOOD, False)
                for x in (x0 - .10, x1 + .10):
                    p.box((.20, .26, .10), (x, .13, .05), WOOD, 'BD')
                    p.sweep(rect(.19, .20, x, 3.70), [(0, 0), (0, .09, 1.2), (-.03, .10, 1.5), (-.05, .07, .8)], WOOD, cap=1.2)
                p.box((2.62, .15, .05), (ox, 3.72, .025), WOOD, 'BD')
                p.sweep([(x0 - .22, 3.80), (x1 + .22, 3.80), (x1 + .22, 3.88), (ox + .5, 3.95), (ox + .3, 4.05), (ox - .3, 4.05), (ox - .5, 3.95), (x0 - .22, 3.88)], [(0, 0), (0, .10, 1.3), (-.02, .13, 1.6), (-.045, .10, .8)], WOOD * 1.1, cap=1.0)
                with p.moved((0, 0, .05)): keyhole(p, ox, 3.80, 1.0)
                p.sweep(fan, [(.14, 0, .7), (.13, .05, 1.2), (.07, .07, 1.6), (.02, .035, .9), (0, .045, 1.4), (0, -B, .75)], WOOD)
                p.box((2.5, .06, .11), (0, 2.37, .055), EDGE, 'B')
    p.face([(-4.8, -.23, .012), (-2.2, -.23, .012), (-2.2, .23, .012), (-4.8, .23, .012)], WOOD * .9)
    # The fan light: glazing bars broken off short, glass left in the frame.
    p.mat = 'silver'
    rim = lambda a, q: (q * 1.1 * math.cos(a), 2.9 + q * 1.1 * math.sin(a))
    def shard(pts, tone):
        for q in ([(x, -.01, z) for x, z in pts], [(x, .01, z) for x, z in reversed(pts)]): p.face(q, tone, False)
    for k in range(1, 8):
        a, long = k / 8 * PI, r.uniform(.10, .25)
        x, z = rim(a, 1); u, v = rim(a + r.uniform(-.07, .07), 1 - long); p.pipe([(x, 0, z), ((x + u) / 2, .0, (z + v) / 2), (u, r.uniform(-.05, .05), v)], .014, BRASS * .8, 4)
    for k in range(17):
        a, b = k / 17 * PI, (k + 1) / 17 * PI; m = a + (b - a) * r.uniform(.1, .9)
        pts = [rim(a, 1), rim(b, 1), rim(m, 1 - r.uniform(.05, .26))]; shard(pts[::-1] if False else [pts[1], pts[0], pts[2]][::-1], GLASS * r.uniform(.7, 1.5))
    for s in (-1, 1):
        for k in range(3): z = 2.42 + k * .17; q = [(s * 1.1, z), (s * 1.1, z + .16), (s * (1.1 - r.uniform(.05, .22)), z + r.uniform(0, .16))]; shard(q if s < 0 else q[::-1], GLASS * r.uniform(.7, 1.4))
    for k in range(9): x = -1.08 + k * .24; shard([(x, 2.4), (x + r.uniform(.1, .22), 2.4), (x + r.uniform(0, .2), 2.4 + r.uniform(.04, .16))], GLASS * r.uniform(.7, 1.4))
    p.mat = 'walnut'
    return done(p, grime=0)


WAY = [(0, .28), (0, 1.6), (-.35, 3.2), (-1.5, 5.2), (-2.8, 7.2), (-3.45, 9.0), (-3.5, 11.0), (-3.15, 13.0), (-2.2, 15.2), (-.5, 16.95), (1.5, 17.75), (3.05, 18.75), (3.5, 20.0), (3.35, 21.4), (2.5, 22.8), (1.2, 24.0), (.45, 25.4), (.08, 27.0), (0, 28.4), (0, 29.72)]


def runner():
    """One red carpet through all three rooms, from door to door. Origin at the middle of the plan."""
    p = Piece('runner')
    pts = curve([(x, d - 15, 0) for x, d in WAY], 2); n = len(pts); out = []
    for i, q in enumerate(pts): t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); out.append(Vector((t.y, -t.x, 0)))
    for a, b, ta, tb, z in ((-.66, -.62, .5, .9, 0), (-.62, -.56, BRASS * .5, None, 1), (-.56, 0, WINE * 1.05, WINE * .7, 1), (0, .56, WINE * .7, WINE * 1.05, 1), (.56, .62, BRASS * .5, None, 1), (.62, .66, .9, .5, 0)):
        rows = []
        for side_ in (a, b):
            tone = ta if side_ == a or tb is None else tb; tone = WINE * tone if isinstance(tone, float) else tone
            low = .008 if abs(side_) == .66 else .017
            rows.append(p.add([(q.x + o.x * side_, q.y + o.y * side_, low) for q, o in zip(pts, out)], [tone * (1 + .35 * fuzz(q.x + side_ * 2, q.y, 2)) for q in pts], False))
        for i in range(n - 1): p.tie((rows[0] + i, rows[1] + i, rows[1] + i + 1, rows[0] + i + 1))
    for i in range(1, n - 1):
        q, o = pts[i], out[i]; t = Vector((-o.y, o.x, 0)); at = lambda u, v, z: tuple(q + o * u + t * v + Vector((0, 0, z)))
        p.face([at(0, -.22, .020), at(.20, -.02, .020), at(0, .30, .020), at(-.20, -.02, .020)], BRASS * .42, False); p.face([at(0, -.13, .023), at(.12, -.01, .023), at(0, .19, .023), at(-.12, -.01, .023)], TEAL * .7, False)
        for s in (-1, 1) if i % 2 else (): p.face([at(s * .44, -.10, .020), at(s * .44 + .06, 0, .020), at(s * .44, .10, .020), at(s * .44 - .06, 0, .020)], BRASS * .35, False)
    return done(p, .1, 1, grime=.5)


# ---------------------------------------------------------------- the bed
def bedstead(p, n=6, fine=True):
    """Brass double bed, 1.9 x 2.2 m, foot toward -Y."""
    old, p.mat = p.mat, 'silver'
    for y, tall, arch_, rods in ((-1.10, .92, .16, 7), (1.10, 1.32, .34, 7)):
        for x in (-.95, .95):
            with p.moved((x, y, 0)): p.turn([(.045, 0, .8), (.045, .05), (.026, .07), (.032, .30, 1.1), (.050, .36, 1.4), (.032, .42), (.032, tall - .10, 1.1), (.055, tall - .06, 1.4), (.030, tall - .02), (.062, tall + .05, 1.5), (.045, tall + .10, 1.4), (0, tall + .125, 1.3)], BRASS, n)
        top = lambda x: tall - .10 + arch_ * (1 - (x / .95) ** 2) ** 1.0 + .05 * math.cos(x / .95 * PI * 2.0)
        m = 12 if fine else 6
        p.pipe([(-.95 + 1.9 * k / m, y, top(-.95 + 1.9 * k / m)) for k in range(m + 1)], .026, BRASS * 1.1, n - 1)
        low = .46; p.pipe([(-.95, y, low), (.95, y, low)], .020, BRASS, n - 1)
        for k in range(rods):
            x = -.72 + 1.44 * k / (rods - 1)
            if k == rods // 2 and fine: continue
            p.pipe([(x, y, low), (x, y, top(x))], .011, BRASS * .9, 3 if n < 6 else 4)
            if fine:
                with p.moved((x, y, (low + top(x)) / 2)): p.turn([(.011, -.035), (.026, 0, 1.5), (.011, .035)], BRASS, 5)
        if fine:
            c = (low + top(0)) / 2; s = 1.15 if tall > 1 else .75
            for turn in ((0,) if tall > 1 else (0, 180)):
                with p.moved((0, y, 0), (0, 0, turn)), p.wall((0, -.01, 0)): p.mat = 'silver'; keyhole(p, 0, c, s, False)
            for w in (-1, 1):
                for up in (-1, 1): p.pipe(curve([(w * .12 * s, y, c + up * .02), (w * .20 * s, y, c + up * .12 * s), (w * .15 * s, y, c + up * .24 * s), (w * .07 * s, y, c + up * .19 * s), (w * .12 * s, y, c + up * .14 * s)], 3), lambda t: .014 - .006 * t, BRASS * 1.1, 3)
            p.pipe([(0, y, low), (0, y, c - .17 * s)], .011, BRASS, 4); p.pipe([(0, y, c + .17 * s), (0, y, top(0))], .011, BRASS, 4)
    for x in (-.95, .95): p.pipe([(x, -1.1, .34), (x, 1.1, .34)], .022, BRASS * .8, 4)
    p.mat = old


PATCH = [WINE * 1.05, TEAL * 1.1, LINEN * .72, PLUM * 1.1, OCHRE * 1.15, rgb('#5e6a4a'), WINE * .8, LINEN * .55]


def quilt(p, f, nx, ny, seed, size=2, tame=0):
    """Patchwork: `f(u, v)` gives the point. Every patch is a little cushion."""
    r = random.Random(seed)
    for a in range(0, nx, size):
        for b in range(0, ny, size):
            tone = r.choice(PATCH); tone = (tone * (1 - tame) + rgb('#6a3f36') * tame) * r.uniform(.88, 1.12)
            first = p.add([f((a + i) / nx, (b + j) / ny) for j in range(size + 1) for i in range(size + 1)], [tone * (1.18 if 0 < i < size and 0 < j < size else .74) for j in range(size + 1) for i in range(size + 1)])
            for j in range(size):
                for i in range(size): k = first + j * (size + 1) + i; p.tie((k, k + 1, k + size + 2, k + size + 1))


def pillow(p, loc, rot, w=.72, d=.46, h=.20, tone=LINEN, dent=.0, nx=6, ny=5):
    with p.moved(loc, rot):
        for under in (0, 1):
            pts, tones = [], []
            for j in range(ny + 1):
                for i in range(nx + 1):
                    u, v = 2 * i / nx - 1, 2 * j / ny - 1; round_ = 1 - .10 * (u * u * v * v) ** 1.0 * -1 * .6 - .08 * (1 - abs(u)) * abs(v) - .08 * (1 - abs(v)) * abs(u)
                    z = ((1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** .6
                    if not under: z = z * (1 - dent * math.exp(-(u * u * 3 + v * v * 3))) + .06 * fuzz(u * 1.5, v * 1.5, w * 9)
                    pts.append((u * w / 2 * round_, v * d / 2 * round_, z * h * (.62 if not under else -.38))); tones.append(tone * (1.12 if not under else .8) * (.9 + .15 * z))
            first = p.add(pts, tones)
            for j in range(ny):
                for i in range(nx): k = first + j * (nx + 1) + i; q = (k, k + 1, k + nx + 2, k + nx + 1); p.tie(q[::-1] if under else q)


def over_edge(s, y, half=.93, top=.66, flare=.05):
    """Follows the bed across and then down its side."""
    if abs(s) <= half: return s, top - .05 * smooth((abs(s) - half + .12) / .12)
    k = abs(s) - half; return math.copysign(half + .03 + flare * min(1, k / .15) + .030 * math.sin(y * 10 + (s > 0)), s), top - .05 - k


def bedding(p, kind, fine=True):
    """Mattress, pleated valance, pillows and quilt. 'open': thrown back by someone who got up; 'lump': someone lies under it."""
    path = [(-.93, 1.05 - .16 * k) for k in range(14)] + [(-.93 + .155 * k, -1.05) for k in range(1, 13)] + [(.93, -1.05 + .16 * k) for k in range(1, 14)]
    if fine: dr.drape(p, path, .44, .035, 13, 4, .018, .02, False, LINEN * .62)
    p.sweep(rect(1.86, 2.10), [(0, .36, .5), (.012, .44), (0, .59, 1.05), (-.06, .64, 1.2)], LINEN * .8)
    n = 11 if fine and kind == 'open' else 8 if fine else 3
    hollow = lambda x, y: max(math.exp(-((x + .43) ** 2 / .030 + (y - .38) ** 2 / .030)), math.exp(-((x + .42) ** 2 / .026 + (y + .02) ** 2 / .050)), .55 * math.exp(-((x + .40) ** 2 / .022 + (y + .50) ** 2 / .16)))  # shoulders, hips, legs
    sheet_z = lambda x, y: .645 - .070 * hollow(x, y) + .016 * fuzz(x * 3, y * 3, 5) + .012 * math.sin(26 * x + 9 * y) * hollow(x * .9 - .05, y)
    first = p.add([(x, y, sheet_z(x, y)) for y in np.linspace(-1.0, 1.0, n + 1) for x in np.linspace(-.88, .88, n + 1)], [LINEN * (1.0 + .4 * fuzz(x * 2, y * 2, 3)) * (1 - .42 * hollow(x, y)) * (np.array([1.0, .93, .80]) if hollow(x, y) > .5 else 1) for y in np.linspace(-1.0, 1.0, n + 1) for x in np.linspace(-.88, .88, n + 1)])
    for j in range(n):
        for i in range(n): k = first + j * (n + 1) + i; p.tie((k, k + 1, k + n + 2, k + n + 1))
    if kind == 'open':
        end = lambda s: .34 - .80 * smooth((-s - .05) / .95)
        def f(u, v):
            s = -1.36 + 2.72 * u; y = -1.03 + (end(s) + 1.03) * v; x, z = over_edge(s, y); lie = 1 if abs(s) < .9 else .35
            return x, y + .03 * math.sin(s * 5) * v, max(.05, z + lie * (.055 * fuzz(x * 2.3, y * 2.3, 7) + .075 * smooth((v - .72) / .22) + .03 * math.sin(s * 7 + v * 5) * v) - .07 * smooth(1 - v / .08))
        quilt(p, f, *((16, 14) if fine else (8, 6)), 5)
        rows = []  # its lining, turned over
        for t, lift in ((0, .010), (.35, .062), (.8, .052), (1, .024)):  # it lies on the quilt all the way, also where both hang down the side
            m = 16 if fine else 8; row = []
            for i in range(m + 1):
                u = i / m; s = -1.36 + 2.72 * u; x, y, z = f(u, 1 - .30 * t / (end(s) + 1.03)); down = smooth((abs(s) - .84) / .16); puff = lift * (.6 if i in (0, m) else 1)
                row.append((x + math.copysign(puff * down, s), y + (.05 if t == 0 else 0), z + puff * (1 - down)))
            rows.append(p.add(row, [CREAM * (.75 if t in (0, 1) else 1.05)] * (m + 1)))
        for a, b in zip(rows, rows[1:]):
            for i in range(m): p.tie((b + i, b + i + 1, a + i + 1, a + i))
        g = dict(nx=6, ny=5) if fine else dict(nx=4, ny=4)
        pillow(p, (-.44, .74, .735), (7, 0, 9), dent=.75, **g); pillow(p, (.45, .80, .74), (14, 0, -5), **g)
        if fine:
            pillow(p, (.38, .66, .87), (24, 5, 12), .62, .42, .17, CREAM * .95)
            # a knitted blanket, dragged off over the edge; its corner lies on the floor
            across, along = (.22, .42, .62, .80, .93, 1.02, 1.15, 1.30, 1.46, 1.55, 1.68), 4
            spots = []
            for j in range(along + 1):
                for i, q in enumerate(across):
                    y = -.96 + .62 * j / along + .20 * (q - .22) * (.4 + .6 * j / along); low = min(q, 1.30)
                    x, _, z = f((low + 1.36) / 2.72, min(1, (y + 1.03) / (end(low) + 1.03))); x, z = x + .030 * smooth((q - .8) / .2), z + .038 + .010 * math.sin(i * 2.1 + j)
                    if q > 1.30: x, z = (x + .02, .30 - 1.55 * (q - 1.30)) if q < 1.50 else (x + .03 + (q - 1.5) * .9, .022 + .014 * (i % 2))
                    x += (.020 * math.sin(j * 2.2 + i * .4)) * (q > .9)
                    spots.append((x, y, max(.008, z)))
            m, yarn = len(across), (OCHRE * 1.05, TEAL * 1.1, CREAM * .62, WINE * 1.15, CREAM * .62, OCHRE * 1.05, TEAL * 1.1, WINE * 1.15, CREAM * .62, WINE * .8)
            for i in range(m - 1):  # every stripe is knitted in one colour and has corners of its own
                first = p.add([spots[j * m + i + side] for j in range(along + 1) for side in (0, 1)], [yarn[i] * (.74 if j in (0, along) else 1.10 if (i + j + side) % 2 else .92) for j in range(along + 1) for side in (0, 1)])
                for j in range(along): k = first + 2 * j; p.tie((k, k + 1, k + 3, k + 2))
    else:
        bones = [((.02, .74), (.04, .79), .125, .27), ((-.17, .47), (.20, .47), .14, .25), ((.02, .44), (.06, -.02), .17, .28), ((.27, .42), (.31, .0), .075, .21), ((-.25, .42), (-.14, .04), .075, .21), ((-.03, -.05), (-.08, -.70), .10, .22), ((.14, -.05), (.17, -.70), .10, .22), ((-.09, -.78), (-.10, -.81), .08, .34), ((.18, -.78), (.20, -.81), .08, .33)]
        def body(x, y):
            best = 0
            for (ax, ay), (bx, by), r, h in bones:
                t = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-9))); q = math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) / (r * 1.55)
                if q < 1: best = max(best, h * (1 - q * q) ** 1.1)
            return best
        def f(u, v):
            s = -1.36 + 2.72 * u; y = -1.03 + (1.76 + .05 * math.sin(s * 4)) * v; x, z = over_edge(s, y); lie = 1 if abs(s) < .9 else .3
            return x, y, max(.05, z + .02 + lie * (body(x, y) + .022 * fuzz(x * 3, y * 3, 2)) - .07 * smooth(1 - v / .06) - .04 * smooth((v - .95) / .05))
        quilt(p, f, 18, 16, 5, tame=.55)
        for x, a in ((-.52, 9), (.56, -7)): pillow(p, (x, .80, .73), (12, 0, a))
        hair = rgb('#17110f'); r = random.Random(12)  # the back of a head, and hair that is far too long
        with p.moved((.03, .80, .84), (-20, 0, 0)): p.turn([(.10, -.09, .7), (.125, -.02, 1), (.118, .05, 1.2), (.08, .10, 1.5), (0, .125, 1.7)], hair, 9)
        for k in range(11):
            y = .70 + k * .030; low = r.uniform(.12, .45); over = r.uniform(-.03, .03); t = hair * r.uniform(.9, 1.9)
            p.pipe([(-.02, .80 + (y - .84) * .4, .93 + over * .5), (-.24, y + over, .885), (-.55, y + .02 - over, .865 - .3 * abs(y - .84)), (-.86, y + over, .77 - .2 * abs(y - .84)), (-1.00, y - .02, .62), (-1.02, y + over * 2, low)], lambda q: .024 * (1 - q) ** .6 + .003, t, 3)


def lamp_shade(p, z, lit=False):
    """A pleated shade; the lit one is a skin round the other."""
    old, p.mat = p.mat, 'glow-lamp' if lit else 'walnut'; o = .006 if lit else 0
    p.turn([(.165 + o, z - o, .8), (.150 + o, z + .06, 1.1), (.080 + o, z + .20 + o, 1.2)], CREAM * .9, 12, flute=0 if lit else .05)
    if lit: p.turn([(.0, z - o), (.165 + o, z - o)], CREAM, 12); p.turn([(.08 + o, z + .20 + o), (0, z + .21 + o)], CREAM, 12)
    p.mat = old


def night(p):
    """Bedside table with its lamp (not lit), a glass and a book. The top is at .66."""
    p.sweep(rect(.44, .42), [(0, .16, .6), (0, .60), (.015, .61, 1.3), (.03, .64, 1.6), (.025, .66, 1.4)], WOOD)
    boards(p, -.245, .245, -.235, .235, .66, WOOD * 1.2, 3, 4)
    for x in (-.18, .18):
        for y in (-.17, .17): p.pipe([(x, y, .17), (x * 1.12, y * 1.12, .09), (x * 1.04, y * 1.04, 0)], lambda t: .030 - .012 * t, WOOD, 4)
    with p.wall((0, -.21, 0)):
        p.sweep(rect(.38, .11, 0, .53), [(0, 0), (-.01, .015, 1.4), (-.025, .01, 1)], WOOD, cap=1.1); p.sweep(arch(.38, .26, 0, .195, 6, .07), [(0, 0), (-.015, .015, 1.5), (-.04, .002, .6)], WOOD, cap=1.05)
        p.box((.03, .03, .025), (0, .53, .02), BRASS, 'D'); p.box((.03, .03, .025), (.14, .33, .015), BRASS, 'D')
    p.turn([(.085, .66, .8), (.085, .675, 1.4), (.03, .70, .9), (.055, .76, 1.3), (.050, .80, 1.1), (.014, .86, 1), (.014, 1.0, 1)], BRASS, 9)
    lamp_shade(p, .93)
    with p.moved((.155, -.10, .66)): p.turn([(.026, 0, .8), (.031, .10, 1.5), (.027, .098, .6), (0, .055, .6)], GLASS * .8, 7)
    dr.book_flat(p, -.13, -.09, .66, 14, .11, .16, .03, PLUM * 1.4)


def slippers(p):
    """Side by side, toes to -Y."""
    for x in (-.075, .075):
        sole = [(-.032, .13), (-.040, .06), (-.030, -.01), (-.044, -.08), (-.030, -.135), (.0, -.15), (.030, -.135), (.044, -.08), (.030, -.01), (.040, .06), (.032, .13), (0, .145)]
        with p.moved((x, 0, 0)):
            p.plate(sole, .018, WINE * .8); rows = []
            for y, w, h in ((.0, .040, .062), (-.05, .045, .056), (-.10, .040, .042), (-.145, .014, .022)): rows.append(p.add([(-w * math.cos(a), y, .012 + h * math.sin(a)) for a in (k / 4 * PI for k in range(5))], [WINE * (1.5 if y == 0 else 1.15)] * 5))
            for a, b in zip(rows, rows[1:]):
                for k in range(4): p.tie((a + k, b + k, b + k + 1, a + k + 1))
            with p.moved((0, -.05, .066)): p.turn([(.016, 0), (.012, .012, 1.4), (0, .016, 1.5)], CREAM, 5)


# ---------------------------------------------------------------- furniture
def seat(p, tone=TEAL):
    """A light bedroom chair, facing -Y."""
    for x in (-.18, .18):
        with p.moved((x, -.18, 0)): p.turn([(.013, 0), (.024, .10, 1.2), (.016, .22), (.026, .40, 1.3)], WOOD, 5)
        p.pipe([(x, .20, 0), (x, .18, .42), (x * 1.02, .21, .72), (x * 1.05, .27, 1.0)], .018, WOOD, 4)
    p.sweep(rect(.44, .42), [(-.02, .38, .6), (0, .40), (0, .43, 1.4), (-.03, .465, 1.2), (-.10, .475, 1.2)], tone, cap=1.2)
    for z, y in ((.96, .262), (.62, .20)): p.pipe([(-.19, y, z), (0, y + .02, z + .045), (.19, y, z)], .020, WOOD, 4)
    for x in (-.09, 0, .09): p.pipe([(x, .20, .64), (x, .225, .80), (x, .275, .99)], .010, WOOD, 3)


def dressing():
    """Dressing table with a three-part mirror, and its stool."""
    p = Piece('dressing')
    p.sweep(rect(1.34, .52), [(-.02, .70, .6), (0, .72, 1.1), (.01, .745, 1.6), (0, .765, 1.4)], WOOD)
    boards(p, -.67, .67, -.26, .26, .765, WOOD * 1.2, 4, 9)
    for s in (-1, 1):
        p.sweep(rect(.38, .46, s * .45, 0), [(0, .12, .6), (0, .70)], WOOD)
        for x in (s * .45 - .15, s * .45 + .15):
            for y in (-.19, .19): p.pipe([(x, y, .13), (x * 1.02, y * 1.1, .06), (x, y, 0)], lambda t: .026 - .01 * t, WOOD, 4)
        with p.wall((s * .45, -.23, 0)):
            for y in (.22, .40, .58):
                stuck = s > 0 and y == .40  # this one does not go in any more; a ribbon has caught in it
                with p.moved((0, 0, .030 if stuck else 0), (0, 0, 1.6 if stuck else 0)):
                    p.sweep(rect(.33, .155, 0, y + .01), [(0, -.03 if stuck else 0, .4), (-.01, .016, 1.5), (-.03, .008, .8)], WOOD * (.92 + .16 * ((y * 7 + s) % 1)), cap=1.1)
                    for x in (-.08, .08): p.box((.03, .02, .02), (x, y + .01, .02), BRASS, 'D')
                    if stuck: p.face([(.02, y + .088, -.005), (.045, y + .088, -.005), (.052, y + .090, .022), (.027, y + .090, .022)][::-1][::-1], WINE * 1.5, False); p.face([(.034, y - .10, .024), (.060, y - .085, .026), (.052, y + .090, .022), (.027, y + .090, .022)], WINE * 1.7, False)
    with p.wall((0, -.21, 0)): p.sweep(rect(.50, .10, 0, .645), [(0, 0), (-.01, .016, 1.4), (-.03, .008, 1)], WOOD, cap=1.1)
    def mirror(w, h, y0, dim, near):
        '''Old glass, black along its rim. Somebody stands in all three leaves, and in every leaf a step nearer.'''
        q = arch(w, h, 0, y0, 10, w * .42)
        p.sweep(q, [(.045, -.02, .6), (.045, .02, 1.1), (.02, .04, 1.7), (0, .02, .7), (-.008, .008, .5)], WOOD * 1.1); p.face([(a, b, -.02) for a, b in reversed(q)], DARK)
        p.mat = 'silver'; n = len(q); glass = np.array([.085, .100, .098]) * dim
        rim = p.add([(a, b, .006) for a, b in q], [glass * (.22 + .10 * (k % 2)) for k in range(n)], False)
        ring = p.add([(a * .78, y0 + h * .5 + (b - y0 - h * .5) * .84, .006) for a, b in q], [glass * (1.0 + .9 * (b - y0) / h) for a, b in q], False)
        for k in range(n): j = (k + 1) % n; p.tie((rim + k, rim + j, ring + j, ring + k))
        p.tie(range(ring, ring + n))
        for k in (0, 1): x = -w * .22 + k * w * .16; p.face([(x, y0 + h * .18, .008), (x + w * (.09 - .05 * k), y0 + h * .18, .008), (x + w * (.31 - .05 * k), y0 + h * .72, .008), (x + w * .22, y0 + h * .72, .008)], np.array([.17, .20, .20]) * dim, False)
        c, low, dark = w * .10, y0 + h * .10, np.array([.012, .014, .015])
        p.face([(c + a * near, low + b * near if b else y0 + .006, .0095) for a, b in ((-.112, 0), (.112, 0), (.100, .24), (.082, .315), (.030, .345), (.028, .385), (-.024, .385), (-.030, .345), (-.086, .310), (-.104, .23))], dark, False)
        with p.moved((c + .004 * near, low + .425 * near, 0), (0, 0, -9)): p.face([(.038 * near * math.cos(a), .056 * near * math.sin(a), .0100) for a in (k / 8 * math.tau for k in range(8))], dark * 1.2, False); p.face([(.026 * near * math.cos(a), -.004 + .040 * near * math.sin(a), .0104) for a in (k / 7 * math.tau for k in range(7))], np.array([.115, .110, .098]) * dim * (.5 + .5 * near), False)
        p.mat = 'walnut'
    with p.wall((0, .17, 0)): mirror(.50, .92, .80, 1, 1.05); keyhole(p, 0, 1.80, .5)
    for s in (-1, 1):
        with p.moved((s * .30, .17, 0), (0, 0, -s * 32)), p.wall((s * .18, 0, 0)): mirror(.32, .72, .80, .8, .78 if s < 0 else 1.22)
    r = random.Random(3)
    for x, y, t, h in ((-.52, .02, WINE, .13), (-.44, .10, GLASS, .17), (-.36, .0, OCHRE, .09), (.50, .06, TEAL, .15), (.42, -.04, GLASS, .10)):
        with p.moved((x, y, .765)): p.turn([(.024, 0, .8), (.030, h * .35, 1.2), (.010, h * .65), (.010, h * .8, 1), (.017, h * .88, 1.5), (0, h, 1.3)], t * 1.2, 6)
    p.box((.17, .05, .025), (.16, -.10, .778), SILVER * .7, 'D'); p.box((.05, .05, .02), (.29, -.10, .778), SILVER * .7, 'D')  # hair brush
    with p.moved((-.13, -.08, .765)): p.turn([(.07, 0, .8), (.075, .05, 1.2), (.05, .075, 1.4), (.02, .085, 1.2), (0, .10, 1.4)], CHINA * .8, 9)
    with p.moved((0, -.62, 0)):
        for x in (-.17, .17):
            for y in (-.12, .12):
                with p.moved((x, y, 0)): p.turn([(.013, 0), (.024, .10, 1.2), (.016, .20), (.026, .36, 1.2)], WOOD, 5)
        p.sweep(rect(.46, .36), [(-.02, .34, .6), (0, .36), (0, .40, 1.4), (-.03, .45, 1.2), (-.10, .465, 1.2)], WINE, cap=1.2)
    return done(p)


def cushion(p, pts, levels, tone):
    """A soft body over a closed outline: `levels` [(outward, height, brightness)] from its back to its front, corners shared."""
    n = len(pts); out = []
    for i in range(n): t = (Vector(pts[(i + 1) % n]) - Vector(pts[i - 1])).normalized(); out.append((t.y, -t.x))
    rows = [p.add([(x + u * o, y + v * o, z) for (x, y), (u, v) in zip(pts, out)], [tone * t] * n) for o, z, t in levels]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))
    p.tie(range(rows[-1], rows[-1] + n)); p.tie(reversed(range(rows[0], rows[0] + n)))


def armchair():
    """Buttoned wing chair with a lace cloth."""
    p = Piece('armchair'); cloth = TEAL * 1.15
    for x in (-.31, .31):
        with p.moved((x, -.33, 0)): p.turn([(.018, 0), (.030, .05, 1.4), (.022, .09), (.034, .17, 1.2)], WOOD, 6)
        p.pipe([(x * .95, .30, .18), (x * .95, .36, 0)], .024, WOOD, 4)
    p.sweep(rect(.80, .74), [(-.02, .15, .6), (0, .17), (0, .31, 1), (-.02, .33, 1.2)], cloth * .8); p.sweep(rect(.80, .74), [(.004, .165), (.004, .19)], BRASS * .5, cap=False)
    soft = lambda pts: round_off(pts, 2)
    cushion(p, soft([(-.27, -.38), (0, -.41), (.27, -.38), (.29, 0), (.26, .27), (-.26, .27), (-.29, 0)]), [(-.03, .31, .6), (0, .35, .8), (0, .43, 1.1), (-.03, .47, 1.3), (-.12, .495, 1.15)], cloth)
    for s in (-1, 1):
        with p.wall((s * .33, .32, 0)):
            cushion(p, soft([(s * a, b) for a, b in ((-.07, .20), (.06, .20), (.07, .48), (.12, .55), (.10, .65), (.0, .69), (-.09, .64), (-.08, .50))]), [(-.02, 0, .6), (0, .02, .9), (0, .66, 1), (-.012, .685, 1.4), (-.04, .69, .9)], cloth)
        with p.moved((s * .345, .34, 0), (0, 0, s * 10)), p.wall((0, 0, 0), 90 * s): cushion(p, soft([(s * a, b) for a, b in ((-.06, .58), (.20, .60), (.33, .67), (.31, .80), (.23, .92), (.19, 1.05), (.08, 1.16), (-.06, 1.17))]), [(-.03, -.04, .8), (0, -.02, 1), (0, .02, 1.1), (-.03, .04, 1.25)], cloth)
    with p.moved((0, .36, .40), (80, 0, 0)):
        q = soft([(-.31, -.10), (0, -.10), (.31, -.10), (.345, .30), (.33, .66), (.22, .77), (.10, .795), (0, .835), (-.10, .795), (-.22, .77), (-.33, .66), (-.345, .30)])
        cushion(p, q, [(-.12, -.10, .75), (-.03, -.075, .85), (0, -.03, 1), (0, .05, 1.05), (-.03, .105, 1.3), (-.10, .13, 1.15)], cloth)
        for j in range(4):
            for x in ((-.16, 0, .16) if j % 2 else (-.08, .08)):
                y = .20 + j * .125; p.face([(x - .016, y, .134), (x, y - .016, .134), (x + .016, y, .134), (x, y + .016, .134)], cloth * .3, False)
                for sx in (-1, 1): p.face([(x, y, .132), (x + sx * .078, y + .060, .132), (x + sx * .080, y + .066, .132)][::sx], cloth * .45, False)
        over = [[(x, b(abs(x)), z) for x in (-.20, -.10, 0, .10, .20)] for z, b in ((.139, lambda a: .58), (.140, lambda a: .705), (.121, lambda a: .806 - .35 * a), (.050, lambda a: .850 - .35 * a))]
        lace = p.add([q for row in over for q in row] + [(-.15 + .10 * i, .553, .139) for i in range(4)], [CREAM * t * (.88 + .10 * (i % 2)) for t in (.95, 1.0, 1.05, .8) for i in range(5)] + [CREAM * .8] * 4, False)
        for i in range(4):
            for j in range(3): k = lace + 5 * j + i; p.tie((k, k + 1, k + 6, k + 5))
            p.tie((lace + i, lace + 20 + i, lace + i + 1))
    return done(p)


def breakfast():
    """Round table laid for one, two chairs. The chairs stand left and right."""
    p = Piece('breakfast'); n = 32; r = random.Random(5); T = .74
    first = dr.drape(p, [(q[0], q[1]) for q in disc(.50, n)], T, .10, 9, 6, .035, .05, True, LINEN * .95)
    p.face([(x, y, T) for x, y, _ in disc(.50, n)], LINEN * 1.0)
    dr.blot(p, .22, .14, T + .003, .09, 3, dr.STAIN); dr.blot(p, -.05, .30, T + .003, .04, 4, dr.STAIN * .8)
    with p.moved((-.20, -.05, T + .002), (0, 0, -90)): dr.setting(p, r, False)
    p.mat = 'silver'
    with p.moved((.12, -.20, T)): dr.cloche(p, .13)
    with p.moved((.10, .20, T)):  # coffee pot
        p.turn([(.05, 0, .7), (.065, .03, 1.1), (.055, .14, 1), (.035, .19, 1.3), (.04, .20, 1.5), (.015, .23, 1.1), (.018, .25, 1.4), (0, .262)], SILVER, 9)
        p.pipe([(-.055, 0, .06), (-.11, 0, .12), (-.13, 0, .19)], lambda t: .016 - .008 * t, SILVER, 4); p.pipe([(.05, 0, .16), (.10, 0, .16), (.10, 0, .08), (.055, 0, .06)], .008, WOOD, 4)
    p.mat = 'walnut'
    with p.moved((-.10, .26, T)): p.turn([(.05, 0, .8), (.07, .012, 1.3), (.02, .010, .8), (.022, .012), (.040, .055, 1.2), (.036, .054, .6), (0, .03, .25)], CHINA, 9)
    with p.moved((.34, -.02, T)):  # a dead flower
        p.turn([(.025, 0, .8), (.030, .06, 1.1), (.012, .12, 1), (.016, .14, 1.4)], TEAL * 1.6, 6); p.pipe([(0, 0, .12), (.01, 0, .26), (.05, .01, .31), (.09, .02, .27)], .005, DUST * .8, 3)
        with p.moved((.09, .02, .27), (150, 0, 0)): p.turn([(.004, -.01), (.026, .02, 1.3), (.02, .045, 1.5), (0, .03, .5)], WINE * .8, 6)
    for s, out in ((-1, .74), (1, .98)):
        with p.moved((s * out, 0, 0), (0, 0, -s * 90 + (0 if s < 0 else 14))): seat(p, WINE)
    return done(p)


def rack(p, w=.96, d=.50, h=.44):
    """Folding luggage rack with webbing."""
    e = .27
    for y in (-.20, .20): p.pipe([(-e, y, 0), (e, y, h - .02)], .020, WOOD * 1.2, 4); p.pipe([(e, y * .82, 0), (-e, y * .82, h - .02)], .020, WOOD * 1.2, 4)
    for x in (-e, e): p.pipe([(x, -.17, .06), (x, .17, .06)], .012, WOOD * 1.1, 4)
    for x in (-e, e): p.pipe([(x, -d / 2, h - .02), (x, d / 2, h - .02)], .022, WOOD * 1.2, 5)
    for y in (-.16, 0, .16): p.box((2 * e, .06, .006), (0, y, h - .004), OCHRE, 'BLR')


LEATHER = rgb('#54301f')


def case():
    """The suitcase, shut, on its rack."""
    p = Piece('case'); rack(p); z = .445
    p.sweep(rect(1.0, .58), [(-.03, z, .5), (0, z + .02), (0, z + .195, 1.1), (.004, z + .20, .3), (.004, z + .21, .3), (0, z + .215, 1.2), (0, z + .30, 1.1), (-.03, z + .335, 1.4)], LEATHER, cap=1.1)
    for x in (-.30, .30): p.sweep([(x + a, b) for a, b in rect(.06, .592)], [(0, z + .01), (0, z + .30), (0, z + .3415, 1.3)], LEATHER * .55, cap=1.2)
    with p.wall((0, -.29, 0)):
        for x in (-.30, .30): p.box((.085, .06, .014), (x, z + .12, .013), BRASS, 'D')
        p.box((.07, .06, .012), (0, z + .20, .006), BRASS, 'D'); p.pipe([(-.10, z + .14, 0), (-.08, z + .11, .045), (.08, z + .11, .045), (.10, z + .14, 0)], .012, LEATHER * .7, 5)
    for x in (-.485, .485):
        for y in (-.275, .275):
            for h in (.035, .30): p.box((.07, .07, .05), (x, y, z + h), BRASS * .7, '')
    p.face([(.05, -.18, z + .3365), (.22, -.14, z + .3365), (.19, -.02, z + .3365), (.02, -.06, z + .3365)], CREAM * .7, False); p.face([(-.20, .05, z + .3365), (-.08, .02, z + .3365), (-.05, .12, z + .3365), (-.17, .15, z + .3365)], TEAL * 1.3, False)
    return done(p)


def hands(p, hour, minute, x=CLOCK[0], y=CLOCK[1] - .008, z=1.98):
    with p.wall((x, y, z)):
        for turn, long, w in ((hour, .105, .010), (minute, .160, .007)):
            a = math.radians(90 - turn); c, s = math.cos(a), math.sin(a)
            p.face([(s * w - c * .03, -c * w - s * .03, .012), (c * long * .7 + s * w * 1.6, s * long * .7 - c * w * 1.6, .012), (c * long, s * long, .012), (c * long * .7 - s * w * 1.6, s * long * .7 + c * w * 1.6, .012), (-s * w - c * .03, c * w - s * .03, .012)], BLACK, False)


def screen():
    """Three-leaved folding screen, painted with reeds and one heron. Front toward -Y."""
    p = Piece('screen')
    for k, (x, y, turn) in enumerate(((-.62, .10, 22), (0, .10, -22), (.62, .10, 22))):
        with p.moved((x, y, 0), (0, 0, turn)):
            for back in (0, 180):
                with p.moved(rot=(0, 0, back)), p.wall((0, -.018, 0)):
                    p.sweep(arch(.64, 1.80, 0, .08, 8, .14), [(0, -.018), (0, .0, 1.2), (-.02, .012, 1.5), (-.05, .008, 1.1), (-.055, -.008, .6)], WOOD)
                    q = arch(.54, 1.70, 0, .13, 8, .11); p.face([(a, b, -.007) for a, b in q], [(CREAM * .72 if b > 1 else TEAL * .8 + CREAM * .15) for a, b in q])
                    if back: continue
                    r = random.Random(k)
                    for j in range(7): u = -.22 + j * .07 + r.uniform(-.02, .02); h = r.uniform(.5, 1.1); v = r.uniform(-.10, .10); p.face([(u - .008, .14, -.004), (u + .008, .14, -.004), (u + v, .14 + h, -.004)], TEAL * r.uniform(.4, .9), False)
                    if k == 1:
                        p.face([(a, b, -.002) for a, b in round_off([(-.13, .90), (-.02, .85), (.07, .89), (.105, 1.0), (.065, 1.09), (.04, 1.17), (.06, 1.25), (.06, 1.33), (.02, 1.38), (-.03, 1.365), (-.14, 1.33), (-.03, 1.335), (.01, 1.31), (.015, 1.25), (-.01, 1.17), (-.005, 1.08), (-.06, 1.0)], 2)], CHINA * .8, False)
                        for u in (.03, .06): p.face([(u - .03, .5, -.003), (u - .022, .5, -.003), (u - .018, .88, -.003), (u - .03, .88, -.003)], DARK, False)
                    else:
                        with p.moved((-.05, 1.35 + .1 * k, -.004)): p.face(disc(.09, 10), WINE * 1.1 if k == 0 else BRASS * .6, False)
            for x2 in (-.29, .29): p.box((.05, .05, .09), (x2, 0, .045), WOOD, 'D')
    return done(p)


def round_off(pts, steps=3):
    """A closed outline drawn softly through its points, counter-clockwise."""
    n, out = len(pts), []
    for i in range(n):
        a, b, c, d = (Vector(pts[(i + k) % n]) for k in (-1, 0, 1, 2))
        for k in range(steps): t = k / steps; q = .5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); out.append((q.x, q.y))
    return out if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1])) > 0 else out[::-1]


SHOULDER = (-.02, 1.17)


def shadow_screen():
    """The third room's screen. A lamp burns behind it, and on its cloth sits the shadow of a woman who brushes her hair.
    Whoever walks round it finds a stool, a lamp and nobody. The arm is node "brush"."""
    p = Piece('shadow_screen')
    dark = np.array([.012, .008, .007])
    for x, y, turn, w, lit in ((-.93, .24, 40, .66, 0), (0, 0, 0, 1.26, 1), (.93, .24, -40, .66, 0)):
        with p.moved((x, y, 0), (0, 0, turn)):
            for back in (0, 180):
                with p.moved(rot=(0, 0, back)), p.wall((0, -.02, 0)):
                    p.sweep(arch(w, 1.92, 0, .06, 10, .16), [(0, -.02), (0, .0, 1.2), (-.02, .014, 1.5), (-.05, .010, 1.1), (-.055, -.010, .6)], WOOD)
                    q = arch(w - .10, 1.82, 0, .11, 10, .12)
                    if lit:  # bright in the middle, dim where the lamp hardly reaches
                        amber = rgb('#8a4a1c'); rings = [q, arch(w - .20, 1.70, 0, .17, 10, .16), arch(w - .34, 1.52, 0, .26, 10, .22)]; ids = [p.add([(a, b, -.010) for a, b in o], [amber * t] * len(o), False) for o, t in zip(rings, (.32, .75, 1.5))]
                        for u, v in zip(ids, ids[1:]):
                            for i in range(len(q)): j = (i + 1) % len(q); p.tie((u + i, u + j, v + j, v + i))
                        p.mat = 'glow-paper'; p.face([(a, b, -.010) for a, b in rings[-1]], CREAM, False); p.mat = 'walnut'
                    else: p.face([(a, b, -.010) for a, b in q], [CREAM * .62 if b > 1 else CREAM * .4 for a, b in q]); [p.face([(u - .008, .12, -.007), (u + .008, .12, -.007), (u + v, .12 + h, -.007)], TEAL * .6, False) for u, v, h in ((-.18, .06, .8), (-.10, -.05, 1.1), (.0, .05, .9), (.12, -.07, 1.2), (.2, .02, .7))]
            for x2 in (-w / 2 + .03, w / 2 - .03): p.box((.05, .05, .08), (x2, 0, .04), WOOD, 'D')
    with p.wall((0, -.024, 0)):
        for pts in ([(-.34, .118), (.10, .112), (.47, .118), (.43, .20), (.39, .38), (.36, .56), (.27, .665), (.08, .69), (-.12, .69), (-.21, .58), (-.27, .36)],  # skirts over a stool
                    [(-.16, .62), (.10, .62), (.085, .76), (.105, .90), (.145, 1.02), (.12, 1.13), (.05, 1.20), (.03, 1.30), (-.06, 1.30), (-.07, 1.21), (-.15, 1.14), (-.13, .95), (-.12, .78)],
                    [(.0, 1.61), (-.08, 1.645), (-.17, 1.59), (-.215, 1.44), (-.23, 1.20), (-.25, .90), (-.29, .60), (-.36, .34), (-.47, .19), (-.57, .125), (-.36, .115), (-.20, .16), (-.17, .50), (-.13, .90), (-.09, 1.25), (-.07, 1.45)]):  # hair, far too long
            p.face([(a, b, 0) for a, b in round_off(pts)], dark, False)
        p.face([(a, b, 0) for a, b in HEAD], dark, False)
        p.face([(a, b, 0) for a, b in round_off([(.05, 1.17), (.03, 1.05), (.10, .92), (.17, .80), (.27, .69), (.35, .66), (.33, .73), (.25, .82), (.19, .94), (.14, 1.12)])], dark, False)
    with p.moved((.05, .62, 0)):
        for x in (-.15, .15):
            for y in (-.12, .12): p.pipe([(x, y, 0), (x * .8, y * .8, .42)], .016, WOOD, 4)
        p.sweep(rect(.42, .34), [(-.02, .39, .6), (0, .41), (0, .44, 1.4), (-.04, .47, 1.2)], WINE, cap=1.2)
        p.box((.20, .055, .025), (.0, -.02, .483), SILVER * .7, 'D'); p.pipe([(.10, -.02, .49), (.16, .06, .478), (.10, .12, .478), (.17, .19, .42)], .006, BLACK, 3)
    with p.moved((-.42, .60, 0)):
        p.turn([(.13, 0, .7), (.13, .03, 1.2), (.03, .07), (.022, .66), (.05, .70, 1.2), (.15, .72, 1.4), (.15, .745, 1.3), (0, .745)], WOOD, 8); dr.candle(p, 0, 0, .76, .16, 1.4, BRASS); p.mat = 'walnut'
    a = Piece('shadow_brush')
    with a.wall((0, -.028, 0)):
        for pts in ([(-.05, -.03), (.0, -.06), (.06, -.03), (.17, .10), (.255, .24), (.25, .30), (.20, .315), (.14, .26), (.02, .08)], [(.19, .235), (.255, .27), (.225, .325), (.08, .375), (-.06, .385), (-.13, .375), (-.135, .33), (-.05, .325), (.08, .30)],
                    [(-.09, .33), (-.095, .385), (-.15, .41), (-.225, .385), (-.25, .33), (-.20, .30), (-.14, .305)], [(-.13, .36), (-.23, .36), (-.265, .20), (-.285, .02), (-.29, -.16), (-.25, -.20), (-.215, -.05), (-.185, .16)]):
            a.face([(u, v, 0) for u, v in round_off(pts)], dark, False)
    return done(p, lamps=[((-.42, .60, 1.05), WARM, 2.2, 1.8)], flame='glow-paper'), done(a, .1, 1, grime=0, stand=False)


ROCK = 1.15


def rocker():
    """Rocking chair with a shawl over its back. Its curved feet are part of a circle whose middle is the hinge, so it rolls and never slides."""
    b = Piece('rocker')
    ring = [(.62 * math.cos(a), .78 * math.sin(a)) for a in (k / 18 * math.tau for k in range(18))]
    for s, t, z in ((1, OCHRE, .010), (.84, PLUM * 1.2, .013), (.62, OCHRE * .8, .016), (.44, WINE, .019)): b.face([(x * s, y * s, z) for x, y in ring], t, False)
    p = Piece('rocker_chair')
    with p.moved((0, 0, -ROCK)):
        for s in (-1, 1):
            x = s * .27
            p.pipe([(x, ROCK * math.sin(a) * .985, ROCK - ROCK * math.cos(a) * .985 + .026) for a in (math.radians(-27 + 62 * k / 10) for k in range(11))], .022, WOOD * 1.1, 5)
            p.pipe([(x, -.22, .035), (x * .96, -.24, .24), (x, -.25, .43), (x * 1.05, -.26, .66)], .020, WOOD, 5)
            p.pipe([(x, .24, .045), (x * .92, .22, .24), (x * .95, .21, .42), (x * .98, .32, .80), (x * .98, .44, 1.14)], .021, WOOD, 5)
            p.pipe([(x * 1.02, .33, .70), (x * 1.12, .02, .68), (x * 1.12, -.26, .665), (x * 1.1, -.33, .62)], lambda t: .022 + .008 * math.sin(3 * t), WOOD * 1.1, 5)
            with p.moved((x * .98, .44, 1.13)): p.turn([(.02, 0), (.034, .035, 1.4), (0, .07, 1.3)], WOOD, 6)
        for y, z in ((-.24, .22), (.22, .22), (-.24, .13)): p.pipe([(-.26, y, z), (.26, y, z)], .013, WOOD, 4)
        with p.moved((0, 0, 0), (-4, 0, 0)): p.sweep(rect(.56, .50, 0, -.02), [(-.02, .40, .6), (0, .42), (0, .445, 1.4), (-.05, .455, 1.2)], WOOD, cap=False); p.face([(-.23, -.22, .45), (.23, -.22, .45), (.23, .18, .45), (-.23, .18, .45)], OCHRE)
        for z, y in ((1.04, .405), (.56, .245)): p.pipe([(-.265, y, z), (0, y + .035, z + .05), (.265, y, z)], .022, WOOD, 5)
        for k in range(5): x = -.17 + k * .085; p.pipe([(x, .262, .58), (x, .33, .80), (x, .42, 1.06)], .010, WOOD, 3)
        rows = []; prof = [(.29, .62), (.35, .84), (.40, 1.08), (.44, 1.125), (.48, 1.10), (.50, .86), (.47, .56)]
        for j, (y, z) in enumerate(prof):
            rows.append(p.add([(-.24 + .06 * i + .02 * math.sin(j * 2.0 + i), y - (.022 if i % 2 else 0) * (1 if j < 3 else -1), z + (.03 * math.sin(i * 2.2) if j in (0, 6) else 0)) for i in range(9)], [PLUM * (2.0 if i % 2 else 1.1) if j not in (0, 6) else CREAM * .8 for i in range(9)]))
        for a, c in zip(rows, rows[1:]):
            for i in range(8): p.tie((a + i, a + i + 1, c + i + 1, c + i))
    return done(b, .1, 1), done(p, grime=0, stand=False)


# ---------------------------------------------------------------- overhead
def gas_lamp(p, lit=True):
    """Hangs from the ceiling, .92 long; origin at its hinge."""
    p.mat = 'silver'
    p.turn([(.13, -.74, .7), (.15, -.70, 1.4), (.05, -.64, 1), (.04, -.58, 1.4), (.018, -.54), (.018, -.10), (.05, -.06, 1.3), (.03, 0)], BRASS, 9)
    for k in range(3):
        a = k / 3 * math.tau; c, s = math.cos(a), math.sin(a); p.pipe([(.02 * c, .02 * s, -.48), (.13 * c, .13 * s, -.42), (.17 * c, .17 * s, -.54), (.14 * c, .14 * s, -.70)], .009, BRASS, 4)
    p.mat = 'glow-lamp' if lit else 'walnut'
    p.turn([(0, -.92, 1), (.09, -.90, 1), (.14, -.83, 1), (.13, -.73, 1)], CREAM, 10); p.mat = 'walnut'


def ceiling_fan():
    """Rod and motor hang still; hub and five blades are node "blades"."""
    b = Piece('fan'); b.mat = 'silver'
    b.turn([(.11, -.56, .8), (.15, -.52, 1.3), (.15, -.40, 1), (.08, -.35, 1.4), (.022, -.31), (.022, -.09), (.09, -.05, 1.3), (.10, 0)], BRASS, 10)
    p = Piece('fan_blades'); p.mat = 'silver'
    p.turn([(0, -.20, 1.2), (.045, -.17, 1.5), (.03, -.13), (.10, -.10, 1.2), (.12, -.04, 1.4), (.10, 0, 1)], BRASS, 10)
    for k in range(5):
        with p.moved(rot=(0, 0, k * 72)):
            p.mat = 'silver'; p.pipe([(.09, 0, -.06), (.22, .05, -.075), (.36, .03, -.07)], .013, BRASS, 4); p.pipe([(.09, 0, -.06), (.22, -.05, -.075), (.36, -.03, -.07)], .013, BRASS, 4)
            p.mat = 'walnut'
            with p.moved((0, 0, -.065), (11, 0, 0)):
                q = [(.30, -.05), (.44, -.095), (1.10, -.11), (1.19, -.07), (1.20, .07), (1.10, .11), (.44, .095), (.30, .05)]
                p.face([(x, y, .008) for x, y in q], WOOD * .9); p.face([(x, y, -.008) for x, y in reversed(q)], WOOD * 1.3)
                p.face([(x * .92 + .08, y * .62, -.010) for x, y in reversed(q)], OCHRE * .9, False)
    return done(b, grime=0, stand=False), done(p, grime=0, stand=False)


def swing_lamp():
    b = Piece('swing_lamp'); b.mat = 'silver'; b.turn([(.03, -.05, 1.2), (.09, -.02, 1.4), (.10, .03)], BRASS, 9)
    p = Piece('swing_lamp_part'); gas_lamp(p)
    return done(b, grime=0, stand=False), done(p, grime=0, stand=False)


# ---------------------------------------------------------------- what is only in one room
def curtain(p, x0, x1, y0, y1, folds, seed=1, tone=WINE, z=.13, sag=None):
    """Heavy cloth on rings, in a wall's drawing frame."""
    n, r = folds * 2, random.Random(seed); rows = []
    deep = [r.uniform(.035, .075) for _ in range(n + 1)]
    for k, v in enumerate((0, .06, .5, 1)):
        y = y1 + (y0 - y1) * v; row = []
        for i in range(n + 1):
            u = i / n; x = x0 + (x1 - x0) * u; low = sag(u) if sag else 0
            row.append((x + .012 * math.sin(i * 2.7 + k), max(.03 + .02 * (i % 3), y - low), z + (deep[i] if i % 2 else 0) * (.6 + .5 * v)))
        rows.append(p.add(row, [tone * (1.45 if i % 2 else .5) * (1.1 - .3 * v) for i in range(n + 1)]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i))
    old, p.mat = p.mat, 'silver'
    for i in range(1 if not sag else n - 3, n, 2): x = x0 + (x1 - x0) * i / n; p.pipe([(x, y1 - .01, z + .03), (x, y1 + .055, z + .02), (x, y1 + .06, z - .01)], .007, BRASS, 3)
    p.mat = old


def shut_curtains(p):
    """Moonlight only at the edges, and three thin lines of it on the floor."""
    with p.moved((-8 + F, 0, 0), (0, 0, 90)):
        with p.wall(): curtain(p, -.875, -.025, .03, 3.93, 6, 1); curtain(p, .025, .875, .03, 3.93, 6, 2)
        for x, w, long in ((-.905, .035, 2.6), (0, .045, 3.3), (.905, .035, 2.4)):
            for k in range(3): a, b = -.30 - long * k / 3, -.30 - long * (k + 1) / 3; q = 1 + .25 * k; p.face([(x - w * (q + .25), b, .009), (x + w * (q + .25), b, .009), (x + w * q, a, .009), (x - w * q, a, .009)], [np.array([.20, .30, .48]) * (1 - .3 * k - .3)] * 2 + [np.array([.20, .30, .48]) * (1 - .3 * k)] * 2, False)


def tray(p, lifted=False):
    """Room service, left on the floor."""
    p.mat = 'silver'
    p.sweep([(.30 * math.copysign(abs(math.cos(a)) ** .7, math.cos(a)), .20 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a))) for a in (k / 16 * math.tau for k in range(16))], [(0, .012, .7), (.02, .03, 1.5), (-.01, .026, 1.2), (-.03, .014, .8)], SILVER * .8, cap=.8)
    with p.moved((-.10, 0, .016)): p.turn([(.08, 0, .7), (.125, .012, 1.2), (.08, .006, .8), (0, .006)], CHINA, 11)
    if lifted:
        with p.moved((.02, -.30, .02), (118, 0, 20)): dr.cloche(p, .105)
        with p.moved((-.10, 0, .024)): p.pipe([(-.04, .01, .005), (0, -.02, .012), (.03, .02, .006), (.05, -.01, .01)], .008, BLACK * 1.5, 4)
    else:
        with p.moved((-.10, 0, .018)): dr.cloche(p, .105)
    p.mat = 'silver'
    with p.moved((.15, .06, .016)): p.turn([(.03, 0, .8), (.005, .01), (.005, .06), (.035, .10, .9), (.036, .16, 1.5)], GLASS * .8, 7)
    p.mat = 'walnut'; p.face([(.10, -.12, .020), (.24, -.10, .034), (.22, -.01, .020), (.09, -.03, .030)], LINEN, False)


def at_bed(p, x=0, y=0, z=0, rot=0): return p.moved((BED[0] + x, BED[1] + y, z), (0, 0, rot))


def details_a():
    p = Piece('details_a'); shut_curtains(p)
    with at_bed(p): bedding(p, 'open')
    for x in (-1.38, 1.38):
        with at_bed(p, x, .80): lamp_shade(p, .93, True)
    with p.moved((0, 0, UNDER)): gas_lamp(p)
    hands(p, 357.5, 330)
    with at_bed(p, -1.30, -.15, .006, -90): slippers(p)
    with p.moved((-5.25, 4.35, .006), (0, 0, 20)): tray(p)
    lamps = [((BED[0] + x, BED[1] + .80, 1.1), WARM, .9, 1.7) for x in (-1.38, 1.38)]
    return done(p, lamps=lamps, grime=.5)


def details_b():
    p = Piece('details_b'); shut_curtains(p)
    with at_bed(p): bedding(p, 'lump')
    with at_bed(p, -1.38, .80): lamp_shade(p, .93, True)
    hands(p, 2.5, 30)
    with at_bed(p, -1.30, -.15, .006, 90): slippers(p)  # turned round: they point at the bed now
    with p.moved((-1.75, 4.30, .006), (0, 0, -12)): tray(p, True)
    with p.moved((8 - F, 0, 0), (0, 0, -90)), p.wall(), p.moved((0, 2.32, .012)): picture_person(p, False)
    return done(p, lamps=[((BED[0] - 1.38, BED[1] + .80, 1.1), WARM, .9, 1.7)], grime=.5)


CASE = (2.35, -.05)  # the open suitcase stands where the bed should be


def open_case(p):
    """The suitcase, open on its rack. The first room is packed in it: its paper in the lid, its bed, its tables, its slippers,
    one lamp still burning, and the hands of the clock."""
    rack(p); z = .445; s = .215
    p.sweep(rect(1.0, .58), [(-.03, z, .5), (0, z + .02), (0, z + .195, 1.1), (-.014, z + .20, 1.4), (-.024, z + .195, 1), (-.024, z + .02, .7)], LEATHER)
    c = .952 / 8
    for i in range(8):
        for j in range(4):
            x, y = -.476 + i * c, -.266 + j * .133; q = [(x, y), (x + c, y), (x + c, y + .133), (x, y + .133)]
            p.face([(a, b, z + .02) for a, b in q], (CARPET2 if (i + j) % 2 else TEAL * .8) * 1.5)
    for x in (-.30, .30):
        with p.wall((x, -.29, 0)): p.box((.06, .16, .012), (0, z + .10, .006), LEATHER * .55, 'B'); p.box((.085, .06, .014), (0, z + .12, .013), BRASS, 'B')
    with p.moved((0, .29, z + .20), (76, 0, 0)):  # the lid
        p.sweep(rect(1.0, .57, 0, .29), [(-.03, -.03, .6), (0, 0), (0, .115, 1.1), (-.014, .12, 1.4), (-.024, .115, 1), (-.024, .0, .7)], LEATHER); quad(p, -.47, .47, .035, .545, -.03, LEATHER * .7); p.faces[-1] = p.faces[-1][::-1]
        for k in range(14):
            x = -.476 + k * .068; quad(p, x, x + .068, .16, .55, .002, PAPER * (1.5 if k % 2 else 1.15))
            if k % 2:
                for j in range(3): y = .24 + j * .11 + (.05 if k % 4 == 1 else 0); p.face([(x + .034, y - .022, .004), (x + .046, y, .004), (x + .034, y + .026, .004), (x + .022, y, .004)], SPRIG * 1.2, False)
        quad(p, -.476, .476, .015, .16, .003, WOOD); quad(p, -.476, .476, .155, .17, .008, EDGE)
        quad(p, -.335, -.145, .015, .43, .006, WOOD * 1.6); quad(p, -.315, -.165, .015, .41, .009, BLACK * .4, False)
        p.sweep(arch(.14, .13, 0, .27, 8), [(.014, .003), (.010, .012, 1.4), (0, .010, 1.3)], WOOD * 1.3); p.face([(a, b, .006) for a, b in arch(.14, .13, 0, .27, 8)], BLACK * .4, False)
        p.sweep(rect(.13, .09, .33, .33), [(.012, .002), (.008, .012, 1.5), (0, .008, 1.2)], BRASS, cap=.25)
    with scaled(p, s, (.19, .015, z + .021)): bedstead(p, 4, False); bedding(p, 'open', False)
    for x in (-1.38, 1.38):
        with scaled(p, s, (.19 + x * s * .92, .015 + .80 * s, z + .021)): p.box((.46, .44, .50), (0, 0, .41), WOOD, 'DB'); p.box((.38, .02, .11), (0, -.23, .53), WOOD * 1.4, 'B'); [p.box((.04, .04, .16), (u, -.18, .08), WOOD, 'BTD') for u in (-.18, .18)]; p.turn([(.085, .66, .8), (.03, .70, 1.2), (.055, .78, 1.4), (.014, .86), (.014, .95)], BRASS, 6); p.turn([(.165, .93, .8), (.08, 1.13, 1.2)], CREAM, 9) if x > 0 else lamp_shade(p, .93, True)
    with scaled(p, s, (.19 - 1.30 * s, -.03, z + .023), -90): slippers(p)
    p.pipe([(-.03, -.255, z + .026), (-.06, -.15, z + .026), (-.17, .0, z + .026), (-.235, .15, z + .026), (-.24, .262, z + .026)], .001, WINE, 3)
    way = [(-.03, -.262), (-.06, -.14), (-.17, .0), (-.235, .14), (-.24, .262)]
    for (a, b), (c_, d) in zip(way, way[1:]): p.face([(a - .035, b, z + .024), (a + .035, b, z + .024), (c_ + .035, d, z + .024), (c_ - .035, d, z + .024)], WINE * 1.5, False)
    with p.moved((-.36, -.05, z + .045), (0, 0, 35)):  # the clock's hands, at their real size
        for turn, long, w in ((0, .16, .012), (52, .11, .015)):
            with p.moved(rot=(0, 0, turn)): p.plate([(-.03, -w * .7), (long * .7, -w * 1.5), (long, 0), (long * .7, w * 1.5), (-.03, w * .7)], .006, BLACK * 1.6)
    p.mat = 'silver'
    with p.moved((-.36, -.05, z + .021)): p.turn([(.05, 0, .8), (.055, .012, 1.3), (.012, .02), (0, .034, 1.4)], BRASS, 9)
    p.mat = 'walnut'


def peel(p, x, y, long, w=.32):
    """A strip of wallpaper that has come off the wall from the top and hangs over, its back to the room."""
    p.face([(x + .004, y - .05, .007), (x + w * .4, y + .03, .007), (x + w - .004, y - .02, .007), (x + w - .004, CORN + .02, .007), (x + .004, CORN + .02, .007)], [PLASTER * .95, PLASTER * 1.05, PLASTER * .9, PLASTER * .55, PLASTER * .55], False)
    path = [(y - .04, .008), (y + .07, .05), (y + .09, .11), (y + .02, .155), (y - long * .5, .15), (y - long * .85, .12), (y - long, .15), (y - long + .05, .19)]
    for back in (0, 1):
        ids = [p.add([(x + .01 + .05 * t, v, z), (x + w - .01 - .13 * t * t, v + .05 * math.sin(k * 1.3), z)], [CREAM * (1.0 - .35 * t if not back else .25)] * 2, False) for k, (v, z) in enumerate(path) for t in [k / 7]]
        for a, b in zip(ids, ids[1:]): q = (b, b + 1, a + 1, a); p.tie(q if back else q[::-1])


def coat():
    """Coat stand with a long coat and a hat: from the side it is a man."""
    p = Piece('coat'); cloth = rgb('#23201f') * 1.25
    p.turn([(.05, .14, .8), (.035, .24, 1.2), (.022, .40), (.03, .46, 1.3), (.022, .52), (.020, 1.60, 1), (.045, 1.64, 1.4), (.03, 1.68)], WOOD, 6)
    for k in range(3): a = k / 3 * math.tau + .5; c, s = math.cos(a), math.sin(a); p.pipe([(.02 * c, .02 * s, .24), (.15 * c, .15 * s, .20), (.26 * c, .26 * s, .05), (.31 * c, .31 * s, .015)], lambda t: .026 - .008 * t, WOOD, 4)
    n, rows = 20, []
    for z, a, b, fold in ((1.66, .055, .05, 0), (1.60, .11, .085, .0), (1.52, .215, .115, .02), (1.30, .225, .125, .04), (1.02, .185, .115, .07), (.72, .235, .155, .11), (.40, .285, .195, .16)):
        rows.append(p.add([(a * math.cos(q) * (1 - fold * (i % 2)), b * math.sin(q) * (1 - fold * (i % 2)), z + (.02 * math.sin(i * 1.9) if z < .5 else 0)) for i, q in ((i, i / n * math.tau) for i in range(n))], [cloth * (1.25 if i % 2 else .7) * (1.2 if z > 1.5 else 1) for i in range(n)]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((b + i, b + j, a + j, a + i))
    for s in (-1, 1):  # sleeves, lapels
        p.pipe([(s * .19, 0, 1.54), (s * .265, .0, 1.36), (s * .275, -.02, 1.10), (s * .25, -.05, .86)], lambda t: .062 - .014 * t, cloth * 1.05, 6)
        p.face([(s * .012, -.108, 1.62), (s * .10, -.112, 1.50), (s * .075, -.135, 1.34), (s * .01, -.137, 1.16)][::-s], cloth * 2.1)
    for z in (1.10, .98, .86): p.box((.022, .012, .022), (.03, -.128 - .02 * (1.10 - z), z), BRASS * .8, 'B')
    with p.moved((0, 0, 1.70), (6, 3, 0)): p.turn([(.10, -.004, .5), (.185, -.004, .8), (.195, .012, 1.4), (.118, .004, .8), (.112, .085, 1.0), (.085, .125, 1.2), (0, .135, 1.2)], cloth * 1.1, 14); p.turn([(.1185, .008), (.116, .035)], WINE * .8, 14)
    return done(p)


def details_c():
    p = Piece('details_c')
    with p.moved((BED[0], BED[1] - .36, UNDER), (0, 180, 0)):  # the first room's bed, on the ceiling as if that were the floor
        p.sweep(rect(3.6, 3.0), [(0, -.025), (0, -.008, .8), (-.06, -.008, 1.0), (-.10, -.008, 2.0), (-.30, -.007, .8)], WINE * .75, cap=.8)
        bedstead(p, 5); bedding(p, 'open')
        for x in (-1.38, 1.38):
            with p.moved((x, .80, 0)): night(p)
        with p.moved((1.32, -.15, 0), (0, 0, 90)): slippers(p)
    with p.moved((CASE[0], CASE[1], 0), (0, 0, -8)): open_case(p)
    with p.moved((8 - F, 0, 0), (0, 0, -90)), p.wall():
        with p.moved((0, 2.32, .012)): picture_person(p, True)
        for k, y in enumerate((1.21, 1.245, 1.28, 1.313)):  # fingers round the edge of the bathroom door
            e = .012 * (k in (1, 2)); p.pipe([(3.63, y - .01, -.24), (3.625, y, -.165), (3.575, y + .003, -.135), (3.505 - e, y - .012, -.130)], lambda t: .0125 - .004 * t, rgb('#8f8a7c'), 5)
        for x0, y0, long in ((-1.60, 3.35, .75), (1.28, 3.05, .55), (1.60, 3.60, .95)): peel(p, x0, y0, long)
    with p.moved((-8 + F, 0, 0), (0, 0, 90)):
        with p.wall():
            peel(p, 1.92, 3.2, .8); peel(p, 2.24, 3.5, .5); curtain(p, -1.28, -.72, .03, 3.93, 6, 3); curtain(p, .30, 1.24, .6, 3.93, 6, 4, sag=lambda u: 1.9 * (1 - u) ** .8)
        cold = np.array([.150, .215, .335])
        for j in range(4):  # the window's panes, lying on the floor
            a, b = -.75 - j * 1.0, -.75 - j * 1.0 - .92
            for i in range(3):
                x0, x1 = -.92 + i * .63, -.92 + i * .63 + .57; u, v = -.10 * -a, -.10 * -b; cut = (.28, .10, .28)[i] if j == 3 else 0
                p.face([(x0 + v + (cut if i == 0 else 0), b + cut, .009), (x1 + v - (cut if i == 2 else 0), b + cut, .009), (x1 + u, a, .009), (x0 + u, a, .009)], [cold * (1.1 - .15 * j)] * 2 + [cold * (1.3 - .15 * j)] * 2, False)
    with p.moved((5.0, 4.45, .006), (0, 0, 60)): tray(p, True)
    return done(p, lamps=[((CASE[0] - .10, CASE[1] - .08, .72), WARM, 1.2, .45)], grime=.35)


# ---------------------------------------------------------------- the plan: x, d = distance from the entrance
PANELS = {'screen': [(-.62, .10, 22, .32), (0, .10, -22, .32), (.62, .10, 22, .32)], 'shadow_screen': [(-.93, .24, 40, .33), (0, 0, 0, .63), (.93, .24, -40, .33)]}
FOOT = {'dressing': [(-.68, .68, -.28, .28), (-.24, .24, -.82, -.28)], 'armchair': [(-.44, .44, -.42, .44)], 'breakfast': [(-1.0, 1.24, -.54, .54)], 'case': [(-.52, .52, -.31, .31)], 'coat': [(-.30, .30, -.28, .28)], 'rocker': [(-.34, .34, -.52, .62)]}


def plan():
    placed, solid, moving = [], [], []

    def of(x, d, turn, u, v): a = math.radians(turn); return x + u * math.cos(a) - v * math.sin(a), d + u * math.sin(a) + v * math.cos(a)
    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})

    def slices(ring, n):
        """Upright blocks that follow a turned outline."""
        edge = [Vector(a).lerp(Vector(b), k / 20) for a, b in zip(ring, ring[1:] + ring[:1]) for k in range(21)]; low, high = min(q.y for q in edge), max(q.y for q in edge)
        for k in range(n):
            a, b = low + (high - low) * k / n, low + (high - low) * (k + 1) / n; xs = [q.x for q in edge if a - .02 <= q.y <= b + .02]; block(min(xs), max(xs), a, b)

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        spot = {'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(math.radians(turn), 5)}
        (moving if extra else placed).append({**spot, **(extra or {})})
        square = abs(turn % 90) < .01
        for x0, x1, y0, y1 in FOOT.get(piece, []):
            ring = [of(x, d, turn, u, v) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; slices(ring, 1 if square else 3)
        ring = []
        for cx, cy, a, half in PANELS.get(piece, []):
            for u in (-half, half): q = of(cx, cy, a, u, 0); ring.append(q)
        if ring: ring = [of(x, d, turn, *q) for q in [(u, v - .05) for u, v in ring] + [(u, v + .05) for u, v in reversed(ring)]]; slices(ring, 1 if square else 6)

    # Walls.
    put('doorwall', 0, 0, 180); put('doorwall', 0, 30, 0); put('partition', 0, 10, 0); put('partition', 0, 20, 180); put('runner', 0, 15)
    T = F + .06
    for s in (-1, 1): block(*sorted((s * 8, s * (8 - T))), 0, 30); [block(*sorted((s * 1.62, s * (8 - T))), a, b) for a, b in ((0, T), (30 - T, 30))]
    for d, s in ((10, 1), (20, -1)): block(*sorted((s * -(8 - T), s * -4.8)), d - B - .06, d + B + .06); block(*sorted((s * -2.2, s * (8 - T))), d - B - .06, d + B + .06)
    for s, d, turn in ((-1, F, 180), (1, 30 - F, 0)):  # plain wall
        for x in (-6.4, -3.2, 3.2, 6.4): put('bay', x, d, turn)
        for x, y in ((2.75, 2.15), (3.70, 1.85), (3.70, 2.50), (-2.75, 2.15), (-3.70, 1.85), (-3.70, 2.50)): put('portrait', x, d, turn, y)
    for d, s in ((10, 1), (20, -1)):
        for x in (-6.4, 3.2, 6.4): put('bay', s * x, d - B, 0); put('bay', s * x, d + B, 180)
        for x in (2.1, 3.45, -6.35): put('portrait', s * x, d - B, 0, 1.95); put('portrait', s * x, d + B, 180, 1.95)
    # What is in all three rooms.
    for k, name in enumerate('abc'):
        d = 10 * k; m = d + 5
        put('bedroom', 0, m); put('details_' + name, 0, m)
        for y in (-3.2, 3.2): put('bay', -8 + F, m + y, 90)
        for y in (0, 3.2): put('bay', 8 - F, m + y, -90)
        put('portrait', -8 + F, m + 1.85, 90, 2.1) if k < 2 else None; put('portrait', -8 + F, m - 1.85, 90, 2.1); block(-7.44, -6.96, d + .52, d + .98)
        block(-8 + T, -6.72, d + 7.40, d + 9.38); block(7.15, 8 - T, d + 4.42, d + 5.62); block(5.24, 5.86, d + 9.36, d + 10 - B - .06 if k < 2 else 30 - T)
        if k < 2:
            put('bedstead', BED[0], m + BED[1]); block(BED[0] - 1.0, BED[0] + 1.0, m + BED[1] - 1.14, m + BED[1] + 1.14)
            for s in (-1, 1): put('night', BED[0] + s * 1.38, m + BED[1] + .80); a, b = sorted((s * 1.0, s * 1.64)); block(BED[0] + a, BED[0] + b, m + BED[1] + .56, m + BED[1] + 1.04)
    # The first room, as it should be.
    put('dressing', -7.40, 1.95, 90); put('armchair', 7.10, 3.15, -90); put('breakfast', -6.45, 5.05, 90); put('screen', -6.15, 8.50, 90); put('case', 2.45, 3.05, 0); put('armchair', -4.0, 2.35, 128); put('coat', -2.65, .85, 188)
    # The second: nearly.
    put('dressing', -7.40, 11.95, 90); put('armchair', 6.95, 13.15, -35); put('breakfast', -6.45, 15.05, 90); put('screen', -6.30, 18.15, 90); put('case', 2.95, 13.05, 24); put('armchair', -.75, 11.35, 140); put('coat', .05, 14.75, 80)  # it stands by the bed now and looks down
    # The third: nothing is right.
    put('dressing', -6.55, 21.95, -90); put('armchair', 7.02, 23.05, 90); put('breakfast', -6.45, 25.05, -90); put('armchair', -2.6, 21.0, 180); put('coat', 2.55, 29.15, -14)
    put('shadow_screen', -3.15, 25.75, 50, 0, {'node': 'brush', 'axis': 'z', 'speed': 1.5, 'swing': .17})
    put('rocker', 5.95, 25.35, -32, 0, {'node': 'rock', 'axis': 'x', 'speed': 1.25, 'swing': .13})
    put('swing_lamp', 0, 25, 0, UNDER, {'node': 'swing', 'axis': 'z', 'speed': 1.1, 'swing': .13})
    put('fan', 0, 15, 0, UNDER, {'node': 'blades', 'axis': 'y', 'speed': .9})
    block(CASE[0] - .56, CASE[0] + .56, 25 + CASE[1] - .40, 25 + CASE[1] + .48)

    wardrobes = [{'x': 7.0, 'z': -(d + 8.2), 'rotY': -1.5708} for d in (0, 10, 20)]
    dressers = [{'x': 0.0, 'z': -(d + 9.19), 'rotY': 0.0} for d in (0, 10)]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': q, **({'spark': True} if sp else {})} for x, d, y, c, i, q, sp in (
        (.74, 5.6, 1.45, '#ffa850', 1.15, 9, 0), (3.50, 5.6, 1.45, '#ffa850', 1.15, 9, 0), (-2.3, 4.2, 3.2, '#ffbc70', 1.6, 14, 0),
        (.74, 15.6, 1.5, '#ffa04c', 1.35, 11, 0), (-5.9, 15.0, 2.7, '#8fb0ff', .85, 11, 0),
        (-5.6, 24.4, 3.0, '#86aeff', 1.5, 15, 0), (0, 25.0, 3.45, '#ffd9a0', 1.0, 11, 1), (4.3, 26.9, 3.2, '#9fbcff', .95, 11, 0))]
    everything = solid + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.10, .525) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': -2.7, 'y': 2.05, 'z': -13.0}, 'lights': lights}, everything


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
    ways = {}  # shut one side of the bed (or of the suitcase), then the other: the way on must stay open
    for d in (5.15, 15.15, 24.95):
        for name, a, b in (('left', -8, BED[0]), ('right', BED[0], 8)):
            shut = lib.grid(boxes + [{'minX': a, 'maxX': b, 'minZ': -d - .2, 'maxZ': -d + .2}]); ways[f'{d} m, {name} shut'] = [bool(flood(shut >= q, lib.cell(0, -2))[lib.cell(0, -L + 2)]) for q in (.4, .99)]
    report['another way round (1 m wide, 2.2 m wide)'] = ways
    lost, ij = 0, np.indices(room.shape).reshape(2, -1).T
    doors = [(-3.5, 10), (3.5, 20)]
    for c in spots[::7]:
        at = lib.spot_of(c)
        if any(math.dist((at[0], -at[1]), q) < 1.9 for q in doors): continue  # the openings between the rooms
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
    must(report['exit reached'] and all(report['wardrobe and dresser fronts reached']) and not any(clear), 'something cannot be reached'); must(report['exit reached on 2.2 m wide ways'], 'narrow'); must(all(q[0] for q in ways.values()), 'only one way'); must(lost <= 5, 'dead end')
    must(not any(report['colliders in the door zones']) and not clash, 'colliders'); must(report['free round the eyes (m)'] > 1, 'eyes')
    print('CHECK plan', json.dumps(report, indent=1))
    for c in clash[:8]: print('CLASH', c)


def spin(s): return Matrix.Translation((s['x'], -s['z'], s['y'])) @ Matrix.Rotation(s['rotY'], 4, 'Z')


def check_world(layout, by_name, child):
    pts, tris, owner, outside, count = [], [], [], {}, 0
    items = [(s['piece'], by_name[s['piece']].data, spin(s)) for s in layout['placements'] + layout['moving']] + [(s['piece'] + '/' + s['node'], child[s['piece']][0].data, spin(s) @ Matrix.Translation(child[s['piece']][1])) for s in layout['moving']]
    for name, mesh, m in items:
        m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; low, high = q.min(0), q.max(0)
        if low[0] < -8.001 or high[0] > 8.001 or low[1] < -.001 or high[1] > L + .001 or low[2] < -.002 or high[2] > H + .001: outside.setdefault(name, []).append((low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); owner += [name] * (len(t) // 3); count += len(q)
    pts, tris, owner = np.concatenate(pts), np.concatenate(tris), np.array(owner)
    print('CHECK outside the room:', {k: v[0] for k, v in outside.items()} or 'none'); must(not outside, 'out of bounds')
    corner = pts[tris]; lo, hi = corner.min(1), corner.max(1)
    def within(x0, x1, d0, d1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > d0) & (lo[:, 1] < d1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.79, 1.79, .37, 4, .035, 4.1), 'exit zone': within(-1.79, 1.79, L - 4, L - .37, .035, 4.1), 'entrance casing': within(-1.57, 1.57, F + .01, .7, .035, 4.1), 'exit casing': within(-1.57, 1.57, L - .7, L - F - .01, .035, 4.1),
             'door openings': within(-1.19, 1.19, -1, .25, .035, 3.49) + within(-1.19, 1.19, L - .25, L + 1, .035, 3.49), 'first opening': within(-4.79, -2.21, 9.5, 10.5, .035, 3.59), 'second opening': within(2.21, 4.79, 19.5, 20.5, .035, 3.59)}
    print('CHECK door zones hold:', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones')
    rush = {f'{a}-{b} m high': [n for n in within(-1.1, 1.1, .5, L - .5, a, b)] for a, b in ((.7, 1.4), (1.4, 2.35), (2.75, 3.3), (3.3, 3.7), (3.7, 4.1))}
    print("CHECK along Rush's line, 1.1 m to each side:", rush, '| in the middle of the broken fan light', within(-.5, .5, 9.5, 10.5, 2.65, 3.4) or 'nothing')
    must(set(rush['2.75-3.3 m high']) <= {'partition'} and not within(-.5, .5, 9.5, 10.5, 2.65, 3.4), 'something hangs in the line of the charge')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, total = 2600, PI * (3 - math.sqrt(5)), [], 0
    for x, y in ((0, 2), (5.4, 1.4), (-4.6, 3), (5, 7), (-4, 8.8), (-3.5, 10), (-3.6, 13), (4.8, 15), (0, 17.6), (3.5, 20), (3.4, 22), (0, 24), (-3.9, 27.5), (0, 28.6), (4.4, 28)):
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
    for s in layout['moving']:  # moving parts against everything still
        part, at = child[s['piece']]; base = spin(s) @ Matrix.Translation(at); centre = base.translation; hits, lowest = set(), 9
        trees = [(n, BVHTree.FromPolygons([mm @ v.co for v in m.vertices], [tuple(f.vertices) for f in m.polygons])) for n, m, mm in items if '/' not in n and n not in ('runner', 'doorwall', 'partition') and (mm.translation - centre).length < 9]
        for a in ([-s['swing'], 0, s['swing']] if 'swing' in s else [k / 12 * math.tau for k in range(12)]):
            turn = {'y': Matrix.Rotation(a, 4, 'Z'), 'z': Matrix.Rotation(-a, 4, 'Y'), 'x': Matrix.Rotation(a, 4, 'X')}[s['axis']]
            q = [base @ turn @ v.co for v in part.data.vertices]; lowest = min(lowest, min(v.z for v in q)); own = BVHTree.FromPolygons(q, [tuple(f.vertices) for f in part.data.polygons]); hits |= {n for n, t in trees if own.overlap(t)}
        print(f"CHECK {s['piece']}: its {s['node']} meets", hits or 'nothing', '| lowest point', round(lowest, 3))


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = {nodes[i]['name'] for i in head['scenes'][0]['nodes']}; need = {s['piece'] for s in layout['placements'] + layout['moving']}
    bent = [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix'))] + [nodes[i]['name'] for i in head['scenes'][0]['nodes'] if 'translation' in nodes[i]]
    kids = {n['name']: [nodes[c]['name'] for c in n['children']] for n in nodes if n.get('children')}
    must(need == top and not bent and all(s['node'] in kids.get(s['piece'], []) for s in layout['moving']), 'file nodes')
    print('CHECK file: pieces missing', need - top or 'none', '| not used', top - need or 'none', '| turned or moved', bent or 'none', '| children', kids, '| images, animations:', len(head.get('images', [])), len(head.get('animations', [])), '| corners', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']))


def simple(name, make):
    p = Piece(name); make(p); return done(p)


def main():
    start(31)
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'walnut': material('walnut', white, .62), 'silver': material('silver', white, .32, .42), 'glow-lamp': material('glow-lamp', '#ffcb84', .5, emit='#ffc070'), 'glow-moon': material('glow-moon', '#6f93cc', .3, emit='#5c86c8'), 'glow-paper': material('glow-paper', '#8a5528', .6, emit='#a8642a')}
    lib.WOOD, lib.DARK = WOOD, DARK
    screen_, rock, swing, fan = shadow_screen(), rocker(), swing_lamp(), ceiling_fan()
    pieces = [bedroom(), bay(), portrait(), doorwall(), partition(), coat(), runner(), simple('bedstead', bedstead), simple('night', night), dressing(), armchair(), breakfast(), case(), screen(), details_a(), details_b(), details_c(), screen_[0], rock[0], swing[0], fan[0]]
    child = {'shadow_screen': (screen_[1], (SHOULDER[0], 0, SHOULDER[1])), 'rocker': (rock[1], (0, 0, ROCK)), 'swing_lamp': (swing[1], (0, 0, -.03)), 'fan': (fan[1], (0, 0, -.56))}
    for root, node in (('shadow_screen', 'brush'), ('rocker', 'rock'), ('swing_lamp', 'swing'), ('fan', 'blades')):
        e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, e.location = next(o for o in pieces if o.name == root), child[root][1]; child[root][0].parent = e
    bpy.context.view_layer.update()
    os.makedirs(DRAFT, exist_ok=True); os.makedirs(ROOMS, exist_ok=True)
    out = os.path.join(DRAFT, 'bedrooms.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for o in pieces:
        parts = [o] + ([child[o.name][0]] if o.name in child else [])
        t, n, mats = sum(len(f.vertices) - 2 for q in parts for f in q.data.polygons), used.count(o.name), [m.name for q in parts for m in q.data.materials]
        total += t * n; calls += len(mats); print(f'PIECE {o.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}')
    mb = os.path.getsize(out) / 1e6
    print(f'TOTAL {total} triangles, {calls} draw calls, {mb:.3f} MB, {len(pieces)} pieces')
    must(total <= 110000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(mb < 1.2288, f'{mb:.2f} MB')
    by_name = {o.name: o for o in pieces}
    check_file(out, layout); check_world(layout, by_name, child)
    print('RESULT', 'NOT INSTALLED: ' + '; '.join(BAD) if BAD else 'all checks passed: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'bedrooms-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('bedrooms.glb', 'bedrooms-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        o = bpy.data.objects.new(f"{s['piece']}.{i:03d}", by_name[s['piece']].data); o.matrix_world = spin(s); bpy.context.scene.collection.objects.link(o)
        if s['piece'] in child: part, at = child[s['piece']]; q = bpy.data.objects.new(f"{s['piece']}-part.{i:03d}", part.data); q.matrix_world = spin(s) @ Matrix.Translation(at); bpy.context.scene.collection.objects.link(q)
    for o in list(bpy.data.objects):
        if '.' not in o.name: bpy.data.objects.remove(o)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0; bpy.context.scene['layout'] = json.dumps(layout)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'bedrooms.blend'), compress=True)


if __name__ == '__main__':
    main()
