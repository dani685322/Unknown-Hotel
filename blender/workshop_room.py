"""The Workshop: the cellar room where the hotel's furniture, and its staff, are made and mended. Run with

    blender --background --factory-startup --threads 4 --python blender/workshop_room.py

FAST=1 skips the removal of faces nobody can see, PLAN=1 only checks the plan. Same conventions as library.py, kitchen_room.py and
laundry_room.py, whose builder and helpers are reused: pieces are modelled at the origin (metres, Z up, front toward -Y = +Z in the
game); the plan is in game coordinates with d = distance from the entrance. Inside `p.wall()`: x right, y up, z toward the viewer.
"""
import json
import os
import shutil
import sys
import tempfile
import time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import exit_room as ex
import kitchen_room as kit
import laundry_room as wash
from library import *
from exit_room import disc, quad, rivets, spin
from kitchen_room import Bit, blob, must, BAD
from laundry_room import courses

W, L, H = lib.W, lib.L, lib.H = 20.0, 28.0, 5.6
T, IN = .3, 9.7                       # walls stand 0.3 m inside the boundary
PI, STEP = math.pi, lib.STEP
TOP, UNDER = 4.86, 4.24               # the boards of the ceiling and the underside of the beams
BRICK, MORTAR, LIME, STONE, FLAG = rgb('#6a3a28'), rgb('#2c241e'), rgb('#938a76'), rgb('#6a6052'), rgb('#4c4239')
OAK, BEAM, PINE, RAW, WALNUT = rgb('#64442b'), rgb('#4a3322'), rgb('#94703f'), rgb('#b88f58'), rgb('#7a482c')
IRON, BLACK, STEEL, GOLD, COPPER = rgb('#3b3a3a'), rgb('#141210'), rgb('#85837c'), rgb('#c99a42'), rgb('#a5582f')
RED, WINE, NIGHT, LINEN, CLOTH = rgb('#9c2024'), rgb('#6a161c'), rgb('#1b1a20'), rgb('#c2b694'), rgb('#8c1519')
SKIN, PENCIL, GLUE, SHAVE = rgb('#c79a66'), rgb('#3a3330'), rgb('#8a5a1c'), rgb('#cda468')
WARM = np.array([1.5, .95, .45])
DRAFT = os.path.join(tempfile.gettempdir(), 'workshop-room-draft')


# ---------------------------------------------------------------- the shell
def coat(seed, low=.9):
    """Whitewash of long ago: the colour of the wall at a place, brick where it has come off."""
    def tone(x, y):
        q = Vector((x * .55 + seed * 3.1, y * .55, seed * 1.7))
        bare = noise.fractal(q, 1.0, 2.0, 2) + .55 * max(0, low - y) - .05 * max(0, y - 2.4) + rng.uniform(-.07, .07)
        soot = min(1, max(0, noise.fractal(q * .8 + Vector((9, 4, 2)), 1.0, 2.0, 3) * 1.4 + .15 + .10 * max(0, y - 3)))
        thin = min(1, max(0, (bare - .05) / .22)); red = BRICK * rng.uniform(.6, 1.15)
        return (LIME * rng.uniform(.84, 1.04) * (1 - thin) + red * thin) * (1 - .45 * soot)
    return tone


def wall(name, seed, arched):
    """3.5 m of side wall. Everything on it is flat, because furniture stands against it."""
    rng.seed(seed); noise.seed_set(seed); p = Bit(name); tone = coat(seed)
    into = lambda x, y, m=0: arched and y > 2.3 and (x / (.75 + m)) ** 2 + ((y - 2.6) / (.75 + m)) ** 2 < 1 or arched and abs(x) < .75 + m and 2.2 - m < y <= 2.6
    with p.wall((0, -T, 0)):
        quad(p, -1.75, 1.75, 0, 4.9, -.012, MORTAR)
        courses(p, -1.75, 1.75, .34, 4.9, 0, tone, .5, .21, keep=lambda x, y: not into(x, y, .15))
        for k in range(3): p.box((1.15, .34, .05), (-1.167 + k * 1.167, .17, .025), STONE * rng.uniform(.6, .9), 'BD')
        if arched:  # a window that was walled up
            dark = coat(seed + 4, 3); courses(p, -.75, .75, 2.2, 3.4, -.006, lambda x, y: dark(x, y) * .6, .42, .15, keep=lambda x, y: into(x, y, -.06))
            for k in range(13):
                a, b = (k + .06) / 13 * PI, (k + .94) / 13 * PI
                p.face([(r * math.cos(t), 2.6 + r * math.sin(t), .02) for r, t in ((.75, a), (.97, a), (.97, b), (.75, b))], BRICK * rng.uniform(.6, 1.2))
            for s in (-1, 1):
                for k in range(2): quad(p, *sorted((s * .75, s * .97)), 2.21 + k * .2, 2.40 + k * .2, .02, BRICK * rng.uniform(.6, 1.1))
            p.box((2.1, .12, .06), (0, 2.13, .03), STONE * .9, 'B')
        else:
            for x in (-.9, .85): p.box((.05, .5, .02), (x, 3.9, .01), IRON * .9, 'BTD')
    return p.done(.35, .32, dirt=.8)


def gate():
    """The middle 6 m of both end walls. The game's casing goes over the opening."""
    rng.seed(6); noise.seed_set(6); p = Bit('gate')
    with p.wall((0, -T, 0)):
        for x0, x1, y0, y1 in ((-3, -1.2, 0, 3.5), (1.2, 3, 0, 3.5), (-3, 3, 3.5, 4.9)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        courses(p, -3, 3, .34, 4.9, 0, coat(11), .5, .21, keep=lambda x, y: abs(x) > 1.44 or y > 3.9)
        for s in (-1, 1):
            p.face([(s * 1.2, 0, 0), (s * 1.2, 0, -T), (s * 1.2, 3.5, -T), (s * 1.2, 3.5, 0)][::1 if s < 0 else -1], MORTAR)
            p.box((1.38, .34, .05), (s * 2.31, .17, .025), STONE * .75, 'BD')
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -T), (-1.2, 3.5, -T)][::-1], MORTAR)
        p.box((4.6, .30, .10), (0, 4.30, .05), BEAM * 1.1, 'B')
        for x in (-2.1, -1.9, 1.9, 2.1): rivets(p, [(x, 4.30, .10)], .025, IRON * 1.5)
    return p.done(.35, .32, dirt=.8)


def bay():
    """3.5 m of the ceiling: joists and the floor boards of the hotel above them."""
    rng.seed(9); noise.seed_set(9); p = Bit('bay')
    for k in range(14):
        y0 = -1.75 + k * .25; x = -10.0
        while x < 9.99:
            x1 = min(10, x + rng.uniform(4, 8)); x1 = 10 if 10 - x1 < 1.5 else x1; t = BEAM * rng.uniform(.50, .95)
            p.face([(x, y0 + .004, TOP), (x, y0 + .246, TOP), (x1, y0 + .246, TOP), (x1, y0 + .004, TOP)], [t * rng.uniform(.8, 1.2) for _ in range(4)]); x = x1
    p.face([(-10, -1.75, TOP + .01), (-10, 1.75, TOP + .01), (10, 1.75, TOP + .01), (10, -1.75, TOP + .01)], BLACK)
    for k in range(24): p.box((.13, 3.5, .20), (-9.775 + k * .85, 0, TOP - .10), BEAM * rng.uniform(.8, 1.2), 'TFB')
    return p.done(.5, .35, dirt=.7)


def beam():
    """The great beam over every pair of posts, on stone corbels, with the hooks and nails of a hundred years."""
    rng.seed(12); noise.seed_set(12); p = Bit('beam'); cuts = [-9.75, -6.2, -3.9, -1.2, 1.2, 3.9, 6.2, 9.75]; h = TOP - .19 - UNDER
    sec = [(-.17, .03), (-.14, 0), (.14, 0), (.17, .03), (.17, h), (-.17, h)]
    for a, b in zip(cuts, cuts[1:]):
        for i in (0, 1, 2, 3, 5):
            (y0, z0), (y1, z1) = sec[i], sec[(i + 1) % 6]; t = BEAM * (1.45 if i in (0, 2) else 1.1)
            p.face([(a, y0, UNDER + z0), (a, y1, UNDER + z1), (b, y1, UNDER + z1), (b, y0, UNDER + z0)], [t * rng.uniform(.85, 1.15) for _ in range(4)])
    for s in (-1, 1):
        with p.wall((s * IN, 0, 0), -90 * s): p.sweep(rect(.44, .16, 0, UNDER - .08), [(0, 0), (0, .34, 1.2), (-.015, .36, 1.5)], STONE * .9, cap=1); p.sweep(rect(.36, .22, 0, UNDER - .27), [(0, 0), (-.02, .20, 1.0), (-.05, .23, 1.3)], STONE * .8, cap=1)
    for x in (-3.9, 3.9): p.box((.09, .36, .012), (x, 0, UNDER - .006), IRON * 1.1, 'T'); p.box((.09, .012, .3), (x, -.176, UNDER + .15), IRON * 1.2, 'B'); p.box((.09, .012, .3), (x, .176, UNDER + .15), IRON * 1.2, 'F')
    for x in (-7.4, -5.3, 5.0, 7.0): p.pipe([(x, 0, UNDER), (x, 0, UNDER - .07), (x + .05, 0, UNDER - .12), (x + .09, 0, UNDER - .07)], .010, IRON * 1.5, 4)
    return p.done(.4, .3, dirt=.7)


def post():
    """A chamfered oak post on a stone foot, with arched braces."""
    rng.seed(13); noise.seed_set(13); p = Bit('post'); c, r = .045, .15
    p.sweep(rect(.44, .44), [(0, 0), (0, .24), (-.03, .29, 1.4), (-.075, .30, 1.2)], STONE)
    shape = [(-r + c, -r), (r - c, -r), (r, -r + c), (r, r - c), (r - c, r), (-r + c, r), (-r, r - c), (-r, -r + c)]
    for z0, z1 in ((.29, 1.5), (1.5, 2.9), (2.9, UNDER)):
        for i in range(8): (x0, y0), (x1, y1) = shape[i], shape[(i + 1) % 8]; t = OAK * (1.45 if i % 2 else .95); p.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], [t * rng.uniform(.8, 1.15) for _ in range(4)])
    for s in (-1, 1):
        line = [(s * .13, 3.18), (s * .24, 3.62), (s * .48, 3.98), (s * .82, UNDER)]; wide = [(s * .13, 3.44), (s * .13, 3.86), (s * .30, 4.12), (s * .50, UNDER)]
        for (a, b), (e, f) in zip(zip(line, wide), zip(line[1:], wide[1:])):
            for y, way in ((-.07, s), (.07, -s)): p.face([(a[0], y, a[1]), (e[0], y, e[1]), (f[0], y, f[1]), (b[0], y, b[1])][::way], OAK * rng.uniform(.8, 1.1))
            p.face([(a[0], -.07, a[1]), (a[0], .07, a[1]), (e[0], .07, e[1]), (e[0], -.07, e[1])][::s], OAK * .8)
    for z in (1.62, 1.78): p.pipe([(0, -r, z), (0, -r - .07, z), (0, -r - .085, z + .035)], .009, IRON * 1.6, 4)
    p.box((.32, .02, .07), (0, -r - .004, 3.1), IRON * 1.2, 'B'); p.box((.32, .02, .07), (0, r + .004, 3.1), IRON * 1.2, 'F')
    return p.done(.35, .3, dirt=.7)


def floor():
    """5 x 3.5 m of worn flagstones with sawdust trodden into the joints."""
    rng.seed(14); noise.seed_set(14); p = Bit('floor'); quad(p, -2.5, 2.5, -1.75, 1.75, .002, SHAVE * .10, False); y, row = -1.75, 0
    for d in (.9, .75, 1.0, .85):
        x = -2.5
        while x < 2.49:
            w = min(rng.uniform(.8, 1.4), 2.5 - x); w = 2.5 - x if 2.5 - x - w < .45 else w; g = .011
            t = FLAG * rng.uniform(.72, 1.18) * (np.array([1.12, 1.0, .85]) if rng.random() < .3 else 1)
            tone = lambda a, b: blend_(t, SHAVE * .42, .9 * max(0, noise.fractal(Vector((a * .7, b * .7, 4)), 1, 2, 3)))
            c = [rng.uniform(.02, .05) if rng.random() < .8 else rng.uniform(.07, .14) for _ in range(4)]; a0, a1, b0, b1 = x + g, x + w - g, y + g, y + d - g
            pts = [(a0 + c[0], b0), (a1 - c[1], b0), (a1, b0 + c[1]), (a1, b1 - c[2]), (a1 - c[2], b1), (a0 + c[3], b1), (a0, b1 - c[3]), (a0, b0 + c[0])]
            p.face([(u, v, .012) for u, v in pts], [tone(u, v) for u, v in pts], False); x += w
        y += d; row += 1
    return p.done(.12, .6, dirt=.5)


def blend_(a, b, t): return a + (b - a) * min(1, max(0, t))


# ---------------------------------------------------------------- shavings and small tools
def curl(p, x, y, z, r, w, turns, yaw, tone, n=7, drift=.03):
    """A curled shaving lying on its side."""
    with p.moved((x, y, z), (0, 0, yaw)):
        rows = []
        for k in range(n + 1):
            t = k / n; a = t * turns * math.tau - 1.2; q = r * (1 - .55 * t); rows.append(((q * math.cos(a), -w / 2 + drift * t, r * .98 + q * math.sin(a)), (q * math.cos(a), w / 2 + drift * t, r * .98 + q * math.sin(a))))
        for way in (1, -1):
            i = p.add([v for r_ in rows for v in r_], [tone * (.75 + .5 * (k % 3) / 2) * (1 if way > 0 else .8) for k in range(n + 1) for _ in (0, 1)], False)
            for k in range(n): p.tie((i + 2 * k, i + 2 * k + 1, i + 2 * k + 3, i + 2 * k + 2)[::way])


def shavings():
    rng.seed(20); noise.seed_set(20); p = Bit('shavings')
    n = 16; rows, wob = [p.add([(0, 0, .018)], [SHAVE * .62], False)], [rng.uniform(.72, 1.22) for _ in range(n)]
    for r, t in ((.24, .55), (.46, .36), (.74, .12)): rows.append(p.add([(r * w * math.cos(a), r * w * .8 * math.sin(a), .018 - .005 * r) for w, a in zip(wob, (k / n * math.tau for k in range(n)))], [blend_(FLAG * .62, SHAVE, t * rng.uniform(.8, 1.2)) for _ in range(n)], False))
    for i in range(n):
        j = (i + 1) % n; p.tie((rows[0], rows[1] + i, rows[1] + j)); [p.tie((a + i, b + i, b + j, a + j)) for a, b in zip(rows[1:], rows[2:])]
    for _ in range(11):
        a, q = rng.uniform(0, math.tau), .62 * rng.random() ** .7; curl(p, q * math.cos(a), q * .8 * math.sin(a), .012, rng.uniform(.018, .04), rng.uniform(.03, .05), rng.uniform(.9, 1.7), rng.uniform(0, 360), SHAVE * rng.uniform(.75, 1.15), 6)
    return p.done(.1, .6, dirt=.1)


def plane_(p, x, y, z, yaw, long=.42, tone=WALNUT):
    """A jack plane with its iron, wedge and horn."""
    with p.moved((x, y, z), (0, 0, yaw)):
        p.sweep(rect(long, .075), [(0, 0), (0, .07), (-.008, .078, 1.4)], tone, cap=1.1)
        with p.moved((.02, 0, .075), (0, -38, 0)): p.box((.012, .052, .16), (0, 0, .03), STEEL * 1.2); p.box((.02, .046, .10), (-.016, 0, .02), PINE)
        p.pipe([(-long * .30, 0, .07), (-long * .34, 0, .13), (-long * .28, 0, .165)], .016, tone * 1.2, 5); p.turn([(.02, .07), (.012, .10), (.022, .125, 1.3), (0, .14, 1.4)], tone * 1.1, 6) if long > .35 else None


def mallet(p, x, y, z, yaw):
    with p.moved((x, y, z), (0, 0, yaw)): p.box((.09, .17, .11), (0, 0, .055), OAK * 1.3); p.box((.30, .028, .03), (.18, 0, .055), RAW * .8)


def chisel(p, x, y, z, yaw, tone=RAW):
    with p.moved((x, y, z), (0, 0, yaw)): p.box((.15, .018, .006), (.10, 0, .012), STEEL * 1.2); p.pipe([(.025, 0, .013), (-.02, 0, .014), (-.10, 0, .014)], lambda t: .010 + .006 * math.sin(PI * t), tone, 5)


BALUSTER = [(.026, 0, .8), (.026, .10, 1), (.034, .115, 1.4), (.018, .135, .8), (.036, .24, 1.15), (.018, .37, .8), (.030, .39, 1.4), (.020, .41, .8), (.014, .62, 1), (.028, .72, 1.3), (.026, .85, 1)]
LEG = [(.012, 0, .8), (.018, .03, 1.2), (.012, .06, .8), (.024, .22, 1.1), (.028, .30, 1.3), (.016, .33, .7), (.030, .35, 1.4), (.030, .46, 1)]


def turned(p, prof, at, rot, tone, s=1.0, sides=6):
    with p.moved(at, rot): p.turn([(r * s, z * s, *t) for r, z, *t in prof] + [(0, prof[-1][1] * s, 1.3)], tone, sides)


def vice(p, x, y, z, turn):
    """A wooden-jawed bench vice: jaw, iron screw and its bar."""
    with p.moved((x, y, z), (0, 0, turn)):
        p.sweep([(a, b) for a, b in rect(.30, .06, 0, -.09)], [(0, -.24, .7), (0, -.01), (-.010, 0, 1.4)], OAK * 1.3, cap=1.2)
        with p.moved((0, -.12, -.13), (90, 0, 0)): p.turn([(.035, 0, 1), (.035, .05, 1.3), (.02, .06, 1), (.02, .13, 1.2), (0, .135, 1.4)], IRON * 1.7, 8)
        p.pipe([(-.09, -.22, -.21), (.09, -.22, -.05)], .009, STEEL, 5); p.pipe([(0, -.06, -.13), (0, .02, -.13)], .02, STEEL, 6)


def bench(name, seed, kind):
    """A carpenter's bench, 2.7 x 0.85, top at 0.88: seen and used from both long sides."""
    rng.seed(seed); noise.seed_set(seed); p = Bit(name); z = .88
    for k in range(3):
        y = -.285 + k * .285
        p.box((2.7, .28, .09), (0, y, z - .045), OAK * rng.uniform(1.15, 1.5), 'LR'); [p.box((.012, .28, .09), (s * 1.344, y, z - .045), OAK * 1.0, 'R' if s < 0 else 'L') for s in (-1, 1)]
    for x in (-1.05, 1.05):
        for y in (-.32, .32): p.box((.11, .11, .79), (x, y, .395), OAK * rng.uniform(.8, 1.0), 'TD')
        p.box((.08, .54, .10), (x, 0, .20), OAK * .8, 'FB')
    for y in (-.32, .32): p.box((1.99, .06, .13), (0, y, .72), OAK * .85, 'LRT')
    for k in range(4): p.box((2.0, .125, .025), (0, -.21 + k * .14, .26), PINE * rng.uniform(.5, .75), 'LR')
    vice(p, -.85, -.425, z - .005, 0); vice(p, .95, .425, z - .005, 180)
    for k in range(6): quad(p, -1.2 + k * .42 - .02, -1.2 + k * .42 + .02, -.33, -.29, z + .001, BLACK, False)  # dog holes
    for _ in range(4): a = rng.uniform(-1.2, 1.2), rng.uniform(-.36, .36); curl(p, *a, z, rng.uniform(.018, .034), rng.uniform(.03, .05), rng.uniform(1, 1.6), rng.uniform(0, 360), SHAVE * rng.uniform(.8, 1.15), 6)
    if kind == 'a':  # the board being planed, the parts of a chair, a plane at rest
        p.box((1.5, .19, .035), (-.15, -.12, z + .0175), RAW * 1.05, 'D'); plane_(p, .30, -.12, z + .036, 4, .48)
        for k in range(4): turned(p, LEG, (.55 + k * .07, .12 + .03 * (k % 2), z + .032), (0, 90, 20 + 5 * k), RAW * rng.uniform(.8, 1.1), .95)
        mallet(p, -.75, .22, z, 24); [chisel(p, -.35 + .06 * k, .24 + .01 * k, z, 78 + 6 * k) for k in range(4)]
        turned(p, LEG, (-.85, -.485, z - .16), (4, 0, 0), RAW, 1.1, 7)  # a leg held in the vice
        p.box((.52, .30, .20), (-.35, 0, .375), PINE * .75, 'D'); p.pipe([(-.61, 0, .46), (-.61, 0, .58), (-.09, 0, .58), (-.09, 0, .46)], .014, OAK * 1.3, 4)
        for k in range(3): p.box((.8, .10, .035), (.52, -.18 + k * .13, .30 + .02 * (k % 2)), RAW * rng.uniform(.6, .9), 'D')
    else:  # a dresser's drawer taken apart, its brass pulls laid out, a fretted crest under the saw
        with p.moved((.45, -.02, z), (0, 0, 7)):
            p.box((.86, .035, .20), (0, -.24, .10), WALNUT * 1.2, 'D')
            with p.wall((0, -.2575, 0)):
                p.sweep(rect(.74, .13, 0, .10), [(0, 0), (-.008, .012, 1.5), (-.024, .002, .7)], WALNUT * 1.1)
            for s in (-1, 1): p.box((.02, .46, .16), (s * .40, 0, .08), PINE, 'D')
            p.box((.80, .46, .012), (0, 0, .012), PINE * .7, 'D')
        p.metal()
        for k in range(4): p.pipe([(-.52 + k * .12, -.24, z + .008), (-.545 + k * .12, -.29, z + .008), (-.50 + k * .12, -.32, z + .008), (-.455 + k * .12, -.29, z + .008), (-.48 + k * .12, -.24, z + .008)], .007, GOLD, 4)
        p.matte(); plane_(p, -.95, .02, z, 82, .30); mallet(p, -.45, .25, z, 160)
        with p.moved((-.35, .0, z), (0, 0, -14)):  # a carved shell for the head of a wardrobe
            for k in range(7): a = math.radians(-78 + 26 * k); p.pipe([(0, -.03, .015), (.10 * math.sin(a), .10 * math.cos(a) - .02, .03), (.17 * math.sin(a), .17 * math.cos(a) - .02, .014)], lambda t: .010 + .014 * t, RAW * 1.05, 4)
        turned(p, BALUSTER, (.95, .515, z - .30), (-3, 0, 0), RAW * .95, .95, 7)
        for k in range(5): turned(p, BALUSTER, (-.62, -.20 + k * .085, .30), (0, 90, 0), RAW * rng.uniform(.6, .9), 1.2, 5)
        with p.moved((.45, .28, z)): p.turn([(.055, 0, .8), (.06, .09, 1.1), (.05, .09, .5), (0, .08, .6)], COPPER, 8); p.pipe([(.01, 0, .06), (.05, .03, .22)], .007, RAW, 4)
    return p.done(.35, .28, dirt=.55)


# ---------------------------------------------------------------- the lathe
def lathe_():
    """A pole of the hotel's staircase is on the lathe, half turned; the great wheel below is a moving piece of its own."""
    rng.seed(31); noise.seed_set(31); p = Bit('lathe'); z = 1.02
    for y in (-.12, .12): p.box((2.5, .10, .16), (0, y, z - .08), OAK * 1.2)
    for x in (-1.12, -.42, 1.05):
        for s in (-1, 1): p.pipe([(x, s * .13, z - .16), (x, s * .36, .05)], .055, OAK * .95, 4)
        p.box((.12, .92, .08), (x, 0, .04), OAK * .8, 'D'); p.box((.09, .5, .07), (x, 0, .42), OAK * .85, '')
    p.sweep(rect(.42, .30, -.92, 0), [(0, z, .8), (0, z + .20, 1), (-.04, z + .27, 1.3), (-.10, z + .33, 1.3)], OAK * 1.05, cap=1.1)   # headstock
    p.sweep(rect(.22, .22, .98, 0), [(0, z, .8), (0, z + .22, 1), (-.03, z + .32, 1.3)], OAK * 1.05, cap=1.1)
    with p.moved((-.70, 0, z + .18), (0, 90, 0)): p.turn([(.03, -.02), (.10, 0, .8), (.10, .04, 1.2), (.075, .055, .7), (.075, .075, .8), (.10, .09, 1.3), (.10, .11, 1.1), (.025, .12, .8), (.02, .20, 1.4)], IRON * 1.6, 12)
    with p.moved((-.50, 0, z + .18), (0, 90, 0)):  # the work: turned at one end, still square at the other
        p.turn([(.02, 0, 1), (.045, .02, 1.1), (.045, .10, 1), (.062, .12, 1.4), (.030, .15, .8), (.066, .32, 1.15), (.030, .52, .8), (.055, .55, 1.4), (.028, .58, .8), (.024, .78, 1.05), (.05, .84, 1.3)], RAW * 1.05, 11)
        p.box((.105, .105, .42), (0, 0, 1.05), RAW * .9); p.turn([(.02, 1.26), (.014, 1.38, 1.4)], IRON * 2, 6)
    p.box((.9, .035, .05), (.05, -.20, z + .15), IRON * 1.5); p.box((.05, .05, .15), (.05, -.20, z + .06), IRON * 1.2, 'TD')
    with p.moved((.12, -.30, z + .20), (0, 18, 74)): p.box((.30, .02, .01), (.05, 0, 0), STEEL * 1.2); p.pipe([(-.10, 0, 0), (-.36, 0, 0)], lambda t: .013 + .007 * math.sin(PI * t), RAW, 6)
    for dx in (-.03, .025):  # the belt, both ways, off the wheel
        for s in (-1, 1): p.face([(-.668 + dx - .012, s * .098, z + .18), (-.668 + dx + .012, s * .098, z + .18), (-.668 + dx + .012, s * .40, .56), (-.668 + dx - .012, s * .40, .56)][::-s], OAK * .7, False); p.face([(-.668 + dx - .012, s * .098, z + .18), (-.668 + dx + .012, s * .098, z + .18), (-.668 + dx + .012, s * .40, .56), (-.668 + dx - .012, s * .40, .56)][::s], OAK * .5, False)
    p.box((1.5, .30, .03), (.28, -.34, .10), PINE * .7); p.box((1.5, .05, .05), (.28, -.10, .07), OAK * .9)   # treadle
    p.pipe([(-.55, 0, .53), (-.36, 0, .53)], .02, IRON * 1.5, 6); p.box((.06, .10, .16), (-.42, 0, .52), IRON * 1.2)
    for _ in range(5): curl(p, rng.uniform(-.4, .9), rng.uniform(-.6, .1), .012, rng.uniform(.02, .04), .03, rng.uniform(1, 1.7), rng.uniform(0, 360), SHAVE * rng.uniform(.8, 1.1), 6)
    with p.moved((1.12, -.02, z)): p.turn([(.05, 0, .7), (.055, .11, 1), (.045, .11, .4), (0, .10, .4)], COPPER * .8, 8)
    for k in range(3): chisel(p, .62 + .09 * k, .125, z, 170 + 5 * k, WALNUT * 1.2)
    return p.done(.35, .28, dirt=.55)


def wheel():
    """Origin in its hub; the axle runs along x."""
    p = Bit('wheel_mesh'); r = .43
    with p.moved(rot=(0, 90, 0)):
        p.sweep([(r * math.cos(a), r * math.sin(a)) for a in (k / 18 * math.tau for k in range(18))], [(-.045, -.045, .8), (0, -.045, .9), (0, .045, 1.1), (-.045, .045, 1.4), (-.045, -.045, .7)], IRON * 1.5)
        for k in range(6): a = k / 6 * math.tau; p.pipe([(.05 * math.cos(a), .05 * math.sin(a), 0), (.39 * math.cos(a), .39 * math.sin(a), 0)], lambda t: .024 - .009 * t, IRON * 1.7, 5)
        p.turn([(0, -.07), (.065, -.07, .9), (.065, .07, 1.2), (0, .07, 1.4)], IRON * 1.8, 9); p.box((.05, .20, .03), (0, -.10, .085), IRON * 2); p.turn([(0, .09), (.02, .09), (.02, .17, 1.4), (0, .17)], STEEL, 6)
    return p.done(.2, .35, dirt=.6)


# ---------------------------------------------------------------- along the walls
def stove():
    """The iron stove that keeps the glue soft. 1.9 x 1.05."""
    rng.seed(41); noise.seed_set(41); p = Bit('stove'); c = -.56
    p.sweep(rect(1.5, 1.0, -.15, -.52), [(0, 0), (0, .07), (-.02, .085, 1.4)], STONE, cap=.8)
    for a in range(4): x, y = math.cos(a * PI / 2 + PI / 4), math.sin(a * PI / 2 + PI / 4); p.pipe([(-.15 + x * .22, c + y * .22, .30), (-.15 + x * .30, c + y * .30, .18), (-.15 + x * .32, c + y * .32, .085)], .028, IRON, 5)
    with p.moved((-.15, c, 0)):
        p.turn([(.10, .26, .7), (.27, .30, .9), (.29, .36, 1.4), (.27, .40, .9), (.32, .55, 1), (.33, .70, 1.1), (.28, .88, 1), (.27, .92, .8), (.40, .95, 1.4), (.41, .985, 1.6), (.39, 1.0, 1.3), (0, 1.0, 1.0)], IRON * 1.25, 13)
        with p.wall((0, -.315, 0)):
            p.sweep(arch(.26, .24, 0, .52, 5, .06), [(0, -.02), (0, .02, 1.3), (-.02, .03, 1.5)], IRON * 1.4, cap=.9); p.mat = 'glow-fire'
            for k in range(4): quad(p, -.09, .09, .55 + k * .038, .565 + k * .038, .032, STONE, False)
            p.matte(); p.pipe([(.10, .62, .03), (.15, .62, .07), (.13, .56, .08)], .010, STEEL, 4)
        with p.moved((0, .12, 0)): p.pipe([(0, 0, 1.0), (0, 0, 2.55), (0, .12, 2.75), (0, .46, 2.82)], .085, IRON * 1.2, 7); p.turn([(.085, 1.5, .8), (.105, 1.51, 1.4), (.105, 1.56, 1.2), (.085, 1.57, .8)], IRON * 1.5, 9)
        for x, y, r, tone in ((-.20, -.14, .105, COPPER), (.13, -.22, .085, IRON * 1.7), (.20, .06, .095, COPPER * .9)):  # glue pots, one inside the other
            with p.moved((x, y, 1.0)):
                p.turn([(r * .9, 0, .7), (r, .10, 1.1), (r * 1.1, .115, 1.6), (r * .8, .115, 1.0), (r * .8, .15, 1.2), (r * .86, .16, 1.5), (r * .72, .16, 1), (r * .7, .13, .5)], tone, 10); p.face(disc(r * .71, 10, 0, 0, .135), GLUE, False)
                p.pipe([(-r, 0, .11), (-r * .8, 0, .24), (r * .8, 0, .24), (r, 0, .11)], .006, IRON * 1.8, 3); p.pipe([(0, 0, .12), (.05, .03, .32)], .009, RAW, 4)
        p.pipe([(-.20, -.23, 1.10), (-.21, -.262, 1.04), (-.205, -.40, .98), (-.20, -.42, .86)], lambda t: .012 - .006 * t, GLUE * 1.1, 4)   # run over
    with p.moved((.80, -.45, 0)):  # coal scuttle and off-cuts for burning
        p.turn([(.12, 0, .7), (.19, .26, 1.1), (.20, .28, 1.5), (.17, .27, .8), (.10, .16, .4), (0, .16, .4)], IRON * 1.4, 10); p.pipe([(-.19, 0, .27), (-.15, 0, .42), (.15, 0, .42), (.19, 0, .27)], .008, STEEL, 3)
        for k in range(6): p.pipe([(.06 * math.cos(k * 2.1), .06 * math.sin(k * 2.1), .15), (.14 * math.cos(k * 2.1), .14 * math.sin(k * 2.1), .38 + .03 * (k % 3))], .022, PINE * rng.uniform(.6, 1.1), 4)
    p.pipe([(-.78, -.12, .10), (-.80, -.06, 1.05)], .012, IRON * 1.6, 5)
    return p.done(.35, .28, [((-.15, c - .55, .62), np.array([1.6, .6, .2]), .8, .9)], .7)


def rack(name='rack'):
    """Turned chair legs and banisters by the dozen, all alike. 2.8 x 0.7 x 2.35."""
    rng.seed(51); noise.seed_set(51); p = Bit(name)
    for x in (-1.37, 0, 1.37):
        for y in (-.64, -.05): p.box((.07, .07, 2.35), (x, y, 1.175), OAK * rng.uniform(.8, 1.1), 'D')
    for z in (.16, 1.18, 1.72, 2.24): p.box((2.78, .05, .07), (0, -.66, z), OAK * rng.uniform(.9, 1.2), 'LR'); p.face([(-1.37, -.64, z - .02), (1.37, -.64, z - .02), (1.37, -.03, z - .02), (-1.37, -.03, z - .02)], PINE * .5)
    quad_back = [(-1.37, -.03, .1), (1.37, -.03, .1), (1.37, -.03, 2.3), (-1.37, -.03, 2.3)]; p.face(quad_back, OAK * .35)
    for k in range(22):  # banisters standing in the lower row
        x = -1.27 + k * .121
        if k in (6, 11, 15): continue
        turned(p, [BALUSTER[i] for i in (0, 2, 3, 4, 6, 7, 8, 9, 10)], (x + rng.uniform(-.01, .01), -.50 + rng.uniform(-.03, .03) + .09 * (k % 2), .17), (rng.uniform(-7, -3), rng.uniform(-2, 2), rng.uniform(0, 90)), RAW * rng.uniform(.55, 1.0), 1.12, 4)
    for z, n, r in ((1.19, 13, .036), (1.73, 11, .042)):  # legs lying with their feet to the front
        for side in (-1, 1):
            up, count = 0, 6
            while count > 2 and up < 4:
                for i in range(count):
                    if rng.random() < .19: continue
                    x, h = side * .69 + (i - (count - 1) / 2) * .195, z + .05 + up * .078; t = RAW * rng.uniform(.5, 1.05) if rng.random() < .8 else WALNUT * rng.uniform(.8, 1.2)
                    with p.moved((x, -.60 + rng.uniform(-.04, .03), h), (-90, 0, 0)): p.turn([(0, -.03, 1.3), (.026, -.012, 1.3), (.017, .03, .7), (.038, .14, 1.1), (.040, .5, .5)], t, 5)
                up += 1; count -= 1 if up % 2 else 2
    for k in range(5): p.box((.09, .5, .05), (-1.1 + k * .5 + rng.uniform(-.1, .1), -.35, 2.28), RAW * rng.uniform(.5, .8), 'D')
    return p.done(.3, .25, dirt=.6)


def leaf(p, w, h, tone, kind):
    """An unfinished door in wall coordinates: x centred, y from 0, its face at z = .045."""
    F = .045; s, rail = .13, .20
    outer = rect(w, h, 0, h / 2)
    for a, b, c, d in ((-w / 2, -w / 2 + s, 0, h), (w / 2 - s, w / 2, 0, h), (-s * .55, s * .55, rail, h - .13), (-w / 2 + s, w / 2 - s, 0, rail), (-w / 2 + s, w / 2 - s, h - .13, h), (-w / 2 + s, -s * .55, .86, 1.06), (s * .55, w / 2 - s, .86, 1.06)):
        t = tone * rng.uniform(.88, 1.12); quad(p, a, b, c, d, F, t)
    for i in range(4): (a, b), (c, d) = outer[i], outer[(i + 1) % 4]; p.face([(a, b, 0), (c, d, 0), (c, d, F), (a, b, F)], tone * .75)
    pw = w / 2 - s - s * .55; cx = s * .55 + pw / 2
    for sx in (-1, 1):
        for y0, y1 in ((rail, .86), (1.06, h - .13)):
            hole = rect(pw, y1 - y0, sx * cx, (y0 + y1) / 2)
            if kind == 'frame':  # panels not made yet
                p.sweep(hole, [(0, F, .9), (0, 0, .6)], tone); continue
            p.sweep(hole, [(0, F), (-.008, F + .008, 1.5), (-.024, .012, .7), (-.034, .012, .6), (-.075, .034, 1.35)], tone, cap=1.08)
            if kind == 'fine' and y0 < .5: ring = [(sx * cx + .07 * math.cos(a), (y0 + y1) / 2 + .11 * math.sin(a)) for a in (k / 12 * math.tau for k in range(12))]; p.sweep(ring, [(0, .034), (-.012, .046, 1.5)], tone * .8, cap=.8)


def doors(name, seed):
    """Six doors without handles, leaning on each other like a pack of cards. 2.5 wide."""
    rng.seed(seed); noise.seed_set(seed); p = Bit(name); foot = -.36
    looks = [('fine', RAW * .95, 2.42), ('frame', RAW * .8, 2.42), ('plain', WALNUT * 1.1, 2.42), ('frame', PINE * .9, 2.5), ('plain', RAW * .7, 2.42)]
    if seed % 2: looks = [looks[1], looks[2], looks[0], looks[4], looks[3]]
    for k, (kind, tone, h) in enumerate(looks):
        y = foot - .085 * (4 - k); x = (-.52 + .24 * k if seed % 2 else .55 - .27 * k) + rng.uniform(-.04, .04); lean = math.degrees(math.asin(min(1, (abs(y) - .06) / h)))
        with p.moved((x, y, .016), (0, 0, 0)), p.moved(rot=(-lean, 0, 0)), p.wall(): leaf(p, 1.12, h, tone, kind)
    p.box((2.3, .06, .05), (0, foot - .085 * 4 - .09, .025), OAK * .9, 'D')
    for x, h, t in ((-1.15, 2.9, RAW), (1.13, 3.2, PINE)): p.pipe([(x, -.36, .012), (x + .03, -.06, h)], .028, t * .8, 4)
    return p.done(.35, .25, dirt=.5)


def lumber():
    """Boards, mouldings and a length of handrail standing against the wall. 2.0 x 0.55."""
    rng.seed(57); noise.seed_set(57); p = Bit('lumber')
    for k in range(9):
        x, h, w = -.85 + k * .2 + rng.uniform(-.04, .04), rng.uniform(2.6, 3.9), rng.uniform(.12, .22); lean = math.degrees(math.asin((.46 - .05 * (k % 3) - .05) / h))
        with p.moved((x, -.46 + .05 * (k % 3), .012), (-lean, 0, 0)), p.moved(rot=(0, rng.uniform(-2.5, 2.5), 0)): p.box((w, .028, h), (0, 0, h / 2), (RAW if k % 3 else WALNUT) * rng.uniform(.55, 1.0), 'D')
    for k in range(3):
        with p.moved((-.6 + .55 * k, -.53, .012), (-8.5, 0, 0)): p.sweep([(-.05, .02), (-.03, -.02), (0, -.035), (.03, -.02), (.05, .02)], [(0, 0, 1), (0, 3.2 - .3 * k, 1.1)], RAW * .9, cap=1.3)
    return p.done(.3, .28, dirt=.55)


def damask(p, w, y0, y1, z, tone, mark):
    """The wallpaper of the halls upstairs: rows of keyhole shields."""
    quad(p, -w / 2, w / 2, y0, y1, z, tone, True); y, row = y0 + .16, 0
    while y < y1 - .12:
        for x in ((-w / 4, w / 4) if row % 2 == 0 else (0,)):
            p.face([(x + a * .9, y + b * .9, z + .002) for a, b in ((0, -.10), (.05, -.05), (.065, .03), (.03, .07), (0, .11), (-.03, .07), (-.065, .03), (-.05, -.05))], mark, False)
            p.face([(x + a, y + b, z + .003) for a, b in ((-.014, -.045), (.014, -.045), (.008, .005), (.018, .025), (0, .045), (-.018, .025), (-.008, .005))], tone * .7, False)
        y += .20; row += 1


PAPERS = [rgb('#6e1f24'), rgb('#7a5a34'), rgb('#2f4a3a'), rgb('#8a7a58'), rgb('#4a2a34')]


def papers():
    """Wallpaper by the roll. 2.6 x 0.6 x 2.4."""
    rng.seed(61); noise.seed_set(61); p = Bit('papers')
    for x in (-1.28, 1.28): p.box((.05, .56, 2.4), (x, -.28, 1.2), OAK, 'D')
    for z in (.14, .70, 1.26, 1.82, 2.38): p.box((2.52, .56, .035), (0, -.28, z), OAK * rng.uniform(.9, 1.15), 'LRB')
    p.face([(-1.28, -.01, .1), (1.28, -.01, .1), (1.28, -.01, 2.38), (-1.28, -.01, 2.38)], OAK * .4)
    for z in (.16, .72, 1.28, 1.84):
        x = -1.20
        while x < 1.12:
            r = rng.uniform(.062, .092)
            if rng.random() < .20: x += .2; continue
            for up in ((0, 1) if rng.random() < .42 else (0,)):
                t = PAPERS[rng.randrange(5)] * rng.uniform(.8, 1.25); y = -.57 + rng.uniform(-.03, .05)
                with p.moved((x + r, y, z + r + up * r * 1.9), (-90, 0, 0)): p.turn([(0, .02, .1), (r * .36, 0, 1.6), (r, 0, 1.25), (r, .5, .7)], t, 7)
            x += 2 * r + .012
    for x, low, t, m in ((-.78, .92, PAPERS[0], GOLD * .55), (.55, 1.32, PAPERS[2], GOLD * .5)):  # lengths that have come undone
        with p.wall((x, -.60, 0)): damask(p, .50, low, 1.93, 0, t * 1.1, m)
        with p.moved((x - .25, -.585, 1.93), (0, 90, 0)): p.turn([(0, 0, 1.4), (.06, 0, 1.3), (.06, .5, 1.1), (0, .5, 1.4)], t, 9)
        with p.moved((x - .25, -.575, low - .01), (0, 90, 0)): p.turn([(0, 0, 1.4), (.028, 0, 1.3), (.028, .5, .9), (0, .5, 1.4)], t, 7)
    return p.done(.3, .25, dirt=.45)


PLATE = [(-.075, -.03), (-.06, -.045), (.06, -.045), (.075, -.03), (.075, .03), (.06, .045), (-.06, .045), (-.075, .03)]


def blank(p, x, y, z, turn, s=1.0, tone=GOLD):
    """A number plate that has no number."""
    with p.moved((x, y, z), (0, 0, turn)):
        i = p.add([(a * s, b * s, 0) for a, b in PLATE] + [(a * s * .93, b * s * .89, .008 * s) for a, b in PLATE], [tone * .8] * 8 + [tone * 1.5] * 8, False)
        for k in range(8): p.tie((i + k, i + (k + 1) % 8, i + 8 + (k + 1) % 8, i + 8 + k))
        p.tie(range(i + 8, i + 16))


def plates():
    """The engraver's bench: tray upon tray of brass plates, all of them blank. 2.7 x 0.85."""
    rng.seed(71); noise.seed_set(71); p = Bit('plates'); z = .84
    for k in range(3): p.box((2.7, .275, .07), (0, -.14 - k * .28, z - .035), OAK * rng.uniform(.9, 1.2), '')
    for x in (-1.2, 1.2):
        for y in (-.12, -.74): p.box((.10, .10, .77), (x, y, .385), OAK * .8, 'TD')
    p.box((2.3, .05, .14), (0, -.74, .69), OAK * .8, 'LRT'); p.box((2.3, .60, .03), (0, -.43, .22), PINE * .55, 'LR')
    for k, (x, y, turn, zz) in enumerate(((-.95, -.36, 3, z), (-.28, -.40, -4, z), (-.62, -.40, 9, z + .06), (.75, -.30, 2, z))):
        with p.moved((x, y, zz), (0, 0, turn)):
            p.box((.60, .44, .012), (0, 0, .006), PINE * .6, 'D')
            for s in (-1, 1): p.box((.60, .014, .05), (0, s * .22, .03), PINE, 'D'); p.box((.014, .44, .05), (s * .30, 0, .03), PINE, 'D')
            if k == 1: continue
            p.metal()
            for i in range(3):
                for j in range(4):
                    if rng.random() < .78: blank(p, -.195 + i * .195, -.155 + j * .103, .014, rng.uniform(-3, 3), 1, GOLD * rng.uniform(.75, 1.15))
            p.matte()
    p.metal(); [blank(p, .30 + .02 * (k % 2), -.62 + .01 * k, z + .010 * k, rng.uniform(-14, 14), 1, GOLD * rng.uniform(.8, 1.1)) for k in range(5)]; blank(p, .72, -.66, z + .045, 8, 1.35, GOLD * 1.2); p.matte()
    p.box((.30, .20, .045), (.72, -.66, z + .022), WALNUT, 'D'); [chisel(p, 1.02 + .05 * k, -.64, z, 82 + 5 * k, WALNUT * 1.3) for k in range(4)]
    with p.moved((1.18, -.16, z)):  # the polishing wheel
        p.box((.16, .22, .10), (0, 0, .05), IRON * 1.4, 'D'); p.box((.05, .05, .16), (0, 0, .16), IRON * 1.5)
        with p.moved((-.03, 0, .24), (0, -90, 0)): p.turn([(0, -.10, 1), (.02, -.10, 1), (.02, .02, 1), (.12, .02, .8), (.13, .04, 1.2), (.12, .06, 1.1), (0, .065, 1)], LINEN * .8, 12)
    for k in range(3): p.box((.62, .46, .05), (-.6 + k * .66, -.42, .262), PINE * rng.uniform(.5, .8), 'D')
    with p.wall((0, -.012, 0)):  # a board of finished ones, waiting for somebody to number them
        p.box((2.2, .82, .024), (0, 1.62, .0), OAK * .8, 'B')
        for j in range(4):
            for i in range(8):
                if (i, j) in ((5, 1), (2, 3)): continue
                p.metal(); blank(p, -.945 + i * .27, 1.33 + j * .19, .012, 0 if (i, j) != (3, 2) else 24, 1.1, GOLD * rng.uniform(.75, 1.1)); p.matte()
    return p.done(.3, .28, dirt=.45)


def toolboard():
    """Saws, squares, braces and templates on a board on the wall. Origin on the wall, 2.6 wide, from 1.25 to 2.75."""
    rng.seed(81); noise.seed_set(81); p = Bit('toolboard')
    with p.wall():
        for k in range(5): p.box((2.6, .29, .022), (0, 1.40 + k * .30, .011), OAK * rng.uniform(.75, 1.05), 'B')
        for x, y, long, turn in ((-.80, 2.45, .62, 0), (-.72, 2.12, .54, 3), (-.84, 1.80, .46, -2)):  # hand saws
            with p.moved((x, y, .026), (0, 0, turn)):
                p.plate([(-long / 2, -.035), (long / 2, -.075), (long / 2, .075), (-long / 2, .025)], .005, STEEL * rng.uniform(.8, 1.2)); p.plate([(long / 2 - .02, -.085), (long / 2 + .07, -.10), (long / 2 + .13, -.05), (long / 2 + .09, .0), (long / 2 + .13, .06), (long / 2 + .05, .09), (long / 2 - .02, .08)], .02, WALNUT * 1.1)
        for x, s in ((.05, 1.0), (.30, .8)): p.plate([(x - .015, 2.65), (x - .015, 2.65 - .5 * s), (x + .015, 2.65 - .5 * s), (x + .015, 2.65)], .008, STEEL); p.box((.24 * s, .045, .02), (x + .10 * s, 2.62, .034), WALNUT * 1.2, 'B')
        for k in range(9): x = .55 + k * .075; h = .20 + .02 * k; p.box((.016, h, .006), (x, 2.42 - h / 2, .034), STEEL, 'B'); p.pipe([(x, 2.42, .036), (x, 2.55, .036)], lambda t: .012 + .005 * math.sin(PI * t), RAW * rng.uniform(.8, 1.1), 5)
        p.box((.80, .05, .05), (.86, 2.425, .045), OAK * 1.3, 'B')
        for k in range(2): p.pipe([(.62 + k * .35, 2.08, .04), (.62 + k * .35, 1.98, .04), (.72 + k * .35, 1.93, .06), (.72 + k * .35, 1.80, .06), (.62 + k * .35, 1.75, .04), (.62 + k * .35, 1.62, .04)], .012, IRON * 1.9, 5); p.turn if False else None
        p.pipe([(-.10 + .16 * math.cos(a), 1.85 + .16 * math.sin(a), .035) for a in (k / 10 * math.tau for k in range(11))], .012, IRON * 1.6, 4)
        p.plate([(-1.2, 1.36), (-.55, 1.36), (-.50, 1.44), (-.62, 1.52), (-.80, 1.46), (-1.0, 1.58), (-1.14, 1.50)], .03, RAW * .75)  # the template of a chair's back
        for x, y, h, w in ((-.22, 1.42, .09, .30), (.92, 1.42, .09, .34)): p.pipe([(x - w / 2, y, .032), (x + w / 2, y, .032)], .02, RAW * .8, 4); p.box((.10, .11, .09), (x + w / 2, y, .05), OAK * 1.3, 'B')
        # Where a tool used to hang there is only its painted outline: a hand.
        o = [(.24, 1.66), (.20, 1.80), (.12, 1.88), (.15, 1.90), (.215, 1.85), (.22, 1.98), (.245, 1.98), (.25, 1.87), (.258, 2.01), (.283, 2.01), (.285, 1.87), (.30, 1.99), (.325, 1.985), (.32, 1.86), (.345, 1.94), (.365, 1.93), (.35, 1.80), (.34, 1.66)]
        p.face([(x + .01, y, .0235) for x, y in o][::-1] if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1])) < 0 else [(x + .01, y, .0235) for x, y in o], BLACK * 1.4, False)
    return p.done(.2, .35, dirt=.5)


# ---------------------------------------------------------------- the sewing corner
def folds(p, x0, x1, top, hem, y, tone, seed, waves=9, nx=60, ny=5, amp=.07, gather=1.0):
    """A heavy curtain seen from the front, at y toward the room."""
    k = random.Random(seed); ph = [k.uniform(0, 6.28) for _ in range(4)]; first = None
    for j in range(ny + 1):
        t = j / ny; pts, cols = [], []
        for i in range(nx + 1):
            u = i / nx; f = math.sin(math.tau * waves * u + ph[0] + .8 * math.sin(5 * u + ph[1])) + .35 * math.sin(math.tau * waves * .37 * u + ph[2])
            pts.append((x0 + (x1 - x0) * u + .02 * math.sin(3 * t + ph[3]), y - amp * (.55 + .6 * t) * f, top + (hem - top) * t + .012 * f * t)); cols.append(tone * (.80 + .42 * f) * (1 - .25 * t))
        i0 = p.add(pts, [np.clip(c, tone * .18, None) for c in cols]); first = i0 if first is None else first
        if j:
            for i in range(nx): a, b = i0 - nx - 1 + i, i0 + i; p.tie((b, b + 1, a + 1, a))


def curtain():
    """New curtains for the hotel on a rail along the end wall, 3.4 wide."""
    p = Bit('curtain'); noise.seed_set(5); folds(p, -1.70, 1.70, 3.52, .05, -.20, CLOTH * 1.05, 4, 11, 66, 4, .065)
    p.metal(); p.pipe([(-1.78, -.20, 3.60), (1.78, -.20, 3.60)], .024, GOLD * .8, 7)
    for s in (-1, 1): p.pipe([(s * 1.45, -.20, 3.60), (s * 1.45, 0, 3.60)], .016, GOLD * .7, 4)
    for k in range(12): x = -1.62 + k * .295; p.pipe([(x + .034 * math.sin(a), -.20, 3.592 + .040 * math.cos(a)) for a in (q / 6 * math.tau for q in range(7))], .006, GOLD * .9, 3)
    p.matte(); return p.done(.25, .32, dirt=.25)


def sewing():
    """A treadle sewing machine with a red curtain under its needle, the cutting table and the bolts of cloth above. 3.6 x 0.85."""
    rng.seed(91); noise.seed_set(91); p = Bit('sewing'); z = .78
    p.box((1.15, .52, .045), (-1.15, -.36, z - .022), WALNUT * 1.1)  # machine table on iron legs
    for s in (-1, 1):
        x = -1.15 + s * .48; p.pipe([(x, -.12, z - .05), (x, -.30, .45), (x, -.10, .03)], .016, IRON * 1.5, 4); p.pipe([(x, -.60, z - .05), (x, -.42, .45), (x, -.62, .03)], .016, IRON * 1.5, 4)
        p.pipe([(x, -.08, .03), (x, -.64, .03)], .018, IRON * 1.4, 4); p.pipe([(x, -.36 + .10 * math.cos(a), .45 + .10 * math.sin(a)) for a in (k / 8 * math.tau for k in range(9))], .009, IRON * 1.5, 3)
    p.box((.94, .02, .04), (-1.15, -.36, .20), IRON * 1.3); p.box((.40, .24, .018), (-1.15, -.42, .10), IRON * 1.5)
    with p.moved((-.60, -.36, .42), (0, 90, 0)): ring = [(.19 * math.cos(a), .19 * math.sin(a), 0) for a in (k / 14 * math.tau for k in range(14))]; p.pipe(ring + ring[:2], .013, IRON * 1.6, 4); [p.pipe([(0, 0, 0), (.18 * math.cos(a), .18 * math.sin(a), 0)], .008, IRON * 1.6, 3) for a in (0, 1.57, 3.14, 4.71)]
    p.box((.42, .19, .035), (-1.12, -.36, z + .018), BLACK * 2)  # the machine itself
    p.pipe(curve([(-.95, -.36, z + .03), (-.94, -.36, z + .20), (-1.02, -.36, z + .275), (-1.22, -.36, z + .265), (-1.30, -.36, z + .22)], 3), lambda t: .046 - .012 * t, BLACK * 2.2, 7)
    p.box((.055, .06, .19), (-1.30, -.36, z + .19), BLACK * 2.2); p.pipe([(-1.30, -.36, z + .10), (-1.30, -.36, z + .02)], .005, STEEL, 3); p.metal()
    with p.moved((-.885, -.36, z + .215), (0, 90, 0)): p.turn([(0, -.01), (.07, -.01, 1), (.08, .01, 1.4), (.07, .03, 1.2), (0, .025, 1)], GOLD * .8, 12)
    p.box((.16, .002, .03), (-1.12, -.399, z + .272), GOLD, ''); p.matte()
    # the curtain: over the table, under the needle, down to the floor and away
    rows, w = [], .36
    path = [(-1.42, -.33, z + .30), (-1.40, -.38, z + .04), (-1.36, -.55, z + .02), (-1.40, -.70, z - .06), (-1.44, -.76, .42), (-1.46, -.80, .08), (-1.40, -1.0, .035), (-1.25, -1.25, .03)]
    path = [(-1.36, -.12, z + .012), (-1.33, -.36, z + .045), (-1.34, -.56, z + .03), (-1.38, -.68, z - .03), (-1.40, -.72, .45), (-1.40, -.76, .12), (-1.36, -.92, .045), (-1.26, -1.14, .03)]
    for j, (x, y, h) in enumerate(path):
        n = 9; i0 = p.add([(x + (i / (n - 1) - .5) * w * (1 + .10 * j), y - (.028 * math.sin(i * 2.1 + j * .6) if 3 <= j <= 5 else 0), h + (.018 * abs(math.sin(i * 2.1 + j * .5)) if j not in (3, 4, 5) else 0)) for i in range(n)], [CLOTH * (.75 + .5 * abs(math.sin(i * 2.1 + j * .5))) for i in range(n)])
        if j:
            for i in range(n - 1): a, b = i0 - n + i, i0 + i; p.tie((b, b + 1, a + 1, a))
    # cutting table
    for k in range(3): p.box((2.1, .265, .05), (.72, -.16 - k * .27, z - .025), PINE * rng.uniform(.75, 1.0))
    for x in (-.22, 1.66):
        for y in (-.10, -.74): p.box((.075, .075, .73), (x, y, .365), PINE * .7, 'TD')
    p.box((1.9, .56, .03), (.72, -.42, .2), PINE * .55, 'LR')
    p.box((1.05, .60, .008), (.65, -.45, z + .004), CLOTH * .8, 'D'); p.face([(.25 + a, -.70 + b, z + .0095) for a, b in ((0, 0), (.42, 0), (.48, .20), (.40, .44), (.24, .40), (.10, .44), (-.02, .22))], LINEN * .85, False)  # a paper pattern
    p.pipe([(.98, -.56, z + .018), (1.10, -.50, z + .02), (1.24, -.44, z + .018)], .008, STEEL, 4); p.pipe([(.98, -.49, z + .024), (1.10, -.50, z + .024), (1.24, -.53, z + .02)], .008, STEEL, 4)
    for c in ((.94, -.58), (.94, -.47)): p.pipe([(c[0] + .035 * math.cos(a), c[1] + .025 * math.sin(a), z + .02) for a in (k / 7 * math.tau for k in range(8))], .007, IRON * 1.6, 3)
    for k in range(5): x = 1.42 + .075 * (k % 3); p.box((0, 0, 0), (0, 0, 0), LINEN) if False else None; turned(p, [(.022, 0, .8), (.022, .008, 1.3), (.013, .010, .8), (.018, .03, 1), (.013, .052, 1), (.022, .054, 1.2), (.022, .062, 1.3)], (x, -.30 - .10 * (k // 3), z), (0, 0, 0), (RED, GOLD, LINEN, NIGHT * 2, RED)[k], 1, 7)
    for x, y, h, t in ((.05, -.3, .235, RED * .7), (.45, -.45, .235, LINEN * .7), (.95, -.4, .235, NIGHT * 1.5)): blob(p, (x + .1, y, h + .10), (.24, .22, .10), t, 9, 4, .08, 3)
    # bolts of cloth on two shelves
    for h in (1.62, 2.18):
        p.box((3.3, .42, .035), (.05, -.21, h), OAK * 1.1, 'B'); [p.box((.04, .34, .16), (x, -.19, h - .09), OAK, 'BT') for x in (-1.4, .05, 1.5)]
        x = -1.50
        while x < 1.45:
            r = rng.uniform(.065, .10)
            if rng.random() < .18: x += .22; continue
            for up in ((0, 1) if rng.random() < .28 else (0,)):
                t = rng.choice([RED, WINE * 1.2, CLOTH, NIGHT * 1.6, LINEN * .85, RED * .75, rgb('#33463c')]) * rng.uniform(.8, 1.15)
                with p.moved((x + r, -.44 + rng.uniform(-.02, .04), h + .018 + r + up * 1.85 * r), (-90, 0, 0)): p.turn([(0, .01, .3), (r * .30, -.004, 1.4), (r, 0, 1.2), (r, .4, .8)], t, 7)
            x += 2 * r + .015
    return p.done(.3, .25, dirt=.35)


# ---------------------------------------------------------------- in the lane: everything here stays below 0.3 m
def doorbed():
    """A pair of tall doors for the hotel lies on low blocks, glued and clamped. 2.1 x 3.3 x 0.29."""
    rng.seed(101); noise.seed_set(101); p = Bit('doorbed')
    for y in (-1.3, 0, 1.3): p.box((2.14, .14, .13), (0, y, .075), OAK * rng.uniform(.7, 1.0), 'D')
    for s in (-1, 1):
        with p.moved((s * .50, -1.55, .14)):
            leaf(p, .96, 3.1, (WALNUT * 1.25 if s < 0 else RAW * .92), 'fine' if s < 0 else 'plain'); quad(p, -.48, .48, 0, 3.1, .001, BLACK, False)
            if s < 0:  # its brass is already on
                p.metal(); p.sweep([(.415 + .03 * math.cos(a), 1.10 + .10 * math.sin(a)) for a in (k / 10 * math.tau for k in range(10))], [(0, .045), (-.006, .053, 1.4)], GOLD, cap=.9)
                with p.moved((.415, 1.14, .05)): p.turn([(.013, 0), (.013, .03, .8), (.028, .045, 1.3), (.022, .062, 1.5), (0, .066, 1.5)], GOLD, 8)
                p.matte()
    for y in (-.85, .75):  # sash clamps across both
        p.box((2.10, .035, .05), (0, y, .215), IRON * 1.6); p.box((.05, .09, .10), (-1.02, y, .235), IRON * 1.3); p.box((.05, .09, .10), (1.00, y, .235), IRON * 1.3); p.pipe([(1.02, y, .24), (1.10, y, .24)], .014, STEEL, 5); p.pipe([(1.085, y - .07, .24), (1.085, y + .07, .24)], .007, STEEL, 4)
    with p.moved((.45, 1.25, .186)): p.turn([(.055, 0, .7), (.062, .06, 1.1), (.066, .066, 1.5), (.05, .064, 1)], COPPER, 9); p.face(disc(.05, 9, 0, 0, .058), GLUE, False); p.pipe([(-.02, 0, .06), (-.17, .10, .068)], .008, RAW, 4)
    for x, y in ((.2, .4), (.72, -.3), (.35, -.2), (-.62, .35)): curl(p, x, y, .186, .024, .04, 1.4, x * 700, SHAVE, 6)
    return p.done(.25, .3, dirt=.45)


def crates():
    """Two flat packing crates of a man's length: one nailed shut, one open, its straw pressed into a shape. 2.0 x 2.3 x 0.29."""
    rng.seed(111); noise.seed_set(111); p = Bit('crates')
    def box_(x, turn, lid):
        with p.moved((x, 0, .012), (0, 0, turn)):
            for s in (-1, 1):
                for k in range(2): z = .07 + k * .132; t = PINE * rng.uniform(.65, .95); p.box((.022, 2.16, .125), (s * .42, 0, z), t, 'D'); p.box((.82, .022, .125), (0, s * 1.07, z), t * .9, 'D')
                for y in (-1.02, 0, 1.02): p.box((.022, .09, .262), (s * .44, y, .133), PINE * .8, 'D')
            if lid:
                for k in range(8): p.box((.86, .255, .018), (0, -.95 + k * .271, .262), PINE * rng.uniform(.6, 1.0), 'D')
                for y in (-.9, .9): p.box((.09, .012, .004), (0, y, .2735), IRON, 'D'); rivets(p, [(-.36, y, .271), (.36, y, .271)], .010, IRON * 1.6)
                return
            nx, ny = 10, 24  # straw, with the hollow of a head, shoulders, arms and legs
            def deep(u, v):
                d = 9
                def cap(ax, ay, bx, by, r):
                    nonlocal d
                    t = min(1, max(0, ((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / max(1e-6, (bx - ax) ** 2 + (by - ay) ** 2))); d = min(d, math.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)) - r)
                cap(0, .84, 0, .78, .10); cap(0, .55, 0, .10, .15); cap(-.12, .55, .12, .55, .10); [cap(s_ * .22, .50, s_ * .27, -.12, .045) for s_ in (-1, 1)]; [cap(s_ * .08, .0, s_ * .09, -.85, .070) for s_ in (-1, 1)]
                return min(1, max(0, .5 - d / .07))
            rows = []
            for j in range(ny + 1):
                v = -1.05 + 2.1 * j / ny; line = [(-.405 + .81 * i / nx) for i in range(nx + 1)]
                rows.append(p.add([(u, v, .205 - .13 * deep(u, v) + rng.uniform(-.012, .012)) for u in line], [SHAVE * (.85 - .62 * deep(u, v)) * rng.uniform(.75, 1.15) for u in line]))
            for a, b in zip(rows, rows[1:]):
                for i in range(nx): p.tie((a + i, a + i + 1, b + i + 1, b + i))
            for _ in range(9):
                u, v = rng.uniform(-.38, .38), rng.uniform(-1.0, 1.0); a = rng.uniform(0, PI); q = .10
                if deep(u, v) < .2: p.pipe([(u - q * math.cos(a), v - q * math.sin(a), .20), (u, v, .235), (min(.42, u + q * math.cos(a)), v + q * math.sin(a), .20)], .005, SHAVE * rng.uniform(.9, 1.3), 3)
    box_(-.50, 2, False); box_(.50, -1.5, True)
    return p.done(.2, .3, dirt=.35)


# ---------------------------------------------------------------- the hoist
HOOK, HANG = 4.10, (3.35, 17.95)


def chandelier():
    """Half a chandelier, hanging: five arms are fitted, where the other five belong there are only holes. Origin at the hook."""
    rng.seed(121); noise.seed_set(121); p = Bit('chandelier_mesh').metal(); G = GOLD * .85; low = -2.05
    for k in range(9):  # chain
        with p.moved((0, 0, -.06 - k * .105), (0, 0, 90 * (k % 2))): p.pipe([(.024 * math.cos(a), 0, .062 * math.sin(a)) for a in (q / 5 * math.tau for q in range(6))], .008, IRON * 2, 3)
    p.turn([(0, low - .16, 1), (.03, low - .12, 1.4), (.012, low - .07, .8), (.07, low - .02, 1.2), (.13, low + .06, 1.4), (.14, low + .10, 1), (.06, low + .18, .8), (.045, low + .30, 1), (.085, low + .42, 1.3), (.085, low + .48, 1.1), (.035, low + .58, .8), (.055, low + .75, 1.2), (.03, low + .92, .8), (.06, low + 1.0, 1.4), (.012, low + 1.08, 1)], G, 12)
    for k in range(10):
        a = math.radians(-72 + 36 * k); c, s = math.cos(a), math.sin(a); out = lambda r, z: (r * c, r * s, low + z)
        if k > 4:
            with p.moved(out(.128, .08), (0, 90, math.degrees(a))): p.turn([(.030, -.01, 1.3), (.030, .012, 1.4), (.018, .012, .15), (0, .010, .1)], G, 7)
            continue
        p.pipe(curve([out(.12, .08), out(.42, -.10), out(.80, -.02), out(1.02, .16), out(.90, .30), out(.80, .22)], 2), lambda t: .024 - .010 * t, G, 5)
        p.pipe(curve([out(.06, .46), out(.34, .52), out(.56, .32), out(.62, .06)], 2), lambda t: .015 - .006 * t, G * .9, 3)
        with p.moved(out(1.0, .17)):
            p.turn([(.016, -.01), (.085, .03, 1.2), (.092, .045, 1.5), (.03, .035, .8), (.03, .06, 1)], G * 1.1, 9); p.matte(); p.turn([(.021, .05, .8), (.021, .19, 1.2), (0, .19, 1)], LINEN * 1.1, 7)
            if k != 1: p.mat = 'glow-lamp'; p.turn([(0, .20), (.013, .225), (.016, .25), (.006, .30), (0, .335)], STONE, 6)
            p.metal()
        for j in range(4): q = out(.32 + .19 * j, -.16 + .035 * abs(j - 1)); p.pipe([(q[0], q[1], q[2] + .03), q, (q[0], q[1], q[2] - .06), (q[0], q[1], q[2] - .085)], lambda t: .002 + .013 * math.sin(PI * min(1, t * 1.1)) if t < .99 else .001, rgb('#b9c0bd'), 3)
    return p.done(.25, .4, [((.6, 0, low + .5), WARM, .7, 1.2)], .3)


def hoist():
    """Tackle under a trap in the ceiling, the rope, its winch, and a low deck with the rest of the chandelier laid out. Origin under the hook."""
    rng.seed(131); noise.seed_set(131); p = Bit('hoist')
    for k in range(9): p.box((2.98, .315, .05), (0, -1.33 + k * .3325, .20), PINE * rng.uniform(.5, .8), 'D')
    for x in (-1.35, 0, 1.35): p.box((.12, 2.96, .165), (x, 0, .0925), OAK * .8, 'TD')
    for s in (-1, 1): p.box((2.9, .10, .13), (0, s * 1.40, .09), OAK * .7, 'TD')
    p.sweep(rect(1.5, 1.5, 0, 0), [(0, .2255, .9), (-.02, .232, 1.1)], LINEN * .75, cap=.95)  # a cloth for the pieces
    p.metal()
    for k in range(3):  # arms waiting to be fitted
        with p.moved((-.45 + .32 * k, -.25 + .12 * k, .255), (0, 0, 18 + 9 * k)): p.pipe(curve([(0, 0, 0), (.12, .30, 0), (.02, .62, 0), (-.16, .70, 0), (-.18, .56, 0)], 3), lambda t: .024 - .010 * t, GOLD * .9, 5)
    p.matte()
    for k in range(15): x, y = rng.uniform(-.65, .1), rng.uniform(-.68, -.36); blob(p, (.02 + x, y, .245), (.014, .03, .012), rgb('#b9c0bd') * rng.uniform(.6, 1.2), 4, 2, 0, k + 1)
    for s in (-1, 1): p.box((.07, .30, .62), (1.02 + .18 * s * 1.6, 1.05, .53), OAK * 1.0, 'D')  # winch
    with p.moved((.70, 1.05, .66), (0, 90, 0)): p.turn([(0, 0), (.11, 0, 1), (.11, .03, 1.2), (.065, .035, .8), (.07, .32, 1), (.065, .60, .8), (.11, .61, 1.2), (.11, .64, 1), (0, .64)], IRON * 1.5, 10); p.pipe([(0, 0, .64), (0, 0, .74), (.24, 0, .74), (.24, 0, .88)], .014, IRON * 1.9, 5)
    for k in range(4): p.pipe([(.86 + .07 * k + .0, 1.05 + .085 * math.cos(a), .66 + .085 * math.sin(a)) for a in (q / 8 * math.tau for q in range(9))], .015, LINEN * .55, 3)
    rope = LINEN * .6; p.pipe([(1.02, 1.12, .70), (.30, .32, 4.28)], .013, rope, 4)
    with p.moved((.28, .30, 4.30), (0, 90, 45)): p.turn([(0, -.04, 1), (.09, -.04, 1), (.075, 0, .7), (.09, .04, 1.3), (0, .04, 1)], IRON * 1.6, 10)
    p.pipe([(.24, .26, 4.38), (.03, .03, 4.34), (0, 0, HOOK + .10)], .013, rope, 4)
    p.box((.10, .06, .22), (0, 0, HOOK + .13), IRON * 1.6); p.pipe([(0, 0, HOOK + .04), (.05, 0, HOOK), (0, 0, HOOK - .045), (-.045, 0, HOOK - .01)], .014, IRON * 1.8, 5)
    p.box((.14, 2.2, .18), (0, 0, 4.50), OAK * 1.2)
    for s in (-1, 1): p.box((1.9, .10, .12), (0, s * .95, TOP - .25), OAK * 1.1, 'T'); p.box((.10, 1.9, .12), (s * .95, 0, TOP - .25), OAK * 1.1, 'T')
    for k in range(6): p.box((.29, 1.8, .03), (-.75 + k * .30, 0, TOP - .20), OAK * rng.uniform(.5, .7), 'TFB')
    return p.done(.3, .28, dirt=.45)


def lamp():
    """An oil lamp under a tin shade, on its chain. Origin in the flame."""
    p = Bit('lamp'); p.pipe([(0, 0, .30), (0, 0, 2.05)], .009, IRON * 1.4, 4)
    p.turn([(.31, .16, 1.6), (.29, .17, 1.2), (.09, .30, 1.2), (.05, .36, .9), (.012, .38, 1.2)], rgb('#33402f'), 16); p.turn([(.05, .33, 1.2), (.085, .29, 1.3), (.285, .165, 1.1), (.309, .159, 1)], LIME * 1.3, 16)
    p.turn([(0, -.24, .8), (.05, -.235, 1), (.085, -.19, 1.2), (.08, -.15, 1.4), (.03, -.125, 1.1), (.036, -.08, 1.4), (.022, -.075, .8)], GOLD * .7, 11)
    for s in (-1, 1): p.pipe([(s * .078, 0, -.17), (s * .15, 0, -.05), (s * .16, 0, .10), (s * .10, 0, .29)], .006, GOLD * .7, 4)
    p.mat = 'glow-lamp'; p.turn([(.024, -.078), (.046, -.03), (.040, .03), (.024, .09), (.022, .17)], STONE, 9)
    return p.done(.2, .4, [((0, 0, .02), WARM, 1.2, .45)], .3)


def chairs():
    """Two chair frames without seats, hung from a beam to dry. Origin under the beam."""
    rng.seed(151); noise.seed_set(151); p = Bit('chairs')
    for x, yaw, tilt, tone in ((-.34, 24, 7, RAW * .85), (.36, -38, -6, WALNUT * 1.2)):
        with p.moved((x, 0, UNDER - .03), (0, tilt, yaw)):
            p.pipe([(0, 0, .02), (0, 0, -.14)], .006, IRON * 1.5, 3)
            with p.moved((0, .20, -1.16)):  # stands .0 to 1.05 high, hung by the top rail
                for s in (-1, 1):
                    p.pipe([(s * .20, .06, 0), (s * .20, 0, .45), (s * .20, .02, .72), (s * .19, .08, 1.02)], .019, tone, 4)
                    p.turn([(0, 0)], tone, 3) if False else turned(p, [(.012, 0, .8), (.020, .04, 1.2), (.014, .07, .8), (.026, .30, 1.2), (.018, .34, .8), (.028, .45, 1)], (s * .20, -.40, 0), (0, 0, 0), tone, 1, 6)
                    p.box((.032, .40, .055), (s * .20, -.20, .43), tone * .9)
                for y in (-.40, 0): p.box((.40, .032, .055), (0, y, .43), tone * .95)
                p.pipe(curve([(-.21, .08, 1.0), (-.10, .09, 1.055), (0, .09, 1.03), (.10, .09, 1.055), (.21, .08, 1.0)], 2), .021, tone * 1.1, 5)
                p.pipe([(.105 * math.cos(a), .05, .78 + .15 * math.sin(a)) for a in (k / 12 * math.tau for k in (0, 1.2, 2.4, 3.6, 4.8, 6, 7.2, 8.4, 9.6, 10.8, 12))], .013, tone * 1.05, 3); p.box((.04, .02, .20), (0, .02, .54), tone); p.pipe([(-.20, -.18, .20), (.20, -.18, .20)], .011, tone * .9, 4)
    return p.done(.25, .35, dirt=.5)


# ---------------------------------------------------------------- the staff
PLACES = [(round(-7.0 + 4.1 * k / 8, 3), round(14.6 + 1.1 * k, 3)) for k in range(9)]
STAND, BODY, MID = (-2.62, 24.45), 70, PLACES[4]    # the coat; how far the bodies are turned from the entrance; the origin of the piece


def loft(p, rows, tone, n=14, arc=None, caps='', inside=False, soft=True):
    """Skin through ellipses: (height, half width, half depth, brightness[, x, y]) from the bottom up. `arc` leaves the front open."""
    angs = [i / n * math.tau for i in range(n)] if arc is None else [math.radians(arc + (360 - 2 * arc) * i / n) for i in range(n + 1)]
    ids = []
    for z, a, b, t, *o in rows: x0, y0 = o or (0, 0); ids.append(p.add([(x0 + a * math.sin(q), y0 - b * math.cos(q), z) for q in angs], [tone * t] * len(angs)))
    for a, b in zip(ids, ids[1:]):
        for i in range(n): j = (i + 1) % len(angs); p.tie((a + i, a + j, b + j, b + i)[::-1 if inside else 1], soft)
    if 'B' in caps: p.tie([ids[0] + i for i in reversed(range(len(angs)))])
    if 'T' in caps: p.tie([ids[-1] + i for i in range(len(angs))])


HEADS = [(0, .030, .058, .030), (.03, .050, .086, .054), (.075, .063, .093, .080), (.115, .070, .093, .093), (.16, .073, .084, .101), (.20, .075, .093, .101), (.24, .064, .079, .089), (.268, .036, .045, .050)]


def head(p, z, turn, look, s=.95):
    """A wooden head on its peg. `look` says how far it has got: full, eyes, cross, blank, rough, block."""
    p.pipe([(0, 0, z - .07), (0, 0, z + .03)], .034 if look != 'block' else .022, SKIN * .8, 8)
    with p.moved((0, -.012, z), (0, 0, turn)), p.moved((0, 0, 0), (0, 0, 0)):
        if look == 'block':
            p.box((.165, .19, .255), (0, 0, .135), RAW * 1.0)
            with p.wall((0, -.0955, 0)): quad(p, -.002, .002, .01, .26, .0, PENCIL, False); quad(p, -.08, .08, .145, .149, .0, PENCIL, False); p.pipe([(.055 * math.cos(a), .14 + .095 * math.sin(a), 0) for a in (k / 10 * math.tau for k in range(11))], .0014, PENCIL, 3)
            return
        n = 12 if look != 'rough' else 8; ids = []; tone = SKIN * (1.12 if look in ('full', 'eyes') else 1.0) if look != 'rough' else RAW
        for h, w, f, b in HEADS:
            pts = []
            for i in range(n): q = i / n * math.tau; c = math.cos(q); r = 1 + (rng.uniform(-.05, .05) if look == 'rough' else 0); pts.append((s * w * r * math.sin(q), -s * (f if c > 0 else b) * r * c, h * s))
            ids.append(p.add(pts, [tone * (.85 + .5 * h) * (.96 + .05 * math.sin(i * 2.3)) for i in range(n)]))
        for a, b in zip(ids, ids[1:]):
            for i in range(n): p.tie((a + i, a + (i + 1) % n, b + (i + 1) % n, b + i), look != 'rough')
        p.tie([ids[-1] + i for i in range(n)]); p.tie([ids[0] + i for i in reversed(range(n))])
        if look == 'rough': return
        top, tip, l, r = (0, -.084 * s, .185 * s), (0, -.126 * s, .112 * s), (-.018 * s, -.088 * s, .104 * s), (.018 * s, -.088 * s, .104 * s)
        for f in ((top, l, tip), (top, tip, r), (l, r, tip)): p.face(f, tone * (1.05 if f[2] is not tip or f[0] is top else .5))
        if look in ('blank', 'cross'):  # the hollows are cut, nothing is painted
            for e in (-1, 1):
                with p.wall((e * .034 * s, -.0815 * s, .158 * s), e * 23): p.face([(.017 * math.cos(a), .008 * math.sin(a), .0) for a in (k / 8 * math.tau for k in range(8))], tone * .45, False)
        if look == 'cross':
            p.pipe([(0, -(f + .0005) * s, h * s) for h, w, f, b in HEADS[1:] if not .1 < h < .17], .0016, PENCIL, 3); p.pipe([(.0765 * s * math.sin(q), -.0885 * s * math.cos(q), .168 * s) for q in (math.radians(-80 + 20 * k) for k in range(9))], .0016, PENCIL, 3)
        if look in ('full', 'eyes'):
            for e in (-1, 1):
                with p.wall((e * .0335 * s, -.0835 * s, .158 * s), e * 23):
                    p.face([(.0175 * math.cos(a), .0088 * math.sin(a), 0) for a in (k / 8 * math.tau for k in range(8))], LINEN * 1.35, False); p.face([(.0082 * math.cos(a) - e * .001, .0082 * math.sin(a), .0012) for a in (k / 7 * math.tau for k in range(7))], BLACK * .5, False)
                    p.face([(-.021, .017, .001), (.021, .017, .001), (.016, .0225, .001), (-.016, .0225, .001)], rgb('#3a2416'), False)
        if look == 'full':
            with p.wall((0, -.0915 * s, .064 * s)): p.face([(-.021, .001, .001), (0, -.0055, .0035), (.021, .001, .001), (.008, .0055, .0035), (0, .003, .0035), (-.008, .0055, .0035)], rgb('#8e2a26'), False)
            for e in (-1, 1):
                with p.wall((e * .045 * s, -.077 * s, .096 * s), e * 34): p.face([(.013 * math.cos(a), .011 * math.sin(a), 0) for a in (k / 7 * math.tau for k in range(7))], tone * np.array([1.15, .72, .66]), False)
        return


def hand(p, at, rot, tone=SKIN):
    with p.moved(at, rot):
        p.pipe([(0, 0, .02), (0, -.004, -.03), (0, -.012, -.075), (0, -.014, -.12), (0, -.006, -.165)], lambda t: .019 + .017 * math.sin(PI * min(1, t * 1.15)) if t < .99 else .010, tone, 5); p.pipe([(.0, -.02, -.03), (.0, -.05, -.07), (.0, -.05, -.105)], lambda t: .013 - .005 * t, tone, 3)


def limb(p, a, b, c, r0, r1, tone, joint=SKIN):
    """A turned wooden limb from a over the joint b to c."""
    a, b, c = Vector(a), Vector(b), Vector(c); body = lambda r, q: lambda t: r * (.62 + .50 * math.sin(PI * min(1, .12 + t * .92))) if 0 < t < 1 else r * q
    p.pipe([a.lerp(b, t) for t in (0, .12, .4, .75, .95)], body(r0, .7), tone, 7); p.pipe([b.lerp(c, t) for t in (.05, .2, .45, .8, 1)], body(r1, .75), tone, 7); blob(p, tuple(b), (r0 * .72,) * 3, joint * .8, 7, 4)


def sleeve(p, pts, r0, r1, tone, cuff=None):
    p.pipe(curve(pts, 2), lambda t: r0 * (1.0 if t > .08 else .82) + (r1 - r0) * t, tone, 7)
    if cuff is not None:
        a, b = Vector(pts[-2]), Vector(pts[-1]); u = (b - a).normalized(); p.pipe([b - u * .065, b - u * .06, b + u * .008], lambda t: r1 * (1.0 if t < .1 else 1.16), cuff, 8)
        side = u.orthogonal().normalized(); up = u.cross(side); p.face([tuple(b + u * .0085 + (side * math.cos(q) + up * math.sin(q)) * r1 * 1.1) for q in (k / 8 * math.tau for k in range(8))], tone * .25, False)


def shoe(p, x, y, tone=BLACK * 1.6, z=0):
    with p.moved((x, y, z)):
        loft(p, [(0, .042, .135, .6, 0, -.045), (.022, .046, .140, 1.0, 0, -.045), (.050, .042, .115, 1.5, 0, -.030), (.082, .036, .055, 1.2, 0, .022), (.115, .038, .050, 1.0, 0, .028)], tone, 8, caps='T')


def trousers(p, tone, stripe=None, s=1.0, hip=.86):
    for e in (-1, 1):
        p.pipe([(e * .085 * s, .01, hip * s), (e * .092 * s, .0, .62 * s), (e * .097 * s, .006, .36 * s), (e * .10 * s, .012, .075)], lambda t: (.092 - .026 * t) * s if t < .98 else .070 * s, tone, 7); shoe(p, e * .10 * s, 0)
        if stripe is not None: p.pipe([(e * .172 * s, .01, .80 * s), (e * .172 * s, .0, .60 * s), (e * .170 * s, .006, .36 * s), (e * .167 * s, .012, .10)], .009, stripe, 3)


def studs(p, rows, spots, tone=GOLD, r=.013):
    """Buttons on the front of a loft: (x, height)."""
    def at(z):
        for a, b in zip(rows, rows[1:]):
            if a[0] <= z <= b[0]: t = (z - a[0]) / (b[0] - a[0]); return [a[k] + (b[k] - a[k]) * t for k in (1, 2)]
        return rows[-1][1:3]
    old = p.mat; p.metal()
    with p.wall():
        for x, z in spots: a, b = at(z); rivets(p, [(x, z, b * math.sqrt(max(0, 1 - (x / a) ** 2)) - .003)], r, tone)
    p.mat = old


JACKET = [(.80, .182, .138, .75), (.90, .172, .126, .95), (1.00, .160, .114, 1.0), (1.14, .182, .126, 1.05), (1.26, .200, .130, 1.1), (1.36, .204, .108, 1.2), (1.415, .150, .082, 1.3), (1.45, .066, .064, 1.1)]
TORSO = [(.84, .10, .085, .8), (.90, .145, .108, .95), (.98, .125, .092, 1), (1.06, .118, .086, 1), (1.20, .160, .108, 1.05), (1.32, .172, .098, 1.1), (1.40, .13, .074, 1.15), (1.45, .040, .042, 1.0)]


def grown(rows, k): return [(z * k, a * k, b * k, t) for z, a, b, t in rows]


def ring(p, a, b, z, r, tone, n=12, x=0, y=0):
    loop = [(x + a * math.sin(q), y - b * math.cos(q), z) for q in (k / n * math.tau for k in range(n))]; p.pipe(loop + loop[:2], r, tone, 3 if r < .01 else 4)


def base(p, plate=True, tone=OAK):
    """The round foot, its brass plate without a number, and the iron that holds the figure."""
    p.turn([(.37, 0, .7), (.37, .045, 1.1), (.345, .062, 1.6), (0, .062, 1.0)], tone * 1.15, 15)
    if plate: p.metal(); [None for _ in ()]; p.matte()
    p.metal()
    with p.moved((0, -.362, .024), (90, 0, 0)): blank(p, 0, 0, .008, 0, .46, GOLD)
    p.matte()


def iron(p, z): p.pipe([(0, .20, .06), (0, .20, z - .10), (0, .10, z)], .011, IRON * 1.6, 5)


def figures():
    """The row: eight members of the staff, each less finished than the one before, and the ninth place. In room coordinates about MID."""
    rng.seed(141); noise.seed_set(141); p = Bit('figures'); F = .062
    turns = [math.degrees(math.atan2(-x, d)) - BODY for x, d in PLACES]
    spot = lambda k: p.moved((PLACES[k][0] - MID[0], PLACES[k][1] - MID[1], 0), (0, 0, BODY))
    with spot(0):  # the page: finished, painted, pillbox hat with its strap
        base(p); iron(p, .8); s = .90
        with p.moved((0, 0, F)):
            trousers(p, NIGHT * 1.7, GOLD * .8, s); rows = grown([(.86, .160, .118, .8)] + JACKET[2:], s); loft(p, rows, RED, 16)
            studs(p, rows, [(e * (.045 + .05 * (z - 1) / .36) * s, z * s) for e in (-1, 1) for z in (.94, 1.02, 1.10, 1.18, 1.26, 1.33)], r=.015)
            for z in (1.02, 1.10, 1.18, 1.26, 1.33): w = (.043 + .05 * (z - 1) / .36) * s; q = lambda x: -(.121 + .006 * (z > 1.1)) * s * math.sqrt(1 - (x / (.18 * s)) ** 2) - .004; p.pipe([(-w, q(w), z * s), (0, q(0), z * s), (w, q(w), z * s)], .005, GOLD * .8, 3)
            ring(p, .068 * s, .066 * s, 1.462 * s, .012, GOLD * .8); ring(p, .162 * s, .120 * s, .868 * s, .008, GOLD * .8)
            for e in (-1, 1): sleeve(p, [(e * .185 * s, 0, 1.365 * s), (e * .232 * s, .01, 1.22 * s), (e * .238 * s, .0, 1.04 * s), (e * .225 * s, -.045, .86 * s)], .054, .041, RED * 1.02, WINE * 1.2); hand(p, (e * .222 * s, -.056, .845 * s), (8, 0, 0), LINEN * 1.15)
            head(p, 1.47 * s, turns[0], 'full', .92)
            with p.moved((0, -.012, 1.47 * s), (0, 0, turns[0])):
                loft(p, [(.150, .076, .040, .9, 0, .055), (.205, .078, .045, 1, 0, .052), (.232, .072, .078, 1.1, 0, .010)], rgb('#3a2416'), 12)  # hair
                with p.moved((.014, .0, .222), (0, 9, 0)): p.turn([(.074, -.006, .8), (.076, .0, 1), (.080, .058, 1.1), (.076, .064, 1.5), (0, .066, 1.1)], RED, 14); ring(p, .0775, .0775, .008, .006, GOLD * .9); p.metal(); rivets(p, [(0, 0, .066)], .012, GOLD); p.matte()
                p.pipe([(-.076, 0, .21), (-.074, -.030, .10), (-.040, -.060, .010), (0, -.066, -.010), (.040, -.060, .010), (.074, -.030, .10), (.076, 0, .21)], .0035, BLACK * 2, 3)
    with spot(1):  # the chambermaid: she has eyes, and no mouth
        base(p)
        with p.moved((0, 0, F)):
            with p.moved((0, 0, 1.435)): wash.dress(p, .95, 1.36, 17)
            for e in (-1, 1): hand(p, (e * .268, -.052, .775), (4, 0, 0)); shoe(p, e * .085, -.10)
            head(p, 1.475, turns[1], 'eyes', .92)
            with p.moved((0, -.012, 1.475), (0, 0, turns[1])):
                loft(p, [(.100, .060, .034, .8, 0, .060), (.16, .080, .055, 1, 0, .045), (.215, .078, .082, 1.1, 0, .010), (.258, .052, .060, 1.2, 0, .008), (.270, .02, .02, 1.2)], rgb('#2a1a12'), 14, caps='T'); blob(p, (0, .115, .20), (.042, .038, .042), rgb('#2a1a12') * 1.2, 9, 5)
                pts = [(math.radians(-110 + 220 * k / 14)) for k in range(15)]; a = p.add([(.082 * math.sin(q), -.090 * math.cos(q), .222) for q in pts] + [(.092 * math.sin(q), -.098 * math.cos(q), .268 + .012 * (k % 2)) for k, q in enumerate(pts)], [LINEN * .9] * 15 + [LINEN * (1.35 - .3 * (k % 2)) for k in range(15)]); b = p.add([(.081 * math.sin(q), -.089 * math.cos(q), .222) for q in pts] + [(.091 * math.sin(q), -.097 * math.cos(q), .268 + .012 * (k % 2)) for k, q in enumerate(pts)], [LINEN * .7] * 30)
                for k in range(14): p.tie((a + k, a + k + 1, a + 16 + k, a + 15 + k)); p.tie((b + 15 + k, b + 16 + k, b + k + 1, b + k))
    with spot(2):  # the porter: greatcoat, peaked cap, white gloves; his face is only marked out
        base(p); iron(p, .9)
        with p.moved((0, 0, F)):
            trousers(p, NIGHT * 1.6); rows = [(.46, .235, .180, .6), (.62, .215, .162, .85), (.84, .186, .138, .95), *JACKET[2:]]; long = [(z, a * 1.06, b * 1.08, t) for z, a, b, t in rows]; loft(p, long, WINE * 1.15, 16); loft(p, [(.462, .228, .176, .3), (.60, .20, .15, .15)], WINE, 14, inside=True)
            studs(p, long, [(e * .062, z) for e in (-1, 1) for z in (.80, .92, 1.04, 1.16, 1.28)], r=.018); ring(p, .176, .128, 1.00, .013, BLACK * 1.8); ring(p, .076, .072, 1.45, .018, WINE * 1.6)
            for y in (.52, .60): ring(p, .232 - .02 * (y > .55), .186 - .015 * (y > .55), y, .006, GOLD * .7)
            for e in (-1, 1):
                sleeve(p, [(e * .200, 0, 1.365), (e * .262, .01, 1.20), (e * .268, .0, 1.02), (e * .252, -.05, .82)], .066, .052, WINE * 1.15, WINE * 1.7); hand(p, (e * .250, -.060, .80), (8, 0, 0), LINEN * 1.2)
                with p.moved((e * .20, 0, 1.415), (0, e * 22, 0)): p.box((.10, .085, .014), (0, 0, 0), GOLD * .9); [p.box((.012, .010, .04), (e * .052, -.036 + .018 * k, -.018), GOLD * .8, 'T') for k in range(5)]
            head(p, 1.475, turns[2], 'cross', .96)
            with p.moved((0, -.012, 1.475), (0, 0, turns[2])):
                p.turn([(.080, .205, .8), (.081, .245, 1.0), (.108, .285, 1.2), (.104, .298, 1.5), (0, .306, 1.1)], WINE * 1.15, 14); ring(p, .083, .083, .222, .009, GOLD * .8)
                a = [math.radians(-62 + 124 * k / 8) for k in range(9)]; i = p.add([(.080 * math.sin(q), -.080 * math.cos(q), .208) for q in a] + [(.098 * math.sin(q), -.142 * math.cos(q) + .010, .188) for q in a], [BLACK * 1.5] * 9 + [BLACK * 3] * 9); j = p.add([(.080 * math.sin(q), -.080 * math.cos(q), .205) for q in a] + [(.098 * math.sin(q), -.142 * math.cos(q) + .010, .185) for q in a], [BLACK] * 18)
                for k in range(8): p.tie((i + 9 + k, i + 10 + k, i + k + 1, i + k)); p.tie((j + k, j + k + 1, j + 10 + k, j + 9 + k))
                p.metal()
                with p.wall((0, -.094, .252)): blank(p, 0, 0, 0, 0, .34, GOLD)
                p.matte()
    with spot(3):  # the waiter: one sleeve is still missing, the face is blank
        base(p); iron(p, .9)
        with p.moved((0, 0, F)):
            trousers(p, NIGHT * 1.4); loft(p, JACKET[1:], LINEN * 1.1, 14)
            rows = [(z, a * 1.05, b * 1.07, t) for z, a, b, t in JACKET[1:-1]]; loft(p, rows, NIGHT * 1.35, 14, arc=26)
            for e in (-1, 1): p.pipe([(e * .070, -.120, .92), (e * .076, -.122, 1.10), (e * .098, -.120, 1.24), (e * .078, -.088, 1.38), (e * .055, -.045, 1.45)], lambda t: .010 + .012 * math.sin(PI * t), NIGHT * 2.0, 4); p.box((.10, .012, .34), (e * .07, .150, .70), NIGHT * 1.2)
            for e in (-1, 1): p.plate if False else None; p.pipe([(0, -.076, 1.435), (e * .040, -.080, 1.448), (e * .042, -.080, 1.422), (0, -.076, 1.435)], .007, BLACK * 1.3, 4)
            studs(p, JACKET, [(0, z) for z in (1.06, 1.16, 1.26, 1.34)], LINEN * .8, .009)
            sleeve(p, [(-.195, 0, 1.365), (-.248, .02, 1.20), (-.245, .01, 1.06), (-.215, -.12, .99), (-.175, -.25, 1.01)], .056, .044, NIGHT * 1.35, LINEN * 1.2); hand(p, (-.17, -.262, 1.012), (-80, 0, 12), LINEN * 1.2)
            for way, dy in ((1, 0), (-1, .004)):  # the napkin over his arm
                i = p.add([(-.285 + .16 * u, -.185 - .016 * math.sin(u * 6) + dy, 1.055 - v) for v in (0, .20, .42) for u in (0, .33, .66, 1)], [LINEN * t for t in (1.2, 1.3, 1.1, 1.25) * 3])
                for r_ in range(2):
                    for c_ in range(3): a = i + r_ * 4 + c_; p.tie((a + 4, a + 5, a + 1, a)[::way])
            limb(p, (.195, 0, 1.36), (.235, .015, 1.10), (.23, -.035, .86), .042, .034, SKIN); hand(p, (.23, -.038, .85), (6, 0, 0)); ring(p, .001, .058, 1.33, .004, LINEN, 10, .203)
            head(p, 1.475, turns[3], 'blank', .95)
    with spot(4):  # only the linen pattern of a jacket, pinned on; bare wooden legs
        base(p); iron(p, .9)
        with p.moved((0, 0, F)):
            rows = [(z, a * 1.0, b * 1.0, t) for z, a, b, t in JACKET]; loft(p, rows, LINEN * .95, 14, arc=9); loft(p, [(z, a * .93, b * .93, .4) for z, a, b, t in rows[:3]], LINEN, 12, inside=True)
            for x in (-.09, .09): p.pipe([(x, -.128 + .012 * abs(x) - (.0 if z > .95 else .006), z) for z in (.84, .92)] + [(x, -.108, 1.0), (x, -.121, 1.14), (x, -.122, 1.26), (x, -.100, 1.36)], .0028, RED, 3)
            for z in (.90, 1.04, 1.16, 1.28): p.pipe([(-.03, -.137 + .010 * (z > .95), z), (.03, -.137 + .010 * (z > .95), z + .008)], .0022, STEEL * 1.6, 3)
            for e in (-1, 1): limb(p, (e * .085, .01, .84), (e * .092, -.005, .46), (e * .098, .012, .09), .066, .054, SKIN * .95); blob(p, (e * .098, -.035, .045), (.044, .115, .045), SKIN * .9, 9, 4)
            sleeve(p, [(.190, 0, 1.365), (.240, .01, 1.22), (.245, .0, 1.08)], .054, .050, LINEN * .9); limb(p, (.21, 0, 1.33), (.242, .012, 1.09), (.23, -.035, .86), .042, .034, SKIN); hand(p, (.23, -.038, .85), (6, 0, 0)); limb(p, (-.195, 0, 1.35), (-.238, .012, 1.09), (-.23, -.035, .86), .042, .034, SKIN); hand(p, (-.23, -.038, .85), (6, 0, 0))
            head(p, 1.475, turns[4], 'cross', .95)
    with spot(5):  # bare wood, jointed; one arm has not been hung
        base(p); iron(p, .9)
        with p.moved((0, 0, F)):
            loft(p, TORSO, SKIN * .95, 14, caps='BT'); ring(p, .122, .089, 1.02, .008, SKIN * .5)
            for e in (-1, 1): limb(p, (e * .085, .01, .84), (e * .092, -.005, .46), (e * .098, .012, .09), .066, .054, SKIN * .9); blob(p, (e * .098, -.035, .045), (.044, .115, .045), SKIN * .85, 9, 4)
            blob(p, (.185, 0, 1.345), (.046,) * 3, SKIN * .8, 9, 5); limb(p, (.195, 0, 1.34), (.240, .012, 1.08), (.235, -.035, .86), .042, .034, SKIN * .95); hand(p, (.235, -.038, .85), (6, 0, 0), SKIN * .95)
            with p.moved((-.168, 0, 1.345), (0, -90, 0)): p.turn([(.040, 0, 1.2), (.040, .006, 1.3), (.022, .006, .2), (0, .002, .12)], SKIN, 10)
            head(p, 1.475, turns[5], 'blank', .95)
    with spot(6):  # roughed out with the axe: no arms, no features
        base(p); p.pipe([(0, .20, .06), (0, .14, .95)], .011, IRON * 1.6, 5)
        with p.moved((0, 0, F)):
            j = lambda: rng.uniform(.93, 1.07); loft(p, [(z, a * 1.12 * j(), b * 1.15 * j(), t * j()) for z, a, b, t in TORSO], RAW * .95, 8, caps='BT', soft=False)
            for e in (-1, 1): p.pipe([(e * .085, .01, .88), (e * .09, 0, .62), (e * .092, 0, .44), (e * .10, .012, .02)], lambda t: .078 - .024 * t, RAW * .88, 5)
            head(p, 1.47, turns[6], 'rough', 1.0)
    with spot(7):  # a trunk on a pole, and a block that already knows where the door is
        base(p); p.pipe([(0, 0, .06), (0, 0, .95)], .026, OAK * 1.2, 7)
        with p.moved((0, 0, F)):
            p.sweep(rect(.33, .21), [(-.03, .86, .8), (0, .90, 1), (0, 1.34, 1.05), (-.05, 1.42, 1.3)], RAW * .9, cap=1.1); p.pipe([(-.10, -.107, .95), (-.115, -.107, 1.12), (-.150, -.107, 1.32)], .002, PENCIL, 3); p.pipe([(.10, -.107, .95), (.115, -.107, 1.12), (.150, -.107, 1.32)], .002, PENCIL, 3); p.pipe([(0, -.107, .92), (0, -.107, 1.36)], .002, PENCIL, 3)
            head(p, 1.47, turns[7], 'block')
    with spot(8):  # nobody yet: two soles drawn in chalk, and the iron waits, open
        base(p); p.pipe([(0, .20, .06), (0, .20, .86), (0, .14, .94)], .011, IRON * 1.8, 5); p.pipe([(.155 * math.sin(q), .0 - .115 * math.cos(q), .945) for q in (math.radians(48 + 264 * k / 12) for k in range(13))], .010, IRON * 1.8, 4)
        for e in (-1, 1): p.pipe([(e * .10 + .043 * math.sin(q) * (1 + .18 * math.cos(q)), -.03 - .135 * math.cos(q), .0645) for q in (k / 12 * math.tau for k in range(13))], .0032, LINEN * 1.6, 3)
    with p.moved((STAND[0] - MID[0], STAND[1] - MID[1], 0), (0, 0, BODY - 18)):  # the coat, new, brushed, your size
        p.turn([(.20, .03, .8), (.20, .05, 1.2), (.05, .075, 1), (.026, .11, 1), (.022, .9, 1), (.030, .93, 1.3), (.020, .97, 1), (.020, 1.46, 1), (.034, 1.49, 1.4), (.040, 1.53, 1.3), (.018, 1.57, 1.2), (0, 1.575, 1.2)], WALNUT * 1.3, 10)
        for k in range(3): a = k / 3 * math.tau + .5; blob(p, (.19 * math.cos(a), .19 * math.sin(a), .022), (.034, .034, .022), WALNUT, 7, 3)
        rows = [(.52, .238, .168, .75), (.72, .216, .150, .95), (.92, .188, .130, 1.0), *[(z + .02, a * 1.05, b * 1.05, t) for z, a, b, t in JACKET[2:]]]
        loft(p, rows, RED * .84, 18, arc=3.5); loft(p, [(z, a * .95, b * .94, .35) for z, a, b, t in rows], WINE, 14, arc=3.5, inside=True)
        for e in (-1, 1):
            sleeve(p, [(e * .20, 0, 1.385), (e * .258, .01, 1.22), (e * .262, .012, 1.04), (e * .256, -.012, .83)], .060, .050, RED * .84, WINE * 1.5); p.pipe([(e * .026, -.150, 1.02), (e * .055, -.146, 1.14), (e * .105, -.136, 1.27), (e * .080, -.095, 1.40), (e * .060, -.040, 1.475)], lambda t: .009 + .016 * math.sin(PI * t), WINE * 1.5, 4)
        ring(p, .066, .064, 1.475, .017, WINE * 1.5); studs(p, rows, [(e * .055, z) for e in (-1, 1) for z in (.76, .86, .96, 1.06)], r=.017)
        for z in (.56, .60): ring(p, .237, .168, z, .004, GOLD * .8, 18)
        tape = [(-.105, -.150, .98), (-.100, -.146, 1.14), (-.095, -.146, 1.28), (-.085, -.110, 1.405), (-.070, .02, 1.485), (0, .078, 1.485), (.075, .02, 1.485), (.092, -.110, 1.405), (.105, -.146, 1.27), (.118, -.142, 1.10)]  # the tailor's tape
        for a, b in zip(tape, tape[1:]): a, b = Vector(a), Vector(b); u = Vector((.011, 0, 0)) if abs(b.x - a.x) < .05 else Vector((0, .011, 0)); out = Vector((0, -.006, .004)); f = [a - u + out, a + u + out, b + u + out, b - u + out]; n_ = (f[1] - f[0]).cross(f[3] - f[0]); f = f if n_.dot(Vector((a.x, a.y - .1, .6))) > 0 else f[::-1]; p.face([tuple(q) for q in f], GOLD * 1.25, False)
    return p.done(.25, .34, dirt=.22)


# ---------------------------------------------------------------- the plan
FOOT = {'bench_a': [(-1.36, 1.36, -.60, .60)], 'bench_b': [(-1.36, 1.36, -.60, .60)], 'lathe': [(-1.28, 1.30, -.55, .55)], 'stove': [(-.93, 1.02, 0, 1.05)], 'rack': [(-1.42, 1.42, 0, .70)], 'doors_a': [(-1.25, 1.3, 0, .88)],
        'lumber': [(-1.0, 1.0, 0, .56)], 'papers': [(-1.32, 1.32, 0, .68)], 'plates': [(-1.36, 1.36, 0, .85)], 'sewing': [(-1.78, 1.80, 0, .85)], 'doorbed': [(-1.10, 1.10, -1.6, 1.6)], 'crates': [(-1.0, 1.0, -1.14, 1.14)], 'hoist': [(-1.5, 1.5, -1.5, 1.5)], 'post': [(-.22, .22, -.22, .22)]}


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn)
        (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5), **(extra or {})})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)])
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    left, right, near, far = (lambda k, d, **o: put(k, -IN, d, 90, **o)), (lambda k, d, **o: put(k, IN, d, -90, **o)), (lambda k, x, **o: put(k, x, T, 180, **o)), (lambda k, x, **o: put(k, x, L - T, 0, **o))
    # Shell.
    for k in range(8):
        d = 1.75 + 3.5 * k; put('wall_a' if k % 2 else 'wall_b', 10, d, -90); put('wall_b' if k % 2 else 'wall_a', -10, d, 90); put('bay', 0, d, 180 * (k % 2))
        for i in range(4): put('floor', -7.5 + 5 * i, d, 180 * ((i * 3 + k) % 2))
    for d, turn in ((0, 180), (L, 0)):
        put('gate', 0, d, turn)
        for x in (4.75, 8.25): put('wall_a' if x < 5 else 'wall_b', x, d, turn); put('wall_b' if x < 5 else 'wall_a', -x, d, turn)
    for k in range(1, 8): put('beam', 0, 3.5 * k, 180 * (k % 2))
    for x, d in ((-3.9, 3.5), (3.9, 3.5), (-3.9, 7), (3.9, 7), (-3.9, 10.5), (3.9, 10.5), (-3.9, 14), (3.9, 14), (5.55, 17.5), (5.2, 21), (5.2, 24.5), (-6.2, 24.5)): put('post', x, d, 0 if d < 12 else 180)
    block(-10, -IN, 0, L); block(IN, 10, 0, L)
    for s in (-1, 1): block(*sorted((s * 1.5, s * IN)), 0, T); block(*sorted((s * 1.5, s * IN)), L - T, L)
    # Benches between the posts, the lathe, and what lies low in the lane.
    put('bench_a', -3.9, 8.75, 90); put('bench_b', -3.9, 12.25, -90); put('bench_b', 3.9, 8.75, 90); put('lathe', 3.9, 12.25, -90)
    put('wheel', 3.9, 12.25 + .668, -90, .53, {'node': 'wheel_turn', 'axis': 'x', 'speed': 1.5})
    put('doorbed', 0, 9.8); put('hoist', *HANG); put('chandelier', *HANG, 0, HOOK, {'node': 'chandelier_swing', 'axis': 'z', 'speed': .75, 'swing': .035}); put('crates', .8, 21.1, 0)
    # Along the walls.
    right('stove', 3.3); right('rack', 10.4); right('papers', 13.7); right('plates', 20.3)
    left('doors_a', 5.35); left('rack', 8.15 - .02); left('sewing', 18.6); left('lumber', 21.9)
    far('doors_a', 4.6); far('doors_a', 7.5); near('lumber', -7.6 + 1.5); near('lumber', 6.0)
    near('toolboard', -4.3 + .5); left('toolboard', 12.9 + .9); right('toolboard', 26.0)
    for x in (-8.0, -4.5): far('curtain', x)
    # The staff.
    put('figures', *MID)
    for x, d in PLACES: block(x - .38, x + .38, d - .38, d + .38)
    block(STAND[0] - .28, STAND[0] + .28, STAND[1] - .28, STAND[1] + .28)
    for x, d, a in ((-2.75, 8.0, 0), (2.7, 9.6, 80), (-5.2, 9.6, 200), (5.1, 12.2, 140), (2.75, 12.9, 300), (-2.7, 12.6, 40), (5.3, 8.3, 250), (-1.9, 5.9, 110), (-3.35, 21.0, 60), (-4.2, 18.9, 170), (5.0, 15.0, 20), (-7.3, 5.6, 320)): put('shavings', x, d, a)
    for x, d, a in ((-6.4, 7, 0), (6.1, 10.5, 180), (-6.5, 14, 160), (7.3, 17.5, 20), (6.0, 3.5, 200)): put('chairs', x, d, a)
    hang = ((-2.2, 5.2, 3.0), (-3.9, 9.6, 2.55), (3.9, 11.4, 2.55), (-3.3, 17.2, 3.0), (-1.95, 22.9, 2.75), (2.3, 25.6, 3.0), (7.0, 21.6, 2.9), (-7.6, 20.6, 2.9), (7.2, 5.4, 2.9))
    for x, d, y in hang: put('lamp', x, d, 0, y)

    wardrobes = [{'x': -IN + .68, 'z': -10.95, 'rotY': 1.5708}, {'x': IN - .68, 'z': -7.4, 'rotY': -1.5708}, {'x': IN - .68, 'z': -23.6, 'rotY': -1.5708}]
    dressers = [{'x': -IN + .56, 'z': -2.35, 'rotY': 1.5708}, {'x': IN - .56, 'z': -17.0, 'rotY': -1.5708}]
    warm = '#ffd9a0'
    lights = [{'x': x, 'y': y, 'z': -d, 'color': c, 'intensity': i, 'distance': r, **({'spark': True} if sp else {})} for x, d, y, c, i, r, sp in (
        (-2.2, 5.2, 2.9, warm, 1.25, 12, 0), (-3.9, 9.6, 2.45, warm, 1.15, 9.5, 0), (4.4, 11.4, 2.45, warm, 1.15, 10, 0), (8.2, 3.6, 1.5, '#ff9c4a', 1.3, 8.5, 0),
        (-3.3, 17.2, 2.9, warm, 1.45, 11, 0), (3.6, 18.3, 2.5, warm, 1.15, 10, 0), (-1.75, 22.9, 2.65, warm, 1.35, 9, 0), (2.9, 25.2, 2.9, warm, 1.3, 12, 0))]
    boxes = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    return {'size': {'width': int(W), 'length': int(L), 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 0, 'y': 2.05, 'z': -13.6}, 'lights': lights}, boxes


def check_plan(layout, boxes):
    room = lib.grid(boxes); seen = flood(room >= .4, lib.cell(0, -1))
    def reached(x, z): i, j = lib.cell(x, z); return bool(seen[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * k, s['z'] + math.cos(s['rotY']) * k) for g, k in (('wardrobes', 1.25), ('dressers', 1.1)) for s in layout[g]]
    r = {'exit reached': reached(0, -L + 1), 'wardrobe and dresser fronts reached': [reached(*f) for f in fronts], 'walkable m2': round(float(seen.sum()) * STEP ** 2), 'free but unreached cells': int(((room >= .4) & ~seen).sum())}
    free = []
    for g, wide, back, deep in (('wardrobes', 1.0, .66, 1.4), ('dressers', 1.1, .54, 1.3)):
        for s in layout[g]:
            c, n = math.cos(s['rotY']), math.sin(s['rotY']); pts = [(s['x'] + n * (back + v) + c * u, s['z'] + c * (back + v) - n * u) for u in np.linspace(-wide, wide, 9) for v in np.linspace(.05, deep, 9)]
            free.append(round(float(clearance(*zip(*pts), boxes).min()), 2))
    r['smallest clearance in the free zone before wardrobes and dressers'] = free
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide); r['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2); r['exit on the 2.2 m network'] = bool(wide[lib.cell(0, -L + 2)])
    lost = 0; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        close = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = seen & ~close
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    r['deepest dead end (m)'] = round(lost, 2)
    ways, xs = {}, np.arange(-W / 2, W / 2 + .01, STEP)
    for d, gaps in {8.75: ((-8.9, -4.5), (-3.4, 0), (0, 3.4), (4.5, 8.9)), 12.25: ((-9.7, -4.5), (-3.4, 3.4), (4.5, 9)), 17.25: ((-9, -6.1), (-5.4, 1.8), (4.9, 8.6)), 21: ((-9.7, -4.4), (-3.7, -.2), (1.8, 5), (5.4, 8.9))}.items():
        j = lib.cell(0, -d)[1]
        for n, (a, b) in enumerate(gaps):  # each way past a row, shut: the exit must stay in reach on a 2.2 m way
            g = room >= .99; g[(xs > a) & (xs < b), j - 1:j + 2] = False; ways[f'{d}{"abcd"[n]}'] = bool(flood(g, lib.cell(0, -2))[lib.cell(0, -L + 2)])
    r['exit still reached, 2.2 m wide, with one way shut'] = ways
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    r['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4, -T - .16), (-1.8, 1.8, -L + T + .16, -L + 4)))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .005 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .005]
    r['colliders overlapping'] = len(clash); print('CHECK plan', json.dumps(r, indent=1))
    for c in clash[:8]: print('CLASH', c)
    must(r['exit reached'] and all(r['wardrobe and dresser fronts reached']), 'reach'); must(lost <= 5 and all(ways.values()) and r['exit on the 2.2 m network'], 'ways'); must(not r['colliders in the door zones'] and not clash, 'colliders'); must(min(free) >= 0, 'free zones')
    e = layout['eyes']; must(.3 * L <= -e['z'] <= .55 * L and float(clearance(e['x'], e['z'], boxes)) > .8, 'eyes')


def check_world(layout, by_name, kids):
    names, pts, tris, count, outside = [], [], [], 0, []
    for s in layout['placements'] + layout['moving']:
        mesh = kids[s['piece']][1].data if s['piece'] in kids else by_name[s['piece']].data
        m = np.array(spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co)
        q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; g = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); low, high = g.min(0), g.max(0)
        if low[0] < -W / 2 - .003 or high[0] > W / 2 + .003 or low[2] < -L - .003 or high[2] > .003 or low[1] < -.002 or high[1] > H + .001: outside.append((s['piece'], low.round(3).tolist(), high.round(3).tolist()))
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t)
        pts.append(q); tris.append(t.reshape(-1, 3) + count); names += [s['piece']] * (len(t) // 3); count += len(q)
    must(not outside, 'out of bounds'); print('CHECK outside the room:', outside or 'none')
    pts, tris = np.concatenate(pts), np.concatenate(tris); corner = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1)[tris]; lo, hi = corner.min(1), corner.max(1); owner = np.array(names)
    def within(x0, x1, y0, y1, z0, z1): return sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > z0) & (lo[:, 2] < z1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -T - .051), 'exit zone': within(-1.8, 1.8, .035, 4.1, -L + 4 - 3.649, -L + 4), 'casings': within(-1.6, 1.6, .035, 4.1, -T - .3, -T - .001) + within(-1.6, 1.6, .035, 4.1, -L + T + .001, -L + T + .3),
             'openings': within(-1.19, 1.19, .035, 3.49, -T, 1) + within(-1.19, 1.19, .035, 3.49, -L - 1, -L + T), 'line of Clatter, |x| < 1.5, 0.3 to 4.1 m': within(-1.5, 1.5, .3, 4.1, -L + T + .01, -T - .01)}
    print('CHECK pieces inside', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones or the line of Clatter')
    # What stands on the floor must lie inside a collider.
    loose = {}
    for s in layout['placements']:
        if s['piece'] in ('wall_a', 'wall_b', 'gate', 'bay', 'beam', 'floor', 'lamp', 'shavings', 'toolboard', 'curtain'): continue
        m = np.array(spin(s)); mesh = by_name[s['piece']].data; co = np.array([v.co for v in mesh.vertices]) @ m[:3, :3].T + m[:3, 3]; co = co[(co[:, 2] > .06) & (co[:, 2] < 1.9)]
        worst = max((min(max(b['minX'] - x, x - b['maxX'], b['minZ'] + y, -y - b['maxZ'], 0) for b in layout['colliders']) for x, y in co[:, :2]), default=0)
        if worst > .06: loose[f"{s['piece']} {s['x']} {-s['z']}"] = round(worst, 2)
    print('CHECK standing outside its collider by more than 6 cm:', loose or 'none')
    tops = {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor', 'doorbed', 'crates')}; print('CHECK heights', tops); must(tops['floor'] <= .0301, 'floor')
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, wrong = 3000, PI * (3 - math.sqrt(5)), [], {}
    stand = ((0, 2, 1.7), (-7, 4, 1.7), (6, 5, 1.7), (-2.3, 9, 1.7), (2.3, 9, 1.7), (-6.4, 9, 1.7), (6.5, 12, 1.7), (0, 14, 1.7), (-8.4, 15, 1.7), (-3, 18, 1.7), (-7, 21, 1.7), (3, 20, 1.7), (7, 20, 1.7), (0, 25, 1.7), (-8, 26, 1.7), (7, 25.5, 1.7))
    for at in stand:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d)
            if hit is None:
                t = -at[1] / d.y if d.y < 0 else (L - at[1]) / max(d.y, 1e-6)
                if not (abs(at[0] + d.x * t) < 1.25 and at[2] + d.z * t < 3.55): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    print('CHECK holes in the shell:', len(leaks), 'of', k * len(stand), 'rays', leaks[:4], '| backs of faces met:', {q: (len(v), v[0], v[-1]) for q, v in wrong.items()} or 'none'); must(not leaks, 'holes')
    e = layout['eyes']; there = within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95); print('CHECK room for the eyes, 1.9 m cube:', there or 'free'); must(not there, 'eyes')
    shape = lambda mesh, m: BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons])
    for s in layout['moving']:
        node, mesh = kids[s['piece']]; axis = {'x': (1, 0, 0), 'y': (0, 0, 1), 'z': (0, -1, 0)}[s['axis']]; hits = set(); body = spin(s)
        around = [(o['piece'], shape(by_name[o['piece']].data, spin(o))) for o in layout['placements'] if abs(o['x'] - s['x']) < 3 and abs(o['z'] - s['z']) < 3]
        for i in range(12):
            a = s['swing'] * math.sin(i / 12 * math.tau) if 'swing' in s else i / 12 * math.tau; turned_ = shape(mesh.data, body @ Matrix.Rotation(a, 4, Vector(axis))); hits |= {n for n, t in around if turned_.overlap(t)}
        print(f"CHECK moving {s['piece']}: {s['node']} about {s['axis']} meets", hits or 'nothing')
    shells = [(s, shape(by_name[s['piece']].data, spin(s))) for s in layout['placements'] if s['piece'] not in ('floor', 'wall_a', 'wall_b', 'gate', 'bay')]; cross = {}
    for i, (a, ta) in enumerate(shells):
        for b, tb in shells[i + 1:]:
            if ta.overlap(tb): cross.setdefault(f"{a['piece']} / {b['piece']}", []).append((a['x'], -a['z'], b['x'], -b['z']))
    print('CHECK pieces that touch:', {q: (len(v), v[0]) for q, v in cross.items()} or 'none')
    e_ = Vector((0, 0, 1.6)); print('CHECK heads: turned from their bodies by', [round(BODY - math.degrees(math.atan2(-x, d))) for x, d in PLACES[:8]], 'degrees, each toward x 0, z 0')


def main():
    clock = time.time(); start(7); lib.W, lib.L, lib.H = W, L, H
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN'): return
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); white = '#ffffff'
    lib.MATS = {'matte': material('matte', white, .74), 'metal': material('metal', white, .32, .45), 'glow-lamp': material('glow-lamp', '#ffdca6', .5, emit='#ffcf8a'), 'glow-fire': material('glow-fire', '#ff7a2a', .6, emit='#ff6a1c')}
    make = [lambda: wall('wall_a', 1, False), lambda: wall('wall_b', 2, True), gate, bay, beam, post, floor, shavings, lambda: bench('bench_a', 21, 'a'), lambda: bench('bench_b', 22, 'b'), lathe_, stove, rack, lambda: doors('doors_a', 52), lumber, papers, plates, toolboard,
            curtain, sewing, doorbed, crates, hoist, chairs, lamp, figures]
    pieces = [f() for f in make]; kids = {}
    for name, f, node in (('wheel', wheel, 'wheel_turn'), ('chandelier', chandelier, 'chandelier_swing')):
        mesh = f(); body, e = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None)
        for o in (body, e): bpy.context.scene.collection.objects.link(o)
        e.parent, mesh.parent = body, e; pieces.append(body); kids[name] = (node, mesh)
    print(f'TIME modelled {time.time() - clock:.0f} s'); bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    if not os.environ.get('FAST'): kit.drop_unseen(layout, by_name, boxes, ('wall_a', 'wall_b', 'gate', 'floor', 'bay', 'shavings', 'lamp', 'wheel', 'chandelier')); print(f'TIME trimmed {time.time() - clock:.0f} s')
    out = os.path.join(DRAFT, 'workshop.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0; count = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
    for obj in pieces:
        n = used.count(obj.name); part = kids[obj.name][1] if obj.name in kids else obj; t, mats = count(part), [m.name for m in part.data.materials]
        total += n * t; calls += len(mats) * (n if obj.name in kids else 1); print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(part.data.vertices)} corners, {"+".join(mats)}{" (moving)" if obj.name in kids else ""}')
    size = os.path.getsize(out); print(f'TOTAL {total} triangles, {calls} draw calls (every moving copy counted), {size / 1e6:.3f} MB, {len(pieces)} pieces')
    must(total <= 100000 and calls <= 40 and size < 1.2e6, 'budget'); must(len(layout['lights']) <= 8 and len(layout['moving']) <= 4, 'counts')
    kit.check_file(out, layout); check_world(layout, by_name, kids)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed', f'| {time.time() - clock:.0f} s')
    if not BAD:
        with open(os.path.join(DRAFT, 'workshop-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('workshop.glb', 'workshop-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", kids[s['piece']][1].data if s['piece'] in kids else by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in list(bpy.data.objects):
        if '.' not in obj.name: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene['layout'] = json.dumps({k: layout[k] for k in ('lights', 'wardrobes', 'dressers', 'eyes')})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'workshop.blend'), compress=True)


if __name__ == '__main__':
    main()
