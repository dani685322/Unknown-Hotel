"""The Kitchens: the vast basement kitchen of the hotel, its plan and its checks. Run with

    blender --background --factory-startup --threads 4 --python blender/kitchen_room.py

Same conventions as library.py and exit_room.py, whose builder and helpers are reused: pieces are modelled at the origin
(metres, Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = distance from the entrance.
Inside `p.wall()` coordinates are (x right, y up, z toward the viewer).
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
import exit_room as ex
from library import *
from exit_room import Part, mir, disc, quad, sheet, rivets, dial, handwheel, spin

W, L, H = lib.W, lib.L, lib.H = 20.0, 28.0, 5.6
T = .3                 # walls stand 0.3 m inside the boundary
IN = W / 2 - T         # inner face of the side walls
CREAM, GREEN, DEEP, GROUT = rgb('#a89a72'), rgb('#28523f'), rgb('#173428'), rgb('#2b2720')
WASH, SLATE, PALE, FLOOR = rgb('#7f7961'), rgb('#232526'), rgb('#746c56'), rgb('#100f0d')
IRON, BLACK, STEEL = rgb('#34373a'), rgb('#1b1b1c'), rgb('#84898a')
COPPER, GOLD, SILVER = rgb('#a9582f'), rgb('#c0933f'), rgb('#9aa09c')
PINE, OAK, DARKOAK = rgb('#7a5632'), rgb('#6a4226'), rgb('#3f2616')
CHINA, LINEN, FLOUR, DOUGH, BAKED = rgb('#c9c4b2'), rgb('#a8a28e'), rgb('#d8d0b8'), rgb('#cdb283'), rgb('#b98233')
SACK, ONION, HERB, STONE = rgb('#87704a'), rgb('#94572a'), rgb('#4c5a30'), rgb('#77746a')
FROST, ICE = rgb('#b7d4e6'), np.array([.55, .95, 1.5])
WARM, FIRE, LAMP = np.array([1.5, .85, .38]), np.array([1.8, .62, .16]), np.array([1.0, 1.25, .8])
RIM = np.array([.22, .5, .38])
PI = math.pi
DRAFT = os.path.join(tempfile.gettempdir(), 'kitchen-room-draft')
BAD = []
def must(ok, what):
    if not ok: BAD.append(what)


class Bit(Part):
    def __init__(self, name):
        super().__init__(name); self.mat = 'matte'

    def metal(self): self.mat = 'metal'; return self
    def matte(self): self.mat = 'matte'; return self

    def box(self, size, at, tone, skip='', ao=True):
        """Thin sticks share their corners: rounder to the eye and a third of the data."""
        if sorted(size)[1] > .062: return super().box(size, at, tone, skip, ao)
        (w, d, h), (x, y, z) = size, at
        i = self.add([(x + a * w / 2, y + b * d / 2, z + c * h / 2) for c in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [tone * t for t in (.85,) * 4 + (1.2,) * 4], ao)
        for side, loop in {'F': (0, 1, 5, 4), 'R': (1, 2, 6, 5), 'B': (2, 3, 7, 6), 'L': (3, 0, 4, 7), 'T': (4, 5, 6, 7), 'D': (3, 2, 1, 0)}.items():
            if side not in skip: self.tie([i + q for q in loop])
    def done(self, reach=.45, floor=.25, lamps=(), dirt=1.0): return super().done(reach, floor, lamps, dirt, {'brass': 'metal', 'iron': 'matte'})


# ---------------------------------------------------------------- small things
def blob(p, at, size, tone, n=7, m=4, wob=.0, seed=0):
    """A lumpy ellipsoid: bread, onions, sacks, coals."""
    k = random.Random(seed or hash((round(at[0], 3), round(at[1], 3))) % 9999)
    rows = []
    for j in range(m + 1):
        a = -PI / 2 + PI * j / m
        if j in (0, m): rows.append(p.add([(at[0], at[1], at[2] + size[2] * math.sin(a))], [tone * (.6 if j == 0 else 1.2)])); continue
        rows.append(p.add([(at[0] + size[0] * math.cos(a) * math.cos(b) * (1 + k.uniform(-wob, wob)), at[1] + size[1] * math.cos(a) * math.sin(b) * (1 + k.uniform(-wob, wob)), at[2] + size[2] * math.sin(a)) for b in ((i + .5 * (j % 2)) / n * math.tau for i in range(n))], [tone * (.75 + .45 * j / m) * k.uniform(.9, 1.1) for _ in range(n)]))
    for i in range(n):
        j = (i + 1) % n
        p.tie((rows[0], rows[1] + j, rows[1] + i)); p.tie((rows[m - 1] + i, rows[m - 1] + j, rows[m]))
        for a, b in zip(rows[1:-1], rows[2:-1]): p.tie((a + i, a + j, b + j, b + i))


def dish(p, x, y, z, r=.17, sides=13, tone=CHINA):
    with p.moved((x, y, z)): p.turn([(r, .020, .8), (r * .95, .030, RIM), (r * .88, .028, .95), (r * .64, .012, .8), (0, .011, 1.0)], tone, sides)


def plate_up(p, x, y, z, r, lean=10, tone=CHINA):
    """A plate standing on a shelf, leaning back."""
    with p.moved((x, y, z), (90 - lean, 0, 0)), p.moved((0, r, 0)): p.turn([(r, 0, .8), (r * .95, .018, RIM * 1.3), (r * .62, .006, .85), (0, .008, 1.1)], tone, 8)


BOW = [(math.radians(-70 + k * 320 / 7)) for k in range(8)]
KEY = [(-.011, -.1), (.044, -.1), (.044, -.076), (.012, -.076), (.012, -.06), (.037, -.06), (.037, -.037), (.012, -.037)] + [(.045 * math.cos(a), .078 + .045 * math.sin(a)) for a in BOW]


def key(p, x, y, z, turn=0, tone=BAKED, s=1.0, h=.017, hole=None):
    """The biscuit: a small key, slightly puffed, with a hole in its bow."""
    with p.moved((x, y, z), (0, 0, turn)):
        n = len(KEY)
        low = p.add([(a * s * 1.06, b * s * 1.03, 0) for a, b in KEY], [tone * .55] * n)
        top = p.add([(a * s * .93, b * s * .985 + .0012, h) for a, b in KEY], [tone * (1.15 if k % 3 else .95) for k in range(n)])
        p.tie(range(top, top + n))
        for i in range(n): p.tie((low + i, low + (i + 1) % n, top + (i + 1) % n, top + i))
        p.face([(.017 * s * math.cos(a), .078 * s + .017 * s * math.sin(a), h + .001) for a in (k / 6 * math.tau for k in range(6))], (BAKED * .12 if hole is None else hole), False)


def flat_key(p, x, y, z, turn, tone, s=1.0):
    with p.moved((x, y, z), (0, 0, turn)): p.face([(a * s, b * s, 0) for a, b in KEY], tone, False)


def pot(p, x, y, z, r, h, tone=COPPER, lid=True, sides=11):
    """Stock pot with rolled rim, two ears and a lid."""
    with p.moved((x, y, z)):
        body = [(r * .97, 0, .7), (r, h * .92, 1.1), (r * 1.05, h * .95, 1.4), (r * 1.05, h, 1.5)]
        p.turn(body + ([(r * .96, h + .02, 1.2), (.02, h + .055, 1.3), (.045, h + .10, 1.5), (0, h + .13, 1.5)] if lid else [(r * .95, h, 1.2), (r * .92, h * .35, .5), (0, h * .35, .3)]), tone, sides)
        for s in (-1, 1): p.pipe([(s * r, -.07, h * .72), (s * (r + .07), -.05, h * .76), (s * (r + .07), .05, h * .76), (s * r, .07, h * .72)], .013, GOLD, 4)


def pan(p, r, h, long, tone=COPPER, sides=10):
    """A saucepan hanging by its handle from (0, 0): its bottom looks at the viewer (wall coordinates)."""
    with p.moved((0, -long - r, 0)):
        p.turn([(0, h - .012, .6), (r * .9, h - .012, .5), (r * .97, 0, .9), (r * 1.04, .004, 1.05), (r * .92, h, 1.2), (0, h + .003, 1.1)], tone, sides)
    p.box((.034, long + .02, .012), (0, -long / 2 - .01, .02), IRON * 1.2, 'FB')
    p.pipe([(0, -.02, .02), (.0, .045, .0), (0, .02, -.04)], .007, STEEL, 3)


def ladle(p, long=.42, r=.06, tone=STEEL):
    """Hangs from (0, 0) in wall coordinates."""
    p.pipe([(0, .02, 0), (0, -long * .6, .008), (0, -long, 0)], .009, tone, 3)
    with p.moved((0, -long - r * .4, .03), (-90, 0, 0)): p.turn([(0, -r * .8, .7), (r * .75, -r * .55, .9), (r, 0, 1.3), (0, -r * .5, .5)], tone, 6)


def jar(p, x, y, z, r, h, tone, lid=LINEN, sides=6):
    with p.moved((x, y, z)): p.turn([(r, 0, .7), (r, h * .7, 1.15), (r * .72, h * .85, lid / np.maximum(tone, .02) * .8), (r * .74, h, lid / np.maximum(tone, .02) * 1.1), (0, h, lid / np.maximum(tone, .02))], tone, sides)


def bottle(p, x, y, z, r, h, tone):
    with p.moved((x, y, z)): p.turn([(r, 0, .6), (r, h * .58, 1.2), (r * .34, h * .78, 1), (r * .4, h * .97, 1.6), (0, h, 1.6)], tone, 6)


def bowl(p, x, y, z, r, tone, fill=None):
    with p.moved((x, y, z)):
        h = r * .62
        if fill is None: p.turn([(r * .47, 0, .6), (r * .86, h * .6, 1), (r, h, 1.35), (r * .93, h, 1.2), (r * .7, h * .4, .7), (0, .03, .6)], tone, 10)
        else:
            p.turn([(r * .47, 0, .6), (r * .86, h * .6, 1), (r, h, 1.35), (r * .93, h, 1.2), (r * .88, h * .8, .8)], tone, 10)
            p.turn([(r * .89, h * .8, .8), (r * .5, h * 1.0, 1.05), (0, h * 1.25, 1.1)], fill, 10)


def sack(p, x, y, z, r, h, tone, turn=0, seed=1, tied=True):
    k = random.Random(seed); m = 8
    with p.moved((x, y, z), (0, 0, turn)):
        rows = []
        prof = [(.86, 0, .55), (1.04, .12, .8), (1.06, .4, 1), (.92, .66, 1.05), (.62, .84, .95), (.2, .92, .6)] + ([(.34, 1.0, 1.15), (.12, 1.02, .5)] if tied else [])
        for a, b, t in prof:
            rows.append(p.add([(r * a * (1 + .09 * math.sin(3 * c + seed) + k.uniform(-.05, .05)) * math.cos(c), r * .84 * a * (1 + k.uniform(-.06, .06)) * math.sin(c), h * b + k.uniform(-.01, .01) * (b > 0)) for c in (i / m * math.tau for i in range(m))], [tone * t * k.uniform(.82, 1.12) for _ in range(m)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(m): j = (i + 1) % m; p.tie((a + i, a + j, b + j, b + i))
        p.tie(range(rows[-1], rows[-1] + m))


def cutlery(p, kind, at, rot, tone=SILVER):
    with p.moved(at, rot):
        q = lambda x0, x1, y0, y1, t=1.0: p.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [tone * t * .8, tone * t * .9, tone * t * 1.3, tone * t], False)
        if kind == 0:
            p.face([(-.013, 0, 0), (.013, 0, 0), (.015, .13, 0), (-.004, .17, 0), (-.013, .13, 0)], tone, False)
            p.face([(-.012, -.11, .002), (.012, -.11, .002), (.011, 0, .002), (-.011, 0, .002)], DARKOAK * 1.6 if at[0] > 0 else CHINA * .6, False)
        elif kind == 1:
            p.face([(-.008, -.12, 0), (.008, -.12, 0), (.007, .04, 0), (.02, .058, 0), (.02, .082, 0), (-.02, .082, 0), (-.02, .058, 0), (-.007, .04, 0)], [tone * t for t in (.8, .8, 1, 1.2, 1.2, 1.2, 1.2, 1)], False)
            for x in (-.0155, 0, .0155): p.face([(x - .0045, .082, 0), (x + .0045, .082, 0), (x, .148, 0)], tone * 1.2, False)
        else:
            q(-.007, .007, -.12, .05)
            c = p.add([(0, .082, -.007)], [tone * .5], False); ring = p.add([(.022 * math.cos(a), .082 + .036 * math.sin(a), .003) for a in (k / 7 * math.tau for k in range(7))], [tone * 1.3] * 7, False)
            for i in range(7): p.tie((c, ring + i, ring + (i + 1) % 7))


def planks(p, w, l, z, thick, n, tone, skip='', dirt=.18):
    """A table top of boards along y."""
    b = w / n
    for k in range(n):
        x, t = -w / 2 + (k + .5) * b, tone * rng.uniform(1 - dirt, 1 + dirt)
        p.box((b - .006, l + rng.uniform(-.012, .012), thick), (x, 0, z - thick / 2), t, skip + ('L' if k else '') + ('R' if k < n - 1 else ''))
    p.face([(-w / 2 + .01, -l / 2 + .02, z - .012), (w / 2 - .01, -l / 2 + .02, z - .012), (w / 2 - .01, l / 2 - .02, z - .012), (-w / 2 + .01, l / 2 - .02, z - .012)], tone * .25, False)


def trestle(p, w, l, z, tone, drawers=False, legs=(-1, 1)):
    """The solid farmhouse table all work happens on. Long side along y."""
    planks(p, w, l, z, .075, 5, tone)
    p.sweep(rect(w - .12, l - .16), [(0, z - .2, .7), (0, z - .19, 1), (0, z - .075, .8)], tone * .72)
    for y in legs:
        for x in (-1, 1):
            with p.moved((x * (w / 2 - .13), y * (l / 2 - .16), 0)):
                p.box((.11, .11, .2), (0, 0, z - .24), tone * .75, 'TD')
                p.turn([(.045, 0), (.06, .06, 1.3), (.038, .11), (.066, z - .5, 1.2), (.04, z - .42), (.062, z - .36, 1.35)], tone * .72, 7)
    p.box((w - .3, l - .42, .035), (0, 0, .2), tone * .6, '')
    if drawers:
        for s in (-1, 1):
            for y in (-l / 4, l / 4):
                with p.moved((s * (w / 2 - .06), y, z - .135), (90, 0, 90 * s)):
                    p.sweep(rect(.62, .095), [(0, 0), (-.008, .014, 1.4)], tone * .8, cap=1.0); p.box((.1, .02, .02), (0, 0, .024), IRON * 1.6, 'D')


# ---------------------------------------------------------------- the shell
def soil(x, y, seed):
    """Grease that has run down the wall."""
    v = noise.fractal(Vector((x * 1.5 + seed * 7.1, y * .4, seed * 1.3)), 1.0, 2.0, 3)
    return (1 - .62 * min(1, max(0, v * 1.7 + .12))) * (1 - .30 * max(0, (y - 2.4) / 3.2)) * (1 - .35 * max(0, .7 - y))


def tile(p, a, b, c, d, tone, seed):
    k = rng.random()
    if k < .022: return
    t = tone * rng.uniform(.82, 1.12) * soil((a + b) / 2, (c + d) / 2, seed)
    if k < .085:  # cracked across
        u, v = a + (b - a) * rng.uniform(.25, .75), a + (b - a) * rng.uniform(.2, .8)
        p.face([(a, c, 0), (u, c, 0), (v, d, 0), (a, d, 0)], t * .85); p.face([(u + .011, c, 0), (b, c, 0), (b, d, 0), (v + .008, d, 0)], t * .68)
        return
    p.face([(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], [t * .9, t * .9, t * 1.1, t * 1.1])


def tiling(p, x0, x1, seed, foot=True):
    """Dado of green tiles, a chequered border, cream tiles in brick bond, whitewashed brick above."""
    quad(p, x0, x1, 0, 5.6, -.012, GROUT)
    g = .006
    n = round((x1 - x0) / .25)
    for j in range(5):
        for i in range(n * 3 // 4): tile(p, x0 + i / 3 + g, x0 + (i + 1) / 3 - g, .27 + j * .25 + g, .52 + j * .25 - g, GREEN, seed)
    quad(p, x0, x1, 1.53, 1.65, -.002, DEEP)
    for i in range(n):  # a line of cream lozenges
        a = x0 + (i + .5) * .25; p.face([(a - .085, 1.59, .001), (a, 1.542, .001), (a + .085, 1.59, .001), (a, 1.638, .001)], CREAM * rng.uniform(.7, .95), False)
    bw, bh = .4, .2
    for j in range(10):
        x = x0 - (bw / 2 if j % 2 else 0)
        while x < x1 - .02:
            a, b = max(x, x0), min(x + bw, x1)
            if b - a > .04: tile(p, a + g, b - g, 1.665 + j * bh + g, 1.665 + (j + 1) * bh - g, CREAM, seed)
            x += bw
    ex.bricks(p, x0, x1, 3.80, 5.6, 0, None, .62, .3, WASH * .7)


def dress(p, line):
    """Skirting, the moulding between glaze and green, and the picture rail. `line` is a path on the floor plan."""
    p.sweep(line, [(.05, 0), (.05, .2, 1.1), (.03, .24, 1.7), (0, .265, 1.2)], BLACK * 1.3, False)
    p.sweep(line, [(0, 3.67, .8), (.05, 3.69, .9), (.06, 3.74, 1.5), (.03, 3.79, 1.3), (0, 3.80)], DEEP * 1.5, False)


def wall(name, kind, seed):
    rng.seed(seed); noise.seed_set(seed); p = Bit(name)
    dress(p, [(-2, -T), (2, -T)])
    with p.wall((0, -T, 0)):
        tiling(p, -2, 2, seed)
        for y, r, t in ((4.24, .062, COPPER * .75), (4.42, .04, IRON * 1.2)):
            p.pipe([(-2, y, .12), (2, y, .12)], r, t, 6)
            for x in (-1.2,) if y < 4.3 else (.9,):
                with p.moved((x, y, .12), (0, 90, 0)): p.turn([(r, -.045, .8), (r * 1.4, -.04, .8), (r * 1.4, .04, 1.4), (r, .045, 1.2)], t, 7)
        for x in (-1.5, .5): p.box((.05, .36, .02), (x, 4.32, .01), IRON, 'DFB'); p.box((.05, .03, .17), (x, 4.155, .085), IRON, 'D')
        if kind == 'vent':
            with p.moved((-.2, 4.86, 0)):
                p.turn([(.37, 0, .8), (.37, .04, 1.1), (.3, .06, 1.6), (.28, .0, .8)], IRON, 14); p.face(disc(.3, 14, z=.004), BLACK * .3, False)
                for k in range(5): p.box((.54 - .12 * abs(k - 2), .035, .02), (0, -.2 + k * .1, .03), IRON * 1.2, 'D')
            for k in range(5):  # what has run out of it
                x = -.42 + k * .11; h = rng.uniform(.25, .62); w = rng.uniform(.02, .05)
                p.face([(x - w * .3, 4.5 - h, .003), (x + w * .3, 4.5 - h, .003), (x + w, 4.56, .003), (x - w, 4.56, .003)], [WASH * .5, WASH * .5, BLACK, BLACK], False)
        else:
            p.pipe([(1.45, 4.24, .12), (1.45, 3.9, .12), (1.45, 3.0, .07), (1.45, 1.72, .07), (1.45, 1.66, .0)], .032, COPPER * .8, 5)
            handwheel(p, 1.45, 2.75, .11, .08, rgb('#6f2119'), .09, 7)
            for y in (3.4, 2.1): p.box((.12, .035, .1), (1.45, y, .05), IRON, 'D')
    return p.done(.35, .3, dirt=.9)


def gate():
    """The middle 4 m of both end walls. The game's casing goes over the opening."""
    rng.seed(6); noise.seed_set(6); p = Bit('gate')
    with p.wall((0, -T, 0)):
        for s in (-1, 1):
            x0, x1 = sorted((s * 1.2, s * 2.0))
            quad(p, x0, x1, 0, 3.8, -.012, GROUT)
            for j in range(5):
                for i in range(3): tile(p, *sorted((s * (1.25 + i * .25 + .006), s * (1.25 + (i + 1) * .25 - .006))), .27 + j * .25 + .006, .52 + j * .25 - .006, GREEN, 6)
            for j in range(10):
                for a, b in (((1.4, 1.8), (1.8, 2.0)) if j % 2 else ((1.6, 2.0),)): tile(p, *sorted((s * (a + .006), s * (b - .006))), 1.671 + j / 5, 1.859 + j / 5, CREAM, 6)
            quad(p, *sorted((s * 1.45, s * 2.0)), 1.53, 1.65, 0, DEEP)
            p.face(mir([(1.2, 0, -T), (1.2, 0, 0), (1.2, 3.5, 0), (1.2, 3.5, -T)], -s), GROUT)
        quad(p, -2, 2, 3.5, 5.6, -.012, GROUT)
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -T), (-1.2, 3.5, -T)][::-1], GROUT)
        ex.bricks(p, -2, 2, 3.80, 5.6, 0, None, .62, .3, WASH * .7)
        for s in (-1, 1): p.box((.39, .24, .05), (s * 1.805, .12, .025), BLACK * 1.3, 'FD')
        for x in (-1, 1): p.box((.38, .1, .05), (x * 1.81, 3.74, .025), DEEP * 1.5, 'F')
        for y, r, t in ((4.24, .062, COPPER * .75), (4.42, .04, IRON * 1.2)):  # the pipes dive into the wall beside the door
            for s in (-1, 1): p.pipe([(s * 2, y, .12), (s * 1.8, y, .12), (s * 1.72, y, .08), (s * 1.70, y, -.02)], r, t, 6)
    return p.done(.35, .3, dirt=.9)


def floor():
    """5 x 4 m of chequered stone, worn, cracked and stained."""
    rng.seed(14); noise.seed_set(14); p = Bit('floor')
    quad(p, -2.5, 2.5, -2, 2, .004, FLOOR, False)
    for i in range(10):
        for j in range(8):
            a, b, g = -2.5 + i * .5, -2 + j * .5, .007
            t = (PALE if (i + j) % 2 else SLATE * 1.25) * rng.uniform(.72, 1.08)
            tone = lambda x, y: t * (1 - .5 * min(1, max(0, noise.fractal(Vector((x * .9, y * .9, 4)), 1, 2, 3) * 1.4 + .15)))
            pts = [(a + g, b + g), (a + .5 - g, b + g), (a + .5 - g, b + .5 - g), (a + g, b + .5 - g)]
            k = rng.random()
            if k < .10:  # a corner gone
                c = rng.uniform(.08, .2); pts = [(a + g + c, b + g), *pts[1:], (a + g, b + g + c * rng.uniform(.6, 1.3))]
            if k > .90:
                u, v = rng.uniform(.12, .38), rng.uniform(.12, .38)
                for q in ([pts[0], (a + u, b + g), (a + v, b + .5 - g), pts[3]], [(a + u + .012, b + g), pts[1], pts[2], (a + v + .012, b + .5 - g)]): p.face([(x, y, .014) for x, y in q], [tone(x, y) * rng.uniform(.7, 1) for x, y in q], False)
            else: p.face([(x, y, .014) for x, y in pts], [tone(x, y) for x, y in pts], False)
    return p.done(.12, .6, dirt=.5)


def ceiling():
    """A 4 m bay, 20 m across: a brick arch between half girders, and the two long beams on the columns."""
    rng.seed(9); noise.seed_set(9); p = Bit('ceiling')
    n, m = 8, 20
    up = lambda y: 5.12 + .45 * (1 - (y / 2) ** 2)
    first = len(p.points)
    for i in range(n + 1):
        y = -2 + 4 * i / n
        damp = lambda x: .62 - .42 * min(1, max(0, noise.fractal(Vector((x * .35, y * .55, 2.7)), 1, 2, 4) * 1.5 + .25)) - .16 * (abs(y) / 2) ** 3
        p.add([(-10 + j, y, up(y)) for j in range(m + 1)], [WASH * damp(-10 + j) for j in range(m + 1)])
    for i in range(n):
        for j in range(m): a = first + i * (m + 1) + j; p.tie((a, a + m + 1, a + m + 2, a + 1))
    for x in (-7.4, -1.1, 1.1, 7.4): p.pipe([(x, -1.99, 5.06), (x, 1.99, 5.06)], .02, IRON * 1.3, 4)  # tie rods
    for s in (-1, 1):
        a, b, c = s * 2.002, s * 1.98, s * 1.86
        for f, t in (([(-10, b, 5.02), (10, b, 5.02), (10, b, 5.2), (-10, b, 5.2)], .7), ([(-10, c, 4.97), (10, c, 4.97), (10, c, 5.02), (-10, c, 5.02)], 1.5)): p.face(f[::1 if s > 0 else -1], IRON * t)
        p.face([(-10, a, 4.97), (10, a, 4.97), (10, c, 4.97), (-10, c, 4.97)][::1 if s > 0 else -1], IRON * .9)
        for k in range(10): p.face([(-9.03 + k * 2, b, 5.2), (-9.03 + k * 2, c, 5.02), (-8.97 + k * 2, c, 5.02), (-8.97 + k * 2, b, 5.2)][::1 if s > 0 else -1], IRON)
    for x in (-4.7, 4.7):
        p.box((.26, 4, .05), (x, 0, 4.645), IRON * 1.1, 'FB'); p.box((.05, 4, .28), (x, 0, 4.81), IRON * .8, 'FBTD'); p.box((.26, 4, .05), (x, 0, 4.945), IRON, 'FBT')
        for s in (-1, 1):
            for y in (-1.5, -.5, .5, 1.5): p.face(([(x + s * .025, y - .02, 4.92), (x + s * .025, y - .02, 4.67), (x + s * .11, y - .02, 4.67)])[::-s], IRON); p.face(([(x + s * .025, y + .02, 4.92), (x + s * .025, y + .02, 4.67), (x + s * .11, y + .02, 4.67)])[::s], IRON)
    return p.done(.5, .3, dirt=1.0)


def column():
    p = Bit('column')
    p.sweep(rect(.42, .42), [(0, 0), (0, .16), (-.03, .2, 1.4), (-.05, .5), (-.07, .53, 1.4)], IRON, cap=1.1)
    p.turn([(.15, .52), (.17, .56, 1.5), (.13, .62)], IRON * 1.1, 14)
    p.turn([(.125, .62), (.12, 2.2, 1.1), (.10, 3.95)], GREEN * .8, 14, flute=.12)
    p.turn([(.12, 3.93), (.145, 3.97, 1.5), (.11, 4.03), (.12, 4.14), (.2, 4.32, 1.3), (.22, 4.36, 1.5)], IRON * 1.1, 14)
    p.box((.46, .46, .09), (0, 0, 4.405), IRON * 1.2); p.box((.3, .5, .17), (0, 0, 4.535), IRON, 'TD')
    for s in (-1, 1):  # scrolled brackets along the beam
        with p.moved((-.03, s * .12, 4.6), (90, 0, 90 * s)) if s > 0 else p.moved((.03, s * .12, 4.6), (90, 0, 90 * s)):
            p.plate([(0, 0), (0, -.62), (.06, -.62), (.12, -.36), (.34, -.12), (.66, -.06), (.66, 0)], .06, IRON * 1.1, True)
    ring = [(.17 * math.cos(a), .17 * math.sin(a), 1.7) for a in (k / 10 * math.tau for k in range(10))]
    p.pipe(ring + ring[:2], .012, STEEL, 4)
    for k in range(3):  # hooks with a cloth, a skimmer and a ladle
        a = k / 3 * math.tau + .6
        with p.moved((.175 * math.cos(a), .175 * math.sin(a), 1.68), (90, 0, math.degrees(a) + 90)):
            if k: ladle(p, .34 + .08 * k, .055)
            else:
                rows = [p.add([(w * q, y, .012 + .022 * (i % 2)) for i, q in enumerate((-1, -.5, 0, .5, 1))], [LINEN * t * (.62 if i % 2 == 0 else .3) for i in range(5)]) for y, w, t in ((-.44, .085, .6), (-.2, .06, .8), (0, .025, 1))]
                for a_, b_ in zip(rows, rows[1:]):
                    for i in range(4): p.tie((a_ + i, a_ + i + 1, b_ + i + 1, b_ + i))
    return p.done(.35, .3)


# ---------------------------------------------------------------- the range
def holed(p, x0, x1, y0, y1, hole, deep, tone, inner):
    """Upright front with a square mouth `hole` = (x0, x1, y0, y1) and the inside of it, open at the back."""
    a, b, c, d = hole
    for q in ((x0, a, y0, y1), (b, x1, y0, y1), (a, b, y0, c), (a, b, d, y1)):
        if q[1] - q[0] > .001 and q[3] - q[2] > .001: quad(p, *q, 0, tone)
    p.face([(a, c, 0), (a, d, 0), (a, d, -deep), (a, c, -deep)][::-1], inner); p.face([(b, c, 0), (b, d, 0), (b, d, -deep), (b, c, -deep)], inner)
    p.face([(a, c, 0), (b, c, 0), (b, c, -deep), (a, c, -deep)], inner * 1.2); p.face([(a, d, 0), (b, d, 0), (b, d, -deep), (a, d, -deep)][::-1], inner * .8)


def oven_door(p, x, y, w, h, tone, crest=False):
    """In wall coordinates, centred on (x, y)."""
    p.sweep(rect(w, h, x, y), [(.03, 0), (.03, .02, 1.3), (0, .03, 1.2), (0, .06, 1.3), (-.03, .065, 1.6), (-.05, .04, .8), (-.11, .055, 1.4)], tone, cap=1.15)
    for s in (-1, 1):
        p.box((.3, .045, .03), (x - w / 2 + .1, y + s * h * .3, .07), IRON * 1.7, 'D')
        with p.moved((x - w / 2 - .035, y + s * h * .3, .05), (-90, 0, 0)): p.turn([(.024, -.05), (.024, .05, 1.4), (0, .06, 1.4)], IRON * 1.7, 6)
    p.metal()
    p.pipe([(x + w / 2 - .09, y - .1, .05), (x + w / 2 - .09, y - .1, .12), (x + w / 2 - .09, y + .1, .12), (x + w / 2 - .09, y + .1, .05)], .014, GOLD, 5)
    if crest: keyhole(p, x, y, .62, False)
    p.matte()


def range_():
    """7.3 m wide, 1.55 deep. y = 0 is the face of the wall."""
    rng.seed(33); noise.seed_set(33); p = Bit('range')
    B, F = BLACK * 1.35, 1.25
    # piers and sooty back
    for s in (-1, 1):
        p.box((.36, 1.2, 2.3), (s * 3.44, -.6, 1.15), GROUT, 'BTD')
        with p.wall((s * 3.44, -1.212, 0)): ex.bricks(p, -.18, .18, 0, 2.26, 0, None, .36, .25, GREEN * .9)
        for turn in (-90, 90):
            with p.wall((s * 3.44 + (.19 if turn > 0 else -.19), -.6, 0), turn): ex.bricks(p, -.6, .6, 0 if turn * s > 0 else 1.0, 2.26, 0, None, .4, .25, GREEN * .8)
    with p.wall((0, -.03, 0)):
        quad(p, -3.26, 3.26, .95, 2.3, 0, SOOTY * .7); ex.bricks(p, -3.26, 3.26, 1.0, 2.3, .012, lambda x, y: abs(x - .1) > .9, .5, .24, CREAM * .34)
    # left block: a great oven, two small ones over each other
    with p.wall((0, -F, 0)):
        quad(p, -3.26, -.95, .08, .94, 0, B)
        oven_door(p, -2.66, .54, .86, .56, B * 1.2, True)
        for y in (.33, .72): oven_door(p, -1.5, y, .74, .3, B * 1.2)
        # right block: the lit oven stands open; beside it the hot-water boiler
        holed(p, 1.15, 2.2, .08, .94, (1.34, 2.04, .34, .84), .7, B, IRON * .8)
        quad(p, 2.2, 3.26, .08, .94, 0, B)
        p.sweep(rect(.7, .5, 1.69, .59), [(.09, 0), (.09, .025, 1.3), (.02, .04, 1.6), (0, .03, 1.2), (0, 0, .7)], B * 1.2)
        p.mat = 'glow-fire'; quad(p, 1.34, 2.04, .34, .84, -.69, STONE, False)
        for x, way in ((1.345, 1), (2.035, -1)): p.face([(x, .345, -.26), (x, .345, -.69), (x, .835, -.69), (x, .835, -.26)][::-way], STONE, False)  # its walls glow too, so that it is seen from the side
        p.face([(1.35, .345, -.3), (2.03, .345, -.3), (2.03, .345, -.69), (1.35, .345, -.69)], STONE, False); p.matte()
        for y in (.47, .68):
            for k in range(6): p.pipe([(1.40 + k * .115, y, -.04), (1.40 + k * .115, y, -.6)], .007, IRON * 1.5, 3)
            p.pipe([(1.34, y, -.04), (2.04, y, -.04)], .01, IRON * 1.6, 3)
    p.box((.62, .56, .012), (1.69, -F + .34, .69), IRON * 1.4, 'B')
    for k in range(6): key(p, 1.48 + (k % 3) * .2, -F + .17 + (k // 3) * .25, .697, 0, BAKED * 1.1, 1.0, .02, IRON)
    with p.moved((2.12, -F - .03, .59), (90, 0, 74)):  # its open door
        p.box((.72, .52, .05), (.36, 0, 0), B * 1.3); p.sweep(rect(.6, .4, .36, 0), [(0, -.025), (-.02, -.04, 1.5)][::-1], B, False); p.sweep(rect(.6, .4, .36, 0), [(0, .025), (-.02, .045, 1.5), (-.05, .03, .8)], B * 1.4, cap=1.1)
    with p.wall((0, -F, 0)):
        p.metal()
        with p.moved((2.75, .52, 0)):
            p.turn([(.33, 0, .7), (.33, .05, 1.2), (.29, .09, 1.5), (.12, .13, 1.1), (0, .14, 1.2)], COPPER * .9, 16)
            p.pipe([(0, -.1, .1), (0, -.1, .22), (0, -.17, .24)], .024, GOLD, 6); p.pipe([(-.06, -.05, .19), (.06, -.05, .19)], .012, GOLD, 4); p.pipe([(0, -.1, .19), (0, -.05, .19)], .012, GOLD, 4)
        p.matte(); dial(p, 2.75, .7, .085, 120, .11, 10, 4, 'matte')
        for x0, x1 in ((-3.2, -1.0), (1.2, 3.2)):  # ash drawers
            n = 3 if x0 < 0 else 2
            for k in range(n): x = x0 + (k + .5) * (x1 - x0) / n; p.sweep(rect((x1 - x0) / n - .06, .1, x, .15), [(0, 0), (0, .015, 1.3), (-.012, .02, 1.5)], B * 1.1, cap=1); p.box((.1, .02, .03), (x, .15, .03), IRON * 1.8, 'D')
    p.box((6.52, F - .03, .08), (0, -F / 2 + .015, .04), BLACK, 'BDT')
    for x0, x1 in ((-3.26, -.95), (1.15, 3.26)):
        p.box((x1 - x0, 1.36, .055), ((x0 + x1) / 2, -.68, .965), B * 1.25, 'B')
        p.box((.02, F, .86), (x0 if x0 > 0 else x1, -F / 2, .51), B, 'BTD' + 'FR' if x0 > 0 else 'BTDFL')
    for x, y, r in ((-2.75, -.95, .24), (-2.1, -.95, .2), (-1.45, -.9, .24), (1.6, -.95, .22), (2.2, -.95, .24), (2.85, -.95, .2)):
        with p.moved((x, y, .992)): p.turn([(r, .008, 1.7), (r * .9, .008, 1.2), (r * .86, .001, .4), (r * .5, .002, 1.0), (r * .46, .008, 1.7), (0, .008, 1.1)], B * 1.4, 10)
    # the roasting hearth
    mouth = arch(1.62, 1.28, .1, .42, 10, .42)
    with p.wall((0, -F, 0)):
        c = .1
        right = [(c + .81, .42, 0), (1.15, .42, 0), (1.15, 2.42, 0), (c, 2.42, 0)] + [(a, b, 0) for a, b in reversed(mouth[2:8])]
        p.face(right, B); p.face([(2 * c - a, b, 0) for a, b, _ in reversed(right)], B)
        quad(p, -.95, 1.15, .0, .42, 0, B)
        p.sweep(mouth, [(.13, 0), (.13, .05, 1.3), (.09, .08, 1.6), (.02, .06, 1), (0, .03, 1.4), (0, -.78, .5)], B * 1.4)
        rivets(p, [(c + .87 * math.cos(a), 1.28 + .48 * math.sin(a), .065) for a in (k / 8 * PI for k in range(9))], .024, IRON * 1.6)
        sheet(p, c - .85, c + .85, .35, 1.75, -.78, 4, 4, lambda x, y: rgb('#3a2a20') * (1.4 - .8 * y))
        p.mat = 'glow-fire'
        for k in range(4): quad(p, c - .56 + k * .29, c - .56 + k * .29 + .2, .2, .25, .004, STONE, False)
        p.matte()
        p.sweep(rect(1.4, .2, c, .225), [(.03, 0), (.03, .02, 1.3), (0, .025, 1.5), (0, .006, .8)], B * 1.4)
        for k in range(5): p.pipe([(c - .8, .52 + k * .085, .03 - .02 * abs(k - 2)), (c + .8, .52 + k * .085, .03 - .02 * abs(k - 2))], .013, IRON * 1.4, 4)
        for x in (-.66, 0, .66): p.box((.035, .46, .04), (c + x, .68, .0), IRON * 1.4, 'D')
        p.metal(); keyhole(p, c, 2.05, 1.05); p.matte()
        for s in (-1, 1): p.box((.1, 1.95, .05), (c + s * .97, 1.42, .025), B * 1.3, 'D')
    for x in (-.95, 1.15): p.face([(x, 0, .9), (x, -F, .9), (x, -F, 2.42), (x, 0, 2.42)][::1 if x < 0 else -1], IRON * .9)
    for x, turn in ((-.95, -90), (1.15, 90)):
        with p.wall((x - .004 if turn < 0 else x + .004, -F / 2, 0), turn): ex.bricks(p, -F / 2 + .02, F / 2 - .02, 1.0, 2.4, 0, None, .5, .24, CREAM * .42)
    k = random.Random(4)
    p.mat = 'glow-fire'; p.face([(c - .74, -1.205, .47), (c + .74, -1.205, .47), (c + .74, -1.2, .60), (c - .74, -1.2, .60)], STONE, False); p.face([(c - .74, -1.2, .60), (c + .74, -1.2, .60), (c + .74, -.5, .66), (c - .74, -.5, .66)], STONE, False); p.matte()
    for i in range(15): blob(p, (c - .62 + (i % 5) * .31 + k.uniform(-.04, .04), -1.1 + (i // 5) * .21 + k.uniform(-.03, .03), .62 + .02 * (i // 5)), (k.uniform(.10, .14), k.uniform(.07, .10), k.uniform(.06, .10)), BLACK * .8, 5, 3, .15, i + 1)
    p.mat = 'glow-fire'
    for i in range(7):
        x, y, tall = c - .54 + i * .18, -1.0 + .17 * (i % 3), k.uniform(.26, .46) * (1 - .13 * abs(i - 3))
        p.pipe([(x + .035 * math.sin(i * 2 + 4 * t), y, .64 + tall * t) for t in (0, .22, .5, .78, 1)], lambda t: .085 * (1 - t) * (.55 + 1.7 * t) + .001, STONE, 5)
    p.matte(); quad3(p, [(c - .84, -F, .5), (c + .84, -F, .5), (c + .84, -.4, .5), (c - .84, -.4, .5)], BLACK * .5)
    # hood
    path = [(-3.64, 0), (-3.64, -1.5), (3.64, -1.5), (3.64, 0)]
    p.sweep(path, [(-.12, 2.26, .5), (0, 2.26, .7), (.03, 2.28, 1.5), (.03, 2.33, 1.2), (0, 2.35), (0, 2.5, 1), (.03, 2.52, 1.4), (.03, 2.56, 1.6), (0, 2.58, 1.2)], B * 1.3, False)
    p.face([(-3.6, 0, 2.27), (3.6, 0, 2.27), (3.6, -1.42, 2.27), (-3.6, -1.42, 2.27)], BLACK * .5)
    lo, hi = [(-3.64, 0), (-3.64, -1.5), (3.64, -1.5), (3.64, 0)], [(-1.9, 0), (-1.9, -.82), (1.9, -.82), (1.9, 0)]
    at = lambda a, b, t: tuple(np.array((*a, 2.57)) * (1 - t) + np.array((*b, 3.62)) * t)
    bend = lambda t: t ** .8
    for i in range(3):
        n = 6 if i == 1 else 2
        for u in range(n):
            f = [tuple(np.array(q[i]) * (1 - v) + np.array(q[i + 1]) * v) for q in (lo, hi) for v in (u / n, (u + 1) / n)]
            t = B * rng.uniform(1.0, 1.35)
            p.face([at(f[0], f[2], 0), at(f[1], f[3], 0), at(f[1], f[3], 1), at(f[0], f[2], 1)], t)
            if u or i == 1: a, b = at(f[0], f[2], 0), at(f[0], f[2], 1); p.pipe([a, b], .024, IRON * 1.3, 4)
        if i == 1: a, b = at(lo[2], hi[2], 0), at(lo[2], hi[2], 1); p.pipe([a, b], .024, IRON * 1.3, 4)
    p.sweep(hi, [(0, 3.56), (.05, 3.6, 1.3), (.05, 3.7, 1.4), (0, 3.74)], B * 1.3, False)
    with p.wall((0, -1.5, 0)): rivets(p, [(-3.3 + k * .6, 2.43, 0) for k in range(12)], .032, IRON * 1.7)
    p.box((3.76, .78, 1.9), (0, -.39, 4.65), GROUT, 'BTD')
    with p.wall((0, -.792, 0)): ex.bricks(p, -1.88, 1.88, 3.72, 5.5, 0, None, .5, .25, CREAM * .7)
    for s in (-1, 1):
        with p.wall((s * 1.892, -.39, 0), 90 * s): ex.bricks(p, -.39, .39, 3.72, 5.5, 0, None, .5, .25, CREAM * .55)
    # rails, ladles, pans, kettles
    p.metal()
    p.pipe([(-3.3, -1.44, .88), (-1.02, -1.44, .88)], .02, GOLD, 6); p.pipe([(2.36, -1.44, .88), (3.3, -1.44, .88)], .02, GOLD, 6)
    for x in (-3.2, -2.1, -1.06, 2.42, 3.2): p.box((.03, .1, .03), (x, -1.4, .9), GOLD, 'B')
    p.pipe([(-3.3, -1.42, 2.2), (3.3, -1.42, 2.2)], .016, GOLD, 5)
    with p.wall((0, -1.44, 2.2)):
        for x, l_, r in ((-3.0, .36, .06), (-2.8, .44, .055), (-1.9, .4, .065), (-1.72, .33, .05), (1.6, .42, .06), (1.8, .33, .055), (2.7, .4, .05)):
            with p.moved((x, 0, 0), (0, 0, rng.uniform(-3, 3))): ladle(p, l_, r, STEEL if x % .3 < .16 else COPPER)
    pot(p, -2.75, -.95, 1.0, .21, .34); pot(p, -1.45, -.9, 1.0, .22, .2, COPPER * .85); pot(p, 2.2, -.92, 1.0, .23, .38); pot(p, 2.85, -.5, 1.0, .18, .24, COPPER * .8, False)
    with p.moved((2.85, -.98, 1.0)):  # kettle
        p.turn([(.13, 0, .7), (.17, .03), (.17, .1, 1.2), (.12, .2, 1.1), (.05, .235, 1.3), (.03, .25), (.03, .28, 1.5), (0, .3, 1.5)], COPPER, 11)
        p.pipe([(-.14, 0, .08), (-.24, 0, .16), (-.29, 0, .24)], lambda t: .035 - .018 * t, COPPER, 6); p.pipe([(-.1, 0, .2), (-.09, 0, .33), (.09, 0, .33), (.1, 0, .2)], .012, GOLD, 4)
    p.matte()
    return p.done(.45, .28, [((.1, -F - .35, .9), FIRE, 1.6, 1.5), ((1.69, -F - .5, .55), FIRE, 1.7, 1.4), ((1.69, -.8, .75), FIRE, 1.6, .9), ((.1, -.9, .95), FIRE, 1.3, 1.0), ((0, -1.1, 2.0), FIRE, .5, 2.6)], .8)


SOOTY = rgb('#120f0d')
def quad3(p, pts, tone): p.face(pts, tone)


def spit_parts():
    """The roasting spit before the hearth. It turns, with nothing on it."""
    b = Bit('spit').metal()
    for s in (-1, 1):
        b.pipe([(s * .98, .17, -.22), (s * .98, 0, -.22), (s * .98, 0, -.03)], .02, IRON * 1.5, 5)
        with b.moved((s * .98, 0, 0), (0, 90, 0)): b.turn([(.035, -.02), (.045, 0, 1.4), (.035, .02)], IRON * 1.5, 8)
    body = b.done(.2, .4)
    p = Bit('spit_mesh').metal()
    with p.moved(rot=(0, 90, 0)):
        p.turn([(0, -1.14), (.014, -1.12), (.014, 1.18), (0, 1.2)], STEEL, 6)
        for z, w in ((-.42, 1), (.42, -1)):  # two forks looking at each other
            with p.moved((0, 0, z)):
                p.turn([(.014, -.03), (.035, -.03, 1.3), (.035, .03, 1.4), (.014, .03)], GOLD, 7)
                for a in (.4, .4 + PI):
                    c, s = math.cos(a), math.sin(a); p.pipe([(0, 0, 0), (.1 * c, .1 * s, 0), (.12 * c, .12 * s, w * .03), (.12 * c, .12 * s, w * .24)], lambda t: .010 - .007 * max(0, t - .5), STEEL, 4)
        with p.moved((0, 0, 1.12)):  # the wheel of the jack
            p.turn([(.16, -.015, .8), (.185, -.02, 1), (.17, 0, .6), (.185, .02, 1.4), (.16, .015, 1.2)], GOLD, 16); p.turn([(.155, .015, 1), (.155, -.015, .8)], GOLD, 16)
            for k in range(5): a = k / 5 * math.tau; p.pipe([(0, 0, 0), (.16 * math.cos(a), .16 * math.sin(a), 0)], .011, GOLD, 4)
            p.pipe([(.12, 0, 0), (.12, 0, .09)], .012, DARKOAK * 1.5, 5)
    return body, p.done(.15, .5, dirt=.5)


# ---------------------------------------------------------------- cold room, sinks, dresser, larder
def rime(p, x, y0, y1, way, reach, base, z, n=15):
    """Frost creeping from an edge: white there, gone at its ragged end."""
    rows = []
    for j in range(n + 1):
        y = y0 + (y1 - y0) * j / n; far = reach * rng.uniform(.45, 1.25) * (1.5 - .7 * j / n)
        rows.append(p.add([(x, y, z), (x + way * far * .45, y + rng.uniform(-.03, .03) * (0 < j < n), z), (x + way * far, y, z)], [FROST, FROST * .5 + base * .4, base], False))
    for a, b in zip(rows, rows[1:]):
        for i in range(2): loop = (a + i, a + i + 1, b + i + 1, b + i); p.tie(loop if way > 0 else loop[::-1])


def coldroom():
    rng.seed(41); noise.seed_set(41); p = Bit('coldroom')
    way = [(.76, 0), (.76, 2.58), (-.76, 2.58), (-.76, 0)]
    pale = rgb('#6f7a6a')
    with p.wall((0, 0, 0)):
        p.sweep(way, [(.40, 0, .6), (.40, .30, .9), (.36, .36, 1.3), (.30, .36, 1), (.28, .33, .7), (.12, .33, .9), (.10, .38, 1.4), (.02, .38, 1.2), (0, .35, 1), (0, .012, .8)], pale, False)
        p.face([(-1.16, 2.98, 0), (1.16, 2.98, 0), (1.16, 2.98, .3), (-1.16, 2.98, .3)][::-1], pale)
        p.mat = 'glow-ice'; quad(p, -.77, .77, .0, 2.59, .01, STONE, False); p.matte()
        for y in (.6, 1.2, 1.8): p.box((1.5, .04, .16), (0, y, .1), rgb('#3f5f74'), 'D')
        for k in range(4): blob(p, (.25 + k * .13, .66 + .6 * (k % 3), .12), (.07, .08, .05), FROST * .7, 5, 3)
        rivets(p, [(s * (.76 + .2), .25 + k * .55, .33) for s in (-1, 1) for k in range(5)], .03, IRON * 1.5)
        with p.moved((0, 3.16, 0)):  # an empty rail of hooks
            p.box((2.5, .12, .04), (0, 0, .02), DARKOAK, 'D'); p.pipe([(-1.2, 0, .16), (1.2, 0, .16)], .016, STEEL, 5)
            for x in (-1.1, 0, 1.1): p.box((.03, .05, .15), (x, 0, .09), IRON * 1.3, 'D')
            for k in range(8): p.pipe([(-.95 + k * .27, .02, .16), (-.95 + k * .27, -.14, .18), (-.95 + k * .27, -.2, .22), (-.95 + k * .27, -.15, .27)], lambda t: .009 - .006 * t, STEEL, 4)
    # the door: planks, straps, a lever as long as an arm
    with p.moved((-.72, -.37, 0), (0, 0, -15)):
        door = rgb('#7c8672')
        p.box((1.46, .13, 2.5), (.73, -.075, 1.31), door * .55, 'F')
        for k in range(7): p.box((1.46 / 7 - .008, .02, 2.5), ((k + .5) * 1.46 / 7, -.15, 1.31), door * rng.uniform(.62, .9), 'B')
        with p.wall((0, -.16, 0)):
            for y in (.42, 1.3, 2.2):
                p.plate([(-.05, y - .055), (1.05, y - .05), (1.16, y - .09), (1.3, y), (1.16, y + .09), (1.05, y + .05), (-.05, y + .055)], .018, IRON * 1.5); rivets(p, [(.1 + k * .22, y, .018) for k in range(5)], .022, STEEL)
                with p.moved((-.05, y, .0), (-90, 0, 0)): p.turn([(.045, -.1, .8), (.045, .1, 1.3), (0, .12, 1.4)], IRON * 1.5, 8)
            p.box((.12, .5, .05), (1.33, 1.24, .02), IRON * 1.3, 'D'); p.pipe([(1.33, 1.4, .06), (1.33, 1.38, .15), (1.2, 1.2, .17), (.98, .98, .15)], lambda t: .03 - .008 * t, STEEL, 6)
            dial(p, .73, 1.76, .13, 200, 0, 12, 5, 'matte')
            rime(p, 1.46, .06, 2.56, -1, .3, door * .7, .004)
        p.face([(1.461, -.15, .06), (1.461, 0, .06), (1.461, 0, 2.56), (1.461, -.15, 2.56)], FROST * .8)
    with p.wall((0, -.385, 0)):
        rime(p, .86, .01, 2.6, 1, .13, pale * .9, .001); rime(p, .79, .01, 2.6, 1, .06, FROST * .8, .001)
    with p.wall((0, -.002, 0)): rime(p, 1.16, .3, 2.9, 1, .15, CREAM * .5, 0, 16)
    for k in range(11):
        x, h = .74 - k * .1 + rng.uniform(-.03, .03), rng.uniform(.08, .34) * (1 - k * .05)
        with p.moved((x, -.36 + rng.uniform(-.0, .04), 2.58)): p.turn([(0, -h, 1.5), (.022, -.02, 1.1), (.03, .0, .9)], FROST, 5)
    for x, y, r, h in ((.68, -.44, .2, .07), (.42, -.62, .16, .035), (.92, -.52, .13, .04)):
        with p.moved((x, y, .015)): p.turn([(r, 0, .5), (r * .6, h * .75, .8), (0, h, .9)], FROST, 9)
    for k in range(46):  # breath of ice over the floor: small crystals, fewer and dimmer farther out
        a, r = math.radians(rng.uniform(-125, 20)), .15 + 1.75 * rng.random() ** 1.4 * rng.uniform(.6, 1)
        c, s = math.cos(a), math.sin(a); q = Vector((.62 + r * c * .8, -.42 + r * s, .0225)); fade = 1 - .8 * min(1, r / 1.7); long, w = rng.uniform(.04, .15) * (.5 + fade), rng.uniform(.012, .035)
        b = a + rng.uniform(-.7, .7); u, v = Vector((math.cos(b), math.sin(b), 0)), Vector((-math.sin(b), math.cos(b), 0))
        p.face([q - u * long, q - v * w, q + u * long, q + v * w], [FROST * .7 * fade, FROST * .5 * fade, FROST * .3 * fade, FROST * .5 * fade], False)
    return p.done(.35, .3, [((.72, -.55, z), ICE, 1.0, .9) for z in (.3, 1.2, 2.1)] + [((.5, -.2, 1.3), ICE, .9, 1.4)], .5)


def tap(p, x, y, z):
    """Brass swan neck out of the wall with a cross handle and a drop about to fall."""
    p.metal()
    with p.moved((x, y, z)):
        with p.moved(rot=(90, 0, 0)): p.turn([(.05, 0), (.05, .015, 1.4), (.022, .03)], GOLD, 8)
        p.pipe(curve([(0, -.02, 0), (0, -.14, .0), (0, -.2, .1), (0, -.3, .13), (0, -.355, .06), (0, -.36, -.03)], 1), .019, GOLD, 6)
        with p.moved((0, -.12, .01)): p.turn([(.024, 0), (.024, .06, 1.2), (.012, .08), (.012, .1)], GOLD, 6); p.pipe([(-.05, 0, .1), (.05, 0, .1)], .01, GOLD, 4); p.pipe([(0, -.05, .1), (0, .05, .1)], .01, GOLD, 4)
        with p.moved((0, -.36, -.075)): p.turn([(0, 0, 1.2), (.012, .012, 1.0), (0, .038, 1.6)], SILVER * 1.4, 5)
    p.matte()


def sinks():
    """3.6 m: two stone troughs on brick, a rack of wet plates between them."""
    rng.seed(52); noise.seed_set(52); p = Bit('sinks')
    with p.wall((0, -.02, 0)):
        quad(p, -1.8, 1.8, .85, 1.5, .0, SLATE * 1.3)
        p.box((3.64, .05, .1), (0, 1.52, .04), DARKOAK * 1.3, '')
    for cx in (-1.05, 1.05):
        p.sweep(rect(1.46, .68, cx, -.4), [(-.02, .48, .4), (0, .5, .7), (0, .88, 1.05), (-.015, .905, 1.45), (-.07, .905, 1.3), (-.09, .88, .9), (-.11, .6, .45)], STONE, cap=.3)
        for k in range(7):  # green slime where the drops fall
            a = rng.uniform(0, math.tau); r = rng.uniform(.02, .12); p.face([(cx + r * math.cos(a) + .06 * math.cos(b), -.38 + r * math.sin(a) + .045 * math.sin(b), .603 + .0004 * k) for b in (j / 5 * math.tau for j in range(5))], rgb('#33442f') * rng.uniform(.5, .9), False)
        tap(p, cx - .2, -.02, 1.12); tap(p, cx + .2, -.02, 1.12)
        p.pipe([(cx, -.4, .5), (cx, -.4, .3), (cx, -.3, .2), (cx, -.05, .2)], .045, rgb('#4a4c4a'), 6)
    for x in (-1.66, -.44, .44, 1.66):
        p.box((.22, .6, .48), (x, -.36, .24), GROUT, 'BTD')
        with p.wall((x, -.662, 0)): ex.bricks(p, -.11, .11, 0, .48, 0, None, .22, .12, CREAM * .6)
    # draining rack
    p.box((.62, .66, .04), (0, -.39, .88), PINE * .8, '');
    for y in (-.62, -.16):
        p.box((.62, .03, .03), (0, y, 1.02), PINE, '')
        for x in (-.29, .29): p.box((.03, .03, .16), (x, y, .96), PINE, 'TD')
    for k in range(7):
        with p.moved((-.24 + k * .08, -.39, 1.08), (0, 82, 0)): p.turn([(.15, 0, .8), (.155, .012, RIM * 1.4), (.1, .008, .9), (0, .008, 1.05)], CHINA, 9)
        with p.moved((-.243 + k * .08, -.39, 1.08), (0, -98, 0)): p.turn([(.15, 0, .7), (0, .004, .7)], CHINA, 9)
    p.metal()
    with p.moved((-.02, -.46, 0)):  # bucket
        p.turn([(.14, 0, .6), (.19, .3, 1.1), (.2, .31, 1.6), (.18, .31, 1.3), (.14, .06, .5), (0, .06, .3)], STEEL * .6, 11); p.pipe([(-.19, 0, .3), (-.13, -.13, .3), (.0, -.2, .29), (.13, -.13, .3), (.19, 0, .3)], .008, STEEL, 3)
    p.matte()
    for x, h, t in ((-1.7, .16, rgb('#7d8a5a')), (-1.55, .1, FLOUR * .8), (.0, .13, rgb('#8a4a30')), (1.6, .2, rgb('#3e5a48'))): jar(p, x, -.07, 1.545, .045, h, t)
    with p.moved((1.62, -.78, .9), (90, 0, 0)): p.face([(-.13, -.5, 0), (.14, -.44, 0), (.12, .02, 0), (-.12, .02, 0)], [LINEN * .55, LINEN * .7, LINEN, LINEN * .8])
    return p.done(.35, .28)


def hutch():
    """The kitchen dresser, 2.7 wide, 3.25 tall, full of plates; some are missing: they are on the tables."""
    rng.seed(61); noise.seed_set(61); p = Bit('hutch')
    t = OAK * .95
    front = [(-1.35, 0), (-1.35, -.6), (1.35, -.6), (1.35, 0)]
    p.sweep(front, [(-.02, 0, .6), (-.02, .12), (-.05, .14, 1.4), (-.05, .88), (-.02, .9, .8), (.03, .92, 1.3), (.03, .96, 1.5), (-.02, .975, 1.4)], t, False)
    p.face([(-1.35, -.6, .974), (1.35, -.6, .974), (1.35, 0, .974), (-1.35, 0, .974)], t * 1.3)
    with p.wall((0, -.55, 0)):
        for k in range(3):
            x = -.86 + k * .86
            p.sweep(rect(.78, .2, x, .76), [(0, 0), (0, .015, 1.3), (-.02, .025, 1.5), (-.04, .012, .8)], t, cap=1.15)
            p.sweep(rect(.78, .46, x, .4), [(0, 0), (-.02, .025, 1.5), (-.06, .004, .7), (-.1, .02, 1.25)], t, cap=1.2)
            for a in (-.17, .17): p.box((.09, .03, .03), (x + a, .76, .03), GOLD * .8, 'D')
            p.box((.03, .06, .04), (x + (.3 if k < 2 else -.3), .46, .03), GOLD * .8, 'D')
    p.face([(-1.3, -.03, .97), (1.3, -.03, .97), (1.3, -.03, 3.0), (-1.3, -.03, 3.0)], t * .38)
    for s in (-1, 1):
        with p.moved((s * 1.29 - .025, 0, .975), (90, 0, 90)): p.plate([(0, 0), (-.44, 0), (-.44, .1), (-.31, .24), (-.31, 2.05), (0, 2.05)][::-1], .05, t, True)
    p.sweep([(-1.32, 0), (-1.32, -.33), (1.32, -.33), (1.32, 0)], [(-.03, 2.96, .7), (0, 2.98), (0, 3.08), (.05, 3.13, 1.4), (.1, 3.2, 1.1), (.1, 3.25, 1.5), (-.3, 3.26, 1.2)], t, False)
    p.face([(-1.32, 0, 2.99), (1.32, 0, 2.99), (1.32, -.33, 2.99), (-1.32, -.33, 2.99)], t * .5)
    for j, (z, r) in enumerate(((1.62, .17), (2.10, .16), (2.55, .15))):
        p.box((2.56, .3, .035), (0, -.16, z - .017), t * 1.15, 'BLR'); p.box((2.56, .012, .03), (0, -.25, z + .05), t * 1.2, 'BLRD')
        n = 7 + j
        for k in range(n):
            if rng.random() < .22: continue
            plate_up(p, -1.24 + (k + .5) * 2.48 / n + rng.uniform(-.015, .015), -.15, z, r, rng.uniform(8, 14), CHINA * rng.uniform(.75, 1.02))
        for k in range(9):  # cups on hooks
            if rng.random() < .4: continue
            x = -1.12 + k * .28
            with p.moved((x, -.24, z - .125), (0, 26, 0)): p.turn([(.036, 0, .8), (.056, .085, 1.3), (0, .03, .4)], CHINA * .95, 6)
    # on the board: tureen, jugs, a stack of plates
    with p.moved((-.75, -.33, .975)): p.turn([(.1, 0, .7), (.07, .03), (.17, .1, 1.1), (.2, .19, RIM * 2), (.19, .2, 1.2), (.1, .28, 1.2), (.02, .3), (.04, .33, 1.4), (0, .35, 1.4)], CHINA, 12)
    for k in range(6):
        with p.moved((.02 + rng.uniform(-.01, .01), -.32, .975 + k * .022)): p.turn([(.12, 0, .6), (.19, .022, 1.2), (.17, .024, 1)] + ([(.1, .012, .8), (0, .012, 1)] if k == 5 else []), CHINA * .95, 10)
    for x, r, h in ((.62, .09, .26), (.88, .07, .2), (1.1, .055, .15)):
        with p.moved((x, -.3, .975)): p.turn([(r * .7, 0, .7), (r, h * .3, 1.1), (r * .62, h * .75, 1), (r * .8, h, 1.4), (r * .7, h, 1), (r * .5, h * .7, .5)], CHINA * np.array([.7, .8, .85]), 9); p.pipe([(r * .7, 0, h * .85), (r * 1.5, 0, h * .8), (r * 1.4, 0, h * .4), (r * .95, 0, h * .3)], .011, CHINA * .7, 4)
    return p.done(.3, .3, dirt=.7)


def larder():
    """Open shelves, 3 m wide, 2.95 tall: jars, tins, bottles, loaves, sacks."""
    rng.seed(71); noise.seed_set(71); p = Bit('larder')
    t = PINE * .72
    for x in (-1.46, 0, 1.46):
        for y in (-.5, -.04): p.box((.07, .07, 2.9), (x, y, 1.45), t, 'D')
        p.box((.05, .5, .06), (x, -.27, 2.86), t)
    levels = (.16, .82, 1.34, 1.84, 2.32)
    for z in levels:
        p.box((3.0, .53, .04), (0, -.27, z - .02), t * rng.uniform(.95, 1.2), 'B')
    p.pipe([(-1.5, -.555, 2.72), (1.5, -.555, 2.72)], .014, IRON * 1.4, 4)
    glass = [rgb(c) for c in ('#6d2a22', '#8a5a2a', '#4d5c33', '#7a6a3c', '#5a2c3a', '#9a7a3a')]
    for j, z in enumerate(levels[1:]):
        for side in (-1.4, .06):
            x = side + .06; stop = side + 1.32
            kind = rng.choice(('jars', 'tins', 'bottles', 'mixed')) if (j, side) != (0, -1.4) else 'bread'
            while x < stop - .06:
                if kind == 'bread':
                    if x > stop - .25: break
                    blob(p, (x + .13, -.28, z + .085), (.13, .19, .1), rgb('#8a5426') * rng.uniform(.8, 1.1), 7, 4, .04, int(x * 100) + 200); x += .3; continue
                k = kind if kind != 'mixed' else rng.choice(('jars', 'tins', 'bottles'))
                if rng.random() < .17: x += .16; continue
                if k == 'jars': r, h = rng.uniform(.06, .085), rng.uniform(.2, .34); jar(p, x + r, -.3 + rng.uniform(-.1, .06), z, r, h, rng.choice(glass))
                elif k == 'tins':
                    r, h = rng.uniform(.065, .1), rng.uniform(.14, .3)
                    with p.moved((x + r, -.28, z)): p.turn([(r, 0, .6), (r, h, 1.3), (0, h + .008, 1.2)], rng.choice((GOLD * .5, IRON * 2, rgb('#7a3226'), CREAM * .7)), 8)
                else: r, h = rng.uniform(.04, .052), rng.uniform(.3, .4); bottle(p, x + r, -.3 + rng.uniform(-.1, .06), z, r, h, rng.choice((rgb('#23402c'), rgb('#4a2a16'), rgb('#2c4650'))))
                x += 2 * r + rng.uniform(.01, .05)
    sack(p, -1.12, -.3, .16, .24, .56, SACK, 20, 3); sack(p, -.55, -.3, .16, .23, .5, SACK * 1.15, 80, 8)
    p.box((.6, .44, .34), (.42, -.28, .33), PINE * .6, 'BDT'); p.box((.54, .38, .02), (.42, -.28, .46), BLACK, 'D')
    for k in range(9): blob(p, (.22 + (k % 5) * .1, -.38 + (k // 5) * .18, .5), (.07, .07, .06), rgb('#7a3a1c') if k % 3 else rgb('#5c6a2c'), 6, 3, .05, k + 40)
    sack(p, 1.12, -.29, .16, .22, .46, SACK * .9, 130, 12)
    for x, l_ in ((-.95, .5), (1.05, .42)):
        with p.moved((x, -.57, 2.71)): onions(p, l_, 5, int(x * 10) + 30)
    return p.done(.35, .28, dirt=.8)


def onions(p, long, n, seed):
    k = random.Random(seed)
    p.pipe([(0, 0, 0), (0, 0, -long)], .012, SACK, 3)
    for i in range(n):
        a = i * 2.3 + seed; z = -long * (.28 + .72 * (i + .5) / n)
        blob(p, (.045 * math.cos(a), .045 * math.sin(a), z), (.056, .056, .05), ONION * k.uniform(.75, 1.2), 6, 3, .04, seed + i)


def herbs(p, long, tone, seed):
    k = random.Random(seed)
    p.pipe([(0, 0, 0), (0, 0, -.16)], .008, SACK, 3)
    for i in range(9):
        a = i / 9 * math.tau + k.uniform(-.2, .2); r = long * k.uniform(.18, .34); c, s = math.cos(a), math.sin(a); w = .035
        lo, mid, top = (r * c, r * s, -.14 - long * k.uniform(.8, 1)), (r * .75 * c, r * .75 * s, -.14 - long * .55), (0, 0, -.13)
        for f in (1, -1): p.face([(mid[0] - s * w, mid[1] + c * w, mid[2]), lo, (mid[0] + s * w, mid[1] - c * w, mid[2]), top][::f], [tone * .8, tone * .5, tone * 1.1, tone * .7])


def strings():
    """Onions, garlic and drying herbs on a pole under a long beam. Origin on the underside of the beam, pole along y."""
    p = Bit('strings')
    for y in (-.8, .8): p.pipe([(0, y, 0), (0, y, -.5)], .008, IRON * 1.4, 3)
    p.pipe([(0, -1.05, -.5), (0, 1.05, -.5)], .022, PINE * .7, 5)
    for i, y in enumerate((-.92, -.66, -.38, -.1, .2, .44, .7, .94)):
        with p.moved((0, y, -.5)):
            if i in (0, 3, 6): onions(p, .75 - .08 * (i % 4), 8, i + 60)
            elif i == 4: onions_(p, .5, i)
            else: herbs(p, (.42, .5, .36, .46)[i % 4], (HERB, rgb('#5f5a34'), rgb('#3f5a3c'), rgb('#6a5a3a'))[i % 4], i)
    return p.done(.25, .35, dirt=.6)


def onions_(p, long, seed):
    p.pipe([(0, 0, 0), (0, 0, -long)], .012, SACK, 3)
    for i in range(6): a = i * 2.2; blob(p, (.035 * math.cos(a), .035 * math.sin(a), -long * (.3 + .7 * i / 6)), (.042, .042, .04), FLOUR * .75, 6, 3, .05, i + 90)


# ---------------------------------------------------------------- tables
def service():
    """4 m of finished work: sixteen plates, sixteen small keys."""
    rng.seed(81); noise.seed_set(81); p = Bit('service')
    trestle(p, 1.4, 4.0, .92, PINE * .85, True, (-1, 0, 1))
    p.face([(-.2, -1.94, .923), (.2, -1.94, .923), (.2, 1.94, .923), (-.2, 1.94, .923)], LINEN * .75)
    for s in (-1, 1):
        for x in (-.185, .185): p.face([(x - .008, -1.93, .9245), (x + .008, -1.93, .9245), (x + .008, 1.93, .9245), (x - .008, 1.93, .9245)], DEEP * 1.4, False)
        p.face([(-.2, s * 2.004, .6), (.2, s * 2.004, .6), (.2, s * 2.004, .924), (-.2, s * 2.004, .924)][::-s], [LINEN * .5, LINEN * .5, LINEN * .8, LINEN * .8]); p.face([(-.2, s * 1.94, .923), (.2, s * 1.94, .923), (.2, s * 2.004, .924), (-.2, s * 2.004, .924)][::s], LINEN * .8)
    for s in (-1, 1):
        for k in range(8):
            y = -1.7 + k * .486
            dish(p, s * .45, y, .92, .185, 13, CHINA * rng.uniform(.88, 1.05))
    p.metal()
    for s in (-1, 1):
        for k in range(8): key(p, s * .45, -1.7 + k * .486, .933, -90 * s, BAKED, 1.22, .02)  # all lie the same way: teeth to the guest
    for y, r in ((-1.46, .17), (.0, .2), (1.46, .17)):  # covers, one of them lifted
        with p.moved((0, y, .926)): p.turn([(r * 1.05, 0, .9), (r * 1.03, .014, 1.5), (r * .98, r * .4, 1), (r * .72, r * .84, 1.2), (.018, r * 1.05, 1.3), (.034, r * 1.22, 1.5), (0, r * 1.34, 1.5)], SILVER * .9, 13)
    p.matte()
    for y in (-.73, .73):  # folded napkins and a candlestick
        for k in range(2): p.box((.17, .13, .028), (rng.uniform(-.01, .01), y - .14, .94 + k * .029), LINEN * rng.uniform(.95, 1.2), 'D')
        for k in range(3):
            with p.moved((0, y + .12, .925 + k * .02)): p.turn([(.07, 0, .7), (.115, .018, 1.2)] + ([(.06, .012, .8), (0, .012, 1)] if k == 2 else []), CHINA, 9)
    for x, y, r in ((-.3, -1.2, .16), (.0, .95, .19)): bowl(p, x, y, .22, r, rgb('#7a5a34') if r > .15 else CREAM * .8)
    sack(p, .28, .2, .22, .2, .36, SACK, 40, 5)
    return p.done(.3, .3, dirt=.55)


def doughtable():
    """Where the last ones are being cut. 3.6 m, origin in the middle; read from its +y end (the entrance side) to -y."""
    rng.seed(91); noise.seed_set(91); p = Bit('doughtable')
    trestle(p, 1.4, 3.6, .92, PINE, True)
    z = .921
    for x, y, r in ((.1, -.2, .62), (-.25, .5, .4), (.35, -.95, .35)):  # flour
        n = 15; first = p.add([(x, y, z)], [FLOUR * .75], False); p.add([(x + r * (1 + .25 * math.sin(3 * a + r * 9)) * .85 * math.cos(a), y + r * (1 + .2 * math.cos(2 * a)) * math.sin(a), z) for a in (k / n * math.tau for k in range(n))], [PINE * .95] * n, False)
        for k in range(n): p.tie((first, first + 1 + k, first + 1 + (k + 1) % n))
    # the sheet of dough
    n = 22; rim = [((.47 + .03 * math.sin(5 * a)) * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)), -.12 + (.72 + .03 * math.cos(4 * a)) * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))) for a in (k / n * math.tau for k in range(n))]
    p.sweep(rim, [(0, z), (.004, z + .008, .8), (-.012, z + .017, 1.1)], DOUGH, cap=1.05)
    top = z + .0175; cut = random.Random(3)
    for i in range(4):
        for j in range(5):
            x, y = -.31 + i * .205, .38 - j * .245
            if (i, j) in ((0, 4), (1, 4), (2, 4), (3, 4), (3, 3)): continue
            if (i, j) in ((2, 3), (1, 3)): flat_key(p, x, y, top + .001, 0, DOUGH * .35, 1.32); key(p, x + .008, y + .004, top + .001, 5, DOUGH * .95, 1.2, .012, DOUGH * .4)
            else: flat_key(p, x, y, top + .001, 0, PINE * .33, 1.3)
    # tray of raw keys, plates that still wait
    with p.moved((.02, 1.12, z)):
        p.box((1.0, .56, .012), (0, 0, .008), IRON * 1.2, 'D'); p.sweep(rect(1.0, .56), [(0, .012), (.012, .03, 1.4), (0, .032, 1.4), (-.012, .014)], IRON * 1.5)
        for k in range(12):
            if k != 7: key(p, -.4 + (k % 6) * .16, .13 - (k // 6) * .27, .015, 0, DOUGH * 1.05, 1.15, .015, IRON)
    for k, (x, y) in enumerate(((-.5, -1.1), (-.12, -1.1), (.26, -1.1), (-.5, -1.5), (-.12, -1.5), (.26, -1.5))): dish(p, x, y, .92, .175, 13, CHINA)
    p.metal()
    for x, y in ((-.5, -1.1), (-.5, -1.5), (-.12, -1.5)): key(p, x, y, .933, -90, BAKED, 1.2, .02)
    # the cutter, standing in the dough
    with p.moved((.305, -.355, top)):
        wide = [(a * 1.32, b * 1.32) for a, b in KEY]
        p.sweep(wide, [(0, -.004, .8), (.002, .05, 1.2), (.008, .052, 1.6), (-.004, .052, 1.4)], GOLD * 1.1, cap=.8)
        with p.moved((0, .02, .05)): p.pipe([(0, -.055, 0), (0, -.05, .07), (0, .05, .07), (0, .055, 0)], .009, GOLD, 5)
    # scales with a key in one pan
    with p.moved((.5, -1.2, .92)):
        p.turn([(.1, 0, .8), (.1, .02, 1.4), (.03, .04), (.016, .1), (.016, .4, 1.1), (.03, .43, 1.5), (0, .47, 1.5)], GOLD, 10)
    with p.moved((.5, -1.2, 1.33), (0, 0, 90)):
        p.pipe([(-.24, 0, -.035), (0, 0, .0), (.24, 0, .035)], .010, GOLD, 5)
        for s in (-1, 1):
            for a in (0, 2.1, 4.2): p.pipe([(s * .24, 0, s * .035), (s * .24 + .09 * math.cos(a), .09 * math.sin(a), s * .035 - .22)], .003, GOLD, 3)
            with p.moved((s * .24, 0, s * .035 - .235)): p.turn([(.0, -.01, .6), (.07, 0, .9), (.1, .02, 1.5), (.09, .02, 1.2), (0, .002, .7)], GOLD, 10)
    p.matte()
    # rolling pin, bowls, eggs, a lump of dough under its cloth
    with p.moved((-.02, .72, z + .05), (0, 90, 4)): p.turn([(0, -.36), (.02, -.35, 1.2), (.022, -.27), (.014, -.25, .7), (.05, -.24, .9), (.05, .24, 1.15), (.014, .25, .7), (.022, .27), (.02, .35, 1.2), (0, .36)], PINE * 1.25, 10)
    bowl(p, .47, .62, z, .17, CREAM, FLOUR * 1.05)
    blob(p, (.44, -.74, z + .07), (.17, .15, .1), DOUGH * .95, 9, 5, .05, 7)
    bowl(p, -.55, .72, z, .11, rgb('#7a5a34'))
    for x, y in ((-.57, .7), (-.52, .75), (-.55, .66)): blob(p, (x, y, z + .06), (.032, .04, .03), FLOUR, 6, 4, 0, 5)
    jar(p, -.6, .28, z, .055, .2, rgb('#8a5a2a')); jar(p, -.61, .13, z, .045, .15, FLOUR * .6)
    cutlery(p, 0, (.57, .1, z + .008), (0, 0, 12), STEEL)
    sack(p, .2, -.5, .22, .24, .5, FLOUR * .7, 10, 21); sack(p, -.25, .35, .22, .22, .42, FLOUR * .62, 70, 17); bowl(p, .1, .95, .22, .2, CREAM * .8)
    return p.done(.28, .32, dirt=.45)


def prep(name, kind, seed):
    """3.2 m work table beside the aisle, 1.3 wide."""
    rng.seed(seed); noise.seed_set(seed); p = Bit(name)
    trestle(p, 1.3, 3.2, .9, OAK * .95, True)
    z = .9
    def block(x, y, w, l_, h, turn):
        with p.moved((x, y, z), (0, 0, turn)):
            n = 6
            for i in range(n): p.box((w / n - .003, l_, h), (-w / 2 + (i + .5) * w / n, 0, h / 2), PINE * rng.uniform(.75, 1.2), 'D' + ('L' if i else '') + ('R' if i < n - 1 else ''))
            for k in range(8): a, b, c = rng.uniform(-.35, .35) * w, rng.uniform(-.3, .3) * l_, rng.uniform(-.5, .5); p.face([(a - .1, b - .1 * c - .002, h + .001), (a + .1, b + .1 * c - .002, h + .001), (a + .1, b + .1 * c + .002, h + .001), (a - .1, b - .1 * c + .002, h + .001)], DARKOAK, False)
    if kind == 'bread':
        block(-.12, -.95, .62, .46, .1, 8)
        blob(p, (-.22, -.95, z + .17), (.13, .19, .085), rgb('#8a5426'), 9, 5, .04, 3)
        for k in range(3):
            with p.moved((.05 + k * .05, -.97, z + .1), (0, 0, 8)): p.box((.022, .2, .13), (0, 0, .065), rgb('#c09a5c'), 'D')
        blob(p, (.42, -1.25, z + .12), (.14, .14, .13), rgb('#5a7236'), 9, 5, .10, 5); blob(p, (.42, -.86, z + .1), (.12, .12, .11), rgb('#4a6632'), 9, 5, .10, 6)
        for k in range(7): blob(p, (-.45 + (k % 3) * .1, -.36 + (k // 3) * .1, z + .045), (.05, .05, .045), ONION * rng.uniform(.8, 1.2), 6, 3, .04, k + 20)
        bowl(p, .3, -.35, z, .2, CREAM, rgb('#6a7a3a')); bowl(p, .05, .12, z, .15, rgb('#5a6a62')); bowl(p, .05, .12, z + .035, .14, CREAM)
        with p.moved((-.4, .32, z)): p.turn([(.09, 0, .7), (.07, .03), (.1, .12, 1.1), (.13, .2, 1.4), (.11, .2, 1), (.08, .08, .5), (0, .06, .4)], STONE * 1.1, 10); p.pipe([(.02, 0, .08), (.13, .05, .32)], lambda t: .03 - .012 * t, STONE * 1.2, 6)
        for k, (x, y) in enumerate(((-.5, 1.4), (-.32, 1.42), (-.14, 1.4), (.05, 1.42), (-.42, 1.22), (-.22, 1.24))): jar(p, x, y, z, .075, rng.uniform(.2, .32), rgb(('#6d2a22', '#7a6a3c', '#4d5c33', '#8a5a2a', '#5a2c3a', '#9a7a3a')[k]), LINEN, 8)
        for k in range(8):
            with p.moved((.36, 1.15, z + k * .02)): p.turn([(.12, 0, .6), (.19, .022, 1.2), (.17, .024, 1)] + ([(.1, .012, .8), (0, .012, 1)] if k == 7 else []), CHINA * .95, 10)
        with p.moved((.36, 1.15, z + .167)): key(p, 0, 0, .006, 20, BAKED, 1.2, .02)
        p.metal(); pot(p, .32, .55, z, .16, .2, COPPER, False); cutlery(p, 0, (.27, -.98, z + .012), (0, 0, 30), STEEL)
        with p.moved((-.05, .75, z)): p.turn([(.15, 0, .7), (.19, .07, 1.1), (.2, .08, 1.5), (.18, .08, 1.1), (.14, .012, .5), (0, .012, .6)], COPPER, 12); p.box((.03, .36, .012), (.0, -.36, .075), IRON * 1.3, '')
    else:
        # the heap of cutlery that nobody sorted
        for k in range(58):
            a, r = rng.uniform(0, math.tau), abs(rng.gauss(0, .2)); h = max(0, .115 - r * .32)
            cutlery(p, k % 3, (.02 + r * math.cos(a) * 1.0, -.72 + r * math.sin(a) * 1.35, z + .014 + h * rng.uniform(.6, 1.05)), (rng.uniform(-18, 18), rng.uniform(-14, 14), rng.uniform(0, 360)), SILVER * rng.uniform(.6, 1.15))
        blob(p, (.02, -.72, z - .012), (.29, .4, .085), SILVER * .22, 9, 4, .12, 9)
        p.sweep(rect(.5, .34, .3, -.02), [(0, z), (.0, z + .07, 1), (-.015, z + .07, 1.5), (-.02, z + .015, .6)], OAK * 1.2, cap=.5)
        for x in (.18, .3, .42): p.box((.012, .3, .05), (x, -.02, z + .035), OAK * 1.2, 'D')
        for k in range(8): cutlery(p, 1 + k % 2, (.10 + (k // 2) * .12 + rng.uniform(-.02, .02), -.02 + rng.uniform(-.02, .02), z + .025 + .008 * (k % 2)), (0, 0, rng.uniform(-6, 6)), SILVER)
        block(-.3, .1, .4, .55, .12, -4)
        for k in range(5):
            with p.moved((-.44, -1.28 + .0 * k, z + k * .02)): p.turn([(.11, 0, .6), (.165, .02, 1.1), (.15, .022, .9)] + ([(.1, .012, .7), (0, .012, .8)] if k == 4 else []), CHINA * .8, 10)
        for x, y, r, h in ((-.45, 1.38, .06, .34), (-.3, 1.42, .05, .36), (-.44, 1.2, .045, .3)): bottle(p, x, y, z, r, h, rgb('#23402c') if x < -.4 else rgb('#4a2a16'))
        bowl(p, .28, 1.2, z, .23, CREAM * 1.05, rgb('#8a6a34')); bowl(p, .36, .66, z, .14, rgb('#6a4a30'))
        with p.moved((-.2, .8, z)):  # a grinder
            p.box((.2, .2, .16), (0, 0, .08), OAK * 1.2, 'D'); p.turn([(.05, .16), (.05, .2, 1.3), (.1, .27, 1.2), (.105, .28, 1.5), (.07, .27, .5), (0, .24, .3)], IRON * 1.6, 9); p.pipe([(0, 0, .25), (0, 0, .33), (.14, 0, .34), (.14, 0, .39)], .009, STEEL, 4)
        p.metal()
        with p.moved((.05, .4, z)): p.turn([(.13, 0, .7), (.135, .16, 1), (.145, .17, 1.4), (.125, .17, 1), (.12, .02, .4), (0, .02, .4)], COPPER * .9, 12)
    p.matte()
    # below: baskets and pots
    for x, y, r, h in ((-.2, -.9, .22, .2), (.18, .75, .24, .24)):
        with p.moved((x, y, .22)): p.turn([(r * .8, 0, .6), (r * .95, h * .5, .8), (r * .92, h * .52, 1.3), (r, h, 1.1), (r * 1.04, h + .01, 1.6), (r * .92, h, 1), (r * .8, h * .5, .4), (0, h * .5, .4)], SACK * .85, 10, flute=.05)
        for k in range(6): a = k * 1.05; blob(p, (x + r * .5 * math.cos(a), y + r * .5 * math.sin(a), .22 + h * .8), (.075, .07, .06), rgb('#6a4a26') * rng.uniform(.8, 1.2), 6, 3, .1, k + 70)
    return p.done(.3, .3, dirt=.6)


# ---------------------------------------------------------------- overhead
def panrack():
    """An iron frame on four chains with its copper. Origin on the underside of a long beam; long side along y."""
    p = Bit('panrack').metal(); rng.seed(101)
    z = -1.18
    fr = rect(.84, 2.6)
    p.sweep(fr, [(-.012, z - .03, .7), (.012, z - .03, .9), (.012, z + .03, 1.3), (-.012, z + .03, 1.6), (-.012, z - .03, .8)], IRON * 1.3)
    for y in (-.65, 0, .65): p.box((.82, .02, .03), (0, y, z), IRON * 1.2, 'LR')
    for x in (-1, 1):
        for y in (-1, 1):
            a, b = Vector((x * .41, y * 1.28, z + .02)), Vector((x * .06, y * .9, .0))
            p.pipe([a.lerp(b, k / 14) for k in range(15)], lambda t: .021 if round(t * 14) % 2 else .007, IRON * 1.7, 3)
    spots = [(-1.12, .15, .1, .25), (-.72, .19, .11, .28), (-.26, .12, .08, .2), (.12, .22, .06, .3), (.62, .16, .12, .24), (1.05, .18, .07, .27)]
    for s in (-1, 1):
        for i, (y, r, h, l_) in enumerate(spots):
            if (s, i) in ((1, 2), (-1, 4)): continue
            with p.moved((s * .42, y * s + rng.uniform(-.04, .04), z - .02), (90, 0, 90 * s + rng.uniform(-10, 10))): pan(p, r * rng.uniform(.9, 1.08), h, l_, COPPER * rng.uniform(.72, 1.12) if i != 3 else IRON * 1.4)
    for y in (-1, 1):
        with p.moved((.12 * y, y * 1.3, z), (90, 0, 0 if y < 0 else 180)): ladle(p, .4, .055)
        with p.moved((-.18 * y, y * 1.3, z), (90, 0, 0 if y < 0 else 180)): ladle(p, .32, .065, COPPER)
    with p.moved((0, .2, z)): p.turn([(.02, -.44, 1), (.2, -.42, .8), (.24, -.36, 1.1), (.24, -.2, 1.2), (.25, -.19, 1.5), (.22, -.19, 1), (0, -.3, .4)], COPPER * .9, 12); [p.pipe([(x * .24, 0, -.2), (0, 0, .0)], .008, STEEL, 3) for x in (-1, 1)]
    return p.done(.3, .35, dirt=.7)


def shade(p, drop, glow=True, top=0):
    """The enamel pendant, with its rod from (0, 0, 0) down."""
    p.metal(); p.pipe([(0, 0, top), (0, 0, -drop + .42)], .014, GOLD * .7, 5)
    with p.moved((0, 0, -drop)):
        p.turn([(.40, 0, 1.6), (.40, .025, .9), (.33, .12, 1.0), (.17, .22, 1.1), (.085, .27, 1.4), (.085, .38, 1), (.05, .43, 1.4), (.014, .45)], GREEN * .75, 16)
        p.turn([(.08, .22, 1), (.31, .11, 1), (.395, .005, 1)], CREAM * 1.1, 16)
        p.mat = 'glow-lamp' if glow else 'matte'; p.turn([(0, -.05, 1), (.07, -.03, 1), (.1, .05, 1), (.05, .17, 1)], STONE, 9)


def lamp():
    p = Bit('lamp').metal()
    p.turn([(.02, -.1), (.09, -.04, 1.3), (.09, 0)], IRON, 8); shade(p, 1.8)
    return p.done(.3, .35, [((0, 0, -1.82), LAMP, 1.3, .8)], .5)


def swinglamp():
    b = Bit('swinglamp').metal(); b.turn([(.03, -.1), (.09, -.04, 1.3), (.09, 0)], IRON, 8); b.pipe([(-.03, 0, -.08), (-.03, 0, -.14), (.03, 0, -.14), (.03, 0, -.08)], .008, IRON * 1.4, 4)
    p = Bit('swinglamp_mesh'); shade(p, 1.68, top=-.13)
    return b.done(.2, .5), p.done(.3, .35, [((0, 0, -1.70), LAMP, 1.3, .8)], .5)


def spring(p, x, y, z=.05):
    p.pipe([(x + (.018 + .018 * t) * math.cos(t * 2.1 + 1.6), y + (.018 + .018 * t) * math.sin(t * 2.1 + 1.6), z + .004 * t) for t in np.linspace(0, 4.4, 10)], .0075, GOLD * .9, 3)


def bell(p, s=1.0):
    """Hangs from (0, 0) in wall coordinates."""
    p.pipe([(0, 0, .02), (.0, .02, .13), (0, -.02, .17), (0, -.09, .17)], .010, GOLD, 4)
    with p.moved((0, -.24 * s, .17), (-90, 0, 0)):
        p.turn([(.118 * s, 0, 1.6), (.084 * s, .045 * s, .9), (.07 * s, .11 * s, 1.05), (.045 * s, .15 * s, 1.3), (.01, .185 * s, 1.2)], GOLD, 9); p.turn([(0, .10 * s, .3), (.115 * s, .0, .5)], GOLD, 9)
        p.turn([(0, -.035 * s, 1.3), (.024 * s, -.012 * s, 1), (.006, .06 * s, .5)], IRON * 1.5, 5)

RINGING = 8
def bells():
    """Servants' bells over the way out. The ninth is a piece of its own: it never comes to rest."""
    p = Bit('bells').metal()
    with p.wall((0, 0, 0)):
        p.sweep(rect(6.3, .2, 0, 0), [(0, 0), (0, .03, 1.2), (-.02, .045, 1.5), (-.03, .035, .9)], DARKOAK * 1.3, cap=1.0)
        for k in range(11):
            x = -2.85 + k * .57
            with p.moved((x, .0, .035)): p.turn([(.05, 0, .9), (0, .016, 1.3)], GOLD, 7)
            if k != RINGING:
                spring(p, x, 0)
                with p.moved((x, -.03, .04), (0, 0, (3, -2, 0, 4, -3, 1, 0, 5, 0, -4, 2)[k] * .6)): bell(p, 1.36 - .035 * k)
            p.face([(x + .055 * math.cos(a), .155 + .04 * math.sin(a), .012) for a in (j / 8 * math.tau for j in range(8))], CHINA * .8, False)
        for y, z in ((.24, .03), (.255, .05)): p.pipe([(-3.1, y, z), (3.1, y, z)], .006, IRON * 1.6, 3)
    return p.done(.25, .35, dirt=.6)


def ringer():
    b = Bit('ringer').metal()
    with b.wall((0, 0, 0)): spring(b, 0, .03, .01)
    p = Bit('ringer_mesh').metal()
    with p.wall((0, 0, 0)): bell(p, 1.36 - .035 * RINGING)
    return b.done(.1, .7, dirt=.3), p.done(.2, .45, dirt=.3)


def dumbwaiter():
    """Hatch in the wall with a rope, a tray and one more plate. 1.7 wide, 2.75 tall, 0.36 deep."""
    rng.seed(111); p = Bit('dumbwaiter')
    t = OAK * .9
    with p.wall((0, -.3, 0)):
        holed(p, -.72, .72, 0, 2.5, (-.48, .48, .96, 2.06), .27, t, DARKOAK * .5)
        quad(p, -.5, .5, .9, 2.1, -.27, BLACK * .4)
        p.sweep(rect(.96, 1.1, 0, 1.51), [(.12, 0), (.12, .03, 1.3), (.04, .05, 1.5), (0, .02, 1.1)], t * 1.1)
        p.sweep(rect(1.16, .62, 0, .46), [(0, 0), (-.02, .025, 1.5), (-.06, .004, .7), (-.1, .02, 1.25)], t, cap=1.2)
        p.box((1.0, .52, .03), (0, 1.86, -.03), t * 1.15, '')  # the hatch, stuck half-way
        for x in (-.24, .24): p.sweep(rect(.4, .36, x, 1.87), [(0, -.015), (-.02, .005, 1.5), (-.05, -.01, .7)], t * 1.1, cap=1.1)
        p.box((.2, .03, .03), (0, 1.64, .01), GOLD * .8, 'D')
        for x in (-.4, .4): p.pipe([(x, .96, -.2), (x, 2.05, -.2)], .014, SACK, 4)
        p.box((.98, .03, .24), (0, .985, -.14), t * 1.1, '')
        handwheel(p, .60, 1.42, .13, .0, IRON * 1.8, .12, 9)
        p.box((.14, .2, .02), (-.61, 1.5, .01), GOLD * .6, 'D')
        for y in (1.45, 1.55): p.face(disc(.03, 8, -.61, y, .022), CHINA * .8, False)
    for s in (-1, 1): p.face([(s * .72, -.3, 0), (s * .72, 0, 0), (s * .72, 0, 2.5), (s * .72, -.3, 2.5)][::s], t * .8)
    p.sweep([(-.72, 0), (-.72, -.3), (.72, -.3), (.72, 0)], [(0, 2.42, .8), (.02, 2.46, 1.2), (.02, 2.58), (.08, 2.64, 1.4), (.1, 2.7, 1.5), (-.25, 2.72, 1.2)], t * 1.05, False)
    dish(p, 0, -.2, 1.003, .17, 13); key(p, 0, -.2, 1.017, 0, BAKED * 1.15, 1.1, .02)
    return p.done(.3, .3, [((0, -.32, 1.35), LAMP, .5, .8)], .7)


def stores():
    """A corner of crates, a barrel, sacks and a basket of cabbages. 1.9 x 1.3."""
    rng.seed(121); noise.seed_set(121); p = Bit('stores')
    for x, y, z, w, h, turn in ((-.55, -.38, 0, .7, .5, 4), (-.52, -.36, .5, .6, .42, -9)):
        with p.moved((x, y, z), (0, 0, turn)):
            for side in range(4):
                with p.moved(rot=(0, 0, side * 90)), p.wall((0, -w / 2, 0)):
                    for k in range(3): quad(p, -w / 2 + .01, w / 2 - .01, k * h / 3 + .012, (k + 1) * h / 3 - .012, 0, PINE * rng.uniform(.45, .8))
                    quad(p, -w / 2 + .01, w / 2 - .01, 0, h, -.02, BLACK * .6)
                    for a in (-1, 1): p.box((.06, h, .02), (a * (w / 2 - .03), h / 2, .01), PINE * .75, 'D')
            if z:
                p.face([(-w / 2, -w / 2, h - .08), (w / 2, -w / 2, h - .08), (w / 2, w / 2, h - .08), (-w / 2, w / 2, h - .08)], BLACK)
                for k in range(8): blob(p, (-.18 + (k % 3) * .18, -.18 + (k // 3) * .18, h - .04), (.105, .1, .09), rgb('#52692f') * rng.uniform(.7, 1.15), 7, 4, .12, k + 130)
            else: p.face([(-w / 2, -w / 2, h), (w / 2, -w / 2, h), (w / 2, w / 2, h), (-w / 2, w / 2, h)], PINE * .6)
    with p.moved((.25, -.4, 0)):
        p.turn([(.24, 0, .6), (.29, .16, .9), (.305, .18, 1.6), (.31, .24, 1.6), (.31, .25, .9), (.33, .45, 1.05), (.31, .66, .9), (.31, .67, 1.6), (.3, .73, 1.6), (.29, .74, .9), (.25, .92, 1.1), (.23, .92, 1.2), (.225, .88, .5), (0, .88, .7)], OAK * .8, 14, flute=.02)
    with p.moved((.25, -.4, .88)): p.turn([(.02, 0), (.05, .02)], GOLD, 5)
    sack(p, .78, -.45, 0, .27, .72, SACK, 15, 31); sack(p, .62, -.95, 0, .25, .5, SACK * 1.12, 70, 32, False); sack(p, -.02, -.95, 0, .23, .42, SACK * .85, 120, 33)
    for k in range(7): blob(p, (.62 + .1 * math.cos(k), -.95 + .1 * math.sin(k * 1.7), .47), (.055, .06, .05), rgb('#7d6038'), 6, 3, .1, k + 140)
    for x, y in ((-.62, -.95), (-.45, -1.05), (.28, -1.18)): blob(p, (x, y, .05), (.055, .06, .05), rgb('#7d6038'), 6, 3, .1, int(x * 100) + 170)
    return p.done(.35, .28, dirt=.8)


def puddle():
    p = Bit('puddle').metal(); k = random.Random(5)
    for cx, cy, size in ((0, 0, .62), (.75, .28, .2), (-.6, .35, .14), (.3, -.55, .11)):
        n, ph = 14, k.uniform(0, 6)
        first = p.add([(cx, cy, .021)] + [(cx + size * (1 + .22 * math.sin(3 * a + ph) + .1 * math.sin(5 * a)) * math.cos(a), cy + size * .7 * (1 + .2 * math.cos(2 * a + ph)) * math.sin(a), .021) for a in (j / n * math.tau for j in range(n))], [rgb('#0c1213')] + [rgb('#1b2422')] * n, False)
        for j in range(n): p.tie((first, first + 1 + j, first + 1 + (j + 1) % n))
    return p.done(.1, 1, dirt=0)


# ---------------------------------------------------------------- the plan
FOOT = {'range': (-3.68, 3.68, 0, 1.55), 'coldroom': (-1.18, 1.18, 0, .92), 'sinks': (-1.83, 1.83, 0, .78), 'hutch': (-1.4, 1.4, 0, .65), 'larder': (-1.52, 1.52, 0, .62), 'service': (-.72, .72, -2.02, 2.02), 'doughtable': (-.72, .72, -1.82, 1.82),
        'prep_a': (-.67, .67, -1.62, 1.62), 'prep_b': (-.67, .67, -1.62, 1.62), 'column': (-.22, .22, -.22, .22), 'dumbwaiter': (-.85, .85, 0, .48), 'stores': (-1.0, 1.08, .02, 1.3)}


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn)
        (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5), **(extra or {})})
        if piece in FOOT:
            x0, x1, z0, z1 = FOOT[piece]
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)])
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def block(x0, x1, d0, d1): solid.append({'minX': x0, 'maxX': x1, 'minZ': -d1, 'maxZ': -d0})

    left, right, near, far = (lambda k, d, **o: put(k, -IN, d, 90, **o)), (lambda k, d, **o: put(k, IN, d, -90, **o)), (lambda k, x: put(k, x, T, 180)), (lambda k, x: put(k, x, L - T, 0))
    # Shell.
    for k in range(7):
        d = 2 + 4 * k
        put('wall_a' if k % 2 else 'wall_b', 10, d, -90); put('wall_b' if k % 2 else 'wall_a', -10, d, 90); put('ceiling', 0, d, 180 * (k % 2))
        for i in range(4): put('floor', -7.5 + 5 * i, d, 180 * ((i + k) % 2))
    for x in (-8, -4, 4, 8): put('wall_a' if abs(x) == 4 else 'wall_b', x, 0, 180); put('wall_b' if x in (-8, 4) else 'wall_a', x, L, 0)
    put('gate', 0, 0, 180); put('gate', 0, L, 0)
    block(-10, -IN, 0, L); block(IN, 10, 0, L)
    for s in (-1, 1): block(*sorted((s * 1.5, s * IN)), 0, T); block(*sorted((s * 1.5, s * IN)), L - T, L)
    for d in (4, 12, 20): put('column', -4.7, d); put('column', 4.7, d)
    # The long tables down the middle: plates first, the dough last.
    put('service', 0, 7.4); put('service', 0, 13.7, 180); put('doughtable', 0, 20.0)
    # Work tables between the columns.
    put('prep_a', -4.7, 8.0); put('prep_b', 4.7, 8.0, 180); put('prep_b', -4.7, 16.0); put('prep_a', -4.7, 23.9, 180); put('prep_b', 4.7, 23.9)
    # Left wall: hiding place, dresser, larder, the range, drawers, hiding place.
    left('hutch', 6.0); left('larder', 9.6); left('range', 16.0); put('spit', -IN + 1.25 + .27, 16.0 - .1, 90, 1.16, {'node': 'spit_turn', 'axis': 'x', 'speed': .8})
    # Right wall: larder, drawers, sinks, hiding place, the cold room, dresser, larder.
    right('larder', 2.55); right('sinks', 9.9); right('coldroom', 16.8); right('hutch', 20.2); right('larder', 25.4)
    put('puddle', 8.35, 10.6, 70); put('puddle', -4.7, 1.75, 20)
    # Ends.
    far('hutch', -5.4); far('dumbwaiter', 5.3); put('bells', 0, L - T, 0, 4.95); put('ringer', -2.85 + RINGING * .57, L - T - .04, 0, 4.92, {'node': 'ringer_swing', 'axis': 'z', 'speed': 3.2, 'swing': .3})
    near('sinks', -4.9); near('hutch', 4.6)
    put('stores', -8.55, L - T, 0); put('stores', 7.35, L - T, 0); put('stores', 7.4, T, 180);
    put('stores', 5.35, 15.3, -90); put('puddle', 7.5, 17.9, 40)
    # Overhead.
    for x, d in ((-4.7, 8), (4.7, 8.1), (-4.7, 24), (4.7, 24.1)): put('panrack', x, d, 180 * (x > 0), 4.62)
    for x, d in ((-4.7, 13.7), (4.7, 14.2), (4.7, 18.0), (-4.7, 18.2), (4.7, 2.2), (-4.7, 2.0)): put('strings', x, d, 180 * (d > 14), 4.62)
    for x, d in ((-2.35, 4), (2.35, 4), (-2.35, 12), (-2.35, 20), (2.35, 20), (-2.35, 24), (2.35, 24)): put('lamp', x, d, 0, 4.97)
    put('swinglamp', 2.35, 12, 0, 4.97, {'node': 'lamp_swing', 'axis': 'z', 'speed': 1.3, 'swing': .13})

    wardrobes = [{'x': -IN + .68, 'z': -2.6, 'rotY': 1.5708}, {'x': IN - .68, 'z': -13.55, 'rotY': -1.5708}, {'x': -IN + .68, 'z': -24.75, 'rotY': 1.5708}]
    dressers = [{'x': IN - .56, 'z': -6.0, 'rotY': -1.5708}, {'x': -IN + .56, 'z': -21.6, 'rotY': 1.5708}]
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r, **({'spark': True} if sp else {})} for x, d, y, c, i, r, sp in (
        (-6.5, 15.9, 1.4, '#ff6f24', 1.8, 13, 0), (7.9, 16.2, 1.7, '#8fc0ff', 1.4, 9, 0), (0, 5.0, 3.3, '#d8f0ba', .9, 12, 0), (0, 12.6, 3.3, '#d8f0ba', .85, 12, 0), (0, 24.2, 3.3, '#e6f2c4', 1.5, 13, 0),
        (6.4, 7.6, 3.2, '#c8e8b0', .75, 10, 1), (-6.6, 6.2, 3.2, '#d8f0ba', .55, 10, 0), (-6.6, 24.0, 3.2, '#d8f0ba', .5, 10, 0))]
    boxes = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -10.55}, 'lights': lights}, boxes


def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z):
        i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * k, s['z'] + math.cos(s['rotY']) * k) for g, k in (('wardrobes', 1.25), ('dressers', 1.1)) for s in layout[g]]
    r = {'exit reached': reached(0, -L + 1), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int(((room >= .4) & ~seen).sum())}
    # Free floor before each hiding place (its full width).
    gaps = []
    for g, wide, back, free in (('wardrobes', 1.0, .66, 1.4), ('dressers', 1.1, .54, 1.3)):
        for s in layout[g]:
            c, n = math.cos(s['rotY']), math.sin(s['rotY'])
            pts = [(s['x'] + n * (back + v) + c * u, s['z'] + c * (back + v) - n * u) for u in np.linspace(-wide, wide, 9) for v in np.linspace(.05, free, 9)]
            gaps.append(round(float(clearance(*zip(*pts), boxes).min()), 2))
    r['smallest clearance in front of wardrobes and dressers (free zone)'] = gaps
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide)
    r['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2)
    r['exit on the 2.2 m network'] = bool(wide[lib.cell(0, -L + 2)])
    lost = 0; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::7]:
        close = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = seen & ~close
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12))
        cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    r['deepest dead end (m)'] = round(lost, 2)
    # Two ways round the middle: shut one side of the tables, then the other, then both.
    xs = np.arange(-W / 2, W / 2 + .01, STEP); mid = lib.cell(0, -13.7)[1]; ways = {}
    for name, shut in (('left shut', xs < 0), ('right shut', xs > 0), ('both aisles shut, round the outside', np.abs(xs) < 4.7)):
        g = room >= .4; g[shut, mid - 1:mid + 2] = False; ways[name] = bool(flood(g, lib.cell(0, -1))[lib.cell(0, -L + 1)])
    r['still reaches the exit with'] = ways
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    r['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4, -T - .16), (-1.8, 1.8, -L + T + .16, -L + 4)) if not (b['maxZ'] - b['minZ'] <= T + .001 and abs(b['minX'] - b['maxX']) > 8))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .005 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .005]
    clash = [c for c in clash if not (len(c[0]) and c[0]['maxX'] - c[0]['minX'] > .29 and any(abs(q['minX']) == 10 or abs(q['maxX']) == 10 for q in c) and all(q['maxZ'] - q['minZ'] in (T, L) for q in c))]
    r['colliders overlapping'] = len(clash)
    print('CHECK plan', json.dumps(r, indent=1))
    for c in clash[:6]: print('CLASH', c)
    must(r['exit reached'] and all(r['wardrobe and dresser fronts reached']), 'reach'); must(lost <= 5 and all(ways.values()) and r['exit on the 2.2 m network'], 'ways'); must(not r['colliders in the door zones'] and not clash, 'colliders')
    e = layout['eyes']; must(.3 * L <= -e['z'] <= .55 * L and float(clearance(e['x'], e['z'], boxes)) > .8, 'eyes')


def check_world(layout, by_name, kids):
    names, pts, tris, count, outside = [], [], [], 0, []
    for s in layout['placements'] + layout['moving']:
        for mesh, m in [(by_name[s['piece']].data, spin(s))] + ([(kids[s['piece']][1].data, spin(s))] if s['piece'] in kids else []):
            m = np.array(m); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
            q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, high = g.min(0), g.max(0)
            if low[0] < -10.003 or high[0] > 10.003 or low[2] < -L - .003 or high[2] > .003 or low[1] < -.002 or high[1] > H + .001: outside.append((s['piece'], low.round(3).tolist(), high.round(3).tolist()))
            mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
            pts.append(q); tris.append(t.reshape(-1, 3) + count); names += [s['piece']] * (len(t) // 3); count += len(q)
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside or 'none')
    pts, tris = np.concatenate(pts), np.concatenate(tris); corner = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]; lo, hi = corner.min(1), corner.max(1); owner = np.array(names)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -T - .051), 'exit zone': within(-1.8, 1.8, .035, 4.1, -L + T + .051, -L + 4), 'casings': within(-1.6, 1.6, .035, 4.1, -T - .3, -T - .001) + within(-1.6, 1.6, .035, 4.1, -L + T + .001, -L + T + .3),
             'openings': within(-1.19, 1.19, .035, 3.49, -T, 1) + within(-1.19, 1.19, .035, 3.49, -L - 1, -L + T), 'line of Rush, |x| < 1.5 above 2.4': within(-1.5, 1.5, 2.4, 4.4, -L + T + .01, -T - .01)}
    print('CHECK pieces inside', {k: v or 'nothing' for k, v in zones.items()}); must(not any(list(zones.values())[:4]), 'door zones')
    tops = {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor', 'puddle')}; print('CHECK floor pieces reach', tops); must(max(tops.values()) <= .03, 'floor')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, wrong = 4000, PI * (3 - math.sqrt(5)), [], {}
    stand = ((0, 2, 1.7), (2.4, 10.5, 1.7), (0, 25.6, 1.7), (7.4, 4, 1.7), (-7.2, 12, 1.7), (7.2, 20, 1.7), (-7.2, 26, 1.7), (6.5, 14.8, 1.7), (-2.4, 17, 1.7), (-7, 4.4, 1.7))
    for at in stand:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d)
            if hit is None:
                t = -at[1] / d.y if d.y < 0 else (L - at[1]) / max(d.y, 1e-6)
                if not (abs(at[0] + d.x * t) < 1.25 and at[2] + d.z * t < 3.55): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    print('CHECK holes in the shell:', len(leaks), 'of', k * len(stand), 'rays', leaks[:4], '| backs of faces met:', {q: (len(v), v[0], v[-1]) for q, v in wrong.items()} or 'none'); must(len(leaks) < 1, 'holes')
    e = layout['eyes']; must(not within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95), 'eyes'); print('CHECK room for the eyes, 1.9 m cube:', within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95) or 'free')
    shape = lambda mesh, m: BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons])
    for s in layout['moving']:
        node, mesh = kids[s['piece']]; axis = {'x': (1, 0, 0), 'y': (0, 0, 1), 'z': (0, -1, 0)}[s['axis']]; hits = set(); body = spin(s)
        around = [(o['piece'], shape(by_name[o['piece']].data, spin(o))) for o in layout['placements'] if abs(o['x'] - s['x']) < 5 and abs(o['z'] - s['z']) < 5]
        for i in range(16):
            a = s['swing'] * math.sin(i / 16 * math.tau) if 'swing' in s else i / 16 * math.tau
            turned = shape(mesh.data, body @ Matrix.Rotation(a, 4, Vector(axis))); hits |= {n for n, t in around if turned.overlap(t)}
        print(f"CHECK moving {s['piece']}: {s['node']} about {s['axis']} meets", hits or 'nothing'); must(not hits, 'moving part hits')


def drop_unseen(layout, by_name, boxes, keep=('wall_a', 'wall_b', 'gate', 'floor', 'ceiling', 'puddle')):
    """Takes away every face that no player can see: from thousands of places to stand, at three heights, in all copies of a piece."""
    room = lib.grid(boxes); cells = np.argwhere(flood(room >= .4, lib.cell(0, -1))); k = np.random.default_rng(5)
    eyes = np.array([(*(lambda q: (q[0], -q[1]))(lib.spot_of(c)), h) for c in cells for h in (1.2, 1.7, 2.1)])
    pts, faces = [], []
    for s in layout['placements']:
        m, mesh = spin(s), by_name[s['piece']].data; first = len(pts)
        pts += [m @ v.co for v in mesh.vertices]; faces += [tuple(first + i for i in f.vertices) for f in mesh.polygons]
    tree = BVHTree.FromPolygons(pts, faces); before = after = 0
    for name, obj in by_name.items():
        if name in keep: continue
        mesh = obj.data; copies = []
        for s in layout['placements'] + layout['moving']:
            if s['piece'] != name: continue
            near = np.argsort(np.hypot(eyes[:, 0] - s['x'], eyes[:, 1] + s['z']))[:2400]
            copies.append((np.array(spin(s)), eyes[near], eyes))
        co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); co = co.reshape(-1, 3); gone = []
        for f in mesh.polygons:
            corners, seen = co[list(f.vertices)], False; tries = int(70 + 330 * min(1, f.area / .1)) // len(copies) + 12
            for m, close, all_ in copies:
                q = corners @ m[:3, :3].T + m[:3, 3]; nrm = m[:3, :3] @ np.array(f.normal); mid = q.mean(0)
                look = np.concatenate([close[k.integers(0, len(close), tries)], all_[k.integers(0, len(all_), tries // 2)]])
                mix = k.random((len(look), len(q))) ** 2; mix /= mix.sum(1, keepdims=True); at = (mix @ q) * .94 + mid * .06 + nrm * .004
                way = look - at; far = np.sqrt((way ** 2).sum(1)); ok = way @ nrm > .01 * far
                for a, w, d in zip(at[ok], way[ok], far[ok]):
                    if tree.ray_cast(Vector(a), Vector(w / d), d)[0] is None: seen = True; break
                if seen: break
            if not seen: gone.append(f.index)
        before += len(mesh.polygons); after += len(mesh.polygons) - len(gone)
        bm = bmesh.new(); bm.from_mesh(mesh); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(mesh); bm.free(); mesh.update()
    print('CHECK faces nobody can see: took away', before - after, 'of', before)


def check_file(path_, layout):
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); nodes = head['nodes']
    top = [nodes[i]['name'] for i in head['scenes'][0]['nodes']]; need = {s['piece'] for s in layout['placements'] + layout['moving']}
    kids = {n['name']: [nodes[c]['name'] for c in n.get('children', [])] for n in nodes if n.get('children')}
    must(need == set(top) and all(s['node'] in kids.get(s['piece'], []) for s in layout['moving']) and not any(k in n for n in nodes for k in ('rotation', 'scale', 'matrix', 'translation')) and not head.get('images') and not head.get('animations'), 'file nodes')
    print('CHECK file: missing', need - set(top) or 'none', '| unused', set(top) - need or 'none', '| children', kids, '| nodes with a transform', [n['name'] for n in nodes if any(k in n for k in ('rotation', 'scale', 'matrix', 'translation'))] or 'none', '| images, animations, extensions', len(head.get('images', [])), len(head.get('animations', [])), head.get('extensionsUsed', []))
    print('CHECK corners in the file', sum(head['accessors'][q['attributes']['POSITION']]['count'] for m in head['meshes'] for q in m['primitives']), {(k, head['accessors'][i]['componentType'], head['accessors'][i]['type']) for m in head['meshes'] for q in m['primitives'] for k, i in q['attributes'].items()})


def main():
    start(7)
    layout, boxes = plan(); check_plan(layout, boxes)
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True)
    white = '#ffffff'
    lib.MATS = {'matte': material('matte', white, .56), 'metal': material('metal', white, .34, .45), 'glow-lamp': material('glow-lamp', '#d6eebc', .5, emit='#d2edb8'), 'glow-fire': material('glow-fire', '#2c0e02', .9, emit='#f05208'), 'glow-ice': material('glow-ice', '#6f9fc8', .4, emit='#8fc4f0')}
    make = [lambda: wall('wall_a', 'tap', 1), lambda: wall('wall_b', 'vent', 2), gate, floor, ceiling, column, range_, coldroom, sinks, hutch, larder, strings, service, doughtable, lambda: prep('prep_a', 'bread', 95), lambda: prep('prep_b', 'cutlery', 97),
            panrack, lamp, bells, dumbwaiter, stores, puddle]
    pieces = [f() for f in make]; kids = {}
    for f, node in ((spit_parts, 'spit_turn'), (swinglamp, 'lamp_swing'), (ringer, 'ringer_swing')):
        body, mesh = f(); e = bpy.data.objects.new(node, None); bpy.context.scene.collection.objects.link(e); e.parent, mesh.parent = body, e; pieces.append(body); kids[body.name] = (node, mesh)
    bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}; drop_unseen(layout, by_name, boxes)
    out = os.path.join(DRAFT, 'kitchen.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    count = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
    for obj in pieces:
        t, mats, n, c = count(obj), '+'.join(m.name for m in obj.data.materials), used.count(obj.name), len(obj.data.materials)
        if obj.name in kids: k = kids[obj.name][1]; t += count(k); c += len(k.data.materials); mats += ' and turning ' + '+'.join(m.name for m in k.data.materials)
        total += n * t; calls += c; print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(obj.data.vertices)} corners, {mats}')
    print(f'TOTAL {total} triangles, {calls} draw calls, {os.path.getsize(out) / 1e6:.3f} MB, {len(pieces)} pieces')
    must(total <= 110000 and calls <= 40 and os.path.getsize(out) < 1.2e6, 'budget')
    check_file(out, layout); check_world(layout, by_name, kids)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    if not BAD:
        with open(os.path.join(DRAFT, 'kitchen-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('kitchen.glb', 'kitchen-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    # The whole room, placed, to open in Blender.
    for i, s in enumerate(layout['placements'] + layout['moving']):
        for part, mesh in [('', by_name[s['piece']].data)] + ([('-part', kids[s['piece']][1].data)] if s['piece'] in kids else []):
            obj = bpy.data.objects.new(f"{s['piece']}{part}.{i:03d}", mesh); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in list(bpy.data.objects):
        if '.' not in obj.name: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene['layout'] = json.dumps({k: layout[k] for k in ('lights', 'wardrobes', 'dressers', 'eyes')})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'kitchen.blend'), compress=True)


if __name__ == '__main__':
    main()
