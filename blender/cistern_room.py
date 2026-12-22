"""The Cistern: a flooded hall of columns under the hotel, second floor. Its pieces, plan and checks. Run with

    blender --background --factory-startup --threads 4 --python blender/cistern_room.py

Built with the joiner of hall_kit.py (GAME axes: x right, y up, z toward the viewer) and pieces of works_kit.py and vault_kit.py.
The plan uses d = distance from the entrance, so z = -d. Everything on the ground follows from WALK, the stretches where people walk:
the flags, the kerbs round them, the edges going down into the water and the colliders. Original designs.
"""
import json
import math
import os
import shutil
import sys
import tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as lib
import glasshouse_room as gh
import vault_kit as vault
import works_kit as works
from hall_kit import *
from hall_parts import lathe_
from service_kit import SIDE, UP, sleeve
from vault_kit import shoe
from works_kit import GREENI, REDI, BLACKI, RUST, VERD, MOSS, BRASS, NONE, bolt, dial, handwheel, icicle, joint, knit, pool, rivets, streak, tuft

W, L, H = lib.W, lib.L, lib.H = 22.0, 34.0, 7.5
ROOMS = lib.ROOMS
DRAFT = os.path.join(tempfile.gettempdir(), 'cistern-draft')
BAD = gh.BAD
must = gh.must
IN = 10.5                       # the face of the side walls; the end walls stand at d = .5 and 33.5
A, B = 2.1, 33 / 14             # half a bay across and along the hall
SPRING, RISE = 4.5, 2.45        # where the vaults begin, and how high they climb
BED, SURFACE, KERB = -1.3, -.18, .28
STONE, PALE, SHADE = rgb('#8a8c7b'), rgb('#a9a78f'), rgb('#4d564b')
CLAY, OLDCLAY, MORT = rgb('#7d4c38'), rgb('#5b4a3e'), rgb('#4c4d42')
SALT, ALGA, MURK, SILT = rgb('#b9bda6'), rgb('#2b4334'), rgb('#101b17'), rgb('#1c2a22')
LINEN_, BLANKET = rgb('#c9c3ab'), rgb('#6b1a22')
COLD = np.array([.55, 1.05, .92])

# x0, x1, d0, d1
WALK = [(-10.5 + 5.4, 5.1, .5, 4.45), (5.1, 5.55, .5, 4.45), (-5.55, -5.1, .5, 4.45), (-5.55, -2.85, 4.45, 13.3), (-10.5, -5.55, 5.95, 9.2), (2.85, 5.55, 4.45, 13.3), (-5.55, 10.5, 10.7, 13.3), (7.05, 10.5, 13.3, 23.3),
        (-5.55, -3.2, 13.3, 20.5), (-10.5, 10.5, 20.5, 23.3), (-10.5, -7.05, 23.3, 33.5), (2.85, 5.55, 23.3, 33.5), (-10.5, 10.5, 29.55, 33.5)]
DECK = [(-10.5, -5.55, 15.3, 18.65), (-10.5, -7.05, 18.65, 20.5)]
COLS_X, COLS_D = (-6.3, -2.1, 2.1, 6.3), [.5 + 2 * B * k for k in range(1, 7)]


def soak(t, y):
    """What the water did to a colour at height y: black-green below, dark and slimy up to a metre, there a line of salt."""
    if y < -.12: return blend(t, ALGA * .6, .55) * .55
    if y < 1.0: t = blend(t * (.46 + .34 * max(0, y)), ALGA, .62 * (1 - .7 * max(0, y)))
    return blend(t, SALT, .44 * math.exp(-((y - 1.05) / .085) ** 2))


def grey(x, y, s=0.0): return blend(blend(STONE, PALE, .35 + 1.2 * fuzz(x * .7, y * .8, s)), rgb('#5d6f58'), 1.5 * fuzz(x * .5, y * .6, s + 20)) * rng.uniform(.58, 1.06)
def clay(x, y, s=0.0): return blend(CLAY, OLDCLAY, .45 + 1.4 * fuzz(x * .8, y * .8, s)) * rng.uniform(.62, 1.15)


def block_(p, x0, x1, y0, y1, z0, z1, tone, b=.018):
    """The face of a hewn stone with round worn edges, soaked according to its height."""
    j = lambda: b * rng.uniform(.6, 1.8)
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]; i = [(x0 + j(), y0 + j(), z1), (x1 - j(), y0 + j(), z1), (x1 - j(), y1 - j(), z1), (x0 + j(), y1 - j(), z1)]
    p.face(i, [soak(tone * t, q[1]) for t, q in zip((.84, .90, 1.12, 1.06), i)])
    e = p.add(a + i, [soak(tone * t, q[1]) for t, q in zip((.42, .46, .95, .85, .78, .82, 1.45, 1.35), a + i)])
    for k in range(4): l = (k + 1) % 4; p.tie((e + k, e + l, e + 4 + l, e + 4 + k))


def stain(p, x, top, low, w, tone, into, z):
    """Where water has run down for a century: it fades into the colour of the wall."""
    m = top - (top - low) * .45; p.face([(x, low, z), (x + w * .5, m, z), (x + w, top, z), (x - w, top, z), (x - w * .55, m, z)], [into, blend(tone, into, .5), tone, tone, blend(tone, into, .5)], False)


# ---------------------------------------------------------------- the vaults
def vault_(name, kind=''):
    """One bay of a groin vault, its origin on the floor under the crown: four webs of brick, ribs of stone, half an arch along each edge."""
    p = Kit(name, {'': 3, 'worn': 11, 'well': 7}[kind]); n = 15
    turn = [-PI / 2 + PI * k / n for k in range(n + 1)]
    def spot(web, a, s, o=0.0):
        t, y = math.sin(a) * (A if web % 2 == 0 else B) - o * math.sin(a), SPRING + (RISE - o) * math.cos(a); v = s * (B if web % 2 == 0 else A)
        return {0: (t, y, v), 1: (v, y, -t), 2: (-t, y, -v), 3: (-v, y, t)}[web]
    fallen = [(.9, 1.3, .55), (-1.2, -.7, .45), (-.3, 1.6, .35)] if kind == 'worn' else []
    stains = [(rng.uniform(-1.6, 1.6), rng.uniform(-1.8, 1.8), rng.uniform(.4, .9)) for _ in range(5)]
    def tint(q, t):
        for x, z, r in stains: t = blend(t, SALT * .8, .55 * max(0, 1 - ((q[0] - x) ** 2 + (q[2] - z) ** 2) / r ** 2))
        return t
    for web in range(4):
        for k in range(n):
            a, b = turn[k], turn[k + 1]; sa, sb = abs(math.sin(a)), abs(math.sin(b)); long = (1 - max(sa, sb)) * (B if web % 2 == 0 else A)
            q = [spot(web, a, sa), spot(web, b, sb), spot(web, b, 1), spot(web, a, 1)]; q = [c for i, c in enumerate(q) if math.dist(c, q[i - 1]) > 1e-3]
            if a < 0 < b: q.insert(1, spot(web, 0, 0))
            if len(q) > 2: p.face(q, [tint(c, MORT * .55) for c in q])
            if long < .12: continue
            m = max(1, round(long / .62)); off = (k % 2) * .5 / m
            cuts = [0] + [max(.06, min(.94, i / m + off - .25 / m)) for i in range(1, m + (k % 2))] + [1] if m > 1 or k % 2 and long > .5 else [0, 1]
            g, h = .010, .022
            for u, v in zip(cuts, cuts[1:]):
                if v - u < .05: continue
                e = (b - a) * .055; f = lambda w, s0: s0 + (1 - s0) * w
                q = [spot(web, a + e, f(u, sa) + g, h), spot(web, b - e, f(u, sb) + g, h), spot(web, b - e, f(v, sb) - g, h), spot(web, a + e, f(v, sa) - g, h)]
                c = [sum(w[i] for w in q) / 4 for i in range(3)]
                if any(math.hypot(c[0] - x, c[2] - z) < r for x, z, r in fallen) or rng.random() < .04: continue
                t = clay(c[0] + web, c[2], 3) * (.8 + .25 * (c[1] - SPRING) / RISE); p.face(q, [tint(w, t * s) for w, s in zip(q, (.85, 1.1, 1.15, .9))])
    # ribs along the groins
    w, deep, steps = .085, .13, 6
    for s in (-1, 1):
        for h0 in (-1, 1):
            line = [(math.sin(a), SPRING + RISE * math.cos(a)) for a in (PI / 2 * (1 - i / steps) for i in range(steps + 1))]; side = Vector((B, 0, -A * s)).normalized() * w
            rows = []
            for t, y in line:
                c = Vector((h0 * t * A, y, h0 * t * B * s)); d = Vector((-h0 * t * A / A * .7, -max(.25, (y - SPRING) / RISE), -h0 * t * s * .7)).normalized() * deep
                rows.append([c - side * 1.2, c + d - side * .75, c + d + side * .75, c + side * 1.2])
            for i, (r0, r1) in enumerate(zip(rows, rows[1:])):
                t = grey(s + i, h0, 5) * 1.05
                for j, f in ((0, .75), (1, 1.05), (2, .75)):
                    q = [r0[j], r0[j + 1], r1[j + 1], r1[j]]; nrm = (q[1] - q[0]).cross(q[3] - q[0]); out = (sum(q, Vector()) / 4) - Vector((0, SPRING + 1.0, 0)) if j == 1 else None
                    good = nrm.dot(-out) > 0 if j == 1 else nrm.dot(side * (-1 if j == 0 else 1)) > 0
                    p.face([tuple(c) for c in (q if good else q[::-1])], [t * f * (.9 if c is q[0] or c is q[1] else 1.05) for c in (q if good else q[::-1])])
    # half of every arch between two columns
    for web in range(4):
        e = .17 / (B if web % 2 == 0 else A); m = 10; h = .15
        for i in range(m):
            a, b = -PI / 2 + PI * i / m + .012, -PI / 2 + PI * (i + 1) / m - .012; t = grey(web * 2 + i, 1, 6)
            p.face([spot(web, a, 1 - e, h), spot(web, b, 1 - e, h), spot(web, b, 1, h), spot(web, a, 1, h)], [t * f for f in (.95, 1.0, .85, .8)])
            p.face([spot(web, a, 1 - e, 0), spot(web, b, 1 - e, 0), spot(web, b, 1 - e, h), spot(web, a, 1 - e, h)], [t * f for f in (.6, .65, 1.1, 1.0)])
    top = SPRING + RISE
    if kind == 'well':  # the foot of a well shaft: pale day from very far up
        R = .62
        with p.stand(0, 0, 0):
            t = PALE * .9; p.turn([(R, top - .12, 1.1), (R, top - .36, 1.3), (R + .02, top - .40, 1.0), (R + .18, top - .40, 1.2), (R + .25, top - .33, .8), (R + .26, top - .10, .5)], t, 14)
        for k in range(14):
            a = (k + .5) / 14 * math.tau; q = lambda r, o: (r * math.cos(a + o), top - .402, r * math.sin(a + o)); p.face([q(R + .02, -.012), q(R + .18, -.012), q(R + .18, .012), q(R + .02, .012)][::-1], MORT * .4, False)
        for x in (-.30, 0, .30): long = 2 * math.sqrt(R * R - x * x); p.block(.035, .035, long, x, top - .30, 0, BLACKI * .8, 'FB')
        p.block(1.24, .03, .035, 0, top - .285, .05, BLACKI * .8, 'LR')
        for a, r in ((.6, .10), (2.4, .08), (4.1, .11), (5.3, .07)): tuft(p, (R + .1) * math.cos(a), top - .44, (R + .1) * math.sin(a), r * .6, MOSS * .8)
        for a, long in ((.7, .5), (.9, .8), (2.5, .6), (4.0, .95), (4.25, .55), (5.4, .4)):  # roots that have found the opening
            c, s = math.cos(a), math.sin(a); p.pipe([(R * 1.02 * c, top - .36, R * 1.02 * s), (R * .9 * c, top - .36 - long * .4, R * .92 * s), (R * .95 * c + .05, top - .36 - long, R * .85 * s)], lambda t: .013 * (1.05 - t), rgb('#4a3a2a'), 3)
        p.mat = 'glow-cold'; p.face([(R * math.cos(a), top - .17, R * math.sin(a)) for a in (k / 14 * math.tau for k in range(14))], PALE, False)
    else:
        with p.stand(0, 0, 0): p.turn([(0, top - .22, 1.3), (.13, top - .215, 1.2), (.17, top - .19, 1.4), (.20, top - .13, .9), (.20, top - .02, .6)], PALE * .95, 9)
        for x, z, r in fallen:
            for _ in range(4): a = rng.uniform(0, 6); q = rng.uniform(0, r); x1, z1 = x + q * math.cos(a), z + q * math.sin(a); icicle(p, x1, max(SPRING + RISE * math.sqrt(max(0, 1 - (x1 / A) ** 2)), SPRING + RISE * math.sqrt(max(0, 1 - (z1 / B) ** 2))) - .01, z1, rng.uniform(.15, .55), .020, SALT * .8)
        for a, long in ((.4, .30), (2.2, .18), (4.4, .42)): icicle(p, .1 * math.cos(a), top - .2, .1 * math.sin(a), long * (1.4 if kind else .7), .018, SALT * .8)
    return p.done(.5, .34, dirt=.8)


# ---------------------------------------------------------------- the walls
def pier(p, half, side):
    """Half a wall pier at the end of a bay; the next bay brings the other half."""
    rows = [BED - .12, -.55, .10, .62, 1.18, 1.70, 2.26, 2.80, 3.36, 3.90]; w = .28
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        o = .015 * (k % 2); t = grey(side * 3 + k, a, 2); x0, x1 = half - w - o, half; z = .72 + o
        q = [(side * x0, a + .006, z), (side * x1, a + .006, z), (side * x1, b - .006, z), (side * x0, b - .006, z)]; p.face(q[::side], [soak(t * f, c[1]) for f, c in zip((.8, .85, 1.15, 1.2)[::side], q[::side])])
        q = [(side * x0, a + .006, .42), (side * x0, a + .006, z), (side * x0, b - .006, z), (side * x0, b - .006, .42)]; p.face(q[::side], [soak(t * f, c[1]) for f, c in zip((.5, .8, 1.1, .7)[::side], q[::side])])
    for (o0, y0, _), (o1, y1, f) in zip(CAP, CAP[1:]):
        t = PALE * f
        q = [(side * (half - w - o0), y0, .72 + o0), (side * half, y0, .72 + o0), (side * half, y1, .72 + o1), (side * (half - w - o1), y1, .72 + o1)]; p.face(q[::side], t)
        q = [(side * (half - w - o0), y0, .42), (side * (half - w - o0), y0, .72 + o0), (side * (half - w - o1), y1, .72 + o1), (side * (half - w - o1), y1, .42)]; p.face(q[::side], t * .9)
CAP = [(0, 3.90, 1), (.03, 3.93, .7), (.03, 3.99, 1.4), (.0, 4.02, .7), (.02, 4.12, .9), (.10, 4.30, 1.2), (.12, 4.32, 1.5), (.12, 4.46, 1.0), (.02, 4.52, .7)]


def lunette(p, half, low, z, hole=None, s=0.0):
    """Brick under the arch of the vault, on a bed of mortar."""
    h, w = .185, .46; y, j = low, 0
    top = lambda x: SPRING + RISE * math.sqrt(max(0, 1 - (x / half) ** 2))
    quad(p, -half, half, low, SPRING + RISE + .1, z - .012, MORT * .55)
    while y < SPRING + RISE:
        off = .5 * (j % 2)
        for i in range(-6, 6):
            a, b = max(-half, (i + off) * w), min(half, (i + 1 + off) * w); x, m = (a + b) / 2, y + h / 2
            if b - a < .08 or y > top(x) - .05 or (hole and hole(x, m)) or rng.random() < .05: continue
            t = clay(x + s, m, s) * .92; p.face([(a + .010, y + .010, z), (b - .010, y + .010, z), (b - .010, y + h - .010, z), (a + .010, y + h - .010, z)], [t * f for f in (.8, .85, 1.12, 1.08)])
        y += h; j += 1


def wall(name, half, kind='', seed=1):
    """A bay of wall: piers at its ends, big wet stones, a blind arch, brick up to the vault. The boundary is z = 0, its face z = .5."""
    p = Kit(name, seed); inner = half - .30; SP, rise = 2.75, .98; R = inner - .16
    quad(p, -half, half, BED - .12, low := -.02, .44, MURK * .7, False); quad(p, -half, half, low, 3.0, .40, MORT * .45)
    for s in (-1, 1): pier(p, half, s)
    drain = kind == 'drain'
    def gone(x, y): return drain and math.hypot(x, y - 1.35) < .98
    y, rows = -.45, []
    while y < 2.7: rows.append(y); y += rng.uniform(.46, .60)
    rows.append(SP + .05)
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        n = 3 + j % 2; cuts = [-inner] + sorted(-inner + 2 * inner * (k + rng.uniform(-.14, .14)) / n for k in range(1, n)) + [inner]
        for u, v in zip(cuts, cuts[1:]):
            if gone((u + v) / 2, (a + b) / 2): continue
            block_(p, u + .008, v - .008, a + .008, b - .008, .42, .485 + rng.uniform(-.015, .012), grey((u + v) / 2 + seed, a, seed))
    arc = lambda x, y: ((x / (R + .2)) ** 2 + ((max(y, SP) - SP) / (rise + .2)) ** 2 < 1)
    lunette(p, half, SP + .05, .47, lambda x, y: arc(x, y), seed)
    n = 13
    for k in range(n):  # stones round the blind arch
        u, v = PI * (k + .03) / n, PI * (k + .97) / n; t = grey(k, seed, 8) * (1.1 if k == 6 else 1); d = .26 if k != 6 else .36
        q = lambda a, o, z: ((R + o) * math.cos(a), SP + .06 + (rise + o) * math.sin(a), z)
        p.face([q(u, 0, .53), q(u, d, .53), q(v, d, .53), q(v, 0, .53)], [t * f for f in (.85, 1.1, 1.15, .9)]); p.face([q(u, 0, .53), q(v, 0, .53), q(v, 0, .43), q(u, 0, .43)], t * .5); p.face([q(u, d, .53), q(u, d, .46), q(v, d, .46), q(v, d, .53)], t * 1.2)
    for j in range(5):  # the arch was closed up later, with whatever was at hand
        for i in range(-5, 5):
            u, v = (i + .5 * (j % 2)) * .40, SP + .07 + j * .19; q = [(u + .009, v + .009), (u + .391, v + .009), (u + .391, v + .181), (u + .009, v + .181)]
            if all((x / (R + .02)) ** 2 + ((y - SP - .05) / (rise + .02)) ** 2 < 1 for x, y in q) and rng.random() > .06: t = blend(clay(u, v, 9), SHADE * .8, .55); p.face([(x, y, .472) for x, y in q], [t * f for f in (.8, .85, 1.12, 1.05)])
    p.face([((R + .03) * math.cos(a), SP + .05 + (rise + .03) * math.sin(a), .462) for a in (PI * k / 10 for k in range(11))], [blend(SHADE, SALT, .25 + .3 * math.sin(k * 1.7)) * .55 for k in range(11)])
    if drain:  # an old mouth in the wall, barred from the inside
        n = 14; c = 1.35
        p.face([(.66 * math.cos(a), c + .66 * math.sin(a), .425) for a in (k / 14 * math.tau for k in range(14))], BLACK * .25, False)
        for k in range(n):
            u, v = math.tau * (k + .03) / n, math.tau * (k + .97) / n; t = grey(k, 3, 4) * 1.05; q = lambda a, r, z: (r * math.cos(a), c + r * math.sin(a), z)
            f = [q(u, .62, .56), q(u, .98, .54), q(v, .98, .54), q(v, .62, .56)]; p.face(f, [soak(t * s, w[1]) for s, w in zip((.8, 1.1, 1.1, .8), f)]); p.face([q(u, .62, .56), q(v, .62, .56), q(v, .60, .42), q(u, .60, .42)], t * .4); p.face([q(u, .98, .54), q(u, 1.0, .42), q(v, 1.0, .42), q(v, .98, .54)], t * .8)
        for x in (-.40, -.13, .13, .40): long = math.sqrt(.62 ** 2 - x * x); p.pipe([(x, c - long, .50), (x + (.10 if x == .13 else 0), c, .50 + (.07 if x == .13 else 0)), (x, c + long, .50)], .022, blend(BLACKI, RUST, .5) * 1.2, 4)
        p.pipe([(-.61, c + .05, .49), (.61, c + .05, .49)], .020, blend(BLACKI, RUST, .4), 4)
        for k in range(7): x = -.36 + k * .12; streak(p, x, .82, rng.uniform(-.2, .15), .05, blend(SALT, MOSS, .4 * (k % 2)) * .8, .566 + .001 * k)
        for x, long in ((-.25, .22), (-.05, .35), (.12, .26), (.3, .15)): icicle(p, x, .80, .575, long, .022, SALT)
    else:
        for _ in range(3): x = rng.uniform(-1.4, 1.4); stain(p, x, 2.76, rng.uniform(.9, 1.9), rng.uniform(.05, .14), rng.choice((SALT * .50, ALGA * 1.3, STONE * .42)), STONE * .64, .4985)
        if kind == 'plate':  # a brass number plate from upstairs, and nobody knows of which room
            with p.moved((.02, 1.95, .50), (0, 0, -5)):
                p.mat = 'brass'; p.sweep(oval(.44, .27, 14), [(0, 0), (-.004, .022, 1.2), (-.020, .028, 1.7), (-.030, .018, .7)], BRASS, cap=.9); keyhole(p, 0, 0, .016, .55, BRASS * 1.3); p.mat = 'walnut'
    for _ in range(4): x = rng.choice((-1, 1)) * rng.uniform(.3, inner - .1); tuft(p, x, .02 + rng.choice((0, .5)), .475, rng.uniform(.03, .06), MOSS * .7)
    return knit(p.done(.35, .30, dirt=.8))


def wall_door():
    """The end bay with the opening 2.4 wide and 3.5 high; the game's casing covers its edge."""
    p = Kit('wall_door', 21); F = .5
    for s in (-1, 1):
        pier(p, A, s); a, b = sorted((s * 1.2, s * 1.84))
        for k, (y0, y1) in enumerate(zip((0, .6, 1.2, 1.75, 2.35, 2.95, 3.5), (.6, 1.2, 1.75, 2.35, 2.95, 3.5, 4.1))): block_(p, a, b, y0 + .006, y1 - .006, .44, .49, grey(s * k, y0, 3))
        q = [(s * 1.2, 0, F - .01), (s * 1.2, 0, 0), (s * 1.2, 3.5, 0), (s * 1.2, 3.5, F - .01)]; p.face(q[::-s], SHADE * .5); quad(p, *sorted((s * 1.2, s * A)), BED - .12, 4.1, .44, MORT * .5)
    p.face([(-1.2, 3.5, 0), (1.2, 3.5, 0), (1.2, 3.5, F), (-1.2, 3.5, F)], SHADE * .4); quad(p, -A, A, 3.5, 4.4, .455, MORT * .5)
    for k in range(4): block_(p, -1.2 + k * .6 + .005, -.6 + k * .6 - .005, 3.51, 4.1, .44, .49, grey(k, 9, 3))
    lunette(p, A, 4.10, .47, lambda x, y: math.hypot(x, y - 5.05) < .62 or abs(x) < 1.76 and y < 4.36, 4)
    p.run([(.47, 4.13, .6), (.60, 4.17, .8), (.62, 4.29, 1.0), (.58, 4.33, 1.6), (.46, 4.36, 1.2)], -1.76, 1.76, PALE, 'LR')
    with p.moved((0, 0, 0)):  # the hotel's crest in stone, washed smooth
        p.sweep(oval(1.20, 1.20, 16, 0, 5.05), [(.02, .46), (.0, .56, 1.0), (-.05, .60, 1.5), (-.12, .57, .8), (-.14, .50, .6)], PALE * .95, cap=.55)
        keyhole(p, 0, 5.03, .505, 2.2, PALE * 1.05, MURK)
    for x, low in ((-.9, 3.7), (.5, 3.65), (1.3, 3.8)): stain(p, x, 4.12, low, .07, SALT * .6, STONE * .6, .505)
    return knit(p.done(.35, .30, dirt=.8))


# ---------------------------------------------------------------- the columns: every one taken from another building
def impost(p, w=.80, y=4.20):
    with p.stand(): p.sweep(rect(w, w), [(-.10, y, .5), (0, y + .02, .7), (.03, y + .07, 1.4), (.03, y + .17, 1.0), (.01, y + .19, 1.5), (-.10, y + .30, .9)], PALE)


def drum_(p, y0, y1, r0, r1, tone, n=14, flute=0.0, rows=2, twist=0.0):
    line = [(r0 + (r1 - r0) * k / rows, y0 + (y1 - y0) * k / rows) for k in range(rows + 1)]
    p.grid([[(r * (1 - flute * (k % 2)) * math.sin(k / n * math.tau + twist * (y - y0)), y, r * (1 - flute * (k % 2)) * math.cos(k / n * math.tau + twist * (y - y0))) for k in range(n + 1)] for r, y in line],
           lambda i, j: soak(tone * ((.60 if j % 2 else 1.22) if flute else 1 + .10 * math.sin(j * 1.9)), line[i][1] + (.02 if i == 0 else 0)))


def column_a():
    """Fluted, with leaves."""
    p = Kit('column_a', 31); drum_(p, .28, 1.1, .29, .285, STONE, 20, .10, 2); drum_(p, 1.1, 3.42, .285, .240, STONE * 1.06, 20, .10, 2)
    lathe_(p, [(.24, 3.40, .6), (.285, 3.43, 1.4), (.285, 3.48, 1.0), (.235, 3.51, .7), (.24, 3.75, .8), (.30, 4.05, .8), (.38, 4.21, .9)], PALE, 14)
    for k in range(7):
        with p.moved(rot=(0, k * 360 / 7, 0)): p.leaf(0, 3.50, .235, .21, .44, .16, PALE * 1.0)
        with p.moved(rot=(0, (k + .5) * 360 / 7, 0)): p.leaf(0, 3.72, .250, .22, .50, .23 if k != 3 else .10, PALE * 1.15)
    impost(p, .84); return knit(p.done(.35, .30, dirt=.8))


def column_b():
    """Smooth drums that do not quite sit on each other, and a cushion with the hotel's keyhole on each face."""
    p = Kit('column_b', 32); y = .28
    for k, (h, o) in enumerate(((.95, 0), (.88, .015), (.90, -.01), (.62, .01))):
        with p.moved((o, 0, -o)): r = .295 - .012 * k; t = grey(k, 4, 4); drum_(p, y + .008, y + h - .02, r, r - .006, t, 14, 0, 1); lathe_(p, [(r - .006, y + h - .02, 1.3), (r - .03, y + h, .5)], lambda a, q: soak(t, q), 14)
        y += h
    lathe_(p, [(.25, y, .6), (.31, y + .03, 1.4), (.31, y + .08, 1.1), (.26, y + .10, .7)], PALE, 14); y += .10
    for t in range(4):
        with p.moved(rot=(0, 90 * t, 0)):
            p.grid([[(-w, v, z), (-w * .4, v, z * 1.0 + .02), (w * .4, v, z + .02), (w, v, z)] for w, v, z in ((.20, y, .20), (.32, y + .12, .33), (.385, y + .32, .385), (.385, 4.22, .385))], lambda i, j: PALE * (.7, .95, 1.1, 1.0)[i])
            keyhole(p, 0, y + .30, .398, .95, PALE * 1.15, MURK)
    impost(p, .84); return knit(p.done(.35, .30, dirt=.8))


def column_c():
    """A twisted shaft from some chapel; its capital is a basket of shells."""
    p = Kit('column_c', 33); drum_(p, .28, 3.36, .30, .265, STONE * 1.02, 12, .13, 11, 1.05)
    lathe_(p, [(.25, 3.34, .6), (.32, 3.38, 1.4), (.32, 3.44, 1.1), (.25, 3.48, .7), (.27, 3.70, .8), (.36, 4.0, .9), (.40, 4.21, 1.0)], PALE, 12)
    for k in range(6):
        with p.moved(rot=(0, k * 60, 0)), p.moved((0, 3.56, .26), (14, 0, 0)): shell(p, 0, 0, 0, .34, PALE * 1.1, 4, 62)
        with p.moved(rot=(0, k * 60 + 30, 0)), p.moved((0, 3.86, .32), (20, 0, 0)): shell(p, 0, 0, 0, .33, PALE * .95, 4, 62)
    impost(p, .86); return knit(p.done(.35, .30, dirt=.8))


def column_d():
    """Mended: two shafts of different width, an iron band round the crack; its capital is a base turned upside down."""
    p = Kit('column_d', 34); drum_(p, .28, 1.72, .33, .32, SHADE * 1.5, 8, 0, 2)
    lathe_(p, [(.32, 1.72, 1.2), (.24, 1.76, .5)], STONE, 12); drum_(p, 1.74, 3.62, .255, .245, PALE * .85, 12, 0, 2)
    p.mat = 'brass'; iron = blend(BLACKI * 1.5, RUST, .55)
    for y, r in ((1.46, .335), (2.5, .262)):
        lathe_(p, [(r - .01, y, .7), (r + .012, y + .004, 1.2), (r + .012, y + .085, 1.0), (r - .01, y + .09, 1.7)], iron, 12); p.block(.10, .13, .07, 0, y + .043, r + .035, iron * .9, ''); bolt(p, (0, y + .043, r + .071), NONE, .024, iron * 2)
    p.mat = 'walnut'
    p.pipe([(.10, 1.80, .24), (.16, 2.05, .205), (.10, 2.22, .238), (.18, 2.45, .182)], .006, BLACK, 3)
    lathe_(p, [(.245, 3.60, .6), (.30, 3.62, 1.2), (.32, 3.68, 1.2), (.30, 3.74, .8), (.27, 3.78, .6), (.29, 3.86, .8), (.37, 3.90, 1.1), (.40, 3.98, 1.3), (.37, 4.06, .8)], PALE, 14)
    with p.stand(): p.sweep(rect(.76, .76), [(-.06, 4.05, .6), (0, 4.07, .8), (0, 4.21, 1.1)], PALE * .9)
    impost(p, .84); return knit(p.done(.35, .30, dirt=.8))


def base():
    """What a column stands on, down to the bottom of the pool."""
    p = Kit('base', 35)
    with p.stand():
        for (o0, y0, f0), (o1, y1, f1) in zip(FOOT, FOOT[1:]): a, b = rect(.80 + 2 * o0, .80 + 2 * o0), rect(.80 + 2 * o1, .80 + 2 * o1); [p.face([(*a[i], y0), (*a[(i + 1) % 4], y0), (*b[(i + 1) % 4], y1), (*b[i], y1)], [soak(STONE * f, y) for f, y in ((f0, y0), (f0, y0), (f1, y1), (f1, y1))]) for i in range(4)]
    lathe_(p, [(.37, .115, .6), (.395, .15, 1.0), (.385, .19, 1.5), (.33, .21, .8), (.32, .24, .7), (.345, .26, 1.3), (.335, .295, 1.4), (.28, .31, 1.0)], lambda a, y: soak(PALE * .95, y + .1), 14)
    for a in (.7, 2.9, 4.6): tuft(p, .41 * math.cos(a), .10, .41 * math.sin(a), .05, MOSS * .7)
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)): p.stud(a * .33, .125, b * .33, .045, PALE * .6)
    return knit(p.done(.35, .35, dirt=.6))
FOOT = [(0, BED, .5), (0, -.22, .8), (.012, -.16, 1.2), (0, -.02, 1.0), (0, .08, 1.1), (-.03, .115, 1.7), (-.12, .118, 1.1)]


# ---------------------------------------------------------------- two pages of stone
def sculpt(awake):
    """A page's head, 2.2 high with its cap, in game axes round its own middle: points, faces and how dark each point is."""
    mat = lib.MATS['walnut']; Q = lambda x, y, z: (x, -z, y); b = lambda at, size, d=3: ball('b', mat, Q(*at), (size[0], size[2], size[1]), d)
    lumps = [b((0, .25, -.05), (.74, .84, .86)), b((0, -.36, .14), (.57, .56, .58)), b((0, -.80, .47), (.20, .14, .14)), b((0, -.125, .90), (.105, .095, .125)), b((0, .02, .30), (.70, .60, .52)),
             cone('b', mat, .44, .40, .75, Q(0, -.88, -.12), (0, 0, 0), 20)]
    lumps.append(tube('b', mat, [Q(*c) for c in ((0, .30, .74), (0, .10, .83), (0, -.12, .93))], lambda t: .060 + .030 * t, 10))
    for s in (-1, 1):
        lumps += [b((s * .35, -.20, .50), (.23, .21, .24)), b((s * .100, -.155, .83), (.075, .062, .08), 2), b((s * .74, -.02, -.06), (.085, .23, .17), 2), b((s * .285, .095, .655), (.175, .115, .125))]
        lumps.append(tube('b', mat, [Q(*c) for c in curve([(s * .07, .27, .81), (s * .27, .335, .775), (s * .50, .22, .60)], 4)], lambda t: .062 - .025 * t, 8))
        lumps.append(tube('b', mat, [Q(*c) for c in curve([(s * .66, .42, .30), (s * .73, .20, .22), (s * .70, .06, .20)], 3)], lambda t: .07 * (1.1 - t), 8))
    for y, z, r, w in ((-.435, .745, .058, .255), (-.575, .735, .074, .215)):
        lumps.append(tube('b', mat, [Q(*c) for c in curve([(-w, -.50, .60), (-w * .45, y + .012, z), (0, y, z + .02), (w * .45, y + .012, z), (w, -.50, .60)], 4)], lambda t, r=r: r * (.35 + .75 * math.sin(PI * t)), 8))
    head = fuse(lumps, 'head', .034, 2, 999999)
    cuts = [tube('c', mat, [Q(*c) for c in curve([(-.29, -.485, .66), (-.12, -.498, .785), (0, -.508, .80), (.12, -.498, .785), (.29, -.485, .66)], 4)], .026, 6)]
    for s in (-1, 1):
        if awake: cuts.append(ball('c', mat, Q(s * .285, .095, .785), (.062, .07, .062), 2))
        cuts.append(tube('c', mat, [Q(*c) for c in curve([(s * .11, .06 if not awake else .15, .745), (s * .285, .005 if not awake else .205, .765), (s * .46, .06 if not awake else .13, .67)], 4)], .025, 6))
        if awake: cuts.append(tube('c', mat, [Q(*c) for c in curve([(s * .13, .03, .74), (s * .285, -.02, .755), (s * .45, .04, .67)], 4)], .021, 6))
    centre = [Vector((c.x, c.y, c.z)) for cut in cuts for c in (v.co for v in cut.data.vertices)]
    head = carve(head, cuts); head = reduce(head, 2700)
    tree = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    kd = [min((v.co - c).length_squared for c in centre) ** .5 for v in head.data.vertices]
    pts = [Vector((v.co.x, v.co.z, -v.co.y)) for v in head.data.vertices]; tris = [tuple(f.vertices) for f in head.data.polygons]; dark = [max(0, 1 - d / .072) for d in kd]
    def on(x, y, z, o=.0):  # a point pulled onto the face from outside
        mid = Vector(Q(0, -.15, 0)); out = (Vector(Q(x, y, z)) - mid).normalized(); hit = tree.ray_cast(mid + out * 3, -out)[0] + out * o; return Vector((hit.x, hit.z, -hit.y))
    strap = [on(x, y, z, .012) for x, y, z in ((-.70, .55, .20), (-.74, .25, .24), (-.72, -.12, .24), (-.62, -.46, .26), (-.44, -.76, .30), (-.22, -.95, .36), (0, -1.0, .38), (.22, -.95, .36), (.44, -.76, .30), (.62, -.46, .26), (.72, -.12, .24), (.74, .25, .24), (.70, .55, .20))]
    bpy.data.objects.remove(head); return pts, tris, dark, strap


def head_(name, awake, M, seed):
    """`M` puts the head where it lies; colours follow the water line."""
    p = Kit(name, seed); pts, tris, dark, strap = sculpt(awake); home = p.at; t0 = blend(PALE, STONE, .5) * .70
    at = lambda q: (M @ Vector(q))
    tint = lambda q, t: soak(t, .25 + at(q).y * 1.6) if at(q).y > -.18 else soak(t, at(q).y)
    first = p.add([at(q) for q in pts], [tint(q, blend(blend(t0, ALGA, .15 + .9 * noise.noise(q * 2.2 + Vector((3, 1, 7)))) * (1 + .35 * noise.noise(q * 3)) * (1 + .14 * noise.noise(q * 11)), BLACK * .5, 1.7 * k)) for q, k in zip(pts, dark)])
    for f in tris: p.tie(tuple(first + i for i in f))
    cap = blend(STONE, CLAY, .25) * .62; n = 22; rx, rz = .71, .82
    lean = Matrix.Translation((.02, .62, -.03)) @ Matrix.Rotation(math.radians(-5), 4, 'X') @ Matrix.Rotation(math.radians(-6), 4, 'Z')
    ring_ = lambda r, y: [lean @ Vector((rx * r * math.sin(k / n * math.tau), y, rz * r * math.cos(k / n * math.tau))) for k in range(n)]
    rows = [(.96, -.03, .5), (1.05, -.01, .8), (1.08, .03, 1.4), (1.05, .07, .8), (1.02, .08, .6), (1.035, .40, 1.1), (1.06, .41, .9), (1.08, .45, 1.5), (1.05, .50, 1.3), (.96, .525, 1.0), (.55, .55, 1.05), (.10, .555, 1.1), (0, .575, 1.4)]
    e = [p.add([at(q) for q in ring_(r, y)], [tint(q, cap * f * (1 + .08 * math.sin(k * 2.3))) for k, q in enumerate(ring_(r, y))]) for r, y, f in rows]
    for a, b in zip(e, e[1:]):
        for k in range(n): j = (k + 1) % n; p.tie((a + k, a + j, b + j, b + k))
    for k in range(-3, 4):  # buttons round the front
        if k: a = k * .27; q = lean @ Vector((rx * 1.045 * math.sin(a), .24, rz * 1.045 * math.cos(a))); p.globe(*at(q), .042 * 1.0, tint(q, PALE * 1.25), 6, 4)
    with Within(p, M @ lean @ Matrix.Translation((0, .235, rz * 1.02))): keyhole(p, 0, 0, 0, 1.15, PALE * 1.1, MURK)
    p.pipe([at(q) for q in strap], .040, soak(PALE * .50, .5), 5)
    return p


def head_side():
    """The page asleep on his cheek, half his face in the water. The column stands on his ear."""
    M = Matrix.Translation((.45, -.13, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Rotation(math.radians(-6), 4, 'Y') @ Matrix.Diagonal((.94, .94, .94, 1))
    p = head_('head_side', False, M, 41)
    for x, w, h in ((.1, .9, .5), (.85, .7, .42), (-.35, .6, .36)): p.block(w, h, 1.1, x, BED + h / 2, -.05, SILT, 'B')
    lathe_(p, [(.34, .30, .7), (.40, .38, 1.0), (.40, .52, 1.2), (.30, .58, 1.0)], lambda a, y: soak(PALE * .9, y + .3), 14, x=0)
    return knit(p.done(.30, .32, dirt=.5))


def head_down():
    """The page who stands on his cap at the bottom. His eyes are open, just under the surface."""
    M = Matrix.Translation((0, -.235, 0)) @ Matrix.Rotation(math.radians(180), 4, 'Z') @ Matrix.Diagonal((.94, .94, .94, 1))
    p = head_('head_down', True, M, 42)
    lathe_(p, [(.40, .84, .6), (.44, .90, 1.0), (.44, 1.0, 1.3), (.30, 1.06, 1.0)], lambda a, y: soak(PALE * .9, y), 14, z=-.10)
    return knit(p.done(.30, .32, dirt=.5))


# ---------------------------------------------------------------- the ground
def inside(x, d, rects, e=0.0): return any(a - e < x < b + e and c - e < d < f + e for a, b, c, f in rects)


def split(test, bounds, cuts):
    """Cuts the area where `test(x, d)` holds into few rectangles that do not overlap."""
    X0, X1, D0, D1 = bounds; xs = sorted({round(v, 4) for v in [X0, X1] + [v for v in cuts[0] if X0 < v < X1]}); ds = sorted({round(v, 4) for v in [D0, D1] + [v for v in cuts[1] if D0 < v < D1]})
    left = np.array([[test((a + b) / 2, (c + d) / 2) for c, d in zip(ds, ds[1:])] for a, b in zip(xs, xs[1:])], bool); out = []
    while left.any():
        best = (0,)
        for i in range(left.shape[0]):
            for j in range(left.shape[1]):
                if not left[i, j]: continue
                m = left.shape[1]
                for i1 in range(i, left.shape[0]):
                    if not left[i1, j]: break
                    k = j
                    while k < m and left[i1, k]: k += 1
                    m = k; size = (xs[i1 + 1] - xs[i]) * (ds[m] - ds[j])
                    if size > best[0]: best = (size, i, i1 + 1, j, m)
        _, i0, i1, j0, j1 = best; left[i0:i1, j0:j1] = False; out.append((xs[i0], xs[i1], ds[j0], ds[j1]))
    return out


def causeways():
    """Flags, kerbs, the edges that go down, and the dark bottom."""
    p = Kit('causeways', 51); room = (-IN, IN, .5, 33.5)
    cuts = [[v for r in WALK for v in r[:2]], [v for r in WALK for v in r[2:]]]; wide = [sorted({v + e for v in c for e in (0, -KERB, KERB)}) for c in cuts]
    stone = lambda x, d: inside(x, d, WALK, KERB) and room[0] < x < room[1] and room[2] < d < room[3]
    for x0, x1, d0, d1 in split(lambda x, d: inside(x, d, WALK), room, cuts) + [(-1.2, 1.2, 0, .5), (-1.2, 1.2, 33.5, 34)]:
        p.face([(x0, -.012, -d0), (x1, -.012, -d0), (x1, -.012, -d1), (x0, -.012, -d1)], MURK * .8, False)
        n = max(1, round((d1 - d0) / .82)); across = (d1 - d0) / n
        for j in range(n):
            a, b = d0 + j * across, d0 + (j + 1) * across; m = max(1, round((x1 - x0) / 1.02)); step = (x1 - x0) / m; line = [x0] + [x0 + step * (k + (.25 if j % 2 else -.2)) + rng.uniform(-.12, .12) for k in range(1, m)] + [x1]
            for u, v in zip(line, line[1:]):
                h = rng.uniform(.003, .017); e = .022; g = .007; t = blend(SHADE, STONE, .55 + 1.0 * fuzz(u * .35, a * .35, 2)) * rng.uniform(.62, .98)
                o = [(u + g, -(a + g)), (v - g, -(a + g)), (v - g, -(b - g)), (u + g, -(b - g))]; j2 = lambda: e * rng.uniform(.6, 1.8); i = [(u + g + j2(), -(a + g + j2())), (v - g - j2(), -(a + g + j2())), (v - g - j2(), -(b - g - j2())), (u + g + j2(), -(b - g - j2()))]
                f = p.add([(x, -.010, z) for x, z in o] + [(x, h + rng.uniform(0, .004), z) for x, z in i], [t * .45] * 4 + [t * rng.uniform(.9, 1.15) for _ in range(4)], False)
                p.tie((f + 4, f + 5, f + 6, f + 7), False)
                for k in range(4): l = (k + 1) % 4; p.tie((f + k, f + l, f + 4 + l, f + 4 + k))
    # the edges
    xs, ds = [sorted({round(v, 4) for v in w + [r0, r1] if r0 - 1e-6 <= v <= r1 + 1e-6}) for w, (r0, r1) in zip(wide, (room[:2], room[2:]))]; edges = {}
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (c, d) in enumerate(zip(ds, ds[1:])):
            x, y = (a + b) / 2, (c + d) / 2
            if not stone(x, y): continue
            for way, (q, r), at, span in ((0, (b + .01, y), b, (c, d)), (1, (a - .01, y), a, (c, d)), (2, (x, d + .01), d, (a, b)), (3, (x, c - .01), c, (a, b))):
                if not stone(q, r) and room[0] < q < room[1] and room[2] < r < room[3]: edges.setdefault((way, at), []).append(span)
    for (way, at), spans in edges.items():
        spans.sort(); line = [list(spans[0])]
        for a, b in spans[1:]:
            if a - line[-1][1] < 1e-6: line[-1][1] = b
            else: line.append([a, b])
        for a, b in line:
            if way < 2:
                o = at + (.05 if way == 0 else -.05); a, b = a - (KERB if stone(o, a - .05) else 0), b + (KERB if stone(o, b + .05) else 0)
            pt = (lambda u, out, y: (at + (out if way == 0 else -out), y, -u)) if way < 2 else (lambda u, out, y: (u, y, -(at + (out if way == 2 else -out))))
            s = 1 if way in (1, 2) else -1   # which way round a face looks outward
            low = [(-KERB, -.02), (-KERB + .03, .045), (-.05, .045), (-.022, -.20)]; r0, r1 = [pt(a, o, y) for o, y in low], [pt(b, o, y) for o, y in low]   # what is seen in the joints
            if not all(inside(pt(u, .3, 0)[0], -pt(u, .3, 0)[2], DECK) for u in (a + .1, (a + b) / 2, b - .1)):
                for k in range(3): f = [r0[k], r1[k], r1[k + 1], r0[k + 1]]; p.face(f if s > 0 else f[::-1], MURK * .5, False)
            n = max(1, round((b - a) / .92)); cut = [a] + [a + (b - a) * (k + rng.uniform(-.16, .16)) / n for k in range(1, n)] + [b]
            for u, v in zip(cut, cut[1:]):
                m = pt((u + v) / 2, .3, 0); flush = inside(m[0], -m[2], DECK); h = .012 if flush else rng.uniform(.075, .125); w0, w1 = (rng.uniform(.03, .085) for _ in range(2)); t = grey(u, at, 5) * .92; g = .008; o = -.03 if rng.random() < .12 and not flush else 0
                prof = [(-KERB, -.01, .5), (-KERB + .015, h - .012 if h > .03 else .0, .9), (-KERB + .04, h, 1.25), (-w0 + o, h - .008, 1.15), (-.006 + o, h - w1 - .02, 1.0), (0, -.20, .55), (.02, -.62, .4), (.03, BED, .3)]
                r0, r1 = [pt(u + g, out, y) for out, y, _ in prof], [pt(v - g, out, y) for out, y, _ in prof]; first = p.add(r0 + r1, [soak(t * f, max(y + .28, -.1) if y > -.1 else y) * (1 if y > -.1 else .8) for _, y, f in prof] * 2); q = len(prof)
                for k in range(q - 1): f = (first + k, first + q + k, first + q + k + 1, first + k + 1); p.tie(f if s > 0 else f[::-1])
                if not flush and rng.random() < .28: c = pt(rng.uniform(u, v), .01, 0); tuft(p, c[0], -.05, c[2], rng.uniform(.04, .08), MOSS * .65)
    m, n = 12, 18
    p.grid([[(-IN + 2 * IN * i / m, BED - .02 + .05 * fuzz(i * .9, j * .7, 4), -.5 - 33 * j / n) for i in range(m + 1)] for j in range(n + 1)], lambda j, i: SILT * (.7 + 1.0 * abs(fuzz(i * .8, j * .8, 9))), False)
    for x, d, rx, rz, s in ((-4.5, 7.4, .45, .35, 1), (3.9, 12.3, .5, .30, 2), (8.8, 16.2, .40, .5, 4), (1.2, 21.9, .7, .32, 6), (-8.6, 26.5, .45, .6, 7), (-2.6, 31.6, .6, .32, 10)): pool(p, x, -d, rx, rz, .021, rgb('#3b4b44'), 11, s)
    return knit(p.done(.40, .45, dirt=.6))


# ---------------------------------------------------------------- iron
def platform():
    """The valve platform: gratings on legs, a rail toward the water, the great valve at the wall. Modelled round x = -8.4, d = 17."""
    p = Kit('platform', 61); p.mat = 'brass'; X = lambda x: x + 8.4; Z = lambda d: 17 - d; iron = blend(BLACKI, RUST, .25) * 1.5; y = .018
    parts = [(-10.5, -5.83, 15.0, 18.93), (-10.5, -6.77, 18.93, 20.22)]
    for x0, x1, d0, d1 in parts:
        n = round((x1 - x0) / .115)
        for k in range(n + 1): x = X(x0 + (x1 - x0) * k / n); t = iron * rng.uniform(.65, 1.1); works.ground(p, x - .013, x + .013, Z(d1), Z(d0), y, t); p.face([(x + .013, y, Z(d1)), (x + .013, y, Z(d0)), (x + .013, y - .05, Z(d0)), (x + .013, y - .05, Z(d1))], t * .4, False)
        for k in range(round((d1 - d0) / .42) + 1): d = min(d1 - .015, d0 + .015 + k * .42); works.ground(p, X(x0), X(x1), Z(d) - .012, Z(d) + .012, y - .001, iron * .8)
    for x0, x1, d0, d1 in ((-9.3, -5.83, 16.4, 17.6), (-9.0, -7.8, 17.6, 20.22)):  # plates to walk on
        m = 3 if x1 - x0 > d1 - d0 else 2
        for k in range(m):
            a, b, c, d = (x0 + (x1 - x0) * k / m, x0 + (x1 - x0) * (k + 1) / m, d0, d1) if m == 3 else (x0, x1, d0 + (d1 - d0) * k / m, d0 + (d1 - d0) * (k + 1) / m); t = GREENI * rng.uniform(1.0, 1.5); works.ground(p, X(a) + .01, X(b) - .01, Z(d) + .01, Z(c) - .01, y + .006, t)
            for i in range(4):
                for j in range(4): u, v = X(a) + (b - a) * (i + .5) / 4, Z(d) + (d - c) * (j + .5) / 4; w, h = (.07, .014) if (i + j) % 2 else (.014, .07); p.face([(u - w, y + .009, v), (u, y + .009, v + h), (u + w, y + .009, v), (u, y + .009, v - h)], t * 1.9, False)
            for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)): bolt(p, (X(a) + .06 + (b - a - .12) * i, y + .006, Z(d) + .06 + (d - c - .12) * j), UP, .018, iron * 1.6)
    def beam_(a, b, h=.17, up=.012):
        (x0, d0), (x1, d1) = a, b; w = .05; along = abs(x1 - x0) > abs(d1 - d0)
        p.block(abs(X(x1) - X(x0)) if along else w, h, w if along else abs(d1 - d0), (X(x0) + X(x1)) / 2, y + up - h / 2, (Z(d0) + Z(d1)) / 2, REDI * rng.uniform(.8, 1.1), '')
    edge = [(-10.5, 15.0), (-5.83, 15.0)], [(-6.77, 18.93), (-5.83, 18.93)], [(-6.77, 18.93), (-6.77, 20.22)]
    for a, b in edge: beam_(a, b)
    for d in (15.8, 17.0, 18.2): beam_((-10.5, d), (-5.83, d), .10, -.012)
    for x, d in ((-10.2, 15.1), (-8.3, 15.1), (-6.95, 15.1), (-6.85, 18.8), (-6.85, 20.1), (-8.3, 17), (-10.2, 17), (-8.4, 19.6)): p.pipe([(X(x), y - .05, Z(d)), (X(x), BED, Z(d))], .055, blend(iron, RUST, .4), 6)
    def rail(line):
        for (x0, d0), (x1, d1) in zip(line, line[1:]):
            m = max(1, round(math.hypot(x1 - x0, d1 - d0) / 1.15))
            for k in range(m + 1): u = k / m; x, d = x0 + (x1 - x0) * u, d0 + (d1 - d0) * u; p.pipe([(X(x), y, Z(d)), (X(x), 1.05, Z(d))], .022, iron, 5); p.globe(X(x), 1.075, Z(d), .034, BRASS * .9, 6, 3)
            for h, r in ((1.0, .021), (.55, .014)): p.pipe([(X(x0), h, Z(d0)), (X(x1), h, Z(d1))], r, iron * 1.2, 5)
    rail([(-10.35, 15.08), (-6.0, 15.08)]); rail([(-6.0, 18.85), (-6.85, 18.85), (-6.85, 20.15)])
    # the valve: a fat body between two flanges, standing in the main that comes up out of the water
    x, z = X(-9.98), 0; body = VERD * .95
    p.pipe([(x, BED, z), (x, .30, z)], .30, GREENI * 1.2, 12)
    for h, r in ((.10, .42), (.24, .42)):
        with p.stand(x, h, z): p.turn([(.30, 0, .6), (r, .01, .9), (r, .10, 1.3), (.30, .11, 1.6)], blend(GREENI, RUST, .25) * 1.3, 14)
    for k in range(8): a = k / 8 * math.tau; bolt(p, (x + .37 * math.cos(a), .355, z + .37 * math.sin(a)), UP, .030, iron * 1.8)
    with p.stand(x, .35, z): p.turn([(.30, 0, .7), (.33, .10), (.45, .30, 1.1), (.47, .52, 1.2), (.42, .74, 1.1), (.30, .90, 1.2), (.30, .96, .8), (.40, .97, 1.0), (.40, 1.05, 1.5), (.26, 1.07, 1.2), (.24, 1.35, 1.0), (.17, 1.45, 1.4)], body, 14)
    p.pipe([(x, 1.7, z), (x, 2.35, z), (x, 2.75, z - .10), (x, 3.08, z - .55), (x, 3.10, z - 1.0), (X(-10.07), 3.10, z - 2.37)], .17, GREENI * 1.2, 10)
    for h in (2.05,): sleeve(p, (x, h, z), UP, .17, .09, REDI, 11, 1.4)
    sleeve(p, (x, 3.10, z - 1.1), NONE, .17, .08, REDI, 11, 1.4)
    with p.moved((x, .92, z), (0, 90, 0)): p.turn([(.24, .36, .7), (.24, .44, 1.0), (.17, .47, 1.5), (.10, .50, .8), (.06, .52), (.06, .66, 1.2)], blend(GREENI, RUST, .2) * 1.4, 12)
    p.pipe([(x + .20, 1.58, z + .10), (x + .34, 1.70, z + .16), (x + .34, 1.80, z + .16)], .022, BRASS, 5); dial(p, (x + .36, 1.92, z + .16), .15, -58, (0, 78, 0), 14)
    for a, b, r in ((.40, .36, .05), (-.36, .36, .06), (.1, 1.42, .05)): tuft(p, x + a, b, z + .2, r, SALT * .8)
    for k in range(4): icicle(p, x + .1 * k - .1, .10, z + .38, .08 + .03 * k, .016, SALT)
    p.mat = 'walnut'; return knit(p.done(.30, .32, dirt=.6))


def wheel_():
    """The valve's handwheel. Nobody is turning it."""
    p = Kit('valve_mesh', 62); p.mat = 'brass'
    with p.moved((0, 0, 0), (0, 90, 0)): handwheel(p, (0, 0, 0), NONE, .46, REDI * 1.5, .06, 18, 5, 'brass')
    return knit(p.done(.15, .45, dirt=.4))


def main_run():
    p = Kit('main_run', 63); p.mat = 'brass'; z = .93
    for k in range(2): p.pipe([(-B + k * B, 3.10, z), (k * B, 3.10, z)], .17, GREENI * rng.uniform(1.05, 1.35), 10)
    for x in (-B + .05, .05): sleeve(p, (x, 3.10, z), SIDE, .17, .09, REDI, 11, 1.4)
    for x in (-1.2, 1.3):
        p.block(.06, .05, .52, x, 2.895, .72, BLACKI * 1.7, ''); p.pipe([(x, 2.90, .95), (x, 2.60, .50)], .022, BLACKI * 1.7, 4); p.pipe([(x, 3.10 + .185 * math.sin(a), z + .185 * math.cos(a)) for a in (math.radians(-100 + 40 * k) for k in range(8))], .018, BLACKI * 2, 3)
    for x, long in ((.05, .28), (.12, .16), (-B + .1, .20), (1.9, .12)): icicle(p, x, 2.93, z, long, .016, SALT)
    p.mat = 'walnut'; return knit(p.done(.30, .32, dirt=.6))


def main_end():
    """Where the main goes into the wall."""
    p = Kit('main_end', 64); p.mat = 'brass'; z = .93
    p.pipe([(-.55, 3.10, z), (-.12, 3.10, z), (.12, 3.10, z - .10), (.20, 3.10, z - .24), (.20, 3.10, .40)], .17, GREENI * 1.2, 10); sleeve(p, (-.5, 3.10, z), SIDE, .17, .09, REDI, 11, 1.4); sleeve(p, (.20, 3.10, .53), NONE, .17, .10, REDI, 11, 1.6)
    p.mat = 'walnut'; return knit(p.done(.30, .32, dirt=.6))


# ---------------------------------------------------------------- things in the water
def bed():
    """A hotel bed on the bottom of the pool, made up for the night, its lamp still burning. Only the brass knobs break the surface."""
    p = Kit('bed', 71); f = BED
    p.block(1.36, .16, 1.96, 0, f + .32, 0, WOOD * .8, 'B')
    rows = []
    for k in range(9):
        z = -1.0 + 2.0 * k / 8; row = []
        for i in range(9):
            u = i / 8 * 2 - 1; drop = max(0, abs(u) - .72) / .28; x = u * .74 if not drop else math.copysign(.70 + .05 * drop + .018 * math.sin(k * 2.4), u); row.append((x, f + .62 - .40 * drop + .012 * math.sin(k * 1.7 + i), z))
        rows.append(row[::1])
    p.grid(rows[::-1], lambda j, i: (LINEN_ * 1.15 if j > 5 else BLANKET * 1.5) * (.7 if i in (0, 8) else 1.0) * (1.25 if j == 5 else 1))
    p.face([(-.74, f + .20, 1.0), (.74, f + .20, 1.0), (.70, f + .60, 1.0), (-.70, f + .60, 1.0)], BLANKET * 1.1)
    for s in (-1, 1):  # two pillows, both used
        p.grid([[(s * .34 + .29 * u * (1 - .10 * v * v), f + .60 + .15 * (1 - u ** 4) * (1 - v ** 4) - .05 * math.exp(-(u * u + v * v) * 5), -.70 - .20 * v * (1 - .1 * u * u)) for u in (-1, -.6, 0, .6, 1)] for v in (-1, -.5, 0, .5, 1)], lambda i, j: LINEN_ * (1.35 if 0 < i < 4 and 0 < j < 4 else .8))
    p.face([(-.70, f + .632, -.36), (.70, f + .632, -.36), (.70, f + .636, -.50), (-.70, f + .636, -.50)][::1], LINEN_ * 1.5, False)
    p.mat = 'brass'
    for z, top in ((-1.04, 1.24), (1.04, .92)):
        for s in (-1, 1):
            p.pipe([(s * .72, f, z), (s * .72, f + top, z)], .028, BRASS * 1.1, 6); p.globe(s * .72, f + top + .035, z, .055, BRASS * 1.7, 8, 5)
        p.pipe([(x, f + top - .10 + .10 * (1 - (x / .72) ** 2), z) for x in (-.72, -.4, 0, .4, .72)], .022, BRASS * 1.3, 5); p.pipe([(-.72, f + .45, z), (.72, f + .45, z)], .018, BRASS, 4)
        for x in (-.48, -.24, 0, .24, .48): p.pipe([(x, f + .45, z), (x, f + top - .10 + .10 * (1 - (x / .72) ** 2), z)], .011, BRASS * 1.1, 4)
    p.mat = 'walnut'
    p.block(.46, .63, .42, 1.12, f + .315, -.72, WOOD, 'B'); p.block(.52, .03, .48, 1.12, f + .645, -.72, EDGE, '')
    p.block(.36, .16, .02, 1.12, f + .42, -.50, WOOD * 1.3, 'B'); p.mat = 'brass'; p.globe(1.12, f + .42, -.48, .02, BRASS * 1.5, 6, 3)
    with p.stand(1.12, f + .66, -.72): p.turn([(.09, 0), (.09, .02, 1.4), (.025, .05), (.045, .14, 1.3), (.018, .22), (.018, .32)], BRASS, 8)
    p.mat = 'glow-lamp'
    with p.stand(1.12, f + .66, -.72): p.turn([(.20, .28), (.17, .40), (.09, .50), (0, .505)], PAGE, 12)
    p.mat = 'walnut'
    shoe(p, -.92, f + .01, .35, 185, rgb('#5a3a28'), 1.05); shoe(p, -1.06, f + .01, .38, 178, rgb('#5a3a28'), 1.05)
    return knit(p.done(.35, .45, [((1.12, f + 1.0, -.45), WARM, 2.6, 1.9)], dirt=.4))


def punt():
    """A flat boat full of water: its rim still stands a hand above the surface at one end and has gone under at the other."""
    p = Kit('punt', 72); wood = rgb('#6d5a42'); n = 9
    with p.moved((0, -.20, 0), (0, 0, 2.4)), p.moved(rot=(5, 0, 0)):
        def line(x): u = x / 2.2; return .56 * (1 - .42 * abs(u) ** 3), -.30 + .30 * abs(u) ** 2.6, .16 + .08 * u * u
        xs = [-2.2 + 4.4 * k / (n - 1) for k in range(n)]
        for a, b in zip(xs, xs[1:]):
            (w0, f0, t0), (w1, f1, t1) = line(a), line(b); t = wood * rng.uniform(.75, 1.1)
            for s in (-1, 1):
                out = [(a, f0, s * w0 * .82), (b, f1, s * w1 * .82), (b, t1, s * w1), (a, t0, s * w0)]; p.face(out[::s], [t * .5, t * .5, t * 1.0, t * 1.0][::s]); p.face([(x, y + .02 * (i < 2), z - s * .035) for i, (x, y, z) in enumerate(out)][::-s], [t * .35, t * .35, t * .8, t * .8][::-s])
                q = [(a, t0 + .004, s * w0 - s * .055), (b, t1 + .004, s * w1 - s * .055), (b, t1 + .004, s * w1 + s * .02), (a, t0 + .004, s * w0 + s * .02)]; p.face(q[::-s], t * 1.5)
            p.face([(a, f0 + .02, w0 * .82), (b, f1 + .02, w1 * .82), (b, f1 + .02, -w1 * .82), (a, f0 + .02, -w0 * .82)], t * .5)
        for x in (-2.2, 2.2): w, f, t_ = line(x); p.block(.10, t_ - f + .02, 2 * w + .06, x, (f + t_) / 2, 0, wood * 1.1, '')
        for x in (-1.15, .55): w, f, t_ = line(x); p.block(.26, .035, 2 * w - .04, x, .08, 0, wood * 1.25, '')
        p.pipe([(-1.7, .17, -.30), (1.0, .23, .34), (2.75, .27, .72)], .022, wood * 1.5, 5); p.block(.55, .02, .16, -1.75, .165, -.32, wood * 1.4, '')
    p.mat = 'brass'; p.pipe([(-2.2, .05, 0), (-2.55, -.12, .06), (-3.0, -.21, .15), (-3.4, -.10, .30), (-3.62, .10, .38)], .014, rgb('#8f7d58'), 4); p.mat = 'walnut'   # its rope, to the quay
    with p.moved((.62, -.02, -.02), (6, 34, 5)):  # somebody packed for a journey
        p.block(.62, .20, .42, 0, .14, 0, rgb('#6e3a24'), ''); p.block(.64, .025, .44, 0, .15, 0, rgb('#c08a4a') * .7, 'TD')
        for x in (-.2, .2): p.block(.05, .215, .43, x, .14, 0, rgb('#3a2016'), '')
        p.pipe([(-.09, .14, .22), (-.07, .14, .27), (.07, .14, .27), (.09, .14, .22)], .012, rgb('#3a2016'), 4)
    return knit(p.done(.30, .38, dirt=.6))


def shoes():
    """A pair of good shoes, set down neatly at the edge, toes to the water."""
    p = Kit('shoes', 73)
    for s in (-1, 1): shoe(p, s * .075, .0, 0, s * 4, rgb('#4a2a1c') * 1.3, 1.1)
    p.block(.20, .012, .14, .30, .006, -.02, LINEN_ * 1.1, 'B')   # a folded napkin beside them
    p.block(.10, .012, .14, .27, .018, -.02, LINEN_ * 1.3, 'B')
    return p.done(.15, .4, dirt=.3)


def lantern_():
    """The candle lantern of the vaults on a long chain; origin on the floor, its flame at 4.3 m."""
    obj = vault.lamp_hang(); obj.data.transform(Matrix.Translation((0, 0, .50))); p = Kit('chain_', 74)
    for k in range(18):
        y = 5.30 + k * .094
        with p.moved((0, y, 0), (0, 90 * (k % 2), 0)): p.pipe([(-.004, .054, 0), (.022, .034, 0), (.022, -.034, 0), (0, -.054, 0), (-.022, -.034, 0), (-.022, .034, 0), (.004, .054, 0)], .0085, vault.FE, 3)
    return join([obj, p.done(.1, .5, dirt=.3)], 'lantern')


def shafts():
    """Pale light that falls through the wet air under a well."""
    p = Kit('shafts', 75); p.mat = 'glow-shaft'; alpha = []
    for k in range(3):
        a = k * PI / 3 + .3; s = Vector((math.cos(a), 0, math.sin(a))); rows = []
        for y, w, f in ((-.15, 1.25, .0), (1.2, 1.12, .45), (4.0, .85, .8), (6.78, .60, 1.0)): rows.append(p.add([s * w * u + Vector((0, y, 0)) for u in (-1, -.4, .4, 1)], [PALE] * 4, False)); alpha += [f * g for g in (0, 1, 1, 0)]
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(3): p.tie((r0 + i, r0 + i + 1, r1 + i + 1, r1 + i))
    obj = p.build(.1)
    for i, a in enumerate(alpha): obj.data.color_attributes['Col'].data[i].color = (1, 1, 1, a)
    return obj


# ---------------------------------------------------------------- the plan
WELLS = [(0, 1), (4, 2), (2, 3), (-4, 3), (-2, 5)]   # which bays have one: twice the bay across, the bay along


def plan():
    placed, moving = [], []
    def put(piece, x, d, turn=0, y=0.0): placed.append({'piece': piece, 'x': round(x, 4), 'y': round(y, 3), 'z': round(-d, 4), 'rotY': round(math.radians(turn), 5)})
    wells = [(0, 1), (2, 2), (0, 3), (-2, 3), (-1, 5)]; r = random.Random(5)
    for i in range(-2, 3):
        for k in range(7): put('vault_well' if (i, k) in wells else 'vault_worn' if (i * 3 + k * 5) % 7 in (1, 4) else 'vault', i * 2 * A, .5 + B * (2 * k + 1), 180 * ((i + k) % 2))
    left, right = ['drain', '', '', '', 'plate', '', ''], ['', 'drain', '', 'plate', '', 'drain', '']
    for k in range(7):
        d = .5 + B * (2 * k + 1)
        for side, kinds in ((-1, left), (1, right)): put({'': 'wall_a', 'plate': 'wall_plate', 'drain': 'wall_drain'}[kinds[k]], side * 11, d, -90 * side)
    for i in (-2, -1, 1, 2): put('wall_end', i * 2 * A, 0, 180); put('wall_end', i * 2 * A, 34, 0)
    put('wall_door', 0, 0, 180); put('wall_door', 0, 34, 0)
    kinds = 'abcd dbac cadb bcad acbd dabc'.split()
    for k, d in enumerate(COLS_D):
        for i, x in enumerate(COLS_X):
            put('column_' + kinds[k][i], x, d, 90 * r.randrange(4))
            put('head_side' if (i, k) == (2, 2) else 'head_down' if (i, k) == (1, 3) else 'base', x, d)
    put('causeways', 0, 0); put('platform', -8.4, 17)
    for k in (4, 5): put('main_run', -11, .5 + B * (2 * k + 1), 90)
    put('main_end', -11, .5 + B * 12 + .55, 90)
    put('bed', 4.2, 17.15); put('punt', 8.75, 6.9, -62); put('shoes', 4.62, 13.44, 180, .11)
    put('lantern', -4.2, 12.0); put('lantern', 0, 31.0, 0, .45)
    for i, k in wells: put('shafts', i * 2 * A, .5 + B * (2 * k + 1))
    moving.append({'piece': 'valve', 'x': -9.32, 'y': .92, 'z': -17.0, 'rotY': 0.0, 'node': 'valve_hub', 'axis': 'x', 'speed': .22})

    wardrobes = [{'x': -9.85, 'z': -7.57, 'rotY': 1.5708}, {'x': 9.85, 'z': -21.95, 'rotY': -1.5708}, {'x': -8.8, 'z': -32.85, 'rotY': 0.0}]
    dressers = [{'x': 4.2, 'z': -1.03, 'rotY': 3.14159}, {'x': 9.97, 'z': -31.4, 'rotY': -1.5708}]
    solid = [(-10.5, -9.2, 16.45, 17.55)]   # the valve
    rects = WALK + DECK; e = .02
    for s in (-1, 1):  # piers that stand on dry ground
        for d in COLS_D:
            if inside(s * 10.4, d, rects): solid.append((-10.5, -10.26, d - .32, d + .32) if s < 0 else (10.26, 10.5, d - .32, d + .32))
        for x in COLS_X:
            for d0, d1 in ((.5, .74), (33.26, 33.5)):
                if inside(x, (d0 + d1) / 2, rects) and abs(x) > 1.9 and s > 0: solid.append((x - .30 if abs(x) > 3 else (1.82 if x > 0 else -2.4), x + .30 if abs(x) > 3 else (2.4 if x > 0 else -1.82), d0, d1))
    dry = lambda x, d: inside(x, d, rects) and not inside(x, d, solid)
    cuts = [[v for r_ in rects + solid for v in r_[:2]], [v for r_ in rects + solid for v in r_[2:]]]
    walls = [(-11, -10.5, 0, 34), (10.5, 11, 0, 34), (-10.5, -1.6, 0, .5), (1.6, 10.5, 0, .5), (-10.5, -1.6, 33.5, 34), (1.6, 10.5, 33.5, 34)]
    boxes = [{'minX': round(a, 3), 'maxX': round(b, 3), 'minZ': round(-d, 3), 'maxZ': round(-c, 3)} for a, b, c, d in walls + split(lambda x, d: not dry(x, d), (-IN, IN, .5, 33.5), cuts)]
    well = lambda i, k: (i * 2 * A, .5 + B * (2 * k + 1)); mint, warm = '#9fe0cc', '#ffb45a'
    lights = [{'x': round(x, 2), 'y': y, 'z': round(-d, 2), 'color': c, 'intensity': i, 'distance': q} for x, d, y, c, i, q in (
        (*well(0, 1), 5.6, mint, 1.7, 17), (*well(2, 2), 5.4, mint, 1.4, 15), (*well(0, 3), 5.4, mint, 1.8, 17), (*well(-2, 3), 5.2, mint, 1.3, 14), (*well(-1, 5), 5.4, mint, 1.4, 16),
        (-4.2, 12.0, 4.15, warm, 1.5, 13), (0, 31.0, 4.60, warm, 2.0, 15), (5.3, 17.9, -.35, warm, .9, 6))]
    layout = {'size': {'width': 22, 'length': 34, 'height': 7.5}, 'placements': placed, 'moving': moving, 'colliders': boxes, 'wardrobes': wardrobes, 'dressers': dressers, 'eyes': {'x': 4.2, 'y': 2.05, 'z': -12.0}, 'lights': lights,
              'water': [{'x': 0, 'z': -17, 'width': 21.1, 'length': 33.1, 'y': SURFACE, 'color': '#07100f'}]}
    return layout, boxes + [lib.box_of(s, 1.0, .65) for s in wardrobes] + [lib.box_of(s, 1.1, .53) for s in dressers]


# ---------------------------------------------------------------- checks
def check_plan(layout, boxes):
    room = lib.grid(boxes); free = room >= .4; seen = lib.flood(free, lib.cell(0, -1)); far = lib.cell(0, -33)
    def reached(x, z, m=seen): i, j = lib.cell(x, z); return bool(m[max(0, i - 1):i + 2, max(0, j - 1):j + 2].any())
    fronts = [(s['x'] + math.sin(s['rotY']) * 1.3, s['z'] + math.cos(s['rotY']) * 1.3) for s in layout['wardrobes'] + layout['dressers']]
    xs, ds = np.arange(-W / 2, W / 2 + .01, .25)[:, None], np.arange(0, L + .01, .25)[None, :]
    def without(f): return reached(0, -33, lib.flood(free & ~f(xs, ds), lib.cell(0, -1)))
    ways = {'left front': lambda x, d: (x < 0) & (abs(d - 5) < .6), 'right front': lambda x, d: (x > 0) & (abs(d - 5) < .6), 'left middle': lambda x, d: (x < 0) & (abs(d - 16) < .5), 'right middle': lambda x, d: (x > 0) & (abs(d - 17) < .5), 'left back': lambda x, d: (x < 0) & (abs(d - 26) < .6), 'right back': lambda x, d: (x > 0) & (abs(d - 26) < .6)}
    wide = lib.flood(room >= .97, lib.cell(0, -2)); report = {'exit reached': reached(0, -33), 'fronts reached': [reached(*f) for f in fronts], 'exit still reached without': {k: without(f) for k, f in ways.items()}, 'exit by ways 2.2 m wide': bool(wide[lib.cell(0, -31)]),
              'walkable m2': round(float(seen.sum()) / 16), 'free but unreached': int((free & ~seen).sum()), 'colliders': len(layout['colliders'])}
    lost = 0; ij = np.indices(room.shape).reshape(2, -1).T
    for c in np.argwhere(wide)[::4]:   # stand somewhere: what can only be reached past this spot is a dead end
        near = (np.hypot(*(ij - c).T) * .25 < 1.35).reshape(room.shape); open_ = seen & ~near; todo = open_.copy(); parts = []
        while todo.any(): m = lib.flood(open_, tuple(np.argwhere(todo)[0])); parts.append(m); todo &= ~m
        for m in sorted(parts, key=lambda q: q.sum())[:-1]:
            if not m[lib.cell(0, -1)] and not m[far]: lost = max(lost, float(np.hypot(*(np.argwhere(m) - c).T).max()) * .25 - 1.35)
    report['deepest dead end m'] = round(lost, 2)
    over = lambda a, b, m=.002: min(a['maxX'], b['maxX']) - max(a['minX'], b['minX']) > m and min(a['maxZ'], b['maxZ']) - max(a['minZ'], b['minZ']) > m
    doors = [{'minX': -1.8, 'maxX': 1.8, 'minZ': -4, 'maxZ': -.5}, {'minX': -1.8, 'maxX': 1.8, 'minZ': -33.5, 'maxZ': -30}]; clash = [(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:] if over(a, b)]
    report['colliders in door zones'] = sum(over(b, z) for b in boxes for z in doors); report['overlapping'] = len(clash)
    fronts_ = [lib.box_of({'x': s['x'] + math.sin(s['rotY']) * q, 'z': s['z'] + math.cos(s['rotY']) * q, 'rotY': s['rotY']}, w, h) for s, q, w, h in [(s, .65 + .7, .9, .69) for s in layout['wardrobes']] + [(s, .53 + .65, 1.0, .64) for s in layout['dressers']]]
    report['things before wardrobes and dressers'] = sum(over(b, f, .05) for f in fronts_ for b in boxes); e = layout['eyes']; report['clear round the eyes m'] = round(float(lib.clearance(e['x'], e['z'], boxes)), 2)
    dry = WALK + DECK; wetfeet = 0
    for i, j in np.argwhere(seen): x, z = lib.spot_of((i, j)); wetfeet += not (inside(x, -z, dry, .001) or -z < .6 or -z > 33.4)
    report['spots over water people can reach'] = wetfeet
    must(report['exit reached'] and all(report['fronts reached']) and all(report['exit still reached without'].values()) and report['exit by ways 2.2 m wide'], 'ways'); must(lost <= 5, 'dead end'); must(not wetfeet, 'people in the water')
    must(not report['colliders in door zones'] and not clash and not report['things before wardrobes and dressers'], 'colliders'); print('CHECK plan', json.dumps(report, indent=1, default=lambda v: v.item()))
    for c in clash[:6]: print('CLASH', c)


def check_world(layout, by_name, valve):
    pts, tris, owner, count, outside, inside_ = [], [], [], 0, [], {}
    closets = [(lib.box_of(s, 1.0, .65), 3.45) for s in layout['wardrobes']] + [(lib.box_of(s, 1.1, .53), 1.24) for s in layout['dressers']]; standing = {}
    for s in layout['placements'] + layout['moving']:
        if s['piece'] == 'shafts': continue
        mesh = valve.data if s['piece'] == 'valve' else by_name[s['piece']].data; m = np.array(gh.spin(s)); co = np.empty(len(mesh.vertices) * 3); mesh.vertices.foreach_get('co', co); q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        if q[:, 0].min() < -11.002 or q[:, 0].max() > 11.002 or q[:, 1].min() < -.002 or q[:, 1].max() > 34.002 or q[:, 2].min() < -1.62 or q[:, 2].max() > 7.502: outside.append((s['piece'], q.min(0).round(3).tolist(), q.max(0).round(3).tolist()))
        for b, h in closets:
            hit = (q[:, 0] > b['minX'] + .045) & (q[:, 0] < b['maxX'] - .045) & (-q[:, 1] > b['minZ'] + .045) & (-q[:, 1] < b['maxZ'] - .045) & (q[:, 2] < h) & (q[:, 2] > .05)
            if hit.any(): inside_[s['piece']] = q[hit][0].round(2).tolist()
        up = (q[:, 2] > .3) & (q[:, 2] < 2.0) & np.array([inside(x, d, WALK + DECK, -.12) for x, d in q[:, :2]]) & ~((q[:, 0] < -9.19) & (abs(q[:, 1] - 17) < .56)) & (abs(q[:, 0]) < 10.24) & (q[:, 1] > .76) & (q[:, 1] < 33.24)
        if up.any(): standing[s['piece']] = q[up][0].round(2).tolist()
        mesh.calc_loop_triangles(); t = np.empty(len(mesh.loop_triangles) * 3, int); mesh.loop_triangles.foreach_get('vertices', t); pts.append(q); tris.append(t.reshape(-1, 3) + count); owner.extend([s['piece']] * (len(t) // 3)); count += len(q)
    must(not outside, 'out of bounds'); must(not inside_, 'in a wardrobe'); must(not standing, 'things on the way'); print('CHECK outside the room:', outside or 'none', '| in wardrobes or dressers:', inside_ or 'nothing', '| standing on the way without a collider:', standing or 'nothing')
    pts, tris = np.concatenate(pts), np.concatenate(tris); owner = np.array(owner); g = np.stack([pts[:, 0], pts[:, 2], pts[:, 1]], 1)[tris]; lo, hi = g.min(1), g.max(1)
    within = lambda x0, x1, y0, y1, d0, d1: sorted(set(owner[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1) & (hi[:, 2] > d0) & (lo[:, 2] < d1)].tolist()))
    zones = {'entrance zone': within(-1.8, 1.8, .035, 3.85, .52, 4), 'exit zone': within(-1.8, 1.8, .035, 3.85, 30, 33.48), 'casing, entrance': within(-1.6, 1.6, .035, 4.1, .51, 3), 'casing, exit': within(-1.6, 1.6, .035, 3.85, 31, 33.49), 'openings': within(-1.19, 1.19, .035, 3.49, -1, .43) + within(-1.19, 1.19, .035, 3.49, 33.57, 35), 'lane of Clatter, 3 m wide, 0.3 to 3.4 m': within(-1.5, 1.5, .3, 3.4, .52, 33.48)}
    must(not any(zones.values()), 'door zones or lane'); print('CHECK free zones hold:', {k: v or 'nothing' for k, v in zones.items()})
    tree = BVHTree.FromPolygons(pts.tolist(), tris.tolist()); k = 4000; golden = PI * (3 - math.sqrt(5)); leaks, wrong, total = [], {}, 0; shell_ = ('vault', 'vault_worn', 'vault_well', 'wall_a', 'wall_plate', 'wall_drain', 'wall_end', 'wall_door', 'causeways')
    for at in ((0, 2, 1.7), (-4.2, 8, 1.7), (-8.4, 7.5, 1.7), (4.2, 9, 1.7), (0, 12, 1.7), (8.8, 17, 1.7), (-8, 18, 1.7), (0, 22, 1.7), (-8.8, 28, 1.7), (4.2, 27, 1.7), (0, 31.5, 1.7)):
        for i in range(k):
            z = 1 - 2 * (i + .5) / k; a = i * golden; r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); hit, normal, index, _ = tree.ray_cast(Vector(at), d); total += 1
            if hit is None:
                away = (34 - at[1]) / d.y if d.y > 0 else -at[1] / min(d.y, -1e-6); x, h = at[0] + d.x * away, at[2] + d.z * away
                if not (abs(x) < 1.35 and h < 3.6): leaks.append([round(v, 2) for v in (*at, *d)])
            elif normal.dot(d) > 0 and owner[index] in shell_: wrong.setdefault(str(owner[index]), []).append([round(v, 2) for v in (hit.x, hit.z, hit.y)])
    must(len(leaks) < 3, f'{len(leaks)} holes in the shell'); print('CHECK holes in the shell:', len(leaks), 'of', total, leaks[:5], '| rays that met the back of a face:', {k: (len(v), v[0], v[-1]) for k, v in wrong.items()} or 'none')
    for at in ((0, 1, 1.7), (-4.2, 6, 1.7), (0, 12, 1.7), (-4.3, 17, 1.7), (8.8, 17, 1.7), (0, 22, 1.7), (-8.8, 26, 1.7)):
        n = [tree.ray_cast(Vector(at), (Vector((x, 33.9, h)) - Vector(at)).normalized())[0] for x in np.linspace(-1.1, 1.1, 7) for h in np.linspace(.2, 3.4, 9)]; print(f'CHECK exit door seen from x {at[0]}, d {at[1]}: {round(100 * sum(q is None or q.y > 33.4 for q in n) / len(n))} %')


def main():
    start(34); layout, boxes = plan(); check_plan(layout, boxes)
    if os.environ.get('PLAN_ONLY'): return
    white = '#ffffff'
    lib.MATS = {'walnut': material('stone', white, .72), 'brass': material('wet', white, .30, .30), 'glow-lamp': material('glow-lamp', '#ffcf88', .5, emit='#ffc070'), 'glow-cold': material('glow-cold', '#9fe0cc', .5, emit='#a8e6d2'), 'glow-shaft': material('glow-shaft', '#9fe0cc', 1, emit='#5f9a8a')}
    lib.MATS['glow-shaft'].use_backface_culling = False; lib.MATS['glow-shaft'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .055; lib.MATS['glow-shaft'].surface_render_method = 'BLENDED'
    pieces = [vault_('vault'), vault_('vault_worn', 'worn'), vault_('vault_well', 'well'), wall('wall_a', B, '', 3), wall('wall_plate', B, 'plate', 5), wall('wall_drain', B, 'drain', 8), wall('wall_end', A, '', 6), wall_door(), column_a(), column_b(), column_c(), column_d(), base(), head_side(), head_down(),
              causeways(), platform(), main_run(), main_end(), bed(), punt(), shoes(), lantern_(), shafts()]
    valve = wheel_(); valve.name = 'valve_wheel'; root, hub = bpy.data.objects.new('valve', None), bpy.data.objects.new('valve_hub', None)
    for o in (root, hub): bpy.context.scene.collection.objects.link(o)
    hub.parent = root; valve.parent = hub; pieces.append(root); bpy.context.view_layer.update()
    os.makedirs(ROOMS, exist_ok=True); os.makedirs(DRAFT, exist_ok=True); out = os.path.join(DRAFT, 'cistern.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_vertex_color='ACTIVE', export_normals=True, export_texcoords=False, export_tangents=False, export_skins=False, export_morph=False, export_extras=False, export_cameras=False, export_lights=False)
    gh.pack(out); by_name = {o.name: o for o in pieces}; used = [s['piece'] for s in layout['placements'] + layout['moving']]; total = calls = 0
    for obj in pieces:
        mesh = valve.data if obj is root else obj.data; t = sum(len(f.vertices) - 2 for f in mesh.polygons); n = used.count(obj.name); mats = [m.name for m in mesh.materials]; total += n * t; calls += len(mats); print(f'PIECE {obj.name}: {t} triangles x {n} = {t * n}, {len(mesh.vertices)} corners, {"+".join(mats)}')
    calls += len(layout['water']); size = os.path.getsize(out) / 1e6; print(f'TOTAL {total} triangles, {calls} draw calls with the water, {size:.3f} MB, {len(pieces)} pieces')
    must(total <= 100000, f'{total} triangles'); must(calls <= 40, f'{calls} draw calls'); must(size < 1.2, f'{size:.2f} MB')
    gh.check_file(out, layout); check_world(layout, by_name, valve)
    print('RESULT', 'NOT INSTALLED: ' + ', '.join(BAD) if BAD else 'valid: both files installed')
    with open(os.path.join(DRAFT, 'cistern-layout.json'), 'w') as f: json.dump(layout, f, indent=1)
    if not BAD:
        for name in ('cistern.glb', 'cistern-layout.json'): shutil.copyfile(os.path.join(DRAFT, name), os.path.join(ROOMS, name))
    for i, s in enumerate(layout['placements'] + layout['moving']):   # the whole room, placed, to open in Blender
        obj = bpy.data.objects.new(f"{s['piece']}.{i:03d}", valve.data if s['piece'] == 'valve' else by_name[s['piece']].data); obj.matrix_world = gh.spin(s); bpy.context.scene.collection.objects.link(obj)
    keep = {f"{s['piece']}.{i:03d}" for i, s in enumerate(layout['placements'] + layout['moving'])}
    for obj in list(bpy.data.objects):
        if obj.name not in keep: bpy.data.objects.remove(obj)
    os.makedirs(os.path.join(HERE, 'scenes'), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scenes', 'cistern.blend'), compress=True)


if __name__ == '__main__':
    main()
