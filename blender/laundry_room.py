"""The Laundry: the hotel's basement wash house, its plan and its checks. Run with

    blender --background --factory-startup --threads 3 --python blender/laundry_room.py

Same conventions as library.py, exit_room.py and kitchen_room.py, whose builder and helpers are reused: pieces are modelled at the
origin (metres, Z up, front toward -Y = +Z in the game); the plan is in game coordinates with d = distance from the entrance.
Inside `p.wall()` coordinates are (x right, y up, z toward the viewer).
"""
import json
import os
import shutil
import struct
import sys
import tempfile
import time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import exit_room as ex
import kitchen_room as kit
from library import *
from exit_room import disc, quad, rivets, handwheel, spin
from kitchen_room import Bit, blob, sack, must, BAD

W, L, H = lib.W, lib.L, lib.H = 18.0, 30.0, 5.2
T, IN = .3, 8.7                       # walls stand 0.3 m inside the boundary
PI, STEP = math.pi, lib.STEP
BRICK, MORTAR, WASH, STONE, SLAB = rgb('#5c3226'), rgb('#26221e'), rgb('#8b8a80'), rgb('#5a5a56'), rgb('#3a3e40')
IRON, BLACK, STEEL, COPPER, GOLD = rgb('#363a3d'), rgb('#17181a'), rgb('#7f8688'), rgb('#a5552f'), rgb('#a8843c')
PINE, OAK, WICKER, SOAP, SACK = rgb('#7c5c3a'), rgb('#54382a'), rgb('#7a5c38'), rgb('#9a8a4e'), rgb('#8a7a5c')
SHEET, GREY, GOWN = rgb('#c3c6c4'), rgb('#6b6f6c'), rgb('#15161a')
LINE, HEM = 2.27, .35                 # height of the drying lines and of the lower edge of the sheets
DRAFT = os.path.join(tempfile.gettempdir(), 'laundry-room-draft')


class Lot(Bit):
    def done(self, reach=.45, floor=.25, lamps=(), dirt=1.0, shiny=False):
        self.mats = [{'brass': 'metal' if shiny else 'matte', 'iron': 'matte'}.get(m, m) for m in self.mats]
        return ex.weld(self.build(reach, floor, lamps), dirt)


# ---------------------------------------------------------------- the shell: brick, whitewash, stone
def coat(seed, low=1.0):
    """Whitewash that has come off in patches: gives the colour of the brick at a place."""
    def tone(x, y):
        q = Vector((x * .62 + seed * 3.1, y * .62, seed * 1.7))
        bare = noise.fractal(q, 1.0, 2.0, 2) + .5 * max(0, low - y) - .12 * max(0, y - 2.2) + rng.uniform(-.05, .05)
        damp = min(1, max(0, noise.fractal(q * .7 + Vector((9, 4, 2)), 1.0, 2.0, 3) * 1.6 + .2))
        thin = min(1, max(0, (bare - .16) / .2)); red = BRICK * rng.uniform(.6, 1.1) * (1 - .3 * damp)
        t = WASH * rng.uniform(.86, 1.05) * (1 - .45 * damp) * (np.array([.86, 1.0, .88]) if y < 1.4 and damp > .5 else 1)
        return t * (1 - thin) + red * thin
    return tone


def courses(p, x0, x1, y0, y1, z, tone, w=.46, h=.165, keep=None, g=.008):
    y, row = y0, 0
    while y < y1 - .03:
        top, x = min(y + h, y1), x0 - (w / 2 if row % 2 else 0)
        while x < x1 - .02:
            a, b = max(x, x0), min(x + w, x1)
            if b - a > .05 and (keep is None or keep((a + b) / 2, (y + top) / 2)): quad(p, a + g, b - g, y + g, top - g, z, tone((a + b) / 2, (y + top) / 2))
            x += w
        y, row = top, row + 1


def pipes(p, x0, x1, seed):
    """Two sweating pipes high under the vault, their drops, and the runs they have left on the wall."""
    k = random.Random(seed)
    for y, z, r, t in ((3.60, .20, .055, COPPER * .75), (3.79, .36, .038, IRON * 1.5)):
        p.pipe([(x0, y, z), (x1, y, z)], r, t, 6)
        with p.moved((x0 + .7 + (z > .3) * 1.1, y, z), (0, 90, 0)): p.turn([(r, -.045, .8), (r * 1.45, -.04, .8), (r * 1.45, .04, 1.4), (r, .045, 1.2)], t, 7)
        for _ in range(5):
            x = k.uniform(x0 + .1, x1 - .1)
            with p.moved((x, y - r - .03, z), (-90, 0, 0)): p.turn([(0, -.022, 1.2), (.009, -.008, 1.6), (0, .03, 1.6)], STEEL * 1.3, 4)
    for _ in range(6):
        x, w, low = k.uniform(x0 + .2, x1 - .2), k.uniform(.010, .026), k.uniform(1.9, 3.1)
        p.face([(x - w * .2, low, .004), (x + w * .2, low, .004), (x + w, 3.5, .004), (x - w, 3.5, .004)], [WASH * .5, WASH * .5, WASH * .25, WASH * .25], False)


def wall(name, kind, seed):
    """3 m of side wall. Everything on it is flat, because furniture stands against it."""
    rng.seed(seed); noise.seed_set(seed); p = Lot(name)
    with p.wall((0, -T, 0)):
        quad(p, -1.5, 1.5, .2, 3.75, -.012, MORTAR)
        courses(p, -1.5, 1.5, .30, 3.6, 0, coat(seed))
        for x in (-1.5, -.5, .5): p.box((.985, .3, .05), (x + .5, .15, .025), STONE * rng.uniform(.6, .9), 'BD')
        pipes(p, -1.5, 1.5, seed)
        for x in (-.95, .95): p.box((.045, .4, .02), (x, 3.62, .01), IRON, 'BDF'); p.box((.045, .03, .4), (x, 3.52, .2), IRON, 'B')
        if kind == 'vent':
            p.sweep(rect(.7, .34, .1, 3.0), [(.05, 0), (.05, .02, 1.2), (0, .03, 1.5), (0, -.008, .6)], IRON * 1.2, cap=.12)
            for k in range(5): p.box((.66, .025, .012), (.1, 2.88 + k * .06, .008), IRON * 1.4, 'BLR')
        else:  # a line of iron pegs nobody uses any more
            p.box((1.5, .1, .022), (.2, 2.42, .011), OAK, 'B')
            for k in range(6): p.pipe([(-.45 + k * .26, 2.42, .02), (-.45 + k * .26, 2.41, .075), (-.45 + k * .26, 2.45, .09)], .009, IRON * 1.6, 3)
    return p.done(.35, .3, dirt=.8)


def end():
    """End wall beside the middle aisle, 5.9 m wide: a blind arch in whitewashed brick."""
    rng.seed(23); noise.seed_set(23); p = Lot('end'); c, wide = .15, 1.7
    into = lambda x, y, m=0: abs(x + c) < wide + m and (y < 2.2 or ((x + c) / (wide + m)) ** 2 + ((y - 2.2) / (1.3 + m)) ** 2 < 1)
    with p.wall((0, -T, 0)):
        quad(p, -2.95, 2.95, 0, 5.18, -.012, MORTAR)
        courses(p, -2.95, 2.95, .3, 4.95, 0, coat(5), keep=lambda x, y: not into(x, y, .24))
        dark = coat(8, 1.6); courses(p, -wide - c, wide - c, .3, 3.5, -.008, lambda x, y: dark(x, y) * .55, keep=lambda x, y: into(x, y, -.05))
        for k in range(15):
            a, b = (k + .06) / 15 * PI, (k + .94) / 15 * PI
            p.face([(-c + q * math.cos(t), 2.2 + r * math.sin(t), .02) for q, r, t in ((wide, 1.3, a), (wide + .24, 1.54, a), (wide + .24, 1.54, b), (wide, 1.3, b))], BRICK * rng.uniform(.7, 1.2))
        for s in (-1, 1):
            for k in range(11): quad(p, *sorted((-c + s * wide, -c + s * (wide + .24))), .3 + k * .173 + .008, .3 + (k + 1) * .173 - .008, .02, BRICK * rng.uniform(.65, 1.15))
        for k in range(6): p.box((.97, .3, .05), (-2.46 + k * .983, .15, .025), STONE * rng.uniform(.6, .9), 'BD')
    return p.done(.35, .3, dirt=.8)


def gate():
    """The middle 6.2 m of both end walls. The game's casing goes over the opening."""
    rng.seed(6); noise.seed_set(6); p = Lot('gate')
    with p.wall((0, -T, 0)):
        for x0, x1, y0, y1 in ((-3.1, -1.2, 0, 3.5), (1.2, 3.1, 0, 3.5), (-3.1, 3.1, 3.5, 5.18)): quad(p, x0, x1, y0, y1, -.012, MORTAR)
        courses(p, -3.1, 3.1, .3, 5.15, 0, coat(11), keep=lambda x, y: abs(x) > 1.44 or y > 3.94)
        for s in (-1, 1):
            p.face([(s * 1.2, 0, 0), (s * 1.2, 0, -T), (s * 1.2, 3.5, -T), (s * 1.2, 3.5, 0)][::1 if s < 0 else -1], MORTAR)
            p.box((1.2, .3, .05), (s * 2.21, .15, .025), STONE * .75, 'BD')
        p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, -T), (-1.2, 3.5, -T)][::-1], MORTAR)
    return p.done(.35, .3, dirt=.8)


def arc(half, spring, crown):
    rise = crown - spring; r = (half * half + rise * rise) / (2 * rise)
    return r, crown - r, math.asin(half / r)
VAULTS = [(-6.06, *arc(2.64, 3.5, 4.85)), (0, *arc(2.78, 3.5, 5.1)), (6.06, *arc(2.64, 3.5, 4.85))]
AR, AZ, AA = arc(2.68, 2.62, 3.44)
under = lambda y: 2.62 if abs(y) >= 2.68 else AZ + math.sqrt(AR * AR - y * y)


def bay():
    """6 m of the cellar: three whitewashed barrel vaults on two arcades."""
    rng.seed(9); noise.seed_set(9); p = Lot('bay')
    for v, (cx, r, z, a0) in enumerate(VAULTS):
        spot = lambda a, y, o=0: (cx + (r + o) * math.sin(a), y, z + (r + o) * math.cos(a))
        skin, m = coat(30 + v, -1), round(2 * a0 * r / .29)
        for i in range(9):
            a, b = -a0 + 2 * a0 * i / 9, -a0 + 2 * a0 * (i + 1) / 9; p.face([spot(a, -3, .035), spot(a, 3, .035), spot(b, 3, .035), spot(b, -3, .035)], MORTAR)
        for i in range(m):
            a, b = -a0 + 2 * a0 * (i + .035) / m, -a0 + 2 * a0 * (i + .965) / m
            y = -3 - (.36 if i % 2 else 0)
            while y < 2.98:
                c, d = max(-3, y), min(3, y + .72); p.face([spot(a, c + .008), spot(a, d - .008), spot(b, d - .008), spot(b, c + .008)], skin((c + d) / 2, i * .27) * .9); y += .72
    ys = [-3, -2.68] + [2.68 * math.sin(PI / 2 * (k / 6 - 1)) for k in range(1, 12)] + [2.68, 3]
    for s in (-1, 1):
        for x, way in ((s * 2.78, -s), (s * 3.42, s)):
            for y0, y1 in zip(ys, ys[1:]):
                t = WASH * rng.uniform(.6, .85); q = [(x, y0, under(y0)), (x, y1, under(y1)), (x, y1, 3.53), (x, y0, 3.53)]; p.face(q[::way], [c * u for c, u in zip([t] * 4, (.8, .8, 1, 1)[::way])])
            for k in range(17):  # the arch ring
                a, b = -AA + 2 * AA * (k + .06) / 17, -AA + 2 * AA * (k + .94) / 17; o = x + way * .018
                p.face([(o, r_ * math.sin(t), AZ + r_ * math.cos(t)) for r_, t in ((AR, a), (AR, b), (AR + .26, b), (AR + .26, a))][::way], BRICK * rng.uniform(.65, 1.2) if k % 5 else WASH * .7)
        for y0, y1 in zip(ys, ys[1:]): a, b = sorted((s * 2.78, s * 3.42)); p.face([(a, y0, under(y0)), (a, y1, under(y1)), (b, y1, under(y1)), (b, y0, under(y0))], BRICK * rng.uniform(.55, .85))
    return p.done(.6, .35, dirt=.7)


def frame():
    """Two brick piers, their pilasters on the side walls and the ribs between them, with the hooks for a drying line."""
    rng.seed(12); noise.seed_set(12); p = Lot('frame')
    for cx, r, z, a0 in VAULTS:
        n = 19; o = r - .11
        for i in range(n):
            a, b = -a0 + 2 * a0 * i / n, -a0 + 2 * a0 * (i + 1) / n; g = .0035
            t = (BRICK if i % 6 else WASH * .8) * rng.uniform(.7, 1.15)
            lo = lambda c, y: (cx + o * math.sin(c), y, z + o * math.cos(c)); hi = lambda c, y: (cx + (r + .02) * math.sin(c), y, z + (r + .02) * math.cos(c))
            p.face([lo(a + g, -.24), lo(a + g, .24), lo(b - g, .24), lo(b - g, -.24)], t)
            p.face([lo(a, -.24), lo(b, -.24), hi(b, -.24), hi(a, -.24)], t * .8); p.face([lo(b, .24), lo(a, .24), hi(a, .24), hi(b, .24)], t * .8)
    for s in (-1, 1):
        with p.moved((s * 3.1, 0, 0)):
            p.sweep(rect(.78, .78), [(0, 0), (0, .36), (-.03, .41, 1.4), (-.075, .42, 1.2)], STONE * .8)
            for turn in range(0, 360, 90):
                with p.moved(rot=(0, 0, turn)), p.wall((0, -.32, 0)):
                    quad(p, -.32, .32, .4, 2.46, -.008, MORTAR); courses(p, -.32, .32, .42, 2.46, 0, coat(40 + turn / 90 + s, 1.5), .32, .17)
            p.sweep(rect(.64, .64), [(-.01, 2.42, .7), (.05, 2.47, 1.3), (.05, 2.54), (.09, 2.58, 1.4), (.09, 2.63, 1.2), (-.02, 2.655, 1.2)], STONE)
            for w in (-1, 1): p.box((.04, .1, .1), (w * .335, 0, LINE), IRON, ''); p.pipe([(w * .35, 0, LINE + .03), (w * .4, 0, LINE + .035), (w * .41, 0, LINE - .01), (w * .36, 0, LINE - .025)], .011, IRON * 1.6, 4)
        with p.wall((s * 8.54, 0, 0), -90 * s):
            quad(p, -.3, .3, .3, 3.55, -.008, MORTAR); courses(p, -.3, .3, .3, 3.5, 0, coat(50 + s, 1.5), .3, .17); p.box((.66, .3, .05), (0, .15, .02), STONE * .8, 'BD')
            for w in (-1, 1): p.face([(w * .3, .3, 0), (w * .3, .3, -.17), (w * .3, 3.55, -.17), (w * .3, 3.55, 0)][::w], BRICK * .6)
    return p.done(.4, .3, dirt=.8)


def floor():
    """6 x 6 m of worn wet flagstones."""
    rng.seed(14); noise.seed_set(14); p = Lot('floor')
    quad(p, -3, 3, -3, 3, .002, BLACK * .6, False); y, row = -3.0, 0
    while y < 2.99:
        d = (.75, .9, .6, .75)[row % 4]; x = -3.0
        while x < 2.99:
            w = min(rng.uniform(.8, 1.35), 3 - x); w = 3 - x if 3 - x - w < .4 else w; g, t = .009, SLAB * rng.uniform(.72, 1.2) * (np.array([1.1, 1.0, .9]) if rng.random() < .3 else 1)
            tone = lambda a, b: t * (1 - .55 * min(1, max(0, noise.fractal(Vector((a * .8, b * .8, 4)), 1, 2, 3) * 1.5 + .2)))
            c = [rng.uniform(.02, .06) if rng.random() < .8 else rng.uniform(.08, .16) for _ in range(4)]
            a0, a1, b0, b1 = x + g, x + w - g, y + g, y + d - g
            pts = [(a0 + c[0], b0), (a1 - c[1], b0), (a1, b0 + c[1]), (a1, b1 - c[2]), (a1 - c[2], b1), (a0 + c[3], b1), (a0, b1 - c[3]), (a0, b0 + c[0])]
            p.face([(u, v, .012) for u, v in pts], [tone(u, v) for u, v in pts], False); x += w
        y += d; row += 1
    return p.done(.12, .6, dirt=.5)


def drain(corner=False):
    """Half a metre of the drain channel; its course shows the way to the exit."""
    rng.seed(15); p = Lot('drain_corner' if corner else 'drain').metal(); water, kerb = rgb('#0b1213'), STONE * 1.1
    if corner:
        p.sweep(rect(.5, .5), [(0, .012), (0, .026), (-.09, .027, 1.2), (-.10, .015, .5)], kerb, cap=.02)
        for k in range(5): p.box((.31, .022, .008), (0, -.12 + k * .06, .021), IRON * 1.6, 'DLR')
        p.box((.03, .31, .008), (0, 0, .0215), IRON * 1.6, 'DFB')
    else:
        for s in (-1, 1): a, b = sorted((s * .155, s * .245)); [p.face([(a, y0, .027), (b, y0, .027), (b, y1, .027), (a, y1, .027)], kerb * rng.uniform(.75, 1.15), False) for y0, y1 in ((-.245, -.01), (.01, .245))]
        quad(p, -.158, .158, -.25, .25, .015, water, False)
        for k in range(4): p.box((.315, .026, .006), (0, -.19 + k * .125, .021), IRON * 1.5, 'DLRFB', False)
    return p.done(.1, .7, dirt=.3)


# ---------------------------------------------------------------- cloth
def hang(p, w, top=LINE, hem=HEM, seed=1, nx=34, ny=8, amp=.05, tone=SHEET, pegs=5, x=0.0, stain=1.0, ways=(1, -1)):
    """One pegged cloth, seen from both sides: long folds that open toward the hem, sagging between its pegs."""
    k = random.Random(seed); ph = [k.uniform(0, 6.28) for _ in range(6)]; n1, n2, bow = w * k.uniform(1.9, 2.5), w * k.uniform(.6, .95), k.uniform(-.05, .05)
    rows, tones = [], []
    for j in range(ny + 1):
        t = (j / ny) ** 1.1; pts, cols = [], []
        for i in range(nx + 1):
            u = i / nx - .5
            f = .6 * math.sin(math.tau * n1 * u + ph[0] + 1.1 * math.sin(4.3 * u + ph[1]) + .35 * t) + .55 * math.sin(math.tau * n2 * u + ph[2] - .5 * t)
            y = amp * (.3 + .8 * t) * f + bow * math.sin(PI * (u + .5)) * math.sin(PI * t * .8)
            scallop = .034 * abs(math.sin(PI * (u + .5) * (pegs - 1))) * (1 - t) ** 5
            z = top - (top - hem) * t - scallop + (.018 * math.sin(5 * u + ph[3]) + .008 * f) * t
            pts.append((x + u * w * (1 + .012 * math.sin(3 * t + ph[4])), y, z))
            old = min(1, max(0, noise.fractal(Vector((u * w * .9 + seed, t * 1.6, seed * .7)), 1, 2, 3) * 1.5 + .05)) * .5 + .45 * max(0, t - .78) / .22
            cols.append(tone * (.98 - .16 * f) * (1 - .42 * old * stain) * (1 - .10 * old * stain * np.array([0, .4, 1.4])))
        rows.append(pts); tones.append(cols)
    for way in ways:
        ids = [p.add(a, b if way > 0 else [c * .94 for c in b]) for a, b in zip(rows, tones)]
        for a, b in zip(ids, ids[1:]):
            for i in range(nx): p.tie((b + i, b + i + 1, a + i + 1, a + i)[::way])
    for i in range(pegs if 1 in ways else 0):
        q = rows[0][round(i / (pegs - 1) * nx)]; p.box((.016, .034, .085), (min(max(q[0], x - w / 2 + .03), x + w / 2 - .03), q[1] * .4, top - .012), PINE * 1.2, '')


def sheet(name, seed, nx=34): rng.seed(seed); noise.seed_set(seed); p = Lot(name); p.mat = 'cloth'; hang(p, 2.5, seed=seed, nx=nx); return p.done(.3, .35, dirt=.12)


def sway():
    """A sheet that moves by itself: origin on its line."""
    noise.seed_set(77); p = Lot('sway_mesh'); p.mat = 'cloth'; hang(p, 2.46, 0, HEM - LINE, 77, 34, 8, .065); return p.done(.3, .4, dirt=.12)


def towels():
    p = Lot('towels'); noise.seed_set(5); p.mat = 'cloth'
    hang(p, .62, hem=.92, seed=3, nx=9, ny=6, amp=.028, tone=SHEET * .9, pegs=3, x=-.33); hang(p, .56, hem=1.12, seed=8, nx=8, ny=6, amp=.028, tone=rgb('#7d8f98'), pegs=3, x=.33)
    for y in (1.06, 1.12):  # woven stripes
        for s in (-1, 1): p.face([(-.62, s * .034, y), (-.04, s * .034, y), (-.04, s * .034, y + .025), (-.62, s * .034, y + .025)][::-s], rgb('#5b2528'), False)
    return p.done(.25, .4, dirt=.15)


def pillows():
    """Pillow cases, hung by their closed end; the open ends gape."""
    p = Lot('pillows'); noise.seed_set(6); p.mat = 'cloth'
    for k in range(3):
        x, r, tone = -.66 + k * .66, random.Random(60 + k), SHEET * (.88 + .08 * k); n, rows = 12, []
        for t in (0, .12, .45, .8, 1):
            deep = .012 + .075 * t ** .7
            rows.append(p.add([(x + .275 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)) * (1 - .03 * t), deep * math.sin(a) * (1 + .3 * math.sin(3 * a + k)), LINE - .86 * t - (.02 * math.sin(a * 2) if t else .0)) for a in (i / n * math.tau for i in range(n))], [tone * (1.02 - .16 * t) * r.uniform(.92, 1.05) for _ in range(n)]))
        for a, b in zip(rows, rows[1:]):
            for i in range(n): j = (i + 1) % n; p.tie((b + i, b + j, a + j, a + i))
        first = p.add([(x + .27 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), .08 * math.sin(a), LINE - .82) for a in (i / n * math.tau for i in range(n))], [GREY * .25] * n); p.tie([first + n - 1 - i for i in range(n)])
        for u in (-.24, 0, .24): p.box((.016, .034, .085), (x + u, 0, LINE - .012), PINE * 1.2, '')
    return p.done(.25, .4, dirt=.15)


def dress(p, flat=1.0, long=1.42, n=20):
    """The maid's uniform, empty: origin between the shoulders, everything hangs below."""
    cut = [(.012, .055, .05, 1), (-.02, .13, .06, 1.2), (-.05, .185, .075, 1.1), (-.14, .195, .10, 1), (-.30, .165, .11, .9), (-.42, .135, .095, .7), (-.47, .16, .11, 1.1), (-.62, .225, .155, 1), (-.95, .30, .205, .9), (-long, .365, .25, .8)]
    def ring(z, a, b, t, o=1.0, arcs=None, tone=GOWN):
        spots, cols = [], []
        for ang in (arcs or [i / n * math.tau for i in range(n)]):
            pleat = 1 + (.075 * math.cos(ang * 10) * min(1, max(0, (-z - .44) / .3)))
            spots.append((a * o * pleat * math.sin(ang), -b * flat * o * pleat * math.cos(ang), z)); cols.append(tone * t * (1 + .5 * (pleat - 1) / .075))
        return p.add(spots, cols)
    rows = [ring(*c) for c in cut]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((b + i, b + j, a + j, a + i))
    low = ring(-long + .02, .355, .24, .15); p.tie([low + n - 1 - i for i in range(n)])
    white = SHEET * .95
    def panel(cuts, half, m, o):
        rows = [ring(z, a, b, .95 if k else 1.1, o, [math.radians(half_ * (2 * i / m - 1)) for i in range(m + 1)], white) for k, ((z, a, b, _), half_) in enumerate(zip(cuts, half))]
        for a, b in zip(rows, rows[1:]):
            for i in range(m): p.tie((b + i, b + i + 1, a + i + 1, a + i))
    panel([(-.475, .165, .115, 1), *cut[7:9], (-long + .14, .345, .238, 1)], (62, 58, 56, 54), 10, 1.05)     # apron
    panel([(-.12, .197, .102, 1), cut[4], (-.44, .142, .1, 1)], (24, 26, 34), 4, 1.06)                       # bib
    panel([(-.43, .145, .105, 1), (-.475, .168, .118, 1)], (180, 180), 14, 1.07)                             # band
    panel([(.02, .06, .055, 1), (-.05, .115, .085, 1)], (180, 180), 12, 1.08)                                # collar
    for s in (-1, 1):
        p.pipe([(s * .165, 0, -.055), (s * .235, 0, -.09), (s * .265, -.005, -.19), (s * .262, -.015, -.31), (s * .272, -.03, -.50), (s * .268, -.045, -.60)], lambda t: (.05 + .04 * math.sin(PI * min(1, t * 1.9))) if t < .5 else .052 - .012 * t, GOWN * 1.05, 7)
        p.pipe([(s * .268, -.045, -.595), (s * .268, -.05, -.655)], .049, white, 7); p.face([(s * .268 + .044 * math.cos(a), -.05 + .044 * math.sin(a), -.65) for a in (k / 6 * math.tau for k in range(6))][::-1], BLACK, False)


def uniform():
    p = Lot('uniform'); p.mat = 'cloth'
    with p.moved((0, 0, LINE - .15)): dress(p, .72, 1.46)
    p.pipe([(-.15, 0, LINE - .165), (0, 0, LINE - .10), (.15, 0, LINE - .165)], .011, PINE, 3)
    p.pipe([(0, 0, LINE - .1), (0, 0, LINE - .02), (.02, 0, LINE + .018), (0, 0, LINE + .03), (-.018, 0, LINE + .01)], .006, IRON * 1.6, 3)
    return p.done(.3, .35, dirt=.15)


def line():
    p = Lot('line'); p.pipe([(x, 0, LINE + .012 - .02 * (1 - math.cos(math.tau * x / 5.6)) / 2) for x in np.linspace(-8.7, 8.7, 13)], .008, SACK * .8, 3)
    for s in (-1, 1): p.box((.03, .12, .12), (s * 8.685, 0, LINE + .01), IRON, 'B')
    return p.done(.1, .6, dirt=.3)


def prop():
    """The forked pole that carries a line between the walls."""
    p = Lot('prop'); p.box((.055, .055, LINE - .06), (0, 0, (LINE - .06) / 2), PINE * .7, 'D')
    for s in (-1, 1): p.pipe([(0, 0, LINE - .1), (0, s * .045, LINE - .02), (0, s * .05, LINE + .05)], .017, PINE * .8, 4)
    p.box((.5, .07, .05), (0, 0, .025), PINE * .55, 'D'); p.box((.07, .5, .05), (0, 0, .025), PINE * .55, 'D')
    return p.done(.2, .4)


def person():
    """The sheet with somebody in it. Solved like a real cloth: a skin under tension over a standing body, which is then taken away."""
    rng.seed(66); noise.seed_set(66); res = .0125; w = 2.6
    xs, zs = np.arange(-w / 2, w / 2 + res / 2, res), np.arange(HEM, LINE + res / 2, res); X, Z = np.meshgrid(xs, zs); body = np.full(X.shape, -1.0)
    def lump(x, z, rx, rz, deep, r):
        nonlocal body
        q = ((X - x) / rx) ** 2 + ((Z - z) / rz) ** 2; body = np.maximum(body, np.where(q < 1, deep + r * np.sqrt(np.maximum(0, 1 - q)), -1))
    def limb(a, b, r0, r1, n=26):
        for t in np.linspace(0, 1, n): x, z, y = (np.array(a) * (1 - t) + np.array(b) * t); r = r0 + (r1 - r0) * t; lump(x, z, r, r, y, r)
    lump(0, 1.615, .078, .115, .13, .095); lump(0, 1.535, .046, .05, .165, .055); lump(0, 1.655, .062, .022, .185, .045); limb((0, 1.64, .20), (0, 1.585, .232), .011, .017, 9)
    limb((-.185, 1.40, .09), (.185, 1.40, .09), .075, .075); lump(0, 1.24, .185, .21, .07, .135); lump(0, .99, .165, .20, .06, .115)
    for s in (-1, 1):
        limb((s * .10, .93, .07), (s * .115, .57, .115 + .035 * s), .09, .066); limb((s * .115, .57, .115 + .035 * s), (s * .12, .30, .07 + .02 * s), .064, .055)
        limb((s * .215, 1.39, .09), (s * .335, 1.11, .13), .058, .046); limb((s * .335, 1.11, .13), (s * .262, 1.335, .235), .046, .033)
        lump(s * .258, 1.395, .046, .052, .245, .034)
        for k, (lean, long) in enumerate(((-20, .082), (-6, .098), (8, .092), (23, .074))):
            a = math.radians(lean) * s; x0 = s * (.258 + (k - 1.5) * .021); limb((x0, 1.43, .258), (x0 + math.sin(a) * long, 1.43 + math.cos(a) * long, .268), .0115, .0095, 9)
        limb((s * .222, 1.385, .255), (s * .172, 1.435, .262), .013, .010, 7)
    h = np.zeros_like(X)
    for n in range(3600):  # the skin: every point is the mean of its neighbours, unless the body holds it
        side = (np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 2; up = np.vstack([h[1:2], h[:-1]]); down = np.vstack([h[1:], h[-1:]])
        h = np.maximum((.16 * side + .42 * (up + down)) * .9991, body); h[-1] = 0; h[:, 0] = h[:, -1] = 0
        h = np.maximum(h, 0)
    wet = np.maximum(body, 0)
    for n in range(260): wet = np.maximum((np.roll(wet, 1, 1) + np.roll(wet, -1, 1) + np.vstack([wet[1:2], wet[:-1]]) + np.vstack([wet[1:], wet[-1:]])) * .25 * .982, body)  # the same cloth, clinging
    h = .60 * h + .40 * np.maximum(wet, 0)
    dent = lambda x, z, sx, sz, d: d * np.exp(-((X - x) / sx) ** 2 - ((Z - z) / sz) ** 2)
    h -= dent(-.034, 1.622, .019, .015, .026) + dent(.034, 1.622, .019, .015, .026) + dent(0, 1.533, .022, .017, .030)
    free = np.clip(1.15 - h / .10, 0, 1); fold = .046 * (.3 + .8 * (LINE - Z) / 1.9) * (np.sin(X * 15 + 1.2 * np.sin(X * 3.1)) * .6 + .5 * np.sin(X * 5.2 + 1)); h = h + fold * free
    h += .011 * (1 - free) * np.sin(X * 38 + 5 * np.sin(Z * 2.3) + Z * 6) * np.clip((1.30 - Z) / .3, 0, 1)  # drawn creases below the hands
    soft = h.copy()
    for n in range(44): soft = (np.roll(soft, 1, 1) + np.roll(soft, -1, 1) + np.vstack([soft[1:2], soft[:-1]]) + np.vstack([soft[1:], soft[-1:]])) * .25
    hollow = 1 - .42 * np.clip((soft - h) / .022, 0, 1) + .10 * np.clip((h - soft) / .02, 0, 1)
    def at(x, z, h=h):
        i, j = min(max((x + w / 2) / res, 0), len(xs) - 1.001), min(max((z - HEM) / res, 0), len(zs) - 1.001); a, b = int(i), int(j); u, v = i - a, j - b
        return (h[b, a] * (1 - u) + h[b, a + 1] * u) * (1 - v) + (h[b + 1, a] * (1 - u) + h[b + 1, a + 1] * u) * v
    p = Lot('person'); p.mat = 'cloth'
    def lay(cols, rows, way):
        ids = []
        for j, z in enumerate(rows):
            ids.append(p.add([(x, -at(x, z), z - .03 * abs(math.sin(PI * (x / w + .5) * 4)) * max(0, 1 - (LINE - z) / .25)) for x in cols], [SHEET * at(x, z, hollow) * (.92 - .35 * max(0, (.75 - z)) - .10 * abs(noise.noise(Vector((x * 2, z * 2, 1))))) for x in cols]))
        for a, b in zip(ids, ids[1:]):
            for i in range(len(cols) - 1): p.tie((b + i, b + i + 1, a + i + 1, a + i)[::way])
    lay([*np.linspace(-1.3, -.44, 12), *np.linspace(-.39, -.175, 13), *np.linspace(-.15, .15, 18), *np.linspace(.175, .39, 13), *np.linspace(.44, 1.3, 12)],
        [*np.linspace(LINE, 1.80, 6), *np.linspace(1.765, 1.32, 28), *np.linspace(1.26, HEM, 13)], 1)
    for x in (-1.26, -.65, 0, .65, 1.26): p.box((.016, .034, .085), (x, 0, LINE - .012), PINE * 1.2, '')
    front = p.done(.22, .16, dirt=.08); p = Lot('person_back'); p.mat = 'cloth'  # apart, so that the two sides do not darken each other
    lay([*np.linspace(-1.3, -.42, 8), *np.linspace(-.36, .36, 21), *np.linspace(.42, 1.3, 8)], [*np.linspace(LINE, 1.80, 4), *np.linspace(1.75, 1.3, 12), *np.linspace(1.22, HEM, 7)], -1)
    return join([front, p.done(.22, .16, dirt=.08)], 'person')


BULB = (0, 0, 1.28)   # the warm lamp in the piece 'lampstand'
def lampstand():
    """A lounge lamp that has no business down here, and a dress form in uniform between it and the sheet (0.6 m in front)."""
    p = Lot('lampstand')
    p.turn([(.17, 0, .7), (.17, .025, 1.3), (.05, .05), (.02, .10), (.028, .3, 1.3), (.014, .36), (.014, .82), (.03, .87, 1.4), (.012, .92), (.012, 1.12)], GOLD * .7, 9)
    p.mat = 'glow-warm'; p.turn([(.235, 1.12), (.20, 1.24), (.13, 1.44)], STONE, 14); p.turn([(0, 1.48, 1), (.13, 1.44, 1)][::-1], STONE, 14)
    p.mat = 'matte'; p.turn([(.24, 1.11, .8), (.243, 1.135, 1.4)], WICKER, 14)
    for k in range(14): a = (k + .5) / 14 * math.tau; p.face([(.238 * math.cos(a - .1), .238 * math.sin(a - .1), 1.115), (.238 * math.cos(a), .238 * math.sin(a), 1.06), (.238 * math.cos(a + .1), .238 * math.sin(a + .1), 1.115)][::-1], WICKER * .8, False)
    with p.moved((0, -.60, 0)):
        with p.moved((0, 0, 1.52)):
            dress(p, .9, 1.17); p.turn([(.05, 0, .8), (.043, .055, 1), (.05, .075, 1.3), (.02, .1, 1.3), (0, .105, 1.3)], WICKER * 1.2, 8)
        p.pipe([(0, 0, .1), (0, 0, .4)], .02, OAK, 5)
        for k in range(3): a = k / 3 * math.tau + .5; p.pipe([(0, 0, .16), (.16 * math.cos(a), .16 * math.sin(a), .10), (.27 * math.cos(a), .27 * math.sin(a), .015)], .017, OAK, 4)
    return p.done(.3, .3, [((0, -.05, 1.25), np.array([1.5, .85, .38]), .8, 1.3)], .4)


GAP = 1.2             # from the shadow sheet to the lamp
def shadow(stand):
    """The sheets before the lamp. The shadow is thrown by the dress form itself, ray by ray, and painted into the cloth. Their front
    faces carry normals that look BACK at the lamp, so the lamp lights them through, and they go dark when it goes out."""
    noise.seed_set(88); p = Lot('shadow'); p.mat = 'cloth'; mesh = stand.data
    tree = BVHTree.FromPolygons([v.co + Vector((0, GAP, 0)) for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons if f.center.y < -.35])
    k = random.Random(8); lamps = [Vector((BULB[0] + .06 * math.cos(i * 2.4) * math.sqrt(i / 9), GAP, BULB[2] - .03 + .06 * math.sin(i * 2.4) * math.sqrt(i / 9))) for i in range(9)]
    warm = SHEET * np.array([1.25, 1.1, .92])
    hang(p, 1.25, seed=31, nx=16, ny=8, pegs=3, x=-2.03, tone=warm); hang(p, 1.25, seed=36, nx=16, ny=8, pegs=3, x=2.03, tone=warm)
    before = len(p.points); hang(p, 2.74, seed=35, nx=54, ny=36, pegs=5, amp=.035, tone=warm, ways=(1,)); after = len(p.points); hang(p, 2.74, seed=35, nx=30, ny=8, pegs=5, amp=.035, tone=warm, ways=(-1,))
    for i in range(before, after):
        c = p.points[i]
        if max(p.tones[i]) < .05: continue
        seen = sum(tree.ray_cast(c, (l_ - c).normalized(), (l_ - c).length)[0] is None for l_ in lamps) / 9; p.tones[i] = p.tones[i] * (.07 + .93 * seen)
    for i, c in enumerate(p.points): p.tones[i] = p.tones[i] * (.35 + .65 * math.exp(-((c.x / 1.5) ** 2 + ((c.z - 1.25) / 1.1) ** 2)))
    obj = p.done(.25, .5, dirt=.08); mesh = obj.data; normals = []
    for f in mesh.polygons:
        for v in f.vertices: n = mesh.vertices[v].normal; normals.append(tuple(-n if f.normal.y < 0 and f.area > .0005 and abs(f.normal.z) < .7 else n))
    mesh.normals_split_custom_set(normals); return obj


# ---------------------------------------------------------------- the work: boilers, tubs, mangle, irons
def boiler():
    """A copper in its brick furnace, 1.9 wide, 1.7 deep. Long cold."""
    rng.seed(21); noise.seed_set(21); p = Lot('boiler'); face = coat(21, 2.5)
    for turn, w, y in ((0, 1.8, -1.6), (90, 1.6, 0), (-90, 1.6, 0)):
        with (p.wall((0, -1.6, 0)) if turn == 0 else p.wall((.9 if turn > 0 else -.9, -.8, 0), turn)):
            quad(p, -w / 2, w / 2, 0, .92, -.01, MORTAR); courses(p, -w / 2, w / 2, 0, .92, 0, lambda x, y: BRICK * rng.uniform(.55, 1.1), .36, .153, (lambda x, y: abs(x) > .3 or y > .66 or y < .14) if turn == 0 else None)
    p.sweep(rect(1.86, 1.66, 0, -.8), [(-.03, .90, .7), (0, .92, 1.2), (0, .985, 1.4), (-.06, 1.0, 1.2)], STONE * .8, cap=.7)
    with p.wall((0, -1.6, 0)):
        p.sweep(rect(.62, .54, 0, .4), [(0, 0), (0, .03, 1.3), (-.05, .04, 1.5), (-.07, .02, .8)], IRON, cap=.9)
        for y in (.27, .53): p.box((.2, .04, .02), (-.17, y, .035), IRON * 1.7, 'B')
        p.pipe([(.17, .34, .03), (.17, .34, .09), (.17, .46, .09), (.17, .46, .03)], .013, STEEL, 4)
        for k in range(4): p.box((.36, .016, .01), (0, .33 + k * .045, .026), BLACK, 'B')
    p.metal(); r = .7
    with p.moved((0, -.8, 1.0)):
        p.turn([(r * .9, 0, .6), (r, .1, .9), (r * 1.01, .55, 1.1), (r * .99, .74, 1), (r * 1.06, .77, 1.5), (r * 1.06, .82, 1.6), (r * .98, .83, 1.2)], COPPER, 20)
        for z in (.16, .66): p.turn([(r * 1.0, z - .025, .7), (r * 1.035, z - .02, 1.1), (r * 1.035, z + .02, 1.5), (r * 1.0, z + .025, 1.2)], COPPER * .8, 20)
        with p.moved((0, 0, .83)): p.turn([(r, 0, 1), (r * .93, .07, 1.2), (r * .62, .2, 1.1), (r * .25, .27, 1.2), (.1, .28, 1.3), (.1, .4, 1), (0, .4, .6)], COPPER * .9, 20)
        for k in range(10): a = k / 10 * math.tau; p.box((.05, .05, .09), (r * 1.05 * math.cos(a), r * 1.05 * math.sin(a), .8), GOLD, 'D')
        p.pipe([(0, 0, 1.2), (0, 0, 1.55), (0, .25, 1.95), (0, .6, 2.55)], .07, COPPER * .8, 8)
        p.pipe([(.25, -r * .9, .2), (.25, -r - .12, .2), (.25, -r - .17, .13)], .026, GOLD, 6); p.pipe([(.18, -r - .08, .27), (.32, -r - .08, .27)], .012, GOLD, 4)
        p.pipe([(-r * .75, -r * .75, .82), (-r * .55, -r * .55, 1.16), (-.1, 0, 1.24)], .012, IRON * 1.5, 4)
    p.matte()
    with p.wall((0, -1.5, 1.42)): ex.dial(p, -.0, .0, .085, 215, .0, 10, 4, 'matte')
    return p.done(.45, .25, dirt=.9, shiny=True)


def tub(p, x, y, r, h, full, sides=14):
    with p.moved((x, y, 0)):
        p.turn([(r * .86, .10, .6), (r * .93, h * .5, .95), (r, h, 1.15), (r * .94, h, 1.5), (r * .92, h * .83, .6)], PINE * .72, sides, flute=.035)
        for z in (.2, h - .13): q = r * (.86 + .14 * (z - .1) / (h - .1)); p.turn([(q + .012, z - .025, .8), (q + .024, z, 1.5), (q + .012, z + .025, 1)], IRON, sides)
        first = p.add([(0, 0, h * full)], [rgb('#1c2526')]); p.add([(r * .93 * math.cos(a), r * .93 * math.sin(a), h * full) for a in (k / sides * math.tau for k in range(sides))], [rgb('#30393a')] * sides)
        for k in range(sides): p.tie((first, first + 1 + k, first + 1 + (k + 1) % sides))
        for k in range(7): a = k * 2.4; q = r * .7 * math.sqrt((k + .5) / 7); p.face([(q * math.cos(a) + .13 * math.cos(b), q * math.sin(a) + .10 * math.sin(b), h * full + .006 + .001 * k) for b in (j / 7 * math.tau for j in range(7))], SHEET * rng.uniform(.4, .75), False)


def tubs():
    """Two wash tubs, a dolly, a paddle and a washboard. 2.6 x 1.3."""
    rng.seed(31); noise.seed_set(31); p = Lot('tubs')
    for x in (-.66, .66):
        for y in (-.95, -.35): p.box((1.05, .1, .1), (x, y, .05), OAK * .7, 'D')
    tub(p, -.66, -.65, .56, .74, .8); tub(p, .68, -.65, .52, .66, .55)
    with p.moved((-.52, -.62, .3), (14, 9, 0)):  # the dolly
        p.pipe([(0, 0, .2), (0, 0, 1.12)], .022, PINE * 1.1, 6); p.pipe([(-.2, 0, 1.08), (.2, 0, 1.08)], .02, PINE * 1.2, 6)
    with p.moved((.86, -.5, .3), (-13, 12, 25)):  # the paddle
        p.pipe([(0, 0, .1), (0, 0, 1.35)], .019, PINE, 6); p.box((.15, .028, .5), (0, 0, .15), PINE * .9)
    with p.moved((.48, -1.02, .32), (-20, 0, 4)):
        for s in (-1, 1): p.box((.035, .035, .66), (s * .17, 0, .33), PINE, 'D')
        p.box((.32, .02, .1), (0, 0, .58), PINE); p.box((.32, .014, .42), (0, 0, .3), STEEL * .5)
        for k in range(8): p.box((.31, .02, .018), (0, -.014, .12 + k * .05), STEEL * 1.1, 'BLR')
    for s in (-1, 1): p.face([(-1.22 + .1 * k, -.62 + s * .0 - .30 * (k == 1) + .28 * (k == 2), z) for k, z in ((0, .30), (1, .77), (2, .77), (0, .34))][::s], [SHEET * t for t in (.4, .8, .75, .5)])  # a rag over the rim
    return p.done(.35, .28)


def mangle():
    """Cast-iron box mangle: 1.9 wide, 1.1 deep, 1.75 tall, a sheet still in its rollers."""
    rng.seed(41); noise.seed_set(41); p = Lot('mangle'); g = rgb('#1f3a33')
    side = [(-.48, 0), (-.30, 0), (-.20, .16), (.20, .16), (.30, 0), (.48, 0), (.44, .1), (.20, .62), (.17, 1.0), (.17, 1.42), (.08, 1.5), (-.08, 1.5), (-.17, 1.42), (-.17, 1.0), (-.20, .62), (-.44, .1)]
    for s in (-1, 1):
        with p.moved((s * .66 - .035, 0, 0), (90, 0, 90)):
            p.plate(side, .07, g, True); p.sweep([(-.10, .30), (.10, .30), (.07, .66), (-.07, .66)], [(0, .071), (.0, .085, 1.6), (-.02, .085, 1.4), (-.025, .072, .5)], g, cap=.18)
            with p.moved((0, 1.16, .07)): p.turn([(.12, 0), (.12, .03, 1.4), (.05, .05, 1.2), (0, .06, 1.5)], g * 1.3, 10)
        p.pipe([(s * .66, 0, 1.48), (s * .66, 0, 1.60)], .03, STEEL, 6)
    p.pipe([(-.68, 0, 1.6), (-.35, 0, 1.68), (0, 0, 1.71), (.35, 0, 1.68), (.68, 0, 1.6)], .04, g * 1.2, 6)
    with p.moved((0, 0, 1.6)): handwheel(p, 0, 0, .17, .02, g * 1.4, .13, 9)
    for z in (.17, .28): p.box((1.3, .06, .05), (0, -.18 if z < .2 else .18, .2), g, 'LR')
    for z, r in ((1.02, .125), (1.28, .125)):
        with p.moved((0, 0, z), (0, 90, 0)): p.turn([(0, -.62), (r, -.62, 1.1), (r * .97, 0, 1.25), (r, .62, 1.1), (0, .62)], PINE * .95, 14); p.pipe([(0, 0, -.72), (0, 0, .92)], .028, STEEL, 6)
    for y, s in ((-.42, -1), (.42, 1)): p.box((1.22, .42, .03), (0, y, 1.10), PINE * .75); [p.box((.05, .34, .05), (x, y * .85, 1.05), g, 'T') for x in (-.5, .5)]
    # the great wheel, its gears and its handle
    with p.moved((.86, 0, 1.02), (0, 90, 0)):
        ring = [(.56 * math.cos(a), .56 * math.sin(a), 0) for a in (k / 22 * math.tau for k in range(22))]; p.pipe(ring + ring[:2], .032, g * 1.2, 6)
        for k in range(5):
            a = k / 5 * math.tau; f = lambda r, o: (r * math.cos(a + o), r * math.sin(a + o), 0); p.pipe([f(.05, 0), f(.2, .28), f(.38, .22), f(.55, 0)], lambda t: .028 - .008 * t, g * 1.1, 5)
        p.turn([(.09, -.06, .8), (.1, .0, 1.2), (.07, .07, 1.5), (0, .08, 1.5)], g * 1.3, 9); p.pipe([(.46, .32, 0), (.46, .32, .22)], .022, PINE * 1.2, 6)
    for z in (1.02, 1.28):
        with p.moved((-.78, 0, z), (0, 90, 0)): p.turn([(.13, -.03, .8), (.13, .03, 1.2), (.04, .035, 1), (0, .035, 1.2)], STEEL * .8, 16, flute=.09); p.turn([(0, -.031, .7), (.13, -.03, .8)], STEEL * .8, 16, flute=.09)
    p.mat = 'matte'; n, rows = 14, []   # the sheet
    for j, (y, z) in enumerate(((.02, 1.151), (-.16, 1.152), (-.40, 1.128), (-.62, 1.118), (-.68, 1.0), (-.70, .7), (-.67, .42))):
        rows.append([( -.42 + .84 * i / n * (1 - .02 * j), y - (.028 * math.sin(i * 1.7 + 1) * max(0, j - 2) / 3), z + .008 * math.sin(i * 2.2) * (j > 1)) for i in range(n + 1)])
    for way in (1, -1):
        ids = [p.add(r, [SHEET * (.95 - .05 * j) * (1 + .1 * math.sin(i * 1.7 + 1)) for i in range(n + 1)]) for j, r in enumerate(rows)]
        for a, b in zip(ids, ids[1:]):
            for i in range(n): p.tie((b + i, b + i + 1, a + i + 1, a + i)[::way])
    return p.done(.35, .28, dirt=.7)


def iron_(p, x, y, z, turn=0, up=False):
    """A flat iron, on its sole or standing on its heel."""
    with p.moved((x, y, z), (0, 0, turn)), p.moved((0, .10 if up else 0, 0), (-90 if up else 0, 0, 0)):
        sole = [(-.055, .10), (-.062, .02), (-.045, -.06), (0, -.13), (.045, -.06), (.062, .02), (.055, .10)][::-1]
        sole = sole if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(sole, sole[1:] + sole[:1])) > 0 else sole[::-1]
        p.sweep(sole, [(0, 0, 1.2), (0, .035, 1.0), (-.018, .055, 1.6)], IRON * 1.1, cap=1.3)
        if up: p.face([(a, b, 0) for a, b in reversed(sole)], STEEL * .9)
        p.pipe([(0, .06, .05), (0, .07, .12), (0, -.05, .12), (0, -.05, .05)], .010, IRON * 1.5, 4); p.pipe([(0, .085, .125), (0, -.065, .125)], .018, OAK * 1.4, 6)


def folded(p, x, y, z, w, d, n, seed, tone=SHEET):
    """A stack of folded linen: every piece a flat loaf with its fold to the front."""
    k = random.Random(seed)
    for _ in range(n):
        h, a, b, t, o = k.uniform(.035, .06), w * k.uniform(.9, 1), d * k.uniform(.9, 1), tone * k.uniform(.72, 1.05), k.uniform(-.012, .012)
        c = p.add([(x + o + u * a / 2, y + v * b / 2, z + q * h) for u in (-1, 1) for v, q in ((-1, .15), (-1.04, .5), (-1, .9), (1, 1), (1, 0))], [t * s for _ in range(2) for s in (.45, 1.0, 1.15, .95, .5)])
        for i in range(4): p.tie((c + i, c + 5 + i, c + 6 + i, c + 1 + i), i in (0, 1))
        p.tie((c, c + 1, c + 2, c + 3, c + 4), False); p.tie((c + 9, c + 8, c + 7, c + 6, c + 5), False); z += h
    return z


def irontable():
    """Ironing table, 2.3 x 0.85: a padded, scorched top, four irons on it, one print too many."""
    rng.seed(51); noise.seed_set(51); p = Lot('irontable'); top = .88
    for x in (-1.0, 1.0):
        for y in (-.32, .32):
            with p.moved((x, y, 0)): p.box((.09, .09, .72), (0, 0, .36), OAK, 'TD')
        p.box((.07, .56, .07), (x, 0, .2), OAK * .9)
    p.box((2.0, .07, .07), (0, 0, .2), OAK * .9, 'LR'); p.sweep(rect(2.14, .72), [(0, .70, .6), (0, .82, 1)], OAK, True)
    p.sweep(rect(2.3, .86), [(-.02, top - .26, .55), (.012, top - .24, .8), (.0, top - .12, .95), (.004, top - .03, 1.05), (-.02, top, 1.2)], SHEET * .75, cap=False)
    ex.sheet(p, -1.13, 1.13, -.41, .41, top, 16, 6, lambda x, y: SHEET * .82 * (1 - .4 * max(0, noise.fractal(Vector((x * 1.7, y * 2, 2)), 1, 2, 3))) * rng.uniform(.94, 1.03))
    for x, y, a, t in ((.42, -.08, 20, .35), (.12, .15, -35, .55)):  # scorched
        with p.moved((x, y, top + .002), (0, 0, a)): p.face([(-.055, .10, 0), (-.062, .02, 0), (-.045, -.06, 0), (0, -.13, 0), (.045, -.06, 0), (.062, .02, 0), (.055, .10, 0)], rgb('#5a3418') * t, False)
    iron_(p, -.12, -.12, top + .003, 15); iron_(p, .82, .2, top, 200, True); iron_(p, .62, .24, top, 170, True); iron_(p, 1.0, .22, top, 190, True)
    folded(p, -.78, .02, top, .5, .42, 6, 3)
    with p.moved((.92, -.2, top)): p.turn([(.06, 0, .6), (.11, .05, 1), (.13, .07, 1.4), (.11, .06, .8), (0, .03, .5)], STEEL * .8, 10)
    for y in (-.15, .15): folded(p, -.4 + y * 3, y * .6, .24, .48, .34, 4, int(y * 100) + 40, SHEET * .8)
    p.box((1.9, .5, .025), (0, 0, .235), PINE * .6, 'D')
    return p.done(.3, .3, dirt=.55)


def shelf():
    """Open shelves with folded linen, 2.6 wide, 2.55 tall, 0.58 deep."""
    rng.seed(61); noise.seed_set(61); p = Lot('shelf'); t = PINE * .62
    for x in (-1.27, 0, 1.27):
        for y in (-.52, -.05): p.box((.065, .065, 2.5), (x, y, 1.25), t, 'D')
    levels = (.14, .66, 1.16, 1.66, 2.14)
    for j, z in enumerate(levels):
        p.box((2.62, .54, .035), (0, -.29, z - .017), t * rng.uniform(.95, 1.25), 'B'); p.box((2.62, .022, .05), (0, -.555, z - .02), t * 1.2, 'B')
        x = -1.21
        while x < 1.0:
            if rng.random() < .16 and j != 1: x += rng.uniform(.25, .5); continue
            w = rng.uniform(.36, .5)
            if x < 0 < x + w + .02: x = .04
            if x + w > 1.24: break
            folded(p, x + w / 2, -.30, z, w, .44, rng.randint(2, 7) if j < 4 else rng.randint(3, 6), rng.randint(0, 9999), SHEET * rng.uniform(.72, 1) if rng.random() < .85 else rgb('#5e6f7a')); x += w + rng.uniform(.015, .05)
    p.box((2.66, .6, .03), (0, -.3, 2.52), t * 1.2, 'B')
    with p.wall((0, -.02, 0)): quad(p, -1.27, 1.27, .1, 2.5, 0, t * .25)
    return p.done(.3, .28, dirt=.6)


def chute():
    """Three iron hatches of the laundry chutes, 2.6 wide. In the middle one a sack is stuck half way."""
    rng.seed(71); noise.seed_set(71); p = Lot('chute')
    with p.wall((0, 0, 0)):
        p.box((2.4, .09, .05), (0, 2.12, .025), IRON * 1.2, 'B'); p.box((2.4, .09, .05), (0, .92, .025), IRON * 1.2, 'B'); quad(p, -1.2, 1.2, .92, 2.12, .008, IRON * .7)
        rivets(p, [(-1.12 + .28 * k, y, .05) for k in range(9) for y in (.92, 2.12)], .022, IRON * 1.8)
        for c in (-.79, 0, .79):
            p.sweep(rect(.66, .84, c, 1.52), [(.06, 0), (.06, .06, 1.2), (0, .10, 1.5), (0, .02, .6)], IRON * 1.2, cap=.06)
            for s in (-1, 1): p.face([(c + s * .31, 1.12, .02), (c + s * .31, 1.12, .32), (c + s * .31, 1.80, .02)][::s], IRON * .8); p.face([(c + s * .31, 1.12, .02), (c + s * .31, 1.12, .32), (c + s * .31, 1.80, .02)][::-s], IRON * .5)
            if c:
                p.face([(c - .32, 1.10, .10), (c + .32, 1.10, .10), (c + .32, 1.92, .055), (c - .32, 1.92, .055)], IRON * 1.1); p.sweep(rect(.44, .5, c, 1.5), [(0, .09), (-.02, .105, 1.5), (-.05, .085, .8)], IRON, cap=1.1)
                p.pipe([(c - .1, 1.26, .10), (c - .1, 1.26, .16), (c + .1, 1.26, .16), (c + .1, 1.26, .10)], .013, GOLD, 4)
            else:
                p.face([(c - .3, 1.10, .04), (c + .3, 1.10, .04), (c + .3, 1.16, .36), (c - .3, 1.16, .36)], IRON); p.face([(c - .3, 1.16, .36), (c + .3, 1.16, .36), (c + .3, 1.10, .04), (c - .3, 1.10, .04)][::-1][::-1], IRON * .6)
    n = 18; rows = []  # the sack: out of the hatch, squeezed over its lip and hanging full below it
    spine = [((0, -.03, 1.62), .26), ((0, -.18, 1.55), .25), ((.01, -.33, 1.40), .20), ((.01, -.37, 1.30), .205), ((.02, -.40, 1.15), .275), ((.03, -.41, .95), .325), ((.04, -.41, .78), .30), ((.04, -.40, .64), .15), ((.04, -.40, .57), .06), ((.04, -.40, .53), .08), ((.05, -.41, .43), .145), ((.05, -.41, .435), .01)]; folds = (.02, .05, .13, .12, .06, .03, .05, .13, .10, .12, .22, 0)
    for i, (c, r) in enumerate(spine):
        a, b = Vector(spine[max(0, i - 1)][0]), Vector(spine[min(len(spine) - 1, i + 1)][0]); way = (b - a).normalized(); s = Vector((1, 0, 0)); u = way.cross(s).normalized()
        rows.append(p.add([Vector(c) + (s * math.cos(q) * 1.08 + u * math.sin(q) * .80) * r * (1 + folds[i] * (-1) ** k + .05 * math.sin(3 * q + i * .6)) for k, q in ((k, k / n * math.tau) for k in range(n))], [(rgb('#4c5c68') if k % 3 == 0 else SHEET * .72) * rng.uniform(.88, 1.05) * (1 + 2.2 * folds[i] * (-1) ** k) * (.55 if i in (0, 8, 11) else 1) for k in range(n)]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))
    ring = [(.04 + .072 * math.cos(a), -.40 + .06 * math.sin(a), .565) for a in (k / 8 * math.tau for k in range(8))]; p.pipe(ring + ring[:2], .017, WICKER * 1.2, 4); p.pipe([(.05, -.46, .56), (.09, -.50, .47), (.07, -.50, .36)], .010, WICKER * 1.2, 3)  # its cord
    return p.done(.35, .28, dirt=.7)


def basket():
    """Wicker basket on wheels, 1.05 x 0.75, heaped with washing."""
    rng.seed(81); noise.seed_set(81); p = Lot('basket'); n = 28; rows = []
    def ring(o, z, t):
        pts = []
        for i in range(n):
            a = i / n * math.tau; c, s = math.cos(a), math.sin(a); q = o * (1 + .012 * (-1) ** (i + round(z * 20))); pts.append((.5 * q * math.copysign(abs(c) ** .55, c), .35 * q * math.copysign(abs(s) ** .55, s), z))
        return p.add(pts, [WICKER * t * (1.2 if (i + round(z * 20)) % 2 else .7) for i in range(n)])
    for o, z, t in ((.86, .16, .5), (.89, .25, .8), (.92, .35, .9), (.95, .45, 1), (.98, .55, 1), (1.0, .64, 1.1), (1.05, .66, 1.4), (1.04, .71, 1.6), (.96, .71, 1.2), (.92, .58, .5)): rows.append(ring(o, z, t))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; p.tie((a + i, a + j, b + j, b + i))
    blob(p, (0, 0, .60), (.46, .32, .17), SHEET * .7, 12, 5, .12, 5); blob(p, (-.16, .05, .70), (.22, .2, .11), SHEET * .9, 9, 4, .16, 7); blob(p, (.18, -.08, .70), (.2, .16, .09), SHEET * .8, 9, 4, .16, 9)
    for s in (-1, 1): p.face([(.05, -.375, .30), (.36, -.38, .24), (.33, -.33, .72), (.08, -.33, .74)][::s], [SHEET * t for t in (.6, .7, 1, .9)][::s])  # one sleeve over the edge
    for x in (-.36, .36):
        for y in (-.24, .24):
            with p.moved((x, y - .02, .075), (-90, 0, 0)): p.turn([(0, 0), (.075, 0, 1.2), (.075, .04), (0, .04)], IRON, 9)
            p.box((.03, .06, .1), (x, y, .13), IRON, 'TD')
    p.box((.86, .56, .04), (0, 0, .165), OAK, '')
    return p.done(.3, .28, dirt=.6)


WINDOW = 1.28
def cabinet():
    """The drying cabinet, 1.7 wide, 1.0 deep, 2.35 tall. Behind its round window something slowly turns."""
    rng.seed(91); noise.seed_set(91); p = Lot('cabinet'); t, r, n = rgb('#3a4a4a'), .41, 24
    with p.wall((0, -1.0, 0)):
        ring = [(r * math.cos(a), WINDOW + r * math.sin(a)) for a in (k / n * math.tau for k in range(n))]
        def out(a):
            c, s = math.cos(a), math.sin(a); q = min(.85 / max(abs(c), 1e-6), (2.2 - WINDOW if s > 0 else WINDOW - .12) / max(abs(s), 1e-6)); return (c * q, WINDOW + s * q)
        turns = sorted({k / n * math.tau for k in range(n)} | {math.atan2(b, a) % math.tau for a in (-.85, .85) for b in (2.2 - WINDOW, .12 - WINDOW)})
        for a, b in zip(turns, turns[1:] + [math.tau]): p.face([(r * math.cos(a), WINDOW + r * math.sin(a), 0), (*out(a), 0), (*out(b), 0), (r * math.cos(b), WINDOW + r * math.sin(b), 0)], t)
        p.sweep(ring, [(.10, 0), (.10, .05, 1.2), (.05, .09, 1.6), (0, .06, 1.2), (0, -.62, .35)], STEEL * .7); p.mat = 'glow-dim'; p.face(disc(r + .01, n, 0, WINDOW, -.60), STONE, False); p.matte()
        for k in range(9): a = k / 9 * math.tau + .2; c, s = math.cos(a), math.sin(a); p.face([(.07 * c + .03 * s, WINDOW + .07 * s - .03 * c, -.57), (r * c + .075 * s, WINDOW + r * s - .075 * c, -.57), (r * c - .075 * s, WINDOW + r * s + .075 * c, -.57), (.07 * c - .03 * s, WINDOW + .07 * s + .03 * c, -.57)], BLACK * 1.4, False)
        p.face(disc(.13, 12, 0, WINDOW, -.56), IRON, False)
        for k in range(8): a = (k + .5) / 8 * math.tau; rivets(p, [((r + .075) * math.cos(a), WINDOW + (r + .075) * math.sin(a), .06)], .024, GOLD)
        for y in (-.17, .17): p.box((.16, .06, .05), (-r - .13, WINDOW + y, .03), IRON * 1.5, 'B')
        p.pipe([(r + .08, WINDOW - .12, .05), (r + .14, WINDOW - .12, .12), (r + .14, WINDOW + .12, .12), (r + .08, WINDOW + .12, .05)], .018, GOLD, 5)
        for x in (-.77, .77): rivets(p, [(x, .25 + k * .235, 0) for k in range(9)], .022, STEEL)
        for y in (.2, 2.12): rivets(p, [(-.6 + k * .2, y, 0) for k in range(7)], .022, STEEL)
        ex.dial(p, -.55, 1.93, .1, 235, 0, 11, 5, 'matte'); handwheel(p, .56, 1.93, .1, .0, ex.RED, .1, 8)
        p.sweep(rect(1.1, .32, 0, .48), [(0, 0), (0, .02, 1.3), (-.02, .025, 1.5), (-.03, .008, .7)], t, cap=1.05)
        for k in range(5): p.box((.95, .02, .012), (0, .38 + k * .05, .012), BLACK, 'BLR')
    for s in (-1, 1): p.face([(s * .85, -1.0, .12), (s * .85, 0, .12), (s * .85, 0, 2.2), (s * .85, -1.0, 2.2)][::s], t * .8)
    p.sweep([(-.85, 0), (-.85, -1.0), (.85, -1.0), (.85, 0)], [(-.02, 0, .6), (.03, 0, .7), (.03, .10, 1.2), (0, .12, 1.4)], IRON, False)
    p.sweep([(-.85, 0), (-.85, -1.0), (.85, -1.0), (.85, 0)], [(0, 2.2), (.04, 2.22, 1.3), (.04, 2.30, 1.2), (0, 2.33, 1.5)], IRON * 1.2, False); p.face([(-.85, -1, 2.33), (.85, -1, 2.33), (.85, 0, 2.33), (-.85, 0, 2.33)], IRON)
    p.pipe([(.4, -.5, 2.3), (.4, -.5, 2.9), (.4, -.28, 3.2), (.4, -.2, 3.55)], .1, IRON * 1.2, 8)
    return p.done(.4, .28, [((0, -.75, WINDOW), np.array([.6, 1.0, .95]), .5, .7)], .8)


def tumbler():
    """What turns in the cabinet: a knot of wet linen and one long black sleeve that never lets go."""
    p = Lot('tumbler_mesh'); p.mat = 'cloth'
    blob(p, (.06, 0, -.07), (.24, .17, .2), SHEET * .55, 11, 6, .16, 4); blob(p, (-.10, -.03, -.16), (.17, .13, .13), SHEET * .7, 9, 5, .16, 6)
    p.pipe([(.02, -.08, .08), (-.14, -.13, .17), (-.26, -.13, .10), (-.32, -.12, -.05), (-.30, -.13, -.17)], lambda t: .055 - .018 * t, GOWN * 1.6, 7); p.pipe([(-.30, -.13, -.165), (-.27, -.135, -.225)], .045, SHEET, 7)
    p.pipe([(-.265, -.135, -.23), (-.24, -.137, -.27)], .026, SHEET * .75, 5)
    for a in (-.5, -.2, .1, .4): p.pipe([(-.24, -.137, -.265), (-.22 + .02 * a, -.14 + .06 * a, -.31), (-.18, -.14 + .08 * a, -.335)], .0085, SHEET * .75, 3)  # a cotton glove
    p.pipe([(.2, -.05, .05), (.28, -.1, .18), (.18, -.12, .3)], lambda t: .06 - .03 * t, SHEET * .6, 6)
    return p.done(.2, .3, dirt=.2)


def cart():
    """Two-wheeled hand cart with sacks, 2.3 long, 1.1 wide; its shafts rest on the floor."""
    rng.seed(101); noise.seed_set(101); p = Lot('cart')
    with p.moved((0, 0, .52), (7, 0, 0)):
        for k in range(5): p.box((.155, 1.3, .035), (-.32 + k * .16, .12, 0), PINE * rng.uniform(.55, .85))
        for s in (-1, 1):
            p.box((.05, 2.0, .07), (s * .40, -.28, -.04), OAK); p.box((.03, 1.3, .06), (s * .41, .12, .30), PINE * .7)
            for y in (-.48, .1, .7): p.box((.045, .045, .34), (s * .41, y, .16), OAK, 'D')
        p.box((.84, .05, .08), (0, -1.2, -.03), OAK * 1.1)
        sack(p, -.17, .42, .02, .24, .55, SACK, 20, 3); sack(p, .18, .36, .02, .23, .5, SHEET * .6, 70, 8); sack(p, -.05, -.12, .02, .27, .42, SACK * 1.1, 130, 12, False)
    for s in (-1, 1):
        with p.moved((s * .52, .22, .40), (0, 90, 0)):
            ring = [(.385 * math.cos(a), .385 * math.sin(a), 0) for a in (k / 18 * math.tau for k in range(18))]; p.pipe(ring + ring[:2], .026, IRON * 1.3, 4)
            for k in range(8): a = k / 8 * math.tau; p.pipe([(0, 0, 0), (.37 * math.cos(a), .37 * math.sin(a), 0)], .016, OAK * 1.2, 3)
            p.turn([(0, -.06), (.055, -.06, .8), (.055, .06, 1.2), (0, .06, 1.4)], IRON * 1.4, 7)
    p.pipe([(-.52, .22, .4), (.52, .22, .4)], .024, IRON, 5)
    for s in (-1, 1): p.box((.045, .045, .36), (s * .36, -1.02, .18), OAK, 'D')
    return p.done(.35, .28, dirt=.8)


def soap():
    """Soap boxes, bars of yellow soap, a bucket and a scrubbing brush. 1.2 x 0.9."""
    rng.seed(111); noise.seed_set(111); p = Lot('soap')
    for x, y, z, w, d, h, turn, open_ in ((-.24, -.42, 0, .62, .48, .30, 4, 0), (-.20, -.40, .30, .56, .42, .26, -11, 1), (.38, -.36, 0, .46, .40, .26, 12, 1)):
        with p.moved((x, y, z), (0, 0, turn)):
            for side in range(4):
                a, b = (w, d) if side % 2 == 0 else (d, w)
                with p.moved(rot=(0, 0, side * 90)), p.wall((0, -b / 2, 0)):
                    for k in range(2): quad(p, -a / 2, a / 2, k * h / 2 + .006, (k + 1) * h / 2 - .006, 0, PINE * rng.uniform(.55, .95))
                    quad(p, -a / 2, a / 2, 0, h, -.012, BLACK)
                    if side == 0: p.face([(.11 * math.cos(q), h / 2 + .06 * math.sin(q), .002) for q in (i / 10 * math.tau for i in range(10))], BRICK * .8, False)
            if open_:
                quad(p, -w / 2 + .01, w / 2 - .01, -d / 2 + .01, d / 2 - .01, h * .62, BLACK)
                for i in range(4):
                    for j in range(2):
                        if rng.random() < .85: p.box((w / 4 - .02, d / 2 - .03, .07), (-w / 2 + (i + .5) * w / 4, (j - .5) * d / 2 * .94, h * .62 + .035 + rng.uniform(0, .03)), SOAP * rng.uniform(.7, 1.1), 'D')
            else: quad(p, -w / 2, w / 2, -d / 2, d / 2, h, PINE * .6)
    p.box((.17, .08, .055), (.18, -.76, .028), SOAP, 'D'); p.box((.2, .07, .03), (-.12, -.80, .045), OAK * 1.2, 'D'); p.box((.18, .06, .03), (-.12, -.80, .015), SACK, 'DT')
    with p.moved((.42, -.78, 0)):
        p.turn([(.11, 0, .6), (.15, .25, 1.1), (.158, .26, 1.6), (.14, .26, 1.2), (.115, .06, .5), (0, .06, .3)], STEEL * .6, 11); p.pipe([(-.15, 0, .25), (-.12, -.09, .3), (0, -.13, .31), (.12, -.09, .3), (.15, 0, .25)], .007, STEEL, 3)
    return p.done(.3, .28, dirt=.7)


def lamp():
    """A bulb in a wire cage on its cord. Origin in the bulb."""
    p = Lot('lamp'); p.pipe([(0, 0, .16), (0, 0, 1.85)], .011, BLACK * 1.3, 4)
    p.turn([(.075, .07, .8), (.075, .09, 1.5), (.055, .10, 1), (.05, .22, 1.3), (.02, .25, 1.2)], IRON * 1.2, 9)
    p.turn([(.27, .10, 1.5), (.2, .155, 1.1), (.05, .22, 1.3)], rgb('#33443f'), 14); p.turn([(.05, .20, 1.2), (.19, .145, 1.2), (.268, .099, 1)], WASH * 1.1, 14)
    for z, r in ((.03, .098), (-.05, .108), (-.12, .085)): ring = [(r * math.cos(a), r * math.sin(a), z) for a in (k / 9 * math.tau for k in range(9))]; p.pipe(ring + ring[:2], .0045, STEEL, 3)
    for k in range(6): a = k / 6 * math.tau; p.pipe([(r * math.cos(a), r * math.sin(a), z) for r, z in ((.075, .08), (.1, .02), (.108, -.05), (.085, -.12), (.0, -.17))], .0045, STEEL, 3)
    p.mat = 'glow-bulb'; p.turn([(0, -.10), (.035, -.085), (.058, -.04), (.05, .01), (.024, .06), (.024, .09)], STONE, 9)
    return p.done(.2, .4, [((0, 0, -.03), np.array([.85, 1.0, 1.2]), 1.2, .45)], .3)


# ---------------------------------------------------------------- the plan
ROWS = [(6, (-8.54, -6.0), (.2, 2.72)), (9, (-3.3, -.8), (6.1, 8.7)), (12, (-6.0, -3.48), (3.48, 6.0)), (18, (-2.72, -.2), (6.0, 8.54)), (21, (-6.6, -4.1), (2.3, 4.8)), (24, (-8.54, -6.0), (-1.3, 1.3))]
PIERS = (6, 12, 18, 24)
WAY = [(1.5, 1.0), (1.5, 7.5), (-2, 7.5), (-2, 10.5), (-4.5, 10.5), (-4.5, 16), (-1.5, 16), (-1.5, 19.5), (3.5, 19.5), (3.5, 22.5), (0, 22.5), (0, 29)]
FOOT = {'boiler': [(-.95, .95, 0, 1.72)], 'tubs': [(-1.25, 1.25, .02, 1.3)], 'mangle': [(-.9, 1.12, -.72, .66)], 'irontable': [(-1.17, 1.17, -.45, .45)], 'shelf': [(-1.33, 1.33, 0, .62)], 'chute': [(-1.22, 1.22, 0, .42), (-.36, .40, .42, .74)], 'basket': [(-.55, .55, -.4, .4)],
        'cabinet': [(-.92, .92, 0, 1.12)], 'cart': [(-.56, .56, -.85, 1.36)], 'soap': [(-.6, .64, .1, .95)], 'lampstand': [(-.26, .26, -.26, .26), (-.36, .36, .33, .92)]}


def plan():
    placed, solid, moving = [], [], []

    def put(piece, x, d, turn=0, y=0.0, extra=None):
        a = math.radians(turn)
        (moving if extra else placed).append({'piece': piece, 'x': round(x, 3), 'y': round(y, 3), 'z': round(-d, 3), 'rotY': round(a, 5), **(extra or {})})
        for x0, x1, z0, z1 in FOOT.get(piece, []):
            xs, zs = zip(*[(x + u * math.cos(a) + v * math.sin(a), -d - u * math.sin(a) + v * math.cos(a)) for u in (x0, x1) for v in (z0, z1)])
            solid.append({'minX': round(min(xs), 3), 'maxX': round(max(xs), 3), 'minZ': round(min(zs), 3), 'maxZ': round(max(zs), 3)})

    def block(x0, x1, d0, d1): solid.append({'minX': round(x0, 3), 'maxX': round(x1, 3), 'minZ': round(-d1, 3), 'maxZ': round(-d0, 3)})
    left, right, near, far = (lambda k, d, **o: put(k, -IN, d, 90, **o)), (lambda k, d, **o: put(k, IN, d, -90, **o)), (lambda k, x: put(k, x, T, 180)), (lambda k, x: put(k, x, L - T, 0))
    # Shell.
    for k in range(10): d = 1.5 + 3 * k; put('wall_a' if k % 2 else 'wall_b', 9, d, -90); put('wall_b' if k % 2 else 'wall_a', -9, d, 90)
    for k in range(5):
        put('bay', 0, 3 + 6 * k, 180 * (k % 2))
        for i in (-1, 0, 1): put('floor', 6 * i, 3 + 6 * k, 180 * ((i + k) % 2))
    for d, turn in ((0, 180), (L, 0)): put('gate', 0, d, turn); put('end', 6.05, d, turn); put('end', -6.05, d, turn)
    for d in (.42, *PIERS, L - .42): put('frame', 0, d, 0 if d < 15 else 180)
    block(-9, -IN, 0, L); block(IN, 9, 0, L)
    for s in (-1, 1): block(*sorted((s * 1.5, s * IN)), 0, T); block(*sorted((s * 1.5, s * IN)), L - T, L)
    for d in (T, L - T - .42):
        for s in (-1, 1): block(s * 3.1 - .39, s * 3.1 + .39, d, d + .42)
    for d in PIERS:
        for s in (-1, 1): block(s * 3.1 - .38, s * 3.1 + .38, d - .39, d + .39); block(*sorted((s * 8.54, s * 8.7)), d - .3, d + .3)
    # Drying lines: colliders are what is left of each row beside its gaps, its piers and pilasters.
    for d, *gaps in ROWS:
        put('line', 0, d); edge = 8.54 if d in PIERS else 8.7
        cuts = sorted([*gaps, *([(-3.48, -2.72), (2.72, 3.48)] if d in PIERS else [])]); x = -edge
        for a, b in cuts + [(edge, edge)]:
            if a - x > .1: block(x, a, d - .13, d + .13)
            x = max(x, b)
    for x, d in ((-3.38, 9), (-.72, 9), (6.02, 9), (-6.68, 21), (-4.02, 21), (2.22, 21), (4.88, 21)): put('prop', x, d)
    turn = lambda n: 180 * (n % 2)
    for n, (kind, x, d) in enumerate((('a', -4.74, 6), ('b', -1.26, 6), ('c', 4.78, 6), ('a', 7.24, 6), ('b', -7.36, 9), ('c', -4.72, 9), ('a', .58, 9), ('b', -7.27, 12), ('c', 7.27, 12), ('a', -7.23, 18), ('b', -4.77, 18), ('c', 6.20, 21), ('b', -4.74, 24), ('a', 4.78, 24))): put('sheet_' + kind, x, d, turn(n))
    for x, d in ((5.22, 9), (-2.03, 24), (2.02, 24), (8.05, 21)): put('towels', x, d, 180 * (d == 21))
    put('pillows', -7.66, 21); put('pillows', 7.35, 24)
    for k in range(8): put('uniform', -3.62 + k * .775, 21)
    put('shadow', 0, 12); put('person', 1.27, 18); put('lampstand', 0, 12 + GAP)
    swing = lambda speed, size: {'node': 'sway_turn', 'axis': 'x', 'speed': speed, 'swing': size}
    put('sway', 3.20, 9, 0, LINE, swing(.9, .07)); put('sway', 4.74, 18, 180, LINE, swing(.7, .085))
    # Along the walls and between the lines.
    right('boiler', 1.75); right('boiler', 3.95); near('tubs', 5.15); put('basket', -4.6, 4.45); near('soap', -7.9)
    left('cabinet', 14.1); put('mangle', -7.75, 16.35, 90); put('irontable', 0, 14.4); put('irontable', 4.75, 15.1); right('shelf', 14.9); put('basket', 8.1, 12.95, 90)
    right('chute', 19.55)
    far('shelf', -5.3); far('tubs', 5.2); right('soap', 25.6); put('cart', -7.6, 27.6, 0, .012); put('basket', 5.3, 26.9, 0); right('shelf', 27.6)
    for a, b in zip(WAY, WAY[1:]):  # the drain
        n = round(math.dist(a, b) / .5)
        for k in range(1, n): put('drain', a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, 90 if a[1] == b[1] else 180 * (k % 2))
    for x, d in WAY: put('drain_corner', x, d)
    for x, d, a in ((3.9, 2.9, 20), (-1.2, 9.9, 200), (-3.2, 14.9, 80), (.9, 20.0, 150), (-6.4, 25.9, 40), (6.8, 7.4, 120), (1.6, 27.4, 300)): put('puddle', x, d, a)
    y = 3.25
    for x, d in ((2.2, 3.4), (-2.0, 7.5), (-4.6, 10.5), (-1.9, 16.7), (3.5, 19.5), (-1.9, 22.5), (-2.15, 27.2), (2.15, 27.2), (6.2, 7.5), (6.2, 16.4), (-6.2, 25.6)): put('lamp', x, d, 0, y)
    put('tumbler', -IN + 1.0 - .34, 14.1, 90, WINDOW, {'node': 'tumbler_turn', 'axis': 'z', 'speed': .45})

    wardrobes = [{'x': -IN + .68, 'z': -2.75, 'rotY': 1.5708}, {'x': -IN + .68, 'z': -10.5, 'rotY': 1.5708}, {'x': IN - .68, 'z': -22.5, 'rotY': -1.5708}]
    dressers = [{'x': -5.0, 'z': -T - .56, 'rotY': 3.14159}, {'x': -IN + .56, 'z': -19.5, 'rotY': 1.5708}]
    cold = '#cfe0f2'
    lights = [{'x': x, 'y': y_, 'z': -d, 'color': c, 'intensity': i, 'distance': r, **({'spark': True} if sp else {})} for x, d, y_, c, i, r, sp in (
        (2.2, 3.4, y, cold, 1.2, 13, 0), (-2.0, 7.5, y, cold, .75, 9, 0), (-4.6, 10.5, y, cold, .7, 9, 0), (0, 12 + GAP, BULB[2], '#ffa24a', 2.1, 6.2, 0),
        (-1.9, 16.7, y, cold, 1.05, 10, 0), (3.5, 19.5, y, '#dbe8ff', 1.0, 10, 1), (-1.9, 22.5, y, cold, .7, 9, 0), (0, 27.2, y + .2, '#dfeaf0', 1.25, 12, 0))]
    boxes = solid + [lib.box_of(s, 1.0, .66) for s in wardrobes] + [lib.box_of(s, 1.12, .54) for s in dressers]
    return {'size': {'width': W, 'length': L, 'height': H}, 'placements': placed, 'moving': moving, 'colliders': solid, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': -1.7, 'y': 2.05, 'z': -16.2}, 'lights': lights}, boxes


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
    wide = flood(room >= .99, lib.cell(0, -2)); spots = np.argwhere(wide)
    r['farthest open spot from a 2.2 m wide way (m)'] = round(max(min(np.hypot(*(spots - c).T)) * STEP for c in np.argwhere(seen)), 2); r['exit on the 2.2 m network'] = bool(wide[lib.cell(0, -L + 2)])
    lost = 0; ij = np.indices(room.shape).reshape(2, -1).T
    for c in spots[::5]:
        close = (np.hypot(*(ij - c).T) * STEP < 1.15).reshape(room.shape); open_ = seen & ~close
        begin = min(np.argwhere(open_ & wide).tolist(), key=lambda q: abs(np.hypot(*(np.array(q) - c)) * STEP - 12)); cut = np.argwhere(open_ & ~flood(open_, tuple(begin)))
        if len(cut): lost = max(lost, float(np.hypot(*(cut - c).T).max()) * STEP - 1.15)
    r['deepest dead end (m)'] = round(lost, 2)
    ways, widths = {}, {}
    for d, *gaps in ROWS:  # every row: each of its two gaps alone must be enough
        j = lib.cell(0, -d)[1]; xs = np.arange(-W / 2, W / 2 + .01, STEP)
        for n, (a, b) in enumerate(gaps):
            g = room >= .4; g[(xs > a) & (xs < b), j - 1:j + 2] = False; ways[f'{d}{"ab"[n]}'] = bool(flood(g, lib.cell(0, -1))[lib.cell(0, -L + 1)])
        widths[d] = [round(b - a, 2) for a, b in gaps]
    r['exit still reached with one gap shut'] = ways; r['gap widths'] = widths
    straight = [(x0, a[0], b[0]) for a, b in zip(ROWS, ROWS[1:]) for x0 in np.arange(-8.5, 8.5, .1) if any(p <= x0 <= q for p, q in a[1:]) and any(p <= x0 <= q for p, q in b[1:])]
    r['places where two rows stand open behind each other'] = len(straight)
    over = lambda b, z: min(b['maxX'], z[1]) - max(b['minX'], z[0]) > .001 and min(b['maxZ'], z[3]) - max(b['minZ'], z[2]) > .001
    r['colliders in the door zones'] = sum(over(b, z) for b in boxes for z in ((-1.8, 1.8, -4, -T - .16), (-1.8, 1.8, -L + T + .16, -L + 4)))
    clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > .005 and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > .005]
    r['colliders overlapping'] = len(clash); print('CHECK plan', json.dumps(r, indent=1))
    for c in clash[:8]: print('CLASH', c)
    must(r['exit reached'] and all(r['wardrobe and dresser fronts reached']), 'reach'); must(lost <= 5 and all(ways.values()) and r['exit on the 2.2 m network'], 'ways'); must(not r['colliders in the door zones'] and not clash, 'colliders'); must(min(w for v in widths.values() for w in v) >= 2.2, 'gaps'); must(min(free) >= 0, 'free zones')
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
    zones = {'entrance zone': within(-1.8, 1.8, .035, 4.1, -4, -T - .051), 'exit zone': within(-1.8, 1.8, .035, 4.1, -L + T + .051, -L + 4), 'casings': within(-1.6, 1.6, .035, 4.1, -T - .3, -T - .001) + within(-1.6, 1.6, .035, 4.1, -L + T + .001, -L + T + .3),
             'openings': within(-1.19, 1.19, .035, 3.49, -T, 1) + within(-1.19, 1.19, .035, 3.49, -L - 1, -L + T), 'line of Rush, |x| < 1.5 above 2.4': within(-1.5, 1.5, 2.4, 4.4, -L + T + .01, -T - .01)}
    print('CHECK pieces inside', {k: v or 'nothing' for k, v in zones.items()}); must(not any(zones.values()), 'door zones or the line of Rush')
    tops = {n: round(max(v.co.z for v in by_name[n].data.vertices), 3) for n in ('floor', 'puddle', 'drain', 'drain_corner')}; print('CHECK floor pieces reach', tops); must(max(tops.values()) <= .0301, 'floor')
    cloth = {n: (round(min(v.co.z for v in by_name[n].data.vertices), 3), round(max(v.co.z for v in by_name[n].data.vertices), 3)) for n in ('sheet_a', 'sheet_b', 'sheet_c', 'shadow', 'person', 'uniform', 'towels', 'pillows')}; print('CHECK cloth from and to', cloth)
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k, golden, leaks, wrong = 3000, PI * (3 - math.sqrt(5)), [], {}
    stand = ((0, 2, 1.7), (-7, 5, 1.7), (5, 5, 1.7), (-2, 7.5, 1.7), (7.4, 7.5, 1.7), (-5, 10.5, 1.7), (5, 13.2, 1.7), (-2, 16, 1.7), (7.4, 17, 1.7), (3.5, 19.5, 1.7), (-5.5, 19.5, 1.7), (-7, 22.5, 1.7), (2, 22.5, 1.7), (0, 27, 1.7), (7, 26, 1.7))
    for at in stand:
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d)
            if hit is None:
                t = -at[1] / d.y if d.y < 0 else (L - at[1]) / max(d.y, 1e-6)
                if not (abs(at[0] + d.x * t) < 1.25 and at[2] + d.z * t < 3.55): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0 and str(owner[index]) not in ('sheet_a', 'sheet_b', 'sheet_c', 'shadow', 'person', 'sway', 'towels'): wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, -hit.y)])
    print('CHECK holes in the shell:', len(leaks), 'of', k * len(stand), 'rays', leaks[:4], '| backs of faces met:', {q: (len(v), v[0], v[-1]) for q, v in wrong.items()} or 'none'); must(not leaks, 'holes')
    e = layout['eyes']; there = within(e['x'] - .95, e['x'] + .95, e['y'] - .95, e['y'] + .95, e['z'] - .95, e['z'] + .95); print('CHECK room for the eyes, 1.9 m cube:', there or 'free'); must(not there, 'eyes')
    shape = lambda mesh, m: BVHTree.FromPolygons([m @ v.co for v in mesh.vertices], [tuple(f.vertices) for f in mesh.polygons])
    for s in layout['moving']:
        node, mesh = kids[s['piece']]; axis = {'x': (1, 0, 0), 'y': (0, 0, 1), 'z': (0, -1, 0)}[s['axis']]; hits = set(); body = spin(s)
        around = [(o['piece'], shape(by_name[o['piece']].data, spin(o))) for o in layout['placements'] if abs(o['x'] - s['x']) < 4 and abs(o['z'] - s['z']) < 3 or o['piece'] == 'line' and o['z'] == s['z']]
        for i in range(12):
            a = s['swing'] * math.sin(i / 12 * math.tau) if 'swing' in s else i / 12 * math.tau
            turned = shape(mesh.data, body @ Matrix.Rotation(a, 4, Vector(axis))); hits |= {n for n, t in around if turned.overlap(t)}
        hits.discard('line') if s['piece'] == 'sway' else None
        print(f"CHECK moving {s['piece']}: {s['node']} about {s['axis']} meets", hits or 'nothing'); must(not hits, 'moving part hits')


def check_lit_through(path_):
    """Reads the file back: the fronts of the sheets before the lamp must still carry normals that look at the lamp."""
    raw = open(path_, 'rb').read(); size = struct.unpack('<I', raw[12:16])[0]; head = json.loads(raw[20:20 + size]); node = next(n for n in head['nodes'] if n['name'] == 'shadow'); q = head['meshes'][node['mesh']]['primitives'][0]
    def read(i, kind, wide):
        a = head['accessors'][i]; v = head['bufferViews'][a['bufferView']]; return np.frombuffer(raw, kind, a['count'] * (wide if a['type'] == 'VEC3' else 1), 28 + size + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    at, no, t = read(q['attributes']['POSITION'], '<f4', 3), read(q['attributes']['NORMAL'], '<f4', 3), read(q['indices'], '<u2' if head['accessors'][q['indices']]['componentType'] == 5123 else '<u4', 3)
    face = np.cross(at[t[:, 1]] - at[t[:, 0]], at[t[:, 2]] - at[t[:, 0]]); front = (face[:, 2] > 0) & (np.abs(face[:, 2]) > 2e-4); share = float((no[t[front]][:, :, 2] < 0).mean())
    print('CHECK sheets before the lamp: fronts lit from behind', round(share, 3), '| one-sided materials', not any(m.get('doubleSided') for m in head['materials'])); must(share > .97, 'normals of the lit sheets')


def main():
    clock = time.time(); start(7)
    layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN'): return
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); white = '#ffffff'
    lib.MATS = {'matte': material('matte', white, .58), 'metal': material('metal', white, .30, .45), 'cloth': material('cloth', white, .92), 'glow-bulb': material('glow-bulb', '#dfeaff', .5, emit='#d6e4ff'), 'glow-warm': material('glow-warm', '#c98a48', .6, emit='#c9762c'), 'glow-dim': material('glow-dim', '#0c1614', .6, emit='#16302b')}
    stand = lampstand()
    make = [lambda: wall('wall_a', 'pegs', 1), lambda: wall('wall_b', 'vent', 2), gate, end, bay, frame, floor, drain, lambda: drain(True), kit.puddle, lambda: sheet('sheet_a', 101), lambda: sheet('sheet_b', 205), lambda: sheet('sheet_c', 317), lambda: shadow(stand), person,
            towels, pillows, uniform, line, prop, boiler, tubs, mangle, irontable, shelf, chute, basket, cabinet, cart, soap, lamp]
    pieces = [stand] + [f() for f in make]; kids = {}
    for name, f, node in (('sway', sway, 'sway_turn'), ('tumbler', tumbler, 'tumbler_turn')):
        mesh = f(); body, e = bpy.data.objects.new(name, None), bpy.data.objects.new(node, None)
        for o in (body, e): bpy.context.scene.collection.objects.link(o)
        e.parent, mesh.parent = body, e; pieces.append(body); kids[name] = (node, mesh)
    print(f'TIME modelled {time.time() - clock:.0f} s'); bpy.context.view_layer.update(); by_name = {o.name: o for o in pieces}
    kit.drop_unseen(layout, by_name, boxes, ('wall_a', 'wall_b', 'gate', 'end', 'floor', 'puddle', 'drain', 'drain_corner', 'sheet_a', 'sheet_b', 'sheet_c', 'shadow', 'person', 'sway', 'tumbler', 'towels', 'line', 'prop', 'lamp'))
    print(f'TIME trimmed {time.time() - clock:.0f} s'); out = os.path.join(DRAFT, 'laundry.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False,
                              export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0; count = lambda o: sum(len(f.vertices) - 2 for f in o.data.polygons)
    for obj in pieces:
        n = used.count(obj.name); part = kids[obj.name][1] if obj.name in kids else obj; t, mats = count(part), [m.name for m in part.data.materials]
        total += n * t; calls += len(mats) * (n if obj.name in kids else 1); print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {"+".join(mats)}{" (moving)" if obj.name in kids else ""}')
    print(f'TOTAL {total} triangles, {calls} draw calls (every moving copy counted), {os.path.getsize(out) / 1e6:.3f} MB, {len(pieces)} pieces')
    must(total <= 110000 and calls <= 40 and os.path.getsize(out) < 1.2e6, 'budget')
    kit.check_file(out, layout); check_lit_through(out); check_world(layout, by_name, kids)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed', f'| {time.time() - clock:.0f} s')
    if not BAD:
        with open(os.path.join(DRAFT, 'laundry-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
        for name in ('laundry.glb', 'laundry-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):  # the whole room, placed, to open in Blender
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", kids[s['piece']][1].data if s['piece'] in kids else by_name[s['piece']].data); obj.matrix_world = spin(s); bpy.context.scene.collection.objects.link(obj)
    for obj in list(bpy.data.objects):
        if '.' not in obj.name: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene['layout'] = json.dumps({k: layout[k] for k in ('lights', 'wardrobes', 'dressers', 'eyes')})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'laundry.blend'), compress=True)


if __name__ == '__main__':
    main()
